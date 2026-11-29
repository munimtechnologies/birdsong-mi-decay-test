# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""birdsong-mi-decay-test, stage 6D (AMENDMENT-6D-STAGE6D-SPEAKERS.md): stage 6B found that the
composite MI-decay verdict fires on read English only from about 1,000,000 phones. Is that about
the amount of data, the number of speakers, the length of each sequence, or the order of
utterances? Four arms on LibriSpeech train-clean-100 separate them:

  B  all 251 speakers, one run each, cut into 800-phone pieces, N = 200k, 500k, 1M, 2M
  F  30 random speakers, same pieces, N = 100k, 200k, 300k
  R  stage 6B's 1M draws regenerated exactly (whole chapters)
  C  R's chapters cut into 800-phone pieces (no reordering)
  U  R's chapters whole, utterance order permuted within each chapter

Pinned code (stage6b.py, speech_stage6.py, bf_stage4.py, mi_decay.py) is fetched by gate6d.py
from commit f02fac1e93d11d7163cff4e315abc11b8032bfec. The sampling helpers and decision rules
use only the standard library (any generator with .permutation(n) and .integers(n) works), so
their tests run anywhere; numpy and the pinned modules are imported only in run() and selftest().
"""
import argparse
import gc
import json
import math
import os
import sys
import time

SEED = 20261129
SEED_6B = 20261128
SIZES_B = (200000, 500000, 1000000, 2000000)
SIZES_F = (100000, 200000, 300000)
SIZE_R = 1000000
SIZE_R_INDEX = 2  # index of 1,000,000 in stage 6B's SIZES
N_FEW = 30
PIECE = 800
REPS = 5
DRAWS = (0, 1, 2, 3, 4)
FIRE_MIN = 3
MIN_AVAIL_MB = 2000
WAIT_MEM_MINUTES = 30
BUDGET_MINUTES = 720
REPRO_TOL = 1e-6
ARM_STREAM = {"B": 4, "F": 5, "U": 6, "C": 7}

# stage 6B D1 at 1,000,000 phones (same values as stage 6C's D1_EXPECTED)
D1_EXPECTED = {
    0: {"phones": 1002404, "gap": 25.942012854349286, "fire": True},
    1: {"phones": 1003868, "gap": 17.499565572817517, "fire": True},
    2: {"phones": 1003243, "gap": 26.270106174668513, "fire": True},
    3: {"phones": 1001275, "gap": 11.511413089803511, "fire": False},
    4: {"phones": 1001132, "gap": 28.789533383523917, "fire": True},
}

FORECASTS = (("Q1", 0.40), ("Q2", 0.08), ("Q3", 0.30), ("Q4", 0.85), ("Q5", 0.40),
             ("Q6", 0.35), ("Q7", 0.92), ("Q8", 0.80))

SIZE_DRIVES, SPEAKERS_DRIVE, CUT_BREAKS = "SIZE_DRIVES", "SPEAKERS_DRIVE", "CUT_BREAKS_VERDICT"
RESULTS = "stage6d.json"
GRADE = "grade6d.json"


# ------------------------------------------------------------------ the registered work order

def work_order():
    """[(arm, size, draw)] in the registered order."""
    out = [("B", 200000, r) for r in DRAWS]
    out += [("F", 200000, r) for r in DRAWS]
    out += [("B", 1000000, r) for r in DRAWS]
    for r in DRAWS:
        out += [("R", SIZE_R, r), ("C", SIZE_R, r), ("U", SIZE_R, r)]
    out += [("B", 500000, r) for r in DRAWS]
    out += [("B", 2000000, r) for r in DRAWS]
    out += [("F", 100000, r) for r in DRAWS]
    out += [("F", 300000, r) for r in DRAWS]
    return out


def seed_for(arm, size, draw):
    """Seed list for numpy default_rng, as registered."""
    if arm == "B":
        return [SEED, ARM_STREAM["B"], SIZES_B.index(size), draw]
    if arm == "F":
        return [SEED, ARM_STREAM["F"], SIZES_F.index(size), draw]
    if arm == "R":
        return [SEED_6B, 1, SIZE_R_INDEX, draw]
    if arm in ("C", "U"):
        return [SEED, ARM_STREAM[arm], draw]
    raise ValueError(arm)


# ------------------------------------------------------------------ sampling helpers (stdlib)

def speakers_of(cdays):
    """{speaker: [indices of that speaker's chapters in cdays]}"""
    idx = {}
    for i, (spk, _chap, _utts) in enumerate(cdays):
        idx.setdefault(spk, []).append(i)
    return idx


def cut_run(utts, piece=PIECE):
    """Cut consecutive whole utterances into pieces of at least `piece` phones; a remainder
    shorter than piece // 2 is joined to the piece before it. Returns a list of utterance lists."""
    pieces, cur, n = [], [], 0
    for u in utts:
        cur.append(u)
        n += len(u)
        if n >= piece:
            pieces.append(cur)
            cur, n = [], 0
    if cur:
        if pieces and n < piece // 2:
            pieces[-1].extend(cur)
        else:
            pieces.append(cur)
    return pieces


def take_from_speaker(cdays, chap_idx, share, rng):
    """One run of whole utterances from one speaker with at least `share` phones (all of the
    speaker's phones if fewer). Chapters in a random order form a ring; the run starts at a random
    utterance and walks forward. Returns (runs, phones, short) where runs are lists of utterances,
    split at every chapter change or wrap so no run joins non-adjacent utterances."""
    order = [chap_idx[int(i)] for i in rng.permutation(len(chap_idx))]
    ring = [(ci, ui) for ci in order for ui in range(len(cdays[ci][2]))]
    total = sum(len(cdays[ci][2][ui]) for ci, ui in ring)
    if total <= share:
        return [list(cdays[ci][2]) for ci in order], total, total < share
    start = int(rng.integers(len(ring)))
    runs, cur, prev, got, k = [], None, None, 0, 0
    while got < share:
        ci, ui = ring[(start + k) % len(ring)]
        if prev is None or ci != prev[0] or ui != prev[1] + 1:
            cur = []
            runs.append(cur)
        u = cdays[ci][2][ui]
        cur.append(u)
        got += len(u)
        prev = (ci, ui)
        k += 1
    return runs, got, False


def balanced_sample(cdays, size, rng, speakers=None, piece=PIECE):
    """Every listed speaker (all by default, in numeric order) gives one run of ceil(size / S)
    phones, cut into pieces. Returns (pieces as cdays-style tuples, info)."""
    idx = speakers_of(cdays)
    spks = sorted(idx if speakers is None else speakers, key=int)
    share = -(-int(size) // len(spks))
    out, total, short = [], 0, 0
    for s in spks:
        runs, n, sh = take_from_speaker(cdays, idx[s], share, rng)
        total += n
        short += int(sh)
        for run in runs:
            for p in cut_run(run, piece):
                out.append((s, "%s.%d" % (s, len(out)), p))
    return out, {"phones": total, "speakers": len(spks), "share": share, "short": short}


def pick_speakers(cdays, n, rng):
    spks = sorted(speakers_of(cdays), key=int)
    perm = [int(i) for i in rng.permutation(len(spks))]
    return sorted([spks[i] for i in perm[:n]], key=int)


def cut_chapters(cdays, piece=PIECE):
    """Each chapter cut into consecutive pieces in its own order (nothing reordered)."""
    out = []
    for s, c, utts in cdays:
        for j, p in enumerate(cut_run(list(utts), piece)):
            out.append((s, "%s.%d" % (c, j), p))
    return out


def shuffle_utterances(cdays, rng):
    """Chapters kept whole; utterance order permuted within each chapter."""
    out = []
    for s, c, utts in cdays:
        perm = [int(i) for i in rng.permutation(len(utts))]
        out.append((s, c, [utts[i] for i in perm]))
    return out


def describe_sample(cdays):
    lens = [sum(len(u) for u in utts) for _, _, utts in cdays]
    return {"phones": int(sum(lens)), "sequences": len(lens),
            "speakers": len({s for s, _, _ in cdays}),
            "mean_seq_len": (sum(lens) / len(lens)) if lens else None,
            "min_seq_len": min(lens) if lens else None}


# ------------------------------------------------------------------ decision rules (stdlib)

def repro_ok(draw, phones, gap):
    exp = D1_EXPECTED.get(draw)
    if exp is None or gap is None or phones is None:
        return False
    try:
        g = float(gap)
    except (TypeError, ValueError):
        return False
    if not math.isfinite(g):
        return False
    return int(phones) == exp["phones"] and abs(g - exp["gap"]) <= REPRO_TOL * max(1.0, abs(exp["gap"]))


def cells(rows):
    """{(arm, size): {"fires": n or None, "n": rows, "mean_gap": x}} over completed rows.
    fires is None unless all REPS draws are present (cell incomplete)."""
    out = {}
    for row in rows:
        out.setdefault((row["arm"], int(row["size"])), []).append(row)
    res = {}
    for key, rs in out.items():
        draws = {r["draw"] for r in rs}
        gaps = [float(r["gap"]) for r in rs if r.get("gap") is not None
                and math.isfinite(float(r["gap"]))]
        res[key] = {"n": len(draws),
                    "fires": (sum(1 for r in rs if r.get("fire_strong")) if len(draws) >= REPS
                              else None),
                    "fires_so_far": sum(1 for r in rs if r.get("fire_strong")),
                    "mean_gap": (sum(gaps) / len(gaps)) if gaps else None}
    return res


def _f(c, arm, size):
    x = c.get((arm, size))
    return None if x is None else x["fires"]


def headline6d(loader_ok, c):
    if not loader_ok:
        return "LOADER_STOP"
    b200, b1m, b2m = _f(c, "B", 200000), _f(c, "B", 1000000), _f(c, "B", 2000000)
    f200, fc = _f(c, "F", 200000), _f(c, "C", SIZE_R)
    if b200 is not None and b200 >= FIRE_MIN:
        if f200 is None:
            return "INCOMPLETE"
        if f200 <= 1:
            return SPEAKERS_DRIVE
    if b200 is not None and b1m is not None and b200 <= 1 and b1m >= FIRE_MIN:
        return SIZE_DRIVES
    if b1m is not None and b2m is not None and fc is not None and b1m <= 1 and b2m <= 2 and fc <= 1:
        return CUT_BREAKS
    if None not in (b200, b1m, b2m, f200, fc):
        return "MIXED"
    return "INCOMPLETE"


def secondary(c):
    fu, fc = _f(c, "U", SIZE_R), _f(c, "C", SIZE_R)
    if fu is None:
        order = "INCOMPLETE"
    else:
        order = "ORDER_CARRIES_TAIL" if fu <= 1 else ("ORDER_NOT_NEEDED" if fu >= FIRE_MIN
                                                       else "ORDER_MIXED")
    if fc is None:
        ctx = "INCOMPLETE"
    else:
        ctx = "LONG_CONTEXT_NEEDED" if fc <= 1 else ("PIECES_SUFFICE" if fc >= FIRE_MIN
                                                     else "CONTEXT_MIXED")
    return {"order": order, "context": ctx}


def paired_differences(rows, arm):
    """Per draw: gap of `arm` minus gap of R (both must be present and finite)."""
    r = {x["draw"]: x.get("gap") for x in rows if x["arm"] == "R"}
    out = {}
    for x in rows:
        if x["arm"] != arm:
            continue
        a, b = x.get("gap"), r.get(x["draw"])
        if a is None or b is None:
            continue
        if math.isfinite(float(a)) and math.isfinite(float(b)):
            out[str(x["draw"])] = float(a) - float(b)
    return out


def forecast_outcomes(head, c, rows):
    decided = head not in ("INCOMPLETE", "LOADER_STOP")
    f200, fc, fu = _f(c, "F", 200000), _f(c, "C", SIZE_R), _f(c, "U", SIZE_R)
    rr = [x for x in rows if x["arm"] == "R"]
    b2 = c.get(("B", 2000000))
    b0 = c.get(("B", 200000))
    q8 = None
    if b2 and b0 and b2["fires"] is not None and b0["fires"] is not None \
            and b2["mean_gap"] is not None and b0["mean_gap"] is not None:
        q8 = b2["mean_gap"] > b0["mean_gap"]
    return {
        "Q1": (head == SIZE_DRIVES) if decided else None,
        "Q2": (head == SPEAKERS_DRIVE) if decided else None,
        "Q3": (head == CUT_BREAKS) if decided else None,
        "Q4": None if f200 is None else f200 <= 1,
        "Q5": None if fc is None else fc >= FIRE_MIN,
        "Q6": None if fu is None else fu >= FIRE_MIN,
        "Q7": None if not rr else all(bool(x.get("repro")) for x in rr),
        "Q8": q8,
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


# ------------------------------------------------------------------ io helpers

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
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    except Exception:  # noqa: BLE001
        return None


def plain(o):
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


# ------------------------------------------------------------------ the computation

def build_sample(arm, size, draw, cdays, s6b, rng, r_cache):
    """The registered sample for one cell draw. R's chapters are cached for C and U."""
    if arm == "B":
        return balanced_sample(cdays, size, rng)
    if arm == "F":
        chosen = pick_speakers(cdays, N_FEW, rng)
        sub, info = balanced_sample(cdays, size, rng, speakers=chosen)
        info["chosen"] = chosen
        return sub, info
    if arm == "R":
        sub, tot = s6b.sample_chapters(cdays, SIZE_R, rng)
        r_cache[draw] = sub
        return sub, {"phones": int(tot), "speakers": len({x[0] for x in sub})}
    base = r_cache.get(draw)
    if base is None:  # R normally runs first for the same draw; regenerate its chapters if not
        import numpy as np
        base, _ = s6b.sample_chapters(cdays, SIZE_R, np.random.default_rng(seed_for("R", SIZE_R, draw)))
        r_cache[draw] = base
    if arm == "C":
        sub = cut_chapters(base)
    else:
        sub = shuffle_utterances(base, rng)
    return sub, {"phones": describe_sample(sub)["phones"], "speakers": len({x[0] for x in sub})}


def score(bf, s6b, sub, rng):
    v = s6b._verdict(bf, sub, rng)
    return {k: v.get(k) for k in ("fire_strong", "best", "gap", "n_points", "w", "aicc", "sig")}


def run(data_dir, out_dir, budget_minutes=BUDGET_MINUTES, order=None):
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
    res = {"amendment": "AMENDMENT-6D-STAGE6D-SPEAKERS.md", "piece": PIECE,
           "budget_minutes": budget_minutes, "loader_ok": not fails, "gate_failures": fails,
           "describe": desc, "zenodo_md5_ok": info.get("md5_ok"), "rows": [], "stopped": None}
    dump(path, res)
    print("LOADER", "OK" if not fails else f"STOP {fails}", desc, flush=True)
    if fails:
        return 0
    r_cache = {}
    longest = 0.0
    for arm, size, draw in (order or work_order()):
        elapsed = time.time() - t0
        if elapsed / 60.0 > budget_minutes or (elapsed + longest) / 60.0 > budget_minutes:
            res["stopped"] = "budget"
            print(f"budget: not starting {arm} {size} {draw} ({elapsed:.0f}s)", flush=True)
            break
        ok, mb = wait_for_memory()
        if not ok:
            res["stopped"] = "memory"
            print(f"MEMORY_STOP before {arm} {size} {draw}: {mb} MB available", flush=True)
            break
        tv = time.time()
        rng = np.random.default_rng(seed_for(arm, size, draw))
        sub, sinfo = build_sample(arm, size, draw, cdays, s6b, rng, r_cache)
        v = score(bf, s6b, sub, rng)
        row = {"arm": arm, "size": size, "draw": draw}
        row.update(sinfo)
        d = describe_sample(sub)
        row.update({"sequences": d["sequences"], "mean_seq_len": d["mean_seq_len"],
                    "min_seq_len": d["min_seq_len"]})
        row.update(v)
        if arm == "R":
            row["repro"] = repro_ok(draw, row.get("phones"), v.get("gap"))
        row["seconds"] = round(time.time() - tv, 1)
        row["avail_mb_at_start"] = mb
        res["rows"].append(row)
        res["peak_rss_mb"] = peak_rss_mb()
        res["elapsed_s"] = round(time.time() - t0, 1)
        dump(path, res)
        print(f"{arm} N={size} draw={draw} phones={row.get('phones')} seqs={d['sequences']} "
              f"spk={row.get('speakers')} fire={v.get('fire_strong')} best={v.get('best')} "
              f"gap={v.get('gap')}" + (f" repro={row['repro']}" if arm == "R" else "")
              + f" ({time.time() - t0:.0f}s, peak {res['peak_rss_mb']} MB)", flush=True)
        longest = max(longest, time.time() - tv)
        del sub
        if arm == "U":
            r_cache.pop(draw, None)
        gc.collect()
    res["elapsed_s"] = round(time.time() - t0, 1)
    dump(path, res)
    print("run finished", res["stopped"] or "all cells", flush=True)
    return 0


def grade(out_dir):
    path = os.path.join(out_dir, RESULTS)
    res = None
    if os.path.exists(path):
        with open(path) as fh:
            res = json.load(fh)
    loader_ok = bool(res and res.get("loader_ok"))
    rows = (res or {}).get("rows", [])
    c = cells(rows)
    head = headline6d(loader_ok, c)
    out = forecast_outcomes(head, c, rows)
    table = [{"arm": a, "size": n, "draws": v["n"], "fires": v["fires"],
              "fires_so_far": v["fires_so_far"], "mean_gap": v["mean_gap"]}
             for (a, n), v in sorted(c.items())]
    g = {"headline": head, "secondary": secondary(c), "cells": table,
         "u_minus_r": paired_differences(rows, "U"), "c_minus_r": paired_differences(rows, "C"),
         "repro": {str(x["draw"]): x.get("repro") for x in rows if x["arm"] == "R"},
         "n_rows": len(rows), "stopped": (res or {}).get("stopped"),
         "peak_rss_mb": (res or {}).get("peak_rss_mb"),
         "forecast_outcomes": out, "brier": brier(out)}
    dump(os.path.join(out_dir, GRADE), g)
    print("GRADE6D", head, json.dumps(g["secondary"]), flush=True)
    return g


def selftest(seed=7):
    """Tiny synthetic speakers through every arm's sample builder and the pinned verdict:
    checks the plumbing, not the science."""
    import numpy as np
    import stage6b as s6b
    bf = s6b._s6()._stage4()
    rng = np.random.default_rng(seed)
    a = 10
    trans = rng.dirichlet(np.ones(a) * 0.5, size=a)
    cdays = []
    for spk in range(6):
        for chap in range(2):
            utts = []
            for _ in range(30):
                x = int(rng.integers(a))
                u = [x]
                for _ in range(59):
                    x = int(rng.choice(a, p=trans[x]))
                    u.append(x)
                utts.append(tuple(u))
            cdays.append((str(100 + spk), str(chap), utts))
    out = {}
    samples = {"B": balanced_sample(cdays, 6000, rng),
               "F": balanced_sample(cdays, 3000, rng, speakers=pick_speakers(cdays, 3, rng))}
    for arm in ("B", "F"):
        sub, info = samples[arm]
        v = score(bf, s6b, sub, rng)
        out[arm] = {"phones": info["phones"], "speakers": info["speakers"],
                    "sequences": len(sub), "gap": v.get("gap"), "best": v.get("best")}
    base = cdays[:4]
    for arm, sub in (("C", cut_chapters(base)), ("U", shuffle_utterances(base, rng))):
        v = score(bf, s6b, sub, rng)
        out[arm] = {"phones": describe_sample(sub)["phones"], "sequences": len(sub),
                    "gap": v.get("gap"), "best": v.get("best")}
    print("selftest:", json.dumps(plain(out)), flush=True)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--data-dir", required=True)
    r.add_argument("--out-dir", required=True)
    r.add_argument("--budget-minutes", type=float, default=BUDGET_MINUTES)
    gp = sub.add_parser("grade")
    gp.add_argument("--out-dir", required=True)
    sub.add_parser("selftest")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        return run(a.data_dir, a.out_dir, a.budget_minutes)
    if a.cmd == "selftest":
        out = selftest()
        return 0 if all(k in out for k in ("B", "F", "C", "U")) else 1
    grade(a.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
