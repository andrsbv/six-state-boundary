"""Anytime-valid bounds for matched observations on three IID streams.

The 1% budget concerns a strict sign declaration on one trajectory under
the stated model. It is not a finite-key or composable security parameter.
"""
import csv
import math

from .model import margins

MAX_N = 10_000_000
HEADERS = ("nx", "ny", "nz", "ex", "ey", "ez")
RISK = .01
TOL = 1e-10


def mixture(s, n):
    """Outer brackets of the beta-half mixture confidence sequence."""
    if type(s) is not int or type(n) is not int or not 0 <= s <= n or not 1 <= n <= MAX_N:
        raise ValueError(f"need integer counts 0 <= errors <= total in [1, {MAX_N}]")
    offset = (math.lgamma(s + .5) + math.lgamma(n - s + .5) -
              math.lgamma(n + 1) - math.log(math.pi * 3 / RISK))

    def root(outside):
        inside = s / n
        if outside == inside:
            return outside
        for _ in range(48):
            p = (outside + inside) * .5
            # A count of zero contributes zero even at an endpoint.
            if not 0 < p < 1 or p == inside:
                break
            log_ratio = offset - s * math.log(p) - (n - s) * math.log1p(-p)
            if log_ratio <= 0:
                inside = p
            else:
                outside = p
        return outside

    return root(0.), root(1.)


def assess(totals, errors):
    """Invert a simultaneous three-stream band, with a physical feasibility check."""
    if len(totals) != 3 or len(errors) != 3:
        raise ValueError("expected X,Y,Z totals and errors")
    bounds = [mixture(s, n) for s, n in zip(errors, totals)]
    lo = tuple(l for l, _ in bounds)
    hi = tuple(min(.5, u) for _, u in bounds)
    fits = all(lo[i] <= hi[i] and lo[i] <= hi[i-1] + hi[i-2] + 1e-13
               for i in range(3))
    result = {"totals": tuple(totals), "errors": tuple(errors),
              "pairs": sum(totals), "risk": RISK, "bounds": bounds,
              "interval": None, "decision": "incompatible"}
    if fits:
        lower, upper = max(margins(hi)), max(margins(lo))
        result["interval"] = (lower, upper)
        result["decision"] = ("positive" if lower > TOL else
                              "negative" if upper < -TOL else "undecided")
    return result


def replay(file, *, method="mixture"):
    """Recompute all decisions from counts, ignoring any stored verdicts.

    Read a stream of cumulative, not incremental, counts. Return the first
    strict sign or model warning, as well as the last row. A full input
    validation pass prevents silently ignoring a corrupt trailing row.
    """
    if method == "projected":
        from .projected import projected as check
    elif method == "mixture":
        check = assess
    else:
        raise ValueError("unknown evidence method")
    reader = csv.DictReader(file, strict=True)
    fields = reader.fieldnames or []
    if not set(HEADERS).issubset(fields) or len(fields) != len(set(fields)):
        raise ValueError("need unique header fields including " + ",".join(HEADERS))
    previous, first, final = (0,) * 6, None, None
    rows = 0
    for rows, row in enumerate(reader, 1):
        if rows > 10_000:
            raise ValueError("input exceeds 10,000 checkpoints")
        try:
            if None in row or None in row.values():
                raise ValueError("row width does not match header")
            values = tuple(int(row[k]) for k in HEADERS)
            delta = [a-b for a, b in zip(values, previous)]
            if sum(delta[:3]) <= 0 or any(not 0 <= delta[i+3] <= delta[i] for i in range(3)):
                raise ValueError("impossible increment or repeated checkpoint")
            final = check(values[:3], values[3:])
        except ValueError as exc:
            raise ValueError(f"line {reader.line_num}: {exc}") from exc
        if first is None and final["decision"] != "undecided":
            first = {"row": rows, **final}
        previous = values
    if not rows:
        raise ValueError("CSV contains no observations")
    return {"rows": rows, "first_stop": first, "last": final}
