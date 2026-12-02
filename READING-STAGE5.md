# Reading of stage 5: Cassin's vireo song against per-bird finite-memory syntax

MV2, Munim, Inc. (mv2@munimtech.com). Graded 2026-12-02 with AI agents working in MV2's name; no
human expert has checked it yet. Text CC BY 4.0, code Apache-2.0. Registered plan:
[AMENDMENT-5-STAGE5-VIREO.md](AMENDMENT-5-STAGE5-VIREO.md) (2026-11-24, before any vireo file was
read) and its loader fix [AMENDMENT-5A-VIREO-LOADER.md](AMENDMENT-5A-VIREO-LOADER.md) (2026-11-27,
before any cell of S1 Table or any label sequence was read). Job `birdsong-mi-vireo5-v2`, started
2026-12-02 07:44 UTC. Raw outputs: [results/stage5/](results/stage5/).

## Grade: UNRESOLVED_UNCALIBRATED

The registered grade needs the self-check to calibrate T5c: the finite-memory test may say
EXCEEDS in at most 12.5% of the S0 worlds and of the S1 worlds. The job was stopped from outside
(exit 143) 47 minutes into the self-check, after 12 of 12 S0 worlds and 9 of 12 S1 worlds. T5c had
already said EXCEEDS in **2 S1 worlds** (S1#2 and S1#6). Two of twelve is 16.7%, so whatever the last
three S1 worlds give, T5c is not calibrated, and the registered final grade is
UNRESOLVED_UNCALIBRATED. Had it calibrated, the grade would have been WITHIN_BOUT_EXCESS (T5c
EXCEEDS and bout order not needed). We report the real-data numbers in full below, because they
are the first test of the 2019 vireo claim against fitted finite-state copies of the same birds,
but by our own rule they do not yet show anything beyond finite state.

## Data (load_report5.json)

figshare 3081814 v1 (Hedley 2016, CC BY 4.0), `Textgrids.zip` md5 443655cbd17ee4134cd63c4d427a91f4,
matching figshare. 221 TextGrids, all parsed; bird and date of all 221 from S1 Table
(sha256 445d99cc9e0843779edaf663fd32eb9231b95cf992d9f45279093c39062c7f52; bird column
"Individual", date column "Recording Date"). Grouping: bird-day. 14 birds, 152 bird-days, 628 bouts,
57,626 phrases, 131 phrase types.

| bird | days | bouts | phrases | types | chosen k |
|---|---|---|---|---|---|
| AGBk | 27 | 80 | 10,351 | 56 | 2 |
| AGO | 16 | 93 | 4,497 | 53 | 2 |
| AOBu | 13 | 114 | 7,047 | 62 | 2 |
| AYO | 8 | 20 | 1,355 | 47 | 1 |
| BuRA | 13 | 60 | 4,942 | 53 | 2 |
| GRA | 8 | 31 | 3,929 | 61 | 2 |
| Gate | 3 | 20 | 1,576 | 47 | 1 |
| Gully | 2 | 8 | 2,324 | 48 | 2 |
| Meadow | 2 | 10 | 1,505 | 44 | 2 |
| ORA | 8 | 27 | 2,297 | 47 | 2 |
| RYA | 8 | 26 | 3,040 | 48 | 2 |
| WABk | 22 | 62 | 8,631 | 57 | 2 |
| YAW | 13 | 30 | 3,170 | 53 | 1 |
| YBuA | 9 | 47 | 2,962 | 53 | 2 |

k is the Markov order chosen by 5-fold held-out log-likelihood among 1 to 8 (stage5_results.json,
`kgram`). Every bird gets k of 1 or 2, in line with Hedley's finding that vireo syntax lies between
first and second order. With 1,355 to 10,351 phrases over 44 to 62 types per bird, the held-out
choice is also limited by how much data each bird has.

## Tests (stage5_results.json)

| test | result |
|---|---|
| T5a, real pooled curve | composite best by AICc (exponential -596.17, power law -340.84, composite -694.51); exponential minus composite gap 98.33; composite weight 1.0: **fires** |
| T5b, bouts reordered within each day (100) | 100 of 100 fire; gap 95th percentile 117.43; p_order 0.2376 |
| T5c, per-bird k-gram surrogates (100) | 30 of 100 fire; gap 95th percentile 40.18; real gap 98.33; p_upper 0.0099: **EXCEEDS_FINITE_STATE** |

No k-gram surrogate came near the real gap (p_upper 0.0099 = 1/101, the smallest value 100
surrogates allow). Reordering bouts within a day leaves the verdict in place, so whatever the
k-gram copies miss lives inside bouts, not in the order of bouts.

## Self-check of T5c (results/stage5/selfcheck5_partial_log.txt; 40 surrogates per world)

| world | what it is | worlds run | composite verdict (T5a) fires | T5c says EXCEEDS |
|---|---|---|---|---|
| S0 | per-bird chain between first and second order (in the k-gram class) | 12 of 12 | 0 | 1 |
| S1 | 10-state hidden Markov model (finite-state, outside the k-gram class) | 9 of 12 | 0 | 2 |
| S3 | bout types that persist across bouts | 0 of 12 | not run | not run |
| S4 | Lin-Tegmark recursive bouts (positive control) | 0 of 12 | not run | not run |

S0 calibrates (1 of 12, 8.3%); S1 does not (2 of 12 is already above 12.5%). The partial
self-check is the job's own stdout, one line per finished world; the job never wrote
selfcheck5.json or grade5.json because it was stopped before the grade step.

## Predictions (Brier score)

| id | prediction | prior | outcome |
|---|---|---|---|
| V1 | T5a fires on the real pooled curve | 0.75 | true |
| V2 | chosen k at most 2 for at least 75% of kept birds | 0.70 | true (14 of 14) |
| V3 | self-check calibrates T5c | 0.60 | false (S1 at least 2 of 12) |
| V4 | at least 50% of bout-order permutations still fire | 0.65 | true (100%) |
| V5 | final grade FINITE_STATE_SUFFICES | 0.50 | false |
| V6 | S4 power at least 0.5 | 0.50 | not graded (S4 never ran) |
| V7 | the loader passes on the first run | 0.55 | false (graded 2026-11-27) |

Brier score 0.198 over the six graded predictions (mean of (outcome - prior)^2).

## What this means

On Cassin's vireo, one of the four species behind the 2019 claim (Sainburg, Theilman, Thielk and
Gentner, Nat Commun 10:3636), the composite verdict fires, and per-bird k-gram copies of the same
birds reproduce it only 30% of the time and never reach the real song's margin. This is the
first species in our series where the real song clearly beats the k-gram copies; on Bengalese
finches ([READING-BF4.md](READING-BF4.md)) the copies matched it. But the same test also said
EXCEEDS on 2 of 9 worlds generated by a 10-state hidden Markov model, a finite-state process the
k-gram class cannot copy when data are short. On vireo-sized data, "beats the k-gram copies" can
therefore still be finite-state structure with a hidden state: for example a slow switch between
phrase-type sets inside a bout. Hedley (2016) found that vireo n-gram counts above second order
vary more than a time-homogeneous second-order model allows, so this is a live explanation, not a
technicality.

The next step is registered separately as stage 5B
([AMENDMENT-5B-VIREO-REGIME.md](AMENDMENT-5B-VIREO-REGIME.md)): a richer finite-state null that adds
a hidden regime chain to each bird's k-gram, with the number of regimes chosen by held-out
likelihood, and a self-check on the very same S0, S1 and S4 worlds.

## Limits

The self-check stopped early (S1 9 of 12, S3 and S4 not run), so V6 is ungraded and S4 power is
unknown for the k-gram test. Bird and day come from the authors' S1 Table; order within a day is
file (recording number) order. The figshare annotations may differ from the Bird-DB copy the 2019
paper used. The k-gram class with k from 1 to 8 is one finite-state family. Prior work searched
2026-11-24 and again 2026-12-02 (web search on Cassin's vireo mutual information, hidden Markov
models of vireo syntax and re-analyses of Sainburg et al. 2019): no published test of this verdict
on vireo song against fitted finite-state surrogates was found. Closest: Hedley 2016 (PLoS ONE
11:e0150822; Markov order, not MI decay), Katahira et al. 2011 (hidden Markov models of Bengalese
finch syntax), Markowitz et al. 2013 (long-range order in canary song) and Nakaishi et al. 2026
(TACL; arXiv 2505.04984; power law and hierarchy in language).
