# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Tests for stage2c.py. The exact helpers need only the standard library; the sampling test
runs only when numpy is installed. No test opens any file."""
import math
import unittest

import stage2c as s


class ExactTests(unittest.TestCase):
    def test_kernel_sums_to_one(self):
        for L in (8, 12, 16):
            for e in (0.01, 0.1):
                self.assertAlmostEqual(sum(s.step_kernel(L, e)), 1.0, places=14)

    def test_offsets_are_distributions(self):
        for p in s.offset_dists(12, 0.03, 50):
            self.assertAlmostEqual(sum(p), 1.0, places=12)
            self.assertTrue(min(p) >= -1e-15)

    def test_fourier_matches_convolution(self):
        for L, e, d in ((8, 0.03, 37), (12, 0.1, 5), (16, 0.01, 100)):
            a = s.offset_dists(L, e, d)[-1]
            b = s.offset_fourier(L, e, d)
            self.assertLess(max(abs(x - y) for x, y in zip(a, b)), 1e-12)

    def test_no_slips_is_periodic(self):
        # eps = 0: deterministic advance, MI = log2 L at every distance (eta = 0)
        cur = s.exact_curve(8, 0.0, 0.0, 20)
        for v in cur:
            self.assertAlmostEqual(v, 3.0, places=12)

    def test_full_noise_is_independent(self):
        cur = s.exact_curve(12, 0.03, 1.0, 10)
        for v in cur:
            self.assertAlmostEqual(v, 0.0, places=12)

    def test_mi_bits_uniform_and_point(self):
        self.assertAlmostEqual(s.mi_bits([0.25] * 4), 0.0, places=15)
        self.assertAlmostEqual(s.mi_bits([1.0, 0.0, 0.0, 0.0]), 2.0, places=12)

    def test_monotone(self):
        for L, e, h in s.settings():
            self.assertTrue(s.is_nonincreasing(s.exact_curve(L, e, h)), (L, e, h))

    def test_chi2_close_when_weak(self):
        # far in the tail the chi-square approximation is accurate
        cur = s.exact_curve(8, 0.1, 0.5)
        chi = s.chi2_curve(8, 0.1, 0.5)
        self.assertLess(abs(cur[-1] / chi[-1] - 1.0), 0.02)

    def test_bessel_values(self):
        self.assertAlmostEqual(s.bessel_i(0, 0.0), 1.0, places=14)
        self.assertAlmostEqual(s.bessel_i(0, 1.0), 1.2660658777520082, places=12)
        self.assertAlmostEqual(s.bessel_i(1, 1.0), 0.5651591039924851, places=12)
        self.assertAlmostEqual(s.bessel_i(0, 4.0), 11.301921952136330, places=10)

    def test_chi2_heat_kernel(self):
        # the chi-square sum follows the circle heat kernel L e^{-z} I_0(z) - 1, z = 4 eps d
        c = 1.0 / (2.0 * math.log(2.0))
        for L, e in ((16, 0.01), (12, 0.03)):
            chi = s.chi2_curve(L, e, 0.0)
            for d in (5, 20, 40, 100):
                pred = c * s.heat_sum(L, e, d)
                self.assertLess(abs(chi[d - 1] / pred - 1.0), 0.03, (L, e, d))

    def test_heat_sum_half_power_window(self):
        # for 1 << z << L^2 / (2 pi) the sum is close to L / sqrt(2 pi z) - 1
        L, e, d = 64, 0.05, 100   # z = 20
        z = 4.0 * e * d
        self.assertLess(abs(s.heat_sum(L, e, d) / (L / math.sqrt(2 * math.pi * z) - 1.0) - 1.0),
                        0.02)

    def test_local_slope_of_power_law(self):
        cur = [d ** -0.5 for d in range(1, 101)]
        self.assertAlmostEqual(s.mean_slope(cur), 0.5, places=10)

    def test_crossover_and_onset(self):
        self.assertAlmostEqual(s.crossover(12, 0.01), 144.0 / (8 * math.pi ** 2 * 0.01))
        self.assertAlmostEqual(s.onset(0.01), 25.0)

    def test_part_a_gates_pass(self):
        a = s.part_a()
        self.assertTrue(a["gates"]["pass"], a["gates"])
        self.assertEqual(len(a["rows"]), 18)
        self.assertEqual(sorted(a["gates"]["A3_rows"]),
                         sorted(["L8_eps0.03_eta0.5", "L8_eps0.1_eta0.5", "L12_eps0.1_eta0.5"]))


class GradeTests(unittest.TestCase):
    def cell(self, comp, c8, y=0.0, alpha=None):
        return {"comp_strong": comp, "c8_powerlaw_best": c8, "Y_comp_best": y,
                "comp_best": comp, "S_alpha_median_when_comp_best": alpha}

    def test_mimic(self):
        g = s.grade({"a|large": self.cell(0.6, 0.0), "b|large": self.cell(0.0, 0.5),
                     "c|finch": self.cell(0.0, 0.0)})
        self.assertEqual(g["headline"], "SLIPS_MIMIC")
        self.assertFalse(g["COMP_FOOLED"])
        self.assertFalse(g["C8_FOOLED"])

    def test_exponential(self):
        g = s.grade({"a|large": self.cell(0.1, 0.1), "b|finch": self.cell(0.0, 0.05)})
        self.assertEqual(g["headline"], "SLIPS_EXPONENTIAL")

    def test_partial(self):
        g = s.grade({"a|large": self.cell(0.6, 0.0), "b|finch": self.cell(0.2, 0.0)})
        self.assertEqual(g["headline"], "SLIPS_PARTIAL")

    def test_outcomes_and_brier(self):
        rows = s.part_a()["rows"]
        cells = {}
        for L, e, h in s.settings():
            for size in ("finch", "large"):
                cells[s.setting_key(L, e, h) + "|" + size] = self.cell(0.0, 0.0, 1.0, 0.6)
        g = s.grade(cells)
        out = s.outcomes(rows, cells, g)
        self.assertEqual(sorted(out), ["P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9"])
        self.assertTrue(out["P7"])
        self.assertTrue(out["P8"])
        self.assertFalse(out["P6"])
        b = s.brier(out)
        self.assertTrue(0.0 <= b <= 1.0)

    def test_median(self):
        self.assertEqual(s.median([3, 1, 2]), 2)
        self.assertEqual(s.median([4, 1, 2, 3]), 2.5)
        self.assertIsNone(s.median([None, float("nan")]))


@unittest.skipIf(s.np is None, "numpy not installed")
class SampleTests(unittest.TestCase):
    def test_simulate_shapes_and_steps(self):
        rng = s.np.random.default_rng(1)
        seqs = s.simulate(rng, 12, 0.03, 0.0, 5, 200)
        self.assertEqual(len(seqs), 5)
        for q in seqs:
            self.assertEqual(len(q), 200)
            steps = (q[1:] - q[:-1]) % 12
            self.assertTrue(set(int(v) for v in steps) <= {0, 1, 2})
            self.assertGreater(float((steps == 1).mean()), 0.85)

    def test_simulate_noise_range(self):
        rng = s.np.random.default_rng(2)
        seqs = s.simulate(rng, 8, 0.1, 0.5, 3, 100)
        for q in seqs:
            self.assertTrue(0 <= int(q.min()) and int(q.max()) < 8)


if __name__ == "__main__":
    unittest.main()
