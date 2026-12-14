"""Independent matrix, adaptive-tree and probability checks for paired readout."""
import csv
from fractions import Fraction
import itertools
from math import ceil, sqrt
import unittest

import numpy as np
from scipy.stats import binom, norm

from parity import (BUDGETS, EVENTS, FLIPS, GAPS, OUTPUT, cdf_upper, event_ceiling,
                    event_grid, grid, separable_ceiling)
from test_xy_study import I, X, Y, Z, density

EYE = np.eye(4)
XY = np.kron(X, Y)
ZZ = np.kron(Z, Z)
SIGNS = (1, -1)


def reference(n, a, b, flip):
    """Floating cross-check. Sum over the minus group, tail over the plus group."""
    t = 0.46*(1-2*flip/100)
    label = (1+t)/2
    slack = ceil(10*sqrt(n)/3)
    q = np.rint(n*np.array([label, 1-label])).astype(int)-slack
    miss = binom.cdf(q[0]-1, n, label)+binom.sf(n-q[1], n, label)
    ps = np.array([.5*(1+(h/250000)/(1+t*np.array(SIGNS))) for h in (a, b)])
    # Compute the cut directly on an unreduced scale, including exact ties.
    contrast = Fraction(46, 100)*(1-Fraction(2*flip, 100))
    midpoint = Fraction(a+b, 500000)
    weights = [int(10000*(1-z*contrast)) for z in SIGNS]
    threshold = ceil(sum(w*int(m)*(1+midpoint/(1+z*contrast))/2
                         for z, w, m in zip(SIGNS, weights, q)))
    choose_b = []
    for plus, minus in ps:
        # Each truncated binomial tail is at most exp(-48) by Hoeffding.
        radius = ceil(sqrt(24*q[1]))+1
        j = np.arange(int(q[1]*minus)-radius, int(q[1]*minus)+radius+1)
        cut = -((j*weights[1]-threshold)//weights[0])
        choose_b.append(np.sum(binom.pmf(j, q[1], minus)*binom.sf(cut-1, q[0], plus)))
    return .5+(1-miss)*(choose_b[1]-choose_b[0])/2, miss


class TestParityStudy(unittest.TestCase):
    def test_joint_measurement_is_physical_and_nonseparable(self):
        np.testing.assert_array_equal(XY@ZZ, ZZ@XY)
        projectors = {(z, x): (EYE+z*ZZ)@(EYE+x*XY)/4
                      for z, x in itertools.product(SIGNS, repeat=2)}
        np.testing.assert_allclose(sum(projectors.values()), EYE)
        for key, p in projectors.items():
            np.testing.assert_allclose(p.conj().T, p)
            np.testing.assert_allclose(p@p, p)
            self.assertEqual(np.linalg.matrix_rank(p), 1)
            marginal = np.trace(p.reshape(2, 2, 2, 2), axis1=1, axis2=3)
            np.testing.assert_allclose(marginal, I/2)
            for other, q in projectors.items():
                if key != other:
                    np.testing.assert_allclose(p@q, 0)
        for gap, flip in itertools.product(GAPS, FLIPS):
            for h in [(7843-gap)//2, (7843+gap)//2]:
                rho = density(h)
                self.assertGreater(np.linalg.eigvalsh(rho).min(), 0.)
                for (z, x), p in projectors.items():
                    r = flip/100
                    observed = (1-r)*p+r*projectors[-z, x]
                    target = (1+.46*(1-2*r)*z+(h/250000)*x)/4
                    self.assertAlmostEqual(np.trace(rho@observed), target, places=14)

    def test_all_frozen_probabilities(self):
        with OUTPUT.open(encoding="ascii") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual({(int(r["copies"]), int(r["gap"]), int(r["flip_percent"]))
                          for r in rows}, set(itertools.product(BUDGETS, GAPS, FLIPS)))
        self.assertEqual(len(rows), 72)
        self.assertEqual(grid(), OUTPUT.read_text(encoding="ascii"))
        separated = 0
        for row in rows:
            n, a, b, r = [int(row[k]) for k in ("copies", "a", "b", "flip_percent")]
            value, miss = reference(n, a, b, r)
            self.assertAlmostEqual(float(row["pair_lo"]), value, delta=1e-9)
            self.assertAlmostEqual(float(row["miss_hi"]), miss, delta=2e-18)
            self.assertLessEqual(float(row["pair_hi"])-float(row["pair_lo"]), 2e-12)
            self.assertLessEqual(value, float(row["unrestricted_hi"])+1e-9)
            if r == 50:
                self.assertLess(value, float(row["xy_lo"]))
            if row["comparison"] == "separated":
                separated += 1
                self.assertGreater(value, float(row["adaptive_separable_hi"])+1e-9)
        self.assertEqual(separated, 37)

    def test_decision_event_ceiling_and_all_comparisons(self):
        self.assertEqual(event_grid(), EVENTS.read_text(encoding="ascii"))
        with EVENTS.open(encoding="ascii") as f:
            caps = {(int(d["copies"]), int(d["gap"])): float(d["event_hi"])
                    for d in csv.DictReader(f)}
        self.assertEqual(set(caps), set(itertools.product(BUDGETS, GAPS)))
        # Direct numerical integration of the reference normal CDF with
        # the rational envelope for its density at zero.
        from scipy.integrate import quad
        for (n, gap), hi in caps.items():
            delta = gap/250000
            z = 1.002*sqrt(n+1)*delta/2
            penalty = (2+2*.798*1.002)*(1+ceil(np.log2(n)))*delta/48
            area = quad(lambda t: np.exp(-t*t/2), 0., z)[0]
            self.assertGreaterEqual(hi, norm.cdf(z)+penalty)
            self.assertAlmostEqual(hi, .5+.399*area+penalty, delta=1e-9)
        wins = recovered = losses = 0
        with OUTPUT.open(encoding="ascii") as f:
            for row in csv.DictReader(f):
                hi = caps[int(row["copies"]), int(row["gap"])]
                self.assertLessEqual(hi, float(row["adaptive_separable_hi"]))
                self.assertGreaterEqual(hi, float(row["xy_hi"]))
                if float(row["pair_lo"]) > hi:
                    wins += 1
                    recovered += int(row["comparison"] == "inconclusive")
                    self.assertLess(int(row["flip_percent"]), 50)
                else:
                    self.assertEqual(int(row["flip_percent"]), 50)
                    self.assertLess(float(row["pair_hi"]), float(row["xy_lo"]))
                    losses += 1
        self.assertEqual((wins, recovered, losses), (54, 17, 18))
        for numerator in range(201):
            z = Fraction(numerator, 100)
            self.assertGreaterEqual(float(cdf_upper(z)), norm.cdf(float(z)))

    def test_shifted_score_for_adaptive_thresholds(self):
        # Compute every transcript in a non-IID tree. Choose each angle
        # using only past signs, independently of the true parameter.
        for n in (3, 7, 11):
            path = np.arange(2**n)
            prob, score = np.ones_like(path, dtype=float), np.zeros_like(path, dtype=float)
            for i in range(n):
                angle = 1.5 + .35*np.sin(path % (2**i))
                sign = 1-2*((path >> i) % 2)
                w = sign*np.sin(angle)
                factor = 1+sign*.46*np.cos(angle)+.015686*w
                prob *= factor/2
                score += w/factor
            self.assertAlmostEqual(prob.sum(), 1.)
            self.assertAlmostEqual(prob@score, 0.)
            c = 1.002*sqrt(n+1)
            penalty = (2+2*.798*1.002)*(1+ceil(np.log2(n)))/24
            for l in np.linspace(-3*c, 3*c, 31):
                observed = prob@np.maximum(score-l, 0)
                upper = c*norm.pdf(l/c)-l*norm.sf(l/c)+penalty
                self.assertLessEqual(observed, upper)

    def test_separable_effect_scores(self):
        # Include mixed product effects, the extremal Pauli axes and random
        # directions. Direct matrix derivatives supply the observed scores.
        rng = np.random.default_rng(7783)
        directions = rng.normal(size=(400, 2, 3))
        directions /= np.linalg.norm(directions, axis=2, keepdims=True)
        directions[:200] *= rng.uniform(size=(200, 2, 1))
        axes = np.concatenate([np.eye(3), -np.eye(3)])
        balanced = np.array(list(itertools.product(axes, repeat=2)))
        for a, b in np.concatenate([directions, balanced]):
            left = I+sum(x*s for x, s in zip(a, [X, Y, Z]))
            right = I+sum(x*s for x, s in zip(b, [X, Y, Z]))
            effect = np.kron(left, right)
            slope = np.trace(XY@effect).real/4
            for h in (0, 3921, 4042):
                prob = np.trace(density(h)@effect).real
                self.assertLessEqual(abs(slope/prob), 2.)
                self.assertLessEqual(slope**2/prob, 2-prob+1.002**2-1)

    def test_adaptive_product_tree_and_tightness_checks(self):
        # One qubit measured along X, the other in a history-dependent XY
        # direction. Parity is sufficient for each selected axis pair.
        a, b = 3881, 3962
        for depth in (1, 3, 7, 10):
            probs = np.ones((2, 1))
            for k in range(depth):
                angle = np.pi/2 + .16*np.sign(probs[0]-probs[1])
                corr = .46*np.cos(angle)+np.outer([a/250000, b/250000], np.sin(angle))
                probs = np.hstack([probs*(1+corr)/2, probs*(1-corr)/2])
            np.testing.assert_allclose(probs.sum(axis=1), 1)
            observed = np.max(probs, axis=0).sum()/2
            self.assertLessEqual(observed, float(separable_ceiling(depth, a, b)))
            self.assertLessEqual(observed, float(event_ceiling(depth, a, b)))
        # The bound in the paper uses conservative rational constants.
        self.assertLess(sqrt(2/np.pi), .798)
        self.assertLess(2/np.sqrt(2*np.pi*np.e), .5)
        self.assertLess(1+(.016168**2)/((1-4*.46**2)*(1-.46-.016168)), 1.002**2)
