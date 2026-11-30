# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Stage 10 of birdsong-mi-decay-test: canary song (pre-registered in AMENDMENT-10-CANARY.md).

Does canary song, the textbook case of long-range syntax in birdsong (Markowitz et al. 2013), pass
the published composite MI-decay "hierarchy" verdict, and does it beat finite-memory surrogates
fitted to each bird: (B) syllable-level memory-k chains, and (D) phrase-length-preserving
semi-Markov chains (memory-k over phrase types, each phrase's length drawn from that bird's own
lengths for that syllable type)? Plus (C) the verdict on phrase sequences.

Data: annotation CSVs of 3 canaries (llb3, llb11, llb16), Cohen et al., Zenodo record 5956980
(CC0 1.0), read straight out of the per-bird zips by HTTP range requests (no audio downloaded).

  python stage10.py run --data-dir DATA --out-dir OUT [--budget-minutes 600]
  python stage10.py grade --out-dir OUT
"""
import argparse
import csv
import hashlib
import io
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.request
import zipfile
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
if not os.path.isdir(os.path.join(HERE, "mi_decay_null")):  # development layout: ../tool
    sys.path.insert(1, os.path.join(os.path.dirname(HERE), "tool"))

from mi_decay_null import calibration as cal  # noqa: E402
from mi_decay_null import estimator, fit, surrogates  # noqa: E402

BIRDS = ("llb3", "llb11", "llb16")
URLS = ("https://zenodo.org/api/records/5956980/files/{name}/content",
        "https://zenodo.org/records/5956980/files/{name}?download=1")
UA = "mv2-discovery-research/1.0 (Munim, Inc.; mv2@munimtech.com)"
SYL_DISTANCES = list(range(1, 101))
PHRASE_DISTANCES = list(range(1, 31))
N_SUR = 39
MIN_SUR = 19
ALPHA = 0.05
SEED = 20261130
BLOCK = 4 * 1024 * 1024
# arm name -> (unit, generator kind, orders)
ARMS = (("B", "syllable", "kgram", (1, 2, 3)),
        ("D", "syllable", "semi", (1, 2, 3)),
        ("C", "phrase", "kgram", (1, 2, 3, 5)))
PREDICTIONS = (("P1", "syllable_pooled_fires", 0.80),
               ("P2", "syllable_kgram_exceeds", 0.70),
               ("P3", "semi_markov_matched", 0.50),
               ("P4", "phrase_level_fires", 0.35),
               ("P5", "every_bird_fires", 0.55))


# ----------------------------------------------------------------------------- data access

class RangeUnsupported(Exception):
    pass


class HttpRangeFile(io.RawIOBase):
    """Read-only, seekable view of a remote file through HTTP Range requests (4 MB read-ahead),
    so zipfile can read one member of a multi-GB archive without downloading the rest."""

    def __init__(self, url, timeout=120, block=BLOCK):
        super().__init__()
        self.url, self.timeout, self.block = url, timeout, block
        self.pos, self.buf_start, self.buf, self.requests = 0, 0, b"", 0
        data, total = self._get(0, 15)
        if data is None or total is None:
            raise RangeUnsupported(url)
        self.size = total

    def _get(self, start, end):
        req = urllib.request.Request(self.url, headers={"Range": "bytes=%d-%d" % (start, end),
                                                        "User-Agent": UA})
        for attempt in range(5):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    self.requests += 1
                    if r.status != 206:
                        return None, None
                    cr = r.headers.get("Content-Range", "")
                    tail = cr.rsplit("/", 1)[-1] if "/" in cr else ""
                    total = int(tail) if tail.isdigit() else None
                    return r.read(), total
            except (urllib.error.URLError, OSError) as exc:
                if attempt == 4:
                    raise
                print("range retry", attempt + 1, self.url, repr(exc)[:200], flush=True)
                time.sleep(10 * (attempt + 1))
        return None, None

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        if whence == 0:
            self.pos = offset
        elif whence == 1:
            self.pos += offset
        else:
            self.pos = self.size + offset
        return self.pos

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.size - self.pos
        n = max(0, min(n, self.size - self.pos))
        if n == 0:
            return b""
        end = self.pos + n
        if not (self.buf_start <= self.pos and end <= self.buf_start + len(self.buf)):
            data, _ = self._get(self.pos, min(self.size, self.pos + max(n, self.block)) - 1)
            if data is None:
                raise RangeUnsupported(self.url)
            self.buf_start, self.buf = self.pos, data
        off = self.pos - self.buf_start
        out = self.buf[off:off + n]
        self.pos += len(out)
        return out

    def readinto(self, b):
        data = self.read(len(b))
        b[:len(data)] = data
        return len(data)


def find_annotation(zf):
    """(all CSV member names, the largest CSV whose header has label, onset_s and an audio column)."""
    names = [n for n in zf.namelist() if n.lower().endswith(".csv") and "__macosx" not in n.lower()]
    best = None
    for n in names:
        with zf.open(n) as fh:
            head = fh.readline().decode("utf-8-sig", "replace").strip().lower()
        cols = [c.strip().strip('"') for c in head.split(",")]
        if "label" in cols and "onset_s" in cols and ("audio_file" in cols or "audio_path" in cols):
            size = zf.getinfo(n).file_size
            if best is None or size > best[1]:
                best = (n, size)
    return names, (best[0] if best else None)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _extract(zf, member, out):
    with zf.open(member) as src, open(out + ".part", "wb") as dst:
        shutil.copyfileobj(src, dst)
    os.replace(out + ".part", out)


def download(url, path):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=300) as r, open(path + ".part", "wb") as fh:
        shutil.copyfileobj(r, fh, 1 << 20)
    os.replace(path + ".part", path)


def fetch_bird(bird, data_dir, allow_full=True, urls=URLS):
    """Annotation CSV of one bird into data_dir/<bird>_annotation.csv. Returns (path or None, info)."""
    os.makedirs(data_dir, exist_ok=True)
    out = os.path.join(data_dir, bird + "_annotation.csv")
    info = {"bird": bird, "tried": []}
    if os.path.exists(out) and os.path.getsize(out) > 0:
        info.update(source="cached", sha256=sha256(out))
        return out, info
    for zipname in (bird + "_data.zip", bird + "_data_matrices.zip"):
        for tmpl in urls:
            url = tmpl.format(name=zipname)
            try:
                f = HttpRangeFile(url)
                zf = zipfile.ZipFile(f)
                names, chosen = find_annotation(zf)
            except RangeUnsupported:
                info["tried"].append({"url": url, "result": "no range support"})
                continue
            except Exception as exc:  # noqa: BLE001
                info["tried"].append({"url": url, "result": "error %r" % (exc,)})
                continue
            info["tried"].append({"url": url, "result": "read", "zip_bytes": f.size,
                                  "n_members": len(zf.namelist()), "csv_members": names[:40]})
            if chosen:
                _extract(zf, chosen, out)
                info.update(source=zipname, member=chosen, url=url, range_requests=f.requests,
                            sha256=sha256(out))
                return out, info
            break
    if allow_full:
        for tmpl in urls:
            url = tmpl.format(name=bird + "_data.zip")
            zpath = os.path.join(data_dir, bird + "_data.zip")
            try:
                if not os.path.exists(zpath):
                    download(url, zpath)
                with zipfile.ZipFile(zpath) as zf:
                    names, chosen = find_annotation(zf)
                    info["tried"].append({"url": url, "result": "full download",
                                          "csv_members": names[:40]})
                    if chosen:
                        _extract(zf, chosen, out)
                        info.update(source="full download", member=chosen, url=url,
                                    sha256=sha256(out))
                        return out, info
                break
            except Exception as exc:  # noqa: BLE001
                info["tried"].append({"url": url, "result": "full download error %r" % (exc,)})
    return None, info


def load_songs(path):
    """Songs (one per audio file, in file-name order) as lists of labels in onset order."""
    by_file = defaultdict(list)
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rd = csv.DictReader(fh)
        rd.fieldnames = [c.strip() for c in rd.fieldnames]
        key = "audio_file" if "audio_file" in rd.fieldnames else "audio_path"
        for row in rd:
            lab = (row.get("label") or "").strip()
            if not lab:
                continue
            try:
                t = float(row["onset_s"])
            except (TypeError, ValueError, KeyError):
                continue
            by_file[(row.get(key) or "").strip()].append((t, lab))
    return [[lab for _, lab in sorted(by_file[k], key=lambda p: p[0])] for k in sorted(by_file)]


# ----------------------------------------------------------------------------- units and nulls

def phrases(seq):
    """Collapse runs of the same syllable: [(type, run length), ...]."""
    out = []
    for s in seq:
        if out and out[-1][0] == s:
            out[-1][1] += 1
        else:
            out.append([s, 1])
    return [(t, n) for t, n in out]


def kgram_corpus(enc, groups, order, rng):
    return surrogates.surrogate_corpus(enc, groups, order, rng)[0]


def semi_markov_corpus(enc, groups, order, rng, max_redraw=20):
    """Per bird: memory-`order` chain over phrase types (k-gram with back-off, fitted to that bird's
    phrase-type sequences); each phrase's length drawn from that bird's observed lengths for that
    type; a drawn type equal to the previous one is redrawn up to max_redraw times. Each song keeps
    its first `order` phrase types and its syllable count (the last phrase is cut to fit)."""
    out = [None] * len(enc)
    for _, idx in surrogates.group_indices(len(enc), groups).items():
        ph = [phrases(enc[i]) for i in idx]
        model = surrogates.KGramModel([[t for t, _ in p] for p in ph], order)
        lens = defaultdict(list)
        for p in ph:
            for t, n in p:
                lens[t].append(n)
        for i, p in zip(idx, ph):
            target = len(enc[i])
            hist = [t for t, _ in p[:order]]
            seq = []
            for t in hist:
                seq.extend([t] * rng.choice(lens[t]))
            while len(seq) < target:
                t = model.next_symbol(hist, rng)
                tries = 0
                while hist and t == hist[-1] and tries < max_redraw:
                    t = model.next_symbol(hist, rng)
                    tries += 1
                hist.append(t)
                seq.extend([t] * rng.choice(lens[t]))
            out[i] = seq[:target]
    return out


def score(seqs, distances, sd, backend="auto"):
    sig = estimator.sig_curve(seqs, distances, seed=sd, backend=backend)
    return fit.fit_curve(distances, sig, backend=backend if backend != "numpy" else "auto"), sig


def arm_headline(obs, rows, alpha=ALPHA):
    """Like mi_decay_null's headline, but an order with too few surrogates makes the arm UNGRADED
    instead of counting as beaten."""
    if obs.get("best") is None:
        return "NO_FIT", None
    if not obs.get("fire_strong"):
        return "NO_FIRE", None
    for row in sorted(rows, key=lambda r: r["order"]):
        if not row.get("graded"):
            return "UNGRADED", None
        if row["p_gap"] is not None and row["p_gap"] > alpha:
            return "MATCHED_BY_FINITE_MEMORY", row["order"]
    return "EXCEEDS_TESTED_FINITE_MEMORY", None


def describe(songs):
    ph = [phrases(s) for s in songs]
    lengths = [n for p in ph for _, n in p]
    sl = sorted(len(s) for s in songs)
    return {"n_songs": len(songs), "n_syllables": sum(sl),
            "n_types": len({x for s in songs for x in s}),
            "n_phrases": len(lengths),
            "mean_phrase_length": (sum(lengths) / len(lengths)) if lengths else None,
            "max_phrase_length": max(lengths) if lengths else None,
            "median_song_syllables": sl[len(sl) // 2] if sl else None,
            "share_songs_over_100_syllables": (sum(1 for x in sl if x > 100) / len(sl)) if sl else None,
            "mean_phrases_per_song": (len(lengths) / len(songs)) if songs else None}


def slim(v):
    return {k: v[k] for k in ("n_points", "best", "fire_best", "fire_strong", "gap", "w", "aicc",
                              "backend")}


# ----------------------------------------------------------------------------- run and grade

def run(data_dir, out_dir, budget_minutes, backend="auto", birds=BIRDS, n_sur=N_SUR, urls=URLS):
    t0 = time.time()
    deadline = t0 + 60 * budget_minutes
    os.makedirs(out_dir, exist_ok=True)
    res = {"stage": "10-canary", "seed": SEED, "n_surrogates_planned": n_sur, "data": {},
           "describe": {}, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    songs, groups = [], []
    for b in birds:
        path, info = fetch_bird(b, data_dir, urls=urls)
        res["data"][b] = info
        print("data", b, json.dumps({k: info.get(k) for k in ("source", "member", "sha256")}),
              flush=True)
        if path is None:
            res["data_stop"] = "no annotation CSV for %s" % b
            _save(out_dir, res)
            print("DATA_STOP", res["data_stop"], flush=True)
            return 3
        s = [x for x in load_songs(path) if x]
        res["describe"][b] = describe(s)
        songs.extend(s)
        groups.extend([b] * len(s))
    res["describe"]["all"] = describe(songs)
    print("describe", json.dumps(res["describe"]["all"]), flush=True)
    enc, symbols = estimator.encode(songs)
    ph_enc = [[t for t, _ in phrases(s)] for s in enc]
    units = {"syllable": (enc, SYL_DISTANCES), "phrase": (ph_enc, PHRASE_DISTANCES)}
    rng0 = surrogates.rng_for(SEED, "observed")
    obs = {}
    for unit, (seqs, dist) in units.items():
        v, sig = score(seqs, dist, rng0.randrange(2 ** 32), backend)
        obs[unit] = v
        res["observed_" + unit] = slim(v)
        res["observed_" + unit + "_sig"] = sig
        print("observed", unit, json.dumps(slim(v)), flush=True)
    res["per_bird"] = {}
    for b in birds:
        bseqs = [s for s, g in zip(enc, groups) if g == b]
        v, sig = score(bseqs, SYL_DISTANCES, surrogates.rng_for(SEED, "bird", b).randrange(2 ** 32),
                       backend)
        res["per_bird"][b] = {"verdict": slim(v), "sig": sig}
        print("observed bird", b, json.dumps(slim(v)), flush=True)
    _save(out_dir, res)
    cells = [(arm, unit, kind, k) for arm, unit, kind, orders in ARMS for k in orders]
    gaps = {(arm, k): [] for arm, _, _, k in cells}
    fires = {(arm, k): 0 for arm, _, _, k in cells}
    stopped = None
    for i in range(n_sur):
        for arm, unit, kind, k in cells:
            if time.time() > deadline:
                stopped = "budget reached at surrogate %d" % i
                break
            seqs, dist = units[unit]
            rng = surrogates.rng_for(SEED, arm, k, i)
            if kind == "semi":
                sur = semi_markov_corpus(seqs, groups, k, rng)
            else:
                sur = kgram_corpus(seqs, groups, k, rng)
            v, _ = score(sur, dist, rng.randrange(2 ** 32), backend)
            gaps[(arm, k)].append(v["gap"])
            fires[(arm, k)] += int(bool(v["fire_strong"]))
        if stopped:
            break
        print("surrogate round", i + 1, "done at", round((time.time() - t0) / 60, 1), "min", flush=True)
        res["arms"] = _arms(obs, gaps, fires)
        _save(out_dir, res)
    res["arms"] = _arms(obs, gaps, fires)
    res["stopped"] = stopped
    res["minutes"] = round((time.time() - t0) / 60, 1)
    res["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    _save(out_dir, res)
    for arm in res["arms"]:
        print("ARM", arm, res["arms"][arm]["headline"], res["arms"][arm]["matched_at_order"], flush=True)
    return 0


def _arms(obs, gaps, fires):
    out = {}
    for arm, unit, _, orders in ARMS:
        rows = []
        for k in orders:
            g = gaps[(arm, k)]
            graded = len(g) >= MIN_SUR
            rows.append({"order": k, "n": len(g), "fires": fires[(arm, k)], "gaps": g,
                         "graded": graded,
                         "p_gap": cal.p_value(obs[unit]["gap"], g) if graded else None})
        head, km = arm_headline(obs[unit], rows)
        out[arm] = {"unit": unit, "rows": rows, "headline": head, "matched_at_order": km}
    return out


def _save(out_dir, res):
    p = os.path.join(out_dir, "stage10_results.json")
    with open(p + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    os.replace(p + ".tmp", p)


def grade_results(res):
    """Outcome of each registered prediction (True/False, or None = ungraded) and the Brier score."""
    arms = res.get("arms", {})
    syl = res.get("observed_syllable") or {}
    ph = res.get("observed_phrase") or {}
    fires_syl = syl.get("fire_strong") if syl.get("best") is not None else None
    out = {}
    out["P1"] = fires_syl
    b = arms.get("B", {}).get("headline")
    d = arms.get("D", {}).get("headline")
    out["P2"] = None if (fires_syl is not True or b in (None, "UNGRADED")) else b == "EXCEEDS_TESTED_FINITE_MEMORY"
    out["P3"] = None if (fires_syl is not True or d in (None, "UNGRADED")) else d == "MATCHED_BY_FINITE_MEMORY"
    out["P4"] = ph.get("fire_strong") if ph.get("best") is not None else None
    per = res.get("per_bird") or {}
    if per and len(per) == len(BIRDS) and all(per[x]["verdict"].get("best") is not None for x in per):
        out["P5"] = all(bool(per[x]["verdict"].get("fire_strong")) for x in per)
    else:
        out["P5"] = None
    terms = [(p - (1.0 if out[k] else 0.0)) ** 2 for k, _, p in PREDICTIONS if out[k] is not None]
    brier = (sum(terms) / len(terms)) if terms else None
    return {"outcomes": out, "n_graded": len(terms), "brier": brier,
            "predictions": [{"id": k, "name": n, "prob": p, "outcome": out[k]} for k, n, p in PREDICTIONS],
            "arms": {a: {"headline": v["headline"], "matched_at_order": v["matched_at_order"],
                         "n_by_order": {str(r["order"]): r["n"] for r in v["rows"]},
                         "fires_by_order": {str(r["order"]): r["fires"] for r in v["rows"]},
                         "p_by_order": {str(r["order"]): r["p_gap"] for r in v["rows"]}}
                     for a, v in arms.items()}}


def grade(out_dir):
    with open(os.path.join(out_dir, "stage10_results.json"), encoding="utf-8") as fh:
        res = json.load(fh)
    g = grade_results(res)
    with open(os.path.join(out_dir, "stage10_grade.json"), "w", encoding="utf-8") as fh:
        json.dump(g, fh, indent=1)
    for p in g["predictions"]:
        print("PREDICTION", p["id"], p["name"], "prob", p["prob"], "outcome", p["outcome"])
    print("BRIER", g["brier"], "graded", g["n_graded"])
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--data-dir", required=True)
    r.add_argument("--out-dir", required=True)
    r.add_argument("--budget-minutes", type=float, default=600)
    g = sub.add_parser("grade")
    g.add_argument("--out-dir", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "run":
        return run(a.data_dir, a.out_dir, a.budget_minutes)
    return grade(a.out_dir)


if __name__ == "__main__":
    sys.exit(main())
