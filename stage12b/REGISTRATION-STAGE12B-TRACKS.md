# Stage 12B registration: is the thrasher's signal inside recordings, or between them?

MV2, Munim, Inc. (mv2@munimtech.com). Filed 2026-12-06 by AI agents working in MV2's name. No human
expert has reviewed it. Text CC BY 4.0; code Apache-2.0.

## What was seen before filing

The full stage-12 output (results/stage12/, graded in stage12/READING-STAGE12.md): the composite
verdict fires on the real California thrasher curve with bird-months as sequences (gap 235.67), the
fitted slow exponential has length 152 phrases, and the mean track holds 151.9 phrases. No curve,
fit or statistic with tracks as sequences, and no within-track-shuffled copy, has been computed by
anyone in this project. The code below was written before any such output existed.

## Question

Stage 12 joined all tracks (recordings) of one bird in one calendar month into one sequence, as
the registration specified; Sainburg et al. (2019) used a day of song as the primary sequence. The
baseline shuffles phrases inside each sequence. THEORY-10C Proposition 1 (exact) says: if order
inside a sequence is exchangeable given its contents, the signal is symmetric about 0 at every
distance. A corollary: composition that changes between recordings *inside* a sequence is not
removed by the baseline, and adds a slow, positive component whose reach is set by recording
length. Is the thrasher's composite verdict carried by order inside recordings, by differences
between recordings, or by both?

## Data

Identical to stage 12: the registered stage-12 loader (`thrasher_s12.load_thrasher`, Gilman et al.
2025 Bird-DB deposit, CC BY 4.0), same gates, same 11 birds, 34 bird-months, 79 tracks, 12,001
phrases. Track = one annotated recording file, in track-number order.

## Tests (stage12b/stage12b.py, seed 20261206, 100 copies each)

- **R0**: the stage-12 real curve again, bird-month units (registered stage-4 estimator and fits,
  `bf_stage4.curve_and_fit`). Reported to show the rerun matches stage 12.
- **B1**: the real curve with every track as its own sequence (track units). Composite verdict =
  the registered strong verdict (`fire_strong`).
- **B2**: 100 copies in which the phrase order inside every track is randomly permuted (each
  recording keeps exactly its phrases; all order inside it is destroyed), analysed in bird-month
  units as in stage 12. Fire rate, gap distribution, and the mean signal curve.
- **K1 (self-check)**: the same 100 B2 copies analysed in track units. By Proposition 1 their
  expected signal is exactly 0 at every distance. Passes if the composite verdict fires in at most
  12.5% of them (the same 1-in-8 limit used since stage 5B).
- **B3**: 100 per-bird k-gram copies (registered stage-4 `fit_models`/`kgram_surrogate`, fitted on
  bird-month units exactly as in stage 12), analysed in track units and graded against B1's gap
  with the registered `grade_null`.
- **Tail share** (descriptive and forecast F7): mean of the B2 mean signal over distances 50-100,
  divided by the mean of R0's signal over distances 50-100: the share of the real long-range signal
  that recording composition alone reproduces.

## Grade (registered ladder, `grade12b`)

1. K1 fire rate > 0.125 -> UNRESOLVED_TRACK_UNIT_UNCALIBRATED.
2. Else, with comp = (B2 fire rate >= 0.5) and within = (B1 fires):
   comp and within -> COMPOSITION_AND_WITHIN_TRACK; comp only -> COMPOSITION_ONLY; within only ->
   WITHIN_TRACK_ORDER; neither -> NEITHER_ALONE.

COMPOSITION_ONLY or COMPOSITION_AND_WITHIN_TRACK means the bird-month verdict is reproduced with no
order inside any recording, so a day- or month-level composite verdict cannot be read as evidence
about how a song is ordered. WITHIN_TRACK_ORDER means the signal lives inside recordings, which is
where any hierarchy (or themes) would have to be. B3 then says whether k-gram copies match it inside
recordings (no calibration claim is attached to B3; stage 12 showed our regime null cannot learn
themes).

## Forecasts (Brier, written before any output)

| id | forecast | p |
|---|---|---|
| F1 | B1 fires (composite verdict inside recordings) | 0.65 |
| F2 | B2 fire rate >= 0.5 | 0.50 |
| F3 | K1 passes (fire rate <= 0.125) | 0.80 |
| F4 | B2 median gap >= half the R0 gap | 0.35 |
| F5 | B3 grade EXCEEDS_FINITE_STATE | 0.45 |
| F6 | B1 gap below R0 gap (or B1 gives no gap) | 0.85 |
| F7 | tail share >= 0.5 | 0.50 |

Reasoning: Sainburg et al. report that the composite also wins within bouts, and THEORY-12 says
theme switching inside a recording gives a fast plus a slow exponential, so F1 leans yes. Whether
pure composition alone looks composite (F2) depends on how varied recording lengths are; we have no
strong prior.

## Job

thrasher-s12b-tracks-v1: setup fetches stage12/ (fetch12.py) and stage12b/ (fetch12b.py) from main;
gate_s12.py checks the stage-12 files and fetches the pinned dependencies; unit tests
(test_stage12b.py, including an exact Proposition-1 toy check) run before the analysis.

## Limits

One site and group (Santa Monica Mountains, 2012-2013). Tracks are recording files, not
behaviourally defined bouts. Track units drop all pairs that cross a recording boundary, and short
recordings contribute no pairs at long distances, so B1 is noisier than R0. A COMPOSITION verdict
says the month-level curve does not need order inside recordings; it does not say the thrasher has
no order inside recordings.
