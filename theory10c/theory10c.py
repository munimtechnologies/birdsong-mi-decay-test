# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""THEORY-10C check (theory10c/THEORY-10C-EXCHANGEABLE-SONGS.md).

Proposition 1: if the order of syllables inside every sequence is exchangeable given the
sequence's contents, the signal MI(d) - shuffled baseline(d) of Sainburg et al. (2019) is symmetric
about 0 at every d, whatever song-level state sets the contents. Proposition 2: a song clock
(syllable probabilities that depend only on relative position in the song, no memory) gives a
positive, slowly varying signal.

Worlds, built from the real canary corpus of stages 10-10C (20 replicates each, round-robin):
  X1   every real song with its syllables shuffled uniformly
  X2   8 song classes with disjoint 6-syllable alphabets, i.i.d. within a song, real lengths
  C10  per-bird song clock fitted to the real songs (syllable distribution in each tenth of
       the song), independent draws, real lengths

  python theory10c.py run --data-dir DATA --out-dir OUT [--budget-minutes 300]
  python theory10c.py grade --res OUT/theory10c.json --out G.json
"""
import argparse
import bisect
import json
import math
import os
import random
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (os.path.join(ROOT, "stage10-canary"), os.path.join(ROOT, "stage10b-canary")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

TAG = "theory10c-20261205"
N_REP = 20
MIN_REP = 10
WORLDS = ("X1", "X2", "C10")
N_BINS = 10
N_CLASSES = 8
CLASS_ALPHABET = 6
POS_BIN = 10
POS_CAP = 20
DISTANCES = list(range(1, 101))
REAL_GAP = 100.357
SIG_AT = (1, 2, 5, 10, 20, 50, 100)
PREDICTIONS = (("T1", "X1_null", 0.90),
               ("T2", "X2_null", 0.90),
               ("T3", "C10_positive_80", 0.75),
               ("T4", "C10_fires_half", 0.35),
               ("T5", "C10_mean_gap_below_real", 0.90))


def rng_for(*tags):
    return random.Random(TAG + "|" + "|".join(str(t) for t in tags))


# ----------------------------------------------------------------------------- worlds

def shuffle_songs(enc, rng):
    out = []
    for s in enc:
        s2 = list(s)
        rng.shuffle(s2)
        out.append(s2)
    return out


def class_songs(lengths, rng, n_classes=N_CLASSES, alphabet=CLASS_ALPHABET):
    out = []
    for n in lengths:
        base = rng.randrange(n_classes) * alphabet
        out.append([base + rng.randrange(alphabet) for _ in range(int(n))])
    return out


def pos_bin(t, n, n_bins=N_BINS):
    return min(n_bins - 1, (int(t) * n_bins) // int(n))


class ClockModel:
    """Per-bird syllable distribution in each of n_bins relative-position bins of a song."""

    def __init__(self, enc, groups, n_bins=N_BINS):
        self.n_bins = n_bins
        counts = {}
        for s, g in zip(enc, groups):
            n = len(s)
            for t, x in enumerate(s):
                counts.setdefault((g, pos_bin(t, n, n_bins)), Counter())[x] += 1
        self.tables = {}
        for key, c in counts.items():
            items = sorted(c.items())
            tot = float(sum(v for _, v in items))
            cum, acc = [], 0
            for _, v in items:
                acc += v
                cum.append(acc / tot)
            cum[-1] = 1.0
            self.tables[key] = ([x for x, _ in items], cum)

    def probs(self, g, b):
        syms, cum = self.tables[(g, b)]
        out, prev = {}, 0.0
        for x, c in zip(syms, cum):
            out[x] = c - prev
            prev = c
        return out

    def song(self, g, n, rng):
        out = []
        for t in range(int(n)):
            syms, cum = self.tables[(g, pos_bin(t, n, self.n_bins))]
            i = bisect.bisect_left(cum, rng.random())
            out.append(syms[min(i, len(syms) - 1)])
        return out


# ----------------------------------------------------------------------------- descriptives

def plugin_mi(pairs):
    """Plug-in mutual information (bits) of a list of (x, y) pairs."""
    cxy = Counter(pairs)
    cx, cy, n = Counter(), Counter(), 0
    for (x, y), c in cxy.items():
        cx[x] += c
        cy[y] += c
        n += c
    if n == 0:
        return float("nan")
    return sum(c / n * math.log2(c * n / (cx[x] * cy[y])) for (x, y), c in cxy.items())


def positional_mi(enc, groups):
    out = {}
    for g in sorted(set(groups), key=str):
        dec, start, end = [], [], []
        for s, gg in zip(enc, groups):
            if gg != g:
                continue
            n = len(s)
            for t, x in enumerate(s):
                dec.append((x, pos_bin(t, n)))
                start.append((x, min(t // POS_BIN, POS_CAP)))
                end.append((x, min((n - 1 - t) // POS_BIN, POS_CAP)))
        out[str(g)] = {"tenths": round(plugin_mi(dec), 6), "from_start": round(plugin_mi(start), 6),
                       "from_end": round(plugin_mi(end), 6), "n_syllables": len(dec)}
    return out


def length_summary(lengths):
    s = sorted(lengths)
    n = len(s)
    if n == 0:
        return {}
    return {"n": n, "mean": round(sum(s) / n, 3), "median": s[n // 2], "min": s[0], "max": s[-1],
            "share_over_100": round(sum(1 for x in s if x > 100) / n, 4)}


# ----------------------------------------------------------------------------- scoring

def score(seqs, sd):
    """Same estimator and fit as stage10.score, also returning the raw MI curve."""
    import stage10 as s10
    from mi_decay_null import estimator, fit
    mis, base = estimator.mi_curve(seqs, DISTANCES, seed=sd, n_shuff=1, backend="auto")
    sig = [m - b for m, b in zip(mis, base)]
    v = fit.fit_curve(DISTANCES, sig, backend="auto")
    return s10.slim(v), sig, mis


def _mean(xs):
    xs = [x for x in xs if x is not None and not (isinstance(x, float) and math.isnan(x))]
    return sum(xs) / len(xs) if xs else None


def _se(xs):
    xs = [x for x in xs if x is not None and not (isinstance(x, float) and math.isnan(x))]
    n = len(xs)
    if n < 2:
        return None
    m = sum(xs) / n
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1) / n)


def summarize(rows, sums, raws):
    out = {}
    for w, rs in rows.items():
        n = len(rs)
        gaps = [r["gap"] for r in rs if r["gap"] is not None]
        curve = [x / n for x in sums[w]] if n else []
        raw = [x / n for x in raws[w]] if n else []
        out[w] = {"n": n, "n_with_gap": len(gaps), "fires": sum(1 for r in rs if r["fire_strong"]),
                  "gaps": gaps, "mean_gap": _mean(gaps), "max_gap": max(gaps) if gaps else None,
                  "sig_grand_mean": _mean([r["sig_mean"] for r in rs]),
                  "sig_grand_se": _se([r["sig_mean"] for r in rs]),
                  "mean_curve_n_positive": sum(1 for x in curve if x > 0),
                  "mean_sig_curve": [round(x, 8) for x in curve],
                  "mean_raw_mi_curve": [round(x, 8) for x in raw],
                  "replicates": rs}
    return out


def _null_ok(row):
    if row["n_with_gap"] < MIN_REP:
        return None
    m, se = row["sig_grand_mean"], row["sig_grand_se"]
    if m is None:
        return None
    within = (abs(m) <= 3 * se) if se else (m == 0)
    return bool(row["fires"] <= 2 and within)


def grade_predictions(worlds):
    ev = {}
    ev["X1_null"] = _null_ok(worlds["X1"]) if "X1" in worlds else None
    ev["X2_null"] = _null_ok(worlds["X2"]) if "X2" in worlds else None
    c = worlds.get("C10")
    if c is not None and c["n_with_gap"] >= MIN_REP:
        ev["C10_positive_80"] = c["mean_curve_n_positive"] >= 80
        ev["C10_fires_half"] = 2 * c["fires"] >= c["n"]
        ev["C10_mean_gap_below_real"] = c["mean_gap"] < REAL_GAP
    else:
        ev["C10_positive_80"] = ev["C10_fires_half"] = ev["C10_mean_gap_below_real"] = None
    rows, briers = [], []
    for pid, key, p in PREDICTIONS:
        o = ev.get(key)
        b = None if o is None else round((p - (1.0 if o else 0.0)) ** 2, 6)
        if b is not None:
            briers.append(b)
        rows.append({"id": pid, "event": key, "p": p, "outcome": o, "brier": b})
    return {"predictions": rows, "n_graded": len(briers),
            "brier": round(sum(briers) / len(briers), 6) if briers else None}


# ----------------------------------------------------------------------------- run

def _save(path, res):
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    os.replace(path + ".tmp", path)


def run(data_dir, out_dir, budget_minutes, n_rep=N_REP):
    import stage10b as b
    s10 = b.s10
    t0 = time.time()
    deadline = t0 + 60 * float(budget_minutes)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "theory10c.json")
    man = os.path.join(HERE, "fetch_manifest.json")
    res = {"stage": "THEORY-10C", "tag": TAG, "n_rep_planned": n_rep,
           "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    if os.path.exists(man):
        with open(man, encoding="utf-8") as fh:
            res["fetch_manifest"] = json.load(fh)
    enc, groups, symbols, info = b.load_all(data_dir, s10.BIRDS, s10.URLS)
    res["data"] = info
    if enc is None:
        res["data_stop"] = "annotation CSV missing"
        _save(path, res)
        print("DATA_STOP", flush=True)
        return 3
    lengths = [len(s) for s in enc]
    res["n_songs"], res["n_syllables"], res["n_types"] = len(enc), sum(lengths), len(symbols)
    res["song_length"] = length_summary(lengths)
    res["positional_mi_bits"] = positional_mi(enc, groups)
    print("data", res["n_songs"], res["n_syllables"], json.dumps(res["positional_mi_bits"]), flush=True)
    clock = ClockModel(enc, groups)
    gens = {"X1": lambda rng: shuffle_songs(enc, rng),
            "X2": lambda rng: class_songs(lengths, rng),
            "C10": lambda rng: [clock.song(g, len(s), rng) for s, g in zip(enc, groups)]}
    rows = {w: [] for w in WORLDS}
    sums = {w: [0.0] * len(DISTANCES) for w in WORLDS}
    raws = {w: [0.0] * len(DISTANCES) for w in WORLDS}
    stopped = None
    for i in range(n_rep):
        for w in WORLDS:
            if time.time() > deadline:
                stopped = "budget reached at replicate %d" % i
                break
            rng = rng_for(w, i)
            seqs = gens[w](rng)
            v, sig, mis = score(seqs, rng.randrange(2 ** 32))
            sig_clean = [x for x in sig if x is not None and not math.isnan(x)]
            rows[w].append({"gap": v.get("gap"), "fire_strong": bool(v.get("fire_strong")),
                            "best": v.get("best"),
                            "n_positive": sum(1 for x in sig_clean if x > 0),
                            "sig_mean": (sum(sig_clean) / len(sig_clean)) if sig_clean else None,
                            "sig_at": {str(d): sig[d - 1] for d in SIG_AT},
                            "raw_mi_mean": _mean(mis)})
            for k in range(len(DISTANCES)):
                if sig[k] is not None and not math.isnan(sig[k]):
                    sums[w][k] += sig[k]
                if mis[k] is not None and not math.isnan(mis[k]):
                    raws[w][k] += mis[k]
        res["worlds"] = summarize(rows, sums, raws)
        res["minutes"] = round((time.time() - t0) / 60, 1)
        _save(path, res)
        print("round", i + 1, "done at", res["minutes"], "min", flush=True)
        if stopped:
            break
    res["stopped"] = stopped
    res["worlds"] = summarize(rows, sums, raws)
    res["grade"] = grade_predictions(res["worlds"])
    res["minutes"] = round((time.time() - t0) / 60, 1)
    res["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    _save(path, res)
    for w, row in res["worlds"].items():
        print("WORLD", w, "n", row["n"], "fires", row["fires"], "mean_gap", row["mean_gap"],
              "sig_mean", row["sig_grand_mean"], "se", row["sig_grand_se"],
              "n_pos", row["mean_curve_n_positive"], flush=True)
    print("GRADE", json.dumps(res["grade"]), flush=True)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--data-dir", required=True)
    r.add_argument("--out-dir", required=True)
    r.add_argument("--budget-minutes", type=float, default=300)
    r.add_argument("--n-rep", type=int, default=N_REP)
    g = sub.add_parser("grade")
    g.add_argument("--res", required=True)
    g.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "run":
        return run(a.data_dir, a.out_dir, a.budget_minutes, a.n_rep)
    with open(a.res, encoding="utf-8") as fh:
        res = json.load(fh)
    gr = grade_predictions(res["worlds"])
    _save(a.out, gr)
    print(json.dumps(gr, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
