"""Independent optimization checks of the closed-form sensitivity formulas."""
import itertools
import sys
import unittest
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, linprog

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sixstate import sensitivity
from sixstate.model import THRESHOLD


def score(q):
    # Evaluate the source criterion directly in Bell weights.
    p = q.sum()/2-q
    a = 1-q.sum()/2
    return np.max((a-p)**2-(a+p)*(1-a-p))


def face_lp(q):
    """Minimize the radius over each of the three fixed-sum boundary faces."""
    total = q.sum()
    cap = min(total/2, .5)
    threshold = brentq(lambda t: score(np.array([t, (total-t)/2, (total-t)/2])),
                       total/3, cap)
    distance = []
    for axis in range(3):
        # Variables x,y,z,r. Impose both inequalities for |x_i-q_i| <= r.
        limits = [(0., min(cap, threshold))]*3+[(0., None)]
        limits[axis] = (threshold, threshold)
        result = linprog([0., 0., 0., 1.],
                         A_ub=np.column_stack([np.vstack([np.eye(3), -np.eye(3)]), -np.ones(6)]),
                         b_ub=np.r_[q, -q], A_eq=[[1., 1., 1., 0.]], b_eq=[total],
                         bounds=limits, method="highs")
        if not result.success:
            raise AssertionError(result.message)
        distance.append(result.fun)
    return min(distance)


class NumericalGeometry(unittest.TestCase):
    def test_independent_bisection_and_face_optimization(self):
        rng = np.random.default_rng(4129)
        samples = [np.array(q) for q in itertools.permutations([.2, .32, .32])]
        for mean in np.linspace(THRESHOLD+.0001, 1/3-.0001, 12):
            cap = 1.5*mean
            samples += [cap*(1-w) for w in rng.dirichlet(np.ones(3), size=6)]
            samples.append(np.full(3, mean))
        for q in samples:
            w = sensitivity(q.tolist())
            shift = brentq(lambda d: score(q+d), -min(q), .5-max(q))
            self.assertAlmostEqual(w["free"]["radius"], abs(shift), places=10)
            self.assertAlmostEqual(w["fixed"]["radius"], face_lp(q), places=9)
