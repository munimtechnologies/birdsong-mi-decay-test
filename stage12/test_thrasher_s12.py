# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Unit tests for stage 12 (pure parts only: no data, no registered dependencies)."""
import unittest

import numpy as np

import thrasher_s12 as t


class TestNames(unittest.TestCase):
    def test_bird_id(self):
        self.assertEqual(t.bird_id("CATH-TLR5 in 2013"), "CATH-TLR5")
        self.assertEqual(t.bird_id(" CATH-TLR9 "), "CATH-TLR9")
        self.assertEqual(t.bird_id(""), "")
        self.assertEqual(t.bird_id(None), "")

    def test_session(self):
        self.assertEqual(t.session_of("Files_TextGrids/2012/Apr/TRK09-4-12.TextGrid"), "2012-04")
        self.assertEqual(t.session_of("Files_TextGrids/2009/March/CATH7.TextGrid"), "2009-03")
        self.assertEqual(t.session_of("Files_TextGrids/2013/Jan/SMMJAN13TRK9.TextGrid"), "2013-01")
        self.assertIsNone(t.session_of("TRK09-4-12.TextGrid"))

    def test_norm_and_track(self):
        self.assertEqual(t.norm_name("Files_TextGrids/2012/Apr/TRK09-4-12.TextGrid"), "trk09-4-12")
        cases = {"Files_TextGrids/2012/Apr/TRK09-4-12.TextGrid": 9,
                 "Files_TextGrids/2012/Mar/TRKa51b-3-12.TextGrid": 51,
                 "Files_TextGrids/2012/Mar/TRKb13a-3-12.TextGrid": 13,
                 "Files_TextGrids/2013/Jan/SMMJAN13TRK10.TextGrid": 10,
                 "Files_TextGrids/2009/March/CATH7.TextGrid": 7,
                 "Files_TextGrids/2012/Feb/TRK34b-2-12_Triple.TextGrid": 34,
                 "Files_TextGrids/2012/Jan/TRK15a-12_Triple.TextGrid": 15}
        for path, n in cases.items():
            self.assertEqual(t.track_number(path), n, path)
        self.assertIsNone(t.track_number("odd.TextGrid"))
        self.assertLess(t.track_key("a/2012/Feb/TRK09-2-12.TextGrid"),
                        t.track_key("a/2012/Feb/TRK10-2-12.TextGrid"))


class TestChoices(unittest.TestCase):
    def test_label_ok(self):
        self.assertTrue(t.label_ok("ab"))
        self.assertTrue(t.label_ok("a bc"))
        self.assertFalse(t.label_ok("AB"))
        self.assertFalse(t.label_ok("a"))
        self.assertFalse(t.label_ok("abcd"))
        self.assertFalse(t.label_ok("12"))

    def test_choose_item(self):
        self.assertEqual(t.choose_item({"1": ["ab", "cd"], "2": ["ab", "cd", "ef"]}), "2")
        self.assertEqual(t.choose_item({"2": ["ab"], "1": ["cd"]}), "1")
        self.assertEqual(t.choose_item({"1": ["12", "34"], "3": ["ab"]}), "3")

    def test_choose_key(self):
        self.assertEqual(t.choose_key_code({"k1": 5, "k2": 9, "": 100}), "k2")
        self.assertEqual(t.choose_key_code({"k2": 5, "k1": 5}), "k1")
        self.assertIsNone(t.choose_key_code({"": 4}))

    def test_clean(self):
        self.assertEqual(t.clean_labels(["ab", "X", "a c"], True), ["ab", "ac"])
        self.assertEqual(t.clean_labels([" ab ", "", "X"], False), ["ab", "X"])


def _toy():
    meta = [
        {"Species_short_name": "CATH", "SubjectName": "CATH-TLR1",
         "Textgrid_file": "Files_TextGrids/2012/Feb/TRK10-2-12_Triple.TextGrid"},
        {"Species_short_name": "CATH", "SubjectName": "CATH-TLR1",
         "Textgrid_file": "Files_TextGrids/2012/Feb/TRK09-2-12_Triple.TextGrid"},
        {"Species_short_name": "CATH", "SubjectName": "CATH-TLR2 in 2013",
         "Textgrid_file": "Files_TextGrids/2013/Jan/SMMJAN13TRK1.TextGrid"},
        {"Species_short_name": "CAVI", "SubjectName": "CAVI-X",
         "Textgrid_file": "Files_TextGrids/2012/Feb/V1.TextGrid"},
    ]
    keys = [{"Textgrid_file": m["Textgrid_file"], "Keycode_file": "K1"} for m in meta]
    keys.append({"Textgrid_file": "Files_TextGrids/2012/Feb/TRK99-2-12.TextGrid",
                 "Keycode_file": "K1"})
    rows = []

    def add(fname, item, labels, sp="CATH"):
        for x in labels:
            rows.append({"note": x, "file": fname, "species": sp, "item": item})

    add("TRK10-2-12_Triple.TextGrid", "1", ["ab", "cd", "ab"])        # track 10 listed first
    add("TRK10-2-12_Triple.TextGrid", "2", ["1", "2"])                # numeric tier, not chosen
    add("TRK09-2-12_Triple.TextGrid", "1", ["ef", "gh"])
    add("SMMJAN13TRK1.TextGrid", "1", ["ab", "ij", "kl", "mn"])
    add("TRK99-2-12.TextGrid", "1", ["zz", "yy"])                     # no subject: unmatched
    add("V1.TextGrid", "1", ["ab", "ab"], sp="CAVI")
    return rows, meta, keys


class TestBuild(unittest.TestCase):
    def test_build_toy(self):
        rows, meta, keys = _toy()
        cdays, n_sym, rep = t.build_thrasher(rows, meta, keys, min_tracks=1, min_phrases=1,
                                             min_birds=2, min_total=5)
        self.assertEqual(rep["key_code"], "K1")
        self.assertTrue(rep["use_label_ok_only"])
        self.assertEqual(rep["files_not_one_contiguous_block"], 0)
        self.assertEqual(rep["tokens_unmatched"], 2)
        self.assertEqual(rep["tokens_matched"], 9)
        self.assertEqual([(b, s) for b, s, _ in cdays],
                         [("CATH-TLR1", "2012-02"), ("CATH-TLR2", "2013-01")])
        tlr1 = cdays[0][2]
        self.assertEqual(len(tlr1), 2)
        self.assertEqual(len(tlr1[0]), 2)        # track 9 first, although listed second
        self.assertEqual(len(tlr1[1]), 3)
        self.assertEqual(n_sym, 7)               # ef gh ab cd ij kl mn ('ab' shared)
        self.assertEqual(tlr1[1][0], tlr1[1][2])
        self.assertEqual(cdays[1][2][0][0], tlr1[1][0])   # 'ab' shared across birds
        self.assertTrue(rep["loader_ok"], rep["gate_failures"])
        self.assertLess(rep["matched_share"], 1.0)

    def test_gate_failures(self):
        rows, meta, keys = _toy()
        _, _, rep = t.build_thrasher(rows, meta, keys)
        self.assertFalse(rep["loader_ok"])
        self.assertTrue(any("birds kept" in f for f in rep["gate_failures"]))
        rows2 = rows[:2] + rows[5:7] + rows[2:5] + rows[7:]
        _, _, rep2 = t.build_thrasher(rows2, meta, keys, 1, 1, 1, 1)
        self.assertTrue(any(f.startswith("ORDER") for f in rep2["gate_failures"]))


class TestThemeWorld(unittest.TestCase):
    def test_reproducible_and_in_repertoire(self):
        a = t.synth_thrasher(np.random.default_rng([1, 2]), 0, n_birds=3)
        b = t.synth_thrasher(np.random.default_rng([1, 2]), 0, n_birds=3)
        self.assertEqual(a, b)
        self.assertEqual(len(a), 3 * t.S5_SESSIONS)
        for _, _, bouts in a:
            self.assertEqual(len(bouts), t.S5_TRACKS)
            for bt in bouts:
                self.assertTrue(all(0 <= x < t.N_POP_T for x in bt))

    def test_no_switch_stays_in_one_theme(self):
        rng = np.random.default_rng(7)
        bird = t.ThemeThrasher(rng, switch=0.0)
        sets = [set(int(bird.syms[int(i)]) for i in types) for types, _ in bird.themes]
        for _ in range(5):
            bt = bird.bout(rng)
            self.assertTrue(any(set(bt) <= s for s in sets))

    def test_switching_uses_several_themes_and_linger_ends(self):
        rng = np.random.default_rng(11)
        bird = t.ThemeThrasher(rng, switch=0.05, p_end=0.0)
        bt = bird.bout(rng, cap=2000)
        self.assertEqual(len(bt), 2000)
        sets = [set(int(bird.syms[int(i)]) for i in types) for types, _ in bird.themes]
        self.assertFalse(any(set(bt) <= s for s in sets))
        self.assertTrue(bird.old is None or bird.j < t.MAX_LINGER)

    def test_switch_schedule(self):
        self.assertEqual([t.world_switch(w) for w in (0, 3, 4, 7, 8, 11)],
                         [1 / 25, 1 / 25, 1 / 50, 1 / 50, 1 / 100, 1 / 100])

    def test_pick3(self):
        rng = np.random.default_rng(3)
        row = np.array([4, 5, 6])
        c = {4: 0, 5: 0, 6: 0}
        for _ in range(4000):
            c[t.pick3(rng, row)] += 1
        self.assertGreater(c[4], c[5])
        self.assertGreater(c[5], c[6])


def _sc(n_ex, complete=True, n=12, key="t5bc_exceeds"):
    return {"complete": complete, "n_worlds_planned": n, key: n_ex}


def _real(fire=True, c="EXCEEDS_FINITE_STATE", d="EXCEEDS_FINITE_STATE", p=0.5):
    return {"T12a": {"fire_strong": fire}, "T12b": {"p_upper": p}, "T12c": {"grade": c},
            "T12d": {"grade": d}, "models": {"a": {"H": 2}, "b": {"H": 0}},
            "LOBO": {"a": {"fire_strong": True}}}


class TestGrade(unittest.TestCase):
    def s5(self, d=0, c=4, complete=True):
        return {"complete": complete, "n_worlds_planned": 12, "t12d_exceeds": d, "t12c_exceeds": c}

    def test_exceeds_calibrated(self):
        g = t.grade12(_real(), self.s5(1), {"S0": _sc(0), "S1": _sc(1)})
        self.assertTrue(g["calibrated"])
        self.assertEqual(g["grade"], "EXCEEDS_REGIME_FINITE_STATE_WITHIN_TRACK")
        self.assertTrue(g["predictions"]["P6_S5_t12c_exceeds_ge3"])
        self.assertTrue(g["predictions"]["P7_H_ge2_in_half"])
        g = t.grade12(_real(p=0.01), self.s5(1), {"S0": _sc(0), "S1": _sc(1)})
        self.assertEqual(g["grade"], "EXCEEDS_REGIME_FINITE_STATE_CROSS_TRACK_ORDER")

    def test_uncalibrated(self):
        g = t.grade12(_real(), self.s5(2), {"S0": _sc(0), "S1": _sc(0)})
        self.assertFalse(g["calibrated"])
        self.assertEqual(g["grade"], "UNRESOLVED_UNCALIBRATED")
        g = t.grade12(_real(), self.s5(0), {"S0": _sc(0), "S1": _sc(2)})
        self.assertEqual(g["grade"], "UNRESOLVED_UNCALIBRATED")

    def test_missing(self):
        g = t.grade12(_real(), None, {"S0": _sc(0), "S1": _sc(0)})
        self.assertIsNone(g["calibrated"])
        self.assertEqual(g["grade"], "UNRESOLVED_MISSING_OUTPUT")
        g = t.grade12(None, self.s5(0), {})
        self.assertEqual(g["grade"], "UNRESOLVED_MISSING_OUTPUT")
        g = t.grade12(_real(), self.s5(3, complete=False), {"S0": _sc(0), "S1": _sc(0)})
        self.assertFalse(g["calibrated"])

    def test_suffices_and_no_signal(self):
        cal = {"S0": _sc(0), "S1": _sc(0)}
        self.assertEqual(t.grade12(_real(fire=False), self.s5(0), cal)["grade"],
                         "NO_COMPOSITE_SIGNAL")
        self.assertEqual(t.grade12(_real(c="FINITE_STATE_SUFFICES"), self.s5(0), cal)["grade"],
                         "FINITE_STATE_SUFFICES_KGRAM")
        g = t.grade12(_real(d="FINITE_STATE_SUFFICES"), self.s5(5), cal)
        self.assertEqual(g["grade"], "FINITE_STATE_SUFFICES_REGIME")
        self.assertTrue(g["predictions"]["P10_final_finite_state_suffices"])
        self.assertEqual(t.grade12(_real(d="UNRESOLVED"), self.s5(0), cal)["grade"], "UNRESOLVED")


if __name__ == "__main__":
    unittest.main()
