# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Checks that READING-STAGE2B.md and results/stage2b/summary2b.json match the raw stage-2B output
(results/stage2b/stage2b_results.json) and the rules and forecasts of AMENDMENT-2B-STAGE2B-FORM.md.
Opens only those three files (stdlib only).

Run: python -m unittest -v test_reading_stage2b
"""
import json
import math
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results", "stage2b")
LEVELS = ("2", "3", "4")
FORMS = ("Y", "Yf", "S")
FORECASTS = (("B1", 0.80), ("B2", 0.65), ("B3", 0.55), ("B4", 0.60), ("B5", 0.35),
             ("B6", 0.70), ("B7", 0.40), ("B8", 0.50))


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _count(rate, n):
    return int(round(rate * n))


def _get(d, key):
    for k in key.split("."):
        d = d[k]
    return d


class TestReadingStage2B(unittest.TestCase):
    def setUp(self):
        self.r = _load(os.path.join(RES, "stage2b_results.json"))
        self.s = _load(os.path.join(RES, "summary2b.json"))
        with open(os.path.join(HERE, "READING-STAGE2B.md"), encoding="utf-8") as f:
            self.text = f.read()
        self.L = self.r["levels"]

    def has(self, s, msg=None):
        self.assertIn(s, self.text, msg)

    def test_settings_and_headline(self):
        self.assertEqual(self.r["seed"], 20261130)
        self.assertEqual(self.r["n_null"], 100)
        self.assertEqual(self.r["n_worlds"], 16)
        self.assertEqual(self.r["headline"], "FORM_NOT_SPECIFIC")
        self.assertEqual(self.r["headline"], self.L["2"]["grades"]["Y"]["surr"]["grade"])
        self.assertEqual(self.s["headline"], self.r["headline"])
        self.assertEqual(self.s["seed"], self.r["seed"])
        self.has("## Grade: FORM_NOT_SPECIFIC (deep split 2, form Y, repeat-or-redraw surrogates)")

    def test_registered_rule(self):
        for lvl in LEVELS:
            for form in FORMS:
                for arm in ("perm", "surr"):
                    g = self.L[lvl]["grades"][form][arm]
                    rows = self.L[lvl][arm]
                    self.assertEqual(g["n"], 100)
                    gaps = [r[form]["gap"] for r in rows if r[form]["gap"] is not None
                            and math.isfinite(r[form]["gap"])]
                    self.assertEqual(g["n_finite_gap"], len(gaps))
                    real = self.L[lvl]["their"][form]["gap"]
                    self.assertAlmostEqual(g["real_gap"], real, places=12)
                    p = (1 + sum(1 for v in gaps if v >= real)) / (1.0 + len(gaps))
                    self.assertAlmostEqual(g["p_upper"], p, places=12)
                    fire = sum(1 for r in rows if r[form]["fire_best"]) / float(len(rows))
                    self.assertAlmostEqual(g["fire_best_rate"], fire, places=12)
                    if real > g["gap_p95"]:
                        want = "FORM_SPECIFIC"
                    elif fire >= 0.5:
                        want = "FORM_NOT_SPECIFIC"
                    else:
                        want = "UNRESOLVED"
                    self.assertEqual(g["grade"], want, (lvl, form, arm))

    def test_y_table(self):
        ps_s, ps_p = [], []
        for lvl in LEVELS:
            t = self.L[lvl]["their"]["Y"]
            s = self.L[lvl]["grades"]["Y"]["surr"]
            p = self.L[lvl]["grades"]["Y"]["perm"]
            self.assertTrue(t["fire_best"], lvl)
            line = "| %s | %.2f | %.4f | %d of 100 | %.2f | %.4f | %d of 100 | %.2f | %.4f |" % (
                lvl, t["gap"], t["w_comp"], _count(s["fire_best_rate"], 100), s["gap_p95"],
                s["p_upper"], _count(p["fire_best_rate"], 100), p["gap_p95"], p["p_upper"])
            self.has(line, lvl)
            ps_s.append(s["p_upper"])
            ps_p.append(p["p_upper"])
        self.has("surrogate p %.4f to %.4f" % (min(ps_s), max(ps_s)))
        self.has("(p %.4f to %.4f)" % (min(ps_p), max(ps_p)))
        self.assertLess(min(ps_p), 0.1)
        self.assertGreater(min(ps_p), 0.05)

    def test_forms_table(self):
        for lvl in LEVELS:
            for form in FORMS:
                t = self.L[lvl]["their"][form]
                g = self.L[lvl]["grades"][form]["surr"]
                line = "| %s | %s | %s | %.4f | %.2f | %d of 100 | %d of 100 | %.4f | %s |" % (
                    lvl, form, t["best"], t["w_comp"], t["gap"], _count(g["fire_best_rate"], 100),
                    _count(g["fire_strong_rate"], 100), g["p_upper"], g["grade"])
                self.has(line, (lvl, form))
                self.assertLessEqual(t["gap"], g["gap_p95"], (lvl, form))
        self.assertEqual("%.4f" % self.L["2"]["their"]["Y"]["w_comp"], "0.9991")
        self.has("it holds 0.9991 of the AICc")

    def test_worlds_table(self):
        w = self.r["worlds"]
        for k in ("F0", "W0", "W5"):
            self.assertEqual(w[k]["n"], 16)
            cells = []
            for form in FORMS:
                cells.append(_count(w[k]["fire_best"][form], 16))
                cells.append(_count(w[k]["fire_strong"][form], 16))
            self.has("| %s | %s |" % (k, " | ".join("%d of 16" % c for c in cells)), k)

    def test_exponents(self):
        real = {l: self.L[l]["their"]["Y"]["comp_d"] for l in LEVELS}
        self.has("exponent is %.2f,\n%.2f and %.2f at deep splits 2, 3 and 4" % (
            real["2"], real["3"], real["4"]))
        for l in LEVELS:
            self.assertEqual(self.s["real_comp_d_Y"][l], round(real[l], 2))
            self.assertTrue(self.L[l]["their"]["Yf"]["fire_best"], l)
        ds = [r["Y"].get("comp_d") for r in self.L["2"]["surr"]]
        ds = [d for d in ds if d is not None]
        self.assertEqual(len(ds), 100)
        above = sum(1 for d in ds if d > real["2"])
        sm = self.s["surr_comp_d_Y_ds2"]
        self.assertEqual(sm["n_above_real"], above)
        self.assertEqual("%.2f" % min(ds), "%.2f" % sm["min"])
        self.assertEqual("%.2f" % max(ds), "%.2f" % sm["max"])
        self.has("ranges from %.2f to %.2f (%d of 100 above the\nreal %.2f)" % (
            min(ds), max(ds), above, real["2"]))
        f0 = [r["Y"].get("comp_d") for r in self.r["worlds"]["F0"]["rows"]]
        n_flat = sum(1 for d in f0 if d is not None and d < 1e-9)
        self.assertEqual(n_flat, self.s["f0_comp_d_Y_below_1e-9"])
        self.has("in %d of 16 F0 worlds the fitted Y power" % n_flat)

    def test_forecasts_and_brier(self):
        out = self.r["outcomes"]
        expect = {"B1": True, "B2": True, "B3": True, "B4": False, "B5": False, "B6": True,
                  "B7": True, "B8": False}
        self.assertEqual(out, expect)
        t = {l: self.L[l]["their"] for l in LEVELS}
        self.assertEqual(out["B1"], all(t[l]["Y"]["fire_best"] for l in LEVELS))
        self.assertEqual(out["B4"], any(t[l]["Y"]["fire_best"] and not t[l]["Yf"]["fire_best"]
                                        for l in LEVELS))
        self.assertEqual(out["B8"], t["2"]["Y"]["comp_d"] < 0.1)
        for q, p in FORECASTS:
            self.has("| %s | %.2f | %s |" % (q, p, "true" if out[q] else "false"), q)
        b = sum((p - (1.0 if out[q] else 0.0)) ** 2 for q, p in FORECASTS) / len(FORECASTS)
        self.assertAlmostEqual(b, self.r["brier"], places=12)
        self.has("Brier score %.4f over the eight forecasts" % b)
        self.assertEqual("%.4f" % b, "%.4f" % self.s["brier_b1_b8"])

    def test_charts(self):
        for key in ("chart_fire_best_Y_pct", "chart_fire_best_S_pct"):
            for b in self.s[key]:
                self.assertTrue(1 <= len(b["label"]) <= 20, b["label"])
                self.assertGreaterEqual(b["value"], 0)
                self.assertEqual(b["value"], round(100.0 * _get(self.r, b["key"]), 1), b)


if __name__ == "__main__":
    unittest.main()
