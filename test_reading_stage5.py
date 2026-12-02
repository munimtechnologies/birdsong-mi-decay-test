# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Check that the numbers in READING-STAGE5.md are the ones in results/stage5/ (stdlib only).
Run: python -m unittest -v test_reading_stage5"""
import json
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results", "stage5")
LINE_RE = re.compile(r"^(S\d)#(\d+) T4a=(True|False) T4b_p=\S+ T4c=([A-Z_]+) ")
MAX_FALSE = 0.125
N_WORLDS = 12


def load(name):
    with open(os.path.join(RES, name), encoding="utf-8") as fh:
        return json.load(fh)


def selfcheck_rows():
    rows = []
    with open(os.path.join(RES, "selfcheck5_partial_log.txt"), encoding="utf-8") as fh:
        for line in fh:
            m = LINE_RE.match(line.strip())
            if m:
                rows.append((m.group(1), int(m.group(2)), m.group(3) == "True", m.group(4)))
    return rows


class TestReadingStage5(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(HERE, "READING-STAGE5.md"), encoding="utf-8") as fh:
            cls.text = fh.read()
        cls.stage = load("stage5_results.json")
        cls.load = load("load_report5.json")
        cls.rows = selfcheck_rows()

    def has(self, s):
        self.assertIn(s, self.text)

    def test_grade_follows_from_partial_selfcheck(self):
        s1_exceeds = sum(1 for k, _, _, g in self.rows if k == "S1" and g == "EXCEEDS_FINITE_STATE")
        s0_exceeds = sum(1 for k, _, _, g in self.rows if k == "S0" and g == "EXCEEDS_FINITE_STATE")
        self.assertEqual(s1_exceeds, 2)
        self.assertEqual(s0_exceeds, 1)
        # even if the three missing S1 worlds all came back clean, 2 of 12 > 12.5%
        self.assertGreater(s1_exceeds / N_WORLDS, MAX_FALSE)
        self.assertLessEqual(s0_exceeds / N_WORLDS, MAX_FALSE)
        self.has("## Grade: UNRESOLVED_UNCALIBRATED")
        self.has("(S1#2 and S1#6)")
        bad = sorted(i for k, i, _, g in self.rows if k == "S1" and g == "EXCEEDS_FINITE_STATE")
        self.assertEqual(bad, [2, 6])

    def test_selfcheck_counts(self):
        n = {k: sum(1 for r in self.rows if r[0] == k) for k in ("S0", "S1", "S3", "S4")}
        self.assertEqual(n, {"S0": 12, "S1": 9, "S3": 0, "S4": 0})
        self.assertEqual(sum(1 for r in self.rows if r[2]), 0)
        self.has("| S0 | per-bird chain between first and second order (in the k-gram class) | "
                 "12 of 12 | 0 | 1 |")
        self.has("| S1 | 10-state hidden Markov model (finite-state, outside the k-gram class) | "
                 "9 of 12 | 0 | 2 |")

    def test_t5_numbers(self):
        t5c, t5b, t5a = self.stage["T4c"], self.stage["T4b"], self.stage["T4a"]
        self.assertTrue(t5a["fire_strong"])
        self.assertEqual(t5a["best"], "composite")
        self.assertEqual(t5c["grade"], "EXCEEDS_FINITE_STATE")
        self.has("%.2f" % t5c["real_gap"])
        self.has("%.2f" % t5c["gap_p95"])
        self.has("%.4f" % t5c["p_upper"])
        self.has("%.2f" % t5b["gap_p95"])
        self.has("%.4f" % t5b["p_upper"])
        self.assertEqual(t5c["n"], 100)
        self.assertEqual(round(t5c["fire_rate"] * t5c["n"]), 30)
        self.assertEqual(round(t5b["fire_rate"] * t5b["n"]), 100)
        self.assertAlmostEqual(t5c["p_upper"], 1 / 101, places=12)
        self.assertAlmostEqual(t5b["p_upper"], 24 / 101, places=12)
        self.assertGreater(t5b["p_upper"], 0.05)

    def test_aicc(self):
        a = self.stage["T4a"]["fit"]["aicc"]
        for k in ("exponential", "powerlaw", "composite"):
            self.has("%.2f" % a[k])

    def test_data_counts(self):
        d = self.stage["describe"]
        self.has("{:,}".format(d["n_syllables"]))
        self.has("%d bouts" % d["n_bouts"])
        self.has("%d bird-days" % d["n_day_sequences"])
        self.has("%d phrase types" % self.load["n_symbols"])
        self.assertTrue(self.load["loader_ok"])
        self.assertEqual(self.load["grouping"], "bird-day")
        self.has(self.load["fetch"]["zip_md5"])
        self.has(self.load["s1_fetch"]["sha256"])
        ks = []
        for bird, b in d["birds"].items():
            k = self.stage["kgram"][bird]["k"]
            ks.append(k)
            self.has("| %s | %d | %d | %s | %d | %d |" % (
                bird, b["days"], b["bouts"], "{:,}".format(b["syllables"]), b["symbols"], k))
        self.assertEqual(len(ks), 14)
        self.assertTrue(all(k <= 2 for k in ks))

    def test_brier(self):
        priors = {"V1": (0.75, 1), "V2": (0.70, 1), "V3": (0.60, 0), "V4": (0.65, 1),
                  "V5": (0.50, 0), "V7": (0.55, 0)}
        brier = sum((o - p) ** 2 for p, o in priors.values()) / len(priors)
        self.has("Brier score %.3f" % brier)


if __name__ == "__main__":
    unittest.main()
