"""Compare a local outcome across two mismatched settings of the partner.

The family reserves six contrasts for each of two tables. The two counts
within a contrast refer to independent samples, not paired observations.
See docs/marginal-plan.md for the locked comparisons and limitations.
"""
from .crossbasis import _limits, _validate

FAMILY = 12
RISK = .01
TAIL = RISK / (2 * FAMILY)


def _collapse(cells, side):
    a, b, c, d = cells
    return (a+b, c+d) if side == 0 else (a+c, b+d)


def marginals(table):
    """Return six prespecified contrasts from an aggregate settings table.

    An upper endpoint of None in a computed interval means positive infinity.
    Unobserved contrasts have no interval. A degenerate support gives [0, ∞].
    The values of XX, YY and ZZ play no role in the contrasts.
    """
    _validate(table)
    rows = []
    for side, station in enumerate(("first", "second")):
        for axis in "XYZ":
            pairs = [axis+p if side == 0 else p+axis for p in "XYZ" if p != axis]
            counts = [_collapse(table[key], side) if key in table else None for key in pairs]
            item = dict(station=station, axis=axis, settings=pairs, counts=counts,
                        delta_pp=None, odds=None, status="missing")
            rows.append(item)
            if None in counts:
                continue
            (a, b), (c, d) = counts
            # The two input totals may reach 10^7 EACH, so the conditional
            # support has at most 10^7 + 1 points even after pooling.
            interval, needed = _limits(a, b, c, d, TAIL)
            delta = 100 * (a*d-b*c) / ((a+b)*(c+d))
            status = "uninformative" if interval == (0., None) else (
                "different" if needed > 1 else "contains_one")
            item.update(delta_pp=delta, odds=interval, status=status)
    return {"schema": "sixstate.marginals.v1", "family": FAMILY, "risk": RISK,
            "tail": TAIL, "contrasts": rows}
