# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Stage 10B of birdsong-mi-decay-test: canary song against LONGER finite-state copies
(pre-registered in AMENDMENT-10B-CANARY.md before any 10B output existed).

Stage 10 found that pooled canary song fires the composite MI-decay "hierarchy" verdict with an
AICc gap of 100.36 while none of 22 per-bird copies with short memory (syllable k-grams k<=3,
phrase semi-Markov chains with phrase memory <=3) fires. Stage 10B asks whether finite-state
copies with longer or hidden memory, fitted to each bird, close that gap:

  E7  variable-order phrase-type chain, memory up to 7 phrases (a context is used only if it was
      seen at least 5 times, in the spirit of prediction suffix trees), each song starting from a
      begin marker; phrase lengths drawn from the bird's lengths for (previous type, type).
  J3  variable-order chain (memory up to 3) over joint tokens (phrase type, length tercile of that
      type), so phrase length and later transitions are coupled both ways; the length is drawn
      from the bird's phrases with that token.
  H8, H24  hidden Markov models over phrase types (8 and 24 hidden states, Baum-Welch, 2 restarts),
      lengths as in E7.

Self-check (run-self): two finite-state worlds made from each bird's own 12-state HMM (as fitted,
and with doubled state persistence). If a world fires the verdict, H24 and E7 copies fitted to the
WORLD are scored like the real data; H24 must match a world built from a smaller HMM.

  python stage10b.py run-real --data-dir DATA --out-dir OUT [--budget-minutes 640]
  python stage10b.py run-self --data-dir DATA --out-dir OUT [--budget-minutes 640]
  python stage10b.py grade --real OUT_REAL/stage10b_real.json --self OUT_SELF/stage10b_self.json --out G.json
"""
import argparse
import bisect
import json
import os
import shutil
import sys
import time
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
S10_DIR = os.path.join(os.path.dirname(HERE), "stage10-canary")
sys.path.insert(0, S10_DIR)

import stage10 as s10  # noqa: E402
from mi_decay_null import calibration as cal  # noqa: E402
from mi_decay_null import estimator, surrogates  # noqa: E402

SEED = 20261203
BOS = -1
MAX_ORDER_E = 7
ORDER_J = 3
MIN_CTX = 5
MIN_LEN = 5
HMM_K_REAL = (8, 24)
HMM_K_WORLD = 12
HMM_K_CHECK = 24
HMM_ITERS = 40
HMM_RESTARTS = 2
HMM_TOL = 1e-5
STICKY = 0.5
MAX_REDRAW = 20
N_SUR = 39
MIN_SUR = 19
ALPHA = 0.05
STAGE10_GAP = 100.35689112337673
REAL_CELLS = ("E7", "J3", "H8", "H24")
SELF_CELLS = ("H24", "E7")
WORLDS = ("W1", "W2")
PREDICTIONS = (("P1", "observed_reproduces_stage10", 0.85),
               ("P2", "E7_matched", 0.30),
               ("P3", "J3_matched", 0.25),
               ("P4", "H24_matched", 0.35),
               ("P5", "any_cell_matched", 0.50),
               ("P6", "world_W1_fires", 0.40),
               ("P7", "self_check_pass", 0.70))


# ----------------------------------------------------------------------------- models

def _freeze(counts):
    syms = sorted(counts)
    cum, tot = [], 0
    for x in syms:
        tot += counts[x]
        cum.append(tot)
    return syms, cum, tot


def _draw(cum, rng):
    i = bisect.bisect_right(cum, rng.random() * cum[-1])
    return min(i, len(cum) - 1)


class VarOrderModel:
    """Memory up to `order` over int tokens >= 0. Every training sequence is preceded by a begin
    marker BOS, so song openings are learned. When generating, the longest suffix of the history
    (which starts with BOS) that occurred at least `min_count` times as a context is used; the
    empty context (all tokens) is the last resort and never yields BOS."""

    def __init__(self, seqs, order, min_count):
        self.order, self.min_count = int(order), int(min_count)
        counts = [dict() for _ in range(self.order + 1)]
        for s in seqs:
            h = [BOS] + list(s)
            for t in range(1, len(h)):
                for j in range(0, min(self.order, t) + 1):
                    ctx = tuple(h[t - j:t])
                    c = counts[j].get(ctx)
                    if c is None:
                        c = counts[j][ctx] = {}
                    c[h[t]] = c.get(h[t], 0) + 1
        if not counts[0]:
            raise ValueError("no tokens to learn from")
        self.tables = [{ctx: _freeze(c) for ctx, c in table.items()} for table in counts]

    def next_symbol(self, history, rng):
        """history: list starting with BOS."""
        top = min(self.order, len(history))
        for j in range(top, 0, -1):
            e = self.tables[j].get(tuple(history[len(history) - j:]))
            if e is not None and e[2] >= self.min_count:
                return e[0][_draw(e[1], rng)]
        e = self.tables[0][()]
        return e[0][_draw(e[1], rng)]

    def context_use(self, seqs):
        """Share of training positions at which each context length would be used (descriptive)."""
        use = [0] * (self.order + 1)
        for s in seqs:
            h = [BOS] + list(s)
            for t in range(1, len(h)):
                top = min(self.order, t)
                chosen = 0
                for j in range(top, 0, -1):
                    e = self.tables[j].get(tuple(h[t - j:t]))
                    if e is not None and e[2] >= self.min_count:
                        chosen = j
                        break
                use[chosen] += 1
        tot = sum(use)
        return [u / tot for u in use] if tot else None


class LengthSampler:
    """Phrase lengths of one bird for (previous type, type), with BOS as the previous type of a
    song's first phrase; falls back to the type's lengths when a pair has fewer than min_count."""

    def __init__(self, phrase_lists, min_count=MIN_LEN):
        self.by_type, self.by_ctx = defaultdict(list), defaultdict(list)
        for p in phrase_lists:
            prev = BOS
            for t, n in p:
                self.by_type[t].append(n)
                self.by_ctx[(prev, t)].append(n)
                prev = t
        self.min_count = min_count

    def draw(self, prev, t, rng):
        v = self.by_ctx.get((prev, t))
        if v is not None and len(v) >= self.min_count:
            return rng.choice(v)
        v = self.by_type.get(t)
        return rng.choice(v) if v else 1


def length_cuts(phrase_lists):
    """{type: (q1, q2)} tercile cut points of that bird's phrase lengths for the type."""
    by = defaultdict(list)
    for p in phrase_lists:
        for t, n in p:
            by[t].append(n)
    cuts = {}
    for t, v in by.items():
        v = sorted(v)
        cuts[t] = (v[len(v) // 3], v[(2 * len(v)) // 3])
    return cuts


def length_bin(n, cut):
    return 0 if n < cut[0] else (1 if n < cut[1] else 2)


class TypeChainGen:
    """E7: variable-order chain over phrase types plus context-dependent phrase lengths."""

    def __init__(self, phrase_lists, order=MAX_ORDER_E, min_count=MIN_CTX):
        types = [[t for t, _ in p] for p in phrase_lists]
        self.model = VarOrderModel(types, order, min_count)
        self.lens = LengthSampler(phrase_lists)
        self.context_use = self.model.context_use(types)

    def song(self, target, rng):
        hist, seq = [BOS], []
        while len(seq) < target:
            prev = hist[-1]
            t = self.model.next_symbol(hist, rng)
            tries = 0
            while t == prev and tries < MAX_REDRAW:
                t = self.model.next_symbol(hist, rng)
                tries += 1
            hist.append(t)
            seq.extend([t] * self.lens.draw(prev, t, rng))
        return seq[:target]


class JointChainGen:
    """J3: variable-order chain over (type, length tercile) tokens; lengths drawn per token."""

    def __init__(self, phrase_lists, order=ORDER_J, min_count=MIN_CTX):
        self.cuts = length_cuts(phrase_lists)
        toks, self.tok_lens = [], defaultdict(list)
        for p in phrase_lists:
            row = []
            for t, n in p:
                k = 3 * t + length_bin(n, self.cuts[t])
                row.append(k)
                self.tok_lens[k].append(n)
            toks.append(row)
        self.model = VarOrderModel(toks, order, min_count)
        self.context_use = self.model.context_use(toks)

    def song(self, target, rng):
        hist, seq, prev = [BOS], [], BOS
        while len(seq) < target:
            k = self.model.next_symbol(hist, rng)
            tries = 0
            while k // 3 == prev and tries < MAX_REDRAW:
                k = self.model.next_symbol(hist, rng)
                tries += 1
            hist.append(k)
            prev = k // 3
            seq.extend([prev] * rng.choice(self.tok_lens[k]))
        return seq[:target]


def fit_hmm(seqs, n_sym, n_states, seed, n_iter=HMM_ITERS, restarts=HMM_RESTARTS, tol=HMM_TOL):
    """Baum-Welch (scaled forward-backward) for a discrete HMM over int sequences 0..n_sym-1.
    Returns {"pi", "A", "B" (numpy arrays), "loglik", "iters"} of the best restart."""
    import numpy as np
    arrs = [np.asarray(s, dtype=np.int64) for s in seqs if len(s) > 0]
    if not arrs:
        raise ValueError("no sequences")
    K = int(n_states)
    emp = np.bincount(np.concatenate(arrs), minlength=n_sym).astype(float) + 1e-3
    emp /= emp.sum()
    best = None
    for r in range(restarts):
        g = np.random.default_rng([int(seed) % (2 ** 32), K, r])
        pi = np.full(K, 1.0 / K)
        A = 0.5 * g.dirichlet(np.ones(K), size=K) + 0.5 / K
        B = 0.5 * g.dirichlet(np.ones(n_sym), size=K) + 0.5 * emp[None, :]
        prev_ll, ll, it = -np.inf, None, 0
        for it in range(1, n_iter + 1):
            pi_acc = np.zeros(K)
            A_acc = np.zeros((K, K))
            Bt_acc = np.zeros((n_sym, K))
            ll = 0.0
            for s in arrs:
                T = len(s)
                Bs = B[:, s].T
                alpha = np.empty((T, K))
                c = np.empty(T)
                a = pi * Bs[0]
                c[0] = a.sum()
                alpha[0] = a / c[0]
                for t in range(1, T):
                    a = (alpha[t - 1] @ A) * Bs[t]
                    c[t] = a.sum()
                    alpha[t] = a / c[t]
                beta = np.empty((T, K))
                beta[T - 1] = 1.0
                for t in range(T - 2, -1, -1):
                    beta[t] = (A @ (Bs[t + 1] * beta[t + 1])) / c[t + 1]
                gamma = alpha * beta
                ll += float(np.log(c).sum())
                pi_acc += gamma[0]
                if T > 1:
                    W = Bs[1:] * beta[1:] / c[1:, None]
                    A_acc += A * (alpha[:-1].T @ W)
                np.add.at(Bt_acc, s, gamma)
            pi = pi_acc + 1e-6
            pi /= pi.sum()
            A = A_acc + 1e-6
            A /= A.sum(axis=1, keepdims=True)
            B = Bt_acc.T + 1e-6
            B /= B.sum(axis=1, keepdims=True)
            if ll - prev_ll < tol * abs(ll):
                break
            prev_ll = ll
        if best is None or ll > best["loglik"]:
            best = {"pi": pi, "A": A, "B": B, "loglik": ll, "iters": it, "restart": r}
    return best


def sticky(hmm, weight=STICKY):
    """Same HMM with each hidden state's persistence raised: A' = weight*I + (1-weight)*A."""
    import numpy as np
    out = dict(hmm)
    K = hmm["A"].shape[0]
    out["A"] = weight * np.eye(K) + (1.0 - weight) * hmm["A"]
    return out


class HmmGen:
    """Phrase types from an HMM (a draw equal to the previous type is redrawn, state and type
    together, up to MAX_REDRAW times); phrase lengths as in E7."""

    def __init__(self, hmm, lens):
        def cum(row):
            out, tot = [], 0.0
            for x in row:
                tot += float(x)
                out.append(tot)
            return out
        self.pi = cum(hmm["pi"])
        self.A = [cum(row) for row in hmm["A"]]
        self.B = [cum(row) for row in hmm["B"]]
        self.lens = lens
        self.loglik = hmm.get("loglik")

    def song(self, target, rng):
        seq, state, prev = [], None, BOS
        while len(seq) < target:
            for _ in range(MAX_REDRAW + 1):
                s_new = _draw(self.pi, rng) if state is None else _draw(self.A[state], rng)
                t = _draw(self.B[s_new], rng)
                if t != prev:
                    break
            state = s_new
            seq.extend([t] * self.lens.draw(prev, t, rng))
            prev = t
        return seq[:target]


def bird_phrases(enc, groups):
    """{bird: (indices, phrase lists)}."""
    out = {}
    for g, idx in surrogates.group_indices(len(enc), groups).items():
        out[g] = (idx, [s10.phrases(enc[i]) for i in idx])
    return out


def build_gens(cell, enc, groups, n_sym, seed):
    """{bird: generator} for a cell name (E7, J3, H<k>) fitted to each bird's sequences in enc."""
    gens = {}
    for g, (idx, ph) in bird_phrases(enc, groups).items():
        if cell == "E7":
            gens[g] = TypeChainGen(ph)
        elif cell == "J3":
            gens[g] = JointChainGen(ph)
        elif cell.startswith("H"):
            hmm = fit_hmm([[t for t, _ in p] for p in ph], n_sym, int(cell[1:]),
                          surrogates.rng_for(seed, "hmm", cell, g).randrange(2 ** 32))
            gens[g] = HmmGen(hmm, LengthSampler(ph))
        else:
            raise ValueError(cell)
    return gens


def corpus(gens, enc, groups, rng):
    return [gens[g].song(len(s), rng) for s, g in zip(enc, groups)]


def gen_info(gens):
    out = {}
    for g, gen in gens.items():
        d = {}
        if getattr(gen, "context_use", None) is not None:
            d["context_use"] = [round(x, 6) for x in gen.context_use]
        if getattr(gen, "loglik", None) is not None:
            d["loglik"] = gen.loglik
        out[str(g)] = d
    return out


# ----------------------------------------------------------------------------- scoring

def reach(sig):
    pos = [i for i, v in enumerate(sig) if v is not None and v > 0]
    return {"n_positive": len(pos), "last_positive_d": (s10.SYL_DISTANCES[pos[-1]] if pos else None)}


def score(seqs, sd, backend="auto"):
    v, sig = s10.score(seqs, s10.SYL_DISTANCES, sd, backend)
    return s10.slim(v), sig


def load_all(data_dir, birds, urls):
    info, songs, groups = {}, [], []
    for b in birds:
        path, inf = s10.fetch_bird(b, data_dir, urls=urls)
        info[b] = inf
        if path is None:
            return None, None, None, info
        s = [x for x in s10.load_songs(path) if x]
        songs.extend(s)
        groups.extend([b] * len(s))
    enc, symbols = estimator.encode(songs)
    return enc, groups, symbols, info


def cell_rows(obs_gap, gaps, fires, reaches, cells, min_sur=None):
    min_sur = MIN_SUR if min_sur is None else min_sur
    rows = {}
    for c in cells:
        g = gaps[c]
        graded = len(g) >= min_sur
        rows[c] = {"n": len(g), "fires": fires[c], "gaps": g, "graded": graded,
                   "p_gap": cal.p_value(obs_gap, g) if graded else None,
                   "max_gap": max([x for x in g if x is not None], default=None),
                   "reach": reaches[c]}
    return rows


def _save(out_dir, name, res):
    p = os.path.join(out_dir, name)
    with open(p + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    os.replace(p + ".tmp", p)


def _copy_manifest(out_dir):
    m = os.path.join(HERE, "fetch_manifest.json")
    if os.path.exists(m):
        shutil.copyfile(m, os.path.join(out_dir, "fetch_manifest.json"))


def _surrogate_rounds(holder, save, enc, groups, gens, obs_gap, cells, tag, deadline,
                      n_sur, backend, t0):
    """Round-robin copies over cells; rows go into holder["cells"]; save() writes the whole file."""
    gaps = {c: [] for c in cells}
    fires = {c: 0 for c in cells}
    reaches = {c: [] for c in cells}
    stopped = None
    for i in range(n_sur):
        for c in cells:
            if time.time() > deadline:
                stopped = "budget reached at surrogate %d" % i
                break
            rng = surrogates.rng_for(SEED, tag, c, i)
            v, sig = score(corpus(gens[c], enc, groups, rng), rng.randrange(2 ** 32), backend)
            gaps[c].append(v["gap"])
            fires[c] += int(bool(v["fire_strong"]))
            reaches[c].append(reach(sig))
        if stopped:
            break
        holder["cells"] = cell_rows(obs_gap, gaps, fires, reaches, cells)
        save()
        print(tag, "round", i + 1, "done at", round((time.time() - t0) / 60, 1), "min", flush=True)
    holder["cells"] = cell_rows(obs_gap, gaps, fires, reaches, cells)
    return stopped


def run_real(data_dir, out_dir, budget_minutes, backend="auto", birds=s10.BIRDS, n_sur=N_SUR,
             urls=s10.URLS, cells=REAL_CELLS):
    t0 = time.time()
    deadline = t0 + 60 * budget_minutes
    os.makedirs(out_dir, exist_ok=True)
    _copy_manifest(out_dir)
    name = "stage10b_real.json"
    res = {"stage": "10B-canary-real", "seed": SEED, "n_surrogates_planned": n_sur,
           "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    enc, groups, symbols, info = load_all(data_dir, birds, urls)
    res["data"] = info
    if enc is None:
        res["data_stop"] = "annotation CSV missing"
        _save(out_dir, name, res)
        print("DATA_STOP", flush=True)
        return 3
    res["n_songs"], res["n_syllables"] = len(enc), sum(len(s) for s in enc)
    v, sig = score(enc, surrogates.rng_for(s10.SEED, "observed").randrange(2 ** 32), backend)
    res["observed"], res["observed_reach"] = v, reach(sig)
    res["observed_sig"] = sig
    print("observed", json.dumps(v), flush=True)
    _save(out_dir, name, res)
    gens, res["fit_minutes"], res["models"] = {}, {}, {}
    for c in cells:
        t1 = time.time()
        gens[c] = build_gens(c, enc, groups, len(symbols), SEED)
        res["fit_minutes"][c] = round((time.time() - t1) / 60, 2)
        res["models"][c] = gen_info(gens[c])
        print("fitted", c, res["fit_minutes"][c], "min", flush=True)
        _save(out_dir, name, res)
    res["stopped"] = _surrogate_rounds(res, lambda: _save(out_dir, name, res), enc, groups, gens,
                                       v["gap"], cells, "real", deadline, n_sur, backend, t0)
    res["minutes"] = round((time.time() - t0) / 60, 1)
    res["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    _save(out_dir, name, res)
    for c, row in res["cells"].items():
        print("CELL", c, "n", row["n"], "fires", row["fires"], "p", row["p_gap"], flush=True)
    return 0


def run_self(data_dir, out_dir, budget_minutes, backend="auto", birds=s10.BIRDS, n_sur=N_SUR,
             urls=s10.URLS, cells=SELF_CELLS, k_world=HMM_K_WORLD):
    t0 = time.time()
    deadline = t0 + 60 * budget_minutes
    os.makedirs(out_dir, exist_ok=True)
    _copy_manifest(out_dir)
    name = "stage10b_self.json"
    res = {"stage": "10B-canary-self", "seed": SEED, "n_surrogates_planned": n_sur, "worlds": {},
           "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    enc, groups, symbols, info = load_all(data_dir, birds, urls)
    res["data"] = info
    if enc is None:
        res["data_stop"] = "annotation CSV missing"
        _save(out_dir, name, res)
        return 3
    n_sym = len(symbols)
    base = {}
    for g, (idx, ph) in bird_phrases(enc, groups).items():
        hmm = fit_hmm([[t for t, _ in p] for p in ph], n_sym, k_world,
                      surrogates.rng_for(SEED, "world-hmm", g).randrange(2 ** 32))
        base[g] = (hmm, LengthSampler(ph))
    worlds = {}
    for w in WORLDS:
        wg = {g: HmmGen(hmm if w == "W1" else sticky(hmm), lens) for g, (hmm, lens) in base.items()}
        wenc = corpus(wg, enc, groups, surrogates.rng_for(SEED, "world", w))
        v, sig = score(wenc, surrogates.rng_for(SEED, "world-observed", w).randrange(2 ** 32), backend)
        worlds[w] = wenc
        res["worlds"][w] = {"observed": v, "observed_reach": reach(sig), "observed_sig": sig}
        print("world", w, json.dumps(v), flush=True)
        _save(out_dir, name, res)
    for w in WORLDS:
        wres = res["worlds"][w]
        if not wres["observed"].get("fire_strong"):
            wres["status"] = "world does not fire; no copies"
            continue
        gens = {}
        for c in cells:
            gens[c] = build_gens(c, worlds[w], groups, n_sym, SEED + 1)
        wres["stopped"] = _surrogate_rounds(wres, lambda: _save(out_dir, name, res), worlds[w],
                                            groups, gens, wres["observed"]["gap"], cells,
                                            "self-" + w, deadline, n_sur, backend, t0)
        _save(out_dir, name, res)
    res["minutes"] = round((time.time() - t0) / 60, 1)
    res["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    _save(out_dir, name, res)
    return 0


# ----------------------------------------------------------------------------- grading

def self_status(selfres):
    """SELF_PASS / SELF_FAIL / SELF_NOT_INFORMATIVE / SELF_UNGRADED (None if no self results)."""
    if not selfres or "worlds" not in selfres:
        return None
    firing = [w for w in WORLDS if (selfres["worlds"].get(w) or {}).get("observed", {}).get("fire_strong")]
    if not firing:
        return "SELF_NOT_INFORMATIVE"
    for w in firing:
        row = (selfres["worlds"][w].get("cells") or {}).get("H%d" % HMM_K_CHECK)
        if not row or not row.get("graded"):
            return "SELF_UNGRADED"
        if row["p_gap"] is not None and row["p_gap"] <= ALPHA:
            return "SELF_FAIL"
    return "SELF_PASS"


def headline(real, selfres=None):
    obs = (real or {}).get("observed") or {}
    if obs.get("best") is None:
        return "NO_FIT", []
    if not obs.get("fire_strong"):
        return "NO_FIRE", []
    rows = real.get("cells") or {}
    matched = [c for c in REAL_CELLS if rows.get(c, {}).get("graded")
               and rows[c]["p_gap"] is not None and rows[c]["p_gap"] > ALPHA]
    if matched:
        return "MATCHED_BY_LONGER_FINITE_STATE", matched
    if any(not rows.get(c, {}).get("graded") for c in REAL_CELLS):
        return "UNGRADED", []
    st = self_status(selfres)
    if st == "SELF_PASS":
        return "EXCEEDS_LONGER_FINITE_STATE", []
    if st == "SELF_FAIL":
        return "EXCEEDS_BUT_SELF_CHECK_FAILED", []
    return "EXCEEDS_LONGER_FINITE_STATE_UNCHECKED", []


def grade_results(real, selfres=None):
    real = real or {}
    obs = real.get("observed") or {}
    rows = real.get("cells") or {}
    out = {}
    out["P1"] = (abs(obs["gap"] - STAGE10_GAP) < 0.01) if obs.get("gap") is not None else None
    fires = bool(obs.get("fire_strong")) if obs.get("best") is not None else None

    def matched(c):
        r = rows.get(c)
        if fires is not True or not r or not r.get("graded"):
            return None
        return r["p_gap"] is not None and r["p_gap"] > ALPHA

    out["P2"], out["P3"], out["P4"] = matched("E7"), matched("J3"), matched("H24")
    head, cells = headline(real, selfres)
    if head in ("MATCHED_BY_LONGER_FINITE_STATE",):
        out["P5"] = True
    elif head.startswith("EXCEEDS"):
        out["P5"] = False
    else:
        out["P5"] = None
    w1 = ((selfres or {}).get("worlds") or {}).get("W1") or {}
    out["P6"] = bool(w1["observed"].get("fire_strong")) if (w1.get("observed") or {}).get("best") is not None else None
    st = self_status(selfres)
    out["P7"] = {"SELF_PASS": True, "SELF_FAIL": False}.get(st)
    terms = [(p - (1.0 if out[k] else 0.0)) ** 2 for k, _, p in PREDICTIONS if out[k] is not None]
    return {"headline": head, "matched_cells": cells, "self_check": st, "outcomes": out,
            "n_graded": len(terms), "brier": (sum(terms) / len(terms)) if terms else None,
            "predictions": [{"id": k, "name": n, "prob": p, "outcome": out[k]} for k, n, p in PREDICTIONS],
            "p_by_cell": {c: rows[c]["p_gap"] for c in rows},
            "fires_by_cell": {c: rows[c]["fires"] for c in rows},
            "n_by_cell": {c: rows[c]["n"] for c in rows}}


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
    for mode in ("run-real", "run-self"):
        r = sub.add_parser(mode)
        r.add_argument("--data-dir", required=True)
        r.add_argument("--out-dir", required=True)
        r.add_argument("--budget-minutes", type=float, default=640)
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
