# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Stage SEED-1 (AMENDMENT-SEED1-SHUFFLE-SEED.md): spread of the MI-decay 'hierarchy' gap over
shuffle seeds on fixed European starling labels.

Choices fixed here before any output exists:
- Files are read as JSON {"primary": [[bird, day, [[label, ...], ...]], ...], "kmeans": [...]}, the
  format stage 7 wrote (days7.json) and stage 7B read back (days_from_json). Only these two arms
  are read.
- describe(): syllables = all labels; bouts = non-empty bouts; days = bird-days with at least one
  syllable (= the day sequences the estimator sees); symbols = distinct (bird, label) pairs, which is
  how bf_stage4.encode_days builds the alphabet. n_bouts is reported, not gated.
- One curve = mi_decay.mi_curve(seqs, rng, n_shuff=n) then mi_decay.fit_curve(DISTANCES, mi - base);
  with n_shuff=1 this is bf_stage4.curve_and_fit exactly (the test checks equality).
- gap = fit["d_aicc_exp_minus_comp"]; a missing or non-finite gap is stored as null and counts as
  not firing and not above any threshold; shares are over finite gaps.
- Results are written after every anchor, labeling and the averaged set (seed1_results.json); a
  rerun with the same out-dir skips sets already complete.
- The grade is computed by grade() and written to seed1_grade.json.
"""
import argparse
import hashlib
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

SEED = 20261212
N_SEEDS = 40
N_AVG_SEEDS = 10
N_AVG_SHUFF = 10
ARMS = ("primary", "kmeans")
EXPECT = {"n_syllables": 57624, "n_days": 47}
SHA = {"s7": "7c9bf5f935d321c6dc41794995255d55d350e5a70627edca2b6e21a286e3ef7b",
       "re": "b487b9076610e327f966190493d2c4583462844bde8cc18d0ba054d6e7973511"}
# (name, source, arm, expected symbols or None)
LABELINGS = (("L7P", "s7", "primary", 159),
             ("L7K", "s7", "kmeans", 120),
             ("LRP", "re", "primary", 156),
             ("LRK", "re", "kmeans", None))
# (name, labeling, rng seed list, expected gap, tolerance)
ANCHORS = (("A_stage7", "L7P", [20261126, 7, 0], 198.23, 0.01),
           ("A_stage7b2", "L7P", [20261208, 7, 0], 174.3737812580581, 0.01),
           ("A_relabel", "LRP", [20261208, 7, 0], 197.92157409194408, 0.01))
THRESHOLDS = {"stage7_copy_p95": 33.16,
              "wb_copy_p95": 27.07963999303586,
              "bm12_copy_p95": 154.0308022128179,
              "bm12_copy_max": 173.2018764019341}
PRIORS = {"S1_sd_L7P_ge_10": 0.55,
          "S2_all_sweep_fire": 0.80,
          "S3_L7P_above_bm12_p95_ge_090": 0.70,
          "S4_avg_sd_lt_half": 0.70,
          "S5_primary_relabel_shift_gt_sd": 0.35,
          "S6_kmeans_relabel_shift_lt_sd": 0.80,
          "S7_anchors_reproduce": 0.75}
AVG_LABELING = "L7P"
RESULTS = "seed1_results.json"
GRADE = "seed1_grade.json"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_days(path):
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    out = {}
    for arm in ARMS:
        if arm in raw:
            out[arm] = [(b, d, [tuple(int(w) for w in x) for x in bouts]) for b, d, bouts in raw[arm]]
    return out


def describe(days_arm):
    syl = sum(len(bt) for _, _, bouts in days_arm for bt in bouts)
    n_bouts = sum(1 for _, _, bouts in days_arm for bt in bouts if len(bt) > 0)
    n_days = sum(1 for _, _, bouts in days_arm if any(len(bt) > 0 for bt in bouts))
    n_symbols = len({(b, lab) for b, _, bouts in days_arm for bt in bouts for lab in bt})
    return {"n_syllables": int(syl), "n_bouts": int(n_bouts), "n_days": int(n_days),
            "n_symbols": int(n_symbols)}


def gate(desc, expect, n_symbols):
    bad = []
    for key, want in expect.items():
        if desc.get(key) != want:
            bad.append("%s %s != %s" % (key, desc.get(key), want))
    if n_symbols is not None and desc.get("n_symbols") != n_symbols:
        bad.append("n_symbols %s != %s" % (desc.get("n_symbols"), n_symbols))
    return bad


def load_modules():
    import bf_stage4 as bf
    return bf, bf._core()


def sequences(bf, days_arm):
    cdays, _ = bf.encode_days(days_arm)
    return bf.day_sequences(cdays)


def _num(x):
    if x is None:
        return None
    x = float(x)
    return x if math.isfinite(x) else None


def curve_gap(core, seqs, rng, n_shuff=1):
    if n_shuff == 1:
        mi, base = core.mi_curve(seqs, rng)  # the exact call bf_stage4.curve_and_fit makes
    else:
        mi, base = core.mi_curve(seqs, rng, n_shuff=n_shuff)
    sig = mi - base
    fit = core.fit_curve(core.DISTANCES, sig)
    gap = _num(fit.get("d_aicc_exp_minus_comp"))
    best = fit.get("best")
    return {"gap": gap, "fire": bool(fit.get("fire_strong", False)) and gap is not None,
            "best": None if best is None else str(best)}


def reproduces(gap, expected, tol):
    if gap is None or expected is None:
        return gap is None and expected is None
    return abs(float(gap) - float(expected)) < tol


def summarize(gaps, fires, thresholds):
    fin = [float(g) for g in gaps if g is not None and math.isfinite(float(g))]
    out = {"n": len(gaps), "n_finite": len(fin), "n_fire": int(sum(1 for f in fires if f))}
    keys = ("median", "mean", "sd", "min", "max", "q05", "q95")
    if not fin:
        out.update({k: None for k in keys})
        out["frac_above"] = {}
        return out
    a = np.asarray(fin, dtype=float)
    out.update(median=float(np.median(a)), mean=float(a.mean()),
               sd=float(a.std(ddof=1)) if len(fin) > 1 else None,
               min=float(a.min()), max=float(a.max()),
               q05=float(np.percentile(a, 5)), q95=float(np.percentile(a, 95)))
    out["frac_above"] = {k: float(np.mean(a > v)) for k, v in thresholds.items()}
    return out


def _usable(entry):
    if not entry or not entry.get("gate_ok"):
        return None
    s = entry.get("summary")
    if not s or s.get("n_finite", 0) < 2 or s.get("sd") is None:
        return None
    return s


def _pooled(s1, s2):
    return math.sqrt((s1["sd"] ** 2 + s2["sd"] ** 2) / 2.0)


def grade(res, priors=PRIORS):
    lab = res.get("labelings", {})
    o = {k: None for k in priors}
    p7, pr = _usable(lab.get("L7P")), _usable(lab.get("LRP"))
    k7, kr = _usable(lab.get("L7K")), _usable(lab.get("LRK"))
    if p7:
        o["S1_sd_L7P_ge_10"] = p7["sd"] >= 10.0
        o["S3_L7P_above_bm12_p95_ge_090"] = p7["frac_above"].get("bm12_copy_p95", 0.0) >= 0.9
    names = ("L7P", "L7K", "LRP", "LRK")
    sums = [lab.get(n, {}).get("summary") if lab.get(n, {}).get("gate_ok") else None for n in names]
    if all(s is not None for s in sums):
        o["S2_all_sweep_fire"] = all(s["n"] > 0 and s["n_fire"] == s["n"] for s in sums)
    av = (res.get("averaged") or {}).get("summary")
    if p7 and av and av.get("n_finite", 0) >= 2 and av.get("sd") is not None:
        o["S4_avg_sd_lt_half"] = av["sd"] < 0.5 * p7["sd"]
    if p7 and pr:
        o["S5_primary_relabel_shift_gt_sd"] = abs(pr["median"] - p7["median"]) > _pooled(p7, pr)
    if k7 and kr:
        o["S6_kmeans_relabel_shift_lt_sd"] = abs(kr["median"] - k7["median"]) < _pooled(k7, kr)
    anc = res.get("anchors", {})
    if anc and all(a.get("computed") for a in anc.values()):
        o["S7_anchors_reproduce"] = all(a.get("reproduces") for a in anc.values())
    graded = [k for k, v in o.items() if v is not None]
    brier = (sum((priors[k] - (1.0 if o[k] else 0.0)) ** 2 for k in graded) / len(graded)
             if graded else None)
    return {"priors": dict(priors), "outcomes": o, "n_graded": len(graded), "brier": brier}


def versions():
    out = {"python": sys.version.split()[0], "numpy": np.__version__}
    try:
        import scipy
        out["scipy"] = scipy.__version__
    except ImportError:
        out["scipy"] = "missing"
    return out


def _save(res, out_dir):
    tmp = os.path.join(out_dir, RESULTS + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    os.replace(tmp, os.path.join(out_dir, RESULTS))


def run_all(paths, out_dir, n_seeds=N_SEEDS, n_avg_seeds=N_AVG_SEEDS, n_avg_shuff=N_AVG_SHUFF,
            labelings=LABELINGS, anchors=ANCHORS, expect=EXPECT, sha=SHA, thresholds=THRESHOLDS,
            avg_labeling=AVG_LABELING, log=print):
    os.makedirs(out_dir, exist_ok=True)
    bf, core = load_modules()
    prev = {}
    if os.path.exists(os.path.join(out_dir, RESULTS)):
        with open(os.path.join(out_dir, RESULTS), encoding="utf-8") as fh:
            prev = json.load(fh)
    res = {"stage": "SEED-1", "seed": SEED, "n_seeds": n_seeds, "n_avg_seeds": n_avg_seeds,
           "n_avg_shuff": n_avg_shuff, "versions": versions(), "thresholds": dict(thresholds),
           "sources": {}, "labelings": {}, "anchors": {}, "averaged": None}
    days = {}
    for src, path in paths.items():
        info = {"path_given": bool(path)}
        if path and os.path.exists(path):
            info["sha256"] = sha256_file(path)
            want = (sha or {}).get(src)
            info["sha_ok"] = want is None or info["sha256"] == want
            if info["sha_ok"]:
                days[src] = load_days(path)
        else:
            info["sha_ok"] = False
            info["missing"] = True
        res["sources"][src] = info
        _log(log, "SOURCE %s %s" % (src, json.dumps(info)))
    seqs = {}
    for li, (name, src, arm, n_sym) in enumerate(labelings):
        entry = {"source": src, "arm": arm, "li": li}
        if src not in days or arm not in days[src]:
            entry.update(gate_ok=False, gate_reason=["source missing or sha256 mismatch"])
        else:
            entry["describe"] = describe(days[src][arm])
            bad = gate(entry["describe"], expect, n_sym)
            entry.update(gate_ok=not bad, gate_reason=bad)
            if not bad:
                seqs[name] = (li, sequences(bf, days[src][arm]))
        res["labelings"][name] = entry
        _log(log, "GATE %s ok=%s %s" % (name, entry["gate_ok"], json.dumps(entry.get("describe"))))
    _save(res, out_dir)

    for aname, lab, seed_list, expected, tol in anchors:
        old = (prev.get("anchors") or {}).get(aname)
        if old and old.get("computed"):
            res["anchors"][aname] = old
            continue
        if lab not in seqs:
            res["anchors"][aname] = {"computed": False, "labeling": lab}
            continue
        t0 = time.time()
        r = curve_gap(core, seqs[lab][1], np.random.default_rng(list(seed_list)), 1)
        r.update(computed=True, labeling=lab, seed=list(seed_list), expected=expected, tol=tol,
                 reproduces=reproduces(r["gap"], expected, tol), seconds=round(time.time() - t0, 1))
        res["anchors"][aname] = r
        _log(log, "ANCHOR %s %s" % (aname, json.dumps(r)))
        _save(res, out_dir)

    for name, _src, _arm, _n in labelings:
        if name not in seqs:
            continue
        old = (prev.get("labelings") or {}).get(name) or {}
        if old.get("gaps") is not None and len(old["gaps"]) == n_seeds:
            res["labelings"][name].update(gaps=old["gaps"], fires=old["fires"], best=old.get("best"),
                                          summary=old["summary"])
            continue
        li, sq = seqs[name]
        gaps, fires, bests = [], [], []
        t0 = time.time()
        for s in range(n_seeds):
            r = curve_gap(core, sq, np.random.default_rng([SEED, 11, li, s]), 1)
            gaps.append(r["gap"])
            fires.append(r["fire"])
            bests.append(r["best"])
            _log(log, "SWEEP %s s=%d gap=%s fire=%s (%d s)" % (name, s, r["gap"], r["fire"],
                                                             time.time() - t0))
        res["labelings"][name].update(gaps=gaps, fires=fires, best=bests,
                                      summary=summarize(gaps, fires, thresholds))
        _log(log, "SUMMARY %s %s" % (name, json.dumps(res["labelings"][name]["summary"])))
        _save(res, out_dir)

    if avg_labeling in seqs and n_avg_seeds > 0:
        old = prev.get("averaged") or {}
        if old.get("gaps") is not None and len(old["gaps"]) == n_avg_seeds:
            res["averaged"] = old
        else:
            li, sq = seqs[avg_labeling]
            gaps, fires = [], []
            t0 = time.time()
            for s in range(n_avg_seeds):
                r = curve_gap(core, sq, np.random.default_rng([SEED, 12, li, s]), n_avg_shuff)
                gaps.append(r["gap"])
                fires.append(r["fire"])
                _log(log, "AVG %s s=%d gap=%s fire=%s (%d s)" % (avg_labeling, s, r["gap"], r["fire"],
                                                               time.time() - t0))
            res["averaged"] = {"labeling": avg_labeling, "n_shuff": n_avg_shuff, "gaps": gaps,
                               "fires": fires, "summary": summarize(gaps, fires, thresholds)}
            _log(log, "SUMMARY AVG %s" % json.dumps(res["averaged"]["summary"]))
        _save(res, out_dir)

    res["grade"] = grade(res)
    _save(res, out_dir)
    with open(os.path.join(out_dir, GRADE), "w", encoding="utf-8") as fh:
        json.dump(res["grade"], fh, indent=1)
    _log(log, "GRADE_SEED1 %s" % json.dumps(res["grade"]))
    return res


def _log(log, text):
    if log is print:
        print(text, flush=True)
    else:
        log(text)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--s7", required=True, help="stage-7 days7.json")
    r.add_argument("--re", required=True, help="stage-7B recomputed days7b.json")
    r.add_argument("--out-dir", required=True)
    g = sub.add_parser("grade")
    g.add_argument("--out-dir", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "run":
        run_all({"s7": a.s7, "re": a.re}, a.out_dir)
        return 0
    with open(os.path.join(a.out_dir, RESULTS), encoding="utf-8") as fh:
        res = json.load(fh)
    gr = grade(res)
    with open(os.path.join(a.out_dir, GRADE), "w", encoding="utf-8") as fh:
        json.dump(gr, fh, indent=1)
    print("GRADE_SEED1", json.dumps(gr), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
