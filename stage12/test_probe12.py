# SPDX-License-Identifier: Apache-2.0
# MV2, Munim, Inc. -- made with AI agents. Stdlib-only tests of probe12 helpers.
import unittest

import probe12 as p


class Helpers(unittest.TestCase):
    def test_split_runs(self):
        self.assertEqual(p.split_runs(list("aabca")),
                         [("a", 0, 2), ("b", 2, 1), ("c", 3, 1), ("a", 4, 1)])
        self.assertEqual(p.split_runs([]), [])

    def test_noncontiguous(self):
        self.assertEqual(p.noncontiguous_keys(list("aabbcc")), [])
        self.assertEqual(p.noncontiguous_keys(list("abab")), ["a", "b"])
        self.assertEqual(p.noncontiguous_keys(list("aabca")), ["a"])

    def test_label_ok(self):
        self.assertTrue(p.label_ok("abc"))
        self.assertTrue(p.label_ok("ab"))
        self.assertTrue(p.label_ok(" ab"))       # first space removed, as in sub(" ", "", x)
        self.assertFalse(p.label_ok("a"))
        self.assertFalse(p.label_ok("abcd"))
        self.assertFalse(p.label_ok("Ab"))
        self.assertFalse(p.label_ok("a1"))
        self.assertFalse(p.label_ok("cg\n"))

    def test_length_summary(self):
        s = p.length_summary([10, 30, 60, 120, 500])
        self.assertEqual(s["n"], 5)
        self.assertEqual(s["total"], 720)
        self.assertEqual(s["median"], 60)
        self.assertEqual(s["n_ge_50"], 3)
        self.assertEqual(s["n_ge_100"], 2)
        self.assertEqual(s["n_ge_400"], 1)
        self.assertEqual(s["q25"], 30)
        self.assertEqual(s["q75"], 120)
        self.assertEqual(p.length_summary([]), {"n": 0})

    def test_species_block_structure_only(self):
        rows = [{"note": n, "file": f, "item": "1", "dur": 0.2}
                for f, n in [("f1", "ab"), ("f1", "cd"), ("f1", "ab"), ("f2", "ef"), ("f2", "X")]]
        b, units = p.species_block(rows)
        self.assertEqual(b["rows"], 5)
        self.assertEqual(b["files"], 2)
        self.assertEqual(b["files_not_one_contiguous_block"], 0)
        self.assertEqual(b["distinct_labels_raw"], 4)
        self.assertEqual(b["rows_label_ok"], 4)
        self.assertEqual(len(units), 2)
        # no sequential statistic may appear in the probe output
        for k in b:
            for bad in ("bigram", "transition", "mi", "lag", "ngram"):
                self.assertNotIn(bad, k.split("_"))


if __name__ == "__main__":
    unittest.main()
