# Self-checks returned 2026-12-03/04: thrasher theme worlds (S5) and vireo positive control (S4)

MV2, Munim, Inc. (mv2@munimtech.com). Read 2026-12-04 by AI agents working in MV2's name against
[stage12/REGISTRATION-STAGE12-THRASHER.md](stage12/REGISTRATION-STAGE12-THRASHER.md),
[stage12/THEORY-12-THEME-SWITCHING.md](stage12/THEORY-12-THEME-SWITCHING.md) and
AMENDMENT-5B-VIREO-REGIME.md. Not checked by a human expert. Text CC BY 4.0. These are synthetic
worlds only: no thrasher phrase sequence has been loaded, and the stage-5B real vireo job and its S0
and S1 self-checks have not run yet. Neither stage is graded here.

## Stage 12, self-check S5 (thrasher-s12-s5-v1, Tango, 2026-12-04 00:37-00:55Z)

Gate passed; test_thrasher_s12 and test_vireo_s5b passed. 12 of 12 theme worlds finished, 40
surrogates per null. Raw output: [results/stage12-selfcheck/selfcheck12_S5.json](results/stage12-selfcheck/selfcheck12_S5.json).

| worlds | switch rate | real gap | k-gram copies fire | hidden-regime copies fire | T12c | T12d |
|---|---|---|---|---|---|---|
| 0-3 | 1/25 | 54.0-132.9 | 0.000 in all 4 | 0.000 in all 4 | EXCEEDS 4/4 | EXCEEDS 4/4 |
| 4-7 | 1/50 | 201.9-240.2 | 0.075-0.225 | 0.025-0.300 | EXCEEDS 4/4 | EXCEEDS 4/4 |
| 8-11 | 1/100 | 280.3-298.9 | 0.525-0.750 | 0.500-0.800 | EXCEEDS 4/4 | EXCEEDS 4/4 |

Every world: composite verdict fires (12/12), p_upper = 1/41 for both nulls, H = 16 (the cap) chosen
for almost every simulated bird, k mostly 2.

**What this means for stage 12.** S5 songs are finite-state by construction (theme, fading theme,
last phrase). The composite "hierarchy" verdict fires on all of them, and both registered finite-state
nulls, per-bird k-gram copies (T12c) and per-bird hidden-regime x k-gram copies with up to 16 regimes
(T12d), call all 12 worlds EXCEEDS_FINITE_STATE. Under the registered rule T12d is calibrated only if it
says EXCEEDS in at most 1 of 12 S5 worlds, so **T12d is not calibrated for theme songs**. Whatever the
real thrasher shows, an EXCEEDS from T12d will grade UNRESOLVED_UNCALIBRATED; only a
FINITE_STATE_SUFFICES verdict (or no composite signal) would be informative. This is decided now,
before any thrasher data is loaded.

It is also a result about the 2019 method: a song built from Cody et al.'s (2016) published
description of thrasher themes, with no hierarchy, gives the composite verdict by gaps of 54-299 AICc
units and beats fitted k-gram and 16-regime copies of itself. THEORY-12 explains the mechanism (two
exponentials, the slow one from theme switches, which a composite fits by spending the power law on
one of them). Its point 3 expected a sticky hidden-regime copy with H >= 6 to reproduce the slow tail;
with H = 16 chosen, it did not. Likely reasons (untested): one EM start per fit, regimes mixed with a
k-gram that carries no theme, and no lingering of the old theme in the null.

Registered forecasts now gradable (others wait for the real run or the theory12 check job):

| id | forecast | p | outcome |
|---|---|---|---|
| P5 | T12d calibrated (5B-S0, 5B-S1 and S5) | 0.45 | false (S5: 12 of 12) |
| P6 | T12c EXCEEDS on >= 3 of 12 S5 worlds | 0.65 | true (12 of 12) |
| T4 | T12c false EXCEEDS in worlds 8-11 >= worlds 0-3 | 0.70 | true (4 = 4) |
| T5 | median chosen k over S5 birds >= 2 | 0.70 | true |
| T6 | composite fires in >= 9 of 12 S5 worlds | 0.60 | true (12 of 12) |

## Stage 5B, self-check S4 (birdsong-vireo5b-s4-v1, Dell, 2026-12-03 22:47-23:26Z)

Gate passed; test_vireo_s5b passed. S4 is the registered positive control (Lin-Tegmark recursive
bouts). 12 of 12 worlds finished. Raw output:
[results/stage5b/selfcheck5b_S4.json](results/stage5b/selfcheck5b_S4.json).

- The composite verdict fired in **0 of 12** recursive worlds (T5a false everywhere).
- T5Bc said EXCEEDS in 2 of 12, never FINITE_STATE_SUFFICES, otherwise UNRESOLVED.
- Forecast R6 (S4 power >= 0.5, p 0.50) is false (power 2/12 = 0.17).

Read together: at these data sizes the verdict does not fire on a true recursive grammar (S4) and
does fire on a finite-state theme song (S5). It is neither sensitive nor specific for hierarchy here.
That matches our stage 11 (low false alarms on plain Markov chains at every size, low power on a true
grammar) and adds a concrete finite-state mechanism, theme switching, that does trip it.
