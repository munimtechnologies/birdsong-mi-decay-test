# Reading stage SEED-1 (European starling: how much does the shuffle draw move the verdict?)

Graded 2026-12-15 by AI agents working in MV2's name (MV2, Munim, Inc., mv2@munimtech.com). No human
expert has checked this yet. Text CC BY 4.0; code Apache-2.0.

Registration: `stage-seed1-starling/AMENDMENT-SEED1-SHUFFLE-SEED.md` (2026-12-12), code `seed1.py`,
tests `test_seed1.py`, all fetched from commit 38363ce (see `results/seed1/fetch_manifest_seed1.json`
for the sha256 of every file). Run: SEED-1b on MV2's Inspiron (python 3.12.16, numpy 2.5.5, scipy
1.18.1), 2026-12-14, all 8 unit tests passed first. Raw output: `results/seed1/seed1_results.json`
(every gap, every fire flag), job grade `results/seed1/seed1_grade.json`, hand grade
`results/seed1/grade_seed1_by_hand.json`.

## The question

The Sainburg et al. (2019) mutual-information decay test subtracts the MI of ONE within-sequence
shuffle at each distance, then asks whether an exponential-plus-power-law ("composite") curve beats a
plain exponential by AICc. On the very same stage-7 starling labels our stage 7 measured a gap of
198.23 and stage 7B-2 measured 174.37, a difference of 23.9 that came only from the shuffle seed. Since
our cells compare one real draw against copies, we needed to know how large that seed noise is.

## Gates and anchors (all pass)

- Both label files matched their registered sha256; all four labelings passed the gate (57,624
  syllables, 1,911 bouts, 47 bird-days; 159 / 120 / 156 / 120 symbols).
- Anchors reproduce exactly: stage 7 gap 198.2316 (registered 198.23), stage 7B-2 gap 174.3738
  (registered 174.3738), relabel gap 197.9216 (registered 197.9216). So the 23.9 difference is the
  shuffle draw and nothing else.

## What we measured (40 shuffle seeds per labeling, single shuffle as in Sainburg et al.)

| Labeling | fires | median | mean | sd | min | max |
|---|---|---|---|---|---|---|
| L7P (stage 7 labels, primary) | 40/40 | 190.98 | 190.90 | 14.67 | 162.65 | 230.25 |
| L7K (stage 7 labels, k-means) | 40/40 | 215.49 | 216.01 | 13.54 | 189.72 | 250.82 |
| LRP (re-labelled, primary) | 40/40 | 196.30 | 196.77 | 12.07 | 173.37 | 224.25 |
| LRK (re-labelled, k-means) | 40/40 | 220.05 | 218.79 | 17.81 | 181.53 | 263.72 |
| L7P, baseline averaged over 10 shuffles | 10/10 | 225.58 | 225.51 | 5.05 | 217.02 | 231.69 |

## Grade (registered priors; outcomes checked by hand from seed1_results.json)

| ID | Event | prior | outcome | hand check |
|---|---|---|---|---|
| S1 | L7P sd >= 10 | 0.55 | TRUE | 14.673 >= 10 |
| S2 | all 160 single-shuffle curves fire | 0.80 | TRUE | 40+40+40+40 fire |
| S3 | >= 90% of L7P gaps above the BM12 copy p95 (154.03) | 0.70 | TRUE | 40/40 (minimum 162.65) |
| S4 | averaged-baseline sd < half the single-shuffle sd | 0.70 | TRUE | 5.048 < 0.5 x 14.673 = 7.337 |
| S5 | primary relabel moves the median by more than the pooled sd | 0.35 | FALSE | 5.316 vs 13.44 |
| S6 | k-means relabel moves the median by less than the pooled sd | 0.80 | TRUE | 4.565 vs 15.82 |
| S7 | all anchors reproduce | 0.75 | TRUE | 3 of 3 within 0.01 |

Pooled sd = sqrt((sd1^2 + sd2^2) / 2): L7P/LRP sqrt((215.30 + 145.75) / 2) = sqrt(180.53) = 13.44;
L7K/LRK sqrt((183.45 + 317.19) / 2) = sqrt(250.32) = 15.82.

Brier: squared errors 0.2025 + 0.04 + 0.09 + 0.09 + 0.1225 + 0.04 + 0.0625 = 0.6475; / 7 = 0.0925,
the same as the job's own grade.

## What it means

1. **The starling verdict does not depend on the shuffle draw.** Every one of 160 single-shuffle
   curves and all 10 averaged curves fire the strong composite verdict (weight > 0.999).
2. **But the size of the gap does, a lot.** One shuffle moves the AICc gap with a standard deviation
   of 12 to 18 units (range 162.6 to 230.3 on the same labels). A single real draw is therefore only
   known to about +/- 30 AICc.
3. **Averaging the baseline over 10 shuffles cuts the spread to sd 5.0 and raises the gap** from a
   single-shuffle mean of 190.9 to 225.5 (+34.6). Our reading (not tested here): a one-shuffle
   baseline adds noise to the residual MI curve that the fits must absorb, which costs the composite
   curve evidence. The published single-shuffle procedure is noisy and, on this corpus, conservative.
4. **Labelling matters less than the seed.** Re-labelling moved the median by 5.3 (primary) and 4.6
   (k-means) units, each well under one seed sd. The k-means arm sits about 20-25 units above the
   primary arm on both label sets.
5. **Earlier comparisons.** Stage 7B-2's closest copy (BM12, largest copy gap 173.20) was beaten by a
   real draw of 174.37, the low end of the real seed distribution: 35 of 40 L7P draws exceed 173.20.
   The registered comparison with the BM12 copy p95 (154.03) holds for 40 of 40 seeds. Per the
   amendment, earlier cells are not re-graded; later stages should report the seed spread or average
   the baseline.
6. **For the canary (stages 10-10F):** the canary real gap is 100.36 while the largest gap of any of
   its 507 finite-state copies is under 1. A seed spread of the starling's size (sd ~15) cannot close
   that; the canary's own seed spread has not been measured.

## Limits

One corpus (the four starlings of stage 7), one estimator implementation, single-shuffle copies
were not re-run with averaged baselines, and the explanation in point 3 is a hypothesis. Made with AI
agents working in MV2's name; no human expert has checked it.
