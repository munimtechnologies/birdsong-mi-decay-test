# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Gate for the THEORY-12 check: refuse to run until THEORY-12-THEME-SWITCHING.md (with its
forecasts), theory12.py and its tests are public in stage12/ with the same content as here.

Usage: python gate_theory12.py /out
"""
import hashlib
import json
import os
import sys
import time
import urllib.request

RAW = "https://raw.githubusercontent.com/munimtechnologies/birdsong-mi-decay-test/main/stage12/"
FILES = ("THEORY-12-THEME-SWITCHING.md", "theory12.py", "test_theory12.py", "gate_theory12.py")
MARK = b"(thrasher-s12-s5-v1) or of the check job below existed"
HERE = os.path.dirname(os.path.abspath(__file__))


def _md5(data):
    return hashlib.md5(data.replace(b"\r\n", b"\n")).hexdigest()


def check():
    log, ok = [], True
    for name in FILES:
        with open(os.path.join(HERE, name), "rb") as fh:
            local = _md5(fh.read())
        try:
            req = urllib.request.Request(RAW + name + "?t=%d" % int(time.time()),
                                         headers={"User-Agent": "mv2-research-job/1.0"})
            data = urllib.request.urlopen(req, timeout=60).read()
        except Exception as exc:  # noqa: BLE001
            log.append("%s: %s" % (name, exc))
            ok = False
            continue
        same = _md5(data) == local
        if name.endswith(".md") and MARK not in data:
            log.append("%s: marker missing" % name)
            ok = False
        log.append("%s %s" % (name, "same" if same else "DIFFERENT"))
        ok = ok and same
    return ok, log


def main(argv):
    out = argv[1] if len(argv) > 1 else "/out"
    os.makedirs(out, exist_ok=True)
    for i in range(6):
        ok, log = check()
        print("try %d: %s" % (i + 1, "; ".join(log)), flush=True)
        if ok:
            break
        if i < 5:
            time.sleep(600)
    with open(os.path.join(out, "gate_theory12.json"), "w") as fh:
        json.dump({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "public_ok": ok,
                   "log": log}, fh, indent=1)
    if not ok:
        print("THEORY-12 NOT LIVE OR DIFFERENT: refusing to run", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
