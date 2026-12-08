# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""birdsong-mi-decay-test, stage 7B (AMENDMENT-7B-STAGE7B-STARLING-BOUTS.md): does the European
starling's excess over its own k-gram copies (stage 7, gap 198.2) live in WHAT EACH BOUT CONTAINS
(a per-bout state) rather than in long-range order?

Reuses the stage-7 feature cache (out/data/starling/feat7_<bird>.npz/.json, Zenodo 3237218) and
the stage-7 labelling code (starling_stage7.label_bird, seed 20261126). Labels are recomputed and
must reproduce the stage-7 describe block (57,624 syllables, 1,911 bouts, 47 bird-days, 159
symbols) or the job stops (LOADER_STOP).

Tests (primary arm, HDBSCAN labels):
  T7B-1  bouts as sequences: each bout its own sequence, so the within-sequence shuffled baseline
         cancels any per-bout state exactly (THEORY-10C, Proposition 1); real curve vs 100
         per-bird k-gram copies (stage-4 KGram, k = 1..8 by 5-fold held-out likelihood) scored
         the same way.
  T7B-2  WB: 100 copies with every bout in place and its syllables in uniformly random order,
         scored on day sequences as in stage 7.
  T7B-3  BM4 / BM12: per bird, bouts with >= 5 syllables are clustered by composition (share of
         each symbol) with k-means++ (best of 4 restarts, K = 4 or 12 clipped to the number of such
         bouts); shorter bouts join the nearest centroid. One k-gram (k = 1..8) per cluster; each
         real bout is replaced in place by a bout of the SAME LENGTH from its cluster's chain
         (sampled with the END outcome removed and the rest renormalised). 100 copies per cell.
EXCEEDS = the real curve fires the strong verdict AND real gap > copy 95th percentile (checked
first). MATCHED = copies fire in at least half AND p > 0.05. Otherwise UNRESOLVED (also with fewer
than 20 finite copy gaps).
Self-check: W-BM4 (12 BM4 copies of the real birds used as worlds; each world that fires is
tested against 40 BM12 copies of itself; calibrated if EXCEEDS in at most 1 firing world, not
informative if fewer than 6 fire) and W-TYPE (12 stage-4 TypedBird worlds with persist 1/3 in the
stage-7 self-check design; reported only).
Every cell and world is saved as soon as it is done, so a stopped run resumes where it stopped.
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np

SEED = 20261208
SEED7 = 20261126
ARMS = ("primary", "kmeans")
WANT_DESCRIBE = {"n_syllables": 57624, "n_bouts": 1911, "n_day_sequences": 47, "n_symbols": 159}
N_COPIES = 100
N_SC_WORLDS = 12
N_SC_COPIES = 40
N_SC_PERM = 20
MIN_BM_LEN = 5
BM_KS = (4, 12)
KM_RESTARTS = 4
KM_ITERS = 100
MIN_FIRING_WORLDS = 6
MAX_FALSE_WORLDS = 1
MIN_NULL = 20
PCTL = 95.0
P_MATCH = 0.05
FIRE_MAJORITY = 0.5
TYPE_PERSIST = 1.0 / 3.0
SHOW_D = (1, 10, 30, 50, 100)

PRIORS = {"Q1_describe_matches": 0.90, "Q2_WB_fire_majority": 0.55, "Q3_WB_matched": 0.30,
          "Q4_BM_matched": 0.45, "Q5_T7B1_real_fires": 0.55, "Q6_T7B1_matched": 0.50,
          "Q7_WBM4_fire_ge6": 0.70, "Q8_selfcheck_calibrated": 0.60,
          "Q9_WTYPE_within_ge6": 0.75, "Q10_headline_bout_state": 0.55}
BOUT_STATE_HEADS = ("BOUT_CONTENT_SUFFICES", "MATCHED_BY_BOUT_MIXTURE")


def _mods():
    """starling_stage7 (labels, days, design) and through it the pinned bf_stage4 / mi_decay."""
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import starling_stage7 as s7
    return s7, s7._bf()


def jsonable(o):
    if isinstance(o, dict):
        return {str(k): jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if isinstance(o, np.ndarray):
        return [jsonable(v) for v in o.tolist()]
    if isinstance(o, (bool, np.bool_)):
        return bool(o)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, (float, np.floating)):
        f = float(o)
        return f if math.isfinite(f) else None
    return o


def dump(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(jsonable(obj), fh, indent=1)
    os.replace(tmp, path)


def load_json(path):
    if not os.path.exists(path):
        return None
    with open(path) as fh:
        return json.load(fh)


def days_from_json(raw):
    return {arm: [(b, d, [tuple(int(w) for w in x) for x in bouts]) for b, d, bouts in raw[arm]]
            for arm in raw}


# ------------------------------------------------------------------ pure helpers

def bout_sequences(cdays):
    """Every non-empty bout as its own sequence (T7B-1)."""
    return [np.asarray(bt, dtype=np.int64) for _, _, bouts in cdays for bt in bouts if len(bt)]


def shuffle_within_bouts(rng, cdays):
    """WB copy: bouts stay in place, syllables inside each bout in uniformly random order."""
    return [(b, d, [tuple(int(w) for w in rng.permutation(np.asarray(bt, dtype=np.int64)))
                    for bt in bouts]) for b, d, bouts in cdays]


def composition(bouts, vocab):
    """Share of each vocabulary symbol in each bout (rows sum to 1; empty bouts stay 0)."""
    idx = {w: i for i, w in enumerate(vocab)}
    X = np.zeros((len(bouts), len(vocab)))
    for r, bt in enumerate(bouts):
        for w in bt:
            X[r, idx[w]] += 1.0
        if len(bt):
            X[r] /= float(len(bt))
    return X


def sqdist(X, C):
    X = np.asarray(X, dtype=float)
    C = np.asarray(C, dtype=float)
    D = (X * X).sum(axis=1)[:, None] - 2.0 * X @ C.T + (C * C).sum(axis=1)[None, :]
    return np.maximum(D, 0.0)


def _pp_init(X, K, rng):
    n = len(X)
    C = [X[int(rng.integers(n))]]
    for _ in range(1, K):
        D = sqdist(X, np.asarray(C)).min(axis=1)
        tot = float(D.sum())
        if tot <= 0.0:
            i = int(rng.integers(n))
        else:
            i = min(int(np.searchsorted(np.cumsum(D) / tot, rng.random(), side="right")), n - 1)
        C.append(X[i])
    return np.asarray(C, dtype=float)


def kmeans_pp(X, K, rng, restarts=KM_RESTARTS, iters=KM_ITERS):
    """Lloyd's k-means from k-means++ starts; the restart with the lowest inertia wins.
    Returns (labels, centroids, inertia). An emptied cluster keeps its old centroid."""
    X = np.asarray(X, dtype=float)
    n = len(X)
    K = int(max(1, min(K, n)))
    best = None
    for _ in range(restarts):
        C = _pp_init(X, K, rng)
        lab = None
        for _ in range(iters):
            new = np.argmin(sqdist(X, C), axis=1)
            if lab is not None and np.array_equal(new, lab):
                break
            lab = new
            for j in range(K):
                m = lab == j
                if m.any():
                    C[j] = X[m].mean(axis=0)
        D = sqdist(X, C)
        lab = np.argmin(D, axis=1)
        inertia = float(D[np.arange(n), lab].sum())
        if best is None or inertia < best[2] - 1e-12:
            best = (lab.copy(), C.copy(), inertia)
    return best


def cluster_bouts(bouts, vocab, K, rng, min_len=MIN_BM_LEN):
    """Composition clusters: k-means++ on bouts with >= min_len syllables (K clipped to their
    number); every bout (short ones too) gets the nearest final centroid. Returns (labels, K)."""
    X = composition(bouts, vocab)
    long_idx = [i for i, bt in enumerate(bouts) if len(bt) >= min_len]
    if not long_idx:
        return np.zeros(len(bouts), dtype=np.int64), 1
    K = int(max(1, min(K, len(long_idx))))
    _, C, _ = kmeans_pp(X[long_idx], K, rng)
    return np.argmin(sqdist(X, C), axis=1).astype(np.int64), K


def sample_fixed(model, rng, length, cache, end_token):
    """A bout of exactly `length` syllables from a stage-4 KGram, with the END outcome removed
    and the remaining outcomes renormalised at every step (END is the model's last outcome)."""
    out, h = [], model.start()
    end_i = model.idx[end_token]
    while len(out) < length:
        c = cache.get(h)
        if c is None:
            p = np.array(model.dist(h), dtype=float)
            p[end_i] = 0.0
            c = cache[h] = np.cumsum(p)
        i = int(np.searchsorted(c, rng.random() * c[-1], side="right"))
        i = min(i, len(c) - 1)
        if i == end_i:
            i = int(np.flatnonzero(np.arange(len(c)) != end_i)[-1])
        w = model.out[i]
        out.append(w)
        h = model.push(h, w)
    return out


def fit_mixture(bf, cdays, K, rng):
    """Bout-level mixture of k-gram chains per bird. Returns (mix, info); mix[bird] =
    (labels aligned with the bird's bouts in cdays order, {cluster: KGram}, {cluster: cache})."""
    mix, info = {}, {}
    for b in sorted({x[0] for x in cdays}):
        bouts = [bt for x in cdays if x[0] == b for bt in x[2]]
        if not bouts:
            continue
        vocab = sorted({w for bt in bouts for w in bt})
        lab, k_used = cluster_bouts(bouts, vocab, K, rng)
        models, caches, cinfo = {}, {}, {}
        for j in sorted({int(v) for v in lab}):
            bj = [bouts[i] for i in range(len(bouts)) if int(lab[i]) == j]
            k, _ = bf.choose_k(bj, vocab)
            models[j] = bf.KGram(bj, k, vocab)
            caches[j] = {}
            cinfo[str(j)] = {"n_bouts": len(bj), "n_syllables": int(sum(len(x) for x in bj)),
                             "k": int(k)}
        mix[b] = (lab, models, caches)
        info[b] = {"K": int(k_used), "clusters": cinfo}
    return mix, info


def mixture_copy(rng, cdays, mix, end_token):
    """Each real bout replaced in place by a same-length bout from its cluster's chain."""
    pos = {b: 0 for b in mix}
    out = []
    for b, d, bouts in cdays:
        lab, models, caches = mix[b]
        nb = []
        for bt in bouts:
            j = int(lab[pos[b]])
            pos[b] += 1
            nb.append(tuple(int(w) for w in sample_fixed(models[j], rng, len(bt), caches[j],
                                                         end_token)))
        out.append((b, d, nb))
    return out


def synth_typed(bf, rng, design, width=18, persist=TYPE_PERSIST):
    """W-TYPE: stage-4 TypedBird (3 types x 6 syllables) with the bout type drawn afresh for
    every bout (persist 1/3), sung into the stage-7 design; symbols offset per bird."""
    birds = sorted({b for b, _, _ in design})
    gens = {b: bf.TypedBird(rng, persist=persist) for b in birds}
    off = {b: i * width for i, b in enumerate(birds)}
    out = []
    for b, d, nb in design:
        g = gens[b]
        g.new_day(rng)
        bouts, tries = [], 0
        while len(bouts) < nb and tries < 50 * nb + 50:
            tries += 1
            bt = g.bout(rng)
            if bt:
                bouts.append(tuple(int(w) + off[b] for w in bt))
        out.append((b, d, bouts))
    return out


def curve_summary(sig, fit):
    sig = np.asarray(sig, dtype=float)
    pos = np.isfinite(sig) & (sig > 0)
    reach = 0
    for v in pos:
        if not v:
            break
        reach += 1
    g = fit.get("d_aicc_exp_minus_comp")
    return {"fire_strong": bool(fit.get("fire_strong")), "best": fit.get("best"),
            "gap": None if g is None else float(g), "n_points": fit.get("n_points"),
            "w": fit.get("w"), "reach": int(reach), "n_positive": int(pos.sum()),
            "sig_at": {str(d): float(sig[d - 1]) for d in SHOW_D if d <= len(sig)}}


def _finite(xs):
    return np.asarray([float(x) for x in xs if x is not None and math.isfinite(float(x))],
                      dtype=float)


def cell_grade(real_fire, real_gap, fires, gaps):
    """Registered 7B rule. EXCEEDS (checked first): real fires AND real gap > copy p95.
    MATCHED: copies fire in >= half AND p > 0.05. Else UNRESOLVED (also < 20 finite gaps)."""
    fires = [bool(f) for f in fires]
    g = _finite(gaps)
    ok_real = real_gap is not None and math.isfinite(float(real_gap))
    p = None
    if ok_real and len(g):
        p = float((1 + np.sum(g >= float(real_gap))) / (1 + len(g)))
    out = {"n": len(fires), "fire_rate": float(np.mean(fires)) if fires else None,
           "n_fire": int(sum(fires)), "n_finite_gap": int(len(g)),
           "gap_p95": float(np.percentile(g, PCTL)) if len(g) else None,
           "gap_max": float(g.max()) if len(g) else None,
           "gap_median": float(np.median(g)) if len(g) else None,
           "p_upper": p, "real_fire": bool(real_fire),
           "real_gap": float(real_gap) if ok_real else None, "grade": "UNRESOLVED"}
    if not ok_real or len(g) < MIN_NULL:
        return out
    if real_fire and float(real_gap) > out["gap_p95"]:
        out["grade"] = "EXCEEDS"
    elif (out["fire_rate"] or 0.0) >= FIRE_MAJORITY and p is not None and p > P_MATCH:
        out["grade"] = "MATCHED"
    return out


def check_describe(desc, n_sym, want=WANT_DESCRIBE):
    got = {"n_syllables": desc.get("n_syllables"), "n_bouts": desc.get("n_bouts"),
           "n_day_sequences": desc.get("n_day_sequences"), "n_symbols": n_sym}
    fails = ["%s %s != %s" % (k, got[k], v) for k, v in want.items() if got[k] != v]
    return got, fails


def selfcheck_summary(wbm4, wtype):
    firing = [r for r in wbm4 if r["real"]["fire_strong"]]
    n_exc = sum(1 for r in firing if r.get("null") and r["null"]["grade"] == "EXCEEDS")
    informative = len(firing) >= MIN_FIRING_WORLDS
    return {"WBM4": {"worlds": len(wbm4), "firing": len(firing), "exceeds_in_firing": n_exc,
                     "matched_in_firing": sum(1 for r in firing if r.get("null")
                                              and r["null"]["grade"] == "MATCHED"),
                     "informative": bool(informative),
                     "calibrated": bool(informative and n_exc <= MAX_FALSE_WORLDS)},
            "WTYPE": {"worlds": len(wtype),
                      "stage7_within_bout_excess": sum(1 for r in wtype
                                                       if r["stage7_rule"] == "WITHIN_BOUT_EXCESS"),
                      "stage7_rule_labels": sorted({r["stage7_rule"] for r in wtype}),
                      "t7b1_real_fires": sum(1 for r in wtype if r["T7B1"]["real"]["fire_strong"]),
                      "t7b1_matched": sum(1 for r in wtype if r["T7B1"]["null"]["grade"] == "MATCHED"),
                      "wb_fire_majority": sum(1 for r in wtype
                                              if (r["WB"]["fire_rate"] or 0.0) >= FIRE_MAJORITY),
                      "wb_matched": sum(1 for r in wtype if r["WB"]["grade"] == "MATCHED")}}


def headline(st):
    """The registered ladder (steps 3-8) on stage7b_results; NO_FIRE when the real day curve
    does not fire."""
    if not st["real_day"]["fire_strong"]:
        return "NO_FIRE", []
    wb, bm4, bm12, t1 = (st["WB"]["null"]["grade"], st["BM4"]["null"]["grade"],
                         st["BM12"]["null"]["grade"], st["T7B1_primary"]["null"]["grade"])
    if wb == "MATCHED":
        return "BOUT_CONTENT_SUFFICES", ["WB"]
    if bm4 == "MATCHED" or bm12 == "MATCHED":
        return "MATCHED_BY_BOUT_MIXTURE", [c for c, v in (("BM4", bm4), ("BM12", bm12))
                                           if v == "MATCHED"]
    if not st["T7B1_primary"]["real"]["fire_strong"]:
        return "NO_WITHIN_BOUT_VERDICT", []
    if t1 == "MATCHED":
        return "WITHIN_BOUT_FINITE_STATE", ["T7B1"]
    if t1 == "EXCEEDS" and wb == "EXCEEDS" and bm4 == "EXCEEDS" and bm12 == "EXCEEDS":
        return "EXCEEDS_BOUT_MIXTURE", ["T7B1", "WB", "BM4", "BM12"]
    return "UNRESOLVED", []


def brier(priors, outcomes):
    keys = [k for k in priors if outcomes.get(k) is not None]
    if not keys:
        return None
    return float(np.mean([(priors[k] - float(bool(outcomes[k]))) ** 2 for k in keys]))


def grade_from(lr, st, sc):
    g = {"priors": PRIORS, "selfcheck": sc["summary"] if sc else None}
    if lr is None:
        g["grade"] = "UNRESOLVED_MISSING_OUTPUT"
        return g
    if not lr.get("loader_ok"):
        g["grade"] = "LOADER_STOP"
        g["outcomes"] = {"Q1_describe_matches": False}
        g["brier"] = brier(PRIORS, g["outcomes"])
        return g
    if st is None or sc is None:
        g["grade"] = "UNRESOLVED_MISSING_OUTPUT"
        return g
    s = sc["summary"]
    head, cells = headline(st)
    checked = bool(s["WBM4"]["informative"] and s["WBM4"]["calibrated"])
    grade = head if (checked or head == "NO_FIRE") else head + "_UNCHECKED"
    t1 = st["T7B1_primary"]
    q5 = bool(t1["real"]["fire_strong"])
    outcomes = {"Q1_describe_matches": True,
                "Q2_WB_fire_majority": (st["WB"]["null"]["fire_rate"] or 0.0) >= FIRE_MAJORITY,
                "Q3_WB_matched": st["WB"]["null"]["grade"] == "MATCHED",
                "Q4_BM_matched": (st["BM4"]["null"]["grade"] == "MATCHED"
                                  or st["BM12"]["null"]["grade"] == "MATCHED"),
                "Q5_T7B1_real_fires": q5,
                "Q6_T7B1_matched": (t1["null"]["grade"] == "MATCHED") if q5 else None,
                "Q7_WBM4_fire_ge6": s["WBM4"]["firing"] >= MIN_FIRING_WORLDS,
                "Q8_selfcheck_calibrated": (s["WBM4"]["calibrated"] if s["WBM4"]["informative"]
                                            else None),
                "Q9_WTYPE_within_ge6": s["WTYPE"]["stage7_within_bout_excess"] >= 6,
                "Q10_headline_bout_state": head in BOUT_STATE_HEADS}
    g.update({"grade": grade, "headline": head, "cells": cells, "selfcheck_checked": checked,
              "outcomes": outcomes, "brier": brier(PRIORS, outcomes),
              "real_day": st["real_day"],
              "table": {c: {"real_fire": st[c]["null"]["real_fire"],
                            "real_gap": st[c]["null"]["real_gap"],
                            "copies_fire": st[c]["null"]["fire_rate"],
                            "copy_p95": st[c]["null"]["gap_p95"],
                            "p": st[c]["null"]["p_upper"], "grade": st[c]["null"]["grade"]}
                        for c in ("T7B1_primary", "WB", "BM4", "BM12", "T7B1_kmeans") if c in st}})
    return g


# ------------------------------------------------------------------ analysis

def null_curves(bf, rng, n, make_copy, to_seqs, tag=""):
    fires, gaps = [], []
    t0 = time.time()
    for i in range(n):
        _, f = bf.curve_and_fit(to_seqs(make_copy(rng)), rng)
        fires.append(bool(f.get("fire_strong")))
        g = f.get("d_aicc_exp_minus_comp")
        gaps.append(None if g is None else float(g))
        if tag and (i + 1) % 25 == 0:
            print("  %s %d/%d copies (%.0f s)" % (tag, i + 1, n, time.time() - t0), flush=True)
    return fires, gaps


def real_curve(bf, rng, seqs):
    sig, fit = bf.curve_and_fit(seqs, rng)
    return curve_summary(sig, fit)


def stage7b_cells(bf, days, out_dir, seed=SEED, n_copies=N_COPIES):
    """All registered real-data cells; each saved to out_dir/cells7b/<name>.json when done and
    skipped if already there."""
    cdir = os.path.join(out_dir, "cells7b")
    os.makedirs(cdir, exist_ok=True)
    prim, n_sym = bf.encode_days(days["primary"])
    km, n_sym_km = bf.encode_days(days["kmeans"])
    res = {}

    def run(name, ci, fn):
        path = os.path.join(cdir, name + ".json")
        r = load_json(path)
        if r is None:
            t0 = time.time()
            r = fn(np.random.default_rng([seed, 7, ci]))
            r["seconds"] = time.time() - t0
            dump(path, r)
            print("CELL %s %s (%.0f s)" % (name, json.dumps(jsonable(
                r.get("null", {}).get("grade") if "null" in r else r.get("fire_strong"))),
                r["seconds"]), flush=True)
        res[name] = r

    run("real_day", 0, lambda rng: real_curve(bf, rng, bf.day_sequences(prim)))
    real_day = res["real_day"]
    models, kinfo, caps = bf.fit_models(prim)

    def t7b1(rng, cd, mods, cps, info, tag):
        real = real_curve(bf, rng, bout_sequences(cd))
        fires, gaps = null_curves(bf, rng, n_copies,
                                  lambda g: bf.kgram_surrogate(g, cd, mods, cps),
                                  bout_sequences, tag)
        return {"real": real, "null": cell_grade(real["fire_strong"], real["gap"], fires, gaps),
                "k": {b: v["k"] for b, v in info.items()}}

    run("T7B1_primary", 1, lambda rng: t7b1(rng, prim, models, caps, kinfo, "T7B1_primary"))

    def wb(rng):
        fires, gaps = null_curves(bf, rng, n_copies, lambda g: shuffle_within_bouts(g, prim),
                                  bf.day_sequences, "WB")
        return {"real": real_day,
                "null": cell_grade(real_day["fire_strong"], real_day["gap"], fires, gaps)}

    run("WB", 2, wb)

    def bm(rng, K):
        mix, info = fit_mixture(bf, prim, K, rng)
        fires, gaps = null_curves(bf, rng, n_copies,
                                  lambda g: mixture_copy(g, prim, mix, bf.END),
                                  bf.day_sequences, "BM%d" % K)
        return {"real": real_day, "mixture": info,
                "null": cell_grade(real_day["fire_strong"], real_day["gap"], fires, gaps)}

    run("BM4", 3, lambda rng: bm(rng, BM_KS[0]))
    run("BM12", 4, lambda rng: bm(rng, BM_KS[1]))
    models_km, kinfo_km, caps_km = bf.fit_models(km)
    run("T7B1_kmeans", 5, lambda rng: t7b1(rng, km, models_km, caps_km, kinfo_km, "T7B1_kmeans"))
    res["describe"] = bf.describe(prim)
    res["n_symbols"] = n_sym
    res["n_symbols_kmeans"] = n_sym_km
    res["seed"] = seed
    res["n_copies"] = n_copies
    return res


def selfcheck_core(bf, s7, days, out_dir, seed=SEED, n_worlds=N_SC_WORLDS, n_copies=N_SC_COPIES,
                   n_perm=N_SC_PERM):
    sdir = os.path.join(out_dir, "sc7b")
    os.makedirs(sdir, exist_ok=True)
    prim, _ = bf.encode_days(days["primary"])
    mix4, info4 = fit_mixture(bf, prim, BM_KS[0], np.random.default_rng([seed, 70]))
    wbm4 = []
    for w in range(n_worlds):
        path = os.path.join(sdir, "wbm4_%02d.json" % w)
        row = load_json(path)
        if row is None:
            t0 = time.time()
            rng = np.random.default_rng([seed, 71, w])
            world = mixture_copy(rng, prim, mix4, bf.END)
            real = real_curve(bf, rng, bf.day_sequences(world))
            row = {"i": w, "real": real, "null": None, "mixture12": None}
            if real["fire_strong"]:
                mix12, info12 = fit_mixture(bf, world, BM_KS[1], rng)
                fires, gaps = null_curves(bf, rng, n_copies,
                                          lambda g: mixture_copy(g, world, mix12, bf.END),
                                          bf.day_sequences)
                row["null"] = cell_grade(True, real["gap"], fires, gaps)
                row["mixture12"] = {b: v["K"] for b, v in info12.items()}
            row["seconds"] = time.time() - t0
            dump(path, row)
            print("WBM4#%d fire=%s gap=%s null=%s (%.0f s)" % (
                w, real["fire_strong"], real["gap"],
                row["null"]["grade"] if row["null"] else None, row["seconds"]), flush=True)
        wbm4.append(row)
    design = s7.design_of(prim)
    wtype = []
    for w in range(n_worlds):
        path = os.path.join(sdir, "wtype_%02d.json" % w)
        row = load_json(path)
        if row is None:
            t0 = time.time()
            rng = np.random.default_rng([seed, 72, w])
            world = synth_typed(bf, rng, design)
            r = bf.analyse(world, rng, n_perm, n_copies, tag="WTYPE#%d" % w)
            final = bf.final_grade(r["T4c"]["grade"], r["T4b"]["p_upper"], True)
            models, _, caps = bf.fit_models(world)
            realb = real_curve(bf, rng, bout_sequences(world))
            fires, gaps = null_curves(bf, rng, n_copies,
                                      lambda g: bf.kgram_surrogate(g, world, models, caps),
                                      bout_sequences)
            t1 = cell_grade(realb["fire_strong"], realb["gap"], fires, gaps)
            fires, gaps = null_curves(bf, rng, n_copies,
                                      lambda g: shuffle_within_bouts(g, world), bf.day_sequences)
            rd = {"fire_strong": bool(r["T4a"]["fire_strong"]), "gap": r["T4a"]["gap"]}
            row = {"i": w, "stage7_rule": final, "T4c": r["T4c"]["grade"],
                   "t4b_p": r["T4b"]["p_upper"], "real_day": rd,
                   "T7B1": {"real": realb, "null": t1},
                   "WB": cell_grade(rd["fire_strong"], rd["gap"], fires, gaps),
                   "seconds": time.time() - t0}
            dump(path, row)
            print("WTYPE#%d stage7=%s T7B1=%s WB=%s (%.0f s)" % (
                w, final, t1["grade"], row["WB"]["grade"], row["seconds"]), flush=True)
        wtype.append(row)
    out = {"seed": seed, "n_worlds": n_worlds, "n_copies": n_copies, "n_perm": n_perm,
           "design_bouts": int(sum(x[2] for x in design)), "mixture4": info4,
           "summary": selfcheck_summary(wbm4, wtype)}
    return out, wbm4, wtype


# ------------------------------------------------------------------ steps

def run_load(data_dir, out_dir, seed7=SEED7):
    s7, bf = _mods()
    os.makedirs(out_dir, exist_ok=True)
    root = s7.root_of(data_dir)
    days = {"primary": [], "kmeans": []}
    label_info, missing = {}, []
    for bird in s7.BIRDS:
        cache = os.path.join(root, "feat7_%s.npz" % bird)
        rec = os.path.join(root, "feat7_%s.json" % bird)
        if not (os.path.exists(cache) and os.path.exists(rec)):
            missing.append(bird)
            continue
        z = np.load(cache)
        t_on = z["t_on"]
        if len(t_on) < s7.MIN_LABEL_N:
            label_info[bird] = {"n": int(len(t_on)), "skipped": True}
            continue
        t0 = time.time()
        hdb, km, info = s7.label_bird(z["feats"].astype(np.float32), seed7)
        info["seconds"] = time.time() - t0
        label_info[bird] = info
        print("%s labels: %s" % (bird, json.dumps(jsonable(info))), flush=True)
        days["primary"].extend(s7.build_bird_days(bird, t_on, hdb))
        days["kmeans"].extend(s7.build_bird_days(bird, t_on, km))
    cp, n_sym = bf.encode_days(days["primary"])
    desc = bf.describe(cp)
    got, fails = check_describe(desc, n_sym)
    fails = ["feature cache missing for %s" % b for b in missing] + fails
    d7 = load_json(os.path.join(root, "days7.json"))
    same7 = None
    if d7 is not None:
        same7 = {arm: jsonable(days[arm]) == d7.get(arm) for arm in ARMS}
    report = {"seed7": seed7, "labels": label_info, "describe": desc, "got": got,
              "want": WANT_DESCRIBE, "gate_failures": fails, "loader_ok": not fails,
              "identical_to_stage7_days": same7,
              "describe_kmeans": bf.describe(bf.encode_days(days["kmeans"])[0])}
    dump(os.path.join(out_dir, "load7b.json"), report)
    dump(os.path.join(out_dir, "days7b.json"), days)
    print("LOAD7B ok=%s got=%s same_as_stage7=%s" % (not fails, json.dumps(got), same7),
          flush=True)
    if fails:
        print("LOADER_STOP", fails, flush=True)
    return report


def _ready(out_dir):
    lr = load_json(os.path.join(out_dir, "load7b.json"))
    if not lr or not lr.get("loader_ok"):
        print("SKIP: loader did not pass", flush=True)
        return None
    return days_from_json(load_json(os.path.join(out_dir, "days7b.json")))


def run_stage7b(out_dir, seed, n_copies):
    s7, bf = _mods()
    days = _ready(out_dir)
    if days is None:
        return None
    res = stage7b_cells(bf, days, out_dir, seed, n_copies)
    dump(os.path.join(out_dir, "stage7b_results.json"), res)
    return res


def run_selfcheck(out_dir, seed, n_worlds, n_copies, n_perm):
    s7, bf = _mods()
    days = _ready(out_dir)
    if days is None:
        return None
    out, wbm4, wtype = selfcheck_core(bf, s7, days, out_dir, seed, n_worlds, n_copies, n_perm)
    dump(os.path.join(out_dir, "selfcheck7b.json"), out)
    dump(os.path.join(out_dir, "selfcheck7b_worlds.json"), {"WBM4": wbm4, "WTYPE": wtype})
    print("SELFCHECK7B", json.dumps(jsonable(out["summary"])), flush=True)
    return out


def run_grade(out_dir):
    g = grade_from(load_json(os.path.join(out_dir, "load7b.json")),
                   load_json(os.path.join(out_dir, "stage7b_results.json")),
                   load_json(os.path.join(out_dir, "selfcheck7b.json")))
    dump(os.path.join(out_dir, "grade7b.json"), g)
    print("GRADE7B", g["grade"], g.get("brier"), flush=True)
    return g


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("load")
    p.add_argument("--data-dir", required=True)
    p.add_argument("--out-dir", required=True)
    r = sub.add_parser("stage7b")
    r.add_argument("--out-dir", required=True)
    r.add_argument("--copies", type=int, default=N_COPIES)
    r.add_argument("--seed", type=int, default=SEED)
    s = sub.add_parser("selfcheck")
    s.add_argument("--out-dir", required=True)
    s.add_argument("--worlds", type=int, default=N_SC_WORLDS)
    s.add_argument("--copies", type=int, default=N_SC_COPIES)
    s.add_argument("--perm", type=int, default=N_SC_PERM)
    s.add_argument("--seed", type=int, default=SEED)
    gp = sub.add_parser("grade")
    gp.add_argument("--out-dir", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "load":
        run_load(a.data_dir, a.out_dir)
    elif a.cmd == "stage7b":
        run_stage7b(a.out_dir, a.seed, a.copies)
    elif a.cmd == "selfcheck":
        run_selfcheck(a.out_dir, a.seed, a.worlds, a.copies, a.perm)
    else:
        run_grade(a.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
