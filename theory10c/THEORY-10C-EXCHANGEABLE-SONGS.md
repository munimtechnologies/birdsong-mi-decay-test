# THEORY-10C: the hierarchy test cannot see what a song contains, only the order inside it

MV2, Munim, Inc. (mv2@munimtech.com). Written 2026-12-05, after stage 10C was registered
(stage10c-canary/AMENDMENT-10C-CANARY.md) and before any stage-10C output had been seen by us.
Written by AI agents working in MV2's name; not checked by a human expert. Text CC BY 4.0, code
Apache-2.0.

## Why this note

Stage 10C asks whether the canary's signal on the composite MI-decay "hierarchy" verdict
(Sainburg et al. 2019, Nature Communications 10:3636) lives in what each song contains (cells M8,
M24: one hidden state per song) or in the order of phrases inside the song (cell PS). Reading the
estimator again (stage10-canary/mi_decay_null/estimator.py, which follows Sainburg's public code),
we noticed that the question has a partly exact answer before any data is run, because of how
the baseline is built. This note writes it down, adds one constructive mechanism (a song clock),
records forecasts for 10C made from it, and registers a small simulation that checks both parts.

## Setup

A corpus is a list of sequences (here: songs) \(S_1, \dots, S_M\). For a distance d, the estimator
pools every pair \((x_t, x_{t+d})\) that lies inside one sequence and returns
\(\hat I_d(S)\), a fixed function of the pooled pair counts (Grassberger-type entropies). The
baseline is \(\hat I_d(\pi S)\), where \(\pi\) permutes the syllables of every sequence uniformly
at random and independently (a fresh \(\pi\) for each d). The signal is
\(\mathrm{sig}_d = \hat I_d(S) - \hat I_d(\pi S)\), and the verdict is fitted to
\(\mathrm{sig}_1, \dots, \mathrm{sig}_{100}\).

## Proposition 1 (exchangeable sequences give no signal)

Suppose that, given the multiset of syllables in each sequence (and anything else at the level of
whole sequences: length, bird, day, theme, cluster, the order of the sequences), the order of the
syllables inside each sequence is uniformly random. Then for every d the signal
\(\mathrm{sig}_d\) has a distribution symmetric about 0, and \(E[\mathrm{sig}_d] = 0\).

Proof. Condition on the multisets. S is a uniformly random arrangement of each multiset, and
\(\pi\) is an independent uniform permutation, so \(\pi S\) is again uniform and independent of
S (a uniform permutation composed with an independent one is uniform and independent of the
first). Hence \((S, \pi S)\) and \((\pi S, S)\) have the same joint law, so
\(\hat I_d(S) - \hat I_d(\pi S)\) and its negative have the same law. Integrate over the
multisets. No approximation and no large-sample limit is involved.

Consequence. Any state that acts only on WHICH syllables a sequence contains, however strong
and however long-lived (song type, theme, mood, day, bird), produces no expected signal. The raw
MI \(\hat I_d(S)\) can be large (a corpus of 8 song classes with disjoint syllable sets carries 3
bits of MI at every distance), but the baseline carries exactly the same amount. Whatever the
verdict sees must come from order inside a sequence. For pipelines that concatenate all of a
bird's songs into one sequence (Youngblood 2024), the same holds with "bird" in place of "song".

Corollary for stage 10C (forecast, not a theorem). In M8 and M24 the song-level state changes
which E7 chain writes the song. By Proposition 1 the part of that state that only changes the
song's composition is cancelled. What is left is the order structure of the per-cluster chains,
which is of the same kind as the single E7 chain of stage 10B (0 of 39 copies fired, best gap
-0.41). PS keeps each song's phrases (runs of one type) and makes their order exchangeable, so by
Proposition 1 applied to phrases, its signal comes only from the runs and from the
no-equal-neighbours rule. Stage 10B's copies already reproduced the runs and did not fire.

## Proposition 2 (a song clock gives signal without memory)

Let each syllable be drawn independently, with probabilities that depend only on its relative
position u = t/N in a song of length N: \(p_u(x) = \bar p(x) + \delta p_u(x)\). There is no
sequential memory at all; given its length, the model is a time-inhomogeneous source with no
hierarchy. Pairs at distance d share information through their positions, and the baseline's
within-song shuffle destroys it, so in the weak-dependence limit
\(\mathrm{sig}_d \approx \tfrac12 \sum_{x,y} C_d(x,y)^2 / (P_d(x) Q_d(y))\) nats, where
\(P_d, Q_d\) are the two marginals of the pooled pairs and
\(C_d(x,y) = \mathrm{Cov}_u\left(p_u(x),\, p_{u+d/N}(y)\right)\) over pair positions u inside
songs (the estimator measures dependence against each side's own marginal). Example: for one
length N and a linear profile \(\delta p_u(x) = a_x (u - 1/2)\), with r = d/N and u uniform on
[0, 1 - r], \(C_d(x,y) = a_x a_y (1-r)^2/12\), so \(\mathrm{sig}_d \propto (1 - d/N)^4\): a plateau
that falls to zero as d approaches the song length, with no memory anywhere. With variable song
lengths the fall is smeared over the length distribution. A song clock therefore gives a slowly
varying, positive signal over distances comparable with the song length. Stage 10B's copies start each song at a
begin marker and cut it at the real length, so they copy how songs start but not how they end;
PS destroys both.

## The check (job theory10c-canary-v1)

Real data as in stages 10-10C (three canaries, Cohen et al., Zenodo 5956980, CC0; stage10b
loader; 100 distances; the stage-10 estimator and fit). 20 replicates per world, round-robin:

- **X1**: every real song with its syllables shuffled uniformly (Proposition 1 with the real song
  compositions as the song-level state).
- **X2**: 8 song classes with disjoint 6-syllable alphabets, class drawn per song, syllables
  i.i.d. within a song, real song lengths and birds (an extreme song-level state).
- **C10**: song clock. For each bird, the syllable distribution in each tenth of the song
  (relative position), fitted to the real songs; each real song replaced by independent draws of
  the same length from its bird's clock. No memory, no hierarchy.

Descriptive, not graded: song-length summary; per bird, the plug-in MI (bits) between syllable
type and relative position (tenths), position from the start (10-syllable bins, capped at 20) and
position from the end (same bins); every world's mean signal curve and raw MI.

Forecasts (graded by theory10c.grade_predictions):

| id | event | probability |
|---|---|---|
| T1 | X1: at most 2 of its replicates fire the strong verdict AND the mean signal over replicates is within 3 standard errors of 0 | 0.90 |
| T2 | X2: the same | 0.90 |
| T3 | C10: the mean signal curve is positive at 80 or more of the 100 distances | 0.75 |
| T4 | C10: at least half of its replicates fire the strong verdict | 0.35 |
| T5 | C10: mean gap below the real gap 100.357 | 0.90 |

A replicate counts if its fit returned a gap. Forecasts need at least 10 replicates per world;
with fewer they are ungraded.

## Forecasts for stage 10C from this note

Made 2026-12-05 after the 10C registration and before any 10C output was seen. They do not
replace the registered forecasts P1-P9; both sets will be scored.

| id | event | probability |
|---|---|---|
| U1 | PS not matched (p <= 0.05) | 0.80 |
| U2 | M8 not matched | 0.80 |
| U3 | M24 not matched | 0.75 |
| U4 | headline is one of the EXCEEDS forms | 0.65 |
| U5 | PS copies fire the strong verdict in fewer than half | 0.65 |

If 10C comes back EXCEEDS, Proposition 2 names the next registered test: copies that keep the
song clock (song ends as well as starts), e.g. chains fitted to reversed songs, and a clock
model with phrase runs.

## Prior work searched (2026-12-05)

- Web search "Sainburg mutual information decay shuffled baseline within sequence exchangeable
  composition": Sainburg et al. 2019 (baseline from shuffled sequences; bout- and
  syllable-shuffle controls), Youngblood 2024 (Proc R Soc B 291:20240250; baseline from
  permuting each individual's concatenated songs), Morita et al. 2022 (PLoS Comput Biol
  e1009707; context dependency with neural networks), and this repository. None states that the
  shuffled baseline makes the signal blind to any per-sequence composition state, or gives the
  song-clock mechanism.
- Web search "canary song mutual information decay power law hierarchy Markov 2026": Markowitz
  et al. 2013 (long-range order in canary song), Cohen et al. 2020, Nakaishi et al. (arXiv
  2505.04984), Kuhn and Rosenow (arXiv 2610.24334). No result of this kind.

## Files

theory10c/theory10c.py (run, grade), theory10c/test_theory10c.py (run first in the job). The job
fetches them, with the stage-10 and stage-10B code they reuse, from this repository's main branch.
