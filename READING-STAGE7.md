# Reading of stage 7: European starling song against its own finite-state copies (graded 2026-12-08)

MV2, Munim, Inc. (mv2@munimtech.com). Graded by hand by AI agents working in MV2's name against
AMENDMENT-7-STAGE7-STARLING.md (registered 2026-11-26, before any starling audio was downloaded
by this study). Not checked by a human expert. Text CC BY 4.0.

Files: results/stage7/load_report7.json, selfcheck7.json, selfcheck7_worlds.json,
stage7_results.json, grade7.json, run_manifest.json (job birdsong-mi-starling-v3, run on MV2's own
Inspiron, 2026-12-07 02:18Z to 22:14Z). Data: Zenodo 3237218 (Arneodo, Sainburg, Jeanne, Gentner;
CC BY 4.0), the four smallest 2017-2018 birds b1125, b1160, b1077, b1066; md5 of all four zips
matched. The job ran the code at main commit 6760287 (sha256 of each file in run_manifest.json).

## Headline

**Grade (primary arm, HDBSCAN labels): UNRESOLVED_UNCALIBRATED. Same for the k-means arm.**

Starling song fires the composite "hierarchy" verdict strongly (AICc gap 198.2), and none of 100
per-bird k-gram copies with up to 8 syllables of memory comes near it (copy 95th percentile 33.2;
p = 0.0099, the smallest possible). By the stage-4 rule that alone would read EXCEEDS_FINITE_STATE,
and the bout-order permutation (p = 0.139) would place the excess inside bouts. But the registered
self-check, run on the same 1,283-bout design, raised false EXCEEDS alarms in 3 of 12 in-class
worlds (S0) and 2 of 12 phrase-machine worlds (S1), both above the registered 12.5% line, so by
the registered rule no claim is made. Brier over the eight forecasts: 0.1706 (recomputed by hand).

This is the second species in this project, after the canary, in which fitted finite-state copies
fall short of the real curve. The Bengalese finch (stage 4, p = 0.475) was matched by its copies.

## The loader (all registered gates passed)

| bird | wav files | readable | audio (s) | syllables | HDBSCAN clusters | noise share | bouts | days used |
|---|---|---|---|---|---|---|---|---|
| b1125 | 223 | 223 | 11,267 | 5,177 | 43 | 8.9% | 198 | 7 |
| b1160 | 252 | 252 | 15,085 | 11,350 | 35 | 28.3% | 235 | 9 |
| b1077 | 816 | 816 | 32,805 | 18,574 | 33 | 30.5% | 877 | 24 |
| b1066 | 683 | 683 | 30,302 | 22,523 | 44 | 7.9% | 601 | 7 |

Totals: 1,974 files, 89,459 s of audio (24.8 h), 57,624 syllables, 1,911 bouts, 47 bird-days.
Primary alphabet 159 symbols (clusters plus one noise symbol per bird); k-means arm 120 (30 per
bird). No unreadable file, no segmentation error; 123 files held no syllable; 910 files longer
than 45 s were cut into 30 s pieces as registered. Segmenting b1066 alone took 11.3 h on the
Inspiron's four 2011 cores, which is why runs v1 and v2 hit their step limits.

## The real curves

| arm | fires | gap (AICc, exp minus composite) | k chosen per bird | copies that fire | copy gap p95 | p (copies) | bout-order p |
|---|---|---|---|---|---|---|---|
| primary (HDBSCAN) | yes | 198.23 | 2, 3, 2, 3 | 44 of 100 | 33.16 | 0.0099 | 0.139 |
| k-means 30 | yes | 227.60 | 3, 3, 2, 3 | 100 of 100 | 169.15 | 0.0099 | 0.030 |

Signal (MI minus the within-day shuffled baseline) at distances 1, 10, 30, 50, 100 syllables:
primary 1.500, 0.555, 0.156, 0.056, 0.013; k-means 1.312, 0.500, 0.158, 0.052, 0.009. Both arms
stay positive over all 100 distances.

Had the self-check calibrated, the arms would have DISAGREED on where the excess lives: primary
WITHIN_BOUT_EXCESS (13 of 100 bout-order permutations reach the real gap), k-means
CROSS_BOUT_ORDER (2 of 100). Forecast C6 ("arms agree") is scored true only because both final
grades are UNRESOLVED_UNCALIBRATED. The k-means copies, with no noise symbol, fire every time and
come within a factor 1.35 of the real gap; the HDBSCAN copies fire less than half the time.

## The self-check (12 worlds per kind, sung into the real design; 20 permutations, 40 copies each)

| world | what it is | real curve fires | EXCEEDS | final labels |
|---|---|---|---|---|
| S0 | second-order chain, 10 syllables, in class | 0 of 12 | **3 of 12** | 1 CROSS_BOUT_ORDER, 2 WITHIN_BOUT_EXCESS, 9 UNRESOLVED |
| S1 | 4 fixed phrases, geometric repeats, first-order phrase chain | 12 of 12 | **2 of 12** | 10 FINITE_STATE_SUFFICES, 2 WITHIN_BOUT_EXCESS |
| S3 | 3 bout types (6 syllables each), type persists with p 0.8 | 12 of 12 | 12 of 12 | 12 CROSS_BOUT_ORDER |
| S4 | Lin-Tegmark recursive bouts, 32 syllables (positive control) | **1 of 12** | 12 of 12 | 11 WITHIN_BOUT_EXCESS, 1 CROSS_BOUT_ORDER |

Three things the self-check says about the method, beyond "not calibrated":

1. **The S0 false alarms are an artefact of the EXCEEDS rule, not of the copies.** In those three
   worlds the real curve does not fire and its gap is tiny (0.012, -2.49, -2.34), yet it "exceeds"
   the copies because the copies' gaps are lower still (38 of 40 below 0.012 in S0 world 0; 39
   of 40 below -2.49 and -2.34 in worlds 4 and 11). With almost no positive signal the stage-1 fit
   keeps only a few points and the composite loses to the exponential by a near-constant amount,
   which is why the real S0 curves themselves sit at -4.6 to -5.1 in 9 of 12 worlds. The
   registered rule compares gaps only; it never asks whether the real curve fired. Requiring the
   real strong verdict before EXCEEDS would remove all three (and change nothing for the real
   starling, which fires).
2. **The S1 false alarms are real.** Both worlds fire, k was chosen at 2-3, and the copies fire
   100 of 100 but with gaps below the real one (57.3 and 83.8; p 0.073, two copies above). A
   phrase machine with geometric repeats is not perfectly copied by a k-gram of order 3 fitted to
   ~1,300 bouts. With 12 worlds the 12.5% line allows one such world; there were two.
3. **The positive control does not fire the verdict.** Recursive 32-syllable bouts fire the
   composite verdict in 1 of 12 worlds at this corpus size (1,283 bouts), as in stages 8, 8B and
   11. They are "detected" only because their gap (1.6 to 44.7) beats copies whose gaps lie below
   it in at least 39 of 40 (p 0.024 in 11 worlds, 0.049 in one), the same degenerate comparison
   as in S0. The registered power, 12 of 12, is therefore not
   a power to call hierarchy; it is a power to notice that a k-gram copy of a recursive sequence
   has even less long-range signal than the recursive sequence, which itself has too little to
   fire the test.

The S3 worlds are the most informative: a finite-state song with three bout types, no hierarchy
and no memory beyond two syllables inside a bout gives gaps of 152 to 262 (mean 214), the same
size as the real starling's 198, and beats every one of its own independent-bout copies. The
verdict then "locates" the excess between bouts (CROSS_BOUT_ORDER) because shuffling bouts breaks
the type persistence. The real starling's excess survives bout shuffling in the primary arm,
which is what a per-bout state WITHOUT persistence would do: each bout drawn from one of several
bout types, each bout type its own short chain. Such a state is exactly what the independent
k-gram copies cannot hold (one model per bird) and what the within-day shuffled baseline cannot
cancel (the sequence unit here is the day, not the bout, so THEORY-10C's Proposition 1 does not
apply at bout level). That is the registered next test (AMENDMENT-7B).

## Forecasts (Brier 0.1706, hand-recomputed: squared errors 0.0225, 0.36, 0.4225, 0.16, 0.16, 0.16, 0.04, 0.04)

| id | event | p | outcome |
|---|---|---|---|
| C1 | composite fires on the real primary curve | 0.85 | yes |
| C2 | k >= 3 chosen for 3 of 4 birds | 0.60 | no (2 of 4) |
| C3 | self-check calibrates T7c | 0.65 | no |
| C4 | at least half of bout-order permutations still fire | 0.60 | yes (100 of 100) |
| C5 | primary grade FINITE_STATE_SUFFICES | 0.40 | no |
| C6 | primary and k-means final grades agree | 0.60 | yes (both uncalibrated) |
| C7 | S4 power >= 0.5 | 0.80 | yes (12 of 12, but see above) |
| C8 | S3 EXCEEDS >= 0.5 | 0.80 | yes (12 of 12) |

## What is and is not claimed

- Claimed: on four starlings, the composite verdict fires strongly, and per-bird k-gram copies
  (memory up to 8 syllables, independent bouts) do not reproduce its size under either labelling.
  This is the first per-bird-fitted test of the verdict on starling song that we know of
  (searched again 2026-12-08: Sainburg et al. 2019 compared with published chains and shuffles;
  Gentner and Hulse 1998 fitted second-order chains of song types but not this verdict; no
  surrogate test by others found).
- Not claimed: hierarchy, or structure beyond finite state. The registered self-check is not
  calibrated; S3 shows that a finite-state bout-type state gives gaps of the real size; the
  positive control does not fire. The labels are ours (the 2019 labels were never released),
  with 8-30% of syllables in a noise symbol in the primary arm.
- Limits: four of fourteen birds, one lab, 30 s splitting of long files, one copy family.

## Next (AMENDMENT-7B, registered in this commit, before any 7B code ran)

Reuse the cached starling features. Add bouts-as-sequences scoring (cancels bout composition
exactly), within-bout shuffles that keep every bout in place, and bout-level mixtures of k-gram
chains (one hidden state per bout), with self-check worlds built to fire and an EXCEEDS rule that
first requires the real verdict to fire.
