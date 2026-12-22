"""Run the full pipeline and write web/data.js, web/gallery.js and data/evidence.json."""
import base64, io, json, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PIL import Image
from trueshelf.pipeline import CITY_ORDER, run
from trueshelf.synth.content import fetch_image, generate_content
from trueshelf.synth.suppliers import generate_supplier_feeds, to_dicts
from trueshelf.synth.world import generate_hotels

SHOWCASE_PER_CITY = 10  # hotels whose real supplier images (before and after) are shipped as thumbnails


def _jpeg(a, size, q):
    buf = io.BytesIO()
    Image.fromarray(a).resize(size, Image.BILINEAR).save(buf, "JPEG", quality=q)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def build_gallery(out, seed=7):
    """Thumbnails of every supplier image (before) and of each chosen best version (after), for the
    top hotels of each city. The pipeline itself only keeps fingerprints, not pixels."""
    hotels = generate_hotels(seed=seed)
    hrecs, _ = generate_supplier_feeds(hotels, seed=seed + 4)
    content, _ = generate_content(hotels, to_dicts(hrecs), seed=seed + 50)
    sup_of = {r.rec_id: r.supplier for r in hrecs}
    g = {}
    for c in CITY_ORDER:
        for sh in out["search"][c]["shelves"][:SHOWCASE_PER_CITY]:
            raw, best = [], {}
            keep = {p["ref"] for p in sh["content"]["photos"]}
            for rec in sh["records"]:
                sup = sup_of[rec["rec"]]
                for ph in content[rec["rec"]]["photos"]:
                    a = fetch_image(ph, sup)
                    raw.append({"ref": ph["ref"], "sup": sup, "tag": ph["tag"], "w": a.shape[1], "h": a.shape[0], "src": _jpeg(a, (64, 48), 60)})
                    if ph["ref"] in keep:
                        best[ph["ref"]] = _jpeg(a, (160, 120), 72)
            g[sh["id"]] = {"raw": raw, "best": best}
    return g


def main():
    out = run()
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "evidence.json").write_text(json.dumps(out["evidence"], indent=2, default=float))
    js = "window.TS_DATA = " + json.dumps(out, separators=(",", ":"), default=float) + ";\n"
    (ROOT / "web" / "data.js").write_text(js)
    gal = "window.TS_GALLERY = " + json.dumps(build_gallery(out), separators=(",", ":")) + ";\n"
    (ROOT / "web" / "gallery.js").write_text(gal)
    print(f"wrote web/data.js ({len(js)/1e6:.2f} MB), web/gallery.js ({len(gal)/1e6:.2f} MB)")
    ev = out["evidence"]
    for c in ("DXB", "BKK", "PAR"):
        e = ev[c]
        print(c, "auto F1 %.4f (P %.4f R %.4f) | +review F1 %.4f | baseline F1 %.4f | review pairs %d | listings %s | headline!=best %d/%d" % (
            e["auto"]["f1"], e["auto"]["precision"], e["auto"]["recall"], e["with_review"]["f1"], e["baseline"]["f1"],
            e["review_pairs"], e["listings"], out["search"][c]["headline_not_best"], len(out["search"][c]["shelves"])))
    for c in ("DXB", "BKK", "PAR"):
        rc = out["search"][c]["room_compare"]
        print(c, "rooms with >=2 offers", rc["rooms_multi_offer"], "cheapest-not-best", rc["cheapest_not_best"],
              "%.1f%%" % (100 * rc["cheapest_not_best"] / rc["rooms_multi_offer"]), "avg gap INR %.0f" % (rc["l4l_gap_sum"] / max(1, rc["cheapest_not_best"])))
    print("rooms", {k: round(v, 4) if isinstance(v, float) else v for k, v in ev["rooms"].items()})
    print("sightseeing", ev["sightseeing"])
    ce = ev["content"]
    for k in ("amenities", "photo_dedupe", "placeholder_detection", "foreign_photo_detection", "gallery_naive", "gallery_ours",
              "descriptions_with_false_claims", "completeness"):
        print("content", k, ce[k])
    print("ss ranking", json.dumps(ev["sightseeing_ranking"]))
    print("runtime", ev["runtime_s"])


if __name__ == "__main__":
    main()
