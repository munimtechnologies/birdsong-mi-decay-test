# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Unit tests for stage 12B. The Proposition-1 test needs mi_decay.py (put next to this file by
gate_s12.py in the job); it is skipped if that module is not importable."""
import unittest

import numpy as np

import stage12b as sb

try:
    import mi_decay
except ImportError:  # pragma: no cover
    mi_decay = None


def toy_cdays(seed=0, months=6, tracks=5, length=200):
    """Every month holds the same five track types (symbols {0,1}, {2,3}, ..., {8,9}) in a random
    order; inside a track, phrases are i.i.d. So all information is between-track composition."""
    rng = np.random.default_rng(seed)
    out = []
    for m in range(months):
        order = rng.permutation(tracks)
        bouts = []
        for j in order:
            bouts.append(tuple(int(2 * j + x) for x in rng.integers(0, 2, size=length)))
        out.append(("bird%d" % (m % 3), "2012-%02d" % (m + 1), bouts))
    return out


class TestUnits(unittest.TestCase):
    def test_track_units(self):
        cd = [("b1", "2012-04", [(1, 2, 3), (4, 5)]), ("b2", "2013-05", [(6,), ()])]
        tu = sb.track_units(cd)
        self.assertEqual(len(tu), 3)
        self.assertTrue(all(len(x[2]) == 1 for x in tu))
        self.assertEqual([x[2][0] for x in tu], [(1, 2, 3), (4, 5), (6,)])
        self.assertEqual(len({(x[0], x[1]) for x in tu}), 3)
        self.assertEqual(sb.track_lengths(cd), [0, 1, 2, 3])

    def test_shuffle_keeps_tracks(self):
        cd = toy_cdays(seed=3)
        sh = sb.shuffle_within_tracks(np.random.default_rng(1), cd)
        self.assertEqual(len(sh), len(cd))
        changed = 0
        for (b, s, bouts), (b2, s2, bouts2) in zip(cd, sh):
            self.assertEqual((b, s), (b2, s2))
            self.assertEqual(len(bouts), len(bouts2))
            for t, t2 in zip(bouts, bouts2):
                self.assertEqual(sorted(t), sorted(t2))
                changed += int(tuple(t) != tuple(t2))
        self.assertGreater(changed, 0)


class TestHelpers(unittest.TestCase):
    def test_tail_mean(self):
        sig = np.arange(1, 101, dtype=float)
        self.assertAlmostEqual(sb.tail_mean(sig), 75.0)
        sig[60] = np.nan
        self.assertTrue(np.isfinite(sb.tail_mean(sig)))

    def test_p_upper(self):
        self.assertAlmostEqual(sb.p_upper(10.0, [1.0, 2.0, None, 11.0]), 2.0 / 5.0)
        self.assertIsNone(sb.p_upper(None, [1.0]))

    def test_summarize(self):
        s = sb.summarize(5.0, [True, False, True, True], [1.0, None, 6.0, 2.0])
        self.assertAlmostEqual(s["fire_rate"], 0.75)
        self.assertEqual(s["n_finite_gap"], 3)
        self.assertAlmostEqual(s["gap_median"], 2.0)
        self.assertAlmostEqual(s["p_upper"], 2.0 / 5.0)


class TestGrade(unittest.TestCase):
    def res(self, k1, b1, b2):
        return {"K1": {"fire_rate": k1}, "B1": {"fire_strong": b1}, "B2": {"fire_rate": b2}}

    def test_ladder(self):
        self.assertEqual(sb.grade12b({}), "UNRESOLVED_MISSING_OUTPUT")
        self.assertEqual(sb.grade12b(self.res(0.2, True, 0.9)), "UNRESOLVED_TRACK_UNIT_UNCALIBRATED")
        self.assertEqual(sb.grade12b(self.res(0.125, True, 0.5)), "COMPOSITION_AND_WITHIN_TRACK")
        self.assertEqual(sb.grade12b(self.res(0.0, False, 0.9)), "COMPOSITION_ONLY")
        self.assertEqual(sb.grade12b(self.res(0.0, True, 0.49)), "WITHIN_TRACK_ORDER")
        self.assertEqual(sb.grade12b(self.res(0.0, False, 0.0)), "NEITHER_ALONE")

    def test_outcomes_and_brier(self):
        res = {"R0": {"gap": 200.0}, "B1": {"fire_strong": True, "gap": 50.0},
               "B2": {"fire_rate": 0.6, "gap_median": 120.0}, "K1": {"fire_rate": 0.05},
               "B3": {"grade": "EXCEEDS_FINITE_STATE"}, "tail_share": 0.4}
        o = sb.outcomes(res)
        self.assertEqual(o, {"F1_B1_fires": True, "F2_B2_fire_rate_ge_half": True,
                             "F3_K1_passes": True, "F4_B2_median_gap_ge_half_real": True,
                             "F5_B3_exceeds": True, "F6_track_gap_below_month_gap": True,
                             "F7_tail_share_ge_half": False})
        rows, b = sb.brier(o)
        want = ((1 - .65) ** 2 + (1 - .5) ** 2 + (1 - .8) ** 2 + (1 - .35) ** 2 + (1 - .45) ** 2
                + (1 - .85) ** 2 + .5 ** 2) / 7
        self.assertAlmostEqual(b, want)
        self.assertEqual(len(rows), 7)


@unittest.skipIf(mi_decay is None, "mi_decay.py not present")
class TestProposition1(unittest.TestCase):
    """Track-level composition is visible with month units and invisible with track units."""

    def test_units(self):
        cd = toy_cdays(seed=7)
        month = [np.asarray([w for t in bouts for w in t], dtype=np.int64) for _, _, bouts in cd]
        track = [np.asarray(t, dtype=np.int64) for _, _, bouts in sb.track_units(cd) for t in bouts]
        mi, base = mi_decay.mi_curve(month, np.random.default_rng(11))
        sig_month = mi - base
        self.assertGreater(float(sig_month[0]), 1.0)
        self.assertGreater(float(np.mean(sig_month[:20])), 0.5)
        means = []
        for r in range(4):
            mi, base = mi_decay.mi_curve(track, np.random.default_rng(100 + r))
            means.append(float(np.mean(mi - base)))
        self.assertLess(abs(float(np.mean(means))), 0.05)


if __name__ == "__main__":
    unittest.main()
