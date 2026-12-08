# Amendment 7B, stage 7B: does the starling's excess live in what each bout contains?

MV2, Munim, Inc. (mv2@munimtech.com). Registered 2026-12-08, before any stage-7B code existed or
ran. Written by AI agents working in MV2's name; not checked by a human expert. Text CC BY 4.0,
code Apache-2.0.

## Why this stage

Stage 7 (READING-STAGE7.md, graded 2026-12-08) found that four starlings' song fires the composite
MI-decay "hierarchy" verdict of Sainburg et al. (2019) with an AICc gap of 198.2 (primary arm) and
that none of 100 per-bird k-gram copies (memory up to 8, independent bouts) reaches it. The grade
is UNRESOLVED_UNCALIBRATED because the registered self-check raised false alarms, and its S3
worlds showed that a finite-state song with a few bout types gives gaps of the real size (mean
214) and beats its own independent-bout copies. In stage 7 the sequence unit is the bird-day
(bouts joined in order), so the within-day shuffled baseline mixes syllables across bouts and does
NOT cancel differences in what each bout contains (THEORY-10C, Proposition 1, applies only to
the unit that is shuffled). A per-bout state, with no order at all between bouts, would therefore
survive the bout-order permutation (as the real primary arm did, p 0.139) and beat every
independent k-gram copy. Stage 7B asks whether that is what the starling verdict sees.

## Data

The stage-7 feature cache (out/data/starling/feat7_<bird>.npz and .json for b1125, b1160, b1077,
b1066, produced by starling_stage7.py at main commit 6760287 from Zenodo 3237218). Labels are
recomputed by the same label_bird code and seed (20261126); the recomputed primary alphabet must
reproduce the stage-7 describe block (57,624 syllables, 1,911 bouts, 47 bird-days, 159 symbols)
or the job stops (LOADER_STOP). Bouts and days as in stage 7. Primary arm only (HDBSCAN labels);
the k-means arm is descriptive.

## Tests

- **T7B-1, bouts as sequences.** The same estimator with each bout as its own sequence (the
  shuffle baseline inside each bout). By Proposition 1 any per-bout state is cancelled exactly;
  what remains is order inside bouts. Reported: the strong verdict and gap on the real bouts,
  and against 100 per-bird k-gram copies (k by 5-fold held-out likelihood, 1 to 8, as stage 7)
  scored the same way. p = (1 + copies with gap >= real) / 101.
- **T7B-2, within-bout shuffle (WB).** 100 copies in which every bout stays in place and keeps
  its syllables, in uniformly random order. Scored as in stage 7 (day sequences). If WB fires
  and matches the real gap, bout composition alone carries the verdict.
- **T7B-3, bout-level mixtures (BM4, BM12).** Each bird's bouts are described by composition
  (share of each symbol), clustered by k-means (k-means++ start, best of 4 restarts, K = 4 or 12,
  clipped to the number of bouts with at least 5 syllables). One k-gram (k chosen as above, at
  most 8) is fitted per cluster. Each real bout is replaced by a bout of the same length from its
  cluster's chain, in place. This is a finite-state model with one hidden state per bout, keeping
  the real sequence of those states. 100 copies per cell, scored as in stage 7.

**EXCEEDS now requires the real verdict.** For every cell, EXCEEDS means: the real curve fires the
strong verdict AND real gap > copy 95th percentile. MATCHED means: copies fire in at least half
AND p > 0.05. Otherwise UNRESOLVED. This closes the stage-7 artefact in which a non-firing curve
with a gap near 0 "exceeded" copies with gaps near -5.

## Self-check (built so that worlds fire)

- **W-BM4.** 12 worlds made by BM4 fitted to the real birds, sung into the real design. For each
  world that fires: BM12 copies of the WORLD (40) are scored. Calibrated if EXCEEDS in at most 1
  of the firing worlds. Not informative if fewer than 6 worlds fire.
- **W-TYPE.** 12 worlds from stage-4 TypedBird with persist = 1/3 (bout type independent from
  bout to bout, 3 types, 6 syllables each, second-order inside). Expected: the stage-7 rule gives
  WITHIN_BOUT_EXCESS, T7B-1 gives MATCHED, WB fires. This is a check that the three tests
  separate per-bout state from within-bout order. Reported, not part of calibration.

## Grading (first match, primary arm)

1. Loader gate fails: LOADER_STOP. Real day-level curve does not fire: NO_FIRE.
2. Self-check not informative or not calibrated: the ladder below is reported with the suffix
   _UNCHECKED and no claim is made.
3. WB MATCHED: **BOUT_CONTENT_SUFFICES** (what each bout contains carries the verdict; order
   inside bouts adds nothing the day-level verdict can see).
4. BM4 or BM12 MATCHED: **MATCHED_BY_BOUT_MIXTURE** (cells named).
5. T7B-1 real bouts do not fire: **NO_WITHIN_BOUT_VERDICT** (with bout composition cancelled, the
   verdict is gone; the stage-7 excess was bout content plus something a mixture does not copy).
6. T7B-1 MATCHED by its k-gram copies: **WITHIN_BOUT_FINITE_STATE**.
7. T7B-1 EXCEEDS and all of WB, BM4, BM12 EXCEEDS: **EXCEEDS_BOUT_MIXTURE** (order inside bouts
   carries signal that neither bout content nor one hidden state per bout reproduces).
8. Otherwise UNRESOLVED.

Descriptive: per-cell fire counts, largest gap, reach (distances with positive signal); cluster
sizes; the k-means arm's T7B-1 result.

## Forecasts (MV2's, recorded before any output)

| id | event | probability |
|---|---|---|
| Q1 | recomputed primary describe block matches stage 7 exactly | 0.90 |
| Q2 | WB copies fire the strong verdict in at least half | 0.55 |
| Q3 | WB MATCHED | 0.30 |
| Q4 | BM4 or BM12 MATCHED | 0.45 |
| Q5 | T7B-1 real bouts fire the strong verdict | 0.55 |
| Q6 | T7B-1 MATCHED by k-gram copies (graded only if Q5 true) | 0.50 |
| Q7 | W-BM4 worlds fire in at least 6 of 12 | 0.70 |
| Q8 | self-check calibrated (graded only if informative) | 0.60 |
| Q9 | W-TYPE: stage-7 rule gives WITHIN_BOUT_EXCESS in at least 6 of 12 | 0.75 |
| Q10 | headline is BOUT_CONTENT_SUFFICES or MATCHED_BY_BOUT_MIXTURE (checked or not) | 0.55 |

Brier over graded forecasts.

## What will and will not be claimed

- BOUT_CONTENT_SUFFICES or MATCHED_BY_BOUT_MIXTURE: the starling joins the finches; the verdict's
  excess over independent-bout copies is a per-bout state, which finite-state song has.
- NO_WITHIN_BOUT_VERDICT or WITHIN_BOUT_FINITE_STATE: same conclusion for the within-bout part.
- EXCEEDS_BOUT_MIXTURE: within-bout order beyond 8 syllables of memory and beyond a per-bout
  state; still not hierarchy (a bout clock, as in THEORY-10C, is one finite-state candidate left).
- Limits fixed now: four birds, our own labels, composition clusters are one choice of bout
  state, copies fitted to all bouts (no hold-out), AI-written and AI-read with no human check.

## Files and job

starling_stage7b.py (load-check, run, selfcheck, grade) and test_starling_stage7b.py will be
committed before the job runs; the job fetches them from main, records the commit and sha256 in
fetch_manifest7b.json, and runs the tests first. Runs on MV2's Inspiron against the v3 feature
cache (user unit mv2-starling-7b, CPUWeight=1), outputs in out/: stage7b_results.json,
selfcheck7b.json, selfcheck7b_worlds.json, grade7b.json. Seed 20261208.
