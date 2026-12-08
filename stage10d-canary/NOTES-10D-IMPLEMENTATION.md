# Stage 10D: implementation choices the amendment left open

MV2, Munim, Inc. (mv2@munimtech.com). Written 2026-12-08 together with stage10d.py and
test_stage10d.py, before any stage-10D job ran or any 10D output existed. Written by AI agents
working in MV2's name; not checked by a human expert. Text CC BY 4.0, code Apache-2.0.

The registration is AMENDMENT-10D-CANARY-CLOCK.md in this folder. Where it was silent, the code
does the following; none of these choices was made after seeing any 10D number.

1. **Tenth of the song.** A phrase's tenth is pos_bin(start, n) from THEORY-10C:
   min(9, floor(10 * start / n)), where start is the index of the phrase's first syllable and n the
   song's length in syllables. When generating, n is the target length (the real song's length),
   so a copy's clock runs over the same span as the song it replaces.
2. **K10 transitions.** Context (tenth, current type), with the song's first phrase having the
   begin marker as its current type. If that context was seen fewer than 5 times, the bird's
   position-free first-order chain is used, which itself backs off to the bird's type frequencies
   when the current type was seen fewer than 5 times as a context (the stage-10B VarOrderModel
   with order 1 and min-count 5).
3. **K10 lengths.** Phrase length drawn from the bird's lengths for (tenth, type) if there are at
   least 5, else from all of the bird's lengths for that type.
4. **K10x7 context.** E7 first chooses its context as in stage 10B (the longest suffix of up to 7
   phrases, begin marker included, seen at least 5 times, else the empty context). That chosen
   context, extended by the tenth, is used if it was seen at least 5 times; otherwise the plain E7
   context. The clock never makes the model drop memory it would otherwise use.
5. **K10x7 lengths.** (tenth, previous type, type) if seen at least 5 times, else E7's own length
   sampler ((previous type, type), then type).
6. **R7.** E7 (stage 10B code, unchanged) fitted to each bird's songs with the phrase order
   reversed; a copy is generated from the reversed song's begin marker (the real song's end), cut
   at the real length, and reversed back. Phrase lengths therefore depend on (following type,
   type).
7. **Equal neighbours.** All three families redraw a type equal to the previous phrase's type up
   to 20 times, as E7 does.
8. **Self-check family rule.** W-C10 decides calibration: not informative if fewer than 6 of 12
   worlds fire; calibrated if EXCEEDS (world fires and p <= 0.05) in at most 1 firing world. W-K10
   joins the calibration only if at least 3 of its 6 worlds fire, and then also needs EXCEEDS in
   at most 1 of its firing worlds. If any firing world of a counted family ends with fewer than 19
   copies (time budget), the self-check is UNGRADED and the headline carries _UNCHECKED.
9. **Order of work in run-self.** All 18 worlds are made and scored first; then K10 copies for the
   firing W-C10 worlds round-robin, then K10x7 copies for the firing W-K10 worlds round-robin.
   Budget 660 minutes in a 720-minute job; run-real 600 minutes.
10. **Seeds.** Copies and worlds use seed 20261208 with tags (real/self family, world or cell,
   copy index); the observed curve uses the stage-10 seed and tag "observed", as stages 10B-10C.
11. **V7** is graded only when all 12 W-C10 worlds were scored. **V1** uses the registered value
   100.357.
12. **Descriptives.** Per bird: K10 conditional transition entropy (bits) in each tenth and
   position-free; share of transitions and lengths that use the clock context; K10x7 share of
   training positions that use the clock context; E7 context use for R7 and K10x7. Mean signal
   curve per cell (and per self-check world) next to the observed curve.

Jobs: canary-10d-real-v1 and canary-10d-self-v1 (python:3.12, numpy 2.1.3, scipy 1.14.1, data_key
cohen-canary-annotations, pinned to the Dell where that dataset volume lives). Each fetches the
files above from one main commit (job10d/fetch10d.py, copied here as fetch10d.py), runs
test_stage10d.py, then the stage.
