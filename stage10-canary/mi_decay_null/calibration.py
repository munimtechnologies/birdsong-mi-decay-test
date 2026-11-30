# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Calibrate one MI-decay "hierarchy" verdict against finite-memory surrogates of the same data.

For each memory k in `orders`, n surrogate corpora are drawn from each individual's own memory-k
model (surrogates.py) and scored with exactly the same pipeline as the real data. The report gives
the observed verdict, the surrogates' fire rate, and a Monte Carlo p-value for the observed gap
(AICc exponential minus AICc composite): p = (1 + #{surrogate gap >= observed gap}) / (1 + n).
It also attaches two caveats measured in MV2's pre-registered birdsong-mi-decay-test.
"""
import math

from . import estimator, fit, surrogates

DEFAULT_ORDERS = (1, 2, 3)
DEFAULT_SURROGATES = 39
ALPHA = 0.05

REPO = "https://github.com/munimtechnologies/birdsong-mi-decay-test"
# Numbers from MV2's graded, pre-registered stages (see the repo's READING files).
SPEECH_SIZE_FIRES = ((200000, 0, 5), (500000, 1, 5), (1000000, 4, 5), (2000000, 5, 5))
LONG_MEMORY_FIRES = (207, 300)
RECURSIVE_FIRES = (4, 200)
SIZE_FLOOR = 1000000

HEADLINES = ("NO_FIT", "NO_FIRE", "EXCEEDS_TESTED_FINITE_MEMORY", "MATCHED_BY_FINITE_MEMORY")


def p_value(observed, null_values):
    """(1 + #{null >= observed}) / (1 + n); a null value of None counts as minus infinity
    (a surrogate curve that could not be fitted shows no composite signal). None if observed is
    None or there are no null values."""
    if observed is None or not null_values:
        return None
    hits = sum(1 for v in null_values if v is not None and v >= observed)
    return (1 + hits) / (1 + len(null_values))


def headline(observed, order_rows, alpha=ALPHA):
    """(headline, smallest matching memory or None)."""
    if observed.get("best") is None:
        return "NO_FIT", None
    if not observed.get("fire_strong"):
        return "NO_FIRE", None
    for row in sorted(order_rows, key=lambda r: r["order"]):
        p = row.get("p_gap")
        if p is not None and p > alpha:
            return "MATCHED_BY_FINITE_MEMORY", row["order"]
    return "EXCEEDS_TESTED_FINITE_MEMORY", None


def caveats(n_symbols, head):
    out = []
    if n_symbols < SIZE_FLOOR:
        sizes = ", ".join("%d of %d samples at %s phones" % (f, n, format(s, ","))
                          for s, f, n in SPEECH_SIZE_FIRES)
        out.append(
            "Size: this corpus has %s symbols. On read English (LibriSpeech phones) the same "
            "verdict fired in %s (MV2, birdsong-mi-decay-test stage 6B, %s), so a "
            "verdict that does not fire on a corpus this size says little about hierarchy."
            % (format(n_symbols, ","), sizes, REPO + "/blob/main/READING-STAGE6B.md"))
    if head in ("EXCEEDS_TESTED_FINITE_MEMORY", "MATCHED_BY_FINITE_MEMORY"):
        out.append(
            "Long memory: in stage 8B the verdict fired in %d of %d simulated long-memory worlds "
            "without any hierarchy and in only %d of %d recursive-grammar worlds (%s). Beating "
            "finite-memory surrogates rules out short memory, not long memory; it is not by "
            "itself evidence of hierarchy." % (LONG_MEMORY_FIRES + RECURSIVE_FIRES
                                              + (REPO + "/blob/main/READING-STAGE8B.md",)))
    return out


def calibrate(seqs, groups=None, orders=DEFAULT_ORDERS, n_surrogates=DEFAULT_SURROGATES,
              distances=range(1, 101), seed=0, alpha=ALPHA, backend="auto", progress=None):
    """seqs: list of token sequences (any hashable tokens). groups: one individual label per
    sequence (recommended), or None to fit one pooled model. Returns a JSON-ready report."""
    if n_surrogates < 1:
        raise ValueError("n_surrogates must be >= 1")
    if backend not in ("auto", "stdlib", "numpy", "scipy"):
        raise ValueError("backend must be auto, stdlib, numpy or scipy")
    if groups is not None:
        if len(groups) != len(seqs):
            raise ValueError("groups must have one entry per sequence")
        pairs = [(s, g) for s, g in zip(seqs, groups) if len(s) > 0]
        seqs = [p[0] for p in pairs]
        groups = [p[1] for p in pairs]
    enc, symbols = estimator.encode(seqs)
    if not enc:
        raise ValueError("no non-empty sequences")
    distances = [int(d) for d in distances]
    n_symbols = sum(len(s) for s in enc)
    est_backend = backend if backend in ("auto", "stdlib", "numpy") else "auto"
    fit_backend = backend if backend in ("auto", "stdlib", "scipy") else "auto"

    def run_one(s, sd):
        sig = estimator.sig_curve(s, distances, seed=sd, backend=est_backend)
        return fit.fit_curve(distances, sig, backend=fit_backend), sig

    obs, obs_sig = run_one(enc, surrogates.rng_for(seed, "observed").randrange(2 ** 32))
    if progress:
        progress("observed: best=%s fire_strong=%s gap=%s" % (obs["best"], obs["fire_strong"],
                                                              obs["gap"]))
    rows = []
    for k in orders:
        gaps, fires, dets = [], 0, []
        for i in range(n_surrogates):
            rng = surrogates.rng_for(seed, "order", k, "surrogate", i)
            sur, det = surrogates.surrogate_corpus(enc, groups, k, rng)
            dets.extend(v for v in det.values() if v is not None)
            v, _ = run_one(sur, rng.randrange(2 ** 32))
            gaps.append(v["gap"])
            fires += int(bool(v["fire_strong"]))
            if progress:
                progress("order %d surrogate %d: fire_strong=%s gap=%s" % (k, i, v["fire_strong"],
                                                                            v["gap"]))
        rows.append({"order": int(k), "n": n_surrogates, "fires": fires,
                     "fire_rate": fires / n_surrogates, "gaps": gaps,
                     "p_gap": p_value(obs["gap"], gaps),
                     "determinism_mean": (sum(dets) / len(dets)) if dets else None})
    head, k_match = headline(obs, rows, alpha)
    n_groups = 1 if groups is None else len(set(groups))
    return {
        "tool": "mi-decay-null",
        "n_symbols": n_symbols, "n_sequences": len(enc), "n_types": len(symbols),
        "n_individuals": n_groups, "per_individual": groups is not None,
        "distances": [distances[0], distances[-1]] if distances else [],
        "seed": seed, "alpha": alpha,
        "observed": {k: obs[k] for k in ("n_points", "best", "fire_best", "fire_strong", "gap",
                                         "w", "aicc", "backend")},
        "observed_sig": [None if (x is None or not math.isfinite(x)) else x for x in obs_sig],
        "orders": rows,
        "headline": head, "matched_at_order": k_match,
        "caveats": caveats(n_symbols, head),
    }


def summary_text(rep):
    o = rep["observed"]
    lines = ["mi-decay-null: %d symbols, %d sequences, %d types, %d individual(s)"
             % (rep["n_symbols"], rep["n_sequences"], rep["n_types"], rep["n_individuals"]),
             "observed verdict: best=%s fire_strong=%s gap(AICc exp - composite)=%s"
             % (o["best"], o["fire_strong"], o["gap"])]
    for r in rep["orders"]:
        lines.append("memory %d: surrogates fired %d of %d, p(gap) = %s, determinism %s"
                     % (r["order"], r["fires"], r["n"], r["p_gap"], r["determinism_mean"]))
    lines.append("HEADLINE %s%s" % (rep["headline"], "" if rep["matched_at_order"] is None
                                    else " (memory %d)" % rep["matched_at_order"]))
    lines.extend("caveat: " + c for c in rep["caveats"])
    return "\n".join(lines)
