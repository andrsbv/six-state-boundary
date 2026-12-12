"""Analytic check on the naive plug-in rule using the binomial count law.

The summation is exact in count space and evaluated in float64. It gives a
bracket for P(estimated score > 0). Its width is at most the probability of
leaving the half cube, up to floating-point error. This is unrelated to the
controlled sequential decision in study.py. No quantum hardware is involved.
"""
import math

import numpy as np
from scipy.stats import binom

from study import CASES


def positive_probability(q, n=1000):
    if n <= 0 or min(q) < 0 or max(q) > 0.5 or len(q) != 3:
        raise ValueError("Three probabilities in [0,.5] and n > 0 required.")
    levels = np.arange(n // 2 + 1)
    pmf = binom.pmf(levels[None,:], n, np.asarray(q)[:,None])
    cdf = np.cumsum(pmf, axis=1)
    mass = 0.
    # Partition by the first largest count. On [0,.5]^3 the corresponding
    # margin is maximal. If m is this count and k,l the other two, a positive
    # score is equivalent to k+l <= n-1-floor(sqrt(m*(n-m))).
    for i in range(3):
        j,k = (a for a in range(3) if a != i)
        for m in range(n//2 + 1):
            ceiling = n - 1 - math.isqrt(m*(n-m))
            a = levels[:min(m - int(j<i),ceiling)+1]
            bmax = np.minimum(m - int(k<i), ceiling - a)
            use = bmax >= 0
            mass += pmf[i,m] * np.dot(pmf[j,a[use]], cdf[k,bmax[use]])
    # Bonferroni over the three empirical rates above 1/2.
    tail_bound = float(binom.sf(n//2, n, np.asarray(q)).sum())
    return float(mass), tail_bound


if __name__ == "__main__":
    print("case,positive_mass_inside_half_cube,omitted_probability_bound")
    for name, q in CASES.items():
        mass, tail = positive_probability(q)
        print(f"{name},{mass:.12f},{tail:.4g}")
