# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Checks that READING-STAGE6D.md matches the raw stage-6D outputs (results/stage6d/stage6d.json,
grade6d.json) and the registered rules of AMENDMENT-6D-STAGE6D-SPEAKERS.md (stdlib only).

Run: python -m unittest -v test_reading_stage6d
"""
import json
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results", "stage6d")
FORECASTS = (("Q1", 0.40), ("Q2", 0.08), ("Q3", 0.30), ("Q4", 0.85), ("Q5", 0.40),
             ("Q6", 0.35), ("Q7", 0.92), ("Q8", 0.80))
D1_EXPECTED = {
    0: (1002404, 25.942012854349286),
    1: (1003868, 17.499565572817517),
    2: (1003243, 26.270106174668513),
    3: (1001275, 11.511413089803511),
    4: (1001132, 28.789533383523917),
}
CELLS = (("B", 200000), ("B", 500000), ("B", 1000000), ("B", 2000000),
         ("F", 100000), ("F", 200000), ("F", 300000),
         ("R", 1000000), ("C", 1000000), ("U", 1000000))


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class TestReadingStage6D(unittest.TestCase):
    def setUp(self):
        self.raw = _load(os.path.join(RES, "stage6d.json"))
        self.g = _load(os.path.join(RES, "grade6d.json"))
        with open(os.path.join(HERE, "READING-STAGE6D.md"), encoding="utf-8") as f:
            self.text = f.read()
        self.rows = self.raw["rows"]

    def cell(self, arm, size):
        rs = [r for r in self.rows if r["arm"] == arm and r["size"] == size]
        return sorted(rs, key=lambda r: r["draw"])

    def fires(self, arm, size):
        return sum(1 for r in self.cell(arm, size) if r["fire_strong"])

    def mean_gap(self, arm, size):
        rs = self.cell(arm, size)
        return sum(r["gap"] for r in rs) / len(rs)

    def test_run_complete(self):
        self.assertTrue(self.raw["loader_ok"])
        self.assertEqual(self.raw["gate_failures"], [])
        self.assertEqual(self.raw["piece"], 800)
        self.assertEqual(self.raw["describe"]["speakers"], 251)
        self.assertIsNone(self.g["stopped"])
        self.assertEqual(len(self.rows), 50)
        self.assertEqual(self.g["n_rows"], 50)
        for arm, size in CELLS:
            self.assertEqual([r["draw"] for r in self.cell(arm, size)], [0, 1, 2, 3, 4],
                             (arm, size))

    def test_reproduces_stage6b(self):
        for r in self.cell("R", 1000000):
            phones, gap = D1_EXPECTED[r["draw"]]
            self.assertEqual(r["phones"], phones)
            self.assertAlmostEqual(r["gap"], gap, places=9)
            self.assertTrue(r["repro"])
            self.assertTrue(self.g["repro"][str(r["draw"])])

    def test_cells_and_table(self):
        gcells = {(c["arm"], c["size"]): c for c in self.g["cells"]}
        self.assertEqual(set(gcells), set(CELLS))
        for arm, size in CELLS:
            n, m = self.fires(arm, size), self.mean_gap(arm, size)
            self.assertEqual(gcells[(arm, size)]["fires"], n)
            self.assertEqual(gcells[(arm, size)]["draws"], 5)
            self.assertAlmostEqual(gcells[(arm, size)]["mean_gap"], m, places=9)
            line = "| %s | %s | %d of 5 | %.2f |" % (arm, format(size, ","), n, m)
            self.assertIn(line, self.text, (arm, size))

    def test_speakers(self):
        for r in self.cell("B", 200000):
            self.assertEqual(r["speakers"], 251)
        for size in (100000, 200000, 300000):
            for r in self.cell("F", size):
                self.assertEqual(r["speakers"], 30)
        self.assertEqual(self.fires("B", 200000), 0)
        self.assertEqual(self.fires("F", 200000), 0)
        self.assertEqual(self.fires("F", 300000), 0)

    def test_paired_and_lengths(self):
        R = {r["draw"]: r for r in self.cell("R", 1000000)}
        C = {r["draw"]: r for r in self.cell("C", 1000000)}
        U = {r["draw"]: r for r in self.cell("U", 1000000)}
        for d in range(5):
            cr = C[d]["gap"] - R[d]["gap"]
            ur = U[d]["gap"] - R[d]["gap"]
            self.assertAlmostEqual(cr, self.g["c_minus_r"][str(d)], places=9)
            self.assertAlmostEqual(ur, self.g["u_minus_r"][str(d)], places=9)
            self.assertLess(cr, 0)
            self.assertEqual(C[d]["phones"], R[d]["phones"])
            self.assertEqual(U[d]["phones"], R[d]["phones"])
            self.assertEqual(U[d]["fire_strong"], R[d]["fire_strong"])
            self.assertTrue(5900 < R[d]["mean_seq_len"] < 6300)
            self.assertTrue(850 < C[d]["mean_seq_len"] < 880)

            def fmt(r):
                return "%.2f (%s)" % (r["gap"], "fired" if r["fire_strong"] else "no")
            line = "| %d | %s | %s | %s | %.2f | %.2f |" % (d, fmt(R[d]), fmt(C[d]), fmt(U[d]),
                                                            cr, ur)
            self.assertIn(line, self.text, d)

    def test_headline(self):
        b200, b1m, b2m = (self.fires("B", s) for s in (200000, 1000000, 2000000))
        f200, fc, fu = self.fires("F", 200000), self.fires("C", 1000000), self.fires("U", 1000000)
        speakers = b200 >= 3 and f200 <= 1
        size = b200 <= 1 and b1m >= 3
        cut = b1m <= 1 and b2m <= 2 and fc <= 1
        self.assertFalse(speakers or size or cut)
        self.assertEqual(self.g["headline"], "MIXED")
        order = "ORDER_CARRIES_TAIL" if fu <= 1 else ("ORDER_NOT_NEEDED" if fu >= 3 else "ORDER_MIXED")
        context = ("LONG_CONTEXT_NEEDED" if fc <= 1 else
                   ("PIECES_SUFFICE" if fc >= 3 else "CONTEXT_MIXED"))
        self.assertEqual(self.g["secondary"], {"order": order, "context": context})
        self.assertEqual((order, context), ("ORDER_NOT_NEEDED", "LONG_CONTEXT_NEEDED"))
        self.assertIn("## Headline: MIXED (secondary: ORDER_NOT_NEEDED, LONG_CONTEXT_NEEDED)",
                      self.text)

    def test_forecasts_and_brier(self):
        out = {
            "Q1": False, "Q2": False, "Q3": False,
            "Q4": self.fires("F", 200000) <= 1,
            "Q5": self.fires("C", 1000000) >= 3,
            "Q6": self.fires("U", 1000000) >= 3,
            "Q7": all(r["repro"] for r in self.cell("R", 1000000)),
            "Q8": self.mean_gap("B", 2000000) > self.mean_gap("B", 200000),
        }
        self.assertEqual(out, self.g["forecast_outcomes"])
        b = sum((p - (1.0 if out[q] else 0.0)) ** 2 for q, p in FORECASTS) / len(FORECASTS)
        self.assertAlmostEqual(b, 0.9078 / 8, places=12)
        self.assertAlmostEqual(b, self.g["brier"], places=12)
        self.assertIn("Brier **%.3f**" % b, self.text)
        for q, p in FORECASTS:
            o = "true" if out[q] else "false"
            self.assertIn("| %s |" % q, self.text)
            self.assertIn("| %.2f | %s |" % (p, o), self.text, q)


if __name__ == "__main__":
    unittest.main()
