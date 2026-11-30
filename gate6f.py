# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Job gate for stage 6F (AMENDMENT-6F-STAGE6F-WORD-NGRAM.md) of birdsong-mi-decay-test.

1. Downloads the pinned pipeline (stage6b.py, speech_stage6.py, bf_stage4.py, mi_decay.py) from
   commit f02fac1e93d11d7163cff4e315abc11b8032bfec of munimtechnologies/birdsong-mi-decay-test
   (the code of the registered stage 6B-6E runs). The SHA-256 of each file is recorded.
2. Waits until AMENDMENT-6F-STAGE6F-WORD-NGRAM.md, stage6f.py, test_stage6f.py, gate6f.py and the
   stage-6E word loader stage6e.py on GitHub main equal the job's own copies (CRLF normalised), so
   the plan and decision rules are public before anything is computed. Waits at most 80 minutes.
   Stdlib only.
Usage: python gate6f.py /out"""
import hashlib
import json
import os
import sys
import time
import urllib.request

REPO = "https://raw.githubusercontent.com/munimtechnologies/birdsong-mi-decay-test/"
COMMIT = "f02fac1e93d11d7163cff4e315abc11b8032bfec"
PINNED = ["stage6b.py", "speech_stage6.py", "bf_stage4.py", "mi_decay.py"]
OWN = ["AMENDMENT-6F-STAGE6F-WORD-NGRAM.md", "stage6f.py", "test_stage6f.py", "gate6f.py",
       "stage6e.py"]


def norm(blob):
    return blob.replace(b"\r\n", b"\n")


def sha(blob):
    return hashlib.sha256(norm(blob)).hexdigest()


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "research-gate/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def get_pinned():
    lines, ok = [], True
    for name in PINNED:
        try:
            blob = norm(fetch(REPO + COMMIT + "/" + name))
        except Exception as exc:  # noqa: BLE001
            lines.append("%s fetch failed: %s" % (name, exc))
            ok = False
            continue
        with open(name, "wb") as fh:
            fh.write(blob)
        lines.append("%s @ %s sha256 %s (%d bytes)" % (name, COMMIT[:7], sha(blob), len(blob)))
    return ok, lines


def check_own():
    ok, lines = True, []
    for name in OWN:
        with open(name, "rb") as fh:
            lm = sha(fh.read())
        try:
            rm = sha(fetch(REPO + "main/" + name + "?t=%d" % int(time.time())))
        except Exception as exc:  # noqa: BLE001
            lines.append("%s local %s remote fetch failed: %s" % (name, lm, exc))
            ok = False
            continue
        lines.append("%s local %s remote %s %s" % (name, lm, rm, "same" if lm == rm else "DIFFERENT"))
        ok = ok and lm == rm
    return ok, lines


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "."
    deadline = time.time() + 80 * 60
    while True:
        ok1, lines1 = get_pinned()
        ok2, lines2 = check_own()
        lines = lines1 + lines2
        print("\n".join(lines), flush=True)
        if ok1 and ok2:
            break
        if time.time() > deadline:
            print("GATE_STOP: pinned code not fetched or plan not public after 80 min; nothing "
                  "computed", flush=True)
            return 1
        print("gate waiting (retry in 5 min)", flush=True)
        time.sleep(300)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "gate6f.json"), "w") as fh:
        json.dump({"gate": lines, "commit": COMMIT,
                   "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, fh, indent=1)
    print("pinned code fetched; plan and code are public and identical", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
