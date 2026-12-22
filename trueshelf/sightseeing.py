"""Sightseeing: same attraction is not the same product.

Each supplier product is resolved to an attraction (from a point-of-interest
master list with aliases) and decomposed into "experience atoms": access type,
transfer, meal, guide, private/shared, cancellation. Products with identical
atoms are merged into one shelf entry; products that differ keep their own
entry with explicit difference chips.
"""
from __future__ import annotations

import re
from collections import defaultdict

from rapidfuzz import fuzz

from .normalize import fold
from .synth.sightseeing import ATTRACTIONS

ATOM_RULES = {
    "access": [("skip_line", r"skip.the.line|fast track|priority"), ("prime", r"prime|sunset slot|peak"),
               ("premium", r"premium|vip|summit")],
    "transfer": [("private", r"private (transfer|car|4x4)"), ("shared", r"pickup|shared transfer|sharing transfer|return transfer")],
    "meal": [("dinner", r"dinner"), ("lunch", r"\blunch\b"), ("snacks", r"refreshment|snack")],
    "guide": [("live", r"guided|live guide|with guide"), ("audio", r"audio")],
}
INCLUSION_VALUE_INR = {  # what an inclusion is worth when comparing prices (editable assumption)
    ("transfer", "shared"): 650, ("transfer", "private"): 1300, ("meal", "dinner"): 2100, ("meal", "snacks"): 700,
    ("meal", "lunch"): 1400, ("guide", "live"): 500,
}
LABELS = {"skip_line": "Skip-the-line", "prime": "Prime-time slot", "premium": "Premium level", "general": "General entry",
          "shared": "Shared transfer", "private": "Private transfer", "none": "—", "dinner": "Dinner", "lunch": "Lunch",
          "snacks": "Snacks", "live": "Live guide", "audio": "Audio guide"}


def resolve_attraction(title: str, city: str) -> tuple[str | None, float]:
    t = fold(title)
    best, score = None, 0.0
    for attr_id, name, aliases, _ in ATTRACTIONS[city]:
        for a in [name] + aliases:
            s = fuzz.partial_ratio(fold(a), t) / 100 if len(a) > 4 else (1.0 if re.search(rf"\b{re.escape(fold(a))}\b", t) else 0)
            # longer aliases are more specific evidence
            s *= min(1.0, 0.75 + len(a) / 60)
            if s > score:
                best, score = attr_id, s
    return (best, round(score, 3)) if score >= 0.72 else (None, round(score, 3))


def atoms(p: dict) -> dict:
    t = fold(p["title"])
    a = {"access": "general", "transfer": "none", "meal": "none", "guide": "none"}
    for k, rules in ATOM_RULES.items():
        for val, pat in rules:
            if re.search(pat, t):
                a[k] = val
                break
    a["private"] = a["transfer"] == "private" or "private tour" in t
    c = fold(p.get("cancellation") or "")
    a["cancel_24h"] = not ("non-refundable" in t or "non-refundable" in c or c == "nr")
    return a


def build_shelves(products: list[dict]) -> list[dict]:
    groups = defaultdict(list)
    for p in products:
        attr, conf = resolve_attraction(p["title"], p["city"])
        a = atoms(p)
        p2 = {**p, "attraction": attr, "attraction_conf": conf, "atoms": a}
        key = (attr, a["access"], a["transfer"], a["meal"], a["guide"], a["private"], a["cancel_24h"])
        groups[key].append(p2)
    shelves = []
    for key, items in groups.items():
        inc_value = sum(INCLUSION_VALUE_INR.get((k, items[0]["atoms"][k]), 0) for k in ("transfer", "meal", "guide"))
        best = min(items, key=lambda x: x["price_inr"])
        shelves.append({"key": "|".join(map(str, key)), "attraction": key[0], "city": items[0]["city"], "atoms": items[0]["atoms"],
                        "offers": sorted(items, key=lambda x: x["price_inr"]), "best_price": best["price_inr"],
                        "inclusion_value": inc_value, "core_price": best["price_inr"] - inc_value})
    return shelves


def diff_chips(a: dict, b: dict) -> list[str]:
    """Plain-language differences between two products of the same attraction."""
    chips = []
    for k in ("access", "transfer", "meal", "guide"):
        if a[k] != b[k]:
            chips.append(f"{LABELS.get(b[k], b[k])} vs {LABELS.get(a[k], a[k])}")
    if a["private"] != b["private"]:
        chips.append("Private group" if b["private"] else "Shared group")
    if a["cancel_24h"] != b["cancel_24h"]:
        chips.append("Free cancellation" if b["cancel_24h"] else "Non-refundable")
    return chips


# ---------------------------------------------------------------- ranking
SS_OUTCOMES = ("confirm_fail", "no_show", "supplier_cancel")


class SSRankParams:
    """Editable assumptions for sightseeing ranking (same four ingredients as hotel ShelfRank)."""
    p_cancel = 0.12               # share of sightseeing bookings the traveller cancels
    failure_handling_cost = 1200  # agent time + goodwill when an experience fails (INR)
    rebook_premium = 0.25         # last-minute replacement costs this much more
    w_value, w_quality, w_margin, w_trust = 0.42, 0.22, 0.18, 0.18
    same_attraction_penalty = 1.0  # diversity: a second variant of the same attraction needs to be clearly better
    platinum_max_lift = 0


def fill_durations(shelves: list[dict]) -> int:
    """Suppliers that omit duration inherit it from other suppliers selling the identical product."""
    filled = 0
    for s in shelves:
        known = sorted(o["duration_h"] for o in s["offers"] if o.get("duration_h") is not None)
        for o in s["offers"]:
            o["duration_filled"] = False
            if o.get("duration_h") is None and known:
                o["duration_h"] = known[len(known) // 2]
                o["duration_filled"] = True
                filled += 1
    return filled


def ss_l4l(offer: dict, inclusion_value: float, rel: dict | None, prm=SSRankParams) -> dict:
    """Like-for-like cost of one sightseeing offer: sticker price, minus what its inclusions are worth,
    plus the expected cost of it being non-refundable, plus the expected cost of the supplier failing."""
    price = offer["price_inr"]
    nonref = 0.0 if offer["atoms"]["cancel_24h"] else prm.p_cancel * price
    p_fail = rel["p_any_failure"] if rel else 0.03
    fail = p_fail * (prm.failure_handling_cost + prm.rebook_premium * price)
    parts = {"price": price, "inclusions": -inclusion_value, "nonref_risk": round(nonref), "failure_risk": round(fail)}
    return {"parts": parts, "l4l": round(price - inclusion_value + nonref + fail), "p_fail": round(p_fail, 4)}


def rank_city(shelves: list[dict], rel: dict, popularity: dict, commission: dict, prm=SSRankParams) -> list[dict]:
    """One ranked list of distinct experiences for a city, best offer chosen per experience."""
    if not shelves:
        return []
    entries = []
    for s in shelves:
        offs = []
        for o in s["offers"]:
            c = ss_l4l(o, s["inclusion_value"], rel.get(f"{o['supplier']}|{s['city']}"), prm)
            offs.append({**o, "l4l": c})
        offs.sort(key=lambda x: (x["l4l"]["l4l"], x["price_inr"]))
        cheapest = min(offs, key=lambda x: (x["price_inr"], x["l4l"]["l4l"]))
        best = offs[0]
        entries.append({"key": s["key"], "attraction": s["attraction"], "city": s["city"], "atoms": s["atoms"], "offers": offs,
                        "best": best, "cheapest": cheapest, "inclusion_value": s["inclusion_value"]})
    # value: like-for-like cost relative to the attraction's typical cost (so a cheap frame ticket does not
    # beat a fairly priced Burj Khalifa ticket just by being cheap)
    by_attr = defaultdict(list)
    for e in entries:
        by_attr[e["attraction"]].append(e["best"]["l4l"]["l4l"])
    ratio = []
    for e in entries:
        vals = sorted(by_attr[e["attraction"]])
        med = vals[len(vals) // 2]
        ratio.append(e["best"]["l4l"]["l4l"] / max(1, med))
    order = sorted(range(len(entries)), key=lambda i: ratio[i])
    value = [0.0] * len(entries)
    for r, i in enumerate(order):
        value[i] = 1 - r / max(1, len(entries) - 1)
    gp = [e["best"]["price_inr"] * commission.get(e["best"]["supplier"], 0.12) * (1 - e["best"]["l4l"]["p_fail"]) for e in entries]
    gmax = max(gp) or 1
    pmax = max(popularity.values()) or 1
    for i, e in enumerate(entries):
        info = 1.0 if e["best"].get("duration_h") is not None else 0.6
        quality = 0.8 * popularity.get(e["attraction"], 0) / pmax + 0.2 * info
        trust = 1 - min(1.0, e["best"]["l4l"]["p_fail"] / 0.12)
        parts = {"value": prm.w_value * value[i], "quality": prm.w_quality * quality, "margin": prm.w_margin * gp[i] / gmax,
                 "trust": prm.w_trust * trust}
        e["score_parts"] = {k: round(v, 4) for k, v in parts.items()}
        e["score"] = round(sum(parts.values()), 4)
    pool = sorted(entries, key=lambda e: -e["score"])
    chosen = []
    while pool:
        def adj(e):
            same = sum(1 for c in chosen if c["attraction"] == e["attraction"])
            return e["score"] - prm.same_attraction_penalty * 0.1 * same
        k = max(range(len(pool)), key=lambda i: (adj(pool[i]), -i))
        chosen.append(pool.pop(k))
    for i, e in enumerate(chosen):
        e["rank"] = i + 1
    return chosen
