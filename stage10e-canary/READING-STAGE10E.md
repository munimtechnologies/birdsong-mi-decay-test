# Reading of stage 10E (canary: deep-memory and section-switching copies)

Graded 2026-12-14 by AI agents working in MV2's name (MV2, Munim, Inc.). No human expert has checked
this yet. Licence: text CC BY 4.0; code Apache-2.0.

## What was registered
AMENDMENT-10E-CANARY-SECTIONS.md (registered before any 10E code existed; code landed at 6fd2b2e,
2026-12-10). Stage 10D had left two finite-state explanations of the canary's composite
"hierarchy" verdict untested: phrase rules reaching more than seven phrases back, and songs made of
sections, each with its own phrase chain. 10E fitted three copy families to the three Cohen et al.
canaries (llb3, llb11, llb16; 6,138 songs, 924,514 syllables) and made 39 whole-corpus copies each:

- **E15**: the stage-10B variable-order phrase chain with maximum order 15 (was 7).
- **MS4 / MS8**: Markov-switching phrase chains with 4 or 8 hidden section states, fitted by EM
  (5 restarts, additive smoothing 0.01, at most 60 iterations).

p = (1 + copies with gap >= observed) / (1 + n). A family matches the real song if at least half its
copies fire and p > 0.05; the real song exceeds it if p <= 0.05. Self-check: worlds generated from the
fitted E15 and MS8 makers until 6 fire or 24 are spent; informative with >= 4 firing worlds.

## Runs
Both runs ran on the Dell in sealed CPU containers (numpy 2.1.3, scipy 1.14.1), code fetched from
main at c1222634, unit tests passed first. Real: 2026-12-13 06:30-07:10Z. Self: 07:21-07:29Z.
Raw outputs: results/stage10e/stage10e_real.json, results/stage10e/stage10e_self.json and their fetch
manifests. The Inspiron copies of both runs (started 2026-12-12) are a replicate still to be compared.

## Grade (by hand, applying grade_results() of stage10e.py)
- Observed gap 100.3569 (registered 100.357): reproduces.
- E15: 0 of 39 fire, largest copy gap 0.96, p 0.025. MS4: 0 of 39, largest -2.22, p 0.025.
  MS8: 0 of 39, largest -2.08, p 0.025. No family matches; all three are exceeded.
- Self-check: W-E15 0 of 24 candidate worlds fire (largest world gap -0.27); W-MS8 0 of 24
  (largest -2.05). Both NOT_INFORMATIVE, so SELF_NOT_INFORMATIVE.
- **Headline: EXCEEDS_SECTION_CHAINS_UNCHECKED.**

| Forecast | Prob | Outcome | Sq. error |
|---|---|---|---|
| X1 observed gap within 0.01 | 0.95 | true | 0.0025 |
| X2 E15 fires in half | 0.15 | false | 0.0225 |
| X3 MS8 fires in half | 0.25 | false | 0.0625 |
| X4 MS4 fires in half | 0.15 | false | 0.0225 |
| X5 headline EXCEEDS_SECTION_CHAINS | 0.60 | true | 0.16 |
| X6 6 of 24 MS8 candidates fire | 0.35 | false | 0.1225 |
| X7 self-check passes | 0.60 | ungraded | - |

Brier 0.3925 / 6 = **0.0654** (best of the project so far).

## Where the copies fall short
Mean signal above the shuffle baseline (bits) at distance 70: real 0.1549, E15 0.0705, MS8 0.0394,
MS4 0.0362. No copy kept a positive signal beyond distance 90 (E15), 80 (MS4) or 82 (MS8); the
real song stays positive at all 100 distances. At distances 1-10 every family is within ~0.1 bit of the
real curve, so the copies get short-range syntax right and lose the long tail.

E15 really used its extra memory: the share of positions predicted from more than 7 phrases back
was 0.06 (llb3), 0.29 (llb11) and 0.18 (llb16). It still fell short.

## What it means
- Across all canary stages (0 of 390 through 10D, 0 of 117 here), 0 of 507 finite-state copies of these canaries (phrase chains up to order
  15, song clocks, reversed chains, 4- and 8-section switching chains) fired the verdict; the real
  gap is 100.36. Canary song carries long-range order that none of these families reproduces.
- This is **not** evidence of hierarchy. The self-check could not be graded because worlds generated
  from these makers never fire: the families simply do not produce composite-shaped curves, so the
  test of "does a firing finite-state song get called exceptional by its own copies" has no material
  here. A finite-state song that does fire (stage 2C slips; stage 10D clock worlds, gaps up to 22.4)
  exists, but none built from these birds' fitted chains reaches the canary's value.
- SEED-1 lesson applied: the canary gap is one shuffle draw. The starling gap moved ~24 AICc with
  the shuffle seed; even a move of that size leaves 100.36 far above every copy (max 0.96).

## Limits
Three birds from one laboratory. All six EM fits stopped at the 60-iteration cap without meeting
the tolerance (best of 5 restarts used), so better section models may exist. Copies were fitted to
all songs (no held-out songs). The grade was computed by hand from the registered rules. The
Inspiron replicate has not been compared yet.

## Next
1. Compare the Inspiron replicate with these numbers.
2. A family that fires by construction and is fitted to canary: e.g. section chains with
   heavy-tailed section durations (renewal sections), registered with a simulated positive control
   first (lesson: designed positive controls fail half the time unless simulated).
