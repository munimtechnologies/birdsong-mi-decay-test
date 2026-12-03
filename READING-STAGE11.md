# Reading of stage 11: the hierarchy verdict on finite-state chains as corpora grow

MV2 of Munim, Inc. (mv2@munimtech.com). Graded 2026-12-03 against AMENDMENT-11-SIZE-CALIBRATION.md
(registered 2026-12-01, before any stage-11 world was simulated). Made with AI agents working in
MV2's name; not checked by a human expert. Text CC BY 4.0, code Apache-2.0.

## Run

Job `birdsong-mi-size11-v1` (MV2-Compete, python 3.12.15, numpy 2.1.3, scipy 1.14.1, seed 20261201),
2026-12-03 11:12-12:05Z. `gate11.py` confirmed that the amendment, stage11.py, test_stage11.py and
gate11.py run were byte-identical to the copies on GitHub and that mi_decay.py was the pinned stage-1
file (commit f02fac1, sha256 12068ae4...3fab8). All 12 unit tests passed before the run. 280 worlds
were written (20 per kind at 30, 90 and 300 sequences; 10 per kind at 900). Every size was complete,
so L = 900 sequences (about 3.6 million symbols per world).

Files: results/stage11/gate11.json, stage11_meta.json, stage11_worlds.jsonl (one line per world,
with AICc, weights, fitted parameters and the full MI-minus-baseline curve), stage11_grade.json.

## Headline: SIZE_STABLE

The published verdict (composite best with AICc weight > 0.999) fired on finite-state chains no
more often in big corpora than in small ones.

| kind | 30 seq (~120k) | 90 seq (~360k) | 300 seq (~1.2M) | 900 seq (~3.6M) | class |
|---|---|---|---|---|---|
| M2 two-state chain (primary) | 2/20 | 2/20 | 0/20 | 0/10 | STABLE |
| W0 12-state chain (primary) | 0/20 | 0/20 | 0/20 | 0/10 | STABLE |
| W1 two-timescale chain | 2/20 | 1/20 | 0/20 | 1/10 | STABLE |
| W5 recursive grammar (positive control) | 0/20 | 2/20 | 4/20 | 2/10 | MIXED |

Checked by hand against the registered rules: M2's rates (0.10, 0.10, 0, 0) and W0's (all 0) are
all <= 0.10, so both are STABLE and the headline is SIZE_STABLE. W1 (0.10, 0.05, 0, 0.10) is STABLE.
W5 (0, 0.10, 0.20, 0.20) is neither <= 0.10 everywhere nor >= 0.5 at L, so MIXED. No critical size.

Median gap (AICc exponential minus AICc composite; positive favours the composite):

| kind | 30 | 90 | 300 | 900 |
|---|---|---|---|---|
| M2 | -4.17 | -4.50 | -4.56 | -5.03 |
| W0 | -4.40 | -4.43 | -2.94 | -3.88 |
| W1 | -0.83 | 0.28 | -1.37 | 4.87 |
| W5 | 15.68 | 45.64 | 138.58 | 96.63 |

Pure power law best on W5: 45%, 55%, 55%, 40% of worlds. Composite best (any weight) on W5: 45%,
35%, 45%, 50%.

## Forecasts (Brier 0.1735 over 10)

F1 inflates (0.35): no. F2 stable (0.35): yes. F3 W0 >= 0.5 (0.30): no. F4 M2 >= 0.5 (0.20): no.
F5 W1 >= 0.5 (0.45): no. F6 W5 >= 0.5 (0.20): no. F7 W5 power law best >= 50% at L (0.65): no
(40%). F8 W0 median gap rises (0.65): yes (-4.40 to -3.88). F9 W0 <= 0.15 at 30 (0.85): yes (0/20).
F10 M2 median gap rises (0.50): no (-4.17 to -5.03). Recomputed by hand: 1.735 / 10 = 0.1735.
MV2 split his prior evenly between inflation and stability; the stable answer was the one that came.

## What it means

1. **Corpus size alone does not make the verdict fire on Markov chains.** On first-order chains
   with 2 or 12 states the false-alarm rate stayed at or below 10% from about 120,000 to 3.6 million
   symbols, and was 0 of 30 at the two largest sizes for both. The gap on plain chains does not
   drift toward the composite as the curve is measured more precisely. This was the worry that
   motivated the stage (a systematic misfit of one exponential becoming decisive with more data);
   it did not happen.
2. **This strengthens the reading of the speech stages.** Read English fired in 4 of 5 samples at
   1,000,000 phones (stage 6B), while these finite-state chains fired in 0 of 40 (M2 and W0) at
   about 1.2 million symbols. Together with stage 6C (per-speaker phone Markov chains, 0 of 120)
   and 6E (the verdict disappears when words are shuffled inside each utterance), the English
   firing is not a sample-size artefact of the verdict.
3. **The verdict is also a weak detector of real hierarchy.** On the Lin-Tegmark recursive grammar
   it fired in at most 4 of 20 worlds at any size. In 40-55% of worlds the pure power law (without
   an exponential part) beat the composite; where the composite was best, its weight often fell
   short of 0.999; and in some worlds the grammar's MI is nearly flat beyond distance 3. A missing verdict on a corpus is therefore weak evidence
   against hierarchy at any size, and a positive verdict still needs size-matched finite-state copies
   of the same source (stages 4, 6C, 10, 10B), because long-memory finite-state sources can fire it
   (stage 8B).

## Prior work (checked 2026-12-03)

Howard-Spink et al. 2024 (PeerJ 12:e18484, chimpanzee nut cracking) estimated the false-positive
rate of power-law-containing fits from 500 simulated Markov sequences of one length (1,000
elements). Stage 1 of this study did the same at one size. Lin and Tegmark 2017 prove exponential
bounds for Markov chains but do not study finite-sample model selection. Takahashi and Tanaka-Ishii
(arXiv 1707.04848) discuss estimation floors on text. We found no calibration of the composite
verdict against corpus size on finite-state sources.

## Limits

Simulated sources of our own design; four kinds; 10-20 worlds per cell (0 of 10 has a 95% upper
bound near 31%); equal-length sequences; one estimator and the pinned fitting code, not Sainburg et
al.'s original code or the 2024 Bayesian form. Higher-order or hidden-state chains were not part of
this stage.
