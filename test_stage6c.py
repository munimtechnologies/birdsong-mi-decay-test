# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Tests for stage6c.py. The decision-rule and registration tests use only the standard library;
the pipeline test runs only where numpy and the pinned modules (fetched by gate6c.py) exist."""
import importlib.util
import json
import os
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import stage6c as s  # noqa: E402

AMENDMENT = os.path.join(HERE, "AMENDMENT-6C-STAGE6C-SPEECH-FINITE.md")
E, F, U = s.EXCEEDS, s.SUFFICES, s.UNRESOLVED


def _have_pipeline():
    if importlib.util.find_spec("numpy") is None:
        return False
    return all(os.path.exists(os.path.join(HERE, f)) for f in
               ("stage6b.py", "speech_stage6.py", "bf_stage4.py", "mi_decay.py"))


class TestHeadline(unittest.TestCase):
    def test_loader_stop(self):
        self.assertEqual(s.headline6c(False, [E, E, E]), "LOADER_STOP")

    def test_exceeds_early(self):
        self.assertEqual(s.headline6c(True, [E, E, E]), E)
        self.assertEqual(s.headline6c(True, [E, F, E, U, E]), E)

    def test_sufficies(self):
        self.assertEqual(s.headline6c(True, [F, F, U, F, E]), F)

    def test_incomplete(self):
        self.assertEqual(s.headline6c(True, [E, F]), "INCOMPLETE")
        self.assertEqual(s.headline6c(True, []), "INCOMPLETE")

    def test_split(self):
        self.assertEqual(s.headline6c(True, [E, E, F, F, U]), "SPLIT_OR_UNRESOLVED")
        # four done, no grade can still reach 3
        self.assertEqual(s.headline6c(True, [E, F, U, U]), "SPLIT_OR_UNRESOLVED")


class TestHelpers(unittest.TestCase):
    def test_repro(self):
        self.assertTrue(s.repro_ok(0, 1002404, 25.942012854349286))
        self.assertTrue(s.repro_ok(3, 1001275, 11.511413089803511 * (1 + 1e-9)))
        self.assertFalse(s.repro_ok(0, 1002405, 25.942012854349286))
        self.assertFalse(s.repro_ok(1, 1003868, 17.6))
        self.assertFalse(s.repro_ok(2, 1003243, None))
        self.assertFalse(s.repro_ok(9, 1, 1.0))

    def test_median_and_rate(self):
        self.assertEqual(s.median([3, 1, 2]), 2.0)
        self.assertEqual(s.median([4, 1, 2, 3]), 2.5)
        self.assertIsNone(s.median([]))
        draws = [{"surrogate_fires": [True, False, False, False]}, {"surrogate_fires": [True]}]
        self.assertAlmostEqual(s.pooled_fire_rate(draws), 0.4)
        self.assertIsNone(s.pooled_fire_rate([]))

    def test_forecasts_and_brier(self):
        draws = [{"draw": r, "repro": True, "grade": E, "k": {"1": 2, "2": 3},
                  "surrogate_fires": [False] * 24} for r in range(5)]
        out = s.forecast_outcomes(E, draws)
        self.assertEqual(out, {"Q1": True, "Q2": False, "Q3": False, "Q4": True, "Q5": False,
                               "Q6": True})
        expected = ((0.6 - 1) ** 2 + 0.15 ** 2 + 0.2 ** 2 + (0.9 - 1) ** 2 + 0.45 ** 2
                    + (0.4 - 1) ** 2) / 6
        self.assertAlmostEqual(s.brier(out), expected)
        inc = s.forecast_outcomes("INCOMPLETE", draws[:2])
        self.assertIsNone(inc["Q1"])
        self.assertIsNone(inc["Q6"])
        self.assertIsNone(s.brier({}))

    def test_plain_and_dump(self):
        obj = {"a": float("nan"), "b": (1, 2.5), 3: [None, True]}
        self.assertEqual(s.plain(obj), {"a": None, "b": [1, 2.5], "3": [None, True]})
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.json")
            s.dump(p, obj)
            with open(p) as fh:
                self.assertEqual(json.load(fh)["b"], [1, 2.5])
            self.assertFalse(os.path.exists(p + ".tmp"))

    def test_grade_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            g = s.grade(d)
            self.assertEqual(g["headline"], "LOADER_STOP")
            self.assertTrue(os.path.exists(os.path.join(d, s.GRADE)))

    def test_grade_partial(self):
        with tempfile.TemporaryDirectory() as d:
            draws = [{"draw": r, "complete": True, "repro": True, "grade": E,
                      "k": {"1": 3}, "surrogate_fires": [False] * 24,
                      "surrogate_gaps": [1.0] * 24, "real": {"gap": 25.0, "fire_strong": True},
                      "null": {"gap_p95": 2.0, "fire_rate": 0.0}} for r in range(3)]
            draws.append({"draw": 3, "complete": False, "grade": F})
            s.dump(os.path.join(d, s.RESULTS), {"loader_ok": True, "draws": draws})
            g = s.grade(d)
            self.assertEqual(g["headline"], E)
            self.assertEqual(g["n_completed"], 3)
            self.assertEqual(g["draws"][0]["surrogate_gap_median"], 1.0)
            self.assertIsNone(g["forecast_outcomes"]["Q6"])


class TestRegistration(unittest.TestCase):
    def setUp(self):
        if not os.path.exists(AMENDMENT):
            self.skipTest("amendment not next to the test")
        with open(AMENDMENT, encoding="utf-8") as fh:
            self.text = fh.read()

    def test_constants(self):
        self.assertIn("N_SURR = 24", self.text)
        self.assertIn("SIZE = 1000000", self.text)
        self.assertIn("default_rng([20261128, 1, 2, r])", self.text)
        self.assertIn("f02fac1e93d11d7163cff4e315abc11b8032bfec", self.text)
        self.assertIn("3,000 MB", self.text)
        self.assertIn("1,080 minutes", self.text)
        self.assertEqual((s.SEED, s.SIZE, s.SIZE_INDEX, s.N_SURR, s.DECIDE),
                         (20261128, 1000000, 2, 24, 3))

    def test_forecast_rows(self):
        rows = dict(re.findall(r"\| (Q\d) \| [^|]+ \| ([0-9.]+) \|", self.text))
        self.assertEqual({q: float(p) for q, p in rows.items()}, dict(s.FORECASTS))

    def test_expected_values_listed(self):
        for r, e in s.D1_EXPECTED.items():
            self.assertIn("%d: %d, %r" % (r, e["phones"], e["gap"]), self.text)


@unittest.skipUnless(_have_pipeline(), "numpy or pinned modules missing")
class TestPipeline(unittest.TestCase):
    def test_selftest_plumbing(self):
        rec = s.selftest(n_surr=2)
        self.assertEqual(len(rec["k"]), 4)
        self.assertTrue(all(1 <= k <= 8 for k in rec["k"].values()))
        self.assertEqual(len(rec["surrogate_fires"]), 2)
        self.assertIn(rec["grade"], (E, F, U))
        # 2 surrogates are fewer than grade_null's minimum of 20
        self.assertEqual(rec["grade"], U)


if __name__ == "__main__":
    unittest.main()
