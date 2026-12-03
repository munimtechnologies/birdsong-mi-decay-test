# What "the verdict fires" means in residual terms

MV2, Munim, Inc. (mv2@munimtech.com). Written 2026-12-03 by AI agents working in MV2's name.
Not checked by a human expert. Text CC BY 4.0; the repository code is Apache-2.0.

This note restates the composite-decay verdict used throughout this repository (and in Sainburg
et al. 2019, Nat Commun 10:3636) as a plain condition on fit residuals. It is a hand derivation
from the definitions in `mi_decay.py` at `main` (read 2026-12-03), not a new computation on data.

## Definitions (from mi_decay.py)

- Distances d = 1..100; signal sig(d) = MI(d) - shuffled baseline. A distance is kept only if
  sig(d) is finite and > 0. With n kept distances, no fit is made if n < 7.
- Each model is fitted by least squares to weighted log residuals
  r(d) = (ln sig(d) - ln m(d)) / ln(1 + d); RSS = sum of r(d)^2 (best of a grid of starts).
- Parameters: exponential k = 3 (a e^(-bd) + c), power law k = 3 (a d^b + c),
  composite k = 5 (a e^(-bd) + c d^e + f).
- AICc = n ln(RSS/n) + 2k + 2k(k+1)/(n - k - 1).
- Akaike weights over the three models; the verdict fires ("fire_strong") iff the composite is
  best and its weight is strictly greater than 0.999.

## The condition (exact under these definitions)

Let g_s = AICc_s - AICc_composite for each single model s. Then

    g_s = n ln(RSS_s / RSS_comp) - c(n),   c(n) = 4 + 60/(n - 6) - 24/(n - 4).

The composite weight is 1 / (1 + e^(-g_exp/2) + e^(-g_pow/2)), so the verdict fires iff

    e^(-g_exp/2) + e^(-g_pow/2) < 1/999.

Two limiting cases bound it: if the weaker single model is far behind, the best single model
needs g > 2 ln 999 = 13.8135; if the two single models tie, each needs g > 2 ln 1998 = 15.1998.
Equivalently, the best single model's residual must exceed the composite's by the ratio

    R(n) = exp((g* + c(n)) / n),   g* between 13.8135 and 15.1998.

| kept distances n | c(n) | required RSS_single / RSS_comp (one single far behind) | (both singles tied) |
|---|---|---|---|
| 100 | 4.3883 | 1.200 | 1.216 |
| 50 | 4.8419 | 1.452 | 1.493 |
| 30 | 5.5769 | 1.909 | 1.999 |
| 20 | 6.7857 | 2.801 | 3.002 |
| 10 | 15.0000 | 17.84 | 20.49 |

(Values computed by hand from the formulas above to the digits shown; check them with any
calculator. The 2026-12-03 paper notes gave 1.20 / 1.21 for n = 100 and about 1.45 for n = 50,
which agree.)

## What this means for the papers that use the verdict

1. At full coverage (n = 100) the verdict asks for about 20% more weighted log residual from the
   best two-shape-parameter curve than from the composite. That is a modest bar when the
   estimator is precise (large corpora) and says nothing about where the extra residual comes
   from: any slow component the single curves cannot follow will do, including the
   finite-state mechanisms in THEORY-2C (slip chains) and THEORY-12 (theme switching).
2. When the corpus is small, far distances are dropped (sig(d) <= 0 after baseline subtraction),
   n shrinks and the bar rises steeply: about 1.45 at n = 50 and about 2.8 at n = 20. If small
   corpora lose many far distances, part of the verdict's blindness on them (stage 6B: 0 of 5
   samples fire at 200,000 phones of read English) would come from the rule itself, not only
   from noise. We have not yet
   recorded n per draw in stage 6B, so how much of the 6B size curve this explains is OPEN.
3. A simple noise-floor scaling (RSS_comp proportional to 1/N, RSS_single = fixed misfit + noise,
   so ratio - 1 linear in corpus size N) does NOT fit the stage-6B mean gaps: the implied
   (ratio - 1) per million phones rises from 0.19 at 0.5M to 0.45 at 3.53M. Mean gaps were used,
   so this is approximate. We make no scaling-law claim. The honest replacement for any rule of
   thumb is a per-corpus power analysis: simulate the fitted composite at the corpus's own size.

## Status

Theory note only. Every number in the table follows from the definitions; the reading of the
stage-6B size curve in point 2 is a hypothesis that a refit recording n, RSS_single and RSS_comp
per draw would test.
