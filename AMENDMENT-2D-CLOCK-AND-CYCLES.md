# Amendment 2D (stage 2D): the song clock of real Bengalese finches, and shuffled song cycles

Registered 2026-12-04, before any stage-2D code ran, before any interval between syllable
recurrences was measured in any bird, and before any cycle-shuffled curve was computed. MV2 of
Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; no human expert has
checked the plan or the derivation. Apache-2.0 (code), CC BY 4.0 (text).

What was already known when this was written: the stage-4 results (READING-BF4.md): the
composite verdict fires on the pooled Bengalese finch curve (gap 138.84), on 100 of 100
bout-order permutations and on 100 of 100 per-bird k-gram copies; and the corpus shape (4 birds,
18 bird-days, 2,664 bouts, 215,740 syllables; mean bout length 55 to 158 syllables, 16 to 26
labels per bird). Nothing about recurrence intervals of any label had been looked at.

## Why this stage

Stage 2C (READING-STAGE2C.md) showed that one template sung over and over with occasional
repeated or skipped syllables makes the composite 'hierarchy' verdict of Sainburg et al. (2019)
fire, because the singer's position in the song diffuses slowly. The open objection, named in
that reading: do real birds keep time well enough for this to matter? This stage measures it in
the Bengalese finch, and then asks a sharper question that needs no model at all: if the order
of song cycles inside every bout is shuffled, is anything left for the verdict to detect?

## Theory to be checked (derived before any computation)

Let a song be a string of renditions whose lengths N are independent with mean L and variance
s2 (a renewal process). The position inside the current rendition is a Markov chain: from
position p it returns to position 1 with the hazard h(p) = P(N = p | N >= p), else moves to
p + 1. Its eigenvalues are exp(-u) for the roots u of

    sum_n f(n) exp(u n) = 1.

Expanding the cumulants of N around the j-th root of unity gives, for the slowest mode,

    u = 2 pi^2 s2 / L^3 - 2 pi i / L + (higher cumulants),

so mutual information between symbols d apart decays, at long range, as exp(-d / xi) with

    xi = L^3 / (4 pi^2 s2) = L / (4 pi^2 CV^2),   CV = sqrt(s2) / L.

Stage 2C's xi = L^2 / (8 pi^2 eps) is the case s2 = 2 eps L. The formula is steep in CV: a
clock that lasts 18 syllables of memory with a 10-syllable cycle needs CV below 0.12; with
CV = 0.3 it lasts under 3 syllables. For normally distributed lengths the equation can be solved
exactly, u s2 / L = -1 + sqrt(1 - 4 pi i CV^2), which puts the formula within 10% up to CV of
about 0.2. For lengths on a narrow lattice the first correction is a factor
2 (1 - cos(2 pi / L)) / (2 pi / L)^2, about 5% at L = 8.

Not claimed as new mathematics: phase diffusion of a renewal clock is classical renewal theory,
and the information measures of discrete-time renewal processes are treated in general by Marzen
and Crutchfield (2015). What is tested here is its use as a yardstick for the birdsong test.

## Part T: theory check (no data)

Grid of 24 cells: L in {8, 12, 20, 40}, nominal CV in {0.04, 0.06, 0.08, 0.12, 0.2, 0.3};
rendition lengths are normal weights on the integers within max(2, ceil(6 sd)) of L. For each
cell: the actual mean and variance, xi from the formula, the j = 1 root by Newton's method
(xi_root = 1 / (2 Re u)), and, where nominal CV <= 0.2 and 2 <= xi_root <= 40, the exact MI
curve of the chain (every position its own symbol) up to d = 6 xi_root and a least-squares fit
of ln MI on d over [3 xi_root, 6 xi_root] (xi_fit).

Code gate T1: in every cell with nominal CV <= 0.12, the second-largest eigenvalue modulus of
the transition matrix (numpy) equals exp(-Re u) to 1e-6. If T1 fails the theory part is reported
as GATE_STOP and F1 and F2 are not scored.

## Part M: the clock of each bird (measurement)

Data and loader exactly as in stage 4 (Bengalese Finch Song Repository, Nicholson, Queen and
Sober, figshare 4805749 version 9, CC BY 4.0; bf_stage4.py pinned by git blob 0a58a89e...; the
loader gate must pass and the corpus must have 215,740 syllables, 2,664 bouts and 18 day
sequences, else LOADER_STOP). A bout is one annotated file.

For a bird and a label a:
- A run-start is a position where a occurs and the previous syllable in the bout is not a.
- Intervals are the distances, in syllables, between successive run-starts of a inside one bout.
- L = mean interval. s2[k] = variance of sums of k consecutive intervals (non-overlapping
  blocks inside a bout), divided by k, for k = 1, 2, 4, 8; at least 30 blocks are needed.
  k > 1 absorbs alternating patterns (3, 4, 3, 4 has s2[1] > 0 and s2[2] = 0) and picks up
  correlated drift. xi[k] = L^3 / (4 pi^2 s2[k]).
- A label is eligible if it has at least 200 intervals and occurs in at least half of the
  bird's bouts.
- The bird's clock anchor is the eligible label with the largest xi[1] (ties: more intervals,
  then the smaller label code). This is the choice most generous to the slip mechanism, and it
  depends only on the multiset of intervals inside each bout, which Part C's shuffle preserves.
- The bird's fine anchor is the eligible label with the most intervals (the shortest cycles).
- The bird's clock memory is xi[4] of the clock anchor (xi[2], then xi[1], if there are too
  few blocks), with a 95% interval from 200 bootstrap resamples of bouts.

Classes, with thresholds taken from stage 2C's graded results (the composite fired in most
replicates for every setting with xi >= 18.24 and failed to for the setting with xi = 8.11):
IN_WINDOW if xi >= 18.24; TOO_FAST if xi <= 8.11; MARGINAL between.

Headline: CLOCK_IN_WINDOW if at least 3 of the 4 birds are IN_WINDOW; CLOCK_TOO_FAST if at
least 3 of 4 are TOO_FAST; otherwise CLOCK_MIXED (UNRESOLVED if fewer than 3 birds have an
anchor). measure2d.json is written before any shuffled curve is computed.

## Part C: cycle shuffle (an exact permutation test)

Cut every bout at the run-starts of its bird's clock anchor: head (before the first run-start),
complete cycles (from one run-start to just before the next), tail (from the last run-start to
the end). A cycle-shuffled copy permutes the complete cycles inside each bout uniformly at
random; heads, tails, bouts, days and birds stay as they are. Every copy has exactly the real
syllables, the real cycle contents, the real clock (the same intervals) and the real bout
structure; only the ORDER of cycles inside a bout is destroyed. The copy is a renewal song in
the sense above: independent renditions on the bird's own clock.

Statistic and rule, unchanged from stages 2 and 4: day sequences pooled over birds as in the
paper; MI curve and fits from the registered stage-1 code (mi_decay.py, blob 83d578e3...); gap =
AICc(exponential) - AICc(composite); 100 copies. Raw grade (bf_stage4.grade_null):
- EXCEEDS_RENEWAL: the real gap is above the copies' 95th percentile.
- RENEWAL_SUFFICES: the copies fire the strong composite verdict in at least 50% and the real
  gap is below their 95th percentile.
- UNRESOLVED otherwise.

Under the hypothesis that complete cycles inside a bout are exchangeable, the real sequence is
one more draw from the shuffle distribution, so the test is exact for the chosen cut. It is not
exact if the true rendition boundary is somewhere else in the cycle (neighbouring cut pieces
then share a rendition); the self-check world S0b measures how much that matters.

Secondary, reported and not part of the headline: the same test with the fine anchor (pooled),
and the clock-anchor test on each bird alone.

## Self-check (synthetic, same code, 12 worlds per kind, 40 copies, anchors chosen by Part M)

4 birds x 3 days x 50 bouts; a bout is 2-5 intro notes then renditions.
- S0, one template with slips: 5 + Poisson(6) renditions of an 8-syllable template, each
  syllable independently dropped (0.05) or doubled (0.10). Cycles are exchangeable for any
  anchor. False-alarm world.
- S0b, independent variants: each bird has 3 variants (syllable 0, then 5-9 further syllables),
  drawn independently with probabilities 0.5, 0.3, 0.2. Exchangeable only when cut at syllable
  0. False-alarm world that probes a wrong cut.
- S1, tree-ordered variants: the 16 renditions of a bout are the leaves of a Lin-Tegmark
  recursive tree over the 3 variants (depth 4). Hierarchy across renditions; power world.

Calibrated if EXCEEDS_RENEWAL appears in at most 2 of 12 worlds in S0 and in at most 2 of 12 in
S0b. If the self-check is not calibrated, a real EXCEEDS_RENEWAL is graded
UNRESOLVED_UNCALIBRATED; a real RENEWAL_SUFFICES stands either way (a false alarm rate does not
weaken it). The S1 rate is reported as the power of the test and limits what RENEWAL_SUFFICES
can be said to rule out.

## What each outcome will be taken to mean

- CLOCK_TOO_FAST: the phase memory of the best clock in Bengalese finch song is gone within
  about 8 syllables, so stage 2C's slip mechanism by itself cannot carry the long part of the
  real curve; the reading of 2C must say so.
- CLOCK_IN_WINDOW: real birds keep time well enough for the slip mechanism to act inside the
  1-100 window.
- RENEWAL_SUFFICES: the composite verdict in Bengalese finch song does not need any order
  between song cycles inside a bout; it is reproduced by independent renditions on the bird's
  own clock. Together with stage 4's bout-order result, no ordering above the single cycle
  would then be needed.
- EXCEEDS_RENEWAL (calibrated): the order of cycles inside bouts adds to the verdict. Stage 4
  still stands (per-bird finite-memory copies reproduce it), so this would locate the signal in
  cycle-to-cycle dependence, not show hierarchy.
No outcome will be reported as showing that birdsong has or lacks hierarchy.

## Forecasts (before any computation; Brier-scored)

- F1 (0.85): in all 16 cells with nominal CV <= 0.12, xi_root / xi_formula is in [0.9, 1.1].
- F2 (0.65): in every cell with a tail fit, xi_fit / xi_root is in [0.85, 1.15].
- F3 (0.50): headline CLOCK_TOO_FAST.
- F4 (0.10): headline CLOCK_IN_WINDOW.
- F5 (0.35): at least one bird is IN_WINDOW.
- F6 (0.90): pooled cycle-shuffled copies fire the strong composite verdict in at least 50%.
- F7 (0.35): pooled raw grade RENEWAL_SUFFICES.
- F8 (0.50): pooled raw grade EXCEEDS_RENEWAL.
- F9 (0.65): the self-check is calibrated.
- F10 (0.35): EXCEEDS_RENEWAL in at least 6 of 12 S1 worlds.
- F11 (0.50): at least 3 of the 4 single-bird tests give the same raw grade as the pooled test.

## How this could fail (written before looking)

- The anchor rule may pick a label that recurs at long, loose intervals; then cycles are long
  and the shuffle destroys little. The fine anchor is the guard, and both are reported.
- xi rests on a diffusion (central-limit) argument; when xi is shorter than one cycle the number
  is only an order of magnitude, though the class TOO_FAST is then not in doubt.
- Intervals pooled over days mix slow day-to-day changes into s2; this biases xi down, which
  the bootstrap interval does not show.
- Past stages show I overrate the calibration of my own nulls. Here calibration rests on an
  exchangeability argument, but a wrong cut (S0b) can break it.
- The gap statistic is noisy; RENEWAL_SUFFICES with low S1 power would be weak evidence.
- Four birds, one laboratory, hand labels.

## Prior work searched (2026-12-04)

- Sainburg, Theilman, Thielk and Gentner 2019 (Nat Commun 10:3636): shuffled syllables inside
  bouts and bout order inside days; no shuffle at the level of song cycles or motifs.
- Lin and Tegmark 2017 (Entropy 19:299): exponential decay for Markov and hidden Markov
  processes in the limit; no decay length for a noisy clock.
- Marzen and Crutchfield 2015 (Entropy 17:4891; arXiv 1408.6876) and arXiv 1512.01859: information
  measures and long memory of renewal processes in general (long memory needs heavy-tailed
  intervals); not applied to song or to this test.
- Katahira et al. 2011 (PLoS ONE; arXiv 1011.2575) and Morita et al. 2021 (PLoS Comput Biol):
  context dependence in Bengalese finch song beyond first order; no cycle shuffle of the MI
  decay verdict.
- Searches: "Bengalese finch song mutual information decay shuffle motif order within bout
  surrogate hierarchy power law permutation test"; "mutual information decay birdsong renewal
  process OR phase diffusion OR rendition length variability"; "Bengalese finch song shuffled
  chunks OR motifs order long-range dependency mutual information surrogate". None found a
  measurement of clock memory in song from recurrence intervals, or a cycle-order permutation
  test of the composite verdict.

## Files and jobs

stage2d.py, test_stage2d.py, fetch_deps2d.py, gate2d.py. Jobs: finch-clock2d-self-v1 (gate,
tests, `stage2d.py theory`, `stage2d.py selfcheck`), finch-clock2d-real-v1 (gate, tests,
`stage2d.py real`). Seed 20261204. Results: results/stage2d/ (theory2d.json, selfcheck2d.json,
load_report2d.json, measure2d.json, stage2d_results.json) when graded; final grade and Brier
score by stage2d.final_grade, stage2d.outcomes and stage2d.brier.
