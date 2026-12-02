# Amendment 2C (stage 2C): one song with slips

Registered 2026-12-02, before any stage-2C code ran and before any curve, fit or simulation in
this stage was computed. MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in
MV2's name; no human expert has checked the plan or the derivation. Apache-2.0 (code), CC BY 4.0
(text).

## Why this stage

Stage 2B (READING-STAGE2B.md) found that the house finch composite verdict in Youngblood's model
form also fires on 100 of 100 per-bird finite-state song chains, with a real slow component
(fitted power exponent 0.62), and that a one-song memory over songs of about 12 syllables
reproduces it. The chains keep each bird's own renditions intact. Renditions of one song type
differ by a syllable here and there, so stringing them together makes the position inside the
song drift. This stage asks whether that drift alone, in the simplest finite-state song there
is, produces the curve shapes that are read as hierarchy.

## The model (finite-state, L hidden states)

One template of L syllables, sung over and over. At each step the singer moves to the next
position with probability 1 - 2 eps, repeats the current syllable with probability eps, or skips
one with probability eps. Each syllable is heard as itself with probability 1 - eta and as a
uniformly random one of the L syllables otherwise. The hidden state is the position on a cycle
of L sites. The chain is irreducible and aperiodic (for 0 < eps), so Lin and Tegmark's theorem
applies: mutual information (MI) decays exponentially in the limit of large distance.

## The exact result being tested (derived before any computation)

Let P_d be the distribution of the position offset after d steps, and
Q_d = (1-eta)^2 P_d + (1 - (1-eta)^2)/L. Because the starting position is uniform and the noise
is symmetric, the first symbol is independent of the offset, so exactly

    MI(d) = log2 L - H(Q_d).

For weak dependence (chi-square expansion and Parseval's identity),

    MI(d) ~ (1-eta)^4 / (2 ln 2) * sum_{j=1}^{L-1} |phi_j|^(2d),
    |phi_j| = 1 - 2 eps (1 - cos(2 pi j / L)).

With z = 4 eps d, |phi_j|^(2d) is close to exp(-z (1 - cos theta_j)), and the sum is a heat kernel
on a circle of L sites, exactly L e^{-z} sum_m I_{mL}(z) - 1 in that form (I = modified Bessel
function). Three regimes follow:

1. z < 1 (d < 1/(4 eps)): flat.
2. 1 << z << L^2/(2 pi): about L / sqrt(2 pi z) - 1, a power law with exponent 1/2 minus a
   constant, so the local log-log slope starts near 1/2 and steepens with d.
3. beyond a few xi = L^2 / (8 pi^2 eps) (the e-folding length of the slowest mode in MI):
   exponential, as the theorem requires.

For L = 12 to 16 and eps = 0.01, xi is 182 to 324 syllables, so the whole measured window
(distances 1 to 100) lies before the exponential regime. Our claim to test: a finite-state song
with occasional slips gives a power-law-like MI curve over the window that the published test
uses, without any hierarchy, and the exponent near 1/2 comes from diffusion of the song phase.

## Prior work searched (2026-12-02)

- Lin and Tegmark 2017 (Entropy 19:299; arXiv 1606.06737): Markov and hidden Markov processes
  decay exponentially in the limit; the Entropy version notes that variable-length words still
  give an exponential bound. Not addressed: how long the exponential takes to appear, and what
  the curve looks like inside a finite window. Here the e-folding length grows as L^2/eps.
- Sainburg, Theilman, Thielk and Gentner 2019 (Nat Commun 10:3636): composite test; read a power
  law at long distance as hierarchy. No phase-drift null.
- Youngblood 2024 (Proc R Soc B 291:20240250): house finch; composite in a no-intercept form.
- Nakaishi et al. 2026 (TACL 14; arXiv 2505.04984): questions the power-law-hierarchy link on
  parse trees; no slip or phase model.
- Kuhn and Rosenow 2026 (arXiv 2610.24334): power-law MI from a fixed-tree grammar at all
  sampling temperatures; the reverse direction (hierarchy without criticality), no finite-state
  phase model.
- Searches 2026-12-02: "mutual information decay repeated motifs length variability phase
  diffusion power law birdsong finite-state"; "mutual information power law decay song length
  variability OR jitter Markov theta function OR heat kernel sequence correlations"; "Sainburg
  2019 birdsong mutual information power-law exponent values". None found a slip or
  phase-diffusion model for power-law-like MI, or the d^(-1/2) heat-kernel form, in the
  animal-sequence or language literature.

## Design

Grid (18 settings): L in {8, 12, 16}; eps in {0.01, 0.03, 0.1}; eta in {0, 0.5}.

Part A (exact, standard library only): MI(d) for d = 1..100 in every setting; chi-square sum;
local log-log slope s(d) = -(ln MI(d+1) - ln MI(d-1)) / (ln(d+1) - ln(d-1)); its mean over
d = 10..50; the ratio of exact to chi-square curves; and fits of the three models to the exact
curves in both forms (reported, not graded).

Code gates (all must pass or the stage stops with GATE_STOP, no grade):
- A1: offset distribution by convolution equals the Fourier formula (L=8, eps=0.03, d=37) to 1e-12.
- A2: every exact curve is non-increasing (the step kernel is doubly stochastic).
- A3: in the eta = 0.5 settings with xi < 30, MI(100)/MI(99) is within 1% of |phi_1|^2.

Part B (sampled): for every setting, corpora at two sizes. "finch": 331 sequences of 127
syllables (42,037, the size of the house finch corpus); "large": 500 sequences of 1,000
(500,000). 20 replicates at finch size, 10 at large size; seed 20261202, replicate seed
[20261202, size index, setting index, replicate]. Each sequence starts at a uniform position.
MI curve: Sainburg et al.'s estimator minus one within-sequence shuffle per distance
(mi_decay.mi_curve, pinned by git blob 83d578e3d03d130ac31f5cb4da5b3eb9bb077659). Fits:
stage2b.all_fits (pinned blob 09b68a055b563ad2fd39c708d960542a0c2b70cc), which gives
Sainburg et al.'s form S (mi_decay.fit_curve), Youngblood's form Y and Y with an intercept.

Criteria recorded per replicate:
- comp_strong: the published strong verdict, S form, composite best with AICc weight > 0.999.
- C8: S form, the pure power law a d^b + c has the lowest AICc (stage 8's criterion, which was
  the best-calibrated one: 5 of 350 finite-state worlds, 133 of 250 recursive worlds).
- Y: Youngblood's form, composite best.
- The composite exponent in S (alpha = -q) and Y (d), and the pure power-law exponent in S.
- Estimator check (reported): median relative error of the sampled curve against the exact
  curve at d = 1..20.

A cell is one setting at one size (36 cells).

## Grades (registered)

- SLIPS_MIMIC: in at least 2 cells, comp_strong or C8 fires in at least 50% of replicates.
- SLIPS_EXPONENTIAL: in every cell, both comp_strong and C8 fire in at most 10% of replicates.
- SLIPS_PARTIAL: otherwise.
Sub-grades: COMP_FOOLED (>= 2 cells with comp_strong >= 50%), C8_FOOLED (>= 2 cells with C8 >= 50%).

If SLIPS_MIMIC holds, the reading will say that the simplest finite-state song, one template with
slips, passes the named criterion, and list the settings. It will not say that real birdsong
lacks hierarchy.

## Forecasts (before any computation; Brier-scored)

- P2 (0.55): exact curve, L=12, eps=0.01, eta=0.5: mean local slope over d = 10..50 lies in [0.35, 0.80].
- P3 (0.75): same L and eps with eta = 0: the mean slope is smaller than with eta = 0.5 (at eta = 0
  the curve is in its saturated, logarithmic regime for longer).
- P4 (0.40): C8 fires in >= 50% of replicates in at least 2 large-size cells.
- P5 (0.45): comp_strong fires in >= 50% of replicates in at least 2 large-size cells.
- P6 (0.55): headline SLIPS_MIMIC.
- P7 (0.70): Youngblood's form picks the composite in >= 50% of replicates in at least 9 of the
  18 finch-size cells.
- P8 (0.75): in every cell whose setting has xi < 30, C8 fires in under 10% of replicates (the
  exponential regime dominates the window).
- P9 (0.55): the median S-form composite exponent, over cells where the composite was ever best,
  lies in [0.3, 1.0].

## How this could fail (written before looking)

The theory gives a power law at SHORT-to-middle distances and an exponential at LONG distances,
the reverse of the composite's intended reading (exponential first, power law after). Sainburg
et al.'s fit is done on log MI with weights 1/log(1+d) and a positive intercept; the "minus a
constant" in regime 2 cannot be matched by a positive intercept. Either can make the
exponential-with-intercept model win and give SLIPS_EXPONENTIAL or SLIPS_PARTIAL. At eta = 0 the
curve stays near log2 L for a long stretch, which looks flat rather than power-law. At finch size
the tail may fall into estimator noise.

## What comes next (not part of this registration)

If slips mimic the criteria, stage 2D would measure rendition-length variability (the slip rate)
in the real house finch and Bengalese finch songs and ask whether the predicted xi and slope match
the real curves. That stage will be registered separately before any rendition is measured.

## Files

stage2c.py, test_stage2c.py, fetch_pins.py. Job: birdsong-slips2c-v1 (python stage2c.py run).
Results: results/stage2c/ (stage2c_exact.json, stage2c_results.json) when graded.
