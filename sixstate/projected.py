"""Sign bounds at the 11 predeclared equal-size looks in docs/protocol.md."""
from math import log, sqrt

from .evidence import RISK, TOL
from .model import margins

GRID = tuple(1000 << i for i in range(11))


def projected(totals, errors):
    """Simultaneous margin band on the fixed grid, using no optional dependencies."""
    if len(totals) != 3 or len(errors) != 3 or any(
            type(k) is not int for k in (*totals, *errors)):
        raise ValueError("expected integer totals and errors in X, Y, Z order")
    n = totals[0]
    if n not in GRID or any(k != n for k in totals):
        raise ValueError("projected requires equal totals of 1000 * 2^k, k = 0 through 10")
    if any(k < 0 or k > n for k in errors):
        raise ValueError("each error count must be between 0 and the total")
    x = tuple(k/n for k in errors)
    r = sqrt(log(12*len(GRID)/RISK) / (2*n))
    lo = tuple(max(0., p-r) for p in x)
    hi = tuple(min(.5, p+r) for p in x)
    out = {"totals": tuple(totals), "errors": tuple(errors), "pairs": 3*n,
           "method": "projected", "risk": RISK, "interval": None,
           "decision": "incompatible", "radius": r}
    if any(lo[i] > hi[i] or lo[i] > hi[i-1]+hi[i-2]+1e-13 for i in range(3)):
        return out

    # The projection uses the gradient at the true (fixed) rates in the proof.
    # The observations only provide an upper bound on that gradient's norm.
    widths = [r*sqrt((1-2*lo[i])**2 + 8*(1-lo[i-1]-lo[i-2])**2) for i in range(3)]
    empirical = margins(x)
    lower = max(d-w for d, w in zip(empirical, widths)) - 5*r*r
    upper = max(d+w for d, w in zip(empirical, widths))
    out.update(interval=(lower, upper), decision=(
        "positive" if lower > TOL else "negative" if upper < -TOL else "undecided"))
    return out
