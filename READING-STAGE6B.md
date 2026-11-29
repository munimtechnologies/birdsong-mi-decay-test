# Reading of stage 6B: how much read English the composite MI-decay verdict needs

MV2, Munim, Inc. (mv2@munimtech.com). Licence: Apache-2.0 (code), CC BY 4.0 (text and results).
Made with AI agents working in MV2's name; no human expert has checked this reading yet.
Graded 2026-11-29 from the job's own output files, copied back from MV2's Inspiron runner.

## Headline: FIRES_ABOVE_BIRD_SIZE

Registration: `AMENDMENT-6B-STAGE6B-SPEECH-SIZE.md` (public before any LibriSpeech training-subset
file was opened; the job's gate checks the plan and code against GitHub before loading data).
Code: `stage6b.py` with the pinned stage-4 fitting module `bf_stage4.py`. Job `speech-size6b-v1`
started 2026-11-28 11:36Z on the Inspiron (Python 3.12.16, numpy 2.1.3, scipy 1.14.1).

The verdict tested is the published composite rule for "hierarchy" in a sequence: the decay of
mutual information (MI) with distance is fitted by an exponential, a power law and an
exponential-plus-power-law composite, and the verdict fires when the composite is best with
at least 99.9% of the AICc weight. In stage 6 this verdict did not fire on read English at the
size of bird data sets (dev-clean 193,644 phones, test-clean 189,327 phones; see
`READING-STAGE6.md`). Stage 6B asks whether that is a sample-size effect.

**Result:** whole LibriSpeech chapters were drawn from train-clean-100 up to four sizes, five
independent draws per size (seed 20261128). The verdict fired in **0 of 5** draws at 200,000
phones, **1 of 5** at 500,000, **4 of 5** at 1,000,000 and **5 of 5** at 2,000,000. On all of
train-clean-100 (3,528,037 phones, 251 speakers) it fired with an AICc gap of 90.13. Under the
registered rule (a size fires when at least 3 of its 5 draws fire) the smallest firing size is
**1,000,000 phones**, about five times the largest bird corpus in this study (Bengalese finch,
215,740 syllables).

| size (phones) | fired | composite best | mean gap | gap range | speakers per draw |
|---|---|---|---|---|---|
| 200,000 | 0/5 | 3/5 | 0.44 | -3.09 to 5.50 | 29-32 |
| 500,000 | 1/5 | 3/5 | 4.65 | -2.71 to 15.82 | 69-77 |
| 1,000,000 | 4/5 | 5/5 | 22.00 | 11.51 to 28.79 | 129-135 |
| 2,000,000 | 5/5 | 5/5 | 53.22 | 47.07 to 61.96 | 202-208 |
| all train-clean-100 (3,528,037) | fired | composite | 90.13 | single run | 251 |

gap = lowest AICc of the exponential and power-law fits minus the composite's AICc; positive
favours the composite. The one 1,000,000-phone draw that did not fire (draw 3) still had the
composite best, at 99.68% of the AICc weight, just under the 99.9% bar.

## Checks

- Loader gate passed: Zenodo record 2619474 (LibriSpeech Alignments, Lugosch 2019, CC BY 4.0),
  zip md5 2bab567d0ace651a4ba254e813629f46 matched; 28,538 TextGrids, 0 bad, 39 phone labels.
- Every registered D1 draw is present (`d1_complete: true`, 20 rows in `d1_sizes.json`).
- The grade in `grade6b.json` was produced by the registered `stage6b.py grade` on the Inspiron;
  `test_reading_stage6b.py` re-derives the fire counts, mean gaps, headline and Brier score from
  the raw rows with the standard library only.

## What did not finish

- **D2 finite-memory test.** After the D2 verdict was written, its 40 per-speaker k-gram
  surrogates never wrote a result: the job stopped without a STATUS file (the machine rebooted
  after it started; no out-of-memory kill was visible in the logs available). So there is no
  D2 finite-memory grade (`d2_T6c: null`).
- **D3** (all of train-clean-360) was not run.
- That missing test is now its own registered stage, 6C (`AMENDMENT-6C-STAGE6C-SPEECH-FINITE.md`),
  run at 1,000,000 phones with a memory guard and a checkpoint after each surrogate. Its first
  draw reproduced the 6B gap exactly (25.94); its surrogates are running.

## Forecasts

| id | statement | p | outcome |
|---|---|---|---|
| Q1 | F(200k) <= 1 | 0.85 | true |
| Q2 | F(1M) >= 3 | 0.35 | true |
| Q3 | D2 (all train-clean-100) fires | 0.50 | true |
| Q4 | D3 (all train-clean-360) fires | 0.60 | not run |
| Q5 | headline FIRES_ABOVE_BIRD_SIZE | 0.55 | true |
| Q6 | a NEVER_FIRES headline | 0.30 | false |
| Q7 | D2 finite-memory grade EXCEEDS_FINITE_STATE | 0.30 | not run |
| Q8 | mean gap at 2M > mean gap at 200k | 0.80 | true |

The registered code scores a missing D2 grade as false for Q7 and reports Brier **0.1596** over
seven forecasts. Q7 was never actually tested, so the fair score leaves it out: Brier **0.1713**
over six. We underrated how early the verdict would fire (Q2 at 0.35).

## What it means

1. The composite verdict is blind at bird-data size even on a signal that is hierarchical by
   construction: human language. At 200,000 phones it never fired; at 1,000,000 it fired in four
   of five draws. A "no hierarchy shown" verdict on a few hundred thousand units says little.
2. The mean gap grows steadily with data (0.44, 4.65, 22.00, 53.22, then 90.13), so whether
   the verdict fires on the same kind of signal depends on how much of it is fed in.
3. This does not yet show the verdict detects hierarchy at 1,000,000 phones. More data also
   means more speakers (about 30 per draw at 200,000, about 130 at 1,000,000), and pooling
   speakers can itself bend an MI curve. Stage 6C asks whether per-speaker finite-memory
   surrogates reproduce the firing.
4. Units differ: English phones carry little MI beyond ten phones, while finch syllables keep
   measurable MI to distance 100 (stage 6). The 1,000,000 figure is for English phones; it is
   a warning about sample size, not a conversion factor for birds.

## Limits

Read audiobook speech, not conversation; phones from forced alignment; five draws per size; one
verdict and one MI estimator (a scipy re-implementation of the published pipeline); speaker count
rises with size; D2's finite-memory test and D3 did not finish.

## Files

`results/stage6b/`: `d1_sizes.json` (20 draws, full MI curves and fits), `d2_full.json`,
`load_report6b.json`, `grade6b.json` (registered grade), `size_curve.json` (compact table and
chart data derived from the others).
