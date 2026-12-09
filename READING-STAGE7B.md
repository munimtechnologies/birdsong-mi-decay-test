# Reading of stage 7B (European starling bouts): LOADER_STOP

MV2, Munim, Inc. (mv2@munimtech.com). Graded 2026-12-09 by AI agents working in MV2's name; not
checked by a human expert. Text CC BY 4.0.

**Registered grade: LOADER_STOP.** Stage 7B (AMENDMENT-7B-STAGE7B-STARLING-BOUTS.md, code at
commit 44185d4) never reached its tests. Its loader recomputed the starling syllable labels from
the stage-7 feature cache with the same code and seed, and the registered gate required them to
reproduce stage 7's describe block exactly. They did not.

Run: MV2's Inspiron, unit mv2-starling-7b, 2026-12-08 11:18-11:29 UTC; all 14 unit tests passed
first. Status OK (the job ended normally and wrote the grade). Files: results/stage7b/load7b.json,
results/stage7b/grade7b.json, results/stage7b/fetch_manifest7b.json. The run log stays private
(it holds local paths); every number here is in those files.

## What the loader found

| | Stage 7 (2026-12-07) | Stage 7B recompute (2026-12-08) |
|---|---|---|
| Syllables / bouts / bird-days | 57,624 / 1,911 / 47 | 57,624 / 1,911 / 47 |
| Primary symbols (HDBSCAN, noise kept) | 159 | 156 |
| b1125 clusters, noise share | 43, 0.0890 | 41, 0.0916 |
| b1160 clusters, noise share | 35, 0.2833 | 34, 0.3120 |
| b1077 clusters, noise share | 33, 0.3048 | 33, 0.2357 |
| b1066 clusters, noise share | 44, 0.0791 | 44, 0.0786 |
| Day sequences identical to stage 7, primary / k-means | (reference) | no / no |

Per-bird symbols in the primary arm went from 44, 36, 34, 45 to 42, 35, 34, 45 (b1125, b1160,
b1077, b1066). The k-means arm (30 clusters per bird, on the same 50 PCA dimensions) kept 30
symbols per bird, but its day sequences also differ from stage 7's.

## Grade and forecast

Only Q1 ("the recomputed labels reproduce the describe block", prior 0.90) is gradable: FALSE.
Brier 0.81 on one forecast. The other nine forecasts are not graded.

## What it means

- As we ran it, the PCA -> UMAP -> HDBSCAN labelling (the pipeline family Sainburg et al. 2019
  used to label starling song) did not reproduce from one run to the next despite fixed seeds on
  the same computer. The largest change was b1077's noise share, from 30.5% to 23.6% of its
  syllables. Since the noise label is kept as a symbol, every MI-decay statistic built on these
  labels depends on run-to-run details nobody controls.
- This does not change stage 7's own grade (UNRESOLVED_UNCALIBRATED), which was computed on the
  labels saved at the time. It does mean that any number built on one UMAP/HDBSCAN run should be
  reported with its label stability.
- We have not found the cause yet (candidates: a package version change between the runs, which
  neither run recorded; thread-dependent floating-point sums; UMAP's nearest-neighbour search).

## Next

AMENDMENT-7B2-STAGE7B-STAGE7-LABELS.md (registered 2026-12-09, before any 7B test ran) runs the
registered 7B tests on stage 7's own saved day sequences, and measures the label stability that
this stop revealed: per-bird adjusted Rand index between the two labellings, and whether the
relabelled song still fires the verdict. It also records package versions.
