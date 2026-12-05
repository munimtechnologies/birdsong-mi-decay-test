# Amendment 10C: where does the canary's long-range signal live?

MV2, Munim, Inc. (mv2@munimtech.com). Registered 2026-12-05, before any stage-10C output existed.
Written by AI agents working in MV2's name; not checked by a human expert. Text CC BY 4.0, code
Apache-2.0.

## Why this stage

Stage 10B (stage10b-canary/READING-STAGE10B.md, graded 2026-12-05) found that pooled song of
three canaries (Cohen et al., Zenodo 5956980, CC0; 6,138 songs, 924,514 syllables) fires the
composite MI-decay "hierarchy" verdict of Sainburg et al. (2019) with an AICc gap of 100.36. None
of 156 per-bird finite-state copies fired (phrase chains with memory up to 7 phrases, joint
type-length chains, 8- and 24-state hidden Markov models; best copy gap -0.26). The registered
self-check was not informative, so the grade is EXCEEDS_LONGER_FINITE_STATE_UNCHECKED.

Every 10B copy draws all songs of a bird from one model. None lets a song carry its own state,
for example which phrase types it uses. Canary syntax rules change over days and weeks (bioRxiv
10.1101/2024.10.06.616872), and in our stage THEORY-12 a song-level theme state alone made the
verdict fire in 192 of 192 simulated birds. Two questions follow, each with an exact or fitted null:

1. Does the ORDER of phrases inside a song matter to the verdict at all, or does what a song
   contains suffice?
2. Does a finite-state model with one hidden state per song reproduce the signal?

## Data and observed curve

The same three birds, loader, pooled encoding, 100 distances, estimator and fit as stages 10 and
10B (stage10b.load_all and stage10b.score, numpy 2.1.3 and scipy 1.14.1). The observed curve is
recomputed with the stage-10 seed, and the recomputed gap is the one graded.

## Copies (per bird, then pooled like the real data; 39 per cell, round-robin)

- **PS (within-song phrase shuffle).** Phrases are runs of one syllable type (stage10.phrases).
  Every real song keeps its own phrases, each with its own type and length. Their order inside the
  song is drawn uniformly among the orders in which no two neighbouring phrases share a type. This
  uses rejection sampling with up to 1,000 Fisher-Yates draws per song. If none is valid, the last
  draw is used with equal neighbours merged; the count is reported. Songs, song lengths, song
  composition, birds and song order are all kept. Under the hypothesis that phrase order inside a
  song is exchangeable, the real corpus is one more draw, so this is an exact permutation test of
  that hypothesis.
- **M8 and M24 (song-level mixture of phrase chains).** Each bird's songs are described by their
  composition, the share of the song's syllables in each type. They are clustered by k-means
  (k-means++ start, up to 100 Lloyd steps, best of 4 restarts; K = 8 or 24, clipped to the number
  of songs). One E7 chain (stage 10B: memory up to 7 phrases, min-count 5 back-off,
  context-dependent phrase lengths, each song starting from a begin marker) is fitted per cluster.
  Each real song is replaced by a song of the same length from its own cluster's chain. This is a
  finite-state model with one hidden state per song, and it keeps the real sequence of those states.

p = (1 + number of copy gaps >= observed gap) / (1 + n). A cell is graded with at least 19 copies.
Compute job: canary-10c-real-v1.

## Self-check (job canary-10c-self-v1)

- **WM.** A world is made by M8 from the real birds (finite-state by construction). If it fires
  the strong verdict, M24 copies are fitted to the WORLD and scored as above. SELF_PASS: M24 matches
  (p > 0.05). SELF_FAIL: p <= 0.05. SELF_NOT_INFORMATIVE: the world does not fire.
- **WP.** A world is one PS copy of the real song, so its phrase order is exchangeable by
  construction. If it fires, PS copies of it are scored as above. PS_CHECK_PASS: p > 0.05.
  PS_CHECK_FAIL: p <= 0.05. This is a check of the shuffle code. If it fails, the real PS cell is
  reported but not used in the headline.

## Grading (first match)

1. Observed fit missing: NO_FIT. Observed verdict does not fire: NO_FIRE.
2. Any of the three cells with fewer than 19 copies: UNGRADED.
3. M8 or M24 graded with p > 0.05: **MATCHED_BY_SONG_MIXTURE** (cells named). The canary's signal is
   reproduced by finite-state song with one hidden state per song.
4. PS p > 0.05 (and PS check not failed): **ORDER_NOT_NEEDED**. What each song contains carries
   the signal the verdict sees. The order of phrases inside the song adds nothing it can detect,
   although a mixture of chains is too crude to copy it.
5. All cells p <= 0.05: with SELF_PASS, **EXCEEDS_SONG_MIXTURE**; with SELF_FAIL,
   EXCEEDS_BUT_SELF_CHECK_FAILED; otherwise EXCEEDS_SONG_MIXTURE_UNCHECKED.

Descriptive, not graded: each cell's fire count, largest copy gap and reach (positive distances);
k-means cluster sizes; the number of PS songs that needed the merge fallback; the PS gap
distribution relative to the real gap.

## Forecasts (MV2's, recorded before any output)

| id | event | probability |
|---|---|---|
| P1 | recomputed observed gap within 0.01 of 100.357 | 0.95 |
| P2 | PS copies fire the strong verdict in at least half | 0.65 |
| P3 | PS matches (p > 0.05) | 0.35 |
| P4 | M8 matches | 0.35 |
| P5 | M24 matches | 0.40 |
| P6 | headline MATCHED_BY_SONG_MIXTURE (graded under MATCHED, ORDER_NOT_NEEDED or EXCEEDS*) | 0.45 |
| P7 | world WM fires | 0.55 |
| P8 | SELF_PASS (graded only if PASS or FAIL) | 0.60 |
| P9 | PS_CHECK_PASS (graded only if PASS or FAIL) | 0.90 |

Brier score over graded forecasts, as in earlier stages (stage10c.grade_results).

## What will and will not be claimed

- MATCHED_BY_SONG_MIXTURE: the canary joins the Bengalese finch and house finch. Its hierarchy
  signal is reproduced by finite-state song, here with a per-song state, and the 2019 verdict
  does not separate it from such song.
- ORDER_NOT_NEEDED: the verdict's signal lives in song-to-song differences in composition, not in
  how phrases are ordered. It says nothing about hierarchy in phrase order, which the verdict
  then cannot see.
- EXCEEDS (any form): within-song phrase order matters, and neither a 7-phrase chain nor a
  song-level mixture of such chains reproduces it. This is still not proof of hierarchy.
- Limits fixed now: three birds from one lab. The copies are fitted to all of a bird's songs (no
  held-out songs), which favours them. Clusters by composition are one choice of song-level
  state among many. The PS test is exact for the hypothesis stated, not for other kinds of
  exchangeability.

## Prior work searched (2026-12-05)

- Web search "canary song long-range syntax mutual information decay shuffled phrases within song
  finite-state mixture": Markowitz et al. 2013 (PLoS Comput Biol 9:e1003052; 4th-7th order phrase
  Markov models, or 2nd-3rd order over phrase blocks), Cohen et al. 2020 (Nature; hidden neural
  states, normalized MI between past and future phrases against shuffles), bioRxiv
  10.1101/2024.10.06.616872 (long-range rules over up to 50 syllables; rules change over days).
  None tests the MI-decay verdict against within-song phrase shuffles or song-level mixtures.
- Web search "Sainburg 2019 mutual information decay birdsong hierarchy critique replication
  canary": Morita et al. 2021 (PLoS Comput Biol) and this repository's own stages. No
  canary-specific test of the verdict by others.

## Files

stage10c-canary/stage10c.py (run-real, run-self, grade), stage10c-canary/test_stage10c.py (run
before each job). The jobs fetch these, together with the stage-10 and stage-10B code they reuse,
from this repository's main branch and record sha256 and the main commit in fetch_manifest.json.
Seed 20261205.
