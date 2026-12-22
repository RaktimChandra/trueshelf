"""Synthetic supplier content: amenities, descriptions and photos.

Every supplier sends its own version of a hotel's content, and every version is
wrong in its own way, as real supplier content is:

* amenities in five different vocabularies (prose, codes, lowercase,
  marketing words, awkward translations), each supplier missing some and a few
  claiming amenities the hotel does not have (stale content);
* descriptions that are ALL CAPS, wrapped in HTML, machine-translated, or that
  advertise a pool the hotel no longer has;
* photos: the same photograph resized, re-compressed, cropped, recoloured and
  watermarked by each supplier, "no image" placeholders, and occasionally a
  photo that belongs to a different hotel.

Photos are real pixel arrays rendered procedurally (simple illustrated scenes,
not photographs), so duplicate detection and quality scoring run on pixels,
exactly as they would on downloaded images. Ground truth (true amenity set,
true photo id, placeholder / wrong-hotel / watermark flags) is kept on every
item for evaluation only; the enrichment engine never reads it.
"""
from __future__ import annotations

import random
import zlib

import numpy as np
from PIL import Image, ImageDraw

AMENITIES = ["wifi", "ac", "front_desk_24h", "non_smoking", "restaurant", "bar", "room_service", "breakfast", "parking",
             "pool", "gym", "spa", "airport_shuttle", "family_rooms", "laundry", "business_centre", "kids_club",
             "pet_friendly", "accessible", "ev_charging", "rooftop", "beach_access"]

# probability a hotel of `stars` really has the amenity: (base, per extra star above 2)
_P_TRUE = {"wifi": (0.97, 0.0), "ac": (0.95, 0.0), "front_desk_24h": (0.45, 0.15), "non_smoking": (0.7, 0.05),
           "restaurant": (0.35, 0.18), "bar": (0.25, 0.18), "room_service": (0.15, 0.22), "breakfast": (0.6, 0.1),
           "parking": (0.4, 0.1), "pool": (0.12, 0.2), "gym": (0.15, 0.22), "spa": (0.03, 0.17), "airport_shuttle": (0.15, 0.12),
           "family_rooms": (0.4, 0.05), "laundry": (0.5, 0.1), "business_centre": (0.1, 0.15), "kids_club": (0.0, 0.07),
           "pet_friendly": (0.12, 0.0), "accessible": (0.3, 0.12), "ev_charging": (0.03, 0.06), "rooftop": (0.05, 0.08),
           "beach_access": (0.0, 0.04)}

# how each supplier writes each amenity
VOCAB = {
    "ATL": {"wifi": "Free WiFi", "ac": "Air conditioning", "front_desk_24h": "24-hour front desk", "non_smoking": "Non-smoking rooms",
            "restaurant": "Restaurant", "bar": "Bar", "room_service": "Room service", "breakfast": "Breakfast available",
            "parking": "Parking", "pool": "Outdoor swimming pool", "gym": "Fitness centre", "spa": "Spa and wellness centre",
            "airport_shuttle": "Airport shuttle", "family_rooms": "Family rooms", "laundry": "Laundry", "business_centre": "Business centre",
            "kids_club": "Kids' club", "pet_friendly": "Pets allowed", "accessible": "Facilities for disabled guests",
            "ev_charging": "Electric vehicle charging station", "rooftop": "Rooftop terrace", "beach_access": "Beachfront"},
    "MER": {"wifi": "WIFI", "ac": "AC", "front_desk_24h": "24H RECP", "non_smoking": "NSMK", "restaurant": "REST", "bar": "BAR",
            "room_service": "RMSV", "breakfast": "BRKF", "parking": "PRK", "pool": "POOL", "gym": "GYM", "spa": "SPA",
            "airport_shuttle": "APT SHTL", "family_rooms": "FAM RM", "laundry": "LNDRY", "business_centre": "BUS CTR",
            "kids_club": "KIDS CLB", "pet_friendly": "PETS OK", "accessible": "WHLCHR", "ev_charging": "EV CHG", "rooftop": "ROOFTOP",
            "beach_access": "BEACH"},
    "BLU": {"wifi": "wireless internet", "ac": "air-con", "front_desk_24h": "reception open 24/7", "non_smoking": "smoke-free property",
            "restaurant": "on-site dining", "bar": "lounge bar", "room_service": "in-room dining", "breakfast": "breakfast buffet",
            "parking": "car park", "pool": "swimming pool", "gym": "health club", "spa": "spa", "airport_shuttle": "airport transfer",
            "family_rooms": "family room", "laundry": "laundry service", "business_centre": "meeting rooms", "kids_club": "kids club",
            "pet_friendly": "pet friendly", "accessible": "wheelchair accessible", "ev_charging": "ev charger", "rooftop": "roof terrace",
            "beach_access": "private beach"},
    "SAH": {"wifi": "Complimentary Wi-Fi", "ac": "Climate control", "front_desk_24h": "Round-the-clock concierge",
            "non_smoking": "Non-smoking", "restaurant": "Signature restaurant", "bar": "Cocktail bar", "room_service": "24-hour room service",
            "breakfast": "Breakfast", "parking": "Valet parking", "pool": "Infinity pool", "gym": "Gym", "spa": "Spa",
            "airport_shuttle": "Airport shuttle (surcharge)", "family_rooms": "Family rooms", "laundry": "Dry cleaning",
            "business_centre": "Business center", "kids_club": "Kids club", "pet_friendly": "Pets welcome", "accessible": "Accessible rooms",
            "ev_charging": "EV charging", "rooftop": "Rooftop lounge", "beach_access": "Beach access"},
    "ORL": {"wifi": "Internet wireless free", "ac": "Air conditioner", "front_desk_24h": "Reception 24 hours", "non_smoking": "No smoking",
            "restaurant": "Restaurant on site", "bar": "Bar lounge", "room_service": "Service to room", "breakfast": "Morning meal",
            "parking": "Parking place", "pool": "Swim pool", "gym": "Fitness room", "spa": "Massage and spa", "airport_shuttle": "Airport pickup",
            "family_rooms": "Room for family", "laundry": "Laundry wash", "business_centre": "Business room", "kids_club": "Children club",
            "pet_friendly": "Pet allowed", "accessible": "Disabled access", "ev_charging": "Electric car charge", "rooftop": "Roof top",
            "beach_access": "Near beach"},
}
EXTRA_TERMS = {"ATL": ["Luggage storage", "Tour desk"], "MER": ["LUGG", "TOUR DSK"], "BLU": ["luggage room"], "SAH": ["Butler service"],
               "ORL": ["Keep luggage"]}

# per supplier: share of true amenities listed, chance of a stale false claim, photo coverage,
# image size, chance of a placeholder, chance of a wrong-hotel photo, watermark
PROFILE = {
    "ATL": {"recall": 0.85, "false": 0.010, "photo_cover": 0.80, "size": (160, 120), "placeholder": 0.02, "wrong": 0.00, "watermark": False},
    "MER": {"recall": 0.60, "false": 0.020, "photo_cover": 0.50, "size": (64, 48), "placeholder": 0.30, "wrong": 0.03, "watermark": False},
    "BLU": {"recall": 0.70, "false": 0.060, "photo_cover": 0.60, "size": (128, 96), "placeholder": 0.05, "wrong": 0.10, "watermark": True},
    "SAH": {"recall": 0.90, "false": 0.010, "photo_cover": 0.85, "size": (160, 120), "placeholder": 0.01, "wrong": 0.00, "watermark": False},
    "ORL": {"recall": 0.55, "false": 0.040, "photo_cover": 0.50, "size": (96, 72), "placeholder": 0.10, "wrong": 0.08, "watermark": False},
}
STALE_CANDIDATES = ["pool", "spa", "gym", "airport_shuttle", "beach_access", "rooftop", "kids_club"]

CATEGORIES = ["exterior", "room", "bathroom", "lobby", "pool", "restaurant", "gym", "spa", "view"]
CAT_VOCAB = {
    "ATL": {"exterior": "Exterior", "room": "Guest room", "bathroom": "Bathroom", "lobby": "Lobby", "pool": "Pool", "restaurant": "Restaurant",
            "gym": "Fitness", "spa": "Spa", "view": "View"},
    "MER": {"exterior": "EXT", "room": "ROOM", "bathroom": "BATH", "lobby": "LOBBY", "pool": "POOL", "restaurant": "DINING", "gym": "GYM",
            "spa": "SPA", "view": "VIEW"},
    "BLU": None,  # BlueRoute sends no photo categories
    "SAH": {"exterior": "Facade", "room": "Accommodation", "bathroom": "Bath", "lobby": "Public area", "pool": "Leisure", "restaurant": "Dining",
            "gym": "Leisure", "spa": "Wellness", "view": "Surroundings"},
    "ORL": {"exterior": "Building outside", "room": "Room inside", "bathroom": "Toilet", "lobby": "Hall", "pool": "Swim pool", "restaurant": "Restaurant",
            "gym": "Fitness room", "spa": "Massage", "view": "Scenery"},
}

MASTER = (160, 120)


def _rng(*parts) -> random.Random:
    return random.Random(zlib.crc32("|".join(map(str, parts)).encode()))


# ---------------------------------------------------------------- ground truth per hotel
def true_content(h, seed: int = 0) -> dict:
    rng = _rng(seed, "content", h.hotel_id)
    am = []
    for a in AMENITIES:
        base, per = _P_TRUE[a]
        if rng.random() < min(0.99, base + per * max(0, h.stars - 2)):
            am.append(a)
    if "beach_access" in am and h.city != "DXB":
        am.remove("beach_access")
    cats = ["exterior", "exterior" if rng.random() < 0.5 else "lobby", "room", "room", "bathroom"]
    cats += ["room"] * rng.randint(0, 2)
    for a, c in (("pool", "pool"), ("restaurant", "restaurant"), ("gym", "gym"), ("spa", "spa")):
        if a in am:
            cats.append(c)
    if h.stars >= 4 or rng.random() < 0.3:
        cats.append("view")
    if h.stars >= 3:
        cats.append("lobby")
    photos = [{"photo_id": f"{h.hotel_id}-P{i + 1:02d}", "category": c, "seed": rng.randint(0, 2**31 - 1)} for i, c in enumerate(cats)]
    return {"amenities": am, "photos": photos}


# ---------------------------------------------------------------- pixels
def _hsv(rng, h_lo, h_hi, s=(0.3, 0.7), v=(0.5, 0.95)):
    import colorsys
    hh = rng.uniform(h_lo, h_hi) % 1.0
    r, g, b = colorsys.hsv_to_rgb(hh, rng.uniform(*s), rng.uniform(*v))
    return (int(r * 255), int(g * 255), int(b * 255))


def render_master(category: str, seed: int) -> np.ndarray:
    """A 160x120 illustrated scene for one photograph. Different seeds give different photos."""
    rng = random.Random(seed)
    W, H = MASTER
    img = Image.new("RGB", (W, H), _hsv(rng, 0.0, 1.0, (0.05, 0.25), (0.75, 0.95)))
    d = ImageDraw.Draw(img)
    horizon = rng.randint(40, 80)
    if category in ("exterior", "pool", "view"):
        sky = _hsv(rng, 0.52, 0.64, (0.25, 0.6), (0.75, 1.0))
        for y in range(horizon):  # sky gradient
            k = y / max(1, horizon)
            d.line([(0, y), (W, y)], fill=tuple(int(c * (0.75 + 0.25 * k)) for c in sky))
        d.rectangle([0, horizon, W, H], fill=_hsv(rng, 0.05, 0.35, (0.2, 0.5), (0.35, 0.7)))
        if rng.random() < 0.6:
            sx, sy, r = rng.randint(10, W - 10), rng.randint(6, max(8, horizon // 2)), rng.randint(5, 11)
            d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 236, 170))
    if category == "exterior":
        for _ in range(rng.randint(1, 3)):
            bw, bh = rng.randint(30, 80), rng.randint(40, 105)
            bx = rng.randint(-10, W - 20)
            col = _hsv(rng, 0.0, 1.0, (0.05, 0.35), (0.55, 0.95))
            d.rectangle([bx, horizon + 10 - bh, bx + bw, horizon + 12], fill=col)
            win = tuple(max(0, c - rng.randint(50, 110)) for c in col)
            sp = rng.randint(6, 11)
            for wx in range(bx + 4, bx + bw - 4, sp):
                for wy in range(horizon + 14 - bh, horizon + 4, sp + 2):
                    d.rectangle([wx, wy, wx + sp // 2, wy + sp // 2 + 1], fill=win)
        for _ in range(rng.randint(0, 4)):
            tx = rng.randint(0, W)
            d.ellipse([tx - 8, horizon - 4, tx + 8, horizon + 14], fill=_hsv(rng, 0.25, 0.4, (0.4, 0.8), (0.3, 0.6)))
    elif category == "pool":
        top, bot = horizon + rng.randint(4, 14), H - rng.randint(2, 16)
        x0, x1 = rng.randint(0, 40), rng.randint(W - 40, W)
        d.polygon([(x0 + 15, top), (x1 - 15, top), (x1, bot), (x0, bot)], fill=_hsv(rng, 0.5, 0.56, (0.5, 0.9), (0.75, 1.0)))
        for _ in range(rng.randint(2, 6)):
            lx = rng.randint(0, W - 20)
            ly = rng.choice([horizon + 2, bot + 2]) if bot < H - 8 else horizon + 2
            d.rectangle([lx, ly, lx + 16, ly + 5], fill=_hsv(rng, 0.0, 1.0, (0.4, 0.8), (0.7, 1.0)))
        for _ in range(rng.randint(0, 3)):
            ux = rng.randint(5, W - 5)
            d.pieslice([ux - 14, horizon - 18, ux + 14, horizon + 6], 180, 360, fill=_hsv(rng, 0.0, 1.0, (0.5, 0.9), (0.7, 1.0)))
    elif category == "view":
        for _ in range(rng.randint(6, 14)):
            bx, bw, bh = rng.randint(0, W), rng.randint(6, 20), rng.randint(10, 60)
            d.rectangle([bx, horizon - bh, bx + bw, horizon], fill=_hsv(rng, 0.55, 0.7, (0.1, 0.35), (0.2, 0.5)))
        d.rectangle([0, horizon, W, H], fill=_hsv(rng, 0.52, 0.6, (0.4, 0.8), (0.4, 0.8)))
        for _ in range(rng.randint(3, 10)):
            y = rng.randint(horizon + 3, H - 3)
            x = rng.randint(0, W - 30)
            d.line([(x, y), (x + rng.randint(8, 30), y)], fill=(235, 240, 245))
    elif category in ("room", "bathroom", "lobby", "restaurant", "gym", "spa"):
        wall = _hsv(rng, 0.05, 0.15, (0.05, 0.35), (0.65, 0.95)) if category != "spa" else _hsv(rng, 0.3, 0.5, (0.1, 0.3), (0.5, 0.8))
        d.rectangle([0, 0, W, horizon + 20], fill=wall)
        d.rectangle([0, horizon + 20, W, H], fill=_hsv(rng, 0.05, 0.12, (0.2, 0.6), (0.25, 0.6)))
        if rng.random() < 0.7:  # window
            wx, ww = rng.randint(0, W - 50), rng.randint(30, 60)
            d.rectangle([wx, 10, wx + ww, horizon + 5], fill=_hsv(rng, 0.52, 0.62, (0.2, 0.5), (0.8, 1.0)))
            d.line([(wx + ww // 2, 10), (wx + ww // 2, horizon + 5)], fill=wall, width=2)
        if category == "room":
            bx = rng.randint(5, W - 95)
            bw = rng.randint(70, 95)
            d.rectangle([bx, horizon + 5, bx + bw, horizon + 45], fill=(245, 245, 240))
            d.rectangle([bx - 3, horizon - 15, bx + bw + 3, horizon + 8], fill=_hsv(rng, 0.0, 1.0, (0.3, 0.6), (0.3, 0.6)))
            for px in range(bx + 6, bx + bw - 20, 26):
                d.rounded_rectangle([px, horizon - 2, px + 22, horizon + 9], 3, fill=(255, 255, 255))
            d.rectangle([bx, horizon + 30, bx + bw, horizon + 45], fill=_hsv(rng, 0.0, 1.0, (0.4, 0.8), (0.5, 0.85)))
        elif category == "bathroom":
            t = rng.randint(6, 12)
            for x in range(0, W, t):
                d.line([(x, 0), (x, horizon + 20)], fill=tuple(max(0, c - 25) for c in wall))
            for y in range(0, horizon + 20, t):
                d.line([(0, y), (W, y)], fill=tuple(max(0, c - 25) for c in wall))
            tx = rng.randint(5, W - 80)
            d.rounded_rectangle([tx, horizon + 5, tx + 75, horizon + 35], 10, fill=(250, 250, 252))
            mx = rng.randint(5, W - 40)
            d.ellipse([mx, 12, mx + 30, 42], fill=(210, 225, 235))
        elif category == "lobby":
            for _ in range(rng.randint(2, 5)):
                cx = rng.randint(5, W - 15)
                d.rectangle([cx, 0, cx + rng.randint(6, 12), horizon + 20], fill=_hsv(rng, 0.08, 0.14, (0.1, 0.3), (0.75, 0.95)))
            ch = rng.randint(20, W - 20)
            d.ellipse([ch - 12, 4, ch + 12, 22], fill=(255, 220, 140))
            sx0 = rng.randint(0, W - 60)
            d.rectangle([sx0, horizon + 25, sx0 + rng.randint(40, 100), horizon + 35], fill=_hsv(rng, 0.0, 0.1, (0.4, 0.7), (0.3, 0.5)))
        elif category == "restaurant":
            for _ in range(rng.randint(3, 6)):
                tx, ty = rng.randint(5, W - 30), rng.randint(horizon + 22, H - 15)
                d.ellipse([tx, ty, tx + 28, ty + 10], fill=(250, 250, 250))
                d.rectangle([tx + 12, ty + 10, tx + 15, ty + 22], fill=(90, 70, 50))
        elif category == "gym":
            for _ in range(rng.randint(2, 5)):
                gx = rng.randint(5, W - 40)
                d.rectangle([gx, horizon + 10, gx + 35, horizon + 18], fill=(40, 40, 45))
                d.rectangle([gx + 4, horizon - 10, gx + 8, horizon + 10], fill=(60, 60, 70))
        elif category == "spa":
            for _ in range(rng.randint(2, 6)):
                sx, sy = rng.randint(5, W - 20), rng.randint(horizon + 22, H - 10)
                d.ellipse([sx, sy, sx + 14, sy + 6], fill=(245, 240, 225))
            d.ellipse([W // 2 - 20, horizon + 25, W // 2 + 20, horizon + 40], fill=_hsv(rng, 0.45, 0.55, (0.3, 0.6), (0.7, 0.95)))
    # every real photograph has its own fine detail (decor, light, texture); copies keep it, other photos do not
    for _ in range(rng.randint(3, 8)):
        x, y = rng.randint(0, W - 8), rng.randint(0, H - 8)
        d.rectangle([x, y, x + rng.randint(3, 14), y + rng.randint(3, 10)], fill=_hsv(rng, 0.0, 1.0, (0.2, 0.8), (0.2, 0.95)))
    nrng = np.random.default_rng(seed)
    field = np.asarray(Image.fromarray(nrng.integers(0, 256, (6, 8, 3), dtype=np.uint8)).resize((W, H), Image.BICUBIC), dtype=np.float32)
    a = np.asarray(img, dtype=np.float32) + (field - 128) * 0.12
    return np.clip(a, 0, 255).astype(np.uint8)


def _placeholder(size) -> np.ndarray:
    img = Image.new("RGB", size, (214, 214, 214))
    d = ImageDraw.Draw(img)
    w, h = size
    d.rectangle([w * 0.38, h * 0.35, w * 0.62, h * 0.62], outline=(190, 190, 190), width=2)
    return np.asarray(img, dtype=np.uint8)


def supplier_version(master: np.ndarray, sup: str, item_seed: int) -> np.ndarray:
    """What one supplier serves for a photograph: cropped, resized, recoloured, noisy, maybe watermarked."""
    rng = random.Random(item_seed)
    prof = PROFILE[sup]
    H, W = master.shape[:2]
    l, t = int(W * rng.uniform(0, 0.05)), int(H * rng.uniform(0, 0.05))
    r, b = W - int(W * rng.uniform(0, 0.05)), H - int(H * rng.uniform(0, 0.05))
    img = Image.fromarray(master).crop((l, t, r, b)).resize(prof["size"], Image.BILINEAR)
    a = np.asarray(img, dtype=np.float32)
    a = a * rng.uniform(0.9, 1.1) + rng.uniform(-12, 12)
    nrng = np.random.default_rng(item_seed % (2**32))
    a = a + nrng.normal(0, rng.uniform(2, 5), a.shape)
    a = np.clip(a, 0, 255).astype(np.uint8)
    if prof["watermark"]:
        im = Image.fromarray(a)
        d = ImageDraw.Draw(im)
        w, h = prof["size"]
        x0, y0 = int(w * 0.52), int(h * 0.80)
        d.rectangle([x0, y0, w - 3, h - 3], outline=(255, 255, 255), width=1)
        for i in range(9):  # "BLUEROUTE" as blocky strokes
            cx = x0 + 3 + i * (w - x0 - 8) // 9
            d.line([(cx, y0 + 3), (cx, h - 6)], fill=(255, 255, 255), width=1)
            d.line([(cx, y0 + 3), (cx + 3, y0 + 3)], fill=(255, 255, 255), width=1)
        a = np.asarray(im, dtype=np.uint8)
    return a


# ---------------------------------------------------------------- supplier feeds
def _description(sup: str, h, listed: list[str], false_claims: list[str], city_name: str, rng: random.Random) -> tuple[str, list[str]]:
    v = VOCAB["ATL"]
    named = [a for a in listed if a not in ("wifi", "ac", "non_smoking")][:3] or listed[:2]
    claims = list(named)
    words = [v[a].lower() for a in named]
    lst = ", ".join(words[:-1]) + (" and " + words[-1] if len(words) > 1 else (words[0] if words else "friendly service"))
    if sup == "ATL":
        txt = (f"Set in {h.area}, {h.name} is a {h.stars}-star hotel in {city_name} offering {lst}. "
               f"All rooms are air-conditioned and come with a private bathroom. The 24-hour team can help with tours and transfers.")
    elif sup == "SAH":
        txt = (f"{h.name} welcomes guests to the heart of {h.area}, {city_name}. Unwind with {lst}, then retire to rooms "
               f"designed for rest, with blackout curtains, premium linen and fast Wi-Fi. A {h.stars}-star address for business and leisure alike.")
    elif sup == "MER":
        txt = f"{h.name.upper()} IN {h.area.upper()}. {h.stars} STAR. " + ". ".join(w.upper() for w in words[:2]) + "."
    elif sup == "BLU":
        extra = false_claims[:1]
        claims += extra
        ew = [VOCAB["ATL"][a].lower() for a in extra]
        txt = (f"<p><b>{h.name}</b> - newly renovated!</p><p>Enjoy our {lst}" + (f" and the {ew[0]}" if ew else "") +
               f". Great location in {h.area}.</p>")
    else:  # ORL
        txt = f"Hotel is locate in {h.area} area of {city_name}, have {lst}. Room is clean and staff is help."
    return " ".join(txt.split()), claims


def generate_content(hotels, hotel_recs, seed: int = 0):
    """Per supplier hotel record: amenities (supplier vocabulary), description, photos (refs)."""
    from ..config import CITIES
    by_id = {h.hotel_id: h for h in hotels}
    truth = {h.hotel_id: true_content(h, seed) for h in hotels}
    by_city = {}
    for h in hotels:
        by_city.setdefault(h.city, []).append(h)
    out = {}
    for rec in hotel_recs:
        rid = rec["rec_id"]
        sup, hid = rec["supplier"], rec["true_hotel_id"]
        h, tc, prof = by_id[hid], truth[hid], PROFILE[rec["supplier"]]
        rng = _rng(seed, "rec", rid)
        listed = [a for a in tc["amenities"] if rng.random() < prof["recall"]]
        false = [a for a in STALE_CANDIDATES if a not in tc["amenities"] and rng.random() < prof["false"]]
        terms = [VOCAB[sup][a] for a in listed + false] + [t for t in EXTRA_TERMS[sup] if rng.random() < 0.4]
        rng.shuffle(terms)
        desc, claimed = _description(sup, h, listed, false, CITIES[h.city]["name"], rng)
        photos = []
        for p in tc["photos"]:
            if rng.random() < prof["photo_cover"]:
                tag = CAT_VOCAB[sup][p["category"]] if CAT_VOCAB[sup] else None
                photos.append({"ref": f"{rid}/img{len(photos) + 1}", "tag": tag, "photo_id": p["photo_id"], "category": p["category"],
                               "master_seed": p["seed"], "item_seed": rng.randint(0, 2**31 - 1), "placeholder": False, "wrong_hotel": False})
        if rng.random() < prof["placeholder"]:
            photos.insert(rng.randint(0, len(photos)), {"ref": f"{rid}/img{len(photos) + 1}", "tag": None, "photo_id": None, "category": None,
                                                        "master_seed": None, "item_seed": 0, "placeholder": True, "wrong_hotel": False})
        if rng.random() < prof["wrong"]:
            others = [o for o in by_city[h.city] if o.hotel_id != hid]
            sis = [o for o in others if o.sister_of == hid or h.sister_of == o.hotel_id]
            o = rng.choice(sis or others)
            p = rng.choice(truth[o.hotel_id]["photos"])
            tag = CAT_VOCAB[sup][p["category"]] if CAT_VOCAB[sup] else None
            photos.append({"ref": f"{rid}/img{len(photos) + 1}", "tag": tag, "photo_id": p["photo_id"], "category": p["category"],
                           "master_seed": p["seed"], "item_seed": rng.randint(0, 2**31 - 1), "placeholder": False, "wrong_hotel": True})
        for p in photos:
            p["watermarked"] = prof["watermark"] and not p["placeholder"]
        out[rid] = {"amenities_raw": terms, "description": desc, "photos": photos,
                    "_truth": {"amenities": tc["amenities"], "desc_false_claims": [a for a in claimed if a not in tc["amenities"]],
                               "n_true_photos": len(tc["photos"])}}
    return out, truth


def fetch_image(photo: dict, supplier: str) -> np.ndarray:
    """Simulates downloading a supplier image URL: returns the pixels that supplier serves."""
    if photo["placeholder"]:
        return _placeholder(PROFILE[supplier]["size"])
    return supplier_version(render_master(photo["category"], photo["master_seed"]), supplier, photo["item_seed"])
