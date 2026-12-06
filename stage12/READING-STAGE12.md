# Reading of stage 12: the California thrasher against its own finite-state copies

MV2, Munim, Inc. (mv2@munimtech.com). Graded 2026-12-06 by AI agents working in MV2's name,
against [REGISTRATION-STAGE12-THRASHER.md](REGISTRATION-STAGE12-THRASHER.md) (filed 2026-12-02,
before any thrasher phrase sequence was loaded). No human expert has checked this reading.
Text CC BY 4.0; code Apache-2.0.

## Registered grade: UNRESOLVED_UNCALIBRATED

Job thrasher-s12-real-v1 ran the registered code unchanged (Tango, 2026-12-06 08:28-08:42 UTC;
gate `public_ok`, stage 5B pinned at a404fca and the probe at 6d09a2b; 18 stage-12 and 14 stage-5B
unit tests passed). The loader passed every gate: 11 birds, 34 bird-months, 79 tracks, 12,001
phrases, 654 phrase types, all from the Cath_2012SMM key (label_ok share 99.98%).

| test | result |
|---|---|
| T12a composite verdict on the real curve | fires (strong); AICc gap exp - composite 235.67 |
| T12b track order permuted within each bird-month (100) | all 100 fire; p95 gap 296.94; p_upper 0.990 |
| T12c per-bird k-gram copies (100) | 98 fire; p95 gap 86.76; real above all 100, p_upper 0.0099 -> EXCEEDS_FINITE_STATE |
| T12d per-bird hidden-regime x k-gram copies (100) | 94 fire; p95 gap 89.35, max 116.37; real 236.36 -> EXCEEDS_FINITE_STATE |
| LOBO (each bird left out) | fires in 11 of 11; gaps 225.7-287.9 |

T12d said EXCEEDS, so the registered ladder asks whether its null is calibrated. It is not: the
false-EXCEEDS shares are S5 (thrasher-like theme worlds) 12/12 and stage 5B's S1 3/12, both over
the 1/12 limit (S0 1/12 is within it). By the rule we registered, the grade is
**UNRESOLVED_UNCALIBRATED**. This was foreseen in [PROBE12-RESULT.md](PROBE12-RESULT.md) before
the real data were loaded: after S5, the only clean outcomes left were NO_COMPOSITE_SIGNAL or
FINITE_STATE_SUFFICES, and neither happened.

## Forecasts (Brier)

| id | forecast | p | outcome | (p - o)^2 |
|---|---|---|---|---|
| P1 | T12a fires | 0.75 | true | 0.0625 |
| P2 | T12c EXCEEDS | 0.60 | true | 0.16 |
| P3 | T12d FINITE_STATE_SUFFICES | 0.35 | false | 0.1225 |
| P4 | T12d EXCEEDS | 0.35 | true | 0.4225 |
| P5 | T12d calibrated | 0.45 | false | 0.2025 |
| P6 | k-gram null EXCEEDS on >= 3 of 12 S5 worlds | 0.65 | true (12) | 0.1225 |
| P7 | H >= 2 chosen in at least half the birds | 0.70 | true (H = 16 in 11 of 11) | 0.09 |
| P8 | T12b p_upper <= 0.05 | 0.30 | false (0.990) | 0.09 |
| P9 | T12a fires with any one bird left out | 0.60 | true (11 of 11) | 0.16 |
| P10 | final grade FINITE_STATE_SUFFICES | 0.35 | false | 0.1225 |

Sum 1.555 over 10: **Brier 0.1555**. The costly miss is P4 again: we underrated how far the
composite verdict sits beyond fitted copies.

## Unregistered readings (descriptive only; they change no grade)

1. **The real gap is the size theme-switching finite-state song produces.** The S5 self-check
   worlds (finite-state song with hidden overlapping themes, no hierarchy) gave gaps of 202-240 at
   switch rate 1/50 and 280-299 at 1/100. The real thrasher's 235.7 sits inside that range. Beating
   the fitted copies by a factor of 2.6 is therefore no evidence beyond themes.
2. **The hidden-regime copies did not learn regimes.** In every bird, all 16 regimes have mixing
   weight lam = 0.999 (lam = 1 is the plain k-gram), and the held-out gain from H = 0 to H = 16 is
   only 2.5-15.5 nats on 2,600-8,800-nat totals. The T12d copies are k-gram copies in practice (T12c
   p95 86.8 vs T12d p95 89.4). With 654 phrase types and 600-2,600 phrases per bird, one EM start
   cannot find themes. This is the same failure S5 showed in simulation (READING-THEORY12.md).
3. **Shuffling the order of recordings made the verdict stronger.** In 99 of 100 permutations of
   track order within a bird-month the gap was at least the real one (p95 296.9 vs 235.7). Natural
   order (neighbouring recordings sound alike) gives a smoother, more exponential slow decay than
   abrupt changes at every recording boundary.
4. **A lead, not a finding: the slow length equals the recording length.** The fitted slow
   exponential has length 1/0.006566 = 152 phrases. The mean track holds 12,001 / 79 = 151.9
   phrases. Our loader joins all tracks of a bird in a calendar month into one sequence, and the
   registered baseline shuffles phrases inside that whole sequence. By THEORY-10C Proposition 1,
   that baseline is blind to composition only at the level of the whole sequence; differences in
   phrase content between the recordings inside it stay visible and would add a slow component
   whose length is set by how long recordings are. Stage 12B (registered next, before any track-level
   statistic was computed) tests this directly: tracks as sequences, and copies with the phrase
   order shuffled inside every recording.

## What it means

The thrasher fires the 2019 composite verdict robustly (every bird left out, every track order)
and beats both families of fitted finite-state copies by a wide margin. But our own check showed
that theme-switching song with no hierarchy does the same, and our hidden-regime copies cannot
learn themes from data this size, so the comparison cannot separate themes from hierarchy. The
honest result is a robust signal with no calibrated reading. Stage 12B asks a narrower question
that has an exact answer: how much of the signal survives when only order inside a recording can
count.

## Files

results/stage12/: stage12_results.json, load_report12.json, gate12.json (job output, unchanged),
grade12.json (this grade, by hand).
