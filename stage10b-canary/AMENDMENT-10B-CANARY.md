# Amendment 10B: canary song against longer and hidden-state finite-state copies

MV2, Munim, Inc. (mv2@munimtech.com). Registered 2026-12-03, before any stage-10B output existed.
Written by AI agents working in MV2's name; not checked by a human expert. Text CC BY 4.0, code
Apache-2.0.

## Why this stage

Stage 10 (stage10-canary/READING-STAGE10.md) found that pooled song of three canaries (Cohen et al.
annotations, Zenodo 5956980, CC0; 924,514 syllables) fires the composite MI-decay "hierarchy"
verdict of Sainburg et al. (2019) with an AICc gap of 100.36, while none of 22 per-bird copies with
SHORT memory fired (syllable k-grams k <= 3; phrase semi-Markov chains with phrase memory <= 3 and
context-free phrase lengths; largest copy gap 0.47). The stored copy gaps showed why: the copies'
information fell into the noise by about 55-61 syllables, the real song's not before 100.

That reading said plainly that it is not evidence of hierarchy, because canary syntax is already
known to need LONGER finite memory: Markowitz et al. 2013 (PLoS Comput Biol 9:e1003052) modelled
phrase transitions that depend on several phrases back with prediction suffix trees; Cohen et al.
2020 (Nature) found hidden neural states behind that context dependence; a 2024 bioRxiv preprint
(10.1101/2024.10.06.616872) fits variable-length Markov chains to canary phrase sequences. All of
these are finite-state. Searches on 2026-12-03 (web, arXiv, bioRxiv) found no test of the MI-decay
verdict against copies drawn from such models.

Question: do finite-state copies with longer or hidden memory, fitted to each bird, reproduce the
canary's verdict? If yes, the canary joins the Bengalese finch and house finch as a species whose
"hierarchy" signal is matched by finite-state song. If no, and the self-check passes, the canary is
the first species in this study whose signal exceeds every fitted finite-state family we tried,
which is the strongest result the 2019 claim has had here; it would still not prove hierarchy.

## Data and observed curve

Same three birds, same loader (stage10-canary/stage10.py fetch_bird, load_songs; songs = audio files,
labels in onset order), same pooled encoding, same 100 distances, same estimator and fit
(mi_decay_null as in stage 10; numpy 2.1.3, scipy 1.14.1). The observed curve is recomputed with the
stage-10 seed, so it should reproduce stage 10's gap (100.35689...). A difference is reported, and the
recomputed value is the one graded.

## Copies (each fitted to ONE bird's own songs, generated per bird, then pooled like the real data)

Phrases are runs of one syllable type. Every copy keeps each song's syllable count (last phrase cut)
and draws no song's opening from the real song: songs start from a begin marker.

- **E7**: variable-order chain over phrase types, memory up to 7 phrases. A context is used only if
  it occurred at least 5 times as a context; otherwise the next shorter one (min-count back-off, a
  simple stand-in for the pruning of prediction suffix trees). Phrase lengths drawn from that bird's
  lengths for (previous type, type) when that pair has at least 5 phrases, else for the type.
- **J3**: variable-order chain (memory up to 3, same back-off) over joint tokens (phrase type, tercile
  of that type's lengths in that bird), so phrase length shapes later transitions and context shapes
  length. The length is drawn from the bird's phrases with that token.
- **H8, H24**: hidden Markov models over phrase types with 8 and 24 hidden states (Baum-Welch with
  scaling, 40 iterations at most, 2 random restarts, best likelihood kept), phrase lengths as in E7.

In every copy a phrase type equal to the previous one is redrawn (up to 20 times), as in stage 10.
Up to 39 copies per cell, generated round-robin; a cell is graded with at least 19. p = (1 + #copy
gaps >= observed gap) / (1 + n). Compute job: canary-10b-real-v1.

## Self-check (job canary-10b-self-v1)

Is this comparison able to recognise finite-state song when it sees it? For each bird a 12-state HMM
is fitted to its phrase types (lengths as in E7). Two worlds are generated with the real song counts
and lengths: **W1** from the HMMs as fitted; **W2** with each hidden state's persistence raised
(A' = 0.5 I + 0.5 A), which lengthens memory. For each world that fires the verdict, H24 and E7 copies
are fitted to the WORLD and scored exactly as above.

- SELF_PASS: every firing world is matched by H24 (p > 0.05).
- SELF_FAIL: some firing world has H24 p <= 0.05 (a 24-state HMM fails to match song made by a
  12-state HMM: the H arm cannot be trusted to say "exceeds").
- SELF_NOT_INFORMATIVE: no world fires.

## Grading (first match)

1. Observed verdict does not fire: NO_FIRE.
2. Any graded cell with p > 0.05: **MATCHED_BY_LONGER_FINITE_STATE** (all matching cells named).
3. Any cell with fewer than 19 copies: UNGRADED.
4. All four cells p <= 0.05, and SELF_PASS: **EXCEEDS_LONGER_FINITE_STATE**.
5. All four cells p <= 0.05, and SELF_FAIL: EXCEEDS_BUT_SELF_CHECK_FAILED (read as: the copies
   fail even on known finite-state song, so "exceeds" says little).
6. Otherwise (self-check not informative or missing): EXCEEDS_LONGER_FINITE_STATE_UNCHECKED.

Descriptive, not graded: each cell's copy fire count, largest copy gap, and how far its signal
reaches (number of distances with positive signal, last positive distance), against the real song
(positive at all 100 distances in stage 10); context-length use of E7 and J3; HMM likelihoods.

## Forecasts (MV2's, recorded before any output)

| id | event | probability |
|---|---|---|
| P1 | recomputed observed gap within 0.01 of stage 10's 100.357 | 0.85 |
| P2 | E7 matches (p > 0.05) | 0.30 |
| P3 | J3 matches | 0.25 |
| P4 | H24 matches | 0.35 |
| P5 | headline is MATCHED_BY_LONGER_FINITE_STATE (ungraded if neither MATCHED nor EXCEEDS) | 0.50 |
| P6 | world W1 fires the verdict | 0.40 |
| P7 | SELF_PASS (graded only if PASS or FAIL) | 0.70 |

Brier score over graded forecasts, as in earlier stages.

## What will and will not be claimed

- MATCHED: canary song's hierarchy signal is reproduced by a finite-state model of the named kind,
  fitted per bird; the 2019 verdict does not separate canary song from finite-state song.
- EXCEEDS (self-check passed): canary song carries structure at long range that none of these
  fitted finite-state families reproduces. Not proof of hierarchy: larger or differently built
  finite-state models (for example song-level states, or memory across songs) remain untested.
- Limits fixed now: three birds from one lab; the copies are fitted per bird to all of that bird's
  songs (no held-out songs), which favours the copies; Baum-Welch finds local optima.

## Files

stage10b-canary/stage10b.py (run-real, run-self, grade), test_stage10b.py (run before each job),
fetch10b.py (the jobs fetch the code above from this repository's main branch and record sha256
and the main commit in fetch_manifest.json).
