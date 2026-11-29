# READING-STAGE6C: per-speaker finite memory does not reproduce the speech verdict at 1 million phones

MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; not yet checked
by a human expert. Licence: CC BY 4.0 (text), Apache-2.0 (code).

Graded 2026-11-29 from the raw outputs of the registered job (AMENDMENT-6C-STAGE6C-SPEECH-FINITE.md,
code stage6c.py, plan and code checked against GitHub by gate6c.py before it ran). The job ran on
MV2's own Inspiron machine from 2026-11-29 07:04Z to 15:54Z. Raw files: results/stage6c/stage6c.json,
results/stage6c/grade6c.json, results/stage6c/gate6c.json. Derived numbers: results/stage6c/summary6c.json.
Every number below is re-derived from the raw files by test_reading_stage6c.py.

## Question

Stage 6B found that the composite (exponential plus power-law) MI-decay verdict of Sainburg et al.
(2019) first fires on read English at about 1 million phones. Stage 4 had found that in Bengalese
finch song the same verdict is reproduced by each bird's own finite-memory (k-gram) syntax. Stage 6C
asks the same question of speech: at the size where the verdict first fires on English, does the real
signal exceed what speaker-specific finite-memory models produce?

## Headline: EXCEEDS_FINITE_STATE

All five registered draws of 1 million phones grade EXCEEDS_FINITE_STATE (the rule needed three). In
every draw the real exponential-minus-composite AICc gap lies above the 95th percentile of its 24
k-gram surrogates. The published verdict fired on **0 of 120** surrogate data sets. The largest
surrogate gap in all 120 was 4.34; the smallest real gap was 11.51 (draw 3, the one 1M draw where the
strong verdict did not fire on the real data).

| draw | phones | speakers | real verdict fired | real gap | surrogate 95th pct | surrogate median | surrogates fired |
|---|---|---|---|---|---|---|---|
| 0 | 1,002,404 | 132 | yes | 25.94 | -0.10 | -4.33 | 0 of 24 |
| 1 | 1,003,868 | 135 | yes | 17.50 | 3.34 | -4.01 | 0 of 24 |
| 2 | 1,003,243 | 130 | yes | 26.27 | -0.94 | -4.68 | 0 of 24 |
| 3 | 1,001,275 | 129 | no | 11.51 | -0.49 | -4.50 | 0 of 24 |
| 4 | 1,001,132 | 129 | yes | 28.79 | -0.73 | -4.05 | 0 of 24 |

Gap = AICc(exponential) - AICc(composite); positive values favour the composite. Every draw
reproduced stage 6B's phone count and real gap exactly (repro flag true in all five).

Each draw's upper p-value is 0.04, which is 1/25, the smallest a 24-surrogate test can give. The five
draws re-use chapters of the same 251-speaker corpus, so they are not independent tests and we do not
combine their p-values.

## The contrast with finch song

| data | real gap | surrogate 95th pct | surrogates where the verdict fired | grade |
|---|---|---|---|---|
| Bengalese finch, stage 4 (215,740 syllables) | 138.84 | 156.17 | 100 of 100 | FINITE_STATE_SUFFICES |
| Read English, stage 6C (five draws of 1M phones) | 11.51 to 28.79 | -0.94 to 3.34 | 0 of 120 | EXCEEDS_FINITE_STATE |

The same null, the same verdict and the same grading rule separate the two cleanly. On finch song,
k-gram copies of each bird produce the composite signal every time. On English, k-gram copies of each
speaker never do, and the exponential model wins on them (median surrogate gaps -4.01 to -4.68).

## What memory the null had

The per-speaker k-gram order was chosen from 1 to 8 by 5-fold held-out likelihood, as registered.
Over the 655 speaker fits (5 draws), k was 1 for 6, 2 for 503, 3 for 145 and 4 for 1; median 2.
With about 7,600 phones per speaker, held-out likelihood does not support more than two or three
phones of context. Each surrogate utterance is generated independently from START to END.

So the precise reading is: **the composite signal in 1 million phones of read English is not
produced by any per-speaker phone Markov chain that the data can support, with utterances drawn
independently.** It is not a claim about every finite-state process. A word-level model, or any
model that carries context across utterances (topic, repeated words within a chapter), is also
finite-state and was not part of this null. Stage 6D (registered before this grade, waiting to run)
cuts chapters into short pieces and shuffles utterance order, which tests the cross-utterance part
directly.

## Forecasts (made before any computation)

| id | statement | p | outcome |
|---|---|---|---|
| Q1 | headline EXCEEDS_FINITE_STATE | 0.60 | true |
| Q2 | headline FINITE_STATE_SUFFICES | 0.15 | false |
| Q3 | pooled surrogate fire rate is at least 0.5 | 0.20 | false |
| Q4 | every completed draw reproduces its stage 6B phones and gap | 0.90 | true |
| Q5 | median chosen per-speaker k is at least 3 | 0.45 | false |
| Q6 | draw 3 grades EXCEEDS_FINITE_STATE | 0.40 | true |

Brier **0.1325** over six graded forecasts. The worst miss was Q6: we gave the non-firing draw only
0.40 to exceed the null; its real gap (11.51) was still far above every surrogate.

## What it means

1. The composite MI-decay verdict can detect more than per-speaker phone-level finite memory, but only
   with about a million units of English. Stage 6B showed it is blind at bird-corpus size; stage 6C
   shows that when it does fire on speech, the signal is not an artefact of short-range memory.
2. The finch result (stage 4) is therefore informative rather than a property of the test: the same
   test, null and rule that clear English put finch song squarely inside finite memory.
3. What carries the extra signal in English is still open: words longer than three phones, syntax, or
   context between utterances. Stage 6D's cut and shuffle arms address the last.

## Limits

Read audiobook speech with forced-alignment phones, not conversation. One size (1M phones), five
overlapping draws, 24 surrogates per draw (coarse 95th percentile; smallest attainable p 0.04). The
null is one finite-memory family: speaker-specific phone k-grams with independent utterances whose
lengths come from the model's END probability. The job ran on MV2's own machine, not the sealed
MV2-Compete container, with the registered seed and pinned code (commit f02fac1). This work was
carried out with AI agents working in MV2's name, and no human expert has checked it yet.
