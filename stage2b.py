# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""birdsong-mi-decay-test, stage 2B (AMENDMENT-2B-STAGE2B-FORM.md): is the composite preference
reported for house finch song (Youngblood 2024) a property of the song, or of the model form?

Youngblood's public code (docs/index.Rmd, chunk mutual-information) fits, with brms and WAIC,
on the raw scale and at distances 1..100 (all points, also negative ones):
    exponential  mi ~ a*exp(-dist*b)
    power law    mi ~ c*dist^(-d)
    composite    mi ~ a*exp(-dist*b) + c*dist^(-d)
with half-normal priors (lower bound 0) on a, b, c, d and no intercept. Because d may be 0, the
composite contains "exponential plus a constant", i.e. the intercept the paper removed.

Here every curve gets three fits:
    Y   Youngblood's form: Gaussian least squares on the raw scale, a, b, c, d >= 0, no intercept,
        all finite points at d = 1..100, compared by AICc with k + 1 parameters (k + sigma);
        AICc stands in for WAIC (weak priors, 100 points), which is a stated limit;
    Yf  the same plus a free intercept f;
    S   Sainburg et al.'s form as registered in stage 1 (mi_decay.fit_curve, pinned blob).
Curves: the authors' own saved curve (mi_raw - mi_base, their_mi_<g>.tsv), our recomputed curve,
100 song-order permutations and 100 repeat-or-redraw song surrogates per level (mi_stage2 code),
and 16 calibration worlds each of F0 (house-finch-shaped finite-state song), W0 (plain Markov)
and W5 (Lin-Tegmark recursive hierarchy).

Usage: python stage2b.py run --data-dir /data/finch --out-dir /out [--null 100 --worlds 16]
The pure helpers need only the standard library (tests run without numpy).
"""
import argparse
import csv
import json
import math
import os
import sys
import time

try:
    import numpy as np
except ImportError:  # pure helpers and their tests do not need numpy
    np = None

CODE_DIR = "/data/code"
X_MAX = 100
N_NULL = 100
N_WORLDS = 16
SEED = 20261130
STRONG = 0.999
PCTL = 95.0
MIN_NULL = 20
MAJORITY = 0.5
FLAT_EXP = 0.1
MODELS = ("exponential", "powerlaw", "composite")
N_PAR = {"exponential": 2, "powerlaw": 2, "composite": 4}
LEVELS = ("2", "3", "4")
THEIR_INDEX = {"2": 1, "3": 2, "4": 3}
WORLDS = ("F0", "W0", "W5")
FORMS = ("Y", "Yf", "S")


# ---------------------------------------------------------------- pure helpers

def y_value(name, p, d, intercept=False):
    """Youngblood's model at one distance d; with intercept the last entry of p is f."""
    if name == "exponential":
        v = p[0] * math.exp(-p[1] * d)
    elif name == "powerlaw":
        v = p[0] * d ** (-p[1])
    else:
        v = p[0] * math.exp(-p[1] * d) + p[2] * d ** (-p[3])
    return v + (p[-1] if intercept else 0.0)


def aicc_gauss(n, k, rss):
    """AICc of a Gaussian least-squares fit with k curve parameters plus sigma."""
    kk = k + 1
    if n - kk - 1 <= 0:
        return float("nan")
    rss = max(float(rss), 1e-300)
    return n * math.log(rss / n) + 2 * kk + 2.0 * kk * (kk + 1) / (n - kk - 1)


def rel_probs(aiccs):
    names = [m for m in MODELS if m in aiccs and math.isfinite(aiccs[m])]
    if not names:
        return {}
    lo = min(aiccs[m] for m in names)
    raw = {m: math.exp(-(aiccs[m] - lo) / 2.0) for m in names}
    tot = sum(raw.values())
    return {m: raw[m] / tot for m in names}


def verdict(aiccs):
    """best model, composite weight, fire_best (composite lowest), fire_strong (and > 0.999),
    gap = AICc(exponential) - AICc(composite)."""
    w = rel_probs(aiccs)
    out = {"w": w, "best": None, "fire_best": False, "fire_strong": False, "gap": None}
    if w:
        best = min(w, key=lambda m: aiccs[m])
        out["best"] = best
        out["fire_best"] = best == "composite"
        out["fire_strong"] = bool(best == "composite" and w["composite"] > STRONG)
    if "exponential" in w and "composite" in w:
        out["gap"] = aiccs["exponential"] - aiccs["composite"]
    return out


def finite_list(xs):
    out = []
    for v in xs:
        if v is None:
            continue
        f = float(v)
        if math.isfinite(f):
            out.append(f)
    return out


def percentile_linear(vals, q):
    """numpy's default (linear) percentile."""
    s = sorted(vals)
    n = len(s)
    if n == 0:
        return None
    pos = (n - 1) * q / 100.0
    lo = int(math.floor(pos))
    hi = min(lo + 1, n - 1)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def upper_p(real, null):
    g = finite_list(null)
    if real is None or not math.isfinite(float(real)) or not g:
        return None
    return (1 + sum(1 for v in g if v >= float(real))) / (1.0 + len(g))


def grade_form(real_gap, fires, gaps):
    """Registered rule: FORM_SPECIFIC if the real gap is above the 95th percentile of the
    null gaps; FORM_NOT_SPECIFIC if not and the composite is best in >= 50% of the null curves;
    else UNRESOLVED (also with fewer than 20 finite null gaps)."""
    g = finite_list(gaps)
    fl = [bool(f) for f in fires]
    out = {"n": len(fl), "n_finite_gap": len(g),
           "fire_best_rate": (sum(fl) / float(len(fl))) if fl else None,
           "gap_p95": percentile_linear(g, PCTL),
           "p_upper": upper_p(real_gap, g),
           "real_gap": real_gap, "grade": "UNRESOLVED"}
    if real_gap is None or not math.isfinite(float(real_gap)) or len(g) < MIN_NULL:
        return out
    if real_gap > out["gap_p95"]:
        out["grade"] = "FORM_SPECIFIC"
    elif out["fire_best_rate"] is not None and out["fire_best_rate"] >= MAJORITY:
        out["grade"] = "FORM_NOT_SPECIFIC"
    return out


def read_their_curve(path, x_max=X_MAX):
    """Authors' saved curve: mi = mi_raw - mi_base (their 'mi' column) at d = 1..x_max."""
    rows = {}
    with open(path, newline="", encoding="utf-8") as fh:
        rd = csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE)
        for r in rd:
            try:
                d = int(float(r["dist"]))
                rows[d] = float(r["mi_raw"]) - float(r["mi_base"])
            except (TypeError, ValueError, KeyError):
                continue
    return [rows.get(d, float("nan")) for d in range(1, x_max + 1)]


def compact(fits):
    """Small per-curve record: for each form best, fire flags, gap, composite weight and,
    for Y and Yf, the fitted power exponent d of the composite."""
    out = {}
    for form, f in fits.items():
        rec = {"best": f.get("best"), "fire_best": bool(f.get("fire_best")),
               "fire_strong": bool(f.get("fire_strong")), "gap": f.get("gap"),
               "w_comp": (f.get("w") or {}).get("composite")}
        p = (f.get("params") or {}).get("composite")
        if form in ("Y", "Yf") and p:
            rec["comp_d"] = p[3]
        out[form] = rec
    return out


def rate(rows, form, key):
    vals = [bool(r[form][key]) for r in rows]
    return (sum(vals) / float(len(vals))) if vals else None


def outcomes(res):
    """Registered forecast outcomes B1-B8 from a results dict."""
    lv = res["levels"]
    their = {l: lv[l]["their"] for l in LEVELS}
    w = res["worlds"]
    b4 = any(their[l]["Y"]["fire_best"] and not their[l]["Yf"]["fire_best"] for l in LEVELS)
    d2 = their["2"]["Y"].get("comp_d")
    return {
        "B1": all(their[l]["Y"]["fire_best"] for l in LEVELS),
        "B2": (lv["2"]["grades"]["Y"]["surr"]["fire_best_rate"] or 0.0) >= MAJORITY,
        "B3": res["headline"] == "FORM_NOT_SPECIFIC",
        "B4": bool(b4),
        "B5": (w["W0"]["fire_best"]["Y"] or 0.0) >= 0.3,
        "B6": (w["W5"]["fire_best"]["Y"] or 0.0) >= 0.8,
        "B7": bool(their["2"]["Y"]["fire_strong"]),
        "B8": d2 is not None and d2 < FLAT_EXP,
    }


FORECASTS = (("B1", 0.80), ("B2", 0.65), ("B3", 0.55), ("B4", 0.60), ("B5", 0.35),
             ("B6", 0.70), ("B7", 0.40), ("B8", 0.50))


def brier(out, forecasts=FORECASTS):
    return sum((p - (1.0 if out[q] else 0.0)) ** 2 for q, p in forecasts) / len(forecasts)


# ---------------------------------------------------------------- fits (numpy + scipy)

def y_values(name, p, x, intercept=False):
    if name == "exponential":
        v = p[0] * np.exp(-p[1] * x)
    elif name == "powerlaw":
        v = p[0] * np.power(x, -p[1])
    else:
        v = p[0] * np.exp(-p[1] * x) + p[2] * np.power(x, -p[3])
    if intercept:
        v = v + p[-1]
    return v


def y_starts(name, y0):
    a0 = (max(float(y0), 1e-3), 0.1)
    if name == "exponential":
        return [[a, b] for a in a0 for b in (0.01, 0.1, 0.5, 2.0)]
    if name == "powerlaw":
        return [[a, q] for a in a0 for q in (0.05, 0.5, 1.0, 2.0)]
    return [[a, b, c, q] for a in a0 for b in (0.1, 1.0) for c in (0.01, 0.1)
            for q in (0.05, 0.5, 1.5)]


def fit_y(name, x, y, intercept=False):
    """Best (rss, params) over the start grid, or None."""
    from scipy.optimize import least_squares
    k = N_PAR[name]
    lb = [0.0] * k + ([-np.inf] if intercept else [])
    ub = [np.inf] * len(lb)
    tail = float(np.median(y[-20:])) if len(y) >= 20 else float(np.median(y))
    f0s = (0.0, tail) if intercept else (None,)
    best = None
    for s in y_starts(name, y[0]):
        for f0 in f0s:
            x0 = np.asarray(list(s) + ([f0] if intercept else []), dtype=float)

            def resid(p):
                return y_values(name, p, x, intercept) - y
            try:
                r = least_squares(resid, x0, bounds=(lb, ub), method="trf", max_nfev=4000)
            except Exception:  # noqa: BLE001
                continue
            rss = float(np.sum(r.fun ** 2))
            if math.isfinite(rss) and (best is None or rss < best[0]):
                best = (rss, [float(v) for v in r.x])
    return best


def fit_form(sig, intercept=False):
    y = np.asarray(sig, dtype=float)[:X_MAX]
    x = np.arange(1, len(y) + 1, dtype=float)
    keep = np.isfinite(y)
    x, y = x[keep], y[keep]
    out = {"n_points": int(len(x)), "intercept": bool(intercept), "aicc": {}, "params": {}}
    if len(x) >= 10:
        with np.errstate(all="ignore"):
            for m in MODELS:
                res = fit_y(m, x, y, intercept)
                if res is None:
                    continue
                k = N_PAR[m] + (1 if intercept else 0)
                out["aicc"][m] = aicc_gauss(len(x), k, res[0])
                out["params"][m] = res[1]
    out.update(verdict(out["aicc"]))
    return out


def fit_s(md, sig):
    f = md.fit_curve(md.DISTANCES, np.asarray(sig, dtype=float))
    return {"n_points": f.get("n_points"), "aicc": f.get("aicc", {}), "params": f.get("params", {}),
            "w": f.get("w", {}), "best": f.get("best"), "fire_best": bool(f.get("fire_best")),
            "fire_strong": bool(f.get("fire_strong")), "gap": f.get("d_aicc_exp_minus_comp")}


def all_fits(md, sig):
    return {"Y": fit_form(sig, False), "Yf": fit_form(sig, True), "S": fit_s(md, sig)}


def jsonable(o):
    if isinstance(o, dict):
        return {str(k): jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if np is not None and isinstance(o, np.ndarray):
        return [jsonable(v) for v in o.tolist()]
    if np is not None and isinstance(o, np.bool_):
        return bool(o)
    if np is not None and isinstance(o, np.integer):
        return int(o)
    if isinstance(o, bool):
        return o
    if isinstance(o, float) or (np is not None and isinstance(o, np.floating)):
        f = float(o)
        return f if math.isfinite(f) else None
    return o


# ---------------------------------------------------------------- pipeline

def core():
    if os.path.isdir(CODE_DIR) and CODE_DIR not in sys.path:
        sys.path.insert(0, CODE_DIR)
    import mi_decay
    import mi_stage2
    return mi_decay, mi_stage2


def curve(md, seqs, rng):
    mi, base = md.mi_curve(seqs, rng)
    return [float(v) for v in (mi - base)]


def run_level(md, ms, lv, birds, their, rng, n_null):
    t0 = time.time()
    coded, _ = ms.encode(birds)
    ours = curve(md, ms.bird_sequences(coded), rng)
    res = {"their_sig": their, "our_sig": ours,
           "their_fits": all_fits(md, their), "our_fits": all_fits(md, ours)}
    res["their"] = compact(res["their_fits"])
    res["ours"] = compact(res["our_fits"])
    arms = (("perm", lambda s: ms.permute_songs(rng, s)),
            ("surr", lambda s: ms.surrogate_songs(rng, s)))
    for arm, maker in arms:
        rows = []
        for _ in range(n_null):
            nb = [(b, maker(s)) for b, s in coded]
            rows.append(compact(all_fits(md, curve(md, ms.bird_sequences(nb), rng))))
        res[arm] = rows
    res["grades"] = {}
    for form in FORMS:
        res["grades"][form] = {}
        for arm, _ in arms:
            rows = res[arm]
            res["grades"][form][arm] = grade_form(
                res["their"][form]["gap"], [r[form]["fire_best"] for r in rows],
                [r[form]["gap"] for r in rows])
            res["grades"][form][arm]["fire_strong_rate"] = rate(rows, form, "fire_strong")
    print("DS%s done %.0fs their Y best=%s Yf best=%s S best=%s; Y surr grade %s (fire_best %.2f)"
          % (lv, time.time() - t0, res["their"]["Y"]["best"], res["their"]["Yf"]["best"],
             res["their"]["S"]["best"], res["grades"]["Y"]["surr"]["grade"],
             res["grades"]["Y"]["surr"]["fire_best_rate"] or 0.0), flush=True)
    return res


def run_worlds(md, ms, rng, n):
    makers = {
        "F0": lambda: ms.bird_sequences(ms.encode(ms.finch_world(rng, order="redraw"))[0]),
        "W0": lambda: md.world_w0(rng),
        "W5": lambda: md.world_w5(rng),
    }
    out = {}
    for w in WORLDS:
        t0 = time.time()
        rows = [compact(all_fits(md, curve(md, makers[w](), rng))) for _ in range(n)]
        out[w] = {"n": n, "rows": rows,
                  "fire_best": {f: rate(rows, f, "fire_best") for f in FORMS},
                  "fire_strong": {f: rate(rows, f, "fire_strong") for f in FORMS}}
        print("%s done %.0fs fire_best %s" % (w, time.time() - t0,
                                              json.dumps(out[w]["fire_best"])), flush=True)
    return out


def run(data_dir, out_dir, n_null, n_worlds, seed):
    md, ms = core()
    levels = ms.load_levels(os.path.join(data_dir, "finch_levels.json"))
    rng = np.random.default_rng(seed)
    res = {"stage": "2B", "amendment": "AMENDMENT-2B-STAGE2B-FORM.md", "seed": seed,
           "n_null": n_null, "n_worlds": n_worlds, "levels": {}}
    t0 = time.time()
    for lv in LEVELS:
        their = read_their_curve(os.path.join(data_dir, "their_mi_%d.tsv" % THEIR_INDEX[lv]))
        res["levels"][lv] = run_level(md, ms, lv, levels[lv], their, rng, n_null)
    res["worlds"] = run_worlds(md, ms, rng, n_worlds)
    res["headline"] = res["levels"]["2"]["grades"]["Y"]["surr"]["grade"]
    res["secondary"] = {lv: {f: res["levels"][lv]["grades"][f]["surr"]["grade"] for f in FORMS}
                        for lv in LEVELS}
    res["outcomes"] = outcomes(res)
    res["brier"] = brier(res["outcomes"])
    res["runtime_s"] = time.time() - t0
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "stage2b_results.json"), "w") as fh:
        json.dump(jsonable(res), fh, indent=1)
    print("STAGE2B", res["headline"], json.dumps(res["outcomes"]), "brier %.4f" % res["brier"],
          flush=True)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--data-dir", required=True)
    r.add_argument("--out-dir", required=True)
    r.add_argument("--null", type=int, default=N_NULL)
    r.add_argument("--worlds", type=int, default=N_WORLDS)
    r.add_argument("--seed", type=int, default=SEED)
    a = ap.parse_args(argv)
    run(a.data_dir, a.out_dir, a.null, a.worlds, a.seed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
