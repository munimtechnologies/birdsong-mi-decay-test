# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Registration gate for stage 10: every file of this job must already be public, byte for byte
(line endings normalised), in github.com/munimtechnologies/birdsong-mi-decay-test under
stage10-canary/, before any canary data is touched. Retries every 5 minutes for up to 80 minutes.
Prints GATE_OK (exit 0) or GATE_STOP (exit 1).
Run: python gate10.py OUT_DIR
"""
import hashlib
import json
import os
import sys
import time
import urllib.request

RAW = "https://raw.githubusercontent.com/munimtechnologies/birdsong-mi-decay-test/main/stage10-canary/"
FILES = ("AMENDMENT-10-CANARY.md", "stage10.py", "test_stage10.py", "gate10.py",
         "mi_decay_null/__init__.py", "mi_decay_null/__main__.py", "mi_decay_null/estimator.py",
         "mi_decay_null/fit.py", "mi_decay_null/surrogates.py", "mi_decay_null/calibration.py")
HERE = os.path.dirname(os.path.abspath(__file__))


def norm(b):
    return b.replace(b"\r\n", b"\n")


def check():
    rows, ok = [], True
    for f in FILES:
        with open(os.path.join(HERE, f), "rb") as fh:
            local = norm(fh.read())
        try:
            req = urllib.request.Request(RAW + f + "?t=%d" % int(time.time()),
                                         headers={"User-Agent": "mv2-discovery-gate/1.0",
                                                  "Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=60) as r:
                remote = norm(r.read())
            same = remote == local
        except Exception as exc:  # noqa: BLE001
            same = False
            remote = repr(exc).encode()
        ok = ok and same
        rows.append({"file": f, "same": same, "sha256_local": hashlib.sha256(local).hexdigest()})
        print(f, "same" if same else "DIFFERENT or missing", flush=True)
    return ok, rows


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    for attempt in range(17):
        ok, rows = check()
        if ok:
            with open(os.path.join(out, "gate10.json"), "w", encoding="utf-8") as fh:
                json.dump({"ok": True, "checked": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                           "files": rows}, fh, indent=1)
            print("GATE_OK", flush=True)
            return 0
        if attempt < 16:
            print("gate waiting (attempt %d of 17)" % (attempt + 1), flush=True)
            time.sleep(300)
    print("GATE_STOP: files are not public and identical on GitHub", flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(main())
