# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Checks that READING-STAGE8B.md matches the raw stage-8B outputs (results/stage8b/stage8b.json and
the per-world records in results/stage8b/stage8b_worlds.json) under the registered rules of
AMENDMENT-8B-STAGE8B.md / grade8b.py (rules re-implemented here, stdlib only).

Run: python -m unittest -v test_reading_stage8b
"""
import json
import math
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results", "stage8b")
WORLDS = {
    "F2_pooled_individuals": 400,
    "F6_high_order_markov": 100,
    "F7_pooled_shared_alphabet": 100,
    "L2_fgn_h07": 100,
    "L3_fgn_h09": 100,
    "L4_shared_alphabet_heavy_bouts": 100,
    "R1_lin_tegmark_k5_d12": 100,
    "R5_pooled_recursive_birds": 100,
}
FINITE = ["F2_pooled_individuals", "F6_high_order_markov", "F7_pooled_shared_alphabet"]
LONG = ["L2_fgn_h07", "L3_fgn_h09", "L4_shared_alphabet_heavy_bouts"]
RECURSIVE = ["R1_lin_tegmark_k5_d12", "R5_pooled_recursive_birds"]
ALL = FINITE + LONG + RECURSIVE
CLASS = dict([(k, "finite-state") for k in FINITE] + [(k, "long memory") for k in LONG]
             + [(k, "recursive") for k in RECURSIVE])
FORECASTS = [("Q1", 0.70), ("Q2", 0.45), ("Q3", 0.75), ("Q4", 0.75), ("Q5", 0.35), ("Q6", 0.55),
             ("Q7", 0.10), ("Q8", 0.35)]
EXPECTED = {  # kind: (C8, C8R, composite strong)
    "F2_pooled_individuals": (15, 15, 367),
    "F6_high_order_markov": (13, 2, 0),
    "F7_pooled_shared_alphabet": (0, 0, 65),
    "L2_fgn_h07": (30, 30, 14),
    "L3_fgn_h09": (0, 0, 100),
    "L4_shared_alphabet_heavy_bouts": (1, 1, 93),
    "R1_lin_tegmark_k5_d12": (58, 48, 2),
    "R5_pooled_recursive_birds": (80, 80, 2),
}


def _log_pmf(n, k, p):
    if p <= 0.0:
        return 0.0 if k == 0 else -math.inf
    if p >= 1.0:
        return 0.0 if k == n else -math.inf
    return (math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
            + k * math.log(p) + (n - k) * math.log1p(-p))


def binom_cdf(k, n, p):
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    return min(1.0, sum(math.exp(_log_pmf(n, i, p)) for i in range(k + 1)))


def cp_bounds(k, n, alpha=0.05):
    def solve(f, target):
        lo, hi = 0.0, 1.0
        for _ in range(100):
            mid = (lo + hi) / 2.0
            if f(mid) > target:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2.0
    upper = 1.0 if k >= n else solve(lambda p: binom_cdf(k, n, p), alpha / 2.0)
    lower = 0.0 if k <= 0 else 1.0 - solve(lambda q: binom_cdf(n - k, n, q), alpha / 2.0)
    return lower, upper


def grade(fires):
    rate = {k: fires[k] / WORLDS[k] for k in ALL}
    bounds = {k: cp_bounds(fires[k], WORLDS[k]) for k in FINITE}
    fa_ok = all(rate[k] <= 0.05 and bounds[k][1] <= 0.10 for k in FINITE)
    fa_bad = any(bounds[k][0] > 0.05 for k in FINITE)
    det_ok = all(rate[k] >= 0.40 for k in RECURSIVE)
    lm = max(rate[k] for k in LONG)
    if fa_bad:
        v = "NOT_SPECIFIC"
    elif fa_ok and det_ok:
        v = "CALIBRATED_HIERARCHY_SIGNATURE" if lm < 0.30 else "CALIBRATED_LONG_MEMORY_SIGNATURE"
    elif fa_ok:
        v = "SPECIFIC_BUT_INSENSITIVE"
    else:
        v = "UNRESOLVED"
    return v, bounds, lm


class TestReadingStage8B(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(RES, "stage8b.json"), encoding="utf-8") as f:
            cls.s = json.load(f)
        with open(os.path.join(RES, "stage8b_worlds.json"), encoding="utf-8") as f:
            cls.w = json.load(f)
        with open(os.path.join(HERE, "READING-STAGE8B.md"), encoding="utf-8") as f:
            cls.text = f.read()
        cls.counts = {}
        for k in ALL:
            rows = [r for r in cls.w if r["kind"] == k]
            cls.counts[k] = (len(rows), sum(1 for r in rows if r["c8"]),
                             sum(1 for r in rows if r["c8r"]),
                             sum(1 for r in rows if r["composite_strong"]))

    def test_worlds_complete(self):
        self.assertEqual(len(self.w), 1100)
        self.assertEqual(self.s["worlds"], WORLDS)
        self.assertEqual(self.s["seed"], 20261128)
        for k in ALL:
            rows = [r for r in self.w if r["kind"] == k]
            self.assertEqual(sorted(r["world"] for r in rows), list(range(WORLDS[k])), k)
        for r in self.w:
            self.assertTrue(90000 <= r["n_symbols_total"] <= 150000)

    def test_criteria_recomputed_per_world(self):
        checked = 0
        for r in self.w:
            a = r.get("aicc") or {}
            if (sorted(a) != ["composite", "exponential", "powerlaw"]
                    or any(v is None for v in a.values()) or r.get("w") is None
                    or r["w"].get("composite") is None):
                continue
            checked += 1
            best = min(a, key=a.get)
            self.assertEqual(best, r["best"])
            self.assertEqual(r["c8"], best == "powerlaw")
            self.assertEqual(r["c8r"], best == "powerlaw"
                             and a["exponential"] - a["powerlaw"] >= 10.0)
            self.assertEqual(r["composite_strong"],
                             best == "composite" and r["w"]["composite"] >= 0.999)
        self.assertGreaterEqual(checked, 1090)

    def test_counts_and_table(self):
        for k in ALL:
            n, c8, c8r, comp = self.counts[k]
            self.assertEqual((c8, c8r, comp), EXPECTED[k], k)
            sm = self.s["summary"][k]
            self.assertEqual((sm["worlds"], sm["c8_fires"], sm["c8r_fires"],
                              sm["composite_strong_fires"]), (n, c8, c8r, comp))
            line = "| %s | %s | %d | %d | %d | %d |" % (k, CLASS[k], n, c8, c8r, comp)
            self.assertIn(line, self.text, k)

    def test_grades_and_bounds(self):
        c8 = {k: self.counts[k][1] for k in ALL}
        c8r = {k: self.counts[k][2] for k in ALL}
        v8, b8, _ = grade(c8)
        v8r, b8r, lm = grade(c8r)
        self.assertEqual(v8, "NOT_SPECIFIC")
        self.assertEqual(v8, self.s["grade_c8"]["verdict"])
        self.assertEqual(v8r, "CALIBRATED_LONG_MEMORY_SIGNATURE")
        self.assertEqual(v8r, self.s["grade_c8r"]["verdict"])
        self.assertEqual(lm, 0.30)
        for k in FINITE:
            for mine, theirs in ((b8[k], self.s["grade_c8"]["finite_bounds"][k]),
                                 (b8r[k], self.s["grade_c8r"]["finite_bounds"][k])):
                self.assertAlmostEqual(mine[0], theirs[0], places=9)
                self.assertAlmostEqual(mine[1], theirs[1], places=9)
        self.assertGreater(b8["F6_high_order_markov"][0], 0.05)
        fmt = lambda b: "%.3f to %.3f" % b
        self.assertEqual(fmt(b8["F6_high_order_markov"]), "0.071 to 0.212")
        self.assertIn("interval 0.071 to 0.212", self.text)
        want = ("C8 F2 %s, F6 %s, F7 %s; C8R F2 %s, F6 %s, F7 %s" % (
            fmt(b8["F2_pooled_individuals"]), fmt(b8["F6_high_order_markov"]),
            fmt(b8["F7_pooled_shared_alphabet"]), fmt(b8r["F2_pooled_individuals"]),
            fmt(b8r["F6_high_order_markov"]), fmt(b8r["F7_pooled_shared_alphabet"])))
        self.assertIn(want, " ".join(self.text.split()))
        # one world fewer in L2 would have flipped the C8R grade
        c8r_less = dict(c8r)
        c8r_less["L2_fgn_h07"] -= 1
        self.assertEqual(grade(c8r_less)[0], "CALIBRATED_HIERARCHY_SIGNATURE")
        self.assertIn("## Headline", self.text)
        self.assertIn("**C8: NOT_SPECIFIC.**", self.text)
        self.assertIn("**C8R: CALIBRATED_LONG_MEMORY_SIGNATURE.**", self.text)

    def test_composite_pooled(self):
        def tot(kinds):
            return (sum(self.counts[k][3] for k in kinds), sum(WORLDS[k] for k in kinds))
        self.assertEqual(tot(FINITE), (432, 600))
        self.assertEqual(tot(LONG), (207, 300))
        self.assertEqual(tot(RECURSIVE), (4, 200))
        self.assertIn("**432 of 600**", self.text)
        self.assertIn("**207 of 300**", self.text)
        self.assertIn("**4 of 200**", self.text)
        self.assertEqual(self.counts["F2_pooled_individuals"][1] / 400, 0.0375)
        self.assertIn("15 of 400 (0.0375)", self.text)

    def test_forecasts_and_brier(self):
        r = {k: self.counts[k][1] / WORLDS[k] for k in ALL}
        v8, _, _ = grade({k: self.counts[k][1] for k in ALL})
        fa_ok = all(r[k] <= 0.05 and cp_bounds(self.counts[k][1], WORLDS[k])[1] <= 0.10
                    for k in FINITE)
        out = {
            "Q1": r["F2_pooled_individuals"] <= 0.05,
            "Q2": fa_ok,
            "Q3": r["L2_fgn_h07"] >= 0.30,
            "Q4": r["L3_fgn_h09"] >= 0.30,
            "Q5": r["L4_shared_alphabet_heavy_bouts"] >= 0.30,
            "Q6": self.counts["R1_lin_tegmark_k5_d12"][2] / 100 >= 0.40,
            "Q7": v8 == "CALIBRATED_HIERARCHY_SIGNATURE",
            "Q8": v8 == "CALIBRATED_LONG_MEMORY_SIGNATURE",
        }
        self.assertEqual(out, self.s["forecast_outcomes"])
        b = sum((float(out[q]) - p) ** 2 for q, p in FORECASTS) / len(FORECASTS)
        self.assertAlmostEqual(b, 1.375 / 8, places=12)
        self.assertAlmostEqual(b, self.s["brier"], places=12)
        self.assertIn("Brier **0.1719**", self.text)
        for q, p in FORECASTS:
            o = "true" if out[q] else "false"
            rows = [ln for ln in self.text.splitlines() if ln.startswith("| %s |" % q)]
            self.assertEqual(len(rows), 1, q)
            self.assertTrue(rows[0].endswith("| %.2f | %s |" % (p, o)), q)


if __name__ == "__main__":
    unittest.main()
