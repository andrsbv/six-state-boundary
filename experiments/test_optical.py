"""Independent cell-level LP oracle, tail probabilities and method sensitivity."""
import csv
import itertools
import unittest

import numpy as np
from scipy.optimize import linprog
from scipy.stats import binom

from optical import SOURCE, exact, report
from sixstate.coincidences import _band, _prepare, _region, _summarize, read_table


def solve_cells(axis, gamma):
    """Optimize q directly over unnormalized cell intensities, no gain formula.

    Variables are q, two intensities of errors and two of correct outcomes.
    Each intensity is between one and gamma times the ideal class probability
    (twice the probability of its cell). Conditional fractions yield linear rows.
    """
    q, a, b, c, d = np.eye(5)
    rows, rhs = [], []

    def le(left, right=0.):
        rows.append(left)
        rhs.append(right)

    for u in (a, b):
        le(q-u)
        le(u-gamma*q)
    for v in (c, d):
        le(-q-v, -1)
        le(v+gamma*q, gamma)
    for numer, denom, bounds in [(a+b, a+b+c+d, axis["parity_interval"]),
                                  (a, a+b, axis["error"]["interval"]),
                                  (c, c+d, axis["correct"]["interval"])]:
        le(bounds[0]*denom-numer)
        le(numer-bounds[1]*denom)
    values = []
    for direction in (q, -q):
        result = linprog(direction, A_ub=rows, b_ub=rhs, bounds=[(0, .5)]+[(0, None)]*4,
                         method="highs", options={"primal_feasibility_tolerance": 1e-9})
        if result.status == 2:
            return None
        if not result.success:
            raise AssertionError(result.message)
        values.append(result.x[0])
    return values


class Optical(unittest.TestCase):
    def test_against_independent_cell_programs(self):
        rng = np.random.default_rng(7319)
        with SOURCE.open() as f:
            rows = list(read_table(f))
        rows.extend([[0, 20, 3, 0], [40, 0, 0, 215], [1, 2, 3, 4]])
        for _ in range(44):
            rows.append(rng.multinomial(2700, rng.dirichlet([7, 3, 3, 7])).tolist())
        feasible = 0
        for row in rows:
            # A single repeated axis has an automatic triangle witness.
            # Relabel X to make its expected parity odd under Phi-.
            a, b, c, d = row
            axes = _prepare([(b, a, d, c), row, row], "phi-")
            for g in (1., 1.17, 1.2, 2., 8.):
                oracle = solve_cells(axes[2], g)
                result = _region(axes, g, True)
                if oracle is None:
                    self.assertEqual(result["decision"], "incompatible")
                else:
                    feasible += 1
                    np.testing.assert_allclose(result["box"], [oracle]*3, rtol=0, atol=2e-9)
        self.assertTrue(0 < feasible < len(rows)*5)

    def test_exact_binomial_miss_probabilities(self):
        # Sum the PMF, without Monte Carlo, at representative p and n.
        for n in (1, 11, 64, 200, 1000):
            bands = np.array([_band(k, n) for k in range(n+1)])
            for p in np.r_[np.linspace(0, 1, 101), .00001, .99999]:
                miss = (bands[:, 0] > p) | (bands[:, 1] < p)
                self.assertLessEqual(binom.pmf(np.where(miss)[0], n, p).sum(), .01/9 + 1e-12)

    def test_disjoint_windows_and_regeneration(self):
        with SOURCE.open() as f:
            table = read_table(f)
        kl, cp = [_summarize(_prepare(table, "phi-", f), 1.17)["balanced"]
                  for f in (_band, exact)]
        self.assertEqual((kl["decision"], cp["decision"]), ("negative", "incompatible"))
        self.assertLess(kl["first_zero"], cp["first_feasible"])
        with (SOURCE.parents[1]/"experiments/lavoie-sensitivity.csv").open() as f:
            self.assertEqual(list(map(tuple, csv.reader(f))), list(report()))

    def test_direct_parity_against_bell_vectors(self):
        # Build ideal Bell vectors and Pauli products from scratch.
        from sixstate.coincidences import PARITY
        x = np.array([[0, 1], [1, 0]])
        y = np.array([[0, -1j], [1j, 0]])
        z = np.diag([1, -1])
        for name, s in itertools.product(("phi", "psi"), (1, -1)):
            v = np.array([1, 0, 0, s] if name == "phi" else [0, 1, s, 0])/np.sqrt(2)
            parity = [int(np.real(v @ np.kron(m, m) @ v) < 0) for m in (x, y, z)]
            self.assertEqual(tuple(parity), PARITY[name + ("+" if s == 1 else "-")])


if __name__ == "__main__":
    unittest.main()
