# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Fetch the stage-7B and 7B-2 code from ONE commit of main (so code = registration), refuse to run
unless both amendments are public with their registration lines, and record commit + sha256 of
every file in fetch_manifest7b2.json. Usage: python fetch7b2.py <folder>"""
import datetime as dt
import hashlib
import json
import os
import sys
import time
import urllib.request

REPO = "munimtechnologies/birdsong-mi-decay-test"
API = "https://api.github.com/repos/%s/commits/main" % REPO
RAW = "https://raw.githubusercontent.com/%s/%s/%s"
MARKS = {"AMENDMENT-7B-STAGE7B-STARLING-BOUTS.md":
         "Registered 2026-12-08, before any stage-7B code existed or ran",
         "AMENDMENT-7B2-STAGE7B-STAGE7-LABELS.md":
         "Registered 2026-12-09, after the stage-7B loader stopped and before any stage-7B test "
         "cell, copy or self-check world was ever computed"}
FILES = tuple(MARKS) + ("starling_stage7b.py", "test_starling_stage7b.py", "starling_stage7b2.py",
                        "test_starling_stage7b2.py", "starling_stage7.py", "get_files7.py")
UA = {"User-Agent": "mv2-birdsong-mi-decay-test", "Accept": "application/vnd.github+json"}


def squash(text):
    return " ".join(text.split())


def get(url, tries=8, wait=300):
    last = None
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA),
                                          timeout=120).read()
        except Exception as exc:  # noqa: BLE001
            last = exc
            print("try %d %s: %s" % (i + 1, url, exc), flush=True)
            if i + 1 < tries:
                time.sleep(wait)
    raise RuntimeError("could not fetch %s: %s" % (url, last))


def main(folder):
    os.makedirs(folder, exist_ok=True)
    sha = json.loads(get(API).decode("utf-8"))["sha"]
    print("%s main is at commit %s" % (REPO, sha), flush=True)
    man = {"repo": REPO, "commit": sha,
           "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(), "files": {}}
    for name in FILES:
        data = get(RAW % (REPO, sha, name))
        with open(os.path.join(folder, name), "wb") as fh:
            fh.write(data)
        man["files"][name] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        print("%s %d bytes sha256 %s" % (name, len(data), man["files"][name]["sha256"]),
              flush=True)
    for name, mark in MARKS.items():
        with open(os.path.join(folder, name), encoding="utf-8") as fh:
            if squash(mark) not in squash(fh.read()):
                print("AMENDMENT MARKER MISSING in %s: refusing to run" % name, flush=True)
                return 1
    with open(os.path.join(folder, "fetch_manifest7b2.json"), "w") as fh:
        json.dump(man, fh, indent=1)
    print("amendments and code live at %s" % sha, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
