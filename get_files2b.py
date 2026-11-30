# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Stage 2B: fetch the registered code into one folder. mi_decay.py, mi_stage2.py and
fetch_data.py are pinned by git blob SHA-1 (the same blobs stage 2 ran with); the stage-2 loader
files finch_load.py and export_finch.R are taken from main and their blob SHA-1 is recorded in
<manifest_dir>/code_manifest.json.
Usage: python get_files2b.py <folder> <manifest_dir>"""
import base64
import hashlib
import json
import os
import sys
import urllib.request

REPO = "munimtechnologies/birdsong-mi-decay-test"
PINNED = {
    "mi_decay.py": "83d578e3d03d130ac31f5cb4da5b3eb9bb077659",
    "mi_stage2.py": "a962139cf96146ab246adbbea64c64cb4522cf1c",
    "fetch_data.py": "c682679f0f25d32f48a93891429eb4752173e274",
}
FROM_MAIN = ("finch_load.py", "export_finch.R")
UA = {"User-Agent": "mv2-birdsong-mi-decay-test"}


def blob_sha(data):
    return hashlib.sha1(b"blob %d\x00" % len(data) + data).hexdigest()


def raw(name):
    url = "https://raw.githubusercontent.com/%s/main/%s" % (REPO, name)
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()


def fetch_pinned(name, sha):
    try:
        data = raw(name)
        if blob_sha(data) == sha:
            return data
    except Exception as exc:  # noqa: BLE001
        print("raw %s: %s" % (name, exc), flush=True)
    api = "https://api.github.com/repos/%s/git/blobs/%s" % (REPO, sha)
    hdr = dict(UA)
    hdr["Accept"] = "application/vnd.github+json"
    body = json.loads(urllib.request.urlopen(urllib.request.Request(api, headers=hdr),
                                             timeout=120).read().decode("utf-8"))
    data = base64.b64decode(body["content"])
    if blob_sha(data) != sha:
        raise RuntimeError("blob mismatch for %s" % name)
    return data


def main(folder, manifest_dir):
    os.makedirs(folder, exist_ok=True)
    os.makedirs(manifest_dir, exist_ok=True)
    manifest = {}
    for name, sha in PINNED.items():
        data = fetch_pinned(name, sha)
        manifest[name] = {"blob": blob_sha(data), "pinned": True}
        with open(os.path.join(folder, name), "wb") as fh:
            fh.write(data)
    for name in FROM_MAIN:
        data = raw(name)
        manifest[name] = {"blob": blob_sha(data), "pinned": False}
        with open(os.path.join(folder, name), "wb") as fh:
            fh.write(data)
    with open(os.path.join(manifest_dir, "code_manifest.json"), "w") as fh:
        json.dump(manifest, fh, indent=1)
    print(json.dumps(manifest), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
