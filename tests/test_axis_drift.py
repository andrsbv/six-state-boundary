"""Exact arithmetic, endpoint decisions and public angle certificates."""
import csv
from decimal import Decimal, localcontext
from fractions import Fraction as F
from itertools import product
import unittest

from experiments.axis_drift import (
    BUDGETS, GAPS, OUTPUT, PI_HI, PI_LO, T, Design, cancellation, choose_a,
    comparison, decide, lower, trig, upper,
)
from experiments.integer_mass import decimal_bounds
from experiments.parity import success


def arctan_bounds(d):
    """Alternating series at 1/d, ending at a negative and a positive term."""
    terms = [F((-1)**k, (2*k+1)*d**(2*k+1)) for k in range(17)]
    return sum(terms[:-1]), sum(terms)


class TestAxisDrift(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with OUTPUT.open(encoding="ascii") as stream:
            cls.rows = list(csv.DictReader(stream))

    def test_directed_constants_and_blind_angles(self):
        a, b = arctan_bounds(5)
        c, d = arctan_bounds(239)
        # Machin's identity.
        self.assertLess(PI_LO, 16*a-4*d)
        self.assertGreater(PI_HI, 16*b-4*c)
        self.assertEqual(trig(0), ((1, 1), (0, 0)))
        for row in self.rows:
            spec = Design(int(row["copies"]), int(row["gap"]))
            index = F(*spec.indices)
            blind = int(row["blind_mdeg"])
            self.assertGreater(trig(blind-1)[0][0], index)
            self.assertLessEqual(trig(blind)[0][1], index)
            self.assertEqual(upper(spec, blind), F(1, 2))
            bare = int(row["bare_mdeg"])
            self.assertTrue(cancellation(spec, bare))
            (co, _), (_, si) = trig(bare-1)
            self.assertLess(4*T*si, F(spec.gap, 250000)*co)

    def test_certificates_are_separate_and_exhaust_the_designs(self):
        self.assertEqual([(int(r["copies"]), int(r["gap"])) for r in self.rows],
                         list(product(BUDGETS, GAPS)))
        for r in self.rows:
            self.assertLess(F(r["bare_hi"]), F(r["xy_lo"]))
            self.assertLess(F(r["loss_hi"]), F(r["xy_lo"]))
            self.assertGreater(F(r["win_lo"]), F(r["separable_hi"]))
            self.assertLess(int(r["win_mdeg"]), int(r["loss_mdeg"]))
        self.assertEqual(sum(r["three_status"] == "beats_separable" for r in self.rows), 12)
        self.assertEqual(sum(r["three_status"] == "xy_better" for r in self.rows), 3)
        self.assertEqual(sum(r["three_status"] == "indistinguishable" for r in self.rows), 3)

    def test_unrotated_quota_matches_earlier_rule(self):
        for n, gap in ((1000, 1), (1001, 241), (100000, 81)):
            spec = Design(n, gap)
            self.assertEqual(lower(spec, 0), success(spec)[0])

    def test_nonintegral_index_by_enumeration(self):
        class Tiny:
            quotas = (3, 2)
            labels = (365000, 135000)

        h, rule = F(39107, 10), (27, 73, 128)
        p, q = ((1+h/y)/2 for y in Tiny.labels)
        exact = F(0)
        for bits in product((0, 1), repeat=5):
            i, j = sum(bits[:3]), sum(bits[3:])
            if 27*i + 73*j < 128:
                exact += p**i*(1-p)**(3-i)*q**j*(1-q)**(2-j)
        low, high = choose_a(Tiny, h, rule)
        self.assertLessEqual(low, exact)
        self.assertGreaterEqual(high, exact)
        self.assertLess(high-low, F(1, 10**29))

    def test_signed_intervals_and_likelihood(self):
        self.assertEqual(decimal_bounds(F(-1, 3), F(-1, 3), 4), ["-0.3334", "-0.3333"])
        self.assertEqual(decimal_bounds(F(-4, 3), F(1, 3), 3), ["-1.334", "0.334"])
        n, gap = 9_000_000, 81
        for counts in ([3320250, 3249750, 1250250, 1179750],
                       [3320293, 3249707, 1250293, 1179707], [n, 0, 0, 0], [0, 0, 0, n]):
            for angle in (0, 3000, 11605):
                r = decide(n, gap, angle, counts)
                with localcontext() as ctx:
                    ctx.prec = 60
                    x = Decimal("3.1415926535897932384626433832795028841971693993751")*angle/180000
                    term = cosine = Decimal(1)
                    for j in range(1, 25):
                        term *= -x*x/((2*j-1)*(2*j))
                        cosine += term
                    ref = sum(k*((d+u*3962*cosine)/(d+u*3881)).ln()
                              for k, d, u in zip(counts, (365000, 365000, 135000, 135000),
                                                 (1, -1, 1, -1)))
                    low, high = map(Decimal, r["log_b_over_a"])
                    self.assertLessEqual(low, ref)
                    self.assertGreaterEqual(high, ref)
                    self.assertEqual(r["decision"], "B" if ref > 0 else "A")
        self.assertEqual(decide(n, gap, 11606, [n, 0, 0, 0])["decision"], "fair_guess")

    def test_invalid_inputs_and_overlap(self):
        for angle in (True, -1, 25_001, 0.5):
            with self.assertRaises(ValueError):
                trig(angle)
        for bad in ([1, 2, 3], [0, 0, 0, 999], [1001, -1, 0, 0], [True, 999, 0, 0]):
            with self.assertRaises(ValueError):
                decide(1000, 1, 0, bad)
        with self.assertRaises(ValueError):
            lower(Design(1000, 81, 10), 3000)
        report = comparison(1000, 1, 3000)
        self.assertEqual(report["comparison"], "indistinguishable")
        self.assertIsNone(report["quota_test"])
