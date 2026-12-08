# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Offline tests for stage 10D (canary: reversed chain, song-clock chain, clock plus 7-phrase
memory). Needs numpy. Run: python stage10d-canary/test_stage10d.py"""
import json
import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import stage10d as c  # noqa: E402

b = c.b


def two_half_song():
    """60 syllables: phrases of 3, types 0,1,0,1,... in the first half and 2,3,2,3,... after."""
    s = []
    for i in range(10):
        s.extend([i % 2] * 3)
    for i in range(10):
        s.extend([2 + i % 2] * 3)
    return s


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


class TestPosBin(unittest.TestCase):
    def test_tenths(self):
        self.assertEqual([c.pos_bin(t, 20) for t in (0, 1, 2, 19)], [0, 0, 1, 9])
        self.assertEqual(c.pos_bin(29, 60), 4)
        self.assertEqual(c.pos_bin(30, 60), 5)


class TestClockChain(unittest.TestCase):
    def test_k10_reproduces_position_dependent_song(self):
        song = two_half_song()
        ph = [b.s10.phrases(song) for _ in range(40)]
        gen = c.ClockChainGen(ph)
        rng = random.Random(1)
        for _ in range(20):
            self.assertEqual(gen.song(60, rng), song)
        d = gen.describe()
        self.assertEqual(len(d["transition_entropy_bits_by_tenth"]), 10)
        self.assertAlmostEqual(d["share_transitions_with_clock_context"], 1.0)
        self.assertGreater(d["transition_entropy_bits_position_free"], 0.1)
        json.dumps(d)

    def test_position_free_chain_does_not(self):
        song = two_half_song()
        ph = [b.s10.phrases(song) for _ in range(40)]
        free = b.TypeChainGen(ph, order=1)
        rng = random.Random(2)
        self.assertTrue(any(free.song(60, rng) != song for _ in range(20)))

    def test_back_off_and_length(self):
        rng = random.Random(3)
        songs = fixed_end_songs(rng, 8)
        gen = c.ClockChainGen([b.s10.phrases(s) for s in songs])
        for n in (1, 7, 30, 200):
            s = gen.song(n, rng)
            self.assertEqual(len(s), n)
            self.assertTrue(set(s) <= {0, 1, 2, 5})
            self.assertNotEqual(s[0], 5)  # songs never open with 5 (opening context seen 8 times)

    def test_k10x7_reproduces_position_dependent_song(self):
        song = two_half_song()
        ph = [b.s10.phrases(song) for _ in range(40)]
        gen = c.ClockE7Gen(ph)
        rng = random.Random(4)
        for _ in range(20):
            self.assertEqual(gen.song(60, rng), song)
        d = gen.describe()
        self.assertGreater(d["share_positions_with_clock_context"], 0.9)
        json.dumps(d)

    def test_k10x7_falls_back_to_e7_when_clock_context_rare(self):
        rng = random.Random(5)
        songs = fixed_end_songs(rng, 12)
        ph = [b.s10.phrases(s) for s in songs]
        gen = c.ClockE7Gen(ph)
        for n in (3, 25, 80):
            s = gen.song(n, rng)
            self.assertEqual(len(s), n)
            self.assertTrue(set(s) <= {0, 1, 2, 5})
        share = gen.describe()["share_positions_with_clock_context"]
        self.assertTrue(0.0 <= share <= 1.0)


class TestReversed(unittest.TestCase):
    def test_r7_copies_endings(self):
        rng = random.Random(6)
        songs = fixed_end_songs(rng, 30)
        ph = [b.s10.phrases(s) for s in songs]
        gen = c.ReversedChainGen(ph)
        for n in (6, 15, 40):
            s = gen.song(n, rng)
            self.assertEqual(len(s), n)
            self.assertEqual(s[-4:], [5, 5, 5, 5])
        json.dumps(gen.describe())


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
                if i < 10:
                    self.assertTrue(set(s) <= {0, 1, 2, 5}, (cell, i, s))
                else:
                    self.assertTrue(set(s) <= {10, 11, 12, 15}, (cell, i, s))
            json.dumps(g.describe())
        with self.assertRaises(ValueError):
            c.CellGen("E7", songs, groups)


def rows(p, n=39, fires=None):
    fires = fires or {}
    return {k: {"graded": True, "p_gap": p.get(k, 0.025), "fires": fires.get(k, 0), "n": n,
                "max_gap": -1.0} for k in c.REAL_CELLS}


def world(fam, fires, p, n=39):
    cell = "K10" if fam == "W-C10" else "K10x7"
    w = {"family": fam, "check_cell": cell,
         "observed": {"best": "composite" if fires else "exponential", "fire_strong": fires}}
    if fires:
        w["cells"] = {cell: {"graded": n >= c.MIN_SUR, "p_gap": p, "n": n}}
    return w


def selfres(c_fire=8, c_exceed=0, k_fire=0, k_exceed=0, n_c=12, n_k=6, c_n=39):
    ws = {}
    for i in range(n_c):
        f = i < c_fire
        ws["C%02d" % (i + 1)] = world("W-C10", f, 0.025 if i < c_exceed else 0.4, c_n)
    for i in range(n_k):
        f = i < k_fire
        ws["K%02d" % (i + 1)] = world("W-K10", f, 0.025 if i < k_exceed else 0.4)
    return {"n_c10_planned": 12, "n_k10_planned": 6, "worlds": ws}


class TestGrade(unittest.TestCase):
    fire = {"best": "composite", "fire_strong": True, "gap": 100.3568911}

    def test_self_status(self):
        self.assertEqual(c.self_status(selfres()), "SELF_PASS")
        self.assertEqual(c.self_status(selfres(c_exceed=1)), "SELF_PASS")
        self.assertEqual(c.self_status(selfres(c_exceed=2)), "SELF_FAIL")
        self.assertEqual(c.self_status(selfres(c_fire=5)), "SELF_NOT_INFORMATIVE")
        self.assertEqual(c.self_status(selfres(c_fire=5, n_c=7)), "SELF_UNGRADED")
        self.assertEqual(c.self_status(selfres(c_n=10)), "SELF_UNGRADED")
        self.assertEqual(c.self_status(selfres(k_fire=2, k_exceed=2)), "SELF_PASS")
        self.assertEqual(c.self_status(selfres(k_fire=3, k_exceed=2)), "SELF_FAIL")
        self.assertEqual(c.self_status(selfres(k_fire=3, k_exceed=1)), "SELF_PASS")
        self.assertIsNone(c.self_status(None))

    def test_headlines(self):
        ok = selfres()
        real = {"observed": dict(self.fire), "cells": rows({"K10": 0.3}, fires={"K10": 20})}
        self.assertEqual(c.headline(real, ok)[:2], ("CLOCK_SUFFICES", ["K10"]))
        self.assertEqual(c.headline(real, None)[0], "CLOCK_SUFFICES_UNCHECKED")
        # p > 0.05 but fires in under half: not matched
        real = {"observed": dict(self.fire), "cells": rows({"K10": 0.3}, fires={"K10": 19})}
        self.assertEqual(c.headline(real, ok)[0], "UNRESOLVED")
        real = {"observed": dict(self.fire),
                "cells": rows({"K10x7": 0.2, "R7": 0.5}, fires={"K10x7": 30, "R7": 30})}
        self.assertEqual(c.headline(real, ok)[:2], ("MATCHED_BY_CLOCK_CHAIN", ["K10x7", "R7"]))
        real = {"observed": dict(self.fire), "cells": rows({})}
        self.assertEqual(c.headline(real, ok)[0], "EXCEEDS_CLOCK_CHAINS")
        self.assertEqual(c.headline(real, selfres(c_exceed=2))[0], "EXCEEDS_CLOCK_CHAINS_UNCHECKED")
        self.assertEqual(c.headline(real, selfres(c_fire=3))[0], "EXCEEDS_CLOCK_CHAINS_UNCHECKED")
        real["cells"]["R7"]["graded"] = False
        self.assertEqual(c.headline(real, ok)[0], "UNGRADED")
        self.assertEqual(c.headline({"observed": {"best": "exponential", "fire_strong": False}})[0],
                         "NO_FIRE")
        self.assertEqual(c.headline({})[0], "NO_FIT")

    def test_grade_results_and_brier(self):
        real = {"observed": dict(self.fire),
                "cells": rows({"K10": 0.3}, fires={"K10": 20, "K10x7": 25, "R7": 2})}
        g = c.grade_results(real, selfres())
        self.assertEqual(g["headline"], "CLOCK_SUFFICES")
        self.assertEqual(g["outcomes"], {"V1": True, "V2": False, "V3": True, "V4": True, "V5": True,
                                         "V6": False, "V7": True, "V8": True, "V9": False})
        self.assertEqual(g["n_graded"], 9)
        expect = sum((p - (1.0 if g["outcomes"][k] else 0.0)) ** 2 for k, _, p in c.PREDICTIONS) / 9
        self.assertAlmostEqual(g["brier"], expect, places=12)
        g = c.grade_results({"observed": dict(self.fire), "cells": rows({})}, selfres(c_fire=4))
        self.assertTrue(g["outcomes"]["V9"])
        self.assertFalse(g["outcomes"]["V7"])
        self.assertIsNone(g["outcomes"]["V8"])
        self.assertEqual(g["headline"], "EXCEEDS_CLOCK_CHAINS_UNCHECKED")
        g = c.grade_results({}, None)
        self.assertEqual(g["n_graded"], 0)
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
        self.old = (b.s10.SYL_DISTANCES, c.MIN_SUR, b.score)
        b.s10.SYL_DISTANCES, c.MIN_SUR = list(range(1, 13)), 2

    def tearDown(self):
        b.s10.SYL_DISTANCES, c.MIN_SUR, b.score = self.old

    def test_real_and_self_end_to_end(self):
        with tempfile.TemporaryDirectory(prefix="mv2-s10d-test-") as d:
            data = write_toy(d)
            rc = c.run_real(data, os.path.join(d, "real"), 30, backend="stdlib", birds=("b1", "b2"),
                            n_sur=2, urls=())
            self.assertEqual(rc, 0)
            rc = c.run_self(data, os.path.join(d, "self"), 30, backend="stdlib", birds=("b1", "b2"),
                            n_sur=2, urls=(), n_c10=2, n_k10=1)
            self.assertEqual(rc, 0)
            rp = os.path.join(d, "real", "stage10d_real.json")
            sp = os.path.join(d, "self", "stage10d_self.json")
            with open(rp, encoding="utf-8") as fh:
                real = json.load(fh)
            with open(sp, encoding="utf-8") as fh:
                sres = json.load(fh)
            self.assertEqual(set(real["cells"]), set(c.REAL_CELLS))
            self.assertTrue(all(real["cells"][k]["n"] == 2 for k in c.REAL_CELLS))
            self.assertEqual(set(real["mean_sig_curve"]), set(c.REAL_CELLS))
            self.assertEqual(len(real["mean_sig_curve"]["K10"]), 12)
            self.assertIn("generators", real)
            self.assertEqual(set(sres["worlds"]), {"C01", "C02", "K01"})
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
        old_min = c.MIN_FIRE_C10
        c.MIN_FIRE_C10 = 2
        try:
            with tempfile.TemporaryDirectory(prefix="mv2-s10d-test-") as d:
                data = write_toy(d)
                rc = c.run_self(data, os.path.join(d, "self"), 30, backend="stdlib",
                                birds=("b1", "b2"), n_sur=2, urls=(), n_c10=2, n_k10=1)
                self.assertEqual(rc, 0)
                with open(os.path.join(d, "self", "stage10d_self.json"), encoding="utf-8") as fh:
                    sres = json.load(fh)
        finally:
            c.MIN_FIRE_C10 = old_min
        for w in ("C01", "C02"):
            self.assertEqual(sres["worlds"][w]["cells"]["K10"]["n"], 2)
            self.assertEqual(sres["worlds"][w]["cells"]["K10"]["fires"], 2)
        self.assertEqual(sres["worlds"]["K01"]["cells"]["K10x7"]["n"], 2)
        self.assertIn("copy_generator", sres["worlds"]["C01"])
        c.MIN_FIRE_C10 = 2
        try:
            self.assertEqual(c.self_status(sres), "SELF_PASS")
        finally:
            c.MIN_FIRE_C10 = old_min


if __name__ == "__main__":
    unittest.main(verbosity=2)
