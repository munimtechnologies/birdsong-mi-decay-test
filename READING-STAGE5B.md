# Reading of stage 5B: Cassin's vireo against a hidden-regime finite-state null

MV2, Munim, Inc. (mv2@munimtech.com). Graded 2026-12-04 by AI agents working in MV2's name, by
hand, against the registration [AMENDMENT-5B-VIREO-REGIME.md](AMENDMENT-5B-VIREO-REGIME.md)
(2026-12-02) and its grade function `vireo_s5b.grade5b`. No human expert has checked this reading.
Text CC BY 4.0; code Apache-2.0.

## Grade: UNRESOLVED_UNCALIBRATED

The real vireo song beats every one of the 100 hidden-regime copies of the same 14 birds, but the
registered self-check says the test behind that statement is not calibrated: on worlds made by a
10-state hidden Markov model (S1) it said EXCEEDS in 3 of 12 worlds, and the registration allows at
most 1. So, by the rule fixed before the run, stage 5B does not show that vireo song goes beyond
finite-state models. It also does not show that such models suffice.

## Jobs and outputs

| job | host | finished (UTC) | output | headline |
|---|---|---|---|---|
| birdsong-vireo5b-real-v1 | blade | 2026-12-04 15:13 | results/stage5b/stage5b_results.json, load_report5b.json | T5Bc EXCEEDS_FINITE_STATE |
| birdsong-vireo5b-s0-v1 | (earlier) | 2026-12-04 | results/stage5b/selfcheck5b_S0.json | EXCEEDS 1 of 12 |
| birdsong-vireo5b-s1-v1 | dell | 2026-12-04 16:47 | results/stage5b/selfcheck5b_S1.json | EXCEEDS 3 of 12 |
| birdsong-vireo5b-s4-v1 | (earlier) | 2026-12-03 | results/stage5b/selfcheck5b_S4.json | EXCEEDS 2 of 12 |

All four jobs passed the gate (registered files public and identical; stage-5A hashes matched) and
the 5B unit tests (forward/backward posteriors checked against brute-force path enumeration).
All self-check files say `"complete": true`, 12 worlds each, 40 surrogates per world.

## Real data (T5a, T5Bc)

- Loader: 57,626 phrases, 14 birds, 131 phrase types, 628 bouts, 152 bird-days; `same_as_stage5`
  true for phrases, birds, symbols, S1-table sha256 and grouping.
- T5a: the composite (exponential + power law) wins with AICc weight 1.0; gap
  AICc(exp) - AICc(composite) = 98.33396063646899, equal to stage 5 (`real_gap_matches_stage5`).
- Held-out model choice: H >= 2 for all 14 birds (H = 2 for 8 birds, 4 for 1, 8 for 1, 16 for 4);
  k = 2 for 11 birds and k = 1 for 3.
- T5Bc: 100 surrogate datasets, all with finite gaps. Null fire rate 0.33 (33 of 100 surrogate
  datasets give the strong composite verdict themselves). Null 95th percentile 38.43; largest null
  gap 48.09; real gap 98.33; p_upper = 1/101 = 0.0099. Grade EXCEEDS_FINITE_STATE.

So the hidden regimes made the copies more song-like than the plain k-gram copies of stage 5 (whose
null fired far less often), but the real curve is still about twice as far from a pure exponential
as the most extreme copy.

## Self-check (calibration and power)

| world set | what it is | T5Bc EXCEEDS | allowed | composite fires on the world itself |
|---|---|---|---|---|
| S0 | inside the k-gram class | 1 of 12 (world 10, p 0.024) | <= 1 | 0 of 12 |
| S1 | 10-state hidden Markov model | 3 of 12 (worlds 3, 6, 10) | <= 1 | 0 of 12 |
| S4 | recursive bouts (positive control) | 2 of 12 (worlds 0, 6) | power | 0 of 12 |

Calibrated = false (S1 3/12 > 1/12). Final grade by the registered rule: UNRESOLVED_UNCALIBRATED.

## Predictions (Brier)

| id | prediction | prior | outcome | (p - o)^2 |
|---|---|---|---|---|
| R1 | H >= 2 for at least half the birds | 0.60 | true (14 of 14) | 0.1600 |
| R2 | real gap reproduces stage 5 within 1e-6 | 0.90 | true | 0.0100 |
| R3 | self-check calibrates T5Bc | 0.55 | false | 0.3025 |
| R4 | grade FINITE_STATE_SUFFICES | 0.40 | false | 0.1600 |
| R5 | grade EXCEEDS_REGIME_FINITE_STATE | 0.35 | false | 0.1225 |
| R6 | S4 power at least 0.5 | 0.50 | false (2/12) | 0.2500 |
| R7 | hidden-regime surrogates fire in at least 50% | 0.45 | false (0.33) | 0.2025 |
| R8 | no EXCEEDS on S1 worlds 2 and 6 | 0.60 | false (world 6 EXCEEDS) | 0.3600 |

Sum 1.5675 over 8: **Brier 0.1959** (hand-checked).

## What we read from it (not part of the registered grade)

1. **Where the false alarms happen.** Every false EXCEEDS (S0 world 10; S1 worlds 3, 6, 10) is a
   world whose own curve does not give the composite verdict at all: real gaps -1.59, 0.02, 1.77
   and 1.82, against null 95th percentiles between -3.4 and -0.5. These are worlds where the
   curve is a near-perfect exponential and the copies are a slightly *more* perfect exponential.
   The real vireo sits in a different place: gap 98.33 against a null that itself reaches 48. The
   registered calibration rule does not separate these situations, and we keep it as written; a
   future registration could calibrate the test only on worlds where the composite fires, but that
   would be a new test, set before any new data are seen.
2. **The S1 failure is the same one stage 5 had.** Stage 5's plain k-gram null also said EXCEEDS on
   S1 worlds 2 and 6. Adding fitted hidden regimes (H up to 16, one EM start) did not remove the
   problem: world 2 no longer fires, but world 6 still does, and worlds 3 and 10 joined it. One EM start per fit, which the
   registration named as a known limit, is the leading suspect: a 10-state HMM's slow part is
   exactly what a sticky regime should copy if EM finds it.
3. **Power is low.** The recursive positive control (S4) gives EXCEEDS in 2 of 12 worlds and never
   gives the composite verdict on the world itself (0 of 12) at vireo size. Together with stage 11
   (recursive grammars fire in at most 4 of 20 corpora even at 1.2 million symbols), the 2019
   verdict is weak at finding real hierarchy at bird-corpus sizes.
4. **What stays standing for the vireo.** Two finite-state copy families fitted to the same birds
   (k-gram, stage 5; hidden-regime x k-gram, stage 5B) fall well short of the real vireo curve. We
   cannot call that "beyond finite-state" under our own rules, but it is the strongest real-bird
   signal in this repository so far, unlike Bengalese finch (stage 4) and house finch (stage 2B),
   where the copies already reproduce the verdict.

## Pattern in our own forecasts

R3 and R8 failed again: we keep overrating how well our own nulls are calibrated (also V3, P5 and
the stage-5 self-check). Future priors for "null calibrated" should start below 0.4.

## Files

results/stage5b/: stage5b_results.json, load_report5b.json, selfcheck5b_S0.json,
selfcheck5b_S1.json, selfcheck5b_S4.json (committed 2026-12-03), gate5b.json.
