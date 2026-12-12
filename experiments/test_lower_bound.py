import unittest

from lower_bound import bound, ALTERNATIVES
from study import score, CASES


class InformationTests(unittest.TestCase):
    def test_witnesses_reproduce_bounds(self):
        for k, expected in zip("ABCE", [128760, 23146, 170501, 501]):
            r, margin, c, lower = bound(k)
            self.assertAlmostEqual(float(margin), float(score(list(map(float, r)))), places=13)
            self.assertLess(float(margin) * score(CASES[k]), 0)
            self.assertGreater(c, 0)
            self.assertEqual(int(lower), expected)

    def test_bound_strengthens_with_power_or_lower_risk(self):
        for k in ALTERNATIVES:
            self.assertGreater(bound(k, power="0.99")[-1], bound(k)[-1])
            self.assertGreater(bound(k, risk="0.001")[-1], bound(k)[-1])
        with self.assertRaises(ValueError):
            bound("A", power="0.5", risk="0.51")
