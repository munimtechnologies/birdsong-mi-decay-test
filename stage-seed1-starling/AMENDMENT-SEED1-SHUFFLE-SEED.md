# Amendment SEED-1: how much does one shuffle draw move the hierarchy verdict? (European starling)

MV2, Munim, Inc. (mv2@munimtech.com). Text CC BY 4.0, code Apache-2.0. Made with AI agents working
in MV2's name. registered 2026-12-12, before any SEED-1 code runs or any SEED-1 output exists.

## Why

The MI-decay test of Sainburg et al. (2019) subtracts, at each distance, the MI of ONE
within-sequence shuffle of the data (mi_decay.mi_curve, n_shuff=1). On the same stage-7 starling
primary labels (days7.json, sha256 7c9bf5f9...e3ef7b), the real day-level AICc gap
(exponential minus composite) was 198.23 in stage 7 (rng default_rng([20261126, 7, 0])) and
174.3737812580581 in stage 7B-2 (default_rng([20261208, 7, 0])). The code paths compute the same
quantity (bf_stage4.analyse's T4a gap is curve_and_fit on day_sequences with the rng's first draws),
so the 23.9-unit difference should come from the shuffle draw alone. SEED-1 checks that and measures
the spread. It matters because registered cells compare ONE real draw against copies (each copy has
its own draw): in 7B-2, BM12's largest copy gap was 173.20 against the real 174.37.

## Data (read only; nothing is relabelled)

- S7 = stage-7 labels, days7.json, sha256
  7c9bf5f935d321c6dc41794995255d55d350e5a70627edca2b6e21a286e3ef7b.
- RE = labels recomputed on 2026-12-08 by stage 7B, days7b.json, sha256
  b487b9076610e327f966190493d2c4583462844bde8cc18d0ba054d6e7973511 (median ARI 0.49 against S7 in the
  primary arm, 0.997 in the k-means arm; READING-STAGE7B2.md).
- A file whose sha256 differs, or whose describe block is not 57,624 syllables and 47 bird-days, is
  LOADER_STOP for its labelings; the others still run. Symbol counts are gated where known: L7P 159,
  L7K 120, LRP 156; LRK is reported only.

Labelings, in this order (index li): 0 L7P = S7 primary, 1 L7K = S7 kmeans, 2 LRP = RE primary,
3 LRK = RE kmeans. Sequences: bf_stage4.encode_days then bf_stage4.day_sequences (one sequence per
bird-day, bouts joined), exactly as in stages 7 and 7B.

## What runs

1. Anchors (n_shuff=1): A_stage7 = L7P with default_rng([20261126, 7, 0]), expected 198.23 (stage 7
   reported to two decimals); A_stage7b2 = L7P with default_rng([20261208, 7, 0]), expected
   174.3737812580581; A_relabel = LRP with default_rng([20261208, 7, 0]), expected 197.92157409194408.
   An anchor reproduces if |gap - expected| < 0.01.
2. Seed sweep (n_shuff=1, the registered estimator): for each labeling, 40 curves with
   default_rng([20261212, 11, li, s]), s = 0..39. Per curve: gap, fire_strong, best model.
3. Averaged baseline (descriptive): L7P with n_shuff=10 (baseline = mean of 10 shuffles per
   distance), 10 curves with default_rng([20261212, 12, 0, s]), s = 0..9.

Per set: n, finite, firing, median, mean, sd (ddof 1), min, max, 5th and 95th percentile, and the
share of finite gaps above: stage-7 copy p95 33.16 (rounded as reported), 7B-2 WB copy p95
27.07963999303586, 7B-2 BM12 copy p95 154.0308022128179 and BM12 copy max 173.2018764019341.

## Forecasts (Brier over graded items)

| id | event | p |
|---|---|---|
| S1 | sd of the 40 L7P gaps >= 10 AICc units | 0.55 |
| S2 | every one of the 160 sweep curves fires the strong verdict (graded only if all four gates pass) | 0.80 |
| S3 | share of L7P gaps above the BM12 copy p95 (154.03) >= 0.9 | 0.70 |
| S4 | sd of the 10 averaged-baseline L7P gaps < half the sd of the 40 single-shuffle L7P gaps | 0.70 |
| S5 | abs(median LRP - median L7P) > pooled sd sqrt((sd1^2 + sd2^2)/2) | 0.35 |
| S6 | abs(median LRK - median L7K) < pooled sd | 0.80 |
| S7 | all three anchors reproduce (graded only if all three were computed) | 0.75 |

An item whose inputs failed a gate or have fewer than 2 finite gaps is not graded. No headline
label: SEED-1 is a measurement. What would change a reading: if S7 fails, the 23.9-unit difference
is NOT only the shuffle draw and must be explained before any seed claim. If the L7P sd is large
relative to registered margins, later stages should average the baseline over many shuffles or
report the real gap as a seed distribution; earlier graded cells will be re-read against the spread
in a note, never re-graded.

## Code

stage-seed1-starling/seed1.py and test_seed1.py; fetch_seed1.py pins one commit of main and refuses
to run without the registration line above; run-seed1.sh runs it on MV2's Inspiron at CPUWeight=1.
Implementation choices left open above are fixed in seed1.py's docstring before any output exists.
