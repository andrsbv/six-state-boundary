"""Check the post hoc quantum bound with full complex matrices and decimals."""
from decimal import Decimal, localcontext
from fractions import Fraction
import unittest

import numpy as np

from detection import discriminate
from quantum_limit import SCALE, accuracy_ceiling, fidelity_floor, power_floor
from test_xy_study import density


def sqrt_psd(rho):
    values, vectors = np.linalg.eigh(rho)
    return (vectors*np.sqrt(values)) @ vectors.conj().T


def root_fidelity(rho, sigma):
    return np.linalg.svd(sqrt_psd(rho) @ sqrt_psd(sigma), compute_uv=False).sum()


class TestQuantumLimit(unittest.TestCase):
    def test_full_matrix_and_small_copy_optimum(self):
        for a, b in [(0, 0), (0, 5000), (3921, 3922), (5000, 815), (1, 2)]:
            rho, sigma = density(a), density(b)
            floor = fidelity_floor(a, b)
            self.assertEqual(floor, fidelity_floor(b, a))
            self.assertAlmostEqual(root_fidelity(rho, sigma), floor/SCALE, delta=2e-15)
            ra = rb = np.ones((1, 1))
            for t in (1, 2, 3):
                ra, rb = np.kron(ra, rho), np.kron(rb, sigma)
                helstrom = .5+.25*np.abs(np.linalg.eigvalsh(ra-rb)).sum()
                self.assertLessEqual(helstrom, float(accuracy_ceiling(a, b, t))+1e-14)
                self.assertAlmostEqual(root_fidelity(ra, rb), (floor/SCALE)**t, delta=5e-15)
        self.assertEqual(accuracy_ceiling(5000, 5000, 9_000_000), Fraction(1, 2))

    def test_outward_rounding_at_nine_million(self):
        with localcontext() as ctx:
            ctx.prec = 75
            # Use physical correlations rather than integer counts.
            x, y = Decimal(".015684"), Decimal(".015688")
            f = Decimal(0)
            for u, v in [(Decimal("1.46"), Decimal(".92")), (Decimal(".54"), 0)]:
                c = u*u-v*v
                f += ((u*u+v*v+x*y+((c-x*x)*(c-y*y)).sqrt())/8).sqrt()
            n = 9_000_000
            lower = Decimal(fidelity_floor(3921, 3922))/SCALE
            self.assertTrue(0 <= f-lower < Decimal("2e-30"))
            bound = (1+(1-f**(2*n)).sqrt())/2
            cap = accuracy_ceiling(3921, 3922, n)
            exact_cap = Decimal(cap.numerator)/cap.denominator
            self.assertTrue(0 <= exact_cap-bound < Decimal("1e-20"))
            self.assertLess(cap, Fraction(50338, 100000))
            # Measuring every copy in XY is an attainable strategy.
            feasible = discriminate(n, 3921, 3922)["accuracy"]
            self.assertGreater(feasible, .50239)
            self.assertLess(feasible, float(cap))

    def test_round_down_and_input_limits(self):
        for units in (0, 1, SCALE//3, SCALE-1, SCALE):
            for n in (0, 1, 5, 19):
                self.assertLessEqual(Fraction(power_floor(units, n), SCALE),
                                     Fraction(units, SCALE)**n)
        for args in [(1, 2, 0), (1, -1, 2), (1, 2, True), (5001, 1, 1)]:
            with self.assertRaises(ValueError):
                accuracy_ceiling(*args)
        with self.assertRaises(ValueError):
            power_floor(SCALE, -1)
