# AMENDMENT-6C: does finite memory explain the speech verdict where it first fires?

MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; not yet checked
by a human expert. Licence: Apache-2.0 (code), CC BY 4.0 (text).

Registered 2026-11-29, before any stage 6C computation and before the stage 6B output files had
been copied off the machine that ran them. Stages 1-9 and 6B are unchanged by this amendment.

## Why

Stage 6B (AMENDMENT-6B-STAGE6B-SPEECH-SIZE.md) asked how much read English the published
composite (exponential plus power-law) MI-decay verdict needs before it fires. Its log on MV2's
Inspiron machine (relayed in a hands report on 2026-11-29; the output files are still to be
copied and graded) shows the verdict firing in 0 of 5 draws at 200,000 phones, 1 of 5 at
500,000, 4 of 5 at 1,000,000, 5 of 5 at 2,000,000, and on all of train-clean-100. Its D2
finite-memory test (per-speaker k-gram surrogates on all of train-clean-100, about 3.5 million
phones) never wrote a result: the process stopped without a STATUS file after the real D2
verdict, most likely for lack of memory (the k-gram models and their caches grow with the data).

So the decisive question is still open: when the verdict fires on human speech, does the real
signal exceed what speaker-specific finite-memory (k-gram) models produce? In stage 4 the
Bengalese finch's composite signal was reproduced by finite memory alone (READING-BF4.md). If
speech also falls inside the finite-memory null, the verdict cannot tell hierarchy from finite
memory even in a language known to be hierarchical. If speech clearly exceeds it, the test can
detect more than finite memory at about a million units, and the finch result becomes informative.

## Units and data

- Data: the same Zenodo LibriSpeech Alignments archive (record 2619474), subset train-clean-100,
  read with the pinned stage 6B loader and its registered loader gate (gate6b). A failed gate
  gives LOADER_STOP.
- Units: the five stage 6B D1 draws at N = 1,000,000 phones (SIZE = 1000000, the smallest size
  that fired), regenerated exactly: rng numpy default_rng([20261128, 1, 2, r]) for draw r = 0..4,
  stage6b.sample_chapters, then stage6b._verdict with the same generator.
- Reproduction check: each draw's phone count must equal, and its exp-minus-composite AICc gap
  must match within a relative 1e-6, the stage 6B log values (draw: phones, gap):
  0: 1002404, 25.942012854349286; 1: 1003868, 17.499565572817517; 2: 1003243, 26.270106174668513;
  3: 1001275, 11.511413089803511 (did not fire); 4: 1001132, 28.789533383523917.
  A mismatch is reported (flag repro) but does not stop the run; the grade uses the recomputed
  values.

## Test (pinned code, commit f02fac1e93d11d7163cff4e315abc11b8032bfec)

Per draw, with the generator continuing from the real verdict:
1. bf_stage4.fit_models on the draw (per-speaker k-gram, k 1-8 by 5-fold held-out likelihood).
2. N_SURR = 24 surrogate data sets from bf_stage4.kgram_surrogate (same speakers, chapters and
   utterance counts), each scored by bf_stage4.curve_and_fit (the published verdict and gap).
3. bf_stage4.grade_null(real gap, surrogate fires, surrogate gaps): EXCEEDS_FINITE_STATE if the
   real gap is above the surrogates' 95th percentile; FINITE_STATE_SUFFICES if at least half the
   surrogates fire and the real gap is below that percentile; otherwise UNRESOLVED (also with
   fewer than 20 finite surrogate gaps).

Draws run one at a time in order 0..4. Before each draw the job waits up to 30 minutes for at
least 3,000 MB of available memory, and stops cleanly (stopped = "memory") if it never comes. It
does not start a new draw after 1,080 minutes (stopped = "budget"). Results are checkpointed
after every surrogate (out/stage6c.json).

## Headline (over completed draws)

- LOADER_STOP: the loader gate fails.
- EXCEEDS_FINITE_STATE: at least 3 completed draws grade EXCEEDS_FINITE_STATE.
- FINITE_STATE_SUFFICES: at least 3 completed draws grade FINITE_STATE_SUFFICES.
- INCOMPLETE: neither, fewer than 5 draws completed, and the missing draws could still decide it.
- SPLIT_OR_UNRESOLVED: otherwise.

Also reported: the pooled share of surrogates for which the published verdict fires (how often
finite-memory speech alone passes the published test at a million phones), each draw's real gap
against its surrogate 95th percentile, the per-speaker k chosen, peak memory, and the repro flags.

## Forecasts (Brier-scored, made before any computation)

| id | statement | p |
|---|---|---|
| Q1 | headline EXCEEDS_FINITE_STATE | 0.60 |
| Q2 | headline FINITE_STATE_SUFFICES | 0.15 |
| Q3 | pooled surrogate fire rate is at least 0.5 | 0.20 |
| Q4 | every completed draw reproduces its stage 6B phones and gap | 0.90 |
| Q5 | median chosen per-speaker k (all speakers, all completed draws) is at least 3 | 0.45 |
| Q6 | draw 3 (the 1M draw that did not fire) grades EXCEEDS_FINITE_STATE | 0.40 |

Q1 and Q2 are ungraded if the headline is INCOMPLETE or LOADER_STOP; Q3-Q6 are ungraded when
their inputs are missing.

## Known limits

Read audiobook speech with dictionary pronunciations, not conversation. One size (1M phones) and
five draws. 24 surrogates per draw give a coarse 95th percentile. The k-gram null is one finite
memory family (speaker-specific, up to 8 phones of context); a richer finite-state model could
reproduce more. The job runs on MV2's own Inspiron runner, not the sealed MV2-Compete container.

## Run

    python gate6c.py /out
    python -m unittest -v test_stage6c
    python stage6c.py run --data-dir /out/data --out-dir /out --budget-minutes 1080
    python stage6c.py grade --out-dir /out
