# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Tests for stage2d.py. The theory, segmentation and grading helpers need only the standard
library; the sampling tests run only when numpy is installed. No test opens any file."""
import math
import unittest

import stage2d as s


class FakeRng:
    """Stands in for numpy's generator in the pure tests: reverses the order."""

    def permutation(self, n):
        return list(range(n - 1, -1, -1))


class TheoryTests(unittest.TestCase):
    def test_thresholds(self):
        self.assertAlmostEqual(s.XI_FOOLED, 144.0 / (0.8 * math.pi ** 2), places=10)
        self.assertAlmostEqual(s.XI_QUIET, 64.0 / (0.8 * math.pi ** 2), places=10)
        self.assertTrue(s.XI_QUIET < s.XI_FOOLED)

    def test_pmf_stats(self):
        L, s2 = s.pmf_stats({11: 0.05, 12: 0.9, 13: 0.05})
        self.assertAlmostEqual(L, 12.0, places=12)
        self.assertAlmostEqual(s2, 0.1, places=12)

    def test_xi_formula(self):
        self.assertAlmostEqual(s.xi_formula(12.0, 0.1), 1728.0 / (4 * math.pi ** 2 * 0.1), places=9)
        self.assertEqual(s.xi_formula(5.0, 0.0), s.XI_CAP)
        self.assertIsNone(s.xi_formula(5.0, None))
        # stage 2C: s2 = 2 eps L gives L^2 / (8 pi^2 eps)
        self.assertAlmostEqual(s.xi_formula(12.0, 2 * 0.01 * 12.0),
                               144.0 / (8 * math.pi ** 2 * 0.01), places=9)

    def test_disc_normal(self):
        f = s.disc_normal(8, 0.96)
        self.assertAlmostEqual(sum(f.values()), 1.0, places=12)
        self.assertEqual(min(f), 2)
        self.assertEqual(max(f), 14)
        self.assertAlmostEqual(f[7], f[9], places=14)
        L, s2 = s.pmf_stats(f)
        self.assertAlmostEqual(L, 8.0, places=10)
        self.assertTrue(0.85 < s2 < 1.0)

    def test_hazards(self):
        h, surv = s.hazards({2: 0.5, 3: 0.5})
        self.assertEqual(h, [0.0, 0.5, 1.0])
        self.assertEqual(surv, [1.0, 1.0, 0.5])

    def test_fixed_length_is_periodic(self):
        cur = s.renewal_mi_curve({5: 1.0}, 12)
        for v in cur:
            self.assertAlmostEqual(v, math.log(5.0) / math.log(2.0), places=12)

    def test_two_lengths_decay_and_root(self):
        # lengths 2 and 3 with equal weight: eigenvalues 1 and (-1 +- i)/2, so |lambda|^2 = 1/2
        f = {2: 0.5, 3: 0.5}
        cur = s.renewal_mi_curve(f, 60)
        self.assertTrue(min(cur) > -1e-12)
        self.assertTrue(cur[0] > cur[9] > cur[19])
        self.assertTrue(cur[59] < 1e-9)
        u = s.renewal_root(f)
        self.assertIsNotNone(u)
        self.assertAlmostEqual(u.real, 0.5 * math.log(2.0), places=9)
        self.assertAlmostEqual(abs(u.imag), 0.75 * math.pi, places=9)

    def test_root_three_point(self):
        # lengths 11, 12, 13: 12 Re(u) = -ln(1 - 2 e (1 - cos theta)) to first order
        f = {11: 0.05, 12: 0.9, 13: 0.05}
        u = s.renewal_root(f)
        self.assertIsNotNone(u)
        first = (0.1 / 12.0) * (1.0 - math.cos(math.pi / 6.0))
        self.assertLess(abs(u.real / first - 1.0), 0.02)
        ratio = (1.0 / (2.0 * u.real)) / s.xi_formula(12.0, 0.1)
        self.assertTrue(1.0 < ratio < 1.05, ratio)

    def test_root_none_without_variation(self):
        self.assertIsNone(s.renewal_root({5: 1.0}))

    def test_tail_fit_exact_exponential(self):
        cur = [math.exp(-d / 7.0) for d in range(1, 61)]
        self.assertAlmostEqual(s.tail_fit(cur, 20, 60), 7.0, places=8)
        self.assertIsNone(s.tail_fit(cur, 58, 60))

    def test_theory_cell(self):
        r = s.theory_cell(8, 0.12)
        self.assertTrue(r["in_f1"])
        self.assertTrue(0.9 <= r["ratio_root_formula"] <= 1.1, r["ratio_root_formula"])
        self.assertIsNotNone(r["tail"])
        self.assertTrue(0.8 <= r["tail"]["ratio_fit_root"] <= 1.2, r["tail"])

    def test_cells_and_outcomes(self):
        self.assertEqual(len(s.t_cells()), 24)
        self.assertEqual(s.t_key(8, 0.04), "L8_cv0.04")
        rows = {"a": {"in_f1": True, "ratio_root_formula": 1.02, "tail": {"ratio_fit_root": 0.95}},
                "b": {"in_f1": False, "ratio_root_formula": 1.4, "tail": None}}
        o = s.theory_outcomes(rows)
        self.assertTrue(o["F1"])
        self.assertTrue(o["F2"])
        rows["b"]["in_f1"] = True
        self.assertFalse(s.theory_outcomes(rows)["F1"])


class ClockTests(unittest.TestCase):
    BOUT = (9, 0, 0, 1, 2, 0, 3, 0, 0, 0, 4, 5)

    def test_run_starts_and_intervals(self):
        self.assertEqual(s.run_starts(self.BOUT, 0), [1, 5, 7])
        self.assertEqual(s.bout_intervals(self.BOUT, 0), [4, 2])
        self.assertEqual(s.run_starts(self.BOUT, 7), [])
        self.assertEqual(s.bout_intervals((0, 1, 2), 0), [])

    def test_split(self):
        head, cycles, tail = s.split_bout(self.BOUT, 0)
        self.assertEqual(head, (9,))
        self.assertEqual(cycles, [(0, 0, 1, 2), (0, 3)])
        self.assertEqual(tail, (0, 0, 0, 4, 5))
        head, cycles, tail = s.split_bout((1, 2, 0, 3), 0)
        self.assertEqual((head, cycles, tail), ((1, 2, 0, 3), [], ()))

    def test_shuffle_keeps_clock_and_content(self):
        out = s.shuffle_bout(FakeRng(), self.BOUT, 0)
        self.assertEqual(out, (9, 0, 3, 0, 0, 1, 2, 0, 0, 0, 4, 5))
        self.assertEqual(sorted(out), sorted(self.BOUT))
        self.assertEqual(sorted(s.bout_intervals(out, 0)), sorted(s.bout_intervals(self.BOUT, 0)))
        self.assertEqual(len(s.run_starts(out, 0)), 3)
        # one complete cycle only: nothing to permute
        self.assertEqual(s.shuffle_bout(FakeRng(), (0, 1, 0, 2), 0), (0, 1, 0, 2))

    def test_block_sums_and_mean_var(self):
        self.assertEqual(s.block_sums([1, 2, 3, 4, 5], 2), [3, 7])
        self.assertEqual(s.block_sums([1, 2, 3], 1), [1, 2, 3])
        self.assertEqual(s.block_sums([1, 2, 3], 8), [])
        self.assertEqual(s.mean_var([2, 4, 6]), (4.0, 4.0))
        self.assertEqual(s.mean_var([]), (None, None))
        self.assertEqual(s.mean_var([3]), (3.0, None))

    def test_summary_periodic_and_alternating(self):
        per = s.interval_summary([[7] * 40 for _ in range(10)])
        self.assertEqual(per["n_intervals"], 400)
        for k in ("1", "2", "4", "8"):
            self.assertEqual(per["xi"][k], s.XI_CAP)
        alt = s.interval_summary([[3, 4] * 20 for _ in range(10)])
        self.assertAlmostEqual(alt["L"], 3.5, places=12)
        self.assertTrue(alt["xi"]["1"] < 5.0)
        self.assertEqual(alt["xi"]["2"], s.XI_CAP)
        self.assertEqual(s.primary_xi(alt), (s.XI_CAP, 4))

    def test_summary_too_few_blocks(self):
        few = s.interval_summary([[5, 6, 5, 6]])
        self.assertIsNone(few["xi"]["1"])
        self.assertEqual(s.primary_xi(few), (None, None))

    def test_choose_anchors(self):
        stats = [{"label": 0, "n_intervals": 500, "bout_share": 1.0, "xi": {"1": 5.0}},
                 {"label": 1, "n_intervals": 300, "bout_share": 0.9, "xi": {"1": 9.0}},
                 {"label": 2, "n_intervals": 100, "bout_share": 1.0, "xi": {"1": 99.0}},
                 {"label": 3, "n_intervals": 900, "bout_share": 0.2, "xi": {"1": 50.0}}]
        self.assertEqual(s.choose_anchors(stats), (1, 0, [0, 1]))
        self.assertEqual(s.choose_anchors(stats[2:]), (None, None, []))

    def test_classify_and_headline(self):
        self.assertEqual(s.classify(20.0), "IN_WINDOW")
        self.assertEqual(s.classify(8.0), "TOO_FAST")
        self.assertEqual(s.classify(12.0), "MARGINAL")
        self.assertEqual(s.classify(None), "NO_ESTIMATE")
        self.assertEqual(s.clock_headline(["TOO_FAST"] * 3 + ["MARGINAL"]), "CLOCK_TOO_FAST")
        self.assertEqual(s.clock_headline(["IN_WINDOW"] * 3 + ["TOO_FAST"]), "CLOCK_IN_WINDOW")
        self.assertEqual(s.clock_headline(["IN_WINDOW"] * 2 + ["TOO_FAST"] * 2), "CLOCK_MIXED")
        self.assertEqual(s.clock_headline(["TOO_FAST"] * 2), "UNRESOLVED")

    def test_measure_periodic_bird(self):
        bouts = [tuple([9, 9] + [0, 1, 2, 3, 4] * 50) for _ in range(8)]
        m = s.measure_bird(bouts)
        self.assertEqual(m["eligible"], [0, 1, 2, 3, 4])
        self.assertEqual(m["clock"], 0)
        self.assertEqual(m["fine"], 0)
        self.assertEqual(m["clock_xi"], s.XI_CAP)
        self.assertEqual(m["clock_class"], "IN_WINDOW")
        self.assertAlmostEqual(m["clock_L"], 5.0, places=12)
        self.assertIsNone(m["clock_xi_root"])
        whole = s.measure([("b0", "d0", bouts[:4]), ("b0", "d1", bouts[4:])])
        self.assertEqual(whole["headline"], "UNRESOLVED")
        self.assertEqual(whole["classes"], ["IN_WINDOW"])

    def test_measure_no_anchor(self):
        m = s.measure_bird([(1, 2, 3), (3, 2, 1)])
        self.assertIsNone(m["clock"])
        self.assertEqual(m["clock_class"], "NO_ANCHOR")

    def test_empirical_pmf(self):
        f = s.empirical_pmf([[5, 5, 6], [6]])
        self.assertEqual(f, {5: 0.5, 6: 0.5})
        self.assertEqual(s.empirical_pmf([[], []]), {})


class GradeTests(unittest.TestCase):
    def test_final_grade(self):
        self.assertEqual(s.final_grade("EXCEEDS_RENEWAL", False), "UNRESOLVED_UNCALIBRATED")
        self.assertEqual(s.final_grade("EXCEEDS_RENEWAL", True), "EXCEEDS_RENEWAL")
        self.assertEqual(s.final_grade("RENEWAL_SUFFICES", False), "RENEWAL_SUFFICES")
        self.assertEqual(s.final_grade("UNRESOLVED", None), "UNRESOLVED")

    def test_selfcheck_verdict(self):
        summ = {"S0": {"exceeds": 1}, "S0b": {"exceeds": 2}, "S1": {"exceeds": 7}}
        v = s.selfcheck_verdict(summ, 12)
        self.assertTrue(v["calibrated"])
        self.assertEqual(v["power_S1"], 7)
        summ["S0b"]["exceeds"] = 3
        self.assertFalse(s.selfcheck_verdict(summ, 12)["calibrated"])
        self.assertIsNone(s.selfcheck_verdict(summ, 3)["calibrated"])

    def test_outcomes_and_brier(self):
        theory = {"outcomes": {"F1": True, "F2": False}}
        meas = {"headline": "CLOCK_TOO_FAST",
                "birds": {"a": {"clock_class": "TOO_FAST"}, "b": {"clock_class": "TOO_FAST"},
                          "c": {"clock_class": "TOO_FAST"}, "d": {"clock_class": "IN_WINDOW"}}}
        real = {"pooled_clock": {"fire_rate": 1.0, "raw2d": "RENEWAL_SUFFICES"},
                "birds": {"a": {"test": {"raw2d": "RENEWAL_SUFFICES"}},
                          "b": {"test": {"raw2d": "RENEWAL_SUFFICES"}},
                          "c": {"test": {"raw2d": "UNRESOLVED"}},
                          "d": {"test": {"raw2d": "RENEWAL_SUFFICES"}}}}
        sc = {"verdict": {"calibrated": True}, "summary": {"S1": {"exceeds": 2}}}
        o = s.outcomes(theory, meas, real, sc)
        self.assertEqual(sorted(o), sorted(q for q, _ in s.FORECASTS))
        self.assertEqual([o[q] for q, _ in s.FORECASTS],
                         [True, False, True, False, True, True, True, False, True, False, True])
        b = s.brier(o)
        self.assertTrue(0.0 <= b <= 1.0)
        self.assertEqual(len(s.FORECASTS), 11)

    def test_clean(self):
        self.assertEqual(s.clean({1: [float("nan"), 2.0, True, None, (3,)]}),
                         {"1": [None, 2.0, True, None, [3]]})


@unittest.skipIf(s.np is None, "numpy not installed")
class NumpyTests(unittest.TestCase):
    def test_transition_matrix_and_gate(self):
        f = s.disc_normal(8, 0.96)
        P = s.transition_matrix(f)
        self.assertEqual(P.shape, (14, 14))
        self.assertLess(float(abs(P.sum(axis=1) - 1.0).max()), 1e-12)
        g = s.gate_t1({"L8_cv0.12": s.theory_cell(8, 0.12)})
        self.assertTrue(g["T1_pass"], g)

    def test_slip_rendition_and_variants(self):
        rng = s.np.random.default_rng(3)
        for _ in range(50):
            r = s.slip_rendition(rng)
            self.assertTrue(all(0 <= w < s.SYN_T for w in r))
            self.assertEqual(sorted(set(r)), sorted(set(r), key=r.index))
        for v in s.make_variants(rng):
            self.assertEqual(v[0], 0)
            self.assertTrue(6 <= len(v) <= 10)
            self.assertTrue(all(w != 0 for w in v[1:]))
            self.assertTrue(all(v[i] != v[i + 1] for i in range(len(v) - 1)))

    def test_synth_world_and_shuffle(self):
        rng = s.np.random.default_rng(4)
        for kind in ("S0", "S0b"):
            cd = s.synth_world(rng, kind, n_birds=2, n_days=2, bouts_per_day=30)
            self.assertEqual(len(cd), 4)
            self.assertEqual(sorted({x[0] for x in cd}), ["b0", "b1"])
            m = s.measure_bird(s.bird_bouts(cd, "b1"))
            self.assertIsNotNone(m["clock"])
            self.assertTrue(10 <= m["clock"] < 20)
            anchors = {"b0": s.measure_bird(s.bird_bouts(cd, "b0"))["clock"], "b1": m["clock"]}
            sh = s.cycle_shuffle(rng, cd, anchors)
            self.assertEqual(len(sh), len(cd))
            changed = 0
            for (b, d, bouts), (b2, d2, bouts2) in zip(cd, sh):
                self.assertEqual((b, d), (b2, d2))
                self.assertEqual(len(bouts), len(bouts2))
                for x, y in zip(bouts, bouts2):
                    self.assertEqual(sorted(x), sorted(y))
                    self.assertEqual(sorted(s.bout_intervals(x, anchors[b])),
                                     sorted(s.bout_intervals(y, anchors[b])))
                    changed += int(tuple(x) != tuple(y))
            self.assertGreater(changed, 0)

    def test_bootstrap(self):
        rng = s.np.random.default_rng(5)
        per = [[int(v) for v in rng.integers(6, 9, size=30)] for _ in range(40)]
        ci = s.bootstrap_xi(rng, per, n_boot=50)
        self.assertIsNotNone(ci)
        self.assertTrue(ci[0] <= ci[1])


if __name__ == "__main__":
    unittest.main()
