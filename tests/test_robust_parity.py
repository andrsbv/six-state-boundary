"""Rational and adversarial checks of the all-pair decision."""
import csv
from fractions import Fraction as F
from itertools import product
from math import erf, sqrt
import unittest

from experiments.parity import EVENTS
from experiments.robust_parity import (
    BETA, OUTPUT, PHI_ZERO_LO, T, cdf_lower, classify, cutoff, dependent_example,
    grid, record, sqrt_down, success_lower,
)


class TestRobustParity(unittest.TestCase):
    def test_all_rows_and_shared_comparator(self):
        self.assertEqual(OUTPUT.read_text(encoding="ascii"), grid())
        with EVENTS.open(encoding="ascii") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 18)
        open_cases = []
        for row in rows:
            n, gap = int(row["copies"]), int(row["gap"])
            result = record(n, gap)
            self.assertEqual(result["event_hi"], row["event_hi"])
            self.assertLess(F(result["dependent_flip_hi"]), F(1, 4))
            self.assertLess(F(result["dependent_success_hi"]), F(row["event_hi"]))
            if result["comparison"] != "separated":
                open_cases.append((n, gap))
        self.assertEqual(open_cases, [(1_000_000, 1), (1_000_000, 41),
                                      (4_000_000, 1), (9_000_000, 1)])
        wide = record(9_000_000, 81)
        self.assertEqual(wide["fixed_rule_lo"], "0.690991971842")
        self.assertEqual(wide["dependent_success_hi"], "0.500011721133")

    def test_ties_and_input_validation(self):
        n = 9_000_000
        self.assertEqual(classify(n, 81, [2802794, 2732207, 1767793, 1697206]), (14117400, "B"))
        self.assertEqual(classify(n, 81, [2802794, 2732207, 1767792, 1697207]), (14117154, "A"))
        self.assertEqual(cutoff(1001, 241), 1571)
        for counts in ([n, 0, 0], [n+1, -1, 0, 0], [n, 0, 0, False],
                       [n, 0., 0, 0], [n-1, 0, 0, 0]):
            with self.assertRaises(ValueError):
                classify(n, 81, counts)
        for n, gap in [(999, 1), (10**8, 1), (1000, 243), (1000, 2), (True, 1)]:
            with self.assertRaises(ValueError):
                success_lower(n, gap)

    def test_outward_arithmetic(self):
        self.assertLess(2*F(355, 113)*PHI_ZERO_LO**2, 1)
        for x in (F(0), F(1, 3), F(1, 10**30), F(1001), F(9000000)):
            root = sqrt_down(x)
            self.assertLessEqual(root**2, x)
            self.assertGreater((root+F(1, 10**12))**2, x)
        for i in range(1, 201):
            z = F(i, 100)
            self.assertLess(float(cdf_lower(z)), .5+.5*erf(float(z)/sqrt(2)))
        for bad in (-1, 1.5, F(2001, 1000)):
            with self.assertRaises(ValueError):
                cdf_lower(bad)
        self.assertGreater(success_lower(10_000_000, 241), F(9, 10))

    def test_every_short_mask_has_the_same_mean(self):
        for h in (3801, 3881, 3962, 4042):
            e = F(h, 250000)
            for mask in product((-1, 1), repeat=4):
                mean = variance = F(0)
                for sign in mask:
                    for x, z in product((-1, 1), repeat=2):
                        p = (1+x*e+z*T)/4
                        score = x*(1-sign*z*BETA)
                        mean += p*score
                        variance += p*(score-e)**2
                self.assertEqual(mean, 4*e)
                self.assertEqual(variance, 4*(1+BETA**2-e**2)-2*BETA*T*sum(mask))

    def test_outcome_dependent_example_reverses_the_mean_under_a(self):
        e = F(3881, 250000)
        mean = F(0)
        for x, z in product((-1, 1), repeat=2):
            p = (1+x*e+z*T)/4
            for coin in (0, 1):
                label = -z if coin and x == z == 1 else z
                mean += p*x*(1-label*BETA)/2
        self.assertEqual(mean, e + BETA*(1+T+e)/4)
        self.assertGreater(mean, F(3962, 250000))
        flip, bad = dependent_example(9_000_000, 81)
        self.assertLess(flip, F(1845, 10000))
        self.assertLess(bad, F(500012, 1000000))
