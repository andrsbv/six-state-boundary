"""Independent log-factorial evaluation on the full conditional support."""
from math import log
import unittest

import numpy as np
from scipy.special import gammaln, logsumexp

from marginal_study import DEST, ROOT, render
from sixstate.crossbasis import read_settings
from sixstate.marginals import TAIL, marginals


def full_support(cells, odds):
    (a, b), (c, d) = cells
    x = np.arange(max(0, a-d), min(a+b, a+c)+1, dtype=float)
    weights = (x*log(odds) - gammaln(x+1) - gammaln(a+b-x+1)
               - gammaln(a+c-x+1) - gammaln(d-a+x+1))
    return x, np.exp(weights - logsumexp(weights))


class PublishedMarginalTests(unittest.TestCase):
    def test_reference(self):
        self.assertEqual(DEST.read_text(encoding="utf-8"), render())

    def test_inclusive_limits(self):
        seen = 0
        for name in ("waterloo", "toronto"):
            with (ROOT / f"examples/{name}.csv").open() as f:
                table = read_settings(f)
            for row in marginals(table)["contrasts"]:
                if row["odds"] is None:
                    continue
                seen += 1
                for tail, theta in enumerate(row["odds"]):
                    x, p = full_support(row["counts"], theta)
                    a = row["counts"][0][0]
                    prob = p[x <= a if tail else x >= a].sum()
                    self.assertAlmostEqual(prob, TAIL, delta=5e-11)
        self.assertEqual(seen, 10)
