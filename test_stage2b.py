# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Offline tests for stage2b.py (AMENDMENT-2B-STAGE2B-FORM.md). The pure-logic tests need only
the standard library; the fit tests run when numpy and scipy are installed and skip otherwise.

Run: python -m unittest -v test_stage2b
"""
import math
import os
import tempfile
import unittest

import stage2b as s

try:
    import numpy  # noqa: F401
    import scipy  # noqa: F401
    HAVE_SCI = True
except ImportError:
    HAVE_SCI = False


class TestPure(unittest.TestCase):
    def test_aicc_gauss(self):
        # n = 100, 2 curve parameters + sigma = 3, rss = 1
        want = 100 * math.log(0.01) + 6 + 2.0 * 3 * 4 / 96
        self.assertAlmostEqual(s.aicc_gauss(100, 2, 1.0), want, places=12)
        self.assertAlmostEqual(want, -454.26701859880916, places=9)
        self.assertTrue(math.isnan(s.aicc_gauss(5, 4, 1.0)))

    def test_rel_probs_and_verdict(self):
        a = {"exponential": 0.0, "powerlaw": 10.0, "composite": 2.0}
        w = s.rel_probs(a)
        self.assertAlmostEqual(sum(w.values()), 1.0, places=12)
        self.assertGreater(w["exponential"], w["composite"])
        v = s.verdict(a)
        self.assertEqual(v["best"], "exponential")
        self.assertFalse(v["fire_best"])
        self.assertAlmostEqual(v["gap"], -2.0, places=12)
        v2 = s.verdict({"exponential": 20.0, "powerlaw": 30.0, "composite": 0.0})
        self.assertTrue(v2["fire_best"])
        self.assertTrue(v2["fire_strong"])
        v3 = s.verdict({"exponential": 2.0, "powerlaw": 30.0, "composite": 0.0})
        self.assertTrue(v3["fire_best"])
        self.assertFalse(v3["fire_strong"])
        self.assertEqual(s.verdict({})["best"], None)

    def test_percentile_and_p(self):
        self.assertAlmostEqual(s.percentile_linear([5, 1, 3, 2, 4], 95), 4.8, places=12)
        self.assertIsNone(s.percentile_linear([], 95))
        self.assertAlmostEqual(s.upper_p(3, [1, 2, 3, 4]), 0.6, places=12)
        self.assertAlmostEqual(s.upper_p(3, [1, 2, None, float("nan"), 3, 4]), 0.6, places=12)
        self.assertIsNone(s.upper_p(None, [1, 2]))

    def test_grade_form(self):
        gaps = list(range(100))
        self.assertAlmostEqual(s.percentile_linear(gaps, 95), 94.05, places=9)
        g = s.grade_form(10.0, [False] * 100, gaps)
        self.assertEqual(g["grade"], "UNRESOLVED")
        self.assertEqual(s.grade_form(95.0, [False] * 100, gaps)["grade"], "FORM_SPECIFIC")
        fires = [True] * 60 + [False] * 40
        g2 = s.grade_form(10.0, fires, gaps)
        self.assertEqual(g2["grade"], "FORM_NOT_SPECIFIC")
        self.assertAlmostEqual(g2["fire_best_rate"], 0.6, places=12)
        self.assertEqual(s.grade_form(10.0, [True] * 10, list(range(10)))["grade"], "UNRESOLVED")
        self.assertEqual(s.grade_form(None, fires, gaps)["grade"], "UNRESOLVED")

    def test_composite_contains_exponential_plus_constant(self):
        for d in (1.0, 7.0, 100.0):
            comp = s.y_value("composite", [0.4, 0.3, 0.02, 0.0], d)
            expo = s.y_value("exponential", [0.4, 0.3], d)
            self.assertAlmostEqual(comp, expo + 0.02, places=14)
            self.assertAlmostEqual(s.y_value("exponential", [0.4, 0.3, 0.02], d, True),
                                   expo + 0.02, places=14)
        self.assertAlmostEqual(s.y_value("powerlaw", [0.5, 1.0], 4.0), 0.125, places=14)

    def test_read_their_curve(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "their_mi_1.tsv")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("dist\tmi_raw\tmi_base\n")
                for d in range(1, 121):
                    fh.write("%d\t%.17g\t%.17g\n" % (d, 1.0 / d + 0.5, 0.5))
            c = s.read_their_curve(path)
        self.assertEqual(len(c), 100)
        self.assertAlmostEqual(c[0], 1.0, places=12)
        self.assertAlmostEqual(c[99], 0.01, places=12)

    def fake(self, y_best=True, yf_best=False, w0=0.0, w5=1.0, strong=False, d=0.01,
             surr_rate=0.7, headline="FORM_NOT_SPECIFIC"):
        rec = {"Y": {"fire_best": y_best, "fire_strong": strong, "comp_d": d},
               "Yf": {"fire_best": yf_best}, "S": {"fire_best": False}}
        lv = {l: {"their": rec, "grades": {"Y": {"surr": {"fire_best_rate": surr_rate}}}}
              for l in s.LEVELS}
        return {"levels": lv, "headline": headline,
                "worlds": {"W0": {"fire_best": {"Y": w0}}, "W5": {"fire_best": {"Y": w5}}}}

    def test_outcomes_and_brier(self):
        o = s.outcomes(self.fake())
        self.assertEqual(o, {"B1": True, "B2": True, "B3": True, "B4": True, "B5": False,
                             "B6": True, "B7": False, "B8": True})
        o2 = s.outcomes(self.fake(y_best=False, surr_rate=0.2, headline="UNRESOLVED", d=0.5,
                                  w0=0.5, w5=0.5, strong=True))
        self.assertEqual(o2, {"B1": False, "B2": False, "B3": False, "B4": False, "B5": True,
                              "B6": False, "B7": True, "B8": False})
        want = sum((p - (1.0 if o[q] else 0.0)) ** 2 for q, p in s.FORECASTS) / 8
        self.assertAlmostEqual(s.brier(o), want, places=12)
        self.assertEqual(len(s.FORECASTS), 8)

    def test_compact(self):
        fits = {"Y": {"best": "composite", "fire_best": True, "fire_strong": False, "gap": 3.0,
                      "w": {"composite": 0.8}, "params": {"composite": [1, 2, 3, 0.05]}},
                "S": {"best": "exponential", "fire_best": False, "fire_strong": False,
                      "gap": -1.0, "w": {"composite": 0.2}, "params": {}}}
        c = s.compact(fits)
        self.assertEqual(c["Y"]["comp_d"], 0.05)
        self.assertNotIn("comp_d", c["S"])
        self.assertEqual(s.rate([c, c], "Y", "fire_best"), 1.0)


@unittest.skipUnless(HAVE_SCI, "numpy and scipy not installed")
class TestFits(unittest.TestCase):
    def curve(self, floor):
        return [0.5 * math.exp(-0.3 * d) + floor + 0.0005 * math.sin(1.7 * d)
                for d in range(1, 101)]

    def test_exponential_recovered(self):
        f = s.fit_form(self.curve(0.0), intercept=False)
        self.assertEqual(f["n_points"], 100)
        a, b = f["params"]["exponential"]
        self.assertAlmostEqual(a, 0.5, delta=0.02)
        self.assertAlmostEqual(b, 0.3, delta=0.02)

    def test_floor_makes_composite_win_without_intercept(self):
        f = s.fit_form(self.curve(0.02), intercept=False)
        self.assertEqual(f["best"], "composite")
        self.assertGreater(f["gap"], 10.0)
        self.assertLess(f["params"]["composite"][3], 0.2)
        g = s.fit_form(self.curve(0.02), intercept=True)
        self.assertLess(abs(g["params"]["exponential"][2] - 0.02), 0.002)
        self.assertLess(abs(g["gap"]), abs(f["gap"]))

    def test_nan_points_dropped(self):
        y = self.curve(0.0)
        y[50] = float("nan")
        self.assertEqual(s.fit_form(y)["n_points"], 99)


if __name__ == "__main__":
    unittest.main()
