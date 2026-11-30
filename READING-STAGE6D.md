# READING-STAGE6D: speakers do not make the verdict fire; chapter-length sequences help, utterance order does not

MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; not yet checked
by a human expert. Licence: CC BY 4.0 (text), Apache-2.0 (code).

Graded 2026-11-30 from the raw outputs of the registered job (AMENDMENT-6D-STAGE6D-SPEAKERS.md,
code stage6d.py, plan and code checked against GitHub by gate6d.py before it ran). The job ran on
MV2's own Inspiron machine from 2026-11-29 20:13Z to 21:42Z. Raw files: results/stage6d/stage6d.json,
results/stage6d/grade6d.json, results/stage6d/gate6d.json. Every number below is re-derived from the
raw files by test_reading_stage6d.py.

## Question

Stage 6B found that the composite (exponential plus power-law) MI-decay verdict of Sainburg et al.
(2019) first fires on read English (LibriSpeech train-clean-100) at about 1,000,000 phones. In those
draws four things grew together: phones, speakers, the number of chapter-length sequences, and the
context each sequence carries across utterances. Stage 6D pulls them apart with four registered arms:
B (all 251 speakers, data grows, 800-phone pieces), F (30 speakers, 800-phone pieces), R (stage 6B's
own 1M draws reproduced), C (R's chapters cut into 800-phone pieces) and U (R's chapters with the
order of utterances shuffled inside each chapter).

## Headline: MIXED (secondary: ORDER_NOT_NEEDED, LONG_CONTEXT_NEEDED)

None of the three registered primary stories held. SPEAKERS_DRIVE needed B to fire at 200,000
phones (it fired 0 of 5). SIZE_DRIVES needed B to fire in 3 of 5 at 1,000,000 (it fired 1 of 5).
CUT_BREAKS_VERDICT needed B to stay at or below 2 of 5 at 2,000,000 (it fired 4 of 5). All cells
were complete, so the registered rule gives MIXED.

| arm | phones per draw | verdict fired | mean gap |
|---|---|---|---|
| B | 200,000 | 0 of 5 | -2.35 |
| B | 500,000 | 0 of 5 | 2.18 |
| B | 1,000,000 | 1 of 5 | 8.17 |
| B | 2,000,000 | 4 of 5 | 25.77 |
| F | 100,000 | 0 of 5 | 0.11 |
| F | 200,000 | 0 of 5 | -2.53 |
| F | 300,000 | 0 of 5 | 0.63 |
| R | 1,000,000 | 4 of 5 | 22.00 |
| C | 1,000,000 | 0 of 5 | 8.99 |
| U | 1,000,000 | 4 of 5 | 22.72 |

Gap = AICc(exponential) - AICc(composite); positive values favour the composite. The verdict fires
when the composite holds at least 99.9% of the AICc weight. Every R draw reproduced stage 6B's phone
count and gap exactly.

## The three readings

**1. Speakers.** At bird-corpus size the verdict is silent whether the 200,000 phones come from 251
speakers (B, mean gap -2.35) or 30 (F, mean gap -2.53), and 30 speakers stay silent up to 300,000
phones. Pooling many voices does not create a false firing at this size. Because both arms are blind
here, this cannot show a speaker effect in either direction at larger sizes.

**2. Sequence length.** Cutting R's own chapters into pieces of about 800 phones (arm C, nothing
reordered) lowered the gap in every one of the five draws, and the verdict fired in none of them. With
every speaker present and pieces of the same length, arm B needs about 2,000,000 phones to fire in 4
of 5 draws, where whole chapters (stage 6B) needed about 1,000,000. Chapter-length sequences carry
part of the evidence.

**3. Utterance order.** Shuffling the order of utterances inside each chapter (arm U) left the
verdict firing in 4 of 5 draws, the same draws as R, with a mean gap of 22.72 against 22.00. Whatever
the long sequences add does not depend on the order in which utterances are read.

| draw | R gap | C gap | U gap | C minus R | U minus R |
|---|---|---|---|---|---|
| 0 | 25.94 (fired) | 10.04 (no) | 23.36 (fired) | -15.90 | -2.58 |
| 1 | 17.50 (fired) | 7.75 (no) | 40.22 (fired) | -9.75 | 22.72 |
| 2 | 26.27 (fired) | 8.09 (no) | 23.17 (fired) | -18.18 | -3.10 |
| 3 | 11.51 (no) | 8.38 (no) | 7.39 (no) | -3.13 | -4.12 |
| 4 | 28.79 (fired) | 10.67 (no) | 19.44 (fired) | -18.12 | -9.35 |

R and U sequences are whole chapters (mean length about 6,000 phones); C sequences average about 860
phones. The five draws re-use chapters of one 251-speaker corpus, so they are not independent tests.

So the evidence the verdict uses on English is spread over chapter-length stretches, but it is not
carried by the sequence of utterances. One reading is that something shared across a chapter (its
words, topic or reader) adds to the curve; another is that the within-sequence shuffled baseline that
the pipeline subtracts behaves differently on short pieces. Stage 6E (word order) was registered to
look inside utterances.

## Forecasts (made before any computation)

| id | statement | p | outcome |
|---|---|---|---|
| Q1 | headline SIZE_DRIVES | 0.40 | false |
| Q2 | headline SPEAKERS_DRIVE | 0.08 | false |
| Q3 | headline CUT_BREAKS_VERDICT | 0.30 | false |
| Q4 | F fires in at most 1 of 5 at 200,000 | 0.85 | true |
| Q5 | C fires in at least 3 of 5 | 0.40 | false |
| Q6 | U fires in at least 3 of 5 | 0.35 | true |
| Q7 | every R draw reproduces stage 6B | 0.92 | true |
| Q8 | mean gap of B at 2,000,000 above B at 200,000 | 0.80 | true |

Brier **0.113** over eight graded forecasts. The worst miss was Q6: we expected shuffling utterance
order to hurt (0.35 that it would still fire); it did not.

## Limits

Read audiobook speech with forced-alignment phones. Five draws per cell, all from one corpus. The
piece length (800 phones) is one choice. The headline is MIXED by the registered rule; the readings
above are the secondary rules and the per-draw comparisons, not a new rule. The job ran on MV2's own
machine with the registered seeds and pinned code (commit f02fac1). This work was carried out with AI
agents working in MV2's name, and no human expert has checked it yet.
