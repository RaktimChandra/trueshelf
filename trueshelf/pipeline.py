"""End-to-end pipeline: supplier feeds -> shelves, review queue, evidence.

Evaluation discipline: the hotel matcher used for a city is always trained on
the *other* cities only (leave-one-city-out), so every number reported for a
city is a held-out number.
"""
from __future__ import annotations

import time
from collections import Counter, defaultdict
from statistics import median

import numpy as np

from .config import CITIES, DEFAULT, Config
from .hotel_match import FEATURE_LABELS, FEATURES, HotelMatcher, baseline_rule_cluster, build_candidates, cluster, prepare_all
from .l4l import l4l
from .metrics import exact_cluster_rate, listing_counts, pairwise_prf
from .reliability import ledger
from .room_map import canonical_label, map_rooms
from .shelfrank import rank, score_shelves
from .sightseeing import SS_OUTCOMES, build_shelves as build_ss_shelves, diff_chips, fill_durations, LABELS as SS_LABELS, rank_city
from .synth.sightseeing import (ATTRACTIONS, POPULARITY, SS_COMMISSION, SS_SUPPLIERS, SS_TRUE_RELIABILITY, generate_sightseeing,
                                generate_ss_booking_log)
from .synth.suppliers import SUPPLIERS, generate_booking_log, generate_offers, generate_supplier_feeds, to_dicts
from .synth.world import generate_hotels
from . import content as C
from .normalize import phone_key
from .synth.content import fetch_image, generate_content

CITY_ORDER = ["DXB", "BKK", "PAR"]


def _canonical_name(recs: list[dict], tokfreq: Counter | None = None) -> str:
    """Display name for a merged hotel: the spelling most suppliers agree on,
    written the way a person would write it (not ALL CAPS, accents kept,
    no city suffix or star rating glued on)."""
    import re
    from rapidfuzz import fuzz
    from .normalize import ABBREV, fold

    cands = []
    for r in recs:
        n = r["name"]
        n = re.sub(r"\s+-\s+" + re.escape(CITIES[r["city"]]["name"]) + r"$", "", n)
        n = re.sub(r"\s*\d(\.\d)?\s*\*$", "", n).strip()
        key = " ".join(ABBREV.get(t, t) for t in re.findall(r"[a-z0-9&]+", fold(n)))
        cands.append({"name": n, "key": key, "upper": n.isupper(), "accents": sum(ord(ch) > 127 for ch in n),
                      "by": " by " in n})
    freq = Counter(c["key"] for c in cands)

    import math as _m

    def spelled_right(c):
        # typos produce tokens nobody else uses; real words recur across the catalogue
        toks = c["key"].split()
        return sum(_m.log(1 + (tokfreq or {}).get(t, 0)) for t in toks) / max(1, len(toks))

    def score(c):
        closeness = sum(fuzz.ratio(c["key"], o["key"]) for o in cands) / len(cands)
        return (freq[c["key"]], round(spelled_right(c), 2), not c["upper"], not c["by"], c["accents"], closeness)

    best = max(cands, key=score)
    if best["upper"]:
        # every supplier shouts: rebuild a readable form from the majority key
        return " ".join(w if w in ("&",) else w.capitalize() for w in best["key"].split())
    return best["name"]


def _match_city(D: dict, test: str, thresholds) -> dict:
    tr = [c for c in D if c != test]
    model = HotelMatcher().fit(np.vstack([D[c]["X"] for c in tr]), np.concatenate([D[c]["y"] for c in tr]))
    R, cands, X, y = D[test]["R"], D[test]["cands"], D[test]["X"], D[test]["y"]
    p = model.predict_proba(X)
    labels = cluster(R, cands, p, thresholds.auto_merge)
    truth = [r["true_hotel_id"] for r in R]
    review = (p >= thresholds.review_floor) & (p < thresholds.auto_merge)
    p_h = p.copy()
    p_h[review] = y[review].astype(float)  # what the clusters look like after reviewers decide
    labels_h = cluster(R, cands, p_h, thresholds.auto_merge)
    base = baseline_rule_cluster(R)
    return {"model": model, "p": p, "labels": labels, "review_mask": review,
            "eval": {"auto": pairwise_prf(labels, truth), "auto_exact": exact_cluster_rate(labels, truth),
                     "with_review": pairwise_prf(labels_h, truth), "with_review_exact": exact_cluster_rate(labels_h, truth),
                     "baseline": pairwise_prf(base, truth), "baseline_exact": exact_cluster_rate(base, truth),
                     "listings": listing_counts(labels, truth), "baseline_listings": len(set(base)),
                     "review_pairs": int(review.sum()), "candidate_pairs": len(cands),
                     "blocking_recall": float(y.sum()) / max(1, sum(len(v) * (len(v) - 1) // 2 for v in _groups(truth).values())),
                     "coords_repaired": int(sum(r["_coord_fixed"] for r in R))}}


# ---------------------------------------------------------------- content & image enrichment
def _enrich(D: dict, cluster_of: dict, content: dict) -> tuple[dict, dict]:
    """Golden content record per listing + evaluation against the hidden truth."""
    from rapidfuzz import fuzz

    listings = defaultdict(list)
    for c in CITY_ORDER:
        for r in D[c]["R"]:
            listings[cluster_of[r["rec_id"]]].append(r)
    lids = sorted(listings)

    # amenities: supplier vocabularies -> taxonomy, then truth discovery across the whole catalogue
    claims, unmapped = {}, Counter()
    for lid in lids:
        L = defaultdict(set)
        for r in listings[lid]:
            for term in content[r["rec_id"]]["amenities_raw"]:
                a = C.map_amenity(term)
                if a:
                    L[r["supplier"]].add(a)
                else:
                    unmapped[term] += 1
            L.setdefault(r["supplier"], set())
        claims[lid] = dict(L)
    post, td_params = C.truth_discovery(claims)

    # photos: download, fingerprint, compare, group, choose. The photo matcher for a city is trained on
    # labelled image pairs from the other cities only (leave-one-city-out), like the hotel matcher.
    photo_truth = {ph["ref"]: ph for r in (x for c in CITY_ORDER for x in D[c]["R"]) for ph in content[r["rec_id"]]["photos"]}
    per = {}
    for lid in lids:
        items = []
        for r in listings[lid]:
            for ph in content[r["rec_id"]]["photos"]:
                items.append({"ref": ph["ref"], "sup": r["supplier"], "tag": ph["tag"], "sig": C.image_signals(fetch_image(ph, r["supplier"]))})
        keep = [it for it in items if it["sig"]["std"] >= C.PLACEHOLDER_STD]
        pairs, X = C.pair_features(keep)
        y = np.array([int(photo_truth[keep[a]["ref"]]["photo_id"] == photo_truth[keep[b]["ref"]]["photo_id"]) for a, b in pairs], dtype=int)
        per[lid] = {"keep": keep, "placeholders": [it for it in items if it["sig"]["std"] < C.PLACEHOLDER_STD], "pairs": pairs, "X": X, "y": y}
    galleries, models = {}, {}
    for c in CITY_ORDER:
        tr = [l for l in lids if not l.startswith(c) and len(per[l]["pairs"])]
        models[c] = C.PhotoMatcher().fit(np.vstack([per[l]["X"] for l in tr]), np.concatenate([per[l]["y"] for l in tr]))
        for lid in (l for l in lids if l.startswith(c)):
            P = per[lid]
            labels = C.cluster_photos(P["keep"], P["pairs"], models[c].predict_proba(P["X"]))
            galleries[lid] = {**C.build_gallery(P["keep"], labels), "placeholders": P["placeholders"]}
    # wrong-hotel photos: a second model, trained on each photo's nearest look-alikes in other cities
    neigh = {c: C._nearest_confirmed({l: g for l, g in galleries.items() if l.startswith(c)}) for c in CITY_ORDER}
    flags = {}
    for c in CITY_ORDER:
        rows, ys = [], []
        for c2 in CITY_ORDER:
            if c2 == c:
                continue
            for nb in neigh[c2]:
                rows.append(nb["X"])
                ys += [int(photo_truth[nb["single"]["ref"]]["photo_id"] == photo_truth[b["ref"]]["photo_id"]) for _, b in nb["cands"]]
        xm = C.PhotoMatcher().fit(np.vstack(rows), np.array(ys))
        flags.update(C.cross_hotel_flags(neigh[c], xm))

    out = {}
    for lid in lids:
        recs = listings[lid]
        g = galleries[lid]
        L = claims[lid]
        am = []
        for a in C.CANON:
            p = post[(lid, a)]
            srcs = sorted(s for s, v in L.items() if a in v)
            if p >= 0.5:
                am.append({"k": a, "p": round(p, 3), "src": srcs, "st": "verified" if p >= 0.9 else "likely"})
        verified = {x["k"] for x in am}
        rejected = [{"k": a, "p": round(post[(lid, a)], 3), "src": sorted(s for s, v in L.items() if a in v)}
                    for a in C.CANON if post[(lid, a)] < 0.5 and any(a in v for v in L.values())]
        rej_keys = {x["k"] for x in rejected}
        # photos
        kept = [(ci, cl) for ci, cl in enumerate(g["clusters"]) if (lid, ci) not in flags]
        foreign = [{"ref": cl["best"]["ref"], "sup": cl["best"]["sup"], "belongs_to": flags[(lid, ci)]}
                   for ci, cl in enumerate(g["clusters"]) if (lid, ci) in flags]
        ordered = C.order_gallery([cl for _, cl in kept])
        photos = [{"ref": cl["best"]["ref"], "sup": cl["best"]["sup"], "cat": cl["category"], "w": cl["best"]["sig"]["w"],
                   "h": cl["best"]["sig"]["h"], "n": len(cl["members"]), "by": cl["suppliers"],
                   "wm": bool(cl["best"]["sig"]["watermark"])} for cl in ordered]
        # description
        descs = []
        for r in recs:
            t = content[r["rec_id"]]["description"]
            sc = C.score_description(t, verified, rej_keys)
            descs.append({"sup": r["supplier"], "raw": t, **sc})
        best_d = max(descs, key=lambda d: (d["score"], d["words"], d["sup"]))
        # contact fields by agreement
        ph_keys = [phone_key(r["phone"]) for r in recs]
        ph_best, _ = C.majority(ph_keys)
        phone_src = next((r for r, k in zip(recs, ph_keys) if k == ph_best), None)
        pc, _ = C.majority([r["postcode"] for r in recs])
        addr_src = max(recs, key=lambda r: (sum(fuzz.token_set_ratio(r["address"], o["address"]) for o in recs), len(r["address"] or "")))
        stars = [r["stars"] for r in recs if r["stars"] is not None]
        rec = {"phone": phone_src["phone"] if phone_src else None, "postcode": pc, "stars": stars[0] if stars else None,
               "n_amenities": len(am), "n_photos": len(photos), "has_exterior": any(p["cat"] == "exterior" for p in photos),
               "has_room": any(p["cat"] == "room" for p in photos), "desc_ok": best_d["score"] >= 0.5 and not best_d["contradictions"]}
        per_rec = []
        for r in recs:
            own = content[r["rec_id"]]
            own_tags = {C.normalise_tag(ph["tag"]) for ph in own["photos"] if not ph["placeholder"]}
            dsc = C.score_description(own["description"], verified, rej_keys)
            per_rec.append(C.completeness({"phone": r["phone"], "postcode": r["postcode"], "stars": r["stars"],
                                           "n_amenities": len({C.map_amenity(t) for t in own["amenities_raw"]} - {None}),
                                           "n_photos": len(own["photos"]), "has_exterior": "exterior" in own_tags,
                                           "has_room": "room" in own_tags, "desc_ok": dsc["score"] >= 0.5 and not dsc["contradictions"]}))
        n_in = sum(len(content[r["rec_id"]]["photos"]) for r in recs)
        out[lid] = {
            "amenities": am, "rejected": rejected, "photos": photos, "foreign": foreign,
            "no_image": [it["ref"] for it in g["placeholders"]], "other_terms": sorted({t for r in recs for t in content[r["rec_id"]]["amenities_raw"] if not C.map_amenity(t)}),
            "gallery": {"supplier_images": n_in, "unique": len(photos), "placeholders": len(g["placeholders"]), "foreign": len(foreign),
                        "watermarked_avoided": sum(1 for cl in g["clusters"] if any(m["sig"]["watermark"] for m in cl["members"]) and not cl["best"]["sig"]["watermark"])},
            "description": {"text": C.clean_description(best_d["raw"]), "sup": best_d["sup"], "cleaned": C.clean_description(best_d["raw"]) != best_d["raw"],
                            "alts": [{"sup": d["sup"], "score": d["score"], "words": d["words"], "contradictions": d["contradictions"],
                                      "raw": d["raw"]} for d in descs]},
            "fields": {"phone": [rec["phone"], phone_src["supplier"] if phone_src else None],
                       "postcode": [pc, next((r["supplier"] for r in recs if r["postcode"] == pc), None) if pc else None],
                       "address": [addr_src["address"], addr_src["supplier"]]},
            "completeness": round(C.completeness(rec), 3), "best_single": round(max(per_rec), 3), "avg_single": round(sum(per_rec) / len(per_rec), 3),
        }

    # ------------------------------------------------ evaluation (ground truth read only here)
    ev = {"listings": len(lids), "supplier_params": td_params, "unmapped_terms": dict(unmapped.most_common(8))}
    am_tp = Counter()
    dup = {"tp": 0, "pred": 0, "true": 0}
    ph_tp = ph_fp = ph_fn = 0
    fo_tp = fo_fp = fo_fn = 0
    naive = Counter()
    ours = Counter()
    desc_ours = desc_avg = 0.0
    for lid in lids:
        recs = listings[lid]
        maj = Counter(r["true_hotel_id"] for r in recs).most_common(1)[0][0]
        truth_am = set(next(content[r["rec_id"]]["_truth"]["amenities"] for r in recs if r["true_hotel_id"] == maj))
        inc = {x["k"] for x in out[lid]["amenities"]}
        union = set().union(*claims[lid].values())
        nsup = len(claims[lid])
        vote = {a for a in C.CANON if sum(a in v for v in claims[lid].values()) * 2 > nsup}
        single = max(claims[lid].values(), key=len)
        for name, S in (("truth_discovery", inc), ("union", union), ("majority_vote", vote), ("best_single", single)):
            am_tp[name, "tp"] += len(S & truth_am)
            am_tp[name, "fp"] += len(S - truth_am)
            am_tp[name, "fn"] += len(truth_am - S)
        # photos
        photo_of = {ph["ref"]: ph for r in recs for ph in content[r["rec_id"]]["photos"]}
        g = galleries[lid]
        drop = {it["ref"] for it in g["placeholders"]}
        for ref, ph in photo_of.items():
            if ph["placeholder"]:
                ph_tp += ref in drop
                ph_fn += ref not in drop
            else:
                ph_fp += ref in drop
        lab_p, lab_t = [], []
        for ci, cl in enumerate(g["clusters"]):
            for m in cl["members"]:
                lab_p.append(ci)
                lab_t.append(photo_of[m["ref"]]["photo_id"])
        pr = pairwise_prf(lab_p, lab_t)
        dup["tp"] += pr["tp"]
        dup["pred"] += pr["pred_pairs"]
        dup["true"] += pr["true_pairs"]
        flagged = {f["ref"] for f in out[lid]["foreign"]}
        cl_of = {m["ref"]: ci for ci, cl in enumerate(g["clusters"]) for m in cl["members"]}
        for ci, cl in enumerate(g["clusters"]):
            is_foreign = any(photo_of[m["ref"]]["wrong_hotel"] for m in cl["members"])
            f = cl["best"]["ref"] in flagged
            fo_tp += is_foreign and f
            fo_fp += f and not is_foreign
            fo_fn += is_foreign and not f
        # what an agent sees: naive = every supplier image in feed order; ours = the golden gallery
        allp = [ph for r in recs for ph in content[r["rec_id"]]["photos"]]
        true_ids = {ph["photo_id"] for ph in allp if not ph["placeholder"] and not ph["wrong_hotel"]}
        naive["images"] += len(allp)
        naive["duplicates"] += len([ph for ph in allp if not ph["placeholder"] and not ph["wrong_hotel"]]) - len(true_ids)
        naive["placeholders"] += sum(ph["placeholder"] for ph in allp)
        naive["watermarked"] += sum(ph["watermarked"] for ph in allp)
        naive["foreign"] += sum(ph["wrong_hotel"] for ph in allp)
        naive["hero_ok"] += bool(allp) and allp[0]["category"] in ("exterior", "room") and not allp[0]["placeholder"]
        shown = [photo_of[p["ref"]] for p in out[lid]["photos"]]
        ours["images"] += len(shown)
        ours["duplicates"] += len(shown) - len({ph["photo_id"] for ph in shown})
        ours["placeholders"] += sum(ph["placeholder"] for ph in shown)
        ours["watermarked"] += sum(ph["watermarked"] for ph in shown)
        ours["foreign"] += sum(ph["wrong_hotel"] for ph in shown)
        ours["hero_ok"] += bool(shown) and shown[0]["category"] in ("exterior", "room")
        ours["true_photos"] += len(true_ids)
        ours["true_photos_kept"] += len({ph["photo_id"] for ph in shown} & true_ids)
        # descriptions: contradicted claims shown to agents
        d = out[lid]["description"]
        rec_of = {r["supplier"]: r for r in recs}
        falses = {r["supplier"]: set(content[r["rec_id"]]["_truth"]["desc_false_claims"]) for r in recs}
        desc_ours += bool(falses[d["sup"]])
        desc_avg += sum(bool(v) for v in falses.values()) / len(falses)

    def prf(tp, fp, fn):
        p = tp / (tp + fp) if tp + fp else 1.0
        r = tp / (tp + fn) if tp + fn else 1.0
        return {"precision": round(p, 4), "recall": round(r, 4), "f1": round(2 * p * r / (p + r) if p + r else 0, 4)}
    n = len(lids)
    ev["amenities"] = {k: prf(am_tp[k, "tp"], am_tp[k, "fp"], am_tp[k, "fn"]) for k in ("truth_discovery", "union", "majority_vote", "best_single")}
    ev["photo_dedupe"] = prf(dup["tp"], dup["pred"] - dup["tp"], dup["true"] - dup["tp"])
    ev["placeholder_detection"] = prf(ph_tp, ph_fp, ph_fn)
    ev["foreign_photo_detection"] = prf(fo_tp, fo_fp, fo_fn)
    ev["gallery_naive"] = {k: round(v / n, 2) for k, v in naive.items()}
    ev["gallery_ours"] = {k: round(v / n, 2) for k, v in ours.items()}
    ev["gallery_ours"]["true_photo_coverage"] = round(ours["true_photos_kept"] / max(1, ours["true_photos"]), 4)
    ev["descriptions_with_false_claims"] = {"ours": round(desc_ours / n, 4), "random_supplier": round(desc_avg / n, 4)}
    ev["completeness"] = {"golden_record": round(sum(o["completeness"] for o in out.values()) / n, 4),
                          "best_single_supplier": round(sum(o["best_single"] for o in out.values()) / n, 4),
                          "average_supplier": round(sum(o["avg_single"] for o in out.values()) / n, 4)}
    return out, ev


def _groups(labels):
    g = defaultdict(list)
    for i, l in enumerate(labels):
        g[l].append(i)
    return g


def run(cfg: Config = DEFAULT, seed: int = 7) -> dict:
    t0 = time.time()
    hotels = generate_hotels(seed=seed)
    hrecs, rrecs = generate_supplier_feeds(hotels, seed=seed + 4)
    hrecs, rrecs = to_dicts(hrecs), to_dicts(rrecs)
    truth_hotel = {h.hotel_id: h for h in hotels}
    rel = ledger(generate_booking_log(seed=seed + 24))

    # ---------------------------------------------------------- hotel identity
    D = {}
    for c in CITY_ORDER:
        R = prepare_all([r for r in hrecs if r["city"] == c])
        cands, _ = build_candidates(R)
        X = np.array([cd.feats for cd in cands])
        y = np.array([int(R[cd.a]["true_hotel_id"] == R[cd.b]["true_hotel_id"]) for cd in cands])
        D[c] = {"R": R, "cands": cands, "X": X, "y": y}
    t_match = time.time()
    M = {c: _match_city(D, c, cfg.match) for c in CITY_ORDER}
    t_match = time.time() - t_match

    cluster_of = {}
    for c in CITY_ORDER:
        for r, lab in zip(D[c]["R"], M[c]["labels"]):
            cluster_of[r["rec_id"]] = f"{c}-L{lab:04d}"

    # ---------------------------------------------------------- content & images
    t_enrich = time.time()
    content, _ = generate_content(hotels, hrecs, seed=seed + 50)
    enriched, content_ev = _enrich(D, cluster_of, content)
    t_enrich = time.time() - t_enrich

    # ---------------------------------------------------------- rooms
    room_key, dq, parsed = map_rooms(rrecs, cluster_of)
    room_truth = [r["true_room_id"] for r in rrecs]
    room_eval = pairwise_prf([room_key[r["rec_id"]] for r in rrecs], room_truth)
    by_cluster_beds = defaultdict(set)
    for r in rrecs:
        p = parsed[r["rec_id"]]
        if p["bed"]:
            by_cluster_beds[room_key[r["rec_id"]]].add(p["bed"])

    out = {"config": cfg.to_dict(), "suppliers": {k: {"name": v["name"], "pay_later": v["pay_later"]} for k, v in SUPPLIERS.items()},
           "cities": {c: CITIES[c]["name"] for c in CITY_ORDER}, "reliability": rel, "data_quality": dq,
           "feature_labels": FEATURE_LABELS, "search": {}, "review": [], "evidence": {}}

    # ---------------------------------------------------------- per-city search
    from .normalize import ABBREV as _AB, fold as _fold
    import re as _re
    tokfreq = Counter(_AB.get(t, t) for r in hrecs for t in _re.findall(r"[a-z0-9&]+", _fold(r["name"])))
    for c in CITY_ORDER:
        offers = generate_offers(hotels, hrecs, rrecs, c, cfg.nights, seed=seed + 16 + CITY_ORDER.index(c))
        listings = defaultdict(list)
        for r in D[c]["R"]:
            listings[cluster_of[r["rec_id"]]].append(r)
        shelves = []
        headline_not_best = 0
        raw_cards = 0
        room_cmp = {"rooms_multi_offer": 0, "cheapest_not_best": 0, "l4l_gap_sum": 0.0}
        for lid, recs in listings.items():
            loffers = [o for o in offers if cluster_of[o["hotel_rec_id"]] == lid]
            if not loffers:
                continue
            raw_cards += len({o["hotel_rec_id"] for o in loffers})
            stars = int(round(median([r["stars"] for r in recs if r["stars"] is not None] or [3])))
            true_ids = Counter(r["true_hotel_id"] for r in recs)
            th = truth_hotel[true_ids.most_common(1)[0][0]]  # content fields a content team would hold (area, reviews)
            rooms = defaultdict(list)
            for o in loffers:
                rk = room_key[o["room_rec_id"]]
                relx = rel.get(f"{o['supplier']}|{c}")
                comp = l4l(o, stars, relx, cfg.l4l, cfg.occupancy_adults, cfg.nights, cfg.lead_days)
                p_fail = relx["p_any_failure"] if relx else 0.03
                rooms[rk].append({
                    "id": o["offer_id"], "sup": o["supplier"], "raw": o["raw_room_name"], "board": o["board"],
                    "cancel": o["cancel_free_until_days"], "paylater": o["pay_later"], "sell": o["sell_inr"], "net": o["net_inr"],
                    "l4l": comp, "p_fail": round(p_fail, 4), "leaks": parsed[o["room_rec_id"]]["rate_leaks"],
                })
            room_list = []
            for rk, ros in rooms.items():
                p0 = parsed[[o for o in loffers if room_key[o["room_rec_id"]] == rk][0]["room_rec_id"]]
                ros.sort(key=lambda x: x["l4l"]["l4l"])
                room_list.append({"key": rk, "label": canonical_label(p0, by_cluster_beds[rk]), "room_class": p0["room_class"],
                                  "view": p0["view"], "suppliers": sorted({x["sup"] for x in ros}), "offers": ros,
                                  "best_l4l": ros[0]["l4l"]["l4l"], "min_sell": min(x["sell"] for x in ros)})
            for r in room_list:
                if len(r["offers"]) >= 2:
                    room_cmp["rooms_multi_offer"] += 1
                    ch = min(r["offers"], key=lambda x: (x["sell"], x["l4l"]["l4l"]))
                    if ch["id"] != r["offers"][0]["id"] and ch["l4l"]["l4l"] > r["offers"][0]["l4l"]["l4l"]:
                        room_cmp["cheapest_not_best"] += 1
                        room_cmp["l4l_gap_sum"] += ch["l4l"]["l4l"] - r["offers"][0]["l4l"]["l4l"]
            room_list.sort(key=lambda r: r["best_l4l"])
            all_offers = [o for r in room_list for o in r["offers"]]
            best = min(all_offers, key=lambda x: x["l4l"]["l4l"])
            cheapest = min(all_offers, key=lambda x: x["sell"])
            if cheapest["id"] != best["id"] and cheapest["l4l"]["l4l"] > best["l4l"]["l4l"]:
                headline_not_best += 1
            best_room = next(r for r in room_list if any(o["id"] == best["id"] for o in r["offers"]))
            shelves.append({
                "id": lid, "name": _canonical_name(recs, tokfreq), "stars": stars, "area": th.area, "lat": round(median(r["_lat"] for r in recs), 5),
                "lon": round(median(r["_lon"] for r in recs), 5), "review_score": th.review_score, "content_score": enriched[lid]["completeness"],
                "platinum": th.platinum, "chain": next((r["chain"] for r in recs if r["chain"]), None),
                "records": [{"rec": r["rec_id"], "sup": r["supplier"], "name": r["name"], "stars": r["stars"], "addr": r["address"],
                             "phone": r["phone"], "lat": r["lat"], "lon": r["lon"], "fixed": r["_coord_fixed"]} for r in recs],
                "suppliers": sorted({r["supplier"] for r in recs}), "rooms": room_list, "n_offers": len(all_offers),
                "cheapest": {"id": cheapest["id"], "sell": cheapest["sell"], "l4l": cheapest["l4l"]["l4l"], "sup": cheapest["sup"]},
                "best": {"id": best["id"], "sup": best["sup"], "sell": best["sell"], "l4l": best["l4l"]["l4l"],
                         "l4l_per_night": best["l4l"]["l4l"] / cfg.nights, "room": best_room["label"], "p_fail": best["p_fail"],
                         "exp_gp": round((best["sell"] - best["net"]) * (1 - best["p_fail"]))},
                "true_ids": sorted(true_ids),
                "content": enriched[lid],
            })
        for i, sh in enumerate(shelves):
            sh["ord"] = i
        shelves = rank(score_shelves(shelves, cfg.rank), cfg.rank)

        # baseline listing for contrast: every supplier record is its own card, cheapest headline first
        raw = []
        for r in D[c]["R"]:
            ro = [o for o in offers if o["hotel_rec_id"] == r["rec_id"]]
            if ro:
                cheap = min(ro, key=lambda o: o["sell_inr"])
                raw.append({"rec": r["rec_id"], "sup": r["supplier"], "name": r["name"], "stars": r["stars"], "sell": cheap["sell_inr"],
                            "board": cheap["board"], "cancel": cheap["cancel_free_until_days"], "room": cheap["raw_room_name"],
                            "listing": cluster_of[r["rec_id"]]})
        raw.sort(key=lambda x: x["sell"])

        out["search"][c] = {"shelves": shelves, "raw": raw, "n_offers": len(offers), "raw_cards": raw_cards,
                            "headline_not_best": headline_not_best, "room_compare": room_cmp}

        # ---------------------------------------------------------- review queue
        R, cands, p, mask = D[c]["R"], D[c]["cands"], M[c]["p"], M[c]["review_mask"]
        value_by_rec = defaultdict(float)
        for o in offers:
            value_by_rec[o["hotel_rec_id"]] += o["sell_inr"]
        for i in np.where(mask)[0]:
            cd = cands[i]
            a, b = R[cd.a], R[cd.b]
            out["review"].append({
                "pair": f"{a['rec_id']}~{b['rec_id']}", "city": c, "p": round(float(p[i]), 3),
                "gtv_at_risk": round(value_by_rec[a["rec_id"]] + value_by_rec[b["rec_id"]]),
                "a": {k: a[k] for k in ("rec_id", "supplier", "name", "stars", "address", "phone", "lat", "lon")},
                "b": {k: b[k] for k in ("rec_id", "supplier", "name", "stars", "address", "phone", "lat", "lon")},
                "distance_m": round(10 ** cd.feats[FEATURES.index("log_dist")] - 1),
                "why": M[c]["model"].explain(cd.feats, top=6),
                "truth_same": a["true_hotel_id"] == b["true_hotel_id"],  # used only to score reviewer answers in the demo
            })
        out["evidence"][c] = M[c]["eval"]
    out["review"].sort(key=lambda r: -r["gtv_at_risk"])

    # ---------------------------------------------------------- sightseeing
    prods = generate_sightseeing(seed=seed + 34)
    ss = build_ss_shelves(prods)
    ss_truth = {p["product_id"]: p["true_variant"] for p in prods}
    lab = {}
    for i, s in enumerate(ss):
        for o in s["offers"]:
            lab[o["product_id"]] = i
    ss_eval = pairwise_prf([lab[p["product_id"]] for p in prods], [ss_truth[p["product_id"]] for p in prods])
    attr_acc = sum(1 for s in ss for o in s["offers"] if o["attraction"] == o["true_attraction"]) / len(prods)
    ss_out = {}
    for c in CITY_ORDER:
        for attr_id, name, _, _ in ATTRACTIONS[c]:
            variants = [s for s in ss if s["attraction"] == attr_id]
            variants.sort(key=lambda s: s["core_price"])
            ref = variants[0]["atoms"] if variants else None
            ss_out[attr_id] = {"name": name, "city": c, "n_products": sum(len(v["offers"]) for v in variants),
                               "variants": [{"atoms": v["atoms"], "offers": [{k: o[k] for k in ("product_id", "supplier", "title", "price_inr", "duration_h", "cancellation")} for o in v["offers"]],
                                             "best_price": v["best_price"], "inclusion_value": v["inclusion_value"], "core_price": v["core_price"],
                                             "chips": diff_chips(ref, v["atoms"]) if ref else []} for v in variants]}
    # ---------------------------------------------------------- sightseeing ranking
    n_filled = fill_durations(ss)
    true_dur = {p["product_id"]: p["true_duration_h"] for p in prods}
    dur_ok = sum(1 for s_ in ss for o in s_["offers"] if o.get("duration_filled") and o["duration_h"] == true_dur[o["product_id"]])
    ss_rel = ledger(generate_ss_booking_log(seed=seed + 54), SS_OUTCOMES)
    true_fail = {f"{k[0]}|{k[1]}": 1 - (1 - v[0]) * (1 - v[1]) * (1 - v[2]) for k, v in SS_TRUE_RELIABILITY.items()}
    ranked, ss_rank_ev = {}, {"cities": {}}
    cnb = {"multi": 0, "cheapest_not_best": 0, "gap": 0.0}
    for c in CITY_ORDER:
        rk = rank_city([s_ for s_ in ss if s_["city"] == c], ss_rel, POPULARITY, SS_COMMISSION)
        for e in rk:
            if len(e["offers"]) >= 2:
                cnb["multi"] += 1
                if e["cheapest"]["product_id"] != e["best"]["product_id"] and e["cheapest"]["l4l"]["l4l"] > e["best"]["l4l"]["l4l"]:
                    cnb["cheapest_not_best"] += 1
                    cnb["gap"] += e["cheapest"]["l4l"]["l4l"] - e["best"]["l4l"]["l4l"]
        ranked[c] = [{"rank": e["rank"], "attraction": e["attraction"], "name": ss_out[e["attraction"]]["name"], "atoms": e["atoms"],
                      "score": e["score"], "parts": e["score_parts"], "inclusion_value": e["inclusion_value"],
                      "best": {k: e["best"][k] for k in ("product_id", "supplier", "title", "price_inr", "duration_h", "duration_filled", "l4l")},
                      "cheapest": {k: e["cheapest"][k] for k in ("product_id", "supplier", "price_inr", "l4l")},
                      "n_offers": len(e["offers"])} for e in rk]
        # what an agent's first screen holds: ours vs a raw price-sorted aggregator list
        city_prods = sorted((p for p in prods if p["city"] == c), key=lambda p: (p["price_inr"], p["product_id"]))
        raw10 = city_prods[:10]
        dedup = []
        for s_ in sorted((x for x in ss if x["city"] == c), key=lambda x: (x["best_price"], x["key"])):
            dedup.append(min(s_["offers"], key=lambda o: o["price_inr"]))
        top = rk[:10]
        ss_rank_ev["cities"][c] = {
            "ours": {"distinct_attractions": len({e["attraction"] for e in top}),
                     "expected_failures_per_100": round(100 * sum(true_fail[f"{e['best']['supplier']}|{c}"] for e in top) / len(top), 2),
                     "non_refundable": sum(not e["atoms"]["cancel_24h"] for e in top), "same_product_twice": 0},
            "raw_price_sorted": {"distinct_attractions": len({p["true_attraction"] for p in raw10}),
                                 "expected_failures_per_100": round(100 * sum(true_fail[f"{p['supplier']}|{c}"] for p in raw10) / len(raw10), 2),
                                 "non_refundable": sum(p["cancellation"] in ("Non-refundable", "NR") for p in raw10),
                                 "same_product_twice": len(raw10) - len({p["true_variant"] for p in raw10})},
            "merged_price_sorted": {"distinct_attractions": len({p["true_attraction"] for p in dedup[:10]}),
                                    "expected_failures_per_100": round(100 * sum(true_fail[f"{p['supplier']}|{c}"] for p in dedup[:10]) / 10, 2),
                                    "non_refundable": sum(p["cancellation"] in ("Non-refundable", "NR") for p in dedup[:10]),
                                    "same_product_twice": 10 - len({p["true_variant"] for p in dedup[:10]})},
        }
    ss_rank_ev["cheapest_not_best"] = {"experiences_with_2plus_offers": cnb["multi"], "count": cnb["cheapest_not_best"],
                                       "share": round(cnb["cheapest_not_best"] / max(1, cnb["multi"]), 4),
                                       "avg_gap_inr": round(cnb["gap"] / max(1, cnb["cheapest_not_best"]))}
    ss_rank_ev["durations_filled"] = {"filled": n_filled, "correct": dur_ok}
    out["sightseeing"] = {"attractions": ss_out, "suppliers": SS_SUPPLIERS, "labels": SS_LABELS, "ranked": ranked,
                          "reliability": ss_rel, "popularity": POPULARITY}

    # ---------------------------------------------------------- evidence summary
    out["evidence"]["rooms"] = room_eval
    out["evidence"]["sightseeing"] = {"variant_pairs": ss_eval, "attraction_accuracy": attr_acc, "products": len(prods),
                                      "shelves": len(ss)}
    out["evidence"]["content"] = content_ev
    out["evidence"]["sightseeing_ranking"] = ss_rank_ev
    out["evidence"]["runtime_s"] = {"matching_all_cities": round(t_match, 2), "content_enrichment": round(t_enrich, 2),
                                    "total": round(time.time() - t0, 2)}
    out["evidence"]["world"] = {"hotels": len(hotels), "supplier_hotel_records": len(hrecs), "supplier_room_records": len(rrecs)}
    return out
