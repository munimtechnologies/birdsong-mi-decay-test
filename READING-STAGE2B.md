# Reading of stage 2B: the house finch composite preference in Youngblood's model form

MV2 of Munim, Inc. (mv2@munimtech.com). Written 2026-12-01 after job `birdsong-mi-form2b-v1`
finished (MV2-Compete, 2026-12-01 12:31Z to 14:09Z, python:3.12, numpy 2.1.3, scipy 1.14.1,
seed 20261130, 100 null curves per arm and level, 16 calibration worlds per kind). Rules and
forecasts: AMENDMENT-2B-STAGE2B-FORM.md, filed 2026-11-30 before any fit in this form was run.
Raw output: results/stage2b/stage2b_results.json; compact numbers: results/stage2b/summary2b.json.
Made with AI agents working in MV2's name; no human expert has checked it yet. Text CC BY 4.0.

## Grade: FORM_NOT_SPECIFIC (deep split 2, form Y, repeat-or-redraw surrogates)

In Youngblood's (2024) model form (raw scale, no intercept, a, b, c, d >= 0, distances 1 to
100), the composite model is the best fit to the authors' own saved house finch curve at all
three clustering levels, as the paper reported, and at deep split 2 it holds 0.9991 of the AICc
weight. But the same form picks the composite on 100 of 100 per-bird repeat-or-redraw song
chains built from the same birds' songs, and every one of those finite-state copies gives a
larger composite advantage than the real song does. The composite preference is what
finite-state song of these birds produces in this form; it does not single out the real song.

The loader's hard check C0 passed again: the recomputed raw curves match the authors' saved
curves to 7.3e-12 at the largest difference (42,099 syllables, 331 birds, symbol counts 114, 596
and 1,646). All fits below use the authors' saved curve (their `mi` = mi_raw - mi_base).

## Youngblood's form (Y): real gap against both nulls

Gap = AICc(exponential) - AICc(composite); positive favours the composite. "Best" counts null
curves where the composite has the lowest AICc. p = (1 + null gaps >= real) / 101.

| Level | Real gap | Composite weight | Surrogates best | Surrogate gap p95 | Surrogate p | Shuffles best | Shuffle gap p95 | Shuffle p |
|---|---|---|---|---|---|---|---|---|
| 2 | 14.09 | 0.9991 | 100 of 100 | 78.51 | 1.0000 | 99 of 100 | 20.09 | 0.3366 |
| 3 | 55.66 | 1.0000 | 100 of 100 | 144.62 | 0.9802 | 100 of 100 | 57.45 | 0.0693 |
| 4 | 90.68 | 1.0000 | 100 of 100 | 223.75 | 0.9406 | 100 of 100 | 109.77 | 0.1386 |

Against the finite-state copies the real gap is the smallest or near the smallest at every
level (surrogate p 0.9406 to 1.0000). Against within-bird song-order shuffles it is ordinary
(p 0.0693 to 0.3366); the closest call, deep split 3, does not reach 0.05.

## All three forms, repeat-or-redraw arm

| Level | Form | Real best | Composite weight | Real gap | Surrogates best | Surrogates strong | Surrogate p | Grade |
|---|---|---|---|---|---|---|---|---|
| 2 | Y | composite | 0.9991 | 14.09 | 100 of 100 | 100 of 100 | 1.0000 | FORM_NOT_SPECIFIC |
| 2 | Yf | composite | 0.8230 | 3.07 | 100 of 100 | 96 of 100 | 1.0000 | FORM_NOT_SPECIFIC |
| 2 | S | exponential | 0.3935 | -0.74 | 53 of 100 | 0 of 100 | 0.6733 | FORM_NOT_SPECIFIC |
| 3 | Y | composite | 1.0000 | 55.66 | 100 of 100 | 100 of 100 | 0.9802 | FORM_NOT_SPECIFIC |
| 3 | Yf | composite | 1.0000 | 23.88 | 100 of 100 | 100 of 100 | 0.9703 | FORM_NOT_SPECIFIC |
| 3 | S | composite | 0.6236 | 1.01 | 44 of 100 | 3 of 100 | 0.3861 | UNRESOLVED |
| 4 | Y | composite | 1.0000 | 90.68 | 100 of 100 | 100 of 100 | 0.9406 | FORM_NOT_SPECIFIC |
| 4 | Yf | composite | 0.9999 | 18.87 | 99 of 100 | 92 of 100 | 0.8614 | FORM_NOT_SPECIFIC |
| 4 | S | exponential | 0.2759 | -1.93 | 40 of 100 | 10 of 100 | 0.5545 | UNRESOLVED |

Y = Youngblood's form; Yf = Y plus a free intercept; S = Sainburg et al.'s form as registered in
stage 1 (log-scale fit with intercept, positive points only). "Strong" = composite best with
weight above 0.999. In no form and at no level does the real curve beat the finite-state copies.
The S weights differ a little from READING-STAGE2.md (0.355, 0.655, 0.329) because stage 2 fitted
our recomputed curve, which has its own shuffled baseline; here S is fitted to the authors' curve.

## Calibration worlds (16 each)

| World | Y best | Y strong | Yf best | Yf strong | S best | S strong |
|---|---|---|---|---|---|---|
| F0 | 16 of 16 | 16 of 16 | 0 of 16 | 0 of 16 | 0 of 16 | 0 of 16 |
| W0 | 3 of 16 | 3 of 16 | 3 of 16 | 3 of 16 | 2 of 16 | 0 of 16 |
| W5 | 16 of 16 | 14 of 16 | 16 of 16 | 14 of 16 | 7 of 16 | 0 of 16 |

F0 = house-finch-shaped finite-state song (stage 2 self-check design); W0 = plain first-order
Markov chain; W5 = Lin-Tegmark recursive hierarchy (stage 1 positive control). Youngblood's form
fires on the finite-state finch worlds as often as on the recursive ones.

## The mechanism: two different routes to the same verdict

Our registered story (amendment, "The observation that motivates it") was that the no-intercept
form lets the power term go flat (d near 0) and so turns an estimator floor into a composite win.
That is exactly what happens in the synthetic worlds: in 16 of 16 F0 worlds the fitted Y power
exponent is below 1e-9 (a constant), and once an intercept is allowed (Yf) the composite never
wins there. It is not what happens on the real birds. The real curve's Y power exponent is 0.62,
0.61 and 0.61 at deep splits 2, 3 and 4, the Yf composite still wins at all three levels, and on
the deep-split-2 finite-state copies the Y exponent ranges from 0.51 to 0.88 (98 of 100 above the
real 0.62). So on real house finch song the slow component is a genuine decay, but it is a decay
that song-level finite-state chains of the same songs reproduce, and with more strength. A slow
term of this kind is what one expects from a hidden finite-state process with two time scales
(syllables inside a song of about 12 syllables, and songs inside a bout); it is not evidence of
structure beyond a finite-state process.

## Forecasts (MV2's priors)

| id | prior | outcome | prediction |
|---|---|---|---|
| B1 | 0.80 | true | Y: composite best on their curve at all 3 deep splits |
| B2 | 0.65 | true | Y: composite best in at least 50% of DS 2 surrogates |
| B3 | 0.55 | true | headline FORM_NOT_SPECIFIC |
| B4 | 0.60 | false | at some level Y composite best but Yf composite not |
| B5 | 0.35 | false | Y: composite best in at least 30% of W0 worlds |
| B6 | 0.70 | true | Y: composite best in at least 80% of W5 worlds |
| B7 | 0.40 | true | Y: strong rule fires on their DS 2 curve |
| B8 | 0.50 | false | Y: fitted power exponent on their DS 2 curve below 0.1 |

Brier score 0.1934 over the eight forecasts. The headline forecast came true, but the mechanism
forecasts (B4, B8) failed: the floor story is right for synthetic song and wrong for the real
birds. B7 at 0.40 was too low; Youngblood's ranking reproduces strongly under AICc.

## What this does and does not show

- It reproduces Youngblood's composite ranking with AICc in his model form on his own curves, so
  the stage-2 disagreement is a matter of model form, not of data.
- In that form the composite preference is not specific: per-bird finite-state song chains of
  the same songs give it at every level, more strongly than the real song. Shuffling song order
  inside each bird leaves it in place (99 to 100 of 100 shuffles).
- It does not show that house finch song lacks hierarchy. It shows that this curve-shape test,
  in either form, cannot tell this song from song-level finite-state chains.

## Limits

AICc on Gaussian least squares stands in for the paper's brms fits ranked by WAIC; we did not run
brms. One shuffled baseline per distance (the authors' own, for the real curve). The surrogates
keep each song intact and only replace song order, so they test structure above the song, not
inside it. Carried out with AI agents working in MV2's name; no human expert has checked it.
