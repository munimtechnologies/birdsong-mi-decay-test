#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# MV2, Munim, Inc. Made with AI agents working in MV2's name.
"""Pre-registration gate for stage 2C: the plan and code in this job must be byte-identical to
the copies already public in munimtechnologies/birdsong-mi-decay-test. Writes gate2c.json to the
output folder and exits 1 (GATE_STOP) on any mismatch or fetch failure."""

import hashlib
import json
import os
import sys
import urllib.request

BASE = "https://raw.githubusercontent.com/munimtechnologies/birdsong-mi-decay-test/main/"
FILES = ("AMENDMENT-2C-STAGE2C-SLIPS.md", "stage2c.py", "test_stage2c.py", "fetch_pins.py",
         "gate2c.py")
UA = {"User-Agent": "mv2-research-job/1.0 (open research; Apache-2.0)"}


def sha1(data):
    return hashlib.sha1(data).hexdigest()


def main(out_dir):
    here = os.path.dirname(os.path.abspath(__file__))
    rep = {"files": {}, "pass": True}
    for name in FILES:
        rec = {}
        try:
            with open(os.path.join(here, name), "rb") as fh:
                local = fh.read()
            req = urllib.request.Request(BASE + name, headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r:
                remote = r.read()
            rec = {"local": sha1(local), "remote": sha1(remote), "match": local == remote}
        except Exception as e:  # noqa: BLE001
            rec = {"error": repr(e)[:300], "match": False}
        rep["files"][name] = rec
        rep["pass"] = rep["pass"] and bool(rec.get("match"))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "gate2c.json"), "w") as fh:
        json.dump(rep, fh, indent=1)
    print("GATE2C", "PASS" if rep["pass"] else "GATE_STOP", json.dumps(rep["files"]), flush=True)
    return 0 if rep["pass"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "/out"))
