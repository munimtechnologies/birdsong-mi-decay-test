# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Mutual information between sequence elements d apart, as in Sainburg, Theilman, Thielk and
Gentner (2019, Nature Communications 10:3636; public code: github.com/timsainb/
ParallelsBirdsongLanguagePaper, parallelspaper/information_theory.py):

  * MI(d) = H(a) + H(b) - H(a, b) over all pairs d apart inside each sequence, pooled,
  * entropies by S = log2(N) - (1/N) sum_i N_i psi(N_i) (their mix of log2 and natural-log digamma
    is kept; the constant it adds cancels in MI(d) - baseline(d), which is then in nats),
  * baseline: the same MI after permuting every sequence, a new permutation for each distance.

Pure standard library; a numpy path is used when numpy is installed and backend allows it.
"""
import math
import random
from collections import Counter

EULER_GAMMA = 0.5772156649015329


def digamma(x):
    """Digamma of a positive number (recurrence up to 6, then the asymptotic series)."""
    x = float(x)
    if not x > 0:
        raise ValueError("digamma needs x > 0")
    r = 0.0
    while x < 6.0:
        r -= 1.0 / x
        x += 1.0
    inv2 = 1.0 / (x * x)
    return (r + math.log(x) - 0.5 / x
            - inv2 * (1.0 / 12 - inv2 * (1.0 / 120 - inv2 * (1.0 / 252
                                                             - inv2 * (1.0 / 240 - inv2 / 132)))))


_CPSI = {}


def _c_psi(c):
    v = _CPSI.get(c)
    if v is None:
        v = c * digamma(c)
        if len(_CPSI) < 1000000:
            _CPSI[c] = v
    return v


def entropy_counts(counts):
    """Sainburg et al.'s estimator: log2(N) - (1/N) sum N_i psi(N_i), positive counts only."""
    cs = [int(c) for c in counts if c > 0]
    n = sum(cs)
    if n <= 0:
        return float("nan")
    return math.log2(n) - sum(_c_psi(c) for c in cs) / n


def encode(seqs):
    """Map arbitrary hashable tokens to 0..K-1 in order of first appearance.
    Returns (list of int lists without empty sequences, list of symbols)."""
    index, symbols, out = {}, [], []
    for s in seqs:
        row = []
        for tok in s:
            i = index.get(tok)
            if i is None:
                i = index[tok] = len(symbols)
                symbols.append(tok)
            row.append(i)
        if row:
            out.append(row)
    return out, symbols


def mi_at(seqs, d):
    """Estimated MI between elements d apart, pairs pooled over sequences longer than d."""
    ca, cb, cab = Counter(), Counter(), Counter()
    seen = False
    for s in seqs:
        n = len(s)
        if n <= d:
            continue
        seen = True
        a = s[d:]
        b = s[:n - d]
        ca.update(a)
        cb.update(b)
        cab.update(zip(a, b))
    if not seen:
        return float("nan")
    return entropy_counts(ca.values()) + entropy_counts(cb.values()) - entropy_counts(cab.values())


def _have_numpy():
    try:
        import numpy  # noqa: F401
        return True
    except Exception:  # noqa: BLE001
        return False


def _mi_curve_numpy(seqs, distances, seed, n_shuff):
    import numpy as np
    arrs = [np.asarray(s, dtype=np.int64) for s in seqs if len(s) > 0]
    k = int(max(int(a.max()) for a in arrs)) + 1
    rng = np.random.default_rng(seed)

    def ent(x):
        c = np.unique(x, return_counts=True)[1]
        n = int(c.sum())
        return math.log2(n) - sum(_c_psi(int(v)) for v in c) / n

    def mi(parts, d):
        a_parts = [s[d:] for s in parts if len(s) > d]
        if not a_parts:
            return float("nan")
        b_parts = [s[:-d] for s in parts if len(s) > d]
        a = np.concatenate(a_parts)
        b = np.concatenate(b_parts)
        return ent(a) + ent(b) - ent(a * k + b)

    mis = [mi(arrs, int(d)) for d in distances]
    base = [0.0] * len(mis)
    for _ in range(n_shuff):
        for i, d in enumerate(distances):
            base[i] += mi([rng.permutation(s) for s in arrs], int(d))
    return mis, [b / n_shuff for b in base]


def mi_curve(seqs, distances=range(1, 101), seed=0, n_shuff=1, backend="auto"):
    """(MI(d), shuffled baseline(d)) for each distance. seqs: lists of ints (see encode).
    backend: "auto" (numpy if installed), "numpy" or "stdlib". The two backends give the same
    MI(d); their baselines use different random permutations."""
    distances = [int(d) for d in distances]
    seqs = [list(s) for s in seqs if len(s) > 0]
    if not seqs:
        raise ValueError("no non-empty sequences")
    if backend == "numpy" or (backend == "auto" and _have_numpy()):
        return _mi_curve_numpy(seqs, distances, seed, n_shuff)
    rng = random.Random(seed)
    mis = [mi_at(seqs, d) for d in distances]
    base = [0.0] * len(distances)
    for _ in range(n_shuff):
        for i, d in enumerate(distances):
            perm = []
            for s in seqs:
                p = list(s)
                rng.shuffle(p)
                perm.append(p)
            base[i] += mi_at(perm, d)
    return mis, [b / n_shuff for b in base]


def sig_curve(seqs, distances=range(1, 101), seed=0, n_shuff=1, backend="auto"):
    """MI(d) minus the shuffled baseline (nats), one value per distance."""
    mis, base = mi_curve(seqs, distances, seed, n_shuff, backend)
    return [m - b for m, b in zip(mis, base)]
