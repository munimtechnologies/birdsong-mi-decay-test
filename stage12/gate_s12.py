# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Gate for stage 12 (stage12/REGISTRATION-STAGE12-THRASHER.md).

1. Refuse to run until the registration, thrasher_s12.py, its tests and this gate are public in
   stage12/ with the same content as the copies in this job (the registration must carry MARK).
2. Fetch the registered stage-5B files from the commit that registered them (a404fca, immutable
   raw URLs) and the structure probe from the commit that filed it (6d09a2b), and log their sha256.
3. Run stage 5B's own fetch_registered() (vireo_stage5.py, get_deps.py and vireo_s5a.py checked
   against the hashes stage 5A logged) and the registered get_deps (pinned mi_decay.py and
   bf_stage4.py blobs).

Usage: python gate_s12.py /out
"""
import hashlib
import json
import os
import sys
import time
import urllib.request

ORG = "https://raw.githubusercontent.com/munimtechnologies/birdsong-mi-decay-test/"
RAW = ORG + "main/stage12/"
UA = {"User-Agent": "mv2-research-job/1.0"}
MARK = "BEFORE any California thrasher phrase sequence was loaded"
SAME = ("REGISTRATION-STAGE12-THRASHER.md", "thrasher_s12.py", "test_thrasher_s12.py",
        "gate_s12.py")
PINNED = {  # file -> (commit, path in repo)
    "vireo_s5b.py": ("a404fca29c14f388bebdb3aa62477fbda4d58bd8", "vireo_s5b.py"),
    "test_vireo_s5b.py": ("a404fca29c14f388bebdb3aa62477fbda4d58bd8", "test_vireo_s5b.py"),
    "gate_s5b.py": ("a404fca29c14f388bebdb3aa62477fbda4d58bd8", "gate_s5b.py"),
    "AMENDMENT-5B-VIREO-REGIME.md": ("a404fca29c14f388bebdb3aa62477fbda4d58bd8",
                                     "AMENDMENT-5B-VIREO-REGIME.md"),
    "probe12.py": ("6d09a2b7f12169ecee7312cdcaa7160503d2afcf", "stage12/probe12.py"),
}
HERE = os.path.dirname(os.path.abspath(__file__))
CORE = "/data/core12"


def _get(url, bust=True):
    req = urllib.request.Request(url + ("?t=%d" % int(time.time()) if bust else ""), headers=UA)
    return urllib.request.urlopen(req, timeout=60).read()


def _norm_md5(data):
    return hashlib.md5(data.replace(b"\r\n", b"\n")).hexdigest()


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


def _write(name, data):
    for folder in (HERE, CORE):
        try:
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, name), "wb") as fh:
                fh.write(data)
            return folder
        except OSError as exc:
            print("cannot write %s: %s" % (folder, exc), flush=True)
    raise RuntimeError("no writable folder for %s" % name)


def fetch_pinned():
    got = {}
    for name, (sha, path) in PINNED.items():
        data = _get(ORG + sha + "/" + path, bust=False)
        folder = _write(name, data)
        got[name] = {"commit": sha, "sha256": hashlib.sha256(data).hexdigest(),
                     "bytes": len(data), "folder": folder}
        print("%s @ %s -> %s" % (name, sha[:7], folder), flush=True)
    return got


def main(argv):
    out = argv[1] if len(argv) > 1 else "/out"
    os.makedirs(out, exist_ok=True)
    rec = {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}

    def stop(msg):
        rec["stop"] = msg
        with open(os.path.join(out, "gate12.json"), "w") as fh:
            json.dump(rec, fh, indent=1)
        print(msg, flush=True)
        return 1

    ok, log = wait_public()
    rec.update({"gate": log, "public_ok": ok})
    if not ok:
        return stop("STAGE 12 REGISTRATION NOT LIVE OR DIFFERENT: refusing to run")
    try:
        rec["pinned"] = fetch_pinned()
    except Exception as exc:  # noqa: BLE001
        return stop("PINNED FETCH FAILED: %s" % exc)
    folder = rec["pinned"]["gate_s5b.py"]["folder"]
    if folder not in sys.path:
        sys.path.insert(0, folder)
    import gate_s5b  # registered in stage 5B
    try:
        rec["registered"] = gate_s5b.fetch_registered()
    except Exception as exc:  # noqa: BLE001
        return stop("REGISTERED CODE MISMATCH: %s" % exc)
    gfolder = rec["registered"]["get_deps.py"]["folder"]
    if gfolder not in sys.path:
        sys.path.insert(0, gfolder)
    import get_deps  # registered: fetches pinned blobs next to itself, else /data/core
    rc = get_deps.main()
    rec["get_deps_exit"] = rc
    with open(os.path.join(out, "gate12.json"), "w") as fh:
        json.dump(rec, fh, indent=1)
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv))
