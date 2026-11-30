# Amendment 10: stage 10, canary song (pre-registered 2026-11-30, before any canary data is read)

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; no human expert
has reviewed this plan. Apache-2.0 (code), CC BY 4.0 (text).

## Question

Canary song is the textbook case of long-range syntax in birdsong: phrase choice depends on phrases
sung many seconds earlier (Markowitz et al. 2013, PLoS Comput Biol 9:e1003052; Cohen et al. 2020,
Nature 582:539). The composite MI-decay verdict (exponential plus power law beating either alone by
AICc, Sainburg et al. 2019, Nature Communications 10:3636) is read as a sign of hierarchical
organisation. Our earlier stages showed that this verdict fires on finite-memory and long-memory
data with no hierarchy (stages 4 and 8B) and that per-individual nulls matter (stage 6C).

Stage 10 asks: **does canary song pass the verdict, and is its passing explained by phrase
repetition plus short phrase-level memory?** If a 1st-3rd order chain over phrase types, with each
bird's own phrase lengths, passes as strongly as the real song, the "hierarchy" signature of the
best-known long-range birdsong is phrase structure plus short syntax. If the real song beats those
surrogates, that is the first calibrated evidence under this test of sequential structure in a
bird's song beyond the finite-memory families we tested (it would still not prove hierarchy, see
stage 8B).

## Data (fixed now)

Zenodo record 5956980 (Cohen, "Song recordings and annotation files of 3 canaries...", CC0 1.0;
same files as Dryad doi 10.5061/dryad.xgxd254f4): birds llb3, llb11, llb16. For each bird, the
annotation CSV (columns label, onset_s, offset_s, ..., audio_file) is read out of
`<bird>_data.zip` (else `<bird>_data_matrices.zip`) by HTTP range requests; if the server refuses
ranges, `<bird>_data.zip` is downloaded whole. The chosen member is the largest CSV whose header has
label, onset_s and audio_file (or audio_path). Its name and sha256 are recorded. Raw data is never
committed.

Units: a song = all labelled rows of one audio file, ordered by onset; every non-empty label is a
syllable (no labels dropped or merged). A phrase = a run of the same label; the phrase sequence is
the song with runs collapsed.

## Pipeline (fixed now)

mi-decay-null 0.1.0 as committed in this folder (MI estimator, shuffled baseline with one new
permutation per distance, positive points only, log residuals weighted by 1/log(1+d), AICc with
3, 3 and 5 parameters, numpy/scipy backends when installed). "Fires" = composite best with relative
probability above 0.999. Syllable level: distances 1-100. Phrase level: distances 1-30. Seed
20261130.

## Arms (all per bird: every null is fitted to one bird's own songs only)

- Observed: syllable level (3 birds pooled), phrase level (pooled), and each bird alone (syllable).
- B: syllable-level memory-k chains, k = 1, 2, 3 (k-gram with back-off; each surrogate song keeps
  its length and first k syllables).
- D: phrase-length-preserving semi-Markov chains, k = 1, 2, 3: memory-k chain over phrase types;
  each phrase's length drawn from the bird's observed lengths for that type; a type equal to the
  previous one is redrawn (up to 20 times); each song keeps its first k phrase types and its
  syllable count (last phrase cut).
- C: phrase-level memory-k chains on phrase sequences, k = 1, 2, 3, 5.

39 surrogates per arm and order, drawn round-robin across all arm/order cells so a time budget cuts
all cells evenly. p = (1 + #{surrogate gap >= observed gap}) / (1 + n), gap = AICc(exponential) -
AICc(composite); a surrogate that cannot be fitted counts as no signal. An order with fewer than 19
surrogates is UNGRADED, and so is any arm whose orders are not all graded. Arm headline: NO_FIT /
NO_FIRE if the observed verdict does not fire; else MATCHED_BY_FINITE_MEMORY at the smallest k with
p > 0.05; else EXCEEDS_TESTED_FINITE_MEMORY.

## Predictions (probabilities fixed now; Brier score over graded ones)

| id | prediction | probability |
|---|---|---|
| P1 | the pooled syllable-level verdict fires | 0.80 |
| P2 | arm B: EXCEEDS_TESTED_FINITE_MEMORY (graded only if P1 is true) | 0.70 |
| P3 | arm D: MATCHED_BY_FINITE_MEMORY at some k <= 3 (graded only if P1 is true) | 0.50 |
| P4 | the pooled phrase-level verdict fires | 0.35 |
| P5 | each of the three birds' syllable-level verdict fires | 0.55 |

A missing input makes a prediction ungraded (None), never false.

## Reading rules (fixed now)

- P1 true, B EXCEEDS, D MATCHED: "canary song passes the hierarchy test, and phrase repetition plus
  short phrase syntax passes it as well"; the verdict here measures phrase structure.
- P1 true, B and D EXCEED: "canary song beats every tested finite-memory family, including real
  phrase lengths"; we then report the stage 8B caveat (long memory without hierarchy also fires).
- P1 false: the verdict does not see canary syntax at this size; we report corpus size against the
  stage 6B size curve.
- Any result is published, including negative ones. Descriptive numbers (songs, syllables, types,
  phrase lengths) are reported for every bird.

## Prior work searched (2026-11-30)

Web/Scholar searches: "canary song mutual information decay power law long-range syntax"; "canary
Serinus canaria song sequence mutual information distance exponential power-law Markov surrogate
hierarchy"; "Lemazina canary song social context mutual information power law"; "Sainburg 2019
species datasets". Closest: Markowitz et al. 2013 (block entropy against 0th/1st-order shuffles;
4th-7th order phrase dependencies by probabilistic suffix trees); Cohen et al. 2020 (3rd-order
phrase dependence, hidden neural states); Lemazina 2023 (LMU dissertation: a power-law pattern in
canary long-range dependencies across social contexts); Sainburg et al. 2019 (no canary; starling,
Bengalese finch, Cassin's vireo, California thrasher). None applies the composite MI-decay verdict
to canary song against per-bird finite-memory or phrase-length-preserving surrogates.

## Compute

MV2's Inspiron runner (batch 11, after batches 9 and 10), CPU weight 1 so interactive work comes
first; time budget 600 minutes for the run step.
