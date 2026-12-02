#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# MV2, Munim, Inc. Made with AI agents working in MV2's name.
"""Fetch the graded stage-1 estimator (mi_decay.py) and the stage-2B fits (stage2b.py) from
MV2's public repo and pin each by its git blob SHA-1, so stage 2C runs exactly the code behind
the earlier graded results. Writes them next to this file, or to /tmp/pins if that folder is
not writable."""

import hashlib
import os
import sys
import urllib.request

BASE = "https://raw.githubusercontent.com/munimtechnologies/birdsong-mi-decay-test/main/"
PINS = {"mi_decay.py": "83d578e3d03d130ac31f5cb4da5b3eb9bb077659",
        "stage2b.py": "09b68a055b563ad2fd39c708d960542a0c2b70cc"}
UA = {"User-Agent": "mv2-research-job/1.0 (open research; Apache-2.0)"}


def git_blob_sha1(data):
    h = hashlib.sha1()
    h.update(b"blob %d\0" % len(data))
    h.update(data)
    return h.hexdigest()


def fetch(name):
    req = urllib.request.Request(BASE + name, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def main():
    got = {}
    for name, sha in PINS.items():
        data = fetch(name)
        h = git_blob_sha1(data)
        if h != sha:
            print("PIN MISMATCH", name, h, "expected", sha)
            return 1
        got[name] = data
    for d in (os.path.dirname(os.path.abspath(__file__)), "/tmp/pins"):
        try:
            os.makedirs(d, exist_ok=True)
            for name, data in got.items():
                with open(os.path.join(d, name), "wb") as fh:
                    fh.write(data)
            print("pinned", ", ".join("%s %s" % (n, PINS[n]) for n in PINS), "->", d)
            return 0
        except OSError as e:
            print("cannot write to", d, repr(e)[:200])
    return 1


if __name__ == "__main__":
    sys.exit(main())
