# Addendum to stage 7 (starling): where it runs

Filed 2026-11-30, before any starling audio was downloaded by this study. Text CC BY 4.0.
Made with AI agents working in MV2's name (MV2, Munim, Inc., mv2@munimtech.com); not checked by a
human expert.

Stage 7 ([AMENDMENT-7-STAGE7-STARLING.md](AMENDMENT-7-STAGE7-STARLING.md), registered 2026-11-26)
was filed as job `birdsong-mi-starling-v1` in MV2's shared container queue. After four days it had
not started. It will now also run on MV2's own Linux machine (the same runner that ran stages 6B to
6F, 8B and the canary stage 10), after the stage-6F job there has finished.

What stays exactly as registered:

- the code: `starling_stage7.py`, `gate_s7.py`, `get_files7.py`, `check_deps7.py` and
  `test_starling_stage7.py` are fetched from this repository at the commit `main` points at when
  the job starts (the commit is recorded in `FETCHED-COMMIT.txt`); `get_files7.py` still pins
  `mi_decay.py` and `bf_stage4.py` by git blob;
- the gate (`gate_s7.py`) runs first and refuses if the amendment or `starling_stage7.py` differs
  from the public copy;
- the steps and their order: gate, pinned reuse, dependency check, unit tests, `load`,
  `selfcheck`, `stage7`, `grade`, with the registered defaults (seed 20261126, 12 self-check worlds
  per type with 20 permutations and 40 surrogates, 100 permutations and 100 surrogates on the real
  data);
- the data: Zenodo record 3237218, birds b1125, b1160, b1077 and b1066, md5-checked; the audio
  and the extracted features stay on the machine and are never committed.

What differs from the container job, said before any result exists:

- Python 3.12 in a virtual environment instead of the `python:3.12` image. Package versions are
  whatever the installer resolves on the day (vocalseg stays at the registered commit
  8bc85ee9bb644cc5928535959faee5e5b184dd36); every installed version is written to the job's
  `env.txt` and will be reported with the result. UMAP and HDBSCAN labels can depend on library
  versions, so the k-means robustness arm and forecast C6 (do the two arms agree) matter more.
- Each step may run for at most 24 hours, at the lowest CPU priority.

If the container job ever runs as well, whichever finishes first is the registered result and the
other will be reported as a replication, both in full. No rule, threshold or forecast is changed.
