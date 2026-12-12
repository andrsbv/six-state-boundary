"""Deterministic checks for the geometry, independent of statistical coverage."""
import itertools
import math
import random
import unittest

from sixstate import channel, sensitivity
from sixstate.model import THRESHOLD, margins


class SensitivityTests(unittest.TestCase):
    def test_examples(self):
        a = sensitivity([.28]*3)
        b = sensitivity([.23, .28, .33])
        self.assertAlmostEqual(a["free"]["radius"], .28-THRESHOLD)
        self.assertAlmostEqual(a["fixed"]["radius"], .0168857754044953)
        self.assertAlmostEqual(b["free"]["radius"], .0084148019383966)
        self.assertAlmostEqual(b["fixed"]["radius"], .0331142245955047)
        for q in itertools.permutations([.23, .28, .33]):
            for mode in ("free", "fixed"):
                self.assertAlmostEqual(sensitivity(q)[mode]["radius"], b[mode]["radius"])

    def test_two_axes_above_cutoff_and_two_maxima(self):
        # Both high axes must be lowered. All removed mass goes to the third.
        w = sensitivity([.2, .32, .32])["fixed"]
        self.assertAlmostEqual(w["radius"], w["change"][0])
        self.assertAlmostEqual(w["change"][0], -2*w["change"][1])
        self.assertAlmostEqual(w["change"][1], w["change"][2])
        neg = sensitivity([.29, .29, .26])["fixed"]
        self.assertEqual(neg["radius"], neg["change"][0])

    def test_limits_and_exclusions(self):
        for p in (0., .2, .27, .34, .5):
            w = sensitivity([p]*3)
            self.assertIsNone(w["fixed"])
            self.assertAlmostEqual(w["free"]["radius"], abs(p-THRESHOLD))
        for q in ([THRESHOLD]*3, [0., .5, .5], [.25, .25, .5]):
            w = sensitivity(q)
            for key in ("fixed", "free"):
                self.assertEqual(w[key]["radius"], 0)
        for q in ([.1, .2, .4], [.5, .5, .51], [.2, math.nan, .3], [0, 0], [True, 0, 0]):
            with self.assertRaises(ValueError):
                sensitivity(q)

    def test_random_witnesses_and_inner_boxes(self):
        rnd = random.Random(7319)
        for _ in range(2000):
            q = [rnd.random()/2 for _ in range(3)]
            if max(q)*2 > sum(q):
                continue
            result = sensitivity(q)
            for key in ("free", "fixed"):
                w = result[key]
                if w is None:
                    self.assertEqual(key, "fixed")
                    self.assertFalse(THRESHOLD <= result["mean"] <= 1/3)
                    continue
                final = channel(w["rates"])
                self.assertAlmostEqual(final["margin"], 0, places=12)
                self.assertAlmostEqual(max(map(abs, w["change"])), w["radius"])
                if key == "fixed":
                    self.assertAlmostEqual(final["mean"], result["mean"])
                    self.assertGreaterEqual(w["radius"]+1e-13, result["free"]["radius"])
            # Every corner of a strictly smaller free box keeps the sign.
            r = result["free"]["radius"]*.999
            for delta in itertools.product((-r, r), repeat=3):
                point = [min(.5, max(0., x+h)) for x, h in zip(q, delta)]
                self.assertGreater(max(margins(point))*result["margin"], 0)
