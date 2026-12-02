# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""birdsong-mi-decay-test, stage 12 (stage12/REGISTRATION-STAGE12-THRASHER.md).

Does the composite (exponential + power-law) mutual-information decay that Sainburg et al. (2019,
Nat Commun 10:3636) read as hierarchy in California thrasher song exceed what finite-state copies of
the same birds produce?

Data: the Bird-DB phrase annotations deposited by Gilman et al. (2025, PLOS Comput Biol,
doi:10.1371/journal.pcbi.1013228) under CC BY 4.0 (doi:10.48420/24586791.v2); loader helpers from
the registered structure probe stage12/probe12.py.

Tests (registered):
  T12a  composite verdict on the real curve (registered stage-4 code, all bird-session sequences
        pooled, tracks joined in track-number order).
  T12b  the same after permuting track order within each bird-session (cross-track order).
  T12c  per-bird k-gram copies (registered stage-4 null).
  T12d  per-bird hidden-regime x k-gram copies (registered stage-5B null, vireo_s5b.py).
  LOBO  T12a with each bird left out (descriptive).
Self-check S5 (new here): thrasher-like finite-state song with hidden, overlapping themes that arise
abruptly and fade out gradually (Cody et al. 2016), 12 worlds; T12c and T12d are run on each.

Usage:
  python thrasher_s12.py real --data-dir /data --out-dir /out [--perm 100 --surr 100]
  python thrasher_s12.py selfcheck --out-dir /out [--worlds 12 --surr 40]
  python thrasher_s12.py grade --in-dir DIR
"""
import argparse
import collections
import json
import os
import re
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, "/data/core12", "/data/core5b", "/data/core5a", "/data/core"):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.append(_p)

FOCAL = "CATH"
SEED = 20261124
N_PERM = 100
N_SURR = 100
N_SURR_SC = 40
N_WORLDS = 12
MAX_FALSE = 0.125
P_ORDER = 0.05
LABEL_OK_SHARE = 0.80
MIN_MATCHED = 0.80
MIN_BIRD_TRACKS = 3
MIN_BIRD_PHRASES = 300
MIN_BIRDS = 6
MIN_PHRASES = 5000
# S5 theme worlds
N_POP_T = 200
SWITCH = (1.0 / 25, 1.0 / 50, 1.0 / 100)
MAX_LINGER = 20
S5_BIRDS, S5_SESSIONS, S5_TRACKS = 16, 2, 3
P3 = (0.7, 0.2, 0.1)

MONTHS = {m: i + 1 for i, m in enumerate(
    ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"))}
_SUFFIX = re.compile(r"\s+in\s+(?:19|20)\d\d\s*$", re.I)
_SESSION = re.compile(r"(?:^|/)((?:19|20)\d\d)/([A-Za-z]+)/")
_TRACK = re.compile(r"trk[ab]?(\d+)|^cath(\d+)")


# ------------------------------------------------------------------ pure helpers

def label_ok(label):
    """Gilman et al.'s cleaning rule (same as probe12.label_ok): after removing the first space
    the label is 2-3 characters, all lower-case letters."""
    s = str(label).replace(" ", "", 1)
    return 2 <= len(s) <= 3 and all(ch.isalpha() and ch.islower() for ch in s)


def split_runs(seq):
    runs = []
    for i, v in enumerate(seq):
        if runs and runs[-1][0] == v:
            k, s, n = runs[-1]
            runs[-1] = (k, s, n + 1)
        else:
            runs.append((v, i, 1))
    return runs


def noncontiguous_keys(seq):
    c = collections.Counter(k for k, _, _ in split_runs(seq))
    return sorted(k for k, n in c.items() if n > 1)


def bird_id(subject):
    """'CATH-TLR5 in 2013' -> 'CATH-TLR5' (same bird for leave-one-bird-out purposes)."""
    return _SUFFIX.sub("", str(subject or "").strip()).strip()


def norm_name(path):
    """'Files_TextGrids/2012/Apr/TRK09-4-12.TextGrid' -> 'trk09-4-12'."""
    b = str(path or "").replace("\\", "/").rsplit("/", 1)[-1].strip()
    if b.lower().endswith(".textgrid"):
        b = b[:-len(".textgrid")]
    return b.strip().lower()


def session_of(path):
    """Recording session from the Bird-DB folder: '.../2012/Apr/...' -> '2012-04'."""
    m = _SESSION.search(str(path or "").replace("\\", "/"))
    if not m:
        return None
    mon = MONTHS.get(m.group(2)[:3].lower())
    return None if mon is None else "%s-%02d" % (m.group(1), mon)


def track_number(path):
    m = _TRACK.search(norm_name(path))
    if not m:
        return None
    return int(m.group(1) or m.group(2))


def track_key(path):
    n = track_number(path)
    return (10 ** 9 if n is None else n, norm_name(path))


def choose_item(labels_by_item):
    """The annotation tier with the most label_ok tokens; ties go to the smallest item string."""
    items = sorted(labels_by_item)
    return max(items, key=lambda it: (sum(1 for x in labels_by_item[it] if label_ok(x)),
                                      -items.index(it)))


def choose_key_code(ok_tokens_by_key):
    """The key code (label system) with the most label_ok tokens; '' (none) never; ties to the
    smallest key string."""
    keys = sorted(k for k in ok_tokens_by_key if k)
    if not keys:
        return None
    return max(keys, key=lambda k: (ok_tokens_by_key[k], -keys.index(k)))


def clean_labels(labels, use_ok):
    if use_ok:
        return [str(x).replace(" ", "", 1) for x in labels if label_ok(x)]
    return [str(x).strip() for x in labels if str(x).strip()]


def retain_birds(days, min_tracks=MIN_BIRD_TRACKS, min_phrases=MIN_BIRD_PHRASES):
    tot = {}
    for b, _, bouts in days:
        t = tot.setdefault(b, [0, 0])
        t[0] += len(bouts)
        t[1] += sum(len(x) for x in bouts)
    keep = {b for b, (nt, nph) in tot.items() if nt >= min_tracks and nph >= min_phrases}
    report = {b: {"tracks": v[0], "phrases": v[1], "kept": b in keep} for b, v in sorted(tot.items())}
    return [x for x in days if x[0] in keep], report


def encode_shared(days):
    index, out = {}, []
    for bird, day, bouts in days:
        cb = []
        for b in bouts:
            arr = tuple(index.setdefault(lab, len(index)) for lab in b)
            if arr:
                cb.append(arr)
        out.append((bird, day, cb))
    return out, len(index)


def build_thrasher(rows, meta, keys, min_tracks=MIN_BIRD_TRACKS, min_phrases=MIN_BIRD_PHRASES,
                   min_birds=MIN_BIRDS, min_total=MIN_PHRASES):
    """rows: dicts with note, file, species, item in the deposit's row order; meta: birdDB.csv rows;
    keys: list_of_key_codes.csv rows. Returns (cdays, n_symbols, report) with cdays a list of
    (bird, session, [track tuples]) and the registered gate failures in report['gate_failures']."""
    rep = {}
    cmeta = [m for m in meta if str(m.get("Species_short_name", "")).strip() == FOCAL]
    subj = {norm_name(m.get("Textgrid_file", "")): m.get("SubjectName", "") for m in cmeta}
    path_of = {norm_name(m.get("Textgrid_file", "")): m.get("Textgrid_file", "") for m in cmeta}
    keyc = {norm_name(k.get("Textgrid_file", "")): str(k.get("Keycode_file", "") or "").strip()
            for k in keys}
    cath = [r for r in rows if str(r.get("species", "")).strip() == FOCAL]
    fseq = [norm_name(r["file"]) for r in cath]
    rep["rows_cath"] = len(cath)
    rep["files_not_one_contiguous_block"] = len(noncontiguous_keys(fseq))
    by_file = collections.OrderedDict()
    for f, r in zip(fseq, cath):
        by_file.setdefault(f, collections.OrderedDict()).setdefault(
            str(r.get("item", "1")), []).append(str(r.get("note", "")))
    rep["files_cath"] = len(by_file)
    chosen, tiers = {}, collections.Counter()
    for f, per in by_file.items():
        it = choose_item(per)
        chosen[f] = per[it]
        tiers[len(per)] += 1
    rep["tiers_per_file"] = dict(tiers)
    ok_by_key = collections.Counter()
    for f, labs in chosen.items():
        ok_by_key[keyc.get(f, "")] += sum(1 for x in labs if label_ok(x))
    kstar = choose_key_code(ok_by_key)
    rep["label_ok_tokens_by_key_code"] = dict(ok_by_key)
    rep["key_code"] = kstar
    files = [f for f in chosen if kstar is not None and keyc.get(f, "") == kstar]
    labs = [x for f in files for x in chosen[f]]
    ok_share = (sum(1 for x in labs if label_ok(x)) / len(labs)) if labs else 0.0
    use_ok = ok_share >= LABEL_OK_SHARE
    rep["label_ok_share"] = ok_share
    rep["use_label_ok_only"] = use_ok
    groups, matched, unmatched = {}, 0, 0
    for f in files:
        seq = clean_labels(chosen[f], use_ok)
        if not seq:
            continue
        b = bird_id(subj.get(f, ""))
        s = session_of(path_of.get(f, ""))
        if not b or s is None:
            unmatched += len(seq)
            continue
        matched += len(seq)
        groups.setdefault((b, s), []).append((track_key(f), seq))
    rep["tokens_matched"] = matched
    rep["tokens_unmatched"] = unmatched
    share = matched / (matched + unmatched) if (matched + unmatched) else 0.0
    rep["matched_share"] = share
    days = [(b, s, [tuple(x[1]) for x in sorted(groups[(b, s)])]) for (b, s) in sorted(groups)]
    days, birds = retain_birds(days, min_tracks, min_phrases)
    cdays, n_sym = encode_shared(days)
    n_ph = sum(len(t) for _, _, bouts in cdays for t in bouts)
    kept = sorted({b for b, _, _ in cdays})
    rep.update({"birds": birds, "birds_kept": kept, "bird_sessions": len(cdays),
                "tracks": sum(len(x[2]) for x in cdays), "phrases": n_ph, "n_symbols": n_sym})
    fails = []
    if rep["files_not_one_contiguous_block"]:
        fails.append("ORDER: %d CATH files are not one contiguous block of rows"
                     % rep["files_not_one_contiguous_block"])
    if kstar is None:
        fails.append("no key code with label_ok tokens")
    if share < MIN_MATCHED:
        fails.append("matched share %.3f < %.2f" % (share, MIN_MATCHED))
    if len(kept) < min_birds:
        fails.append("birds kept %d < %d" % (len(kept), min_birds))
    if n_ph < min_total:
        fails.append("phrases %d < %d" % (n_ph, min_total))
    rep["gate_failures"] = fails
    rep["loader_ok"] = not fails
    return cdays, n_sym, rep


# ------------------------------------------------------------------ S5 theme worlds (pure numpy)

def rows3(rng, n_from, n_to):
    return [rng.choice(n_to, size=min(3, n_to), replace=False) for _ in range(n_from)]


def pick3(rng, row):
    u, acc = rng.random(), 0.0
    for p, w in zip(P3, row):
        acc += p
        if u < acc:
            return int(w)
    return int(row[-1])


class ThemeThrasher:
    """S5: finite-state song with hidden themes. The bird has n phrase types; each of n_themes
    themes is its own sparse first-order chain over 15-20 of them (themes overlap). Before each
    phrase the theme switches with probability `switch` to another theme, which starts at once;
    for MAX_LINGER phrases after a switch the old theme's chain still supplies the phrase with
    probability linger * fade**j (j phrases since the switch). The state (theme, position, old
    theme, old position, j) is finite. A new track starts in a random theme (no cross-track
    memory)."""

    def __init__(self, rng, switch, n=60, n_themes=6, size=(15, 20), p_end=0.005, linger=0.5,
                 fade=0.8, n_pop=N_POP_T):
        self.syms = rng.choice(n_pop, size=n, replace=False)
        self.themes = []
        for _ in range(n_themes):
            m = int(rng.integers(size[0], size[1] + 1))
            types = rng.choice(n, size=m, replace=False)
            self.themes.append((types, rows3(rng, m + 1, m)))     # row m = entry row
        self.switch, self.p_end, self.linger, self.fade = switch, p_end, linger, fade
        self.new_track(rng)

    def new_track(self, rng):
        self.t, self.pos = int(rng.integers(len(self.themes))), None
        self.old, self.old_pos, self.j = None, None, 0

    def _step(self, rng, t, pos):
        types, rows = self.themes[t]
        nxt = pick3(rng, rows[len(types) if pos is None else pos])
        return nxt, int(self.syms[int(types[nxt])])

    def bout(self, rng, cap=3000):
        self.new_track(rng)
        out = []
        while len(out) < cap:
            if out and rng.random() < self.p_end:
                break
            if rng.random() < self.switch:
                k = len(self.themes)
                self.old, self.old_pos, self.j = self.t, self.pos, 0
                self.t, self.pos = int((self.t + 1 + rng.integers(k - 1)) % k), None
            if self.old is not None and rng.random() < self.linger * self.fade ** self.j:
                self.old_pos, w = self._step(rng, self.old, self.old_pos)
            else:
                self.pos, w = self._step(rng, self.t, self.pos)
            if self.old is not None:
                self.j += 1
                if self.j >= MAX_LINGER:
                    self.old, self.old_pos, self.j = None, None, 0
            out.append(w)
        return out


def world_switch(w):
    return SWITCH[min(int(w) // 4, len(SWITCH) - 1)]


def synth_thrasher(rng, w, n_birds=S5_BIRDS, n_sessions=S5_SESSIONS, tracks=S5_TRACKS):
    """Thrasher-shaped design (16 birds x 2 sessions x 3 tracks, about the size of the Bird-DB
    CATH set); symbols shared across birds; switch rate 1/25, 1/50, 1/100 for worlds 0-3, 4-7,
    8-11."""
    out = []
    for b in range(n_birds):
        bird = ThemeThrasher(rng, world_switch(w))
        for s in range(n_sessions):
            bouts = []
            for _ in range(tracks):
                bt = bird.bout(rng)
                if bt:
                    bouts.append(tuple(int(x) for x in bt))
            out.append(("t%d" % b, "s%d" % s, bouts))
    return out


# ------------------------------------------------------------------ grading (pure)

def _frac(x, key):
    return x[key] / float(x["n_worlds_planned"])


def grade12(real, s5, sc5b):
    """real: stage12_results.json; s5: selfcheck12_S5.json; sc5b: {'S0': selfcheck5b_S0.json,
    'S1': selfcheck5b_S1.json} from stage 5B (same null code). Registered grade."""
    g = {"missing": []}
    parts = {}
    for k in ("S0", "S1"):
        x = (sc5b or {}).get(k)
        if x and x.get("complete"):
            parts["5B_" + k] = _frac(x, "t5bc_exceeds")
        else:
            g["missing"].append("selfcheck5b_" + k)
    if s5 and s5.get("complete"):
        parts["S5"] = _frac(s5, "t12d_exceeds")
        g["t12c_false_exceeds_S5"] = _frac(s5, "t12c_exceeds")
    else:
        g["missing"].append("selfcheck12_S5")
    over = sorted(k for k, v in parts.items() if v > MAX_FALSE)
    if s5 and not s5.get("complete") and s5.get("t12d_exceeds", 0) / float(
            s5.get("n_worlds_planned", N_WORLDS)) > MAX_FALSE:
        over.append("S5(partial)")
    g["false_exceeds"] = parts
    g["calibrated"] = False if over else (True if len(parts) == 3 else None)
    if real is None:
        g["missing"].append("real")
        g["grade"] = "UNRESOLVED_MISSING_OUTPUT"
        return g
    a, c = real["T12a"], real["T12c"]["grade"]
    d = (real.get("T12d") or {}).get("grade")
    p_order = (real.get("T12b") or {}).get("p_upper")
    if not a.get("fire_strong"):
        grade = "NO_COMPOSITE_SIGNAL"
    elif c == "FINITE_STATE_SUFFICES":
        grade = "FINITE_STATE_SUFFICES_KGRAM"
    elif d is None:
        grade = "UNRESOLVED_MISSING_OUTPUT"
    elif d == "FINITE_STATE_SUFFICES":
        grade = "FINITE_STATE_SUFFICES_REGIME"
    elif d == "EXCEEDS_FINITE_STATE":
        if g["calibrated"] is None:
            grade = "UNRESOLVED_MISSING_OUTPUT"
        elif not g["calibrated"]:
            grade = "UNRESOLVED_UNCALIBRATED"
        elif p_order is not None and p_order <= P_ORDER:
            grade = "EXCEEDS_REGIME_FINITE_STATE_CROSS_TRACK_ORDER"
        else:
            grade = "EXCEEDS_REGIME_FINITE_STATE_WITHIN_TRACK"
    else:
        grade = "UNRESOLVED"
    g["grade"] = grade
    hs = [v.get("H", 0) for v in (real.get("models") or {}).values()]
    lobo = real.get("LOBO") or {}
    g["predictions"] = {
        "P1_T12a_fires": bool(a.get("fire_strong")),
        "P2_T12c_exceeds": c == "EXCEEDS_FINITE_STATE",
        "P3_T12d_suffices": d == "FINITE_STATE_SUFFICES",
        "P4_T12d_exceeds": d == "EXCEEDS_FINITE_STATE",
        "P5_calibrated": g["calibrated"],
        "P6_S5_t12c_exceeds_ge3": (None if "t12c_false_exceeds_S5" not in g else
                                   s5["t12c_exceeds"] >= 3),
        "P7_H_ge2_in_half": (bool(hs) and sum(1 for h in hs if h >= 2) * 2 >= len(hs)),
        "P8_track_order_p_le_005": p_order is not None and p_order <= P_ORDER,
        "P9_lobo_all_fire": bool(lobo) and all(v.get("fire_strong") for v in lobo.values()),
        "P10_final_finite_state_suffices": grade.startswith("FINITE_STATE_SUFFICES"),
    }
    return g


# ------------------------------------------------------------------ jobs (need registered deps)

def deps():
    """(vireo_s5b, vireo_stage5, bf_stage4): registered code put next to this file by gate_s12."""
    import vireo_s5b as s5b
    _v5a, vs, s4 = s5b.deps()
    return s5b, vs, s4


def load_thrasher(data_dir):
    import probe12
    info = probe12.fetch_all(data_dir)
    objs, loader = probe12.load_rdata(os.path.join(data_dir, "birdDB_all_notes.R"))
    name, df = probe12.pick_notes(objs)
    cols = {c: [str(x) for x in probe12.col(df, c, d)]
            for c, d in (("note", ""), ("file", ""), ("species", "?"), ("item", "1"))}
    rows = [{"note": n, "file": f, "species": s, "item": i}
            for n, f, s, i in zip(cols["note"], cols["file"], cols["species"], cols["item"])]
    meta = probe12.read_csv_rows(os.path.join(data_dir, "birdDB.csv"))
    keys = probe12.read_csv_rows(os.path.join(data_dir, "list_of_key_codes.csv"))
    cdays, n_sym, rep = build_thrasher(rows, meta, keys)
    rep.update({"files": info, "loader": loader, "notes_object": name})
    return cdays, rep


def _dump(path, obj, s4):
    with open(path, "w") as fh:
        json.dump(s4.jsonable(obj), fh, indent=1)


def lobo(cdays, rng, s4):
    out = {}
    for b in sorted({x[0] for x in cdays}):
        _, f = s4.curve_and_fit(s4.day_sequences([x for x in cdays if x[0] != b]), rng)
        out[b] = {"fire_strong": bool(f.get("fire_strong")), "gap": s4._gap(f)}
    return out


def run_real(data_dir, out_dir, seed, n_perm, n_surr):
    s5b, _vs, s4 = deps()
    os.makedirs(out_dir, exist_ok=True)
    cdays, report = load_thrasher(data_dir)
    _dump(os.path.join(out_dir, "load_report12.json"), report, s4)
    if not report["loader_ok"]:
        print("LOADER STOP", report["gate_failures"], flush=True)
        return None
    path = os.path.join(out_dir, "stage12_results.json")
    rng = np.random.default_rng(seed)
    t0 = time.time()
    r4 = s4.analyse(cdays, rng, n_perm, n_surr, tag="CATH-12abc")
    res = {"seed": seed, "n_perm": n_perm, "n_surr": n_surr, "T12a": r4["T4a"], "T12b": r4["T4b"],
           "T12c": r4["T4c"], "kgram": r4["kgram"], "complete": False}
    _dump(path, res, s4)
    res["LOBO"] = lobo(cdays, rng, s4)
    _dump(path, res, s4)
    r5 = s5b.analyse5b(cdays, rng, n_surr, tag="CATH-12d")
    res.update({"T12d": r5["T5Bc"], "T12d_real_curve": r5["T5a"], "models": r5["models"],
                "T12d_null_gaps": r5["null_gaps"], "T12d_null_fires": r5["null_fires"],
                "seconds": time.time() - t0, "complete": True})
    _dump(path, res, s4)
    print("STAGE12 T12a=%s T12b_p=%s T12c=%s T12d=%s" % (
        res["T12a"]["fire_strong"], res["T12b"]["p_upper"], res["T12c"]["grade"],
        res["T12d"]["grade"]), flush=True)
    return res


def run_selfcheck(out_dir, seed, n_worlds, n_surr):
    s5b, _vs, s4 = deps()
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "selfcheck12_S5.json")
    rows = []
    out = None
    for w in range(n_worlds):
        rng = np.random.default_rng([seed, 12, 5, w])
        cdays = synth_thrasher(rng, w)
        r4 = s4.analyse(cdays, rng, 0, n_surr, tag="S5#%d-kgram" % w)
        r5 = s5b.analyse5b(cdays, rng, n_surr, tag="S5#%d-regime" % w)
        rows.append({"world": "S5", "i": w, "switch": world_switch(w),
                     "t12a_fire": r4["T4a"]["fire_strong"], "real_gap": r4["T4a"]["gap"],
                     "t12c": r4["T4c"]["grade"], "t12c_p": r4["T4c"]["p_upper"],
                     "t12c_fire_rate": r4["T4c"]["fire_rate"],
                     "t12d": r5["T5Bc"]["grade"], "t12d_p": r5["T5Bc"]["p_upper"],
                     "t12d_fire_rate": r5["T5Bc"]["fire_rate"],
                     "H": [v["H"] for v in r5["models"].values()],
                     "k": [v["k"] for v in r5["models"].values()]})
        n = len(rows)
        out = {"kind": "S5", "seed": seed, "n_worlds_planned": n_worlds, "n_surr": n_surr,
               "worlds_done": n, "complete": n == n_worlds,
               "t12c_exceeds": sum(x["t12c"] == "EXCEEDS_FINITE_STATE" for x in rows),
               "t12d_exceeds": sum(x["t12d"] == "EXCEEDS_FINITE_STATE" for x in rows),
               "t12d_suffices": sum(x["t12d"] == "FINITE_STATE_SUFFICES" for x in rows),
               "t12a_fires": sum(bool(x["t12a_fire"]) for x in rows), "rows": rows}
        _dump(path, out, s4)                       # written after every world
    print("SELFCHECK12 S5 t12c exceeds %s, t12d exceeds %s of %d" % (
        out and out["t12c_exceeds"], out and out["t12d_exceeds"], n_worlds), flush=True)
    return out


def _read(path):
    if not os.path.exists(path):
        return None
    with open(path) as fh:
        return json.load(fh)


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("real")
    r.add_argument("--data-dir", required=True)
    r.add_argument("--out-dir", required=True)
    r.add_argument("--perm", type=int, default=N_PERM)
    r.add_argument("--surr", type=int, default=N_SURR)
    r.add_argument("--seed", type=int, default=SEED)
    s = sub.add_parser("selfcheck")
    s.add_argument("--out-dir", required=True)
    s.add_argument("--worlds", type=int, default=N_WORLDS)
    s.add_argument("--surr", type=int, default=N_SURR_SC)
    s.add_argument("--seed", type=int, default=SEED)
    gp = sub.add_parser("grade")
    gp.add_argument("--in-dir", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "real":
        run_real(a.data_dir, a.out_dir, a.seed, a.perm, a.surr)
    elif a.cmd == "selfcheck":
        run_selfcheck(a.out_dir, a.seed, a.worlds, a.surr)
    else:
        g = grade12(_read(os.path.join(a.in_dir, "stage12_results.json")),
                    _read(os.path.join(a.in_dir, "selfcheck12_S5.json")),
                    {k: v for k in ("S0", "S1")
                     for v in [_read(os.path.join(a.in_dir, "selfcheck5b_%s.json" % k))] if v})
        with open(os.path.join(a.in_dir, "grade12.json"), "w") as fh:
            json.dump(g, fh, indent=1)
        print("GRADE12", g["grade"], flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
