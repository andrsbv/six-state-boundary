"""Exercise the review calculation without the research dependencies."""
from fractions import Fraction
from math import comb
import unittest

from scripts.review import accuracy_bounds, decimal_bounds, mass_bounds, review


class TestReview(unittest.TestCase):
    def test_enclosures_contain_exact_binomial_sums(self):
        for n in (1, 2, 9, 22, 137, 311):
            for h in (0, 3921, 3922, 5000):
                p = Fraction(250000+h, 500000)
                masses = [comb(n, x)*p**x*(1-p)**(n-x) for x in range(n+1)]
                bounds = mass_bounds(n, h)
                for event in [lambda x: x == 0, lambda x: x >= n//2,
                              lambda x: x % 2 == 0, lambda x: x == n]:
                    actual = sum(v for i, v in enumerate(masses) if event(i))
                    lo, hi = bounds(event)
                    self.assertLessEqual(lo, actual)
                    self.assertLessEqual(actual, hi)
                    self.assertLess(hi-lo, Fraction(1, 10**20))
        self.assertEqual(decimal_bounds(Fraction(1, 3), Fraction(2, 3), 3), ["0.333", "0.667"])

    def test_wrong_cutoff_fails(self):
        for wrong in (507843, 507845):
            with self.assertRaisesRegex(ValueError, "likelihood ordering"):
                accuracy_bounds(1_000_000, wrong)

    def test_review_packet(self):
        result = review()
        pulse = result["rotation_error_at_three_degrees"]
        self.assertEqual(pulse["balanced_lo"], "0.689475282966")
        self.assertEqual(pulse["fair_threshold_hi"], "0.683942798917")
        self.assertEqual(result["matched_gate_fidelity"]["phase"]["policy_hi"], "0.686404294108")
        axis = result["axis_drift_at_three_degrees"]
        self.assertEqual(axis["controlled_lo"], "0.694956128869")
        self.assertEqual(axis["controlled_hi"], "0.695952832500")
        self.assertEqual(result["fixed_rule_25_percent_budget"]["fixed_rule_lo"],
                         "0.690991971842")
        self.assertEqual(result["first_b"], 507844)
        self.assertEqual(result["nine_setting_accuracy_bounds"],
                         ["0.500797982007", "0.500797982008"])
        self.assertEqual(result["all_xy_accuracy_bounds"],
                         ["0.502393933783", "0.502393933784"])
        self.assertEqual(result["arbitrary_measurement_bounds"],
                         ["0.502692045314", "0.503379776901"])
        self.assertEqual(result["pair_comparisons"]["81"]["adaptive_separable_ceiling"],
                         "0.687495321753")
        self.assertEqual(result["pair_comparisons"]["81"]["joint_parity_accuracy"],
                         ["0.707669321472", "0.707669321473"])
