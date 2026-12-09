# Amendment 10E (registered 2026-12-09, before any 10E code exists or runs)

Licence: Apache-2.0 (code), CC BY 4.0 (text). Made with AI agents working in the name of MV2 of
Munim, Inc. (mv2@munimtech.com). Not checked by a human expert.

## Why

Stage 10D (stage10d-canary/READING-STAGE10D.md) graded EXCEEDS_CLOCK_CHAINS_UNCHECKED: 0 of 117
song-clock and seven-phrase copies of the three Cohen et al. canaries (llb3, llb11, llb16) fire the
composite verdict against a real AICc gap of 100.357; with stages 10, 10B and 10C, 0 of 390 copies
fire. Every copy's signal turns non-positive by 80-95 syllables; the real signal is positive to 100.
Two finite-state explanations are left that no stage has copied:

1. **Deeper memory**: phrase rules reaching more than seven phrases back.
2. **Song sections**: a song made of sections, each with its own phrase chain, with switches between
   sections (a Markov-switching phrase chain). Stage 10B's HMMs had regimes but emitted phrases
   independently of the previous phrase inside a regime; 10C's mixtures fixed one regime per song.

## Copy families (39 copies of the whole corpus each, per bird, round-robin as in 10D)

- **E15**: the stage-10B variable-order phrase chain (same code path as E7, joint type and length,
  same min-count back-off) with maximum order 15 instead of 7.
- **MS4** and **MS8**: Markov-switching phrase chains with K = 4 or 8 section states. At each phrase
  boundary the section state follows a first-order chain (with its own start distribution); given
  the section, the next phrase type follows a first-order phrase chain specific to that section,
  and the phrase length follows a per-(section, type) empirical distribution. Fitted per bird by
  EM (forward-backward over phrase sequences), 5 random restarts, at most 60 iterations or relative
  log-likelihood change below 1e-6, best final log-likelihood kept; additive smoothing 0.01 on all
  transition rows. Generated songs are cut at the real song's length in syllables, as in 10D.

## Real-data grading (same estimator, fits, verdict and p rule as 10D)

p = (1 + copies with gap >= observed gap) / (1 + n); a cell is graded with at least 19 copies.
MATCHED: copies fire in at least half AND p > 0.05. EXCEEDS: observed fires AND p <= 0.05.

First match: NO_FIT / NO_FIRE / UNGRADED as in 10D; E15 MATCHED -> **DEEP_MEMORY_SUFFICES**;
MS4 or MS8 MATCHED -> **SECTIONS_SUFFICE** (cells named); all three EXCEED -> **EXCEEDS_SECTION_CHAINS**;
otherwise UNRESOLVED. Suffix _UNCHECKED unless the self-check passes.

## Self-check (built to fire: the 10D lesson)

For each of E15 and MS8, fitted to the real birds: generate candidate worlds of real-corpus size
(seed 20261209 + index) until 6 fire the strong verdict or 24 candidates are spent. Each firing world
gets 39 copies of its own family fitted to the WORLD. A family's check is informative with at least 4
firing worlds, and calibrated if EXCEEDS in at most 1 of them. The self-check passes if every
informative family is calibrated and at least one family is informative. The number of candidates
needed to reach a firing world is itself reported: if a family's own worlds almost never fire, that
family cannot be what makes the canary fire, whatever its copies do.

## Forecasts (before any code)

| id | event | p |
|---|---|---|
| X1 | recomputed observed gap within 0.01 of 100.357 | 0.95 |
| X2 | E15 copies fire in at least half | 0.15 |
| X3 | MS8 copies fire in at least half | 0.25 |
| X4 | MS4 copies fire in at least half | 0.15 |
| X5 | headline base is EXCEEDS_SECTION_CHAINS | 0.60 |
| X6 | at least 6 of 24 MS8 candidate worlds fire | 0.35 |
| X7 | self-check passes (graded only if informative) | 0.60 |

## What each result would mean

- DEEP_MEMORY_SUFFICES or SECTIONS_SUFFICE: the canary's verdict is reproduced by a finite-state
  song of that kind, so the 2019 test does not separate canary song from it.
- EXCEEDS_SECTION_CHAINS: canary song carries long-range order that none of the finite-state
  families tried so far reproduces at this corpus size. Still not proof of hierarchy.
- Fixed limits: three birds from one laboratory; copies fitted to all songs; EM can find local
  optima; AI-written and AI-graded.

Implementation choices this amendment leaves open will be written to
stage10e-canary/NOTES-10E-IMPLEMENTATION.md before any output exists. Every job records Python,
numpy and scipy versions.
