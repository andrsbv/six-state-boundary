import itertools
import math
import unittest

import numpy as np
from scipy.stats import binom, binomtest

import study as s
from exact_baseline import positive_probability


class Criterion(unittest.TestCase):
    def test_counterexample(self):
        q = np.array([s.CASES["A"],s.CASES["B"],s.CASES["C"]])
        np.testing.assert_allclose(q.mean(axis=1), .28)
        np.testing.assert_allclose(s.pauli(q)[:,0], .58)
        np.testing.assert_allclose(s.score(q), [-.008,.019,.007], atol=1e-13)

    def test_symmetric_boundary(self):
        self.assertAlmostEqual(s.score([s.QSTAR]*3), 0.)
        self.assertGreater(s.score([s.QSTAR-.001]*3), 0.)
        self.assertLess(s.score([s.QSTAR+.001]*3), 0.)

    def test_equation_five_from_random_pauli_weights(self):
        rng = np.random.default_rng(733)
        p = -np.sort(-rng.dirichlet(np.ones(4),size=2000))
        q = 1 - p[:,0:1] - p[:,1:]
        np.testing.assert_allclose(s.pauli(q), p, atol=1e-14)
        a,b = p[:,0:1],p[:,1:]
        np.testing.assert_allclose(s.margins(q),(a-b)**2-(a+b)*(1-a-b),atol=2e-14)

    def test_order_and_monotone_box(self):
        rng = np.random.default_rng(21)
        x = rng.uniform(0,.5,size=(10000,3))
        values = s.margins(x)
        np.testing.assert_allclose(values[:,0]-values[:,1],
                                   (x[:,0]-x[:,1])*(1-2*x[:,2]),atol=1e-14)
        np.testing.assert_allclose(values[np.arange(len(x)),x.argmax(axis=1)],s.score(x))
        self.assertTrue(np.all(s.score(x*.97) >= s.score(x)))

    def test_sign_invariant_to_basis_labels(self):
        for q in s.CASES.values():
            for perm in itertools.permutations(q):
                self.assertAlmostEqual(s.score(q), s.score(perm))

    def test_count_rule_and_analytic_sum_against_brute_force(self):
        q = np.array(s.CASES["B"])
        for n in (3,4,7,8,20):
            counts = np.array(list(itertools.product(range(n//2+1),repeat=3)))
            positive = s.plugin_positive(counts,n)
            mass = binom.pmf(counts,n,q).prod(axis=1)[positive].sum()
            self.assertAlmostEqual(positive_probability(q,n)[0],mass,places=13)
            self.assertTrue(np.array_equal(positive,s.score(counts/n)>1e-12))

    def test_integer_equality_at_the_boundary(self):
        # f_Z = (1-3/13-4/13)^2 - (4/13)*(9/13) = 0.
        self.assertFalse(s.plugin_positive([[3, 4, 4]],13)[0])
        self.assertFalse(s.plugin_positive([[1, 1, 2]],4)[0])
        self.assertTrue(s.plugin_positive([[2, 4, 4]],13)[0])


class Estimation(unittest.TestCase):
    def test_exact_constant_counts(self):
        n = np.array([[30,30,30]])
        for count in (0,30,8):
            k = np.full_like(n,count)
            lo,hi = s.planned_intervals(k,n)
            ref = binomtest(count,30).proportion_ci(1-s.RISK/(3*len(s.LOOKS)))
            np.testing.assert_allclose([lo[0,0],hi[0,0]],[ref.low,ref.high],atol=1e-10)

    def test_mixture_roots_at_endpoints(self):
        n = np.array([100,100])
        lo,hi = s.intervals(np.array([0,100]),n)
        self.assertEqual((lo[0],hi[1]),(0,1))
        self.assertAlmostEqual(hi[0],1-lo[1],places=11)
        self.assertGreater(hi[0],0)

    def test_exact_path_probability_by_dynamic_program(self):
        for p in (.03,.28,.45):
            mass = np.array([1.])
            for n in range(1,61):
                mass = np.convolve(mass,[1-p,p])
                lo,hi = s.intervals(np.arange(n+1),n)
                mass[(lo>p)|(hi<p)] = 0
            self.assertLessEqual(1-mass.sum(), s.RISK/3+1e-12)

    def test_invalid_region_abstains(self):
        decision,_,_,valid = s.decide(np.array([[0,0,450000]]),np.full((1,3),1000000))
        self.assertFalse(valid[0])
        self.assertEqual(int(decision[0]),0)

    def test_budget_and_replay(self):
        for name in s.POLICIES:
            a = s.study("C",name,12,77)
            b = s.study("C",name,12,77)
            self.assertEqual(a,b)
            row, path, example = a
            self.assertEqual(row["wrong"],0)
            self.assertEqual(len(path),len(s.LOOKS))
            for e in path:
                self.assertEqual(e["positive"]+e["negative"]+e["undecided"],12)
            for e in example:
                self.assertEqual(sum(map(int,e["counts"].split("|"))),e["budget"])


if __name__ == "__main__":
    unittest.main()
