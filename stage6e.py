# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""birdsong-mi-decay-test, stage 6E (AMENDMENT-6E-STAGE6E-WORD-ORDER.md): at 1,000,000 phones read
English passes the composite MI-decay 'hierarchy' verdict (stage 6B, 4 of 5 draws) and beats
speaker-matched finite-memory surrogates (stage 6C). Does it still pass when word ORDER is
destroyed but the words themselves are kept?

For each of stage 6B's five 1M draws (the same chapters, regenerated exactly):
  R   the real chapters (must reproduce stage 6B's gaps)
  WU  words shuffled within each utterance (keeps every word, the utterance and its order in the
      chapter; destroys word order inside the sentence, so syntax and collocations)
  WC  words shuffled across the whole chapter (keeps the chapter's bag of words; destroys word
      order and utterance structure)
  PU  phones shuffled within each utterance (the 'phones within utterance' control of Sainburg,
      Mai and Gentner 2022, here under the calibrated verdict)
Word boundaries come from the 'words' tier of the same public TextGrids (LibriSpeech Alignments,
Zenodo 2619474); each phone belongs to the word interval that contains its midpoint.

Pinned code (stage6b.py, speech_stage6.py, bf_stage4.py, mi_decay.py) is fetched by gate6e.py
from commit f02fac1e93d11d7163cff4e315abc11b8032bfec. Word assignment, shuffles and decision
rules use only the standard library (any generator with .permutation(n) works), so their tests
run anywhere; numpy and the pinned modules are imported only in run() and selftest().
"""
import argparse
import bisect
import gc
import json
import math
import os
import sys
import time
import zipfile

SEED = 20261130
SEED_6B = 20261128
SIZE = 1000000
SIZE_R_INDEX = 2  # index of 1,000,000 in stage 6B's SIZES
REPS = 5
DRAWS = (0, 1, 2, 3, 4)
ARMS = ("R", "WU", "WC", "PU")
ARM_STREAM = {"WU": 8, "WC": 9, "PU": 10}
FIRE_MIN = 3
REPRO_MIN = 4
REPRO_TOL = 1e-6
MIN_AVAIL_MB = 2000
WAIT_MEM_MINUTES = 30
BUDGET_MINUTES = 600
WORD_TIERS = ("words", "word")
NOT_A_WORD = frozenset(["", "sil", "sp", "<eps>", "<sil>", "sil0", "noise"])
MAX_NO_TIER_FRAC = 0.01   # files without a word tier
MAX_NOWORD_FRAC = 0.02    # kept phones outside every word interval
MEAN_WORD_LEN = (2.0, 6.0)

# stage 6B D1 at 1,000,000 phones (same values as stages 6C and 6D)
D1_EXPECTED = {
    0: {"phones": 1002404, "gap": 25.942012854349286, "fire": True},
    1: {"phones": 1003868, "gap": 17.499565572817517, "fire": True},
    2: {"phones": 1003243, "gap": 26.270106174668513, "fire": True},
    3: {"phones": 1001275, "gap": 11.511413089803511, "fire": False},
    4: {"phones": 1001132, "gap": 28.789533383523917, "fire": True},
}

FORECASTS = (("Q1", 0.70), ("Q2", 0.15), ("Q3", 0.25), ("Q4", 0.90), ("Q5", 0.75),
             ("Q6", 0.85), ("Q7", 0.85), ("Q8", 0.45))

NOT_NEEDED, NEEDED = "WORD_ORDER_NOT_NEEDED", "WORD_ORDER_NEEDED"
RESULTS = "stage6e.json"
GRADE = "grade6e.json"


# ------------------------------------------------------------------ registered work order

def work_order():
    """[(arm, draw)]: per draw R first (it fixes the chapters), then WU, WC and PU."""
    return [(arm, d) for d in DRAWS for arm in ARMS]


def seed_for(arm, draw):
    if arm == "R":
        return [SEED_6B, 1, SIZE_R_INDEX, draw]
    return [SEED, ARM_STREAM[arm], draw]


# ------------------------------------------------------------------ word boundaries (stdlib)

def word_tier(tiers):
    """The word tier: named 'words' or 'word', else MFA's multi-speaker '<speaker> - words'."""
    for name in tiers:
        if name.strip().lower() in WORD_TIERS:
            return name
    for name in tiers:
        n = name.strip().lower()
        if any(n.endswith("- " + t) or n.endswith("-" + t) for t in WORD_TIERS):
            return name
    return None


def is_word(label):
    return (label or "").strip().lower() not in NOT_A_WORD


def assign_words(phone_ivs, word_ivs, normalize):
    """phone_ivs, word_ivs: [(xmin, xmax, label)]. Phones are kept exactly as the pinned loader
    keeps them (sorted by (xmin, xmax), label normalised, None dropped). Each kept phone joins the
    labelled word interval containing its midpoint; consecutive phones of the same interval form
    one word; a phone inside no word interval is a one-phone word.
    Returns (phones, word lengths, phones outside every word)."""
    ph = sorted(phone_ivs, key=lambda x: (x[0], x[1]))
    wd = sorted((float(a), float(b)) for a, b, lab in word_ivs if is_word(lab))
    starts = [a for a, _ in wd]
    phones, lengths, noword, prev = [], [], 0, None
    for a, b, lab in ph:
        p = normalize(lab)
        if p is None:
            continue
        m = (float(a) + float(b)) / 2.0
        j = bisect.bisect_right(starts, m) - 1
        if j < 0 or not (wd[j][0] <= m < wd[j][1]):
            j = None
        phones.append(p)
        if j is None:
            noword += 1
            lengths.append(1)
        elif j == prev:
            lengths[-1] += 1
        else:
            lengths.append(1)
        prev = j
    return phones, lengths, noword


def split_words(phones, lengths):
    """phone tuple + word lengths -> tuple of word tuples (lengths must add up exactly)."""
    out, k = [], 0
    for n in lengths:
        if n <= 0:
            raise ValueError("word length must be positive")
        out.append(tuple(phones[k:k + n]))
        k += n
    if k != len(phones):
        raise ValueError("word lengths add up to %d, not %d phones" % (k, len(phones)))
    return tuple(out)


def group_words(rows):
    """rows: [(speaker, chapter, utt_no, phone tuple, word lengths)] -> word-split chapters
    [(speaker, chapter, [utterance as tuple of word tuples])], sorted exactly as the pinned
    group_cdays sorts (speaker, chapter as integers; utterances by number; empty dropped)."""
    groups = {}
    for spk, chap, no, t, lens in rows:
        if t:
            groups.setdefault((spk, chap), []).append((no, split_words(t, lens)))
    out = []
    for key in sorted(groups, key=lambda k: (int(k[0]), int(k[1]))):
        out.append((key[0], key[1], [u for _, u in sorted(groups[key], key=lambda x: x[0])]))
    return out


def flatten(wchap):
    spk, chap, wutts = wchap
    return (spk, chap, [tuple(x for w in ws for x in w) for ws in wutts])


def shuffle_in_utterances(wchap, rng):
    """WU: word order permuted inside every utterance; utterances stay in order."""
    spk, chap, wutts = wchap
    out = []
    for ws in wutts:
        perm = [int(i) for i in rng.permutation(len(ws))]
        out.append(tuple(x for i in perm for x in ws[i]))
    return (spk, chap, out)


def shuffle_in_chapter(wchap, rng):
    """WC: all words of the chapter permuted; the chapter becomes one sequence (the pinned
    day_sequences joins a chapter's utterances into one sequence anyway)."""
    spk, chap, wutts = wchap
    words = [w for ws in wutts for w in ws]
    perm = [int(i) for i in rng.permutation(len(words))]
    return (spk, chap, [tuple(x for i in perm for x in words[i])])


def shuffle_phones_in_utterances(wchap, rng):
    """PU: phone order permuted inside every utterance (word boundaries ignored)."""
    spk, chap, wutts = wchap
    out = []
    for ws in wutts:
        u = [x for w in ws for x in w]
        perm = [int(i) for i in rng.permutation(len(u))]
        out.append(tuple(u[i] for i in perm))
    return (spk, chap, out)


SHUFFLES = {"WU": shuffle_in_utterances, "WC": shuffle_in_chapter, "PU": shuffle_phones_in_utterances}


def word_stats(wchaps):
    lens = [len(w) for _, _, wutts in wchaps for ws in wutts for w in ws]
    return {"words": len(lens), "phones": int(sum(lens)),
            "mean_word_len": (sum(lens) / len(lens)) if lens else None,
            "one_phone_words": sum(1 for x in lens if x == 1)}


def word_gate(same_as_6b, files, no_tier, kept, noword, mean_len):
    fails = []
    if not same_as_6b:
        fails.append("word-split chapters do not flatten to stage 6B's chapters")
    if files and no_tier > MAX_NO_TIER_FRAC * files:
        fails.append("%d of %d files without a word tier" % (no_tier, files))
    if kept and noword > MAX_NOWORD_FRAC * kept:
        fails.append("%d of %d phones outside every word" % (noword, kept))
    if mean_len is None or not MEAN_WORD_LEN[0] <= mean_len <= MEAN_WORD_LEN[1]:
        fails.append("mean word length %s outside %s" % (mean_len, MEAN_WORD_LEN))
    return fails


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
    """{arm: {"n": draws, "fires": n or None (None unless all REPS draws), "mean_gap": x}}."""
    res = {}
    for arm in ARMS:
        rs = [r for r in rows if r["arm"] == arm]
        draws = {r["draw"] for r in rs}
        gaps = [float(r["gap"]) for r in rs if r.get("gap") is not None
                and math.isfinite(float(r["gap"]))]
        res[arm] = {"n": len(draws),
                    "fires": (sum(1 for r in rs if r.get("fire_strong")) if len(draws) >= REPS
                              else None),
                    "fires_so_far": sum(1 for r in rs if r.get("fire_strong")),
                    "mean_gap": (sum(gaps) / len(gaps)) if gaps else None}
    return res


def n_repro(rows):
    return sum(1 for r in rows if r["arm"] == "R" and r.get("repro"))


def headline6e(loader_ok, c, repro_n):
    if not loader_ok:
        return "LOADER_STOP"
    fr, fwu = c["R"]["fires"], c["WU"]["fires"]
    if fr is None or fwu is None:
        return "INCOMPLETE"
    if repro_n < REPRO_MIN:
        return "UNREPRODUCED"
    if fr < FIRE_MIN:
        return "REAL_DID_NOT_FIRE"
    if fwu >= FIRE_MIN:
        return NOT_NEEDED
    if fwu <= 1:
        return NEEDED
    return "MIXED"


def _three_way(f, yes, no):
    if f is None:
        return "INCOMPLETE"
    if f >= FIRE_MIN:
        return yes
    if f <= 1:
        return no
    return "MIXED"


def secondary(c):
    """{"chapter": WC reading, "phones": PU reading}."""
    return {"chapter": _three_way(c["WC"]["fires"], "CHAPTER_WORD_BAG_SUFFICES", "UTTERANCES_NEEDED"),
            "phones": _three_way(c["PU"]["fires"], "UTTERANCE_PHONE_BAG_SUFFICES",
                                 "PHONE_ORDER_NEEDED")}


def paired_differences(rows, arm):
    """Per draw: gap of `arm` minus gap of R (both present and finite)."""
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


def forecast_outcomes(head, c, rows, word_ok):
    decided = head in (NOT_NEEDED, NEEDED, "MIXED")
    rr = [x for x in rows if x["arm"] == "R"]
    full = {a: c[a]["fires"] is not None and c[a]["mean_gap"] is not None for a in ARMS}
    return {
        "Q1": (head == NOT_NEEDED) if decided else None,
        "Q2": (head == NEEDED) if decided else None,
        "Q3": None if c["WC"]["fires"] is None else c["WC"]["fires"] >= FIRE_MIN,
        "Q4": None if len({x["draw"] for x in rr}) < REPS else all(bool(x.get("repro")) for x in rr),
        "Q5": (c["WU"]["mean_gap"] < c["R"]["mean_gap"]) if full["WU"] and full["R"] else None,
        "Q6": (c["WC"]["mean_gap"] < c["WU"]["mean_gap"]) if full["WC"] and full["WU"] else None,
        "Q7": word_ok,
        "Q8": None if c["PU"]["fires"] is None else c["PU"]["fires"] >= FIRE_MIN,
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
    if isinstance(o, bool):
        return o
    if hasattr(o, "tolist") and not isinstance(o, (str, bytes)):
        return plain(o.tolist())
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
        print("memory wait: %s MB available, need %s" % (mb, need), flush=True)
        time.sleep(60)


# ------------------------------------------------------------------ loading (pinned helpers)

def read_subset_words(zip_path, subset, s6):
    """Same pass over the zip as the pinned stage6b.read_subset (same member order, same phone
    codes in first-seen order), also reading each file's word tier.
    Returns (word-split chapters, phone rows for group_cdays, info)."""
    code, rows, prow = {}, [], []
    files = bad = no_tier = kept = noword = 0
    with zipfile.ZipFile(zip_path) as z:
        for n in z.namelist():
            p = s6.parse_member_name(n)
            if p is None or p[0] != subset:
                continue
            files += 1
            tiers = s6.parse_textgrid(s6.decode_bytes(z.read(n)))
            pname = s6.phone_tier(tiers)
            if pname is None:
                bad += 1
                continue
            wname = word_tier(tiers)
            if wname is None:
                no_tier += 1
            ph, lens, nw = assign_words(tiers[pname], tiers[wname] if wname else [],
                                        s6.normalize_phone)
            if not ph:
                continue
            kept += len(ph)
            noword += nw
            t = tuple(code.setdefault(x, len(code)) for x in ph)
            rows.append((p[1], p[2], p[3], t, tuple(lens)))
            prow.append((p[1], p[2], p[3], t))
    wdays = group_words(rows)
    info = {"files": files, "bad": bad, "no_word_tier": no_tier, "phones_kept": kept,
            "phones_outside_words": noword, "n_labels": len(code), "labels": sorted(code)}
    return wdays, prow, info


# ------------------------------------------------------------------ the computation

def score(bf, s6b, sub, rng):
    v = s6b._verdict(bf, sub, rng)
    return {k: v.get(k) for k in ("fire_strong", "best", "gap", "n_points", "w", "aicc", "sig")}


def run(data_dir, out_dir, budget_minutes=BUDGET_MINUTES):
    import numpy as np
    import stage6b as s6b
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, RESULTS)
    t0 = time.time()
    s6 = s6b._s6()
    bf = s6._stage4()
    zip_path, zinfo = s6.fetch_zip(data_dir)
    cdays6b, rd = s6b.read_subset(zip_path, s6b.PRIMARY, s6)
    desc = s6.describe6(cdays6b)
    fails = s6b.gate6b(zinfo["md5_ok"], rd, desc)
    wdays, prow, winfo = read_subset_words(zip_path, s6b.PRIMARY, s6)
    same = [flatten(w) for w in wdays] == [tuple(c) for c in cdays6b] \
        and s6b.group_cdays(prow) == cdays6b
    ws = word_stats(wdays)
    wfails = word_gate(same, winfo["files"], winfo["no_word_tier"], winfo["phones_kept"],
                       winfo["phones_outside_words"], ws["mean_word_len"])
    del prow
    res = {"amendment": "AMENDMENT-6E-STAGE6E-WORD-ORDER.md", "size": SIZE,
           "budget_minutes": budget_minutes, "loader_ok": not fails and not wfails,
           "gate_failures": fails, "word_gate_failures": wfails, "word_ok": not wfails,
           "same_as_6b": same, "describe": desc, "words": ws, "word_info": winfo,
           "zenodo_md5_ok": zinfo.get("md5_ok"), "rows": [], "stopped": None}
    dump(path, res)
    print("LOADER", "OK" if res["loader_ok"] else "STOP %s %s" % (fails, wfails), desc, ws,
          flush=True)
    if not res["loader_ok"]:
        return 0
    wmap = {(s, c): w for s, c, w in ((x[0], x[1], x) for x in wdays)}
    chapters = {}
    longest = 0.0
    for arm, draw in work_order():
        elapsed = time.time() - t0
        if elapsed / 60.0 > budget_minutes or (elapsed + longest) / 60.0 > budget_minutes:
            res["stopped"] = "budget"
            print("budget: not starting %s %s (%.0fs)" % (arm, draw, elapsed), flush=True)
            break
        ok, mb = wait_for_memory()
        if not ok:
            res["stopped"] = "memory"
            print("MEMORY_STOP before %s %s: %s MB available" % (arm, draw, mb), flush=True)
            break
        tv = time.time()
        rng = np.random.default_rng(seed_for(arm, draw))
        if arm == "R":
            sub, tot = s6b.sample_chapters(cdays6b, SIZE, rng)
            chapters[draw] = [(x[0], x[1]) for x in sub]
            phones = int(tot)
        else:
            keys = chapters.get(draw)
            if keys is None:  # R normally runs first for the same draw
                base, _ = s6b.sample_chapters(cdays6b, SIZE, np.random.default_rng(seed_for("R", draw)))
                keys = chapters[draw] = [(x[0], x[1]) for x in base]
            fn = SHUFFLES[arm]
            sub = [fn(wmap[k], rng) for k in keys]
            phones = sum(len(u) for _, _, us in sub for u in us)
        v = score(bf, s6b, sub, rng)
        row = {"arm": arm, "size": SIZE, "draw": draw, "phones": phones,
               "chapters": len(sub), "speakers": len({x[0] for x in sub})}
        row.update(v)
        if arm == "R":
            row["repro"] = repro_ok(draw, phones, v.get("gap"))
        row["seconds"] = round(time.time() - tv, 1)
        row["avail_mb_at_start"] = mb
        res["rows"].append(row)
        res["peak_rss_mb"] = peak_rss_mb()
        res["elapsed_s"] = round(time.time() - t0, 1)
        dump(path, res)
        print("%s draw=%s phones=%s chapters=%s fire=%s best=%s gap=%s%s (%.0fs, peak %s MB)" % (
            arm, draw, phones, len(sub), v.get("fire_strong"), v.get("best"), v.get("gap"),
            (" repro=%s" % row["repro"]) if arm == "R" else "", time.time() - t0,
            res["peak_rss_mb"]), flush=True)
        longest = max(longest, time.time() - tv)
        del sub
        if arm == ARMS[-1]:
            chapters.pop(draw, None)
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
    word_ok = None if not res or "word_ok" not in res else bool(res["word_ok"])
    c = cells(rows)
    head = headline6e(loader_ok, c, n_repro(rows))
    out = forecast_outcomes(head, c, rows, word_ok)
    g = {"headline": head, "secondary": secondary(c), "cells": c,
         "wu_minus_r": paired_differences(rows, "WU"), "wc_minus_r": paired_differences(rows, "WC"),
         "pu_minus_r": paired_differences(rows, "PU"),
         "repro": {str(x["draw"]): x.get("repro") for x in rows if x["arm"] == "R"},
         "n_rows": len(rows), "stopped": (res or {}).get("stopped"),
         "peak_rss_mb": (res or {}).get("peak_rss_mb"),
         "forecast_outcomes": out, "brier": brier(out)}
    dump(os.path.join(out_dir, GRADE), g)
    print("GRADE6E", head, json.dumps(g["secondary"]), flush=True)
    return g


def selftest(seed=7):
    """Tiny synthetic word-structured chapters through every arm and the pinned verdict:
    checks the plumbing, not the science."""
    import numpy as np
    import stage6b as s6b
    bf = s6b._s6()._stage4()
    rng = np.random.default_rng(seed)
    lex = [tuple(int(x) for x in rng.integers(0, 12, size=int(rng.integers(1, 6)))) for _ in range(60)]
    wdays = []
    for spk in range(4):
        for chap in range(2):
            utts = []
            for _ in range(40):
                utts.append(tuple(lex[int(i)] for i in rng.integers(0, len(lex), size=20)))
            wdays.append((str(100 + spk), str(chap), utts))
    out = {}
    for arm, sub in (("R", [flatten(w) for w in wdays]),
                     ("WU", [shuffle_in_utterances(w, rng) for w in wdays]),
                     ("WC", [shuffle_in_chapter(w, rng) for w in wdays]),
                     ("PU", [shuffle_phones_in_utterances(w, rng) for w in wdays])):
        v = score(bf, s6b, sub, rng)
        out[arm] = {"phones": sum(len(u) for _, _, us in sub for u in us), "gap": v.get("gap"),
                    "best": v.get("best")}
    same = len({o["phones"] for o in out.values()}) == 1
    print("selftest:", json.dumps(plain(out)), "same phones:", same, flush=True)
    return out if same else {}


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
        return 0 if all(k in out for k in ARMS) else 1
    grade(a.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
