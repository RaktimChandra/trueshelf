"""Content & image enrichment: one golden record per hotel, built from every supplier's version.

For each consolidated hotel (the output of hotel identity matching) this module
builds the content an agent actually sees, field by field, and records which
supplier each field came from:

* Amenities. Five supplier vocabularies are mapped to one taxonomy. Whether a
  hotel really has an amenity is then decided by truth discovery (the
  Dawid-Skene EM model): every supplier gets an estimated sensitivity (how
  often it lists amenities the hotel has) and false-claim rate (how often it
  lists ones the hotel does not have), learned without labels from how
  suppliers agree with each other across the whole catalogue. A supplier that
  keeps advertising pools nobody else confirms loses its vote.
* Photos. Every supplier image is "downloaded" (pixels), then: placeholder
  ("no image") detection, a 64-bit difference hash plus a colour layout
  signature for near-duplicate detection across suppliers, best-version
  selection (resolution, sharpness, agreement with the other copies, watermark
  check), category tags normalised from supplier vocabularies, a hero image,
  and a city-wide check that flags photos that belong to a different hotel.
* Description. Each supplier description is scored (length, markup, capitals,
  mentions of amenities that the merged record contradicts) and the best one
  is cleaned (HTML stripped, ALL CAPS fixed).
* Contact fields. Phone, postcode and address by agreement across suppliers.

Ground truth never enters this module; evaluation lives in pipeline.py.
"""
from __future__ import annotations

import html
import math
import re
from collections import Counter, defaultdict

import numpy as np
from PIL import Image

from .normalize import fold, phone_key

TAXONOMY = [  # (canonical, pattern) in priority order: the first match wins for a supplier term
    ("room_service", r"room service|in.room dining|service to room|\brmsv\b"),
    ("front_desk_24h", r"24.?(hour|h)\b.*(desk|recp|reception)|reception (open )?24|round.the.clock|24/7"),
    ("wifi", r"wi.?fi|wireless|internet"),
    ("ac", r"air.?con|\bac\b|climate control"),
    ("non_smoking", r"non.?smoking|smoke.?free|no smoking|\bnsmk\b"),
    ("rooftop", r"roof"),
    ("restaurant", r"restaurant|on.site dining|\brest\b|^dining$"),
    ("bar", r"\bbar\b|cocktail"),
    ("breakfast", r"breakfast|\bbrkf\b|morning meal"),
    ("parking", r"parking|car park|\bprk\b|valet"),
    ("pool", r"pool|swim"),
    ("gym", r"fitness|\bgym\b|health club"),
    ("spa", r"\bspa\b|wellness|massage"),
    ("airport_shuttle", r"airport|apt shtl"),
    ("family_rooms", r"famil|\bfam rm\b"),
    ("laundry", r"laundry|lndry|dry cleaning"),
    ("business_centre", r"business|meeting room|bus ctr"),
    ("kids_club", r"\bkids?\b|children"),
    ("pet_friendly", r"\bpets?\b"),
    ("accessible", r"disab|wheelchair|whlchr|accessible"),
    ("ev_charging", r"\bev\b|electric (vehicle|car)"),
    ("beach_access", r"beach"),
]
AMENITY_LABEL = {"wifi": "Free Wi-Fi", "ac": "Air conditioning", "front_desk_24h": "24-hour front desk", "non_smoking": "Non-smoking rooms",
                 "restaurant": "Restaurant", "bar": "Bar", "room_service": "Room service", "breakfast": "Breakfast available",
                 "parking": "Parking", "pool": "Swimming pool", "gym": "Gym", "spa": "Spa", "airport_shuttle": "Airport shuttle",
                 "family_rooms": "Family rooms", "laundry": "Laundry", "business_centre": "Business centre", "kids_club": "Kids' club",
                 "pet_friendly": "Pets allowed", "accessible": "Accessible rooms", "ev_charging": "EV charging", "rooftop": "Rooftop",
                 "beach_access": "Beach access"}
CANON = [c for c, _ in TAXONOMY]
_PAT = [(c, re.compile(p)) for c, p in TAXONOMY]

CATEGORY_SYNONYMS = {
    "exterior": r"^(ext|exterior|facade|building outside|outside)$", "room": r"^(room|guest room|accommodation|room inside|bedroom)$",
    "bathroom": r"^(bath|bathroom|toilet)$", "lobby": r"^(lobby|public area|hall|reception)$", "pool": r"^(pool|swim pool)$",
    "restaurant": r"^(dining|restaurant)$", "gym": r"^(gym|fitness|fitness room)$", "spa": r"^(spa|wellness|massage)$",
    "view": r"^(view|surroundings|scenery)$",
}
GALLERY_ORDER = ["exterior", "room", "pool", "lobby", "restaurant", "view", "bathroom", "gym", "spa", None]

PLACEHOLDER_STD = 9.0      # a photo with almost no variation is a "no image" tile


def map_amenity(term: str) -> str | None:
    t = fold(term)
    for c, p in _PAT:
        if p.search(t):
            return c
    return None


# in running text, short codes ("rest", "ac") and loose words ("business") would misfire
_DESC_PAT = [(c, re.compile({"restaurant": r"restaurant|on.site dining", "business_centre": r"business (centre|center)|meeting rooms?"}.get(c, p)))
             for c, p in TAXONOMY if c != "ac"]


def mentioned_amenities(text: str) -> set[str]:
    t = fold(re.sub(r"<[^>]+>", " ", text))
    return {c for c, p in _DESC_PAT if p.search(t)}


# ---------------------------------------------------------------- truth discovery for amenities
def truth_discovery(listings: dict[str, dict[str, set]], iters: int = 40) -> tuple[dict, dict]:
    """Dawid-Skene EM over (listing, amenity) items.

    listings: listing_id -> {supplier: set(canonical amenities that supplier lists)}
    Returns posterior P(true) per (listing, amenity) and the learned supplier parameters.
    """
    sups = sorted({s for L in listings.values() for s in L})
    items = [(lid, a) for lid in sorted(listings) for a in CANON]
    se = {s: 0.8 for s in sups}   # sensitivity: P(lists | true)
    fp = {s: 0.05 for s in sups}  # false-claim rate: P(lists | false)
    prior = {a: 0.5 for a in CANON}
    post = {}
    for _ in range(iters):
        # E-step
        for lid, a in items:
            L = listings[lid]
            lt, lf = math.log(prior[a]), math.log(1 - prior[a])
            for s, claimed in L.items():
                c = a in claimed
                lt += math.log(se[s] if c else 1 - se[s])
                lf += math.log(fp[s] if c else 1 - fp[s])
            m = max(lt, lf)
            post[(lid, a)] = math.exp(lt - m) / (math.exp(lt - m) + math.exp(lf - m))
        # M-step (with light smoothing so no rate hits 0 or 1)
        num_se, den_se, num_fp, den_fp = Counter(), Counter(), Counter(), Counter()
        for (lid, a), p in post.items():
            for s, claimed in listings[lid].items():
                c = a in claimed
                num_se[s] += p * c
                den_se[s] += p
                num_fp[s] += (1 - p) * c
                den_fp[s] += 1 - p
        for s in sups:
            se[s] = (num_se[s] + 1) / (den_se[s] + 2)
            fp[s] = (num_fp[s] + 0.5) / (den_fp[s] + 20)
        for a in CANON:
            ps = [post[(lid, a)] for lid in listings]
            prior[a] = min(0.98, max(0.02, sum(ps) / len(ps)))
    return post, {"sensitivity": {s: round(se[s], 4) for s in sups}, "false_claim_rate": {s: round(fp[s], 4) for s in sups},
                  "base_rate": {a: round(prior[a], 4) for a in CANON}}


# ---------------------------------------------------------------- image signals
PHOTO_FEATURES = ["shift_corr", "colour_layout", "dhash", "phash", "brightness_gap", "size_ratio", "tags_conflict", "tags_agree"]
PHOTO_FEATURE_LABELS = {"shift_corr": "pixel correlation, best alignment", "colour_layout": "colour layout difference",
                        "dhash": "difference-hash bits apart", "phash": "DCT-hash bits apart", "brightness_gap": "brightness gap",
                        "size_ratio": "size ratio", "tags_conflict": "category tags disagree", "tags_agree": "category tags agree"}
_SW, _SH, _SHIFT = 32, 24, 2


def _gray(a: np.ndarray) -> np.ndarray:
    return (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]).astype(np.float32)


def image_signals(a: np.ndarray) -> dict:
    from scipy.fft import dctn
    g = _gray(a)
    g8 = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8))
    d9 = np.asarray(g8.resize((9, 8), Image.BILINEAR), dtype=np.float32)
    dh = 0
    for b in (d9[:, 1:] > d9[:, :-1]).flatten():
        dh = (dh << 1) | int(b)
    D = dctn(np.asarray(g8.resize((32, 32), Image.BILINEAR), dtype=np.float32), norm="ortho")[:8, :8].flatten()[1:]
    ph = 0
    for b in D > np.median(D):
        ph = (ph << 1) | int(b)
    small = np.asarray(Image.fromarray(a).resize((_SW, _SH), Image.BILINEAR), dtype=np.float32)
    c = np.asarray(Image.fromarray(a).resize((8, 6), Image.BILINEAR), dtype=np.float32)
    lap = g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    h, w = g.shape
    # watermark check: thin near-white strokes concentrated in the bottom-right corner
    br = a[int(h * 0.78):, int(w * 0.5):]
    white_br = float(((br > 238).all(axis=-1)).mean())
    white_all = float(((a > 238).all(axis=-1)).mean())
    return {"dhash": dh, "phash": ph, "small": small, "colnorm": ((c - c.mean()) / (c.std() + 1e-6)).flatten(),
            "colour": c.flatten(), "mean": float(g.mean()), "std": float(g.std()), "area": h * w, "w": w, "h": h,
            "sharp": float(lap.var()), "watermark": white_br > 0.10 and white_br > 4 * white_all}


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def _shift_corr_matrix(smalls: list[np.ndarray]) -> np.ndarray:
    """Max normalised cross-correlation over small shifts, for every pair at once (crops move content a little)."""
    n = len(smalls)
    S = np.stack(smalls)  # n, H, W, 3
    best = np.full((n, n), -1.0, dtype=np.float32)
    m = _SHIFT
    for dy in range(-m, m + 1):
        for dx in range(-m, m + 1):
            A = S[:, max(0, dy):_SH + min(0, dy), max(0, dx):_SW + min(0, dx)].reshape(n, -1)
            B = S[:, max(0, -dy):_SH + min(0, -dy), max(0, -dx):_SW + min(0, -dx)].reshape(n, -1)
            A = A - A.mean(1, keepdims=True)
            B = B - B.mean(1, keepdims=True)
            A /= np.linalg.norm(A, axis=1, keepdims=True) + 1e-6
            B /= np.linalg.norm(B, axis=1, keepdims=True) + 1e-6
            best = np.maximum(best, A @ B.T)
    return np.maximum(best, best.T)


def pair_features(items: list[dict]) -> tuple[list[tuple[int, int]], np.ndarray]:
    """Every pair of (non-placeholder) images of one hotel -> feature rows (PHOTO_FEATURES order)."""
    n = len(items)
    if n < 2:
        return [], np.zeros((0, len(PHOTO_FEATURES)))
    corr = _shift_corr_matrix([it["sig"]["small"] for it in items])
    tags = [normalise_tag(it["tag"]) for it in items]
    pairs, rows = [], []
    for i in range(n):
        si = items[i]["sig"]
        for j in range(i + 1, n):
            sj = items[j]["sig"]
            ti, tj = tags[i], tags[j]
            pairs.append((i, j))
            rows.append([1 - float(corr[i, j]), float(np.abs(si["colnorm"] - sj["colnorm"]).mean()), hamming(si["dhash"], sj["dhash"]),
                         hamming(si["phash"], sj["phash"]), abs(si["mean"] - sj["mean"]), max(si["area"], sj["area"]) / min(si["area"], sj["area"]),
                         float(ti is not None and tj is not None and ti != tj), float(ti is not None and ti == tj)])
    return pairs, np.array(rows, dtype=np.float32)


class PhotoMatcher:
    """Probability that two supplier images are copies of the same photograph."""

    def fit(self, X, y):
        from sklearn.ensemble import HistGradientBoostingClassifier
        self.m = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.08, max_leaf_nodes=15, l2_regularization=1.0,
                                                early_stopping=False, random_state=0).fit(X, y)
        return self

    def predict_proba(self, X):
        return self.m.predict_proba(X)[:, 1] if len(X) else np.zeros(0)


def cluster_photos(items: list[dict], pairs, p, threshold: float = 0.5) -> list[int]:
    """Greedy, most-confident-first grouping. A supplier never sends the same photo twice in one gallery,
    so two images from one supplier are never put in the same group."""
    parent = list(range(len(items)))
    sups = [{it["sup"]} for it in items]

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for k in np.argsort(-p, kind="stable"):
        if p[k] < threshold:
            break
        a, b = find(pairs[k][0]), find(pairs[k][1])
        if a == b or sups[a] & sups[b]:
            continue
        parent[a] = b
        sups[b] |= sups[a]
    return [find(i) for i in range(len(items))]


def normalise_tag(tag: str | None) -> str | None:
    if not tag:
        return None
    t = fold(tag)
    for c, p in CATEGORY_SYNONYMS.items():
        if re.match(p, t):
            return c
    return None  # e.g. "Leisure" could be a pool or a gym: left untagged rather than guessed


def build_gallery(items: list[dict], labels: list[int]) -> dict:
    """items: non-placeholder images of one hotel [{ref, sup, tag, sig}], labels from cluster_photos."""
    groups = defaultdict(list)
    for it, l in zip(items, labels):
        groups[l].append(it)
    clusters = []
    for l in sorted(groups):
        members = groups[l]
        cmean = np.mean([m["sig"]["colour"] for m in members], axis=0)

        def q(m):
            s = m["sig"]
            agree = -float(np.abs(s["colour"] - cmean).mean()) if len(members) > 1 else 0.0
            return (not s["watermark"], math.log(s["area"]), round(agree, 1), s["sharp"])
        best = max(members, key=q)
        tags = Counter(t for t in (normalise_tag(m["tag"]) for m in members) if t)
        clusters.append({"best": best, "members": members, "suppliers": sorted({m["sup"] for m in members}),
                         "category": tags.most_common(1)[0][0] if tags else None,
                         "watermark_only": all(m["sig"]["watermark"] for m in members)})
    return {"clusters": clusters}


def order_gallery(clusters: list[dict]) -> list[dict]:
    def k(c):
        s = c["best"]["sig"]
        return (GALLERY_ORDER.index(c["category"]), c["watermark_only"], -len(c["suppliers"]), -s["area"])
    by_cat = defaultdict(list)
    for c in sorted(clusters, key=k):
        by_cat[c["category"]].append(c)
    # round-robin across categories so the first screen shows the hotel, a room, the pool... not five room shots
    out = []
    while any(by_cat.get(cat) for cat in GALLERY_ORDER if cat is not None):
        for cat in GALLERY_ORDER[:-1]:
            if by_cat.get(cat):
                out.append(by_cat[cat].pop(0))
    return out + by_cat.get(None, [])


def _nearest_confirmed(galleries: dict[str, dict], k: int = 5):
    """For every photo only one supplier carries, the k most similar photos that two or more suppliers
    agree on under *other* hotels of the same city (the look-alikes a wrong-hotel check must beat)."""
    confirmed = [(lid, c["best"]) for lid, g in galleries.items() for c in g["clusters"] if len(c["suppliers"]) >= 2]
    singles = [(lid, ci, c["best"]) for lid, g in galleries.items() for ci, c in enumerate(g["clusters"]) if len(c["suppliers"]) == 1]
    if not confirmed or not singles:
        return []
    CN = np.stack([b["sig"]["colnorm"] for _, b in confirmed])
    out = []
    for lid, ci, s in singles:
        d = np.abs(CN - s["sig"]["colnorm"]).mean(1)
        cand = [j for j in np.argsort(d, kind="stable")[: k + 3] if confirmed[j][0] != lid][:k]
        if not cand:
            continue
        pairs, X = pair_features([s] + [confirmed[j][1] for j in cand])
        X = X[[q for q, (a, b) in enumerate(pairs) if a == 0]]
        out.append({"lid": lid, "ci": ci, "single": s, "cands": [(confirmed[j][0], confirmed[j][1]) for j in cand], "X": X})
    return out


def cross_hotel_flags(neigh: list[dict], model: PhotoMatcher, threshold: float = 0.8) -> dict[tuple[str, int], str]:
    """A photo carried by one supplier under hotel A that is a confirmed photo of hotel B (two or more
    suppliers agree) almost certainly belongs to B: the supplier mapped content to the wrong property.
    `model` is trained on nearest-look-alike pairs, not on pairs inside one hotel."""
    flags = {}
    for nb in neigh:
        p = model.predict_proba(nb["X"])
        k = int(np.argmax(p))
        if p[k] >= threshold:
            flags[(nb["lid"], nb["ci"])] = nb["cands"][k][0]
    return flags


# ---------------------------------------------------------------- description
def clean_description(text: str) -> str:
    t = html.unescape(re.sub(r"<[^>]+>", " ", text))
    t = " ".join(t.split())
    if t.isupper():
        t = ". ".join(s.strip().capitalize() for s in t.split(".") if s.strip()) + "."
    return t


def score_description(text: str, verified: set[str], rejected: set[str]) -> dict:
    words = len(clean_description(text).split())
    mentions = mentioned_amenities(text)
    contradictions = sorted(mentions & rejected)
    length = 1.0 if 30 <= words <= 110 else max(0.0, 1 - abs(words - (30 if words < 30 else 110)) / 40)
    s = 0.45 * length + 0.25 * (not text.isupper()) + 0.1 * ("<" not in text) + 0.2 * min(1.0, len(mentions & verified) / 3) \
        - 0.6 * len(contradictions)
    return {"score": round(s, 3), "words": words, "contradictions": contradictions}


# ---------------------------------------------------------------- golden record
def majority(values):
    vals = [v for v in values if v]
    if not vals:
        return None, []
    c = Counter(vals).most_common()
    return c[0][0], [v for v, _ in c]


def completeness(rec: dict) -> float:
    """Share of six things an agent needs to sell a hotel without calling anyone."""
    checks = [bool(rec.get("phone")), bool(rec.get("postcode")), rec.get("stars") is not None, rec.get("n_amenities", 0) >= 5,
              rec.get("n_photos", 0) >= 5 and rec.get("has_exterior") and rec.get("has_room"), rec.get("desc_ok", False)]
    return sum(map(bool, checks)) / len(checks)
