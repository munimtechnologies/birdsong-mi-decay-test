#!/usr/bin/env bash
# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
# Stage 10E (canary: 15-phrase memory and section-switching chains) runner for MV2's Inspiron.
# Usage: bash run-canary-10e.sh real   or   bash run-canary-10e.sh self
# Start: systemd-run --user --unit=mv2-canary-10e-real -p CPUWeight=1 -p MemoryMax=4G \
#        bash ~/mv2-discovery/run-canary-10e.sh real
# STATUS in the job folder: "RUNNING ..." while it runs, "OK ..." or "FAILED rc N at: ..." after.
set -u
MODE="${1:-}"
case "$MODE" in
  real) BUDGET="${BUDGET:-2880}" ;;
  self) BUDGET="${BUDGET:-2880}" ;;
  *) echo "usage: run-canary-10e.sh real|self" >&2; exit 2 ;;
esac
BASE="$HOME/mv2-discovery"
JOB="$BASE/jobs13/canary-10e-$MODE"
PY="${PY:-$BASE/venv-s7/bin/python}"
RAW="https://raw.githubusercontent.com/munimtechnologies/birdsong-mi-decay-test/main"
LIMIT="${STEP_LIMIT:-50h}"
mkdir -p "$JOB/work" "$JOB/out" "$JOB/data"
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
  "$RAW/fetch10e.py" fetch10e.py
step "$PY" -c "import sys, numpy, scipy; print('python', sys.version.split()[0], 'numpy', numpy.__version__, 'scipy', scipy.__version__)"
step "$PY" fetch10e.py
step "$PY" stage10e-canary/test_stage10e.py
step "$PY" stage10e-canary/stage10e.py "run-$MODE" --data-dir "$JOB/data" --out-dir "$JOB/out" \
  --budget-minutes "$BUDGET"
echo "OK $(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$JOB/STATUS"
