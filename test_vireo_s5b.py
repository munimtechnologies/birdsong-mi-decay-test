# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Unit tests for stage 5B (vireo_s5b.py). The forward-backward code is checked against brute-force
enumeration of every hidden path; the k-gram parts need the registered bf_stage4.py, which
gate_s5b.py fetches before these tests run.
Run: python -m unittest -v test_vireo_s5b"""
import itertools
import math
import os
import sys
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import vireo_s5b as v  # noqa: E402


def brute(m, seq, pk):
    """Probability of seq, state marginals and summed pair marginals, by enumerating all paths."""
    H, L = len(m.pi), len(seq)
    tot, marg, pair = 0.0, np.zeros((L, H)), np.zeros((H, H))
    for path in itertools.product(range(H), repeat=L):
        p = m.pi[path[0]]
        for t, s in enumerate(path):
            if t:
                p *= m.A[path[t - 1], s]
            p *= m.lam[s] * pk[t] + (1.0 - m.lam[s]) * m.E[s, seq[t]]
        tot += p
        for t, s in enumerate(path):
            marg[t, s] += p
        for t in range(L - 1):
            pair[path[t], path[t + 1]] += p
    return tot, marg / tot, pair / tot


def random_model(rng, H, V):
    return v.Regime(rng.dirichlet(np.ones(H)), rng.dirichlet(np.ones(H), size=H),
                    rng.uniform(0.1, 0.9, size=H), rng.dirichlet(np.ones(V), size=H))


def pack(seqs, pks):
    B, L = len(seqs), max(len(s) for s in seqs)
    obs = np.zeros((B, L), dtype=np.int64)
    pk = np.ones((B, L))
    mask = np.zeros((B, L), dtype=bool)
    for i, (s, p) in enumerate(zip(seqs, pks)):
        obs[i, :len(s)] = s
        pk[i, :len(s)] = p
        mask[i, :len(s)] = True
    return obs, pk, mask


class TestForwardBackward(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(1)
        self.m = random_model(rng, 3, 4)
        self.seqs = [[0, 2, 1, 3], [1, 3], [2, 2, 0]]
        self.pks = [rng.uniform(0.05, 0.9, size=len(s)) for s in self.seqs]
        self.obs, self.pk, self.mask = pack(self.seqs, self.pks)

    def test_loglik_matches_brute_force(self):
        want = sum(math.log(brute(self.m, s, p)[0]) for s, p in zip(self.seqs, self.pks))
        self.assertAlmostEqual(v.loglik(self.m, self.obs, self.pk, self.mask), want, places=9)

    def test_batch_equals_one_at_a_time(self):
        tot = 0.0
        for s, p in zip(self.seqs, self.pks):
            o, q, mk = pack([s], [p])
            tot += v.loglik(self.m, o, q, mk)
        self.assertAlmostEqual(v.loglik(self.m, self.obs, self.pk, self.mask), tot, places=9)

    def test_posteriors_match_brute_force(self):
        gamma, xi, _em, ll = v.estep(self.m, self.obs, self.pk, self.mask)
        xi_want = np.zeros_like(xi)
        for i, (s, p) in enumerate(zip(self.seqs, self.pks)):
            _tot, marg, pair = brute(self.m, s, p)
            for t in range(len(s)):
                np.testing.assert_allclose(gamma[t, i], marg[t], rtol=1e-8, atol=1e-10)
            for t in range(len(s), self.obs.shape[1]):
                self.assertEqual(float(gamma[t, i].sum()), 0.0)
            xi_want += pair
        np.testing.assert_allclose(xi, xi_want, rtol=1e-8, atol=1e-10)
        self.assertAlmostEqual(ll, v.loglik(self.m, self.obs, self.pk, self.mask), places=9)

    def test_lam_one_is_the_kgram(self):
        m = v.Regime(self.m.pi, self.m.A, np.ones(3), self.m.E)
        want = sum(float(np.log(p).sum()) for p in self.pks)
        self.assertAlmostEqual(v.loglik(m, self.obs, self.pk, self.mask), want, places=9)

    def test_mstep_gives_distributions(self):
        gamma, xi, em, _ = v.estep(self.m, self.obs, self.pk, self.mask)
        m2 = v.mstep(self.m, self.obs, self.pk, self.mask, gamma, xi, em)
        self.assertAlmostEqual(float(m2.pi.sum()), 1.0, places=12)
        np.testing.assert_allclose(m2.A.sum(axis=1), 1.0, rtol=1e-12)
        np.testing.assert_allclose(m2.E.sum(axis=1), 1.0, rtol=1e-12)
        self.assertTrue(np.all(m2.lam >= v.LAM_MIN) and np.all(m2.lam <= v.LAM_MAX))
        self.assertTrue(np.all(m2.E > 0) and np.all(m2.A > 0))


class TestEM(unittest.TestCase):
    def test_em_learns_regimes(self):
        rng = np.random.default_rng(7)
        V, seqs = 6, []
        for _ in range(20):
            s, out = int(rng.integers(2)), []
            for _ in range(60):
                out.append(int(rng.integers(3)) + 3 * s)
                if rng.random() < 0.05:
                    s = 1 - s
            seqs.append(out)
        obs, pk, mask = pack(seqs, [np.full(len(x), 1.0 / V) for x in seqs])
        m, hist = v.fit_regime(np.random.default_rng(3), 2, obs, pk, mask, V)
        self.assertGreater(len(hist), 1)
        self.assertGreater(hist[-1], hist[0] + 50.0)
        # uniform k-gram part cannot explain the regimes, so the regime part must take over
        self.assertLess(float(np.mean(m.lam)), 0.5)


class TestWithKGram(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, _, cls.s4 = v.deps()
        rng = np.random.default_rng(11)
        bouts = []
        for _ in range(12):
            n = int(rng.integers(20, 41))
            x, b = int(rng.integers(5)), []
            for _ in range(n):
                b.append(x)
                x = (x + int(rng.integers(1, 3))) % 5
            bouts.append(tuple(b))
        cls.bouts = bouts
        cls.vocab = sorted({w for b in bouts for w in b})

    def test_batch_pk_is_kgram_loglik(self):
        kg = self.s4.KGram(self.bouts, 2, self.vocab)
        obs, pk, mask = v.batch(self.bouts, kg)
        self.assertEqual(int(mask.sum()), sum(len(b) + 1 for b in self.bouts))
        self.assertAlmostEqual(float(np.log(pk[mask]).sum()), kg.loglik(self.bouts)[0], places=8)
        self.assertTrue(np.all(obs[:, 0] < len(kg.out)))

    def test_hybrid_sampling(self):
        rng = np.random.default_rng(5)
        kg = self.s4.KGram(self.bouts, 1, self.vocab)
        m = v.init_model(rng, 2, len(kg.out), np.ones(len(kg.out)))
        for hy in (v.Hybrid(kg), v.Hybrid(kg, m)):
            for _ in range(30):
                b = hy.sample_nonempty(rng, 30)
                self.assertTrue(1 <= len(b) <= 30)
                self.assertTrue(all(w in self.vocab for w in b))

    def test_bird_model_small(self):
        rng = np.random.default_rng(9)
        hy, info = v.bird_model(rng, self.bouts, h_grid=(0, 2), folds=3, k_grid=(1, 2))
        self.assertIn(info["H"], (0, 2))
        self.assertIn(info["k"], (1, 2))
        self.assertEqual(sorted(info["heldout_loglik_H"]), ["0", "2"])
        self.assertTrue(all(math.isfinite(x) for x in info["heldout_loglik_H"].values()))
        self.assertTrue(len(hy.sample_nonempty(rng, 50)) >= 1)

    def test_same_worlds_as_stage5(self):
        _, vs, _ = v.deps()
        self.assertEqual(vs.KINDS.index("S1"), 1)
        self.assertEqual(vs.KINDS.index("S4"), 3)
        a = vs.synth_vireo(np.random.default_rng([v.SEED, 5, 1, 2]), "S1")
        b = vs.synth_vireo(np.random.default_rng([v.SEED, 5, 1, 2]), "S1")
        self.assertEqual(a, b)


class TestGrade(unittest.TestCase):
    def sc(self, kind, exceeds, complete=True, n=12):
        rows = [{"i": i, "t5bc": "EXCEEDS_FINITE_STATE" if i < exceeds else "UNRESOLVED"}
                for i in range(n if complete else 9)]
        return {"kind": kind, "n_worlds_planned": 12, "complete": complete,
                "t5bc_exceeds": exceeds, "rows": rows}

    def real(self, grade, fire=0.2):
        return {"T5Bc": {"grade": grade, "fire_rate": fire}, "real_gap_matches_stage5": True,
                "models": {"a": {"H": 2}, "b": {"H": 0}, "c": {"H": 4}}}

    def test_calibrated_exceeds(self):
        g = v.grade5b(self.real("EXCEEDS_FINITE_STATE"),
                      {"S0": self.sc("S0", 1), "S1": self.sc("S1", 1), "S4": self.sc("S4", 7)})
        self.assertEqual(g["grade"], "EXCEEDS_REGIME_FINITE_STATE")
        self.assertTrue(g["calibrated"] and g["R1_H_ge2_in_half"] and g["R6_S4_power_ge_half"])
        self.assertTrue(g["R8_S1_worlds_2_and_6_not_exceeds"])
        self.assertTrue(g["R5_exceeds"] and not g["R4_finite_state_suffices"])

    def test_uncalibrated(self):
        g = v.grade5b(self.real("FINITE_STATE_SUFFICES", 0.8),
                      {"S0": self.sc("S0", 0), "S1": self.sc("S1", 2)})
        self.assertEqual(g["grade"], "UNRESOLVED_UNCALIBRATED")

    def test_partial_selfcheck(self):
        g = v.grade5b(self.real("FINITE_STATE_SUFFICES", 0.8),
                      {"S0": self.sc("S0", 0), "S1": self.sc("S1", 2, complete=False)})
        self.assertEqual(g["grade"], "UNRESOLVED_UNCALIBRATED")
        g = v.grade5b(self.real("FINITE_STATE_SUFFICES", 0.8),
                      {"S0": self.sc("S0", 0), "S1": self.sc("S1", 0, complete=False)})
        self.assertEqual(g["grade"], "UNRESOLVED_MISSING_OUTPUT")

    def test_suffices(self):
        g = v.grade5b(self.real("FINITE_STATE_SUFFICES", 0.8),
                      {"S0": self.sc("S0", 0), "S1": self.sc("S1", 1)})
        self.assertEqual(g["grade"], "FINITE_STATE_SUFFICES")
        self.assertTrue(g["R7_null_fires_majority"])


if __name__ == "__main__":
    unittest.main()
