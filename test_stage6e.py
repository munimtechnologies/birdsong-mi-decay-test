# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Tests for stage6e.py. Word assignment, shuffles, decision rules and registration tests use only
the standard library (a random.Random stand-in replaces numpy's generator); the pipeline test runs
only where numpy and the pinned modules (fetched by gate6e.py) exist."""
import importlib.util
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import stage6e as s  # noqa: E402

AMENDMENT = os.path.join(HERE, "AMENDMENT-6E-STAGE6E-WORD-ORDER.md")
SIL = {"", "sil", "sp", "spn"}


def norm(label):
    """Stand-in for the pinned normalize_phone: silence -> None, stress digits dropped."""
    x = (label or "").strip()
    if x.lower() in SIL:
        return None
    return x.rstrip("0123456789").upper() or None


class FakeRng:
    def __init__(self, seed):
        self.r = random.Random(seed)

    def permutation(self, n):
        x = list(range(n))
        self.r.shuffle(x)
        return x


def wbook(n_spk=2, n_chap=2, n_utt=6, n_words=7):
    """Word-split chapters; phone k of word j of utterance i of chapter c of speaker p is the
    unique code (((p * 10 + c) * 100 + i) * 100 + j) * 10 + k, word lengths 1..4."""
    out = []
    for p in range(n_spk):
        for c in range(n_chap):
            utts = []
            for i in range(n_utt):
                ws = []
                for j in range(n_words):
                    ln = 1 + (i + j) % 4
                    ws.append(tuple((((p * 10 + c) * 100 + i) * 100 + j) * 10 + k for k in range(ln)))
                utts.append(tuple(ws))
            out.append((str(100 + p), str(c), utts))
    return out


def contiguous(seq, word):
    """True if `word` occurs as one contiguous run in seq (codes are unique)."""
    i = seq.index(word[0])
    return tuple(seq[i:i + len(word)]) == tuple(word)


def rows_for(r_fires, wu_fires, wc_fires, pu_fires=0, repro=5, drop=None):
    rows = []
    for d in s.DRAWS:
        for arm, nf in (("R", r_fires), ("WU", wu_fires), ("WC", wc_fires), ("PU", pu_fires)):
            if drop == (arm, d):
                continue
            row = {"arm": arm, "draw": d, "fire_strong": d < nf,
                   "gap": {"R": 20.0, "WU": 10.0, "WC": 5.0, "PU": 8.0}[arm] + d}
            if arm == "R":
                row["repro"] = d < repro
            rows.append(row)
    return rows


class TestOrderAndSeeds(unittest.TestCase):
    def test_work_order(self):
        wo = s.work_order()
        self.assertEqual(len(wo), 20)
        self.assertEqual(wo[:4], [("R", 0), ("WU", 0), ("WC", 0), ("PU", 0)])
        self.assertEqual(wo[-1], ("PU", 4))
        for i in range(0, 20, 4):
            self.assertEqual(wo[i][0], "R")

    def test_seeds(self):
        self.assertEqual(s.seed_for("R", 3), [20261128, 1, 2, 3])
        self.assertEqual(s.seed_for("WU", 0), [20261130, 8, 0])
        self.assertEqual(s.seed_for("WC", 4), [20261130, 9, 4])
        self.assertEqual(s.seed_for("PU", 2), [20261130, 10, 2])
        self.assertEqual(sorted(s.SHUFFLES), ["PU", "WC", "WU"])

    def test_expected_6b(self):
        self.assertEqual(sum(1 for v in s.D1_EXPECTED.values() if v["fire"]), 4)
        self.assertEqual(s.SIZE, 1000000)


class TestWords(unittest.TestCase):
    def test_word_tier(self):
        self.assertEqual(s.word_tier({"phones": [], "words": []}), "words")
        self.assertEqual(s.word_tier({"1272 - phones": [], "1272 - words": []}), "1272 - words")
        self.assertIsNone(s.word_tier({"phones": []}))

    def test_assign_basic(self):
        phones = [(0.9, 1.0, "S"), (0.0, 0.1, "sil"), (0.1, 0.2, "HH"), (0.2, 0.3, "AH0"),
                  (0.3, 0.4, "L"), (0.4, 0.5, "OW1"), (0.5, 0.6, "sp"), (0.6, 0.7, "W"),
                  (0.7, 0.8, "ER1"), (0.8, 0.9, "K")]
        words = [(0.0, 0.1, ""), (0.1, 0.5, "hello"), (0.5, 0.6, ""), (0.6, 0.9, "work"),
                 (0.9, 1.0, "")]
        ph, lens, nw = s.assign_words(phones, words, norm)
        self.assertEqual(ph, ["HH", "AH", "L", "OW", "W", "ER", "K", "S"])
        self.assertEqual(lens, [4, 3, 1])
        self.assertEqual(nw, 1)

    def test_same_phones_as_loader(self):
        phones = [(0.3, 0.4, "B"), (0.0, 0.1, "spn"), (0.1, 0.2, "A1"), (0.2, 0.3, "sil")]
        ph, lens, _ = s.assign_words(phones, [(0.0, 0.4, "x")], norm)
        ref = [norm(l) for _, _, l in sorted(phones, key=lambda x: (x[0], x[1]))]
        self.assertEqual(ph, [x for x in ref if x is not None])
        self.assertEqual(sum(lens), len(ph))
        self.assertEqual(lens, [2])

    def test_adjacent_same_word(self):
        phones = [(0.0, 0.1, "DH"), (0.1, 0.2, "AH0"), (0.2, 0.3, "DH"), (0.3, 0.4, "AH0")]
        words = [(0.0, 0.2, "the"), (0.2, 0.4, "the")]
        self.assertEqual(s.assign_words(phones, words, norm)[1], [2, 2])

    def test_no_word_tier(self):
        phones = [(0.0, 0.1, "A"), (0.1, 0.2, "B"), (0.2, 0.3, "C")]
        ph, lens, nw = s.assign_words(phones, [], norm)
        self.assertEqual((ph, lens, nw), (["A", "B", "C"], [1, 1, 1], 3))

    def test_unk_word_with_spoken_noise(self):
        phones = [(0.0, 0.1, "spn"), (0.1, 0.2, "K"), (0.2, 0.3, "AE1"), (0.3, 0.4, "T")]
        words = [(0.0, 0.1, "<unk>"), (0.1, 0.4, "cat")]
        self.assertEqual(s.assign_words(phones, words, norm)[1:], ([3], 0))

    def test_split_words(self):
        self.assertEqual(s.split_words((1, 2, 3, 4), [1, 3]), ((1,), (2, 3, 4)))
        with self.assertRaises(ValueError):
            s.split_words((1, 2, 3), [1, 1])
        with self.assertRaises(ValueError):
            s.split_words((1, 2), [2, 0])

    def test_group_words_sorted_like_group_cdays(self):
        rows = [("20", "5", 2, (1, 2, 3), (1, 2)), ("3", "7", 0, (4,), (1,)),
                ("20", "5", 0, (5, 6), (2,)), ("3", "10", 1, (7, 8), (1, 1)),
                ("3", "7", 1, (), ())]
        w = s.group_words(rows)
        self.assertEqual([(x[0], x[1]) for x in w], [("3", "7"), ("3", "10"), ("20", "5")])
        self.assertEqual(s.flatten(w[2]), ("20", "5", [(5, 6), (1, 2, 3)]))
        self.assertEqual(w[2][2][1], ((1,), (2, 3)))
        self.assertEqual(len(w[0][2]), 1)

    def test_word_stats(self):
        st = s.word_stats(wbook(1, 1, 2, 4))
        self.assertEqual(st["words"], 8)
        self.assertEqual(st["phones"], 1 + 2 + 3 + 4 + 2 + 3 + 4 + 1)


class TestShuffles(unittest.TestCase):
    def test_wu_keeps_utterances_and_words(self):
        book = wbook()
        rng = FakeRng(1)
        moved = 0
        for ch in book:
            out = s.shuffle_in_utterances(ch, rng)
            flat = s.flatten(ch)
            self.assertEqual(out[:2], ch[:2])
            self.assertEqual(len(out[2]), len(ch[2]))
            for u_out, u_in, ws in zip(out[2], flat[2], ch[2]):
                self.assertEqual(sorted(u_out), sorted(u_in))
                for w in ws:
                    self.assertTrue(contiguous(list(u_out), w))
                moved += int(tuple(u_out) != tuple(u_in))
        self.assertGreater(moved, 0)

    def test_wc_keeps_chapter_bag(self):
        rng = FakeRng(2)
        for ch in wbook():
            out = s.shuffle_in_chapter(ch, rng)
            self.assertEqual(len(out[2]), 1)
            seq = list(out[2][0])
            self.assertEqual(sorted(seq), sorted(x for u in s.flatten(ch)[2] for x in u))
            for ws in ch[2]:
                for w in ws:
                    self.assertTrue(contiguous(seq, w))
            first_utt = [x for w in ch[2][0] for x in w]
            self.assertNotEqual(seq[:len(first_utt)], first_utt)

    def test_pu_keeps_utterance_phone_bags(self):
        rng = FakeRng(4)
        broken = 0
        for ch in wbook():
            out = s.shuffle_phones_in_utterances(ch, rng)
            flat = s.flatten(ch)
            self.assertEqual(out[:2], ch[:2])
            self.assertEqual(len(out[2]), len(flat[2]))
            for u_out, u_in, ws in zip(out[2], flat[2], ch[2]):
                self.assertEqual(sorted(u_out), sorted(u_in))
                broken += sum(1 for w in ws if len(w) > 1 and not contiguous(list(u_out), w))
        self.assertGreater(broken, 0)

    def test_same_phone_count_all_arms(self):
        book = wbook()
        rng = FakeRng(3)
        n = lambda sub: sum(len(u) for _, _, us in sub for u in us)  # noqa: E731
        ref = n([s.flatten(c) for c in book])
        for arm, fn in s.SHUFFLES.items():
            self.assertEqual(ref, n([fn(c, rng) for c in book]), arm)


class TestGates(unittest.TestCase):
    def test_word_gate(self):
        self.assertEqual(s.word_gate(True, 1000, 10, 10000, 200, 3.5), [])
        self.assertEqual(len(s.word_gate(False, 1000, 0, 10000, 0, 3.5)), 1)
        self.assertEqual(len(s.word_gate(True, 1000, 11, 10000, 0, 3.5)), 1)
        self.assertEqual(len(s.word_gate(True, 1000, 0, 10000, 201, 3.5)), 1)
        self.assertEqual(len(s.word_gate(True, 1000, 0, 10000, 0, 1.2)), 1)
        self.assertEqual(len(s.word_gate(True, 1000, 0, 10000, 0, None)), 1)

    def test_repro(self):
        self.assertTrue(s.repro_ok(0, 1002404, 25.942012854349286))
        self.assertFalse(s.repro_ok(0, 1002405, 25.942012854349286))
        self.assertFalse(s.repro_ok(3, 1001275, 11.6))
        self.assertFalse(s.repro_ok(1, 1003868, None))
        self.assertFalse(s.repro_ok(1, 1003868, float("nan")))
        self.assertFalse(s.repro_ok(9, 1, 1.0))


class TestDecision(unittest.TestCase):
    def head(self, rows, loader=True):
        return s.headline6e(loader, s.cells(rows), s.n_repro(rows))

    def test_headlines(self):
        self.assertEqual(self.head(rows_for(4, 3, 0)), s.NOT_NEEDED)
        self.assertEqual(self.head(rows_for(4, 5, 5)), s.NOT_NEEDED)
        self.assertEqual(self.head(rows_for(4, 1, 0)), s.NEEDED)
        self.assertEqual(self.head(rows_for(4, 0, 0)), s.NEEDED)
        self.assertEqual(self.head(rows_for(4, 2, 0)), "MIXED")
        self.assertEqual(self.head(rows_for(4, 3, 0, drop=("WU", 2))), "INCOMPLETE")
        self.assertEqual(self.head(rows_for(4, 3, 0, drop=("R", 4))), "INCOMPLETE")
        self.assertEqual(self.head(rows_for(4, 3, 0, repro=3)), "UNREPRODUCED")
        self.assertEqual(self.head(rows_for(2, 3, 0)), "REAL_DID_NOT_FIRE")
        self.assertEqual(self.head(rows_for(4, 3, 0), loader=False), "LOADER_STOP")
        self.assertEqual(self.head([]), "INCOMPLETE")

    def test_incomplete_wc_does_not_block_headline(self):
        self.assertEqual(self.head(rows_for(4, 4, 0, drop=("WC", 0))), s.NOT_NEEDED)

    def test_secondary(self):
        sec = lambda *a, **k: s.secondary(s.cells(rows_for(*a, **k)))  # noqa: E731
        self.assertEqual(sec(4, 3, 3)["chapter"], "CHAPTER_WORD_BAG_SUFFICES")
        self.assertEqual(sec(4, 3, 1)["chapter"], "UTTERANCES_NEEDED")
        self.assertEqual(sec(4, 3, 2)["chapter"], "MIXED")
        self.assertEqual(sec(4, 3, 2, drop=("WC", 1))["chapter"], "INCOMPLETE")
        self.assertEqual(sec(4, 3, 0, 3), {"chapter": "UTTERANCES_NEEDED",
                                           "phones": "UTTERANCE_PHONE_BAG_SUFFICES"})
        self.assertEqual(sec(4, 3, 0, 1)["phones"], "PHONE_ORDER_NEEDED")
        self.assertEqual(sec(4, 3, 0, 2)["phones"], "MIXED")
        self.assertEqual(sec(4, 3, 0, 5, drop=("PU", 4))["phones"], "INCOMPLETE")

    def test_paired_differences(self):
        d = s.paired_differences(rows_for(4, 3, 0), "WU")
        self.assertEqual(d, {str(i): -10.0 for i in range(5)})
        rows = rows_for(4, 3, 0)
        rows[0]["gap"] = None
        self.assertNotIn("0", s.paired_differences(rows, "WU"))

    def test_forecasts_and_brier(self):
        rows = rows_for(4, 3, 0)
        c = s.cells(rows)
        head = s.headline6e(True, c, s.n_repro(rows))
        out = s.forecast_outcomes(head, c, rows, True)
        self.assertEqual(out, {"Q1": True, "Q2": False, "Q3": False, "Q4": True, "Q5": True,
                               "Q6": True, "Q7": True, "Q8": False})
        exp = ((0.70 - 1) ** 2 + 0.15 ** 2 + 0.25 ** 2 + (0.90 - 1) ** 2 + (0.75 - 1) ** 2
               + (0.85 - 1) ** 2 + (0.85 - 1) ** 2 + 0.45 ** 2) / 8
        self.assertAlmostEqual(s.brier(out), exp, places=12)

    def test_missing_inputs_are_ungraded(self):
        rows = rows_for(4, 3, 0, drop=("WC", 0))
        c = s.cells(rows)
        out = s.forecast_outcomes("INCOMPLETE", c, rows, None)
        self.assertIsNone(out["Q1"])
        self.assertIsNone(out["Q2"])
        self.assertIsNone(out["Q3"])
        self.assertIsNone(out["Q6"])
        self.assertIsNone(out["Q7"])
        self.assertTrue(out["Q4"])
        self.assertIsNone(s.brier({}))

    def test_grade_without_results(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            g = s.grade(d)
            self.assertEqual(g["headline"], "LOADER_STOP")
            self.assertTrue(os.path.exists(os.path.join(d, s.GRADE)))


class TestRegistration(unittest.TestCase):
    def test_amendment_states_rules_and_forecasts(self):
        if not os.path.exists(AMENDMENT):
            self.skipTest("amendment not present")
        with open(AMENDMENT, encoding="utf-8") as fh:
            text = fh.read()
        for name in (s.NOT_NEEDED, s.NEEDED, "UNREPRODUCED", "REAL_DID_NOT_FIRE",
                     "CHAPTER_WORD_BAG_SUFFICES", "UTTERANCES_NEEDED", "LOADER_STOP",
                     "UTTERANCE_PHONE_BAG_SUFFICES", "PHONE_ORDER_NEEDED",
                     "f02fac1e93d11d7163cff4e315abc11b8032bfec", str(s.SEED)):
            self.assertIn(name, text)
        for q, p in s.FORECASTS:
            self.assertIn("| %s |" % q, text)
            self.assertIn("| %.2f |" % p, text)


class TestPipeline(unittest.TestCase):
    def test_selftest_runs(self):
        if importlib.util.find_spec("numpy") is None:
            self.skipTest("numpy not installed")
        for m in ("stage6b", "speech_stage6", "bf_stage4", "mi_decay"):
            if not os.path.exists(os.path.join(HERE, m + ".py")):
                self.skipTest("pinned module %s not fetched (gate6e.py does that)" % m)
        out = s.selftest()
        self.assertEqual(sorted(out), sorted(s.ARMS))


if __name__ == "__main__":
    unittest.main()
