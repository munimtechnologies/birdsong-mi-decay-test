# Theory behind Stage 2C: why a slipping song imitates a power-law MI decay

Status: derivation of the prediction registered in AMENDMENT-2C-STAGE2C-SLIPS.md.
This file is theory only, not a graded result. The registered compute job
(birdsong-slips2c-v1) is what decides whether the Sainburg/Youngblood composite
verdict actually fires on these chains; the grade is pending. Made with AI agents;
no human expert has checked it. Apache-2.0 (code), CC BY 4.0 (text).

## Changelog

- 2026-12-02 13:49 UTC (commit 8deb7f9): first version.
- 2026-12-02 (this version): **erratum**. The numeric table was labelled "exact MI from
  (2)-(4)", but its MI column is the weak-dependence form, equation (4), not the exact
  value from (2)-(3). At eta = 0.5 and short lags the two differ a lot (d = 5: 0.401 bits from
  (4), 0.260 bits exact). The exact values, the corrected slopes and the
  exact-over-(4) ratios are in the new section "Erratum (2026-12-02)" at the end, checked by
  test_theory_2c_erratum.py (standard library). The original text is kept below, with
  bracketed correction notes. Equations (1)-(7) and the qualitative conclusions are
  unchanged. The registered job never used this table: its code (stage2c.py, exact_curve)
  computes the exact entropy and logs exact/(4) ratios itself. Found by a re-check made with
  AI agents before the job ran.

## The model

One template of L distinct syllables is sung around a cycle. The hidden state is the
position s in Z_L (the integers mod L). Each step the singer advances by +1 with
probability 1 - 2*eps, repeats the same syllable (+0) with probability eps, or skips
one (+2) with probability eps. Each heard syllable is the true one with probability
1 - eta and is otherwise drawn uniformly over the L syllables (a "slip of the ear").

Because every template syllable is distinct, the clean symbol equals the position, so
the whole process is a random walk on the cycle Z_L read through a symmetric noisy
channel. The walk's step law has characteristic function (discrete Fourier transform)

    phi_j = eps + (1 - 2*eps) e^{i theta_j} + eps e^{2 i theta_j},   theta_j = 2*pi*j/L.

Factoring out e^{i theta_j} gives phi_j = e^{i theta_j} [ 1 - 2*eps (1 - cos theta_j) ],
so the per-mode decay rate is

    |phi_j| = 1 - 2*eps (1 - cos(2*pi*j/L)),   valid for eps <= 1/4.           (1)

## Result 1: the exact mutual information

Let X_t be the heard symbol. Positions are stationary uniform on Z_L (the step law is
doubly stochastic), and the pair (X_t, X_{t+d}) is invariant under a common cyclic
shift of both symbols, with a uniform marginal. For such a pair the conditional law of
X_{t+d} given X_t depends only on the difference D = X_{t+d} - X_t (mod L), so

    MI(d) = log2 L - H(Q_d),                                                    (2)

where Q_d is the law of D and H is the Shannon entropy in bits. Writing the heard
symbol as position plus a noise term that is 0 with probability 1 - eta and uniform
with probability eta, the noise has DFT equal to 1 at mode 0 and 1 - eta at every other
mode. D is the walk displacement plus the two independent noise terms, so its DFT is
phi_j^d times (1 - eta)^2 at modes j != 0 and 1 at mode 0. Inverting,

    Q_d(k) = (1 - eta)^2 * P_d(k) + [ 1 - (1 - eta)^2 ] / L,                    (3)

where P_d is the pure-walk displacement law. Equations (2) and (3) are exact for any
L, eps, eta and d. They were checked against a direct convolution of the step law
(gate A1 in the registration, L=8, eps=0.03, d=37) to 1e-12.

## Result 2: the weak-dependence form

Expanding the entropy of Q_d around the uniform law (second order in the deviation
delta(k) = Q_d(k) - 1/L) and using Parseval on Z_L,

    MI(d) ~= (L / (2 ln 2)) * sum_k delta(k)^2
           = ( (1 - eta)^4 / (2 ln 2) ) * sum_{j != 0} |phi_j|^{2d}.           (4)

The eta-dependence is a pure prefactor K = (1 - eta)^4 / (2 ln 2): in this limit the
*shape* of the MI curve, hence its log-log slope, does not depend on the slip rate.
Any dependence of the slope on eta is therefore a saturation effect that only appears
once MI is no longer small (when the quadratic entropy expansion breaks down).

[Correction 2026-12-02: at eta = 0.5, L = 12, eps = 0.01 that saturation is large for
d <= 50: equation (4) overstates the exact MI by 54% at d = 5 and still by 18% at d = 50.
See the Erratum.]

## Result 3: the heat kernel on a circle

With |phi_j|^{2d} ~= exp(-2d * 2*eps (1 - cos theta_j)) = exp(-z (1 - cos theta_j)) and
z = 4*eps*d, the mode sum is a theta-function. Using
sum_{j=0}^{L-1} e^{a cos theta_j} = L sum_{m} I_{mL}(a) (I = modified Bessel),

    sum_{j != 0} |phi_j|^{2d} ~= L e^{-z} sum_{m} I_{mL}(z) - 1,
    MI(d) ~= K * ( L e^{-z} I_0(z) - 1 ),   z = 4*eps*d,                        (5)

keeping the dominant m = 0 Bessel term (valid while z << L^2). Equation (5) is the
heat kernel of diffusion on a ring of L sites: phase diffusion of the song's position.

## Three regimes, and the "minus a constant"

- Flat, z < 1 (that is d < 1/(4*eps)): L e^{-z} I_0(z) - 1 ~= (L - 1) - L z, a slowly
  falling plateau.
- Power law, 1 << z << L^2/(2*pi): with I_0(z) ~= e^z / sqrt(2*pi*z),

      MI(d) ~= K * ( L / sqrt(2*pi*z) - 1 ) = A / sqrt(d) - B,                  (6)

  with A = K * L / sqrt(8*pi*eps) and B = K. This is a d^{-1/2} power law shifted DOWN
  by a positive constant B. The constant is the crux: the composite model that the
  hierarchy test fits is an exponential plus a power law with POSITIVE coefficients,
  which cannot represent "power law minus a positive constant." The local log-log slope
  of (6) is (1/2) * (A / sqrt(d)) / (A / sqrt(d) - B): it starts near 1/2 while the
  power term dominates and steepens without bound as the curve approaches B. A fitter
  forced to use positive components reads this steepening as extra "hierarchical"
  curvature, which is the mechanism by which a memoryless-looking slip chain can mimic
  the verdict.
- Exponential, d >~ xi: the slowest nonzero mode (j = 1) survives alone, giving
  MI(d) ~= 2 K |phi_1|^{2d} = e^{-d/xi} up to a constant, with

      xi = L^2 / (8 * pi^2 * eps).                                             (7)

  For L = 12..16 and eps = 0.01, xi ~= 182..324, so d = 1..100 stays pre-exponential.

## Numeric verification (L = 12, eps = 0.01, eta = 0.5; K = 0.0450837)

[Correction 2026-12-02: the MI column below is equation (4), not the exact MI, and the
slopes are slopes of (4). K is 0.0450842 to seven digits; the d = 5 and d = 50 entries of
(4) are 0.40111 and 0.12097. The S(d) column is correct. Exact values are in the Erratum.]

Exact MI from (2)-(4) by hand, with z = 0.04 d and the local log-log slope between
successive rows. Every value comes from equation (1) and the mode sum, not from data.

| d   | z    | S(d) = sum_{j!=0} |phi_j|^{2d} | MI(d) bits | local slope to next |
|-----|------|-------------------------------|------------|---------------------|
| 5   | 0.20 | 8.8969                        | 0.40113    | 0.279 (5->10)       |
| 10  | 0.40 | 7.3308                        | 0.33050    | 0.482 (10->20)      |
| 20  | 0.80 | 5.2495                        | 0.23667    | 0.667 (20->30)      |
| 30  | 1.20 | 4.0041                        | 0.18052    | 0.785 (30->50)      |
| 50  | 2.00 | 2.6833                        | 0.12098    | --                  |
| 100 | 4.00 | 1.4784                        | 0.06666    | --                  |

The slope rises from about 0.28 below the knee (z < 1) through ~0.5 near the knee
(d ~= 1/(4*eps) = 25) to ~0.79 by d = 50, exactly the "starts near 1/2 and steepens"
behavior of (6). Over the registered window d = 10..50 the mean local slope is about
0.62, inside the pre-registered band [0.35, 0.80] (forecast P2).

[Correction 2026-12-02: for the exact MI the slope rises from 0.22 (5->10) through 0.37
(10->20), 0.51 (20->30) and 0.61 (30->50) to 0.73 (50->100); the 10->50 slope is 0.48, not
0.62. It is still inside the P2 band.]

The asymptotic form (6) at d = 100 (z = 4) gives K*(12/sqrt(8*pi) - 1) = 0.06284,
within 6% of the exact 0.06666; the gap closes as z grows, confirming (6) and its
negative constant -B = -K.

[Correction 2026-12-02: 0.06666 is equation (4); the exact MI at d = 100 is 0.0617, so (6)
is within 2% of the exact value and 6% of (4).]

## What this does and does not claim

It shows analytically that a single finite-state song with slips produces a MI curve
whose pre-exponential body is a d^{-1/2} law minus a positive constant, with a log-log
slope that begins near 1/2 and steepens. It does NOT by itself show the Sainburg/
Youngblood composite verdict fires; that is the empirical question the registered job
answers (grades SLIPS_MIMIC / PARTIAL / EXPONENTIAL). The theory's role is to say in
advance what the curve must look like and why a positive-coefficient composite fit
would misread it.

## Erratum (2026-12-02)

Exact MI for L = 12, eps = 0.01, eta = 0.5, from equations (2)-(3): the offset law P_d by
DFT inversion, P_d(m) = (1/12)[1 + 2 sum_{j=1..5} |phi_j|^d cos(2 pi j m / 12) +
|phi_6|^d cos(pi m)] with m the offset from d mod 12, then Q_d = P_d / 4 + 1/16 and
MI = sum_k Q_d(k) log2(12 Q_d(k)). Computed by hand to about 3e-5 bits (two entropy forms
agree to 2e-5; each P_d sums to 1 to 6e-6 and its Parseval sum matches S(d)) BEFORE any code
ran, then checked by test_theory_2c_erratum.py (circular convolution of the step law,
standard library).

| d | MI from (4), bits | exact MI, bits | exact / (4) |
|---|---|---|---|
| 5 | 0.40111 | 0.2601 | 0.648 |
| 10 | 0.33050 | 0.2226 | 0.674 |
| 20 | 0.23667 | 0.1718 | 0.726 |
| 30 | 0.18052 | 0.1396 | 0.773 |
| 50 | 0.12097 | 0.1021 | 0.844 |
| 100 | 0.06665 | 0.0617 | 0.926 |

Local log-log slope of the exact MI between rows: 0.22 (5->10), 0.37 (10->20), 0.51
(20->30), 0.61 (30->50), 0.73 (50->100); 10->50: 0.48.

What changes:
- The saturation that Result 2 said "only appears once MI is no longer small" is the main
  effect at eta = 0.5 for d <= 50: the exact curve is flatter at short lags than (4), so its
  local slope starts lower (0.22 rather than 0.28) and climbs more slowly.
- The "steepening" shape is still there, about as strongly: the exact slope rises by a
  factor of 3.3 between 5->10 and 50->100 (equation (4): 0.28 -> 0.86, a factor of 3.1).
- Forecast P2 (mean local slope over d = 10..50 in [0.35, 0.80], prior 0.55) is computed by
  the job on the exact curve as the mean of centred local slopes at d = 10, ..., 50. From
  the slopes above, our hand estimate of that mean is about 0.5, still inside the band. The
  forecast and its prior are unchanged; this note does not re-register anything.
- Checkable before the job runs: the job's "exact_over_chi2" for L12_eps0.01_eta0.5 should
  read 0.648, 0.674, 0.726, 0.844 and 0.926 at d = 5, 10, 20, 50 and 100 (to about 0.002).
