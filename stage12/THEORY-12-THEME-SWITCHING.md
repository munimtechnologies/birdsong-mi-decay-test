# THEORY-12: the information-decay curve of a theme-switching song

birdsong-mi-decay-test, stage 12 (California thrasher). Written 2026-12-02, **before** any output
of the stage-12 self-check job (thrasher-s12-s5-v1) or of the check job below existed, and before
any California thrasher phrase sequence was loaded. The derivation and predictions were made by
AI agents working in MV2's name (MV2 of Munim, Inc.). No human expert has checked them yet.
Licence: text CC BY 4.0, code Apache-2.0.

## Why this note

Stage 12 asks whether the "hierarchy" verdict that Sainburg et al. (2019, Nat Commun 10:3636)
read in California thrasher song (an exponential plus a power law in the mutual information (MI)
between phrases d apart) goes beyond what finite-state copies of the same birds produce. Thrashers
sing in themes: about 15-20 phrase types are "in play" at a time, themes overlap, start abruptly
and fade out (Cody et al. 2016). The registered self-check world S5 (thrasher_s12.ThemeThrasher)
builds such a song with no hierarchy at all. This note works out what MI curve that song should
have, so that the self-check can be read with a mechanism in hand rather than as a black box.

## Model (S5, without lingering)

k themes (k = 6). Before each phrase the theme switches with probability s to one of the other
k - 1 themes, chosen uniformly. Within a theme, phrases follow that theme's sparse first-order
chain over its 15-20 types (3 successors, weights 0.7/0.2/0.1), starting from an entry row when
the theme starts. A track ends with probability p_end = 0.005 per phrase, and a new track starts
in a random theme. Tracks of one session are joined end to end, as the registered analysis does.

## Result

Let mu_theta be the phrase-type occupancy of theme theta over one theme episode (the episode
continues with probability (1 - s)(1 - p_end) per phrase), p = (1/k) sum_theta mu_theta, and

    J0(a, b) = (1/k) sum_theta mu_theta(a) mu_theta(b),   delta(a, b) = J0(a, b) / (p(a) p(b)) - 1.

For lags d beyond the within-theme mixing time, the phrase pair distribution is the mixture

    P(x_0 = a, x_d = b) = p(a) p(b) [1 + r(d) delta(a, b)],
    r(d) = (rho (1 - p_end))^d,   rho = 1 - s k / (k - 1),

because the theme chain's two-time kernel is exactly 1/k + (1[theta' = theta] - 1/k) rho^d, and a
track boundary between the two phrases decouples them. So

    MI(d) = sum_ab p(a) p(b) (1 + r delta) log2(1 + r delta)  ~  r(d)^2 chi2 / (2 ln 2)  (small r),

    chi2 = sum_ab p p delta^2 = ||G||_F^2 / k^2,   G(theta, theta') = sum_a mu_theta(a) mu_theta'(a) / p(a) - 1.

G is the theme-overlap (Gram) matrix: G + 1 = k^2 C, where C(theta, theta') = E_a[q(theta|a)
q(theta'|a)] is the confusion matrix of guessing the theme from one phrase. G always has the
eigenvalue 0 on the all-ones vector. Disjoint themes give G = kI - J and chi2 = k - 1, the
maximum (chi2 information cannot exceed k - 1 by data processing through the theme). Identical
themes give chi2 = 0.

So the slow part of the MI curve is a **single exponential**, MI_slow(d) ~ A exp(-d / l) with

    l = -1 / (2 ln(rho (1 - p_end))),   A = chi2 / (2 ln 2) bits,

on top of a fast within-theme part. The decay *rate* is set only by the switch rate, the number
of themes and the track length. The *amplitude* is set by how well one phrase identifies its
theme. This is the general Markov result of Lin and Tegmark (2017, Entropy 19:299; MI decays as
the square of the second eigenvalue) made explicit for a theme-switching song, with the
amplitude in closed form and the track-boundary factor included.

### Numbers for the three registered S5 switch rates (k = 6, p_end = 0.005)

| switch s | rho | rho (1 - p_end) | MI decay rate per lag | slow length l (phrases) | 5 l |
|---|---|---|---|---|---|
| 1/25 (worlds 0-3) | 0.952 | 0.94724 | 0.1084 | 9.22 | 46 |
| 1/50 (worlds 4-7) | 0.976 | 0.97112 | 0.0586 | 17.06 | 85 |
| 1/100 (worlds 8-11) | 0.988 | 0.98306 | 0.0342 | 29.27 | 146 |

(Hand-computed: ln 0.952 = -0.049190, ln 0.976 = -0.024293, ln 0.988 = -0.012073,
ln 0.995 = -0.005013.)

Amplitude estimate (heuristic, uniform occupancy): with 6 themes of 15-20 types drawn from 60,
a type inside one theme lies in 1 + Binomial(5, 0.29) themes, so trace(C) = E[1/(1 + B)] = 0.50
(1.0 for disjoint themes). Spreading the remaining 0.33 evenly over the five non-trivial
eigenvalues gives chi2 = 36 x 5 x 0.0666^2 = 0.80, so A ~ 0.6 bits. Unequal occupancy within a
theme makes phrases more diagnostic and raises chi2, so we expect chi2 between 0.5 and 2.

With about 19,000 pooled phrases per world (the registered S5 size), the plug-in noise of a
baseline-subtracted MI point is a few thousandths of a bit, so the slow component stays visible
out to about 5 l: roughly d = 46, 85 and beyond the 100-lag window for the three switch rates.

### What it means for the stage-12 tests

1. **Two exponentials read as "hierarchy".** Over lags 1-100 the curve is a fast exponential
   (within theme) plus a slow exponential (themes). A single exponential plus a constant cannot fit
   both. The composite model (exponential + power law + constant) can, by spending the power law on
   one of the two exponentials, so we expect the composite verdict to fire on S5 songs that contain
   no hierarchy at all, most clearly where l is long.
2. **What a k-gram copy keeps.** A fitted k-gram copy has no theme variable. It keeps the theme
   only as long as its last k phrases identify the theme. With themes this overlapping (82% of a
   theme's types are shared with another theme), one phrase rarely does, so a first-order copy
   should lose the theme within a few phrases. Two phrases (a valid transition) usually do, so a
   k = 2 copy should leak the theme at a few percent per phrase. This leak adds to the true switch
   rate, so k-gram copies should have a *shorter* slow length than the song. The gap is largest at
   s = 1/100, where the leak is comparable to or larger than the true rate, and smallest at
   s = 1/25. This is a heuristic argument, not a derivation.
3. **What the hidden-regime copy (T12d) can do.** The slow component is a theme-level *unigram*
   correlation (J0), exactly what a sticky hidden regime with regime-specific phrase
   distributions represents. If held-out likelihood picks H >= 6 for most birds, T12d should
   reproduce the slow tail. If it picks H = 0 or 2 (too little data per bird to pay for the
   regimes), it should not.
4. **For the real thrasher.** If thrasher song is theme-driven in this way, the slow tail length
   l of its MI curve estimates the theme switch rate: s (k/(k - 1)) = 1 - exp(-1/(2 l)) / (1 - p_end).
   That turns a "hierarchy" signal into a measurable behavioural quantity that can be compared
   with direct theme annotations (Cody et al. 2016). Sainburg et al. (2019) reported that for the
   thrasher the exponential gives way to the power law after only about 2 phrases. That fits a
   fast within-theme component that dies almost at once and a slow theme component behind it.

## Check job (thrasher-theory12-v1) and forecasts

theory12.py rebuilds every S5 bird exactly as the registered self-check does (same generator, same
rng stream, thrasher_s12.py read from registering commit 49b9ca9). It computes the prediction above
from each bird's parameters and measures the baseline-subtracted plug-in MI curve on 200,000
simulated phrases of that bird. Comparisons (registered here): the decay rate of ln MI fitted over
lags 20-60 where the measured curve exceeds 0.002 bits (at least 5 lags), measured / predicted,
must fall in [0.8, 1.25]; the measured / predicted MI at d = 30 must fall in [0.5, 2.0]. The
theory "holds" if both hold for at least 75% of the birds with a valid fit.

Forecasts (probabilities set now, graded later; MV2's past record shows he overrates his own
calibration, so these are deliberately modest):

| id | forecast | graded by | p |
|---|---|---|---|
| T1 | decay-rate ratio in [0.8, 1.25] for >= 75% of fitted birds | theory12_check.json | 0.60 |
| T2 | MI ratio at d = 30 in [0.5, 2.0] for >= 75% of birds | theory12_check.json | 0.50 |
| T3 | median chi2 over all S5 birds in [0.5, 2.0] | theory12_check.json | 0.60 |
| T4 | T12c (k-gram) false EXCEEDS in worlds 8-11 >= in worlds 0-3 | selfcheck12_S5.json | 0.70 |
| T5 | median chosen k over S5 birds >= 2 | selfcheck12_S5.json | 0.70 |
| T6 | T12a (composite verdict) fires in >= 9 of 12 S5 worlds | selfcheck12_S5.json | 0.60 |

What could break the theory: lingering (the old theme keeps supplying phrases for up to 20
phrases; that is a share of about 2.5 x s of all phrases, so about 10% at s = 1/25) blurs the switches and should
lower the amplitude a little without changing the rate. Within-theme chains that are reducible
or periodic (random sparse rows can produce them) keep memory for a whole episode, decaying at
(1 - s)(1 - p_end) instead of rho (1 - p_end), about 20% slower than predicted.

## Files

- stage12/theory12.py, stage12/test_theory12.py: the prediction, the simulation check, and unit
  tests (disjoint themes give chi2 = k - 1 and MI = log2 k at r = 1; identical themes give 0; the
  exact mixture MI matches r^2 chi2 / (2 ln 2) for small r; the S5 birds are rebuilt exactly).
- Results: results/theory12/ once thrasher-theory12-v1 has run.
