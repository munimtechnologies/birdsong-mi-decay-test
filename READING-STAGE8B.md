# READING-STAGE8B: a winning power law marks long memory, not hierarchy

MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; not yet checked
by a human expert. Licence: CC BY 4.0 (text), Apache-2.0 (code).

Graded 2026-11-29 from the raw outputs of the registered job (AMENDMENT-8B-STAGE8B.md, code
stage8b.py and grade8b.py, checked against GitHub by gate8b.py before it ran). Run birdsong-stage8b-v2
on MV2's own Inspiron machine, 2026-11-29 04:59Z to 09:45Z, seed 20261128, 1,100 simulated worlds.
(The first attempt, v1, hit its time limit after five kinds and wrote no results; v2 reran the same
registered code from the start.) Raw files: results/stage8b/stage8b.json, stage8b_worlds.json,
stage8b_curves.json, gate8b.json. Every number below is re-derived from the per-world records by
test_reading_stage8b.py.

## Question

Stage 8 graded MIXED: the pure-power-law criterion C8 (the power law has the lowest AICc of the
exponential, power-law and composite fits) fired in most recursive worlds and almost no finite-state
ones, but pooled finite-state birds fired at 0.06, just over the 0.05 limit. Stage 8B, a post-hoc
follow-up registered before any simulation, asked three things: is the pooled-bird false-alarm rate
really at most 0.05; does C8 also fire on long memory without hierarchy; and does a reachable stricter
criterion, C8R (C8 plus AICc(exponential) - AICc(power law) of at least 10), keep its power?

## Headline

- **C8: NOT_SPECIFIC.** High-order finite-state Markov worlds (F6) fired C8 in 13 of 100, exact 95%
  interval 0.071 to 0.212, entirely above the 0.05 limit.
- **C8R: CALIBRATED_LONG_MEMORY_SIGNATURE.** C8R passed the false-alarm rule on every finite-state
  kind and the detection rule on both recursive kinds, but it also fired on fractional Gaussian noise
  with Hurst exponent 0.7 (long memory, no hierarchy) in 30 of 100 worlds, which meets the registered
  long-memory bar of 0.30 exactly.

So under the registered rules no curve-shape criterion we have tried can be read as a hierarchy
signature. The best of them marks long-range memory, which hierarchy produces but does not require.

## Fire counts

| kind | class | worlds | C8 | C8R | published composite verdict |
|---|---|---|---|---|---|
| F2_pooled_individuals | finite-state | 400 | 15 | 15 | 367 |
| F6_high_order_markov | finite-state | 100 | 13 | 2 | 0 |
| F7_pooled_shared_alphabet | finite-state | 100 | 0 | 0 | 65 |
| L2_fgn_h07 | long memory | 100 | 30 | 30 | 14 |
| L3_fgn_h09 | long memory | 100 | 0 | 0 | 100 |
| L4_shared_alphabet_heavy_bouts | long memory | 100 | 1 | 1 | 93 |
| R1_lin_tegmark_k5_d12 | recursive | 100 | 58 | 48 | 2 |
| R5_pooled_recursive_birds | recursive | 100 | 80 | 80 | 2 |

Exact 95% intervals for the finite-state kinds: C8 F2 0.021 to 0.061, F6 0.071 to 0.212, F7 0.000
to 0.036; C8R F2 0.021 to 0.061, F6 0.002 to 0.070, F7 0.000 to 0.036.

The pooled-bird question (Q1 of stage 8B) is settled: 15 of 400 (0.0375) is under the limit, so
stage 8's 3 of 50 was noise. The criterion failed instead on deep finite memory (F6).

## The published composite verdict, once more

The composite verdict of Sainburg et al. (2019) (composite best with relative probability above
0.999) fired in **432 of 600** finite-state worlds, **207 of 300** long-memory worlds (all 100 of the
H = 0.9 noise worlds) and **4 of 200** recursive worlds. Stage 8 had already found it pointing the
wrong way (146 of 350 finite-state against 39 of 250 recursive); stage 8B adds that it fires on pure
Gaussian long memory every time.

## Forecasts (made before any simulation)

| id | statement | p | outcome |
|---|---|---|---|
| Q1 | F2 pooled individuals fires C8 at rate <= 0.05 over 400 worlds | 0.70 | true |
| Q2 | every finite-state kind passes the C8 false-alarm rule | 0.45 | false |
| Q3 | L2 fGn H 0.7 fires C8 at rate >= 0.30 | 0.75 | true |
| Q4 | L3 fGn H 0.9 fires C8 at rate >= 0.30 | 0.75 | false |
| Q5 | L4 shared-alphabet heavy bouts fires C8 at rate >= 0.30 | 0.35 | false |
| Q6 | R1 fires C8R at rate >= 0.40 | 0.55 | true |
| Q7 | C8 grade is CALIBRATED_HIERARCHY_SIGNATURE | 0.10 | false |
| Q8 | C8 grade is CALIBRATED_LONG_MEMORY_SIGNATURE | 0.35 | false |

Brier **0.1719** over eight forecasts (stage 8: 0.2831). The worst miss was Q4: we expected the
stronger long memory (H = 0.9) to fire the power law more; instead its curve decays so slowly that
the composite wins every time.

## What it means

1. For the real-song stages, a pure-power-law win is at most evidence of long-range memory. It
   is not evidence of hierarchy, and C8 alone is not even specific against deep finite memory.
2. Together with stage 6C (read English exceeds per-speaker finite memory at 1 million phones), the
   coherent reading of this study is: MI-decay curves can show memory beyond short-range syntax when
   there are enough data, but they cannot tell hierarchy apart from other sources of long memory.
3. The published composite verdict remains the weakest criterion tested: it fires most on worlds
   without hierarchy.

## Limits

Simulated worlds of our own design (about 120,000 symbols each); quantized fractional Gaussian noise is a
crude stand-in for vocal sequences; only Lin-Tegmark-type and pooled recursive birds as hierarchy;
100 worlds per kind except F2. The L2 rate equals the long-memory bar exactly, so one world fewer would
have changed the C8R grade to CALIBRATED_HIERARCHY_SIGNATURE; we report the grade as registered. The
job ran on MV2's own machine, not the sealed MV2-Compete container. This work was carried out with AI
agents working in MV2's name, and no human expert has checked it yet.
