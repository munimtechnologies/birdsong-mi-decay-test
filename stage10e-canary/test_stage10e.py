# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Offline tests for stage 10E (canary: 15-phrase memory chain and section-switching chains).
Needs numpy. Run: python stage10e-canary/test_stage10e.py"""
import itertools
import json
import os
import random
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import stage10e as c  # noqa: E402

b = c.b


def phrases_of(song):
    return [(int(t), int(m)) for t, m in b.s10.phrases(song)]


def block(rng, n=9):
    """n phrase types from {0, 1, 2}, no two neighbours equal."""
    out, prev = [], None
    for _ in range(n):
        t = rng.choice([x for x in (0, 1, 2) if x != prev])
        out.append(t)
        prev = t
    return out


def deep_songs(n_each=20, seed=11):
    """Q (9 phrases), marker 3 or 4, R (9 phrases, same in both kinds), ending 5 (after 3) or 6
    (after 4). Every phrase is 3 syllables long. The ending depends on a phrase 10 steps back."""
    rng = random.Random(seed)
    q, r = block(rng), block(rng)
    songs = []
    for v in (0, 1):
        ph = [(t, 3) for t in q] + [(3 + v, 3)] + [(t, 3) for t in r] + [(5 + v, 3)]
        songs.extend([list(ph) for _ in range(n_each)])
    return songs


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


def switching_songs(rng, n=150, length=24, stay=0.9):
    """Two hidden sections. Phrase types: 0 first; after 0 comes 1 in section A, 2 in section B;
    after 1 or 2 comes 0. The section persists from phrase to phrase with probability `stay`."""
    songs = []
    for _ in range(n):
        z, prev, ph = rng.randrange(2), None, []
        for i in range(length):
            if i > 0 and rng.random() > stay:
                z = 1 - z
            if prev is None or prev != 0:
                x = 0
            else:
                x = 1 if z == 0 else 2
            ph.append((x, 2))
            prev = x
        songs.append(ph)
    return songs


def same_nonzero_rate(seqs):
    same = tot = 0
    for s in seqs:
        nz = [t for t, _ in b.s10.phrases(s) if t != 0]
        for a, d in zip(nz, nz[1:]):
            tot += 1
            same += int(a == d)
    return same / tot


def brute(pi, A, B, X, P, n):
    """Posterior marginals, expected transition counts and log-likelihood of one song by listing
    every section path."""
    K = len(pi)
    post = np.zeros((n, K))
    xi = np.zeros((K, K))
    total = 0.0
    paths = []
    for zs in itertools.product(range(K), repeat=n):
        p = pi[zs[0]] * B[zs[0], P[0], X[0]]
        for i in range(1, n):
            p *= A[zs[i - 1], zs[i]] * B[zs[i], P[i], X[i]]
        paths.append((zs, p))
        total += p
    for zs, p in paths:
        w = p / total
        for i, z in enumerate(zs):
            post[i, z] += w
        for i in range(1, n):
            xi[zs[i - 1], zs[i]] += w
    return float(np.log(total)), post, xi


class TestPrepare(unittest.TestCase):
    def test_arrays(self):
        ph = [[(0, 2), (1, 3), (2, 1), (0, 2)], [(1, 2), (2, 2)]]
        types, X, P, lens, mask, T = c._prepare(ph)
        self.assertEqual(types, [0, 1, 2])
        self.assertEqual(T, 3)
        self.assertEqual(X.tolist(), [[0, 1, 2, 0], [1, 2, 0, 0]])
        self.assertEqual(P.tolist(), [[0, 1, 2, 3], [0, 2, 0, 0]])
        self.assertEqual(lens.tolist(), [4, 2])
        self.assertEqual(mask.tolist(), [[True] * 4, [True, True, False, False]])
        allow = c._allowed(3)
        self.assertFalse(allow[1, 0])
        self.assertTrue(allow[0, 0])
        self.assertTrue(allow[1, 1])
        with self.assertRaises(ValueError):
            c._prepare([[]])


class TestEStep(unittest.TestCase):
    def test_matches_brute_force(self):
        ph = [[(0, 2), (1, 3), (2, 1), (0, 2)], [(1, 2), (2, 2)]]
        types, X, P, lens, mask, T = c._prepare(ph)
        rng = np.random.default_rng(3)
        K = 2
        pi = rng.random(K) + 0.5
        pi /= pi.sum()
        A = rng.random((K, K)) + 0.2
        A /= A.sum(axis=1, keepdims=True)
        B = rng.random((K, T + 1, T)) + 0.2
        B /= B.sum(axis=2, keepdims=True)
        ll, gamma, xi = c._estep(pi, A, B, X, P, mask)
        ll_exp, xi_exp = 0.0, np.zeros((K, K))
        for s in range(2):
            n = int(lens[s])
            l1, post, x1 = brute(pi, A, B, X[s], P[s], n)
            ll_exp += l1
            xi_exp += x1
            for i in range(n):
                for z in range(K):
                    self.assertAlmostEqual(gamma[s, i, z], post[i, z], places=9)
            self.assertTrue(np.all(gamma[s, n:, :] == 0))
        self.assertAlmostEqual(ll, ll_exp, places=9)
        for z in range(K):
            for z2 in range(K):
                self.assertAlmostEqual(xi[z, z2], xi_exp[z, z2], places=9)

    def test_mstep_rows_sum_to_one_and_respect_allow(self):
        ph = [[(0, 2), (1, 3), (2, 1), (0, 2)], [(1, 2), (2, 2)]]
        types, X, P, lens, mask, T = c._prepare(ph)
        rng = np.random.default_rng(4)
        K = 3
        pi = np.ones(K) / K
        A = np.ones((K, K)) / K
        B = rng.random((K, T + 1, T)) + 0.2
        B /= B.sum(axis=2, keepdims=True)
        ll, gamma, xi = c._estep(pi, A, B, X, P, mask)
        allow = c._allowed(T)
        pi2, A2, B2 = c._mstep(gamma, xi, X, P, mask, T, allow, c.SMOOTH)
        self.assertAlmostEqual(float(pi2.sum()), 1.0, places=9)
        self.assertTrue(np.allclose(A2.sum(axis=1), 1.0))
        self.assertTrue(np.allclose(B2.sum(axis=2), 1.0))
        for z in range(K):
            for x in range(T):
                self.assertEqual(B2[z, x + 1, x], 0.0)


class TestFit(unittest.TestCase):
    def test_recovers_sections_and_beats_one_section(self):
        songs = switching_songs(random.Random(21))
        f2 = c.fit_switching(songs, 2, seed=5, n_restarts=8)
        f1 = c.fit_switching(songs, 1, seed=5, n_restarts=2)
        self.assertGreater(f2["loglik"], f1["loglik"] + 100.0)
        z1, z2 = [], []
        for song, z_of in zip(f2["songs"], f2["assign"]):
            for (t, _), z in zip(song, z_of):
                if t == 1:
                    z1.append(int(z))
                elif t == 2:
                    z2.append(int(z))
        self.assertEqual(len(f2["assign"]), len(songs))
        s1 = max(set(z1), key=z1.count)
        s2 = max(set(z2), key=z2.count)
        self.assertNotEqual(s1, s2)
        self.assertGreaterEqual(z1.count(s1) / len(z1), 0.9)
        self.assertGreaterEqual(z2.count(s2) / len(z2), 0.9)

    def test_same_seed_same_fit(self):
        songs = switching_songs(random.Random(22), n=30)
        a = c.fit_switching(songs, 2, seed=7, n_restarts=2)
        d = c.fit_switching(songs, 2, seed=7, n_restarts=2)
        self.assertEqual(a["loglik"], d["loglik"])
        self.assertEqual(a["restart_lls"], d["restart_lls"])
        self.assertTrue(c._fit_seed("MS4", "real", "x") != c._fit_seed("MS8", "real", "x"))
        self.assertEqual(c._fit_seed("MS4", "real", "x"), c._fit_seed("MS4", "real", "x"))

    def test_generated_songs_keep_the_section(self):
        songs = switching_songs(random.Random(21))
        gen = c.SwitchingGen(songs, 2, seed=5)
        rng = random.Random(23)
        copies = [gen.song(48, rng) for _ in range(100)]
        self.assertTrue(all(len(s) == 48 for s in copies))
        self.assertTrue(all(set(s) <= {0, 1, 2} for s in copies))
        first_order = b.TypeChainGen(songs, order=1)
        base = [first_order.song(48, rng) for _ in range(100)]
        self.assertGreaterEqual(same_nonzero_rate(copies), 0.70)
        self.assertLessEqual(same_nonzero_rate(base), 0.62)
        d = gen.describe()
        self.assertEqual(d["k"], 2)
        self.assertEqual(len(d["section_occupancy"]), 2)
        json.dumps(d)


class TestE15(unittest.TestCase):
    def test_reaches_back_ten_phrases(self):
        songs = deep_songs()
        gen = c.E15Gen(songs)
        rng = random.Random(31)
        for _ in range(30):
            s = gen.song(60, rng)
            self.assertEqual(len(s), 60)
            marker = s[27]
            self.assertIn(marker, (3, 4))
            self.assertEqual(s[27:30], [marker] * 3)
            self.assertEqual(s[57:60], [marker + 2] * 3)
        e7 = b.TypeChainGen(songs, order=7)
        wrong = 0
        for _ in range(60):
            s = e7.song(60, rng)
            wrong += int(s[57] != s[27] + 2)
        self.assertGreater(wrong, 0)
        d = gen.describe()
        self.assertEqual(d["order"], 15)
        json.dumps(d)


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

    def test_switching_gen_lengths(self):
        rng = random.Random(9)
        songs = fixed_end_songs(rng, 12)
        gen = c.SwitchingGen([phrases_of(s) for s in songs], 8, seed=3)
        for n in (1, 7, 30, 200):
            self.assertEqual(len(gen.song(n, rng)), n)


def rows(p, n=39, fires=None):
    fires = fires or {}
    return {k: {"graded": True, "p_gap": p.get(k, 0.025), "fires": fires.get(k, 0), "n": n,
                "max_gap": -1.0} for k in c.REAL_CELLS}


def world(fam, fire, p, graded=True):
    cell = "E15" if fam == "W-E15" else "MS8"
    w = {"family": fam, "check_cell": cell,
         "observed": {"best": "composite" if fire else "exponential", "fire_strong": fire}}
    if fire:
        w["cells"] = {cell: {"graded": graded, "p_gap": p, "n": 39}}
    return w


def selfres_exact(e, m, n_cand=24, graded=True):
    """e, m = (candidates scored, worlds that fire, worlds whose copies EXCEED). Worlds are laid out
    explicitly: the first `fire` candidates fire, the rest do not; the first `exc` EXCEED."""
    ws = {}
    for pre, fam, (n, fire, exc) in (("E", "W-E15", e), ("M", "W-MS8", m)):
        for i in range(n):
            f = i < fire
            ws["%s%02d" % (pre, i + 1)] = world(fam, f, 0.025 if i < exc else 0.4, graded)
    return {"n_candidates_planned": n_cand, "n_target_firing": 6, "worlds": ws}


class TestGrade(unittest.TestCase):
    fire = {"best": "composite", "fire_strong": True, "gap": 100.3568911}

    def test_self_status(self):
        s = selfres_exact
        self.assertEqual(c.self_status(s((24, 6, 0), (24, 6, 0))), "SELF_PASS")
        self.assertEqual(c.self_status(s((24, 6, 1), (24, 6, 1))), "SELF_PASS")
        self.assertEqual(c.self_status(s((24, 6, 2), (24, 6, 0))), "SELF_FAIL")
        self.assertEqual(c.self_status(s((24, 6, 0), (24, 5, 2))), "SELF_FAIL")
        self.assertEqual(c.self_status(s((24, 3, 0), (24, 3, 0))), "SELF_NOT_INFORMATIVE")
        self.assertEqual(c.self_status(s((24, 3, 0), (24, 5, 0))), "SELF_PASS")
        self.assertEqual(c.self_status(s((10, 3, 0), (24, 6, 0))), "SELF_PASS")
        self.assertEqual(c.self_status(s((10, 3, 0), (10, 3, 0))), "SELF_UNGRADED")
        self.assertEqual(c.self_status(s((24, 6, 0), (24, 6, 0), graded=False)), "SELF_UNGRADED")
        self.assertEqual(c.self_status(s((24, 4, 0), (24, 0, 0))), "SELF_PASS")
        self.assertIsNone(c.self_status(None))
        self.assertIsNone(c.self_status({"worlds": {}}))
        fam = c._family_check(s((24, 6, 2), (24, 3, 0)), "W-E15", 24)
        self.assertEqual(fam, ("FAIL", 24, 6, 2))
        fam = c._family_check(s((24, 6, 2), (24, 3, 0)), "W-MS8", 24)
        self.assertEqual(fam, ("NOT_INFORMATIVE", 24, 3, 0))

    def test_headlines(self):
        ok = selfres_exact((24, 6, 0), (24, 6, 0))
        real = {"observed": dict(self.fire), "cells": rows({"E15": 0.3}, fires={"E15": 20})}
        self.assertEqual(c.headline(real, ok)[:2], ("DEEP_MEMORY_SUFFICES", ["E15"]))
        self.assertEqual(c.headline(real, None)[0], "DEEP_MEMORY_SUFFICES_UNCHECKED")
        real = {"observed": dict(self.fire),
                "cells": rows({"MS8": 0.2, "MS4": 0.5}, fires={"MS8": 30, "MS4": 25})}
        self.assertEqual(c.headline(real, ok)[:2], ("SECTIONS_SUFFICE", ["MS4", "MS8"]))
        real = {"observed": dict(self.fire), "cells": rows({"MS8": 0.2}, fires={"MS8": 30})}
        self.assertEqual(c.headline(real, ok)[:2], ("SECTIONS_SUFFICE", ["MS8"]))
        # p > 0.05 but fires in under half: not matched
        real = {"observed": dict(self.fire), "cells": rows({"MS8": 0.2}, fires={"MS8": 19})}
        self.assertEqual(c.headline(real, ok)[0], "UNRESOLVED")
        real = {"observed": dict(self.fire), "cells": rows({})}
        self.assertEqual(c.headline(real, ok)[0], "EXCEEDS_SECTION_CHAINS")
        self.assertEqual(c.headline(real, selfres_exact((24, 6, 2), (24, 6, 0)))[0],
                         "EXCEEDS_SECTION_CHAINS_UNCHECKED")
        self.assertEqual(c.headline(real, selfres_exact((24, 3, 0), (24, 3, 0)))[0],
                         "EXCEEDS_SECTION_CHAINS_UNCHECKED")
        self.assertEqual(c.headline(real, None)[0], "EXCEEDS_SECTION_CHAINS_UNCHECKED")
        real["cells"]["MS4"]["graded"] = False
        self.assertEqual(c.headline(real, ok)[0], "UNGRADED")
        self.assertEqual(c.headline({"observed": {"best": "exponential", "fire_strong": False}})[0],
                         "NO_FIRE")
        self.assertEqual(c.headline({})[0], "NO_FIT")

    def test_grade_results_and_brier(self):
        real = {"observed": dict(self.fire),
                "cells": rows({"E15": 0.3}, fires={"E15": 20, "MS4": 2, "MS8": 30})}
        g = c.grade_results(real, selfres_exact((24, 6, 0), (24, 6, 0)))
        self.assertEqual(g["headline"], "DEEP_MEMORY_SUFFICES")
        self.assertEqual(g["outcomes"], {"X1": True, "X2": True, "X3": True, "X4": False, "X5": False,
                                         "X6": True, "X7": True})
        self.assertEqual(g["n_graded"], 7)
        expect = sum((p - (1.0 if g["outcomes"][k] else 0.0)) ** 2 for k, _, p in c.PREDICTIONS) / 7
        self.assertAlmostEqual(g["brier"], expect, places=12)
        # MS8 candidates all scored, only 3 fire: X6 False and self-check not informative
        g = c.grade_results({"observed": dict(self.fire), "cells": rows({})},
                            selfres_exact((24, 6, 0), (24, 3, 0)))
        self.assertTrue(g["outcomes"]["X5"])
        self.assertFalse(g["outcomes"]["X6"])
        self.assertTrue(g["outcomes"]["X7"])
        # MS8 incomplete: X6 and X7 not graded
        g = c.grade_results({"observed": dict(self.fire), "cells": rows({})},
                            selfres_exact((10, 3, 0), (10, 3, 0)))
        self.assertIsNone(g["outcomes"]["X6"])
        self.assertIsNone(g["outcomes"]["X7"])
        self.assertEqual(g["headline"], "EXCEEDS_SECTION_CHAINS_UNCHECKED")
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
        self.old = (b.s10.SYL_DISTANCES, c.MIN_SUR, b.score, c.MIN_FIRE)
        b.s10.SYL_DISTANCES, c.MIN_SUR = list(range(1, 13)), 2

    def tearDown(self):
        b.s10.SYL_DISTANCES, c.MIN_SUR, b.score, c.MIN_FIRE = self.old

    def test_real_and_self_end_to_end(self):
        with tempfile.TemporaryDirectory(prefix="mv2-s10e-test-") as d:
            data = write_toy(d)
            rc = c.run_real(data, os.path.join(d, "real"), 30, backend="stdlib", birds=("b1", "b2"),
                            n_sur=2, urls=())
            self.assertEqual(rc, 0)
            rc = c.run_self(data, os.path.join(d, "self"), 30, backend="stdlib", birds=("b1", "b2"),
                            n_sur=2, urls=(), n_cand=2, n_target=1)
            self.assertEqual(rc, 0)
            rp = os.path.join(d, "real", "stage10e_real.json")
            sp = os.path.join(d, "self", "stage10e_self.json")
            with open(rp, encoding="utf-8") as fh:
                real = json.load(fh)
            with open(sp, encoding="utf-8") as fh:
                sres = json.load(fh)
            self.assertEqual(set(real["cells"]), set(c.REAL_CELLS))
            self.assertTrue(all(real["cells"][k]["n"] == 2 for k in c.REAL_CELLS))
            self.assertEqual(set(real["mean_sig_curve"]), set(c.REAL_CELLS))
            self.assertEqual(len(real["mean_sig_curve"]["MS8"]), 12)
            self.assertEqual(set(real["generators"]), set(c.REAL_CELLS))
            self.assertIn("numpy", real["versions"])
            self.assertTrue(set(sres["worlds"]) <= {"E01", "E02", "M01", "M02"})
            self.assertIn("E01", sres["worlds"])
            self.assertIn("M01", sres["worlds"])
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
        with tempfile.TemporaryDirectory(prefix="mv2-s10e-test-") as d:
            data = write_toy(d)
            rc = c.run_self(data, os.path.join(d, "self"), 30, backend="stdlib",
                            birds=("b1", "b2"), n_sur=2, urls=(), n_cand=3, n_target=2)
            self.assertEqual(rc, 0)
            with open(os.path.join(d, "self", "stage10e_self.json"), encoding="utf-8") as fh:
                sres = json.load(fh)
        self.assertEqual(set(sres["worlds"]), {"E01", "E02", "M01", "M02"})
        for w in ("E01", "E02"):
            self.assertEqual(sres["worlds"][w]["cells"]["E15"]["n"], 2)
            self.assertEqual(sres["worlds"][w]["cells"]["E15"]["fires"], 2)
        for w in ("M01", "M02"):
            self.assertEqual(sres["worlds"][w]["cells"]["MS8"]["n"], 2)
            self.assertIn("copy_generator", sres["worlds"][w])
        self.assertEqual(c.self_status(sres), "SELF_PASS")


if __name__ == "__main__":
    unittest.main(verbosity=2)
