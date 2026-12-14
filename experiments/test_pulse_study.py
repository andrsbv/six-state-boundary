"""Numerical cross-checks, separate from the rational certificates in pulse.py."""
from itertools import product
from math import cos, exp, pi, radians, sin, sqrt
import unittest

import numpy as np
from scipy.fft import irfft, rfft
from scipy.linalg import expm
from scipy.stats import norm

import pulse
from test_xy_study import I, X, Y, Z, density

ALPHA = pi/60
OUT = list(product((1, -1), repeat=2))
SCORES = np.array([27, -27, 73, -73])
N = 9_000_000
ZZ = np.kron(Z, Z)


def gate(delta, phi):
    return expm(-.5j*(pi+delta)*(Y*cos(phi)+X*sin(phi)))


def observe(h, theta, delta=None, phi=0.):
    """Apply the physical unitary, project onto both raw signs, then relabel."""
    u = np.kron(I, I if delta is None else gate(delta, phi))
    rho = u @ density(h) @ u.conj().T
    readout = np.kron(X, Y*cos(theta)+X*sin(theta))
    eye = np.eye(4)
    sign = 1 if delta is None else -1
    return np.array([np.trace((eye+sign*z*ZZ) @ (eye+x*readout) @ rho).real/4
                     for z, x in OUT])


def prob_b(law, threshold, length=2**21):
    """Numerical circular convolution on the integer lattice (score+73)/2."""
    poly = np.zeros(74)
    poly[(SCORES+73)//2] = law
    mean = N*(np.arange(74) @ poly)
    left = int(mean)-length//2
    # Bound the aliasing tail, independently of floating point roundoff.
    if 2*exp(-2*(length//2-1)**2/(N*73**2)) > 1e-15:
        raise ValueError("convolution window too small")
    start = (threshold+73*N+1)//2
    if not left < start < left+length:
        raise ValueError("threshold outside window")
    mass = irfft(rfft(poly, length)**N, length)
    return np.roll(mass, -left)[start-left:].sum()


def threshold_check():
    row = pulse.record(3000, 0)
    results = {}
    for name, p, cut in (("fair", .5, row["fair_first_b"]),
                         ("balanced", row["pulse_ppm"]/1e6, row["first_b"])):
        probs = []
        for h, theta in [(3881, pi/180), (3962, -ALPHA)]:
            law = (1-p)*observe(h, theta) + p*observe(h, theta, ALPHA)
            probs.append(prob_b(law, cut))
        results[name] = np.array([1-probs[0], probs[1]])
    return results


class TestPulseStudy(unittest.TestCase):
    def test_exact_raw_skip_mixture(self):
        for h, theta, delta, phi in product((3881, 3962), (-ALPHA, 0., .019),
                                           (-.08, -.023, 0., .04, .08), (-.00005, 0., .00004)):
            physical = observe(h, theta, delta, phi)
            reflected = observe(h, 2*phi-theta)
            missed = observe(h, theta)[[2, 3, 0, 1]]
            w = sin(delta/2)**2
            np.testing.assert_allclose(physical, (1-w)*reflected+w*missed, atol=2e-15, rtol=0)

    def test_same_gate_fidelity_on_all_six_inputs(self):
        g = radians(.002)
        # The mean over the six Pauli eigenstates equals the qubit Haar mean.
        for delta, phi in ((2*g, 0), (-2*g, 0), (0, g), (0, -g)):
            relative = Y @ gate(delta, phi)
            errors = []
            for axis in (X, Y, Z):
                _, basis = np.linalg.eigh(axis)
                errors.extend(abs((basis.conj().T @ relative @ basis)[[0, 1], [1, 0]])**2)
            self.assertAlmostEqual(np.mean(errors), 2*sin(g)**2/3, delta=1e-18)

    def test_corners_and_interior_of_all_boxes(self):
        rng = np.random.default_rng(24107)
        for d, g in product(pulse.ROTATIONS, pulse.PHASES):
            scales = [ALPHA, radians(d/1000), radians(g/1e6)]
            angles = np.vstack([list(product((-1, 1), repeat=3)), rng.uniform(-1, 1, (3, 3))])
            for ppm in set((500000, pulse.balanced_ppm(d))):
                p = ppm/1e6
                a, b, low, high, limit = map(float, pulse.envelope(d, g, ppm))
                cutoff, lower = pulse.rule(d, g, ppm)
                self.assertEqual(cutoff, int(np.ceil(50*N*(a+b)/2)))
                ref = norm.cdf((b-a)*sqrt(N/high)/2) - .56*limit/sqrt(N*low)
                self.assertLessEqual(float(lower), ref)
                self.assertLess(ref-float(lower), .000003)
                for h, (theta, delta, phi) in product((3881, 3962), angles*scales):
                    law = (1-p)*observe(h, theta)+p*observe(h, theta, delta, phi)
                    score = SCORES/50
                    mean = law @ score
                    variance = law @ (score-mean)**2
                    self.assertTrue(mean <= a+2e-15 if h == 3881 else mean >= b-2e-15)
                    self.assertTrue(low-2e-15 <= variance <= high+2e-15)
                    self.assertLessEqual(abs(score-mean).max(), limit+2e-15)

    def test_mixtures_hide_the_choice_even_with_history(self):
        for g in (*pulse.PHASES, 1969, 1970):
            phi = radians(g/1e6)
            mixtures = {}
            for use in (False, True):
                delta = 0 if use else None
                first = observe(3881, phi, delta, phi)
                second = (observe(3962, -ALPHA, delta, -phi) +
                          observe(3962, ALPHA-2*phi, delta, -phi))/2
                mixtures[use] = np.stack((first, second))
            np.testing.assert_allclose(mixtures[True], mixtures[False], atol=1e-15, rtol=0)
            a, b = mixtures[False]
            for record in product(range(4), repeat=3):
                p, use = np.ones(2), True
                for outcome in record:
                    p *= mixtures[use][:, outcome]
                    use = OUT[outcome][1]*OUT[outcome][0] == 1
                np.testing.assert_allclose(p, np.prod(mixtures[False][:, record], axis=1),
                                           atol=1e-15, rtol=0)
            # Compare the path scores and the resulting ceiling to a direct
            # finite-difference calculation on the physical endpoint laws.
            c, s = map(float, pulse.score_constants(g))
            width = 81/250000
            for f in np.linspace(0, 1, 51):
                path = a+f*(b-a)
                score = (b-a)/(width*path)
                self.assertLessEqual(abs(score).max(), c+1e-11)
                self.assertLessEqual(path @ score**2, s*s+1e-11)
            gaussian = norm.cdf(s*sqrt(N+1)*width/2)+(c+1.596*s)*25*width/48
            self.assertTrue(gaussian <= float(pulse.upper(g)) < gaussian+.00004)

    def test_nine_million_pairs(self):
        row = pulse.record(3000, 0)
        results = threshold_check()
        for name, values in results.items():
            self.assertTrue(np.all(values > float(row[name+"_lo"])))
        self.assertLess(results["fair"].mean(), float(pulse.fair_threshold_upper()))
        self.assertGreater(results["balanced"].mean()-results["fair"].mean(), .0055)


if __name__ == "__main__":
    for arm, values in threshold_check().items():
        print(f"{arm:>9}  A={values[0]:.8f}  B={values[1]:.8f}  mean={values.mean():.8f}")
