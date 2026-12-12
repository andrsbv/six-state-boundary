"""Distance in maximum per-axis change to D=0 for a specified physical channel.

The witnesses solve two deterministic optimization problems. They are not
statistical confidence limits for empirical rates. See docs/sensitivity.md.
"""
from math import fsum, sqrt

from .model import EPS, THRESHOLD, channel, envelope


def _witness(q, target):
    rates = tuple(max(0., min(.5, x)) for x in target)
    delta = tuple(y-x for x, y in zip(q, rates))
    return {"radius": max(map(abs, delta)), "rates": rates, "change": delta}


def sensitivity(rates):
    """Return a nearest boundary channel with the mean free and with it fixed.

    All coordinates and radii use fractions. The fixed-mean witness is None
    when no physical channel at that mean lies on the boundary.
    """
    state = channel(rates)
    q, m, d = state["rates"], state["mean"], state["margin"]
    result = {"rates": q, "mean": m, "margin": d, "side": state["side"]}
    if abs(d) <= EPS:
        return dict(result, free=_witness(q, q), fixed=_witness(q, q))

    # All coordinates move by the same signed distance. The rationalized
    # smaller root avoids subtracting nearly equal numbers close to D=0.
    t = max(q)
    b = 4*(1-fsum(q)+t) + 1-2*t
    shift = 2*d/(b + sqrt(max(0., b*b-20*d)))
    result["free"] = _witness(q, (x+shift for x in q))
    result["fixed"] = None
    if not THRESHOLD <= m <= 1/3:
        return result

    root = envelope(m)["zero_at_max_error"]
    if d < 0:
        # Raise a maximum to the threshold and fund it from the other axes.
        axis = q.index(t)
        scale = (fsum(q)-root)/(fsum(q)-t)
        target = [root if i == axis else x*scale for i, x in enumerate(q)]
    else:
        # Transfer all excess mass to axes with available headroom.
        excess = fsum(max(0., x-root) for x in q)
        room = fsum(max(0., root-x) for x in q)
        target = [root if x >= root else x+(root-x)*excess/room for x in q]
    result["fixed"] = _witness(q, target)
    return result
