# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""birdsong-mi-decay-test, stage 12B (stage12b/REGISTRATION-STAGE12B-TRACKS.md).

How much of the California thrasher's composite mutual-information signal (stage 12) comes from
order inside a recording, and how much from recordings differing in what they contain?

Stage 12 joined all tracks (recordings) of a bird in one calendar month into one sequence, and the
registered baseline shuffles phrases inside that whole sequence. By THEORY-10C Proposition 1 the
signal is exactly blind to composition at the level of the shuffle unit, but differences between
the recordings inside a unit stay visible. This stage changes only the unit:

  R0  the stage-12 real curve again (bird-month units), same data, same code.
  B1  the real curve with every track as its own sequence (track units).
  B2  100 copies with phrase order shuffled inside every track, analysed in bird-month units:
      composition of each recording kept, all order inside a recording destroyed.
  K1  the same 100 copies analysed in track units (self-check: by Proposition 1 their expected
      signal is exactly 0 at every distance, so the composite verdict should rarely fire).
  B3  100 per-bird k-gram copies (registered stage-4 models, fitted exactly as in stage 12),
      analysed in track units.

Usage:
  python stage12b.py run --data-dir /data --out-dir /out [--copies 100 --seed 20261206]
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, "/work", "/data/core12", "/data/core5b", "/data/core5a", "/data/core"):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.append(_p)

SEED = 20261206
N_COPIES = 100
K1_MAX_FIRE = 0.125
B2_FIRE_HALF = 0.5
TAIL_LO, TAIL_HI = 50, 100
FORECASTS = {
    "F1_B1_fires": 0.65,
    "F2_B2_fire_rate_ge_half": 0.50,
    "F3_K1_passes": 0.80,
    "F4_B2_median_gap_ge_half_real": 0.35,
    "F5_B3_exceeds": 0.45,
    "F6_track_gap_below_month_gap": 0.85,
    "F7_tail_share_ge_half": 0.50,
}


def track_units(cdays):
    """(bird, month, [track, ...]) -> one (bird, 'month#i', [track]) unit per non-empty track."""
    out = []
    for b, s, bouts in cdays:
        for i, t in enumerate(bouts):
            t = tuple(int(x) for x in t)
            if t:
                out.append((b, "%s#%03d" % (s, i), [t]))
    return out


def shuffle_within_tracks(rng, cdays):
    """Same units and track lengths; phrase order permuted inside every track."""
    out = []
    for b, s, bouts in cdays:
        nb = []
        for t in bouts:
            arr = np.asarray(list(t), dtype=np.int64)
            nb.append(tuple(int(x) for x in arr[rng.permutation(len(arr))]))
        out.append((b, s, nb))
    return out


def track_lengths(cdays):
    return sorted(len(t) for _, _, bouts in cdays for t in bouts)


def tail_mean(sig, lo=TAIL_LO, hi=TAIL_HI):
    """Mean signal over distances lo..hi (sig[0] is distance 1)."""
    v = np.asarray(sig, dtype=float)
    d = np.arange(1, len(v) + 1)
    v = v[(d >= lo) & (d <= hi) & np.isfinite(v)]
    return float(v.mean()) if len(v) else float("nan")


def p_upper(real_gap, gaps):
    """(1 + #copies with gap >= real) / (n + 1); a missing copy gap counts as below."""
    if real_gap is None:
        return None
    n = len(gaps)
    k = sum(1 for g in gaps if g is not None and g >= real_gap)
    return (1.0 + k) / (n + 1.0)


def summarize(real_gap, fires, gaps):
    finite = [g for g in gaps if g is not None and math.isfinite(g)]
    return {"n": len(fires), "fire_rate": (sum(1 for f in fires if f) / len(fires)) if fires else None,
            "n_finite_gap": len(finite),
            "gap_median": float(np.median(finite)) if finite else None,
            "gap_p95": float(np.percentile(finite, 95)) if finite else None,
            "gap_max": float(max(finite)) if finite else None,
            "p_upper": p_upper(real_gap, gaps), "real_gap": real_gap,
            "gaps": gaps, "fires": fires}


def grade12b(res):
    """Registered ladder (REGISTRATION-STAGE12B-TRACKS.md)."""
    k1, b1, b2 = res.get("K1"), res.get("B1"), res.get("B2")
    if not (k1 and b1 and b2) or k1.get("fire_rate") is None or b2.get("fire_rate") is None:
        return "UNRESOLVED_MISSING_OUTPUT"
    if k1["fire_rate"] > K1_MAX_FIRE:
        return "UNRESOLVED_TRACK_UNIT_UNCALIBRATED"
    comp = b2["fire_rate"] >= B2_FIRE_HALF
    within = bool(b1.get("fire_strong"))
    if comp and within:
        return "COMPOSITION_AND_WITHIN_TRACK"
    if comp:
        return "COMPOSITION_ONLY"
    if within:
        return "WITHIN_TRACK_ORDER"
    return "NEITHER_ALONE"


def outcomes(res):
    """Forecast outcomes (True/False/None) from a results dict."""
    r0, b1, b2, k1, b3 = (res.get(k) or {} for k in ("R0", "B1", "B2", "K1", "B3"))
    g0, g1 = r0.get("gap"), b1.get("gap")
    out = {
        "F1_B1_fires": bool(b1.get("fire_strong")) if b1 else None,
        "F2_B2_fire_rate_ge_half": (None if b2.get("fire_rate") is None
                                    else b2["fire_rate"] >= B2_FIRE_HALF),
        "F3_K1_passes": None if k1.get("fire_rate") is None else k1["fire_rate"] <= K1_MAX_FIRE,
        "F4_B2_median_gap_ge_half_real": (None if (g0 is None or b2.get("gap_median") is None)
                                          else b2["gap_median"] >= 0.5 * g0),
        "F5_B3_exceeds": None if not b3 else b3.get("grade") == "EXCEEDS_FINITE_STATE",
        "F6_track_gap_below_month_gap": (None if g0 is None else (g1 is None or g1 < g0)),
        "F7_tail_share_ge_half": (None if res.get("tail_share") is None
                                  else res["tail_share"] >= 0.5),
    }
    return out


def brier(outs, forecasts=FORECASTS):
    rows, tot, n = {}, 0.0, 0
    for k, p in forecasts.items():
        o = outs.get(k)
        if o is None:
            rows[k] = {"p": p, "outcome": None, "sq": None}
            continue
        sq = (p - (1.0 if o else 0.0)) ** 2
        rows[k] = {"p": p, "outcome": bool(o), "sq": sq}
        tot += sq
        n += 1
    return rows, (tot / n if n else None)


def _curve(s4, cdays, rng):
    sig, fit = s4.curve_and_fit(s4.day_sequences(cdays), rng)
    return np.asarray(sig, dtype=float), fit


def _real_entry(s4, sig, fit):
    return {"fire_strong": bool(fit.get("fire_strong")), "fire_best": bool(fit.get("fire_best")),
            "best": fit.get("best"), "gap": s4._gap(fit), "fit": fit,
            "sig": [float(x) for x in sig], "tail_mean": tail_mean(sig)}


def _dump(path, obj, s4):
    with open(path, "w") as fh:
        json.dump(s4.jsonable(obj), fh, indent=1)


def run(data_dir, out_dir, seed, n_copies):
    import thrasher_s12 as t12
    _s5b, _vs, s4 = t12.deps()
    os.makedirs(out_dir, exist_ok=True)
    cdays, report = t12.load_thrasher(data_dir)
    if not report["loader_ok"]:
        print("LOADER STOP", report["gate_failures"], flush=True)
        _dump(os.path.join(out_dir, "stage12b_results.json"),
              {"loader_ok": False, "gate_failures": report["gate_failures"]}, s4)
        return None
    rng = np.random.default_rng(seed)
    t0 = time.time()
    path = os.path.join(out_dir, "stage12b_results.json")
    lens = track_lengths(cdays)
    res = {"seed": seed, "n_copies": n_copies, "complete": False,
           "data": {"birds": len({b for b, _, _ in cdays}), "bird_months": len(cdays),
                    "tracks": len(lens), "phrases": int(sum(lens)),
                    "track_len_min": lens[0], "track_len_median": float(np.median(lens)),
                    "track_len_mean": float(np.mean(lens)), "track_len_max": lens[-1],
                    "tracks_longer_than_100": sum(1 for x in lens if x > 100),
                    "track_lengths": lens}}
    tcd = track_units(cdays)
    sig0, fit0 = _curve(s4, cdays, rng)
    res["R0"] = _real_entry(s4, sig0, fit0)
    sig1, fit1 = _curve(s4, tcd, rng)
    res["B1"] = _real_entry(s4, sig1, fit1)
    print("R0 fire=%s gap=%s | B1 fire=%s gap=%s" % (res["R0"]["fire_strong"], res["R0"]["gap"],
                                                     res["B1"]["fire_strong"], res["B1"]["gap"]),
          flush=True)
    _dump(path, res, s4)
    f2, g2, fk, gk, sig2_sum, sigk_sum = [], [], [], [], np.zeros(len(sig0)), np.zeros(len(sig0))
    for _ in range(n_copies):
        sh = shuffle_within_tracks(rng, cdays)
        s2, f = _curve(s4, sh, rng)
        f2.append(bool(f.get("fire_strong")))
        g2.append(s4._gap(f))
        sig2_sum += np.nan_to_num(s2)
        sk, fkk = _curve(s4, track_units(sh), rng)
        fk.append(bool(fkk.get("fire_strong")))
        gk.append(s4._gap(fkk))
        sigk_sum += np.nan_to_num(sk)
    res["B2"] = summarize(res["R0"]["gap"], f2, g2)
    res["B2"]["mean_sig"] = [float(x) for x in sig2_sum / n_copies]
    res["K1"] = summarize(res["B1"]["gap"], fk, gk)
    res["K1"]["mean_sig"] = [float(x) for x in sigk_sum / n_copies]
    res["K1"]["mean_sig_over_all_d"] = float(np.mean(sigk_sum / n_copies))
    t_real = res["R0"]["tail_mean"]
    t_comp = tail_mean(res["B2"]["mean_sig"])
    res["tail_share"] = (t_comp / t_real) if (t_real and math.isfinite(t_real) and t_real > 0) else None
    print("B2 fire=%.2f median_gap=%s | K1 fire=%.2f | tail share %s" % (
        res["B2"]["fire_rate"], res["B2"]["gap_median"], res["K1"]["fire_rate"],
        res["tail_share"]), flush=True)
    _dump(path, res, s4)
    models, info, caps = s4.fit_models(cdays)
    f3, g3 = [], []
    for _ in range(n_copies):
        sur = s4.kgram_surrogate(rng, cdays, models, caps)
        _, f = _curve(s4, track_units(sur), rng)
        f3.append(bool(f.get("fire_strong")))
        g3.append(s4._gap(f))
    if res["B1"]["gap"] is not None:
        res["B3"] = s4.grade_null(res["B1"]["gap"], f3, g3)
    else:
        res["B3"] = {"grade": "NO_REAL_GAP"}
    res["B3"]["summary"] = summarize(res["B1"]["gap"], f3, g3)
    res["kgram_k"] = {b: v.get("k") for b, v in info.items()}
    res["grade"] = grade12b(res)
    outs = outcomes(res)
    res["forecasts"], res["brier"] = brier(outs)
    res["seconds"] = time.time() - t0
    res["complete"] = True
    _dump(path, res, s4)
    print("STAGE12B grade=%s B3=%s brier=%s (%.0fs)" % (res["grade"], res["B3"].get("grade"),
                                                        res["brier"], res["seconds"]), flush=True)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--data-dir", required=True)
    r.add_argument("--out-dir", required=True)
    r.add_argument("--copies", type=int, default=N_COPIES)
    r.add_argument("--seed", type=int, default=SEED)
    a = ap.parse_args(argv)
    run(a.data_dir, a.out_dir, a.seed, a.copies)
    return 0


if __name__ == "__main__":
    sys.exit(main())
