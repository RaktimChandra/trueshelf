# TrueShelf: technical report

**TBO VoyageHack 4.0 · Multi-Supplier Optimization · team vortexxx** (Raktim Chandra, Nipun Dewangan, Pronov Mazumdar)
Round 2 prototype submission, v2.0 · Code: https://github.com/RaktimChandra/trueshelf · Proof page: https://raktimchandra.github.io/trueshelf/

## 1. Problem and objective

TBO integrates hotel and sightseeing inventory from many suppliers. Each supplier names, prices, packages, describes and
photographs the same product differently. The brief asks for: duplicate detection and consolidation (hotels and
experiences), keeping meaningful differences between experiences, room-type mapping, content and image enrichment,
comparison on price, availability, cancellation, payment terms and supplier reliability, and listing-page ranking for
both hotels and sightseeing, with the goal of better discoverability, price competitiveness and conversion.

TrueShelf is one pipeline from supplier feeds to an agent-facing shelf: **identity → golden content → like-for-like price → ranking**,
with a review desk for uncertain mappings and a supplier reliability ledger built from booking outcomes.

## 2. Data and evaluation protocol

TBO feeds are not available to teams, so `trueshelf/synth/` generates a world with known truth: 580 hotels in Dubai,
Bangkok and Paris; 5 hotel suppliers producing 1,657 hotel records, 6,230 room records and 10,880 images; 3 sightseeing
suppliers with 184 products for 15 attractions; booking-outcome logs for every supplier × city. It reproduces observed
failure modes: transliteration (Qasr/Kasr), abbreviations (HTL, STES), city suffixes, typos, swapped coordinates,
sister properties 80–250 m apart, rate-plan words inside room names, inconsistent amenity vocabularies, stale amenity
claims, HTML/ALL CAPS descriptions, resized/cropped/recoloured/watermarked copies of the same photo, "no image" tiles,
photos mapped to the wrong hotel, and missing durations.

Ground truth is read only by `metrics.py` and evaluation code. Every learned model is evaluated **leave-one-city-out**:
the model that scores a city was trained only on the other two cities. Seeds are fixed and a test runs the whole
pipeline twice and requires identical output.

## 3. Methods

**Hotel identity** (`normalize.py`, `hotel_match.py`). Deterministic cleaning, blocking by map cell and rare name words
(blocking recall ≥ 99.5%), 23 pair signals (name similarity in several forms, distance, phone and address agreement,
type-word conflicts, star gap…), calibrated gradient boosting, and greedy clustering under the constraint that one
supplier never lists one building twice. Pairs between 0.30 and 0.90 go to the Review Desk ordered by booking value at risk.

**Rooms** (`room_map.py`). A grammar reads class, bed, view and balcony across supplier styles and strips rate-plan
words. Any name it cannot fully read is isolated rather than merged (fail-safe).

**Sightseeing identity** (`sightseeing.py`). Attraction resolution against a master list with aliases, then
"experience atoms": access, transfer, meal, guide, private/shared, free cancellation. Identical atoms merge; different
atoms stay separate with plain-language difference chips.

**Golden content** (`content.py`, new). For each consolidated hotel:

* *Amenities.* Five vocabularies are mapped to a 22-item taxonomy; unknown terms are kept as "other services". Whether
  a hotel really has an amenity is estimated by **truth discovery** (Dawid-Skene EM over all hotel × amenity items):
  each supplier gets a sensitivity and a false-claim rate learned from agreement across the catalogue, without labels.
  Posterior ≥ 0.9 is "verified", 0.5–0.9 "likely", below 0.5 not shown (with its sources).
* *Photos.* Every image is fetched as pixels. Flat images are "no image" tiles. Each image gets a difference hash, a
  DCT hash, a colour layout and a 32×24 thumbnail; pairs get 8 features including the best normalised correlation over
  small shifts (crops move content). A gradient-boosted **photo matcher**, trained on labelled pairs from the other two
  cities, scores pairs; images are grouped most-confident-first, never putting two images from one supplier in one group.
  The best copy is chosen by: not watermarked, resolution, agreement with the other copies, sharpness. Category tags
  are normalised from supplier vocabularies; the gallery leads with the building, then rotates categories.
  **Wrong-hotel photos**: a single-supplier photo that matches a photo confirmed by two or more suppliers under another
  hotel is flagged, using a second model trained on each photo's nearest look-alikes (not on within-hotel pairs).
* *Description.* Each supplier description is scored (length, markup, capitals, mentions of verified amenities, and a
  penalty for mentioning amenities the merged record rejects); the best is cleaned (HTML stripped, capitals fixed).
* *Contact fields.* Phone and postcode by agreement; address from the record most consistent with the others.
  Every field records its source supplier. A 6-check completeness score feeds ShelfRank's quality term.

**Like-for-like price** (`l4l.py`). Price − meals + expected cancellation loss − pay-later cash benefit + expected
supplier-failure cost (price jumps, confirmation failures, supplier cancellations × handling and re-accommodation),
against a reference product (room only, free cancellation to 7 days, pay now, reliable supplier). All rupee values are
named, editable assumptions.

**Reliability ledger** (`reliability.py`). Beta-Binomial empirical Bayes per supplier × city, prior strength 150
pseudo-bookings toward the city average, 90% credible intervals, grade A/B/C. The same code serves hotel and
sightseeing suppliers.

**Ranking** (`shelfrank.py`, `sightseeing.rank_city`). Score = 0.42 value + 0.22 quality + 0.18 TBO margin × success
probability + 0.18 supplier trust, then maximal-marginal-relevance diversity and a Platinum lift capped at 3 places.
For sightseeing, value is the like-for-like cost relative to the attraction's typical cost (so cheap tickets don't win
by being cheap), quality is past demand plus information completeness, and the diversity rule penalises repeating an
attraction on the first screen. The browser re-implements hotel pricing and ranking so the assumption sliders work live;
a test requires it to match Python to the rupee.

## 4. Results (held-out, synthetic)

| What | Result | Baseline |
|---|---|---|
| Hotel matching F1 (avg of 3 held-out cities) | **0.996** (precision 0.9985) | 0.795 name + distance rule |
| Pairs needing a person | **39 of 102,100** (0.04%) | — |
| Room mapping F1 | **0.996** | 0.21 fuzzy name match |
| Unseen room style | **0 wrong merges**, recall 49% | 644 wrong merges before the fail-safe fix |
| Sightseeing product matching F1 | **0.996**, attraction 100% | — |
| Rooms where cheapest headline ≠ best like-for-like | 39% / 65% / 25% (DXB/BKK/PAR), avg gap ₹1,129–1,373 | — |
| Photo de-duplication F1 | **0.993** (P 1.000, R 0.986) | — |
| Images per hotel / duplicates | **9.2 / 0.08** | 18.8 / 9.3 (every feed) |
| Watermarked / placeholders shown | **0.7 / 0** | 4.1 / 0.28 |
| Real photos kept | **99.9%** | — |
| Wrong-hotel photo detection | P 0.87, R 0.58 | — |
| Amenity F1 | **0.970** truth discovery | 0.961 union · 0.921 best single · 0.827 majority vote |
| Descriptions with a false amenity claim | **1.7%** | 6.4% random supplier |
| Content completeness | **91%** | 74% average supplier, 89% best supplier |
| Sightseeing first screen: attractions (of 5) | **5.0** | 2.7 raw price-sorted |
| Sightseeing first screen: same product twice | **0** | 3.3 |
| Sightseeing first screen: expected failures / 100 | **2.42** | 4.08 |
| Missing sightseeing durations filled | **50/50 correct** | — |

Runtime: about 55 s end to end on one CPU for all three cities (matching ~12 s, content and images ~40 s).

## 5. Limits

* All data is synthetic. Failure modes are realistic but real feeds will be messier; the photos are procedurally
  drawn scenes, not photographs.
* Rupee values in like-for-like pricing and ranking weights are stated assumptions, to be fitted from TBO data.
* Conversion impact is not measured; it needs live traffic.
* Paris sightseeing: a supplier with 60 past bookings is shrunk to the city average and ranks slightly too high
  (first-screen failures 2.02 vs 1.74 for a merged cheapest-first list).
* Wrong-hotel photo recall is limited to photos confirmed under their real hotel.
* Not built: persistent storage, incremental re-mapping, authentication, live TBO adapters, non-Latin scripts.

## 6. Proposed pilot

Weeks 1–2: shadow mode on one city's real feeds (matching, room maps, content), uncertain pairs reviewed on the desk.
Weeks 3–4: replace assumptions with values from TBO's booking data; calibrate the ledger.
Weeks 5–8: A/B test on 10% of searches; measure search-to-book conversion, cancellations, failed confirmations and gross
profit per search.

## 7. Reproduce

```bash
pip install -r requirements.txt
python scripts/build_data.py     # prints every number above
python -m pytest -q              # 64 tests
uvicorn trueshelf.api:app        # UI + API on http://localhost:8000 (docs at /docs)
```
