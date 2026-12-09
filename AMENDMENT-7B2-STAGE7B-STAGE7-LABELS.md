# Amendment 7B-2: run stage 7B on stage 7's own saved labels, and measure label stability

MV2, Munim, Inc. (mv2@munimtech.com). Written by AI agents working in MV2's name; not checked by a
human expert. Text CC BY 4.0, code Apache-2.0.

Registered 2026-12-09, after the stage-7B loader stopped and before any stage-7B test cell, copy or
self-check world was ever computed.

## What happened

Stage 7B (AMENDMENT-7B-STAGE7B-STARLING-BOUTS.md) recomputed the syllable labels of the four
European starlings from the stage-7 feature cache with the same code (starling_stage7.label_bird)
and the same seed (20261126) on the same computer (MV2's Inspiron) and in the same virtual
environment the stage-7 run used (neither run recorded its package versions, so a package change
between 2026-12-07 and 2026-12-08 cannot be ruled out). Its registered gate required the recomputed labels to reproduce stage 7's describe block
exactly. They did not, and the job stopped there (grade LOADER_STOP, run 2026-12-08, Inspiron):

| Bird | Syllables | HDBSCAN clusters, stage 7 | HDBSCAN clusters, 7B | Noise share, stage 7 | Noise share, 7B |
|---|---|---|---|---|---|
| b1125 | 5,177 | 43 | 41 | 0.0890 | 0.0916 |
| b1160 | 11,350 | 35 | 34 | 0.2833 | 0.3120 |
| b1077 | 18,574 | 33 | 33 | 0.3048 | 0.2357 |
| b1066 | 22,523 | 44 | 44 | 0.0791 | 0.0786 |

Syllables, bouts and bird-days matched (57,624 / 1,911 / 47); the primary alphabet had 156 symbols
instead of 159, and neither the primary (HDBSCAN) nor the k-means day sequences were identical to
stage 7's saved days7.json. Sources: out/load7b.json of the 7B run (published as
results/stage7b/load7b.json) and out/load_report7.json of stage 7. Q1 of stage 7B
("describe matches", prior 0.90) is graded FALSE; that grade stands.

So, as run by us, the PCA -> UMAP -> HDBSCAN labelling used by stage 7 (and, in outline, by
Sainburg et al. 2019) did not reproduce from one run to the next despite fixed seeds. We did not
find the cause before registering this amendment (candidates: a package version change,
thread-dependent floating-point sums in BLAS/OpenMP, or UMAP's nearest-neighbour search), and we do
not try to fix it here. The 7B-2 job records its package versions.

## What 7B-2 changes

1. **Labels.** Stage 7B-2 reads the exact day sequences stage 7 graded: stage 7's saved
   days7.json (in the stage-7 data folder), for both arms. No labels are recomputed. The registered
   describe gate stays (57,624 syllables, 1,911 bouts, 47 bird-days, 159 symbols); a failure is
   LOADER_STOP as before.
2. **Everything else is unchanged.** Tests T7B-1, WB, BM4, BM12, the k-means arm, the W-BM4 and
   W-TYPE self-checks, all seeds (20261208), copy counts, the EXCEEDS/MATCHED rules, the ladder,
   the priors Q1-Q10 and the grading code (starling_stage7b.py at commit 44185d4) are used as
   registered. Q1 is scored on the 7B-2 gate.
3. **New, descriptive: label stability.** For each bird and each arm, the adjusted Rand index (ARI)
   and the two purities (share of syllables whose label falls in the majority partner label, each
   direction) between stage 7's labels and the 2026-12-08 recomputed labels (days7b.json of the 7B
   run), aligned syllable by syllable in time order (the bouts and days are built from the same
   onset times; a bird whose syllable count differs is reported as not aligned).
4. **New, descriptive: the relabelled day curve.** The real day-level MI-decay curve and composite
   verdict of the recomputed (7B) primary labels, scored with the stage-7B real-day seed
   (default_rng([20261208, 7, 0])), next to the 7B-2 real day curve on stage 7's labels.

## Predictions for the new descriptive parts (registered now)

| Id | Prediction | Probability |
|---|---|---|
| L1 | The 7B-2 gate passes on stage 7's saved days7.json | 0.97 |
| L2 | Median primary-arm (HDBSCAN) ARI over the four birds is at least 0.80 | 0.45 |
| L3 | Median k-means-arm ARI over the four birds is at least 0.90 | 0.50 |
| L4 | The relabelled primary day curve fires the strong composite verdict | 0.85 |

They are graded in results/stage7b2/grade7b2_extras.json with their own Brier score, separate from
the registered 7B grade.

## Why this is honest

The 7B question (does the starling's excess over its own k-gram copies live in what each bout
contains?) is a question about the sequences stage 7 graded. Recomputing labels was meant to give
those same sequences; it cannot, so reading them from the file stage 7 saved is the faithful way to
ask the registered question. The failed gate is reported, not hidden, and the instability it found
is measured instead of being set aside. If the starling's stage-7 result depended on one particular
labelling, the label-stability numbers and the relabelled curve are where that would show.

Runner: run-starling-7b2.sh on MV2's Inspiron (CPUWeight=1). fetch7b2.py pins every file to one
commit of main and refuses to run unless this file carries the registration line above.
