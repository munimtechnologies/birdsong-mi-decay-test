# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""birdsong-mi-decay-test, THEORY-12 check (stage12/THEORY-12-THEME-SWITCHING.md).

Predicts, for every simulated bird of the registered stage-12 self-check world S5 (thrasher-like
song with hidden, overlapping themes), the slow part of its mutual-information decay curve from
the bird's parameters alone, then measures the same curve on 200,000 simulated phrases of that
bird and compares the two.

Theory (weak-coupling limit, lingering ignored): for lags d longer than the within-theme mixing
time,
    P(x_0 = a, x_d = b) = p(a) p(b) [1 + r(d) delta(a, b)],
    r(d) = (rho * (1 - p_end))^d,  rho = 1 - s k / (k - 1),
    delta(a, b) = J0(a, b) / (p(a) p(b)) - 1,  J0 = (1/k) sum_theta mu_theta(a) mu_theta(b),
with mu_theta the phrase occupancy of theme theta over one theme episode (survival
(1 - s)(1 - p_end) per phrase). So
    MI(d) = sum_ab p(a) p(b) (1 + r delta) log2(1 + r delta)  ->  r^2 chi2 / (2 ln 2),
    chi2 = sum_ab p p delta^2 = ||G||_F^2 / k^2,  G_tt' = sum_a mu_t(a) mu_t'(a) / p(a) - 1.

The S5 birds are rebuilt exactly as the registered job builds them (thrasher_s12.synth_thrasher
with rng [seed, 12, 5, w]); thrasher_s12.py is read from the commit that registered it.

Usage: python theory12.py --out-dir /out [--seed 20261124 --n 200000 --worlds 12 --birds 16]
"""
import argparse
import json
import math
import os
import sys
import time
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REG_COMMIT = "49b9ca973e3f549b0cef57eacedc0e8c94fd5c99"
REG_URL = ("https://raw.githubusercontent.com/munimtechnologies/birdsong-mi-decay-test/"
           + REG_COMMIT + "/stage12/thrasher_s12.py")
SEED = 20261124
N_PHRASES = 200000
D_MAX = 100
WINDOW = (20, 60)          # lags used for the decay-rate comparison
MIN_SIG = 0.002            # bits; points below this are not used in the rate fit
MIN_POINTS = 5
SLOPE_BAND = (0.8, 1.25)   # registered in THEORY-12: empirical / predicted decay rate
AMP_BAND = (0.5, 2.0)      # registered in THEORY-12: empirical / predicted MI at d = 30
D_AMP = 30
LN2 = math.log(2.0)


def load_t12():
    """thrasher_s12 as registered (fetched once from the registering commit)."""
    for folder in (HERE, "/tmp/theory12"):
        path = os.path.join(folder, "thrasher_s12.py")
        if not os.path.exists(path):
            try:
                os.makedirs(folder, exist_ok=True)
                req = urllib.request.Request(REG_URL,
                                             headers={"User-Agent": "mv2-research-job/1.0"})
                data = urllib.request.urlopen(req, timeout=60).read()
                with open(path, "wb") as fh:
                    fh.write(data)
            except OSError as exc:
                print("cannot place thrasher_s12.py in %s: %s" % (folder, exc), flush=True)
                continue
        if folder not in sys.path:
            sys.path.insert(0, folder)
        import thrasher_s12
        return thrasher_s12
    raise RuntimeError("thrasher_s12.py could not be fetched from " + REG_URL)


# ------------------------------------------------------------------ theory (pure numpy)

def theme_matrix(types, rows, p3):
    """Within-theme chain over positions 0..m-1 (rows[i] = 3 successor positions with weights
    p3) and the entry distribution (row m)."""
    m = len(types)
    T = np.zeros((m, m))
    for i in range(m):
        for p, w in zip(p3, rows[i]):
            T[i, int(w)] += p
    entry = np.zeros(m)
    for p, w in zip(p3, rows[m]):
        entry[int(w)] += p
    return T, entry


def occupancy(T, entry, survive):
    """Normalised sum_t survive^t entry T^t: where a theme episode spends its phrases."""
    m = T.shape[0]
    occ = np.linalg.solve((np.eye(m) - survive * T).T, entry)
    occ = np.maximum(occ, 0.0)
    return occ / occ.sum()


def theme_mus(themes, n, switch, p_end, p3):
    """k x n matrix of per-theme phrase-type occupancies."""
    survive = (1.0 - switch) * (1.0 - p_end)
    out = []
    for types, rows in themes:
        T, entry = theme_matrix(types, rows, p3)
        mu = np.zeros(n)
        np.add.at(mu, np.asarray(types, dtype=np.int64), occupancy(T, entry, survive))
        out.append(mu)
    return np.asarray(out)


def _xlog2x(x):
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(x > 0, x * np.log2(np.where(x > 0, x, 1.0)), 0.0)


def theory(M, switch, p_end, d_grid):
    """M: k x n theme occupancies. Returns chi2 (direct and via the Gram matrix), the per-lag
    coupling r(d), the predicted MI(d) and its small-r form."""
    k = M.shape[0]
    p = M.mean(axis=0)
    keep = p > 0
    M, p = M[:, keep], p[keep]
    Q = np.outer(p, p)
    J0 = M.T @ M / k
    delta = J0 / Q - 1.0
    chi2 = float((Q * delta ** 2).sum())
    G = (M / p[None, :]) @ M.T - 1.0
    chi2_gram = float((G ** 2).sum() / k ** 2)
    rho = 1.0 - switch * k / (k - 1.0)
    lam = rho * (1.0 - p_end)
    pred, small = [], []
    for d in d_grid:
        r = lam ** int(d)
        pred.append(float((Q * _xlog2x(1.0 + r * delta)).sum()))
        small.append(r * r * chi2 / (2.0 * LN2))
    return {"k": k, "n_types_used": int(keep.sum()), "chi2": chi2, "chi2_gram": chi2_gram,
            "gram_eigs": [float(v) for v in np.linalg.eigvalsh(G)],
            "rho": rho, "lam": lam, "mi_rate_pred": -2.0 * math.log(lam),
            "slow_length_pred": -1.0 / (2.0 * math.log(lam)),
            "I_r1": float((Q * _xlog2x(1.0 + delta)).sum()),
            "pred": pred, "pred_small_r": small}


# ------------------------------------------------------------------ simulation and measurement

def s5_birds(t12, seed, w):
    """The ThemeThrasher birds of S5 world w, built exactly as the registered self-check builds
    them (same rng stream), in order."""
    made = []
    orig = t12.ThemeThrasher

    class Rec(orig):
        def __init__(self, rng, switch, **kw):
            super().__init__(rng, switch, **kw)
            made.append(self)

    t12.ThemeThrasher = Rec
    try:
        t12.synth_thrasher(np.random.default_rng([seed, 12, 5, w]), w)
    finally:
        t12.ThemeThrasher = orig
    return made


def long_sequence(bird, rng, n):
    out = []
    while len(out) < n:
        out.extend(bird.bout(rng))
    return np.asarray(out[:n], dtype=np.int64)


def _entropy(c):
    c = c[c > 0].astype(float)
    q = c / c.sum()
    return float(-(q * np.log2(q)).sum())


def mi_plugin(x, d, nsym):
    a, b = x[d:], x[:-d]
    return (_entropy(np.bincount(a, minlength=nsym)) + _entropy(np.bincount(b, minlength=nsym))
            - _entropy(np.bincount(a * nsym + b, minlength=nsym * nsym)))


def sig_curve(x, rng, d_grid):
    """Plug-in MI minus the MI of one within-sequence shuffle (the bias of the plug-in estimate
    is the same for both)."""
    nsym = int(x.max()) + 1
    xs = rng.permutation(x)
    return [mi_plugin(x, int(d), nsym) - mi_plugin(xs, int(d), nsym) for d in d_grid]


def window_lags(d_grid, ys, window=WINDOW, floor=MIN_SIG):
    """Lags inside the window where y > floor."""
    return [d for d, y in zip(d_grid, ys) if window[0] <= d <= window[1] and y > floor]


def log_slope(d_grid, ys, lags, min_points=MIN_POINTS):
    """-slope of ln(y) on d over the given lags (all y there must be > 0); None if too few."""
    if len(lags) < min_points:
        return None
    pos = {d: i for i, d in enumerate(d_grid)}
    yy = np.array([ys[pos[d]] for d in lags], dtype=float)
    if np.any(yy <= 0):
        return None
    return float(-np.polyfit(np.array(lags, dtype=float), np.log(yy), 1)[0])


def compare(d_grid, emp, th):
    """Registered comparisons for one bird: the decay rate of the measured curve and of the
    predicted curve, both fitted over the same lags (window lags where the measured curve is
    above MIN_SIG), and the measured / predicted MI at d = 30."""
    lags = window_lags(d_grid, emp)
    se = log_slope(d_grid, emp, lags)
    sp = log_slope(d_grid, th["pred"], lags)
    i = list(d_grid).index(D_AMP)
    amp = emp[i] / th["pred"][i] if th["pred"][i] > 0 else None
    slope_ratio = (se / sp) if (se is not None and sp) else None
    return {"n_lags": len(lags), "slope_emp": se, "slope_pred": sp, "slope_ratio": slope_ratio,
            "amp_ratio_d30": amp,
            "slope_ok": None if slope_ratio is None else SLOPE_BAND[0] <= slope_ratio <= SLOPE_BAND[1],
            "amp_ok": None if amp is None else AMP_BAND[0] <= amp <= AMP_BAND[1]}


def summarize(rows):
    ok_s = [r["slope_ok"] for r in rows if r["slope_ok"] is not None]
    ok_a = [r["amp_ok"] for r in rows if r["amp_ok"] is not None]
    out = {"birds": len(rows), "slope_fits": len(ok_s), "slope_ok": int(sum(ok_s)),
           "amp_ok": int(sum(ok_a)), "amp_n": len(ok_a)}
    out["slope_ok_share"] = (out["slope_ok"] / len(ok_s)) if ok_s else None
    out["amp_ok_share"] = (out["amp_ok"] / len(ok_a)) if ok_a else None
    out["theory_holds"] = (None if not ok_s or not ok_a else
                           bool(out["slope_ok_share"] >= 0.75 and out["amp_ok_share"] >= 0.75))
    by = {}
    for r in rows:
        by.setdefault("%.4f" % r["switch"], []).append(r)
    out["by_switch"] = {
        s: {"birds": len(v),
            "median_slow_length_pred": float(np.median([x["slow_length_pred"] for x in v])),
            "median_chi2": float(np.median([x["chi2"] for x in v])),
            "median_slope_ratio": (float(np.median([x["slope_ratio"] for x in v
                                                    if x["slope_ratio"] is not None]))
                                   if any(x["slope_ratio"] is not None for x in v) else None),
            "median_amp_ratio": (float(np.median([x["amp_ratio_d30"] for x in v
                                                  if x["amp_ratio_d30"] is not None]))
                                 if any(x["amp_ratio_d30"] is not None for x in v) else None)}
        for s, v in sorted(by.items())}
    return out


def run(out_dir, seed, n, n_worlds, n_birds):
    t12 = load_t12()
    os.makedirs(out_dir, exist_ok=True)
    d_grid = list(range(1, D_MAX + 1))
    rows, curves = [], {}
    path = os.path.join(out_dir, "theory12_check.json")
    t0 = time.time()
    for w in range(n_worlds):
        birds = s5_birds(t12, seed, w)[:n_birds]
        for b, bird in enumerate(birds):
            M = theme_mus(bird.themes, len(bird.syms), bird.switch, bird.p_end, t12.P3)
            th = theory(M, bird.switch, bird.p_end, d_grid)
            rng = np.random.default_rng([seed, 1212, w, b])
            x = long_sequence(bird, rng, n)
            emp = sig_curve(x, rng, d_grid)
            row = {"world": w, "bird": b, "switch": bird.switch, "chi2": th["chi2"],
                   "chi2_gram": th["chi2_gram"], "I_r1": th["I_r1"], "lam": th["lam"],
                   "slow_length_pred": th["slow_length_pred"], "n_types_used": th["n_types_used"]}
            row.update(compare(d_grid, emp, th))
            rows.append(row)
            curves["w%d_b%d" % (w, b)] = {"emp": emp, "pred": th["pred"]}
        out = {"seed": seed, "n_phrases": n, "worlds_done": w + 1, "n_worlds": n_worlds,
               "registration_commit": REG_COMMIT, "window": list(WINDOW), "min_sig": MIN_SIG,
               "slope_band": list(SLOPE_BAND), "amp_band": list(AMP_BAND), "d_amp": D_AMP,
               "complete": w + 1 == n_worlds, "seconds": time.time() - t0,
               "summary": summarize(rows), "rows": rows}
        with open(path, "w") as fh:                       # written after every world
            json.dump(out, fh, indent=1)
        with open(os.path.join(out_dir, "theory12_curves.json"), "w") as fh:
            json.dump({"d": d_grid, "curves": curves}, fh)
        print("world %d done (%.0fs): %s" % (w, time.time() - t0,
                                             json.dumps(out["summary"]["by_switch"])), flush=True)
    print("THEORY12", json.dumps({k: v for k, v in out["summary"].items() if k != "by_switch"}),
          flush=True)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--n", type=int, default=N_PHRASES)
    ap.add_argument("--worlds", type=int, default=12)
    ap.add_argument("--birds", type=int, default=16)
    a = ap.parse_args(argv)
    run(a.out_dir, a.seed, a.n, a.worlds, a.birds)
    return 0


if __name__ == "__main__":
    sys.exit(main())
