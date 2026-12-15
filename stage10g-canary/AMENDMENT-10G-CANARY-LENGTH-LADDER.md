# Amendment 10G: the canary length ladder

Status: registered 2026-12-15, together with the 10G code and before any 10G output exists.
Written by AI agents working in MV2's name (MV2, Munim, Inc., mv2@munimtech.com). No human expert has
checked it yet. Licence: text CC BY 4.0; code Apache-2.0.

## Why
Across stages 10 to 10E, 0 of 507 finite-state copies of the three Cohen et al. canaries (llb3,
llb11, llb16; 6,138 songs, 924,514 syllables) fired the composite "hierarchy" verdict of Sainburg et
al. (2019) against a real AICc gap of 100.357. Stage 10C showed that shuffling the order of phrases
inside each song removes the signal beyond about 35 syllables, so the long-range signal needs phrase
order.

Every copy so far changed two things at once: the order of phrase types (drawn from a fitted model)
and the length of every phrase, that is, how many times its syllable is repeated (drawn from the
bird's lengths for the type, or for the previous type and the type). So the 507 failures do not say
which of the two the copies get wrong. This stage is the mirror image of 10C's phrase shuffle: keep
every real song's sequence of phrase types exactly and redraw only the lengths. No model of order is
fitted. If the verdict survives, the copies fail on order and repeat counts are a detail. If it does
not, the "hierarchy" verdict on syllables depends on how long each phrase is held in its context,
which no phrase-type grammar describes.

Closest prior work: Markowitz et al. 2013 (PLoS Comput Biol, "Long-range order in canary song")
showed with contingency tests that phrase duration and later transitions are linked; a 2026 preprint
("Syllable repetition reveals links between distant phrases in birdsong", bioRxiv 2026.05.12.724669)
reports linked repeat counts between distant phrases in Bengalese finches. Neither applies the
mutual-information decay verdict, and neither redraws lengths under a kept phrase order. Searches on
2026-12-15 found no such test for canary song.

## What was already seen (disclosure)
Stage 10F is running while this is written. Its first log lines were read before this registration:
the observed gap (100.3569), the real within-song repeat rate (13,597 of 47,848 phrases after the
first, 0.2842) and the E7 reference repeat rates (0.340 to 0.342). No 10F copy result had been seen.
Nothing about phrase lengths under a kept order has been computed by anyone here.

## What runs (stage10g-canary/stage10g.py, one job)
39 whole-corpus copies per cell, round-robin, random streams from seed 20261215 with tag
"ladder10g"; each bird's length pools are its own; a copy keeps every song's phrase-type order, and
a song's length in syllables is whatever its redrawn lengths add up to.

- **ID**: the real corpus untouched, scored with a new shuffle seed per copy. Positive control, and
  a measurement of how much one shuffle draw moves the canary gap (stage SEED-1 found a standard
  deviation of 12 to 18 for starlings).
- **LN**: each phrase's length redrawn, with replacement, from the bird's phrases with the same
  (previous type, type, next type); song start and end count as neighbours. Pools under 5 phrases
  fall back to LP's pool, then LT's.
- **LP**: redrawn from phrases with the same (previous type, type); under 5 phrases, LT's pool. This
  is exactly the length rule of the FO, SA1, E7 and E15 copies.
- **LT**: redrawn from the bird's phrases of the same type.

Each rung keeps strictly less about lengths than the one above it. The share of phrases drawn at
each pool level is fixed by the data and reported.

Measurement (no fitting): plug-in mutual information (nats) between the phrase types k phrases apart
inside a song, k = 1 to 8, per bird and averaged over birds with pair counts as weights, for the real
corpus and for 3 corpora each of the stage-10B E7 chain and the stage-10F first-order chain (random
streams from seed 20261216).

No separate self-check job. ID is the positive control through the same code path, and 10C's phrase
shuffle (order destroyed, lengths kept, 0 of 39 fire) is the matching negative. What each rung keeps
is tested deterministically in test_stage10g.py on toy songs whose lengths depend only on the type,
only on the previous type, or only on the next type.

## Decision rules (copied from headline and grade_results)
A cell **keeps** the verdict if at least half its copies fire the strong composite verdict.

- ID does not keep it: **REAL_VERDICT_SEED_FRAGILE** (stop; nothing else is read).
- LT keeps it: **ORDER_ALONE_KEEPS_VERDICT**.
- else LP keeps it: **NEEDS_LENGTH_GIVEN_PREVIOUS_TYPE**.
- else LN keeps it: **NEEDS_LENGTH_GIVEN_NEIGHBOURS**.
- else **NEEDS_DEEPER_LENGTH_CONTEXT**.

Reported whatever the headline: fires and every gap per cell, the median gap as a share of ID's, the
mean signal at distance 70, the ID gap's standard deviation and range, the copies' sizes in
syllables, and the phrase-lag information curves.

## Forecasts (Brier over graded ones)
| ID | Forecast | Prob |
|---|---|---|
| Z1 | observed gap within 0.01 of 100.357 | 0.95 |
| Z2 | ID fires in every copy | 0.90 |
| Z3 | standard deviation of the ID gaps below 10 | 0.70 |
| Z4 | LN keeps the verdict | 0.55 |
| Z5 | LP keeps the verdict | 0.45 |
| Z6 | LT keeps the verdict | 0.40 |
| Z7 | LP mean signal at d = 70 above 0.1127 (halfway between real 0.1549 and E15 copies 0.0705) | 0.50 |
| Z8 | fires ordered LT <= LP <= LN <= ID | 0.75 |
| Z9 | E7 copies' phrase information at lag 4 is at least 0.8 of the real one | 0.65 |
| Z10 | first-order copies' phrase information at lag 4 is at least 0.8 of the real one | 0.20 |

We are close to even on the main question. The argument for "order alone": the phrase shuffle killed
the signal, and lengths are mostly set by the type. The argument against: E7 and E15 chains should
already carry most phrase-order information a few phrases out (Z9), yet they lose half the signal at
distance 70, and they share one thing with LP, the length rule.

## How it will be read
- ORDER_ALONE_KEEPS_VERDICT with Z9 false: the chains simply do not reproduce canary phrase order,
  and the next stage looks at what order they miss (drift across days, whole-song routes).
- LP or LT loses the verdict: the canary's "hierarchy" verdict on syllables depends on repeat counts
  in context. That would be the first direct evidence that the mutual-information decay verdict in
  this bird is carried by how long phrases are held, not by which phrase follows which. It would need
  an independent look before any strong claim, and it is not a statement about hierarchy either way.
- ORDER_ALONE_KEEPS_VERDICT with Z9 true (chains carry the order information, lengths do not
  matter, yet copies fail) would be a contradiction to resolve before anything else is said.
- A partial loss (a cell keeps the verdict with a much smaller gap) is reported as such, using the
  ID spread as the yardstick; single-draw differences under two ID standard deviations are noise.

## Runs
One sealed CPU job on MV2's machines (numpy 2.1.3, scipy 1.14.1 as in 10E and 10F) and the same code
on his Inspiron laptop through run-canary-10g.sh; code fetched from one pinned commit of main by
fetch10g.py, unit tests first. Whichever finishes first is graded by hand with grade_results; the
other is the replicate. Results go to results/stage10g/.
