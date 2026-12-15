# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Stage 10G of birdsong-mi-decay-test: the canary length ladder (pre-registered in
stage10g-canary/AMENDMENT-10G-CANARY-LENGTH-LADDER.md, committed together with this code on
2026-12-15, before any 10G output existed).

Across stages 10-10E, 0 of 507 finite-state copies of the three Cohen et al. canaries fired the
composite "hierarchy" verdict (real AICc gap 100.357). Every copy changed two things at once: the
ORDER of phrase types (drawn from a fitted chain) and the LENGTH of every phrase (how many times
the syllable is repeated, drawn from the bird's lengths for the type, or for the previous type and
the type). Stage 10C showed the long-range signal dies when phrase order inside a song is shuffled.
Nobody has yet asked the mirror question: keep every real song's phrase order exactly and redraw
only the lengths. That is this stage. No model of order is fitted; the real order is used.

Cells (39 whole-corpus copies each, round-robin; each bird's length pools are its own; every song
keeps its real sequence of phrase types, so only run lengths change; a song's length in syllables
is whatever the redrawn lengths add up to):

  ID   the real corpus untouched, scored again with a new shuffle seed for each copy. Positive
       control, and the first measurement of how much the shuffle draw alone moves the canary gap.
  LN   each phrase's length redrawn (with replacement) from the bird's phrases with the same
       (previous type, type, next type), song start and song end counting as neighbours; pools
       with fewer than 5 phrases fall back to LP's pool, then LT's.
  LP   redrawn from the bird's phrases with the same (previous type, type); below 5 phrases, LT's
       pool. This is exactly the length rule of the FO, SA1, E7 and E15 copies.
  LT   redrawn from the bird's phrases of the same type.

Measurement (registered, no fitting): plug-in mutual information (nats) between the phrase types
k phrases apart inside a song, k = 1..8, per bird and pair-weighted over birds, for the real corpus
and for 3 corpora each of the stage-10B E7 chain and the stage-10F first-order chain. It shows from
the other side whether the chains already reproduce the real phrase-order information.

There is no separate self-check job: ID is the positive control (the untouched corpus through the
same code path) and stage 10C's phrase shuffle is the negative one. The rungs' meaning is tested
deterministically in test_stage10g.py on toy songs whose lengths depend on a known context.

  python stage10g.py run --data-dir DATA --out-dir OUT [--budget-minutes 600]
  python stage10g.py grade --real OUT/stage10g_real.json --out G.json
"""
import argparse
import json
import math
import os
import shutil
import statistics
import sys
import time
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
_P = os.path.join(ROOT, "stage10f-canary")
if _P not in sys.path:
    sys.path.insert(0, _P)

import stage10f as f  # noqa: E402  (also puts stage10b-canary and stage10-canary on the path)

b = f.b
s10 = b.s10
surrogates = f.surrogates
BOS = b.BOS
EOS = -2
SEED = 20261216
TAG = "ladder10g"
N_SUR = 39
MIN_LEN = 5
N_REF = 3
LAGS = list(range(1, 9))
LAG_CHECK = 4
LAG_SHARE = 0.8
D_CHECK = 70
SIG70_MIDPOINT = 0.1127  # halfway between the real 0.1549 and the E15 copies' 0.0705 (stage 10E)
SD_LIMIT = 10.0
REAL_GAP_REGISTERED = 100.357
NAME = "stage10g_real.json"
CELLS = ("ID", "LN", "LP", "LT")
PREDICTIONS = (("Z1", "observed_gap_within_0.01", 0.95),
               ("Z2", "ID_fires_in_every_copy", 0.90),
               ("Z3", "ID_gap_sd_below_10", 0.70),
               ("Z4", "LN_keeps_verdict", 0.55),
               ("Z5", "LP_keeps_verdict", 0.45),
               ("Z6", "LT_keeps_verdict", 0.40),
               ("Z7", "LP_signal_at_d70_above_0.1127", 0.50),
               ("Z8", "fires_monotone_LT_LP_LN_ID", 0.75),
               ("Z9", "E7_phrase_lag4_mi_at_least_0.8_of_real", 0.65),
               ("Z10", "FO_phrase_lag4_mi_at_least_0.8_of_real", 0.20))


# ----------------------------------------------------------------------------- the ladder

class LadderGen:
    """Copies of a corpus that keep every song's phrase-type order and redraw phrase lengths from
    the same bird's phrases sharing a context (see the module docstring for the four cells)."""

    def __init__(self, cell, enc, groups):
        if cell not in CELLS:
            raise ValueError(cell)
        self.cell = cell
        self.enc = enc
        self.n = len(enc)
        self.birds = b.bird_phrases(enc, groups)
        self.pools = {}
        self.sizes = []
        for g, (idx, ph) in self.birds.items():
            by_t, by_p, by_n = defaultdict(list), defaultdict(list), defaultdict(list)
            for song in ph:
                for k, (t, m) in enumerate(song):
                    prev, nxt = self.neighbours(song, k)
                    by_t[t].append(int(m))
                    by_p[(prev, t)].append(int(m))
                    by_n[(prev, t, nxt)].append(int(m))
            self.pools[g] = (dict(by_t), dict(by_p), dict(by_n))
        self.levels = Counter()
        self.n_phrases = 0
        for g, (idx, ph) in self.birds.items():
            for song in ph:
                for k in range(len(song)):
                    self.levels[self.pool(g, song, k)[0]] += 1
                    self.n_phrases += 1

    @staticmethod
    def neighbours(song, k):
        prev = song[k - 1][0] if k > 0 else BOS
        nxt = song[k + 1][0] if k + 1 < len(song) else EOS
        return prev, nxt

    def pool(self, g, song, k):
        """(level, lengths) the length of phrase k of this song is drawn from. Levels: "own" (ID),
        "N" (previous type, type, next type), "P" (previous type, type), "T" (type)."""
        t, m = song[k]
        if self.cell == "ID":
            return "own", [int(m)]
        by_t, by_p, by_n = self.pools[g]
        prev, nxt = self.neighbours(song, k)
        if self.cell == "LN":
            v = by_n.get((prev, t, nxt), ())
            if len(v) >= MIN_LEN:
                return "N", v
        if self.cell in ("LN", "LP"):
            v = by_p.get((prev, t), ())
            if len(v) >= MIN_LEN:
                return "P", v
        return "T", by_t[t]

    def corpus(self, rng):
        if self.cell == "ID":
            out = [list(s) for s in self.enc]
        else:
            out = [None] * self.n
            for g, (idx, ph) in self.birds.items():
                for i, song in zip(idx, ph):
                    seq = []
                    for k in range(len(song)):
                        seq.extend([song[k][0]] * rng.choice(self.pool(g, song, k)[1]))
                    out[i] = seq
        self.sizes.append(sum(len(s) for s in out))
        return out

    def describe(self):
        return {"cell": self.cell, "n_songs": self.n, "n_phrases": self.n_phrases,
                "levels": dict(sorted(self.levels.items())),
                "birds": {str(g): {"n_types": len(p[0]), "n_prev_type_pools": len(p[1]),
                                   "n_neighbour_pools": len(p[2])}
                          for g, p in self.pools.items()}}


# ----------------------------------------------------------------------------- phrase-lag information

def lag_mi(type_seqs, lag):
    """(plug-in mutual information in nats, number of pairs) between the items `lag` apart inside
    one sequence, pairs pooled over the sequences. (None, 0) without pairs."""
    lag = int(lag)
    joint = Counter()
    for s in type_seqs:
        for k in range(len(s) - lag):
            joint[(s[k], s[k + lag])] += 1
    n = sum(joint.values())
    if n == 0:
        return None, 0
    px, py = Counter(), Counter()
    for (x, y), c in joint.items():
        px[x] += c
        py[y] += c
    mi = 0.0
    for (x, y), c in sorted(joint.items()):
        mi += (c / n) * math.log(c * n / (px[x] * py[y]))
    return mi, n


def phrase_lag_curve(seqs, groups, lags=None):
    """Phrase-type information at each phrase lag: per bird, and "weighted" = the birds' values
    averaged with their pair counts as weights (birds are never mixed inside one table)."""
    lags = LAGS if lags is None else [int(x) for x in lags]
    tot, cnt, birds = [0.0] * len(lags), [0] * len(lags), {}
    for g, idx in surrogates.group_indices(len(seqs), groups).items():
        types = [[t for t, _ in s10.phrases(seqs[i])] for i in idx]
        mis, ns = [], []
        for j, lag in enumerate(lags):
            mi, n = lag_mi(types, lag)
            mis.append(mi)
            ns.append(n)
            if mi is not None:
                tot[j] += mi * n
                cnt[j] += n
        birds[str(g)] = {"mi": mis, "n_pairs": ns}
    return {"lags": list(lags), "birds": birds, "n_pairs": cnt,
            "weighted": [(tot[j] / cnt[j]) if cnt[j] else None for j in range(len(lags))]}


def _mean_cols(curves):
    out = []
    for col in zip(*curves):
        v = [x for x in col if x is not None]
        out.append((sum(v) / len(v)) if v else None)
    return out


def reference_curves(enc, groups, n=N_REF, lags=None):
    """Phrase-lag information of copies from the stage-10B E7 chain and the stage-10F first-order
    chain (n corpora each), made exactly as in those stages. Measurement only."""
    lens = [len(s) for s in enc]
    birds = b.bird_phrases(enc, groups)
    e7 = {g: b.TypeChainGen(ph, order=b.MAX_ORDER_E) for g, (idx, ph) in birds.items()}
    fo = f.CellGen("FO", enc, groups)
    out = {}
    for name in ("E7", "FO"):
        curves = []
        for i in range(int(n)):
            rng = surrogates.rng_for(SEED, "lag-reference", name, i)
            if name == "E7":
                cp = [None] * len(enc)
                for g, (idx, ph) in birds.items():
                    for j in idx:
                        cp[j] = e7[g].song(lens[j], rng)
            else:
                cp = fo.corpus(rng)
            curves.append(phrase_lag_curve(cp, groups, lags)["weighted"])
        out[name] = {"n_corpora": int(n), "weighted": curves, "mean": _mean_cols(curves)}
    return out


# ----------------------------------------------------------------------------- run

def _copy_manifest(out_dir):
    m = os.path.join(HERE, "fetch_manifest.json")
    if os.path.exists(m):
        shutil.copyfile(m, os.path.join(out_dir, "fetch_manifest.json"))


def run(data_dir, out_dir, budget_minutes, backend="auto", birds=None, n_sur=None, urls=None,
        n_ref=N_REF):
    n_sur = N_SUR if n_sur is None else n_sur
    t0 = time.time()
    deadline = t0 + 60 * float(budget_minutes)
    os.makedirs(out_dir, exist_ok=True)
    _copy_manifest(out_dir)
    res = {"stage": "10G-canary-length-ladder", "seed": SEED, "rounds_seed": f.SEED, "tag": TAG,
           "n_copies_planned": n_sur, "min_len": MIN_LEN, "versions": f._versions(),
           "started": f._now()}
    enc, groups, symbols, info = f._load(data_dir, birds, urls)
    res["data"] = info
    if enc is None:
        res["data_stop"] = "annotation CSV missing"
        f._save(out_dir, NAME, res)
        print("DATA_STOP", flush=True)
        return 3
    res["n_songs"], res["n_syllables"] = len(enc), sum(len(s) for s in enc)
    res["distances"] = [int(d) for d in s10.SYL_DISTANCES]
    v, sig = b.score(enc, surrogates.rng_for(s10.SEED, "observed").randrange(2 ** 32), backend)
    res["observed"], res["observed_reach"], res["observed_sig"] = v, b.reach(sig), sig
    print("observed", json.dumps(v), flush=True)
    res["repeat"] = f.repeat_counts(enc)
    res["phrase_lag"] = {"real": phrase_lag_curve(enc, groups)}
    print("phrase-lag real", res["phrase_lag"]["real"]["weighted"], flush=True)
    f._save(out_dir, NAME, res)
    res["phrase_lag"]["copies"] = reference_curves(enc, groups, n_ref)
    for name, r in res["phrase_lag"]["copies"].items():
        print("phrase-lag", name, r["mean"], flush=True)
    gens = {c: LadderGen(c, enc, groups) for c in CELLS}
    res["generators"] = {c: gens[c].describe() for c in CELLS}
    for c in CELLS:
        print("generator", c, json.dumps(res["generators"][c]["levels"]), flush=True)

    def save():
        res["copy_n_syllables"] = {c: list(gens[c].sizes) for c in CELLS}
        f._save(out_dir, NAME, res)

    save()
    units = [{"key": c, "holder": res, "cell": c, "gen": gens[c], "obs_gap": v.get("gap")}
             for c in CELLS]
    res["stopped"] = f.rounds(units, TAG, deadline, n_sur, backend, t0, save)
    res["minutes"] = round((time.time() - t0) / 60, 1)
    res["finished"] = f._now()
    save()
    for c, row in res["cells"].items():
        print("CELL", c, "n", row["n"], "fires", row["fires"], "max_gap", row["max_gap"], flush=True)
    return 0


# ----------------------------------------------------------------------------- grading

def _row(rows, c):
    r = (rows or {}).get(c) or {}
    return r if r.get("graded") else None


def keeps(rows, c):
    """True if at least half the cell's copies fire the strong verdict (None if not graded)."""
    r = _row(rows, c)
    return None if r is None else (2 * r["fires"] >= r["n"])


def headline(real):
    obs = (real or {}).get("observed") or {}
    if obs.get("best") is None:
        return "NO_FIT"
    if not obs.get("fire_strong"):
        return "NO_FIRE"
    rows = real.get("cells") or {}
    k = {c: keeps(rows, c) for c in CELLS}
    if any(x is None for x in k.values()):
        return "UNGRADED"
    if not k["ID"]:
        return "REAL_VERDICT_SEED_FRAGILE"
    if k["LT"]:
        return "ORDER_ALONE_KEEPS_VERDICT"
    if k["LP"]:
        return "NEEDS_LENGTH_GIVEN_PREVIOUS_TYPE"
    if k["LN"]:
        return "NEEDS_LENGTH_GIVEN_NEIGHBOURS"
    return "NEEDS_DEEPER_LENGTH_CONTEXT"


def _gaps(rows, c):
    r = _row(rows, c)
    return [] if r is None else [x for x in (r.get("gaps") or []) if x is not None]


def _sd(xs):
    return statistics.stdev(xs) if len(xs) >= 2 else None


def _median(xs):
    return statistics.median(xs) if xs else None


def _at(curve, distances, d):
    if not curve or not distances or d not in distances:
        return None
    i = distances.index(d)
    return curve[i] if i < len(curve) else None


def _lag_share(real, name):
    """Copies' mean phrase-lag information at LAG_CHECK divided by the real one (None if missing)."""
    pl = (real or {}).get("phrase_lag") or {}
    r = pl.get("real") or {}
    c = ((pl.get("copies") or {}).get(name) or {}).get("mean")
    x, y = _at(r.get("weighted"), r.get("lags"), LAG_CHECK), _at(c, r.get("lags"), LAG_CHECK)
    if x is None or y is None or x <= 0:
        return None
    return y / x


def grade_results(real):
    real = real or {}
    obs = real.get("observed") or {}
    rows = real.get("cells") or {}
    dist = real.get("distances") or []
    curves = real.get("mean_sig_curve") or {}
    out = {}
    out["Z1"] = (abs(obs["gap"] - REAL_GAP_REGISTERED) < 0.01) if obs.get("gap") is not None else None
    rid = _row(rows, "ID")
    out["Z2"] = None if rid is None else (rid["fires"] == rid["n"])
    sd = _sd(_gaps(rows, "ID"))
    out["Z3"] = None if sd is None else (sd < SD_LIMIT)
    out["Z4"], out["Z5"], out["Z6"] = keeps(rows, "LN"), keeps(rows, "LP"), keeps(rows, "LT")
    lp70 = _at(curves.get("LP"), dist, D_CHECK)
    out["Z7"] = None if (lp70 is None or _row(rows, "LP") is None) else (lp70 > SIG70_MIDPOINT)
    fr = [None if _row(rows, c) is None else rows[c]["fires"] for c in ("LT", "LP", "LN", "ID")]
    out["Z8"] = None if None in fr else (fr[0] <= fr[1] <= fr[2] <= fr[3])
    e7, fo = _lag_share(real, "E7"), _lag_share(real, "FO")
    out["Z9"] = None if e7 is None else (e7 >= LAG_SHARE)
    out["Z10"] = None if fo is None else (fo >= LAG_SHARE)
    terms = [(p - (1.0 if out[k] else 0.0)) ** 2 for k, _, p in PREDICTIONS if out[k] is not None]
    med_id = _median(_gaps(rows, "ID"))
    med = {c: _median(_gaps(rows, c)) for c in CELLS}
    return {"headline": headline(real), "observed_gap": obs.get("gap"), "outcomes": out,
            "n_graded": len(terms), "brier": (sum(terms) / len(terms)) if terms else None,
            "predictions": [{"id": k, "name": n, "prob": p, "outcome": out[k]}
                            for k, n, p in PREDICTIONS],
            "fires_by_cell": {c: rows[c].get("fires") for c in rows},
            "n_by_cell": {c: rows[c].get("n") for c in rows},
            "median_gap_by_cell": med,
            "share_of_ID_median_gap": {c: (med[c] / med_id) if (med[c] is not None and med_id) else None
                                       for c in CELLS},
            "ID_gap_sd": sd,
            "ID_gap_min_max": [min(_gaps(rows, "ID"), default=None), max(_gaps(rows, "ID"), default=None)],
            "signal_at_d70": {"real": _at(real.get("observed_sig"), dist, D_CHECK),
                              **{c: _at(curves.get(c), dist, D_CHECK) for c in CELLS}},
            "phrase_lag4_share_of_real": {"E7": e7, "FO": fo}}


def grade(real_path, out_path):
    with open(real_path, encoding="utf-8") as fh:
        real = json.load(fh)
    g = grade_results(real)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(g, fh, indent=1)
    print("HEADLINE", g["headline"])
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
    g.add_argument("--real", required=True)
    g.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "run":
        return run(a.data_dir, a.out_dir, a.budget_minutes)
    return grade(a.real, a.out)


if __name__ == "__main__":
    sys.exit(main())
