# TrueShelf: honest status (VoyageHack 4.0, team vortexxx)

Updated for the **Round 2 prototype submission** (deadline 24 Dec 2026, 11:59 PM IST).

## Timeline
| Date | Event |
|---|---|
| 1–2 Nov 2026 | Engine, prototype, Round 1 deck and video built; repo public |
| 6 Nov | Round 1 (idea) submitted on Unstop |
| 3 Dec | Round 1 results: shortlisted for Round 2 |
| 4 Dec | Mentor briefing (Multi Supplier Optimization) |
| 22 Dec | Round 2 work: content & image enrichment, sightseeing ranking, phone layout, 10-slide deck, explainer video, docs, v2.0 |
| 8 Jan 2027 | Grand finale |

## Done
| Item | State | Where |
|---|---|---|
| All eight requirements in the brief | Built and measured on held-out synthetic data | [README](../README.md), [TECHNICAL_REPORT](TECHNICAL_REPORT.md) |
| Tests | 64/64 pass locally and in CI | `tests/` |
| Prototype (6 screens, works on phones) + REST API (13 endpoints) | Done | `web/`, `trueshelf/api.py`, live at https://raktimchandra.github.io/trueshelf/app/ |
| Round 2 deck (10 slides, PPTX + PDF) | Done | `submission/` |
| Explainer video (~6 min, synthetic voice, captions) | Done | proof page and Unstop upload |
| Proof page (re-runs Paris evaluation in the browser) | Updated for Round 2 | https://raktimchandra.github.io/trueshelf/ |

## Left for the finale (8 Jan)
1. Each teammate rebuilds and can explain their part (table below).
2. Rehearse a 5-minute live demo from the prototype; keep the video as backup.
3. Prepare answers to the questions below.

## Weak spots a judge may hit (prepare answers)
- **"It's synthetic data."** Yes; no TBO feeds are given to teams. The generator reproduces documented failure modes, every number is held-out by city, and the first proposed step is a shadow pilot on one real feed.
- **"Your photos are drawings."** The photo pipeline works on real pixels (resize, re-compression, crops, colour shifts, watermarks), but the scenes are procedurally drawn. Real photos need a re-check; if hashes are not enough, a small image-embedding model slots into the same matcher.
- **"Isn't hotel mapping solved by GIATA/Vervotech?"** Hotel identity is. Offer-level like-for-like comparison, golden content from TBO's own suppliers and ranking from TBO's booking outcomes are not. TrueShelf can sit on top of a bought mapping table.
- **"Where's the conversion uplift?"** Not measured; it needs real traffic. The deck proposes an A/B test on 10% of searches.
- **"Paris sightseeing ranking looks worse than a cheapest-first list on failures."** One supplier has only 60 past bookings, so its failure estimate is pulled to the city average. That is the designed behaviour (no supplier is punished on thin evidence); more bookings correct it. A stronger prior for new suppliers is on the roadmap.

## Team ownership
| Person | Owns | Must be able to explain |
|---|---|---|
| Raktim | Overall, ShelfRank, like-for-like, sightseeing ranking, demo | Score formula, like-for-like as a comparison price, Platinum cap, sightseeing first-screen metrics |
| Nipun | Hotel matching, content & images | Blocking, 23 signals, calibration, photo matcher and its leave-one-city-out training, truth discovery |
| Pronov | Rooms, sightseeing matching, evaluation, tests | Room grammar and fail-safe isolation, experience atoms, leave-one-city-out, the bugs the tests caught |
