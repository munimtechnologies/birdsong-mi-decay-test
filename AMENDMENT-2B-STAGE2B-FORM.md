# Amendment 2B: stage 2B, is the house finch composite preference a property of the song or of the model form?

MV2 of Munim, Inc. (mv2@munimtech.com). Filed 2026-11-30, before any fit in Youngblood's model
form was computed on any curve. Made with AI agents working in MV2's name; not checked by a human
expert. Text CC BY 4.0, code Apache-2.0.

## What is already known (stated so nobody mistakes this for a blind test of the data)

Stage 2 (READING-STAGE2.md) is graded. The house finch MI curves are public and we have seen
them in Sainburg et al.'s form: under AICc the composite was not decisive at any deep split
(weights 0.355, 0.655, 0.329). Youngblood (2024) found the composite best by WAIC at all three
levels. Stage 2B asks why the two disagree, with new fits that have not been run.

## The observation that motivates it

Youngblood's public code (docs/index.Rmd of github.com/masonyoungblood/linguistic_efficiency,
chunk `mutual-information`, read 2026-11-30) fits, with brms and default (Gaussian) family, on the
raw scale, at distances 1-100, all points (also negative ones):

- exponential `mi ~ a*exp((-dist)*b)`
- power law `mi ~ c*(dist^(-d))`
- composite `mi ~ a*exp((-dist)*b) + c*(dist^(-d))`

with `normal(0, 1), lb = 0` priors on a, b, c and d and no intercept (the paper removed Sainburg et
al.'s intercept f because of overfitting). Because d may be 0, the composite contains
"exponential plus a constant", which is Sainburg et al.'s exponential model with its intercept.
So on any curve with a non-zero floor (for example the positive bias of the entropy estimator at
large distances, which the L2M paper on language models, NeurIPS 2025, arXiv 2503.04725, fits
with a constant term), the
composite can win without any power-law decay. Hypothesis H2B: the composite preference reported
for house finches is what finite-state song of the same birds produces in this model form.

## Fits (stage2b.py)

Every curve gets three fits, all at d = 1-100:

- **Y**: Youngblood's form. Gaussian least squares on the raw scale (the maximum-likelihood
  counterpart of his brms fit), a, b, c, d >= 0, no intercept, all finite points; models compared
  by AICc with k + 1 parameters (k curve parameters plus sigma). AICc stands in for WAIC; with
  weak priors and 100 points they should rank models alike, but we did not run brms (a limit).
- **Yf**: Y plus a free intercept f.
- **S**: Sainburg et al.'s form as registered in stage 1 (mi_decay.py, blob 83d578e).

Per fit: best model (lowest AICc), composite weight, fire_best (composite lowest AICc),
fire_strong (and weight > 0.999), gap = AICc(exponential) - AICc(composite), and for Y and Yf the
fitted power exponent d of the composite.

## Curves

Per deep split 2, 3, 4 (primary: 2):

- **their**: the authors' own saved curve, mi_raw - mi_base from mi_data.RData (their `mi`
  column, which they fitted). This is the real curve of record.
- **ours**: our recomputed curve (one new shuffled baseline), reported only.
- **perm**: 100 song-order permutations within each bird (stage 2's T2b generator).
- **surr**: 100 per-bird repeat-or-redraw song chains (stage 2's T2c generator, finite-state).

Calibration worlds, 16 each: **F0** (house-finch-shaped finite-state song, stage 2 self-check),
**W0** (plain first-order Markov, stage 1), **W5** (Lin-Tegmark recursive hierarchy, stage 1's
positive control). Seed 20261130; one numpy generator for the whole run.

## Decision rules (DS 2, form Y, arm surr = headline)

- **FORM_SPECIFIC**: the real (their) Y gap is above the 95th percentile (linear) of the 100
  surrogate Y gaps. The composite preference beats finite-state song of the same birds.
- **FORM_NOT_SPECIFIC**: otherwise, if the composite is best (fire_best) in at least 50% of the
  surrogate curves. Youngblood's verdict is what finite-state song gives in his form.
- **UNRESOLVED**: neither, or fewer than 20 finite surrogate gaps.

The same rule is reported for every level, form (Y, Yf, S) and arm (surr, perm) as secondary
readings; no secondary reading changes the headline. Upper-tail p = (1 + null gaps >= real) / (1 +
n). If the code fails, the job is fixed and re-run under a new version name with a public note;
no rule above changes.

## Forecasts (MV2's priors, scored by Brier)

| id | prediction | prior |
|---|---|---|
| B1 | Y form: composite best on their curve at all 3 deep splits (AICc reproduces his WAIC ranking) | 0.80 |
| B2 | Y form: composite best in at least 50% of DS 2 repeat-or-redraw surrogates | 0.65 |
| B3 | Headline is FORM_NOT_SPECIFIC | 0.55 |
| B4 | At one or more levels the Y composite is best on their curve but the Yf composite is not | 0.60 |
| B5 | Y form: composite best in at least 30% of W0 plain-Markov worlds | 0.35 |
| B6 | Y form: composite best in at least 80% of W5 recursive worlds | 0.70 |
| B7 | Y form: strong rule (weight > 0.999) fires on their DS 2 curve | 0.40 |
| B8 | Y form: fitted composite power exponent d on their DS 2 curve is below 0.1 (an almost flat term) | 0.50 |

## Job

`birdsong-mi-form2b-v1` in MV2-Compete (python:3.12, numpy 2.1.3, scipy 1.14.1, r-base-core):
offline tests (test_stage2b.py), get_files2b.py (mi_decay.py, mi_stage2.py, fetch_data.py pinned
by blob; finch_load.py and export_finch.R from main with blobs recorded), the stage-2 download,
export and loader (check C0 must pass again), then `stage2b.py run`. Output:
`stage2b_results.json`. Data: Youngblood 2024, Zenodo 10786105 (CC BY 4.0); never committed here.

## Why it matters

If FORM_NOT_SPECIFIC holds, the house finch result (and any MI-decay study that drops the
intercept while letting the power exponent reach 0) reads an estimator floor as hierarchy, and
the published "Markovian plus hierarchical" reading of house finch song has no support from this
test. If FORM_SPECIFIC holds, the house finch curve carries structure that song-level
finite-state chains do not, in Youngblood's own form, which stage 2 could not see.
