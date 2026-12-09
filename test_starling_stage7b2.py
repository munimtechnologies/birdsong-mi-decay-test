"""Tests for stage 7B-2 (stage-7 labels + label stability). Pure parts need numpy only; the parts
that use the pinned stage-4 module (bf_stage4.py + mi_decay.py, fetched by get_files7.py) and scipy
run only where those import. Apache-2.0, MV2, Munim, Inc. Made with AI agents working in MV2's
name."""
import json
import os
import tempfile
import unittest

import numpy as np

import starling_stage7b as s7b
import starling_stage7b2 as s7b2


def _mods_ok():
    try:
        s7b._mods()
        import scipy  # noqa: F401
        return True
    except Exception:  # noqa: BLE001
        return False


HAVE_BF = _mods_ok()


class TestAgreement(unittest.TestCase):
    def test_ari_known_values(self):
        self.assertAlmostEqual(s7b2.ari([0, 0, 1, 1], [0, 0, 1, 2]), 4.0 / 7.0)
        self.assertAlmostEqual(s7b2.ari([0, 0, 1, 1, 2], [5, 5, 9, 9, -1]), 1.0)
        self.assertAlmostEqual(s7b2.ari([0, 0, 0, 0], [0, 0, 0, 0]), 1.0)
        self.assertAlmostEqual(s7b2.ari([0, 0, 1, 1], [0, 1, 0, 1]), -0.5)
        with self.assertRaises(ValueError):
            s7b2.ari([0, 1], [0])

    def test_ari_random_near_zero(self):
        rng = np.random.default_rng(11)
        a = rng.integers(0, 10, 5000)
        b = rng.integers(0, 10, 5000)
        self.assertLess(abs(s7b2.ari(a, b)), 0.02)

    def test_purity(self):
        self.assertAlmostEqual(s7b2.purity([0, 0, 0, 1], [3, 3, 4, 4]), 0.75)
        self.assertAlmostEqual(s7b2.purity([3, 3, 4, 4], [0, 0, 0, 1]), 0.75)
        self.assertIsNone(s7b2.purity([], []))

    def test_bird_labels_and_stability(self):
        a = {"primary": [("x", "d1", [(1, 2), (3,)]), ("y", "d1", [(5, 5, 6)]),
                         ("x", "d2", [(1,)])],
             "kmeans": [("x", "d1", [(0, 0), (1,)]), ("y", "d1", [(2, 2, 2)]),
                        ("x", "d2", [(0,)])]}
        self.assertEqual(s7b2.bird_labels(a["primary"]), {"x": [1, 2, 3, 1], "y": [5, 5, 6]})
        perm = {"primary": [("x", "d1", [(7, 8), (9,)]), ("y", "d1", [(0, 0, 4)]),
                            ("x", "d2", [(7,)])],
                "kmeans": [("x", "d1", [(0, 1), (1,)]), ("y", "d1", [(2, 2)]),
                           ("x", "d2", [(0,)])]}
        st = s7b2.stability(a, perm)
        self.assertEqual(st["primary"]["n_aligned"], 2)
        self.assertAlmostEqual(st["primary"]["ari_median"], 1.0)
        self.assertEqual(st["primary"]["birds"]["x"]["labels_a"], 3)
        self.assertFalse(st["kmeans"]["birds"]["y"]["aligned"])     # 3 vs 2 syllables
        self.assertIsNone(st["kmeans"]["birds"]["y"]["ari"])
        self.assertEqual(st["kmeans"]["n_aligned"], 1)
        self.assertLess(st["kmeans"]["birds"]["x"]["ari"], 1.0)

    def test_grade_extras(self):
        lr = {"loader_ok": True, "label_stability": {"primary": {"ari_median": 0.7},
                                                     "kmeans": {"ari_median": 0.95}}}
        g = s7b2.grade_extras(lr, {"real_day": {"fire_strong": True, "gap": 50.0}})
        self.assertEqual(g["outcomes"], {"L1_gate_passes": True,
                                         "L2_primary_ari_median_ge_080": False,
                                         "L3_kmeans_ari_median_ge_090": True,
                                         "L4_relabelled_day_curve_fires": True})
        want = (0.03 ** 2 + 0.45 ** 2 + 0.5 ** 2 + 0.15 ** 2) / 4
        self.assertAlmostEqual(g["brier"], want)
        g0 = s7b2.grade_extras({"loader_ok": False}, None)
        self.assertEqual(g0["n_graded"], 1)
        self.assertAlmostEqual(g0["brier"], 0.97 ** 2)
        self.assertIsNone(s7b2.grade_extras(None, None)["brier"])

    def test_package_versions(self):
        v = s7b2.package_versions(("numpy", "no-such-package-mv2"))
        self.assertIn("python", v)
        self.assertIsNotNone(v["numpy"])
        self.assertIsNone(v["no-such-package-mv2"])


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
    def test_load_s7_relabel_and_registered_steps(self):
        s7, bf = s7b._mods()
        days = _toy_days(bf)
        # the "recomputed" labelling: the same partition under renamed labels
        ren = {arm: [(b, d, [tuple(w + 100 for w in bt) for bt in bouts]) for b, d, bouts in v]
               for arm, v in days.items()}
        with tempfile.TemporaryDirectory(prefix="mv2-s7b2-test-") as tmp:
            data = os.path.join(tmp, "data")
            out = os.path.join(tmp, "out")
            root = s7.root_of(data)
            os.makedirs(root)
            s7b.dump(os.path.join(root, "days7.json"), days)
            relabel = os.path.join(tmp, "days7b_recomputed.json")
            s7b.dump(relabel, ren)
            cp, n_sym = bf.encode_days(days["primary"])
            desc = bf.describe(cp)
            want = {"n_syllables": desc["n_syllables"], "n_bouts": desc["n_bouts"],
                    "n_day_sequences": desc["n_day_sequences"], "n_symbols": n_sym}
            rep = s7b2.run_load_s7(data, out, relabel, want=want)
            self.assertTrue(rep["loader_ok"])
            self.assertAlmostEqual(rep["label_stability"]["primary"]["ari_median"], 1.0)
            self.assertEqual(rep["label_stability"]["primary"]["n_aligned"], 2)
            self.assertEqual(s7b._ready(out), s7b.days_from_json(json.loads(json.dumps(
                s7b.jsonable(days)))))
            bad = dict(want, n_symbols=n_sym + 3)
            self.assertFalse(s7b2.run_load_s7(data, os.path.join(tmp, "o2"), None, bad)["loader_ok"])
            self.assertFalse(s7b2.run_load_s7(os.path.join(tmp, "nodata"), os.path.join(tmp, "o3"),
                                              None, want)["loader_ok"])
            rc = s7b2.run_relabel_curve(out, relabel, seed=1)
            self.assertIn("fire_strong", rc["real_day"])
            self.assertEqual(rc["n_symbols"], n_sym)
            self.assertIn("missing", s7b2.run_relabel_curve(os.path.join(tmp, "o4"),
                                                            os.path.join(tmp, "none.json")))
            res = s7b.stage7b_cells(bf, s7b._ready(out), out, seed=1, n_copies=2)
            self.assertIn("BM12", res)
            g = s7b2.run_grade_extras(out)
            self.assertTrue(g["outcomes"]["L1_gate_passes"])
            self.assertTrue(g["outcomes"]["L2_primary_ari_median_ge_080"])
            self.assertTrue(os.path.exists(os.path.join(out, "grade7b2_extras.json")))


if __name__ == "__main__":
    unittest.main()
