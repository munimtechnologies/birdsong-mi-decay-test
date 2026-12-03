# Reading of stage 10 (canary song): EXCEEDS_TESTED_FINITE_MEMORY

MV2, Munim, Inc. (mv2@munimtech.com). Read 2026-12-03 by AI agents working in MV2's name, from
the finished run's own output files, against the rules in AMENDMENT-10-CANARY.md (registered
2026-11-30, before any canary data were read). Not checked by a human expert. Text CC BY 4.0.

## Run

- Ran 2026-11-30 03:13-13:19 UTC on MV2's Inspiron runner (batch 11). Gate: plan, code and the
  mi_decay_null package equal to GitHub main (results/stage10/gate10.json). Unit tests: 10 of 10
  passed. Finished with STATUS OK.
- Data: Cohen canary annotations, Zenodo record 5956980 (CC0 1.0), birds llb3, llb11, llb16, read
  by HTTP range requests (sha256 of each annotation CSV in results/stage10/stage10_results.json).
- The 600-minute budget stopped the surrogate rounds at 22 per syllable-level cell and 21 per
  phrase-level cell (39 planned). The registered minimum for a graded cell is 19, so every cell is
  graded. With 22 surrogates the smallest possible p is 1/23 = 0.0435.

## Data

| bird | songs | syllables | syllable types | phrases | mean phrase length |
|---|---|---|---|---|---|
| llb3 | 2,655 | 353,371 | 20 | 16,109 | 21.94 |
| llb11 | 2,031 | 326,615 | 27 | 22,797 | 14.33 |
| llb16 | 1,452 | 244,528 | 30 | 15,080 | 16.22 |
| all | 6,138 | 924,514 | 30 | 53,986 | 17.13 |

## Observed verdicts

| sequence | kept distances | best model | gap (AICc exp - composite) | fires |
|---|---|---|---|---|
| syllables, 3 birds pooled | 100 | composite | 100.36 | yes |
| phrases, pooled (d = 1-30) | 18 | exponential | -7.29 | no |
| llb3 syllables | 100 | composite | 72.65 | yes |
| llb11 syllables | 100 | composite (weight 0.975) | 7.30 | no |
| llb16 syllables | 100 | composite | 14.82 | yes |

## Finite-memory copies (per bird, then pooled like the real data)

| arm | null | order | copies | copies firing | largest copy gap | p |
|---|---|---|---|---|---|---|
| B | syllable k-gram chain | 1 | 22 | 0 | -4.71 | 0.0435 |
| B | syllable k-gram chain | 2 | 22 | 0 | -4.70 | 0.0435 |
| B | syllable k-gram chain | 3 | 22 | 0 | -4.67 | 0.0435 |
| D | phrase-length-preserving semi-Markov | 1 | 22 | 0 | -4.42 | 0.0435 |
| D | phrase-length-preserving semi-Markov | 2 | 22 | 0 | -2.87 | 0.0435 |
| D | phrase-length-preserving semi-Markov | 3 | 22 | 0 | 0.47 | 0.0435 |
| C | phrase k-gram chain (phrase level) | 1, 2, 3, 5 | 21 each | 0 | (observed does not fire) | - |

## Grade (registered rules, first match)

- Arm B: observed fires; p = 0.0435 <= 0.05 at k = 1, 2, 3, so no order matches:
  **EXCEEDS_TESTED_FINITE_MEMORY**.
- Arm D: same: **EXCEEDS_TESTED_FINITE_MEMORY**.
- Arm C: the phrase-level observed verdict does not fire: **NO_FIRE**.
- Registered reading for "P1 true, B and D both EXCEED": canary song beats every tested
  finite-memory family, and the stage-8B caveat is reported (below).

Forecasts: P1 pooled syllable verdict fires (0.80): TRUE. P2 arm B exceeds (0.70): TRUE. P3 arm D
matched at some k <= 3 (0.50): FALSE. P4 phrase-level verdict fires (0.35): FALSE. P5 all three
birds fire (0.55): FALSE (llb11's composite weight is 0.975). Brier 0.161 over 5 graded.

## What the numbers say beyond the label (descriptive, not graded)

1. The margin is far larger than the p-value shows. The real gap is 100.36; no copy in any cell
   comes within 99 AICc units of it. The p-value is capped by the 22 copies.
2. Why the copies are silent (inferred from the stored gaps, exact arithmetic): every arm-B copy
   gap equals -c(n) = -(4 + 60/(n-6) - 24/(n-4)) for an integer n between 55 and 61 (for example
   -4.7236 is n = 57, -4.7385 is n = 56, -4.6825 is n = 60). That is the value of the gap when the
   composite fit collapses onto the exponential (equal residuals), with only 55-61 distances
   keeping positive signal. So the k-gram copies' information falls into the noise by about 55-61
   syllables, while the real song keeps positive signal at all 100 distances (0.0475 bits at
   d = 100). The rule itself is explained in notes/VERDICT-THRESHOLD.md.
3. At the phrase level the real signal reaches the noise at about 12 phrases (first non-positive
   value at d = 13), and only 18 of 30 distances are kept, where the rule needs a residual ratio of
   roughly 3 or more (notes/VERDICT-THRESHOLD.md): the phrase-level test is close to blind here.

## What this does and does not show

- First result in this study where a species' song clears the verdict by a wide margin AND none
  of its per-bird finite-memory copies (syllable k-grams to order 3, phrase semi-Markov chains
  with phrase memory to 3 and the bird's own phrase lengths) come close.
- It does not show hierarchy. Stage 8B found that long memory without hierarchy also fires the
  verdict, and the tested memories are short. Markowitz et al. (2013, PLoS Comput Biol 9:e1003052,
  "Long-range order in canary song") found canary phrase transitions that depend on up to several
  phrases back and modelled them with prediction suffix trees, which are finite-state models with
  longer, variable memory. Our result is consistent with that work and does not test those models.
  Cohen et al. (2020, Nature, "Hidden neural states underlie canary song syntax") report that
  canary phrase context dependence is captured by about a third-order chain. Our arm D has phrase
  memory 3 but draws each phrase's length independently of context; Markowitz et al. report that
  phrase durations and later transitions are linked. That coupling is the first mechanism a
  follow-up null should add.
- No hidden-state self-check was registered for this stage (in Cassin's vireo, stage 5, a k-gram
  comparison of this kind was fooled by 10-state hidden Markov worlds in at least 2 of 9). The size
  of the canary margin makes a fooled comparison less likely but does not rule it out.
- Three birds from one lab; labels are pooled across birds as in the 2019 analysis, but every null
  is fitted per bird and pooled the same way, and two of three birds fire alone.

## Next (not registered yet)

A stage-10B null with longer phrase memory (variable-order phrase models in the style of
Markowitz et al. 2013) and a hidden-state self-check, before anything beyond "exceeds the tested
finite memory" is said.
