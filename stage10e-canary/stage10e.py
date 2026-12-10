# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Stage 10E of birdsong-mi-decay-test: do deeper memory or song sections close the canary gap?
(pre-registered in stage10e-canary/AMENDMENT-10E-CANARY-SECTIONS.md, 2026-12-09, before any 10E code
existed or ran; implementation choices the amendment left open are written down in
stage10e-canary/NOTES-10E-IMPLEMENTATION.md before any output existed).

Stage 10D left the three Cohen et al. canaries unmatched by 117 more finite-state copies (0 of 390
over stages 10-10D fire the composite verdict against a real AICc gap of 100.357). Stage 10E scores
three copy families per bird, 39 copies each, round-robin:

  E15    the stage-10B E7 chain with memory up to 15 phrases (same code path, min count 5).
  MS4    Markov-switching phrase chain with 4 section states (EM, 5 restarts, <= 60 iterations).
  MS8    the same with 8 section states.

A Markov-switching chain: the section state follows a first-order chain; given the section and the
previous phrase type, the next phrase type is drawn from a section-specific table; the phrase length
is drawn from the bird's lengths for that (section, type), backed off to the type's lengths.

Self-check (run-self): for each of E15 and MS8, candidate worlds made by that family fitted to the
real birds are generated (up to 24) until 6 fire the strong verdict; each firing world gets 39
copies of the SAME family fitted to the world.

  python stage10e.py run-real --data-dir DATA --out-dir OUT [--budget-minutes 600]
  python stage10e.py run-self --data-dir DATA --out-dir OUT [--budget-minutes 660]
  python stage10e.py grade --real OUT_REAL/stage10e_real.json --self OUT_SELF/stage10e_self.json --out G.json
"""
import argparse
import bisect
import json
import math
import os
import shutil
import sys
import time
import zlib
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
_P = os.path.join(ROOT, "stage10b-canary")
if _P not in sys.path:
    sys.path.insert(0, _P)

import stage10b as b  # noqa: E402  (also puts stage10-canary on the path)
from mi_decay_null import surrogates  # noqa: E402

s10 = b.s10
BOS = b.BOS
SEED = 20261209
N_SUR = 39
MIN_SUR = 19
ALPHA = 0.05
MIN_CTX = 5
MIN_LEN = 5
MAX_REDRAW = b.MAX_REDRAW
ORDER_E15 = 15
EM_RESTARTS = 5
EM_MAX_ITER = 60
EM_TOL = 1e-6
SMOOTH = 0.01
N_CAND = 24
N_TARGET = 6
MIN_FIRE = 4
MAX_EXCEEDS = 1
REAL_GAP_REGISTERED = 100.357
REAL_CELLS = ("E15", "MS4", "MS8")
SELF_FAMILIES = (("W-E15", "E15", "E"), ("W-MS8", "MS8", "M"))
PREDICTIONS = (("X1", "observed_gap_within_0.01", 0.95),
               ("X2", "E15_fires_half", 0.15),
               ("X3", "MS8_fires_half", 0.25),
               ("X4", "MS4_fires_half", 0.15),
               ("X5", "headline_exceeds_section_chains", 0.60),
               ("X6", "MS8_6_of_24_candidates_fire", 0.35),
               ("X7", "self_check_passes", 0.60))


# ----------------------------------------------------------------------------- EM for section chains

def _prepare(phrase_lists):
    """Arrays for the batched forward-backward. Returns (types, X, P, lens, mask, T): X[s, i] is the
    index (0..T-1) of phrase i of song s, P[s, i] the index of the previous phrase plus one (0 = begin
    marker), padded with 0 beyond the song's length; mask marks real positions."""
    songs = [p for p in phrase_lists if len(p) > 0]
    if not songs:
        raise ValueError("no phrases to learn from")
    types = sorted({int(t) for p in songs for t, _ in p})
    tid = {t: i for i, t in enumerate(types)}
    n, width = len(songs), max(len(p) for p in songs)
    X = np.zeros((n, width), dtype=np.int64)
    P = np.zeros((n, width), dtype=np.int64)
    lens = np.zeros(n, dtype=np.int64)
    for s, p in enumerate(songs):
        lens[s] = len(p)
        prev = 0
        for i, (t, _) in enumerate(p):
            x = tid[int(t)]
            X[s, i], P[s, i] = x, prev
            prev = x + 1
    mask = np.arange(width)[None, :] < lens[:, None]
    return types, X, P, lens, mask, len(types)


def _allowed(T):
    """allow[prev, x]: a phrase never follows a phrase of its own type (they would be one phrase)."""
    allow = np.ones((T + 1, T), dtype=bool)
    if T > 1:
        for x in range(T):
            allow[x + 1, x] = False
    return allow


def _normalise_rows(a, allow=None):
    if allow is not None:
        a = a * allow
    tot = a.sum(axis=-1, keepdims=True)
    tot = np.where(tot > 0, tot, 1.0)
    return a / tot


def _estep(pi, A, B, X, P, mask):
    """Scaled batched forward-backward. Returns (loglik, gamma (S, L, K), xi (K, K) expected
    transition counts). Padded positions carry the last real alpha forward and beta = 1."""
    S, L = X.shape
    K = len(pi)
    E = np.transpose(B[:, P, X], (1, 2, 0))  # (S, L, K)
    alpha = np.zeros((S, L, K))
    c = np.ones((S, L))
    a = pi[None, :] * E[:, 0, :]
    c0 = a.sum(axis=1)
    c0 = np.where(c0 > 0, c0, 1.0)
    c[:, 0] = c0
    alpha[:, 0, :] = a / c0[:, None]
    for i in range(1, L):
        a = (alpha[:, i - 1, :] @ A) * E[:, i, :]
        ci = a.sum(axis=1)
        valid = mask[:, i]
        ci = np.where(valid & (ci > 0), ci, 1.0)
        alpha[:, i, :] = np.where(valid[:, None], a / ci[:, None], alpha[:, i - 1, :])
        c[:, i] = ci
    beta = np.ones((S, L, K))
    for i in range(L - 2, -1, -1):
        valid = mask[:, i + 1]
        w = E[:, i + 1, :] * beta[:, i + 1, :] / c[:, i + 1][:, None]
        beta[:, i, :] = np.where(valid[:, None], w @ A.T, 1.0)
    loglik = float(np.log(c[mask]).sum())
    gamma = alpha * beta * mask[:, :, None]
    xi = np.zeros((K, K))
    if L > 1:
        W = E[:, 1:, :] * beta[:, 1:, :] / c[:, 1:, None]
        left = alpha[:, :-1, :] * mask[:, 1:, None]
        xi = A * np.einsum("sik,sij->kj", left, W)
    return loglik, gamma, xi


def _mstep(gamma, xi, X, P, mask, T, allow, smooth):
    K = gamma.shape[2]
    pi = gamma[:, 0, :].sum(axis=0) + smooth
    pi = pi / pi.sum()
    A = _normalise_rows(xi + smooth)
    flat = (P[mask] * T + X[mask])
    Bc = np.zeros((K, T + 1, T))
    for z in range(K):
        Bc[z] = np.bincount(flat, weights=gamma[:, :, z][mask],
                            minlength=(T + 1) * T).reshape(T + 1, T)
    Bc = _normalise_rows(Bc + smooth, allow)
    return pi, A, Bc


def fit_switching(phrase_lists, k, seed, n_restarts=EM_RESTARTS, max_iter=EM_MAX_ITER, tol=EM_TOL,
                  smooth=SMOOTH):
    """Fit a K-section Markov-switching phrase-type chain by EM (several seeded restarts, best final
    log-likelihood kept). Returns a dict with the parameters, the per-phrase section assignment
    (argmax posterior, one array per song) and fit diagnostics."""
    types, X, P, lens, mask, T = _prepare(phrase_lists)
    allow = _allowed(T)
    rng = np.random.default_rng(int(seed))
    bigram = np.zeros((T + 1, T))
    np.add.at(bigram, (P[mask], X[mask]), 1.0)
    base = (bigram + 0.5) * allow
    best = None
    lls = []
    for r in range(int(n_restarts)):
        pi = rng.random(k) + 1.0
        pi = pi / pi.sum()
        A = _normalise_rows(rng.random((k, k)) + 1.0 + 2.0 * np.eye(k))  # sticky start
        B = _normalise_rows(base[None, :, :] * (0.05 + rng.exponential(1.0, (k, T + 1, T))), allow)
        last, n_iter, converged = None, 0, False
        for it in range(int(max_iter)):
            ll, gamma, xi = _estep(pi, A, B, X, P, mask)
            n_iter = it + 1
            if last is not None and abs(ll - last) <= tol * abs(last):
                converged = True
                break
            last = ll
            if it == int(max_iter) - 1:
                break
            pi, A, B = _mstep(gamma, xi, X, P, mask, T, allow, smooth)
        lls.append(round(ll, 6))
        if best is None or ll > best["loglik"]:
            best = {"loglik": ll, "pi": pi, "A": A, "B": B, "gamma": gamma, "n_iter": n_iter,
                    "converged": converged, "restart": r}
    assign = [best["gamma"][s, :int(lens[s]), :].argmax(axis=1) for s in range(len(lens))]
    occupancy = [float(np.mean(np.concatenate(assign) == z)) for z in range(k)]
    return {"types": types, "pi": best["pi"], "A": best["A"], "B": best["B"], "assign": assign,
            "songs": [p for p in phrase_lists if len(p) > 0], "loglik": best["loglik"],
            "n_iter": best["n_iter"], "converged": best["converged"], "restart_lls": lls,
            "best_restart": best["restart"], "occupancy": occupancy, "n_phrases": int(lens.sum())}


def _cum(row):
    return np.cumsum(np.asarray(row, dtype=float)).tolist()


def _draw(cum, rng):
    i = bisect.bisect_right(cum, rng.random() * cum[-1])
    return min(i, len(cum) - 1)


# ----------------------------------------------------------------------------- copy families

class E15Gen:
    """E15: the stage-10B E7 chain (type chain plus (previous type, type) lengths) with memory up to
    15 phrases. A context is used only if it was seen at least 5 times."""

    def __init__(self, phrase_lists, seed=None, order=ORDER_E15):
        self.base = b.TypeChainGen(phrase_lists, order=order)
        self.order = order
        self.context_use = self.base.context_use

    def song(self, target, rng):
        return self.base.song(int(target), rng)

    def describe(self):
        use = self.context_use
        return {"order": self.order,
                "context_use": None if use is None else [round(x, 6) for x in use],
                "share_positions_with_context_over_7": None if use is None else round(sum(use[8:]), 6)}


class SwitchingGen:
    """MS-K: K section states. Fitted by EM on phrase types; lengths per (section, type) from the
    argmax-posterior section of each training phrase (backed off to the type's lengths when a
    (section, type) pair has fewer than 5 phrases)."""

    def __init__(self, phrase_lists, k, seed):
        self.k = int(k)
        fit = fit_switching(phrase_lists, self.k, seed)
        self.fit_info = {"loglik": fit["loglik"], "n_iter": fit["n_iter"],
                         "converged": fit["converged"], "restart_lls": fit["restart_lls"],
                         "best_restart": fit["best_restart"], "n_phrases": fit["n_phrases"],
                         "n_types": len(fit["types"])}
        self.types = fit["types"]
        pi, A, B = fit["pi"], fit["A"], fit["B"]
        self.pi, self.A = pi, A
        self.cum_pi = _cum(pi)
        self.cum_A = [_cum(A[z]) for z in range(self.k)]
        self.cum_B = [[_cum(B[z, p]) for p in range(B.shape[1])] for z in range(self.k)]
        self.lens = defaultdict(list)
        self.by_type = defaultdict(list)
        for song, z_of in zip(fit["songs"], fit["assign"]):
            for (t, m), z in zip(song, z_of):
                self.lens[(int(z), int(t))].append(int(m))
                self.by_type[int(t)].append(int(m))
        self.occupancy = fit["occupancy"]

    def length(self, z, t, rng):
        v = self.lens.get((z, t))
        if v is not None and len(v) >= MIN_LEN:
            return rng.choice(v)
        v = self.by_type.get(t)
        return rng.choice(v) if v else 1

    def song(self, target, rng):
        seq, prev = [], 0
        z = _draw(self.cum_pi, rng)
        target = int(target)
        while len(seq) < target:
            xi = _draw(self.cum_B[z][prev], rng)
            t = self.types[xi]
            seq.extend([t] * self.length(z, t, rng))
            prev = xi + 1
            z = _draw(self.cum_A[z], rng)
        return seq[:target]

    def describe(self):
        d = dict(self.fit_info)
        d["k"] = self.k
        d["section_occupancy"] = [round(x, 6) for x in self.occupancy]
        d["section_self_transition"] = [round(float(self.A[z, z]), 6) for z in range(self.k)]
        return d


def _fit_seed(cell, tag, bird):
    key = "%s|%s|%s" % (cell, tag, bird)
    return (SEED * 1000003 + zlib.crc32(key.encode("utf-8"))) % (2 ** 32)


def make_gen(cell, phrase_lists, tag, bird):
    if cell == "E15":
        return E15Gen(phrase_lists)
    if cell == "MS4":
        return SwitchingGen(phrase_lists, 4, _fit_seed(cell, tag, bird))
    if cell == "MS8":
        return SwitchingGen(phrase_lists, 8, _fit_seed(cell, tag, bird))
    raise ValueError(cell)


class CellGen:
    """Copies of a whole corpus for one cell, each bird fitted and generated on its own; song i is
    replaced by a copy of the same length from its own bird's generator. tag names what the fit saw
    (the real corpus or one world) and only seeds the EM restarts."""

    def __init__(self, cell, enc, groups, tag="real"):
        if cell not in REAL_CELLS:
            raise ValueError(cell)
        self.cell = cell
        self.lens = [len(s) for s in enc]
        self.n = len(enc)
        self.birds = b.bird_phrases(enc, groups)
        self.gens = {g: make_gen(cell, ph, tag, g) for g, (idx, ph) in self.birds.items()}

    def corpus(self, rng):
        out = [None] * self.n
        for g, (idx, ph) in self.birds.items():
            gen = self.gens[g]
            for i in idx:
                out[i] = gen.song(self.lens[i], rng)
        return out

    def describe(self):
        return {"cell": self.cell, "birds": {str(g): gen.describe() for g, gen in self.gens.items()}}


# ----------------------------------------------------------------------------- runs

def _save(out_dir, name, res):
    p = os.path.join(out_dir, name)
    with open(p + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    os.replace(p + ".tmp", p)


def _copy_manifest(out_dir):
    m = os.path.join(HERE, "fetch_manifest.json")
    if os.path.exists(m):
        shutil.copyfile(m, os.path.join(out_dir, "fetch_manifest.json"))


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _versions():
    try:
        import scipy
        sp = scipy.__version__
    except ImportError:
        sp = "missing"
    return {"python": sys.version.split()[0], "numpy": np.__version__, "scipy": sp}


def rounds(units, tag, deadline, n_sur, backend, t0, save):
    """Round-robin copies over units. A unit is {"key", "holder", "cell", "gen", "obs_gap"}; units
    sharing a holder (and its observed gap) are written together into holder["cells"], with the
    mean signal curve of each cell in holder["mean_sig_curve"]."""
    st = {}
    for u in units:
        st[u["key"]] = {"gaps": [], "fires": 0, "reaches": [], "sum": None, "n_sig": None}
    stopped = None

    def write():
        by_holder = {}
        for u in units:
            by_holder.setdefault(id(u["holder"]), (u["holder"], []))[1].append(u)
        for _, (h, us) in by_holder.items():
            cells = tuple(u["cell"] for u in us)
            h["cells"] = b.cell_rows(us[0]["obs_gap"], {u["cell"]: st[u["key"]]["gaps"] for u in us},
                                     {u["cell"]: st[u["key"]]["fires"] for u in us},
                                     {u["cell"]: st[u["key"]]["reaches"] for u in us}, cells, MIN_SUR)
            curves = h.setdefault("mean_sig_curve", {})
            for u in us:
                s = st[u["key"]]
                if s["sum"] is not None:
                    curves[u["cell"]] = [round(x / c, 8) if c else None
                                         for x, c in zip(s["sum"], s["n_sig"])]

    for i in range(n_sur):
        for u in units:
            if time.time() > deadline:
                stopped = "budget reached at copy %d" % i
                break
            rng = surrogates.rng_for(SEED, tag, u["key"], i)
            seqs = u["gen"].corpus(rng)
            v, sig = b.score(seqs, rng.randrange(2 ** 32), backend)
            s = st[u["key"]]
            s["gaps"].append(v.get("gap"))
            s["fires"] += int(bool(v.get("fire_strong")))
            s["reaches"].append(b.reach(sig))
            if s["sum"] is None:
                s["sum"], s["n_sig"] = [0.0] * len(sig), [0] * len(sig)
            for k, x in enumerate(sig):
                if x is not None and not (isinstance(x, float) and math.isnan(x)):
                    s["sum"][k] += x
                    s["n_sig"][k] += 1
        write()
        save()
        print(tag, "round", i + 1, "done at", round((time.time() - t0) / 60, 1), "min", flush=True)
        if stopped:
            break
    write()
    return stopped


def _load(data_dir, birds, urls):
    birds = s10.BIRDS if birds is None else birds
    urls = s10.URLS if urls is None else urls
    return b.load_all(data_dir, birds, urls)


def run_real(data_dir, out_dir, budget_minutes, backend="auto", birds=None, n_sur=None,
             urls=None, cells=REAL_CELLS):
    n_sur = N_SUR if n_sur is None else n_sur
    t0 = time.time()
    deadline = t0 + 60 * float(budget_minutes)
    os.makedirs(out_dir, exist_ok=True)
    _copy_manifest(out_dir)
    name = "stage10e_real.json"
    res = {"stage": "10E-canary-real", "seed": SEED, "n_copies_planned": n_sur,
           "versions": _versions(), "started": _now()}
    enc, groups, symbols, info = _load(data_dir, birds, urls)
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
    gens, res["fit_minutes"] = {}, {}
    for c in cells:
        t1 = time.time()
        gens[c] = CellGen(c, enc, groups, "real")
        res["fit_minutes"][c] = round((time.time() - t1) / 60, 2)
        print("fitted", c, res["fit_minutes"][c], "min", flush=True)
        res.setdefault("generators", {})[c] = gens[c].describe()
        _save(out_dir, name, res)
    units = [{"key": c, "holder": res, "cell": c, "gen": gens[c], "obs_gap": v.get("gap")} for c in cells]
    res["stopped"] = rounds(units, "real", deadline, n_sur, backend, t0,
                            lambda: _save(out_dir, name, res))
    res["minutes"] = round((time.time() - t0) / 60, 1)
    res["finished"] = _now()
    _save(out_dir, name, res)
    for c, row in res["cells"].items():
        print("CELL", c, "n", row["n"], "fires", row["fires"], "p", row["p_gap"], flush=True)
    return 0


def run_self(data_dir, out_dir, budget_minutes, backend="auto", birds=None, n_sur=None,
             urls=None, n_cand=N_CAND, n_target=N_TARGET):
    n_sur = N_SUR if n_sur is None else n_sur
    t0 = time.time()
    deadline = t0 + 60 * float(budget_minutes)
    os.makedirs(out_dir, exist_ok=True)
    _copy_manifest(out_dir)
    name = "stage10e_self.json"
    res = {"stage": "10E-canary-self", "seed": SEED, "n_copies_planned": n_sur,
           "n_candidates_planned": n_cand, "n_target_firing": n_target, "worlds": {},
           "versions": _versions(), "started": _now()}
    enc, groups, symbols, info = _load(data_dir, birds, urls)
    res["data"] = info
    if enc is None:
        res["data_stop"] = "annotation CSV missing"
        _save(out_dir, name, res)
        print("DATA_STOP", flush=True)
        return 3
    save = lambda: _save(out_dir, name, res)  # noqa: E731
    firing = []
    for fam, cell, prefix in SELF_FAMILIES:
        t1 = time.time()
        maker = CellGen(cell, enc, groups, "maker-" + fam)
        res.setdefault("maker_fit_minutes", {})[fam] = round((time.time() - t1) / 60, 2)
        res.setdefault("maker_generators", {})[fam] = maker.describe()
        save()
        n_fire = 0
        for i in range(n_cand):
            if n_fire >= n_target:
                break
            wname = "%s%02d" % (prefix, i + 1)
            if time.time() > deadline:
                res.setdefault("stopped_worlds", {})[fam] = "budget reached before candidate %s" % wname
                break
            rng = surrogates.rng_for(SEED, "world", fam, i)
            wenc = maker.corpus(rng)
            v, sig = b.score(wenc, surrogates.rng_for(SEED, "world-observed", wname).randrange(2 ** 32),
                             backend)
            wres = {"family": fam, "maker": cell, "check_cell": cell, "candidate_index": i + 1,
                    "observed": v, "observed_reach": b.reach(sig), "observed_sig": sig}
            res["worlds"][wname] = wres
            print("world", wname, json.dumps(v), flush=True)
            if v.get("fire_strong"):
                n_fire += 1
                firing.append((wname, fam, cell, wenc, v.get("gap")))
            else:
                wres["status"] = "world does not fire; no copies"
            save()
    for fam, cell, prefix in SELF_FAMILIES:
        units = []
        for wname, f, check, wenc, gap in firing:
            if f != fam:
                continue
            units.append({"key": wname, "holder": res["worlds"][wname], "cell": check,
                          "gen": CellGen(check, wenc, groups, wname), "obs_gap": gap})
            res["worlds"][wname]["copy_generator"] = units[-1]["gen"].describe()
            save()
        if units:
            stop = rounds(units, "self-" + fam, deadline, n_sur, backend, t0, save)
            res.setdefault("stopped", {})[fam] = stop
            save()
    res["minutes"] = round((time.time() - t0) / 60, 1)
    res["finished"] = _now()
    save()
    return 0


# ----------------------------------------------------------------------------- grading

def _family(selfres, fam):
    return [w for _, w in sorted(((selfres or {}).get("worlds") or {}).items()) if w.get("family") == fam]


def _fires(w):
    o = w.get("observed") or {}
    return o.get("best") is not None and bool(o.get("fire_strong"))


def _family_check(selfres, fam, n_cand):
    """(status, n_scored, n_firing, n_exceeds) for one self-check family. Status: NOT_INFORMATIVE
    (every candidate scored, fewer than MIN_FIRE fire), UNFINISHED (fewer than MIN_FIRE fire so far
    and candidates left), UNGRADED (informative but a firing world's copies are not graded yet), PASS
    or FAIL (EXCEEDS in more than MAX_EXCEEDS firing worlds); None if the family was never scored."""
    ws = _family(selfres, fam)
    if not ws:
        return None, 0, 0, 0
    fire = [w for w in ws if _fires(w)]
    if len(fire) < MIN_FIRE:
        return ("NOT_INFORMATIVE" if len(ws) >= n_cand else "UNFINISHED"), len(ws), len(fire), 0
    exceeds = 0
    for w in fire:
        row = (w.get("cells") or {}).get(w.get("check_cell"))
        if not row or not row.get("graded"):
            return "UNGRADED", len(ws), len(fire), exceeds
        if row.get("p_gap") is not None and row["p_gap"] <= ALPHA:
            exceeds += 1
    return ("PASS" if exceeds <= MAX_EXCEEDS else "FAIL"), len(ws), len(fire), exceeds


def self_status(selfres):
    """SELF_PASS / SELF_FAIL / SELF_NOT_INFORMATIVE / SELF_UNGRADED (None without self results).
    PASS: every informative family is calibrated and at least one is informative."""
    if not selfres or not selfres.get("worlds"):
        return None
    n_cand = selfres.get("n_candidates_planned", N_CAND)
    sts = [_family_check(selfres, fam, n_cand)[0] for fam, _, _ in SELF_FAMILIES]
    if "FAIL" in sts:
        return "SELF_FAIL"
    if "UNGRADED" in sts:
        return "SELF_UNGRADED"
    if "PASS" in sts:
        return "SELF_PASS"
    if "UNFINISHED" in sts or None in sts:
        return "SELF_UNGRADED"
    return "SELF_NOT_INFORMATIVE"


def _row(rows, c):
    r = rows.get(c) or {}
    return r if r.get("graded") else None


def _fires_half(rows, c):
    r = _row(rows, c)
    return None if r is None else (2 * r["fires"] >= r["n"])


def _matched(rows, c):
    r = _row(rows, c)
    return bool(r) and 2 * r["fires"] >= r["n"] and r.get("p_gap") is not None and r["p_gap"] > ALPHA


def _exceeds(rows, c):
    r = _row(rows, c)
    return bool(r) and r.get("p_gap") is not None and r["p_gap"] <= ALPHA


def headline(real, selfres=None):
    """(headline, matched cells, base headline without suffix)."""
    obs = (real or {}).get("observed") or {}
    if obs.get("best") is None:
        return "NO_FIT", [], "NO_FIT"
    if not obs.get("fire_strong"):
        return "NO_FIRE", [], "NO_FIRE"
    rows = real.get("cells") or {}
    if any(_row(rows, c) is None for c in REAL_CELLS):
        return "UNGRADED", [], "UNGRADED"
    if _matched(rows, "E15"):
        base, cells = "DEEP_MEMORY_SUFFICES", ["E15"]
    elif _matched(rows, "MS4") or _matched(rows, "MS8"):
        base, cells = "SECTIONS_SUFFICE", [c for c in ("MS4", "MS8") if _matched(rows, c)]
    elif all(_exceeds(rows, c) for c in REAL_CELLS):
        base, cells = "EXCEEDS_SECTION_CHAINS", []
    else:
        base, cells = "UNRESOLVED", []
    head = base if self_status(selfres) == "SELF_PASS" else base + "_UNCHECKED"
    return head, cells, base


def grade_results(real, selfres=None):
    real = real or {}
    obs = real.get("observed") or {}
    rows = real.get("cells") or {}
    out = {}
    out["X1"] = (abs(obs["gap"] - REAL_GAP_REGISTERED) < 0.01) if obs.get("gap") is not None else None
    out["X2"] = _fires_half(rows, "E15")
    out["X3"] = _fires_half(rows, "MS8")
    out["X4"] = _fires_half(rows, "MS4")
    head, cells, base = headline(real, selfres)
    out["X5"] = None if base in ("NO_FIT", "NO_FIRE", "UNGRADED") else (base == "EXCEEDS_SECTION_CHAINS")
    n_cand = (selfres or {}).get("n_candidates_planned", N_CAND)
    n_target = (selfres or {}).get("n_target_firing", N_TARGET)
    ms8 = _family_check(selfres, "W-MS8", n_cand)
    if ms8[0] is None:
        out["X6"] = None
    elif ms8[2] >= n_target:
        out["X6"] = True
    elif ms8[1] >= n_cand:
        out["X6"] = False
    else:
        out["X6"] = None
    st = self_status(selfres)
    out["X7"] = {"SELF_PASS": True, "SELF_FAIL": False}.get(st)
    terms = [(p - (1.0 if out[k] else 0.0)) ** 2 for k, _, p in PREDICTIONS if out[k] is not None]
    fams = {}
    for fam, _, _ in SELF_FAMILIES:
        s = _family_check(selfres, fam, n_cand)
        fams[fam] = dict(zip(("status", "n_scored", "n_firing", "n_exceeds"), s))
    return {"headline": head, "base_headline": base, "matched_cells": cells, "self_check": st,
            "self_check_families": fams,
            "observed_gap": obs.get("gap"), "outcomes": out, "n_graded": len(terms),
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
    print("HEADLINE", g["headline"], g["matched_cells"], "SELF", g["self_check"])
    for p in g["predictions"]:
        print("PREDICTION", p["id"], p["name"], "prob", p["prob"], "outcome", p["outcome"])
    print("BRIER", g["brier"], "graded", g["n_graded"])
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for mode, budget in (("run-real", 600), ("run-self", 660)):
        r = sub.add_parser(mode)
        r.add_argument("--data-dir", required=True)
        r.add_argument("--out-dir", required=True)
        r.add_argument("--budget-minutes", type=float, default=budget)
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
