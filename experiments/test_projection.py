"""Independent scalar checks of the vectorized candidates and the design."""
import math
from pathlib import Path
import sys
import unittest

import numpy as np
from scipy.stats import binomtest

from projection import bands, design, ledger, run
from study import LOOKS, RISK, margins, score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sixstate.projected import GRID, projected


class ProjectionTests(unittest.TestCase):
    def test_design(self):
        channels = list(design())
        self.assertEqual(len(channels), 36)
        self.assertEqual(len({tuple(q) for _, _, q in channels}), 36)
        self.assertEqual(sum(d == 0 for t, d, q in channels), 4)
        self.assertEqual(list(GRID), [n // 3 for n in LOOKS])
        for _, d, q in channels:
            self.assertAlmostEqual(score(q), d)

    def test_same_decision_scalar_and_array(self):
        rng = np.random.default_rng(23)
        for n in GRID:
            counts = np.vstack([rng.binomial(n, q, size=(8, 3)) for _, _, q in design()])
            counts = np.vstack([counts, [0, 0, n//2], [0, 0, 0], [n, n, n]])
            low, high, valid = list(bands(counts, n))[2]
            for j, values in enumerate(counts):
                result = projected([n]*3, values.tolist())
                if valid[j]:
                    a, b = result["interval"]
                    self.assertAlmostEqual(a, low[j], places=11)
                    self.assertAlmostEqual(b, high[j], places=11)
                else:
                    self.assertEqual(result["decision"], "incompatible")

    def test_projection_identity_and_conditional_inclusion(self):
        rng = np.random.default_rng(901)
        for n in GRID:
            q = np.array([triple for _, _, triple in design()])
            r = math.sqrt(math.log(12*len(GRID)/RISK)/(2*n))
            counts = rng.binomial(n, q)
            h = counts/n - q
            pair = h.sum(1, keepdims=True) - h
            linear = (2*q-1)*h - 2*(1-q.sum(1, keepdims=True)+q)*pair
            rem = h*h + pair*pair
            np.testing.assert_allclose(margins(counts/n), margins(q)+linear+rem, atol=2e-15)
            norm = np.sqrt((1-2*q)**2 + 8*(1-q.sum(1, keepdims=True)+q)**2)
            inside = ((abs(h)<=r) & (abs(linear)<=r*norm)).all(1)
            self.assertTrue(inside.any())
            a, b, valid = list(bands(counts,n))[2]
            self.assertTrue(valid[inside].all())
            self.assertTrue(np.all(a[inside] <= score(q)[inside]))
            self.assertTrue(np.all(b[inside] >= score(q)[inside]))

    def test_exact_reference_matches_scipy(self):
        n = 16000
        k = [3999, 4300, 4876]
        lo, hi, valid = list(bands(np.array([k]), n))[0]
        bounds = [binomtest(v, n).proportion_ci(1-RISK/(3*len(GRID))) for v in k]
        self.assertTrue(valid[0])
        self.assertAlmostEqual(lo[0], score([ci.high for ci in bounds]))
        self.assertAlmostEqual(hi[0], score([ci.low for ci in bounds]))

    def test_cost_identity_for_every_pair_of_stopping_times(self):
        for a in LOOKS:
            for b in LOOKS:
                steps = ledger("test", 1, np.array([[a, LOOKS[0], b]]))
                self.assertEqual(sum(r["extra_pairs"] for r in steps), b-a)
                for r in steps:
                    t = r["after_pairs"]
                    self.assertEqual(r["cp_only"], int(a > t >= b))
                    self.assertEqual(r["projected_only"], int(b > t >= a))
                    self.assertEqual(r["both"], int(min(a, b) > t))

    def test_ledger_matches_each_paired_mean(self):
        steps = []
        rows, _ = run(321, 16, checkpoints=steps)
        self.assertEqual(len(steps), len(rows)*(len(LOOKS)-1))
        for row in rows:
            difference = sum(s["extra_pairs"] for s in steps if s["group"] == row["group"])
            self.assertAlmostEqual(difference/16, row["projected_mean"]-row["exact_mean"])

    def test_pairing_and_strata(self):
        rows, groups = run(320, 8)
        self.assertEqual(len(rows), 36)
        aggregate = next(r for r in groups if r["group"] == "primary")
        self.assertEqual(aggregate["pairs"], 32*8)
        self.assertAlmostEqual(aggregate["projected_mean"],
                               np.mean([r["projected_mean"] for r in rows if r["target"]]))
