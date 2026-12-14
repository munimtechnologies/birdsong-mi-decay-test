# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Tests for stage SEED-1. Pure parts use hand-computed answers; the wiring test runs the whole stage
on a small synthetic corpus with the real bf_stage4 / mi_decay modules (fetched next to this file by
get_files7.py) and checks that one SEED-1 curve equals bf_stage4.curve_and_fit for the same rng.

Erratum 2026-12-12 (before any SEED-1 output existed): test_grade_by_hand expected 1.5075 / 7, a slip
in adding the seven squared errors by hand; the correct sum is 1.5475 (see the comment in the test).
The first Inspiron start stopped at that assertion (0.22107 != 0.21536) before seed1.py ran.
seed1.py is unchanged."""
import json
import math
import os
import sys
import tempfile
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import seed1  # noqa: E402


def toy_rows(seed=3):
    rng = np.random.default_rng(seed)
    rows = []
    for bird in ("bA", "bB"):
        for day in ("d1", "d2"):
            bouts, typ = [], 0
            for _ in range(14):
                if rng.random() > 0.8:
                    typ = int(rng.integers(3))
                cur = typ * 3
                bout = []
                for _ in range(int(rng.integers(40, 70))):
                    if rng.random() < 0.3:
                        cur = typ * 3 + int(rng.integers(3))
                    bout.append(cur)
                bouts.append(bout)
            rows.append([bird, day, bouts])
    return rows


class TestPure(unittest.TestCase):
    def test_describe_and_gate(self):
        rows = [["b1", "d1", [[1, 2, 2], [], [3]]], ["b1", "d2", [[]]], ["b2", "d1", [[1, 1]]]]
        with tempfile.TemporaryDirectory(prefix="mv2-seed1-test-") as tmp:
            p = os.path.join(tmp, "days.json")
            with open(p, "w", encoding="utf-8") as fh:
                json.dump({"primary": rows, "other": 5}, fh)
            days = seed1.load_days(p)
        self.assertEqual(sorted(days), ["primary"])
        d = seed1.describe(days["primary"])
        # syllables 3+1+2 = 6; non-empty bouts 3; days with syllables 2; symbols (b1,1),(b1,2),(b1,3),(b2,1)
        self.assertEqual(d, {"n_syllables": 6, "n_bouts": 3, "n_days": 2, "n_symbols": 4})
        self.assertEqual(seed1.gate(d, {"n_syllables": 6, "n_days": 2}, 4), [])
        self.assertEqual(len(seed1.gate(d, {"n_syllables": 7, "n_days": 2}, None)), 1)
        self.assertEqual(len(seed1.gate(d, {"n_syllables": 6, "n_days": 2}, 5)), 1)

    def test_summarize_known(self):
        s = seed1.summarize([1.0, 2.0, 3.0, 4.0, None], [True, True, False, True, False], {"t": 2.5})
        self.assertEqual((s["n"], s["n_finite"], s["n_fire"]), (5, 4, 3))
        self.assertAlmostEqual(s["median"], 2.5)
        self.assertAlmostEqual(s["mean"], 2.5)
        self.assertAlmostEqual(s["sd"], math.sqrt(5.0 / 3.0))  # sum sq dev 5, ddof 1
        self.assertEqual((s["min"], s["max"]), (1.0, 4.0))
        self.assertAlmostEqual(s["q05"], 1.15)  # linear: 1 + 0.05*3
        self.assertAlmostEqual(s["q95"], 3.85)
        self.assertAlmostEqual(s["frac_above"]["t"], 0.5)
        e = seed1.summarize([None], [False], {"t": 0})
        self.assertEqual(e["n_finite"], 0)
        self.assertIsNone(e["median"])

    def test_reproduces(self):
        self.assertTrue(seed1.reproduces(198.234, 198.23, 0.01))
        self.assertFalse(seed1.reproduces(174.37, 198.23, 0.01))
        self.assertFalse(seed1.reproduces(None, 198.23, 0.01))
        self.assertTrue(seed1.reproduces(None, None, 0.01))

    def _res(self):
        def lab(sd, med, n_fire=40, frac=0.95, ok=True):
            return {"gate_ok": ok, "summary": {"n": 40, "n_finite": 40, "n_fire": n_fire, "sd": sd,
                                               "median": med,
                                               "frac_above": {"bm12_copy_p95": frac}}}
        return {"labelings": {"L7P": lab(12.0, 180.0), "LRP": lab(8.0, 195.0),
                              "L7K": lab(4.0, 220.0), "LRK": lab(3.0, 221.0, n_fire=39)},
                "averaged": {"summary": {"n": 10, "n_finite": 10, "n_fire": 10, "sd": 5.0}},
                "anchors": {"a": {"computed": True, "reproduces": True},
                            "b": {"computed": True, "reproduces": True}}}

    def test_grade_by_hand(self):
        g = seed1.grade(self._res())
        o = g["outcomes"]
        self.assertTrue(o["S1_sd_L7P_ge_10"])
        self.assertFalse(o["S2_all_sweep_fire"])          # LRK 39 of 40
        self.assertTrue(o["S3_L7P_above_bm12_p95_ge_090"])
        self.assertTrue(o["S4_avg_sd_lt_half"])            # 5 < 6
        self.assertTrue(o["S5_primary_relabel_shift_gt_sd"])  # 15 > sqrt(104) = 10.198
        self.assertTrue(o["S6_kmeans_relabel_shift_lt_sd"])   # 1 < sqrt(12.5) = 3.536
        self.assertTrue(o["S7_anchors_reproduce"])
        # S1 .45^2 = .2025, S2 .8^2 = .64, S3 .3^2 = .09, S4 .3^2 = .09, S5 .65^2 = .4225,
        # S6 .2^2 = .04, S7 .25^2 = .0625; sum 1.5475 (erratum: was written 1.5075)
        self.assertEqual(g["n_graded"], 7)
        self.assertAlmostEqual(g["brier"], 1.5475 / 7)

    def test_grade_with_failed_gate(self):
        res = self._res()
        res["labelings"]["LRP"]["gate_ok"] = False
        res["anchors"]["b"] = {"computed": False}
        g = seed1.grade(res)
        o = g["outcomes"]
        self.assertIsNone(o["S2_all_sweep_fire"])
        self.assertIsNone(o["S5_primary_relabel_shift_gt_sd"])
        self.assertIsNone(o["S7_anchors_reproduce"])
        self.assertEqual(g["n_graded"], 4)
        self.assertAlmostEqual(g["brier"], (0.2025 + 0.09 + 0.09 + 0.04) / 4)


class TestWiring(unittest.TestCase):
    def test_curve_equals_registered_curve_and_fit(self):
        bf, core = seed1.load_modules()
        days = {"primary": [(b, d, [tuple(x) for x in bouts]) for b, d, bouts in toy_rows()]}
        seqs = seed1.sequences(bf, days["primary"])
        _, fit = bf.curve_and_fit(seqs, np.random.default_rng([1, 2, 3]))
        mine = seed1.curve_gap(core, seqs, np.random.default_rng([1, 2, 3]), 1)
        want = fit.get("d_aicc_exp_minus_comp")
        if want is None:
            self.assertIsNone(mine["gap"])
        else:
            self.assertEqual(mine["gap"], float(want))
        again = seed1.curve_gap(core, seqs, np.random.default_rng([1, 2, 3]), 1)
        self.assertEqual(again, mine)
        avg = seed1.curve_gap(core, seqs, np.random.default_rng([1, 2, 3]), 3)
        self.assertIn("gap", avg)

    def test_end_to_end_toy(self):
        bf, core = seed1.load_modules()
        rows = toy_rows()
        rows_re = toy_rows(seed=4)
        prim = [(b, d, [tuple(x) for x in bouts]) for b, d, bouts in rows]
        d = seed1.describe(prim)
        _, fit = bf.curve_and_fit(seed1.sequences(bf, prim), np.random.default_rng([9, 9]))
        expected = fit.get("d_aicc_exp_minus_comp")
        expected = None if expected is None else float(expected)
        labelings = (("L7P", "s7", "primary", d["n_symbols"]), ("L7K", "s7", "kmeans", None),
                     ("LRP", "re", "primary", None), ("LRK", "re", "kmeans", None))
        anchors = (("A1", "L7P", [9, 9], expected, 1e-9), ("A2", "LRP", [9, 9], 12345.0, 1e-9))
        lines = []
        with tempfile.TemporaryDirectory(prefix="mv2-seed1-test-") as tmp:
            p7, pre = os.path.join(tmp, "a.json"), os.path.join(tmp, "b.json")
            with open(p7, "w", encoding="utf-8") as fh:
                json.dump({"primary": rows, "kmeans": rows}, fh)
            with open(pre, "w", encoding="utf-8") as fh:
                json.dump({"primary": rows_re, "kmeans": rows_re}, fh)
            out = os.path.join(tmp, "out")
            res = seed1.run_all({"s7": p7, "re": pre}, out, n_seeds=3, n_avg_seeds=2, n_avg_shuff=2,
                                labelings=labelings, anchors=anchors,
                                expect={"n_syllables": d["n_syllables"], "n_days": 4}, sha=None,
                                log=lines.append)
            self.assertTrue(os.path.exists(os.path.join(out, seed1.GRADE)))
            with open(os.path.join(out, seed1.RESULTS), encoding="utf-8") as fh:
                saved = json.load(fh)
            # LRP/LRK come from a different corpus with another syllable count: gated out.
            self.assertTrue(saved["labelings"]["L7P"]["gate_ok"])
            self.assertTrue(saved["labelings"]["L7K"]["gate_ok"])
            if seed1.describe([(b, dd, bt) for b, dd, bt in rows_re])["n_syllables"] != d["n_syllables"]:
                self.assertFalse(saved["labelings"]["LRP"]["gate_ok"])
                self.assertFalse(saved["anchors"]["A2"]["computed"])
            self.assertTrue(saved["anchors"]["A1"]["computed"])
            self.assertTrue(saved["anchors"]["A1"]["reproduces"])
            self.assertEqual(len(saved["labelings"]["L7P"]["gaps"]), 3)
            self.assertEqual(len(saved["averaged"]["gaps"]), 2)
            first = seed1.curve_gap(core, seed1.sequences(bf, prim),
                                    np.random.default_rng([seed1.SEED, 11, 0, 0]), 1)
            self.assertEqual(saved["labelings"]["L7P"]["gaps"][0], first["gap"])
            self.assertIn("brier", res["grade"])
            # resume: a second call reuses complete sets and gives the same numbers
            res2 = seed1.run_all({"s7": p7, "re": pre}, out, n_seeds=3, n_avg_seeds=2, n_avg_shuff=2,
                                 labelings=labelings, anchors=anchors,
                                 expect={"n_syllables": d["n_syllables"], "n_days": 4}, sha=None,
                                 log=lines.append)
            self.assertEqual(res2["labelings"]["L7P"]["gaps"], saved["labelings"]["L7P"]["gaps"])
        self.assertTrue(any(x.startswith("GRADE_SEED1") for x in lines))

    def test_sha_mismatch_stops_source(self):
        bf, core = seed1.load_modules()
        rows = toy_rows()
        with tempfile.TemporaryDirectory(prefix="mv2-seed1-test-") as tmp:
            p = os.path.join(tmp, "a.json")
            with open(p, "w", encoding="utf-8") as fh:
                json.dump({"primary": rows, "kmeans": rows}, fh)
            res = seed1.run_all({"s7": p, "re": os.path.join(tmp, "missing.json")},
                                os.path.join(tmp, "out"), n_seeds=1, n_avg_seeds=0,
                                sha={"s7": "0" * 64}, log=lambda s: None)
        self.assertFalse(res["sources"]["s7"]["sha_ok"])
        self.assertTrue(res["sources"]["re"]["missing"])
        self.assertTrue(all(not e["gate_ok"] for e in res["labelings"].values()))
        self.assertEqual(res["grade"]["n_graded"], 0)
        self.assertIsNone(res["grade"]["brier"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
