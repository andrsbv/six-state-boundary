"""Check the minimax reduction with physical matrices and independent tail sums."""
import csv
from itertools import product
from math import acos, atan, ceil, cos, degrees, pi, sin, sqrt
import unittest

import numpy as np
from scipy.stats import binom, norm

from axis_drift import OUTPUT, grid
from test_xy_study import I, X, Y, Z, density

SIGNS = (1, -1)
OUTCOMES = list(product(SIGNS, repeat=2))
IDENTITY = np.eye(4)
ZZ = np.kron(Z, Z)


def observed(h, angle, sign):
    """Apply the unitary to the state, measure raw projectors, correct the ZZ sign."""
    control = np.kron(I, I if sign == 1 else Y)
    rho = control @ density(h) @ control.conj().T
    tilted = np.kron(X, Y*cos(angle) + X*sin(angle))
    out = []
    for z, x in OUTCOMES:
        projector = (IDENTITY+sign*z*ZZ) @ (IDENTITY+x*tilted)/4
        out.append(np.trace(projector @ rho).real)
    return np.array(out)


def randomized(h, angle):
    return (observed(h, angle, 1)+observed(h, angle, -1))/2


def joint(rows):
    result = np.array([1.])
    for r in rows:
        result = np.kron(result, r)
    return result


def quota_reference(n, a, b, angle):
    """Sum over the negative group first, retaining the upper tail in the other."""
    q = np.array([73*n//100, 27*n//100]) - ceil(10*sqrt(n)/3)
    probs = []
    for h, t in ((a, 0), (b, angle)):
        p = randomized(h, t).reshape(2, 2)
        probs.append(p[:, 0]/p.sum(axis=1))
    w = np.array([27, 73])
    cut = ceil((np.mean(probs, axis=0)*q) @ w)
    miss = binom.cdf(q[0]-1, n, .73) + binom.sf(n-q[1], n, .73)
    select = []
    for plus, minus in probs:
        radius = ceil(sqrt(24*q[1]))+1
        j = np.arange(int(q[1]*minus)-radius, int(q[1]*minus)+radius+1)
        needed = np.ceil((cut-73*j)/27).astype(int)
        select.append(np.sum(binom.pmf(j, q[1], minus)*binom.sf(needed-1, q[0], plus)))
    return .5 + (1-miss)*(select[1]-select[0])/2


class TestAxisStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with OUTPUT.open(encoding="ascii") as stream:
            cls.rows = list(csv.DictReader(stream))

    def test_grid_regeneration(self):
        self.assertEqual(OUTPUT.read_text(encoding="ascii"), grid())

    def test_sine_cancellation_and_reflection(self):
        for h, theta, sign in product((3801, 3921, 3962, 4042), (-.41, -.02, 0, .15, .43), SIGNS):
            p = observed(h, theta, sign)
            ref = [(1+.46*z+x*(h/250000*cos(theta)+sign*.46*(1+z)*sin(theta)))/4
                   for z, x in OUTCOMES]
            np.testing.assert_allclose(p, ref, atol=2e-15, rtol=0)
            np.testing.assert_allclose(p, observed(h, theta*sign, 1), atol=2e-15, rtol=0)
            np.testing.assert_allclose(randomized(h, theta), observed(h*cos(theta), 0, 1),
                                       atol=2e-15, rtol=0)

    def test_least_favorable_endpoints_by_enumeration(self):
        a, b, angle = 3881, 3962, pi/60
        A = joint([randomized(a, 0)]*3)
        B = joint([randomized(b, angle)]*3)
        choose_b = B >= A
        for turns in product((-angle, -angle/3, 0., angle/2, angle), repeat=3):
            full_a = joint([randomized(a, t) for t in turns])
            full_b = joint([randomized(b, t) for t in turns])
            self.assertLessEqual(full_a[choose_b].sum(), A[choose_b].sum()+1e-14)
            self.assertLessEqual(full_b[~choose_b].sum(), B[~choose_b].sum()+1e-14)
        # Even an adaptive control policy has the endpoint law under the
        # symmetric mixture of extreme tilts. Check every corrected record.
        mixtures = {s: (observed(b, angle, s)+observed(b, -angle, s))/2 for s in SIGNS}
        for index, path in enumerate(product(range(4), repeat=3)):
            prob, sign = 1., 1
            for outcome in path:
                prob *= mixtures[sign][outcome]
                sign *= OUTCOMES[outcome][1]
            self.assertAlmostEqual(prob, B[index], places=15)
        self.assertAlmostEqual((A[~choose_b].sum()+B[choose_b].sum())/2,
                               .5+np.abs(A-B).sum()/4)

    def test_public_controls_and_overlap(self):
        for row in self.rows:
            a, b = int(row["a"]), int(row["b"])
            theta = atan((b-a)/(250000*4*.46))
            overlap = acos(a/b)
            self.assertEqual(ceil(degrees(theta)*1000), int(row["bare_mdeg"]))
            self.assertEqual(ceil(degrees(overlap)*1000), int(row["blind_mdeg"]))
            for sign in SIGNS:
                # An announced schedule allows the sign of each angle to track it.
                pa, pb = observed(a, sign*theta, sign), observed(b, -sign*theta, sign)
                np.testing.assert_allclose(pa[:2], pb[:2], atol=2e-15, rtol=0)
                self.assertGreater(pb[2], pa[2])
                null = (observed(b, overlap, sign)+observed(b, -overlap, sign))/2
                np.testing.assert_allclose(null, observed(a, 0, sign), atol=2e-15, rtol=0)

    def test_all_large_witnesses(self):
        for row in self.rows:
            n, a, b = (int(row[k]) for k in ("copies", "a", "b"))
            for angle, key in ((int(row["win_mdeg"])*pi/180000, "win_lo"),
                               (pi/60, "three_lo")):
                if b*cos(angle) > a:
                    value = quota_reference(n, a, b, angle)
                    self.assertAlmostEqual(float(row[key]), value, delta=2e-9)
            for angle, key, s in ((int(row["loss_mdeg"])*pi/180000, "loss_hi", 1.127),
                                  (0., "bare_hi", .963), (pi/60, "three_hi", 1.127)):
                diff = max(0., (b*cos(angle)-a)/250000)
                ref = norm.cdf(s*sqrt(n+1)*diff/2) + (
                    (2+2*.798*s)*(1+ceil(np.log2(n)))*diff/48)
                self.assertGreaterEqual(float(row[key])+1e-14, ref)
                self.assertLess(float(row[key])-ref, .00008)
