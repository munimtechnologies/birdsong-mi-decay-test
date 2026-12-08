# Stage 7B: implementation notes (written with the code, 2026-12-08, before any stage-7B output)

MV2, Munim, Inc. (mv2@munimtech.com). Written by AI agents working in MV2's name; not checked by a
human expert. Text CC BY 4.0, code Apache-2.0.

These are the choices AMENDMENT-7B-STAGE7B-STARLING-BOUTS.md did not fix, made in the code
(starling_stage7b.py) before it ever ran. None of them was chosen after seeing stage-7B output.

1. **Short bouts in the mixtures.** Clusters are found on bouts with at least 5 syllables, as
   registered. Bouts with fewer than 5 syllables are then given the nearest final centroid (by
   composition) and are used, like all other bouts, to fit their cluster's k-gram and are replaced
   by a copy from it.
2. **Same-length bouts.** A mixture copy of a bout of n syllables is drawn from its cluster's
   k-gram with the END outcome removed and the other outcomes renormalised at every step, so it
   has exactly n syllables.
3. **k-means.** Our own k-means (Lloyd iterations from k-means++ starts, at most 100 iterations,
   best of 4 restarts by inertia) on composition vectors, so the clustering depends only on numpy
   and the job seed. An emptied cluster keeps its previous centroid.
4. **EXCEEDS before MATCHED.** With 100 copies, a real gap above the copy 95th percentile can have
   p = 6/101 > 0.05; such a cell is EXCEEDS (the rule is checked first), never MATCHED.
5. **Cells and seeds.** Seed 20261208. Real cells use default_rng([seed, 7, i]) for i = 0 (real
   day curve), 1 (T7B-1 primary), 2 (WB), 3 (BM4), 4 (BM12), 5 (T7B-1 k-means arm). The real
   day-level curve is recomputed here (its shuffled baseline uses this seed), so its gap differs
   slightly from stage 7's 198.2.
6. **W-BM4 worlds.** One BM4 mixture is fitted to the real primary-arm birds (rng [seed, 70]);
   world w is a BM4 copy of the full real design (rng [seed, 71, w]); a world that fires gets its
   own BM12 mixture and 40 BM12 copies.
7. **W-TYPE worlds.** Stage-4 TypedBird with persist = 1/3 (each bout's type is drawn afresh:
   it switches with probability 2/3 to one of the two other types), sung into the stage-7
   self-check design (each bird's 6 days with the most bouts, at most 100 bouts per bird-day).
   Per world: the stage-7 rule (20 bout-order permutations, 40 k-gram copies), T7B-1 against 40
   k-gram copies, and 40 WB copies.
8. **Labels.** Recomputed with starling_stage7.label_bird and seed 20261126 from the cached
   features; load7b.json also records whether the recomputed day sequences are identical to the
   stage-7 days7.json (descriptive; the registered gate is the describe block).
9. **Resuming.** Every cell (out/cells7b/) and self-check world (out/sc7b/) is saved when done and
   reused if the job is restarted, so a stop costs only the unit in progress.

Runner: run-starling-7b.sh (MV2's Inspiron, CPUWeight=1). It fetches fetch7b.py, which pins every
file to one commit of main, checks that the amendment is public, and writes fetch_manifest7b.json;
then the stage-4 core by git blob (get_files7.py), the unit tests, and the four steps.
