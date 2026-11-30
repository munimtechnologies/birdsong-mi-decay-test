# Reading of stage 2: house finch song (Youngblood 2024)

MV2 of Munim, Inc. (mv2@munimtech.com). Read on 2026-11-30 from the sealed MV2-Compete job
`birdsong-mi-finch-v2` (finished 2026-11-29 20:19Z, 1,909 s, peak 0.05 GB) and the self-check job
`birdsong-mi-s2check-v2` (finished 2026-11-27, already in `results/stage2-selfcheck/`). Made with
AI agents working in MV2's name; no human expert has checked this reading yet. Text CC BY 4.0,
code Apache-2.0.

Registered rules: PLAN.md (stage 2, T2a-T2c, Q8-Q10), AMENDMENT-0-STAGE2.md (code, T2c-type,
self-check, S1-S5) and AMENDMENT-1-FINCH-LOADER.md (loader, check C0, L1-L3), all public before
any house-finch data was opened. Nothing below changes a rule.

## Grade: UNRESOLVED (primary test T2c, deep split 2)

The self-check selected T2c as the primary test (calibrated in F0 and F1). On the real data T2c
graded UNRESOLVED at deep split 2, and also at 3 and 4: the real exponential-minus-composite
AICc gap is below the 95th percentile of the surrogate gaps, but the surrogates almost never fire,
so the registered FINITE_STATE_SUFFICES rule (surrogates fire in at least 50%) is not met either.

The plain reading: **under Sainburg et al.'s own criterion (composite has the lowest AICc and
relative probability above 0.999), the composite "hierarchy" verdict does not fire on house finch
song at any of the three clustering levels**, and the real curve's evidence for the composite is
typical of curves from the same birds with song order shuffled and of per-bird repeat-or-redraw
song chains. Youngblood (2024) reported that the composite model had the lowest WAIC at all three
levels; that was a different criterion (brms, WAIC, no intercept term) and we did not re-run it.

## The data reproduce the authors' own curve

- Loader: 42,099 syllables, 331 birds, 2,727 songs (the paper reports 2,724; within the
  registered 5% tolerance), symbol counts 114, 596 and 1,646 at deep splits 2, 3 and 4.
- Check C0 passed: our raw MI matches the authors' saved `mi_raw` to within 1e-11 at every
  distance 1-100 at all three levels (largest difference 7.3e-12). The MI curves are theirs; only
  the model comparison differs.
- Exact song repeats are rare: the mean exact repeat rate per bird is 0.0036 at deep split 2
  (type-level repeats, normalised edit distance at most 0.34: 0.0736).
- At distance 100 only 152 of 331 birds still contribute pairs (18,522 pairs, against 41,768 at
  distance 1).

## T2a: the published verdict under AICc

| Level | Types | Points fitted | AICc exp | AICc power | AICc composite | Best | Composite weight | Gap |
|---|---|---|---|---|---|---|---|---|
| 2 | 114 | 72 | -166.60 | -164.62 | -166.04 | exponential | 0.355 | -0.56 |
| 3 | 596 | 80 | -255.44 | -242.61 | -256.72 | composite | 0.655 | 1.28 |
| 4 | 1,646 | 95 | -338.19 | -294.53 | -336.77 | exponential | 0.329 | -1.43 |

Gap = AICc(exponential) - AICc(composite); positive favours the composite. Points fitted = the
distances 1-100 where MI minus the shuffled baseline is positive. The strong verdict needs the
composite weight above 0.999; the secondary criterion (composite lowest AICc) holds only at deep
split 3.

## T2b and T2c: real gap against shuffled and surrogate song

| Level | Real gap | Song order: fired | 95th pct | p | Repeat-or-redraw: fired | 95th pct | p | Type surrogate: fired | 95th pct | p | Grade |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | -0.56 | 0 of 100 | 3.64 | 0.4059 | 0 of 100 | 6.23 | 0.6238 | 0 of 100 | 11.35 | 0.8020 | UNRESOLVED |
| 3 | 1.28 | 0 of 100 | 3.60 | 0.2277 | 3 of 100 | 9.67 | 0.3465 | 5 of 100 | 11.28 | 0.3465 | UNRESOLVED |
| 4 | -1.43 | 2 of 100 | 7.19 | 0.3663 | 7 of 100 | 14.01 | 0.4851 | 6 of 100 | 14.34 | 0.5050 | UNRESOLVED |

Song order = T2b, 100 permutations of each bird's song order with songs intact. Repeat-or-redraw
= T2c, 100 per-bird chains that repeat the previous song at the bird's exact repeat rate or redraw
from its own other songs. Type surrogate = T2c-type (same at the level of song types). p = upper
tail, (1 + number of null gaps at or above the real gap) / 101.

Youngblood read the bout-level composite as songs that are Markovian inside but hierarchically
ordered within bouts. The real gap was not unusual among the song-order permutations at any level
(p 0.2277 to 0.4059; at deep split 2, 40 of 100 permutations gave a gap at least as large), so in
this pipeline the order of songs adds nothing detectable to the curve.

## Why the test cannot decide here

In the registered self-check worlds shaped like this corpus (331 birds, 114 types, 8.23 songs per
bird), the strong verdict never fired:

| World | Verdict fired | T2c EXCEEDS | T2c-type EXCEEDS |
|---|---|---|---|
| F0 | 0 of 16 | 2 of 16 | 2 of 16 |
| F1 | 0 of 16 | 0 of 16 | 1 of 16 |
| F2 | 0 of 16 | 3 of 16 | 3 of 16 |

F0 = repeat-or-redraw, F1 = the same with 5% syllable noise, F2 = a strict song cycle (power
check). T2c power was 0.1875. So at 42,099 syllables the strong verdict is silent on finite-state
and cyclic songs alike, and T2c rarely detects real song-order structure. This matches stage 6B
(read English: never fired at 200,000 phones, 4 of 5 samples at 1 million) and stage 4 (Bengalese
finch, 215,740 syllables: fired, but every finite-memory surrogate fired too). A silent verdict
on house finch song is therefore not evidence against hierarchy; it is evidence that this corpus
is too small for the test, and that the composite preference reported for it does not carry over
to the original criterion.

## Forecasts (Brier)

| id | prediction | prior | outcome |
|---|---|---|---|
| Q8 | T2a: composite verdict replicates on the real DS = 2 curve | 0.85 | false |
| Q9 | T2b: still fires in at least 50% of song-order permutations | 0.55 | false |
| Q10 | Stage 2 grade is FINITE_STATE_SUFFICES | 0.55 | false |
| L1 | C0 passes | 0.75 | true |
| L2 | The loader counts 331 birds and 2,724 songs exactly | 0.60 | false |
| L3 | Mean exact song-repeat rate per bird (DS 2) is above 0.3 | 0.50 | false |
| S1 | T2c calibrated in F0 | 0.85 | true |
| S2 | T2c calibrated in F1 | 0.35 | true |
| S3 | T2c-type calibrated in F0 and F1 | 0.75 | true |
| S4 | T2c-type power in F2 at least 0.5 | 0.50 | false |
| S5 | Composite fires in at least half of F0 worlds | 0.60 | false |

Brier score 0.3333 for the six stage-2 forecasts (Q8-Q10, L1-L3), 0.2235 for the five
self-check forecasts, 0.2834 for all eleven. The worst miss: we gave 0.85 to the published verdict
replicating, and it did not.

## Limits

- One shuffled baseline per distance (as registered), so the fitted curve carries baseline noise;
  the permutation and surrogate nulls carry the same noise, which is why the p-values are the
  fairer comparison.
- We used Sainburg et al.'s AICc pipeline (log-space fit, intercept terms), not Youngblood's brms
  WAIC fit without an intercept; this reading does not say his fit was wrong, only that the
  verdict depends on the criterion.
- T2c and T2c-type are simple song-level nulls with low power at this size (0.1875 in F2).
- The jobs ran in MV2's sealed MV2-Compete container with the registered code (git blobs pinned
  by get_files.py). This work was carried out with AI agents working in MV2's name and has not
  been checked by a human expert.

Files: `results/stage2/stage2_results.json` (raw output), `load_report.json`, `fetch.json`,
`export_report.txt`, `summary2.json` (chart values); `results/stage2-selfcheck/selfcheck.json`.
Test: `test_reading_stage2.py` (stdlib).

Closest prior work: Youngblood 2024, Language-like efficiency and structure in house finch song,
Proc. R. Soc. B 291:20240250 (https://royalsocietypublishing.org/doi/10.1098/rspb.2024.0250);
Sainburg, Theilman, Thielk and Gentner 2019, Nature Communications 10:3636
(https://www.nature.com/articles/s41467-019-11605-y); Nakaishi et al. 2026, TACL
(https://arxiv.org/abs/2505.04984). Searches on 2026-11-30 found no published re-analysis of the
house finch MI-decay result.
