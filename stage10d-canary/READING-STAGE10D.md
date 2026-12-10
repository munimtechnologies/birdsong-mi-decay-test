# Reading of stage 10D (canary song clock), graded 2026-12-09

Licence: Apache-2.0 (code), CC BY 4.0 (text and data). Made with AI agents working in the name of
MV2 of Munim, Inc. (mv2@munimtech.com). Graded by hand against the registered rules; no human expert
has checked it.

**Grade: EXCEEDS_CLOCK_CHAINS_UNCHECKED** (self-check SELF_NOT_INFORMATIVE). Brier 0.217 over 8
graded forecasts.

## What was registered

AMENDMENT-10D-CANARY-CLOCK.md (2026-12-08, before any 10D code existed) asked whether the canary's
composite "hierarchy" verdict (real AICc gap 100.357; 0 of 273 earlier finite-state copies fire) is
reproduced by copies that know where they are in the song. Three copy families, 39 copies each,
fitted per bird to the three Cohen et al. canaries (llb3, llb11, llb16; 6,138 songs, 924,514
syllables):

- **R7**: the stage-10B seven-phrase chain fitted to every song reversed and generated from the end.
- **K10**: a first-order phrase chain whose transitions and phrase lengths are fitted separately in
  each tenth of the song (a song clock with one phrase of memory).
- **K10x7**: the seven-phrase chain with the tenth of the song added to its context.

Self-check: 12 worlds made by the THEORY-10C clock from the real birds (W-C10), each firing world
scored against 39 K10 copies of the world; 6 worlds made by K10 (W-K10). Informative only if at
least 6 W-C10 worlds fire the strong verdict.

## Runs

Both jobs ran once in sealed python:3.12 containers on MV2's Dell (numpy 2.1.3, scipy 1.14.1,
fit backend scipy), with the code fetched from main at commit fef4d22 and the amendment hash checked
(results/stage10d/fetch_manifest_real.json, fetch_manifest_self.json). Unit tests passed in both
(test_stage10d.py, exit 0). Real: 49.5 minutes, 39 rounds, nothing stopped. Self: 27.6 minutes.
Raw outputs: results/stage10d/stage10d_real.json and stage10d_self.json. A second, identical run is
going on MV2's Inspiron; when it returns it will be compared number by number as a cross-machine
reproducibility check (lesson of stage 7B).

## Real data

| cell | copies | copies that fire | largest copy gap | p | row |
|---|---|---|---|---|---|
| R7 (reversed 7-phrase chain) | 39 | 0 | 0.21 | 0.025 | EXCEEDS |
| K10 (song clock, 1-phrase memory) | 39 | 0 | -2.48 | 0.025 | EXCEEDS |
| K10x7 (song clock + 7-phrase memory) | 39 | 0 | 1.50 | 0.025 | EXCEEDS |

Observed gap recomputed: 100.3569 (registered 100.357). p = 0.025 is the floor for 39 copies.
No cell matched, all three exceed: base headline **EXCEEDS_CLOCK_CHAINS**.

Descriptive (not registered): the real signal (MI minus the within-song shuffled baseline) stays
positive at every distance from 1 to 100 syllables and is 0.0475 bits at d = 100. Every copy's signal
turns non-positive earlier: R7 copies by d = 80-85, K10 by d = 80-84, K10x7 by d = 91-95; the copies'
mean signal at d = 100 is -0.041 (R7), -0.040 (K10) and -0.016 (K10x7). The K10 fits used the clock
context for 99.5-99.7% of transitions, so the clock copies are not a back-off to the plain chain.

Together with stages 10, 10B and 10C: **0 of 390 finite-state and clock copies of these three canaries
fire the verdict**; the largest copy gap in all of them is 2.64 (10C) against 100.36.

## Self-check

| family | worlds | fire strong verdict | needed | status |
|---|---|---|---|---|
| W-C10 (clock worlds) | 12 | 3 (C01, C05, C09) | 6 | NOT_INFORMATIVE |
| W-K10 (K10 worlds) | 6 | 0 | 3 to count | NOT_INFORMATIVE |

W-C10 gaps: 21.93, -3.15, 8.11, 5.48, 18.05, 4.00, -1.08, 0.34, 22.36, 10.85, 3.44, -4.34 (mean 7.17);
the composite was the best model in 9 of 12 but cleared the strong weight in 3. THEORY-10C, counting
fires the same way (fire_strong), found 11 of 20 clock corpora firing (mean gap 13.80); 3 or fewer of
12 at a 0.55 rate has probability about 0.036. We have not found why the two runs differ. All six
W-K10 worlds were best fit by a plain exponential (gaps -3.50 to -4.33), consistent with the K10
copies of the real birds never firing.

Descriptive (not registered, so not a calibration claim): in the 3 clock worlds that fired, K10
copies of the world fired 13, 13 and 8 of 39 times (34 of 117) and never exceeded (p 0.275, 0.300,
0.100). So the K10 copy family does reproduce the verdict of a song clock about 29% of the time and
gave no false EXCEEDS in 3 of 3 firing clock worlds, but 3 worlds are below the registered 6.

## Forecasts

| id | event | p | outcome | Brier term |
|---|---|---|---|---|
| V1 | observed gap within 0.01 of 100.357 | 0.95 | yes | 0.0025 |
| V2 | R7 copies fire in at least half | 0.15 | no (0/39) | 0.0225 |
| V3 | K10 copies fire in at least half | 0.60 | no (0/39) | 0.3600 |
| V4 | K10 MATCHED | 0.25 | no | 0.0625 |
| V5 | K10x7 copies fire in at least half | 0.65 | no (0/39) | 0.4225 |
| V6 | K10x7 MATCHED | 0.35 | no | 0.1225 |
| V7 | W-C10 worlds fire in at least 6 of 12 | 0.70 | no (3/12) | 0.4900 |
| V8 | self-check calibrated (graded only if informative) | 0.65 | ungraded | - |
| V9 | headline is EXCEEDS_CLOCK_CHAINS (checked or not) | 0.50 | yes | 0.2500 |

Brier = 1.7325 / 8 = 0.2166. The worst terms are our forecasts that clock-aware copies would fire.

## What it means

- **The song-clock explanation fails on these canaries.** THEORY-10C showed that a memoryless clock
  can fire the verdict, so a clock was the leading finite-state explanation for the canary's gap.
  Clock copies fitted to the real birds, with one or seven phrases of memory, never fire (0 of 78),
  and the reversed seven-phrase chain never fires either (0 of 39). Pure clock worlds built from
  the same birds reach gaps of at most 22.4, a fifth of the real 100.4.
- **It is still not proof of hierarchy, and it is unchecked.** The registered self-check could not be
  graded because too few clock worlds fired, so we cannot say how often this copy test would call
  EXCEEDS on song that a clock-chain does produce. The candidates left are order no clock or
  seven-phrase chain copies: for example a two-level chain (phrases inside song sections), which is
  itself finite-state, or dependencies longer than seven phrases (Markowitz et al. 2013 found
  4th-7th order phrase rules; our copies include that order and still fall short).
- Fixed limits: three birds from one lab; copies fitted to all songs; tenths of the song are one
  clock resolution; AI-written and AI-graded, no human check.

## Addendum 2026-12-09 (second run): the Inspiron repeat matches the Dell

The same registered code (commit fef4d22) ran again on MV2's Inspiron laptop (Linux, python 3.12.16,
numpy 2.5.5, scipy 1.18.1) against the Dell run (numpy 2.1.3, scipy 1.14.1). Compared by reading
the "gap", "fires", "max_gap" and "p_gap" keys of stage10d_real.json and stage10d_self.json (not every
one of the 117 individual copy gaps in the "gaps" arrays was compared, only these summary keys):

- Observed real gap: 100.35689112337707 (Inspiron) vs 100.35689112337786 (Dell); difference 8e-13.
- Real run, per cell (R7, K10, K10x7): fires 0, 0, 0 on both; p 0.025 on both; largest copy gap
  0.21362849164655 / -2.48368537545304 / 1.50448725326352 (Inspiron) vs 0.21362849164581 /
  -2.48368537543325 / 1.50448725317852 (Dell), differences below 1e-10.
- Self-check: the 19 "gap" values (world observed gaps and copy-cell gaps) agree within 1.1e-8 in
  absolute size (largest difference -3.1489684055 vs -3.1489684158); the three "fires" counts in the
  self file are 13, 13, 8 on both.
- Every fire/no-fire call and the grade (EXCEEDS_CLOCK_CHAINS_UNCHECKED) is therefore the same.

The Inspiron outputs are committed beside the Dell ones as results/stage10d/inspiron_stage10d_real.json
and inspiron_stage10d_self.json (the versions come from that job's log, which is not published because
it holds local paths). So the 10D result reproduces across two machines and two numpy/scipy versions; the differences are
at the level of optimiser tolerance. This is a reproducibility check, not a new test. The starling
7B-2 job (a UMAP/HDBSCAN pipeline) is the one whose labels did not reproduce; it is still running.

## Next

1. (done, see addendum above) Compare the Inspiron run of the same jobs number by number.
2. Register stage 10E: a two-level copy (a chain of song sections, each with its own phrase chain),
   with a self-check whose worlds are built so that they fire (stage-10D lesson: clock worlds made
   by C10 fire the strong verdict too rarely to calibrate anything).
