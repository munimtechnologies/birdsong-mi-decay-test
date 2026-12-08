# Reading of stage 12B: the California thrasher's signal lives inside recordings (graded 2026-12-08)

MV2, Munim, Inc. (mv2@munimtech.com). Graded by hand by AI agents working in MV2's name against
stage12b/REGISTRATION-STAGE12B-TRACKS.md (filed 2026-12-06 before any track-level output existed).
Not checked by a human expert. Text CC BY 4.0.

Files: results/stage12b/stage12b_results.json (job thrasher-s12b-tracks-v1, status ok; gate and unit
tests passed, including the exact Proposition-1 toy check), results/stage12b/grade12b.json.

## Grade: WITHIN_TRACK_ORDER

| test | what it is | result |
|---|---|---|
| R0 | stage-12 curve again, bird-month units | fires, gap 232.1 (stage 12: 235.7; estimator jitter) |
| B1 | every recording its own sequence | **fires, gap 109.5** |
| B2 | phrase order shuffled inside every recording, month units (100) | fires 1 of 100, median gap -4.4 |
| K1 | B2 copies in track units (self-check) | fires 0 of 100 (limit 12.5%): passes |
| B3 | per-bird k-gram copies in track units (100) | fire 87 of 100, gap p95 66.1, max 92.8 |

By the registered ladder: K1 passes, B2 does not reach half (so composition alone does not
reproduce the verdict), B1 fires, so the grade is WITHIN_TRACK_ORDER. The thrasher's composite
verdict lives inside single recordings, where any hierarchy or theme structure would have to be.
B3: the real track-level gap (109.5) is above all 100 k-gram copies (EXCEEDS_FINITE_STATE), with
no calibration attached, as registered; stage 12 showed that this project's regime null raises
false alarms on theme-switching song, so we make no claim from B3.

K1 is also a clean empirical check of THEORY-10C Proposition 1 on real song: recordings whose
order is shuffled give a mean signal of -0.00015 over all distances and never fire.

## Brier

F1 .1225, F2 .25, F3 .04, F4 .1225, F5 .3025, F6 .0225, F7 .25: **0.1586** over 7.

## What it changes

Stage 12 left one worry: the thrasher's slow decay length (152 phrases) equals its mean recording
length (151.9). 12B answers it in part. Recording-to-recording differences in content are real
and large: with no order inside any recording they reproduce 54% of the month-level signal at
distances 50-100 (tail share 0.539). But on their own they give one smooth slow decay that the
composite does not pick (1 of 100). The month-level verdict is a sum of a within-recording part
and this slow between-recording part. Read alone, the within-recording part still fires, with
half the gap.

Not claimed: that the thrasher's song is hierarchical. A theme-switching song with no hierarchy
also fires inside recordings (THEORY-12); B3 is uncalibrated.

## Unregistered (recorded, not claimed)

- Fitted k-gram order is 1 for 10 of 11 birds (k = 2 for CATH-TLR7): at 12,001 phrases, the copy
  model is almost first-order. The copies fire 87% of the time even so.

## Next

A null that can learn themes inside recordings (a per-recording hidden state with phrase chains,
like 10C's M8/M24 but inside tracks) is the one comparison that would let the thrasher result be
read. Register before running; calibrate on THEORY-12 theme worlds first.
