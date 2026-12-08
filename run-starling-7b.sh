#!/usr/bin/env bash
# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
# Stage 7B runner for MV2's Inspiron (AMENDMENT-7B-STAGE7B-STARLING-BOUTS.md). Reads the stage-7
# feature cache of run birdsong-mi-starling-v3 READ-ONLY and writes only inside its own job folder.
# Start: systemd-run --user --unit=mv2-starling-7b -p CPUWeight=1 -p MemoryMax=11G \
#        -p MemorySwapMax=2G bash ~/mv2-discovery/run-starling-7b.sh
# STATUS in the job folder: "RUNNING ..." while it runs, "OK ..." or "FAILED rc N at: ..." after.
set -u
BASE="$HOME/mv2-discovery"
JOB="$BASE/jobs13/birdsong-mi-starling-7b"
DATA="${DATA:-$BASE/jobs13/birdsong-mi-starling-v3/out/data}"
PY="${PY:-$BASE/venv-s7/bin/python}"
RAW="https://raw.githubusercontent.com/munimtechnologies/birdsong-mi-decay-test/main"
LIMIT="${STEP_LIMIT:-72h}"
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
  "$RAW/fetch7b.py" fetch7b.py
step "$PY" fetch7b.py .
step "$PY" get_files7.py .
step "$PY" -m unittest -v test_starling_stage7b
step "$PY" starling_stage7b.py load --data-dir "$DATA" --out-dir "$JOB/out"
step "$PY" starling_stage7b.py stage7b --out-dir "$JOB/out"
step "$PY" starling_stage7b.py selfcheck --out-dir "$JOB/out"
step "$PY" starling_stage7b.py grade --out-dir "$JOB/out"
echo "OK $(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$JOB/STATUS"
