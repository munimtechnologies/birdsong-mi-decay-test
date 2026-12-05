# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Offline tests for stage 10C (canary: within-song phrase shuffle and song-level mixtures).
Needs numpy. Run: python stage10c-canary/test_stage10c.py"""
import json
import os
import random
import sys
import tempfile
import unittest
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import stage10c as c  # noqa: E402

b = c.b


def bird_songs(rng, types, n=12):
    out = []
    for _ in range(n):
        s, t = [], rng.choice(types)
        for _ in range(rng.randrange(5, 10)):
            s.extend([t] * rng.choice((2, 3, 6)))
            t = rng.choice([x for x in types if x != t])
        out.append(s)
    return out


class TestShuffle(unittest.TestCase):
    def test_keeps_phrases_and_avoids_equal_neighbours(self):
        rng = random.Random(1)
        ph = [(0, 3), (1, 2), (0, 5), (2, 1), (1, 4), (3, 2)]
        for _ in range(200):
            q, ok = c.shuffle_phrases(ph, rng)
            self.assertTrue(ok)
            self.assertEqual(sorted(q), sorted(ph))
            self.assertTrue(c.no_equal_neighbours(q))
        self.assertEqual(ph, [(0, 3), (1, 2), (0, 5), (2, 1), (1, 4), (3, 2)])  # input untouched

    def test_uniform_over_orders(self):
        rng = random.Random(2)
        ph = [(0, 1), (1, 2), (2, 3)]
        cnt = Counter(tuple(c.shuffle_phrases(ph, rng)[0]) for _ in range(6000))
        self.assertEqual(len(cnt), 6)
        for v in cnt.values():
            self.assertTrue(850 < v < 1150, cnt)

    def test_only_valid_orders_equally_likely(self):
        rng = random.Random(3)
        ph = [(0, 1), (1, 1), (0, 2)]
        cnt = Counter(tuple(c.shuffle_phrases(ph, rng)[0]) for _ in range(2000))
        self.assertEqual(set(cnt), {((0, 1), (1, 1), (0, 2)), ((0, 2), (1, 1), (0, 1))})
        for v in cnt.values():
            self.assertTrue(850 < v < 1150, cnt)

    def test_fallback_merges_and_keeps_length(self):
        rng = random.Random(4)
        ph = [(0, 2), (0, 3), (0, 1), (1, 1)]
        q, ok = c.shuffle_phrases(ph, rng, tries=50)
        self.assertFalse(ok)
        self.assertEqual(sum(n for _, n in q), 7)
        self.assertTrue(c.no_equal_neighbours(q))
        self.assertEqual(c.shuffle_phrases([(5, 4)], rng), ([(5, 4)], True))

    def test_expand_and_composition(self):
        self.assertEqual(c.expand([(1, 2), (0, 1)]), [1, 1, 0])
        self.assertEqual(c.composition([(1, 3), (0, 1)], 3), [0.25, 0.75, 0.0])


class TestKmeans(unittest.TestCase):
    def test_two_obvious_groups(self):
        X = [[1.0, 0.0]] * 5 + [[0.9, 0.1]] * 5 + [[0.0, 1.0]] * 6
        lab, inertia = c.kmeans(X, 2, 11)
        self.assertEqual(len(set(lab[:10])), 1)
        self.assertEqual(len(set(lab[10:])), 1)
        self.assertNotEqual(lab[0], lab[10])
        self.assertLess(inertia, 0.1)

    def test_k_clipped(self):
        lab, _ = c.kmeans([[0.0], [1.0], [2.0]], 24, 3)
        self.assertEqual(sorted(set(lab)), [0, 1, 2])


class TestGenerators(unittest.TestCase):
    def setUp(self):
        rng = random.Random(5)
        a = bird_songs(rng, [0, 1, 2], 10)
        z = bird_songs(rng, [3, 4], 10)
        y = bird_songs(rng, [5, 6, 7], 8)
        self.songs = a + z + y
        self.groups = ["x"] * 20 + ["y"] * 8
        self.n_sym = 8

    def test_ps_keeps_each_song(self):
        g = c.CellGen("PS", self.songs, self.groups, self.n_sym, 1)
        out = g.corpus(random.Random(6))
        self.assertEqual(len(out), len(self.songs))
        d = g.describe()
        for s, r in zip(out, self.songs):
            self.assertEqual(Counter(s), Counter(r))
            if d["songs_merged_fallback"] == 0:
                self.assertEqual(sorted(b.s10.phrases(s)), sorted(b.s10.phrases(r)))
        self.assertEqual(d["songs_shuffled_ok"] + d["songs_merged_fallback"], len(self.songs))
        json.dumps(d)

    def test_mixture_keeps_song_level_state(self):
        g = c.CellGen("M2", self.songs, self.groups, self.n_sym, 1)
        out = g.corpus(random.Random(7))
        self.assertEqual([len(s) for s in out], [len(s) for s in self.songs])
        for i, s in enumerate(out):
            if i < 10:
                self.assertTrue(set(s) <= {0, 1, 2}, (i, s))
            elif i < 20:
                self.assertTrue(set(s) <= {3, 4}, (i, s))
            else:
                self.assertTrue(set(s) <= {5, 6, 7}, (i, s))
        info = g.describe()["birds"]
        self.assertEqual(info["x"]["k_used"], 2)
        self.assertEqual(sorted(info["x"]["cluster_sizes"]), [10, 10])
        json.dumps(info)

    def test_bad_cell(self):
        with self.assertRaises(ValueError):
            c.CellGen("Q3", self.songs, self.groups, self.n_sym, 1)


def rows(p, n=19, fires=0):
    return {k: {"graded": True, "p_gap": p.get(k, 0.025), "fires": fires, "n": n, "max_gap": -1.0}
            for k in c.REAL_CELLS}


def world(fires, p, cell):
    w = {"check_cell": cell, "observed": {"best": "composite" if fires else "exponential",
                                          "fire_strong": fires}}
    if fires:
        w["cells"] = {cell: {"graded": True, "p_gap": p}}
    return w


def selfres(wm_fires=True, wm_p=0.3, wp_fires=True, wp_p=0.4):
    return {"worlds": {"WM": world(wm_fires, wm_p, "M24"), "WP": world(wp_fires, wp_p, "PS")}}


class TestGrade(unittest.TestCase):
    fire = {"best": "composite", "fire_strong": True, "gap": c.STAGE10_GAP}

    def test_headlines(self):
        real = {"observed": dict(self.fire), "cells": rows({"M24": 0.2, "PS": 0.5})}
        self.assertEqual(c.headline(real, None), ("MATCHED_BY_SONG_MIXTURE", ["M24"]))
        real = {"observed": dict(self.fire), "cells": rows({"PS": 0.5})}
        self.assertEqual(c.headline(real, selfres()), ("ORDER_NOT_NEEDED", ["PS"]))
        self.assertEqual(c.headline(real, selfres(wp_p=0.025))[0], "EXCEEDS_SONG_MIXTURE")
        real = {"observed": dict(self.fire), "cells": rows({})}
        self.assertEqual(c.headline(real, selfres())[0], "EXCEEDS_SONG_MIXTURE")
        self.assertEqual(c.headline(real, selfres(wm_p=0.025))[0], "EXCEEDS_BUT_SELF_CHECK_FAILED")
        self.assertEqual(c.headline(real, selfres(wm_fires=False))[0], "EXCEEDS_SONG_MIXTURE_UNCHECKED")
        self.assertEqual(c.headline(real, None)[0], "EXCEEDS_SONG_MIXTURE_UNCHECKED")
        real["cells"]["M8"]["graded"] = False
        self.assertEqual(c.headline(real, None)[0], "UNGRADED")
        self.assertEqual(c.headline({"observed": {"best": "exponential", "fire_strong": False}})[0], "NO_FIRE")
        self.assertEqual(c.headline({})[0], "NO_FIT")

    def test_statuses(self):
        self.assertEqual(c.self_status(selfres()), "SELF_PASS")
        self.assertEqual(c.self_status(selfres(wm_p=0.05)), "SELF_FAIL")
        self.assertEqual(c.self_status(selfres(wm_fires=False)), "SELF_NOT_INFORMATIVE")
        self.assertIsNone(c.self_status(None))
        self.assertEqual(c.ps_check(selfres()), "PS_CHECK_PASS")
        self.assertEqual(c.ps_check(selfres(wp_p=0.025)), "PS_CHECK_FAIL")
        self.assertEqual(c.ps_check(selfres(wp_fires=False)), "PS_CHECK_NOT_INFORMATIVE")

    def test_grade_results(self):
        real = {"observed": dict(self.fire), "cells": rows({"M8": 0.5}, n=39, fires=20)}
        g = c.grade_results(real, selfres())
        self.assertEqual(g["headline"], "MATCHED_BY_SONG_MIXTURE")
        self.assertEqual(g["outcomes"], {"P1": True, "P2": True, "P3": False, "P4": True, "P5": False,
                                         "P6": True, "P7": True, "P8": True, "P9": True})
        self.assertEqual(g["n_graded"], 9)
        expect = sum((p - (1.0 if g["outcomes"][k] else 0.0)) ** 2 for k, _, p in c.PREDICTIONS) / 9
        self.assertAlmostEqual(g["brier"], expect, places=12)
        g = c.grade_results(real, selfres(wm_fires=False, wp_fires=False))
        self.assertIsNone(g["outcomes"]["P8"])
        self.assertIsNone(g["outcomes"]["P9"])
        self.assertFalse(g["outcomes"]["P7"])
        self.assertEqual(g["n_graded"], 7)
        g = c.grade_results({}, None)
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
        with tempfile.TemporaryDirectory(prefix="mv2-s10c-test-") as d:
            data = os.path.join(d, "data")
            os.makedirs(data)
            for bird in ("b1", "b2"):
                with open(os.path.join(data, bird + "_annotation.csv"), "w", encoding="utf-8") as fh:
                    fh.write("\n".join(lines) + "\n")
            old = (b.s10.SYL_DISTANCES, c.MIN_SUR)
            b.s10.SYL_DISTANCES, c.MIN_SUR = list(range(1, 13)), 2
            try:
                rc = c.run_real(data, os.path.join(d, "real"), 30, backend="stdlib", birds=("b1", "b2"),
                                n_sur=2, urls=())
                self.assertEqual(rc, 0)
                rc = c.run_self(data, os.path.join(d, "self"), 30, backend="stdlib", birds=("b1", "b2"),
                                n_sur=2, urls=())
                self.assertEqual(rc, 0)
            finally:
                b.s10.SYL_DISTANCES, c.MIN_SUR = old
            rp = os.path.join(d, "real", "stage10c_real.json")
            sp = os.path.join(d, "self", "stage10c_self.json")
            with open(rp, encoding="utf-8") as fh:
                real = json.load(fh)
            with open(sp, encoding="utf-8") as fh:
                sres = json.load(fh)
            self.assertEqual(set(real["cells"]), set(c.REAL_CELLS))
            self.assertTrue(all(real["cells"][k]["n"] == 2 for k in c.REAL_CELLS))
            self.assertEqual(set(sres["worlds"]), {"WM", "WP"})
            self.assertIn("finished", sres)
            self.assertIn("generators", real)
            gp = os.path.join(d, "g.json")
            self.assertEqual(c.grade(rp, sp, gp), 0)
            self.assertTrue(os.path.exists(gp))


if __name__ == "__main__":
    unittest.main(verbosity=2)
