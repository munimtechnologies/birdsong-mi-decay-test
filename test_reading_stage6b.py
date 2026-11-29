# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Checks that READING-STAGE6B.md and results/stage6b/size_curve.json match the raw stage-6B
outputs (results/stage6b/d1_sizes.json, d2_full.json, load_report6b.json, grade6b.json) and the
registered rules of AMENDMENT-6B-STAGE6B-SPEECH-SIZE.md (stdlib only).

Run: python -m unittest -v test_reading_stage6b
"""
import json
import math
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results", "stage6b")
SIZES = (200000, 500000, 1000000, 2000000)
REPS = 5
FIRE_MIN = 3
FORECASTS = (("Q1", 0.85), ("Q2", 0.35), ("Q3", 0.50), ("Q4", 0.60), ("Q5", 0.55),
             ("Q6", 0.30), ("Q7", 0.30), ("Q8", 0.80))


def _load(name):
    with open(os.path.join(RES, name), encoding="utf-8") as f:
        return json.load(f)


def _reading():
    with open(os.path.join(HERE, "READING-STAGE6B.md"), encoding="utf-8") as f:
        return f.read()


def _rows(d1, n):
    return [r for r in d1 if r["size"] == n]


def _gap_from_aicc(r):
    a = r["aicc"]
    return min(a["exponential"], a["powerlaw"]) - a["composite"]


def _fires(r):
    """Registered strong verdict: composite best with AICc weight >= 0.999."""
    a = r["aicc"]
    return min(a, key=a.get) == "composite" and r["w"]["composite"] >= 0.999


def headline(counts, d2_fire, d3_fire):
    f200 = counts[SIZES[0]]
    if f200 >= FIRE_MIN:
        return "FIRES_AT_BIRD_SIZE"
    if f200 == FIRE_MIN - 1:
        return "MIXED"
    if any(counts[n] >= FIRE_MIN for n in SIZES[1:]) or d2_fire or d3_fire:
        return "FIRES_ABOVE_BIRD_SIZE"
    return "NEVER_FIRES" if d3_fire is not None else "NEVER_FIRES_TO_TRAIN_CLEAN_100"


def brier(outcomes):
    s = [(p - (1.0 if outcomes[q] else 0.0)) ** 2 for q, p in FORECASTS
         if outcomes.get(q) is not None]
    return sum(s) / len(s)


class TestReadingStage6B(unittest.TestCase):
    def setUp(self):
        self.d1 = _load("d1_sizes.json")
        self.d2 = _load("d2_full.json")
        self.lr = _load("load_report6b.json")
        self.g = _load("grade6b.json")
        self.c = _load("size_curve.json")
        self.text = _reading()

    def test_loader(self):
        self.assertTrue(self.lr["loader_ok"])
        self.assertEqual(self.lr["gate_failures"], [])
        self.assertTrue(self.lr["zenodo"]["md5_ok"])
        self.assertEqual(self.lr["zenodo"]["md5"], self.lr["zenodo"]["md5_got"])
        self.assertIn(self.lr["zenodo"]["md5"], self.text)
        t = self.lr["train-clean-100"]
        self.assertEqual((t["files"], t["bad"], t["n_labels"]), (28538, 0, 39))
        self.assertEqual(t["describe"]["phones"], 3528037)
        self.assertEqual(t["describe"]["speakers"], 251)
        self.assertIn("28,538 TextGrids, 0 bad, 39 phone labels", self.text)

    def test_draws_complete_and_fire_rule(self):
        self.assertEqual(len(self.d1), 20)
        for n in SIZES:
            rows = _rows(self.d1, n)
            self.assertEqual(sorted(r["draw"] for r in rows), list(range(REPS)))
            for r in rows:
                self.assertAlmostEqual(_gap_from_aicc(r), r["gap"], places=9)
                self.assertEqual(_fires(r), r["fire_strong"], (n, r["draw"]))
                self.assertGreaterEqual(r["phones"], n)
        self.assertTrue(self.g["d1_complete"])

    def test_counts_gaps_and_curve(self):
        for n, row in zip(SIZES, self.c["sizes"]):
            rows = _rows(self.d1, n)
            fires = sum(1 for r in rows if r["fire_strong"])
            gaps = [r["gap"] for r in rows]
            self.assertEqual(row["size"], n)
            self.assertEqual(fires, self.g["fires_of_5"][str(n)])
            self.assertEqual(fires, row["fires"])
            self.assertEqual(row["fire_pct"], 100 * fires // REPS)
            self.assertEqual(row["composite_best"], sum(1 for r in rows if r["best"] == "composite"))
            m = sum(gaps) / len(gaps)
            self.assertAlmostEqual(m, self.g["mean_gap"][str(n)], places=9)
            self.assertAlmostEqual(m, row["mean_gap"], places=9)
            self.assertAlmostEqual(min(gaps), row["min_gap"], places=9)
            self.assertAlmostEqual(max(gaps), row["max_gap"], places=9)
            sp = [r["speakers"] for r in rows]
            self.assertEqual((min(sp), max(sp)), (row["speakers_min"], row["speakers_max"]))
            line = "| %s | %d/5 | %d/5 | %.2f | %.2f to %.2f | %d-%d |" % (
                format(n, ","), fires, row["composite_best"], m, min(gaps), max(gaps),
                min(sp), max(sp))
            self.assertIn(line, self.text, n)
        self.assertEqual([r["fires"] for r in self.c["sizes"]], [0, 1, 4, 5])
        for (x, y), row in zip(self.c["chart_mean_gap_by_millions_of_phones"], self.c["sizes"]):
            self.assertEqual(x, row["size"] / 1e6)
            self.assertEqual(y, round(row["mean_gap"], 2))
        for bar, row in zip(self.c["chart_fire_pct"], self.c["sizes"]):
            self.assertEqual(bar["value"], row["fire_pct"])

    def test_near_miss_draw(self):
        r = [x for x in _rows(self.d1, 1000000) if x["draw"] == 3][0]
        self.assertFalse(r["fire_strong"])
        self.assertEqual(r["best"], "composite")
        self.assertEqual("%.2f" % (100 * r["w"]["composite"]), "99.68")
        self.assertIn("99.68% of the AICc weight", self.text)

    def test_d2(self):
        real = self.d2["real"]
        self.assertTrue(real["fire_strong"])
        self.assertAlmostEqual(_gap_from_aicc(real), real["gap"], places=9)
        self.assertEqual("%.2f" % real["gap"], "90.13")
        self.assertEqual(self.d2["describe"]["phones"], 3528037)
        x, y = self.c["chart_mean_gap_by_millions_of_phones"][-1]
        self.assertEqual((x, y), (3528037 / 1e6, round(real["gap"], 2)))
        self.assertNotIn("T6c", self.d2)
        self.assertIsNone(self.g["d2_T6c"])
        self.assertIn("gap of 90.13", self.text)

    def test_headline_and_smallest(self):
        counts = {n: self.g["fires_of_5"][str(n)] for n in SIZES}
        h = headline(counts, self.g["d2_fire"], self.g["d3_fire"])
        self.assertEqual(h, "FIRES_ABOVE_BIRD_SIZE")
        self.assertEqual(h, self.g["headline"])
        self.assertEqual(self.g["smallest_firing"], "1000000")
        self.assertIn("## Headline: FIRES_ABOVE_BIRD_SIZE", self.text)
        self.assertIn("**1,000,000 phones**", self.text)
        for s in ("**0 of 5**", "**1 of 5**", "**4 of 5**", "**5 of 5**"):
            self.assertIn(s, self.text)

    def test_forecasts_and_brier(self):
        out = self.g["forecast_outcomes"]
        code = brier(out)
        self.assertAlmostEqual(code, self.g["brier"], places=12)
        self.assertAlmostEqual(code, self.c["brier_code_q7_counted_false"], places=12)
        fair = dict(out)
        fair["Q7"] = None
        b = brier(fair)
        self.assertAlmostEqual(b, self.c["brier_q7_ungraded"], places=12)
        self.assertAlmostEqual(code, 1.1175 / 7, places=12)
        self.assertAlmostEqual(b, 1.0275 / 6, places=12)
        self.assertIn("Brier **0.1596**", self.text)
        self.assertIn("Brier **0.1713**", self.text)
        for f in self.c["forecasts"]:
            self.assertEqual(dict(FORECASTS)[f["id"]], f["p"])
            if f["id"] != "Q7":
                self.assertEqual(f["outcome"], out[f["id"]], f["id"])
            o = {True: "true", False: "false", None: "not run"}[f["outcome"]]
            line = "| %s | %s | %.2f | %s |" % (f["id"], f["statement"], f["p"], o)
            self.assertIn(line, self.text, f["id"])

    def test_bird_reference(self):
        b = self.c["bird_reference"]
        self.assertEqual(b["bengalese_finch_syllables_stage4"], 215740)
        self.assertIn("215,740 syllables", self.text)
        self.assertIn("193,644 phones", self.text)
        self.assertIn("189,327 phones", self.text)
        self.assertTrue(math.isclose(1000000 / 215740, 4.635, rel_tol=1e-3))


if __name__ == "__main__":
    unittest.main()
