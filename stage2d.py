# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""birdsong-mi-decay-test, stage 2D (AMENDMENT-2D-CLOCK-AND-CYCLES.md): the song clock of real
Bengalese finches, and what is left of the 'hierarchy' verdict when the order of song cycles
inside every bout is shuffled.

Part T (theory, exact, standard library only). A song made of renditions whose lengths N are
independent with mean L and variance s2 is a renewal process. Its position-in-rendition chain
has eigenvalues exp(-u) with sum_n f(n) exp(u n) = 1; the slowest non-trivial root is
u ~ 2 pi^2 s2 / L^3 - 2 pi i / L, so mutual information (MI) decays with e-folding length

    xi = L^3 / (4 pi^2 s2) = L / (4 pi^2 CV^2)

(stage 2C's L^2 / (8 pi^2 eps) is the case s2 = 2 eps L). Part T checks the formula against the
exact root and against the tail of the exact MI curve of the chain.

Part M (measurement). For each bird and each syllable label, the intervals between successive
run-starts of that label inside a bout. The bird's clock anchor is the eligible label with the
largest xi; xi is then read from the variance of sums of 4 consecutive intervals.

Part C (cycle shuffle, an exact permutation test). Cut every bout at the run-starts of the
bird's anchor; permute the complete cycles inside the bout (head and tail stay); recompute the
MI curve and the composite verdict with the registered stage-1 code. Under the hypothesis that
cycles inside a bout are exchangeable, the real curve is one more draw from the shuffles.

Usage: python stage2d.py theory --out-dir /out
       python stage2d.py selfcheck --out-dir /out
       python stage2d.py real --data-dir /data --out-dir /out
Pure helpers need only the standard library; sampling and fits need numpy, scipy and the
pinned mi_decay.py and bf_stage4.py (fetch_deps2d.py).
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
except ImportError:  # the pure helpers and their tests do not need numpy
    np = None

SEED = 20261204
XI_FOOLED = 12.0 ** 2 / (8.0 * math.pi ** 2 * 0.1)   # 18.24: slowest 2C setting class that fooled
XI_QUIET = 8.0 ** 2 / (8.0 * math.pi ** 2 * 0.1)     # 8.11: the 2C setting that did not
XI_CAP = 1.0e9                                       # reported when no variation was observed
MIN_INTERVALS = 200
MIN_BOUT_SHARE = 0.5
K_BLOCKS = (1, 2, 4, 8)
K_ORDER = (4, 2, 1)
MIN_BLOCKS = 30
N_SURR = 100
N_BOOT = 200
SC_WORLDS = 12
SC_SURR = 40
SC_MAX_FALSE = 2
T_L = (8, 12, 20, 40)
T_CV = (0.04, 0.06, 0.08, 0.12, 0.2, 0.3)
T_F1_CV = 0.12
T_TAIL_CV = 0.2
T_TAIL_XI = (2.0, 40.0)
F1_BAND = (0.9, 1.1)
F2_BAND = (0.85, 1.15)
STAGE4_CORPUS = {"n_syllables": 215740, "n_bouts": 2664, "n_day_sequences": 18}
PIN_DIRS = (os.path.dirname(os.path.abspath(__file__)), "/tmp/pins")
GRADE_MAP = {"EXCEEDS_FINITE_STATE": "EXCEEDS_RENEWAL",
             "FINITE_STATE_SUFFICES": "RENEWAL_SUFFICES",
             "UNRESOLVED": "UNRESOLVED"}
FORECASTS = (("F1", 0.85), ("F2", 0.65), ("F3", 0.50), ("F4", 0.10), ("F5", 0.35), ("F6", 0.90),
             ("F7", 0.35), ("F8", 0.50), ("F9", 0.65), ("F10", 0.35), ("F11", 0.50))


# ---------------------------------------------------------------- part T: theory (stdlib)

def pmf_stats(f):
    """f: {length: probability}. Returns (mean, variance)."""
    L = sum(n * p for n, p in f.items())
    s2 = sum((n - L) ** 2 * p for n, p in f.items())
    return L, s2


def xi_formula(L, s2):
    """xi = L^3 / (4 pi^2 s2); XI_CAP when no variation was observed."""
    if s2 is None or L is None:
        return None
    if s2 <= 0.0:
        return XI_CAP
    return min(XI_CAP, L ** 3 / (4.0 * math.pi ** 2 * s2))


def disc_normal(L, sd, width=6.0):
    """Normal weights exp(-(n - L)^2 / (2 sd^2)) on the integers n >= 1 within
    max(2, ceil(width * sd)) of round(L), normalised."""
    half = max(2, int(math.ceil(width * sd)))
    mid = int(round(L))
    lo = max(1, mid - half)
    hi = mid + half
    w = {}
    for n in range(lo, hi + 1):
        v = math.exp(-((n - L) ** 2) / (2.0 * sd * sd))
        if v > 0.0:
            w[n] = v
    tot = sum(w.values())
    return {n: v / tot for n, v in w.items()}


def hazards(f):
    """Positions p = 1..M (M = longest rendition). Returns (h, surv) as lists indexed p - 1:
    surv = P(N >= p), h = P(N = p | N >= p). From p the chain returns to 1 with prob h,
    else moves to p + 1."""
    M = max(f)
    surv = [0.0] * (M + 2)
    for p in range(M, 0, -1):
        surv[p] = surv[p + 1] + f.get(p, 0.0)
    h = []
    for p in range(1, M + 1):
        h.append((f.get(p, 0.0) / surv[p]) if surv[p] > 0.0 else 1.0)
    h[-1] = 1.0
    return h, surv[1:M + 1]


def renewal_mi_curve(f, d_max):
    """Exact MI (bits) between the positions-in-rendition d steps apart, d = 1..d_max, for
    the stationary renewal chain with rendition-length distribution f (every position is its
    own symbol)."""
    h, surv = hazards(f)
    M = len(h)
    tot = sum(surv)
    pi = [s / tot for s in surv]
    rows = [[1.0 if j == i else 0.0 for j in range(M)] for i in range(M)]
    ln2 = math.log(2.0)
    out = []
    for _ in range(d_max):
        new_rows = []
        for r in rows:
            nr = [0.0] * M
            back = 0.0
            for p in range(M):
                v = r[p]
                if v != 0.0:
                    back += v * h[p]
                    if p + 1 < M:
                        nr[p + 1] = v * (1.0 - h[p])
            nr[0] = back
            new_rows.append(nr)
        rows = new_rows
        mi = 0.0
        for a in range(M):
            if pi[a] <= 0.0:
                continue
            ra = rows[a]
            for b in range(M):
                v = ra[b]
                if v > 0.0 and pi[b] > 0.0:
                    mi += pi[a] * v * math.log(v / pi[b])
        out.append(mi / ln2)
    return out


def renewal_root(f, iters=200):
    """The j = 1 root u of sum_n f(n) exp(u n) = 1 by Newton's method from the diffusion
    value 2 pi^2 s2 / L^3 - 2 pi i / L. exp(-u) is an eigenvalue of the chain; MI decays as
    exp(-2 Re(u) d). None if s2 = 0, no convergence, or the iteration left the j = 1 branch."""
    L, s2 = pmf_stats(f)
    if s2 <= 0.0 or L <= 0.0:
        return None
    u = complex(2.0 * math.pi ** 2 * s2 / L ** 3, -2.0 * math.pi / L)
    done = False
    for _ in range(iters):
        try:
            g = sum(p * cmath.exp(u * n) for n, p in f.items()) - 1.0
            dg = sum(p * n * cmath.exp(u * n) for n, p in f.items())
        except OverflowError:
            return None
        if dg == 0:
            return None
        step = g / dg
        u = u - step
        if abs(step) < 1e-14:
            done = True
            break
    if not done:
        return None
    if not (math.isfinite(u.real) and math.isfinite(u.imag) and u.real > 0.0):
        return None
    if abs(u.imag + 2.0 * math.pi / L) > math.pi / L:
        return None
    return u


def tail_fit(curve, lo, hi):
    """Least-squares slope b of ln MI(d) on d for integer d in [lo, hi] (curve[d - 1]);
    returns the e-folding length -1 / b, or None."""
    xs, ys = [], []
    for d in range(int(lo), int(hi) + 1):
        if 1 <= d <= len(curve) and curve[d - 1] > 0.0:
            xs.append(float(d))
            ys.append(math.log(curve[d - 1]))
    n = len(xs)
    if n < 5:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx <= 0.0:
        return None
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    if b >= 0.0:
        return None
    return -1.0 / b


def t_cells():
    return [(L, cv) for L in T_L for cv in T_CV]


def t_key(L, cv):
    return "L%d_cv%g" % (L, cv)


def theory_cell(L, cv):
    f = disc_normal(L, cv * L)
    mean, var = pmf_stats(f)
    xf = xi_formula(mean, var)
    u = renewal_root(f)
    xr = (1.0 / (2.0 * u.real)) if u is not None else None
    row = {"L": L, "cv_nominal": cv, "mean": mean, "var": var,
           "cv_actual": math.sqrt(var) / mean, "n_lengths": len(f),
           "xi_formula": xf, "xi_root": xr,
           "root": ([u.real, u.imag] if u is not None else None),
           "ratio_root_formula": ((xr / xf) if xr is not None else None),
           "in_f1": cv <= T_F1_CV, "tail": None}
    if xr is not None and cv <= T_TAIL_CV and T_TAIL_XI[0] <= xr <= T_TAIL_XI[1]:
        lo = int(math.ceil(3.0 * xr))
        hi = int(math.floor(6.0 * xr))
        cur = renewal_mi_curve(f, hi)
        xfit = tail_fit(cur, lo, hi)
        row["tail"] = {"lo": lo, "hi": hi, "xi_fit": xfit,
                       "ratio_fit_root": ((xfit / xr) if xfit is not None else None),
                       "mi_lo": cur[lo - 1], "mi_hi": cur[hi - 1]}
    return row


def theory_outcomes(rows):
    f1 = [r for r in rows.values() if r["in_f1"]]
    f1_ok = bool(f1) and all(
        r["ratio_root_formula"] is not None
        and F1_BAND[0] <= r["ratio_root_formula"] <= F1_BAND[1] for r in f1)
    tails = [r for r in rows.values() if r["tail"] is not None]
    f2_ok = bool(tails) and all(
        r["tail"]["ratio_fit_root"] is not None
        and F2_BAND[0] <= r["tail"]["ratio_fit_root"] <= F2_BAND[1] for r in tails)
    return {"F1": bool(f1_ok), "F2": bool(f2_ok), "n_f1_cells": len(f1),
            "n_tail_cells": len(tails)}


def part_t():
    rows = {}
    for L, cv in t_cells():
        rows[t_key(L, cv)] = theory_cell(L, cv)
    return {"rows": rows, "outcomes": theory_outcomes(rows)}


# ---------------------------------------------------------------- part M: the clock (stdlib)

def run_starts(bout, a):
    """Indices where a run of label a begins."""
    return [i for i in range(len(bout)) if bout[i] == a and (i == 0 or bout[i - 1] != a)]


def bout_intervals(bout, a):
    r = run_starts(bout, a)
    return [r[j + 1] - r[j] for j in range(len(r) - 1)]


def split_bout(bout, a):
    """(head, cycles, tail): head = before the first run-start of a; cycles = stretches from
    one run-start to just before the next; tail = from the last run-start to the end. With
    fewer than two run-starts the whole bout is the head."""
    r = run_starts(bout, a)
    if len(r) < 2:
        return tuple(bout), [], ()
    head = tuple(bout[:r[0]])
    cycles = [tuple(bout[r[j]:r[j + 1]]) for j in range(len(r) - 1)]
    tail = tuple(bout[r[-1]:])
    return head, cycles, tail


def shuffle_bout(rng, bout, a):
    """Permute the complete cycles of one bout; head and tail stay in place."""
    head, cycles, tail = split_bout(bout, a)
    if len(cycles) < 2:
        return tuple(bout)
    order = rng.permutation(len(cycles))
    out = list(head)
    for i in order:
        out.extend(cycles[int(i)])
    out.extend(tail)
    return tuple(out)


def block_sums(iv, k):
    """Sums of non-overlapping blocks of k consecutive intervals."""
    return [sum(iv[i:i + k]) for i in range(0, len(iv) - k + 1, k)]


def mean_var(xs):
    """(mean, unbiased variance); None where undefined."""
    n = len(xs)
    if n == 0:
        return None, None
    m = sum(xs) / float(n)
    if n < 2:
        return m, None
    return m, sum((x - m) ** 2 for x in xs) / float(n - 1)


def interval_summary(per_bout):
    """per_bout: list of interval lists (one per bout). s2[k] = variance of sums of k
    consecutive intervals inside a bout, divided by k (needs MIN_BLOCKS blocks);
    xi[k] = L^3 / (4 pi^2 s2[k])."""
    all_iv = [x for iv in per_bout for x in iv]
    L, _ = mean_var(all_iv)
    out = {"n_intervals": len(all_iv), "L": L, "s2": {}, "xi": {}, "n_blocks": {}}
    for k in K_BLOCKS:
        sums = [s for iv in per_bout for s in block_sums(iv, k)]
        _, v = mean_var(sums)
        ok = v is not None and len(sums) >= MIN_BLOCKS and L is not None
        s2k = (v / float(k)) if ok else None
        out["n_blocks"][str(k)] = len(sums)
        out["s2"][str(k)] = s2k
        out["xi"][str(k)] = xi_formula(L, s2k) if s2k is not None else None
    return out


def label_stats(bouts, a):
    per_bout = [bout_intervals(b, a) for b in bouts]
    s = interval_summary(per_bout)
    s["label"] = a
    s["bout_share"] = (sum(1 for b in bouts if a in b) / float(len(bouts))) if bouts else 0.0
    return s, per_bout


def choose_anchors(stats):
    """Eligible: at least MIN_INTERVALS intervals, present in at least MIN_BOUT_SHARE of the
    bouts, xi[1] defined. clock = eligible label with the largest xi[1] (ties: more intervals,
    then the smaller label); fine = eligible label with the most intervals. Both use only
    the multiset of intervals inside bouts, which the cycle shuffle leaves unchanged."""
    elig = [s for s in stats
            if s["n_intervals"] >= MIN_INTERVALS and s["bout_share"] >= MIN_BOUT_SHARE
            and s["xi"].get("1") is not None]
    if not elig:
        return None, None, []
    clock = max(elig, key=lambda s: (s["xi"]["1"], s["n_intervals"], -s["label"]))
    fine = max(elig, key=lambda s: (s["n_intervals"], -s["label"]))
    return clock["label"], fine["label"], [s["label"] for s in elig]


def primary_xi(s):
    """xi from blocks of 4 intervals; falls back to 2, then 1."""
    for k in K_ORDER:
        v = s["xi"].get(str(k))
        if v is not None:
            return v, k
    return None, None


def classify(xi):
    if xi is None:
        return "NO_ESTIMATE"
    if xi >= XI_FOOLED:
        return "IN_WINDOW"
    if xi <= XI_QUIET:
        return "TOO_FAST"
    return "MARGINAL"


def clock_headline(classes):
    """classes of the birds that have an anchor."""
    n = len(classes)
    if n < 3:
        return "UNRESOLVED"
    need = int(math.ceil(0.75 * n))
    if sum(1 for c in classes if c == "IN_WINDOW") >= need:
        return "CLOCK_IN_WINDOW"
    if sum(1 for c in classes if c == "TOO_FAST") >= need:
        return "CLOCK_TOO_FAST"
    return "CLOCK_MIXED"


def empirical_pmf(per_bout):
    counts = {}
    n = 0
    for iv in per_bout:
        for x in iv:
            counts[x] = counts.get(x, 0) + 1
            n += 1
    return {k: v / float(n) for k, v in counts.items()} if n else {}


def bootstrap_xi(rng, per_bout, n_boot=N_BOOT):
    """95% interval of the primary xi, resampling bouts with replacement (needs numpy)."""
    n = len(per_bout)
    vals = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        v, _ = primary_xi(interval_summary([per_bout[int(i)] for i in idx]))
        if v is not None:
            vals.append(v)
    if len(vals) < 20:
        return None
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def measure_bird(bouts, rng=None, n_boot=N_BOOT):
    labels = sorted({w for b in bouts for w in b})
    stats, ivs = [], {}
    for a in labels:
        s, pb = label_stats(bouts, a)
        stats.append(s)
        ivs[a] = pb
    clock, fine, elig = choose_anchors(stats)
    out = {"n_bouts": len(bouts), "n_syllables": sum(len(b) for b in bouts),
           "n_labels": len(labels), "labels": stats, "eligible": elig,
           "clock": clock, "fine": fine, "clock_xi": None, "clock_k": None,
           "clock_class": "NO_ANCHOR", "clock_L": None, "clock_cv": None,
           "clock_xi_root": None, "clock_xi_ci95": None,
           "fine_xi": None, "fine_k": None, "fine_L": None}
    if clock is None:
        return out
    cs = [s for s in stats if s["label"] == clock][0]
    xi, k = primary_xi(cs)
    out["clock_xi"], out["clock_k"], out["clock_class"] = xi, k, classify(xi)
    out["clock_L"] = cs["L"]
    s2 = cs["s2"].get(str(k)) if k is not None else None
    if s2 is not None and cs["L"]:
        out["clock_cv"] = math.sqrt(s2) / cs["L"]
    pmf = empirical_pmf(ivs[clock])
    u = renewal_root(pmf) if pmf else None
    out["clock_xi_root"] = (1.0 / (2.0 * u.real)) if u is not None else None
    if rng is not None:
        out["clock_xi_ci95"] = bootstrap_xi(rng, ivs[clock], n_boot)
    fs = [s for s in stats if s["label"] == fine][0]
    out["fine_xi"], out["fine_k"] = primary_xi(fs)
    out["fine_L"] = fs["L"]
    return out


def bird_bouts(cdays, bird):
    return [bt for x in cdays if x[0] == bird for bt in x[2]]


def measure(cdays, rng=None, n_boot=N_BOOT):
    birds = sorted({x[0] for x in cdays})
    per = {}
    for b in birds:
        per[b] = measure_bird(bird_bouts(cdays, b), rng, n_boot)
    classes = [per[b]["clock_class"] for b in birds if per[b]["clock"] is not None]
    return {"birds": per, "classes": classes, "headline": clock_headline(classes),
            "xi_fooled": XI_FOOLED, "xi_quiet": XI_QUIET}


# ---------------------------------------------------------------- grading (stdlib)

def final_grade(raw2d, calibrated):
    """An EXCEEDS_RENEWAL reading only counts if the self-check was calibrated."""
    if raw2d == "EXCEEDS_RENEWAL" and not calibrated:
        return "UNRESOLVED_UNCALIBRATED"
    return raw2d


def selfcheck_verdict(summary, n_worlds):
    """summary[kind]['exceeds'] = number of worlds graded EXCEEDS_RENEWAL."""
    if n_worlds != SC_WORLDS:
        cal = None
    else:
        cal = bool(summary["S0"]["exceeds"] <= SC_MAX_FALSE
                   and summary["S0b"]["exceeds"] <= SC_MAX_FALSE)
    return {"calibrated": cal, "false_exceeds_S0": summary["S0"]["exceeds"],
            "false_exceeds_S0b": summary["S0b"]["exceeds"],
            "power_S1": summary["S1"]["exceeds"]}


def outcomes(theory, meas, real, selfcheck):
    """Registered forecasts F1-F11 from the four result files."""
    pooled = real["pooled_clock"]
    bird_raw = [v["test"]["raw2d"] for v in real["birds"].values() if v.get("test")]
    classes = [v["clock_class"] for v in meas["birds"].values()]
    return {
        "F1": bool(theory["outcomes"]["F1"]),
        "F2": bool(theory["outcomes"]["F2"]),
        "F3": meas["headline"] == "CLOCK_TOO_FAST",
        "F4": meas["headline"] == "CLOCK_IN_WINDOW",
        "F5": any(c == "IN_WINDOW" for c in classes),
        "F6": (pooled.get("fire_rate") or 0.0) >= 0.5,
        "F7": pooled["raw2d"] == "RENEWAL_SUFFICES",
        "F8": pooled["raw2d"] == "EXCEEDS_RENEWAL",
        "F9": selfcheck["verdict"]["calibrated"] is True,
        "F10": selfcheck["summary"]["S1"]["exceeds"] >= 6,
        "F11": sum(1 for g in bird_raw if g == pooled["raw2d"]) >= 3,
    }


def brier(out, forecasts=FORECASTS):
    return sum((p - (1.0 if out[q] else 0.0)) ** 2 for q, p in forecasts) / len(forecasts)


def clean(o):
    """JSON-safe copy: numpy scalars to Python, non-finite floats to None."""
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, bool):
        return o
    if np is not None:
        if isinstance(o, np.ndarray):
            return [clean(v) for v in o.tolist()]
        if isinstance(o, np.bool_):
            return bool(o)
        if isinstance(o, np.integer):
            return int(o)
        if isinstance(o, np.floating):
            o = float(o)
    if isinstance(o, float):
        return o if math.isfinite(o) else None
    return o


def dump(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(clean(obj), fh, indent=1)
    os.replace(tmp, path)


# ---------------------------------------------------------------- numpy parts

def deps():
    for d in PIN_DIRS:
        if os.path.isdir(d) and d not in sys.path:
            sys.path.insert(0, d)
    import mi_decay
    import bf_stage4
    return mi_decay, bf_stage4


def transition_matrix(f):
    h, _ = hazards(f)
    M = len(h)
    P = np.zeros((M, M))
    for p in range(M):
        P[p, 0] += h[p]
        if p + 1 < M:
            P[p, p + 1] += 1.0 - h[p]
    return P


def gate_t1(rows):
    """Code gate T1: in every F1 cell the second-largest eigenvalue modulus of the chain's
    transition matrix (numpy) equals exp(-Re u) of the Newton root to 1e-6."""
    worst, bad = 0.0, []
    for key, r in rows.items():
        if not r["in_f1"]:
            continue
        if r["root"] is None:
            bad.append(key)
            continue
        f = disc_normal(r["L"], r["cv_nominal"] * r["L"])
        mods = np.sort(np.abs(np.linalg.eigvals(transition_matrix(f))))[::-1]
        diff = abs(float(mods[1]) - math.exp(-r["root"][0]))
        worst = max(worst, diff)
        if diff > 1e-6:
            bad.append(key)
    return {"T1_pass": not bad, "worst_abs_diff": worst, "bad": bad}


SYN_T = 8        # template syllables 0..7
SYN_INTRO = 8    # intro note
SYN_WIDTH = 10   # symbols per synthetic bird


def slip_rendition(rng, p_drop=0.05, p_double=0.10):
    """One rendition of the template 0..7; each syllable independently dropped or doubled."""
    out = []
    for p in range(SYN_T):
        r = rng.random()
        if r < p_drop:
            continue
        out.append(p)
        if r > 1.0 - p_double:
            out.append(p)
    return out


def make_variants(rng, n_var=3):
    """Song variants: syllable 0, then 5-9 syllables from 1..7 with no immediate repeat."""
    vs = []
    for _ in range(n_var):
        body, prev = [], 0
        for _ in range(int(rng.integers(5, 10))):
            w = int(rng.integers(1, SYN_T))
            while w == prev:
                w = int(rng.integers(1, SYN_T))
            body.append(w)
            prev = w
        vs.append([0] + body)
    return vs


def synth_world(rng, kind, n_birds=4, n_days=3, bouts_per_day=50, md=None):
    """S0: one template with independent slips (cycles exchangeable for every anchor).
    S0b: whole variants drawn independently (exchangeable only when cut at syllable 0).
    S1: variants ordered by a recursive Lin-Tegmark tree inside each bout (hierarchy across
    renditions; needs md = mi_decay). Returns [(bird, day, [bout, ...]), ...]."""
    out = []
    for b in range(n_birds):
        variants = make_variants(rng) if kind in ("S0b", "S1") else None
        tree = md.balanced_matrix(rng, 3) if kind == "S1" else None
        for d in range(n_days):
            bouts = []
            for _ in range(bouts_per_day):
                bt = [SYN_INTRO] * int(rng.integers(2, 6))
                if kind == "S0":
                    for _ in range(5 + int(rng.poisson(6))):
                        bt.extend(slip_rendition(rng))
                elif kind == "S0b":
                    for _ in range(5 + int(rng.poisson(6))):
                        bt.extend(variants[int(rng.choice(3, p=[0.5, 0.3, 0.2]))])
                elif kind == "S1":
                    for v in md.lin_tegmark_sequence(rng, tree, 4):
                        bt.extend(variants[int(v)])
                else:
                    raise ValueError(kind)
                bouts.append(tuple(int(w) + SYN_WIDTH * b for w in bt))
            out.append(("b%d" % b, "d%d" % d, bouts))
    return out


def cycle_shuffle(rng, cdays, anchors):
    out = []
    for b, d, bouts in cdays:
        a = anchors.get(b)
        if a is None:
            out.append((b, d, [tuple(bt) for bt in bouts]))
        else:
            out.append((b, d, [shuffle_bout(rng, bt, a) for bt in bouts]))
    return out


def null_test(bf4, cdays, anchors, rng, n_surr, tag=""):
    """Composite verdict on the real sequences and on n_surr cycle-shuffled copies; graded
    with the registered stage-2/4 rule (bf_stage4.grade_null)."""
    t0 = time.time()
    sig, fit = bf4.curve_and_fit(bf4.day_sequences(cdays), rng)
    real_gap = bf4._gap(fit)
    fires, gaps = [], []
    for _ in range(n_surr):
        _, f = bf4.curve_and_fit(bf4.day_sequences(cycle_shuffle(rng, cdays, anchors)), rng)
        fires.append(bool(f.get("fire_strong")))
        gaps.append(bf4._gap(f))
    g = bf4.grade_null(real_gap, fires, gaps)
    g["raw2d"] = GRADE_MAP.get(g["grade"], "UNRESOLVED")
    g["real_fire_strong"] = bool(fit.get("fire_strong"))
    g["real_best"] = fit.get("best")
    g["real_w"] = fit.get("w")
    g["null_fires"] = int(sum(fires))
    g["null_gaps"] = gaps
    g["sig"] = [float(v) for v in sig]
    g["anchors"] = dict(anchors)
    g["seconds"] = time.time() - t0
    print("%s raw %s real_gap %s null_fire %s p %s (%.0fs)" % (
        tag, g["raw2d"], g.get("real_gap"), g.get("fire_rate"), g.get("p_upper"), g["seconds"]),
        flush=True)
    return g


def gate_ok(out_dir):
    p = os.path.join(out_dir, "gate2d.json")
    try:
        with open(p) as fh:
            return bool(json.load(fh).get("pass"))
    except (OSError, ValueError):
        return False


def run_theory(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    res = part_t()
    res["gate"] = gate_t1(res["rows"]) if np is not None else {"T1_pass": None}
    res["status"] = "OK" if res["gate"]["T1_pass"] else "GATE_STOP"
    dump(os.path.join(out_dir, "theory2d.json"), res)
    print("THEORY2D", res["status"], json.dumps(res["outcomes"]), json.dumps(clean(res["gate"])),
          flush=True)
    return 0


def run_selfcheck(out_dir, n_worlds, n_surr, seed):
    md, bf4 = deps()
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "selfcheck2d.json")
    rows = []
    kinds = ("S0", "S0b", "S1")
    for wi, kind in enumerate(kinds):
        for w in range(n_worlds):
            rng = np.random.default_rng([seed, 7, wi, w])
            cdays = synth_world(rng, kind, md=md)
            birds = sorted({x[0] for x in cdays})
            anchors, xis, n_true = {}, [], 0
            for bi, b in enumerate(birds):
                m = measure_bird(bird_bouts(cdays, b))
                anchors[b] = m["clock"]
                xis.append(m["clock_xi"])
                n_true += int(m["clock"] == SYN_WIDTH * bi)
            t = null_test(bf4, cdays, anchors, rng, n_surr, tag="%s#%d" % (kind, w))
            rows.append({"world": kind, "i": w, "raw2d": t["raw2d"], "real_gap": t.get("real_gap"),
                         "gap_p95": t.get("gap_p95"), "p_upper": t.get("p_upper"),
                         "null_fire_rate": t.get("fire_rate"),
                         "real_fire_strong": t["real_fire_strong"],
                         "anchors": anchors, "anchors_at_syllable0": n_true, "clock_xi": xis,
                         "n_syllables": int(sum(len(bt) for x in cdays for bt in x[2]))})
            dump(path, {"complete": False, "rows": rows})
    summary = {}
    for kind in kinds:
        rs = [r for r in rows if r["world"] == kind]
        summary[kind] = {
            "worlds": len(rs),
            "exceeds": sum(1 for r in rs if r["raw2d"] == "EXCEEDS_RENEWAL"),
            "suffices": sum(1 for r in rs if r["raw2d"] == "RENEWAL_SUFFICES"),
            "unresolved": sum(1 for r in rs if r["raw2d"] == "UNRESOLVED"),
            "real_fires": sum(1 for r in rs if r["real_fire_strong"])}
    out = {"complete": True, "seed": seed, "n_worlds": n_worlds, "n_surr": n_surr,
           "summary": summary, "verdict": selfcheck_verdict(summary, n_worlds), "rows": rows}
    dump(path, out)
    print("SELFCHECK2D", json.dumps(summary), json.dumps(out["verdict"]), flush=True)
    return 0


def run_real(data_dir, out_dir, n_surr, seed):
    md, bf4 = deps()
    os.makedirs(out_dir, exist_ok=True)
    per_tar, md5_ok, fetch = bf4.fetch_all(data_dir)
    days, rep = bf4.build_days(per_tar)
    cdays, n_sym = bf4.encode_days(days)
    desc = bf4.describe(cdays)
    fails = bf4.loader_gate(md5_ok, len(per_tar), rep, desc)
    for k, v in STAGE4_CORPUS.items():
        if desc.get(k) != v:
            fails.append("corpus differs from stage 4: %s %s != %s" % (k, desc.get(k), v))
    dump(os.path.join(out_dir, "load_report2d.json"),
         {"fetch": fetch, "parse": rep, "describe": desc, "n_symbols": n_sym,
          "gate_failures": fails, "loader_ok": not fails})
    if fails:
        print("LOADER STOP", fails, flush=True)
        return 2
    meas = measure(cdays, np.random.default_rng([seed, 1]))
    dump(os.path.join(out_dir, "measure2d.json"), meas)
    print("MEASURE2D", meas["headline"], json.dumps(clean(
        {b: [v["clock"], v["clock_L"], v["clock_xi"], v["clock_class"]]
         for b, v in meas["birds"].items()})), flush=True)
    birds = sorted(meas["birds"])
    clock = {b: meas["birds"][b]["clock"] for b in birds}
    fine = {b: meas["birds"][b]["fine"] for b in birds}
    path = os.path.join(out_dir, "stage2d_results.json")
    res = {"stage": "2D", "amendment": "AMENDMENT-2D-CLOCK-AND-CYCLES.md", "seed": seed,
           "n_surr": n_surr, "describe": desc, "headline_clock": meas["headline"],
           "pooled_clock": None, "pooled_fine": None, "birds": {}, "complete": False}
    res["pooled_clock"] = null_test(bf4, cdays, clock, np.random.default_rng([seed, 2]),
                                    n_surr, tag="POOLED clock")
    dump(path, res)
    if fine != clock:
        res["pooled_fine"] = null_test(bf4, cdays, fine, np.random.default_rng([seed, 3]),
                                       n_surr, tag="POOLED fine")
        dump(path, res)
    for bi, b in enumerate(birds):
        sub = [x for x in cdays if x[0] == b]
        rec = {"clock": clock[b], "test": None}
        if clock[b] is not None:
            rec["test"] = null_test(bf4, sub, {b: clock[b]},
                                    np.random.default_rng([seed, 4, bi]), n_surr,
                                    tag="BIRD %s" % b)
        res["birds"][b] = rec
        dump(path, res)
    res["complete"] = True
    dump(path, res)
    print("STAGE2D clock %s pooled %s birds %s" % (
        meas["headline"], res["pooled_clock"]["raw2d"],
        json.dumps({b: (r["test"]["raw2d"] if r["test"] else None)
                    for b, r in res["birds"].items()})), flush=True)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("theory")
    t.add_argument("--out-dir", required=True)
    s = sub.add_parser("selfcheck")
    s.add_argument("--out-dir", required=True)
    s.add_argument("--worlds", type=int, default=SC_WORLDS)
    s.add_argument("--surr", type=int, default=SC_SURR)
    s.add_argument("--seed", type=int, default=SEED)
    r = sub.add_parser("real")
    r.add_argument("--data-dir", required=True)
    r.add_argument("--out-dir", required=True)
    r.add_argument("--surr", type=int, default=N_SURR)
    r.add_argument("--seed", type=int, default=SEED)
    a = ap.parse_args(argv)
    if not gate_ok(a.out_dir):
        print("STAGE2D GATE_STOP: gate2d.json missing or not passed in", a.out_dir, flush=True)
        return 3
    if a.cmd == "theory":
        return run_theory(a.out_dir)
    if a.cmd == "selfcheck":
        return run_selfcheck(a.out_dir, a.worlds, a.surr, a.seed)
    return run_real(a.data_dir, a.out_dir, a.surr, a.seed)


if __name__ == "__main__":
    sys.exit(main())
