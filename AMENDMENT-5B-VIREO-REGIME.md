# AMENDMENT 5B: Cassin's vireo against a hidden-regime finite-state null

MV2, Munim, Inc. (mv2@munimtech.com). Registered 2026-12-02 by AI agents working in MV2's name,
BEFORE any stage-5B model was fitted to vireo song and before any stage-5B code was run on any
data, real or synthetic. No human expert has reviewed it. Code Apache-2.0; text CC BY 4.0.
What we had seen when writing it: the stage-5 outputs graded in
[READING-STAGE5.md](READING-STAGE5.md) (the real-data numbers and the partial self-check log).

## Why a stage 5B

Stage 5 (grade UNRESOLVED_UNCALIBRATED) found that the composite MI-decay verdict fires on Cassin's
vireo song (gap 98.33) and that per-bird k-gram copies of the same birds reach it in none of 100
surrogate datasets (95th percentile 40.18, p_upper 1/101). But its self-check said EXCEEDS on 2 of
9 worlds made by a 10-state hidden Markov model (S1#2, S1#6). So "beats the k-gram copies" may still
be finite-state structure with a hidden state, such as a slow switch between phrase-type sets
within a bout. Bout order is not involved (stage 5 T5b: p_order 0.2376).

Stage 5B asks the sharper question: **does vireo song beat a finite-state null that has both the
bird's own short-range syntax and hidden regimes, fitted to each bird?** If yes, and the null is
calibrated on the same synthetic worlds that fooled stage 5, the vireo curve carries within-bout
structure that neither class of finite-state model fitted at this data size reproduces. If no,
the vireo verdict joins Bengalese finch (stage 4) and house finch (stage 2B) as something
finite-state copies of the same birds already produce.

## The null (binding; vireo_s5b.py)

Per bird, with the bird's own phrase types and END as outcomes:

- **k-gram part:** the registered stage-4 KGram (Witten-Bell, START padding, END outcome), with k
  chosen by the registered `choose_k` (k 1 to 8, 5-fold held-out log-likelihood). This is the same
  k as stage 5.
- **Regime part:** a hidden chain \(s_t\) over H states (initial distribution, transition matrix),
  and per state a mixing weight \(\lambda_s\) and an emission distribution \(E_s\). Each phrase
  (or END) is drawn from \(\lambda_s \, KG(\cdot \mid \text{last } k) + (1-\lambda_s) E_s\); then
  the regime moves. H = 0 means the k-gram alone (the stage-5 null). The state of the whole
  process is (regime, last k phrases), so it is finite-state.
- **Fitting:** EM (Baum-Welch with scaling, all bouts of a bird batched), one random start
  (init: uniform initial distribution, transitions 0.8 identity + 0.2 Dirichlet(1) rows, emissions
  the training unigram times Gamma(1) noise, \(\lambda\) = 0.5), at most 40 iterations, stopping
  when the gain is below 1e-4 nats per token; pseudo-counts 0.1 per emission cell, 0.01 per
  transition and initial cell; \(\lambda\) kept in [0.001, 0.999].
- **H** is chosen per bird from {0, 2, 4, 8, 16} by 5-fold held-out log-likelihood (bout i in fold
  i mod 5; the k-gram of each fold is refitted on that fold's training bouts with the chosen k);
  ties go to the smaller H. The final model is refitted on all of the bird's bouts.
- **Surrogates:** as in stage 5, every bout drawn independently from its bird's model, real
  number of bouts per bird-day, bout length capped at twice the bird's longest bout, empty bouts
  redrawn.

## Tests (binding)

All curve, fit and grading code is the registered stage-4 code (`bf_stage4.py`, blob
0a58a89e4f7b7c4ceb327d12b71ac0dd65f8ae4e, with `mi_decay.py` blob
83d578e3d03d130ac31f5cb4da5b3eb9bb077659); the loader is stage 5A's, unchanged.

- **T5a again:** the real pooled curve, computed with the first draw of the seed-20261124
  generator exactly as in stage 5. It must reproduce the stage-5 gap (98.33396063646899 within
  1e-6); the data must match stage 5 (57,626 phrases, 14 birds, 131 types, S1 Table sha256 as
  logged, bird-day grouping), else LOADER_STOP.
- **T5Bc hidden-regime null:** 100 surrogate datasets, graded by `bf_stage4.grade_null`:
  EXCEEDS_FINITE_STATE if the real gap is above the surrogates' 95th percentile;
  FINITE_STATE_SUFFICES if the surrogates fire in at least 50% and the real gap is below it; else
  UNRESOLVED (also with fewer than 20 finite gaps).
- **Self-check on the same worlds as stage 5:** S0 (in the k-gram class), S1 (10-state hidden
  Markov model) and S4 (Lin-Tegmark recursive bouts, positive control); 12 worlds each, generated
  by `vireo_stage5.synth_vireo` with generator [20261124, 5, kind index, world], which are exactly
  stage 5's worlds; 40 surrogates per world. S3 (cross-bout persistence) is dropped because the
  real data showed no bout-order effect. **T5Bc is calibrated** if it says EXCEEDS in at most
  12.5% of S0 worlds and of S1 worlds (at most 1 of 12 each). S4 gives the power.

**Final grade:** UNRESOLVED_UNCALIBRATED if not calibrated; FINITE_STATE_SUFFICES;
EXCEEDS_REGIME_FINITE_STATE (T5Bc EXCEEDS; within bouts, given stage 5's T5b); else UNRESOLVED.
UNRESOLVED_MISSING_OUTPUT if a job's output is missing (a self-check that already has 2 EXCEEDS in
S0 or S1 grades as uncalibrated even if incomplete). Each self-check job writes its file after every
world, so a stopped job still leaves its finished worlds.

## Predictions (priors, graded with the Brier score)

| id | prediction | prior |
|---|---|---|
| R1 | H of at least 2 is chosen for at least half of the 14 birds | 0.60 |
| R2 | the real gap reproduces stage 5's within 1e-6 | 0.90 |
| R3 | the self-check calibrates T5Bc | 0.55 |
| R4 | final grade FINITE_STATE_SUFFICES | 0.40 |
| R5 | final grade EXCEEDS_REGIME_FINITE_STATE | 0.35 |
| R6 | S4 power (T5Bc EXCEEDS rate) at least 0.5 | 0.50 |
| R7 | the hidden-regime surrogates give the composite verdict in at least 50% of datasets | 0.45 |
| R8 | T5Bc does not say EXCEEDS on S1#2 or S1#6 | 0.60 |

## Code and jobs

`vireo_s5b.py` (model, EM, sampler, real run, self-check, grade), `test_vireo_s5b.py` (forward,
backward and pair posteriors checked against brute-force enumeration of all hidden paths; the
lambda = 1 case equals the k-gram; EM, sampler, model choice and grade logic), `gate_s5b.py`
(refuses to run until these four files are public and identical, fetches `vireo_stage5.py`,
`get_deps.py` and `vireo_s5a.py` and checks them against the hashes stage 5A logged, then runs
`get_deps`). Four jobs, each gate then unit tests then one task, seed 20261124:
`birdsong-vireo5b-real-v1` (real data, 100 surrogates), `birdsong-vireo5b-s0-v1`,
`birdsong-vireo5b-s1-v1` and `birdsong-vireo5b-s4-v1` (12 worlds, 40 surrogates). Outputs:
load_report5b.json, stage5b_results.json, selfcheck5b_S0/S1/S4.json, gate5b.json; the grade is
`python vireo_s5b.py grade --in-dir DIR` on the four outputs together.

## Known limits

One random EM start per fit, so a model can land in a poor local optimum; this makes the null
weaker, not stronger, and the self-check measures the effect. H at most 16 and k at most 8 bound
the null; a real EXCEEDS would say "beyond these finite-state models at this data size", not
"beyond all finite-state models". Order within a bird-day is recording-number order. A real
EXCEEDS could still come from slow drift in song across days that a per-bird model pooled over
days does not copy, as Hedley (2016) noted; bout-level drift inside a day is what the regimes are
for.

## Prior work (searched 2026-12-02)

Web searches on Cassin's vireo syntax with hidden Markov models and mutual information, and on
re-analyses of Sainburg et al. (2019) with finite-state or hidden-Markov surrogates, found no
published test of the vireo MI-decay verdict against fitted finite-state surrogates other than our
own stage 5. Closest: Hedley 2016 (PLoS ONE 11:e0150822; Markov order and time homogeneity of
vireo syntax), Katahira et al. 2011 (hidden Markov models of Bengalese finch syntax), Markowitz et
al. 2013 (PLoS Comput Biol; long-range order in canary song, noting that higher-order chains have
hidden-Markov forms), Morita et al. 2021 (PLoS Comput Biol 17:e1009707; context length in
Bengalese finch song) and Nakaishi et al. 2026 (TACL; arXiv 2505.04984; power laws without
hierarchy in language).
