# Round 2 (Prototype Submission) checklist: TBO VoyageHack 4.0, team vortexxx

Deadline: **Thursday 24 Dec 2026, 11:59 PM IST**. Aim to submit by 6 PM.

| Unstop asks for | What we submit | Where |
|---|---|---|
| 10-slide presentation | `TrueShelf_vortexxx_VoyageHack4_Round2.pdf` (upload the PDF; the PPTX is the editable source) | this folder |
| Code on GitHub, structured and working | https://github.com/RaktimChandra/trueshelf (tag `v2.0`) | — |
| Documentation (run and understand) | README (quick start, results, API), `docs/TECHNICAL_REPORT.md`, `docs/ARCHITECTURE.md` | repo |
| Explainer video (workflow + key features) | `TrueShelf_Round2_explainer.mp4` (~6 min, captions). Also on the proof page | proof page / upload |
| Supporting documents | `TrueShelf_Technical_Report.pdf`; proof page https://raktimchandra.github.io/trueshelf/ | this folder |

## Short description (paste where Unstop asks for one)

TrueShelf puts every supplier's version of the same hotel, room or experience on one shelf, at its true price. It
consolidates duplicate hotels (held-out F1 0.996 vs 0.795 for a name-and-distance rule; only 0.04% of pairs need a
person), maps rooms (F1 0.996), builds one golden content record per hotel from every supplier's amenities, photos and
descriptions (photo de-duplication F1 0.993; images per hotel 18.8 → 9.2 with 99.9% of real photos kept; completeness
74% → 91%), prices every offer like-for-like (meals, cancellation, pay-later and supplier failure risk in rupees), and
ranks hotels and sightseeing on value, quality, TBO margin and supplier trust with diversity (sightseeing first screen:
5 vs 2.7 attractions, 2.42 vs 4.08 expected failed bookings per 100). All eight requirements of the brief are built,
covered by 64 automated tests, and re-runnable in the browser from the proof page. Data is synthetic with known truth;
we propose an 8-week pilot on TBO's own data.

## Before pressing Submit
- [ ] Open the PDF; check all 10 slides.
- [ ] Scan the QR on slide 1 with a phone; the proof page opens; "Open the live prototype" works on the phone.
- [ ] Play the video once with sound.
- [ ] GitHub repo is public and the CI badge is green.
- [ ] Teammates added on Unstop (already: 3/5).
