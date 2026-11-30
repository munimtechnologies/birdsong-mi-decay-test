# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Checks that READING-STAGE2.md and results/stage2/summary2.json match the raw stage-2 output
(results/stage2/stage2_results.json, load_report.json), the stage-2 self-check
(results/stage2-selfcheck/selfcheck.json) and the registered rules and forecasts of PLAN.md,
AMENDMENT-0-STAGE2.md and AMENDMENT-1-FINCH-LOADER.md (stdlib only).

Run: python -m unittest -v test_reading_stage2
"""
import json
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results", "stage2")
SELF = os.path.join(HERE, "results", "stage2-selfcheck", "selfcheck.json")
LEVELS = ("2", "3", "4")
FORECASTS = (("Q8", 0.85), ("Q9", 0.55), ("Q10", 0.55), ("L1", 0.75), ("L2", 0.60),
             ("L3", 0.50), ("S1", 0.85), ("S2", 0.35), ("S3", 0.75), ("S4", 0.50),
             ("S5", 0.60))


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _count(rate, n):
    return int(round(rate * n))


class TestReadingStage2(unittest.TestCase):
    def setUp(self):
        self.r = _load(os.path.join(RES, "stage2_results.json"))
        self.load = _load(os.path.join(RES, "load_report.json"))
        self.s = _load(os.path.join(RES, "summary2.json"))
        self.sc = _load(SELF)
        with open(os.path.join(HERE, "READING-STAGE2.md"), encoding="utf-8") as f:
            self.text = f.read()
        self.L = self.r["levels"]

    def has(self, s, msg=None):
        self.assertIn(s, self.text, msg)

    def test_run_settings_and_grade(self):
        self.assertEqual(self.r["seed"], 20261124)
        self.assertEqual(self.r["n_perm"], 100)
        self.assertEqual(self.r["n_surr"], 100)
        self.assertEqual(self.r["primary_test"], "T2c")
        self.assertEqual(self.sc["verdict"]["stage2_primary"], "T2c")
        self.assertTrue(self.sc["verdict"]["t2c_calibrated"])
        self.assertEqual(self.r["grade_primary"], "UNRESOLVED")
        self.assertEqual(self.L["2"]["T2c"]["grade"], "UNRESOLVED")
        self.assertEqual(self.s["grade_primary"], self.r["grade_primary"])
        self.has("## Grade: UNRESOLVED (primary test T2c, deep split 2)")

    def test_loader_and_c0(self):
        st = self.load["stats"]
        self.assertTrue(self.load["ok"])
        self.assertEqual(self.load["stop"], [])
        self.assertEqual(st["n_rows"], 42099)
        self.assertEqual(st["n_birds"], 331)
        self.assertEqual(st["n_songs"], 2727)
        self.assertLessEqual(abs(st["n_songs"] - 2724) / 2724.0, 0.05)
        self.assertEqual(self.s["n_syllables"], st["n_rows"])
        self.assertEqual(self.s["n_birds"], st["n_birds"])
        self.assertEqual(self.s["n_songs"], st["n_songs"])
        c0 = self.load["C0"]
        self.assertTrue(c0["pass"])
        own = [c0["max_abs_diff"]["%d~%d" % (i, i + 1)] for i in (1, 2, 3)]
        self.assertTrue(all(x < 1e-11 for x in own), own)
        self.assertEqual("%.1e" % max(own), "7.3e-12")
        self.has("largest difference 7.3e-12")
        self.has("42,099 syllables, 331 birds, 2,727 songs")
        for lvl in LEVELS:
            n = self.L[lvl]["describe"]["n_symbols"]
            self.assertEqual(n, st["levels"][lvl]["n_symbols"])
            self.assertEqual(self.L[lvl]["describe"]["n_syllables"], 42099)
        self.has("symbol counts 114, 596 and 1,646")

    def test_describe(self):
        d = self.L["2"]["describe"]
        self.has("%.4f at deep split 2" % d["mean_exact_repeat_rate"])
        self.has("%.4f)." % d["mean_type_repeat_rate"])
        cov = d["coverage"]
        self.has("only %d of 331 birds still contribute pairs (%s pairs, against %s at" % (
            cov["100"]["birds"], format(cov["100"]["pairs"], ","), format(cov["1"]["pairs"], ",")))

    def test_t2a_table(self):
        for lvl in LEVELS:
            t = self.L[lvl]["T2a"]
            f = t["fit"]
            a = f["aicc"]
            self.assertFalse(t["fire_strong"], lvl)
            self.assertEqual(f["n_points"], sum(1 for v in t["sig"] if v > 0), lvl)
            self.assertAlmostEqual(t["gap"], a["exponential"] - a["composite"], places=9)
            best = min(a, key=a.get)
            self.assertEqual(best, t["best"])
            line = "| %s | %s | %d | %.2f | %.2f | %.2f | %s | %.3f | %.2f |" % (
                lvl, format(self.L[lvl]["describe"]["n_symbols"], ","), f["n_points"],
                a["exponential"], a["powerlaw"], a["composite"], t["best"],
                f["w"]["composite"], t["gap"])
            self.has(line, lvl)
        self.assertEqual([self.L[l]["T2a"]["fire_best"] for l in LEVELS], [False, True, False])
        self.assertFalse(self.r["Q8_T2a_replicates"])

    def test_null_table(self):
        ps = []
        for lvl in LEVELS:
            x = self.L[lvl]
            b, c, ct = x["T2b"], x["T2c"], x["T2c_type"]
            for t in (b, c, ct):
                self.assertEqual(t["n"], 100)
                self.assertEqual(t["n_finite_gap"], 100)
                self.assertAlmostEqual(t["p_upper"] * 101, round(t["p_upper"] * 101), places=6)
            self.assertAlmostEqual(c["real_gap"], x["T2a"]["gap"], places=12)
            self.assertLess(c["real_gap"], c["gap_p95"])
            self.assertLess(c["fire_rate"], 0.5)
            self.assertEqual(c["grade"], "UNRESOLVED")
            self.assertEqual(ct["grade"], "UNRESOLVED")
            ps.append(b["p_upper"])
            line = ("| %s | %.2f | %d of 100 | %.2f | %.4f | %d of 100 | %.2f | %.4f | %d of 100 "
                    "| %.2f | %.4f | %s |") % (
                lvl, x["T2a"]["gap"], _count(b["fire_rate"], 100), b["gap_p95"], b["p_upper"],
                _count(c["fire_rate"], 100), c["gap_p95"], c["p_upper"],
                _count(ct["fire_rate"], 100), ct["gap_p95"], ct["p_upper"], c["grade"])
            self.has(line, lvl)
        self.has("p %.4f to %.4f" % (min(ps), max(ps)))
        k = int(round(self.L["2"]["T2b"]["p_upper"] * 101)) - 1
        self.assertEqual(k, 40)
        self.has("%d of 100 permutations gave a gap at least as large" % k)

    def test_selfcheck_table(self):
        s = self.sc["summary"]
        for w in ("F0", "F1", "F2"):
            n = s[w]["worlds"]
            self.assertEqual(n, 16)
            fired = _count(s[w]["t2a_fire_rate"], n)
            self.assertEqual(fired, 0)
            self.assertEqual(self.s["selfcheck_verdict_fired"][w], fired)
            self.has("| %s | %d of 16 | %d of 16 | %d of 16 |" % (
                w, fired, _count(s[w]["t2c_exceeds"], n), _count(s[w]["t2c_type_exceeds"], n)), w)
        self.assertEqual(self.sc["verdict"]["power_t2c"], 0.1875)
        self.has("T2c power was 0.1875")

    def outcomes(self):
        s = self.sc["summary"]
        d2 = self.L["2"]
        return {
            "Q8": bool(self.r["Q8_T2a_replicates"]),
            "Q9": bool(self.r["Q9_T2b_majority"]),
            "Q10": bool(self.r["Q10_finite_state_suffices"]),
            "L1": bool(self.load["C0"]["pass"]),
            "L2": self.load["stats"]["n_birds"] == 331 and self.load["stats"]["n_songs"] == 2724,
            "L3": d2["describe"]["mean_exact_repeat_rate"] > 0.3,
            "S1": _count(s["F0"]["t2c_exceeds"], 16) <= 2,
            "S2": _count(s["F1"]["t2c_exceeds"], 16) <= 2,
            "S3": (_count(s["F0"]["t2c_type_exceeds"], 16) <= 2
                   and _count(s["F1"]["t2c_type_exceeds"], 16) <= 2),
            "S4": s["F2"]["t2c_type_exceeds"] >= 0.5,
            "S5": s["F0"]["t2a_fire_rate"] >= 0.5,
        }

    def test_forecasts_and_brier(self):
        out = self.outcomes()
        self.assertEqual(out["Q9"], self.L["2"]["T2b"]["fire_rate"] >= 0.5)
        self.assertEqual(out["Q10"], self.r["grade_primary"] == "FINITE_STATE_SUFFICES")
        expect = {"Q8": False, "Q9": False, "Q10": False, "L1": True, "L2": False, "L3": False,
                  "S1": True, "S2": True, "S3": True, "S4": False, "S5": False}
        self.assertEqual(out, expect)
        for q, p in FORECASTS:
            self.has("| %s |" % q, q)
            self.has("| %.2f | %s |" % (p, "true" if out[q] else "false"), q)

        def brier(ids):
            sel = [(q, p) for q, p in FORECASTS if q in ids]
            return sum((p - (1.0 if out[q] else 0.0)) ** 2 for q, p in sel) / len(sel)
        b6 = brier(("Q8", "Q9", "Q10", "L1", "L2", "L3"))
        b5 = brier(("S1", "S2", "S3", "S4", "S5"))
        b11 = brier([q for q, _ in FORECASTS])
        self.assertAlmostEqual(b6, 2.0 / 6, places=12)
        self.assertAlmostEqual(b5, 1.1175 / 5, places=12)
        self.assertAlmostEqual(b11, 3.1175 / 11, places=12)
        self.has("Brier score %.4f for the six stage-2 forecasts" % b6)
        self.has("%.4f for the five" % b5)
        self.has("%.4f for all eleven" % b11)
        self.assertEqual("%.4f" % b6, "%.4f" % self.s["brier_stage2_six"])
        self.assertEqual("%.4f" % b5, "%.4f" % self.s["brier_selfcheck_five"])
        self.assertEqual("%.4f" % b11, "%.4f" % self.s["brier_all_eleven"])

    def test_summary_charts(self):
        for b in self.s["comp_weight_pct"]:
            self.assertTrue(1 <= len(b["label"]) <= 20, b["label"])
            w = self.L[b["level"]]["T2a"]["fit"]["w"]["composite"]
            self.assertEqual(b["value"], round(100.0 * w, 1), b["label"])
            self.assertLess(b["value"], self.s["strong_threshold_pct"])
        size = self.s["size_chart_thousands"]
        for b in size:
            self.assertTrue(1 <= len(b["label"]) <= 20, b["label"])
            self.assertGreaterEqual(b["value"], 0)
        self.assertEqual(size[0]["value"], round(self.load["stats"]["n_rows"] / 1000.0, 1))
        self.assertFalse(size[0]["fired"])
        p4 = os.path.join(HERE, "results", "stage4", "stage4_results.json")
        p6 = os.path.join(HERE, "results", "stage6e", "summary6de.json")
        if not (os.path.exists(p4) and os.path.exists(p6)):
            self.skipTest("stage 4 or stage 6E results not in this checkout")
        s4 = _load(p4)
        self.assertEqual(size[2]["value"], round(s4["describe"]["n_syllables"] / 1000.0, 1))
        self.assertEqual(size[2]["fired"], bool(s4["T4a"]["fire_strong"]))
        sc = _load(p6)["chart_size_fire_pct"]
        x, whole = sc["x_millions_of_phones"], sc["whole_chapters_stage6b"]
        self.assertAlmostEqual(x[0], 0.2)
        self.assertEqual(whole[0], 0)
        self.assertAlmostEqual(x[2], 1.0)
        self.assertEqual(whole[2], 80)
        self.assertEqual(size[1]["value"], round(1000.0 * x[0], 1))
        self.assertEqual(size[3]["value"], round(1000.0 * x[2], 1))
        self.assertEqual([b["fired"] for b in size], [False, False, True, True])


if __name__ == "__main__":
    unittest.main()
