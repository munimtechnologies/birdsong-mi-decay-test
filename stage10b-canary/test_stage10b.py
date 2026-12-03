# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Offline tests for stage 10B (canary, longer finite-state copies). Needs numpy.
Run: python stage10b-canary/test_stage10b.py"""
import json
import math
import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import stage10b as b  # noqa: E402


def alt_songs(n=20, length=30):
    return [[i % 2 for i in range(length)] for _ in range(n)]


class TestVarOrder(unittest.TestCase):
    def test_learns_song_openings_and_never_emits_bos(self):
        songs = [[5, 1, 2], [5, 2, 1]] * 5
        m = b.VarOrderModel(songs, 3, 5)
        rng = random.Random(1)
        self.assertTrue(all(m.next_symbol([b.BOS], rng) == 5 for _ in range(50)))
        for _ in range(200):
            self.assertNotEqual(m.next_symbol([b.BOS, 1, 2, 1], rng), b.BOS)

    def test_min_count_backs_off(self):
        # context (0, 1) is followed by 7 only once; by itself 1 is followed by 2 ten times
        songs = [[0, 1, 7]] + [[3, 1, 2]] * 10
        m = b.VarOrderModel(songs, 2, 5)
        rng = random.Random(2)
        draws = [m.next_symbol([b.BOS, 0, 1], rng) for _ in range(200)]
        self.assertTrue(set(draws) <= {2, 7})
        self.assertGreater(draws.count(2), 100)
        m1 = b.VarOrderModel(songs, 2, 1)
        self.assertTrue(all(m1.next_symbol([b.BOS, 0, 1], rng) == 7 for _ in range(30)))
        use = m.context_use(songs)
        self.assertAlmostEqual(sum(use), 1.0, places=12)
        self.assertEqual(len(use), 3)


class TestLengths(unittest.TestCase):
    def test_sampler_falls_back_to_type(self):
        ph = [[(0, 3), (1, 5)]] * 5 + [[(1, 9)]]
        s = b.LengthSampler(ph, 5)
        rng = random.Random(3)
        self.assertTrue(all(s.draw(0, 1, rng) == 5 for _ in range(20)))
        self.assertTrue(all(s.draw(b.BOS, 0, rng) == 3 for _ in range(20)))
        self.assertTrue({s.draw(b.BOS, 1, rng) for _ in range(300)} <= {5, 9})
        self.assertEqual(s.draw(0, 42, rng), 1)

    def test_cuts_and_bins(self):
        ph = [[(0, n) for n in (1, 2, 3, 4, 5, 6)]]
        cuts = b.length_cuts(ph)
        self.assertEqual(cuts[0], (3, 5))
        self.assertEqual([b.length_bin(n, cuts[0]) for n in (1, 2, 3, 4, 5, 6)], [0, 0, 1, 1, 2, 2])


def bird_songs(rng, types, n=12):
    out = []
    for _ in range(n):
        s, t = [], rng.choice(types)
        for _ in range(rng.randrange(5, 10)):
            s.extend([t] * rng.choice((2, 3, 6)))
            t = rng.choice([x for x in types if x != t])
        out.append(s)
    return out


class TestGenerators(unittest.TestCase):
    def setUp(self):
        rng = random.Random(4)
        self.songs = bird_songs(rng, [0, 1, 2]) + bird_songs(rng, [3, 4])
        self.groups = ["x"] * 12 + ["y"] * 12

    def check(self, gens):
        rng = random.Random(5)
        out = b.corpus(gens, self.songs, self.groups, rng)
        self.assertEqual([len(s) for s in out], [len(s) for s in self.songs])
        for s, g in zip(out, self.groups):
            self.assertTrue(set(s) <= ({0, 1, 2} if g == "x" else {3, 4}))
            allowed = {x + y + z for x in (0, 2, 3, 6) for y in (0, 2, 3, 6) for z in (2, 3, 6)}
            for _, n in b.s10.phrases(s)[:-1]:
                self.assertIn(n, allowed)  # rare merges of equal neighbours stay possible
        return out

    def test_e7(self):
        gens = b.build_gens("E7", self.songs, self.groups, 5, 1)
        self.check(gens)
        json.dumps(b.gen_info(gens))

    def test_j3_lengths_come_from_tokens(self):
        gens = b.build_gens("J3", self.songs, self.groups, 5, 1)
        out = self.check(gens)
        self.assertTrue(all(len(s) > 0 for s in out))

    def test_hmm(self):
        gens = b.build_gens("H8", self.songs, self.groups, 5, 1)
        self.check(gens)
        info = b.gen_info(gens)
        self.assertTrue(all(math.isfinite(v["loglik"]) for v in info.values()))


class TestHmm(unittest.TestCase):
    def test_fit_alternation(self):
        seqs = alt_songs()
        hmm = b.fit_hmm(seqs, 2, 2, 7)
        n = sum(len(s) for s in seqs)
        self.assertGreater(hmm["loglik"] / n, -0.35)
        for row in list(hmm["A"]) + list(hmm["B"]):
            self.assertAlmostEqual(float(row.sum()), 1.0, places=9)
        self.assertAlmostEqual(float(hmm["pi"].sum()), 1.0, places=9)

    def test_sticky(self):
        hmm = b.fit_hmm(alt_songs(5, 10), 2, 3, 8, n_iter=5)
        st = b.sticky(hmm)
        for i in range(3):
            self.assertAlmostEqual(float(st["A"][i].sum()), 1.0, places=9)
            self.assertGreaterEqual(float(st["A"][i, i]), 0.5)


def rows(p):
    return {c: {"graded": True, "p_gap": p.get(c, 0.025), "fires": 0, "n": 19} for c in b.REAL_CELLS}


class TestGrade(unittest.TestCase):
    fire = {"best": "composite", "fire_strong": True, "gap": b.STAGE10_GAP}

    def selfres(self, fires_w1=True, p=0.3):
        w = {"observed": {"best": "composite", "fire_strong": fires_w1},
             "cells": {"H24": {"graded": True, "p_gap": p}}}
        return {"worlds": {"W1": w, "W2": {"observed": {"best": "exponential", "fire_strong": False}}}}

    def test_headlines(self):
        real = {"observed": dict(self.fire), "cells": rows({"H24": 0.2})}
        self.assertEqual(b.headline(real, None), ("MATCHED_BY_LONGER_FINITE_STATE", ["H24"]))
        real = {"observed": dict(self.fire), "cells": rows({})}
        self.assertEqual(b.headline(real, self.selfres())[0], "EXCEEDS_LONGER_FINITE_STATE")
        self.assertEqual(b.headline(real, self.selfres(p=0.025))[0], "EXCEEDS_BUT_SELF_CHECK_FAILED")
        self.assertEqual(b.headline(real, self.selfres(fires_w1=False))[0],
                         "EXCEEDS_LONGER_FINITE_STATE_UNCHECKED")
        self.assertEqual(b.headline(real, None)[0], "EXCEEDS_LONGER_FINITE_STATE_UNCHECKED")
        real["cells"]["J3"]["graded"] = False
        self.assertEqual(b.headline(real, None)[0], "UNGRADED")
        self.assertEqual(b.headline({"observed": {"best": "exponential", "fire_strong": False}})[0], "NO_FIRE")

    def test_grade_results(self):
        real = {"observed": dict(self.fire), "cells": rows({"E7": 0.5})}
        g = b.grade_results(real, self.selfres())
        o = g["outcomes"]
        self.assertEqual(o, {"P1": True, "P2": True, "P3": False, "P4": False, "P5": True,
                             "P6": True, "P7": True})
        self.assertEqual(g["n_graded"], 7)
        g = b.grade_results({}, None)
        self.assertEqual(g["n_graded"], 0)
        json.dumps(g)


class TestTinyRun(unittest.TestCase):
    def test_real_and_self_end_to_end(self):
        rng = random.Random(9)
        lines = ["label,onset_s,offset_s,onset_Hz,offset_Hz,audio_file,annot_file,sequence,annotation"]
        for song in range(10):
            t, typ = 0.0, rng.randrange(4)
            for _ in range(rng.randrange(6, 11)):
                for _ in range(rng.randrange(2, 6)):
                    lines.append("%s,%.3f,%.3f,0,0,s%02d.wav,a.mat,0,0" % ("abcd"[typ], t, t + 0.05, song))
                    t += 0.1
                typ = (typ + rng.randrange(1, 4)) % 4
        with tempfile.TemporaryDirectory(prefix="mv2-s10b-test-") as d:
            data = os.path.join(d, "data")
            os.makedirs(data)
            for bird in ("b1", "b2"):
                with open(os.path.join(data, bird + "_annotation.csv"), "w", encoding="utf-8") as fh:
                    fh.write("\n".join(lines) + "\n")
            old = (b.s10.SYL_DISTANCES, b.MIN_SUR)
            b.s10.SYL_DISTANCES, b.MIN_SUR = list(range(1, 13)), 2
            try:
                rc = b.run_real(data, os.path.join(d, "real"), 30, backend="stdlib", birds=("b1", "b2"),
                                n_sur=2, urls=())
                self.assertEqual(rc, 0)
                rc = b.run_self(data, os.path.join(d, "self"), 30, backend="stdlib", birds=("b1", "b2"),
                                n_sur=2, urls=())
                self.assertEqual(rc, 0)
            finally:
                b.s10.SYL_DISTANCES, b.MIN_SUR = old
            rp = os.path.join(d, "real", "stage10b_real.json")
            sp = os.path.join(d, "self", "stage10b_self.json")
            with open(rp, encoding="utf-8") as fh:
                real = json.load(fh)
            with open(sp, encoding="utf-8") as fh:
                selfres = json.load(fh)
            self.assertEqual(set(real["cells"]), set(b.REAL_CELLS))
            self.assertTrue(all(real["cells"][c]["n"] == 2 for c in b.REAL_CELLS))
            self.assertEqual(set(selfres["worlds"]), set(b.WORLDS))
            self.assertIn("finished", selfres)
            gp = os.path.join(d, "g.json")
            self.assertEqual(b.grade(rp, sp, gp), 0)
            self.assertTrue(os.path.exists(gp))


if __name__ == "__main__":
    unittest.main(verbosity=2)
