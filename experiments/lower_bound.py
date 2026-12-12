"""Conditional lower bounds on the expected cost of strict declarations.

Apply Kaufmann, Cappe and Garivier (JMLR 2016), Lemma 1, to an event
defined by a stopped procedure. This is separate from Monte Carlo.
"""
from decimal import Decimal as D, localcontext

from study import CASES

# Nearby physical points on the opposite side. Found by approximately
# equalizing the three KL divergences while shifting the rates to the
# boundary, then rounding into the opposite side. Only feasibility matters.
ALTERNATIVES = {
    "A": ("0.276393",) * 3,
    "B": ("0.238059", "0.288582", "0.338973"),
    "C": ("0.253039", "0.283150", "0.313243"),
    "E": ("0.276394",) * 3,
}


def bern_kl(p, r):
    return p * (p/r).ln() + (1-p) * ((1-p)/(1-r)).ln()


def physical_margin(v):
    h = sum(v)/2
    if len(v) != 3 or any(not 0 < q <= min(h,D("0.5")) for q in v):
        raise ValueError("Expected three positive physical half-cube rates")
    return max((1-sum(v)+q)**2-q*(1-q) for q in v)


def bound(case, power="0.95", risk="0.01"):
    with localcontext() as ctx:
        ctx.prec = 55
        power, risk = D(power), D(risk)
        if not 0 < risk < power < 1:
            raise ValueError("Require 0 < risk < power < 1")
        q = tuple(D(str(p)) for p in CASES[case])
        r = tuple(map(D, ALTERNATIVES[case]))
        margin = physical_margin(r)
        if margin * physical_margin(q) >= 0:
            raise ValueError("Expected a strict opposite-side alternative")
        c = max(bern_kl(a,b) for a,b in zip(q,r))
        return r, margin, c, bern_kl(power,risk) / c


if __name__ == "__main__":
    print("case,alt_qx,alt_qy,alt_qz,alt_score,max_kl_nats,expected_pairs_lower_bound")
    for case in ALTERNATIVES:
        rates, score, cost, lower = bound(case)
        print(case, *rates, f"{score:.12f}", f"{cost:.14f}", f"{lower:.6f}", sep=",")
