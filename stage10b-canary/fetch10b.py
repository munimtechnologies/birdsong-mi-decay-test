# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Fetch the registered stage-10B code (and the stage-10 code it reuses) from the public main
branch of munimtechnologies/birdsong-mi-decay-test into this folder, so the job runs exactly the
pre-registered files. Writes stage10b-canary/fetch_manifest.json (sha256 of every file and the
main commit). Retries for up to 90 minutes if the registration commit is not public yet."""
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

REPO = "munimtechnologies/birdsong-mi-decay-test"
RAW = "https://raw.githubusercontent.com/" + REPO + "/main/"
UA = "mv2-discovery-research/1.0 (Munim, Inc.)"
FILES = ["stage10-canary/stage10.py",
         "stage10-canary/mi_decay_null/__init__.py",
         "stage10-canary/mi_decay_null/__main__.py",
         "stage10-canary/mi_decay_null/calibration.py",
         "stage10-canary/mi_decay_null/estimator.py",
         "stage10-canary/mi_decay_null/fit.py",
         "stage10-canary/mi_decay_null/surrogates.py",
         "stage10b-canary/stage10b.py",
         "stage10b-canary/test_stage10b.py",
         "stage10b-canary/AMENDMENT-10B-CANARY.md"]
HERE = os.path.dirname(os.path.abspath(__file__))


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def main():
    deadline = time.time() + 90 * 60
    manifest = {"repo": REPO, "files": {}}
    for path in FILES:
        while True:
            try:
                data = get(RAW + path)
                break
            except (urllib.error.URLError, OSError) as exc:
                if time.time() > deadline:
                    print("FETCH FAILED", path, repr(exc)[:200], flush=True)
                    return 2
                print("retry", path, repr(exc)[:120], flush=True)
                time.sleep(120)
        out = os.path.join(HERE, *path.split("/"))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "wb") as fh:
            fh.write(data)
        manifest["files"][path] = hashlib.sha256(data).hexdigest()
        print("fetched", path, manifest["files"][path], flush=True)
    try:
        info = json.loads(get("https://api.github.com/repos/" + REPO + "/commits/main"))
        manifest["main_commit"] = info.get("sha")
        manifest["main_commit_date"] = (info.get("commit") or {}).get("committer", {}).get("date")
    except Exception as exc:  # noqa: BLE001
        manifest["main_commit_error"] = repr(exc)[:200]
    manifest["fetched_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(os.path.join(HERE, "stage10b-canary", "fetch_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=1)
    print("main commit", manifest.get("main_commit"), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
