"""Independent numerical checks of the fixed joint rule from two-qubit projectors."""
from math import exp, sqrt
import unittest

import numpy as np
from scipy.fft import irfft, rfft
from scipy.stats import norm

from robust_parity import BUDGETS, GAPS, record
from test_xy_study import X, Y, Z, density

ZZ = np.kron(Z, Z)
XY = np.kron(X, Y)
I4 = np.eye(4)


def polynomial(h, channel):
    """For U=(123+100Y)/2 the four exponents are 0, 23, 100 and 123."""
    p = np.zeros(124)
    for z in (-1, 1):
        for x in (-1, 1):
            m = (I4+z*ZZ) @ (I4+x*XY)/4
            prob = np.trace(density(h) @ m).real
            rate = (0.5 if z == x == 1 else 0.) if channel == "dependent" else channel
            for sign, freq in ((z, 1-rate), (-z, rate)):
                p[(123+x*(100-23*sign))//2] += prob*freq
    return p


def prob_b(h, blocks, n=9_000_000, length=4_000_000):
    """Numerical circular convolution. Keep a window about the expected sum.

    Check the omitted wrap probability with a bounded-sum tail bound. This
    controls aliasing only. Floating point FFT error is NOT part of the proof.
    """
    if sum(count for count, _ in blocks) != n or length % 2:
        raise ValueError("inconsistent convolution setup")
    start = (123*n*5000 + n*7843 + 9999)//10000
    polys = [(count, polynomial(h, channel)) for count, channel in blocks]
    mean = sum(count * np.arange(p.size).dot(p) for count, p in polys)
    left = int(mean) - length//2
    right = left + length
    radius = length//2 - 1
    if radius <= 0 or 2*exp(-2*radius**2/(n*123**2)) > 1e-14:
        raise ValueError("convolution window too narrow")
    # A threshold entirely outside the window needs only the tail bound.
    if start <= left or start >= right:
        return float(start <= left)
    transform = 1.
    for count, p in polys:
        transform = transform * (rfft(p, length)**count)
    masses = irfft(transform, length)
    offset, stop = start % length, right % length
    if offset < stop:
        return masses[offset:stop].sum()
    return masses[offset:].sum() + masses[:stop].sum()


def numerical_checks():
    n = 9_000_000
    cases = {"iid": [(n, .25)], "block": [(3*n//4, 0.), (n//4, 1.)],
             "none": [(n, 0.)], "all": [(n, 1.)], "dependent": [(n, "dependent")]}
    result = {}
    for name, blocks in cases.items():
        result[name] = np.array([1-prob_b(3881, blocks), prob_b(3962, blocks)])
    result["whole_run"] = .75*result["none"] + .25*result["all"]
    return result


class TestRobustStudy(unittest.TestCase):
    def test_numerical_convolution_at_nine_million(self):
        result = numerical_checks()
        r = record(9_000_000, 81)
        for name in ("iid", "block", "whole_run", "none"):
            self.assertTrue(np.all(result[name] > float(r["fixed_rule_lo"])+1e-4), name)
        self.assertLess(result["dependent"].mean(), float(r["dependent_success_hi"]))
        self.assertTrue(np.allclose(result["dependent"], [0., 1.], atol=2e-7))
        self.assertLess(result["all"].mean(), float(r["event_hi"]))
        self.assertGreater(result["whole_run"].mean(), result["iid"].mean())

    def test_reference_normal_and_counterexample(self):
        for n in BUDGETS:
            for gap in GAPS:
                row = record(n, gap)
                z = sqrt(n)*gap/(500000*sqrt(1-.23**2))
                ref = norm.cdf(z) - .762/sqrt(n)
                self.assertLessEqual(float(row["fixed_rule_lo"]), ref)
                self.assertLess(ref - float(row["fixed_rule_lo"]), .000004)
                for h in (row["a"], row["b"]):
                    for rate in (0., .25, 1., "dependent"):
                        p = polynomial(h, rate)
                        scores = (2*np.arange(len(p))-123)/100
                        self.assertAlmostEqual(p.sum(), 1.)
                        e = h/250000
                        if rate == "dependent":
                            self.assertAlmostEqual(p @ scores, e + .46*(1.46+e)/8)
                        else:
                            self.assertAlmostEqual(p @ scores, e)
                            self.assertAlmostEqual(p @ (scores-e)**2,
                                                   1+.23**2-2*.23*.46*(1-2*rate)-e**2)


if __name__ == "__main__":
    for name, pair in numerical_checks().items():
        print(f"{name:>10}  A={pair[0]:.8f}  B={pair[1]:.8f}  average={pair.mean():.8f}")
