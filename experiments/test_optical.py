"""Independent cell-level LP oracle, tail probabilities and method sensitivity."""
import csv
import itertools
import json
import subprocess
import shutil
import unittest

import numpy as np
from scipy.optimize import linprog
from scipy.stats import binom

from optical import SOURCE, exact, report, verify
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


@unittest.skipUnless(shutil.which("node"), "Node required for cross-language checks")
class BrowserMath(unittest.TestCase):
    def run_node(self, script, data):
        js = 'const o=require("./docs/optics.js"),d=JSON.parse(require("fs").readFileSync(0,"utf8"));'
        return json.loads(subprocess.check_output(["node", "-e", js+script],
                                                  cwd=SOURCE.parents[1], input=json.dumps(data),
                                                  text=True))

    def test_binomial_endpoints(self):
        pairs = [[k, n] for n in (0, 1, 11, 27, 520, 10_000, 312_317, 10_000_000)
                 for k in sorted({0, min(1,n), n//4, n//2, n*7//8, max(0,n-1), n})]
        values = self.run_node("""
        console.log(JSON.stringify(d.map(([k,n])=>[o.interval(k,n,"kl"),o.interval(k,n,"cp")])));
        """, pairs)
        for (k,n), (kl,cp) in zip(pairs, values):
            np.testing.assert_allclose(kl, _band(k, n), atol=1e-10, rtol=0)
            np.testing.assert_allclose(cp, exact(k, n), atol=1e-10, rtol=0)

    def test_independent_report_and_tampering(self):
        with SOURCE.open() as f:
            table = read_table(f)
        rng = np.random.default_rng(51030)
        cases = [[table, "phi-", g] for g in [1, 1.17, 1.185, 1.2]]
        for frame in ("phi+", "phi-", "psi+", "psi-"):
            for n in (1, 20, 101, 7000, 10_000_000):
                for g in (1, 1.4, 17):
                    sample = [rng.multinomial(n, rng.dirichlet([3]*4)).tolist() for _ in "XYZ"]
                    cases.append([sample, frame, g])
        output = self.run_node("""
          console.log(JSON.stringify(d.map(([rows,f,g])=>o.prepare(rows,f).report(g))));
        """, cases)
        for case, r in zip(cases, output):
            self.assertEqual(case[1], r["frame"])
            self.assertEqual(case[2], r["gamma"])
            verify(r)
        output[1]["methods"]["kl"]["balanced"]["decision"] = "positive"
        output[3]["methods"]["cp"]["pooled"]["margin"][1] += .01
        del output[0]["methods"]["cp"]
        output[2]["gamma"] = 1
        for r in output[:4]:
            with self.assertRaises(ValueError):
                verify(r)


if __name__ == "__main__":
    unittest.main()
