# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Checks the 2026-12-02 erratum to THEORY-2C-SLIPS-HEAT-KERNEL.md with the standard library only.

The first version of the theory note labelled its numeric table "exact MI", but the values were the
weak-dependence (quadratic) form, equation (4). This test recomputes, for L = 12, eps = 0.01,
eta = 0.5:
  * the exact MI, log2 L - H(Q_d), from the offset law P_d built by circular convolution of the
    step law (equations 2-3), and
  * the weak-dependence form K * sum_{j != 0} |phi_j|^(2d) (equation 4),
and checks both against the values printed in the note.

Run: python -m unittest -v test_theory_2c_erratum
"""
import math
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
NOTE = os.path.join(HERE, "THEORY-2C-SLIPS-HEAT-KERNEL.md")
L, EPS, ETA = 12, 0.01, 0.5
D_ROWS = (5, 10, 20, 30, 50, 100)

# values printed in the erratum table (hand-computed before any code ran)
EXACT = {5: 0.2601, 10: 0.2226, 20: 0.1718, 30: 0.1396, 50: 0.1021, 100: 0.0617}
WEAK = {5: 0.40111, 10: 0.33050, 20: 0.23667, 30: 0.18052, 50: 0.12097, 100: 0.06665}
RATIO = {5: 0.648, 10: 0.674, 20: 0.726, 30: 0.773, 50: 0.844, 100: 0.926}
SLOPE_EXACT = {(5, 10): 0.22, (10, 20): 0.37, (20, 30): 0.51, (30, 50): 0.61, (50, 100): 0.73}
SLOPE_10_50_EXACT = 0.48


def offset_law(d):
    k = [0.0] * L
    k[0] += EPS
    k[1] += 1.0 - 2.0 * EPS
    k[2] += EPS
    p = [0.0] * L
    p[0] = 1.0
    for _ in range(d):
        out = [0.0] * L
        for i, pi in enumerate(p):
            if pi:
                for j, kj in enumerate(k):
                    out[(i + j) % L] += pi * kj
        p = out
    return p


def exact_mi(d):
    q = (1.0 - ETA) ** 2
    Q = [q * v + (1.0 - q) / L for v in offset_law(d)]
    return sum(v * math.log(L * v) for v in Q if v > 0) / math.log(2.0)


def weak_mi(d):
    K = (1.0 - ETA) ** 4 / (2.0 * math.log(2.0))
    s = sum(abs(1.0 - 2.0 * EPS * (1.0 - math.cos(2.0 * math.pi * j / L))) ** (2 * d)
            for j in range(1, L))
    return K * s


def slope(f, a, b):
    return -(math.log(f(b)) - math.log(f(a))) / (math.log(b) - math.log(a))


class TestErratum(unittest.TestCase):
    def test_exact_values(self):
        for d in D_ROWS:
            self.assertAlmostEqual(exact_mi(d), EXACT[d], delta=3e-4, msg="d=%d" % d)

    def test_weak_values_are_the_original_column(self):
        for d in D_ROWS:
            self.assertAlmostEqual(weak_mi(d), WEAK[d], delta=5e-5, msg="d=%d" % d)

    def test_ratio(self):
        for d in D_ROWS:
            self.assertAlmostEqual(exact_mi(d) / weak_mi(d), RATIO[d], delta=4e-3, msg="d=%d" % d)

    def test_exact_below_weak(self):
        for d in D_ROWS:
            self.assertLess(exact_mi(d), weak_mi(d))

    def test_slopes(self):
        for (a, b), want in SLOPE_EXACT.items():
            self.assertAlmostEqual(slope(exact_mi, a, b), want, delta=0.01, msg="%d-%d" % (a, b))
        self.assertAlmostEqual(slope(exact_mi, 10, 50), SLOPE_10_50_EXACT, delta=0.01)

    def test_probabilities(self):
        for d in D_ROWS:
            p = offset_law(d)
            self.assertAlmostEqual(sum(p), 1.0, places=12)
            self.assertTrue(min(p) >= 0.0)

    def test_note_prints_the_values(self):
        with open(NOTE, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("## Erratum (2026-12-02)", text)
        part = text.split("## Erratum (2026-12-02)", 1)[1]
        for d in D_ROWS:
            row = "| %d | %.5f | %.4f | %.3f |" % (d, WEAK[d], EXACT[d], RATIO[d])
            self.assertIn(row, part, msg=row)


if __name__ == "__main__":
    unittest.main()
