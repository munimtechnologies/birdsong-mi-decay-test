# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Stage 10C of birdsong-mi-decay-test: where does the canary's long-range signal live?
(pre-registered in AMENDMENT-10C-CANARY.md before any 10C output existed).

Stage 10B: pooled song of three canaries fires the composite MI-decay "hierarchy" verdict of
Sainburg et al. (2019) with an AICc gap of 100.36, and none of 156 per-bird finite-state copies
(phrase chains with memory up to 7 phrases, joint type-length chains, 8- and 24-state HMMs)
fired at all. Stage 10C asks two sharper questions with two kinds of copies:

  PS   within-song phrase shuffle: every real song keeps its own phrases (type and length) but
       their order inside the song is drawn uniformly among the orders in which no two
       neighbouring phrases share a type (rejection sampling, exact). A permutation test of
       "phrase order inside a song does not matter to the verdict".
  M8, M24  song-level mixture of phrase chains: each bird's songs are clustered by their
       syllable composition (k-means, 8 or 24 clusters); one E7 chain (stage 10B) is fitted per
       cluster, and each real song is replaced by a song of the same length from its own
       cluster's chain. A finite-state model with one hidden state per song.

Self-check (run-self): world WM is made by M8 from the real birds; M24 copies fitted to the
WORLD must match it. World WP is one PS copy of the real song; PS copies of it must match it.

  python stage10c.py run-real --data-dir DATA --out-dir OUT [--budget-minutes 600]
  python stage10c.py run-self --data-dir DATA --out-dir OUT [--budget-minutes 600]
  python stage10c.py grade --real OUT_REAL/stage10c_real.json --self OUT_SELF/stage10c_self.json --out G.json
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
S10B_DIR = os.path.join(os.path.dirname(HERE), "stage10b-canary")
sys.path.insert(0, S10B_DIR)

import stage10b as b  # noqa: E402  (also puts stage10-canary on the path)
from mi_decay_null import surrogates  # noqa: E402

s10 = b.s10
SEED = 20261205
N_SUR = 39
MIN_SUR = 19
ALPHA = 0.05
K_WORLD = 8
K_CHECK = 24
KM_ITERS = 100
KM_RESTARTS = 4
SHUFFLE_TRIES = 1000
REAL_CELLS = ("PS", "M8", "M24")
STAGE10_GAP = b.STAGE10_GAP
PREDICTIONS = (("P1", "observed_reproduces_stage10", 0.95),
               ("P2", "PS_fires_half", 0.65),
               ("P3", "PS_matched", 0.35),
               ("P4", "M8_matched", 0.35),
               ("P5", "M24_matched", 0.40),
               ("P6", "headline_matched_by_song_mixture", 0.45),
               ("P7", "world_WM_fires", 0.55),
               ("P8", "self_check_pass", 0.60),
               ("P9", "ps_world_check_ok", 0.90))


# ----------------------------------------------------------------------------- copies

def expand(ph):
    out = []
    for t, n in ph:
        out.extend([t] * int(n))
    return out


def merge_equal(ph):
    out = []
    for t, n in ph:
        if out and out[-1][0] == t:
            out[-1] = (t, out[-1][1] + n)
        else:
            out.append((t, n))
    return out


def no_equal_neighbours(ph):
    return all(ph[i][0] != ph[i + 1][0] for i in range(len(ph) - 1))


def shuffle_phrases(ph, rng, tries=None):
    """Uniform random order of a song's phrases among the orders with no two neighbouring
    phrases of the same type (rejection sampling, so every valid order is equally likely).
    Returns (phrases, ok). If no valid order turns up in `tries` draws, the last draw is
    returned with equal neighbours merged (ok False); the song's length is kept either way."""
    tries = SHUFFLE_TRIES if tries is None else int(tries)
    cur = list(ph)
    if len(cur) < 2:
        return cur, True
    for _ in range(max(1, tries)):
        for i in range(len(cur) - 1, 0, -1):
            j = rng.randrange(i + 1)
            cur[i], cur[j] = cur[j], cur[i]
        if no_equal_neighbours(cur):
            return list(cur), True
    return merge_equal(cur), False


def composition(ph, n_sym):
    """Share of the song's syllables that belong to each type (vector of length n_sym)."""
    v = [0.0] * n_sym
    tot = 0
    for t, n in ph:
        v[t] += n
        tot += n
    return [x / tot for x in v] if tot else v


def kmeans(X, K, seed, iters=KM_ITERS, restarts=KM_RESTARTS):
    """Plain k-means (k-means++ start, Lloyd steps, best of `restarts`). Returns (labels, inertia).
    K is clipped to the number of rows."""
    import numpy as np
    X = np.asarray(X, dtype=float)
    n = X.shape[0]
    if n == 0:
        raise ValueError("no rows")
    K = max(1, min(int(K), n))

    def dist(C):
        return (X * X).sum(1)[:, None] - 2.0 * X @ C.T + (C * C).sum(1)[None, :]

    best = None
    for r in range(restarts):
        g = np.random.default_rng([int(seed) % (2 ** 32), K, r])
        C = np.empty((K, X.shape[1]))
        C[0] = X[int(g.integers(n))]
        d2 = ((X - C[0]) ** 2).sum(1)
        for k in range(1, K):
            tot = float(d2.sum())
            i = int(g.integers(n)) if tot <= 1e-15 else int(g.choice(n, p=d2 / tot))
            C[k] = X[i]
            d2 = np.minimum(d2, ((X - C[k]) ** 2).sum(1))
        for _ in range(iters):
            D = dist(C)
            lab = D.argmin(1)
            newC = C.copy()
            for k in range(K):
                m = lab == k
                if m.any():
                    newC[k] = X[m].mean(0)
                else:
                    newC[k] = X[int(D.min(1).argmax())]
            if np.allclose(newC, C, atol=1e-12, rtol=0.0):
                C = newC
                break
            C = newC
        D = dist(C)
        lab = D.argmin(1)
        inertia = float(np.maximum(D[np.arange(n), lab], 0.0).sum())
        if best is None or inertia < best[1] - 1e-12:
            best = ([int(x) for x in lab], inertia)
    return best


class MixtureGen:
    """M<K>: songs of one bird clustered by composition; one E7 chain per cluster; song j of the
    bird is replaced by a song of the same length from its own cluster's chain."""

    def __init__(self, phrase_lists, n_sym, K, seed):
        X = [composition(p, n_sym) for p in phrase_lists]
        self.labels, self.inertia = kmeans(X, K, seed)
        self.chains = {}
        for k in sorted(set(self.labels)):
            self.chains[k] = b.TypeChainGen([p for p, l in zip(phrase_lists, self.labels) if l == k])
        self.sizes = {k: self.labels.count(k) for k in self.chains}

    def song(self, j, target, rng):
        return self.chains[self.labels[j]].song(target, rng)


class CellGen:
    """Copies of a whole corpus for one cell (PS, M<K>), each bird handled on its own."""

    def __init__(self, cell, enc, groups, n_sym, seed):
        self.cell = cell
        self.lens = [len(s) for s in enc]
        self.n = len(enc)
        self.birds = b.bird_phrases(enc, groups)
        self.mix = {}
        self.info = {}
        self.shuffled_ok = 0
        self.shuffled_merged = 0
        if cell.startswith("M"):
            K = int(cell[1:])
            for g, (idx, ph) in self.birds.items():
                sd = surrogates.rng_for(seed, "kmeans", cell, g).randrange(2 ** 32)
                m = MixtureGen(ph, n_sym, K, sd)
                self.mix[g] = m
                self.info[str(g)] = {"k_used": len(m.chains), "inertia": m.inertia,
                                     "cluster_sizes": sorted(m.sizes.values(), reverse=True)}
        elif cell != "PS":
            raise ValueError(cell)

    def corpus(self, rng):
        out = [None] * self.n
        for g, (idx, ph) in self.birds.items():
            for j, (i, p) in enumerate(zip(idx, ph)):
                if self.cell == "PS":
                    q, ok = shuffle_phrases(p, rng)
                    if ok:
                        self.shuffled_ok += 1
                    else:
                        self.shuffled_merged += 1
                    out[i] = expand(q)
                else:
                    out[i] = self.mix[g].song(j, self.lens[i], rng)
        return out

    def describe(self):
        d = {"cell": self.cell}
        if self.cell == "PS":
            d["songs_shuffled_ok"] = self.shuffled_ok
            d["songs_merged_fallback"] = self.shuffled_merged
        else:
            d["birds"] = self.info
        return d


# ----------------------------------------------------------------------------- runs

def _save(out_dir, name, res):
    p = os.path.join(out_dir, name)
    with open(p + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    os.replace(p + ".tmp", p)


def _copy_manifest(out_dir):
    import shutil
    m = os.path.join(HERE, "fetch_manifest.json")
    if os.path.exists(m):
        shutil.copyfile(m, os.path.join(out_dir, "fetch_manifest.json"))


def rounds(holder, save, gens, obs_gap, cells, tag, deadline, n_sur, backend, t0):
    """Round-robin copies over cells; rows go into holder["cells"]."""
    gaps = {c: [] for c in cells}
    fires = {c: 0 for c in cells}
    reaches = {c: [] for c in cells}
    stopped = None
    for i in range(n_sur):
        for c in cells:
            if time.time() > deadline:
                stopped = "budget reached at copy %d" % i
                break
            rng = surrogates.rng_for(SEED, tag, c, i)
            seqs = gens[c].corpus(rng)
            v, sig = b.score(seqs, rng.randrange(2 ** 32), backend)
            gaps[c].append(v["gap"])
            fires[c] += int(bool(v["fire_strong"]))
            reaches[c].append(b.reach(sig))
        if stopped:
            break
        holder["cells"] = b.cell_rows(obs_gap, gaps, fires, reaches, cells, MIN_SUR)
        holder["generators"] = {c: gens[c].describe() for c in cells}
        save()
        print(tag, "round", i + 1, "done at", round((time.time() - t0) / 60, 1), "min", flush=True)
    holder["cells"] = b.cell_rows(obs_gap, gaps, fires, reaches, cells, MIN_SUR)
    holder["generators"] = {c: gens[c].describe() for c in cells}
    return stopped


def run_real(data_dir, out_dir, budget_minutes, backend="auto", birds=None, n_sur=None,
             urls=None, cells=REAL_CELLS):
    birds = s10.BIRDS if birds is None else birds
    urls = s10.URLS if urls is None else urls
    n_sur = N_SUR if n_sur is None else n_sur
    t0 = time.time()
    deadline = t0 + 60 * budget_minutes
    os.makedirs(out_dir, exist_ok=True)
    _copy_manifest(out_dir)
    name = "stage10c_real.json"
    res = {"stage": "10C-canary-real", "seed": SEED, "n_copies_planned": n_sur,
           "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    enc, groups, symbols, info = b.load_all(data_dir, birds, urls)
    res["data"] = info
    if enc is None:
        res["data_stop"] = "annotation CSV missing"
        _save(out_dir, name, res)
        print("DATA_STOP", flush=True)
        return 3
    res["n_songs"], res["n_syllables"] = len(enc), sum(len(s) for s in enc)
    v, sig = b.score(enc, surrogates.rng_for(s10.SEED, "observed").randrange(2 ** 32), backend)
    res["observed"], res["observed_reach"], res["observed_sig"] = v, b.reach(sig), sig
    print("observed", json.dumps(v), flush=True)
    _save(out_dir, name, res)
    gens = {}
    res["fit_minutes"] = {}
    for c in cells:
        t1 = time.time()
        gens[c] = CellGen(c, enc, groups, len(symbols), SEED)
        res["fit_minutes"][c] = round((time.time() - t1) / 60, 2)
        print("fitted", c, res["fit_minutes"][c], "min", flush=True)
    res["generators"] = {c: gens[c].describe() for c in cells}
    _save(out_dir, name, res)
    res["stopped"] = rounds(res, lambda: _save(out_dir, name, res), gens, v["gap"], cells, "real",
                            deadline, n_sur, backend, t0)
    res["minutes"] = round((time.time() - t0) / 60, 1)
    res["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    _save(out_dir, name, res)
    for c, row in res["cells"].items():
        print("CELL", c, "n", row["n"], "fires", row["fires"], "p", row["p_gap"], flush=True)
    return 0


def run_self(data_dir, out_dir, budget_minutes, backend="auto", birds=None, n_sur=None,
             urls=None):
    birds = s10.BIRDS if birds is None else birds
    urls = s10.URLS if urls is None else urls
    n_sur = N_SUR if n_sur is None else n_sur
    t0 = time.time()
    deadline = t0 + 60 * budget_minutes
    os.makedirs(out_dir, exist_ok=True)
    _copy_manifest(out_dir)
    name = "stage10c_self.json"
    res = {"stage": "10C-canary-self", "seed": SEED, "n_copies_planned": n_sur, "worlds": {},
           "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    enc, groups, symbols, info = b.load_all(data_dir, birds, urls)
    res["data"] = info
    if enc is None:
        res["data_stop"] = "annotation CSV missing"
        _save(out_dir, name, res)
        return 3
    n_sym = len(symbols)
    makers = {"WM": ("M%d" % K_WORLD, "M%d" % K_CHECK), "WP": ("PS", "PS")}
    for w, (maker, check) in makers.items():
        wgen = CellGen(maker, enc, groups, n_sym, SEED + 7)
        wenc = wgen.corpus(surrogates.rng_for(SEED, "world", w))
        v, sig = b.score(wenc, surrogates.rng_for(SEED, "world-observed", w).randrange(2 ** 32), backend)
        wres = {"maker": maker, "check_cell": check, "observed": v, "observed_reach": b.reach(sig),
                "observed_sig": sig, "world_generator": wgen.describe()}
        res["worlds"][w] = wres
        print("world", w, json.dumps(v), flush=True)
        _save(out_dir, name, res)
        if not v.get("fire_strong"):
            wres["status"] = "world does not fire; no copies"
            _save(out_dir, name, res)
            continue
        gens = {check: CellGen(check, wenc, groups, n_sym, SEED + 1)}
        wres["stopped"] = rounds(wres, lambda: _save(out_dir, name, res), gens, v["gap"], (check,),
                                 "self-" + w, deadline, n_sur, backend, t0)
        _save(out_dir, name, res)
    res["minutes"] = round((time.time() - t0) / 60, 1)
    res["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    _save(out_dir, name, res)
    return 0


# ----------------------------------------------------------------------------- grading

def _world_status(selfres, w):
    """PASS / FAIL / NOT_INFORMATIVE / UNGRADED for one world (None if no self results)."""
    if not selfres or "worlds" not in selfres:
        return None
    wr = selfres["worlds"].get(w)
    if not wr or (wr.get("observed") or {}).get("best") is None:
        return None
    if not wr["observed"].get("fire_strong"):
        return "NOT_INFORMATIVE"
    row = (wr.get("cells") or {}).get(wr.get("check_cell"))
    if not row or not row.get("graded"):
        return "UNGRADED"
    if row["p_gap"] is not None and row["p_gap"] <= ALPHA:
        return "FAIL"
    return "PASS"


def self_status(selfres):
    st = _world_status(selfres, "WM")
    return None if st is None else "SELF_" + st


def ps_check(selfres):
    st = _world_status(selfres, "WP")
    return None if st is None else "PS_CHECK_" + st


def _matched(rows, c):
    r = rows.get(c) or {}
    return bool(r.get("graded")) and r.get("p_gap") is not None and r["p_gap"] > ALPHA


def headline(real, selfres=None):
    obs = (real or {}).get("observed") or {}
    if obs.get("best") is None:
        return "NO_FIT", []
    if not obs.get("fire_strong"):
        return "NO_FIRE", []
    rows = real.get("cells") or {}
    if any(not (rows.get(c) or {}).get("graded") for c in REAL_CELLS):
        return "UNGRADED", []
    mixed = [c for c in ("M8", "M24") if _matched(rows, c)]
    if mixed:
        return "MATCHED_BY_SONG_MIXTURE", mixed
    ps_ok = ps_check(selfres) != "PS_CHECK_FAIL"
    if _matched(rows, "PS") and ps_ok:
        return "ORDER_NOT_NEEDED", ["PS"]
    st = self_status(selfres)
    if st == "SELF_PASS":
        return "EXCEEDS_SONG_MIXTURE", []
    if st == "SELF_FAIL":
        return "EXCEEDS_BUT_SELF_CHECK_FAILED", []
    return "EXCEEDS_SONG_MIXTURE_UNCHECKED", []


def grade_results(real, selfres=None):
    real = real or {}
    obs = real.get("observed") or {}
    rows = real.get("cells") or {}
    fires = bool(obs.get("fire_strong")) if obs.get("best") is not None else None
    out = {}
    out["P1"] = (abs(obs["gap"] - STAGE10_GAP) < 0.01) if obs.get("gap") is not None else None
    ps = rows.get("PS") or {}
    out["P2"] = (ps["fires"] >= 0.5 * ps["n"]) if ps.get("graded") else None

    def m(c):
        r = rows.get(c)
        if fires is not True or not r or not r.get("graded"):
            return None
        return _matched(rows, c)

    out["P3"], out["P4"], out["P5"] = m("PS"), m("M8"), m("M24")
    head, cells = headline(real, selfres)
    if head == "MATCHED_BY_SONG_MIXTURE":
        out["P6"] = True
    elif head in ("ORDER_NOT_NEEDED",) or head.startswith("EXCEEDS"):
        out["P6"] = False
    else:
        out["P6"] = None
    wm = ((selfres or {}).get("worlds") or {}).get("WM") or {}
    out["P7"] = bool(wm["observed"].get("fire_strong")) if (wm.get("observed") or {}).get("best") is not None else None
    out["P8"] = {"SELF_PASS": True, "SELF_FAIL": False}.get(self_status(selfres))
    out["P9"] = {"PS_CHECK_PASS": True, "PS_CHECK_FAIL": False}.get(ps_check(selfres))
    terms = [(p - (1.0 if out[k] else 0.0)) ** 2 for k, _, p in PREDICTIONS if out[k] is not None]
    return {"headline": head, "matched_cells": cells, "self_check": self_status(selfres),
            "ps_world_check": ps_check(selfres), "outcomes": out, "n_graded": len(terms),
            "brier": (sum(terms) / len(terms)) if terms else None,
            "predictions": [{"id": k, "name": n, "prob": p, "outcome": out[k]} for k, n, p in PREDICTIONS],
            "p_by_cell": {c: rows[c].get("p_gap") for c in rows},
            "fires_by_cell": {c: rows[c].get("fires") for c in rows},
            "n_by_cell": {c: rows[c].get("n") for c in rows},
            "max_gap_by_cell": {c: rows[c].get("max_gap") for c in rows}}


def grade(real_path, self_path, out_path):
    with open(real_path, encoding="utf-8") as fh:
        real = json.load(fh)
    selfres = None
    if self_path and os.path.exists(self_path):
        with open(self_path, encoding="utf-8") as fh:
            selfres = json.load(fh)
    g = grade_results(real, selfres)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(g, fh, indent=1)
    print("HEADLINE", g["headline"], g["matched_cells"], "SELF", g["self_check"], g["ps_world_check"])
    for p in g["predictions"]:
        print("PREDICTION", p["id"], p["name"], "prob", p["prob"], "outcome", p["outcome"])
    print("BRIER", g["brier"], "graded", g["n_graded"])
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for mode in ("run-real", "run-self"):
        r = sub.add_parser(mode)
        r.add_argument("--data-dir", required=True)
        r.add_argument("--out-dir", required=True)
        r.add_argument("--budget-minutes", type=float, default=600)
    g = sub.add_parser("grade")
    g.add_argument("--real", required=True)
    g.add_argument("--self", dest="selfp", default=None)
    g.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "run-real":
        return run_real(a.data_dir, a.out_dir, a.budget_minutes)
    if a.cmd == "run-self":
        return run_self(a.data_dir, a.out_dir, a.budget_minutes)
    return grade(a.real, a.selfp, a.out)


if __name__ == "__main__":
    sys.exit(main())
