"""Content & image enrichment: vocabulary mapping, truth discovery, photo matching, descriptions."""
import numpy as np

from trueshelf import content as C
from trueshelf.synth.content import PROFILE, VOCAB, render_master, supplier_version


def test_every_supplier_vocabulary_maps_to_the_right_amenity():
    for sup, vocab in VOCAB.items():
        for canon, term in vocab.items():
            assert C.map_amenity(term) == canon, (sup, term)


def test_unknown_services_are_not_forced_into_the_taxonomy():
    assert C.map_amenity("Luggage storage") is None
    assert C.map_amenity("Butler service") is None


def test_room_service_is_not_mistaken_for_a_front_desk():
    assert C.map_amenity("24-hour room service") == "room_service"
    assert C.map_amenity("Reception 24 hours") == "front_desk_24h"


def test_truth_discovery_learns_which_supplier_makes_false_claims():
    rng = np.random.default_rng(0)
    listings = {}
    for i in range(300):
        truth = {a for a in C.CANON if rng.random() < 0.4}
        L = {}
        for sup, (sens, false) in {"GOOD": (0.9, 0.005), "OK": (0.7, 0.01), "LIAR": (0.8, 0.25)}.items():
            L[sup] = {a for a in C.CANON if (a in truth and rng.random() < sens) or (a not in truth and rng.random() < false)}
        listings[f"L{i}"] = L
    post, params = C.truth_discovery(listings)
    assert params["false_claim_rate"]["LIAR"] > 5 * params["false_claim_rate"]["GOOD"]
    # a claim made only by the liar is not believed; the same claim from the good supplier alone is
    only_liar = [(l, a) for l, L in listings.items() for a in C.CANON if L["LIAR"] == L["LIAR"] | {a} and a in L["LIAR"] and a not in L["GOOD"] | L["OK"]]
    assert only_liar and np.mean([post[k] for k in only_liar]) < 0.5


def _items(seed_pairs):
    out = []
    for k, (cat, master_seed, sup, item_seed) in enumerate(seed_pairs):
        a = supplier_version(render_master(cat, master_seed), sup, item_seed)
        out.append({"ref": f"r{k}", "sup": sup, "tag": None, "sig": C.image_signals(a)})
    return out


def test_copies_of_one_photo_look_alike_and_different_photos_do_not():
    items = _items([("room", 11, "ATL", 1), ("room", 11, "MER", 2), ("room", 11, "BLU", 3), ("room", 99, "SAH", 4)])
    pairs, X = C.pair_features(items)
    corr = {p: 1 - x[0] for p, x in zip(pairs, X)}
    assert min(corr[(0, 1)], corr[(0, 2)], corr[(1, 2)]) > corr[(0, 3)]


def test_one_supplier_never_contributes_two_copies_to_one_photo():
    items = [{"ref": "a", "sup": "ATL"}, {"ref": "b", "sup": "ATL"}, {"ref": "c", "sup": "MER"}]
    labels = C.cluster_photos(items, [(0, 1), (0, 2), (1, 2)], np.array([0.99, 0.95, 0.9]))
    assert labels[0] != labels[1]


def test_best_copy_avoids_the_watermark_and_the_thumbnail():
    items = _items([("pool", 5, "MER", 1), ("pool", 5, "BLU", 2), ("pool", 5, "ATL", 3)])
    g = C.build_gallery(items, [0, 0, 0])
    best = g["clusters"][0]["best"]
    assert best["sup"] == "ATL" and not best["sig"]["watermark"]
    assert PROFILE["ATL"]["size"][0] * PROFILE["ATL"]["size"][1] == best["sig"]["area"]


def test_watermark_detector_fires_on_watermarked_copies_only():
    for s in range(20):
        wm = C.image_signals(supplier_version(render_master("exterior", s), "BLU", s))
        clean = C.image_signals(supplier_version(render_master("exterior", s), "ATL", s))
        assert wm["watermark"] and not clean["watermark"]


def test_gallery_leads_with_the_building_then_varies_categories():
    def cl(cat, area=100):
        return {"category": cat, "suppliers": ["ATL"], "watermark_only": False, "best": {"sig": {"area": area}}}
    order = C.order_gallery([cl("room"), cl("room"), cl("bathroom"), cl("exterior"), cl(None), cl("pool")])
    assert [c["category"] for c in order][:4] == ["exterior", "room", "pool", "bathroom"]
    assert order[-1]["category"] is None


def test_description_cleaning_and_contradictions():
    assert C.clean_description("<p><b>Hotel X</b> - newly renovated!</p>") == "Hotel X - newly renovated!"
    assert C.clean_description("HOTEL X IN DEIRA. 3 STAR.") == "Hotel x in deira. 3 star."
    s = C.score_description("<p>Enjoy our swimming pool and spa.</p>", verified={"spa"}, rejected={"pool"})
    assert s["contradictions"] == ["pool"]
    ok = C.score_description("A quiet hotel with a spa, a restaurant and a bar, close to the creek and the old souk, "
                             "with family rooms and a small garden for guests to relax in after a day out.", {"spa", "restaurant", "bar"}, set())
    assert ok["score"] > s["score"]


def test_running_text_does_not_trigger_code_words():
    assert "restaurant" not in C.mentioned_amenities("Rooms designed for rest, for business and leisure alike.")
    assert "business_centre" not in C.mentioned_amenities("Rooms designed for rest, for business and leisure alike.")
