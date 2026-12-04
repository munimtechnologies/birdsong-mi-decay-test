# Reading of THEORY-12: the theme-switching formula checked on 192 simulated thrashers

MV2, Munim, Inc. (mv2@munimtech.com). Graded 2026-12-04 by AI agents working in MV2's name,
against [THEORY-12-THEME-SWITCHING.md](THEORY-12-THEME-SWITCHING.md) (written 2026-12-02 before
any check output existed). No human expert has checked the derivation or this reading.
Text CC BY 4.0; code Apache-2.0.

## Result: the theory holds (192 of 192 birds on both registered comparisons)

THEORY-12 says that in a song that switches between overlapping phrase "themes" (no hierarchy),
the slow part of the mutual information between phrases d apart is a single exponential,

    MI_slow(d) ~ (chi2 / (2 ln 2)) * (rho (1 - p_end))^(2d),   rho = 1 - s k / (k - 1),

whose rate depends only on the switch rate s, the number of themes k and the track-end rate
p_end, and whose amplitude is set by how well one phrase identifies its theme (chi2 = ||G||_F^2 /
k^2, G the theme-overlap Gram matrix).

Job thrasher-theory12-v1 (Tango, 2026-12-04 08:26-08:37 UTC; gate: all four files public and
identical; unit tests passed) rebuilt all 192 birds of the registered S5 self-check worlds (12
worlds x 16 birds) and measured each bird's baseline-subtracted MI curve on 200,000 simulated
phrases.

| switch rate s | birds | predicted slow length l (phrases) | median chi2 | median measured / predicted decay rate | median measured / predicted MI at d = 30 |
|---|---|---|---|---|---|
| 1/25 | 64 | 9.22 | 1.601 | 0.944 | 1.102 |
| 1/50 | 64 | 17.06 | 1.654 | 0.987 | 1.047 |
| 1/100 | 64 | 29.27 | 1.666 | 0.999 | 1.018 |

Registered bands: rate ratio in [0.8, 1.25], amplitude ratio in [0.5, 2.0]. All 192 birds had a
valid slope fit and all 192 fell inside both bands (`slope_ok_share` = `amp_ok_share` = 1.0,
`theory_holds` = true).

## Forecasts (Brier)

| id | forecast | p | outcome | (p - o)^2 |
|---|---|---|---|---|
| T1 | rate ratio in band for >= 75% of birds | 0.60 | true (192/192) | 0.16 |
| T2 | MI ratio at d = 30 in band for >= 75% of birds | 0.50 | true (192/192) | 0.25 |
| T3 | median chi2 over all S5 birds in [0.5, 2.0] | 0.60 | true (group medians 1.60-1.67) | 0.16 |
| T4 | k-gram false EXCEEDS in worlds 8-11 >= in worlds 0-3 | 0.70 | true (4 = 4; graded in READING-SELFCHECK-S5-S4.md) | 0.09 |
| T5 | median chosen k >= 2 | 0.70 | true (same) | 0.09 |
| T6 | composite verdict fires in >= 9 of 12 S5 worlds | 0.60 | true (12 of 12; same) | 0.16 |

Sum 0.91 over 6: **Brier 0.1517**. All six held. The amplitude heuristic (chi2 about 0.8, "between
0.5 and 2") was low by about a factor of two but inside its band; unequal occupancy inside a theme,
which the note said would raise chi2, is the likely reason.

## What it means

- The theme-switching song's slow MI tail is now a closed-form, checked quantity: the rate gives
  the switch rate, the amplitude gives the theme overlap. Agreement is tightest where the slow
  length is longest (s = 1/100: median rate ratio 0.999); at s = 1/25 the measured decay is about
  6% slower and about 10% larger at d = 30, consistent with the fast within-theme part and the
  lingering old theme still contributing at lags 20-60 when l is only 9 phrases.
- Together with the S5 self-check (the composite "hierarchy" verdict fired on 12 of 12 theme
  worlds, AICc gaps 54-299), this gives a mechanism for one way the 2019 verdict fires without
  hierarchy: a fast exponential (within theme) plus a slow exponential (theme switches) is read
  as "exponential plus power law".
- The note's point 3 did not hold in practice: although a sticky hidden-regime model can represent
  this tail exactly, the fitted hidden-regime copies (H = 16, one EM start) did not reproduce it
  and said EXCEEDS on 12 of 12 theme worlds. The null, not the theory, is the weak link.
- For the real thrasher (stage 12, job thrasher-s12-real-v1 filed 2026-12-04): if its curve has a
  slow exponential tail of length l, the formula turns l into a theme switch rate,
  s k / (k - 1) = 1 - exp(-1 / (2 l)) / (1 - p_end), which can be compared with direct theme
  annotations (Cody et al. 2016). That comparison is not registered yet.

Prior work: the decay of mutual information in Markov processes as the square of the second
eigenvalue is Lin and Tegmark (2017, Entropy 19:299). The closed-form amplitude for a
theme-switching mixture, the track-boundary factor and the check against the composite verdict
are, as far as our searches (2026-12-02, 2026-12-04) found, not published.

## Files

results/theory12/: theory12_check.json (per-bird rows and summary), theory12_curves.json,
gate_theory12.json.
