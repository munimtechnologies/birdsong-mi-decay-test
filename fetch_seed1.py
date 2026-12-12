# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Fetch the registered stage SEED-1 files from ONE commit of main of
munimtechnologies/birdsong-mi-decay-test into a folder (flat), refuse to run if the amendment's
registration line is missing, and write fetch_manifest_seed1.json (commit, sha256 of every file,
python/numpy/scipy versions). Waits up to ~150 min for the SEED-1 code to reach main.
Usage: python fetch_seed1.py <folder>"""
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
AMENDMENT = "stage-seed1-starling/AMENDMENT-SEED1-SHUFFLE-SEED.md"
MARK = "registered 2026-12-12, before any SEED-1 code runs or any SEED-1 output exists"
NEEDED = "stage-seed1-starling/seed1.py"
FILES = (AMENDMENT, NEEDED, "stage-seed1-starling/test_seed1.py", "get_files7.py")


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


def main(folder):
    os.makedirs(folder, exist_ok=True)
    sha = pinned_commit(time.time() + 150 * 60)
    print("%s main is at commit %s" % (REPO, sha), flush=True)
    man = {"repo": REPO, "main_commit": sha, "versions": versions(),
           "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(), "files": {}}
    for path in FILES:
        data = get(RAW % (REPO, sha, path))
        with open(os.path.join(folder, path.split("/")[-1]), "wb") as fh:
            fh.write(data)
        man["files"][path] = hashlib.sha256(data).hexdigest()
        print("fetched", path, len(data), "bytes sha256", man["files"][path], flush=True)
    with open(os.path.join(folder, AMENDMENT.split("/")[-1]), encoding="utf-8") as fh:
        if squash(MARK) not in squash(fh.read()):
            print("AMENDMENT REGISTRATION LINE MISSING: refusing to run", flush=True)
            return 1
    with open(os.path.join(folder, "fetch_manifest_seed1.json"), "w", encoding="utf-8") as fh:
        json.dump(man, fh, indent=1)
    print("amendment and code live at", sha, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
