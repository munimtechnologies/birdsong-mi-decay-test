# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Offline tests for stage 10F (canary: phrase-type self-avoidance). Needs numpy.
Run: python stage10f-canary/test_stage10f.py
Every expected number below is worked out by hand in a comment next to it."""
import json
import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import stage10f as c  # noqa: E402

b = c.b


def types_of(song):
    return [int(t) for t, _ in b.s10.phrases(song)]


def lengths_of(song):
    return [int(m) for _, m in b.s10.phrases(song)]


def pair_songs(k=8, m=3):
    """Every ordered pair of distinct types as a two-phrase song, each phrase m syllables. Every row
    of the fitted chain then offers every other type, and the start row offers every type."""
    return [[(a, m), (z, m)] for a in range(k) for z in range(k) if a != z]


class TestMeasure(unittest.TestCase):
    songs = [[0, 0, 1, 1, 0], [2, 3]]

    def test_repeat_counts(self):
        # song 1 phrases 0,1,0: after the first, 1 (new) and 0 (repeat) -> 2 phrases, 1 repeat
        # song 2 phrases 2,3: after the first, 3 (new) -> 1 phrase, 0 repeats; total 3 and 1
        r = c.repeat_counts(self.songs)
        self.assertEqual(r["n_phrases_after_first"], 3)
        self.assertEqual(r["n_repeats"], 1)
        self.assertAlmostEqual(r["rate"], 1.0 / 3.0, places=12)
        st = c.repeat_stats(self.songs, ["x", "y"])
        self.assertEqual(st["birds"]["x"]["n_repeats"], 1)
        self.assertEqual(st["birds"]["x"]["n_phrases_after_first"], 2)
        self.assertEqual(st["birds"]["y"]["n_repeats"], 0)
        self.assertEqual(st["pooled"]["n_repeats"], 1)
        self.assertIsNone(c.repeat_counts([[5, 5, 5]])["rate"])

    def test_same_type_curve_by_hand(self):
        cur = c.same_type_curve(self.songs, [1, 2, 4, 5, 7])
        # song 1 = 0 0 1 1 0 (n 5, counts 3 and 2): q1 = (3*2 + 2*1) / (5*4) = 8/20 = 0.4
        # song 2 = 2 3 (n 2, counts 1 and 1): q2 = 0 / 2 = 0
        # d=1: song 1 pairs 00 01 11 10 -> 2 same of 4; song 2 pair 23 -> 0 of 1; obs 2/5 = 0.4
        #      exp = (4*0.4 + 1*0) / (4 + 1) = 1.6/5 = 0.32
        # d=2: song 1 pairs (0,1) (0,1) (1,0) -> 0 of 3; song 2 none; obs 0; exp = q1 = 0.4
        # d=4: song 1 pair (0,0) -> 1 of 1; obs 1; exp 0.4
        # d=5 and d=7: no song longer than d -> None
        self.assertEqual(cur["distances"], [1, 2, 4, 5, 7])
        self.assertEqual(cur["n_pairs"], [5, 3, 1, 0, 0])
        self.assertAlmostEqual(cur["obs"][0], 0.4, places=12)
        self.assertAlmostEqual(cur["exp"][0], 0.32, places=12)
        self.assertAlmostEqual(cur["obs"][1], 0.0, places=12)
        self.assertAlmostEqual(cur["exp"][1], 0.4, places=12)
        self.assertAlmostEqual(cur["obs"][2], 1.0, places=12)
        self.assertAlmostEqual(cur["exp"][2], 0.4, places=12)
        self.assertIsNone(cur["obs"][3])
        self.assertIsNone(cur["exp"][3])
        self.assertIsNone(cur["obs"][4])
        with self.assertRaises(ValueError):
            c.same_type_curve([[]], [1])


class TestAvoidGen(unittest.TestCase):
    def test_hard_avoidance_gives_permutations(self):
        gen = c.AvoidGen(pair_songs(), avoid=True)
        rng = random.Random(41)
        copies = [gen.song(24, rng) for _ in range(100)]
        for s in copies:
            self.assertEqual(len(s), 24)
            self.assertEqual(lengths_of(s), [3] * 8)
            self.assertEqual(sorted(types_of(s)), list(range(8)))
        r = c.repeat_counts(copies)
        # 100 songs x 7 phrases after the first, none repeated
        self.assertEqual(r["n_phrases_after_first"], 700)
        self.assertEqual(r["n_repeats"], 0)
        cur = c.same_type_curve(copies, [1, 2, 3, 9, 21])
        # every song: 8 phrases of 3. d=1: 2 same pairs per phrase, 16 of 23 pairs
        # d=2: 1 same pair per phrase, 8 of 22; d=3, 9, 21: always different phrases -> 0
        # exp: counts 3 for each of 8 types: 8*3*2 / (24*23) = 48/552
        self.assertAlmostEqual(cur["obs"][0], 16.0 / 23.0, places=12)
        self.assertAlmostEqual(cur["obs"][1], 8.0 / 22.0, places=12)
        self.assertEqual(cur["obs"][2], 0.0)
        self.assertEqual(cur["obs"][3], 0.0)
        self.assertEqual(cur["obs"][4], 0.0)
        self.assertAlmostEqual(cur["exp"][3], 48.0 / 552.0, places=12)

    def test_first_order_repeats(self):
        gen = c.AvoidGen(pair_songs(), avoid=False)
        rng = random.Random(42)
        copies = [gen.song(24, rng) for _ in range(200)]
        for s in copies:
            self.assertEqual(len(s), 24)
            self.assertEqual(lengths_of(s), [3] * 8)
        self.assertGreater(c.repeat_counts(copies)["n_repeats"], 0)
        self.assertGreater(c.same_type_curve(copies, [9])["obs"][0], 0.0)

    def test_avoidance_gives_way_when_exhausted(self):
        gen = c.AvoidGen(pair_songs(), avoid=True)
        rng = random.Random(43)
        for _ in range(50):
            s = gen.song(36, rng)
            self.assertEqual(len(s), 36)
            self.assertEqual(lengths_of(s), [3] * 12)
            self.assertEqual(sorted(types_of(s)[:8]), list(range(8)))

    def test_song_final_type_uses_type_counts(self):
        # training: one song 0 then 1. Row of start -> 0, row of 0 -> 1, type 1 has no row, so its
        # row is the type counts {0: 1, 1: 1} without 1 itself -> 0. Every phrase is 2 long.
        for avoid in (False, True):
            gen = c.AvoidGen([[(0, 2), (1, 2)]], avoid=avoid)
            self.assertEqual(gen.song(10, random.Random(44)), [0, 0, 1, 1, 0, 0, 1, 1, 0, 0])
            cands, gave_way = gen.candidates(1, {0, 1})
            self.assertEqual(cands, [(0, 1)])
            self.assertEqual(gave_way, avoid)

    def test_describe_and_errors(self):
        gen = c.AvoidGen(pair_songs(), avoid=True)
        d = gen.describe()
        self.assertEqual(d, {"avoid": True, "n_types": 8, "n_songs": 56, "n_phrases": 112,
                             "n_rows": 9})
        json.dumps(d)
        with self.assertRaises(ValueError):
            c.AvoidGen([[]], avoid=True)
        for n in (1, 2, 5, 200):
            self.assertEqual(len(gen.song(n, random.Random(n))), n)


def fixed_end_songs(rng, n=30):
    """Songs with a random middle (types 0-2, lengths 2-4) that always end with four 5s."""
    out = []
    for _ in range(n):
        s, prev = [], None
        for _ in range(rng.randrange(4, 9)):
            t = rng.choice([x for x in (0, 1, 2) if x != prev])
            s.extend([t] * rng.randrange(2, 5))
            prev = t
        s.extend([5] * 4)
        out.append(s)
    return out


class TestCellGen(unittest.TestCase):
    def test_lengths_and_birds(self):
        rng = random.Random(7)
        a = fixed_end_songs(rng, 10)
        z = [[x + 10 for x in s] for s in fixed_end_songs(rng, 10)]
        songs = a + z
        groups = ["x"] * 10 + ["y"] * 10
        for cell in c.REAL_CELLS:
            g = c.CellGen(cell, songs, groups)
            out = g.corpus(random.Random(8))
            self.assertEqual([len(s) for s in out], [len(s) for s in songs])
            for i, s in enumerate(out):
                allowed = {0, 1, 2, 5} if i < 10 else {10, 11, 12, 15}
                self.assertTrue(set(s) <= allowed, (cell, i, s))
            json.dumps(g.describe())
        with self.assertRaises(ValueError):
            c.CellGen("E15", songs, groups)
        ref = c.e7_reference(songs, groups, n=2)
        self.assertEqual(ref["n_corpora"], 2)
        self.assertEqual(len(ref["repeat_rates"]), 2)


def rows(p, n=39, fires=None):
    fires = fires or {}
    return {k: {"graded": True, "p_gap": p.get(k, 0.025), "fires": fires.get(k, 0), "n": n,
                "max_gap": -1.0} for k in c.REAL_CELLS}


def selfres(n_scored, n_fire, n_exc, graded=True, n_cand=24):
    """The first n_fire worlds fire, the first n_exc of those EXCEED their copies."""
    ws = {}
    for i in range(n_scored):
        f = i < n_fire
        w = {"family": "W-SA1", "check_cell": "SA1",
             "observed": {"best": "composite" if f else "exponential", "fire_strong": f}}
        if f:
            w["cells"] = {"SA1": {"graded": graded, "p_gap": 0.025 if i < n_exc else 0.4, "n": 39}}
        ws["S%02d" % (i + 1)] = w
    return {"n_candidates_planned": n_cand, "n_target_firing": 6, "worlds": ws}


class TestGrade(unittest.TestCase):
    fire = {"best": "composite", "fire_strong": True, "gap": 100.3568911}

    def test_self_status(self):
        s = selfres
        self.assertEqual(c.self_status(s(24, 6, 0)), "SELF_PASS")
        self.assertEqual(c.self_status(s(24, 6, 1)), "SELF_PASS")
        self.assertEqual(c.self_status(s(24, 6, 2)), "SELF_FAIL")
        self.assertEqual(c.self_status(s(24, 4, 0)), "SELF_PASS")
        self.assertEqual(c.self_status(s(24, 3, 0)), "SELF_NOT_INFORMATIVE")
        self.assertEqual(c.self_status(s(10, 3, 0)), "SELF_UNGRADED")
        self.assertEqual(c.self_status(s(24, 6, 0, graded=False)), "SELF_UNGRADED")
        self.assertIsNone(c.self_status(None))
        self.assertIsNone(c.self_status({"worlds": {}}))
        self.assertEqual(c._family_check(s(24, 6, 2), "W-SA1", 24), ("FAIL", 24, 6, 2))
        self.assertEqual(c._family_check(s(24, 3, 0), "W-SA1", 24), ("NOT_INFORMATIVE", 24, 3, 0))

    def test_headlines(self):
        ok = selfres(24, 6, 0)
        real = {"observed": dict(self.fire), "cells": rows({"SA1": 0.3}, fires={"SA1": 20})}
        self.assertEqual(c.headline(real, ok)[:2], ("AVOIDANCE_SUFFICES", ["SA1"]))
        self.assertEqual(c.headline(real, None)[0], "AVOIDANCE_SUFFICES_UNCHECKED")
        real = {"observed": dict(self.fire), "cells": rows({"FO": 0.3}, fires={"FO": 25})}
        self.assertEqual(c.headline(real, ok)[:2], ("FIRST_ORDER_SUFFICES", ["FO"]))
        # SA1: p 0.2 but fires in 19 of 39 (under half): neither matched nor exceeded
        real = {"observed": dict(self.fire), "cells": rows({"SA1": 0.2}, fires={"SA1": 19})}
        self.assertEqual(c.headline(real, ok)[0], "UNRESOLVED")
        real = {"observed": dict(self.fire), "cells": rows({})}
        self.assertEqual(c.headline(real, ok)[0], "EXCEEDS_AVOIDANCE_CHAINS")
        self.assertEqual(c.headline(real, None)[0], "EXCEEDS_AVOIDANCE_CHAINS_UNCHECKED")
        self.assertEqual(c.headline(real, selfres(24, 3, 0))[0], "EXCEEDS_AVOIDANCE_CHAINS_UNCHECKED")
        real["cells"]["SA1"]["graded"] = False
        self.assertEqual(c.headline(real, ok)[0], "UNGRADED")
        self.assertEqual(c.headline({"observed": {"best": "exponential", "fire_strong": False}})[0],
                         "NO_FIRE")
        self.assertEqual(c.headline({})[0], "NO_FIT")

    def test_grade_by_hand(self):
        real = {"observed": dict(self.fire), "cells": rows({}),
                "repeat": {"pooled": {"rate": 0.05}},
                "same_type": {"distances": [70], "obs": [0.02], "exp": [0.11]},
                "observed_sig": [0.15], "mean_sig_curve": {"SA1": [0.10], "FO": [0.05]}}
        g = c.grade_results(real, selfres(24, 0, 0))
        # Y1 |100.3568911 - 100.357| = 0.0001089 < 0.01 -> True; Y2 0.05 < 0.10 -> True
        # Y3 SA1 0 of 39 fire -> False; Y4 not matched -> False; Y5 both cells p 0.025 -> True
        # Y6 0.02 < 0.11 -> True; Y7 |0.10 - 0.15| = 0.05 < |0.05 - 0.15| = 0.10 -> True
        # Y8 0 of 24 worlds fire -> NOT_INFORMATIVE -> False
        self.assertEqual(g["outcomes"], {"Y1": True, "Y2": True, "Y3": False, "Y4": False,
                                         "Y5": True, "Y6": True, "Y7": True, "Y8": False})
        self.assertEqual(g["headline"], "EXCEEDS_AVOIDANCE_CHAINS_UNCHECKED")
        self.assertEqual(g["self_check"], "SELF_NOT_INFORMATIVE")
        self.assertEqual(g["n_graded"], 8)
        # squared errors: Y1 (0.95-1)^2 = 0.0025; Y2 (0.50-1)^2 = 0.25; Y3 0.15^2 = 0.0225;
        # Y4 0.10^2 = 0.01; Y5 (0.70-1)^2 = 0.09; Y6 (0.80-1)^2 = 0.04; Y7 (0.60-1)^2 = 0.16;
        # Y8 0.15^2 = 0.0225. Sum: 0.0025 + 0.25 + 0.0225 + 0.01 + 0.09 + 0.04 + 0.16 + 0.0225
        # = 0.5975 (re-added: 0.0475 from the three small terms, 0.54 from 0.25+0.09+0.04+0.16,
        # plus 0.01 -> 0.5975). Brier 0.5975 / 8 = 0.0746875
        self.assertAlmostEqual(g["brier"], 0.5975 / 8, places=12)
        self.assertAlmostEqual(g["brier"], 0.0746875, places=12)
        json.dumps(g)

    def test_grade_matched_and_missing(self):
        real = {"observed": dict(self.fire), "cells": rows({"SA1": 0.3}, fires={"SA1": 30}),
                "same_type": {"distances": [1, 2], "obs": [0.5, 0.4], "exp": [0.1, 0.1]}}
        g = c.grade_results(real, selfres(24, 6, 0))
        o = g["outcomes"]
        self.assertTrue(o["Y3"])
        self.assertTrue(o["Y4"])
        self.assertFalse(o["Y5"])
        self.assertIsNone(o["Y2"])
        self.assertIsNone(o["Y6"])
        self.assertIsNone(o["Y7"])
        self.assertTrue(o["Y8"])
        self.assertEqual(g["headline"], "AVOIDANCE_SUFFICES")
        g = c.grade_results(real, selfres(10, 2, 0))
        self.assertIsNone(g["outcomes"]["Y8"])
        g = c.grade_results({}, None)
        self.assertEqual(g["n_graded"], 0)
        self.assertIsNone(g["brier"])
        json.dumps(g)


def write_toy(d, seed=9):
    rng = random.Random(seed)
    lines = ["label,onset_s,offset_s,onset_Hz,offset_Hz,audio_file,annot_file,sequence,annotation"]
    for song in range(10):
        t, typ = 0.0, rng.randrange(4)
        for _ in range(rng.randrange(6, 11)):
            for _ in range(rng.randrange(2, 6)):
                lines.append("%s,%.3f,%.3f,0,0,s%02d.wav,a.mat,0,0" % ("abcd"[typ], t, t + 0.05, song))
                t += 0.1
            typ = (typ + rng.randrange(1, 4)) % 4
    data = os.path.join(d, "data")
    os.makedirs(data)
    for bird in ("b1", "b2"):
        with open(os.path.join(data, bird + "_annotation.csv"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
    return data


class TestTinyRun(unittest.TestCase):
    def setUp(self):
        self.old = (b.s10.SYL_DISTANCES, c.MIN_SUR, b.score, c.MIN_FIRE)
        b.s10.SYL_DISTANCES, c.MIN_SUR = list(range(1, 13)), 2

    def tearDown(self):
        b.s10.SYL_DISTANCES, c.MIN_SUR, b.score, c.MIN_FIRE = self.old

    def test_real_and_self_end_to_end(self):
        with tempfile.TemporaryDirectory(prefix="mv2-s10f-test-") as d:
            data = write_toy(d)
            rc = c.run_real(data, os.path.join(d, "real"), 30, backend="stdlib", birds=("b1", "b2"),
                            n_sur=2, urls=(), n_e7=1)
            self.assertEqual(rc, 0)
            rc = c.run_self(data, os.path.join(d, "self"), 30, backend="stdlib", birds=("b1", "b2"),
                            n_sur=2, urls=(), n_cand=2, n_target=1)
            self.assertEqual(rc, 0)
            rp = os.path.join(d, "real", "stage10f_real.json")
            sp = os.path.join(d, "self", "stage10f_self.json")
            with open(rp, encoding="utf-8") as fh:
                real = json.load(fh)
            with open(sp, encoding="utf-8") as fh:
                sres = json.load(fh)
            self.assertEqual(set(real["cells"]), set(c.REAL_CELLS))
            self.assertTrue(all(real["cells"][k]["n"] == 2 for k in c.REAL_CELLS))
            self.assertEqual(set(real["mean_sig_curve"]), set(c.REAL_CELLS))
            self.assertEqual(len(real["mean_same_type_curve"]["SA1"]), 12)
            self.assertEqual(len(real["copy_repeat_rates"]["FO"]), 2)
            self.assertEqual(len(real["same_type"]["obs"]), 12)
            self.assertIn("rate", real["repeat"]["pooled"])
            self.assertEqual(set(real["repeat"]["birds"]), {"b1", "b2"})
            self.assertEqual(real["e7_reference"]["n_corpora"], 1)
            self.assertIn("numpy", real["versions"])
            self.assertTrue(set(sres["worlds"]) <= {"S01", "S02"})
            self.assertIn("S01", sres["worlds"])
            self.assertIn("repeat_rate", sres["worlds"]["S01"])
            self.assertIn("finished", sres)
            gp = os.path.join(d, "g.json")
            self.assertEqual(c.grade(rp, sp, gp), 0)
            with open(gp, encoding="utf-8") as fh:
                g = json.load(fh)
            self.assertIn(g["self_check"], ("SELF_NOT_INFORMATIVE", "SELF_PASS", "SELF_FAIL",
                                            "SELF_UNGRADED"))

    def test_self_with_firing_worlds(self):
        real_score = b.score

        def fake(seqs, sd, backend="auto"):
            v, sig = real_score(seqs, sd, "stdlib")
            return {"best": "composite", "fire_strong": True, "gap": 5.0}, sig

        b.score = fake
        c.MIN_FIRE = 2
        with tempfile.TemporaryDirectory(prefix="mv2-s10f-test-") as d:
            data = write_toy(d)
            rc = c.run_self(data, os.path.join(d, "self"), 30, backend="stdlib",
                            birds=("b1", "b2"), n_sur=2, urls=(), n_cand=3, n_target=2)
            self.assertEqual(rc, 0)
            with open(os.path.join(d, "self", "stage10f_self.json"), encoding="utf-8") as fh:
                sres = json.load(fh)
        self.assertEqual(set(sres["worlds"]), {"S01", "S02"})
        for w in ("S01", "S02"):
            self.assertEqual(sres["worlds"][w]["cells"]["SA1"]["n"], 2)
            self.assertEqual(sres["worlds"][w]["cells"]["SA1"]["fires"], 2)
            self.assertIn("copy_generator", sres["worlds"][w])
            self.assertEqual(len(sres["worlds"][w]["copy_repeat_rates"]["SA1"]), 2)
        self.assertEqual(c.self_status(sres), "SELF_PASS")


if __name__ == "__main__":
    unittest.main(verbosity=2)
