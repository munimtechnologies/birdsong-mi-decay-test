# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""birdsong-mi-decay-test, stage 6F (AMENDMENT-6F-STAGE6F-WORD-NGRAM.md): stage 6E found that the
composite MI-decay 'hierarchy' verdict on 1,000,000 phones of read English needs the order of words
inside utterances. Is a finite-state chain over WORDS enough to make it fire?

For each of stage 6B's five 1M draws (the same chapters, regenerated exactly):
  R    the real chapters (must reproduce stage 6B's gaps)
  W1   word unigram copies    } each fitted on the train-clean-100 chapters NOT in the draw
  W2   word bigram copies     } (cross-fitted, so no copy can repeat the draw's own text), with
  W3   word trigram copies    } interpolated absolute discounting (D = 0.75); every chapter keeps
  W3C  W3 plus the chapter's own word frequencies at the unigram level (lambda = 0.5): 'topic'
       its utterances and each utterance keeps its number of words; a word is the phone string
       it was aligned to.
Two copies (rep 0, 1) per arm and draw. Words come from stage6e.read_subset_words (the registered
stage-6E word loader, public on GitHub main and checked by gate6f.py).

The n-gram model, the generator and the decision rules use only the standard library, so their
tests run anywhere; numpy, stage6e and the pinned modules are imported only in run().
"""
import argparse
import bisect
import gc
import json
import math
import os
import random
import sys
import time

SEED = 20261201
SEED_6B = 20261128
SIZE = 1000000
SIZE_R_INDEX = 2
DRAWS = (0, 1, 2, 3, 4)
REPS = (0, 1)
ARMS = ("R", "W1", "W2", "W3", "W3C")
SURR = ("W1", "W2", "W3", "W3C")
ORDER_OF = {"W1": 1, "W2": 2, "W3": 3, "W3C": 3}
ARM_STREAM = {"W1": 11, "W2": 12, "W3": 13, "W3C": 14}
D_DISCOUNT = 0.75
LAMBDA_TOPIC = 0.5
BOS = -1
N_SURR = len(DRAWS) * len(REPS)   # 10 copies per surrogate arm
SUFFICE_MIN = 6                   # of 10
EXCEED_MAX = 2                    # of 10
EXCEED_DRAWS = 4                  # of 5 draws where the real gap beats both copies
FIRE_MIN = 3                      # of 5 real draws
REPRO_MIN = 4
REPRO_TOL = 1e-6
MIN_AVAIL_MB = 2000
WAIT_MEM_MINUTES = 30
BUDGET_MINUTES = 600

D1_EXPECTED = {
    0: {"phones": 1002404, "gap": 25.942012854349286},
    1: {"phones": 1003868, "gap": 17.499565572817517},
    2: {"phones": 1003243, "gap": 26.270106174668513},
    3: {"phones": 1001275, "gap": 11.511413089803511},
    4: {"phones": 1001132, "gap": 28.789533383523917},
}

FORECASTS = (("Q1", 0.30), ("Q2", 0.45), ("Q3", 0.35), ("Q4", 0.90), ("Q5", 0.95),
             ("Q6", 0.65), ("Q7", 0.80), ("Q8", 0.70))

SUFFICES, EXCEEDS = "WORD_TRIGRAM_SUFFICES", "EXCEEDS_WORD_TRIGRAM"
RESULTS = "stage6f.json"
GRADE = "grade6f.json"


# ------------------------------------------------------------------ registered work order

def work_order():
    """[(arm, draw, rep)]: per draw R first (it fixes the chapters), then rep 0 of W1, W2, W3,
    W3C, then rep 1 of the same."""
    out = []
    for d in DRAWS:
        out.append(("R", d, 0))
        for rep in REPS:
            for arm in SURR:
                out.append((arm, d, rep))
    return out


def seed_for(arm, draw, rep=0):
    if arm == "R":
        return [SEED_6B, 1, SIZE_R_INDEX, draw]
    return [SEED, ARM_STREAM[arm], draw, rep]


# ------------------------------------------------------------------ word n-gram model (stdlib)

class NGram:
    """Counts of orders 1..order over utterances of word ids (each utterance padded on the left
    with order-1 BOS symbols). Interpolated absolute discounting:
      P_n(w|h) = max(c(h,w) - D, 0) / c(h) + D * N1+(h) / c(h) * P_{n-1}(w|h'),  c(h) > 0
      P_n(w|h) = P_{n-1}(w|h'),                                                    c(h) = 0
    Sampling uses unsmoothed counts at order 1 (or a mixture with a chapter's own word list);
    log-probabilities use add-one counts over a given vocabulary size at order 1."""

    def __init__(self, order, discount=D_DISCOUNT):
        if order < 1:
            raise ValueError("order must be at least 1")
        self.order = order
        self.D = float(discount)
        self.counts = [None] + [dict() for _ in range(order)]
        self.tokens = 0
        self._tab = {}

    def fit(self, utterances):
        k = self.order - 1
        for u in utterances:
            padded = [BOS] * k + list(u)
            for i in range(k, len(padded)):
                w = padded[i]
                for n in range(1, self.order + 1):
                    ctx = tuple(padded[i - n + 1:i])
                    d = self.counts[n].get(ctx)
                    if d is None:
                        d = self.counts[n][ctx] = {}
                    d[w] = d.get(w, 0) + 1
                self.tokens += 1
        self._tab = {}
        return self

    def n_contexts(self, n):
        return len(self.counts[n])

    def table(self, n, ctx):
        """(words, cumulative weights, c(h)) for order n and context ctx, or None if unseen.
        Weights are c(h,w) - D for n > 1 and c(w) for n = 1."""
        key = (n, ctx)
        t = self._tab.get(key)
        if t is not None:
            return t
        d = self.counts[n].get(ctx)
        if not d:
            return None
        words = sorted(d)
        cum, s = [], 0.0
        for w in words:
            s += (d[w] - self.D) if n > 1 else float(d[w])
            cum.append(s)
        t = (words, cum, float(sum(d.values())))
        self._tab[key] = t
        return t

    def sample(self, hist, n, r, bag=None, lam=LAMBDA_TOPIC):
        """One word from the order-n model given the history tuple `hist` (at least n-1 items,
        BOS-padded). r: random.Random. bag: optional list of word ids mixed in at order 1."""
        for m in range(n, 1, -1):
            ctx = tuple(hist[len(hist) - (m - 1):])
            t = self.table(m, ctx)
            if t is None:
                continue
            words, cum, ch = t
            u = r.random() * ch
            if u < cum[-1]:
                return words[bisect.bisect_right(cum, u)]
        if bag and r.random() < lam:
            return bag[int(r.random() * len(bag))]
        words, cum, _ = self.table(1, ())
        u = r.random() * cum[-1]
        return words[bisect.bisect_right(cum, u)]

    def prob(self, w, hist, n, vocab_size):
        """Interpolated probability of w after `hist` under the order-n model (order 1:
        add-one over vocab_size types)."""
        uni = self.counts[1].get((), {})
        p = (uni.get(w, 0) + 1.0) / (self.tokens + float(vocab_size))
        for m in range(2, n + 1):
            ctx = tuple(hist[len(hist) - (m - 1):])
            t = self.table(m, ctx)
            if t is None:
                continue
            d = self.counts[m][ctx]
            ch = t[2]
            p = max(d.get(w, 0) - self.D, 0.0) / ch + self.D * len(d) / ch * p
        return p

    def cross_entropy(self, utterances, n, vocab_size):
        """Mean -log2 P per word of the given utterances under the order-n model."""
        k = self.order - 1
        tot, cnt = 0.0, 0
        for u in utterances:
            hist = [BOS] * k
            for w in u:
                tot -= math.log2(self.prob(w, hist, n, vocab_size))
                cnt += 1
                hist.append(w)
        return (tot / cnt) if cnt else None


def generate_utterances(model, n, lengths, r, bag=None, lam=LAMBDA_TOPIC):
    """Word-id lists with the given lengths (in words), each started from BOS."""
    k = model.order - 1
    out = []
    for L in lengths:
        hist = [BOS] * k
        seq = []
        for _ in range(L):
            w = model.sample(hist, n, r, bag, lam)
            seq.append(w)
            hist.append(w)
        out.append(seq)
    return out


def to_phones(word_ids, id2word):
    return tuple(x for w in word_ids for x in id2word[w])


def index_words(wdays):
    """wdays: [(spk, chap, [utterance as tuple of word tuples])] ->
    (id2word list, {(spk, chap): [utterance as list of word ids]})."""
    ids, id2word, chaps = {}, [], {}
    for spk, chap, wutts in wdays:
        us = []
        for ws in wutts:
            u = []
            for w in ws:
                i = ids.get(w)
                if i is None:
                    i = ids[w] = len(id2word)
                    id2word.append(w)
                u.append(i)
            us.append(u)
        chaps[(spk, chap)] = us
    return id2word, chaps


def surrogate_chapters(model, arm, keys, chaps, id2word, r):
    """Copies of the chapters `keys` under arm W1/W2/W3/W3C: same speakers and chapter labels,
    same number of utterances, same words per utterance."""
    n = ORDER_OF[arm]
    out = []
    for key in keys:
        us = chaps[key]
        bag = [w for u in us for w in u] if arm == "W3C" else None
        gen = generate_utterances(model, n, [len(u) for u in us], r, bag)
        out.append((key[0], key[1], [to_phones(u, id2word) for u in gen]))
    return out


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


def _finite(x):
    try:
        return x is not None and math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def cells(rows):
    """R: {"n": draws, "fires": n or None unless all 5 draws}; surrogate arms: {"n": copies,
    "fires": n or None unless all 10 copies, "mean_gap"}."""
    res = {}
    for arm in ARMS:
        rs = [r for r in rows if r["arm"] == arm]
        units = {(r["draw"], r.get("rep", 0)) for r in rs}
        full = len(DRAWS) if arm == "R" else N_SURR
        gaps = [float(r["gap"]) for r in rs if _finite(r.get("gap"))]
        res[arm] = {"n": len(units),
                    "fires": (sum(1 for r in rs if r.get("fire_strong")) if len(units) >= full
                              else None),
                    "fires_so_far": sum(1 for r in rs if r.get("fire_strong")),
                    "mean_gap": (sum(gaps) / len(gaps)) if gaps else None}
    return res


def exceed_draws(rows, arm):
    """Number of draws where the real gap is above the gaps of both copies of `arm` (draws with a
    missing real row or copy are not counted)."""
    real = {r["draw"]: r.get("gap") for r in rows if r["arm"] == "R"}
    n = 0
    for d in DRAWS:
        g = real.get(d)
        cps = [r.get("gap") for r in rows if r["arm"] == arm and r["draw"] == d]
        if not _finite(g) or len(cps) < len(REPS) or not all(_finite(x) for x in cps):
            continue
        if all(float(g) > float(x) for x in cps):
            n += 1
    return n


def classify(c, rows, arm, suffices, exceeds):
    f = c[arm]["fires"]
    if f is None:
        return "INCOMPLETE"
    if f >= SUFFICE_MIN:
        return suffices
    if f <= EXCEED_MAX and exceed_draws(rows, arm) >= EXCEED_DRAWS:
        return exceeds
    return "MIXED"


def n_repro(rows):
    return sum(1 for r in rows if r["arm"] == "R" and r.get("repro"))


def headline6f(loader_ok, c, rows):
    if not loader_ok:
        return "LOADER_STOP"
    if c["R"]["fires"] is None or c["W3"]["fires"] is None:
        return "INCOMPLETE"
    if n_repro(rows) < REPRO_MIN:
        return "UNREPRODUCED"
    if c["R"]["fires"] < FIRE_MIN:
        return "REAL_DID_NOT_FIRE"
    return classify(c, rows, "W3", SUFFICES, EXCEEDS)


def secondary(c, rows):
    f1 = c["W1"]["fires"]
    return {"bigram": classify(c, rows, "W2", "BIGRAM_SUFFICES", "EXCEEDS_BIGRAM"),
            "topic": classify(c, rows, "W3C", "TOPIC_TRIGRAM_SUFFICES", "EXCEEDS_TOPIC_TRIGRAM"),
            "unigram": ("INCOMPLETE" if f1 is None else
                        ("UNIGRAM_SILENT" if f1 <= EXCEED_MAX else "UNIGRAM_FIRES"))}


def xent_ordered(diag):
    """True if W3 < W2 < W1 (bits per word) in every draw's diagnostics; None if any is missing
    or fewer than 5 draws have diagnostics."""
    if not diag or len(diag) < len(DRAWS):
        return None
    for d in diag.values():
        x = d.get("xent_bits_per_word") or {}
        a, b, e = x.get("W1"), x.get("W2"), x.get("W3")
        if not (_finite(a) and _finite(b) and _finite(e)):
            return None
        if not (float(e) < float(b) < float(a)):
            return False
    return True


def forecast_outcomes(head, c, rows, diag):
    decided = head in (SUFFICES, EXCEEDS, "MIXED")
    rr = [x for x in rows if x["arm"] == "R"]

    def full(a):
        return c[a]["fires"] is not None and c[a]["mean_gap"] is not None
    return {
        "Q1": (head == SUFFICES) if decided else None,
        "Q2": (head == EXCEEDS) if decided else None,
        "Q3": None if c["W3C"]["fires"] is None else c["W3C"]["fires"] >= SUFFICE_MIN,
        "Q4": None if c["W1"]["fires"] is None else c["W1"]["fires"] <= EXCEED_MAX,
        "Q5": None if len({x["draw"] for x in rr}) < len(DRAWS) else all(bool(x.get("repro")) for x in rr),
        "Q6": (c["W3"]["mean_gap"] > c["W2"]["mean_gap"]) if full("W3") and full("W2") else None,
        "Q7": xent_ordered(diag),
        "Q8": (c["W3C"]["mean_gap"] > c["W3"]["mean_gap"]) if full("W3C") and full("W3") else None,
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


# ------------------------------------------------------------------ the computation

def score(bf, s6b, sub, rng):
    v = s6b._verdict(bf, sub, rng)
    return {k: v.get(k) for k in ("fire_strong", "best", "gap", "n_points", "w", "aicc", "sig")}


def run(data_dir, out_dir, budget_minutes=BUDGET_MINUTES):
    import numpy as np
    import stage6b as s6b
    import stage6e as s6e
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, RESULTS)
    t0 = time.time()
    s6 = s6b._s6()
    bf = s6._stage4()
    zip_path, zinfo = s6.fetch_zip(data_dir)
    cdays6b, rd = s6b.read_subset(zip_path, s6b.PRIMARY, s6)
    desc = s6.describe6(cdays6b)
    fails = s6b.gate6b(zinfo["md5_ok"], rd, desc)
    wdays, prow, winfo = s6e.read_subset_words(zip_path, s6b.PRIMARY, s6)
    same = [s6e.flatten(w) for w in wdays] == [tuple(c) for c in cdays6b] \
        and s6b.group_cdays(prow) == cdays6b
    ws = s6e.word_stats(wdays)
    wfails = s6e.word_gate(same, winfo["files"], winfo["no_word_tier"], winfo["phones_kept"],
                           winfo["phones_outside_words"], ws["mean_word_len"])
    del prow
    id2word, chaps = index_words(wdays)
    del wdays
    gc.collect()
    res = {"amendment": "AMENDMENT-6F-STAGE6F-WORD-NGRAM.md", "size": SIZE,
           "budget_minutes": budget_minutes, "loader_ok": not fails and not wfails,
           "gate_failures": fails, "word_gate_failures": wfails, "word_ok": not wfails,
           "same_as_6b": same, "describe": desc, "words": ws, "vocabulary": len(id2word),
           "zenodo_md5_ok": zinfo.get("md5_ok"), "discount": D_DISCOUNT,
           "lambda_topic": LAMBDA_TOPIC, "rows": [], "diagnostics": {}, "stopped": None}
    dump(path, res)
    print("LOADER", "OK" if res["loader_ok"] else "STOP %s %s" % (fails, wfails), desc, ws,
          "vocabulary", len(id2word), flush=True)
    if not res["loader_ok"]:
        return 0
    keys_of, model, model_draw = {}, None, None
    longest = 0.0
    for arm, draw, rep in work_order():
        elapsed = time.time() - t0
        if elapsed / 60.0 > budget_minutes or (elapsed + longest) / 60.0 > budget_minutes:
            res["stopped"] = "budget"
            print("budget: not starting %s %s %s (%.0fs)" % (arm, draw, rep, elapsed), flush=True)
            break
        ok, mb = wait_for_memory()
        if not ok:
            res["stopped"] = "memory"
            print("MEMORY_STOP before %s %s %s: %s MB available" % (arm, draw, rep, mb), flush=True)
            break
        tv = time.time()
        rng = np.random.default_rng(seed_for(arm, draw, rep))
        if arm == "R":
            sub, tot = s6b.sample_chapters(cdays6b, SIZE, rng)
            keys_of[draw] = [(x[0], x[1]) for x in sub]
            phones, words = int(tot), sum(len(u) for k in keys_of[draw] for u in chaps[k])
        else:
            keys = keys_of.get(draw)
            if keys is None:
                base, _ = s6b.sample_chapters(cdays6b, SIZE, np.random.default_rng(seed_for("R", draw)))
                keys = keys_of[draw] = [(x[0], x[1]) for x in base]
            if model_draw != draw:
                model = None
                gc.collect()
                inside = set(keys)
                train = [u for k, us in chaps.items() if k not in inside for u in us]
                model = NGram(3).fit(train)
                model_draw = draw
                test = [u for k in keys for u in chaps[k]]
                xe = {a: model.cross_entropy(test, ORDER_OF[a], len(id2word))
                      for a in ("W1", "W2", "W3")}
                res["diagnostics"][str(draw)] = {
                    "train_words": model.tokens, "test_words": sum(len(u) for u in test),
                    "contexts_order2": model.n_contexts(2), "contexts_order3": model.n_contexts(3),
                    "xent_bits_per_word": xe, "fit_seconds": round(time.time() - tv, 1)}
                print("draw %s model: train %s words, test %s words, xent %s" % (
                    draw, model.tokens, res["diagnostics"][str(draw)]["test_words"],
                    json.dumps(plain(xe))), flush=True)
                del train, test
            r = random.Random(int(rng.integers(0, 2 ** 62)))
            sub = surrogate_chapters(model, arm, keys, chaps, id2word, r)
            phones = sum(len(u) for _, _, us in sub for u in us)
            words = sum(len(u) for k in keys for u in chaps[k])
        v = score(bf, s6b, sub, rng)
        row = {"arm": arm, "size": SIZE, "draw": draw, "rep": rep, "phones": phones,
               "words": words, "chapters": len(sub), "speakers": len({x[0] for x in sub})}
        row.update(v)
        if arm == "R":
            row["repro"] = repro_ok(draw, phones, v.get("gap"))
        row["seconds"] = round(time.time() - tv, 1)
        row["avail_mb_at_start"] = mb
        res["rows"].append(row)
        res["peak_rss_mb"] = peak_rss_mb()
        res["elapsed_s"] = round(time.time() - t0, 1)
        dump(path, res)
        print("%s draw=%s rep=%s phones=%s fire=%s best=%s gap=%s%s (%.0fs, peak %s MB)" % (
            arm, draw, rep, phones, v.get("fire_strong"), v.get("best"), v.get("gap"),
            (" repro=%s" % row["repro"]) if arm == "R" else "", time.time() - t0,
            res["peak_rss_mb"]), flush=True)
        longest = max(longest, time.time() - tv)
        del sub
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
    diag = (res or {}).get("diagnostics", {})
    c = cells(rows)
    head = headline6f(loader_ok, c, rows)
    out = forecast_outcomes(head, c, rows, diag)
    g = {"headline": head, "secondary": secondary(c, rows), "cells": c,
         "exceed_draws": {a: exceed_draws(rows, a) for a in SURR},
         "repro": {str(x["draw"]): x.get("repro") for x in rows if x["arm"] == "R"},
         "n_rows": len(rows), "stopped": (res or {}).get("stopped"),
         "peak_rss_mb": (res or {}).get("peak_rss_mb"),
         "forecast_outcomes": out, "brier": brier(out)}
    dump(os.path.join(out_dir, GRADE), g)
    print("GRADE6F", head, json.dumps(g["secondary"]), flush=True)
    return g


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--data-dir", required=True)
    r.add_argument("--out-dir", required=True)
    r.add_argument("--budget-minutes", type=float, default=BUDGET_MINUTES)
    gp = sub.add_parser("grade")
    gp.add_argument("--out-dir", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "run":
        return run(a.data_dir, a.out_dir, a.budget_minutes)
    grade(a.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
