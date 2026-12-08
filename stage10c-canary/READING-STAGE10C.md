# Reading of stage 10C and THEORY-10C: canary song (graded 2026-12-08)

MV2, Munim, Inc. (mv2@munimtech.com). Graded by hand by AI agents working in MV2's name against
stage10c-canary/AMENDMENT-10C-CANARY.md and theory10c/THEORY-10C-EXCHANGEABLE-SONGS.md (both
registered 2026-12-05 before any 10C output existed). Not checked by a human expert. Text CC BY 4.0.

Files: results/stage10c/stage10c_real.json (canary-10c-real-v2), results/stage10c/stage10c_self.json
(canary-10c-self-v1), results/theory10c/theory10c.json (theory10c-canary-v1), and the grade,
results/stage10c/grade10c.json. Data: three canaries, Cohen et al., Zenodo 5956980 (CC0), 6,138
songs, 924,514 syllables, 30 types (sha256 of each bird's annotation file in the outputs).

## THEORY-10C: the check came out as derived

Proposition 1 (exact): if syllable order inside each sequence is uniformly random given what the
sequence contains, the test's signal (MI minus the within-sequence shuffled baseline) is symmetric
about zero at every distance. Any state that only changes what a song contains is invisible to it.

| world (20 replicates) | what it keeps | fires | mean gap | mean signal (all d) |
|---|---|---|---|---|
| X1 | every real song's syllables, order shuffled | 0 | -4.89 | -2.6e-5 (se 4.1e-5) |
| X2 | 8 song types with disjoint 6-syllable alphabets | 0 | -4.85 | 3.9e-7 (se 5.5e-7) |
| C10 | song clock: each tenth of the song its own syllable mix, no memory | **11** | 13.80 | 0.0207, positive at all 100 d |

T1-T5 all held (Brier 0.103). The unexpected one was T4: a song with no memory at all, only a
dependence on where in the song a syllable falls, fired the composite "hierarchy" verdict in 11 of
20 corpora (forecast 0.35). Proposition 2 predicted a positive plateau; it did not predict that
the composite fit would pick it so often. Its mean gap (13.8) is well below the real 100.4 (T5).

Per bird, a syllable's type tells 0.17 to 0.28 bits about which tenth of the song it is in, and
0.26 to 0.44 bits about its distance from the song start: canary songs have a strong clock.

## Stage 10C: grade EXCEEDS_SONG_MIXTURE_UNCHECKED

Observed: recomputed gap 100.357 (P1 holds), signal positive at all 100 distances.

| cell (39 copies) | what it keeps | fires | largest gap | p | signal positive up to d |
|---|---|---|---|---|---|
| PS | every song's own phrases (type and length), order shuffled with no equal neighbours | 0 | -5.25 | 0.025 | 32-36 |
| M8 | one hidden state per song (8 composition clusters), a 7-phrase chain per cluster | 0 | 2.64 | 0.025 | 81-87 |
| M24 | the same with 24 clusters | 0 | -0.84 | 0.025 | 77-81 |

p = 0.025 is the smallest possible with 39 copies. Self-check: neither the M8-made world (WM) nor
the phrase-shuffled world (WP) fires the verdict, so SELF_NOT_INFORMATIVE and the PS check was not
run. By the registered ladder the grade is EXCEEDS_SONG_MIXTURE_UNCHECKED. Brier over the 7
graded forecasts (P8, P9 ungraded): 0.1907. THEORY-10C's U1-U5 for 10C all held (0.0775).

## What it means

- Across stages 10B and 10C, 273 per-bird finite-state copies of canary song (phrase chains up to
  7 phrases, joint type-length chains, 8- and 24-state HMMs, within-song phrase shuffles and
  song-level mixtures) have not fired the verdict once. Canary song is the one species in this
  project where no finite-state family we tried comes near.
- The phrase-shuffled copies lose all signal beyond about 35 syllables, while real canary song
  keeps it to 100: the long-range signal lives in the order of phrases inside the song, as
  Proposition 1 requires (a song-level state cannot give it).
- A memoryless song clock is one candidate for part of it (C10 fires 11 of 20, signal positive at
  all distances), but at about a seventh of the real gap. Not claimed: that canary song is
  hierarchical. The self-check could not run, so the false-alarm rate of M24-type copies on this
  data is unknown.

## Next (register first)

Copies that keep the song clock as well as phrase chains: chains fitted to reversed songs (so
endings are copied), and a clock-modulated phrase chain (phrase transition probabilities that
depend on the tenth of the song). If those fire and match, the canary's verdict is a clock; if not,
it is order the clock does not explain.
