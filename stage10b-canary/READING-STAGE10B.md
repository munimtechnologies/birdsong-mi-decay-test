# Reading of stage 10B: canary song against longer and hidden-state finite-state copies

MV2, Munim, Inc. (mv2@munimtech.com). Graded 2026-12-05 by hand, by AI agents working in MV2's
name, applying the rules of AMENDMENT-10B-CANARY.md (registered 2026-12-03, before any 10B output)
and its code (stage10b.grade_results). No human expert has checked this. Text CC BY 4.0.

## Registered grade: EXCEEDS_LONGER_FINITE_STATE_UNCHECKED

- Observed: pooled song of three canaries (Cohen et al., Zenodo 5956980, CC0; 6,138 songs, 924,514
  syllables) fires the strong composite verdict with an AICc gap of **100.357** (stage 10's value
  reproduced to 1e-12). Its signal is positive at all 100 distances.
- All four copy families were fitted to each bird's own songs, with 39 copies each (156 in all).
  **None of the 156 fired.** Every cell has p = 1/40 = 0.025, the smallest possible with 39 copies:

| Cell | What it is | Copies | Fired | Largest copy gap | Distances with positive signal |
|---|---|---|---|---|---|
| E7 | phrase chain, memory up to 7 phrases | 39 | 0 | -0.41 | 85-90 |
| J3 | chain over (phrase type, length tercile), memory 3 | 39 | 0 | -0.26 | 84-89 |
| H8 | 8-state hidden Markov model over phrase types | 39 | 0 | -4.93 | 44-46 |
| H24 | 24-state hidden Markov model over phrase types | 39 | 0 | -3.37 | 71-76 |
| real song | | | fires | 100.36 | 100 |

- **Self-check: SELF_NOT_INFORMATIVE.** Neither world made from each bird's own 12-state HMM fired
  (W1 gap -4.61, W2 with doubled state persistence -4.50; positive signal to 65 and 66
  distances). So the registered check could not show whether the H arm would recognise
  finite-state song that does fire. By the registered rule, the grade is EXCEEDS..._UNCHECKED,
  not EXCEEDS_LONGER_FINITE_STATE.

## Forecasts (Brier 0.1179 over six graded; P7 not graded)

P1 observed reproduces stage 10 (0.85): true. P2 E7 matches (0.30): false. P3 J3 matches (0.25):
false. P4 H24 matches (0.35): false. P5 any cell matches (0.50): false. P6 world W1 fires (0.40):
false. P7 SELF_PASS (0.70): not graded (no world fired). The registered code scores P5 false
under any EXCEEDS headline; read as ungraded, the other five give 0.0915.

## What this says, and what it does not

- The canary is the first species in this study whose composite-verdict signal is not reproduced
  by any fitted finite-state family we tried: short-memory copies in stage 10 (0 of 22 fired) and
  longer- and hidden-memory copies here (0 of 156). Every copy family is beaten by a wide margin
  (real gap 100.36, best copy -0.26).
- It is **not** evidence of hierarchy. The self-check was not informative, and the copies have a
  shared blind spot: each one generates every song from the same per-bird model. None of them
  lets a whole song carry its own state, such as which phrase types it uses on that day. Canary
  syntax rules are known to change over days and weeks (bioRxiv 10.1101/2024.10.06.616872). In
  our own stage THEORY-12, a song-level theme state alone made the verdict fire in 192 of 192
  simulated birds. A song-level state is still finite-state.
- Descriptive: the 7-phrase chain (E7) comes closest in reach (85-90 positive distances), and the
  hidden Markov models fall well short (44-76), even with 24 states. More hidden states over phrase
  types did not buy long-range information here.

## Next (registered separately, before any output): stage 10C

AMENDMENT-10C-CANARY.md asks where the long-range signal lives. **PS** keeps every real song's
phrases but shuffles their order inside the song (an exact permutation test of whether
within-song order matters). **M8 and M24** are finite-state models with one hidden state per song:
each bird's songs are clustered by composition, and one 7-phrase chain is fitted per cluster.

## Files

results/stage10b/stage10b_real.json, results/stage10b/stage10b_self.json, results/stage10b/
fetch_manifest_real.json, results/stage10b/grade10b.json (this grade, by hand).
