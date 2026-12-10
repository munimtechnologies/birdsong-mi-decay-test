# Stage 10E implementation notes (written 2026-12-09, before any 10E output exists)

Licence: Apache-2.0 (code), CC BY 4.0 (text). Made with AI agents working in the name of MV2 of
Munim, Inc. (mv2@munimtech.com). Not checked by a human expert. The code was written without being
run by its authors (no shell in this run); the unit tests in test_stage10e.py run first in every job
and a failing test stops the job before any 10E number exists.

Choices AMENDMENT-10E-CANARY-SECTIONS.md left open, fixed here before any output:

## E15
- `b.TypeChainGen(phrase_lists, order=15)` from stage 10B: same variable-order rule (longest suffix of
  the history, begin marker included, seen at least 5 times; else shorter), same (previous type, type)
  length sampler with back-off to the type's lengths below 5 phrases, same redraw when a phrase repeats
  the previous type (at most 20 tries). Only the maximum order differs from E7.

## MS4 / MS8 (Markov-switching phrase chain)
- Data: each bird's phrase lists (type, length) from `stage10.phrases`. The EM runs on phrase TYPES only;
  lengths do not enter the likelihood.
- Model: section z_1 ~ pi; z_(i+1) | z_i ~ A; phrase type x_i | z_i, x_(i-1) ~ B[z_i, x_(i-1), .] with the
  begin marker as x_0. Emissions condition on the previous phrase TYPE, so the forward-backward is the
  standard one for a hidden Markov model with observed-input emissions.
- A type never follows itself (a repeat would be the same phrase): B's entries with x == previous type
  are fixed at 0 and smoothing is not added there (when a bird has only one type, nothing is excluded).
- Smoothing: additive 0.01 on pi, every row of A, and every allowed entry of B, applied in every M-step
  (so EM maximises a lightly penalised likelihood; the log-likelihood may fall by tiny amounts between
  iterations and the stop rule below only looks at its relative change).
- Initialisation per restart, from a numpy Generator seeded by `(20261209 * 1000003 + crc32("cell|tag|bird"))
  mod 2^32`: pi and A random and positive with a sticky diagonal (A = rand + 1 + 2 I, row-normalised);
  B = (bigram counts of (previous type, type) + 0.5) times (0.05 + Exponential(1)) noise per section,
  row-normalised over allowed entries. Five restarts; the one with the highest final log-likelihood is
  kept. Up to 60 iterations; stop early when |LL - LL_previous| <= 1e-6 |LL_previous|.
- Batched implementation: all songs of a bird are padded to the longest song and processed together (a
  scaled forward-backward in numpy, one Python loop over song positions). Memory grows with
  songs x longest song x K; the job asks for 2 GB.
- Section of each training phrase for the length tables: the argmax of its posterior under the kept fit.
  Lengths of a phrase of type t in section z are drawn uniformly from the training lengths of (z, t) if
  there are at least 5, otherwise from the type's lengths (all sections).
- Generation: z_1 ~ pi, x_1 ~ B[z_1, begin, .], length from the (z, type) table, z_2 ~ A[z_1, .], and so on
  until the song is at least as long as the real song; it is then cut at the real length in syllables.

## Corpora, copies and verdicts
- Same estimator, fits, verdict (`fire_strong`: composite best with AICc weight above 0.999), p rule
  and cell grading as 10D (p = (1 + copies with gap >= observed gap) / (1 + n), graded at 19 or more
  copies; MATCHED = fires in at least half and p > 0.05; EXCEEDS = p <= 0.05). 39 copies per cell,
  round-robin over cells. Copy i of a cell uses the random stream (20261209, tag, cell, i).
- Headline order: E15 MATCHED gives DEEP_MEMORY_SUFFICES; else MS4 or MS8 MATCHED gives SECTIONS_SUFFICE
  (cells named); else all three EXCEEDS gives EXCEEDS_SECTION_CHAINS; else UNRESOLVED. Suffix _UNCHECKED
  unless the self-check passes.

## Self-check
- For W-E15 and W-MS8: a family fitted to the three real birds makes candidate worlds of real-corpus
  size, random stream (20261209, "world", family, index); candidates are scored until 6 fire the strong
  verdict or 24 are spent. Names E01..E24 and M01..M24. A firing world gets 39 copies of the SAME family
  fitted to the WORLD (EM seeds tagged with the world name).
- Family status: NOT_INFORMATIVE (all 24 scored, fewer than 4 fire), UNFINISHED (fewer than 4 fire so
  far, candidates left), UNGRADED (4 or more fire but a world's copies are below 19), PASS (EXCEEDS in at
  most 1 firing world) or FAIL. Overall: any FAIL -> SELF_FAIL; else any UNGRADED -> SELF_UNGRADED; else
  any PASS -> SELF_PASS (an unfinished or uninformative family does not block it); else any UNFINISHED
  or missing family -> SELF_UNGRADED; else SELF_NOT_INFORMATIVE.
- Reported per family: how many candidates were needed to reach a firing world (worlds[...] lists every
  candidate with its observed gap and whether it fired).

## Forecasts X1-X7 grading
- X1 observed gap within 0.01 of 100.357. X2, X3, X4: E15, MS8, MS4 fire in at least half of 39 copies.
  X5: the base headline is EXCEEDS_SECTION_CHAINS. X6: at least 6 of the 24 MS8 candidate worlds fire
  (True once 6 fire; False if all 24 were scored with fewer; otherwise not graded). X7: the self-check
  passes (graded only when SELF_PASS or SELF_FAIL). Brier over the graded ones.

## Record keeping
- Every job writes python, numpy and scipy versions into its result JSON and fetch manifest, and runs
  from one pinned commit of main (fetch10e.py).

## Why sections are a fair next copy
Markowitz et al. 2013 (PLoS Comput Biol, "Long-range order in canary song") described the same canary
rules both as 4th-7th order Markov processes on phrases and as a 2nd-3rd order process on larger units
that contain several phrases. E15 is the first description with more room; MS4/MS8 are the second.
