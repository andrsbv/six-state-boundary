"""Separate likelihood, full-support and random-margin checks."""
from fractions import Fraction
import json
from math import comb, log, sqrt
import subprocess
import sys
import unittest

import numpy as np
from scipy.special import gammaln

import detection as d
from xy_study import counts
from sixstate.crossbasis import crosscheck


def normalized(logs):
    mass = np.exp(logs-logs.max())
    return mass/mass.sum()


class TestDetection(unittest.TestCase):
    def test_fixed_tables(self):
        # Includes independent regeneration of both PCG64 streams and all 8192 tests.
        for name, rows in d.studies():
            d.verify((d.OUTPUT/f"{name}.csv").read_text(encoding="ascii"), rows)

    def test_likelihood_against_rational_enumeration(self):
        for n in [1, 2, 5, 16, 41]:
            for a, b in (d.PAIR, (0, 1), (0, 5000), (123, 2741)):
                p, q = [Fraction(250000+h, 500000) for h in (a, b)]
                mass = [[comb(n, s)*u**s*(1-u)**(n-s) for u in (p, q)]
                        for s in range(n+1)]
                r = d.discriminate(n, a, b)
                self.assertEqual(r["first_b"], next(i for i, (x, y) in enumerate(mass) if y >= x))
                self.assertAlmostEqual(r["accuracy"], float(sum(map(max, mass))/2), places=13)
                self.assertLessEqual(r["accuracy"], r["accuracy_upper"]+1e-14)

    def test_all_million_and_one_agreement_counts(self):
        n = d.PRIMARY
        x = np.arange(n+1)
        base = -gammaln(1+x)-gammaln(n+1-x)
        a, b = [normalized(base+(x-n//2)*log((250000+h)/(250000-h))) for h in d.PAIR]
        r = d.discriminate(n, *d.PAIR)
        self.assertAlmostEqual(float(np.maximum(a, b).sum()/2), r["accuracy"], places=10)
        self.assertAlmostEqual(float(np.sqrt(a*b).sum()), sqrt(1-(2*r["accuracy_upper"]-1)**2),
                               places=10)
        # Independently check the affinity threshold by a stable identity for 1-BC.
        p, q = [(.5+h/500000) for h in d.PAIR]
        delta = 1/500000
        loss = delta**2/2*((sqrt(p)+sqrt(q))**-2+(sqrt(1-p)+sqrt(1-q))**-2)
        need = log(.19)/(2*np.log1p(-loss))
        self.assertLess(r["necessary_n_xy_95"]-1, need)
        self.assertLessEqual(need, r["necessary_n_xy_95"])

    def test_conditional_limits_and_tail_probabilities(self):
        for n in d.SIZES:
            half = n//2
            x = np.arange(half+1)
            base = -2*(gammaln(x+1)+gammaln(half+1-x))
            for k in (1., d.K):
                pmf = normalized(base+(x-n//4)*log(k))
                right = pmf[::-1].cumsum()[::-1]
                left = normalized(base-(x-n//4)*log(k)).cumsum()
                for family in (9, 18):
                    t = .01/(2*family)
                    indices = np.flatnonzero((left >= t) & (right >= t))
                    w = d.window(n, k, family)
                    self.assertEqual(w, (indices[0], indices[-1]))
                    self.assertEqual(len(indices), w[1]-w[0]+1)
                    for null in (pmf, pmf[::-1]):
                        self.assertLessEqual(null[:w[0]].sum()+null[w[1]+1:].sum(), 2*t)
            if n == d.PRIMARY:
                for row in d.conditional_rows(n):
                    p = normalized(base+(x-n//4)*log(row["odds"]))
                    lo, hi = row["lo"], row["hi"]
                    self.assertAlmostEqual(row["flag"], float(p[:lo].sum()+p[hi+1:].sum()),
                                           delta=5e-10)

    def test_random_margins_against_full_reports(self):
        for h in d.PAIR:
            sample = d.draws(h)
            np.testing.assert_equal(sample.sum(axis=1), np.full(d.DRAWS, d.PRIMARY))
            for row in sample[:3]:
                data = counts(h)
                data["XY"] = tuple(map(int, row))
                report = crosscheck(data, frame="phi+", k=d.K)
                self.assertEqual(d.flagged(row), "XY" in report["conflicts"])
                self.assertEqual(d.flagged(row), bool(report["settings"]["XY"]
                                                      ["fixed_margins"]["shift_n00"]))

    def test_posterior_replay(self):
        for n in (5, 18, 75):
            for a, b in (d.PAIR, (0, 5000)):
                pair = d.discriminate(n, a, b)
                for s in range(n+1):
                    x, y = [(250000+h)**s*(250000-h)**(n-s) for h in (a, b)]
                    point = d.observation(pair, s)
                    self.assertEqual(point["decision"], "B" if y >= x else "A")
                    self.assertAlmostEqual(point["posterior_b"], y/(x+y), places=15)
                    self.assertAlmostEqual(point["posterior_a"], x/(x+y), places=15)
        for invalid in (-1, n+1, False, 1.2):
            with self.assertRaises(ValueError):
                d.observation(pair, invalid)
        out = subprocess.check_output([sys.executable, d.__file__, "--pair", "3921", "3922",
                                       "--events", "1000000", "--agreements", "507844"])
        point = json.loads(out)["observation"]
        self.assertEqual(point["decision"], "B")
        self.assertAlmostEqual(point["posterior_b"], .50000200049218, places=13)
        for s in (0, 10_000_000):
            point = d.observation(d.discriminate(10_000_000, 0, 5000), s)
            self.assertTrue(abs(point["log_likelihood_b_over_a"]) > 10000)
            json.dumps(point, allow_nan=False)

    def test_edge_inputs_and_cli(self):
        for args in [(0, 0, 1), (10, 1, 1), (10, -1, 2), (10, 1, 5001), (2, 2, 1)]:
            with self.assertRaises(ValueError):
                d.discriminate(*args)
        for args in [(7, 1., 9), (2, 101, 9), (20, float("nan"), 18), (6, 2, 3)]:
            with self.assertRaises(ValueError):
                d.window(*args)
        out = subprocess.check_output([sys.executable, d.__file__, "--pair", "0", "5",
                                       "--events", "2", "--family", "18"])
        report = json.loads(out)
        self.assertEqual(report["classification"]["n_total"], 18)
        for row in report["balanced_margins"]:
            self.assertEqual(row["flag"], 0)
            self.assertIsNone(row["log10_left"])
            self.assertIsNone(row["log10_right"])
        with self.assertRaises(ValueError):
            d.verify("small\n0\n", [{"small": 1e-95}])
