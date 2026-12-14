#!/usr/bin/env bash
# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
# Stage SEED-1 (shuffle-seed spread of the starling MI-decay gap) runner for MV2's Inspiron.
# Start: systemd-run --user --unit=mv2-seed1b -p CPUWeight=1 -p MemoryMax=3G bash ~/mv2-discovery/run-seed1.sh
# STATUS in the job folder: "RUNNING ..." while it runs, "OK ..." or "FAILED rc N at: ..." after.
# 2026-12-12: the first start (folder starling-seed1) stopped at a wrong hand sum in test_seed1.py
# before any output; that folder is kept as it is, and this run uses starling-seed1b.
set -u
BASE="$HOME/mv2-discovery"
JOB="${SEED1_JOB:-$BASE/jobs13/starling-seed1b}"
PY="${PY:-$BASE/venv-s7/bin/python}"
RAW="https://raw.githubusercontent.com/munimtechnologies/birdsong-mi-decay-test/main"
S7="${S7:-$BASE/jobs13/birdsong-mi-starling-v3/out/data/starling/days7.json}"
RE="${RE:-$BASE/jobs13/birdsong-mi-starling-7b/out/days7b.json}"
LIMIT="${STEP_LIMIT:-30h}"
mkdir -p "$JOB/work" "$JOB/out"
cd "$JOB/work" || exit 1
LOG="$JOB/log.txt"
echo "RUNNING since $(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$JOB/STATUS"

step() {
  echo "== $(date -u +%H:%M:%SZ) $*" >> "$LOG"
  timeout "$LIMIT" "$@" >> "$LOG" 2>&1
  rc=$?
  echo "== rc $rc" >> "$LOG"
  if [ "$rc" -ne 0 ]; then
    echo "FAILED rc $rc at: $* ($(date -u +%Y-%m-%dT%H:%M:%SZ))" > "$JOB/STATUS"
    exit "$rc"
  fi
}

step "$PY" -c "import sys, urllib.request; urllib.request.urlretrieve(sys.argv[1], sys.argv[2])" \
  "$RAW/fetch_seed1.py" fetch_seed1.py
step "$PY" -c "import sys, numpy, scipy; print('python', sys.version.split()[0], 'numpy', numpy.__version__, 'scipy', scipy.__version__)"
step "$PY" fetch_seed1.py .
step "$PY" get_files7.py .
step "$PY" -m unittest -v test_seed1
step "$PY" seed1.py run --s7 "$S7" --re "$RE" --out-dir "$JOB/out"
cp fetch_manifest_seed1.json "$JOB/out/" 2>/dev/null
echo "OK $(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$JOB/STATUS"
