# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Unit tests for theory12.py (THEORY-12). Expected values derived by hand in
THEORY-12-THEME-SWITCHING.md: disjoint themes give chi2 = k - 1 and MI(r = 1) = log2 k;
identical themes give zero; the exact mixture MI approaches r^2 chi2 / (2 ln 2) for small r."""
import math
import unittest

import numpy as np

import theory12 as th

P3 = (0.7, 0.2, 0.1)


def disjoint_themes(k=3, m=3):
    themes = []
    for t in range(k):
        types = np.arange(t * m, (t + 1) * m)
        rows = [np.array([(i + 1) % m, (i + 2) % m, i % m]) for i in range(m)]
        rows.append(np.array([0, 1, 2]))
        themes.append((types, rows))
    return themes


class TheoryTests(unittest.TestCase):
    def test_theme_matrix_rows(self):
        T, entry = th.theme_matrix(*disjoint_themes()[0], P3)
        self.assertTrue(np.allclose(T.sum(axis=1), 1.0))
        self.assertAlmostEqual(float(entry.sum()), 1.0, places=12)
        self.assertAlmostEqual(float(entry[0]), 0.7, places=12)

    def test_occupancy(self):
        T, entry = th.theme_matrix(*disjoint_themes()[0], P3)
        occ = th.occupancy(T, entry, 0.9)
        self.assertAlmostEqual(float(occ.sum()), 1.0, places=12)
        self.assertTrue(np.all(occ >= 0))
        self.assertTrue(np.allclose(th.occupancy(T, entry, 1e-12), entry))

    def test_disjoint_chi2_is_k_minus_1(self):
        k = 3
        M = th.theme_mus(disjoint_themes(k), 3 * k, 0.02, 0.005, P3)
        r = th.theory(M, 0.02, 0.005, [1, 10, 50])
        self.assertAlmostEqual(r["chi2"], k - 1.0, places=9)
        self.assertAlmostEqual(r["chi2_gram"], k - 1.0, places=9)
        self.assertAlmostEqual(r["I_r1"], math.log2(k), places=9)
        self.assertAlmostEqual(r["rho"], 1 - 0.02 * 1.5, places=12)

    def test_identical_themes_zero(self):
        one = disjoint_themes(1)[0]
        M = th.theme_mus([one, one, one], 3, 0.02, 0.005, P3)
        r = th.theory(M, 0.02, 0.005, [1, 5])
        self.assertAlmostEqual(r["chi2"], 0.0, places=12)
        self.assertTrue(all(abs(v) < 1e-12 for v in r["pred"]))

    def test_small_r_limit(self):
        M = th.theme_mus(disjoint_themes(3), 9, 0.3, 0.0, P3)
        r = th.theory(M, 0.3, 0.0, [10])
        self.assertLess(r["lam"] ** 10, 0.01)
        self.assertAlmostEqual(r["pred"][0] / r["pred_small_r"][0], 1.0, delta=0.05)

    def test_mi_plugin_deterministic_cycle(self):
        x = np.tile(np.arange(3), 3000)
        self.assertAlmostEqual(th.mi_plugin(x, 1, 3), math.log2(3), places=6)
        self.assertAlmostEqual(th.mi_plugin(x, 3, 3), math.log2(3), places=6)

    def test_log_slope_exponential(self):
        d = list(range(1, 101))
        y = [math.exp(-0.1 * v) for v in d]
        lags = th.window_lags(d, y, floor=0.0)
        self.assertEqual(lags, list(range(20, 61)))
        self.assertAlmostEqual(th.log_slope(d, y, lags), 0.1, places=9)
        self.assertIsNone(th.log_slope(d, y, lags[:3]))

    def test_s5_birds_match_registered_world(self):
        t12 = th.load_t12()
        orig = t12.ThemeThrasher
        a = th.s5_birds(t12, th.SEED, 0)
        b = th.s5_birds(t12, th.SEED, 0)
        self.assertIs(t12.ThemeThrasher, orig)
        self.assertEqual(len(a), t12.S5_BIRDS)
        self.assertAlmostEqual(a[0].switch, 1.0 / 25)
        self.assertTrue(np.array_equal(a[3].syms, b[3].syms))
        c = th.s5_birds(t12, th.SEED, 11)
        self.assertAlmostEqual(c[0].switch, 1.0 / 100)

    def test_real_bird_theory_runs(self):
        t12 = th.load_t12()
        bird = th.s5_birds(t12, th.SEED, 4)[0]
        M = th.theme_mus(bird.themes, len(bird.syms), bird.switch, bird.p_end, t12.P3)
        self.assertEqual(M.shape, (6, 60))
        self.assertTrue(np.allclose(M.sum(axis=1), 1.0))
        r = th.theory(M, bird.switch, bird.p_end, list(range(1, 101)))
        self.assertAlmostEqual(r["chi2"], r["chi2_gram"], places=8)
        self.assertGreater(r["chi2"], 0.0)
        self.assertLess(r["chi2"], 5.0 + 1e-9)
        self.assertTrue(all(a >= b - 1e-12 for a, b in zip(r["pred"], r["pred"][1:])))


if __name__ == "__main__":
    unittest.main()
