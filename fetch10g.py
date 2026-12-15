# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Fetch the registered stage-10G code (and the stage-10, 10B and 10F code it reuses) from ONE
commit of main of munimtechnologies/birdsong-mi-decay-test, so the job runs exactly the public
files. Waits (up to ~150 min) until the stage-10G code is on main, refuses to run if the amendment's
registration line is missing, and writes stage10g-canary/fetch_manifest.json (commit and sha256 of
every file, plus the python, numpy and scipy versions of the machine)."""
import datetime as dt
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

REPO = "munimtechnologies/birdsong-mi-decay-test"
API = "https://api.github.com/repos/%s/commits/main" % REPO
RAW = "https://raw.githubusercontent.com/%s/%s/%s"
UA = {"User-Agent": "mv2-birdsong-mi-decay-test", "Accept": "application/vnd.github+json"}
AMENDMENT = "stage10g-canary/AMENDMENT-10G-CANARY-LENGTH-LADDER.md"
MARK = "registered 2026-12-15, together with the 10G code and before any 10G output exists"
NEEDED = "stage10g-canary/stage10g.py"
FILES = ("stage10-canary/stage10.py",
         "stage10-canary/mi_decay_null/__init__.py",
         "stage10-canary/mi_decay_null/__main__.py",
         "stage10-canary/mi_decay_null/calibration.py",
         "stage10-canary/mi_decay_null/estimator.py",
         "stage10-canary/mi_decay_null/fit.py",
         "stage10-canary/mi_decay_null/surrogates.py",
         "stage10b-canary/stage10b.py",
         "stage10f-canary/stage10f.py",
         AMENDMENT,
         "stage10g-canary/stage10g.py",
         "stage10g-canary/test_stage10g.py")
HERE = os.path.dirname(os.path.abspath(__file__))


def squash(text):
    return " ".join(text.split())


def get(url, tries=6, wait=120):
    last = None
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                raise
            last = exc
        except Exception as exc:  # noqa: BLE001
            last = exc
        print("try %d %s: %s" % (i + 1, url, last), flush=True)
        if i + 1 < tries:
            time.sleep(wait)
    raise RuntimeError("could not fetch %s: %s" % (url, last))


def pinned_commit(deadline):
    """The current main commit, once it contains the stage-10G code."""
    while True:
        sha = json.loads(get(API).decode("utf-8"))["sha"]
        try:
            get(RAW % (REPO, sha, NEEDED), tries=2)
            return sha
        except urllib.error.HTTPError as exc:
            if exc.code != 404 or time.time() > deadline:
                raise
        print("main %s has no %s yet; waiting" % (sha, NEEDED), flush=True)
        time.sleep(300)


def versions():
    out = {"python": sys.version.split()[0]}
    for name in ("numpy", "scipy"):
        try:
            out[name] = __import__(name).__version__
        except ImportError:
            out[name] = "missing"
    return out


def main():
    sha = pinned_commit(time.time() + 150 * 60)
    print("%s main is at commit %s" % (REPO, sha), flush=True)
    man = {"repo": REPO, "main_commit": sha, "versions": versions(),
           "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(), "files": {}}
    for path in FILES:
        data = get(RAW % (REPO, sha, path))
        out = os.path.join(HERE, *path.split("/"))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "wb") as fh:
            fh.write(data)
        man["files"][path] = hashlib.sha256(data).hexdigest()
        print("fetched", path, len(data), "bytes sha256", man["files"][path], flush=True)
    with open(os.path.join(HERE, *AMENDMENT.split("/")), encoding="utf-8") as fh:
        if squash(MARK) not in squash(fh.read()):
            print("AMENDMENT REGISTRATION LINE MISSING: refusing to run", flush=True)
            return 1
    with open(os.path.join(HERE, "stage10g-canary", "fetch_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(man, fh, indent=1)
    print("amendment and code live at", sha, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
