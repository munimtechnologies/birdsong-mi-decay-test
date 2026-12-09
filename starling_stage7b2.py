# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""birdsong-mi-decay-test, stage 7B-2 (AMENDMENT-7B2-STAGE7B-STAGE7-LABELS.md).

Stage 7B's loader recomputed the starling labels and stopped (156 symbols, not stage 7's 159).
Stage 7B-2 runs the registered 7B tests on the exact day sequences stage 7 graded (its saved
days7.json) and measures how far the recomputed labels moved:

  python starling_stage7b2.py load-s7 --data-dir DATA --out-dir OUT --relabel DAYS7B.json
  python starling_stage7b2.py relabel-curve --out-dir OUT --relabel DAYS7B.json
  python starling_stage7b.py stage7b --out-dir OUT      (unchanged, registered 7B code)
  python starling_stage7b.py selfcheck --out-dir OUT
  python starling_stage7b.py grade --out-dir OUT
  python starling_stage7b2.py grade-extras --out-dir OUT

load-s7 writes OUT/load7b.json and OUT/days7b.json in the format starling_stage7b expects, so the
registered steps run unchanged.
"""
import argparse
import hashlib
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import starling_stage7b as s7b  # noqa: E402

PRIORS_7B2 = {"L1_gate_passes": 0.97, "L2_primary_ari_median_ge_080": 0.45,
              "L3_kmeans_ari_median_ge_090": 0.50, "L4_relabelled_day_curve_fires": 0.85}
L2_MIN = 0.80
L3_MIN = 0.90
PACKAGES = ("numpy", "scipy", "scikit-learn", "umap-learn", "pynndescent", "numba", "librosa")


def package_versions(names=PACKAGES):
    out = {"python": sys.version.split()[0]}
    try:
        from importlib import metadata
    except ImportError:  # pragma: no cover
        return out
    for n in names:
        try:
            out[n] = metadata.version(n)
        except Exception:  # noqa: BLE001
            out[n] = None
    return out


# ------------------------------------------------------------------ label agreement

def _comb2(x):
    x = np.asarray(x, dtype=float)
    return x * (x - 1.0) / 2.0


def contingency(a, b):
    a = np.asarray(a)
    b = np.asarray(b)
    _, ai = np.unique(a, return_inverse=True)
    _, bi = np.unique(b, return_inverse=True)
    C = np.zeros((int(ai.max()) + 1 if len(ai) else 0, int(bi.max()) + 1 if len(bi) else 0),
                 dtype=np.int64)
    np.add.at(C, (ai.ravel(), bi.ravel()), 1)
    return C


def ari(a, b):
    """Adjusted Rand index of two labellings of the same items (Hubert and Arabie 1985)."""
    if len(a) != len(b):
        raise ValueError("labellings differ in length")
    n = len(a)
    if n < 2:
        return 1.0
    C = contingency(a, b)
    idx = float(_comb2(C).sum())
    sa = float(_comb2(C.sum(axis=1)).sum())
    sb = float(_comb2(C.sum(axis=0)).sum())
    expected = sa * sb / float(_comb2(n))
    mx = 0.5 * (sa + sb)
    if mx == expected:
        return 1.0
    return (idx - expected) / (mx - expected)


def purity(a, b):
    """Share of items whose label in b is the most common b-label of their a-label."""
    if len(a) == 0:
        return None
    C = contingency(a, b)
    return float(C.max(axis=1).sum()) / float(len(a))


def bird_labels(days_arm):
    """{bird: labels of all its syllables, in day, bout and syllable order}."""
    out = {}
    for b, _, bouts in days_arm:
        lst = out.setdefault(b, [])
        for bt in bouts:
            lst.extend(int(w) for w in bt)
    return out


def bird_shapes(days_arm):
    """{bird: [(day, [bout lengths])...]} to check that two labellings align."""
    out = {}
    for b, d, bouts in days_arm:
        out.setdefault(b, []).append((str(d), [len(bt) for bt in bouts]))
    return out


def stability(days_a, days_b, arms=s7b.ARMS):
    """Per arm and bird: ARI, both purities and label counts between labellings a and b."""
    res = {}
    for arm in arms:
        la, lb = bird_labels(days_a[arm]), bird_labels(days_b[arm])
        sa, sb = bird_shapes(days_a[arm]), bird_shapes(days_b[arm])
        rows = {}
        for bird in sorted(set(la) | set(lb)):
            x, y = la.get(bird, []), lb.get(bird, [])
            aligned = bird in la and bird in lb and sa.get(bird) == sb.get(bird)
            row = {"n_a": len(x), "n_b": len(y), "aligned": bool(aligned),
                   "labels_a": len(set(x)), "labels_b": len(set(y)),
                   "ari": None, "purity_a_to_b": None, "purity_b_to_a": None}
            if aligned:
                row["ari"] = float(ari(x, y))
                row["purity_a_to_b"] = purity(x, y)
                row["purity_b_to_a"] = purity(y, x)
            rows[bird] = row
        vals = [r["ari"] for r in rows.values() if r["ari"] is not None]
        res[arm] = {"birds": rows, "n_aligned": len(vals),
                    "ari_median": float(np.median(vals)) if vals else None,
                    "ari_min": float(np.min(vals)) if vals else None}
    return res


# ------------------------------------------------------------------ steps

def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def run_load_s7(data_dir, out_dir, relabel=None, want=None):
    """Stage 7's saved day sequences become the 7B input (OUT/load7b.json + OUT/days7b.json)."""
    want = s7b.WANT_DESCRIBE if want is None else want
    s7, bf = s7b._mods()
    os.makedirs(out_dir, exist_ok=True)
    src = os.path.join(s7.root_of(data_dir), "days7.json")
    raw = s7b.load_json(src)
    report = {"labels_from": "stage-7 days7.json", "want": want, "packages": package_versions(),
              "label_stability": None, "relabel_file": None}
    if raw is None or any(arm not in raw for arm in s7b.ARMS):
        report.update({"gate_failures": ["stage-7 days7.json missing or incomplete"],
                       "loader_ok": False})
        s7b.dump(os.path.join(out_dir, "load7b.json"), report)
        print("LOADER_STOP stage-7 days7.json missing", flush=True)
        return report
    report["days7_sha256"] = _sha256(src)
    days = s7b.days_from_json({arm: raw[arm] for arm in s7b.ARMS})
    cp, n_sym = bf.encode_days(days["primary"])
    desc = bf.describe(cp)
    got, fails = s7b.check_describe(desc, n_sym, want)
    report.update({"describe": desc, "got": got, "gate_failures": fails, "loader_ok": not fails,
                   "describe_kmeans": bf.describe(bf.encode_days(days["kmeans"])[0])})
    if relabel and os.path.exists(relabel):
        rel = s7b.load_json(relabel)
        report["relabel_file"] = {"sha256": _sha256(relabel)}
        report["label_stability"] = stability(days, s7b.days_from_json(
            {arm: rel[arm] for arm in s7b.ARMS}))
    s7b.dump(os.path.join(out_dir, "load7b.json"), report)
    s7b.dump(os.path.join(out_dir, "days7b.json"), days)
    print("LOAD7B2 ok=%s got=%s" % (not fails, json.dumps(got)), flush=True)
    if report["label_stability"]:
        for arm in s7b.ARMS:
            st = report["label_stability"][arm]
            print("STABILITY %s median ARI %s min %s aligned %d" % (
                arm, st["ari_median"], st["ari_min"], st["n_aligned"]), flush=True)
    if fails:
        print("LOADER_STOP", fails, flush=True)
    return report


def run_relabel_curve(out_dir, relabel, seed=s7b.SEED):
    """Descriptive: real day curve of the recomputed (7B) primary labels."""
    _, bf = s7b._mods()
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "relabel_curve7b2.json")
    if not (relabel and os.path.exists(relabel)):
        res = {"missing": "relabelled days file not found"}
    else:
        rel = s7b.days_from_json({arm: v for arm, v in s7b.load_json(relabel).items()
                                  if arm in s7b.ARMS})
        cp, n_sym = bf.encode_days(rel["primary"])
        curve = s7b.real_curve(bf, np.random.default_rng([seed, 7, 0]), bf.day_sequences(cp))
        res = {"seed": [seed, 7, 0], "n_symbols": n_sym, "describe": bf.describe(cp),
               "real_day": curve}
    s7b.dump(path, res)
    print("RELABEL_CURVE", json.dumps(s7b.jsonable(res.get("real_day", res))), flush=True)
    return res


def grade_extras(load_report, relabel_curve):
    """Outcomes and Brier of the registered descriptive predictions L1-L4 (None = not graded)."""
    lr = load_report or {}
    st = lr.get("label_stability") or {}
    prim = (st.get("primary") or {}).get("ari_median")
    km = (st.get("kmeans") or {}).get("ari_median")
    rd = (relabel_curve or {}).get("real_day")
    out = {"L1_gate_passes": bool(lr.get("loader_ok")) if lr else None,
           "L2_primary_ari_median_ge_080": None if prim is None else prim >= L2_MIN,
           "L3_kmeans_ari_median_ge_090": None if km is None else km >= L3_MIN,
           "L4_relabelled_day_curve_fires": None if rd is None else bool(rd.get("fire_strong"))}
    terms = [(PRIORS_7B2[k] - float(v)) ** 2 for k, v in out.items() if v is not None]
    return {"priors": PRIORS_7B2, "outcomes": out, "n_graded": len(terms),
            "brier": (sum(terms) / len(terms)) if terms else None,
            "primary_ari_median": prim, "kmeans_ari_median": km,
            "relabelled_day": rd}


def run_grade_extras(out_dir):
    g = grade_extras(s7b.load_json(os.path.join(out_dir, "load7b.json")),
                     s7b.load_json(os.path.join(out_dir, "relabel_curve7b2.json")))
    s7b.dump(os.path.join(out_dir, "grade7b2_extras.json"), g)
    print("GRADE7B2_EXTRAS", json.dumps(s7b.jsonable(g["outcomes"])), "brier", g["brier"],
          flush=True)
    return g


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("load-s7")
    p.add_argument("--data-dir", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--relabel", default=None)
    r = sub.add_parser("relabel-curve")
    r.add_argument("--out-dir", required=True)
    r.add_argument("--relabel", required=True)
    g = sub.add_parser("grade-extras")
    g.add_argument("--out-dir", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "load-s7":
        run_load_s7(a.data_dir, a.out_dir, a.relabel)
    elif a.cmd == "relabel-curve":
        run_relabel_curve(a.out_dir, a.relabel)
    else:
        run_grade_extras(a.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
