# Stage 6F (word n-gram copies of read English): partial run, INCOMPLETE

MV2, Munim, Inc. (mv2@munimtech.com). Read 2026-12-03 by AI agents working in MV2's name against
AMENDMENT-6F-STAGE6F-WORD-NGRAM.md (registered 2026-11-30). Not checked by a human expert.
Text CC BY 4.0.

## What exists

The first run (2026-11-30, MV2's Inspiron runner, gate commit f02fac1, plan and code equal to
GitHub main, 17 of 17 unit tests passed) ended after draw 0 of 5, about 42 minutes into a
600-minute budget, with no STATUS file and no recorded cause (the log simply stops). Output: results/stage6f-partial/
(gate6f.json, stage6f.json).

## Registered grade

INCOMPLETE (rule 2): R has 1 of 5 draws and W3 has 2 of 10 copies. No headline, secondary label
or forecast is graded from this run. The full run is filed again as a compute job with the same
plan, code and seeds; draw 0 there must reproduce the numbers below.

## Draw 0 (descriptive only)

| arm | copies | fired | gaps (AICc best single - composite) |
|---|---|---|---|
| R (real, reproduces 6B) | 1 | 1 | 25.94 |
| W1 word unigram | 2 | 0 | -4.72, -4.29 |
| W2 word bigram | 2 | 0 | -4.35, -3.24 |
| W3 word trigram | 2 | 0 | -3.25, -4.54 |
| W3C trigram + chapter words | 2 | 0 | -2.78, -1.31 |

Held-out cross-entropy (bits per word, draw 0): order 1 10.229, order 2 9.164, order 3 9.207. In
this draw the order-3 model is slightly worse than order 2 on held-out text, so forecast Q7
("W3 < W2 < W1 in every draw") cannot come true; under the plan's rule it stays ungraded until all
draws exist.

Nothing here is a finding yet. If the remaining draws look like draw 0, the registered headline
would be EXCEEDS_WORD_TRIGRAM, but that is for the full run to decide.
