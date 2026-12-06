# Reading of stage 2D, real-data arm: the Bengalese finch song clock and shuffled song cycles

Graded by hand on 2026-12-06 against AMENDMENT-2D-CLOCK-AND-CYCLES.md (registered 2026-12-04,
commit c7ac7ff, before any stage-2D code ran). MV2 of Munim, Inc. (mv2@munimtech.com). Made with
AI agents working in MV2's name; no human expert has checked the code, the run or this reading.
Apache-2.0 (code), CC BY 4.0 (text and results).

Job finch-clock2d-real-v1 ran on 2026-12-06 (11:07-11:34 UTC). The code gate matched every
registered file by git blob (gate2d.json: AMENDMENT-2D 22c5b24, stage2d.py 3243bbf,
test_stage2d.py fff9e63, fetch_deps2d.py 6b8eb7b, gate2d.py f3cd623), the unit tests passed, and
the loader gate passed (215,740 syllables, 2,664 bouts, 18 day sequences, all 18 archive md5s equal
to figshare's). Files: results/stage2d/ (gate2d.json, load_report2d.json, measure2d.json,
stage2d_results.json, grade2d_real.json).

The self-check and theory arm (finch-clock2d-self-v1: Part T, worlds S0, S0b, S1) has not returned
yet. Forecasts F1, F2, F9 and F10 are therefore not scored, and the power of the test is unknown.
By the registered rule a real RENEWAL_SUFFICES stands whatever the self-check shows. The S1 rate,
when it comes, limits what that grade can be said to rule out.

## Part M: how steadily each bird keeps its song clock

Clock anchor = the eligible label with the largest xi[1]. Clock memory = xi[4] = L^3 / (4 pi^2 s2[4]).

| Bird | Anchor | Cycle L (syllables) | CV | Clock memory xi (95% CI) | Class |
|---|---|---|---|---|---|
| bl26lb16 | 6 | 20.78 | 0.311 | 5.43 (2.64-12.57) | TOO_FAST |
| gr41rd51 | 28 | 14.28 | 0.241 | 6.22 (4.84-7.89) | TOO_FAST |
| gy6or6 | 51 | 12.17 | 0.081 | 47.26 (39.23-56.36) | IN_WINDOW |
| or60yw70 | 65 | 21.42 | 0.137 | 28.87 (20.24-45.03) | IN_WINDOW |

Headline: **CLOCK_MIXED** (2 birds TOO_FAST, 2 IN_WINDOW; neither class reaches 3 of 4). Two of
the four birds keep time well enough for stage 2C's slip mechanism to act inside the 1-100 window;
two do not.

## Part C: shuffle whole song cycles inside every bout

Each copy keeps every syllable, every cycle's contents, the bird's own clock (the same intervals)
and every bout, day and bird. Only the order of complete cycles inside a bout is random. 100
copies per test; gap = AICc(exponential) - AICc(composite).

| Test | Real gap | Copies that fire | Copies' 95th pct | Copies below real gap | Raw grade |
|---|---|---|---|---|---|
| Pooled, clock anchor (HEADLINE) | 138.55 | 100/100 | 189.36 | 2 | RENEWAL_SUFFICES |
| Pooled, fine anchor | 138.75 | 100/100 | 266.23 | 0 | RENEWAL_SUFFICES |
| bl26lb16 alone | 233.82 | 100/100 | 251.33 | 1 | RENEWAL_SUFFICES |
| gr41rd51 alone | 115.25 | 100/100 | 141.89 | 1 | RENEWAL_SUFFICES |
| gy6or6 alone | -4.20 (does not fire) | 0/100 | -4.05 | - | UNRESOLVED |
| or60yw70 alone | 69.48 | 100/100 | 78.85 | 61 (from p_upper 0.396 = 40/101) | RENEWAL_SUFFICES |

Hand checks: the pooled 95th percentile was recomputed from the 100 listed copy gaps (linear
interpolation between 189.34 and 189.85 gives 189.36). Exactly two pooled clock-anchor copies lie
below the real gap (136.70 and 136.72), so p_upper = 99/101 = 0.980, as the job reports. The
smallest fine-anchor copy gap is 221.07, above the real 138.75.

**Registered grade: RENEWAL_SUFFICES.** In the words registered before the run: the composite
verdict in Bengalese finch song does not need any order between song cycles inside a bout; it is
reproduced by independent renditions on the bird's own clock. Together with stage 4's result
(bout order and per-bird finite-memory copies reproduce it too), no ordering above the single
cycle is needed to produce the verdict in this corpus. As registered: **this does not show that
Bengalese finch song has or lacks hierarchy.** It shows what the verdict does not need.

## Forecasts

| | Forecast | p | Outcome | Squared error |
|---|---|---|---|---|
| F1 | theory: root/formula within 10% in all 16 low-CV cells | 0.85 | pending | - |
| F2 | theory: tail fit within 15% of root | 0.65 | pending | - |
| F3 | headline CLOCK_TOO_FAST | 0.50 | no | 0.25 |
| F4 | headline CLOCK_IN_WINDOW | 0.10 | no | 0.01 |
| F5 | at least one bird IN_WINDOW | 0.35 | yes | 0.4225 |
| F6 | pooled shuffled copies fire in at least 50% | 0.90 | yes | 0.01 |
| F7 | pooled raw grade RENEWAL_SUFFICES | 0.35 | yes | 0.4225 |
| F8 | pooled raw grade EXCEEDS_RENEWAL | 0.50 | no | 0.25 |
| F9 | self-check calibrated | 0.65 | pending | - |
| F10 | S1 power at least 6/12 | 0.35 | pending | - |
| F11 | at least 3 of 4 birds match the pooled grade | 0.50 | yes | 0.25 |

Partial Brier over the 7 scored forecasts: 1.615 / 7 = **0.2307**. My main misses: I expected
real cycle order to add to the verdict (F8 at 0.50, F7 only 0.35), and I expected the birds'
clocks to be sloppier than two of them are (F5 at 0.35).

## Not registered: three things noticed while grading (to be registered before they are read)

1. **Shuffling cycles makes the verdict stronger, not weaker.** In the fine-anchor test the real
   gap is below all 100 copies; in the clock-anchor test below 98 of 100; for two single birds
   below 99 of 100. So the real order of cycles inside bouts pulls the curve toward a single
   exponential. One possible reading is that neighbouring cycles in real song depend on each
   other at short range, and destroying that leaves a sharper two-scale curve. This was not a
   registered direction, so it is not a result. A registered follow-up can test it with a
   lower-tail rule and by comparing the real and shuffled curves distance by distance.
2. **The steadiest clock gives the plainest curve.** gy6or6, whose clock keeps memory for about 47
   syllables (CV 0.08), is the only bird whose own curve does not fire the composite verdict: a
   single exponential wins (weight 0.89). A precise renewal clock gives one long exponential,
   which the composite does not need. That fits renewal theory and does not fit any reading in
   which a steady song clock is what makes the verdict fire. In this corpus the verdict fires in
   the birds whose clocks are sloppy.
3. **The diffusion formula is only a rough guide at the CVs real birds have.** The exact renewal
   root from each anchor's own interval distribution differs from the registered formula by up to
   a factor of 4 (bl26lb16: 5.43 by formula, 22.19 by root; or60yw70: 28.87 vs 17.71). Using the
   root instead of the formula would give IN_WINDOW, TOO_FAST, IN_WINDOW, MARGINAL, still
   CLOCK_MIXED, so the headline does not depend on this choice. Part T (pending) checks the
   formula on clean distributions. Real interval distributions are lumpy (cycles of different
   variants), which the formula ignores.

## Limits

Four birds, one laboratory, hand labels (Nicholson, Queen and Sober, figshare 4805749 v9,
CC BY 4.0). The test is exact only if the anchor cut matches the true rendition boundary; S0b
(pending) measures how much a wrong cut matters. RENEWAL_SUFFICES with unknown power is weaker
evidence than it looks: if S1 power turns out low, this grade rules out little. Day-to-day drift
is pooled into the interval variance. Made with AI agents working in MV2's name; not checked by a
human expert.
