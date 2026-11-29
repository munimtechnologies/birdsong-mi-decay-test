# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Tests for stage6d.py. Sampling helpers, decision rules and registration tests use only the
standard library (a random.Random stand-in replaces numpy's generator); the pipeline test runs
only where numpy and the pinned modules (fetched by gate6d.py) exist."""
import importlib.util
import json
import os
import random
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import stage6d as s  # noqa: E402

AMENDMENT = os.path.join(HERE, "AMENDMENT-6D-STAGE6D-SPEAKERS.md")


class FakeRng:
    def __init__(self, seed):
        self.r = random.Random(seed)

    def permutation(self, n):
        x = list(range(n))
        self.r.shuffle(x)
        return x

    def integers(self, n):
        return self.r.randrange(n)


def book(n_spk=3, n_chap=2, n_utt=10, utt_len=100):
    """cdays where every phone of utterance i of chapter c of speaker k is the code
    (k * 100 + c) * 1000 + i, so contiguity can be checked from the phones."""
    cdays = []
    for k in range(n_spk):
        for c in range(n_chap):
            code = (k * 100 + c) * 1000
            cdays.append((str(10 + k), str(c), [tuple([code + i] * utt_len) for i in range(n_utt)]))
    return cdays


def contiguous(utts):
    ids = [u[0] for u in utts]
    return all(b == a + 1 and b // 1000 == a // 1000 for a, b in zip(ids, ids[1:]))


def rows_for(arm, size, fires, n=5, gap_fire=10.0, gap_not=-1.0):
    return [{"arm": arm, "size": size, "draw": r, "fire_strong": r < fires,
             "gap": gap_fire if r < fires else gap_not} for r in range(n)]


class TestSampling(unittest.TestCase):
    def test_cut_run(self):
        u = lambda n: tuple([0] * n)  # noqa: E731
        p = s.cut_run([u(300), u(300), u(300), u(300), u(100)], 800)
        self.assertEqual([len(x) for x in p], [3, 2])  # remainder 400 is not < 400: kept
        p = s.cut_run([u(300), u(300), u(300), u(300), u(50)], 800)
        self.assertEqual([len(x) for x in p], [5])  # remainder 350 joined
        self.assertEqual(s.cut_run([], 800), [])
        self.assertEqual(len(s.cut_run([u(100)], 800)), 1)

    def test_take_from_speaker(self):
        cd = book(n_spk=1)
        idx = s.speakers_of(cd)["10"]
        for seed in range(20):
            runs, got, short = s.take_from_speaker(cd, idx, 450, FakeRng(seed))
            self.assertEqual(got, 500)
            self.assertFalse(short)
            self.assertEqual(sum(len(u) for r in runs for u in r), 500)
            self.assertTrue(all(contiguous(r) for r in runs))
            ids = [u[0] for r in runs for u in r]
            self.assertEqual(len(set(ids)), 5)
        runs, got, short = s.take_from_speaker(cd, idx, 5000, FakeRng(1))
        self.assertEqual((got, short, len(runs)), (2000, True, 2))
        runs, got, short = s.take_from_speaker(cd, idx, 2000, FakeRng(1))
        self.assertEqual((got, short), (2000, False))

    def test_balanced_sample(self):
        cd = book()
        sub, info = s.balanced_sample(cd, 1500, FakeRng(3))
        self.assertEqual(info, {"phones": 1500, "speakers": 3, "share": 500, "short": 0})
        self.assertEqual(sum(len(u) for _, _, us in sub for u in us), 1500)
        self.assertEqual({x[0] for x in sub}, {"10", "11", "12"})
        self.assertTrue(all(contiguous(us) for _, _, us in sub))
        sub, info = s.balanced_sample(cd, 1000, FakeRng(3), speakers=["12", "10"])
        self.assertEqual((info["speakers"], info["share"], info["phones"]), (2, 500, 1000))
        self.assertEqual({x[0] for x in sub}, {"10", "12"})

    def test_pieces_have_fixed_length(self):
        cd = book(n_spk=2, n_chap=2, n_utt=40, utt_len=60)
        sub, info = s.balanced_sample(cd, 4000, FakeRng(5))
        self.assertEqual(info["phones"], 4080)  # 2 speakers x 34 utterances of 60
        lens = [sum(len(u) for u in us) for _, _, us in sub]
        self.assertEqual(sum(lens), 4080)
        # a piece closes at >= 800 (at most 859 here) plus a joined remainder under 400
        self.assertTrue(all(0 < n < 1260 for n in lens))

    def test_pick_cut_shuffle_describe(self):
        cd = book(n_spk=6)
        ch = s.pick_speakers(cd, 4, FakeRng(2))
        self.assertEqual(len(set(ch)), 4)
        self.assertEqual(ch, sorted(ch, key=int))
        cut = s.cut_chapters(cd[:2], 300)
        self.assertEqual([len(us) for _s, c, us in cut if c.startswith("0.")], [3, 3, 4])
        joined = [u for _s, c, us in cut if c.startswith("0.") for u in us]
        self.assertEqual(joined, list(cd[0][2]))
        sh = s.shuffle_utterances(cd[:2], FakeRng(4))
        self.assertEqual(sorted(sh[0][2]), sorted(cd[0][2]))
        self.assertNotEqual(sh[0][2], list(cd[0][2]))
        d = s.describe_sample(cd[:2])
        self.assertEqual(d, {"phones": 2000, "sequences": 2, "speakers": 1, "mean_seq_len": 1000.0,
                             "min_seq_len": 1000})


class TestOrderAndSeeds(unittest.TestCase):
    def test_work_order(self):
        w = s.work_order()
        self.assertEqual(len(w), 50)
        self.assertEqual(len(set(w)), 50)
        self.assertEqual(w[0], ("B", 200000, 0))
        self.assertEqual(w[5], ("F", 200000, 0))
        self.assertEqual(w[10], ("B", 1000000, 0))
        self.assertEqual(w[15:18], [("R", 1000000, 0), ("C", 1000000, 0), ("U", 1000000, 0)])
        self.assertEqual(w[-1], ("F", 300000, 4))

    def test_seeds(self):
        self.assertEqual(s.seed_for("B", 1000000, 3), [20261129, 4, 2, 3])
        self.assertEqual(s.seed_for("F", 200000, 0), [20261129, 5, 1, 0])
        self.assertEqual(s.seed_for("R", 1000000, 4), [20261128, 1, 2, 4])
        self.assertEqual(s.seed_for("C", 1000000, 1), [20261129, 7, 1])
        self.assertEqual(s.seed_for("U", 1000000, 2), [20261129, 6, 2])
        with self.assertRaises(ValueError):
            s.seed_for("Z", 1, 0)


class TestRules(unittest.TestCase):
    def head(self, *groups, loader=True):
        rows = [r for g in groups for r in g]
        return s.headline6d(loader, s.cells(rows))

    def test_loader_and_incomplete(self):
        self.assertEqual(self.head(rows_for("B", 200000, 0), loader=False), "LOADER_STOP")
        self.assertEqual(self.head(rows_for("B", 200000, 0)), "INCOMPLETE")
        self.assertEqual(self.head(rows_for("B", 200000, 0), rows_for("B", 1000000, 4, n=4)),
                         "INCOMPLETE")
        self.assertEqual(self.head(rows_for("B", 200000, 4)), "INCOMPLETE")

    def test_size_drives(self):
        self.assertEqual(self.head(rows_for("B", 200000, 1), rows_for("B", 1000000, 3)),
                         s.SIZE_DRIVES)

    def test_speakers_drive(self):
        self.assertEqual(self.head(rows_for("B", 200000, 4), rows_for("F", 200000, 1)),
                         s.SPEAKERS_DRIVE)

    def test_cut_breaks(self):
        self.assertEqual(self.head(rows_for("B", 200000, 0), rows_for("B", 1000000, 1),
                                   rows_for("B", 2000000, 2), rows_for("C", 1000000, 1)),
                         s.CUT_BREAKS)

    def test_mixed(self):
        self.assertEqual(self.head(rows_for("B", 200000, 4), rows_for("F", 200000, 3),
                                   rows_for("B", 1000000, 5), rows_for("B", 2000000, 5),
                                   rows_for("C", 1000000, 5)), "MIXED")
        self.assertEqual(self.head(rows_for("B", 200000, 2), rows_for("F", 200000, 0),
                                   rows_for("B", 1000000, 2), rows_for("B", 2000000, 5),
                                   rows_for("C", 1000000, 0)), "MIXED")

    def test_secondary(self):
        c = s.cells(rows_for("U", 1000000, 0) + rows_for("C", 1000000, 4))
        self.assertEqual(s.secondary(c), {"order": "ORDER_CARRIES_TAIL", "context": "PIECES_SUFFICE"})
        c = s.cells(rows_for("U", 1000000, 3) + rows_for("C", 1000000, 2))
        self.assertEqual(s.secondary(c), {"order": "ORDER_NOT_NEEDED", "context": "CONTEXT_MIXED"})
        c = s.cells(rows_for("U", 1000000, 2, n=5) + rows_for("C", 1000000, 1, n=3))
        self.assertEqual(s.secondary(c), {"order": "ORDER_MIXED", "context": "INCOMPLETE"})

    def test_paired_and_repro(self):
        rows = [{"arm": "R", "draw": 0, "gap": 25.0}, {"arm": "U", "draw": 0, "gap": 5.0},
                {"arm": "U", "draw": 1, "gap": 3.0}, {"arm": "C", "draw": 0, "gap": None}]
        self.assertEqual(s.paired_differences(rows, "U"), {"0": -20.0})
        self.assertEqual(s.paired_differences(rows, "C"), {})
        self.assertTrue(s.repro_ok(0, 1002404, 25.942012854349286))
        self.assertTrue(s.repro_ok(3, 1001275, 11.511413089803511 * (1 + 1e-9)))
        self.assertFalse(s.repro_ok(0, 1002405, 25.942012854349286))
        self.assertFalse(s.repro_ok(1, 1003868, None))
        self.assertFalse(s.repro_ok(9, 1, 1.0))

    def test_forecasts_and_brier(self):
        rows = (rows_for("B", 200000, 0) + rows_for("B", 1000000, 4) + rows_for("B", 2000000, 5)
                + rows_for("F", 200000, 0) + rows_for("C", 1000000, 1)
                + rows_for("U", 1000000, 4)
                + [{"arm": "R", "size": 1000000, "draw": r, "fire_strong": True, "gap": 20.0,
                    "repro": True} for r in range(5)])
        c = s.cells(rows)
        head = s.headline6d(True, c)
        self.assertEqual(head, s.SIZE_DRIVES)
        out = s.forecast_outcomes(head, c, rows)
        self.assertEqual(out, {"Q1": True, "Q2": False, "Q3": False, "Q4": True, "Q5": False,
                               "Q6": True, "Q7": True, "Q8": True})
        expected = ((0.4 - 1) ** 2 + 0.08 ** 2 + 0.3 ** 2 + (0.85 - 1) ** 2 + 0.4 ** 2
                    + (0.35 - 1) ** 2 + (0.92 - 1) ** 2 + (0.8 - 1) ** 2) / 8
        self.assertAlmostEqual(s.brier(out), expected)
        inc = s.forecast_outcomes("INCOMPLETE", s.cells(rows[:5]), rows[:5])
        self.assertEqual(inc, {"Q1": None, "Q2": None, "Q3": None, "Q4": None, "Q5": None,
                               "Q6": None, "Q7": None, "Q8": None})
        self.assertIsNone(s.brier(inc))

    def test_grade_files(self):
        with tempfile.TemporaryDirectory() as d:
            g = s.grade(d)
            self.assertEqual(g["headline"], "LOADER_STOP")
            self.assertTrue(os.path.exists(os.path.join(d, s.GRADE)))
        with tempfile.TemporaryDirectory() as d:
            rows = rows_for("B", 200000, 0) + rows_for("B", 1000000, 2, n=3)
            s.dump(os.path.join(d, s.RESULTS), {"loader_ok": True, "rows": rows})
            g = s.grade(d)
            self.assertEqual(g["headline"], "INCOMPLETE")
            cell = [c for c in g["cells"] if c["size"] == 1000000][0]
            self.assertEqual((cell["fires"], cell["fires_so_far"], cell["draws"]), (None, 2, 3))
            with open(os.path.join(d, s.GRADE)) as fh:
                self.assertEqual(json.load(fh)["forecast_outcomes"]["Q8"], None)

    def test_plain_and_dump(self):
        obj = {"a": float("nan"), "b": (1, 2.5), 3: [None, True]}
        self.assertEqual(s.plain(obj), {"a": None, "b": [1, 2.5], "3": [None, True]})


class TestRegistration(unittest.TestCase):
    def setUp(self):
        if not os.path.exists(AMENDMENT):
            self.skipTest("amendment not next to the test")
        with open(AMENDMENT, encoding="utf-8") as fh:
            self.text = fh.read()

    def test_constants(self):
        for t in ("PIECE = 800", "default_rng([20261129, 4, i, r])",
                  "default_rng([20261129, 5, i, r])", "default_rng([20261128, 1, 2, r])",
                  "default_rng([20261129, 7, r])", "default_rng([20261129, 6, r])",
                  "f02fac1e93d11d7163cff4e315abc11b8032bfec", "2,000 MB", "720 minutes",
                  "N = 200,000, 500,000, 1,000,000, 2,000,000", "N = 100,000, 200,000, 300,000",
                  "30 speakers"):
            self.assertIn(t, self.text)
        self.assertEqual((s.SEED, s.SEED_6B, s.PIECE, s.N_FEW, s.REPS, s.FIRE_MIN,
                          s.MIN_AVAIL_MB, s.BUDGET_MINUTES),
                         (20261129, 20261128, 800, 30, 5, 3, 2000, 720))
        self.assertEqual(s.SIZES_B, (200000, 500000, 1000000, 2000000))
        self.assertEqual(s.SIZES_F, (100000, 200000, 300000))

    def test_forecast_rows(self):
        rows = dict(re.findall(r"\| (Q\d) \| [^|]+ \| ([0-9.]+) \|", self.text))
        self.assertEqual({q: float(p) for q, p in rows.items()}, dict(s.FORECASTS))

    def test_expected_values_listed(self):
        for r, e in s.D1_EXPECTED.items():
            self.assertIn("%d: %d, %r" % (r, e["phones"], e["gap"]), self.text)


def _have_pipeline():
    if importlib.util.find_spec("numpy") is None or importlib.util.find_spec("scipy") is None:
        return False
    return all(os.path.exists(os.path.join(HERE, f)) for f in
               ("stage6b.py", "speech_stage6.py", "bf_stage4.py", "mi_decay.py"))


@unittest.skipUnless(_have_pipeline(), "numpy/scipy or pinned modules missing")
class TestPipeline(unittest.TestCase):
    def test_selftest_plumbing(self):
        out = s.selftest()
        self.assertEqual((out["B"]["speakers"], out["B"]["phones"]), (6, 6120))
        self.assertEqual((out["F"]["speakers"], out["F"]["phones"]), (3, 3060))
        self.assertEqual((out["C"]["phones"], out["C"]["sequences"]), (7200, 8))
        self.assertEqual((out["U"]["phones"], out["U"]["sequences"]), (7200, 4))


if __name__ == "__main__":
    unittest.main()
