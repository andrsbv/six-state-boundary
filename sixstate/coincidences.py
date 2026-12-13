"""Fixed-table inference with bounded relative gains. See docs/coincidences.md.

Only use preselected aggregate counts. The primary model assumes Bell-diagonal
populations. The pooled comparison drops the within-parity constraints.
Neither calculation is a finite-key bound.
"""
import csv
from math import fsum, isfinite, log, log1p
import re

from .evidence import MAX_N, RISK, TOL
from .model import margins

# Expected parity for each reference Bell state. Y is not interchangeable with X.
PARITY = {"phi+": (0, 1, 0), "phi-": (1, 0, 0),
          "psi+": (0, 0, 1), "psi-": (1, 1, 1)}
GAMMA_MAX = 100
FIELDS = ["basis", "n00", "n01", "n10", "n11"]
PARTS = ("00", "01", "10", "11")


def read_table(stream):
    """Read one table, never silently pooling repeated settings or time points."""
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != FIELDS:
        raise ValueError("expected CSV header " + ",".join(FIELDS))
    rows = {}
    for row in reader:
        if len(row) != 5 or row[0] not in ("X", "Y", "Z") or row[0] in rows:
            raise ValueError(f"line {reader.line_num}: expected each of X,Y,Z exactly once")
        if not all(re.fullmatch(r"[0-9]{1,8}", s) for s in row[1:]):
            raise ValueError(f"line {reader.line_num}: counts must be unsigned decimal integers")
        rows[row[0]] = tuple(map(int, row[1:]))
    if len(rows) != 3:
        raise ValueError("need all three bases")
    return tuple(rows[k] for k in "XYZ")


def _band(k, n):
    """Invert the two binomial Chernoff tails, allowing nine proportions."""
    if n == 0:
        return 0., 1.
    x, cutoff = k/n, log(18/RISK)

    def outer(bound):
        if x == bound:
            return bound
        inside = x
        for _ in range(56):
            p = (bound + inside) * .5
            if p == bound or p == inside:
                break
            loss = ((k * log(x/p) if k else 0.) +
                    ((n-k) * (log1p(-x) - log1p(-p)) if k < n else 0.))
            if loss > cutoff:
                bound = p
            else:
                inside = p
        return bound

    # Small outward guard for floating point arithmetic, not an interval proof.
    return max(0., outer(0.)-1e-12), min(1., outer(1.)+1e-12)


def _split(row, parity, band):
    indices = (1, 2) if parity else (0, 3)
    a, b = (row[i] for i in indices)
    low, high = band(a, a+b)
    d = max(.5, low, 1-high)
    return {"cells": [PARTS[i] for i in indices], "counts": (a, b),
            "interval": (low, high), "d": d, "min_gamma": d/(1-d)}


def _prepare(table, frame, band=_band):
    if frame not in PARITY:
        raise ValueError("unknown reference Bell state")
    if len(table) != 3:
        raise ValueError("expected three count rows in X,Y,Z order")
    axes = []
    for name, row, expected in zip("XYZ", table, PARITY[frame]):
        if len(row) != 4 or any(type(x) is not int or x < 0 for x in row):
            raise ValueError(f"{name}: expected four nonnegative integer counts")
        n = sum(row)
        if not 1 <= n <= MAX_N:
            raise ValueError(f"{name}: total must be in [1, {MAX_N}]")
        error = _split(row, 1-expected, band)
        correct = _split(row, expected, band)
        k = sum(error["counts"])
        axes.append({"basis": name, "total": n, "errors": k, "observed": k/n,
                     "parity_interval": band(k, n), "error": error, "correct": correct})
    return axes


def _extrema(lo, hi):
    """Witnesses for max and min D on a box intersected with the Pauli region."""
    small = list(lo)
    large = list(hi)
    for i in range(3):
        j, k = (i+1) % 3, (i+2) % 3
        large[i] = min(hi[i], hi[j]+hi[k])
        if lo[i] > large[i]:
            return None
        if lo[i] > lo[j]+lo[k]:
            # Every point of this face has the same largest axis and sum.
            small[j] = min(hi[j], lo[i]-lo[k])
            small[k] = max(lo[k], lo[i]-small[j])
    return tuple(small), tuple(large)


def _region(axes, gamma, balanced):
    """Project the interval constraints through the four gains in each basis."""
    bounds = []
    for axis in axes:
        error, correct = axis["error"], axis["correct"]
        if balanced and max(error["min_gamma"], correct["min_gamma"]) > gamma:
            return {"decision": "incompatible", "reason": "split"}
        de, dc = (error["d"], correct["d"]) if balanced else (.5, .5)
        ratio_min = dc/((1-de)*gamma)
        ratio_max = gamma*(1-dc)/de
        p, r = axis["parity_interval"]
        lower = p/(p+(1-p)*ratio_max)
        upper = r/(r+(1-r)*ratio_min)
        bounds.append((lower, min(.5, upper)))
    points = _extrema(*zip(*bounds))
    if points is None:
        return {"decision": "incompatible", "reason": "physical"}
    small, large = points
    lower, upper = max(margins(large)), max(margins(small))
    return {"decision": "positive" if lower > TOL else
            "negative" if upper < -TOL else "undecided",
            "box": bounds, "margin": (lower, upper),
            "bell_overlap": (1-fsum(large)/2, 1-fsum(small)/2),
            "at_min_margin": large, "at_max_margin": small}


def _first(axes, balanced, require_zero):
    """First feasible gamma, optionally requiring the margin band to contain zero."""
    def reached(g):
        result = _region(axes, g, balanced)
        if "margin" not in result:
            return False
        a, b = result["margin"]
        return not require_zero or a <= 0 <= b

    lo, hi = 1., float(GAMMA_MAX)
    if reached(lo):
        return lo
    if not reached(hi):
        return None
    for _ in range(52):
        mid = (lo+hi)/2
        if reached(mid):
            hi = mid
        else:
            lo = mid
    return hi


def _summarize(axes, gamma):
    out = {}
    for key in ("balanced", "pooled"):
        balanced = key == "balanced"
        out[key] = dict(_region(axes, gamma, balanced),
                        first_feasible=_first(axes, balanced, False),
                        first_zero=_first(axes, balanced, True))
    return out


def coincidences(table, *, frame, gamma):
    """Audit three rows ordered X,Y,Z, each in outcome order 00,01,10,11.

    gamma bounds the within-basis gain ratio. Choose the frame independently
    of these data. The error budget is for a single fixed table.
    """
    from . import __version__
    if (type(gamma) not in (int, float) or not 1 <= gamma <= GAMMA_MAX
            or not isfinite(gamma)):
        raise ValueError(f"gamma must be in [1, {GAMMA_MAX}]")
    axes = _prepare(table, frame)
    return {"schema": "sixstate.coincidences.v1", "version": __version__,
            "method": "fixed-kl-9", "risk": RISK, "gamma_limit": GAMMA_MAX,
            "frame": frame, "gamma": gamma, "table": table, "axes": axes,
            "scope": "One fixed table under model assumptions. No finite-key claim.",
            **_summarize(axes, gamma)}
