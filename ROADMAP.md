# Roadmap: what is built, what is not, what is next

The step-by-step execution plan with acceptance checks is in [PLAN.md](PLAN.md).

This page is deliberately blunt. Everything marked **Built** runs and is tested.
Everything marked **Coming soon** is not built yet, however it is described elsewhere.

## Against the problem statement

| Asked for in the TBO brief | Status |
|---|---|
| Hotels: identify and consolidate duplicate listings across suppliers | **Built**: held-out F1 0.993–0.999 across three cities |
| Hotels: map equivalent room types | **Built**: F1 0.996 on known supplier styles; fail-safe (zero wrong merges) on an unseen style |
| Hotels: enrich property content and images | **Built (Round 2)**: golden record per hotel; photo de-dup F1 0.993; amenity truth discovery F1 0.970; completeness 74% → 91% |
| Hotels: compare bookable options on price, cancellation, payment terms, supplier reliability | **Built**: like-for-like price with an itemised breakdown; Bayesian supplier reliability ledger |
| Hotels: compare on **availability** | **Partial**: only offers that are available are shown. No availability-quality signal (e.g. allotment depth, sold-out frequency) yet |
| Hotels: optimise listing-page ranking | **Built** with fixed, configurable weights. **Not yet learned from real click/booking data** |
| Sightseeing: identify equivalent products while keeping meaningful differences | **Built**: experience atoms; F1 0.996 |
| Sightseeing: optimise listing-page ranking | **Built (Round 2)** with fixed, configurable weights: first screen 5.0 vs 2.7 attractions, expected failures 2.42 vs 4.08 per 100. Not yet learned from real data |
| Increase price competitiveness and booking conversion | **Not measured**: needs real traffic and an A/B test |

## Coming soon (after Round 2)

### Data and evaluation
- [ ] **Shadow-mode pilot on one real TBO supplier feed.** Everything so far is synthetic, because no TBO data is available to teams. This is the single most important next step.
- [ ] **Learned room matcher for unseen naming styles.** Recall on an unseen style is 49% (by design, unreadable names are isolated, not guessed). A small learned model plus the Review Desk should lift this without giving up precision.
- [ ] **Non-Latin scripts** (Arabic, Thai, Japanese hotel names). Not handled today.
- [ ] **Scale test at catalogue size.** Measured on 1,657 supplier records; matching is per city and shards by destination, but a run at 100k+ records has not been done.

### Product
- [x] **Content and image enrichment** (Round 2): pixel fingerprints + held-out photo matcher, best-copy choice, placeholders and wrong-hotel photos removed, amenity truth discovery, description scoring, per-field provenance.
- [x] **Sightseeing ranking** (Round 2): sightseeing like-for-like, reliability ledger for experience suppliers, value / demand / margin / trust, diversity across attractions.
- [ ] **Real photographs**: the photo pipeline runs on pixels, but on procedurally drawn scenes; it needs a check on real hotel photos (and a heavier embedding model if hashes are not enough).
- [ ] **Thin-evidence handling in sightseeing ranking**: Paris shows a supplier with 60 bookings ranked slightly too high; options are a stronger prior for new suppliers or an exploration cap.
- [ ] **Learning-to-rank** from TBO click and booking logs to replace fixed ShelfRank weights; measure conversion with an A/B test.
- [ ] **Like-for-like assumptions fitted from data**: cancellation curves, breakfast value and failure costs measured from TBO's own bookings instead of stated defaults.
- [ ] **Availability-quality signal** (sold-out frequency, allotment depth) in the comparison and ranking.

### Engineering
- [ ] **Persistent storage**: mapping table and review decisions in Postgres (review decisions are a JSONL file today).
- [ ] **Incremental re-mapping** when one supplier's feed changes (designed in `docs/ARCHITECTURE.md`, not built).
- [ ] **Authentication and roles** on the Review Desk and API.
- [x] Free OWASP ZAP security scan in CI; security headers and self-hosted fonts (12 findings → 2, none High).
- [ ] **Security to zero**: remove inline styles from the UI (CSP), JSON on every API error, plus CodeQL, Bandit, pip-audit.
- [x] **Prototype on phones** (Round 2): no sideways overflow at 320, 390, 412 and 768 px on any screen.
- [ ] **Live supplier adapters** for TBO's real hotel and sightseeing APIs.

### Submission
- [x] Round 2 explainer video (synthetic voice, by the team's choice; captions burned in).
- [ ] **Confirm the in-browser verification** runs on judges' typical laptops and browsers (built and simulated, not yet run end-to-end in a browser).

## Built (for reference)
Engine, golden content and images, sightseeing ranking, held-out evaluation, 64 tests (unit, pipeline quality bars, API, browser ↔ engine parity, determinism), 6-screen phone-friendly prototype, REST API, Round 1 and Round 2 decks and videos, and a proof page that re-runs the Paris evaluation in the viewer's browser. Details: [README](README.md) · [docs/STATUS.md](docs/STATUS.md).
