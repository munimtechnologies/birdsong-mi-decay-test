# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""birdsong-mi-decay-test, stage 2C (AMENDMENT-2C-STAGE2C-SLIPS.md): one song with slips.

The simplest finite-state song: a single template of L syllables sung over and over. At each
step the singer moves to the next position (prob 1 - 2*eps), repeats the current syllable
(prob eps) or skips one (prob eps). Each syllable is heard correctly with prob 1 - eta and as a
uniformly random one of the L syllables otherwise. The hidden state is the position on a cycle
of length L, so this is an irreducible, aperiodic L-state hidden Markov chain.

Its mutual information is exact (no sampling):
    MI(d) = log2 L - H(Q_d),  Q_d = (1-eta)^2 * P_d + (1 - (1-eta)^2) / L,
where P_d is the distribution of the position offset after d steps (circular convolution).
Weak-dependence (chi-square) approximation, by Parseval:
    MI(d) ~ (1-eta)^4 / (2 ln 2) * sum_{j=1}^{L-1} |phi_j|^(2d),
    |phi_j| = 1 - 2 eps (1 - cos(2 pi j / L)),
a heat kernel on a circle of L sites: with z = 4 eps d the sum is close to
L e^{-z} I_0(z) - 1, flat for z < 1, about L / sqrt(2 pi z) - 1 (a d^(-1/2) law minus a
constant) for 1 << z << L^2 / (2 pi), and exponential with e-folding length
xi = L^2 / (8 pi^2 eps) beyond (Lin and Tegmark's asymptotic theorem holds; xi can exceed 100).

Part A: exact curves on the registered grid. Part B: sampled corpora at two sizes, Sainburg et
al.'s estimator and fits (mi_decay.py, pinned) and Youngblood's form (stage2b.py, pinned).

Usage: python stage2c.py exact --out-dir /out
       python stage2c.py run --out-dir /out [--reps-finch 20 --reps-large 10]
Pure helpers need only the standard library.
"""
import argparse
import cmath
import json
import math
import os
import sys
import time

try:
    import numpy as np
except ImportError:  # the exact helpers and their tests do not need numpy
    np = None

SEED = 20261202
D_MAX = 100
L_GRID = (8, 12, 16)
EPS_GRID = (0.01, 0.03, 0.1)
ETA_GRID = (0.0, 0.5)
SIZES = {"finch": (331, 127), "large": (500, 1000)}   # (sequences, symbols per sequence)
REPS = {"finch": 20, "large": 10}
SLOPE_LO, SLOPE_HI = 10, 50
FIRE = 0.5        # a cell counts as fooled when a criterion fires in >= 50% of replicates
QUIET = 0.10      # a cell counts as quiet when both criteria fire in <= 10% of replicates
MIN_CELLS = 2
PIN_DIRS = (os.path.dirname(os.path.abspath(__file__)), "/tmp/pins")


# ---------------------------------------------------------------- exact helpers (stdlib)

def settings():
    """The 18 registered settings, in a fixed order."""
    return [(L, e, h) for L in L_GRID for e in EPS_GRID for h in ETA_GRID]


def setting_key(L, eps, eta):
    return "L%d_eps%g_eta%g" % (L, eps, eta)


def step_kernel(L, eps):
    k = [0.0] * L
    k[0] += eps
    k[1 % L] += 1.0 - 2.0 * eps
    k[2 % L] += eps
    return k


def circ_conv(p, k):
    L = len(p)
    out = [0.0] * L
    for i, pi in enumerate(p):
        if pi == 0.0:
            continue
        for j, kj in enumerate(k):
            if kj != 0.0:
                out[(i + j) % L] += pi * kj
    return out


def offset_dists(L, eps, d_max=D_MAX):
    """[P_1, ..., P_dmax]: distribution of the position offset after d steps."""
    k = step_kernel(L, eps)
    p = [0.0] * L
    p[0] = 1.0
    out = []
    for _ in range(d_max):
        p = circ_conv(p, k)
        out.append(p)
    return out


def offset_fourier(L, eps, d):
    """Independent check: P_d(k) = (1/L) sum_j phi_j^d w^(-jk)."""
    w = cmath.exp(2j * math.pi / L)
    phis = [eps + (1.0 - 2.0 * eps) * w ** j + eps * w ** (2 * j) for j in range(L)]
    return [sum(phis[j] ** d * w ** (-j * k) for j in range(L)).real / L for k in range(L)]


def observed(p, eta):
    """Offset distribution of the heard syllables (symmetric replacement noise)."""
    L = len(p)
    q = (1.0 - eta) ** 2
    return [q * v + (1.0 - q) / L for v in p]


def mi_bits(Q):
    """log2 L - H(Q), computed as sum Q log2(L Q) with log1p for stability."""
    L = len(Q)
    s = 0.0
    for v in Q:
        if v > 0.0:
            s += v * math.log1p(L * v - 1.0)
    return s / math.log(2.0)


def exact_curve(L, eps, eta, d_max=D_MAX):
    return [mi_bits(observed(p, eta)) for p in offset_dists(L, eps, d_max)]


def phi_abs(L, eps, j):
    return abs(1.0 - 2.0 * eps * (1.0 - math.cos(2.0 * math.pi * j / L)))


def chi2_curve(L, eps, eta, d_max=D_MAX):
    c = (1.0 - eta) ** 4 / (2.0 * math.log(2.0))
    return [c * sum(phi_abs(L, eps, j) ** (2 * d) for j in range(1, L)) for d in range(1, d_max + 1)]


def crossover(L, eps):
    """xi = L^2 / (8 pi^2 eps): the e-folding length of the slowest mode in MI,
    1 / (-2 ln|phi_1|) to first order in eps. Beyond a few xi the decay is exponential."""
    return L * L / (8.0 * math.pi ** 2 * eps)


def onset(eps):
    """d = 1 / (4 eps): z = 4 eps d reaches 1; below it the heat-kernel sum is still flat."""
    return 1.0 / (4.0 * eps)


def bessel_i(n, z, terms=80):
    """Modified Bessel function I_n(z), n >= 0 integer, by its power series."""
    s = 0.0
    for k in range(terms):
        s += math.exp((2 * k + n) * math.log(z / 2.0) - math.lgamma(k + 1) - math.lgamma(k + n + 1)) \
            if z > 0 else (1.0 if (k == 0 and n == 0) else 0.0)
    return s


def heat_sum(L, eps, d, images=2):
    """Continuum form of sum_{j=1}^{L-1} |phi_j|^(2d): with z = 4 eps d,
    L e^{-z} sum_m I_{|m| L}(z) - 1 (heat kernel on a circle of L sites)."""
    z = 4.0 * eps * d
    tot = bessel_i(0, z) + 2.0 * sum(bessel_i(m * L, z) for m in range(1, images + 1))
    return L * math.exp(-z) * tot - 1.0


def local_slopes(curve):
    """s(d) = -(ln I(d+1) - ln I(d-1)) / (ln(d+1) - ln(d-1)) for d = 2..len-1 (1-based d);
    None where a value is not positive."""
    out = {}
    for d in range(2, len(curve)):
        a, b = curve[d - 2], curve[d]
        if a > 0 and b > 0:
            out[d] = -(math.log(b) - math.log(a)) / (math.log(d + 1) - math.log(d - 1))
    return out


def mean_slope(curve, lo=SLOPE_LO, hi=SLOPE_HI):
    s = local_slopes(curve)
    v = [s[d] for d in range(lo, hi + 1) if d in s]
    return (sum(v) / len(v)) if v else None


def is_nonincreasing(curve, tol=1e-12):
    return all(curve[i + 1] <= curve[i] + tol for i in range(len(curve) - 1))


def tail_ratio(curve):
    return curve[-1] / curve[-2] if curve[-2] > 0 else None


def part_a():
    """Exact curves, slopes, chi-square ratios and the two code gates."""
    rows = {}
    for L, e, h in settings():
        cur = exact_curve(L, e, h)
        chi = chi2_curve(L, e, h)
        rows[setting_key(L, e, h)] = {
            "L": L, "eps": e, "eta": h, "curve": cur,
            "mean_slope_10_50": mean_slope(cur),
            "mean_slope_chi2_10_50": mean_slope(chi),
            "exact_over_chi2": {str(d): (cur[d - 1] / chi[d - 1]) for d in (1, 5, 10, 20, 50, 100)},
            "onset": onset(e), "crossover": crossover(L, e),
            "phi1_sq": phi_abs(L, e, 1) ** 2, "tail_ratio": tail_ratio(cur),
            "nonincreasing": is_nonincreasing(cur)}
    gates = gate_a(rows)
    return {"rows": rows, "gates": gates}


def gate_a(rows):
    """G-A1: convolution equals the Fourier formula (L=8, eps=0.03, d=37) to 1e-12.
    G-A2: every exact curve is non-increasing (doubly stochastic chain).
    G-A3: where the crossover is below 30, the tail ratio I(100)/I(99) is within 1% of |phi_1|^2
    (eta = 0.5 rows)."""
    p_conv = offset_dists(8, 0.03, 37)[-1]
    p_four = offset_fourier(8, 0.03, 37)
    a1 = max(abs(a - b) for a, b in zip(p_conv, p_four)) < 1e-12
    a2 = all(r["nonincreasing"] for r in rows.values())
    a3_rows = [r for r in rows.values() if r["crossover"] < 30 and r["eta"] == 0.5]
    a3 = bool(a3_rows) and all(
        r["tail_ratio"] is not None and abs(r["tail_ratio"] / r["phi1_sq"] - 1.0) < 0.01
        for r in a3_rows)
    return {"A1_fourier": a1, "A2_monotone": a2, "A3_asymptotic": a3,
            "A3_rows": [setting_key(r["L"], r["eps"], r["eta"]) for r in a3_rows],
            "pass": bool(a1 and a2 and a3)}


# ---------------------------------------------------------------- grading (stdlib)

def rate(flags):
    flags = [bool(f) for f in flags]
    return (sum(flags) / float(len(flags))) if flags else None


def median(vals):
    v = sorted(x for x in vals if x is not None and math.isfinite(x))
    if not v:
        return None
    n = len(v)
    return v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2])


def cell_summary(reps):
    """reps: list of per-replicate records (see record())."""
    return {
        "n": len(reps),
        "comp_strong": rate([r["S_fire_strong"] for r in reps]),
        "comp_best": rate([r["S_best"] == "composite" for r in reps]),
        "c8_powerlaw_best": rate([r["S_best"] == "powerlaw" for r in reps]),
        "exp_best": rate([r["S_best"] == "exponential" for r in reps]),
        "Y_comp_best": rate([r["Y_fire_best"] for r in reps]),
        "S_alpha_median_when_comp_best": median([r["S_alpha"] for r in reps
                                                 if r["S_best"] == "composite"]),
        "S_alpha_pl_median_when_pl_best": median([r["S_alpha_pl"] for r in reps
                                                  if r["S_best"] == "powerlaw"]),
        "Y_alpha_median": median([r["Y_alpha"] for r in reps]),
        "rel_err_1_20_median": median([r["rel_err_1_20"] for r in reps]),
    }


def grade(cells):
    """cells: {cell_key: summary}. Registered headline (AMENDMENT-2C):
    SLIPS_MIMIC if >= 2 cells have the strong composite verdict or C8 (pure power law best)
    firing in >= 50% of replicates; SLIPS_EXPONENTIAL if every cell has both <= 10%;
    otherwise SLIPS_PARTIAL. Sub-grades for each criterion."""
    comp = [k for k, c in cells.items() if (c["comp_strong"] or 0.0) >= FIRE]
    c8 = [k for k, c in cells.items() if (c["c8_powerlaw_best"] or 0.0) >= FIRE]
    either = sorted(set(comp) | set(c8))
    quiet = all((c["comp_strong"] or 0.0) <= QUIET and (c["c8_powerlaw_best"] or 0.0) <= QUIET
                for c in cells.values())
    if len(either) >= MIN_CELLS:
        head = "SLIPS_MIMIC"
    elif quiet:
        head = "SLIPS_EXPONENTIAL"
    else:
        head = "SLIPS_PARTIAL"
    return {"headline": head, "cells_comp_fooled": sorted(comp), "cells_c8_fooled": sorted(c8),
            "cells_either": either, "COMP_FOOLED": len(comp) >= MIN_CELLS,
            "C8_FOOLED": len(c8) >= MIN_CELLS, "n_cells": len(cells)}


def outcomes(exact_rows, cells, g):
    """Registered forecasts P2-P9 (P1 is the code gate, not a forecast)."""
    r12 = exact_rows[setting_key(12, 0.01, 0.5)]
    r12n = exact_rows[setting_key(12, 0.01, 0.0)]
    s2 = r12["mean_slope_10_50"]
    s3 = r12n["mean_slope_10_50"]
    large = {k: c for k, c in cells.items() if k.endswith("|large")}
    finch = {k: c for k, c in cells.items() if k.endswith("|finch")}
    fast = [k for k in cells if exact_rows[k.split("|")[0]]["crossover"] < 30]
    alphas = [c["S_alpha_median_when_comp_best"] for c in cells.values()
              if (c["comp_best"] or 0.0) > 0 and c["S_alpha_median_when_comp_best"] is not None]
    a_med = median(alphas)
    return {
        "P2": s2 is not None and 0.35 <= s2 <= 0.80,
        "P3": s2 is not None and s3 is not None and s3 < s2,
        "P4": sum(1 for c in large.values() if (c["c8_powerlaw_best"] or 0.0) >= FIRE) >= MIN_CELLS,
        "P5": sum(1 for c in large.values() if (c["comp_strong"] or 0.0) >= FIRE) >= MIN_CELLS,
        "P6": g["headline"] == "SLIPS_MIMIC",
        "P7": sum(1 for c in finch.values() if (c["Y_comp_best"] or 0.0) >= FIRE) >= 9,
        "P8": bool(fast) and all((cells[k]["c8_powerlaw_best"] or 0.0) < QUIET for k in fast),
        "P9": a_med is not None and 0.3 <= a_med <= 1.0,
    }


FORECASTS = (("P2", 0.55), ("P3", 0.75), ("P4", 0.40), ("P5", 0.45), ("P6", 0.55),
             ("P7", 0.70), ("P8", 0.75), ("P9", 0.55))


def brier(out, forecasts=FORECASTS):
    return sum((p - (1.0 if out[q] else 0.0)) ** 2 for q, p in forecasts) / len(forecasts)


# ---------------------------------------------------------------- sampling and fits (numpy)

def pinned():
    for d in PIN_DIRS:
        if os.path.isdir(d) and d not in sys.path:
            sys.path.insert(0, d)
    import mi_decay
    import stage2b
    return mi_decay, stage2b


def simulate(rng, L, eps, eta, n_seq, n_len):
    """n_seq sequences of n_len heard syllables (ints 0..L-1), stationary start."""
    steps = rng.choice(np.array([0, 1, 2]), size=(n_seq, n_len - 1), p=[eps, 1.0 - 2.0 * eps, eps])
    start = rng.integers(0, L, size=(n_seq, 1))
    pos = (start + np.concatenate([np.zeros((n_seq, 1), dtype=np.int64),
                                   np.cumsum(steps, axis=1)], axis=1)) % L
    if eta > 0:
        noise = rng.random((n_seq, n_len)) < eta
        pos = np.where(noise, rng.integers(0, L, size=(n_seq, n_len)), pos)
    return [pos[i].astype(np.int64) for i in range(n_seq)]


def fnum(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def record(fits, sig, exact):
    S = fits["S"]
    Y = fits["Y"]
    sp = (S.get("params") or {})
    comp = sp.get("composite")
    pl = sp.get("powerlaw")
    yp = (Y.get("params") or {}).get("composite")
    w = S.get("w") or {}
    errs = [abs(sig[d] - exact[d]) / exact[d] for d in range(20) if exact[d] > 0 and sig[d] == sig[d]]
    return {
        "S_best": S.get("best"), "S_fire_strong": bool(S.get("fire_strong")),
        "S_w": {k: fnum(v) for k, v in w.items()}, "S_gap": fnum(S.get("gap")),
        "S_alpha": (-fnum(comp[3]) if comp and fnum(comp[3]) is not None else None),
        "S_alpha_pl": (-fnum(pl[1]) if pl and fnum(pl[1]) is not None else None),
        "Y_best": Y.get("best"), "Y_fire_best": bool(Y.get("fire_best")),
        "Y_gap": fnum(Y.get("gap")),
        "Y_alpha": (fnum(yp[3]) if yp else None),
        "Yf_best": fits["Yf"].get("best"),
        "rel_err_1_20": (sum(errs) / len(errs)) if errs else None,
    }


def dump(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(obj, fh, indent=1)
    os.replace(tmp, path)


def run(out_dir, reps_finch, reps_large):
    md, s2b = pinned()
    os.makedirs(out_dir, exist_ok=True)
    a = part_a()
    dump(os.path.join(out_dir, "stage2c_exact.json"), a)
    if not a["gates"]["pass"]:
        print("STAGE2C GATE_STOP", json.dumps(a["gates"]), flush=True)
        return 2
    print("part A gates pass", flush=True)
    exact_fits = {}
    for k, r in a["rows"].items():
        f = s2b.all_fits(md, r["curve"])
        exact_fits[k] = {"S_best": f["S"].get("best"), "S_w": f["S"].get("w"),
                         "Y_best": f["Y"].get("best"), "Yf_best": f["Yf"].get("best")}
    res = {"stage": "2C", "amendment": "AMENDMENT-2C-STAGE2C-SLIPS.md", "seed": SEED,
           "sizes": SIZES, "reps": {"finch": reps_finch, "large": reps_large},
           "exact_fits": exact_fits, "cells": {}, "reps_detail": {}, "complete": False}
    path = os.path.join(out_dir, "stage2c_results.json")
    t0 = time.time()
    for si, size in enumerate(("finch", "large")):
        n_seq, n_len = SIZES[size]
        n_rep = reps_finch if size == "finch" else reps_large
        for ki, (L, e, h) in enumerate(settings()):
            key = setting_key(L, e, h)
            exact = a["rows"][key]["curve"]
            reps = []
            for rep in range(n_rep):
                rng = np.random.default_rng([SEED, si, ki, rep])
                seqs = simulate(rng, L, e, h, n_seq, n_len)
                mi, base = md.mi_curve(seqs, rng)
                sig = [float(v) for v in (mi - base)]
                reps.append(record(s2b.all_fits(md, sig), sig, exact))
            cell = key + "|" + size
            res["reps_detail"][cell] = reps
            res["cells"][cell] = cell_summary(reps)
            c = res["cells"][cell]
            print("%s %.0fs comp_strong %.2f c8 %.2f Y %.2f" % (
                cell, time.time() - t0, c["comp_strong"], c["c8_powerlaw_best"], c["Y_comp_best"]),
                flush=True)
            dump(path, res)
    g = grade(res["cells"])
    res["grade"] = g
    res["outcomes"] = outcomes(a["rows"], res["cells"], g)
    res["brier"] = brier(res["outcomes"])
    res["complete"] = True
    res["runtime_s"] = time.time() - t0
    dump(path, res)
    print("STAGE2C", g["headline"], json.dumps(res["outcomes"]), "brier %.4f" % res["brier"],
          flush=True)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("exact")
    e.add_argument("--out-dir", required=True)
    r = sub.add_parser("run")
    r.add_argument("--out-dir", required=True)
    r.add_argument("--reps-finch", type=int, default=REPS["finch"])
    r.add_argument("--reps-large", type=int, default=REPS["large"])
    a = ap.parse_args(argv)
    if a.cmd == "exact":
        os.makedirs(a.out_dir, exist_ok=True)
        res = part_a()
        dump(os.path.join(a.out_dir, "stage2c_exact.json"), res)
        print("PART_A", json.dumps(res["gates"]), flush=True)
        return 0 if res["gates"]["pass"] else 2
    return run(a.out_dir, a.reps_finch, a.reps_large)


if __name__ == "__main__":
    sys.exit(main())
