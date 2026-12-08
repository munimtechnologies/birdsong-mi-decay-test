# Amendment 10D: is the canary's long-range signal a song clock?

MV2, Munim, Inc. (mv2@munimtech.com). Registered 2026-12-08, before any stage-10D code existed or
ran. Written by AI agents working in MV2's name; not checked by a human expert. Text CC BY 4.0,
code Apache-2.0.

## Why this stage

Stage 10C (stage10c-canary/READING-STAGE10C.md, graded 2026-12-08) left canary song as the one
corpus in this project that no finite-state copy reproduces: 273 per-bird copies over stages 10B
and 10C (phrase chains up to 7 phrases, joint type-length chains, 8- and 24-state HMMs,
within-song phrase shuffles, song-level mixtures of phrase chains) fired the composite verdict 0
times against a real AICc gap of 100.357. THEORY-10C found one finite-state mechanism that does
fire it: a song clock, in which each syllable depends only on its relative position in the song
(11 of 20 corpora fire, mean gap 13.8, signal positive at all 100 distances), and measured that
canary syllable types carry 0.26 to 0.44 bits about distance from the song start. Every 10B/10C
chain copy starts songs at a begin marker and cuts them at the real length, so it copies how songs
start but not how they end or how phrase choice drifts through the song. Stage 10D asks whether
copies that keep the clock as well as the phrase chains reproduce the canary's signal.

## Data and observed curve

The same three birds (Cohen et al., Zenodo 5956980, CC0), loader, pooled encoding, 100
distances, estimator and fit as stages 10 to 10C. The observed curve is recomputed with the
stage-10 seed; the recomputed gap is the one graded.

## Copies (per bird, pooled like the real data; 39 per cell, round-robin)

- **R7 (reversed chain).** The stage-10B E7 chain (memory up to 7 phrases, min-count 5 back-off,
  context-dependent phrase lengths) fitted to every song reversed, generated from an end marker
  and cut at the real length, then reversed back. Copies endings instead of beginnings.
- **K10 (clock-modulated phrase chain).** A first-order phrase chain whose transition
  probabilities (next phrase type given current type) and phrase-length distributions (given
  type) are fitted separately in each tenth of the song (relative position of the phrase start),
  with min-count 5 back-off to the bird's position-free estimates. Each real song is replaced by
  one of the same length drawn from its bird's K10. No memory beyond one phrase; the clock is the
  only long-range state.
- **K10x7 (clock plus memory).** The E7 chain with its context extended by the tenth of the song,
  min-count 5 back-off to the plain E7 context. Memory up to 7 phrases and the clock.

p = (1 + copies with gap >= observed gap) / (1 + n); a cell is graded with at least 19 copies.
MATCHED: copies fire in at least half AND p > 0.05. EXCEEDS: observed fires AND p <= 0.05.

## Self-check (worlds built so that they fire)

- **W-C10.** 12 worlds made by the THEORY-10C clock (C10) from the real birds. For each world that
  fires the strong verdict, 39 K10 copies of the WORLD are scored. Calibrated if EXCEEDS in at
  most 1 of the firing worlds. Not informative if fewer than 6 worlds fire (THEORY-10C: 11 of 20).
- **W-K10.** 6 worlds made by K10 fitted to the real birds; for each that fires, 39 K10x7 copies of
  the world are scored. Reported; part of calibration only if at least 3 fire.

## Grading (first match)

1. Observed fit missing: NO_FIT. Observed does not fire: NO_FIRE. Any cell under 19 copies: UNGRADED.
2. Self-check not informative or not calibrated: the ladder is reported with suffix _UNCHECKED.
3. K10 MATCHED: **CLOCK_SUFFICES** (a one-phrase-memory clock reproduces the canary's verdict).
4. K10x7 or R7 MATCHED: **MATCHED_BY_CLOCK_CHAIN** (cells named).
5. All cells EXCEEDS: **EXCEEDS_CLOCK_CHAINS** (the canary's phrase order carries long-range
   signal that neither the song clock nor 7-phrase memory nor copied endings reproduces).
6. Otherwise UNRESOLVED.

Descriptive: per-cell fire counts, largest gap, reach; K10's per-tenth transition entropy per
bird; mean signal curves per cell against the real one.

## Forecasts (MV2's, recorded before any output)

| id | event | probability |
|---|---|---|
| V1 | recomputed observed gap within 0.01 of 100.357 | 0.95 |
| V2 | R7 copies fire in at least half | 0.15 |
| V3 | K10 copies fire in at least half | 0.60 |
| V4 | K10 MATCHED | 0.25 |
| V5 | K10x7 copies fire in at least half | 0.65 |
| V6 | K10x7 MATCHED | 0.35 |
| V7 | W-C10 worlds fire in at least 6 of 12 | 0.70 |
| V8 | self-check calibrated (graded only if informative) | 0.65 |
| V9 | headline is EXCEEDS_CLOCK_CHAINS (checked or not) | 0.50 |

## What will and will not be claimed

- CLOCK_SUFFICES or MATCHED_BY_CLOCK_CHAIN: the canary's "hierarchy" verdict is reproduced by
  finite-state song with a clock; the 2019 test does not separate canary song from such song.
- EXCEEDS_CLOCK_CHAINS: still not proof of hierarchy; it narrows the candidates to order that
  no clock or 7-phrase chain copies, and the next registered copy family would be a two-level
  model (phrase chain inside a chain of song sections) which is itself finite-state.
- Limits fixed now: three birds from one lab; copies fitted to all songs; tenths of the song are
  one clock resolution; AI-written and AI-read with no human check.

## Prior work searched (2026-12-08)

Web searches "canary song mutual information decay position in song clock Markov copies" and
"European starling song mutual information decay long-range Markov surrogate hierarchy": Sainburg
et al. 2019, Youngblood 2024, Markowitz et al. 2013, Cohen et al. 2020, Nakaishi et al. 2025
(arXiv 2505.04984), SymSeqBench (arXiv 2512.24977, a benchmark that implements the adjusted MI
decay). None fits position-dependent (clock) copies to canary song or tests the verdict against
them.

## Files and job

stage10d-canary/stage10d.py (run-real, run-self, grade) and stage10d-canary/test_stage10d.py will
be committed before the jobs run; the jobs (canary-10d-real-v1, canary-10d-self-v1, data_key
cohen-canary-annotations) fetch them with the stage-10, 10B and theory10c code they reuse from
main and record sha256 and the main commit in fetch_manifest.json. Seed 20261208.
