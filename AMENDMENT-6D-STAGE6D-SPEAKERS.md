# AMENDMENT-6D: is the speech threshold about data, voices, context or order?

MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; not yet checked
by a human expert. Licence: Apache-2.0 (code), CC BY 4.0 (text).

Registered 2026-11-29, before any stage 6D computation. No sample described below has been drawn
or scored. Stages 1-9, 6B and 6C are unchanged by this amendment.

## Why

Stage 6B (READING-STAGE6B.md) found that the published composite (exponential plus power-law)
MI-decay verdict for "hierarchy" fires on read English only from about 1,000,000 phones: 0 of 5
draws at 200,000 phones, 1 of 5 at 500,000, 4 of 5 at 1,000,000 and 5 of 5 at 2,000,000 of
LibriSpeech train-clean-100. Its draws were whole chapters, so four things grew together: the
number of phones, the number of speakers (about 30 per draw at 200,000, about 130 at 1,000,000),
the number of chapter-length sequences, and the amount of cross-utterance context in each
sequence. Stage 6B cannot say which one makes the verdict fire. Stage 6D separates them with four
registered arms, using the same data, loader, MI estimator, fits and firing rule.

Closest prior work: Sainburg, Mai and Gentner 2022 (Proc. R. Soc. B 289:20212657) shuffled
utterances within child-speech transcripts (PhonBank phones) and saw the power-law component
fall to an intermediate level, and analysed single long transcripts to rule out mixing
individuals. They did not measure a size threshold for the strong verdict or separate data size
from speaker count. Stage 6D does both on adult read speech, at the size where stage 6B first fires.

## Data and pinned code

- Data: Zenodo record 2619474 (LibriSpeech Alignments, CC BY 4.0), subset train-clean-100, read
  with the pinned stage 6B loader and its registered loader gate (gate6b). A failed gate gives
  LOADER_STOP and nothing else is computed.
- Pinned code, commit f02fac1e93d11d7163cff4e315abc11b8032bfec (the code of the registered stage
  6B and 6C runs): stage6b.py (read_subset, gate6b, sample_chapters, _verdict), speech_stage6.py,
  bf_stage4.py, mi_decay.py. The verdict is unchanged: MI at distances 1-100 pooled over
  sequences, minus a within-sequence shuffled baseline, exponential, power-law and composite fits,
  fire when the composite is best with AICc weight above 0.999. gap = exponential AICc minus
  composite AICc.

## Building blocks (stage6d.py)

- A **run** of a speaker: the speaker's chapters are put in a random order and treated as a ring
  of whole utterances; the run starts at a random utterance and walks forward until it holds at
  least `share` phones (or takes all of the speaker's phones if they have fewer, flagged
  `short`). A run never joins two places that are not adjacent in the book: it is split at every
  chapter change or wrap.
- **Pieces**: each run is cut at utterance boundaries into consecutive pieces of at least
  PIECE = 800 phones (a remainder shorter than 400 phones is joined to the piece before it). Each
  piece is one sequence for the MI curve. A run that is itself shorter than 400 phones (where a
  run meets a chapter edge) stays a sequence of its own. PIECE is fixed across arms B, F and C,
  so typical sequence length cannot differ between them.
- share = ceil(N / number of speakers).

## Arms (5 draws each, numpy default_rng seeds as listed, r = draw 0..4)

- **B, all speakers, growing data.** Every one of the 251 speakers gives one run of share
  phones, cut into pieces. Sizes N = 200,000, 500,000, 1,000,000, 2,000,000 (SIZES_B index i).
  Seed default_rng([20261129, 4, i, r]). Speakers fixed, piece length fixed, only data grows.
- **F, few speakers.** 30 speakers drawn at random (first use of the generator), each gives one
  run of share phones, cut into pieces. Sizes N = 100,000, 200,000, 300,000 (SIZES_F index i).
  Seed default_rng([20261129, 5, i, r]). B at 200,000 against F at 200,000 differs only in the
  number of speakers (251 against 30).
- **R, stage 6B reproduced.** Stage 6B's draw r at 1,000,000 phones regenerated exactly:
  default_rng([20261128, 1, 2, r]), stage6b.sample_chapters, stage6b._verdict with the same
  generator. Its phones and gap must match the stage 6B values (the same check as stage 6C):
  0: 1002404, 25.942012854349286; 1: 1003868, 17.499565572817517; 2: 1003243, 26.270106174668513;
  3: 1001275, 11.511413089803511; 4: 1001132, 28.789533383523917. A mismatch is flagged (repro),
  not a stop.
- **C, the same chapters cut into pieces.** R's chapters, each cut into 800-phone pieces in its
  own order (nothing reordered). Seed default_rng([20261129, 7, r]). C against R isolates
  sequence length (cross-utterance context beyond about 800 phones).
- **U, utterance order shuffled.** R's chapters kept whole, with the order of utterances
  permuted within each chapter. Seed default_rng([20261129, 6, r]). U against R isolates the
  order of utterances (dependencies that cross utterance boundaries).

Order of work (each verdict checkpointed to out/stage6d.json): B 200,000; F 200,000; B 1,000,000;
R, C and U for draws 0-4; B 500,000; B 2,000,000; F 100,000; F 300,000. Before each verdict the
job waits up to 30 minutes for at least 2,000 MB of available memory and stops cleanly (stopped =
"memory") if it never comes. No verdict is started after 720 minutes (stopped = "budget").

## Counts and headline

F_X(N) = number of the 5 draws of arm X at size N where the verdict fires; a cell is complete
when all 5 draws are done. Primary headline, first rule that applies:

1. LOADER_STOP: the loader gate fails.
2. SPEAKERS_DRIVE: F_B(200,000) >= 3 and F_F(200,000) <= 1 (at bird-data size, pooling all
   speakers makes the verdict fire and few speakers do not). If F_B(200,000) >= 3 and the F cell
   is incomplete: INCOMPLETE.
3. SIZE_DRIVES: F_B(200,000) <= 1 and F_B(1,000,000) >= 3 (with every speaker present and pieces
   of fixed length, the verdict still needs about a million phones).
4. CUT_BREAKS_VERDICT: F_B(1,000,000) <= 1, F_B(2,000,000) <= 2 and F_C <= 1 (in 800-phone
   pieces the verdict no longer fires where stage 6B did, so stage 6B's firing needed
   chapter-length context).
5. MIXED: cells B 200,000, B 1,000,000, B 2,000,000, F 200,000 and C are all complete and none of
   the above holds.
6. INCOMPLETE: otherwise.

Secondary readings, reported with the headline: ORDER = ORDER_CARRIES_TAIL if F_U <= 1,
ORDER_NOT_NEEDED if F_U >= 3, else ORDER_MIXED (INCOMPLETE if the U cell is incomplete);
CONTEXT = LONG_CONTEXT_NEEDED if F_C <= 1, PIECES_SUFFICE if F_C >= 3, else CONTEXT_MIXED. Also
reported: mean gap and fire count for every cell, the paired gap differences U minus R and C
minus R per draw, speakers, sequences, mean sequence length and short speakers per draw.

## Forecasts (Brier-scored, made before any computation)

| id | statement | p |
|---|---|---|
| Q1 | headline SIZE_DRIVES | 0.40 |
| Q2 | headline SPEAKERS_DRIVE | 0.08 |
| Q3 | headline CUT_BREAKS_VERDICT | 0.30 |
| Q4 | F_F(200,000) <= 1 | 0.85 |
| Q5 | F_C >= 3 | 0.40 |
| Q6 | F_U >= 3 | 0.35 |
| Q7 | every completed R draw reproduces its stage 6B phones and gap | 0.92 |
| Q8 | mean gap of B at 2,000,000 is above mean gap of B at 200,000 | 0.80 |

Q1-Q3 are ungraded when the headline is INCOMPLETE or LOADER_STOP; Q4-Q8 are ungraded when their
cells are incomplete (Q7: when no R draw is complete). Missing inputs are never scored as false.

## Known limits

Read audiobook speech, phones from forced alignment, one corpus. Five draws per cell. One
estimator and one verdict (a scipy re-implementation of the published pipeline). PIECE = 800 is
one choice; arm C measures what it costs at 1,000,000 phones but not at other lengths. Speakers
in LibriSpeech have about 25 minutes each, so arm F cannot reach 1,000,000 phones with 30
speakers; the speaker contrast is made at 200,000 phones. The job runs on MV2's own Inspiron
runner, not the sealed MV2-Compete container.

## Run

    python gate6d.py /out
    python -m unittest -v test_stage6d
    python stage6d.py run --data-dir /out/data --out-dir /out --budget-minutes 720
    python stage6d.py grade --out-dir /out
