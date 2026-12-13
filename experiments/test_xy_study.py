"""Independent density-matrix and full-support checks for the XY example."""
import unittest

import numpy as np
from scipy.optimize import brentq
from scipy.special import gammaln

from xy_study import BASE, boundaries, check, counts
from sixstate.crossbasis import crosscheck

I = np.eye(2, dtype=complex)
X = np.array([[0, 1], [1, 0]], dtype=complex)
Y = np.array([[0, -1j], [1j, 0]])
Z = np.diag([1, -1])
AXES = {"X": X, "Y": Y, "Z": Z}


def density(h):
    return (np.eye(4) + .46*(np.kron(X, X) - np.kron(Y, Y) + np.kron(Z, Z))
            + h/BASE*np.kron(X, Y))/4


def probabilities(rho, axes):
    a, b = (AXES[k] for k in axes)
    return np.array([np.trace(rho @ np.kron((I+i*a)/2, (I+j*b)/2))
                     for i in (1, -1) for j in (1, -1)])


def independently_find_breaks(family):
    # Every table has half its events in each marginal. Its mass at x is
    # proportional to C(2*BASE,x)^2 * odds^x. No interval code is used here.
    x = np.arange(2*BASE+1)
    log_base = -2*(gammaln(1+x)+gammaln(1+2*BASE-x))
    tail = .01/(2*family)

    def distribution(odds):
        logp = log_base + (x-BASE)*np.log(odds)
        p = np.exp(logp-logp.max())
        return p/p.sum()

    def distance(odds):
        right = distribution(odds)[::-1].cumsum()[::-1]
        return int(np.nonzero(right < tail)[0][0])-BASE

    # On the symmetric diagonal D(q) = 1 - 5q + 5q^2.
    l = brentq(lambda odds: distribution(odds)[365000:].sum()-tail, 6., 8.)
    root = (5-np.sqrt(5))/10
    k_zero = l*(root/(1-root))**2
    return distance(1.), distance(k_zero), k_zero


class TestXY(unittest.TestCase):
    def test_public_files(self):
        check()

    def test_quantum_probabilities_and_response_ambiguity(self):
        for h in (0, 815, 816, 3921, 3922, 5000):
            rho = density(h)
            np.testing.assert_allclose(rho, rho.conj().T)
            self.assertAlmostEqual(np.trace(rho), 1)
            self.assertGreater(np.linalg.eigvalsh(rho).min(), 0)
            for axes, observed in counts(h).items():
                p = probabilities(rho, axes)
                np.testing.assert_allclose(p*4*BASE, observed, rtol=0, atol=1e-9)
                np.testing.assert_allclose(p.reshape(2, 2).sum(axis=1), .5)
                np.testing.assert_allclose(p.reshape(2, 2).sum(axis=0), .5)
                g = 1 + (h/BASE if axes == "XY" else 0)*np.array([1, -1, -1, 1])
                weighted = probabilities(density(0), axes)*g
                np.testing.assert_allclose(weighted/weighted.sum(), p, atol=1e-15)

    def test_integer_breaks_and_analytic_crossing(self):
        for m, target in [(9, (816, 3922)), (18, (864, 3916))]:
            flag, loss, zero = independently_find_breaks(m)
            self.assertEqual((flag, loss), target)
            self.assertEqual(boundaries(m), target)
            for h in (flag-1, flag, loss-1, loss):
                r = crosscheck(counts(h), frame="phi+", family=m)
                self.assertAlmostEqual(r["first_zero_matched"], zero, places=9)
                self.assertEqual(r["decision"], "positive" if h < flag else "incompatible")
                self.assertEqual(r["sensitivity"]["at_joint_fit"],
                                 "positive" if h < loss else "undecided")
