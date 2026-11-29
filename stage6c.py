# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""birdsong-mi-decay-test, stage 6C (AMENDMENT-6C-STAGE6C-SPEECH-FINITE.md): when the composite
MI-decay verdict first fires on read English (1,000,000 phones), does the real signal exceed what
speaker-specific finite-memory (k-gram) surrogates produce?

Regenerates stage 6B's five D1 draws at 1M phones exactly, then per draw fits bf_stage4's per-
speaker k-gram models, scores 24 surrogates with the published verdict and grades with
bf_stage4.grade_null. Pinned code (stage6b.py, speech_stage6.py, bf_stage4.py, mi_decay.py) is
fetched by gate6c.py from commit f02fac1e93d11d7163cff4e315abc11b8032bfec.

The pure helpers use only the standard library, so the tests of the decision rules run anywhere;
numpy and the pinned modules are imported only inside run() and selftest().
"""
import argparse
import gc
import json
import math
import os
import sys
import time

SEED = 20261128
SIZE = 1000000
SIZE_INDEX = 2  # index of 1,000,000 in stage 6B's SIZES (200k, 500k, 1M, 2M)
DRAWS = (0, 1, 2, 3, 4)
N_SURR = 24
DECIDE = 3
MIN_AVAIL_MB = 3000
WAIT_MEM_MINUTES = 30
BUDGET_MINUTES = 1080
REPRO_TOL = 1e-6
EXCEEDS, SUFFICES, UNRESOLVED = "EXCEEDS_FINITE_STATE", "FINITE_STATE_SUFFICES", "UNRESOLVED"

# stage 6B D1 at 1,000,000 phones (Inspiron log of speech-size6b-v1, 2026-11-28)
D1_EXPECTED = {
    0: {"phones": 1002404, "gap": 25.942012854349286, "fire": True},
    1: {"phones": 1003868, "gap": 17.499565572817517, "fire": True},
    2: {"phones": 1003243, "gap": 26.270106174668513, "fire": True},
    3: {"phones": 1001275, "gap": 11.511413089803511, "fire": False},
    4: {"phones": 1001132, "gap": 28.789533383523917, "fire": True},
}

FORECASTS = (("Q1", 0.60), ("Q2", 0.15), ("Q3", 0.20), ("Q4", 0.90), ("Q5", 0.45),
             ("Q6", 0.40))

RESULTS = "stage6c.json"
GRADE = "grade6c.json"


# ------------------------------------------------------------------ pure helpers (stdlib)

def repro_ok(draw, phones, gap):
    """True if a regenerated draw matches stage 6B's logged phones and gap."""
    exp = D1_EXPECTED.get(draw)
    if exp is None or gap is None:
        return False
    try:
        g = float(gap)
    except (TypeError, ValueError):
        return False
    if not math.isfinite(g):
        return False
    return int(phones) == exp["phones"] and abs(g - exp["gap"]) <= REPRO_TOL * max(1.0, abs(exp["gap"]))


def headline6c(loader_ok, grades, n_planned=len(DRAWS)):
    """Registered headline from the grades of COMPLETED draws."""
    if not loader_ok:
        return "LOADER_STOP"
    n_ex = sum(1 for g in grades if g == EXCEEDS)
    n_su = sum(1 for g in grades if g == SUFFICES)
    if n_ex >= DECIDE:
        return EXCEEDS
    if n_su >= DECIDE:
        return SUFFICES
    remaining = max(0, n_planned - len(grades))
    if remaining and (n_ex + remaining >= DECIDE or n_su + remaining >= DECIDE):
        return "INCOMPLETE"
    return "SPLIT_OR_UNRESOLVED"


def median(xs):
    xs = sorted(xs)
    n = len(xs)
    if not n:
        return None
    m = n // 2
    return float(xs[m]) if n % 2 else (xs[m - 1] + xs[m]) / 2.0


def pooled_fire_rate(draws):
    fires = [bool(f) for d in draws for f in d.get("surrogate_fires", [])]
    return (sum(fires) / len(fires)) if fires else None


def all_k(draws):
    return [int(k) for d in draws for k in (d.get("k") or {}).values()]


def finite(xs):
    out = []
    for x in xs:
        if x is None:
            continue
        try:
            f = float(x)
        except (TypeError, ValueError):
            continue
        if math.isfinite(f):
            out.append(f)
    return out


def forecast_outcomes(head, draws):
    decided = head not in ("INCOMPLETE", "LOADER_STOP")
    rate = pooled_fire_rate(draws)
    ks = all_k(draws)
    d3 = [d for d in draws if d.get("draw") == 3]
    return {
        "Q1": (head == EXCEEDS) if decided else None,
        "Q2": (head == SUFFICES) if decided else None,
        "Q3": None if rate is None else rate >= 0.5,
        "Q4": None if not draws else all(bool(d.get("repro")) for d in draws),
        "Q5": None if not ks else median(ks) >= 3,
        "Q6": None if not d3 else d3[0].get("grade") == EXCEEDS,
    }


def brier(outcomes):
    s, n = 0.0, 0
    for q, p in FORECASTS:
        o = outcomes.get(q)
        if o is None:
            continue
        s += (p - (1.0 if o else 0.0)) ** 2
        n += 1
    return (s / n) if n else None


def avail_mb():
    try:
        with open("/proc/meminfo") as fh:
            for line in fh:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) // 1024
    except OSError:
        return None
    return None


def peak_rss_mb():
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0  # KB on Linux
    except Exception:  # noqa: BLE001
        return None


def plain(o):
    """JSON-safe copy (numpy scalars and arrays, non-finite floats -> None)."""
    if isinstance(o, dict):
        return {str(k): plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [plain(v) for v in o]
    if hasattr(o, "tolist") and not isinstance(o, (str, bytes)):
        return plain(o.tolist())
    if isinstance(o, bool):
        return o
    if hasattr(o, "item") and not isinstance(o, (str, bytes)):
        try:
            return plain(o.item())
        except Exception:  # noqa: BLE001
            return str(o)
    if isinstance(o, float):
        return o if math.isfinite(o) else None
    return o


def dump(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(plain(obj), fh, indent=1)
    os.replace(tmp, path)


def summarize_draw(d):
    null = d.get("null") or {}
    g = finite(d.get("surrogate_gaps", []))
    return {"draw": d.get("draw"), "phones": d.get("phones"), "speakers": d.get("speakers"),
            "real_fire": (d.get("real") or {}).get("fire_strong"),
            "real_gap": (d.get("real") or {}).get("gap"),
            "surrogate_gap_p95": null.get("gap_p95"),
            "surrogate_gap_median": median(g),
            "surrogate_fire_rate": null.get("fire_rate"),
            "n_surrogates": len(d.get("surrogate_fires", [])),
            "median_k": median([int(k) for k in (d.get("k") or {}).values()]),
            "grade": d.get("grade"), "repro": d.get("repro")}


# ------------------------------------------------------------------ the computation

def process_draw(bf, sub, rng, real, n_surr, on_progress=None):
    """Fit per-speaker k-gram models to `sub`, score n_surr surrogates. Returns the record."""
    rec = {"real": {k: real.get(k) for k in ("fire_strong", "best", "gap", "n_points", "w",
                                              "aicc")},
           "real_sig": real.get("sig")}
    tf = time.time()
    models, kinfo, caps = bf.fit_models(sub)
    rec["k"] = {str(s): int(x["k"]) for s, x in kinfo.items()}
    rec["fit_seconds"] = round(time.time() - tf, 1)
    fires, gaps = [], []
    for j in range(n_surr):
        sur = bf.kgram_surrogate(rng, sub, models, caps)
        _, f = bf.curve_and_fit(bf.day_sequences(sur), rng)
        del sur
        fires.append(bool(f.get("fire_strong")))
        gaps.append(bf._gap(f))
        rec["surrogate_fires"], rec["surrogate_gaps"] = list(fires), list(gaps)
        rec["null"] = bf.grade_null(real.get("gap"), fires, gaps)
        rec["n_done"] = j + 1
        if on_progress is not None:
            on_progress(rec)
    rec["grade"] = rec["null"]["grade"] if n_surr else UNRESOLVED
    del models, caps
    gc.collect()
    return rec


def wait_for_memory(minutes=WAIT_MEM_MINUTES, need=MIN_AVAIL_MB):
    deadline = time.time() + minutes * 60
    while True:
        mb = avail_mb()
        if mb is None or mb >= need:
            return True, mb
        if time.time() > deadline:
            return False, mb
        print(f"memory wait: {mb} MB available, need {need}", flush=True)
        time.sleep(60)


def run(data_dir, out_dir, seed=SEED, n_surr=N_SURR, budget_minutes=BUDGET_MINUTES,
        draws=DRAWS):
    import numpy as np
    import stage6b as s6b
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, RESULTS)
    t0 = time.time()
    s6 = s6b._s6()
    bf = s6._stage4()
    zip_path, info = s6.fetch_zip(data_dir)
    cdays, rd = s6b.read_subset(zip_path, s6b.PRIMARY, s6)
    desc = s6.describe6(cdays)
    fails = s6b.gate6b(info["md5_ok"], rd, desc)
    res = {"amendment": "AMENDMENT-6C-STAGE6C-SPEECH-FINITE.md", "seed": seed, "size": SIZE,
           "n_surr": n_surr, "budget_minutes": budget_minutes, "loader_ok": not fails,
           "gate_failures": fails, "describe": desc, "zenodo_md5_ok": info.get("md5_ok"),
           "draws": [], "in_progress": None, "stopped": None}
    dump(path, res)
    print("LOADER", "OK" if not fails else f"STOP {fails}", desc, flush=True)
    if fails:
        return 0
    done = []
    last_draw_s = 0.0
    for r in draws:
        elapsed = time.time() - t0
        if elapsed / 60.0 > budget_minutes or (elapsed + last_draw_s) / 60.0 > budget_minutes:
            res["stopped"] = "budget"
            print(f"budget: not starting draw {r} ({elapsed:.0f}s elapsed)", flush=True)
            break
        ok, mb = wait_for_memory()
        if not ok:
            res["stopped"] = "memory"
            print(f"MEMORY_STOP before draw {r}: {mb} MB available", flush=True)
            break
        td = time.time()
        rng = np.random.default_rng([seed, 1, SIZE_INDEX, r])
        sub, tot = s6b.sample_chapters(cdays, SIZE, rng)
        real = s6b._verdict(bf, sub, rng)
        head = {"draw": r, "phones": int(tot), "chapters": len(sub),
                "speakers": len({x[0] for x in sub}), "avail_mb_at_start": mb,
                "repro": repro_ok(r, tot, real.get("gap")), "expected": D1_EXPECTED.get(r)}
        print(f"draw {r}: phones {tot} fire={real.get('fire_strong')} gap={real.get('gap')} "
              f"repro={head['repro']} ({time.time() - t0:.0f}s)", flush=True)

        def progress(rec, head=head):
            cur = dict(head)
            cur.update(rec)
            res["draws"] = done
            res["in_progress"] = cur
            res["peak_rss_mb"] = peak_rss_mb()
            res["elapsed_s"] = round(time.time() - t0, 1)
            dump(path, res)
            n = rec["n_done"]
            if n == 1 or n % 4 == 0:
                print(f"draw {r}: surrogate {n}/{n_surr} fires {sum(rec['surrogate_fires'])} "
                      f"grade-so-far {rec['null']['grade']} peak {res['peak_rss_mb']} MB "
                      f"({time.time() - t0:.0f}s)", flush=True)

        rec = process_draw(bf, sub, rng, real, n_surr, on_progress=progress)
        cur = dict(head)
        cur.update(rec)
        cur["complete"] = True
        cur["seconds"] = round(time.time() - td, 1)
        done.append(cur)
        res["draws"], res["in_progress"] = done, None
        res["peak_rss_mb"] = peak_rss_mb()
        dump(path, res)
        print(f"draw {r} done: grade {cur['grade']} real gap {real.get('gap')} p95 "
              f"{cur['null'].get('gap_p95')} fit {cur['fit_seconds']}s ({time.time() - t0:.0f}s)",
              flush=True)
        last_draw_s = time.time() - td
        del sub, real, rec
        gc.collect()
    res["elapsed_s"] = round(time.time() - t0, 1)
    dump(path, res)
    print("run finished", res["stopped"] or "all draws", flush=True)
    return 0


def grade(out_dir):
    path = os.path.join(out_dir, RESULTS)
    res = None
    if os.path.exists(path):
        with open(path) as fh:
            res = json.load(fh)
    loader_ok = bool(res and res.get("loader_ok"))
    draws = [d for d in (res or {}).get("draws", []) if d.get("complete")]
    grades = [d.get("grade") for d in draws]
    head = headline6c(loader_ok, grades)
    out = forecast_outcomes(head, draws)
    g = {"headline": head, "n_completed": len(draws), "stopped": (res or {}).get("stopped"),
         "grades": grades, "pooled_surrogate_fire_rate": pooled_fire_rate(draws),
         "median_k": median(all_k(draws)), "draws": [summarize_draw(d) for d in draws],
         "peak_rss_mb": (res or {}).get("peak_rss_mb"),
         "forecast_outcomes": out, "brier": brier(out)}
    dump(os.path.join(out_dir, GRADE), g)
    print("GRADE6C", head, json.dumps(grades), flush=True)
    return g


def selftest(n_surr=2, seed=7):
    """Tiny synthetic speakers through the pinned pipeline: checks the plumbing, not the science."""
    import numpy as np
    import stage6b as s6b
    bf = s6b._s6()._stage4()
    rng = np.random.default_rng(seed)
    a = 10
    trans = rng.dirichlet(np.ones(a) * 0.5, size=a)
    cdays = []
    for spk in range(4):
        for chap in range(2):
            utts = []
            for _ in range(40):
                x = int(rng.integers(a))
                u = [x]
                for _ in range(59):
                    x = int(rng.choice(a, p=trans[x]))
                    u.append(x)
                utts.append(tuple(u))
            cdays.append((str(100 + spk), str(chap), utts))
    real = s6b._verdict(bf, cdays, rng)
    rec = process_draw(bf, cdays, rng, real, n_surr)
    keys = ("real", "k", "surrogate_fires", "surrogate_gaps", "null", "grade")
    missing = [k for k in keys if k not in rec]
    print(f"selftest: speakers {len(rec['k'])} k {sorted(rec['k'].values())} surrogates "
          f"{len(rec['surrogate_fires'])} grade {rec['grade']} missing {missing}", flush=True)
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--data-dir", required=True)
    r.add_argument("--out-dir", required=True)
    r.add_argument("--seed", type=int, default=SEED)
    r.add_argument("--surr", type=int, default=N_SURR)
    r.add_argument("--budget-minutes", type=float, default=BUDGET_MINUTES)
    gp = sub.add_parser("grade")
    gp.add_argument("--out-dir", required=True)
    sub.add_parser("selftest")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        return run(a.data_dir, a.out_dir, a.seed, a.surr, a.budget_minutes)
    if a.cmd == "selftest":
        rec = selftest()
        return 0 if all(k in rec for k in ("k", "null", "grade")) else 1
    grade(a.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
