#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# MV2, Munim, Inc. -- made with AI agents.
"""Stage 12 data probe (STRUCTURE ONLY): California thrasher phrase sequences.

Source: Gilman et al. 2025, "Does Zipf's law of abbreviation shape birdsong?"
(PLOS Comput Biol, doi:10.1371/journal.pcbi.1013228). Their CC BY 4.0 deposit
(doi:10.48420/24586791.v2, University of Manchester figshare) holds
birdDB_all_notes.R, an R save() workspace with the phrase annotations they
downloaded from UCLA's Bird-DB on 2022-04-18 (Bird-DB itself no longer resolves).

This probe writes a description of the data's STRUCTURE: objects, columns,
row counts by species, whether each recording's rows form one contiguous block
(evidence that append order = TextGrid order was kept), the label systems
(key codes) used for California thrasher (CATH), files, birds, tokens, label
repertoire sizes and sequence lengths.

It deliberately computes NO transition, n-gram, lag or mutual-information
statistic of any kind, so the stage-12 test can be registered before any
sequential statistic of thrasher song has been seen.
"""
import argparse
import collections
import csv
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import time
import traceback
import urllib.request

FILES = {
    # name: (url, size in bytes reported by the figshare API on 2026-12-02)
    "birdDB_all_notes.R": ("https://ndownloader.figshare.com/files/53352788", 734936),
    "birdDB.csv": ("https://ndownloader.figshare.com/files/53352791", 117265),
    "list_of_key_codes.csv": ("https://ndownloader.figshare.com/files/43193289", 53022),
    "readme.txt": ("https://ndownloader.figshare.com/files/53352785", 1357),
    "CodefromGilmanetal2025.R": ("https://ndownloader.figshare.com/files/53352794", 15977),
}
FOCAL = "CATH"
COMPARE = ("CAVI",)
LENGTH_CUTS = (25, 50, 100, 200, 400)


# ----------------------------------------------------------------- pure helpers
def split_runs(seq):
    """Maximal runs of equal consecutive values: list of (value, start, length)."""
    runs = []
    for i, v in enumerate(seq):
        if runs and runs[-1][0] == v:
            k, s, n = runs[-1]
            runs[-1] = (k, s, n + 1)
        else:
            runs.append((v, i, 1))
    return runs


def noncontiguous_keys(seq):
    """Values that occur in more than one separate run (sorted)."""
    c = collections.Counter(k for k, _, _ in split_runs(seq))
    return sorted(k for k, n in c.items() if n > 1)


def label_ok(label):
    """Gilman et al.'s cleaning rule: after removing the first space, the label
    is 2-3 characters, all lower-case letters."""
    s = str(label).replace(" ", "", 1)
    return 2 <= len(s) <= 3 and all(ch.isalpha() and ch.islower() for ch in s)


def length_summary(lengths):
    xs = sorted(int(x) for x in lengths)
    if not xs:
        return {"n": 0}
    out = {"n": len(xs), "total": sum(xs), "min": xs[0], "median": statistics.median(xs),
           "max": xs[-1]}
    if len(xs) >= 2:
        q = statistics.quantiles(xs, n=4, method="inclusive")
        out["q25"], out["q75"] = q[0], q[2]
    for c in LENGTH_CUTS:
        out["n_ge_%d" % c] = sum(1 for x in xs if x >= c)
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ------------------------------------------------------------------ data access
def fetch_all(data_dir):
    os.makedirs(data_dir, exist_ok=True)
    info = {}
    for name, (url, size) in FILES.items():
        path = os.path.join(data_dir, name)
        if not (os.path.exists(path) and os.path.getsize(path) == size):
            last = None
            for attempt in range(4):
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": "mv2-research-probe/1.0"})
                    with urllib.request.urlopen(req, timeout=180) as r, open(path + ".part", "wb") as f:
                        f.write(r.read())
                    os.replace(path + ".part", path)
                    last = None
                    break
                except Exception as e:  # noqa: BLE001
                    last = repr(e)
                    time.sleep(10 * (attempt + 1))
            if last:
                raise RuntimeError("download failed for %s: %s" % (name, last))
        got = os.path.getsize(path)
        info[name] = {"url": url, "bytes": got, "expected_bytes": size,
                      "size_matches": got == size, "sha256": sha256(path)}
    return info


def load_rdata(path):
    errors = []
    try:
        import pyreadr
        res = pyreadr.read_r(path)
        return dict(res), "pyreadr " + str(getattr(pyreadr, "__version__", "?"))
    except Exception as e:  # noqa: BLE001
        errors.append("pyreadr: %r" % (e,))
    try:
        try:
            import rdata  # noqa: F401
        except ImportError:
            subprocess.run([sys.executable, "-m", "pip", "install", "--no-cache-dir", "rdata"],
                           check=True)
        import rdata
        if hasattr(rdata, "read_rda"):
            res = rdata.read_rda(path)
        else:
            res = rdata.conversion.convert(rdata.parser.parse_file(path))
        return dict(res), "rdata " + str(getattr(rdata, "__version__", "?"))
    except Exception as e:  # noqa: BLE001
        errors.append("rdata: %r" % (e,))
    raise RuntimeError("could not load %s: %s" % (path, "; ".join(errors)))


def read_csv_rows(path):
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        rows = list(csv.DictReader(f))
    return rows


# --------------------------------------------------------------------- analysis
def describe_objects(objs):
    import pandas as pd
    out = {}
    for k, v in objs.items():
        if isinstance(v, pd.DataFrame):
            out[k] = {"type": "data.frame", "nrow": int(v.shape[0]),
                      "columns": [str(c) for c in v.columns],
                      "dtypes": {str(c): str(t) for c, t in v.dtypes.items()}}
        else:
            out[k] = {"type": type(v).__name__}
    return out


def pick_notes(objs):
    import pandas as pd
    for k, v in objs.items():
        if isinstance(v, pd.DataFrame) and {"note", "file"} <= {str(c) for c in v.columns}:
            return k, v
    raise RuntimeError("no data frame with columns note and file among %s" % list(objs))


def col(df, name, default):
    if name in df.columns:
        return [default if (x is None or (isinstance(x, float) and x != x)) else x
                for x in df[name].tolist()]
    return [default] * int(df.shape[0])


def species_block(rows):
    """rows: list of dicts with note, file, item, dur. Structure only."""
    files = [r["file"] for r in rows]
    by_file = collections.OrderedDict()
    for r in rows:
        by_file.setdefault(r["file"], []).append(r)
    items_noncontig = 0
    units = []
    for f, rs in by_file.items():
        if noncontiguous_keys([r["item"] for r in rs]):
            items_noncontig += 1
        per_item = collections.OrderedDict()
        for r in rs:
            per_item.setdefault(r["item"], []).append(r)
        for it, xs in per_item.items():
            units.append((f, it, xs))
    durs = [r["dur"] for r in rows if isinstance(r["dur"], (int, float)) and r["dur"] == r["dur"]]
    labels = collections.Counter(r["note"] for r in rows)
    ok_labels = collections.Counter(r["note"] for r in rows if label_ok(r["note"]))
    return {
        "rows": len(rows),
        "files": len(by_file),
        "files_not_one_contiguous_block": len(noncontiguous_keys(files)),
        "files_with_interleaved_items": items_noncontig,
        "items_per_file": dict(collections.Counter(
            len({r["item"] for r in rs}) for rs in by_file.values())),
        "rows_per_item_value": dict(collections.Counter(str(r["item"]) for r in rows).most_common(10)),
        "distinct_labels_raw": len(labels),
        "rows_label_ok": sum(ok_labels.values()),
        "distinct_labels_ok": len(ok_labels),
        "labels_with_newline": sum(n for l, n in labels.items() if "\n" in l),
        "duration_s": ({"median": statistics.median(durs), "min": min(durs), "max": max(durs),
                        "nonpositive": sum(1 for d in durs if d <= 0)} if durs else None),
        "tokens_per_file": length_summary(len(rs) for rs in by_file.values()),
        "tokens_per_file_item": length_summary(len(xs) for _, _, xs in units),
    }, units


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="/data")
    ap.add_argument("--out-dir", default="/out")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    status_path = os.path.join(a.out_dir, "PROBE-STATUS")
    result = {"stage": "12-probe", "purpose": "structure only; no sequential statistic computed",
              "python": platform.python_version()}
    try:
        result["files"] = fetch_all(a.data_dir)
        objs, loader = load_rdata(os.path.join(a.data_dir, "birdDB_all_notes.R"))
        result["loader"] = loader
        result["objects"] = describe_objects(objs)
        name, df = pick_notes(objs)
        result["notes_object"] = name
        notes = [str(x) for x in col(df, "note", "")]
        files = [str(x) for x in col(df, "file", "")]
        species = [str(x) for x in col(df, "species", "?")]
        items = [str(x) for x in col(df, "item", "1")]
        durs_raw = col(df, "duration", float("nan"))
        durs = []
        for d in durs_raw:
            try:
                durs.append(float(d))
            except (TypeError, ValueError):
                durs.append(float("nan"))
        rows = [{"note": n, "file": f, "species": s, "item": i, "dur": d}
                for n, f, s, i, d in zip(notes, files, species, items, durs)]
        result["n_rows"] = len(rows)
        result["files_not_one_contiguous_block_all"] = len(noncontiguous_keys(files))
        sp_counts = collections.Counter(species)
        result["rows_by_species"] = dict(sp_counts.most_common())
        result["files_by_species"] = {s: len({r["file"] for r in rows if r["species"] == s})
                                      for s in sp_counts}

        meta = read_csv_rows(os.path.join(a.data_dir, "birdDB.csv"))
        keys = read_csv_rows(os.path.join(a.data_dir, "list_of_key_codes.csv"))
        result["birdDB_csv_columns"] = list(meta[0].keys()) if meta else []
        result["key_codes_csv_columns"] = list(keys[0].keys()) if keys else []
        subj = {m.get("Textgrid_file", ""): m.get("SubjectName", "") for m in meta}
        keyc = {k.get("Textgrid_file", ""): k.get("Keycode_file", "") for k in keys}
        result["birdDB_csv_tracks_by_species"] = dict(collections.Counter(
            m.get("Species_short_name", "?") for m in meta).most_common())

        per_species = {}
        file_rows = []
        for sp in (FOCAL,) + COMPARE:
            sp_rows = [r for r in rows if r["species"] == sp]
            block, units = species_block(sp_rows)
            fset = {r["file"] for r in sp_rows}
            block["files_matched_in_birdDB_csv"] = sum(1 for f in fset if f in subj)
            block["files_with_key_code"] = sum(1 for f in fset if keyc.get(f))
            by_key = collections.defaultdict(list)
            for r in sp_rows:
                by_key[keyc.get(r["file"], "") or "(none)"].append(r)
            block["by_key_code"] = {}
            for kc, rs in sorted(by_key.items(), key=lambda kv: -len(kv[1])):
                b, _ = species_block(rs)
                b["birds_subject_names"] = len({subj.get(r["file"], "") for r in rs} - {""})
                block["by_key_code"][kc] = b
            per_species[sp] = block
            if sp == FOCAL:
                for f, it, xs in units:
                    file_rows.append({
                        "file": f, "item": it, "key_code": keyc.get(f, ""),
                        "subject": subj.get(f, ""), "n_tokens": len(xs),
                        "n_tokens_label_ok": sum(1 for r in xs if label_ok(r["note"])),
                        "n_distinct_labels": len({r["note"] for r in xs}),
                        "total_duration_s": round(sum(r["dur"] for r in xs if r["dur"] == r["dur"]), 3),
                    })
        result["species"] = per_species

        with open(os.path.join(a.out_dir, "cath_units.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["file", "item", "key_code", "subject", "n_tokens",
                                              "n_tokens_label_ok", "n_distinct_labels",
                                              "total_duration_s"])
            w.writeheader()
            w.writerows(file_rows)
        result["ok"] = True
        with open(os.path.join(a.out_dir, "probe12.json"), "w", encoding="utf-8") as f:
            json.dump(result, f, indent=1, sort_keys=True, default=str)
        with open(status_path, "w", encoding="utf-8") as f:
            f.write("OK probe12 rows=%d cath_files=%s\n" % (
                len(rows), per_species[FOCAL]["files"]))
        print(json.dumps({k: result[k] for k in ("n_rows", "rows_by_species", "loader")}, default=str))
        return 0
    except Exception as e:  # noqa: BLE001
        result["ok"] = False
        result["error"] = repr(e)
        result["traceback"] = traceback.format_exc()
        with open(os.path.join(a.out_dir, "probe12.json"), "w", encoding="utf-8") as f:
            json.dump(result, f, indent=1, sort_keys=True, default=str)
        with open(status_path, "w", encoding="utf-8") as f:
            f.write("FAIL %r\n" % (e,))
        print(result["traceback"], file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
