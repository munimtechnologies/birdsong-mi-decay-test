# Amendment 6E: does read English need word order to pass the birdsong "hierarchy" test?

Registered 2026-11-29 by MV2, Munim, Inc. (mv2@munimtech.com), before any stage-6E output exists.
No word tier of the LibriSpeech alignments has been read by any of our code before this amendment.
Made with AI agents working in MV2's name; no human expert has checked it. Licence: text CC BY 4.0,
code Apache-2.0.

## Why

The composite MI-decay verdict (a power law plus an exponential beats an exponential alone) is
read as a sign of hierarchical organisation in birdsong and speech (Sainburg, Theilman, Thielk and
Gentner, *Nature Communications* 2019). Our earlier stages found:

- stage 6B: on read English (LibriSpeech train-clean-100) the verdict fires in 4 of 5 draws of
  1,000,000 phones but 0 of 5 at bird-data size ([READING-STAGE6B.md](READING-STAGE6B.md));
- stage 6C: at 1,000,000 phones the real signal beats speaker-matched finite-memory surrogates in
  5 of 5 draws ([READING-STAGE6C.md](READING-STAGE6C.md));
- stage 8B: the verdict also fires on long-memory processes with no hierarchy at all
  ([READING-STAGE8B.md](READING-STAGE8B.md)).

So something in English beyond two or three phones of memory drives the verdict, and the verdict
alone cannot say whether it is hierarchy. Syntax lives in the **order of words inside a
sentence**. If the verdict still fires when that order is destroyed, what it detects in speech is
not syntactic hierarchy but what words are used together (topic, lexicon, discourse).

## Closest prior work

Sainburg, Mai and Gentner, *Long-range sequential dependencies precede complex syntactic
production in language acquisition*, Proc. R. Soc. B 289: 20212657 (2022,
[PMC8905171](https://europepmc.org/article/PMC/PMC8905171)), shuffled child-speech transcripts
(PhonBank) at several levels: words within a transcript (power-law component "effectively
eliminated"), phones within an utterance (power-law component "largely retained"), utterances
within a transcript (intermediate) and phones within words (supplement). Their main text reports
no shuffle of **words within an utterance with utterances kept in order**, uses curve comparisons
rather than a calibrated fire rate, and studies child speech. Altmann, Cristadoro and Degli Esposti
(PNAS 2012) traced long-range correlations in written texts to high-level (semantic) structure.
What is new here: the within-utterance word-order shuffle, run as a registered, paired test with
the same binary verdict at the size where it is calibrated on adult read speech (stage 6B), next to
a re-run of the two published shuffles (phones within utterance; words within a larger unit).

## Data and code

- LibriSpeech Alignments (Zenodo 2619474, CC BY 4.0), train-clean-100, loaded by the pinned
  stage-6B code (commit `f02fac1e93d11d7163cff4e315abc11b8032bfec`: stage6b.py,
  speech_stage6.py, bf_stage4.py, mi_decay.py; fetched by `gate6e.py`).
- **Words:** each kept phone (exactly the phones the pinned loader keeps) belongs to the labelled
  interval of the same file's word tier that contains the phone's midpoint; consecutive phones of
  one interval form a word; a phone in no word interval is a one-phone word.
- **Word gate (LOADER_STOP if any fails):** the word-split chapters flatten exactly to stage 6B's
  chapters; at most 1% of files lack a word tier; at most 2% of kept phones lie outside every
  word; mean word length is between 2 and 6 phones. Stage 6B's own loader gate also applies.

## Arms (stage6e.py; 5 draws each; seed 20261130 for the shuffles)

For each of stage 6B's five 1,000,000-phone draws (chapters regenerated exactly with 6B's seeds):

| arm | what is kept | what is destroyed |
|---|---|---|
| R | the real chapters (must reproduce 6B's gaps to 1e-6) | nothing |
| WU | every word, each utterance's bag of words, utterance order | word order inside each utterance |
| WC | each chapter's bag of words | word order and utterance structure |
| PU | each utterance's bag of phones, utterance order | phone and word order inside each utterance |

Shuffle seeds are `[20261130, 8, draw]` (WU), `[20261130, 9, draw]` (WC) and
`[20261130, 10, draw]` (PU); the same generator then drives the verdict, as in stages 6B-6D.
Order: per draw R, WU, WC, PU. Budget 600 minutes; a memory guard waits for 2,000 MB.

## Headline (first rule that applies)

- **LOADER_STOP**: a loader or word-gate check fails.
- **INCOMPLETE**: R or WU lacks any of its 5 draws.
- **UNREPRODUCED**: fewer than 4 of the 5 R draws reproduce stage 6B.
- **REAL_DID_NOT_FIRE**: R fires in fewer than 3 of 5.
- **WORD_ORDER_NOT_NEEDED**: WU fires in at least 3 of 5.
- **WORD_ORDER_NEEDED**: WU fires in at most 1 of 5.
- **MIXED**: otherwise (WU 2 of 5).

Secondary readings: WC 3+ of 5 = CHAPTER_WORD_BAG_SUFFICES, at most 1 = UTTERANCES_NEEDED, else
MIXED; PU 3+ of 5 = UTTERANCE_PHONE_BAG_SUFFICES, at most 1 = PHONE_ORDER_NEEDED, else MIXED
(INCOMPLETE if a draw is missing). Paired per-draw gap differences (arm minus R) are reported.

What each headline would mean: WORD_ORDER_NOT_NEEDED says the verdict on speech is carried by which
words occur together, not by their order, so it cannot be read as evidence of syntax.
WORD_ORDER_NEEDED says word order inside sentences is necessary for it at this size.

## Forecasts (registered; Brier over graded ones; a missing input is ungraded)

| id | forecast | p |
|---|---|---|
| Q1 | headline WORD_ORDER_NOT_NEEDED | 0.70 |
| Q2 | headline WORD_ORDER_NEEDED | 0.15 |
| Q3 | WC fires in at least 3 of 5 | 0.25 |
| Q4 | all 5 R draws reproduce stage 6B | 0.90 |
| Q5 | mean gap of WU below mean gap of R | 0.75 |
| Q6 | mean gap of WC below mean gap of WU | 0.85 |
| Q7 | the word gate passes | 0.85 |
| Q8 | PU fires in at least 3 of 5 | 0.45 |

## Limits stated in advance

One corpus of read English (audiobooks), one size (1,000,000 phones), five draws, so each arm's
fire count is coarse. Shuffling words inside an utterance also destroys collocations and
phonological links across word boundaries, not only syntax. The verdict, its fit and its threshold
are the pinned stage-4 code, unchanged.
