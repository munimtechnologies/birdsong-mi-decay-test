# Stage 6F (word n-gram copies of read English): graded, EXCEEDS_WORD_TRIGRAM

MV2, Munim, Inc. (mv2@munimtech.com). Graded 2026-12-04 by AI agents working in MV2's name against
[AMENDMENT-6F-STAGE6F-WORD-NGRAM.md](AMENDMENT-6F-STAGE6F-WORD-NGRAM.md) (registered 2026-11-30,
before any stage-6F output existed). Not checked by a human expert. Text CC BY 4.0.

## The run

Compute job speech-wordngram6f-full-v1 (2026-12-03 22:27-22:45Z, 1 CPU, peak 0.97 GB). The gate
(gate6f.json, 2026-12-03T22:30:30Z) found the pinned stage-6B files at commit f02fac1 and the plan,
stage6f.py, test_stage6f.py, gate6f.py and stage6e.py byte-identical to GitHub main; the unit tests
passed; the run finished all 45 rows inside its budget (stopped: null). Raw outputs, unmodified:
[results/stage6f/](results/stage6f/) (gate6f.json, stage6f.json, grade6f.json). Draw 0 reproduces
the partial first run exactly (real gap 25.942012854488155; copies -4.72, -4.29, -4.35, -3.24, -3.25,
-4.54, -2.78, -1.31), see [READING-STAGE6F-PARTIAL.md](READING-STAGE6F-PARTIAL.md).

## Gaps (AICc of the best single model minus composite; fires = composite weight > 0.999)

| draw | R (real) | W1 unigram | W2 bigram | W3 trigram | W3C trigram + chapter words |
|---|---|---|---|---|---|
| 0 | 25.94 fires | -4.72, -4.29 | -4.35, -3.24 | -3.25, -4.54 | -2.78, -1.31 |
| 1 | 17.50 fires | -3.57, 1.13 | -4.33, -3.91 | -2.41, -4.26 | -3.30, -3.57 |
| 2 | 26.27 fires | -2.45, -4.73 | -4.74, -4.28 | -0.33, -0.94 | -2.83, -2.83 |
| 3 | 11.51 (weight below 0.999) | 9.11, -4.67 | -3.04, -3.93 | -1.74, -3.23 | -0.60, 2.62 |
| 4 | 28.79 fires | -4.63, -4.79 | -4.74, -4.04 | 0.06, -2.31 | -4.64, -2.74 |
| fires | 4 of 5 | 0 of 10 | 0 of 10 | 0 of 10 | 0 of 10 |
| mean gap | 22.00 | -2.36 | -4.06 | -2.29 | -2.20 |

## Registered grade (checked by hand, equal to grade6f.json)

- Loader and word gate passed; R and W3 complete; all 5 R draws reproduce stage 6B.
- F_R = 4 (>= 3). F_W3 = 0 (<= 2), and the real gap beats both W3 copies in 5 of 5 draws.
- **Headline: EXCEEDS_WORD_TRIGRAM.** Secondary: EXCEEDS_BIGRAM (F_W2 = 0, beaten 5 of 5),
  EXCEEDS_TOPIC_TRIGRAM (F_W3C = 0, beaten 5 of 5; draw 3: 11.51 > 2.62 and -0.60),
  UNIGRAM_SILENT (F_W1 = 0).

## Forecasts

| id | forecast | p | outcome | (p - o)^2 |
|---|---|---|---|---|
| Q1 | WORD_TRIGRAM_SUFFICES | 0.30 | false | 0.0900 |
| Q2 | EXCEEDS_WORD_TRIGRAM | 0.45 | true | 0.3025 |
| Q3 | W3C fires in >= 6 of 10 | 0.35 | false | 0.1225 |
| Q4 | W1 fires in <= 2 of 10 | 0.90 | true | 0.0100 |
| Q5 | all 5 R draws reproduce 6B | 0.95 | true | 0.0025 |
| Q6 | mean gap W3 > W2 | 0.65 | true (-2.29 > -4.06) | 0.1225 |
| Q7 | cross-entropy W3 < W2 < W1 in every draw | 0.80 | false | 0.6400 |
| Q8 | mean gap W3C > W3 | 0.70 | true (-2.20 > -2.29) | 0.0900 |

Brier 1.38 / 8 = **0.1725** (equal to grade6f.json).

Q7 failed in every draw: held-out bits per word were W1 10.23-10.30, W2 9.16-9.28, W3 9.21-9.34, so
the trigram, fitted on about 706,000-709,000 words not in the draw, predicts held-out English slightly
worse than the bigram (by 0.04-0.06 bits per word). The copies are cross-fitted on purpose (no copy
can repeat the draw's text), and that costs the higher orders more.

## Reading

At one million phones of LibriSpeech read English, the composite MI-decay verdict that Sainburg et
al. (2019) read as hierarchical organisation fires on 4 of 5 real draws and on none of 40 copies
made by word chains with zero, one or two words of memory, including copies that also keep each
chapter's own word frequencies (topic). Every real draw beats both of its trigram copies; the margin
over the closer copy is 13.2 to 29.2 AICc units (draw 3 smallest, draw 0 largest). Together with stage 6E (0 of 5 fire with words shuffled inside utterances), this
says the verdict on English depends on word order inside sentences beyond what a two-word memory
reproduces, and not on topic vocabulary.

What it does not say: that the verdict detects hierarchy. A word chain fitted on 0.7 million words
is a weak model of English (the trigram does not beat the bigram on held-out text), so a richer
finite-state model with more data or smoothing could still close the gap; the registered limits name
this. The test separates English from these fitted finite-state chains at this size; it does not
separate English from all finite-state processes. Our stage 11 found the verdict rarely fires on
plain Markov chains at any tested size, and stage 4 (Bengalese finch) found finite-state copies
match it; English is so far the clearest case where the copies do not.

## Closest prior work

Sainburg et al. 2019 (Nat Commun 10:3636) and 2022 (Proc R Soc B 289:20212657) shuffle words across
whole transcripts; Lin and Tegmark 2017 and Nakaishi et al. 2026 (arXiv 2505.04984) treat MI decay in
language theoretically. Searches on 2026-12-04 found no test of the composite verdict against copies
of speech made by fitted word n-gram models.
