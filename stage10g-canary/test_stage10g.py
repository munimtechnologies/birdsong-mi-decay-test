# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Offline tests for stage 10G (canary: the length ladder). Needs numpy.
Run: python stage10g-canary/test_stage10g.py
Every expected number below is worked out by hand in a comment next to it."""
import json
import math
import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import stage10g as c  # noqa: E402

f = c.f
b = c.b


def types_of(song):
    return [int(t) for t, _ in b.s10.phrases(song)]


def lengths_of(song):
    return [int(m) for _, m in b.s10.phrases(song)]


def by_type(prev, t, nxt):
    return t + 2


def by_next(prev, t, nxt):
    return 1 if nxt is None else 2 + nxt


def by_prev(prev, t, nxt):
    return 1 if prev is None else 2 + prev


def triple_songs(rule, offset=0, extra=0):
    """All 24 ordered triples of distinct types out of 4 as three-phrase songs. rule(prev, t, nxt)
    gives each phrase's length (prev None at the start, nxt None at the end; types before the
    offset is added); `extra` is added to every length."""
    out = []
    for a in range(4):
        for z in range(4):
            for y in range(4):
                if len({a, z, y}) != 3:
                    continue
                tri, s = (a, z, y), []
                for k, t in enumerate(tri):
                    prev = tri[k - 1] if k > 0 else None
                    nxt = tri[k + 1] if k < 2 else None
                    s.extend([t + offset] * (rule(prev, t, nxt) + extra))
                out.append(s)
    return out


def two_birds(rule):
    """Bird x: types 0-3. Bird y: types 10-13 and every phrase 5 syllables longer."""
    songs = triple_songs(rule) + triple_songs(rule, offset=10, extra=5)
    return songs, ["x"] * 24 + ["y"] * 24


class TestLadder(unittest.TestCase):
    def setUp(self):
        self.old = c.MIN_LEN

    def tearDown(self):
        c.MIN_LEN = self.old

    def check_order(self, songs, out):
        self.assertEqual(len(out), len(songs))
        for s, o in zip(songs, out):
            self.assertEqual(types_of(o), types_of(s))

    def test_type_rule_is_identity(self):
        # lengths depend on the type only, so every rung redraws each phrase's own length
        songs = triple_songs(by_type) + triple_songs(by_type, offset=10)
        groups = ["x"] * 24 + ["y"] * 24
        for cell in c.CELLS:
            gen = c.LadderGen(cell, songs, groups)
            out = gen.corpus(random.Random(1))
            self.assertEqual(out, songs, cell)
            # each type is in 18 of a bird's 24 songs (24 * 3 / 4) with length t + 2:
            # 18 * (2 + 3 + 4 + 5) = 18 * 14 = 252 syllables per bird, 504 for both
            self.assertEqual(gen.sizes, [504])
            json.dumps(gen.describe())
        with self.assertRaises(ValueError):
            c.LadderGen("E7", songs, groups)

    def test_levels_by_hand(self):
        songs, groups = two_birds(by_next)
        # per bird: 24 songs x 3 phrases = 72 phrases; both birds 144
        # (start, a): 6 songs start with a -> pool of 6 (>= 5): the 24 first phrases use "P"
        # (a, b), a a real type: middle phrase of (a, b, *) 2 songs + last phrase of (*, a, b)
        #   2 songs = 4 (< 5): the 48 middle and last phrases fall back to "T" (18 per type)
        # neighbour pools: (start, a, b) 2, (a, b, c) 1, (a, b, end) 2: all < 5, so LN = LP here
        lv = lambda cell: c.LadderGen(cell, songs, groups).describe()["levels"]  # noqa: E731
        self.assertEqual(lv("ID"), {"own": 144})
        self.assertEqual(lv("LT"), {"T": 144})
        self.assertEqual(lv("LP"), {"P": 48, "T": 96})
        self.assertEqual(lv("LN"), {"P": 48, "T": 96})
        d = c.LadderGen("LN", songs, groups).describe()
        self.assertEqual(d["n_phrases"], 144)
        self.assertEqual(d["n_songs"], 48)
        # pools per bird: 4 types; (prev, type): 4 starts + 12 ordered pairs = 16;
        # neighbours: 12 (start, a, b) + 24 (a, b, c) + 12 (a, b, end) = 48
        self.assertEqual(d["birds"]["x"], {"n_types": 4, "n_prev_type_pools": 16,
                                           "n_neighbour_pools": 48})
        c.MIN_LEN = 4  # now every (prev, type) pool (4 or 6) is big enough; neighbour pools are not
        self.assertEqual(lv("LP"), {"P": 144})
        self.assertEqual(lv("LN"), {"P": 144})
        c.MIN_LEN = 1
        self.assertEqual(lv("LN"), {"N": 144})
        self.assertEqual(lv("LP"), {"P": 144})
        self.assertEqual(lv("LT"), {"T": 144})

    def test_next_rule(self):
        # length = 2 + next type (1 at the song end): fixed by (prev, type, next), not by less
        c.MIN_LEN = 1
        songs, groups = two_birds(by_next)
        for cell in ("ID", "LN"):
            gen = c.LadderGen(cell, songs, groups)
            for seed in range(5):
                self.assertEqual(gen.corpus(random.Random(seed)), songs, cell)
        for cell in ("LP", "LT"):
            gen = c.LadderGen(cell, songs, groups)
            changed = 0
            for seed in range(20):
                out = gen.corpus(random.Random(seed))
                self.check_order(songs, out)
                changed += int(out != songs)
                # bird x lengths are 1..5, bird y lengths are 6..10: pools never mix birds
                for s in out[:24]:
                    self.assertTrue(1 <= min(lengths_of(s)) and max(lengths_of(s)) <= 5, s)
                for s in out[24:]:
                    self.assertTrue(6 <= min(lengths_of(s)) and max(lengths_of(s)) <= 10, s)
            self.assertGreater(changed, 0, cell)
            self.assertEqual(len(gen.sizes), 20)
            self.assertEqual(gen.sizes[-1], sum(len(s) for s in out))

    def test_prev_rule(self):
        # length = 2 + previous type (1 at the song start): fixed by (prev, type)
        c.MIN_LEN = 1
        songs, groups = two_birds(by_prev)
        for cell in ("ID", "LN", "LP"):
            gen = c.LadderGen(cell, songs, groups)
            for seed in range(5):
                self.assertEqual(gen.corpus(random.Random(seed)), songs, cell)
        gen = c.LadderGen("LT", songs, groups)
        changed = 0
        for seed in range(20):
            out = gen.corpus(random.Random(seed))
            self.check_order(songs, out)
            changed += int(out != songs)
        self.assertGreater(changed, 0)


class TestLagMI(unittest.TestCase):
    def test_lag_mi_by_hand(self):
        # 0 1 0 1 at lag 1: pairs (0,1) (1,0) (0,1), n 3. First item: 0 twice, 1 once; second
        # item: 1 twice, 0 once. MI = 2/3 * ln((2/3) / (2/3 * 2/3)) + 1/3 * ln((1/3) / (1/3 * 1/3))
        # = 2/3 * ln(3/2) + 1/3 * ln 3 = 0.270310072 + 0.366204096 = 0.636514168
        mi, n = c.lag_mi([[0, 1, 0, 1]], 1)
        self.assertEqual(n, 3)
        self.assertAlmostEqual(mi, 2.0 / 3.0 * math.log(1.5) + math.log(3.0) / 3.0, places=12)
        self.assertAlmostEqual(mi, 0.636514168, places=8)
        # lag 2: pairs (0,0) (1,1), each 1/2, marginals 1/2: MI = ln 2 = 0.693147181
        mi, n = c.lag_mi([[0, 1, 0, 1]], 2)
        self.assertEqual(n, 2)
        self.assertAlmostEqual(mi, 0.693147181, places=8)
        self.assertEqual(c.lag_mi([[0, 1, 0, 1]], 4), (None, 0))
        # independent: (0,0) (0,1) (1,0) (1,1) once each: every term is ln(1*4 / (2*2)) = 0
        mi, n = c.lag_mi([[0, 0], [0, 1], [1, 0], [1, 1]], 1)
        self.assertEqual(n, 4)
        self.assertEqual(mi, 0.0)

    def test_phrase_lag_curve_by_hand(self):
        # bird x: 0 0 1 0 0 0 1 -> phrase types 0 1 0 1 (as above): lag 1 MI 0.636514168 (n 3),
        #   lag 2 ln 2 (n 2), lag 3 one pair (0,1): MI = 1 * ln(1*1 / (1*1)) = 0 (n 1)
        # bird y: 5 5 6 and 5 7 7 -> types 5 6 and 5 7: lag 1 pairs (5,6) (5,7), first item
        #   always 5: MI 0 (n 2); no pairs at lag 2 or 3
        # weighted lag 1 = (0.636514168 * 3 + 0 * 2) / 5 = 1.909542505 / 5 = 0.381908501
        cur = c.phrase_lag_curve([[0, 0, 1, 0, 0, 0, 1], [5, 5, 6], [5, 7, 7]], ["x", "y", "y"],
                                 [1, 2, 3])
        self.assertEqual(cur["lags"], [1, 2, 3])
        self.assertEqual(cur["n_pairs"], [5, 2, 1])
        self.assertEqual(cur["birds"]["x"]["n_pairs"], [3, 2, 1])
        self.assertEqual(cur["birds"]["y"]["n_pairs"], [2, 0, 0])
        self.assertEqual(cur["birds"]["y"]["mi"], [0.0, None, None])
        self.assertAlmostEqual(cur["weighted"][0], 0.381908501, places=8)
        self.assertAlmostEqual(cur["weighted"][1], 0.693147181, places=8)
        self.assertAlmostEqual(cur["weighted"][2], 0.0, places=12)
        self.assertEqual(c.phrase_lag_curve([[1, 1]], ["x"], [1])["weighted"], [None])
        self.assertEqual(c._mean_cols([[1.0, None], [3.0, None]]), [2.0, None])


def rows(fires, n=39, gaps=None, graded=True):
    gaps = gaps or {}
    return {k: {"graded": graded, "fires": fires.get(k, 0), "n": n, "gaps": gaps.get(k, [1.0] * n),
                "p_gap": 0.5, "max_gap": 1.0} for k in c.CELLS}


class TestGrade(unittest.TestCase):
    fire = {"best": "composite", "fire_strong": True, "gap": 100.3568911}

    def head(self, fires, **kw):
        return c.headline({"observed": dict(self.fire), "cells": rows(fires, **kw)})

    def test_headlines(self):
        # keeps = at least half of 39 copies fire: 20 (40 >= 39) keeps, 19 (38 < 39) does not
        self.assertEqual(self.head({"ID": 39, "LN": 39, "LP": 39, "LT": 20}),
                         "ORDER_ALONE_KEEPS_VERDICT")
        self.assertEqual(self.head({"ID": 39, "LN": 39, "LP": 20, "LT": 19}),
                         "NEEDS_LENGTH_GIVEN_PREVIOUS_TYPE")
        self.assertEqual(self.head({"ID": 39, "LN": 30}), "NEEDS_LENGTH_GIVEN_NEIGHBOURS")
        self.assertEqual(self.head({"ID": 39}), "NEEDS_DEEPER_LENGTH_CONTEXT")
        self.assertEqual(self.head({"ID": 10, "LT": 39}), "REAL_VERDICT_SEED_FRAGILE")
        self.assertEqual(self.head({"ID": 39}, graded=False), "UNGRADED")
        self.assertEqual(c.headline({"observed": {"best": "exponential", "fire_strong": False}}),
                         "NO_FIRE")
        self.assertEqual(c.headline({}), "NO_FIT")
        self.assertTrue(c.keeps(rows({"LT": 20}), "LT"))
        self.assertFalse(c.keeps(rows({"LT": 19}), "LT"))
        self.assertIsNone(c.keeps({}, "LT"))

    def test_grade_by_hand(self):
        real = {"observed": dict(self.fire), "distances": [1, 70],
                "observed_sig": [2.0, 0.1549], "mean_sig_curve": {"LP": [1.9, 0.12]},
                "cells": rows({"ID": 3, "LN": 2, "LP": 1, "LT": 0}, n=3,
                              gaps={"ID": [95.0, 100.0, 105.0], "LN": [60.0, 70.0, 2.0],
                                    "LP": [1.0, 50.0, 2.0], "LT": [1.0, 2.0, 3.0]}),
                "phrase_lag": {"real": {"lags": [1, 4], "weighted": [1.2, 0.5]},
                               "copies": {"E7": {"mean": [1.1, 0.45]}, "FO": {"mean": [1.0, 0.3]}}}}
        g = c.grade_results(real)
        # Z1 |100.3568911 - 100.357| = 0.0001089 < 0.01 -> True; Z2 ID 3 of 3 -> True
        # Z3 sd of 95, 100, 105 = sqrt((25 + 0 + 25) / 2) = 5 < 10 -> True
        # Z4 LN 2 of 3 (4 >= 3) -> True; Z5 LP 1 of 3 (2 < 3) -> False; Z6 LT 0 -> False
        # Z7 0.12 > 0.1127 -> True; Z8 0 <= 1 <= 2 <= 3 -> True
        # Z9 0.45 / 0.5 = 0.9 >= 0.8 -> True; Z10 0.3 / 0.5 = 0.6 -> False
        self.assertEqual(g["outcomes"], {"Z1": True, "Z2": True, "Z3": True, "Z4": True,
                                         "Z5": False, "Z6": False, "Z7": True, "Z8": True,
                                         "Z9": True, "Z10": False})
        self.assertEqual(g["headline"], "NEEDS_LENGTH_GIVEN_NEIGHBOURS")
        self.assertEqual(g["n_graded"], 10)
        # squared errors: Z1 (0.95-1)^2 = 0.0025; Z2 (0.90-1)^2 = 0.01; Z3 (0.70-1)^2 = 0.09;
        # Z4 (0.55-1)^2 = 0.2025; Z5 0.45^2 = 0.2025; Z6 0.40^2 = 0.16; Z7 (0.50-1)^2 = 0.25;
        # Z8 (0.75-1)^2 = 0.0625; Z9 (0.65-1)^2 = 0.1225; Z10 0.20^2 = 0.04
        # running sum: 0.0025, 0.0125, 0.1025, 0.305, 0.5075, 0.6675, 0.9175, 0.98, 1.1025, 1.1425
        # re-added in pairs: (0.0025 + 0.0625) + (0.01 + 0.09) + (0.2025 + 0.2025) + (0.16 + 0.04)
        # + 0.25 + 0.1225 = 0.065 + 0.10 + 0.405 + 0.20 + 0.25 + 0.1225 = 1.1425; / 10 = 0.11425
        self.assertAlmostEqual(g["brier"], 0.11425, places=12)
        self.assertAlmostEqual(g["ID_gap_sd"], 5.0, places=12)
        self.assertEqual(g["ID_gap_min_max"], [95.0, 105.0])
        # medians: ID 100, LN 60, LP 2, LT 2 -> shares of the ID median 0.6, 0.02, 0.02
        self.assertEqual(g["median_gap_by_cell"], {"ID": 100.0, "LN": 60.0, "LP": 2.0, "LT": 2.0})
        self.assertAlmostEqual(g["share_of_ID_median_gap"]["LN"], 0.6, places=12)
        self.assertAlmostEqual(g["share_of_ID_median_gap"]["LT"], 0.02, places=12)
        self.assertEqual(g["signal_at_d70"]["real"], 0.1549)
        self.assertEqual(g["signal_at_d70"]["LP"], 0.12)
        self.assertIsNone(g["signal_at_d70"]["LT"])
        self.assertAlmostEqual(g["phrase_lag4_share_of_real"]["E7"], 0.9, places=12)
        self.assertAlmostEqual(g["phrase_lag4_share_of_real"]["FO"], 0.6, places=12)
        json.dumps(g)

    def test_grade_missing(self):
        g = c.grade_results({})
        self.assertEqual(g["headline"], "NO_FIT")
        self.assertEqual(g["n_graded"], 0)
        self.assertIsNone(g["brier"])
        json.dumps(g)
        # not monotone (LT fires more than LP) and no phrase-lag block
        real = {"observed": dict(self.fire), "cells": rows({"ID": 39, "LN": 39, "LP": 5, "LT": 30})}
        g = c.grade_results(real)
        self.assertFalse(g["outcomes"]["Z8"])
        self.assertTrue(g["outcomes"]["Z6"])
        self.assertIsNone(g["outcomes"]["Z7"])
        self.assertIsNone(g["outcomes"]["Z9"])
        self.assertIsNone(g["outcomes"]["Z10"])
        self.assertEqual(g["headline"], "ORDER_ALONE_KEEPS_VERDICT")
        # every default gap is 1.0, so the ID sd is 0 (< 10)
        self.assertTrue(g["outcomes"]["Z3"])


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
        self.old = (b.s10.SYL_DISTANCES, f.MIN_SUR)
        b.s10.SYL_DISTANCES, f.MIN_SUR = list(range(1, 13)), 2

    def tearDown(self):
        b.s10.SYL_DISTANCES, f.MIN_SUR = self.old

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory(prefix="mv2-s10g-test-") as d:
            data = write_toy(d)
            out = os.path.join(d, "out")
            rc = c.run(data, out, 30, backend="stdlib", birds=("b1", "b2"), n_sur=2, urls=(),
                       n_ref=1)
            self.assertEqual(rc, 0)
            rp = os.path.join(out, c.NAME)
            with open(rp, encoding="utf-8") as fh:
                real = json.load(fh)
            self.assertEqual(set(real["cells"]), set(c.CELLS))
            self.assertTrue(all(real["cells"][k]["n"] == 2 for k in c.CELLS))
            self.assertTrue(all(real["cells"][k]["graded"] for k in c.CELLS))
            self.assertEqual(set(real["mean_sig_curve"]), set(c.CELLS))
            self.assertEqual(real["distances"], list(range(1, 13)))
            # the type order is kept, so every copy has the real corpus's repeat rate
            rate = round(real["repeat"]["rate"], 6)
            for k in c.CELLS:
                self.assertEqual(real["copy_repeat_rates"][k], [rate, rate], k)
                self.assertEqual(len(real["copy_n_syllables"][k]), 2)
            self.assertEqual(real["copy_n_syllables"]["ID"], [real["n_syllables"]] * 2)
            n_ph = real["generators"]["ID"]["n_phrases"]
            self.assertEqual(real["generators"]["ID"]["levels"], {"own": n_ph})
            self.assertEqual(real["generators"]["LT"]["levels"], {"T": n_ph})
            self.assertEqual(sum(real["generators"]["LN"]["levels"].values()), n_ph)
            self.assertEqual(real["phrase_lag"]["real"]["lags"], c.LAGS)
            self.assertEqual(set(real["phrase_lag"]["copies"]), {"E7", "FO"})
            self.assertEqual(len(real["phrase_lag"]["copies"]["E7"]["mean"]), len(c.LAGS))
            self.assertEqual(real["phrase_lag"]["copies"]["FO"]["n_corpora"], 1)
            self.assertIn("numpy", real["versions"])
            self.assertIn("finished", real)
            gp = os.path.join(d, "g.json")
            self.assertEqual(c.grade(rp, gp), 0)
            with open(gp, encoding="utf-8") as fh:
                g = json.load(fh)
            self.assertIn(g["headline"], ("NO_FIT", "NO_FIRE", "REAL_VERDICT_SEED_FRAGILE",
                                          "ORDER_ALONE_KEEPS_VERDICT",
                                          "NEEDS_LENGTH_GIVEN_PREVIOUS_TYPE",
                                          "NEEDS_LENGTH_GIVEN_NEIGHBOURS",
                                          "NEEDS_DEEPER_LENGTH_CONTEXT"))
            self.assertEqual(len(g["predictions"]), 10)


if __name__ == "__main__":
    unittest.main(verbosity=2)
