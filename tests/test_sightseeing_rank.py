"""Sightseeing ranking: like-for-like cost, duration fill, diversity."""
from trueshelf.sightseeing import SSRankParams, fill_durations, rank_city, ss_l4l

ATOMS = {"access": "general", "transfer": "none", "meal": "none", "guide": "none", "private": False, "cancel_24h": True}
REL = {"GOOD|DXB": {"p_any_failure": 0.01}, "BAD|DXB": {"p_any_failure": 0.12}}


def offer(pid, sup, price, cancel=True, dur=2.0):
    return {"product_id": pid, "supplier": sup, "price_inr": price, "title": pid, "duration_h": dur, "cancellation": "",
            "atoms": {**ATOMS, "cancel_24h": cancel}}


def test_components_sum_to_like_for_like():
    c = ss_l4l(offer("a", "BAD", 3000, cancel=False), 650, REL["BAD|DXB"])
    assert c["l4l"] == round(sum(c["parts"].values()))


def test_non_refundable_and_unreliable_cost_more():
    base = ss_l4l(offer("a", "GOOD", 3000), 0, REL["GOOD|DXB"])["l4l"]
    assert ss_l4l(offer("a", "GOOD", 3000, cancel=False), 0, REL["GOOD|DXB"])["l4l"] > base
    assert ss_l4l(offer("a", "BAD", 3000), 0, REL["BAD|DXB"])["l4l"] > base


def test_cheapest_sticker_can_lose_to_a_reliable_supplier():
    shelf = {"key": "k", "attraction": "x", "city": "DXB", "atoms": ATOMS, "inclusion_value": 0,
             "offers": [offer("cheap", "BAD", 2950), offer("good", "GOOD", 3000)]}
    r = rank_city([shelf], REL, {"x": 1.0}, {"GOOD": 0.12, "BAD": 0.18})
    assert r[0]["cheapest"]["product_id"] == "cheap" and r[0]["best"]["product_id"] == "good"


def test_missing_duration_is_taken_from_identical_products():
    shelf = {"offers": [offer("a", "GOOD", 1, dur=3.0), offer("b", "BAD", 1, dur=None)]}
    assert fill_durations([shelf]) == 1
    assert shelf["offers"][1]["duration_h"] == 3.0 and shelf["offers"][1]["duration_filled"]


def test_first_screen_is_not_one_attraction_repeated():
    shelves = []
    for i in range(4):  # four slightly different variants of a cheap, popular attraction
        shelves.append({"key": f"a{i}", "attraction": "a", "city": "DXB", "atoms": {**ATOMS, "meal": ["none", "snacks", "lunch", "dinner"][i]},
                        "inclusion_value": 0, "offers": [offer(f"a{i}", "GOOD", 1000 + 10 * i)]})
    shelves.append({"key": "b", "attraction": "b", "city": "DXB", "atoms": ATOMS, "inclusion_value": 0, "offers": [offer("b", "GOOD", 1300)]})
    r = rank_city(shelves, REL, {"a": 1.0, "b": 0.9}, {"GOOD": 0.12})

    class NoDiversity(SSRankParams):
        same_attraction_penalty = 0.0
    r0 = rank_city(shelves, REL, {"a": 1.0, "b": 0.9}, {"GOOD": 0.12}, NoDiversity)
    pos = [e["attraction"] for e in r].index("b")
    assert pos <= 2 and pos < [e["attraction"] for e in r0].index("b")
