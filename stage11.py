# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Stage 11 of birdsong-mi-decay-test (AMENDMENT-11-SIZE-CALIBRATION.md): does the published
composite MI-decay "hierarchy" verdict (Sainburg et al. 2019) fire more often on finite-state
chains when the corpus is larger?

Simulated worlds only (no data). Four kinds of world, four corpus sizes (30, 90, 300 and 900
sequences per world), the pinned stage-1 fitting code (mi_decay.py: fit_curve, the entropy
estimator and the world generators). MI is computed with numpy.bincount instead of numpy.unique;
the counts are the same, and test_stage11.py checks the MI against mi_decay.mi_at to 1e-9.

Usage:
  python stage11.py run --out-dir /out [--seed 20261201]
  python stage11.py grade --out-dir /out
Pure helpers (grading, Brier, medians) need only the standard library.
"""
import argparse
import hashlib
import json
import math
import os
import platform
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

KINDS = ("M2_two_state", "W0_plain_markov", "W1_two_timescale_markov", "W5_recursive_hierarchy")
FINITE = ("M2_two_state", "W0_plain_markov", "W1_two_timescale_markov")
PRIMARY = ("M2_two_state", "W0_plain_markov")
SIZES = (30, 90, 300, 900)
WORLDS = {30: 20, 90: 20, 300: 20, 900: 10}
SEQ_LEN = 4000
LT_DEPTH = 12
STAY_M2 = 0.9
SEED = 20261201
HALF = 0.5
SAFE = 0.10
SHOW = (1, 2, 5, 10, 20, 50, 100)
ROWS_FILE = "stage11_worlds.jsonl"
GRADE_FILE = "stage11_grade.json"

FORECASTS = [
    ("F1", "headline SIZE_INFLATES_FALSE_ALARMS", 0.35),
    ("F2", "headline SIZE_STABLE", 0.35),
    ("F3", "W0 strong fire rate at the largest graded size >= 0.5", 0.30),
    ("F4", "M2 strong fire rate at the largest graded size >= 0.5", 0.20),
    ("F5", "W1 strong fire rate at the largest graded size >= 0.5", 0.45),
    ("F6", "W5 strong fire rate at the largest graded size >= 0.5", 0.20),
    ("F7", "W5 power law best in >= 50% of worlds at the largest graded size", 0.65),
    ("F8", "W0 median gap at the largest graded size > W0 median gap at 30 sequences", 0.65),
    ("F9", "W0 strong fire rate at 30 sequences <= 0.15 (stage 1 had 3 of 50)", 0.85),
    ("F10", "M2 median gap at the largest graded size > M2 median gap at 30 sequences", 0.50),
]


# ----------------------------------------------------------------------------- pure helpers

def median(vals):
    v = sorted(float(x) for x in vals if x is not None and math.isfinite(float(x)))
    if not v:
        return None
    n = len(v)
    return v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2])


def tally(rows, key):
    """kind -> str(n_seq) -> (hits, worlds) for a boolean row key."""
    out = {}
    for r in rows:
        k, s = r["kind"], str(int(r["n_seq"]))
        h, n = out.setdefault(k, {}).get(s, (0, 0))
        out[k][s] = (h + int(bool(r.get(key))), n + 1)
    return out


def rates(tal):
    return {k: {s: (h / n if n else None) for s, (h, n) in v.items()} for k, v in tal.items()}


def best_is(rows, model):
    """kind -> str(n_seq) -> share of worlds whose lowest-AICc model is `model`."""
    marked = [dict(r, _hit=(r.get("best") == model)) for r in rows]
    return rates(tally(marked, "_hit"))


def median_gaps(rows):
    acc = {}
    for r in rows:
        acc.setdefault(r["kind"], {}).setdefault(str(int(r["n_seq"])), []).append(r.get("gap"))
    return {k: {s: median(v) for s, v in d.items()} for k, d in acc.items()}


def largest_complete(tal, kinds=KINDS, sizes=SIZES, worlds=WORLDS):
    """Largest size at which every kind in `kinds` has all its registered worlds, or None."""
    best = None
    for s in sizes:
        if all(tal.get(k, {}).get(str(s), (0, 0))[1] >= worlds[s] for k in kinds):
            best = s
    return best


def classify(rate_by_size, large, small=SIZES[0]):
    """INFLATES / STABLE / MIXED for one kind, from rates at the sizes up to `large`."""
    used = [s for s in SIZES if s <= large]
    vals = [rate_by_size.get(str(s)) for s in used]
    if any(v is None for v in vals):
        return "INCOMPLETE"
    r_small, r_large = rate_by_size[str(small)], rate_by_size[str(large)]
    if r_large >= HALF and r_large > r_small:
        return "INFLATES"
    if all(v <= SAFE for v in vals):
        return "STABLE"
    return "MIXED"


def headline(rate_tab, large):
    if large is None or large < 300:
        return "INCOMPLETE", {}
    cls = {k: classify(rate_tab.get(k, {}), large) for k in KINDS}
    prim = [cls[k] for k in PRIMARY]
    if "INCOMPLETE" in prim:
        return "INCOMPLETE", cls
    if "INFLATES" in prim:
        return "SIZE_INFLATES_FALSE_ALARMS", cls
    if all(c == "STABLE" for c in prim):
        return "SIZE_STABLE", cls
    return "MIXED", cls


def critical_size(rate_by_size, large):
    for s in SIZES:
        if s > large:
            break
        v = rate_by_size.get(str(s))
        if v is not None and v >= HALF:
            return s
    return None


def brier(pairs):
    pairs = [(p, o) for p, o in pairs if o is not None]
    if not pairs:
        return None
    return sum((p - (1.0 if o else 0.0)) ** 2 for p, o in pairs) / len(pairs)


def outcomes(head, strong, pl_best, gaps, large):
    L, S = str(large), str(SIZES[0])

    def ge(tab, k):
        v = tab.get(k, {}).get(L)
        return None if v is None else v >= HALF

    def gap_up(k):
        a, b = gaps.get(k, {}).get(L), gaps.get(k, {}).get(S)
        return None if a is None or b is None else a > b

    w0s = strong.get("W0_plain_markov", {}).get(S)
    return {
        "F1": head == "SIZE_INFLATES_FALSE_ALARMS",
        "F2": head == "SIZE_STABLE",
        "F3": ge(strong, "W0_plain_markov"),
        "F4": ge(strong, "M2_two_state"),
        "F5": ge(strong, "W1_two_timescale_markov"),
        "F6": ge(strong, "W5_recursive_hierarchy"),
        "F7": ge(pl_best, "W5_recursive_hierarchy"),
        "F8": gap_up("W0_plain_markov"),
        "F9": None if w0s is None else w0s <= 0.15,
        "F10": gap_up("M2_two_state"),
    }


def grade_rows(rows):
    strong_t = tally(rows, "fire_strong")
    best_t = tally(rows, "fire_best")
    strong = rates(strong_t)
    large = largest_complete(strong_t)
    head, cls = headline(strong, large)
    pl_best = best_is(rows, "powerlaw")
    gaps = median_gaps(rows)
    out = {"headline": head, "largest_complete_size": large, "per_kind_class": cls,
           "strong_counts": {k: {s: list(v) for s, v in d.items()} for k, d in strong_t.items()},
           "best_counts": {k: {s: list(v) for s, v in d.items()} for k, d in best_t.items()},
           "strong_rates": strong, "best_rates": rates(best_t), "powerlaw_best_rates": pl_best,
           "median_gap": gaps}
    if large is not None:
        out["critical_size"] = {k: critical_size(strong.get(k, {}), large) for k in KINDS}
        oc = outcomes(head, strong, pl_best, gaps, large)
        out["forecasts"] = [{"id": i, "statement": t, "p": p, "outcome": oc[i]}
                            for i, t, p in FORECASTS]
        out["brier"] = brier([(p, oc[i]) for i, _, p in FORECASTS])
        out["brier_n"] = sum(1 for i, _, _ in FORECASTS if oc[i] is not None)
    return out


def read_rows(out_dir):
    path = os.path.join(out_dir, ROWS_FILE)
    rows = []
    if os.path.exists(path):
        with open(path) as fh:
            for line in fh:
                line = line.strip()
                if line:
                    rows.append(json.loads(line))
    return rows


# ----------------------------------------------------------------------------- numpy parts

def m2_sequences(rng, n_seq, length, stay=STAY_M2):
    """Two-state symmetric Markov chain: keep the state with probability `stay`."""
    import numpy as np
    flips = rng.random((n_seq, length)) >= stay
    flips[:, 0] = False
    start = rng.integers(0, 2, size=(n_seq, 1))
    return ((np.cumsum(flips, axis=1) + start) % 2).astype(np.int64)


def make_world(kind, rng, n_seq, md):
    import numpy as np
    if kind == "M2_two_state":
        return m2_sequences(rng, n_seq, SEQ_LEN)
    if kind == "W0_plain_markov":
        P = md.balanced_matrix(rng, 12)
        return np.stack([md.simulate_chain(rng, P, SEQ_LEN) for _ in range(n_seq)])
    if kind == "W1_two_timescale_markov":
        P = md.group_chain(rng, 3, 4, 0.9)
        return np.stack([md.simulate_chain(rng, P, SEQ_LEN) for _ in range(n_seq)])
    if kind == "W5_recursive_hierarchy":
        M = md.balanced_matrix(rng, 5)
        return np.stack([md.lin_tegmark_sequence(rng, M, LT_DEPTH) for _ in range(n_seq)])
    raise ValueError(kind)


def mi_pairs(S, d, K, est):
    """MI between elements d apart, pairs pooled over the rows of S (same pairs and codes as
    mi_decay.mi_at: a = later element, b = earlier element, joint code a*K+b)."""
    import numpy as np
    a = S[:, d:].ravel()
    b = S[:, :-d].ravel()
    ca = np.bincount(a, minlength=K)
    cb = np.bincount(b, minlength=K)
    cab = np.bincount(a * K + b, minlength=K * K)
    return est(ca) + est(cb) - est(cab)


def curve(S, rng, est, distances):
    """MI and a shuffled baseline (a new within-sequence permutation per distance)."""
    import numpy as np
    K = int(S.max()) + 1
    mi = np.array([mi_pairs(S, int(d), K, est) for d in distances])
    base = np.array([mi_pairs(rng.permuted(S, axis=1), int(d), K, est) for d in distances])
    return mi, base


def file_sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read().replace(b"\r\n", b"\n")).hexdigest()


def run(out_dir, seed):
    import numpy as np
    import scipy
    import mi_decay as md
    os.makedirs(out_dir, exist_ok=True)
    meta = {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
            "seed": seed, "sizes": list(SIZES), "worlds": {str(k): v for k, v in WORLDS.items()},
            "seq_len": SEQ_LEN, "lt_depth": LT_DEPTH, "stay_m2": STAY_M2,
            "mi_decay_sha256": file_sha256(md.__file__),
            "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with open(os.path.join(out_dir, "stage11_meta.json"), "w") as fh:
        json.dump(meta, fh, indent=1)
    print(json.dumps(meta), flush=True)
    done = {(r["kind"], int(r["n_seq"]), int(r["world"])) for r in read_rows(out_dir)}
    dist = md.DISTANCES
    t0 = time.time()
    with open(os.path.join(out_dir, ROWS_FILE), "a") as fh:
        for si, n_seq in enumerate(SIZES):
            for ki, kind in enumerate(KINDS):
                for w in range(WORLDS[n_seq]):
                    if (kind, n_seq, w) in done:
                        continue
                    t1 = time.time()
                    rng = np.random.default_rng([seed, ki, si, w])
                    S = make_world(kind, rng, n_seq, md)
                    mi, base = curve(S, rng, md.est_entropy_counts, dist)
                    sig = mi - base
                    fit = md.fit_curve(dist, sig)
                    row = {"kind": kind, "n_seq": n_seq, "world": w, "n_symbols": int(S.size),
                           "alphabet": int(S.max()) + 1, "n_points": fit["n_points"],
                           "aicc": fit["aicc"], "w": fit["w"], "best": fit["best"],
                           "fire_best": fit["fire_best"], "fire_strong": fit["fire_strong"],
                           "gap": fit["d_aicc_exp_minus_comp"], "params": fit["params"],
                           "sig_at": {str(d): float(sig[d - 1]) for d in SHOW},
                           "sig": [float(v) for v in sig], "seconds": round(time.time() - t1, 2)}
                    fh.write(json.dumps(md.clean(row)) + "\n")
                    fh.flush()
                    print("%s n_seq=%d world=%d symbols=%d best=%s strong=%s gap=%s (%.0f s total)"
                          % (kind, n_seq, w, S.size, fit["best"], fit["fire_strong"],
                             None if fit["d_aicc_exp_minus_comp"] is None
                             else round(fit["d_aicc_exp_minus_comp"], 2), time.time() - t0),
                          flush=True)
    print("RUN_DONE %.0f s" % (time.time() - t0), flush=True)
    return 0


def grade(out_dir):
    rows = read_rows(out_dir)
    g = grade_rows(rows)
    g["n_rows"] = len(rows)
    g["graded_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(os.path.join(out_dir, GRADE_FILE), "w") as fh:
        json.dump(g, fh, indent=1)
    print(json.dumps({k: g.get(k) for k in ("headline", "largest_complete_size", "per_kind_class",
                                            "strong_counts", "critical_size", "brier")}), flush=True)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--out-dir", required=True)
    r.add_argument("--seed", type=int, default=SEED)
    g = sub.add_parser("grade")
    g.add_argument("--out-dir", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "run":
        return run(a.out_dir, a.seed)
    return grade(a.out_dir)


if __name__ == "__main__":
    sys.exit(main())
