# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Offline tests for stage6f.py (stdlib only; every expected value is worked out by hand in the
comments). Run: python -m unittest -v test_stage6f"""
import math
import random
import unittest

import stage6f as s

CORPUS = [[1, 2, 3], [1, 2, 4], [2, 3]]
# order-3 counts of CORPUS (BOS = -1, two BOS on the left of each utterance):
#   order 1 ():      {1: 2, 2: 3, 3: 2, 4: 1}           8 tokens
#   order 2 (-1,):   {1: 2, 2: 1}   (1,): {2: 2}   (2,): {3: 2, 4: 1}
#   order 3 (-1,-1): {1: 2, 2: 1}   (-1,1): {2: 2}   (1,2): {3: 1, 4: 1}   (-1,2): {3: 1}


def model():
    return s.NGram(3).fit(CORPUS)


class TestNGram(unittest.TestCase):
    def test_counts(self):
        m = model()
        self.assertEqual(m.tokens, 8)
        self.assertEqual(m.counts[1][()], {1: 2, 2: 3, 3: 2, 4: 1})
        self.assertEqual(m.counts[2][(-1,)], {1: 2, 2: 1})
        self.assertEqual(m.counts[2][(2,)], {3: 2, 4: 1})
        self.assertEqual(m.counts[3][(1, 2)], {3: 1, 4: 1})
        self.assertEqual(m.counts[3][(-1, 2)], {3: 1})
        self.assertEqual(m.n_contexts(2), 3)
        self.assertEqual(m.n_contexts(3), 4)

    def test_table(self):
        words, cum, ch = model().table(2, (2,))
        self.assertEqual(words, [3, 4])
        self.assertAlmostEqual(cum[0], 1.25)   # 2 - 0.75
        self.assertAlmostEqual(cum[1], 1.5)    # + (1 - 0.75)
        self.assertEqual(ch, 3.0)
        self.assertIsNone(model().table(3, (4, 4)))
        words, cum, ch = model().table(1, ())
        self.assertEqual(words, [1, 2, 3, 4])
        self.assertEqual(cum[-1], 8.0)

    def test_prob_values(self):
        m = model()
        p1 = 3.0 / 13.0                        # (2 + 1) / (8 + 5)
        p2 = 1.25 / 3.0 + 0.75 * 2 / 3.0 * p1  # context (2,)
        p3 = 0.25 / 2.0 + 0.75 * 2 / 2.0 * p2  # context (1, 2)
        self.assertAlmostEqual(m.prob(3, [-1, -1, 1, 2], 1, 5), p1, places=12)
        self.assertAlmostEqual(m.prob(3, [-1, -1, 1, 2], 2, 5), p2, places=12)
        self.assertAlmostEqual(m.prob(3, [-1, -1, 1, 2], 3, 5), p3, places=12)
        # unseen contexts fall back to the add-one unigram
        self.assertAlmostEqual(m.prob(1, [-1, 4], 3, 5), 3.0 / 13.0, places=12)

    def test_prob_sums_to_one(self):
        m = model()
        for hist in ([-1, -1], [-1, 1], [1, 2], [-1, 2], [2, 2], [4, 4]):
            for n in (1, 2, 3):
                tot = sum(m.prob(w, hist, n, 5) for w in range(5))
                self.assertAlmostEqual(tot, 1.0, places=12, msg=(hist, n))

    def test_cross_entropy(self):
        m = model()
        self.assertAlmostEqual(m.cross_entropy([[1]], 1, 5), -math.log2(3.0 / 13.0), places=12)
        self.assertIsNone(m.cross_entropy([[]], 1, 5))

    def test_sampling_matches_model(self):
        m = model()
        r = random.Random(12345)
        n = 20000
        # sampling uses unsmoothed unigram counts: P1(3) = 2/8
        # P2(3|2) = 1.25/3 + 0.5 * 0.25 = 0.5416667; P3(3|1,2) = 0.125 + 0.75 * P2 = 0.53125
        hits = sum(1 for _ in range(n) if m.sample((1, 2), 3, r) == 3)
        self.assertAlmostEqual(hits / n, 0.53125, delta=0.02)
        seen = {m.sample((1, 2), 3, r) for _ in range(2000)}
        self.assertTrue(seen <= {1, 2, 3, 4})

    def test_unigram_ignores_history(self):
        m = model()
        r = random.Random(7)
        n = 20000
        hits = sum(1 for _ in range(n) if m.sample((1, 2), 1, r) == 2)
        self.assertAlmostEqual(hits / n, 3.0 / 8.0, delta=0.02)

    def test_topic_bag(self):
        m = model()
        r = random.Random(99)
        n = 20000
        # order 1: half the draws come from the bag
        hits = sum(1 for _ in range(n) if m.sample((1, 2), 1, r, bag=[9]) == 9)
        self.assertAlmostEqual(hits / n, 0.5, delta=0.02)
        # order 3 after (1, 2): reach order 1 with 0.75 * 0.5 = 0.375, then the bag with 0.5
        hits = sum(1 for _ in range(n) if m.sample((1, 2), 3, r, bag=[9]) == 9)
        self.assertAlmostEqual(hits / n, 0.1875, delta=0.02)


class TestGeneration(unittest.TestCase):
    def test_lengths_and_phones(self):
        m = model()
        out = s.generate_utterances(m, 3, [3, 0, 5], random.Random(1))
        self.assertEqual([len(u) for u in out], [3, 0, 5])
        self.assertTrue(all(w in (1, 2, 3, 4) for u in out for w in u))
        self.assertEqual(s.to_phones([1, 0, 1], [(5,), (6, 7)]), (6, 7, 5, 6, 7))

    def test_index_and_surrogates(self):
        wdays = [("1", "2", [((5,), (6, 7)), ((6, 7),)]), ("1", "3", [((8,),)])]
        id2word, chaps = s.index_words(wdays)
        self.assertEqual(id2word, [(5,), (6, 7), (8,)])
        self.assertEqual(chaps, {("1", "2"): [[0, 1], [1]], ("1", "3"): [[2]]})
        m = s.NGram(3).fit([u for us in chaps.values() for u in us])
        for arm in s.SURR:
            a = s.surrogate_chapters(m, arm, [("1", "2")], chaps, id2word, random.Random(5))
            b = s.surrogate_chapters(m, arm, [("1", "2")], chaps, id2word, random.Random(5))
            self.assertEqual(a, b)
            self.assertEqual(len(a), 1)
            self.assertEqual(a[0][:2], ("1", "2"))
            self.assertEqual(len(a[0][2]), 2)
            for u, n_words in zip(a[0][2], (2, 1)):
                self.assertTrue(n_words <= len(u) <= 2 * n_words)
                self.assertTrue(all(x in (5, 6, 7, 8) for x in u))


def rows_for(real_fires=(True, True, True, False, True), real_gaps=(20, 20, 20, 10, 20),
             repro=5, gaps=None, fires=None):
    gaps = gaps or {"W1": -1.0, "W2": 0.0, "W3": 1.0, "W3C": 2.0}
    fires = fires or {}
    rows = []
    for d in s.DRAWS:
        rows.append({"arm": "R", "draw": d, "rep": 0, "gap": real_gaps[d],
                     "fire_strong": real_fires[d], "repro": d < repro})
    for arm in s.SURR:
        fl = list(fires.get(arm, [False] * 10))
        g = gaps[arm]
        for d in s.DRAWS:
            for rep in s.REPS:
                rows.append({"arm": arm, "draw": d, "rep": rep,
                             "gap": g(d, rep) if callable(g) else g,
                             "fire_strong": fl[2 * d + rep]})
    return rows


DIAG = {str(d): {"xent_bits_per_word": {"W1": 10.0, "W2": 8.0, "W3": 7.0}} for d in s.DRAWS}


class TestRules(unittest.TestCase):
    def test_work_order_and_seeds(self):
        wo = s.work_order()
        self.assertEqual(len(wo), 45)
        self.assertEqual(wo[0], ("R", 0, 0))
        self.assertEqual(wo[1:6], [("W1", 0, 0), ("W2", 0, 0), ("W3", 0, 0), ("W3C", 0, 0),
                                    ("W1", 0, 1)])
        self.assertEqual(wo[9], ("R", 1, 0))
        seeds = {tuple(s.seed_for(a, d, r)) for a, d, r in wo}
        self.assertEqual(len(seeds), 45)
        self.assertEqual(s.seed_for("R", 3), [20261128, 1, 2, 3])

    def test_repro(self):
        self.assertTrue(s.repro_ok(0, 1002404, 25.942012854349286))
        self.assertFalse(s.repro_ok(0, 1002405, 25.942012854349286))
        self.assertFalse(s.repro_ok(0, 1002404, None))
        self.assertFalse(s.repro_ok(9, 1002404, 25.9))

    def test_exceeds(self):
        rows = rows_for()
        c = s.cells(rows)
        self.assertEqual(c["R"]["fires"], 4)
        self.assertEqual(c["W3"]["fires"], 0)
        self.assertEqual(c["W3"]["n"], 10)
        self.assertAlmostEqual(c["W3"]["mean_gap"], 1.0)
        self.assertEqual(s.exceed_draws(rows, "W3"), 5)
        self.assertEqual(s.headline6f(True, c, rows), s.EXCEEDS)
        self.assertEqual(s.secondary(c, rows), {"bigram": "EXCEEDS_BIGRAM",
                                                "topic": "EXCEEDS_TOPIC_TRIGRAM",
                                                "unigram": "UNIGRAM_SILENT"})
        out = s.forecast_outcomes(s.EXCEEDS, c, rows, DIAG)
        self.assertEqual(out, {"Q1": False, "Q2": True, "Q3": False, "Q4": True, "Q5": True,
                               "Q6": True, "Q7": True, "Q8": True})
        # (0.09 + 0.3025 + 0.1225 + 0.01 + 0.0025 + 0.1225 + 0.04 + 0.09) / 8
        self.assertAlmostEqual(s.brier(out), 0.78 / 8, places=12)

    def test_suffices(self):
        rows = rows_for(fires={"W3": [True] * 6 + [False] * 4})
        c = s.cells(rows)
        self.assertEqual(c["W3"]["fires"], 6)
        self.assertEqual(s.headline6f(True, c, rows), s.SUFFICES)

    def test_mixed(self):
        rows = rows_for(fires={"W3": [True] * 4 + [False] * 6})
        self.assertEqual(s.headline6f(True, s.cells(rows), rows), "MIXED")
        # no copy fires, but copies beat the real gap in every draw: not EXCEEDS
        rows = rows_for(gaps={"W1": -1.0, "W2": 0.0, "W3": 30.0, "W3C": 2.0})
        self.assertEqual(s.exceed_draws(rows, "W3"), 0)
        self.assertEqual(s.headline6f(True, s.cells(rows), rows), "MIXED")
        # one copy per draw above the real gap in 2 draws: 3 exceed draws, below the bar of 4
        rows = rows_for(gaps={"W1": -1.0, "W2": 0.0, "W3C": 2.0,
                              "W3": lambda d, rep: 50.0 if (d < 2 and rep == 1) else 1.0})
        self.assertEqual(s.exceed_draws(rows, "W3"), 3)
        self.assertEqual(s.headline6f(True, s.cells(rows), rows), "MIXED")

    def test_stops_and_missing(self):
        rows = rows_for()
        c = s.cells(rows)
        self.assertEqual(s.headline6f(False, c, rows), "LOADER_STOP")
        part = [r for r in rows if not (r["arm"] == "W3" and r["draw"] == 4 and r["rep"] == 1)]
        cp = s.cells(part)
        self.assertIsNone(cp["W3"]["fires"])
        self.assertEqual(cp["W3"]["fires_so_far"], 0)
        self.assertEqual(s.headline6f(True, cp, part), "INCOMPLETE")
        out = s.forecast_outcomes("INCOMPLETE", cp, part, {})
        self.assertIsNone(out["Q1"])
        self.assertIsNone(out["Q2"])
        self.assertIsNone(out["Q6"])
        self.assertIsNone(out["Q7"])
        self.assertIsNone(out["Q8"])
        self.assertEqual(out["Q4"], True)
        rows = rows_for(repro=3)
        self.assertEqual(s.headline6f(True, s.cells(rows), rows), "UNREPRODUCED")
        rows = rows_for(real_fires=(True, True, False, False, False))
        self.assertEqual(s.headline6f(True, s.cells(rows), rows), "REAL_DID_NOT_FIRE")
        self.assertIsNone(s.brier({}))

    def test_xent_ordered(self):
        self.assertTrue(s.xent_ordered(DIAG))
        self.assertIsNone(s.xent_ordered({}))
        bad = dict(DIAG)
        bad["2"] = {"xent_bits_per_word": {"W1": 10.0, "W2": 7.0, "W3": 8.0}}
        self.assertFalse(s.xent_ordered(bad))
        miss = dict(DIAG)
        miss["4"] = {"xent_bits_per_word": {"W1": 10.0, "W2": None, "W3": 8.0}}
        self.assertIsNone(s.xent_ordered(miss))


if __name__ == "__main__":
    unittest.main()
