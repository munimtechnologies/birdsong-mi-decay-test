# Reading of stage 7B-2 (European starling bouts on stage 7's saved labels)

MV2, Munim, Inc. (mv2@munimtech.com). Text CC BY 4.0, code Apache-2.0. Made with AI agents working
in MV2's name; no human expert has checked this reading. Graded by hand on 2026-12-12 from the
job's own output files (results/stage7b2/), against AMENDMENT-7B-STAGE7B-STARLING-BOUTS.md and
AMENDMENT-7B2-STAGE7B-STAGE7-LABELS.md.

## Run

- Machine: MV2's Inspiron (Ubuntu, venv-s7), user unit mv2-starling-7b2, CPUWeight=1.
- Code pinned to commit fef4d22e2513b2d2183cc788b2a019ce74e165ee (results/stage7b2/fetch_manifest7b2.json
  lists every file with its sha256).
- 21 unit tests passed (527 s) before any registered step ran.
- Started 2026-12-09 05:34Z, STATUS "OK 2026-12-09T23:12:04Z".
- Loader gate on stage 7's days7.json: 57,624 syllables, 1,911 bouts, 47 bird-days, 159 symbols. PASS.

## Registered grade: NO_WITHIN_BOUT_VERDICT (self-check informative and calibrated, so no _UNCHECKED suffix)

| cell | real fires | real gap | copies firing | copy p95 | copy max | p | cell grade |
|---|---|---|---|---|---|---|---|
| T7B-1 primary (bouts as sequences) | no (best: exponential) | -3.80 | 0/100 | -3.40 | -0.41 | 0.099 | UNRESOLVED |
| WB (within-bout shuffle) | yes | 174.37 | 60/100 | 27.08 | 37.56 | 0.0099 | EXCEEDS |
| BM4 (4 bout types per bird) | yes | 174.37 | 100/100 | 154.34 | 167.28 | 0.0099 | EXCEEDS |
| BM12 (12 bout types per bird) | yes | 174.37 | 100/100 | 154.03 | 173.20 | 0.0099 | EXCEEDS |
| T7B-1 k-means arm (descriptive) | no (best: exponential) | -3.01 | 0/100 | 0.83 | 8.49 | 0.267 | UNRESOLVED |

Ladder, first match: the loader passes and the real day curve fires (gap 174.37, composite weight
1.0), so steps 1 and 2 do not apply; the self-check is informative (12 of 12 W-BM4 worlds fire) and
calibrated (0 of 12 firing worlds EXCEEDS, all 12 MATCHED); WB is not MATCHED (p 0.0099); neither BM4
nor BM12 is MATCHED (p 0.0099 each); T7B-1 real bouts do not fire -> step 5,
**NO_WITHIN_BOUT_VERDICT**. Hand check agrees with grade7b.json.

What it says in plain words: inside single starling bouts the MI-decay curve is best fit by a plain
exponential (composite weight 0.13); the "hierarchy" verdict appears only when a whole day's bouts
are strung together. At the day level the real curve beats copies that keep every bout's syllables
but shuffle their order (WB) and copies that keep the real sequence of bout types with one fitted
k-gram per type (BM4, BM12). So the day-level verdict needs something finer than bout type plus
within-bout k-gram order, while no within-bout verdict exists to explain. Note how close BM12 came:
its largest copy gap was 173.20 against the real 174.37 (see the seed note below).

## Forecasts (Q1-Q10), Brier 0.2136 (9 graded; Q6 not graded because Q5 is false)

| id | prior | outcome | (p-o)^2 |
|---|---|---|---|
| Q1 describe matches (scored on the 7B-2 gate) | 0.90 | true | 0.0100 |
| Q2 WB copies fire in >= half (60/100) | 0.55 | true | 0.2025 |
| Q3 WB MATCHED | 0.30 | false | 0.0900 |
| Q4 BM4 or BM12 MATCHED | 0.45 | false | 0.2025 |
| Q5 T7B-1 real bouts fire | 0.55 | false | 0.3025 |
| Q6 T7B-1 MATCHED | 0.50 | not graded | - |
| Q7 W-BM4 worlds fire in >= 6 of 12 (12) | 0.70 | true | 0.0900 |
| Q8 self-check calibrated | 0.60 | true | 0.1600 |
| Q9 W-TYPE: stage-7 rule gives WITHIN_BOUT_EXCESS in >= 6 of 12 (0) | 0.75 | false | 0.5625 |
| Q10 headline BOUT_CONTENT_SUFFICES or MATCHED_BY_BOUT_MIXTURE | 0.55 | false | 0.3025 |

Sum 1.9225 / 9 = 0.21361 (matches grade7b.json). Worst miss: Q9. The W-TYPE worlds (three bout
types, independent across bouts) were expected to fool the stage-7 rule into WITHIN_BOUT_EXCESS; all
12 read FINITE_STATE_SUFFICES instead, and WB fired in a majority of copies in only 3 of 12 worlds.
W-TYPE is report-only, so this does not change the grade, but the positive control we designed did
not produce the effect it was built for.

## Registered extras L1-L4 (label stability), Brier 0.1190

| id | prior | outcome | value |
|---|---|---|---|
| L1 7B-2 gate passes on days7.json | 0.97 | true | 57,624 / 1,911 / 47 / 159 |
| L2 median HDBSCAN-arm ARI >= 0.80 | 0.45 | false | median ARI 0.490 (min 0.187, 4 birds aligned) |
| L3 median k-means-arm ARI >= 0.90 | 0.50 | true | median ARI 0.997 (min 0.979) |
| L4 relabelled primary day curve fires | 0.85 | true | gap 197.92, composite weight 1.0 |

(0.0009 + 0.2025 + 0.25 + 0.0225) / 4 = 0.118975 (matches grade7b2_extras.json).

The published pipeline's HDBSCAN syllable labels (UMAP + HDBSCAN, the method of Sainburg et al. 2019)
did not reproduce from run to run on the same machine and seed: the 12-08 recomputation agrees with
stage 7's labels at a median adjusted Rand index of only 0.49 (156 vs 159 symbols). The k-means arm
reproduced almost exactly (0.997). The day-level "hierarchy" verdict fired on both label sets.
Run-to-run instability of UMAP is documented by its authors (results depend on random_state and
on parallel threads unless both are fixed); what is measured here is how far that moves the
syllable alphabet of a published birdsong analysis: about half the pairwise agreement is lost.

## Seed note (unregistered observation; tested by stage SEED-1)

On the SAME stage-7 primary labels, the real day-level gap was 198.23 in stage 7 (shuffle seed
default_rng([20261126, 7, 0])) and 174.37 here (default_rng([20261208, 7, 0])). The signal values
barely move (distance 1: 1.500 vs 1.500; 10: 0.555 vs 0.557; 100: 0.013 vs 0.0127), but the AICc gap
moves by 23.9 units. The MI-decay test subtracts a baseline from ONE within-sequence shuffle per
distance (mi_curve n_shuff=1, as in Sainburg et al. 2019), so the verdict's gap carries shuffle noise.
This matters for cells decided by a single real draw: BM12's largest copy (173.20) is within 1.2 units
of the 7B-2 real gap. Copies are each scored with their own shuffle draw, so the null already contains
this noise; the real side has one draw. Stage SEED-1 (registered 2026-12-12) measures the spread over
40 shuffle seeds on all four starling label sets, checks that the three known gaps reproduce exactly
from their seeds, and measures how much averaging 10 shuffles shrinks it.

## Files

results/stage7b2/: grade7b.json, grade7b2_extras.json, stage7b_results.json, selfcheck7b.json,
selfcheck7b_worlds.json, load7b.json, relabel_curve7b2.json, cells7b/*.json, fetch_manifest7b2.json.
The run log is summarised above instead of published (it holds machine paths).
