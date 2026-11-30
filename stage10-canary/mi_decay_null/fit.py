# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""The published MI-decay verdict (Sainburg et al. 2019; Youngblood 2024, Proc R Soc B
291:20240250): fit an exponential a*exp(-b d)+c, a power law a*d^q+c and a composite
a*exp(-b d)+p*d^q+c to the positive part of MI(d) - baseline(d), on log residuals scaled by
1/log(1+d); compare by AICc (3, 3 and 5 parameters); the verdict "fires" when the composite has the
lowest AICc and relative probability above 0.999.

Two optimisers:
  * scipy (when installed and backend allows): scipy.optimize.least_squares (trf) from the start
    grid of MV2's pinned birdsong-mi-decay-test/mi_decay.py, with the same bounds.
  * stdlib: Nelder-Mead on log-transformed parameters (signs fixed, so the bounds hold), from the
    same start grid plus two extra composite starts seeded from the best exponential and power-law
    fits (Nelder-Mead is weaker than trf; the seeds make sure the composite fit is never worse
    than either simpler model it contains). Results agree with scipy to fit accuracy, not bit for
    bit.
"""
import math

MODELS = ("exponential", "powerlaw", "composite")
N_PARAMS = {"exponential": 3, "powerlaw": 3, "composite": 5}
STRONG = 0.999
MIN_POINTS = N_PARAMS["composite"] + 2

# sign of each parameter and the smallest allowed magnitude (scipy bounds of the pinned code)
SIGNS = {"exponential": (1, 1, 1), "powerlaw": (1, -1, 1), "composite": (1, 1, 1, -1, 1)}
MIN_MAG = {"exponential": (1e-10, 1e-10, 1e-10), "powerlaw": (1e-10, 1e-10, 1e-10),
           "composite": (1e-19, 1e-10, 1e-10, 1e-10, 1e-10)}
MAX_LOG = 50.0
INF = float("inf")


def model_value(name, p, x):
    if name == "exponential":
        return p[0] * math.exp(-x * p[1]) + p[2]
    if name == "powerlaw":
        return p[0] * x ** p[1] + p[2]
    return p[0] * math.exp(-x * p[1]) + p[2] * x ** p[3] + p[4]


def starts(name, y):
    """The start grid of the pinned mi_decay.py."""
    y0 = float(y[0])
    ylo = float(max(min(y), 1e-9))
    if name == "exponential":
        return [[a, b, c] for a in (0.5, y0) for b in (0.01, 0.1, 1.0) for c in (1e-5, ylo)]
    if name == "powerlaw":
        return [[a, q, c] for a in (0.5, y0) for q in (-0.1, -0.5, -1.5) for c in (1e-5, ylo)]
    return [[a, b, p, q, 1e-5] for a in (0.5, y0) for b in (0.05, 0.5)
            for p in (0.5, 0.1 * y0) for q in (-0.3, -1.0)]


def aicc(n, k, rss):
    if n - k - 1 <= 0:
        return float("nan")
    rss = max(float(rss), 1e-300)
    return n * math.log(rss / n) + 2 * k + 2.0 * k * (k + 1) / (n - k - 1)


def rel_probs(aiccs):
    names = [m for m in MODELS if m in aiccs and math.isfinite(aiccs[m])]
    if not names:
        return {}
    lo = min(aiccs[m] for m in names)
    raw = {m: math.exp(-(aiccs[m] - lo) / 2.0) for m in names}
    tot = sum(raw.values())
    return {m: raw[m] / tot for m in names}


# ----------------------------------------------------------------------------- stdlib optimiser

def nelder_mead(f, x0, step=0.5, max_evals=2000, xtol=1e-7, ftol=1e-12, frel=1e-9):
    """Minimise f from x0 (adaptive coefficients of Gao and Han 2012). Stops when the simplex is
    smaller than xtol in every coordinate and its values agree within ftol + frel*|best|, or after
    max_evals evaluations. Returns (x, f(x))."""
    n = len(x0)
    alpha, gamma = 1.0, 1.0 + 2.0 / n
    rho, sigma = 0.75 - 1.0 / (2.0 * n), 1.0 - 1.0 / n
    pts = [list(map(float, x0))]
    for i in range(n):
        p = list(map(float, x0))
        p[i] += step
        pts.append(p)
    vals = [f(p) for p in pts]
    evals = n + 1
    while evals < max_evals:
        order = sorted(range(n + 1), key=lambda i: vals[i])
        pts = [pts[i] for i in order]
        vals = [vals[i] for i in order]
        if math.isfinite(vals[-1]):
            fspread = max(abs(v - vals[0]) for v in vals[1:])
        else:
            fspread = INF
        xspread = max(abs(p[j] - pts[0][j]) for p in pts[1:] for j in range(n))
        if fspread <= ftol + frel * abs(vals[0]) and xspread <= xtol:
            break
        cen = [sum(p[j] for p in pts[:-1]) / n for j in range(n)]
        worst = pts[-1]
        xr = [cen[j] + alpha * (cen[j] - worst[j]) for j in range(n)]
        fr = f(xr)
        evals += 1
        if fr < vals[0]:
            xe = [cen[j] + gamma * (xr[j] - cen[j]) for j in range(n)]
            fe = f(xe)
            evals += 1
            if fe < fr:
                pts[-1], vals[-1] = xe, fe
            else:
                pts[-1], vals[-1] = xr, fr
            continue
        if fr < vals[-2]:
            pts[-1], vals[-1] = xr, fr
            continue
        if fr < vals[-1]:
            xc = [cen[j] + rho * (xr[j] - cen[j]) for j in range(n)]
            fc = f(xc)
            evals += 1
            if fc <= fr:
                pts[-1], vals[-1] = xc, fc
                continue
        else:
            xc = [cen[j] + rho * (worst[j] - cen[j]) for j in range(n)]
            fc = f(xc)
            evals += 1
            if fc < vals[-1]:
                pts[-1], vals[-1] = xc, fc
                continue
        best = pts[0]
        for i in range(1, n + 1):
            pts[i] = [best[j] + sigma * (pts[i][j] - best[j]) for j in range(n)]
            vals[i] = f(pts[i])
            evals += 1
    i = min(range(n + 1), key=lambda k: vals[k])
    return pts[i], vals[i]


def _to_u(name, p):
    return [math.log(max(abs(float(v)), m)) for v, m in zip(p, MIN_MAG[name])]


def _from_u(name, u):
    out = []
    for v, s, m in zip(u, SIGNS[name], MIN_MAG[name]):
        v = min(max(v, math.log(m)), MAX_LOG)
        out.append(s * math.exp(v))
    return out


def _objective(name, x, ly, w):
    lx = [math.log(v) for v in x]

    if name == "exponential":
        def model(p):
            a, b, c = p
            return [a * math.exp(-xi * b) + c for xi in x]
    elif name == "powerlaw":
        def model(p):
            a, q, c = p
            return [a * math.exp(q * li) + c for li in lx]
    else:
        def model(p):
            a, b, pp, q, c = p
            return [a * math.exp(-xi * b) + pp * math.exp(q * li) + c for xi, li in zip(x, lx)]

    def rss_params(p):
        try:
            m = model(p)
            s = 0.0
            for mi, lyi, wi in zip(m, ly, w):
                r = (lyi - math.log(max(mi, 1e-300))) * wi
                s += r * r
        except (OverflowError, ValueError):
            return INF
        return s if math.isfinite(s) else INF

    return rss_params


def _fit_stdlib(name, x, y, extra_starts=()):
    ly = [math.log(v) for v in y]
    w = [1.0 / math.log1p(v) for v in x]
    rss_p = _objective(name, x, ly, w)

    def f(u):
        return rss_p(_from_u(name, u))

    best = None
    for x0 in list(starts(name, y)) + [list(s) for s in extra_starts]:
        u, val = nelder_mead(f, _to_u(name, x0))
        u, val = nelder_mead(f, u, step=0.1, max_evals=800)  # one restart against early stalls
        if math.isfinite(val) and (best is None or val < best[0]):
            best = (val, _from_u(name, u))
    return best


def _have_scipy():
    try:
        import scipy.optimize  # noqa: F401
        import numpy  # noqa: F401
        return True
    except Exception:  # noqa: BLE001
        return False


def _fit_scipy(name, x, y):
    import numpy as np
    from scipy.optimize import least_squares
    lower = {"exponential": [1e-10, 1e-10, 1e-10], "powerlaw": [1e-10, -np.inf, 1e-10],
             "composite": [1e-19, 1e-10, 1e-10, -np.inf, 1e-10]}
    upper = {"exponential": [np.inf] * 3, "powerlaw": [np.inf, -1e-10, np.inf],
             "composite": [np.inf, np.inf, np.inf, -1e-10, np.inf]}
    lb = np.array(lower[name], dtype=float)
    ub = np.array(upper[name], dtype=float)
    xa = np.asarray(x, dtype=float)
    ya = np.asarray(y, dtype=float)
    w = 1.0 / np.log1p(xa)
    ly = np.log(ya)

    def values(p):
        if name == "exponential":
            return p[0] * np.exp(-xa * p[1]) + p[2]
        if name == "powerlaw":
            return p[0] * xa ** p[1] + p[2]
        return p[0] * np.exp(-xa * p[1]) + p[2] * xa ** p[3] + p[4]

    def resid(p):
        return (ly - np.log(np.maximum(values(p), 1e-300))) * w

    best = None
    with np.errstate(all="ignore"):
        for x0 in starts(name, y):
            x0 = np.minimum(np.maximum(np.asarray(x0, dtype=float), lb), ub)
            try:
                r = least_squares(resid, x0, bounds=(lb, ub), method="trf", max_nfev=2000)
            except Exception:  # noqa: BLE001
                continue
            rss = float(np.sum(r.fun ** 2))
            if math.isfinite(rss) and (best is None or rss < best[0]):
                best = (rss, [float(v) for v in r.x])
    return best


def fit_curve(distances, sig, backend="auto"):
    """The published verdict on one curve. Points with sig <= 0 (or not finite) are dropped.
    backend: "auto" (scipy if installed), "scipy" or "stdlib". Returns a dict with n_points, aicc,
    params, w (relative probabilities), best, fire_best, fire_strong and gap (AICc of the
    exponential minus AICc of the composite; larger = stronger composite)."""
    pts = [(float(d), float(s)) for d, s in zip(distances, sig)
           if s is not None and math.isfinite(float(s)) and float(s) > 0]
    x = [p[0] for p in pts]
    y = [p[1] for p in pts]
    out = {"n_points": len(x), "aicc": {}, "params": {}, "w": {}, "best": None,
           "fire_best": False, "fire_strong": False, "gap": None, "backend": None}
    if len(x) < MIN_POINTS:
        return out
    use_scipy = backend == "scipy" or (backend == "auto" and _have_scipy())
    out["backend"] = "scipy" if use_scipy else "stdlib"
    fits = {}
    for m in MODELS:
        if use_scipy:
            res = _fit_scipy(m, x, y)
        elif m == "composite":
            seeds = []
            if "exponential" in fits:
                a, b, c = fits["exponential"][1]
                seeds.append([a, b, 1e-6, -0.5, c])
            if "powerlaw" in fits:
                a, q, c = fits["powerlaw"][1]
                seeds.append([1e-6, 1.0, a, q, c])
            res = _fit_stdlib(m, x, y, seeds)
        else:
            res = _fit_stdlib(m, x, y)
        if res is None:
            continue
        fits[m] = res
        out["aicc"][m] = aicc(len(x), N_PARAMS[m], res[0])
        out["params"][m] = res[1]
    w = rel_probs(out["aicc"])
    out["w"] = w
    if w:
        best = max(w, key=lambda m: w[m])
        out["best"] = best
        out["fire_best"] = best == "composite"
        out["fire_strong"] = bool(best == "composite" and w["composite"] > STRONG)
    if "exponential" in out["aicc"] and "composite" in out["aicc"]:
        out["gap"] = out["aicc"]["exponential"] - out["aicc"]["composite"]
    return out
