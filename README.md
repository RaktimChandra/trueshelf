# TrueShelf

[![tests](https://github.com/RaktimChandra/trueshelf/actions/workflows/ci.yml/badge.svg)](https://github.com/RaktimChandra/trueshelf/actions/workflows/ci.yml)

**Every supplier's version of the same product, on one shelf, at its true price.**
Team **vortexxx** (Raktim Chandra, Nipun Dewangan, Pronov Mazumdar) · TBO VoyageHack 4.0 · Track: *Multi-Supplier Optimization*

**Proof page** (live prototype, explainer video, deck, all tests, and our evaluation re-run in your browser): https://raktimchandra.github.io/trueshelf/
· Live prototype: https://raktimchandra.github.io/trueshelf/app/ · Round 2 deck and video script: [`submission/`](submission/)
· Technical report: [docs/TECHNICAL_REPORT.md](docs/TECHNICAL_REPORT.md) · What is *not* built yet: [**ROADMAP.md**](ROADMAP.md)

> **Status (Round 2, v2.0):** all eight requirements in the TBO brief are built, tested (64 automated tests) and measured on held-out
> **synthetic** data. New in Round 2: **content & image enrichment** and **sightseeing ranking**, plus a phone-friendly prototype.
> Not yet done: a pilot on real TBO feeds, learned ranking from real clicks and bookings, and a conversion A/B test (see the roadmap).

TBO buys the same hotel, the same room and the same Burj Khalifa ticket from several suppliers. Each supplier names, prices and
packages it differently. Agents today scroll duplicate hotel cards and compare headline prices that hide breakfast, cancellation terms,
pay-later terms and supplier risk. TrueShelf fixes this in four layers:

| Layer | Question | How |
|---|---|---|
| 1. Hotel identity | Same place? | Deterministic cleaning → geo + rare-word blocking → 23 pairwise signals → calibrated gradient boosting → clustering constrained by "one supplier never lists a building twice" |
| 2. Product identity | Same room? Same experience? | Room grammar (class, bed, view) with rate-plan leak stripping; sightseeing "experience atoms" (access, transfer, meal, guide, group, cancellation) |
| 2b. Golden content *(new)* | Best content for this hotel? | Amenities by truth discovery (Dawid-Skene EM learns each supplier's false-claim rate); photos fingerprinted from pixels, grouped by a held-out photo matcher, best copy chosen, placeholders and wrong-hotel photos removed; description scored and cleaned; per-field provenance |
| 3. Like-for-Like Price | Which deal is really cheaper? | Converts meals, cancellation terms, pay-later and supplier failure risk into rupees against one reference product. Every term is shown |
| 4. ShelfRank | What should the agent see first? | Value + quality + expected TBO gross profit + supplier trust, a diversity pass, and a capped, visible Platinum lift. Sightseeing *(new)*: the same four ingredients per experience, with a sightseeing like-for-like cost and a diversity rule across attractions |

Around these sit a **Mapping Review Desk** (only uncertain pairs reach a person, ordered by booking value at risk) and a
**Supplier Reliability Ledger** (Bayesian failure rates per supplier × city, with credible intervals).

## Results (synthetic data, held-out)

The hotel matcher for each city is trained only on the other two cities (leave-one-city-out).

| City (held out) | Records → hotels | TrueShelf F1 | Precision | Rule baseline F1 | Sent to review |
|---|---|---|---|---|---|
| Dubai | 651 → 209 | 0.9987 | 1.0000 | 0.8058 | 23 pairs |
| Bangkok | 605 → 198 | 0.9928 | 0.9956 | 0.7553 | 13 pairs |
| Paris | 401 → 167 | 0.9955 | 1.0000 | 0.8239 | 3 pairs |

* Room mapping F1 **0.996** (precision 0.9997) vs **0.21** for fuzzy room-name matching.
* Sightseeing product matching F1 **0.996**; attraction resolved correctly for 100% of products.
* Only **39 of 102,100** candidate pairs (0.04%) needed a person.
* In **25–65%** of rooms sold by two or more offers, the cheapest headline was not the best like-for-like deal (average gap ₹1.1k–1.4k per booking). This depends on the stated assumptions.
* An unseen room-naming style keeps **zero wrong merges**; recall drops to 49% and the rest is flagged for mapping. See `docs/EVALUATION_STRESS.md`.

### New in Round 2: content & images (580 hotels, 10,880 supplier images)

| Per hotel | Every supplier image shown | TrueShelf golden record |
|---|---|---|
| Images | 18.8 | **9.2** |
| Duplicate copies of one photo | 9.3 | **0.08** |
| Watermarked images | 4.1 | **0.7** (only copy that exists; flagged) |
| "No image" placeholders | 0.28 | **0** |
| First image is the building or a room | 90% | **99%** |
| Description advertises an amenity the hotel lacks | 6.4% | **1.7%** |
| Content completeness (6 checks) | 74% (average supplier) | **91%** |

* Photo de-duplication F1 **0.993** (precision 1.000, recall 0.986), photo matcher trained on the other two cities; **99.9%** of real photos kept.
* Amenity F1 **0.970** with truth discovery vs 0.961 union of suppliers, 0.921 best single supplier, 0.827 majority vote.
* Wrong-hotel photos caught with precision 0.87, recall 0.58 (only when the photo is confirmed under its real hotel).
* The content score used by ShelfRank is now computed from the golden record instead of being assumed.

### New in Round 2: sightseeing ranking (first screen of 10)

| City | Different attractions (of 5) | Same product twice | Expected failed bookings / 100 |
|---|---|---|---|
| Dubai | **5** vs 3 raw | **0** vs 3 | **2.38** vs 6.15 |
| Bangkok | **5** vs 3 | **0** vs 3 | **2.86** vs 3.81 |
| Paris | **5** vs 2 | **0** vs 4 | **2.02** vs 2.29 (a merged cheapest-first list scores 1.74: thin evidence for one supplier, see limits) |

"Raw" = every supplier product sorted by price. Failures are scored with each supplier's hidden true failure rate.
50 of 50 missing durations were filled correctly from other suppliers selling the identical product.

**Honest limits:** all hotels, suppliers and bookings are generated (`trueshelf/synth/`) because no TBO data is available to teams.
The generator reproduces real failure modes: transliteration, abbreviations, city suffixes, typos, swapped coordinates, sister
properties 80–250 m apart, and rate-plan words in room names. Real feeds will still be messier. Rupee values in like-for-like
pricing are editable assumptions, meant to be replaced by values measured from TBO's own data.

## Run it

```bash
pip install -r requirements.txt
python scripts/build_data.py           # runs the engine, writes web/data.js + web/gallery.js (~1 min)
open web/index.html                    # the full UI works as a static page
# or serve UI + API:
uvicorn trueshelf.api:app --port 8000  # http://localhost:8000  ·  API docs at /docs
python -m pytest -q                    # 64 tests, ~4 min
python scripts/stress_test.py          # unseen room style + throughput
docker build -t trueshelf . && docker run -p 8000:8000 trueshelf   # same, containerised
```

CI runs the full test suite and the stress test on every push, plus a free OWASP ZAP security scan of the API and UI.

### API

| Endpoint | Purpose |
|---|---|
| `GET /api/search?city=DXB` | Ranked hotel shelves with best like-for-like offer and score breakdown |
| `GET /api/shelf/{id}` | One hotel: merged supplier records, canonical rooms, all offers with L4L components |
| `POST /api/match` | Score two supplier hotel records: probability, merge/review/keep-apart decision, signals |
| `POST /api/l4l` | Like-for-like breakdown for an offer |
| `GET /api/shelf/{id}/content` | Golden content record: amenities with sources and confidence, photos, chosen description, contact-field provenance |
| `POST /api/amenities/map` | Map supplier amenity wording to the canonical taxonomy |
| `GET /api/sightseeing?city=DXB` | Ranked sightseeing experiences with best offer and like-for-like parts |
| `GET /api/review` · `POST /api/review/{pair}` | Review queue; decisions are appended to `data/review_decisions.jsonl` with reviewer and model version |
| `GET /api/reliability` · `GET /api/evidence` · `GET /api/config` | Ledger, evaluation, configuration in force |

## Repository map

```
trueshelf/
  config.py          every threshold, weight and rupee assumption (versioned)
  normalize.py       deterministic cleaning: transliteration, abbreviations, type words, phones, coordinate repair
  hotel_match.py     blocking, pairwise features, calibrated model, constrained clustering, rule baseline
  room_map.py        room grammar, rate-plan leak detection, fail-safe grouping
  l4l.py             like-for-like price
  reliability.py     supplier reliability ledger (empirical-Bayes Beta-Binomial)
  shelfrank.py       ranking, diversity, bounded Platinum lift
  sightseeing.py     attraction resolution, experience atoms, sightseeing like-for-like and ranking
  content.py         golden content: amenity truth discovery, photo fingerprints + matcher, gallery, descriptions
  pipeline.py        end-to-end run with leave-one-city-out evaluation
  api.py             FastAPI service
  synth/             synthetic world, supplier feeds, offers, booking logs, sightseeing feeds, supplier content and photos
web/                 single-page UI (no build step); L4L + ShelfRank re-implemented for live what-if
tests/               unit, pipeline, API and browser/engine parity tests
docs/                technical report, architecture, stress tests, honest status
proof/               proof page source (in-browser verification driver)
scripts/             build_data.py (engine run), build_proof.py (Pages site), stress_test.py
submission/          Round 2 deck (PPTX + PDF), its generator, video script, submission checklist; round1/ archive
```

## Coming soon

Short version of [ROADMAP.md](ROADMAP.md):

- Shadow-mode pilot on one real TBO supplier feed (everything so far is synthetic)
- Learning-to-rank from click/booking logs, with an A/B test on conversion
- Availability-quality signal (sold-out frequency, allotment depth)
- Learned room matcher for unseen naming styles; non-Latin scripts
- Postgres storage, incremental re-mapping, auth on the Review Desk, live TBO API adapters

## Licences

Repository: all rights reserved pending the competition's IP terms (see `LICENSE`).
All dependencies allow commercial use: NumPy, SciPy and scikit-learn (BSD-3), RapidFuzz (MIT), FastAPI (MIT),
Uvicorn (BSD-3) and Pydantic (MIT). UI fonts are IBM Plex (OFL) and Fraunces (OFL).
AI coding assistant: Claude, used for implementation support and test writing. Design decisions and evaluation protocol are the team's.
