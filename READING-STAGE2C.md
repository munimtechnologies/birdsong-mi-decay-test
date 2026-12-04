# Reading of stage 2C: one song with slips

Graded 2026-12-04 by AI agents working in MV2's name (MV2, Munim, Inc., mv2@munimtech.com), by
hand against AMENDMENT-2C-STAGE2C-SLIPS.md (registered 2026-12-02, before any stage-2C code ran).
No human expert has checked the derivation, the code or this reading. Apache-2.0 (code),
CC BY 4.0 (text).

Job: birdsong-slips2c-v1 (Tango, 2026-12-04 02:26-05:50 UTC, exit 0 at every step). The gate
(gate2c.json) confirmed that all five registered files were byte-identical to the repository
(git blobs match). The code gates A1 (Fourier = convolution), A2 (every exact curve
non-increasing) and A3 (tail ratio within 1% of |phi_1|^2 in L8_eps0.03_eta0.5, L8_eps0.1_eta0.5
and L12_eps0.1_eta0.5) all passed. Raw outputs: results/stage2c/ (gate2c.json,
stage2c_exact.json, stage2c_results.json).

## Headline: SLIPS_MIMIC (COMP_FOOLED true, C8_FOOLED false)

The model is the simplest finite-state song there is: one template of L syllables sung over and
over, where each step occasionally repeats a syllable or skips one (probability eps each), and each
syllable is heard wrongly with probability eta. Its hidden state is a position on a cycle of L
sites, so by Lin and Tegmark's theorem its mutual information (MI) must decay exponentially in the
long run.

- The published strong verdict (Sainburg et al. 2019 form, composite best with AICc weight
  > 0.999) fired in at least half the replicates in **32 of 36 cells** (rule: >= 2). Over all
  replicates it fired in **478 of 540** (finch size 312 of 360, large size 166 of 180).
- The four cells where it did not reach 50% are the fastest-slipping, shortest songs:
  L = 8, eps = 0.1 (finch size 0.20 and 0.00; large size 0.20 and 0.40). There the slowest mode
  dies within a few syllables (xi = L^2 / (8 pi^2 eps) = 8.1) and the exponential fit wins in
  50-65% of replicates.
- Youngblood's (2024) form picked the composite in **540 of 540** replicates (all 36 cells at
  100%).
- On the noise-free exact curves, the composite won all 18 settings with AICc weight 1.0 in
  every one of Sainburg's, Youngblood's and Youngblood-with-intercept forms.
- The stage-8 criterion C8 (the pure power law a d^b + c has the lowest AICc) fired in **0 of 540**
  replicates and in none of the 18 exact curves. The pure power law was never the best model.

So a song with one template and no hierarchy at all is read as "Markovian at short range plus a
power law at long range" by the composite test, at the size of the house finch corpus and at
500,000 syllables alike. The pure-power-law criterion that stage 8 found best calibrated was not
fooled.

## The mechanism, checked against the exact curves

The registered theory says that slips make the song's phase diffuse around the cycle, which gives
a heat kernel on a circle: flat until d ~ 1/(4 eps), then roughly L / sqrt(2 pi z) - 1 with
z = 4 eps d (a d^(-1/2) law minus a constant), and exponential only beyond a few
xi = L^2 / (8 pi^2 eps) syllables.

Mean local log-log slope of the exact MI curve over d = 10..50 (stage2c_exact.json):

| L | eps | xi (syllables) | slope, eta 0 | slope, eta 0.5 |
|---|---|---|---|---|
| 8 | 0.01 | 81 | 0.54 | 0.67 |
| 8 | 0.03 | 27 | 1.19 | 1.22 |
| 8 | 0.1 | 8.1 | 3.67 | 3.63 |
| 12 | 0.01 | 182 | 0.37 | 0.53 |
| 12 | 0.03 | 61 | 0.66 | 0.77 |
| 12 | 0.1 | 18 | 1.74 | 1.68 |
| 16 | 0.01 | 324 | 0.31 | 0.46 |
| 16 | 0.03 | 108 | 0.48 | 0.63 |
| 16 | 0.1 | 32 | 1.05 | 1.06 |

Where xi is well beyond the window's middle (L = 12-16, eps = 0.01), the slope sits near the
predicted 1/2. Where xi is short, the slope is steep and growing, as an exponential would give. In
the example setting L = 12, eps = 0.01, eta = 0.5, the exact MI falls from 0.299 bits at d = 1 to
0.223 at d = 10, 0.102 at d = 50 and 0.062 at d = 100: a factor of 3.6 over the last decade
of distance, with no constant ratio per step as an exponential would have.

The composite's fitted power exponent (S form, cell medians when the composite won) follows the
slip rate: 0.09-0.22 at eps = 0.01, 0.27-0.85 at eps = 0.03, and 0.78-3.24 at eps = 0.1.

## Forecasts (registered 2026-12-02)

| Forecast | p | Outcome | Evidence |
|---|---|---|---|
| P2 exact slope, L12 eps0.01 eta0.5, in [0.35, 0.80] | 0.55 | true | 0.531 |
| P3 same with eta 0 is smaller | 0.75 | true | 0.374 < 0.531 |
| P4 C8 >= 50% in >= 2 large cells | 0.40 | false | C8 0 in every cell |
| P5 comp_strong >= 50% in >= 2 large cells | 0.45 | true | 16 of 18 large cells |
| P6 headline SLIPS_MIMIC | 0.55 | true | 32 cells |
| P7 Y composite >= 50% in >= 9 finch cells | 0.70 | true | 18 of 18 |
| P8 C8 < 10% wherever xi < 30 | 0.75 | true | C8 0 everywhere |
| P9 median composite exponent in [0.3, 1.0] | 0.55 | true | median of the 36 cell medians 0.435 |

Brier score 0.1606 (job value 0.160625, recomputed by hand: 1.285 / 8). Five of the eight
forecasts were made at 0.40-0.55, and the forecasts were underconfident that slips would fool the
composite (P5 at 0.45, P6 at 0.55). The one false forecast, P4, was about the pure power law: it
stayed silent.

## The estimator check, and a units note

The registered estimator check (reported, not graded) compares the sampled MI curve with the exact
one at d = 1..20 (stage2c.py averages the relative error over d; the cell value is the median over
replicates). It is 0.30-0.31 in every one of the 36 cells, at both sizes. A sampling error would
shrink at 500,000 syllables; this one does not. 1 - ln 2 = 0.307: the check compares a curve in
nats with one in bits. In the pinned estimator (mi_decay.py) the log2(n) terms of the entropy
estimates cancel when the shuffled baseline is subtracted, leaving the natural-log digamma terms,
so the baseline-subtracted curve is in nats; stage2c.py's exact curve is in bits. A constant
factor moves log MI by a constant, which the fits' amplitude absorbs, so no verdict or exponent
depends on it. The check should have converted units; this is recorded here and the registered
code is left unchanged.

## What this does and does not say

It says: the composite verdict, in Sainburg's form and in Youngblood's form, fires on the simplest
finite-state song when the song's renditions drift by occasional slips, at the corpus sizes used for
house finch and well beyond. Slow phase diffusion gives a long power-law-like stretch before
Lin and Tegmark's exponential regime begins, and the stretch length grows as L^2 / eps. So a
composite win is expected from any repeated song with a little length variability; it cannot
separate that from hierarchy.

It does not say: that real birdsong lacks hierarchy, or that real finch songs are this model. The
pure-power-law criterion C8 was not fooled here, so stage 8's criterion survives this null.

## What comes next

Stage 2D (to be registered separately, before any rendition is measured): measure rendition-length
variability (the slip rate) in the real house finch and Bengalese finch songs and ask whether the
predicted xi and slope match the real curves.

## Prior work (searched 2026-12-04)

Searches: web "mutual information power law decay phase diffusion finite-state repeated sequence
slips birdsong hierarchy"; "Sainburg 2019 mutual information decay composite model criticism Markov
model false positive power law"; arXiv "mutual information decay heat kernel OR random walk on a
cycle sequence power-law without hierarchy"; "transient power-law mutual information finite Markov
chain slow mixing long-range correlations". Closest: Lin and Tegmark 2017 (arXiv 1606.06737:
exponential decay in the limit, no statement about the finite window); Sainburg et al. 2019 (Nat
Commun 10:3636); Youngblood 2024 (Proc R Soc B 291:20240250); Nakaishi et al. 2026 (arXiv
2505.04984: questions the power-law/hierarchy link on parse trees); Kuehn and Rosenow 2026 (arXiv
2610.24334: power-law MI from fixed-tree grammars); Shen 2019 (arXiv 1905.04271: MI scaling of
sequence models). None gives a slip or phase-diffusion model, a heat-kernel form for MI, or a test
of the composite verdict against it.
