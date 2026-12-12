"""Corollary 1 of arXiv:2612.06566 on the physical half cube.

All quantities here refer to known probabilities. Measurements with sampling
uncertainty belong in evidence.py. See docs/geometry.md for the reduction.
"""
from math import fsum, isfinite, sqrt

THRESHOLD = (5 - sqrt(5)) / 10
EPS = 1e-12


def margins(q):
    """Evaluate the polynomials even at unphysical corners of a confidence box."""
    total = fsum(q)
    return tuple((1 - total + t) ** 2 - t * (1 - t) for t in q)


def channel(q):
    """Summarize a physical channel, in X,Y,Z matched-basis error order."""
    q = tuple(q)
    if len(q) != 3 or any(isinstance(x, bool) or not isinstance(x, (float, int))
                          or not isfinite(x) or not 0 <= x <= 0.5 for x in q):
        raise ValueError("expected three finite probabilities in [0, 0.5]")
    h = fsum(q) / 2
    if max(q) > h + EPS:
        raise ValueError("unphysical rates: largest error exceeds sum of other two")
    values = margins(q)
    d = max(values)
    side = "boundary" if abs(d) <= EPS else ("positive" if d > 0 else "negative")
    return {
        "rates": q, "mean": 2 * h / 3,
        "pauli_IXYZ": (1 - h, *(max(0, h - x) for x in q)),
        "margins_XYZ": values, "margin": d, "side": side,
        "maximizers": [b for b, v in zip("XYZ", values) if d - v <= EPS],
    }


def envelope(mean):
    """Sharp range of D over every physical triple with the specified mean."""
    if isinstance(mean, bool) or not isinstance(mean, (int, float)) or not 0 <= mean <= .5:
        raise ValueError("expected a finite mean in [0, 0.5]")
    total = 3 * mean
    cap = min(.5, total / 2)
    low = channel((mean,) * 3)
    high = channel((max(0, total - 2 * cap), cap, cap))
    dmin, dmax = low["margin"], high["margin"]
    if dmin > EPS:
        regime = "all-positive"
    elif dmax < -EPS:
        regime = "all-negative"
    elif dmax <= EPS:
        regime = "nonpositive-with-boundary"
    elif dmin >= -EPS:
        regime = "nonnegative-with-boundary"
    else:
        regime = "both-signs"
    # Positive root in the feasible interval of max(q_i), when it exists.
    t0 = None
    if dmin <= EPS and dmax >= -EPS:
        b = 1 - 2 * total
        t0 = (-b + sqrt(max(0, b*b - 8*(1-total)**2))) / 4
    return {"mean": mean, "range": (dmin, dmax), "regime": regime,
            "zero_at_max_error": t0, "min_example": low["rates"],
            "max_example": high["rates"]}
