# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Gate for AMENDMENT-5B: refuse to run until the amendment, vireo_s5b.py, its tests and this gate
are public with the same content as the copies in this job; then fetch the registered stage-5 and
stage-5A code from the public repository, check each against the hash stage 5A logged
(results/stage5/gate5a.json), and run the registered get_deps (pinned blobs of mi_decay.py and
bf_stage4.py).

Usage: python gate_s5b.py /out
"""
import hashlib
import json
import os
import sys
import time
import urllib.request

RAW = "https://raw.githubusercontent.com/munimtechnologies/birdsong-mi-decay-test/main/"
UA = {"User-Agent": "mv2-research-job/1.0"}
MARK = "BEFORE any stage-5B model was fitted to vireo song"
SAME = ("AMENDMENT-5B-VIREO-REGIME.md", "vireo_s5b.py", "test_vireo_s5b.py", "gate_s5b.py")
# name -> (kind, hash): sha256 of the raw bytes, or md5 after CRLF -> LF (as gate_s5a logged)
PINS = {"vireo_stage5.py": ("sha256",
                            "d77339d8eaa27e1a9bdf836dc3cbf3c060b5e318764df6736169e8c524f953ac"),
        "get_deps.py": ("sha256",
                        "70ddf28ead817855173ed920befc002818014c6ee91e6c2de98112d58ec53104"),
        "vireo_s5a.py": ("md5n", "272f3a5c6ec97ef8d524c5fb21db328e")}
HERE = os.path.dirname(os.path.abspath(__file__))
CORE = "/data/core5b"


def _get(url):
    req = urllib.request.Request(url + "?t=%d" % int(time.time()), headers=UA)
    return urllib.request.urlopen(req, timeout=60).read()


def _norm_md5(data):
    return hashlib.md5(data.replace(b"\r\n", b"\n")).hexdigest()


def _hash(kind, data):
    return hashlib.sha256(data).hexdigest() if kind == "sha256" else _norm_md5(data)


def wait_public(tries=8, wait=600):
    log = []
    for i in range(tries):
        ok, log = True, []
        for name in SAME:
            with open(os.path.join(HERE, name), "rb") as fh:
                local = _norm_md5(fh.read())
            try:
                data = _get(RAW + name)
            except Exception as exc:  # noqa: BLE001  (404 before the commit lands)
                log.append("%s: %s" % (name, exc))
                ok = False
                continue
            remote = _norm_md5(data)
            if name.endswith(".md") and MARK.encode() not in data:
                log.append("%s: marker missing" % name)
                ok = False
            log.append("%s local %s remote %s %s" % (name, local, remote,
                                                      "same" if local == remote else "DIFFERENT"))
            ok = ok and local == remote
        print("try %d: %s" % (i + 1, "; ".join(log)), flush=True)
        if ok:
            return True, log
        if i + 1 < tries:
            time.sleep(wait)
    return False, log


def fetch_registered():
    got = {}
    for name, (kind, want) in PINS.items():
        data = _get(RAW + name)
        have = _hash(kind, data)
        if have != want:
            raise RuntimeError("%s: %s %s, registered %s" % (name, kind, have, want))
        written = None
        for folder in (HERE, CORE):
            try:
                os.makedirs(folder, exist_ok=True)
                with open(os.path.join(folder, name), "wb") as fh:
                    fh.write(data)
                written = folder
                break
            except OSError as exc:
                print("cannot write %s: %s" % (folder, exc), flush=True)
        if written is None:
            raise RuntimeError("no writable folder for %s" % name)
        got[name] = {kind: have, "bytes": len(data), "folder": written}
        print("%s -> %s (%s %s)" % (name, written, kind, have), flush=True)
    return got


def main(argv):
    out = argv[1] if len(argv) > 1 else "/out"
    os.makedirs(out, exist_ok=True)
    ok, log = wait_public()
    rec = {"gate": log, "public_ok": ok, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    if not ok:
        rec["stop"] = "AMENDMENT 5B NOT LIVE OR DIFFERENT: refusing to run"
        with open(os.path.join(out, "gate5b.json"), "w") as fh:
            json.dump(rec, fh, indent=1)
        print(rec["stop"], flush=True)
        return 1
    try:
        rec["registered"] = fetch_registered()
    except Exception as exc:  # noqa: BLE001
        rec["stop"] = "REGISTERED CODE MISMATCH: %s" % exc
        with open(os.path.join(out, "gate5b.json"), "w") as fh:
            json.dump(rec, fh, indent=1)
        print(rec["stop"], flush=True)
        return 1
    folder = rec["registered"]["get_deps.py"]["folder"]
    if folder not in sys.path:
        sys.path.insert(0, folder)
    import get_deps  # registered: fetches pinned blobs next to itself, else /data/core
    rc = get_deps.main()
    rec["get_deps_exit"] = rc
    with open(os.path.join(out, "gate5b.json"), "w") as fh:
        json.dump(rec, fh, indent=1)
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv))
