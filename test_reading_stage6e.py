# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Checks that READING-STAGE6E.md and results/stage6e/summary6de.json match the raw stage-6E outputs
(results/stage6e/stage6e.json, grade6e.json), the registered rules of
AMENDMENT-6E-STAGE6E-WORD-ORDER.md and, where present, the stage-6D outputs (stdlib only).

Run: python -m unittest -v test_reading_stage6e
"""
import json
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results", "stage6e")
RES6D = os.path.join(HERE, "results", "stage6d")
ARMS = ("R", "WU", "WC", "PU")
DESC = {
    "R": "nothing (real chapters)",
    "WU": "word order inside each utterance",
    "WC": "word order and utterances within the chapter",
    "PU": "phone order inside each utterance",
}
FORECASTS = (("Q1", 0.70), ("Q2", 0.15), ("Q3", 0.25), ("Q4", 0.90), ("Q5", 0.75),
             ("Q6", 0.85), ("Q7", 0.85), ("Q8", 0.45))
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


class TestReadingStage6E(unittest.TestCase):
    def setUp(self):
        self.raw = _load(os.path.join(RES, "stage6e.json"))
        self.g = _load(os.path.join(RES, "grade6e.json"))
        self.s = _load(os.path.join(RES, "summary6de.json"))
        with open(os.path.join(HERE, "READING-STAGE6E.md"), encoding="utf-8") as f:
            self.text = f.read()
        self.rows = self.raw["rows"]

    def arm(self, a):
        return sorted([r for r in self.rows if r["arm"] == a], key=lambda r: r["draw"])

    def by_draw(self, a):
        return {r["draw"]: r for r in self.arm(a)}

    def fires(self, a):
        return sum(1 for r in self.arm(a) if r["fire_strong"])

    def mean_gap(self, a):
        rs = self.arm(a)
        return sum(r["gap"] for r in rs) / len(rs)

    def test_run_and_word_gate(self):
        self.assertTrue(self.raw["loader_ok"])
        self.assertTrue(self.raw["word_ok"])
        self.assertTrue(self.raw["same_as_6b"])
        self.assertEqual(self.raw["gate_failures"], [])
        self.assertEqual(self.raw["word_gate_failures"], [])
        self.assertIsNone(self.g["stopped"])
        self.assertEqual(len(self.rows), 20)
        self.assertEqual(self.g["n_rows"], 20)
        for a in ARMS:
            self.assertEqual([r["draw"] for r in self.arm(a)], [0, 1, 2, 3, 4], a)
        wi, w = self.raw["word_info"], self.raw["words"]
        self.assertEqual(wi["files"], 28538)
        self.assertEqual(wi["no_word_tier"], 0)
        self.assertEqual(wi["phones_outside_words"], 228)
        self.assertEqual(wi["phones_kept"], 3528037)
        self.assertEqual(w["words"], 988170)
        self.assertEqual("%.2f" % w["mean_word_len"], "3.57")
        self.assertIn("28,538", self.text)
        self.assertIn("228 of 3,528,037", self.text)
        self.assertIn("988,170 words", self.text)
        self.assertIn("mean length of 3.57 phones", self.text)

    def test_reproduces_stage6b(self):
        for r in self.arm("R"):
            phones, gap = D1_EXPECTED[r["draw"]]
            self.assertEqual(r["phones"], phones)
            self.assertAlmostEqual(r["gap"], gap, places=9)
            self.assertTrue(r["repro"])
        for a in ARMS:
            for r in self.arm(a):
                self.assertEqual(r["phones"], D1_EXPECTED[r["draw"]][0])

    def test_cells_table(self):
        for a in ARMS:
            n, m = self.fires(a), self.mean_gap(a)
            self.assertEqual(self.g["cells"][a]["fires"], n)
            self.assertEqual(self.g["cells"][a]["n"], 5)
            self.assertAlmostEqual(self.g["cells"][a]["mean_gap"], m, places=9)
            self.assertIn("| %s | %s | %d of 5 | %.2f |" % (a, DESC[a], n, m), self.text, a)
        self.assertEqual([self.fires(a) for a in ARMS], [4, 0, 0, 0])

    def test_per_draw_table(self):
        R, WU, WC, PU = (self.by_draw(a) for a in ARMS)

        def fmt(r):
            return "%.2f (%s)" % (r["gap"], "fired" if r["fire_strong"] else "no")
        diffs = []
        for d in range(5):
            diff = WU[d]["gap"] - R[d]["gap"]
            diffs.append(diff)
            self.assertAlmostEqual(diff, self.g["wu_minus_r"][str(d)], places=9)
            self.assertAlmostEqual(WC[d]["gap"] - R[d]["gap"], self.g["wc_minus_r"][str(d)],
                                   places=9)
            self.assertAlmostEqual(PU[d]["gap"] - R[d]["gap"], self.g["pu_minus_r"][str(d)],
                                   places=9)
            self.assertLess(diff, 0)
            line = "| %d | %s | %s | %s | %s | %s | %.2f |" % (
                d, format(R[d]["phones"], ","), fmt(R[d]), fmt(WU[d]), fmt(WC[d]), fmt(PU[d]),
                diff)
            self.assertIn(line, self.text, d)
        self.assertIn("by %.2f to %.2f AICc units" % (-max(diffs), -min(diffs)), self.text)
        self.assertAlmostEqual(min(diffs), self.s["wu_minus_r_min"], places=9)
        self.assertAlmostEqual(max(diffs), self.s["wu_minus_r_max"], places=9)

    def test_best_models(self):
        def count(a):
            c = {}
            for r in self.arm(a):
                c[r["best"]] = c.get(r["best"], 0) + 1
            return c
        self.assertEqual(count("WU"), {"composite": 5})
        self.assertEqual(count("WC"), {"exponential": 5})
        self.assertEqual(count("PU"), {"exponential": 4, "composite": 1})
        self.assertIn("the exponential won 4 and the composite 1", self.text)

    def test_distance_table(self):
        rows = {a: self.by_draw(a)[0] for a in ARMS}
        for a in ARMS:
            self.assertEqual(len(rows[a]["sig"]), 100)
        for d in (1, 4, 8, 20):
            vals = tuple(1000.0 * rows[a]["sig"][d - 1] for a in ARMS)
            self.assertIn("| %d | %.2f | %.2f | %.2f | %.2f |" % ((d,) + vals), self.text, d)
        ratio = rows["WU"]["sig"][7] / rows["R"]["sig"][7]
        self.assertTrue(0.2 < ratio < 0.3, ratio)
        self.assertIn("about a quarter", self.text)

    def test_headline(self):
        r, wu, wc, pu = (self.fires(a) for a in ARMS)
        self.assertGreaterEqual(r, 3)
        self.assertLessEqual(wu, 1)
        self.assertEqual(self.g["headline"], "WORD_ORDER_NEEDED")
        self.assertEqual(self.g["secondary"], {"chapter": "UTTERANCES_NEEDED",
                                               "phones": "PHONE_ORDER_NEEDED"})
        self.assertLessEqual(wc, 1)
        self.assertLessEqual(pu, 1)
        self.assertIn("## Headline: WORD_ORDER_NEEDED (secondary: UTTERANCES_NEEDED, "
                      "PHONE_ORDER_NEEDED)", self.text)
        self.assertEqual(self.s["headline_6e"], self.g["headline"])
        self.assertEqual(self.s["secondary_6e"], self.g["secondary"])

    def test_forecasts_and_brier(self):
        out = {
            "Q1": self.g["headline"] == "WORD_ORDER_NOT_NEEDED",
            "Q2": self.g["headline"] == "WORD_ORDER_NEEDED",
            "Q3": self.fires("WC") >= 3,
            "Q4": all(r["repro"] for r in self.arm("R")),
            "Q5": self.mean_gap("WU") < self.mean_gap("R"),
            "Q6": self.mean_gap("WC") < self.mean_gap("WU"),
            "Q7": self.raw["word_ok"],
            "Q8": self.fires("PU") >= 3,
        }
        self.assertEqual(out, self.g["forecast_outcomes"])
        b = sum((p - (1.0 if out[q] else 0.0)) ** 2 for q, p in FORECASTS) / len(FORECASTS)
        self.assertAlmostEqual(b, 1.595 / 8, places=12)
        self.assertAlmostEqual(b, self.g["brier"], places=12)
        self.assertIn("Brier **%.3f**" % b, self.text)
        for q, p in FORECASTS:
            o = "true" if out[q] else "false"
            self.assertIn("| %s |" % q, self.text)
            self.assertIn("| %.2f | %s |" % (p, o), self.text, q)

    def test_summary_controls_chart(self):
        bars = self.s["chart_controls_fire_pct"]
        self.assertEqual(len(bars), 6)
        for b in bars:
            self.assertTrue(1 <= len(b["label"]) <= 20, b["label"])
            self.assertGreaterEqual(b["value"], 0)
            if b["stage"] == "6E":
                self.assertEqual(b["value"], 20 * self.fires(b["arm"]), b["label"])
        p6d = os.path.join(RES6D, "stage6d.json")
        if not os.path.exists(p6d):
            self.skipTest("results/stage6d/stage6d.json not in this checkout")
        rows6d = _load(p6d)["rows"]

        def fires6d(arm, size):
            return sum(1 for r in rows6d if r["arm"] == arm and r["size"] == size
                       and r["fire_strong"])
        for b in bars:
            if b["stage"] == "6D":
                self.assertEqual(b["value"], 20 * fires6d(b["arm"], 1000000), b["label"])
        sc = self.s["chart_size_fire_pct"]
        sizes = [int(round(x * 1000000)) for x in sc["x_millions_of_phones"]]
        self.assertEqual(sc["pieces_all_speakers_stage6d_B"],
                         [20 * fires6d("B", n) for n in sizes])
        self.assertEqual(sc["whole_chapters_stage6b"][2], 20 * self.fires("R"))
        cr = []
        for d in range(5):
            r = [x for x in rows6d if x["arm"] == "R" and x["draw"] == d][0]
            c = [x for x in rows6d if x["arm"] == "C" and x["draw"] == d][0]
            cr.append(c["gap"] - r["gap"])
        self.assertAlmostEqual(min(cr), self.s["c_minus_r_min"], places=9)
        self.assertAlmostEqual(max(cr), self.s["c_minus_r_max"], places=9)
        self.assertEqual(self.s["headline_6d"], "MIXED")


if __name__ == "__main__":
    unittest.main()
