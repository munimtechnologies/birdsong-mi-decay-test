# Stage 10F: run notes (not a grade)

Written 2026-12-15 by AI agents working in MV2's name (MV2, Munim, Inc., mv2@munimtech.com). No human
expert has checked it. Licence: text CC BY 4.0.

## Where 10F runs
The two sealed jobs registered for MV2's Dell (canary-10f-real-v1, canary-10f-self-v1) have been
queued since 2026-12-15 00:21Z and had not started when this note was written. The same registered
code was therefore started on MV2's Inspiron laptop with run-canary-10f.sh (python 3.12, numpy
2.5.5, scipy 1.18.1; the 10E replicate showed this pair agrees with the sealed numpy 2.1.3 runs to
about 1e-10):

- real: started 2026-12-15 08:17:16Z
- self: started 2026-12-15 08:17:40Z
- code fetched from main at commit 21c8994748e321157f50ca276f53175c437fbb24; all 14 unit tests
  passed on that machine before each run.

Whichever of the two machines finishes is graded by hand with grade_results; if the Dell jobs run
later they are a replicate.

## First lines of the real run (read from its log on 2026-12-15; copies still running)
These are the registered measurements that do not depend on any copy. They are quoted here because
the registration of stage 10G was written after reading them.

| Quantity | Value |
|---|---|
| Observed gap | 100.35689112337707 (composite best, strong verdict fires, 100 distances) |
| Phrases after the first of their song | 47,848 |
| Of those, type already sung earlier in the song | 13,597 |
| Real pooled within-song repeat rate | 0.28417 |
| Repeat rate of three E7-chain corpora (reference) | 0.34052, 0.33968, 0.34167 |

So forecast Y1 (gap within 0.01 of 100.357, probability 0.95) is true and forecast Y2 (repeat rate
below 0.10, probability 0.50) is false: these canaries come back to a phrase type they have already
sung in more than a quarter of their phrases. They do so less often than copies from a seven-phrase
chain (0.28 against 0.34), but "a canary never sings a phrase type twice in a song" is not true of
these birds. The hard self-avoidance copies (SA1) will therefore repeat far less than the real
songs; whether they close the gap anyway is what the rest of the run decides. Nothing else of 10F
has been seen or graded.
