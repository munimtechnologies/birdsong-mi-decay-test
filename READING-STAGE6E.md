# READING-STAGE6E: on read English the verdict needs the order of words inside utterances

MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; not yet checked
by a human expert. Licence: CC BY 4.0 (text), Apache-2.0 (code).

Graded 2026-11-30 from the raw outputs of the registered job (AMENDMENT-6E-STAGE6E-WORD-ORDER.md and
ADDENDUM-6E-PRIOR-WORK-2019.md, code stage6e.py, plan and code checked against GitHub by gate6e.py
before it ran). The job ran on MV2's own Inspiron machine from 2026-11-30 02:19Z to 03:10Z. Raw
files: results/stage6e/stage6e.json, results/stage6e/grade6e.json, results/stage6e/gate6e.json.
Derived chart values: results/stage6e/summary6de.json. Every number below is re-derived from the raw
files by test_reading_stage6e.py.

## Question

At 1,000,000 phones of read English the composite MI-decay verdict of Sainburg et al. (2019) fires in
4 of 5 draws (stage 6B), the signal beats per-speaker finite-memory copies (stage 6C), and it survives
shuffling the order of utterances inside chapters but not cutting chapters into short pieces (stage
6D). Does it need the order of words inside each utterance? If it still fired with that order
destroyed, it would be detecting which words occur together, not how they are ordered.

## Data check

The word tier of the LibriSpeech alignments (Zenodo 2619474) passed the registered word gate: 28,538
files, none without a word tier, 228 of 3,528,037 kept phones outside every word, 988,170 words with a
mean length of 3.57 phones. The word-split chapters flatten exactly to stage 6B's chapters, and every
R draw reproduced stage 6B's phone count and gap exactly.

## Headline: WORD_ORDER_NEEDED (secondary: UTTERANCES_NEEDED, PHONE_ORDER_NEEDED)

| arm | what is destroyed | verdict fired | mean gap |
|---|---|---|---|
| R | nothing (real chapters) | 4 of 5 | 22.00 |
| WU | word order inside each utterance | 0 of 5 | 4.61 |
| WC | word order and utterances within the chapter | 0 of 5 | -4.76 |
| PU | phone order inside each utterance | 0 of 5 | -2.55 |

Gap = AICc(exponential) - AICc(composite); positive values favour the composite. The verdict fires
when the composite holds at least 99.9% of the AICc weight.

| draw | phones | R gap | WU gap | WC gap | PU gap | WU minus R |
|---|---|---|---|---|---|---|
| 0 | 1,002,404 | 25.94 (fired) | 6.05 (no) | -4.74 (no) | -4.29 (no) | -19.89 |
| 1 | 1,003,868 | 17.50 (fired) | 8.00 (no) | -4.71 (no) | -3.95 (no) | -9.50 |
| 2 | 1,003,243 | 26.27 (fired) | 2.98 (no) | -4.81 (no) | -4.39 (no) | -23.29 |
| 3 | 1,001,275 | 11.51 (no) | 4.88 (no) | -4.70 (no) | 4.30 (no) | -6.64 |
| 4 | 1,001,132 | 28.79 (fired) | 1.16 (no) | -4.85 (no) | -4.40 (no) | -27.63 |

Shuffling the words inside each utterance, while keeping every word intact, each utterance's set of
words and the order of utterances, lowered the gap in all five draws (by 6.64 to 27.63 AICc units)
and the verdict fired in none. The composite was still the best of the three models in all five WU
draws, but never decisively. With words pooled across the chapter (WC) the exponential won all five
draws; with phones shuffled inside utterances (PU) the exponential won 4 and the composite 1, and the
pure power law won none.

## Where the lost information sits

Mutual information minus the shuffled baseline in draw 0, in thousandths of the estimator's units, at
four distances (in phones):

| distance | R | WU | WC | PU |
|---|---|---|---|---|
| 1 | 554.59 | 520.32 | 520.32 | 0.21 |
| 4 | 19.14 | 12.33 | 11.84 | 0.22 |
| 8 | 0.82 | 0.21 | 0.06 | 0.19 |
| 20 | 0.13 | 0.06 | 0.07 | 0.18 |

A word here averages 3.57 phones, so distances of 4 to 8 phones span neighbouring words. At 8 phones
the word-shuffled data keep about a quarter of the real value. This is one draw shown for orientation;
the graded result is the table above.

## Against the 2019 shuffle controls

Sainburg et al. (2019) ran shuffles on four conversational corpora (ADDENDUM-6E-PRIOR-WORK-2019.md).
Their transcript-wide word shuffle gave an exponential best fit; our WC agrees. Their utterance-order
shuffle kept the composite in English; our stage 6D arm U agrees (4 of 5 fired). Their within-utterance
phone shuffle gave a power-law best fit in English; on read English our PU gave the exponential in 4 of
5 draws and the power law in none, so that control did not replicate here (different corpus, reading
style and fitting range). The within-utterance word shuffle (WU) has no counterpart in their work.

## Forecasts (made before any computation)

| id | statement | p | outcome |
|---|---|---|---|
| Q1 | headline WORD_ORDER_NOT_NEEDED | 0.70 | false |
| Q2 | headline WORD_ORDER_NEEDED | 0.15 | true |
| Q3 | WC fires in at least 3 of 5 | 0.25 | false |
| Q4 | all 5 R draws reproduce stage 6B | 0.90 | true |
| Q5 | mean gap of WU below mean gap of R | 0.75 | true |
| Q6 | mean gap of WC below mean gap of WU | 0.85 | true |
| Q7 | the word gate passes | 0.85 | true |
| Q8 | PU fires in at least 3 of 5 | 0.45 | false |

Brier **0.199** over eight graded forecasts. Our main forecast was wrong: we gave 0.70 to the verdict
surviving the word shuffle, expecting topic and vocabulary to carry it. They do not.

## What it means

1. On read English, the composite verdict depends on the order of words inside utterances. Which words
   occur together in an utterance or chapter (topic, vocabulary) is not enough at 1,000,000 phones.
2. Together with stage 6D: the evidence also needs chapter-length sequences but not the order of
   utterances. So the verdict on speech is carried mainly by ordered word sequences inside utterances,
   helped by something shared across a chapter.
3. Shuffling words also breaks collocations and sound links across word boundaries, not only syntax,
   and the clearest loss in the one draw shown is between neighbouring words. So this shows the
   verdict needs ordered word sequences, not that it measures deep syntactic hierarchy. Stage 8B found
   it also fires on long-memory processes with no hierarchy.

## Limits

Read audiobook speech, forced-alignment phones and LibriSpeech's own utterance segmentation (not
sentences). One size, five draws that re-use chapters of one corpus. The verdict, estimator and fits
are the pinned stage-4/6B code. The job ran on MV2's own machine with the registered seeds and pinned
code (commit f02fac1). This work was carried out with AI agents working in MV2's name, and no human
expert has checked it yet.
