"""Check a Bell-diagonal model against the settings unused by matched inference.

Each 2x2 table has arbitrary positive row and column gains. The interaction
bound applies to the gain cross-product, not the previous cell ratio gamma.
See docs/crossbasis.md for the sampling assumptions and interpretation.
"""
import csv
from math import exp, sqrt
import re

from .coincidences import PARITY, _extrema
from .evidence import MAX_N, RISK, TOL
from .model import margins

SETTINGS = tuple(a+b for a in "XYZ" for b in "XYZ")
MATCHED = ("XX", "YY", "ZZ")
TAIL = RISK / (2*len(SETTINGS))
LIMIT = 100


def read_settings(stream):
    """One fixed aggregate per available basis pair. Missing controls stay missing."""
    parser = csv.reader(stream, strict=True)
    if next(parser, None) != ["setting", "n00", "n01", "n10", "n11"]:
        raise ValueError("expected setting,n00,n01,n10,n11")
    table = {}
    for row in parser:
        if len(row) != 5 or row[0] not in SETTINGS or row[0] in table:
            raise ValueError(f"line {parser.line_num}: expected one unique basis pair per row")
        if any(not re.fullmatch(r"[0-9]{1,8}", v) for v in row[1:]):
            raise ValueError(f"line {parser.line_num}: expected unsigned decimal counts")
        table[row[0]] = tuple(map(int, row[1:]))
    _validate(table)
    return table


def _validate(table):
    if not set(MATCHED) <= table.keys() <= set(SETTINGS):
        raise ValueError("need XX, YY and ZZ and only X, Y or Z axes")
    for name, cells in table.items():
        if (len(cells) != 4 or any(type(v) is not int or v < 0 for v in cells)
                or not 1 <= sum(cells) <= MAX_N):
            raise ValueError(f"{name}: need four counts totaling between 1 and {MAX_N}")


def _right_tail(a, b, c, d, odds):
    """Conditional P(n00 >= a). Sum outward from a mode, avoiding factorials."""
    r, s, offset = a+b, a+c, d-a
    lo, hi = max(0, -offset), min(r, s)

    def ratio(x):
        return (r-x)*(s-x)*odds/((x+1)*(offset+x+1))

    left, right = lo, hi
    while left < right:
        m = (left+right)//2
        if ratio(m) > 1:
            left = m+1
        else:
            right = m
    mode = left
    total, tail = 1., float(mode >= a)
    # Each unsummed mass is at most 1e-25 of the mode. At most MAX_N
    # terms are dropped per side. The denominator already contains one.
    mass = 1.
    for x in range(mode-1, lo-1, -1):
        mass /= ratio(x)
        if mass < 1e-25:
            break
        total += mass
        if x >= a:
            tail += mass
    mass = 1.
    for x in range(mode, hi):
        mass *= ratio(x)
        if mass < 1e-25:
            break
        total += mass
        if x+1 >= a:
            tail += mass
    return tail/total


def _lower(a, b, c, d, tail):
    if a == 0 or d == 0:
        return 0.
    lo, hi = -60., 60.
    for _ in range(52):
        mid = (lo+hi)/2
        if _right_tail(a, b, c, d, exp(mid)) < tail:
            lo = mid
        else:
            hi = mid
    return exp(lo-1e-12)


def _limits(a, b, c, d, tail):
    """Column exchange turns the other tail into a lower limit on 1/odds."""
    inverse = _lower(b, a, d, c, tail)
    low = _lower(a, b, c, d, tail)
    # Keep the unrounded inverse limit for the control, avoiding 1/(1/inverse).
    return (low, 1/inverse if inverse else None), max(1., low, inverse)


def _interval(a, b, c, d, tail=TAIL):
    return _limits(a, b, c, d, tail)[0]


def _accepts_right(a, b, c, d, k, tail):
    """Use the very same outward bracket as min_k for borderline counts."""
    prob = _right_tail(a, b, c, d, k)
    # The derivative of log P(X >= a) in log odds is a difference of
    # expectations, bounded by MAX_N. Padding plus a bisection cell moves
    # this log probability by < 1.1e-5. Re-invert within a wider band.
    if abs(prob-tail) <= 2e-5*tail:
        return _lower(a, b, c, d, tail) <= k
    return prob >= tail


def _last_accepted(a, b, c, d, k, tail):
    """Largest integer X whose padded lower odds limit admits K."""
    r, s, offset = a+b, a+c, d-a
    lo, hi = max(0, -offset), min(r, s)
    while lo < hi:
        x = (lo+hi+1)//2
        if _accepts_right(x, r-x, s-x, x+offset, k, tail):
            lo = x
        else:
            hi = x-1
    return lo


def _window(cells, k, tail=TAIL):
    """Non-rejected n00 at fixed margins and the closest table in that set."""
    a, b, c, d = cells
    low = a+b-_last_accepted(b, a, d, c, k, tail)
    high = _last_accepted(a, b, c, d, k, tail)
    shift = max(low, min(a, high))-a
    return {"range_n00": (low, high), "shift_n00": shift,
            "nearest_counts": (a+shift, b-shift, c-shift, d+shift)}


def _intervals(table, frame, family=9):
    _validate(table)
    if type(family) is not int or family not in (9, 18):
        raise ValueError("family must reserve 9 or 18 settings")
    tail = RISK/(2*family)
    if frame not in PARITY:
        raise ValueError("unknown Bell frame")
    rows, cache = {}, {}
    for key in SETTINGS:
        if key not in table:
            continue
        a, b, c, d = table[key]
        flip = key in MATCHED and bool(PARITY[frame][MATCHED.index(key)])
        oriented = (b, a, d, c) if flip else (a, b, c, d)
        if oriented not in cache:
            cache[oriented] = _limits(*oriented, tail)
        (low, high), needed = cache[oriented]
        rows[key] = {"counts": (a, b, c, d), "flip": flip, "odds": (low, high),
                     "informative": not (low == 0 and high is None)}
        if key not in MATCHED:
            rows[key]["min_k"] = needed
    return rows


def _matched(rows, k):
    box = []
    for key in MATCHED:
        a, b = rows[key]["odds"]
        lower = 0. if b is None else 1/(1+sqrt(b*k))
        upper = min(.5, 1/(1+sqrt(a/k)))
        box.append((lower, upper))
    witnesses = _extrema(*zip(*box))
    if not witnesses:
        return {"decision": "incompatible", "box": None}
    small, large = witnesses
    lo, hi = max(margins(large)), max(margins(small))
    return {"decision": "positive" if lo > TOL else
            "negative" if hi < -TOL else "undecided", "box": box,
            "margin": (lo, hi), "at_min_margin": large, "at_max_margin": small}


def _first(hits):
    """Upper bracket for a monotone predicate on the supported K range."""
    if hits(1):
        return 1.
    if not hits(LIMIT):
        return None
    lo, hi = 1., float(LIMIT)
    for _ in range(52):
        mid = (lo+hi)/2
        if hits(mid):
            hi = mid
        else:
            lo = mid
    return hi


def _zero(rows):
    def hits(k):
        band = _matched(rows, k).get("margin")
        return bool(band and band[0] <= 0 <= band[1])

    return _first(hits)


def _sensitivity(rows, result):
    """Find where a complete sign can survive, without selecting K from data."""
    fit = _first(lambda k: _matched(rows, k)["box"] is not None)
    unresolved = _first(lambda k: _matched(rows, k)["decision"] == "undecided")
    start = None
    if result["missing"] or result["uninformative"]:
        state = "incomplete"
    elif fit is None or result["min_k_observed_controls"] > LIMIT:
        state = "outside_search"
    else:
        start = max(fit, result["min_k_observed_controls"])
        state = _matched(rows, start)["decision"]
    return {"first_physical_match": fit, "first_joint_fit": start,
            "first_undecided_matched": unresolved, "at_joint_fit": state}


def _check_k(k):
    if type(k) not in (int, float) or not 1 <= k <= LIMIT:
        raise ValueError(f"interaction bound must be in [1, {LIMIT}]")


def _evaluate(rows, k):
    _check_k(k)
    matched = _matched(rows, k)
    controls = {s: v["min_k"] for s, v in rows.items() if s not in MATCHED}
    missing = [s for s in SETTINGS if s not in rows]
    uninformative = [s for s, v in rows.items() if not v["informative"]]
    conflicts = [s for s, needed in controls.items() if needed > k]
    decision = matched["decision"]
    if conflicts or decision == "incompatible":
        decision = "incompatible"
    elif missing or uninformative:
        decision = "incomplete"
    return {"k": k, "decision": decision, "matched": matched, "missing": missing,
            "uninformative": uninformative, "conflicts": conflicts,
            "min_k_observed_controls": max(controls.values(), default=None),
            "first_zero_matched": _zero(rows)}


def crosscheck(table, *, frame, k=1., family=9):
    """Assess one preselected set of counts. Only 'decision' includes controls."""
    from . import __version__
    _check_k(k)
    rows = _intervals(table, frame, family)
    result = _evaluate(rows, k)
    windows = {}
    for key, row in rows.items():
        if key not in MATCHED:
            counts = row["counts"]
            if counts not in windows:
                windows[counts] = _window(counts, k, RISK/(2*family))
            row["fixed_margins"] = windows[counts].copy()
    return {"schema": "sixstate.crossbasis.v2", "version": __version__,
            "frame": frame, "family": family, "risk": RISK, "tail": RISK/(2*family),
            "search_limit": LIMIT,
            "scope": "One fixed table under the stated model. No finite-key claim.",
            "settings": rows, "sensitivity": _sensitivity(rows, result), **result}
