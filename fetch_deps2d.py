#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# MV2, Munim, Inc. Made with AI agents working in MV2's name.
"""Fetch the registered stage-1 estimator and fits (mi_decay.py) and the registered stage-4
Bengalese finch loader and grading rule (bf_stage4.py) from MV2's public repository and pin
each by its git blob SHA-1, so stage 2D runs exactly the code behind the earlier graded
results. Writes them next to this file, or to /tmp/pins if that folder is not writable."""

import hashlib
import os
import sys
import time
import urllib.request

BASE = "https://raw.githubusercontent.com/munimtechnologies/birdsong-mi-decay-test/main/"
PINS = {"mi_decay.py": "83d578e3d03d130ac31f5cb4da5b3eb9bb077659",
        "bf_stage4.py": "0a58a89e4f7b7c4ceb327d12b71ac0dd65f8ae4e"}
UA = {"User-Agent": "mv2-research-job/1.0 (open research; Apache-2.0)"}


def git_blob_sha1(data):
    h = hashlib.sha1()
    h.update(b"blob %d\0" % len(data))
    h.update(data)
    return h.hexdigest()


def fetch(name, tries=5, wait=30):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(BASE + name, headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception as exc:  # noqa: BLE001
            last = exc
            print("try %d %s: %s" % (i + 1, name, repr(exc)[:200]), flush=True)
            time.sleep(wait)
    raise RuntimeError("cannot fetch %s: %s" % (name, last))


def main():
    got = {}
    for name, sha in PINS.items():
        data = fetch(name)
        h = git_blob_sha1(data)
        if h != sha:
            print("PIN MISMATCH", name, h, "expected", sha, flush=True)
            return 1
        got[name] = data
    for d in (os.path.dirname(os.path.abspath(__file__)), "/tmp/pins"):
        try:
            os.makedirs(d, exist_ok=True)
            for name, data in got.items():
                with open(os.path.join(d, name), "wb") as fh:
                    fh.write(data)
            print("pinned", ", ".join("%s %s" % (n, PINS[n]) for n in PINS), "->", d, flush=True)
            return 0
        except OSError as e:
            print("cannot write to", d, repr(e)[:200], flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(main())
