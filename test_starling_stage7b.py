"""Tests for stage 7B (starling bouts). Pure parts need numpy only; the parts that use the pinned
stage-4 module (bf_stage4.py + mi_decay.py, fetched by get_files7.py) and scipy run only where
those import. Apache-2.0, MV2, Munim, Inc. Made with AI agents working in MV2's name."""
import os
import tempfile
import unittest

import numpy as np

import starling_stage7b as s7b


def _mods_ok():
    try:
        s7b._mods()
        import scipy  # noqa: F401
        return True
    except Exception:  # noqa: BLE001
        return False


HAVE_BF = _mods_ok()


class TestPure(unittest.TestCase):
    def test_bout_sequences(self):
        cd = [("a", "d0", [(1, 2), (3,)]), ("a", "d1", []), ("b", "d0", [(4, 5, 6)])]
        got = [s.tolist() for s in s7b.bout_sequences(cd)]
        self.assertEqual(got, [[1, 2], [3], [4, 5, 6]])

    def test_shuffle_within_bouts(self):
        rng = np.random.default_rng(0)
        cd = [("a", "d0", [tuple(range(10)), (7, 7, 8)]), ("b", "d0", [(1,)])]
        out = s7b.shuffle_within_bouts(rng, cd)
        self.assertEqual([(b, d, len(x)) for b, d, x in out], [("a", "d0", 2), ("b", "d0", 1)])
        for (_, _, x), (_, _, y) in zip(cd, out):
            for bt, bt2 in zip(x, y):
                self.assertEqual(sorted(bt), sorted(bt2))
        self.assertNotEqual(out[0][2][0], tuple(range(10)))

    def test_composition(self):
        X = s7b.composition([(1, 1, 2), (3,), ()], [1, 2, 3])
        np.testing.assert_allclose(X, [[2 / 3, 1 / 3, 0], [0, 0, 1], [0, 0, 0]])

    def test_kmeans_two_blobs(self):
        rng = np.random.default_rng(1)
        X = np.vstack([rng.normal(0, 0.05, (30, 3)), rng.normal(5, 0.05, (20, 3))])
        lab, C, inertia = s7b.kmeans_pp(X, 2, rng)
        self.assertEqual(len(set(lab[:30].tolist())), 1)
        self.assertEqual(len(set(lab[30:].tolist())), 1)
        self.assertNotEqual(lab[0], lab[30])
        self.assertLess(inertia, 1.0)
        lab1, _, _ = s7b.kmeans_pp(X[:3], 10, rng)
        self.assertEqual(len(lab1), 3)

    def test_cluster_bouts(self):
        rng = np.random.default_rng(2)
        a = [(0, 0, 1, 0, 1, 0)] * 6
        b = [(2, 3, 3, 2, 3, 2)] * 6
        short = [(0, 1), (3,)]
        bouts = a + b + short
        lab, K = s7b.cluster_bouts(bouts, [0, 1, 2, 3], 4, rng)
        self.assertEqual(K, 4)
        self.assertEqual(len(lab), len(bouts))
        self.assertTrue(set(lab[:6].tolist()).isdisjoint(set(lab[6:12].tolist())))
        self.assertIn(int(lab[12]), set(lab[:6].tolist()))
        self.assertIn(int(lab[13]), set(lab[6:12].tolist()))
        lab2, K2 = s7b.cluster_bouts(a[:2] + short, [0, 1, 2, 3], 12, rng)
        self.assertEqual(K2, 2)
        lab3, K3 = s7b.cluster_bouts(short, [0, 1, 2, 3], 4, rng)
        self.assertEqual((K3, lab3.tolist()), (1, [0, 0]))

    def test_cell_grade(self):
        rng = np.random.default_rng(3)
        low = list(rng.normal(-5, 0.1, 40))
        g = s7b.cell_grade(False, 0.01, [False] * 40, low)
        self.assertEqual(g["grade"], "UNRESOLVED")      # the stage-7 S0 artefact is closed
        g = s7b.cell_grade(True, 0.01, [False] * 40, low)
        self.assertEqual(g["grade"], "EXCEEDS")
        self.assertAlmostEqual(g["p_upper"], 1 / 41)
        gaps = list(np.linspace(50, 150, 40))
        g = s7b.cell_grade(True, 100.0, [True] * 40, gaps)
        self.assertEqual(g["grade"], "MATCHED")
        self.assertEqual(g["n_fire"], 40)
        g = s7b.cell_grade(True, 100.0, [False] * 40, gaps)
        self.assertEqual(g["grade"], "UNRESOLVED")
        g = s7b.cell_grade(True, 500.0, [True] * 10, gaps[:10])
        self.assertEqual(g["grade"], "UNRESOLVED")      # fewer than 20 finite gaps
        g = s7b.cell_grade(True, None, [True] * 40, gaps)
        self.assertEqual(g["grade"], "UNRESOLVED")
        g = s7b.cell_grade(True, 100.0, [True] * 40, gaps[:30] + [None] * 10)
        self.assertEqual(g["n_finite_gap"], 30)

    def test_check_describe(self):
        desc = {"n_syllables": 57624, "n_bouts": 1911, "n_day_sequences": 47}
        got, fails = s7b.check_describe(desc, 159)
        self.assertEqual(fails, [])
        got, fails = s7b.check_describe(dict(desc, n_bouts=1910), 159)
        self.assertEqual(len(fails), 1)
        self.assertIn("n_bouts", fails[0])
        self.assertEqual(len(s7b.check_describe(desc, 158)[1]), 1)

    def test_days_from_json(self):
        raw = {"primary": [["a", "d1", [[1, 2], [3]]]], "kmeans": []}
        self.assertEqual(s7b.days_from_json(raw),
                         {"primary": [("a", "d1", [(1, 2), (3,)])], "kmeans": []})


def _cell(grade, real_fire=True, fire_rate=1.0):
    return {"real_fire": real_fire, "real_gap": 10.0, "fire_rate": fire_rate, "gap_p95": 5.0,
            "p_upper": 0.01, "grade": grade}


def _st(wb="EXCEEDS", bm4="EXCEEDS", bm12="EXCEEDS", t1="EXCEEDS", t1_fire=True, day_fire=True,
        wb_rate=1.0):
    real = {"fire_strong": day_fire, "gap": 10.0}
    return {"real_day": real,
            "WB": {"real": real, "null": _cell(wb, fire_rate=wb_rate)},
            "BM4": {"real": real, "null": _cell(bm4)},
            "BM12": {"real": real, "null": _cell(bm12)},
            "T7B1_primary": {"real": {"fire_strong": t1_fire, "gap": 10.0},
                             "null": _cell(t1, real_fire=t1_fire)}}


def _sc(firing=8, exc=1, within=7):
    wbm4 = ([{"real": {"fire_strong": True}, "null": {"grade": "EXCEEDS"}}] * exc
            + [{"real": {"fire_strong": True}, "null": {"grade": "MATCHED"}}] * (firing - exc)
            + [{"real": {"fire_strong": False}, "null": None}] * (12 - firing))
    wt = {"stage7_rule": "WITHIN_BOUT_EXCESS", "T7B1": {"real": {"fire_strong": True},
                                                        "null": {"grade": "MATCHED"}},
          "WB": {"fire_rate": 1.0, "grade": "MATCHED"}}
    wtype = [wt] * within + [dict(wt, stage7_rule="CROSS_BOUT_ORDER")] * (12 - within)
    return {"summary": s7b.selfcheck_summary(wbm4, wtype)}


class TestGrading(unittest.TestCase):
    def test_selfcheck_summary(self):
        s = _sc(8, 1, 7)["summary"]
        self.assertEqual((s["WBM4"]["firing"], s["WBM4"]["exceeds_in_firing"]), (8, 1))
        self.assertTrue(s["WBM4"]["informative"] and s["WBM4"]["calibrated"])
        self.assertEqual(s["WTYPE"]["stage7_within_bout_excess"], 7)
        self.assertFalse(_sc(8, 2)["summary"]["WBM4"]["calibrated"])
        s5 = _sc(5, 0)["summary"]["WBM4"]
        self.assertFalse(s5["informative"] or s5["calibrated"])

    def test_ladder(self):
        self.assertEqual(s7b.headline(_st(day_fire=False))[0], "NO_FIRE")
        self.assertEqual(s7b.headline(_st(wb="MATCHED", bm4="MATCHED"))[0],
                         "BOUT_CONTENT_SUFFICES")
        self.assertEqual(s7b.headline(_st(bm12="MATCHED")),
                         ("MATCHED_BY_BOUT_MIXTURE", ["BM12"]))
        self.assertEqual(s7b.headline(_st(t1_fire=False, t1="UNRESOLVED"))[0],
                         "NO_WITHIN_BOUT_VERDICT")
        self.assertEqual(s7b.headline(_st(t1="MATCHED"))[0], "WITHIN_BOUT_FINITE_STATE")
        self.assertEqual(s7b.headline(_st())[0], "EXCEEDS_BOUT_MIXTURE")
        self.assertEqual(s7b.headline(_st(bm4="UNRESOLVED"))[0], "UNRESOLVED")

    def test_grade_from(self):
        lr = {"loader_ok": True}
        g = s7b.grade_from(lr, _st(bm4="MATCHED", wb_rate=0.3), _sc(8, 1, 7))
        self.assertEqual(g["grade"], "MATCHED_BY_BOUT_MIXTURE")
        o = g["outcomes"]
        want = {"Q1_describe_matches": True, "Q2_WB_fire_majority": False, "Q3_WB_matched": False,
                "Q4_BM_matched": True, "Q5_T7B1_real_fires": True, "Q6_T7B1_matched": False,
                "Q7_WBM4_fire_ge6": True, "Q8_selfcheck_calibrated": True,
                "Q9_WTYPE_within_ge6": True, "Q10_headline_bout_state": True}
        self.assertEqual(o, want)
        sq = [0.1 ** 2, 0.55 ** 2, 0.3 ** 2, 0.55 ** 2, 0.45 ** 2, 0.5 ** 2, 0.3 ** 2, 0.4 ** 2,
              0.25 ** 2, 0.45 ** 2]
        self.assertAlmostEqual(g["brier"], sum(sq) / 10)
        g2 = s7b.grade_from(lr, _st(bm4="MATCHED"), _sc(8, 2, 7))
        self.assertEqual(g2["grade"], "MATCHED_BY_BOUT_MIXTURE_UNCHECKED")
        g3 = s7b.grade_from(lr, _st(t1_fire=False, t1="UNRESOLVED"), _sc(4, 0, 7))
        self.assertEqual(g3["grade"], "NO_WITHIN_BOUT_VERDICT_UNCHECKED")
        self.assertIsNone(g3["outcomes"]["Q6_T7B1_matched"])
        self.assertIsNone(g3["outcomes"]["Q8_selfcheck_calibrated"])
        self.assertEqual(s7b.grade_from(lr, _st(day_fire=False), _sc(4, 0))["grade"], "NO_FIRE")
        g4 = s7b.grade_from({"loader_ok": False}, None, None)
        self.assertEqual(g4["grade"], "LOADER_STOP")
        self.assertAlmostEqual(g4["brier"], 0.81)
        self.assertEqual(s7b.grade_from(None, None, None)["grade"], "UNRESOLVED_MISSING_OUTPUT")
        self.assertEqual(s7b.grade_from(lr, None, _sc())["grade"], "UNRESOLVED_MISSING_OUTPUT")


def _toy_days(bf, seed=5):
    rng = np.random.default_rng(seed)
    days = []
    for bi, bird in enumerate(("b1", "b2")):
        g = bf.TypedBird(rng, persist=0.5)
        for d in range(2):
            g.new_day(rng)
            bouts = [tuple(int(w) + 18 * bi for w in g.bout(rng)) for _ in range(25)]
            days.append((bird, "d%d" % d, [b for b in bouts if b]))
    return {"primary": days, "kmeans": days}


@unittest.skipUnless(HAVE_BF, "bf_stage4.py / mi_decay.py / scipy not importable here")
class TestWithStage4(unittest.TestCase):
    def test_sample_fixed_and_mixture(self):
        _, bf = s7b._mods()
        rng = np.random.default_rng(6)
        cd = bf.encode_days(_toy_days(bf)["primary"])[0]
        m = bf.KGram([(0, 1, 2), (0, 1)], 2, [0, 1, 2])
        for L in (1, 5, 40):
            out = s7b.sample_fixed(m, rng, L, {}, bf.END)
            self.assertEqual(len(out), L)
            self.assertTrue(set(out) <= {0, 1, 2})
        mix, info = s7b.fit_mixture(bf, cd, 4, rng)
        self.assertEqual(sorted(mix), ["b1", "b2"])
        self.assertTrue(all(1 <= v["K"] <= 4 for v in info.values()))
        cp = s7b.mixture_copy(rng, cd, mix, bf.END)
        self.assertEqual([(b, d, [len(x) for x in bs]) for b, d, bs in cp],
                         [(b, d, [len(x) for x in bs]) for b, d, bs in cd])
        for (b, _, bs), (_, _, real) in zip(cp, cd):
            voc = {w for x in cd if x[0] == b for bt in x[2] for w in bt}
            self.assertTrue(all(set(x) <= voc for x in bs))

    def test_synth_typed(self):
        _, bf = s7b._mods()
        design = [("a", "d0", 5), ("a", "d1", 3), ("b", "d0", 4)]
        out = s7b.synth_typed(bf, np.random.default_rng(7), design)
        self.assertEqual([(b, d, len(x)) for b, d, x in out], design)
        self.assertTrue(all(18 <= w < 36 for bt in out[2][2] for w in bt))
        g = bf.TypedBird(np.random.default_rng(8), persist=s7b.TYPE_PERSIST)
        rng = np.random.default_rng(9)
        types = []
        for _ in range(600):
            g.bout(rng)
            types.append(g.t)
        same = np.mean([a == b for a, b in zip(types, types[1:])])
        self.assertTrue(0.25 < same < 0.42)

    def test_end_to_end_small(self):
        s7, bf = s7b._mods()
        days = _toy_days(bf)
        with tempfile.TemporaryDirectory(prefix="mv2-s7b-test-") as tmp:
            res = s7b.stage7b_cells(bf, days, tmp, seed=1, n_copies=2)
            for c in ("real_day", "T7B1_primary", "WB", "BM4", "BM12", "T7B1_kmeans"):
                self.assertIn(c, res)
                self.assertTrue(os.path.exists(os.path.join(tmp, "cells7b", c + ".json")))
            self.assertEqual(res["WB"]["null"]["n"], 2)
            again = s7b.stage7b_cells(bf, days, tmp, seed=1, n_copies=2)
            self.assertEqual(again["BM4"]["null"]["n"], 2)   # resumed from the saved cell
            sc, wbm4, wtype = s7b.selfcheck_core(bf, s7, days, tmp, seed=1, n_worlds=1,
                                                 n_copies=2, n_perm=2)
            self.assertEqual((len(wbm4), len(wtype)), (1, 1))
            self.assertIn("WBM4", sc["summary"])
            s7b.dump(os.path.join(tmp, "stage7b_results.json"), res)
            s7b.dump(os.path.join(tmp, "selfcheck7b.json"), sc)
            s7b.dump(os.path.join(tmp, "load7b.json"), {"loader_ok": True})
            g = s7b.run_grade(tmp)
            self.assertIn("grade", g)
            self.assertNotEqual(g["grade"], "UNRESOLVED_MISSING_OUTPUT")


if __name__ == "__main__":
    unittest.main()
