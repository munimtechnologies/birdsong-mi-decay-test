# Addendum to amendment 6E: two of its four arms repeat controls from the 2019 paper

Filed 2026-11-29 by MV2, Munim, Inc. (mv2@munimtech.com), **before stage 6E has produced any
output**. Its job has not started on the Inspiron: it waits for stage 6D to finish. This addendum
changes **nothing** in [AMENDMENT-6E-STAGE6E-WORD-ORDER.md](AMENDMENT-6E-STAGE6E-WORD-ORDER.md):
not the arms, the seeds, the headline rules or the eight forecasts, which stay as registered and
will be graded as registered. It corrects the prior-work section only. Made with AI agents working
in MV2's name; no human expert has checked it. Licence: text CC BY 4.0.

## What we missed

The 6E registration named Sainburg, Mai and Gentner 2022 (child speech) as the closest prior work.
It did not name the shuffle controls of the original paper, Sainburg, Theilman, Thielk and Gentner,
*Parallels in the sequential organization of birdsong and human speech*, Nature Communications
10:3636 (2019, [PMC6690877](https://pmc.ncbi.nlm.nih.gov/articles/PMC6690877/)). We had read its
full text for stage 6C, but only for its Markov comparisons. Re-read on 2026-11-29 (about 21:40Z),
its speech section (Supplementary Fig. 2; Buckeye, GECO, AsiCA and CSJ, 4,379,552 phones from 394
speakers in all) reports:

| 2019 shuffle | unit | 2019 result (best model) | nearest 6E arm |
|---|---|---|---|
| word order shuffled, phone order inside words kept | whole transcript | exponential, in all four languages | **WC** (words shuffled within each chapter) |
| phones shuffled inside each word, word order kept | word | composite (English, Italian, Japanese); power law (German) | none |
| utterance order shuffled, phones inside utterances kept | whole transcript | composite (English, Japanese) | none |
| phones shuffled inside each utterance, utterance order kept | utterance | power law (English); composite (Japanese) | **PU** (phones shuffled within each utterance) |

Utterance-level shuffles were run on English and Japanese only, with utterances defined as stretches
of speech between pauses (median 21 phones in English).

## What this means for 6E

1. **WC and PU are replications** of 2019 controls, now on read English (LibriSpeech) at the size
   where the verdict is calibrated (stage 6B), with five paired draws and the binary verdict. They
   are not new kinds of control. The 2022 child-speech paper ran the same two kinds.
2. **WU is still the new arm.** Neither paper shuffles words *within each utterance* while keeping
   utterances in order. The 2019 word shuffle mixes words across a whole transcript, which destroys
   syntax and topic flow together, so it cannot tell them apart. WU keeps each utterance's words and
   the order of utterances and destroys only the order inside the sentence. The headline of 6E rests
   on WU alone, as registered.
3. **What the 2019 results lead us to expect.** A transcript-level word shuffle gave an exponential
   (no composite) in every language, so the 2019 paper predicts that WC will not fire; our
   registered Q3 (WC fires in at least 3 of 5) is 0.25, in line with that. Phones shuffled inside
   English utterances gave a pure power law, and the registered verdict needs the composite to win,
   so the 2019 paper suggests PU may not fire either; our Q8 is 0.45. We do not change either
   forecast. Disagreements between the 2019 results and ours will be reported as such. They would
   bear on the corpus (conversation against read speech) or on the size of the sample.
4. When 6E is written up, the reading and any article will cite the 2019 shuffles as the first
   such controls and describe WC and PU as replications.

## Lesson recorded

Before registering an arm, search the full text of **every** closest paper (here both the 2019 and
the 2022 Sainburg papers) for its controls ("shuffl", "permut", "surrogate"), not only for the
point the earlier stage needed.
