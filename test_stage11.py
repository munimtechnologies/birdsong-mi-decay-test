# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Tests for stage11.py. The grading tests need only the standard library; the simulation tests
run when numpy is installed, and the comparison with the pinned pipeline runs when mi_decay.py
(fetched by gate11.py) is importable."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage11 as s11  # noqa: E402

try:
    import numpy as np  # noqa: F401
    HAVE_NP = True
except Exception:  # noqa: BLE001
    HAVE_NP = False

try:
    import mi_decay as md  # noqa: F401
    HAVE_MD = HAVE_NP
except Exception:  # noqa: BLE001
    HAVE_MD = False


def fake_rows(kind, n_seq, n_worlds, n_fire, gap=1.0, best="composite"):
    return [{"kind": kind, "n_seq": n_seq, "world": w, "fire_strong": w < n_fire,
             "fire_best": w < n_fire, "gap": gap, "best": best} for w in range(n_worlds)]


def full_rows(fires):
    """fires: kind -> {n_seq: fires}; every registered world present."""
    rows = []
    for kind in s11.KINDS:
        for n_seq in s11.SIZES:
            f = fires.get(kind, {}).get(n_seq, 0)
            rows += fake_rows(kind, n_seq, s11.WORLDS[n_seq], f, gap=float(n_seq))
    return rows


class PureTests(unittest.TestCase):
    def test_median(self):
        self.assertEqual(s11.median([3, 1, 2]), 2.0)
        self.assertEqual(s11.median([4, 1, 2, 3]), 2.5)
        self.assertIsNone(s11.median([None]))

    def test_classify(self):
        self.assertEqual(s11.classify({"30": 0.0, "90": 0.1, "300": 0.4, "900": 0.6}, 900), "INFLATES")
        self.assertEqual(s11.classify({"30": 0.0, "90": 0.05, "300": 0.1, "900": 0.1}, 900), "STABLE")
        self.assertEqual(s11.classify({"30": 0.2, "90": 0.2, "300": 0.2, "900": 0.3}, 900), "MIXED")
        self.assertEqual(s11.classify({"30": 0.6, "90": 0.6, "300": 0.6, "900": 0.6}, 900), "MIXED")
        self.assertEqual(s11.classify({"30": 0.0, "90": 0.1, "300": 0.5}, 300), "INFLATES")
        self.assertEqual(s11.classify({"30": 0.0, "300": 0.5}, 300), "INCOMPLETE")

    def test_headline_inflates(self):
        rows = full_rows({"W0_plain_markov": {900: 6}})
        g = s11.grade_rows(rows)
        self.assertEqual(g["largest_complete_size"], 900)
        self.assertEqual(g["headline"], "SIZE_INFLATES_FALSE_ALARMS")
        self.assertEqual(g["critical_size"]["W0_plain_markov"], 900)
        self.assertIsNone(g["critical_size"]["M2_two_state"])

    def test_headline_stable_and_mixed(self):
        g = s11.grade_rows(full_rows({"M2_two_state": {30: 2}, "W0_plain_markov": {900: 1}}))
        self.assertEqual(g["headline"], "SIZE_STABLE")
        g = s11.grade_rows(full_rows({"W0_plain_markov": {300: 6, 900: 2}}))
        self.assertEqual(g["headline"], "MIXED")

    def test_incomplete_and_fallback(self):
        rows = [r for r in full_rows({"M2_two_state": {300: 12}})
                if not (r["n_seq"] == 900 and r["kind"] == "W5_recursive_hierarchy" and r["world"] > 3)]
        g = s11.grade_rows(rows)
        self.assertEqual(g["largest_complete_size"], 300)
        self.assertEqual(g["headline"], "SIZE_INFLATES_FALSE_ALARMS")
        rows = [r for r in full_rows({}) if r["n_seq"] <= 90]
        g = s11.grade_rows(rows)
        self.assertEqual(g["headline"], "INCOMPLETE")

    def test_forecast_outcomes_and_brier(self):
        rows = full_rows({"W0_plain_markov": {900: 6}, "W5_recursive_hierarchy": {900: 1}})
        for r in rows:
            if r["kind"] == "W5_recursive_hierarchy" and r["n_seq"] == 900:
                r["best"] = "powerlaw"
        g = s11.grade_rows(rows)
        oc = {f["id"]: f["outcome"] for f in g["forecasts"]}
        self.assertTrue(oc["F1"])
        self.assertFalse(oc["F2"])
        self.assertTrue(oc["F3"])
        self.assertFalse(oc["F4"])
        self.assertFalse(oc["F6"])
        self.assertTrue(oc["F7"])
        self.assertTrue(oc["F8"])
        self.assertTrue(oc["F9"])
        self.assertTrue(oc["F10"])
        self.assertEqual(g["brier_n"], 10)
        self.assertAlmostEqual(s11.brier([(0.8, True), (0.2, False), (0.5, None)]), 0.04)

    def test_forecasts_registered(self):
        self.assertEqual([f[0] for f in s11.FORECASTS], ["F%d" % i for i in range(1, 11)])
        for _, _, p in s11.FORECASTS:
            self.assertTrue(0.0 < p < 1.0)


@unittest.skipUnless(HAVE_NP, "numpy not installed")
class NumpyTests(unittest.TestCase):
    def test_m2_chain(self):
        rng = np.random.default_rng(1)
        S = s11.m2_sequences(rng, 50, 4000)
        self.assertEqual(S.shape, (50, 4000))
        self.assertEqual(set(np.unique(S).tolist()), {0, 1})
        switch = float(np.mean(S[:, 1:] != S[:, :-1]))
        self.assertAlmostEqual(switch, 0.1, delta=0.01)


@unittest.skipUnless(HAVE_MD, "mi_decay.py (pinned pipeline) not available")
class PinnedPipelineTests(unittest.TestCase):
    def test_fast_mi_equals_pinned(self):
        rng = np.random.default_rng(7)
        S = rng.integers(0, 7, size=(5, 300)).astype(np.int64)
        K = int(S.max()) + 1
        for d in (1, 2, 7, 50, 100):
            fast = s11.mi_pairs(S, d, K, md.est_entropy_counts)
            ref = md.mi_at(list(S), d, K)
            self.assertLess(abs(fast - ref), 1e-9, d)

    def test_fast_mi_on_markov_world(self):
        rng = np.random.default_rng(11)
        S = s11.make_world("W1_two_timescale_markov", rng, 3, md)
        K = int(S.max()) + 1
        for d in (1, 10, 100):
            self.assertLess(abs(s11.mi_pairs(S, d, K, md.est_entropy_counts)
                                - md.mi_at(list(S), d, K)), 1e-9)

    def test_world_shapes(self):
        for kind, length, kmax in (("M2_two_state", 4000, 2), ("W0_plain_markov", 4000, 12),
                                   ("W1_two_timescale_markov", 4000, 12),
                                   ("W5_recursive_hierarchy", 4096, 5)):
            rng = np.random.default_rng(3)
            S = s11.make_world(kind, rng, 3, md)
            self.assertEqual(S.shape, (3, length), kind)
            self.assertLessEqual(int(S.max()) + 1, kmax, kind)
            self.assertGreaterEqual(int(S.min()), 0, kind)

    def test_curve_shapes(self):
        rng = np.random.default_rng(5)
        S = s11.m2_sequences(rng, 4, 4000)
        mi, base = s11.curve(S, rng, md.est_entropy_counts, md.DISTANCES)
        self.assertEqual(len(mi), 100)
        self.assertEqual(len(base), 100)
        self.assertGreater(mi[0] - base[0], 0.3)


if __name__ == "__main__":
    unittest.main()
