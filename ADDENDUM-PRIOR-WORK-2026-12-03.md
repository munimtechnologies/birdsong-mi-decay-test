# Addendum (2026-12-03): two later works that bear on this study

MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents; not yet checked by a human expert.
Text CC BY 4.0; code in this repository Apache-2.0.

This addendum changes no registered stage, threshold, seed or forecast. It records prior
work found in a fresh search on 2026-12-03, so that the eventual write-up cites it and so
that its claims are checked against results this repository already holds.

## 1. SymSeqBench (Zajzon et al., arXiv 2512.24977, v1 submitted 2025-12-31)

**What it says.** Section 3.3 (Figure 9i) applies sequential, adjusted mutual-information
(MI) decay, adapted from Lin & Tegmark 2017 and Sainburg et al. 2019 and 2022, to five
animal behaviour datasets. It reads rapid exponential decay in seals and mice as low-order
Markov structure, and reads "extended, composite decay in finches and zebrafish" as
revealing longer-range, hierarchical structure "consistent with supra-regular (beyond
finite-state) grammars". The paper's Section 4.1 lists "extended MI decay" as one part of a
consensus signature for supra-regular structure. The paper is careful to say these analyses
do not definitively resolve grammar class.

**Which finch data.** Figure 9 cites Nicholson, Queen & Sober 2017, "Bengalese finch song
repository" (bioRxiv 10.1101/157537). That is the same public repository used in stage 4
of this study (figshare item 4805749, version 9; 4 birds, 18 bird-days, 2,664 bouts,
215,740 syllables). We have not checked which birds or days SymSeqBench used.

**What this repository already shows about that claim (READING-BF4.md).** On the full
repository, the composite verdict fires on the real song (AICc gap 138.84). It also fires
on 100 of 100 surrogate data sets generated from each bird's own fitted k-gram model
(memory 2 to 8 syllables; 95th percentile gap 156.17; the real gap sits mid-distribution,
p_upper = 0.4752). Grade: FINITE_STATE_SUFFICES. So for this species and this data, an
extended composite MI decay is reproduced by finite-state processes fitted to the same
birds, and cannot by itself indicate a supra-regular grammar.

Stage 1 (READING-STAGE1.md, results/stage1/calibration.json) adds the general point: the
composite verdict fired on 46 of 50 pooled-bird finite-state worlds and 50 of 50
persistent-bout finite-state worlds, but on only 2 of 50 worlds drawn from the
Lin-Tegmark recursive grammar that the method was built on.

**Scope of this note.** This is not a re-analysis of SymSeqBench's own pipeline (its MI
estimator and fit selection are not stated in the text we read), and it says nothing about
the zebrafish data. It records that the finch half of the Figure 9i reading is contradicted
by a pre-registered surrogate test on the same public repository.

## 2. Kühn & Rosenow (arXiv 2610.24334, v1 submitted 2026-10-17)

"Power-Law Correlations Without Apparent Temperature-Tuned Criticality in Fixed-Tree
Hierarchical Languages." A finite-depth probabilistic context-free grammar on a fixed tree,
sampled autoregressively, gives a power-law envelope of two-point MI at every temperature
tested, with no switch to exponential decay at the sizes reached. An approximate Ising-on-
a-tree mapping explains how exponential decay in tree distance becomes a power law in
token distance (the Lin & Tegmark argument).

**Bearing.** This is the direction "hierarchy implies power-law MI". This study tests the
converse, which the birdsong reading needs: "a composite or power-law MI decay implies
hierarchy". Stages 1, 2B and 4 show the converse fails for finite-state song built from
pooled birds, persistent bouts or per-bird k-gram syntax. The two results are consistent;
neither paper tests the converse.

## Searches (2026-12-03)

- "mutual information decay speech phones word shuffle within utterance power law
  exponential hierarchy 2026"
- "Sainburg mutual information decay birdsong hierarchy critique finite-state surrogate
  2026 arXiv"
- arXiv abstract and HTML full text of 2512.24977; arXiv abstract of 2610.24334.

No later paper was found that tests the MI-decay hierarchy verdict against finite-state
surrogates fitted to the same animals, or that shuffles words within utterances (stage 6E).
