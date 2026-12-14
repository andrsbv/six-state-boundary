"""Rational checks for two-parity decisions and the adaptive comparator."""
from fractions import Fraction as F
from itertools import product
from math import comb
import unittest

from experiments.integer_mass import Binomial, bayes_bounds, below
from experiments.parity import (Design, cdf_upper, event_ceiling, event_comparison, ideal,
                                quota_probability, record, separable_ceiling, success)


def weights(n, p, q):
    # Exact unscaled binomial masses with common denominator (p+q)**n.
    return [comb(n, j)*p**j*q**(n-j) for j in range(n+1)]


class TestParity(unittest.TestCase):
    def enclosed(self, value, bounds):
        self.assertTrue(bounds[0] <= value <= bounds[1])
        self.assertLess(bounds[1]-bounds[0], F(1, 10**18))

    def test_all_small_weighted_tails_and_bayes(self):
        for n, m in [(0, 4), (7, 6), (8, 7)]:
            x, y = weights(n, 1, 3), weights(m, 5, 2)
            a, b = Binomial(n, 1, 3), Binomial(m, 5, 2)
            for u, v in [(1, 1), (2, 7), (3, 1)]:
                for k in range(-1, u*n+v*m+3):
                    num = sum(r*s for (i, r), (j, s) in product(enumerate(x), enumerate(y))
                              if u*i+v*j < k)
                    self.enclosed(F(num, sum(x)*sum(y)), below(a, b, u, v, k))
            z = weights(n, 5, 2)
            exact = sum(max(F(r, sum(x)), F(s, sum(z))) for r, s in zip(x, z))/2
            self.enclosed(exact, bayes_bounds(a, Binomial(n, 5, 2)))

    def test_exact_complete_design_including_failed_quotas(self):
        # A small but fully supported design. Sum every mass as an integer.
        # Condition in the opposite order to the production prefix calculation.
        spec = Design(1000, 81, 10)
        self.assertEqual(spec.quotas, (578, 210))
        self.assertEqual(spec.rule[:2], (79, 171))
        labels = weights(1000, 171, 79)
        meet = F(sum(labels[578:791]), sum(labels))
        self.assertLess(meet, 1)
        self.enclosed(meet, quota_probability(1000, 10))
        correct = []
        for h, truth in [(3881, "A"), (3962, "B")]:
            plus = weights(578, 342000+h, 342000-h)
            minus = weights(210, 158000+h, 158000-h)
            numerator = 0
            # 79*i + 171*j compared with the exact midpoint of its means.
            avg = (79*578*F(2*342000+7843, 4*342000)
                   + 171*210*F(2*158000+7843, 4*158000))
            for j, num in enumerate(minus):
                numerator += num*sum(x for i, x in enumerate(plus)
                                     if (79*i+171*j >= avg) == (truth == "B"))
            correct.append(F(numerator, sum(plus)*sum(minus)))
        expected = meet*sum(correct)/2+(1-meet)/2
        self.enclosed(expected, success(spec))

    def test_integer_cutoff_and_domain(self):
        spec = Design()
        self.assertEqual(spec.quotas, (6560000, 2420000))
        self.assertEqual(spec.rule, (27, 73, 180407298))
        u, v, k = spec.rule
        for target, outcome in [(k-1, "A"), (k, "B"), (k+1, "B")]:
            j = 1200000+(target-v*1200000)*pow(v, -1, u) % u
            self.assertEqual(spec.classify((target-v*j)//u, j), outcome)
        for args in [(1, 1, 0), (10**8, 1, 0), (1000, 4, 0), (1000, True, 10),
                     (1000, -1, 0), (1000, 243, 30), (1000, 1, 51), (1000, 1, 2.5)]:
            with self.assertRaises(ValueError):
                Design(*args)
        for args in [(0, 2420001), (6560001, 1), (-1, 1), (3., 1)]:
            with self.assertRaises(ValueError):
                spec.classify(*args)
        for args in [(2, 2, 4043), (2, 2, 2), (0, 0, 1)]:
            with self.assertRaises(ValueError):
                separable_ceiling(*args)

    def test_event_bound_and_crossover(self):
        self.assertEqual(cdf_upper(F(0)), F(1, 2))
        for z in [F(-1), F(201, 100), 0.5]:
            with self.assertRaises(ValueError):
                cdf_upper(z)
        r = record(Design(gap=81, flip=25))
        self.assertEqual(r["comparison"], "inconclusive")
        self.assertEqual(event_comparison(r)["event_comparison"], "separated")
        self.assertEqual(event_comparison(record(Design(gap=81, flip=50)))
                         ["event_comparison"], "xy_better")
        for n in (1000, 90_000, 1_000_000, 10_000_000):
            for gap in (1, 81, 141, 241):
                a, b = Design(n, gap).indices
                self.assertTrue(F(1, 2) < event_ceiling(n, a, b) <= separable_ceiling(n, a, b))

    def test_nominal_and_random_label(self):
        for gap, floor, cap in [(1, "0.50269204", "0.50240629"),
                                (81, "0.70766932", "0.69490921")]:
            row = record(Design(gap=gap))
            self.assertGreater(F(row["pair_lo"]), F(floor))
            self.assertLess(F(row["adaptive_separable_hi"]), F(cap))
            self.assertEqual(row["comparison"], "separated")
            xy, upper, collective = ideal(9_000_000, gap)
            self.assertLess(xy[1], upper)
            self.assertLess(F(row["pair_hi"]), collective)
            noisy = record(Design(gap=gap, flip=50))
            self.assertEqual(noisy["comparison"], "inconclusive")
            self.assertLess(F(noisy["pair_hi"]), xy[0])
