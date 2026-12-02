# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""birdsong-mi-decay-test, stage 5B (AMENDMENT-5B-VIREO-REGIME.md).

Stage 5 found that Cassin's vireo song beats per-bird k-gram copies of itself (T5c EXCEEDS,
p_upper 1/101) but its self-check also said EXCEEDS on 2 of 9 worlds made by a 10-state hidden
Markov model, so the result could still be finite-state structure with a hidden state. Stage 5B
replaces the k-gram null by a richer finite-state null that contains it:

    hidden regime s_t (first-order chain over H states), and
    P(o_t | s_t, last k phrases) = lam[s] * KG(o_t | last k) + (1 - lam[s]) * E[s, o_t]

where KG is the bird's own registered k-gram (Witten-Bell, START/END) and the outcomes include
END, so bout length is modelled too. H = 0 is the plain k-gram. H is chosen per bird among
H_GRID by 5-fold held-out log-likelihood (ties to the smaller H); parameters by EM (Baum-Welch
with scaling) with small Dirichlet pseudo-counts. The process is finite-state: its state is
(regime, last k phrases).

Usage:
  python vireo_s5b.py real --data-dir /data --out-dir /out [--surr 100 --seed 20261124]
  python vireo_s5b.py selfcheck --kind S0|S1|S4 --out-dir /out [--worlds 12 --surr 40 --seed S]
  python vireo_s5b.py grade --in-dir DIR      (reads the outputs of all four jobs)
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, "/data/core5b", "/data/core5a", "/data/core"):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.append(_p)

END = -2                      # same END token as bf_stage4.KGram
H_GRID = (0, 2, 4, 8, 16)
N_FOLDS = 5
EM_ITERS = 40
EM_TOL = 1e-4                 # stop when the log-likelihood gain per token is below this
ALPHA_E = 0.1                 # pseudo-count per emission cell
ALPHA_A = 0.01                # pseudo-count per transition cell
ALPHA_PI = 0.01
LAM0 = 0.5
LAM_MIN, LAM_MAX = 1e-3, 1.0 - 1e-3
SEED = 20261124
N_SURR_REAL = 100
N_SURR_SC = 40
N_WORLDS = 12
SC_KINDS = ("S0", "S1", "S4")
MAX_FALSE = 0.125
# stage-5 facts the real run must reproduce (results/stage5/)
STAGE5_GAP = 98.33396063646899
STAGE5_PHRASES = 57626
STAGE5_BIRDS = 14
STAGE5_SYMBOLS = 131
STAGE5_S1_SHA256 = "445d99cc9e0843779edaf663fd32eb9231b95cf992d9f45279093c39062c7f52"


def deps():
    """(vireo_s5a, vireo_stage5, bf_stage4), the registered code fetched by gate_s5b.py."""
    import vireo_s5a as v5a
    vs = v5a.vs
    s4 = vs.s4
    if s4.END != END:
        raise RuntimeError("END token differs from bf_stage4")
    return v5a, vs, s4


# ------------------------------------------------------------------ regime model (pure numpy)

class Regime:
    """pi (H,), A (H, H), lam (H,), E (H, V): the regime part of the hybrid model."""

    def __init__(self, pi, A, lam, E):
        self.pi = np.asarray(pi, dtype=float)
        self.A = np.asarray(A, dtype=float)
        self.lam = np.asarray(lam, dtype=float)
        self.E = np.asarray(E, dtype=float)


def emissions(m, obs, pk):
    """obs (B, L) outcome indices, pk (B, L) k-gram probabilities -> (L, B, H) emission
    probabilities lam[s] * pk + (1 - lam[s]) * E[s, obs]."""
    eo = np.transpose(m.E[:, obs.T], (1, 2, 0))
    return m.lam[None, None, :] * pk.T[:, :, None] + (1.0 - m.lam)[None, None, :] * eo


def forward(m, obs, pk, mask):
    """Scaled forward pass over a batch of bouts of different lengths (mask marks real
    positions). Returns alpha (L, B, H), log scale factors (L, B; 0 on padding), emissions."""
    em = emissions(m, obs, pk)
    L, B, H = em.shape
    mk = mask.T
    alpha = np.empty((L, B, H))
    logc = np.zeros((L, B))
    a = m.pi[None, :] * em[0]
    for t in range(L):
        if t > 0:
            a = (alpha[t - 1] @ m.A) * em[t]
        ok = mk[t]
        c = np.where(ok, a.sum(axis=1), 1.0)
        a = a / c[:, None]
        if t > 0:
            a = np.where(ok[:, None], a, alpha[t - 1])
        alpha[t] = a
        logc[t] = np.where(ok, np.log(c), 0.0)
    return alpha, logc, em


def backward(m, em, logc, mask):
    L, B, H = em.shape
    mk = mask.T
    c = np.exp(logc)
    beta = np.ones((L, B, H))
    for t in range(L - 2, -1, -1):
        nb = ((em[t + 1] * beta[t + 1]) @ m.A.T) / c[t + 1][:, None]
        beta[t] = np.where(mk[t + 1][:, None], nb, 1.0)
    return beta


def loglik(m, obs, pk, mask):
    return float(forward(m, obs, pk, mask)[1].sum())


def estep(m, obs, pk, mask):
    """Posterior state marginals gamma (L, B, H; 0 on padding), expected transition counts
    xi (H, H), emissions and the log-likelihood."""
    alpha, logc, em = forward(m, obs, pk, mask)
    beta = backward(m, em, logc, mask)
    mk = mask.T
    gamma = alpha * beta
    gamma = gamma / np.maximum(gamma.sum(axis=2, keepdims=True), 1e-300)
    gamma = gamma * mk[:, :, None]
    if em.shape[0] > 1:
        c = np.exp(logc)
        left = alpha[:-1] * mk[1:, :, None]
        right = em[1:] * beta[1:] / c[1:, :, None]
        xi = np.einsum("tbi,tbj->ij", left, right) * m.A
    else:
        xi = np.zeros_like(m.A)
    return gamma, xi, em, float(logc.sum())


def mstep(m, obs, pk, mask, gamma, xi, em):
    H, V = m.E.shape
    mk = mask.T
    pi = gamma[0].sum(axis=0) + ALPHA_PI
    pi = pi / pi.sum()
    A = xi + ALPHA_A
    A = A / A.sum(axis=1, keepdims=True)
    kshare = m.lam[None, None, :] * pk.T[:, :, None] / np.maximum(em, 1e-300)
    rk = gamma * kshare
    re_ = gamma - rk
    tot = gamma.sum(axis=(0, 1))
    lam = np.clip(rk.sum(axis=(0, 1)) / np.maximum(tot, 1e-300), LAM_MIN, LAM_MAX)
    ec = np.zeros((V, H))
    np.add.at(ec, obs.T[mk], re_[mk])
    E = ec.T + ALPHA_E
    E = E / E.sum(axis=1, keepdims=True)
    return Regime(pi, A, lam, E)


def init_model(rng, H, V, unigram):
    pi = np.full(H, 1.0 / H)
    A = 0.8 * np.eye(H) + 0.2 * rng.dirichlet(np.ones(H), size=H)
    base = np.asarray(unigram, dtype=float)
    base = base / base.sum()
    E = base[None, :] * rng.gamma(1.0, 1.0, size=(H, V))
    E = E / E.sum(axis=1, keepdims=True)
    return Regime(pi, A, np.full(H, LAM0), E)


def fit_regime(rng, H, obs, pk, mask, V, iters=EM_ITERS, tol=EM_TOL):
    """EM from one random start. Returns (model, log-likelihood history)."""
    uni = np.bincount(obs.T[mask.T], minlength=V).astype(float) + 1.0
    m = init_model(rng, H, V, uni)
    n_tok = max(int(mask.sum()), 1)
    hist = []
    for it in range(iters):
        gamma, xi, em, ll = estep(m, obs, pk, mask)
        hist.append(ll)
        if it > 0 and ll - hist[-2] < tol * n_tok:
            break
        m = mstep(m, obs, pk, mask, gamma, xi, em)
    return m, hist


# ------------------------------------------------------------------ hybrid with the k-gram

def batch(bouts, kg):
    """Bouts and a fitted KGram -> obs (B, L) outcome indices (each bout followed by END),
    pk (B, L) the k-gram probability of each observed outcome given its history, mask (B, L)."""
    B = len(bouts)
    L = max(len(b) for b in bouts) + 1
    obs = np.zeros((B, L), dtype=np.int64)
    pk = np.ones((B, L))
    mask = np.zeros((B, L), dtype=bool)
    for i, b in enumerate(bouts):
        h = kg.start()
        for t, w in enumerate(list(b) + [END]):
            j = kg.idx[w]
            obs[i, t] = j
            pk[i, t] = kg.dist(h)[j]
            mask[i, t] = True
            h = kg.push(h, w)
    return obs, pk, mask


class Hybrid:
    """Generator for surrogate bouts: the k-gram alone (model None) or regime x k-gram."""

    def __init__(self, kg, model=None):
        self.kg, self.m = kg, model
        if model is not None:
            self.cpi = np.cumsum(model.pi)
            self.cA = np.cumsum(model.A, axis=1)
            self.cE = np.cumsum(model.E, axis=1)

    @staticmethod
    def _draw(c, u, n):
        return min(int(np.searchsorted(c, u, side="right")), n - 1)

    def sample_bout(self, rng, cap):
        if self.m is None:
            return self.kg.sample_bout(rng, cap)
        kg, m = self.kg, self.m
        H, V = m.E.shape
        s = self._draw(self.cpi, rng.random(), H)
        out, h = [], kg.start()
        while len(out) < cap:
            if rng.random() < m.lam[s]:
                c = kg._c.get(h)
                if c is None:
                    c = kg._c[h] = np.cumsum(kg.dist(h))
            else:
                c = self.cE[s]
            w = kg.out[self._draw(c, rng.random(), V)]
            if w == END:
                break
            out.append(w)
            h = kg.push(h, w)
            s = self._draw(self.cA[s], rng.random(), H)
        return out

    def sample_nonempty(self, rng, cap, tries=50):
        b = []
        for _ in range(tries):
            b = self.sample_bout(rng, cap)
            if b:
                break
        return b


def bird_model(rng, bouts, h_grid=H_GRID, folds=N_FOLDS, k_grid=None):
    """Registered k choice (bf_stage4.choose_k), then H by 5-fold held-out log-likelihood of the
    hybrid (H = 0: the k-gram itself). Returns (Hybrid fitted on all bouts, info)."""
    _, _, s4 = deps()
    k_grid = s4.K_GRID if k_grid is None else k_grid
    vocab = sorted({w for bt in bouts for w in bt})
    k, kscores = s4.choose_k(bouts, vocab, k_grid)
    scores = {}
    for H in h_grid:
        tot = 0.0
        for f in range(folds):
            train = [b for i, b in enumerate(bouts) if i % folds != f]
            test = [b for i, b in enumerate(bouts) if i % folds == f]
            if not train or not test:
                continue
            kg = s4.KGram(train, k, vocab)
            if H == 0:
                tot += kg.loglik(test)[0]
                continue
            o, p, mk = batch(train, kg)
            m, _ = fit_regime(rng, H, o, p, mk, len(kg.out))
            o2, p2, mk2 = batch(test, kg)
            tot += loglik(m, o2, p2, mk2)
        scores[H] = tot
    best = max(h_grid, key=lambda hh: (scores[hh], -hh))
    kg = s4.KGram(bouts, k, vocab)
    info = {"k": k, "H": best, "heldout_loglik_H": {str(hh): v for hh, v in scores.items()},
            "heldout_loglik_k": {str(kk): v for kk, v in kscores.items()}}
    if best == 0:
        return Hybrid(kg), info
    o, p, mk = batch(bouts, kg)
    m, hist = fit_regime(rng, best, o, p, mk, len(kg.out))
    info.update({"em_iters": len(hist), "train_loglik": hist[-1] if hist else None,
                 "lam": [float(x) for x in m.lam],
                 "stay": [float(m.A[i, i]) for i in range(best)]})
    return Hybrid(kg, m), info


def hybrid_surrogate(rng, cdays, models, caps):
    return [(b, d, [tuple(models[b].sample_nonempty(rng, caps[b])) for _ in bouts])
            for b, d, bouts in cdays]


def analyse5b(cdays, rng, n_surr, tag=""):
    """Real curve (first draw from rng, as in stage 5), per-bird hybrid models, n_surr hybrid
    surrogate datasets, graded with the registered bf_stage4.grade_null."""
    _, _, s4 = deps()
    t0 = time.time()
    sig, fit = s4.curve_and_fit(s4.day_sequences(cdays), rng)
    real_gap = s4._gap(fit)
    models, info, caps = {}, {}, {}
    for b in sorted({x[0] for x in cdays}):
        bouts = [bt for x in cdays if x[0] == b for bt in x[2]]
        if not bouts:
            continue
        models[b], info[b] = bird_model(rng, bouts)
        caps[b] = 2 * max(len(bt) for bt in bouts)
    t_fit = time.time() - t0
    fires, gaps = [], []
    for _ in range(n_surr):
        _, f = s4.curve_and_fit(s4.day_sequences(hybrid_surrogate(rng, cdays, models, caps)), rng)
        fires.append(bool(f.get("fire_strong")))
        gaps.append(s4._gap(f))
    res = {"T5a": {"fire_strong": bool(fit.get("fire_strong")), "best": fit.get("best"),
                   "gap": real_gap, "fit": fit, "sig": sig},
           "models": info, "T5Bc": s4.grade_null(real_gap, fires, gaps), "null_gaps": gaps,
           "null_fires": fires, "seconds_fit": t_fit, "seconds": time.time() - t0}
    print("%s T5a=%s gap=%s T5Bc=%s p=%s fire=%s H=%s k=%s (%.0fs)" % (
        tag, res["T5a"]["fire_strong"], real_gap, res["T5Bc"]["grade"], res["T5Bc"]["p_upper"],
        res["T5Bc"]["fire_rate"], [v["H"] for v in info.values()],
        [v["k"] for v in info.values()], res["seconds"]), flush=True)
    return res


# ------------------------------------------------------------------ jobs

def load_vireo(data_dir):
    """The stage-5A loader, unchanged, plus checks that the data are the ones stage 5 used."""
    v5a, vs, s4 = deps()
    raw, _readme, info = vs.fetch(data_dir)
    s1_raw, s1_info = v5a.fetch_s1(data_dir)
    _sheet, rows = v5a.parse_xlsx(s1_raw)
    members = vs.read_zip(raw)
    recs, rep, fails = v5a.build5a(members, rows)
    use_dates = bool(recs) and rep["n_dated"] >= vs.MIN_DATED * len(recs)
    days = vs.group_days(recs, use_dates)
    days, birds_report = vs.retain_birds(days)
    cdays, n_sym = vs.encode_shared(days)
    desc = s4.describe(cdays)
    fails = list(fails) + vs.loader_gate(info["md5_ok"], rep, desc)
    same = {"phrases": desc["n_syllables"] == STAGE5_PHRASES,
            "birds": len(desc["birds"]) == STAGE5_BIRDS,
            "symbols": n_sym == STAGE5_SYMBOLS,
            "s1_sha256": s1_info.get("sha256") == STAGE5_S1_SHA256,
            "grouping": use_dates}
    for k, v in same.items():
        if not v:
            fails.append("differs from stage 5: %s" % k)
    report = {"amendment": "5B", "fetch": info, "s1_fetch": s1_info, "same_as_stage5": same,
              "describe": desc, "n_symbols": n_sym, "birds": birds_report,
              "gate_failures": fails, "loader_ok": not fails}
    return cdays, report


def run_real(data_dir, out_dir, seed, n_surr):
    _, _, s4 = deps()
    os.makedirs(out_dir, exist_ok=True)
    cdays, report = load_vireo(data_dir)
    with open(os.path.join(out_dir, "load_report5b.json"), "w") as fh:
        json.dump(s4.jsonable(report), fh, indent=1)
    if not report["loader_ok"]:
        print("LOADER STOP", report["gate_failures"], flush=True)
        return None
    rng = np.random.default_rng(seed)
    res = analyse5b(cdays, rng, n_surr, tag="CAVI-5B")
    res["real_gap_stage5"] = STAGE5_GAP
    res["real_gap_matches_stage5"] = (res["T5a"]["gap"] is not None
                                      and abs(res["T5a"]["gap"] - STAGE5_GAP) < 1e-6)
    res["seed"], res["n_surr"] = seed, n_surr
    with open(os.path.join(out_dir, "stage5b_results.json"), "w") as fh:
        json.dump(s4.jsonable(res), fh, indent=1)
    return res


def world_row(kind, w, r):
    return {"world": kind, "i": w, "t5a_fire": r["T5a"]["fire_strong"], "real_gap": r["T5a"]["gap"],
            "t5bc": r["T5Bc"]["grade"], "t5bc_p": r["T5Bc"]["p_upper"],
            "t5bc_fire_rate": r["T5Bc"]["fire_rate"], "gap_p95": r["T5Bc"]["gap_p95"],
            "H": [v["H"] for v in r["models"].values()], "k": [v["k"] for v in r["models"].values()],
            "seconds": r["seconds"]}


def run_selfcheck(kind, out_dir, seed, n_worlds, n_surr):
    """The same synthetic worlds as stage 5's self-check (rng [seed, 5, kind index, world])."""
    _, vs, s4 = deps()
    os.makedirs(out_dir, exist_ok=True)
    wi = vs.KINDS.index(kind)
    rows = []
    path = os.path.join(out_dir, "selfcheck5b_%s.json" % kind)
    for w in range(n_worlds):
        rng = np.random.default_rng([seed, 5, wi, w])
        cdays = vs.synth_vireo(rng, kind)
        r = analyse5b(cdays, rng, n_surr, tag="%s#%d" % (kind, w))
        rows.append(world_row(kind, w, r))
        n = len(rows)
        out = {"kind": kind, "seed": seed, "n_worlds_planned": n_worlds, "n_surr": n_surr,
               "worlds_done": n, "complete": n == n_worlds,
               "t5bc_exceeds": sum(x["t5bc"] == "EXCEEDS_FINITE_STATE" for x in rows),
               "t5bc_suffices": sum(x["t5bc"] == "FINITE_STATE_SUFFICES" for x in rows),
               "t5a_fires": sum(bool(x["t5a_fire"]) for x in rows), "rows": rows}
        with open(path, "w") as fh:               # written after every world
            json.dump(s4.jsonable(out), fh, indent=1)
    print("SELFCHECK5B %s exceeds %d of %d" % (kind, out["t5bc_exceeds"], n_worlds), flush=True)
    return out


def grade5b(real, sc):
    """real: stage5b_results.json; sc: {kind: selfcheck5b_<kind>.json}. Registered grade."""
    g = {"missing": [k for k in SC_KINDS if k not in sc or not sc[k].get("complete")]}
    if real is None:
        g["missing"].append("real")
    cal = None
    if "S0" in sc and "S1" in sc and sc["S0"].get("complete") and sc["S1"].get("complete"):
        cal = all(sc[k]["t5bc_exceeds"] / sc[k]["n_worlds_planned"] <= MAX_FALSE
                  for k in ("S0", "S1"))
    else:
        bad = [k for k in ("S0", "S1") if k in sc
               and sc[k]["t5bc_exceeds"] / sc[k]["n_worlds_planned"] > MAX_FALSE]
        cal = False if bad else None
    g["calibrated"] = cal
    if real is None or cal is None:
        g["grade"] = "UNRESOLVED_MISSING_OUTPUT"
        return g
    t = real["T5Bc"]["grade"]
    if not cal:
        g["grade"] = "UNRESOLVED_UNCALIBRATED"
    elif t == "FINITE_STATE_SUFFICES":
        g["grade"] = "FINITE_STATE_SUFFICES"
    elif t == "EXCEEDS_FINITE_STATE":
        g["grade"] = "EXCEEDS_REGIME_FINITE_STATE"
    else:
        g["grade"] = "UNRESOLVED"
    hs = [v["H"] for v in real["models"].values()]
    g.update({"R1_H_ge2_in_half": sum(1 for h in hs if h >= 2) * 2 >= len(hs),
              "R2_real_gap_matches_stage5": bool(real.get("real_gap_matches_stage5")),
              "R3_calibrated": bool(cal),
              "R4_finite_state_suffices": g["grade"] == "FINITE_STATE_SUFFICES",
              "R5_exceeds": g["grade"] == "EXCEEDS_REGIME_FINITE_STATE",
              "R7_null_fires_majority": (real["T5Bc"]["fire_rate"] or 0) >= 0.5})
    if "S4" in sc and sc["S4"].get("complete"):
        g["R6_S4_power_ge_half"] = sc["S4"]["t5bc_exceeds"] * 2 >= sc["S4"]["n_worlds_planned"]
    if "S1" in sc and sc["S1"].get("complete"):
        rows = {r["i"]: r for r in sc["S1"]["rows"]}
        g["R8_S1_worlds_2_and_6_not_exceeds"] = all(
            rows[i]["t5bc"] != "EXCEEDS_FINITE_STATE" for i in (2, 6))
    return g


def _read(path):
    if not os.path.exists(path):
        return None
    with open(path) as fh:
        return json.load(fh)


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("real")
    r.add_argument("--data-dir", required=True)
    r.add_argument("--out-dir", required=True)
    r.add_argument("--surr", type=int, default=N_SURR_REAL)
    r.add_argument("--seed", type=int, default=SEED)
    s = sub.add_parser("selfcheck")
    s.add_argument("--kind", required=True, choices=SC_KINDS)
    s.add_argument("--out-dir", required=True)
    s.add_argument("--worlds", type=int, default=N_WORLDS)
    s.add_argument("--surr", type=int, default=N_SURR_SC)
    s.add_argument("--seed", type=int, default=SEED)
    gp = sub.add_parser("grade")
    gp.add_argument("--in-dir", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "real":
        run_real(a.data_dir, a.out_dir, a.seed, a.surr)
    elif a.cmd == "selfcheck":
        run_selfcheck(a.kind, a.out_dir, a.seed, a.worlds, a.surr)
    else:
        real = _read(os.path.join(a.in_dir, "stage5b_results.json"))
        sc = {k: v for k in SC_KINDS
              for v in [_read(os.path.join(a.in_dir, "selfcheck5b_%s.json" % k))] if v}
        g = grade5b(real, sc)
        with open(os.path.join(a.in_dir, "grade5b.json"), "w") as fh:
            json.dump(g, fh, indent=1)
        print("GRADE5B", g["grade"], flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
