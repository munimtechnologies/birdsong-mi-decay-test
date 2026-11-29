# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Checks that READING-STAGE6C.md and results/stage6c/summary6c.json match the raw stage-6C outputs
(results/stage6c/stage6c.json, grade6c.json) and the registered rules of
AMENDMENT-6C-STAGE6C-SPEECH-FINITE.md, and that the finch comparison matches
results/stage4/grade4.json (stdlib only).

Run: python -m unittest -v test_reading_stage6c
"""
import json
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results", "stage6c")
EXCEEDS, SUFFICES = "EXCEEDS_FINITE_STATE", "FINITE_STATE_SUFFICES"
N_SURR = 24
DECIDE = 3
FORECASTS = (("Q1", 0.60), ("Q2", 0.15), ("Q3", 0.20), ("Q4", 0.90), ("Q5", 0.45),
             ("Q6", 0.40))
D1_EXPECTED = {
    0: (1002404, 25.942012854349286),
    1: (1003868, 17.499565572817517),
    2: (1003243, 26.270106174668513),
    3: (1001275, 11.511413089803511),
    4: (1001132, 28.789533383523917),
}


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _median(xs):
    xs = sorted(xs)
    n = len(xs)
    m = n // 2
    return float(xs[m]) if n % 2 else (xs[m - 1] + xs[m]) / 2.0


def _find(obj, key):
    """First value stored under `key` anywhere in a nested JSON object."""
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        for v in obj.values():
            r = _find(v, key)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = _find(v, key)
            if r is not None:
                return r
    return None


def _num(x):
    return format(x, ",")


class TestReadingStage6C(unittest.TestCase):
    def setUp(self):
        self.raw = _load(os.path.join(RES, "stage6c.json"))
        self.g = _load(os.path.join(RES, "grade6c.json"))
        self.s = _load(os.path.join(RES, "summary6c.json"))
        with open(os.path.join(HERE, "READING-STAGE6C.md"), encoding="utf-8") as f:
            self.text = f.read()
        self.draws = [d for d in self.raw["draws"] if d.get("complete")]

    def test_run_complete(self):
        self.assertTrue(self.raw["loader_ok"])
        self.assertEqual(self.raw["gate_failures"], [])
        self.assertIsNone(self.raw["stopped"])
        self.assertIsNone(self.raw["in_progress"])
        self.assertEqual(self.raw["size"], 1000000)
        self.assertEqual([d["draw"] for d in self.draws], [0, 1, 2, 3, 4])
        self.assertEqual(self.raw["describe"]["speakers"], 251)

    def test_reproduces_stage6b(self):
        for d in self.draws:
            phones, gap = D1_EXPECTED[d["draw"]]
            self.assertEqual(d["phones"], phones)
            self.assertAlmostEqual(d["real"]["gap"], gap, places=9)
            self.assertTrue(d["repro"])

    def test_per_draw_values_and_table(self):
        self.assertEqual(len(self.s["draws"]), 5)
        for d, s, g in zip(self.draws, self.s["draws"], self.g["draws"]):
            gaps = d["surrogate_gaps"]
            fires = d["surrogate_fires"]
            self.assertEqual(len(gaps), N_SURR)
            self.assertEqual(len(fires), N_SURR)
            self.assertEqual(sum(1 for f in fires if f), 0)
            real = d["real"]["gap"]
            p95 = d["null"]["gap_p95"]
            med = _median(gaps)
            self.assertGreater(real, p95)
            self.assertGreater(real, max(gaps))
            self.assertEqual(d["grade"], EXCEEDS)
            self.assertEqual(d["speakers"], len(d["k"]))
            self.assertTrue(7000 < d["phones"] / d["speakers"] < 8000)
            for src in (s, g):
                self.assertEqual(src["draw"], d["draw"])
                self.assertEqual(src["phones"], d["phones"])
                self.assertEqual(src["speakers"], d["speakers"])
                self.assertEqual(src["real_fire"], d["real"]["fire_strong"])
                self.assertAlmostEqual(src["real_gap"], real, places=9)
                self.assertAlmostEqual(src["surrogate_gap_p95"], p95, places=9)
                self.assertAlmostEqual(src["surrogate_gap_median"], med, places=9)
                self.assertEqual(src["grade"], EXCEEDS)
            self.assertEqual(s["surrogate_fires"], 0)
            self.assertEqual(s["n_surrogates"], N_SURR)
            self.assertAlmostEqual(s["p_upper"], d["null"]["p_upper"], places=12)
            self.assertAlmostEqual(s["p_upper"], 1.0 / (N_SURR + 1), places=12)
            line = "| %d | %s | %d | %s | %.2f | %.2f | %.2f | 0 of 24 |" % (
                d["draw"], _num(d["phones"]), d["speakers"],
                "yes" if d["real"]["fire_strong"] else "no", real, p95, med)
            self.assertIn(line, self.text, d["draw"])

    def test_pooled_numbers(self):
        allg = [x for d in self.draws for x in d["surrogate_gaps"]]
        allf = [x for d in self.draws for x in d["surrogate_fires"]]
        self.assertEqual(len(allg), 120)
        self.assertEqual(sum(1 for f in allf if f), 0)
        self.assertEqual(self.s["pooled_surrogates"], 120)
        self.assertEqual(self.s["pooled_surrogate_fires"], 0)
        self.assertEqual(self.g["pooled_surrogate_fire_rate"], 0.0)
        self.assertAlmostEqual(max(allg), self.s["max_surrogate_gap"], places=12)
        reals = [d["real"]["gap"] for d in self.draws]
        self.assertAlmostEqual(min(reals), self.s["min_real_gap"], places=12)
        self.assertEqual("%.2f" % max(allg), "4.34")
        self.assertEqual("%.2f" % min(reals), "11.51")
        self.assertIn("**0 of 120**", self.text)
        self.assertIn("largest\nsurrogate gap in all 120 was 4.34", self.text)
        self.assertIn("smallest real gap was 11.51", self.text)
        meds = [_median(d["surrogate_gaps"]) for d in self.draws]
        self.assertEqual("%.2f" % max(meds), "-4.01")
        self.assertEqual("%.2f" % min(meds), "-4.68")
        p95s = [d["null"]["gap_p95"] for d in self.draws]
        self.assertEqual(("%.2f" % min(p95s), "%.2f" % max(p95s)), ("-0.94", "3.34"))
        self.assertEqual(("%.2f" % min(reals), "%.2f" % max(reals)), ("11.51", "28.79"))
        self.assertIn("| 11.51 to 28.79 | -0.94 to 3.34 | 0 of 120 |", self.text)

    def test_k_distribution(self):
        ks = [int(k) for d in self.draws for k in d["k"].values()]
        self.assertEqual(len(ks), 655)
        self.assertEqual(self.s["speaker_fits"], 655)
        counts = {}
        for k in ks:
            counts[str(k)] = counts.get(str(k), 0) + 1
        self.assertEqual(counts, self.s["k_counts"])
        self.assertEqual(counts, {"1": 6, "2": 503, "3": 145, "4": 1})
        self.assertEqual(_median(ks), 2.0)
        self.assertEqual(self.g["median_k"], 2.0)
        self.assertIn("k was 1 for 6, 2 for 503, 3 for 145 and 4 for 1; median 2", self.text)

    def test_headline(self):
        grades = [d["grade"] for d in self.draws]
        n_ex = sum(1 for x in grades if x == EXCEEDS)
        n_su = sum(1 for x in grades if x == SUFFICES)
        self.assertGreaterEqual(n_ex, DECIDE)
        self.assertLess(n_su, DECIDE)
        self.assertEqual(self.g["headline"], EXCEEDS)
        self.assertEqual(self.s["headline"], EXCEEDS)
        self.assertEqual(self.g["grades"], grades)
        self.assertIn("## Headline: EXCEEDS_FINITE_STATE", self.text)

    def test_forecasts_and_brier(self):
        ks = [int(k) for d in self.draws for k in d["k"].values()]
        out = {
            "Q1": self.g["headline"] == EXCEEDS,
            "Q2": self.g["headline"] == SUFFICES,
            "Q3": self.g["pooled_surrogate_fire_rate"] >= 0.5,
            "Q4": all(d["repro"] for d in self.draws),
            "Q5": _median(ks) >= 3,
            "Q6": [d for d in self.draws if d["draw"] == 3][0]["grade"] == EXCEEDS,
        }
        self.assertEqual(out, self.g["forecast_outcomes"])
        b = sum((p - (1.0 if out[q] else 0.0)) ** 2 for q, p in FORECASTS) / len(FORECASTS)
        self.assertAlmostEqual(b, 0.795 / 6, places=12)
        self.assertAlmostEqual(b, self.g["brier"], places=12)
        self.assertAlmostEqual(b, self.s["brier"], places=12)
        self.assertIn("Brier **0.1325**", self.text)
        for q, p in FORECASTS:
            o = "true" if out[q] else "false"
            self.assertIn("| %s |" % q, self.text)
            self.assertIn("| %.2f | %s |" % (p, o), self.text, q)

    def test_finch_comparison(self):
        p4 = os.path.join(HERE, "results", "stage4", "grade4.json")
        if not os.path.exists(p4):
            self.skipTest("results/stage4/grade4.json not in this checkout")
        g4 = _load(p4)
        t = _find(g4, "T4c")
        self.assertIsNotNone(t)
        self.assertEqual(t["grade"], SUFFICES)
        self.assertEqual(t["n"], 100)
        self.assertEqual(t["fire_rate"], 1.0)
        f = self.s["finch_stage4"]
        self.assertAlmostEqual(t["real_gap"], f["real_gap"], places=9)
        self.assertAlmostEqual(t["gap_p95"], f["surrogate_gap_p95"], places=9)
        self.assertEqual(f["surrogate_fire_rate"], 1.0)
        self.assertEqual(f["n_surrogates"], 100)
        self.assertIn("| 138.84 | 156.17 | 100 of 100 | FINITE_STATE_SUFFICES |", self.text)
        self.assertEqual("%.2f" % t["real_gap"], "138.84")
        self.assertEqual("%.2f" % t["gap_p95"], "156.17")

    def test_chart(self):
        bars = {b["label"]: b["value"] for b in self.s["chart_fire_pct"]}
        n_real = sum(1 for d in self.draws if d["real"]["fire_strong"])
        self.assertEqual(bars["English speech"], 100 * n_real // len(self.draws))
        self.assertEqual(bars["English speech"], 80)
        self.assertEqual(bars["English k-gram copy"], 0)
        self.assertEqual(bars["Finch k-gram copy"], 100)
        for b in self.s["chart_fire_pct"]:
            self.assertTrue(1 <= len(b["label"]) <= 20)
            self.assertGreaterEqual(b["value"], 0)


if __name__ == "__main__":
    unittest.main()
