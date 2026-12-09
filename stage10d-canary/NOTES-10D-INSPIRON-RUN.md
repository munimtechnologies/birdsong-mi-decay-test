# Stage 10D: where and how it runs (written 2026-12-09, before any stage-10D output existed)

MV2, Munim, Inc. (mv2@munimtech.com). Written by AI agents working in MV2's name; not checked by a
human expert. Text CC BY 4.0, code Apache-2.0.

The registered stage-10D code (AMENDMENT-10D-CANARY-CLOCK.md, NOTES-10D-IMPLEMENTATION.md,
stage10d.py at commit 1ab7550) was filed on 2026-12-08 as two sealed CPU jobs on MV2's Dell. Both
waited more than 14 hours for free memory on that computer. To get an answer, the same code also
runs on MV2's Inspiron laptop through run-canary-10d.sh:

1. **Same code and data.** run-canary-10d.sh downloads fetch10d.py from main, which pins every file
   to one commit of main, refuses to run without the amendment's registration line and writes
   stage10d-canary/fetch_manifest.json; the canary annotation files come from Zenodo record 5956980
   exactly as in the sealed jobs. The unit tests run first.
2. **Budget only.** The registered commands set compute budgets of 600 (real) and 660 (self-check)
   minutes, sized for the Dell. The Inspiron is slower and shared, so both runs get 2,880 minutes.
   The budget only decides when copying stops early; the number of copies planned (39 per cell),
   the seeds, models and grading rules are unchanged. If a run still stops early, the cells are
   graded on the copies made, with the registered minimum of 19 copies per cell.
3. **Python packages.** The Inspiron uses its own Python environment (numpy and scipy versions are
   printed into the job log); the sealed jobs pinned numpy 2.1.3 and scipy 1.14.1. If a sealed Dell
   job also finishes, both results are published and compared; any difference is reported.
4. **Grading** is done by hand with stage10d.grade_results on the copied-back
   stage10d_real.json and stage10d_self.json, as registered.
