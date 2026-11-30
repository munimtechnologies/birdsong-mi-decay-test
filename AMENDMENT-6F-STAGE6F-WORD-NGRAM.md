# Amendment 6F: does a finite-state chain of words pass the birdsong "hierarchy" test?

Registered 2026-11-30 by MV2, Munim, Inc. (mv2@munimtech.com), before any stage-6F output exists.
No word n-gram model of LibriSpeech has been fitted or sampled by any of our code before this
amendment. Made with AI agents working in MV2's name; no human expert has checked it. Licence:
text CC BY 4.0, code Apache-2.0.

## Why

The composite MI-decay verdict (an exponential plus a power law beats an exponential alone, with at
least 99.9% of the AICc weight) is read as a sign of hierarchical organisation in birdsong and
speech (Sainburg, Theilman, Thielk and Gentner, *Nature Communications* 2019). On read English
(LibriSpeech train-clean-100) our earlier stages found:

- stage 6B: it fires in 4 of 5 draws of 1,000,000 phones, 0 of 5 at bird-corpus size;
- stage 6C: at 1,000,000 phones the real signal beats per-speaker *phone* k-gram copies (memory of
  1-4 phones chosen by held-out likelihood) in 5 of 5 draws;
- stage 6D: it needs chapter-length sequences but not the order of utterances;
- stage 6E: it needs the order of words inside utterances (0 of 5 draws fire with that order
  shuffled; READING-STAGE6E.md).

A chain over *words* with two words of memory is still a finite-state process: by the theory the
verdict is meant to reflect, it has no hierarchy and its mutual information decays exponentially
in the limit (Lin and Tegmark 2017). If copies of English made by a word trigram also make the
verdict fire, then on speech the verdict cannot separate English from a finite-state word chain at
this size, and what stage 6E measured is local word order. If they do not, English carries
something the verdict sees beyond two words of memory.

## Closest prior work

Sainburg et al. (2019) compared finch song with two published Markov models of Bengalese finch
syntax; no Markov model was fitted to speech. Lin and Tegmark (Entropy 2017) and Shen (2019, arXiv
1905.04271) show that n-gram and Markov processes have exponentially decaying mutual information at
long distances, and Takahashi and Tanaka-Ishii (2017, arXiv 1707.04848) question how well power laws
are measured in text; none applies the composite verdict to copies of speech made by a fitted word
n-gram model. Our stage 6C fitted phone-level models only.

## Data and code

- LibriSpeech Alignments (Zenodo 2619474, CC BY 4.0), train-clean-100, loaded by the pinned
  stage-6B code (commit `f02fac1e93d11d7163cff4e315abc11b8032bfec`: stage6b.py, speech_stage6.py,
  bf_stage4.py, mi_decay.py) and split into words by the registered stage-6E loader (stage6e.py on
  main: read_subset_words, word_gate). gate6f.py fetches the pinned files and checks that this
  plan, stage6f.py, test_stage6f.py, gate6f.py and stage6e.py are identical on GitHub before
  anything is computed. The stage-6E word gate applies (LOADER_STOP if it fails).
- A word is the phone string aligned to it (so homophones with the same aligned phones are one
  word); word ids are assigned over the whole subset.

## Arms (stage6f.py)

For each of stage 6B's five 1,000,000-phone draws (chapters regenerated exactly with 6B's seeds):

| arm | what the copies keep | model |
|---|---|---|
| R | the real chapters (must reproduce 6B's gaps to 1e-6) | none |
| W1 | chapters, utterances, words per utterance | word unigram |
| W2 | the same | word bigram |
| W3 | the same | word trigram |
| W3C | the same, plus the chapter's own word frequencies | word trigram whose unigram level is mixed 50:50 with the chapter's own words |

- **Cross-fitting:** for each draw one order-3 model is fitted on every utterance of the
  train-clean-100 chapters *not* in that draw; W1, W2 and W3 use its orders 1, 2 and 3. No copy can
  repeat the draw's own text.
- **Model:** interpolated absolute discounting with D = 0.75, utterances padded with two
  beginning-of-utterance symbols. Sampling: at an order-n context seen in training, keep that
  order with probability (c(h) - D N1+(h)) / c(h) and pick a word in proportion to c(h,w) - D;
  otherwise back off to order n-1; an unseen context backs off directly. At order 1 the word is
  drawn in proportion to its training count (W3C: with probability 0.5 instead uniformly from the
  real chapter's own word tokens).
- **Copies:** every chapter keeps its speaker label, its number of utterances and each utterance's
  number of words; each utterance is generated from the beginning-of-utterance context. Two copies
  (rep 0, 1) per arm and draw: 10 per surrogate arm.
- **Seeds:** R `default_rng([20261128, 1, 2, draw])` as in stage 6B; copies
  `default_rng([20261201, stream, draw, rep])` with stream 11 (W1), 12 (W2), 13 (W3), 14 (W3C). A
  stdlib `random.Random` seeded from that generator draws the words; the same numpy generator
  then drives the verdict.
- **Diagnostic (reported, graded only by Q7):** per draw, the cross-entropy in bits per word of the
  draw's real utterances under orders 1, 2 and 3 (order 1 with add-one counts over the whole
  vocabulary).
- Order of work: per draw R, then rep 0 of W1, W2, W3, W3C, then rep 1. Budget 600 minutes; a
  memory guard waits for 2,000 MB.

## Headline (first rule that applies)

F_X = number of copies of arm X (of 10) where the verdict fires; F_R = real draws that fire (of 5).
"Beats both copies" in a draw means the real gap exceeds the gaps of both copies of that draw.

- **LOADER_STOP**: a loader or word-gate check fails.
- **INCOMPLETE**: R lacks any of its 5 draws or W3 lacks any of its 10 copies.
- **UNREPRODUCED**: fewer than 4 of the 5 R draws reproduce stage 6B.
- **REAL_DID_NOT_FIRE**: F_R < 3.
- **WORD_TRIGRAM_SUFFICES**: F_W3 >= 6.
- **EXCEEDS_WORD_TRIGRAM**: F_W3 <= 2 and the real gap beats both W3 copies in at least 4 of 5 draws.
- **MIXED**: otherwise.

Secondary readings with the same thresholds: W2 -> BIGRAM_SUFFICES / EXCEEDS_BIGRAM / MIXED; W3C ->
TOPIC_TRIGRAM_SUFFICES / EXCEEDS_TOPIC_TRIGRAM / MIXED; W1 -> UNIGRAM_SILENT if F_W1 <= 2, else
UNIGRAM_FIRES (a sanity check: a bag of words fired 0 of 5 in stage 6E). INCOMPLETE if a cell is
missing a copy.

What each headline would mean: WORD_TRIGRAM_SUFFICES says a finite-state chain of words reproduces
the verdict on English at this size, so a firing verdict on speech is not evidence against
finite-state structure. EXCEEDS_WORD_TRIGRAM says English carries structure the verdict detects
beyond two words of memory (with topic tested separately by W3C).

## Forecasts (registered; Brier over graded ones; a missing input is ungraded)

| id | forecast | p |
|---|---|---|
| Q1 | headline WORD_TRIGRAM_SUFFICES | 0.30 |
| Q2 | headline EXCEEDS_WORD_TRIGRAM | 0.45 |
| Q3 | W3C fires in at least 6 of 10 | 0.35 |
| Q4 | W1 fires in at most 2 of 10 | 0.90 |
| Q5 | all 5 R draws reproduce stage 6B | 0.95 |
| Q6 | mean gap of W3 above mean gap of W2 | 0.65 |
| Q7 | cross-entropy W3 < W2 < W1 in every draw | 0.80 |
| Q8 | mean gap of W3C above mean gap of W3 | 0.70 |

## Limits stated in advance

One corpus of read English, one size, five draws re-using one corpus, two copies per draw. The
n-gram family, discount (0.75) and topic weight (0.5) are single choices; a model fitted on the
other 2.5 million phones is weaker on rare words than one fitted on the draw itself, which is the
price of never copying the draw's text. Copies keep each utterance's word count but not its exact
phone count. A word is its aligned phone string, so pronunciation variants count as different
words. The verdict, its fit and its threshold are the pinned stage-4 code, unchanged.

## Run

    python gate6f.py /out
    python -m unittest -v test_stage6f
    python stage6f.py run --data-dir /out/data --out-dir /out --budget-minutes 600
    python stage6f.py grade --out-dir /out
