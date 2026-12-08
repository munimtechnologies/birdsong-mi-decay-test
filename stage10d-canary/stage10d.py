# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Stage 10D of birdsong-mi-decay-test: is the canary's long-range signal a song clock?
(pre-registered in stage10d-canary/AMENDMENT-10D-CANARY-CLOCK.md, 2026-12-08, before any 10D code
existed or ran; implementation choices the amendment left open are written down in
stage10d-canary/NOTES-10D-IMPLEMENTATION.md before any output existed).

Stage 10C left canary song as the one corpus no finite-state copy reproduces (273 copies, 0 fires,
real AICc gap 100.357). THEORY-10C found that a song clock (syllables that depend only on relative
position in the song) does fire the composite verdict. Stage 10D scores three copy families per
bird, 39 copies each, round-robin:

  R7     the stage-10B E7 chain fitted to every song REVERSED, generated from the begin marker of
         the reversed song (= the end of the song), cut at the real length, reversed back.
  K10    first-order phrase chain whose transitions (next type | current type) and phrase lengths
         (| type) are fitted separately in each tenth of the song (relative position of the
         phrase start), min-count 5 back-off to the bird's position-free estimates.
  K10x7  the E7 chain with its context extended by the tenth of the song, min-count 5 back-off to
         the plain E7 context.

Self-check (run-self): W-C10, 12 worlds made by the THEORY-10C clock from the real birds; each
firing world gets 39 K10 copies fitted to the WORLD. W-K10, 6 worlds made by K10 fitted to the real
birds; each firing world gets 39 K10x7 copies fitted to the world.

  python stage10d.py run-real --data-dir DATA --out-dir OUT [--budget-minutes 600]
  python stage10d.py run-self --data-dir DATA --out-dir OUT [--budget-minutes 660]
  python stage10d.py grade --real OUT_REAL/stage10d_real.json --self OUT_SELF/stage10d_self.json --out G.json
"""
import argparse
import json
import math
import os
import sys
import time
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (os.path.join(ROOT, "theory10c"), os.path.join(ROOT, "stage10b-canary")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import stage10b as b  # noqa: E402  (also puts stage10-canary on the path)
import theory10c as t10c  # noqa: E402
from mi_decay_null import surrogates  # noqa: E402

s10 = b.s10
BOS = b.BOS
SEED = 20261208
N_SUR = 39
MIN_SUR = 19
ALPHA = 0.05
N_BINS = 10
MIN_CTX = 5
MIN_LEN = 5
MAX_REDRAW = b.MAX_REDRAW
MAX_ORDER = b.MAX_ORDER_E
N_C10 = 12
N_K10 = 6
MIN_FIRE_C10 = 6
MIN_FIRE_K10 = 3
MAX_EXCEEDS = 1
REAL_GAP_REGISTERED = 100.357
REAL_CELLS = ("R7", "K10", "K10x7")
PREDICTIONS = (("V1", "observed_gap_within_0.01", 0.95),
               ("V2", "R7_fires_half", 0.15),
               ("V3", "K10_fires_half", 0.60),
               ("V4", "K10_matched", 0.25),
               ("V5", "K10x7_fires_half", 0.65),
               ("V6", "K10x7_matched", 0.35),
               ("V7", "WC10_fire_6_of_12", 0.70),
               ("V8", "self_check_calibrated", 0.65),
               ("V9", "headline_exceeds_clock_chains", 0.50))


def pos_bin(t, n):
    """Tenth of the song (0..9) of syllable index t in a song of n syllables (THEORY-10C rule)."""
    return t10c.pos_bin(t, n, N_BINS)


def _entropy_bits(counts):
    tot = float(sum(counts.values()))
    if tot <= 0:
        return 0.0
    return -sum(c / tot * math.log2(c / tot) for c in counts.values() if c > 0)


def cond_entropy(table):
    """H(next | context) in bits, weighted by context frequency. table: {ctx: {sym: count}}."""
    tot = float(sum(sum(c.values()) for c in table.values()))
    if tot <= 0:
        return None
    return sum(sum(c.values()) / tot * _entropy_bits(c) for c in table.values())


# ----------------------------------------------------------------------------- copy families

class ReversedChainGen:
    """R7: E7 fitted to reversed songs; a copy is generated from the reversed song's begin marker
    (the end of the song), cut at the target length, and reversed back."""

    def __init__(self, phrase_lists):
        self.base = b.TypeChainGen([list(reversed(p)) for p in phrase_lists])
        self.context_use = self.base.context_use

    def song(self, target, rng):
        return list(reversed(self.base.song(target, rng)))

    def describe(self):
        return {"context_use_reversed": [round(x, 6) for x in self.context_use]}


class ClockChainGen:
    """K10: P(next type | current type, tenth) and P(length | type, tenth), each backed off to the
    bird's position-free estimate when its context was seen fewer than 5 times. The first phrase
    of a song has current type BOS. The only long-range state is the clock."""

    def __init__(self, phrase_lists, n_bins=N_BINS):
        self.n_bins = n_bins
        trans = defaultdict(dict)
        lens = defaultdict(list)
        self.by_type = defaultdict(list)
        types = []
        for p in phrase_lists:
            n = sum(int(m) for _, m in p)
            pos, cur = 0, BOS
            row = []
            for t, m in p:
                k = pos_bin(pos, n)
                c = trans[(k, cur)]
                c[t] = c.get(t, 0) + 1
                lens[(k, t)].append(int(m))
                self.by_type[t].append(int(m))
                row.append(t)
                pos += int(m)
                cur = t
            types.append(row)
        self.free = b.VarOrderModel(types, 1, MIN_CTX)
        self.trans = {key: b._freeze(c) for key, c in trans.items()}
        self.lens = dict(lens)
        self._raw = dict(trans)
        n_tr = sum(sum(c.values()) for c in trans.values())
        n_clock = sum(sum(c.values()) for c in trans.values() if sum(c.values()) >= MIN_CTX)
        self.share_clock_transitions = (n_clock / n_tr) if n_tr else None
        n_len = sum(len(v) for v in lens.values())
        self.share_clock_lengths = (sum(len(v) for v in lens.values() if len(v) >= MIN_LEN) / n_len
                                    if n_len else None)

    def next_type(self, cur, k, rng):
        e = self.trans.get((k, cur))
        if e is not None and e[2] >= MIN_CTX:
            return e[0][b._draw(e[1], rng)]
        return self.free.next_symbol([cur], rng)

    def length(self, t, k, rng):
        v = self.lens.get((k, t))
        if v is not None and len(v) >= MIN_LEN:
            return rng.choice(v)
        v = self.by_type.get(t)
        return rng.choice(v) if v else 1

    def song(self, target, rng):
        seq, cur = [], BOS
        target = int(target)
        while len(seq) < target:
            k = pos_bin(len(seq), target)
            t = self.next_type(cur, k, rng)
            tries = 0
            while t == cur and tries < MAX_REDRAW:
                t = self.next_type(cur, k, rng)
                tries += 1
            seq.extend([t] * self.length(t, k, rng))
            cur = t
        return seq[:target]

    def describe(self):
        per = []
        for k in range(self.n_bins):
            tab = {key: c for key, c in self._raw.items() if key[0] == k}
            h = cond_entropy(tab)
            per.append(None if h is None else round(h, 6))
        free = defaultdict(dict)
        for (k, cur), c in self._raw.items():
            for t, m in c.items():
                free[cur][t] = free[cur].get(t, 0) + m
        hf = cond_entropy(free)
        return {"transition_entropy_bits_by_tenth": per,
                "transition_entropy_bits_position_free": None if hf is None else round(hf, 6),
                "share_transitions_with_clock_context": self.share_clock_transitions,
                "share_lengths_with_clock_context": self.share_clock_lengths}


class ClockE7Gen:
    """K10x7: E7 picks its context (longest suffix of up to 7 phrases seen at least 5 times, else
    the empty context); that context extended by the tenth of the song is used when it was seen at
    least 5 times, otherwise the plain E7 context. Phrase lengths: (tenth, previous type, type) if
    seen at least 5 times, else E7's own length sampler."""

    def __init__(self, phrase_lists, order=MAX_ORDER):
        self.base = b.TypeChainGen(phrase_lists, order=order)
        self.order = order
        ext = [dict() for _ in range(order + 1)]
        ext_len = defaultdict(list)
        for p in phrase_lists:
            n = sum(int(m) for _, m in p)
            h = [BOS] + [t for t, _ in p]
            pos = 0
            for i in range(1, len(h)):
                k = pos_bin(pos, n)
                for j in range(0, min(order, i) + 1):
                    ctx = (k,) + tuple(h[i - j:i])
                    c = ext[j].get(ctx)
                    if c is None:
                        c = ext[j][ctx] = {}
                    c[h[i]] = c.get(h[i], 0) + 1
                m = int(p[i - 1][1])
                ext_len[(k, h[i - 1], h[i])].append(m)
                pos += m
        self.ext = [{ctx: b._freeze(c) for ctx, c in tab.items()} for tab in ext]
        self.ext_len = dict(ext_len)
        self.context_use = self.base.context_use
        self.share_clock = self._clock_share(phrase_lists)

    def _choose(self, hist):
        """(j, plain table entry) that E7 would use for this history."""
        model = self.base.model
        top = min(self.order, len(hist))
        for j in range(top, 0, -1):
            e = model.tables[j].get(tuple(hist[len(hist) - j:]))
            if e is not None and e[2] >= model.min_count:
                return j, e
        return 0, model.tables[0][()]

    def _entry(self, hist, k):
        j, plain = self._choose(hist)
        suf = tuple(hist[len(hist) - j:]) if j else ()
        x = self.ext[j].get((k,) + suf)
        if x is not None and x[2] >= MIN_CTX:
            return x, True
        return plain, False

    def _clock_share(self, phrase_lists):
        used = tot = 0
        for p in phrase_lists:
            n = sum(int(m) for _, m in p)
            hist, pos = [BOS], 0
            for t, m in p:
                _, clock = self._entry(hist, pos_bin(pos, n))
                used += int(clock)
                tot += 1
                hist.append(t)
                pos += int(m)
        return (used / tot) if tot else None

    def next_type(self, hist, k, rng):
        e, _ = self._entry(hist, k)
        return e[0][b._draw(e[1], rng)]

    def length(self, prev, t, k, rng):
        v = self.ext_len.get((k, prev, t))
        if v is not None and len(v) >= MIN_LEN:
            return rng.choice(v)
        return self.base.lens.draw(prev, t, rng)

    def song(self, target, rng):
        hist, seq = [BOS], []
        target = int(target)
        while len(seq) < target:
            k = pos_bin(len(seq), target)
            prev = hist[-1]
            t = self.next_type(hist, k, rng)
            tries = 0
            while t == prev and tries < MAX_REDRAW:
                t = self.next_type(hist, k, rng)
                tries += 1
            hist.append(t)
            seq.extend([t] * self.length(prev, t, k, rng))
        return seq[:target]

    def describe(self):
        return {"context_use_e7": [round(x, 6) for x in self.context_use],
                "share_positions_with_clock_context": self.share_clock}


GEN_CLASSES = {"R7": ReversedChainGen, "K10": ClockChainGen, "K10x7": ClockE7Gen}


class CellGen:
    """Copies of a whole corpus for one cell, each bird fitted and generated on its own; song i is
    replaced by a copy of the same length from its own bird's generator."""

    def __init__(self, cell, enc, groups):
        if cell not in GEN_CLASSES:
            raise ValueError(cell)
        self.cell = cell
        self.lens = [len(s) for s in enc]
        self.n = len(enc)
        self.birds = b.bird_phrases(enc, groups)
        self.gens = {g: GEN_CLASSES[cell](ph) for g, (idx, ph) in self.birds.items()}

    def corpus(self, rng):
        out = [None] * self.n
        for g, (idx, ph) in self.birds.items():
            gen = self.gens[g]
            for i in idx:
                out[i] = gen.song(self.lens[i], rng)
        return out

    def describe(self):
        return {"cell": self.cell, "birds": {str(g): gen.describe() for g, gen in self.gens.items()}}


# ----------------------------------------------------------------------------- runs

def _save(out_dir, name, res):
    p = os.path.join(out_dir, name)
    with open(p + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    os.replace(p + ".tmp", p)


def _copy_manifest(out_dir):
    import shutil
    m = os.path.join(HERE, "fetch_manifest.json")
    if os.path.exists(m):
        shutil.copyfile(m, os.path.join(out_dir, "fetch_manifest.json"))


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def rounds(units, tag, deadline, n_sur, backend, t0, save):
    """Round-robin copies over units. A unit is {"key", "holder", "cell", "gen", "obs_gap"}; units
    sharing a holder (and its observed gap) are written together into holder["cells"], with the
    mean signal curve of each cell in holder["mean_sig_curve"]."""
    st = {}
    for u in units:
        st[u["key"]] = {"gaps": [], "fires": 0, "reaches": [], "sum": None, "n_sig": None}
    stopped = None

    def write():
        by_holder = {}
        for u in units:
            by_holder.setdefault(id(u["holder"]), (u["holder"], []))[1].append(u)
        for _, (h, us) in by_holder.items():
            cells = tuple(u["cell"] for u in us)
            h["cells"] = b.cell_rows(us[0]["obs_gap"], {u["cell"]: st[u["key"]]["gaps"] for u in us},
                                     {u["cell"]: st[u["key"]]["fires"] for u in us},
                                     {u["cell"]: st[u["key"]]["reaches"] for u in us}, cells, MIN_SUR)
            curves = h.setdefault("mean_sig_curve", {})
            for u in us:
                s = st[u["key"]]
                if s["sum"] is not None:
                    curves[u["cell"]] = [round(x / c, 8) if c else None
                                         for x, c in zip(s["sum"], s["n_sig"])]

    for i in range(n_sur):
        for u in units:
            if time.time() > deadline:
                stopped = "budget reached at copy %d" % i
                break
            rng = surrogates.rng_for(SEED, tag, u["key"], i)
            seqs = u["gen"].corpus(rng)
            v, sig = b.score(seqs, rng.randrange(2 ** 32), backend)
            s = st[u["key"]]
            s["gaps"].append(v.get("gap"))
            s["fires"] += int(bool(v.get("fire_strong")))
            s["reaches"].append(b.reach(sig))
            if s["sum"] is None:
                s["sum"], s["n_sig"] = [0.0] * len(sig), [0] * len(sig)
            for k, x in enumerate(sig):
                if x is not None and not (isinstance(x, float) and math.isnan(x)):
                    s["sum"][k] += x
                    s["n_sig"][k] += 1
        write()
        save()
        print(tag, "round", i + 1, "done at", round((time.time() - t0) / 60, 1), "min", flush=True)
        if stopped:
            break
    write()
    return stopped


def _load(data_dir, birds, urls):
    birds = s10.BIRDS if birds is None else birds
    urls = s10.URLS if urls is None else urls
    return b.load_all(data_dir, birds, urls)


def run_real(data_dir, out_dir, budget_minutes, backend="auto", birds=None, n_sur=None,
             urls=None, cells=REAL_CELLS):
    n_sur = N_SUR if n_sur is None else n_sur
    t0 = time.time()
    deadline = t0 + 60 * float(budget_minutes)
    os.makedirs(out_dir, exist_ok=True)
    _copy_manifest(out_dir)
    name = "stage10d_real.json"
    res = {"stage": "10D-canary-real", "seed": SEED, "n_copies_planned": n_sur, "started": _now()}
    enc, groups, symbols, info = _load(data_dir, birds, urls)
    res["data"] = info
    if enc is None:
        res["data_stop"] = "annotation CSV missing"
        _save(out_dir, name, res)
        print("DATA_STOP", flush=True)
        return 3
    res["n_songs"], res["n_syllables"] = len(enc), sum(len(s) for s in enc)
    v, sig = b.score(enc, surrogates.rng_for(s10.SEED, "observed").randrange(2 ** 32), backend)
    res["observed"], res["observed_reach"], res["observed_sig"] = v, b.reach(sig), sig
    print("observed", json.dumps(v), flush=True)
    _save(out_dir, name, res)
    gens, res["fit_minutes"] = {}, {}
    for c in cells:
        t1 = time.time()
        gens[c] = CellGen(c, enc, groups)
        res["fit_minutes"][c] = round((time.time() - t1) / 60, 2)
        print("fitted", c, res["fit_minutes"][c], "min", flush=True)
    res["generators"] = {c: gens[c].describe() for c in cells}
    _save(out_dir, name, res)
    units = [{"key": c, "holder": res, "cell": c, "gen": gens[c], "obs_gap": v.get("gap")} for c in cells]
    res["stopped"] = rounds(units, "real", deadline, n_sur, backend, t0,
                            lambda: _save(out_dir, name, res))
    res["minutes"] = round((time.time() - t0) / 60, 1)
    res["finished"] = _now()
    _save(out_dir, name, res)
    for c, row in res["cells"].items():
        print("CELL", c, "n", row["n"], "fires", row["fires"], "p", row["p_gap"], flush=True)
    return 0


def run_self(data_dir, out_dir, budget_minutes, backend="auto", birds=None, n_sur=None,
             urls=None, n_c10=N_C10, n_k10=N_K10):
    n_sur = N_SUR if n_sur is None else n_sur
    t0 = time.time()
    deadline = t0 + 60 * float(budget_minutes)
    os.makedirs(out_dir, exist_ok=True)
    _copy_manifest(out_dir)
    name = "stage10d_self.json"
    res = {"stage": "10D-canary-self", "seed": SEED, "n_copies_planned": n_sur,
           "n_c10_planned": n_c10, "n_k10_planned": n_k10, "worlds": {}, "started": _now()}
    enc, groups, symbols, info = _load(data_dir, birds, urls)
    res["data"] = info
    if enc is None:
        res["data_stop"] = "annotation CSV missing"
        _save(out_dir, name, res)
        print("DATA_STOP", flush=True)
        return 3
    save = lambda: _save(out_dir, name, res)  # noqa: E731
    clock = t10c.ClockModel(enc, groups, N_BINS)
    kgen = CellGen("K10", enc, groups)
    plan = [("C%02d" % (i + 1), "W-C10", "C10", "K10", i) for i in range(n_c10)]
    plan += [("K%02d" % (i + 1), "W-K10", "K10", "K10x7", i) for i in range(n_k10)]
    firing = []
    for wname, fam, maker, check, i in plan:
        if time.time() > deadline:
            res["stopped_worlds"] = "budget reached before world %s" % wname
            break
        rng = surrogates.rng_for(SEED, "world", fam, i)
        if maker == "C10":
            wenc = [clock.song(g, len(s), rng) for s, g in zip(enc, groups)]
        else:
            wenc = kgen.corpus(rng)
        v, sig = b.score(wenc, surrogates.rng_for(SEED, "world-observed", wname).randrange(2 ** 32),
                         backend)
        wres = {"family": fam, "maker": maker, "check_cell": check, "observed": v,
                "observed_reach": b.reach(sig), "observed_sig": sig}
        res["worlds"][wname] = wres
        print("world", wname, json.dumps(v), flush=True)
        if v.get("fire_strong"):
            firing.append((wname, fam, check, wenc, v.get("gap")))
        else:
            wres["status"] = "world does not fire; no copies"
        save()
    for fam in ("W-C10", "W-K10"):
        units = []
        for wname, f, check, wenc, gap in firing:
            if f != fam:
                continue
            units.append({"key": wname, "holder": res["worlds"][wname], "cell": check,
                          "gen": CellGen(check, wenc, groups), "obs_gap": gap})
            res["worlds"][wname]["copy_generator"] = units[-1]["gen"].describe()
        if units:
            stop = rounds(units, "self-" + fam, deadline, n_sur, backend, t0, save)
            res.setdefault("stopped", {})[fam] = stop
            save()
    res["minutes"] = round((time.time() - t0) / 60, 1)
    res["finished"] = _now()
    save()
    return 0


# ----------------------------------------------------------------------------- grading

def _family(selfres, fam):
    return [w for _, w in sorted(((selfres or {}).get("worlds") or {}).items()) if w.get("family") == fam]


def _fires(w):
    o = w.get("observed") or {}
    return o.get("best") is not None and bool(o.get("fire_strong"))


def _family_check(selfres, fam, n_planned, min_fire):
    """(status, n_scored, n_firing, n_exceeds) for one self-check family; status is
    NOT_INFORMATIVE, UNGRADED, PASS or FAIL (None if the family was not scored at all)."""
    ws = _family(selfres, fam)
    if not ws:
        return None, 0, 0, 0
    fire = [w for w in ws if _fires(w)]
    if len(fire) < min_fire:
        status = "NOT_INFORMATIVE" if len(ws) >= n_planned else "UNGRADED"
        return status, len(ws), len(fire), 0
    exceeds = 0
    for w in fire:
        row = (w.get("cells") or {}).get(w.get("check_cell"))
        if not row or not row.get("graded"):
            return "UNGRADED", len(ws), len(fire), exceeds
        if row.get("p_gap") is not None and row["p_gap"] <= ALPHA:
            exceeds += 1
    return ("PASS" if exceeds <= MAX_EXCEEDS else "FAIL"), len(ws), len(fire), exceeds


def self_status(selfres):
    """SELF_PASS / SELF_FAIL / SELF_NOT_INFORMATIVE / SELF_UNGRADED (None without self results).
    W-C10 decides; W-K10 counts only when at least MIN_FIRE_K10 of its worlds fire."""
    if not selfres or not selfres.get("worlds"):
        return None
    c_st = _family_check(selfres, "W-C10", selfres.get("n_c10_planned", N_C10), MIN_FIRE_C10)[0]
    if c_st is None:
        return "SELF_UNGRADED"
    if c_st != "PASS" and c_st != "FAIL":
        return "SELF_" + c_st
    k_st = _family_check(selfres, "W-K10", selfres.get("n_k10_planned", N_K10), MIN_FIRE_K10)[0]
    if k_st == "UNGRADED":
        return "SELF_UNGRADED"
    if c_st == "FAIL" or k_st == "FAIL":
        return "SELF_FAIL"
    return "SELF_PASS"


def _row(rows, c):
    r = rows.get(c) or {}
    return r if r.get("graded") else None


def _fires_half(rows, c):
    r = _row(rows, c)
    return None if r is None else (2 * r["fires"] >= r["n"])


def _matched(rows, c):
    r = _row(rows, c)
    return bool(r) and 2 * r["fires"] >= r["n"] and r.get("p_gap") is not None and r["p_gap"] > ALPHA


def _exceeds(rows, c):
    r = _row(rows, c)
    return bool(r) and r.get("p_gap") is not None and r["p_gap"] <= ALPHA


def headline(real, selfres=None):
    """(headline, matched cells, base headline without suffix)."""
    obs = (real or {}).get("observed") or {}
    if obs.get("best") is None:
        return "NO_FIT", [], "NO_FIT"
    if not obs.get("fire_strong"):
        return "NO_FIRE", [], "NO_FIRE"
    rows = real.get("cells") or {}
    if any(_row(rows, c) is None for c in REAL_CELLS):
        return "UNGRADED", [], "UNGRADED"
    if _matched(rows, "K10"):
        base, cells = "CLOCK_SUFFICES", ["K10"]
    elif _matched(rows, "K10x7") or _matched(rows, "R7"):
        base, cells = "MATCHED_BY_CLOCK_CHAIN", [c for c in ("K10x7", "R7") if _matched(rows, c)]
    elif all(_exceeds(rows, c) for c in REAL_CELLS):
        base, cells = "EXCEEDS_CLOCK_CHAINS", []
    else:
        base, cells = "UNRESOLVED", []
    head = base if self_status(selfres) == "SELF_PASS" else base + "_UNCHECKED"
    return head, cells, base


def grade_results(real, selfres=None):
    real = real or {}
    obs = real.get("observed") or {}
    rows = real.get("cells") or {}
    fires = bool(obs.get("fire_strong")) if obs.get("best") is not None else None
    out = {}
    out["V1"] = (abs(obs["gap"] - REAL_GAP_REGISTERED) < 0.01) if obs.get("gap") is not None else None
    out["V2"] = _fires_half(rows, "R7")
    out["V3"] = _fires_half(rows, "K10")
    out["V5"] = _fires_half(rows, "K10x7")
    for k, c in (("V4", "K10"), ("V6", "K10x7")):
        out[k] = None if (fires is not True or _row(rows, c) is None) else _matched(rows, c)
    st_c = _family_check(selfres, "W-C10", (selfres or {}).get("n_c10_planned", N_C10), MIN_FIRE_C10)
    st_k = _family_check(selfres, "W-K10", (selfres or {}).get("n_k10_planned", N_K10), MIN_FIRE_K10)
    n_planned = (selfres or {}).get("n_c10_planned", N_C10)
    out["V7"] = (st_c[2] >= MIN_FIRE_C10) if (st_c[0] is not None and st_c[1] >= n_planned) else None
    st = self_status(selfres)
    out["V8"] = {"SELF_PASS": True, "SELF_FAIL": False}.get(st)
    head, cells, base = headline(real, selfres)
    out["V9"] = None if base in ("NO_FIT", "NO_FIRE", "UNGRADED") else (base == "EXCEEDS_CLOCK_CHAINS")
    terms = [(p - (1.0 if out[k] else 0.0)) ** 2 for k, _, p in PREDICTIONS if out[k] is not None]
    return {"headline": head, "base_headline": base, "matched_cells": cells, "self_check": st,
            "self_check_families": {
                "W-C10": dict(zip(("status", "n_scored", "n_firing", "n_exceeds"), st_c)),
                "W-K10": dict(zip(("status", "n_scored", "n_firing", "n_exceeds"), st_k))},
            "observed_gap": obs.get("gap"), "outcomes": out, "n_graded": len(terms),
            "brier": (sum(terms) / len(terms)) if terms else None,
            "predictions": [{"id": k, "name": n, "prob": p, "outcome": out[k]} for k, n, p in PREDICTIONS],
            "p_by_cell": {c: rows[c].get("p_gap") for c in rows},
            "fires_by_cell": {c: rows[c].get("fires") for c in rows},
            "n_by_cell": {c: rows[c].get("n") for c in rows},
            "max_gap_by_cell": {c: rows[c].get("max_gap") for c in rows}}


def grade(real_path, self_path, out_path):
    with open(real_path, encoding="utf-8") as fh:
        real = json.load(fh)
    selfres = None
    if self_path and os.path.exists(self_path):
        with open(self_path, encoding="utf-8") as fh:
            selfres = json.load(fh)
    g = grade_results(real, selfres)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(g, fh, indent=1)
    print("HEADLINE", g["headline"], g["matched_cells"], "SELF", g["self_check"])
    for p in g["predictions"]:
        print("PREDICTION", p["id"], p["name"], "prob", p["prob"], "outcome", p["outcome"])
    print("BRIER", g["brier"], "graded", g["n_graded"])
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for mode, budget in (("run-real", 600), ("run-self", 660)):
        r = sub.add_parser(mode)
        r.add_argument("--data-dir", required=True)
        r.add_argument("--out-dir", required=True)
        r.add_argument("--budget-minutes", type=float, default=budget)
    g = sub.add_parser("grade")
    g.add_argument("--real", required=True)
    g.add_argument("--self", dest="selfp", default=None)
    g.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "run-real":
        return run_real(a.data_dir, a.out_dir, a.budget_minutes)
    if a.cmd == "run-self":
        return run_self(a.data_dir, a.out_dir, a.budget_minutes)
    return grade(a.real, a.selfp, a.out)


if __name__ == "__main__":
    sys.exit(main())
