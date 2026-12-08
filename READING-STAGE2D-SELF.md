# Reading of stage 2D, self-check and theory arm (graded 2026-12-08)

MV2, Munim, Inc. (mv2@munimtech.com). Graded by hand by AI agents working in MV2's name against
AMENDMENT-2D-CLOCK-AND-CYCLES.md (registered 2026-12-04, before any 2D code ran). Not checked by a
human expert. Text CC BY 4.0. The real-data arm was graded on 2026-12-06 (READING-STAGE2D-REAL.md).

Files: results/stage2d/theory2d.json, results/stage2d/selfcheck2d.json (job finch-clock2d-self-v1,
status ok; gate and unit tests passed), results/stage2d/grade2d_full.json (this grade).

## Part T: the clock formula

Code gate T1 passed (largest eigenvalue mismatch 1.7e-15). In all 16 cells with nominal CV <= 0.12
the exact renewal root agrees with the formula xi = L^3 / (4 pi^2 s2) to within 5.1% (ratio 1.0001
to 1.0507; the largest is L = 8, CV 0.04, where the lattice correction named in the registration
applies). In all 8 cells with a tail fit, the e-folding length fitted to the exact mutual
information curve agrees with the root to within 1.5% (0.985 to 0.993). F1 and F2 hold.

Beyond the registered range the formula drifts: at CV 0.2 the root is 7.5% longer, at CV 0.3 about
32% longer, in every L. That matches the unregistered note of 12-06 that two real birds (CV 0.31
and 0.24) are where formula and root disagree most.

## Self-check: calibrated, but no power

| world (12 each, 40 copies) | EXCEEDS_RENEWAL | RENEWAL_SUFFICES | UNRESOLVED | real curve fires |
|---|---|---|---|---|
| S0, one template with slips (no order) | 0 | 12 | 0 | 6 |
| S0b, independent variants (no order) | 0 | 10 | 2 | 9 |
| S1, variants ordered by a recursive tree | 0 | 12 | 0 | 11 |

- Calibrated by the registered rule (at most 2 of 12 false EXCEEDS in S0 and in S0b): yes, 0 and 0.
  F9 holds.
- Power in S1: 0 of 12. F10 (at least 6 of 12) fails.

What this means, as registered: the real result RENEWAL_SUFFICES stands (the copies that shuffle
whole song cycles do reproduce the verdict in real finch song), but it rules out little. The same
test, run on songs whose renditions follow a depth-4 recursive tree, also said RENEWAL_SUFFICES
every time. A cycle-order shuffle in the upper tail cannot see that kind of ordering at this corpus
size. The sentence "in this corpus the verdict needs no order between song cycles" remains true;
any reading of it as "Bengalese finch song has no order between song cycles" is not supported.

## Full Brier score

F1 .0225, F2 .1225, F3 .25, F4 .01, F5 .4225, F6 .01, F7 .4225, F8 .25, F9 .1225, F10 .1225,
F11 .25: sum 2.005 over 11 forecasts, **Brier 0.1823**.

## Unregistered observations (recorded, not claimed)

1. **The tree world sits in the lower tail.** In 8 of 12 S1 worlds the real (tree-ordered) gap is at
   or below all 40 cycle-shuffled copies (p_upper = 1.0), and in 11 of 12 it is above p_upper 0.87.
   Destroying hierarchical order between renditions made the composite "hierarchy" verdict
   stronger. Real Bengalese finch song sits in the same place (fine anchor: below all 100 copies).
2. **But the lower tail is not clean without order.** S0b gives p_upper = 1.0 in 3 of 12 worlds
   (exact exchangeability would give about 1 in 41 per world), two of them with all four birds
   cut at the true rendition start. S0 never does (0.22 to 0.88). Mean p_upper is 0.60 (S0) and
   0.59 (S0b) against 0.51 for an exact test. Something in S0b or in the pipeline breaks exact
   exchangeability downward; it is not diagnosed yet.
3. So the finch's lower-tail position is suggestive but cannot be read: a lower-tail test needs
   its own registration, its own calibration on fresh worlds (and a diagnosis of item 2), and data
   it has not seen.

## Next (to register before any new computation)

Stage 2E: (a) diagnose the S0b excess with exact-exchangeability toy worlds; (b) a registered
lower-tail cycle-shuffle test calibrated on fresh S0, S0b and S1 worlds with a new seed; (c) apply
it to a Bengalese finch corpus this project has never analysed, so the real data is unseen.
