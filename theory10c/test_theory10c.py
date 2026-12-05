# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Unit tests for theory10c.py (run before the THEORY-10C job)."""
import os
import random
import sys
import unittest
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import theory10c as t  # noqa: E402


class Worlds(unittest.TestCase):
    def test_shuffle_keeps_contents(self):
        enc = [[0, 1, 1, 2, 3], [4, 4, 4], [5]]
        out = t.shuffle_songs(enc, random.Random(1))
        self.assertEqual(len(out), 3)
        for a, b in zip(enc, out):
            self.assertEqual(Counter(a), Counter(b))
        self.assertEqual(enc[0], [0, 1, 1, 2, 3])  # input untouched

    def test_class_songs(self):
        out = t.class_songs([5, 12, 1], random.Random(2))
        self.assertEqual([len(s) for s in out], [5, 12, 1])
        for s in out:
            blocks = {x // t.CLASS_ALPHABET for x in s}
            self.assertEqual(len(blocks), 1)
            self.assertTrue(0 <= min(s) and max(s) < t.N_CLASSES * t.CLASS_ALPHABET)

    def test_pos_bin(self):
        self.assertEqual(t.pos_bin(0, 7), 0)
        self.assertEqual(t.pos_bin(149, 150), 9)
        self.assertEqual([t.pos_bin(i, 10) for i in range(10)], list(range(10)))
        for n in (1, 2, 3, 11, 99):
            for i in range(n):
                self.assertTrue(0 <= t.pos_bin(i, n) <= 9)

    def test_clock_model(self):
        enc = [[7] + [3] * 9, [7] + [3] * 9, [7, 3, 3, 3, 3, 3, 3, 3, 3, 3]]
        groups = ["a", "a", "a"]
        m = t.ClockModel(enc, groups)
        self.assertEqual(m.probs("a", 0), {7: 1.0})
        self.assertAlmostEqual(sum(m.probs("a", 5).values()), 1.0)
        s = m.song("a", 10, random.Random(3))
        self.assertEqual(s, [7] + [3] * 9)

    def test_clock_model_mixed_bin(self):
        enc = [[1, 2] * 10, [2, 1] * 10]
        m = t.ClockModel(enc, ["b", "b"])
        p = m.probs("b", 0)
        self.assertAlmostEqual(p[1], 0.5)
        self.assertAlmostEqual(p[2], 0.5)
        s = m.song("b", 20, random.Random(4))
        self.assertEqual(len(s), 20)
        self.assertTrue(set(s) <= {1, 2})


class Descriptives(unittest.TestCase):
    def test_plugin_mi(self):
        self.assertAlmostEqual(t.plugin_mi([(0, 0), (1, 1)] * 5), 1.0)
        self.assertAlmostEqual(t.plugin_mi([(0, 0), (0, 1), (1, 0), (1, 1)]), 0.0)

    def test_positional_mi_keys(self):
        enc = [[0, 0, 1, 1, 2] * 4, [2, 1, 0] * 7]
        out = t.positional_mi(enc, ["x", "x"])
        self.assertIn("x", out)
        for k in ("tenths", "from_start", "from_end"):
            self.assertTrue(out["x"][k] >= -1e-12)
        self.assertEqual(out["x"]["n_syllables"], 41)

    def test_length_summary(self):
        s = t.length_summary([1, 200, 50])
        self.assertEqual(s["median"], 50)
        self.assertEqual(s["max"], 200)
        self.assertAlmostEqual(s["share_over_100"], round(1 / 3, 4))


class Proposition1(unittest.TestCase):
    def test_constant_songs_give_exactly_zero(self):
        from mi_decay_null import estimator
        enc = [[0] * 30, [1] * 25, [2] * 40]
        for backend in ("stdlib", "numpy"):
            if backend == "numpy":
                try:
                    import numpy  # noqa: F401
                except ImportError:
                    continue
            mis, base = estimator.mi_curve(enc, range(1, 21), seed=5, n_shuff=1, backend=backend)
            for a, b in zip(mis, base):
                self.assertAlmostEqual(a, b, places=12)

    def test_exchangeable_mean_near_zero(self):
        from mi_decay_null import estimator
        rng = random.Random(6)
        means = []
        for r in range(30):
            lengths = [rng.randrange(20, 60) for _ in range(40)]
            enc = t.class_songs(lengths, rng, n_classes=3, alphabet=2)
            sig = estimator.sig_curve(enc, range(1, 11), seed=r, backend="stdlib")
            means.append(sum(sig) / len(sig))
        m = sum(means) / len(means)
        se = t._se(means)
        self.assertTrue(abs(m) <= 4 * se + 1e-12, (m, se))


class Grading(unittest.TestCase):
    def _row(self, n=20, fires=0, m=0.0, se=0.01, npos=50, gap=-1.0):
        return {"n": n, "n_with_gap": n, "fires": fires, "sig_grand_mean": m, "sig_grand_se": se,
                "mean_curve_n_positive": npos, "mean_gap": gap}

    def test_grade(self):
        w = {"X1": self._row(), "X2": self._row(fires=3), "C10": self._row(fires=10, npos=95, gap=20.0)}
        g = t.grade_predictions(w)
        out = {r["id"]: r["outcome"] for r in g["predictions"]}
        self.assertEqual(out, {"T1": True, "T2": False, "T3": True, "T4": True, "T5": True})
        self.assertEqual(g["n_graded"], 5)

    def test_grade_too_few(self):
        w = {"X1": self._row(n=5), "X2": self._row(m=1.0), "C10": self._row(n=3)}
        g = t.grade_predictions(w)
        out = {r["id"]: r["outcome"] for r in g["predictions"]}
        self.assertIsNone(out["T1"])
        self.assertFalse(out["T2"])
        self.assertIsNone(out["T3"])
        self.assertEqual(g["n_graded"], 1)

    def test_summarize(self):
        rows = {"X1": [{"gap": 1.0, "fire_strong": False, "sig_mean": 0.1},
                       {"gap": None, "fire_strong": True, "sig_mean": -0.1}]}
        s = t.summarize(rows, {"X1": [0.2, -0.4]}, {"X1": [1.0, 1.0]})
        self.assertEqual(s["X1"]["n_with_gap"], 1)
        self.assertEqual(s["X1"]["fires"], 1)
        self.assertEqual(s["X1"]["mean_sig_curve"], [0.1, -0.2])
        self.assertEqual(s["X1"]["mean_curve_n_positive"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
