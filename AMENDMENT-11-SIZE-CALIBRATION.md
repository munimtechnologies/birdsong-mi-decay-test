# Amendment 11: stage 11, does the hierarchy verdict fire more on finite-state chains as corpora grow?

MV2 of Munim, Inc. (mv2@munimtech.com). Registered 2026-12-01, before any stage-11 world was
simulated or fitted. Made with AI agents working in MV2's name; not checked by a human expert.
Text CC BY 4.0, code Apache-2.0.

## Why

The composite MI-decay verdict of Sainburg et al. (2019, Nature Communications 10:3636) reads
"hierarchy" when an exponential-plus-power-law fit of mutual information against distance beats a
plain exponential with more than 99.9% of the AICc weight. Our graded stages show the verdict's
answer depends on how much data it sees: on read English it fired in 0 of 5 samples at 200,000
phones and 4 of 5 at 1,000,000 (stage 6B), and the AICc gap grew with every size step (mean 0.44,
4.65, 22.00, 53.22, then 90.13 on 3.5 million phones). Stage 1 calibrated the verdict on
finite-state worlds at one size only (30 sequences of 4,000 symbols, about 120,000 symbols): a
plain first-order Markov chain fired in 3 of 50 worlds.

A first-order Markov chain's MI is bounded by an exponential (Lin and Tegmark 2017, Entropy
19:299), but it is not exactly one exponential at short distances: MI is a non-linear function of
the chain's correlations, and chains with several eigenvalues give sums of exponentials. With more
data the curve is measured more precisely, so any systematic misfit of the single exponential could
become decisive. If so, the verdict's false-alarm rate on finite-state chains is not a fixed number
but grows with corpus size, and "hierarchy" verdicts on speech-sized corpora (Sainburg et al. used
4,379,552 phones of conversational speech) would be expected even from the simplest Markov sources.
It is also possible that the noise floor at long distances dominates the log-scale fit at every
size, so that the false-alarm rate stays flat. Nobody has measured the verdict's behaviour on
finite-state sources as a function of corpus size, as far as our searches on 2026-12-01 found
(see "Prior work").

## Worlds (stage11.py)

Every world is a set of equal-length sequences, analysed as one corpus.

| kind | what | class |
|---|---|---|
| M2_two_state | two-state symmetric Markov chain, keeps its state with probability 0.9 | finite-state (primary) |
| W0_plain_markov | stage 1's plain chain: 12 states, each row puts 0.7/0.2/0.1 on three random states, irreducible; one matrix per world | finite-state (primary) |
| W1_two_timescale_markov | stage 1's two-timescale chain: 3 groups of 4 syllables, stays in the group with probability 0.9 | finite-state (secondary) |
| W5_recursive_hierarchy | stage 1's Lin-Tegmark recursive grammar: 5 symbols, 2 children, depth 12 (4,096 symbols per sequence) | hierarchical (positive control) |

Sizes: 30, 90, 300 and 900 sequences of 4,000 symbols (4,096 for W5), that is about 120,000,
360,000, 1,200,000 and 3,600,000 symbols per world. Worlds per kind: 20 at 30, 90 and 300
sequences; 10 at 900. Seed 20261201; world w of kind i at size j uses
`numpy.random.default_rng([20261201, i, j, w])`. Generators, entropy estimator and fits are the
pinned stage-1 code (mi_decay.py at commit f02fac1, fetched and hashed by gate11.py).

Pipeline per world: MI at distances 1-100 over all within-sequence pairs (Sainburg et al.'s
estimator, `mi_decay.est_entropy_counts`, on `numpy.bincount` counts; test_stage11.py checks it
against `mi_decay.mi_at` to 1e-9); baseline = the same MI after an independent within-sequence
permutation for each distance (`numpy.random.Generator.permuted`); sig = MI - baseline;
`mi_decay.fit_curve` (exponential, power law, composite with intercepts, log residuals weighted by
1/log(1+d), points with sig <= 0 dropped, AICc). Recorded per world: best model, AICc weights,
fire_strong (composite best with weight > 0.999, the published verdict), fire_best, gap =
AICc(exponential) - AICc(composite), the fitted parameters, and the full sig curve.

Order: all kinds at 30 sequences, then 90, 300, 900; each world is appended to
stage11_worlds.jsonl as soon as it is done, so a time-out leaves complete smaller sizes.

## Decision rules (registered)

r(k, s) = share of the worlds of kind k at size s where the published verdict fires. L = the
largest size at which every kind has all its registered worlds (if L < 300 sequences the headline
is INCOMPLETE).

Per kind, using the sizes up to L:
- **INFLATES**: r(k, L) >= 0.5 and r(k, L) > r(k, 30).
- **STABLE**: r(k, s) <= 0.10 at every size up to L.
- **MIXED**: otherwise.

Headline (primary kinds M2 and W0):
- **SIZE_INFLATES_FALSE_ALARMS** if M2 or W0 is INFLATES: the published verdict fires on a plain
  Markov chain in most worlds once the corpus is large enough. The smallest size with
  r >= 0.5 is reported as the critical size.
- **SIZE_STABLE** if both are STABLE.
- **MIXED** otherwise.

W1 and W5 are classified the same way as secondary readings and never change the headline. For
W5 we also report the share of worlds where the pure power law is best. Median gaps per kind and
size are reported.

What each headline would mean: SIZE_INFLATES_FALSE_ALARMS says a fixed false-alarm rate cannot be
quoted for this verdict, and a "hierarchy" verdict on a large corpus is expected from finite-state
sources; it would also bear on our own speech stages (6B-6E), whose firing at 1,000,000 phones
must then be read only against size-matched finite-state copies (as stage 6C did). SIZE_STABLE
says the verdict's false alarms on plain chains do not grow with size, which strengthens the
reading of the speech firing at 1,000,000 phones as more than sample size.

## Forecasts (MV2's priors, Brier-scored by `stage11.py grade`)

| id | statement | p |
|---|---|---|
| F1 | headline SIZE_INFLATES_FALSE_ALARMS | 0.35 |
| F2 | headline SIZE_STABLE | 0.35 |
| F3 | W0 fire rate at L >= 0.5 | 0.30 |
| F4 | M2 fire rate at L >= 0.5 | 0.20 |
| F5 | W1 fire rate at L >= 0.5 | 0.45 |
| F6 | W5 fire rate at L >= 0.5 | 0.20 |
| F7 | W5 pure power law best in >= 50% of worlds at L | 0.65 |
| F8 | W0 median gap at L > W0 median gap at 30 sequences | 0.65 |
| F9 | W0 fire rate at 30 sequences <= 0.15 (stage 1: 3 of 50) | 0.85 |
| F10 | M2 median gap at L > M2 median gap at 30 sequences | 0.50 |

## Prior work (searched 2026-12-01)

- Lin and Tegmark (2017, Entropy 19:299; arXiv 1606.06737): MI of an irreducible aperiodic Markov
  chain is bounded by an exponential; no Markov chain gives power-law decay. No finite-sample model
  selection.
- Sainburg et al. (2019): the composite verdict and its use on birdsong and speech; no calibration
  on finite-state sources at several sizes.
- Youngblood (2024, Proc. R. Soc. B 291:20240250): the verdict in a Bayesian form on house finch
  song; no size calibration.
- Takahashi and Tanaka-Ishii (arXiv 1707.04848) and Nakaishi et al. (TACL 2026, arXiv 2505.04984)
  question whether power-law MI decay is observed or implies hierarchy; neither calibrates the
  composite verdict against sample size.
- Kühn and Rosenow (arXiv 2610.24334, October 2026): MI in probabilistic context-free grammars on a
  fixed tree stays power-law-like; theory, no finite-state calibration.
- Our own stage 1 (one size), stage 8/8B (about 120,000 symbols per world) and stage 6B (speech at
  four sizes) are the closest; none varies size on finite-state sources.

## Job

`birdsong-mi-size11-v1` in MV2-Compete (python:3.12, numpy 2.1.3, scipy 1.14.1, 2 CPUs, 2 GB):
`python gate11.py /out`, `python -m unittest -v test_stage11`, `python stage11.py run --out-dir
/out`, `python stage11.py grade --out-dir /out`. No data are downloaded; only code from GitHub.
If the code fails, the job is fixed and re-run under a new version name with a public note; no
rule above changes.

## Limits known now

Simulated sources of our own design; four kinds, four sizes, 10-20 worlds per cell (a rate of
0.5 on 10 worlds has a wide interval); equal-length sequences of 4,000 symbols; one estimator and
the pinned fitting code (not Sainburg et al.'s original Python, and not the 2024 Bayesian form).
