# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Offline tests for stage 10 (canary). A local HTTP server on 127.0.0.1 stands in for Zenodo.
Run: python -m unittest -v test_stage10"""
import http.server
import io
import json
import os
import random
import sys
import tempfile
import threading
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import stage10 as s10  # noqa: E402

CSV_TEXT = ("﻿label,onset_s,offset_s,onset_Hz,offset_Hz,audio_file,annot_file,sequence,annotation\n"
            "b,0.30,0.35,0,0,song2.wav,a.mat,0,0\n"
            "a,0.10,0.15,0,0,song2.wav,a.mat,0,0\n"
            "a,0.20,0.25,0,0,song2.wav,a.mat,0,0\n"
            "c,1.00,1.05,0,0,song1.wav,a.mat,0,0\n"
            ",1.10,1.15,0,0,song1.wav,a.mat,0,0\n"
            "c,1.20,1.25,0,0,song1.wav,a.mat,0,0\n")


def make_zip():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("llb3/llb3_0001.wav", os.urandom(300000))
        zf.writestr("llb3/notes.csv", "x,y\n1,2\n")
        zf.writestr("llb3/llb3_annot.csv", CSV_TEXT)
        zf.writestr("__MACOSX/llb3/._llb3_annot.csv", "junk")
    return buf.getvalue()


class Handler(http.server.BaseHTTPRequestHandler):
    payload = b""
    ranges = True

    def log_message(self, *args):
        pass

    def do_GET(self):
        data = self.payload
        rng = self.headers.get("Range")
        if self.ranges and rng and rng.startswith("bytes="):
            a, b = rng[6:].split("-")
            a, b = int(a), min(int(b), len(data) - 1)
            body = data[a:b + 1]
            self.send_response(206)
            self.send_header("Content-Range", "bytes %d-%d/%d" % (a, b, len(data)))
        else:
            body = data
            self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def serve(ranges):
    handler = type("H", (Handler,), {"payload": make_zip(), "ranges": ranges})
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d/{name}" % srv.server_address[1]


class TestData(unittest.TestCase):
    def test_range_zip_extracts_annotation_only(self):
        srv, url = serve(True)
        try:
            with tempfile.TemporaryDirectory() as d:
                path, info = s10.fetch_bird("llb3", d, allow_full=False, urls=(url,))
                self.assertIsNotNone(path)
                self.assertEqual(info["member"], "llb3/llb3_annot.csv")
                self.assertEqual(info["source"], "llb3_data.zip")
                self.assertEqual(len(info["sha256"]), 64)
                self.assertEqual(s10.load_songs(path), [["c", "c"], ["a", "a", "b"]])
                path2, info2 = s10.fetch_bird("llb3", d, allow_full=False, urls=(url,))
                self.assertEqual(info2["source"], "cached")
        finally:
            srv.shutdown()

    def test_server_without_ranges_is_refused_then_full_download(self):
        srv, url = serve(False)
        try:
            with tempfile.TemporaryDirectory() as d:
                path, info = s10.fetch_bird("llb3", d, allow_full=False, urls=(url,))
                self.assertIsNone(path)
                self.assertTrue(all(t["result"] == "no range support" for t in info["tried"]))
                path, info = s10.fetch_bird("llb3", d, allow_full=True, urls=(url,))
                self.assertIsNotNone(path)
                self.assertEqual(info["source"], "full download")
        finally:
            srv.shutdown()

    def test_range_file_reads(self):
        srv, url = serve(True)
        try:
            f = s10.HttpRangeFile(url.format(name="x"), block=1000)
            whole = make_zip.__call__  # noqa: F841 (payload differs per call; compare via zipfile)
            self.assertGreater(f.size, 300000)
            f.seek(-22, 2)
            tail = f.read()
            self.assertEqual(len(tail), 22)
            self.assertEqual(tail[:4], b"PK\x05\x06")
            f.seek(0)
            self.assertEqual(f.read(4), b"PK\x03\x04")
            self.assertEqual(f.tell(), 4)
        finally:
            srv.shutdown()


class TestUnits(unittest.TestCase):
    def test_phrases(self):
        self.assertEqual(s10.phrases([1, 1, 2, 2, 2, 1]), [(1, 2), (2, 3), (1, 1)])
        self.assertEqual(s10.phrases([]), [])

    def test_describe(self):
        d = s10.describe([["a", "a", "b"], ["c"]])
        self.assertEqual(d["n_songs"], 2)
        self.assertEqual(d["n_syllables"], 4)
        self.assertEqual(d["n_types"], 3)
        self.assertEqual(d["n_phrases"], 3)
        self.assertAlmostEqual(d["mean_phrase_length"], 4.0 / 3, places=12)
        self.assertEqual(d["max_phrase_length"], 2)

    def test_semi_markov_keeps_lengths_alphabets_and_phrase_lengths(self):
        # bird X alternates types 0 and 1 (phrase lengths 3 or 5); bird Y alternates 7 and 8 (2 or 4)
        x = [[0] * 3 + [1] * 5 + [0] * 5 + [1] * 3 + [0] * 3, [1] * 5 + [0] * 3 + [1] * 3]
        y = [[7] * 2 + [8] * 4 + [7] * 4 + [8] * 2]
        enc = x + y
        groups = ["X", "X", "Y"]
        for order in (1, 2):
            out = s10.semi_markov_corpus(enc, groups, order, random.Random(order))
            self.assertEqual([len(s) for s in out], [len(s) for s in enc])
            self.assertTrue(set(out[0] + out[1]) <= {0, 1})
            self.assertTrue(set(out[2]) <= {7, 8})
            for s, allowed in ((out[0], {3, 5}), (out[1], {3, 5}), (out[2], {2, 4})):
                runs = s10.phrases(s)
                self.assertEqual(runs[0][0], s[0])
                for _, n in runs[:-1]:
                    self.assertIn(n, allowed)
            self.assertEqual(out[0][0], 0)
            self.assertEqual(out[1][0], 1)

    def test_arm_headline(self):
        fire = {"best": "composite", "fire_strong": True}
        rows = [{"order": 1, "graded": True, "p_gap": 0.025}, {"order": 2, "graded": True, "p_gap": 0.3}]
        self.assertEqual(s10.arm_headline(fire, rows), ("MATCHED_BY_FINITE_MEMORY", 2))
        rows = [{"order": 1, "graded": True, "p_gap": 0.025}, {"order": 2, "graded": False, "p_gap": None}]
        self.assertEqual(s10.arm_headline(fire, rows), ("UNGRADED", None))
        rows = [{"order": 1, "graded": True, "p_gap": 0.025}]
        self.assertEqual(s10.arm_headline(fire, rows), ("EXCEEDS_TESTED_FINITE_MEMORY", None))
        self.assertEqual(s10.arm_headline({"best": None}, rows), ("NO_FIT", None))
        self.assertEqual(s10.arm_headline({"best": "exponential", "fire_strong": False}, rows),
                         ("NO_FIRE", None))


class TestGrade(unittest.TestCase):
    def base(self):
        v = {"best": "composite", "fire_strong": True}
        return {"observed_syllable": dict(v), "observed_phrase": {"best": "exponential", "fire_strong": False},
                "per_bird": {b: {"verdict": dict(v)} for b in s10.BIRDS},
                "arms": {"B": {"headline": "EXCEEDS_TESTED_FINITE_MEMORY", "matched_at_order": None, "rows": []},
                         "D": {"headline": "MATCHED_BY_FINITE_MEMORY", "matched_at_order": 2, "rows": []},
                         "C": {"headline": "NO_FIRE", "matched_at_order": None, "rows": []}}}

    def test_all_graded(self):
        g = s10.grade_results(self.base())
        self.assertEqual(g["outcomes"], {"P1": True, "P2": True, "P3": True, "P4": False, "P5": True})
        expect = ((0.8 - 1) ** 2 + (0.7 - 1) ** 2 + (0.5 - 1) ** 2 + 0.35 ** 2 + (0.55 - 1) ** 2) / 5
        self.assertAlmostEqual(g["brier"], expect, places=12)
        self.assertEqual(g["n_graded"], 5)

    def test_missing_inputs_are_ungraded_not_false(self):
        r = self.base()
        r["arms"]["D"]["headline"] = "UNGRADED"
        del r["per_bird"]["llb16"]
        g = s10.grade_results(r)
        self.assertIsNone(g["outcomes"]["P3"])
        self.assertIsNone(g["outcomes"]["P5"])
        self.assertEqual(g["n_graded"], 3)
        r = self.base()
        r["observed_syllable"] = {"best": "exponential", "fire_strong": False}
        g = s10.grade_results(r)
        self.assertIs(g["outcomes"]["P1"], False)
        self.assertIsNone(g["outcomes"]["P2"])
        self.assertIsNone(g["outcomes"]["P3"])
        g = s10.grade_results({})
        self.assertEqual(g["n_graded"], 0)
        self.assertIsNone(g["brier"])
        json.dumps(g)


class TestTinyRun(unittest.TestCase):
    def test_run_end_to_end_on_local_server(self):
        rng = random.Random(5)
        rows = ["label,onset_s,offset_s,onset_Hz,offset_Hz,audio_file,annot_file,sequence,annotation"]
        for song in range(6):
            t = 0.0
            typ = rng.randrange(4)
            for _ in range(rng.randrange(8, 14)):
                for _ in range(rng.randrange(2, 7)):
                    rows.append("%s,%.3f,%.3f,0,0,s%02d.wav,a.mat,0,0" % ("abcd"[typ], t, t + 0.05, song))
                    t += 0.1
                typ = (typ + rng.randrange(1, 4)) % 4
        text = "\n".join(rows) + "\n"
        with tempfile.TemporaryDirectory() as d:
            data = os.path.join(d, "data")
            os.makedirs(data)
            for b in ("b1", "b2"):
                with open(os.path.join(data, b + "_annotation.csv"), "w", encoding="utf-8") as fh:
                    fh.write(text)
            out = os.path.join(d, "out")
            old = (s10.SYL_DISTANCES, s10.PHRASE_DISTANCES, s10.MIN_SUR)
            s10.SYL_DISTANCES, s10.PHRASE_DISTANCES, s10.MIN_SUR = list(range(1, 13)), list(range(1, 9)), 2
            try:
                rc = s10.run(data, out, 30, backend="stdlib", birds=("b1", "b2"), n_sur=2, urls=())
            finally:
                s10.SYL_DISTANCES, s10.PHRASE_DISTANCES, s10.MIN_SUR = old
            self.assertEqual(rc, 0)
            with open(os.path.join(out, "stage10_results.json"), encoding="utf-8") as fh:
                res = json.load(fh)
            self.assertEqual(res["data"]["b1"]["source"], "cached")
            self.assertEqual(res["describe"]["all"]["n_songs"], 12)
            self.assertEqual(set(res["arms"]), {"B", "C", "D"})
            self.assertEqual([r["n"] for r in res["arms"]["D"]["rows"]], [2, 2, 2])
            self.assertEqual(len(res["arms"]["C"]["rows"]), 4)
            self.assertEqual(s10.grade(out), 0)
            self.assertTrue(os.path.exists(os.path.join(out, "stage10_grade.json")))


if __name__ == "__main__":
    unittest.main()
