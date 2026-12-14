"""Bound identification under unknown, pair-dependent azimuth errors.

See docs/axis-drift.md. Tolerances are integer millidegrees. Only integer
and rational operations contribute to published bounds or decisions.
"""
import argparse
import csv
from fractions import Fraction as F
from functools import lru_cache
from io import StringIO
import json
from math import ceil, factorial
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.integer_mass import Binomial, below, decimal_bounds  # noqa: E402
from experiments.parity import (BASE, BUDGETS, GAPS, Design, cdf_upper, ceil_sqrt,
                                event_ceiling, ideal, quota_probability)  # noqa: E402

OUTPUT = Path(__file__).with_name("axis-drift.csv")
T = F(46, 100)
MAX_MDEG = 25_000
SCALE = 10**15
PI_LO = F(3141592653589793, SCALE)
PI_HI = PI_LO + F(1, SCALE)


def down(x):
    return decimal_bounds(x, x)[0]


def up(x):
    return decimal_bounds(x, x)[1]


@lru_cache(maxsize=4096)
def trig(mdeg):
    """Enclose cos and sin of a nonnegative angle. Round out to 15 places."""
    if type(mdeg) is not int or not 0 <= mdeg <= MAX_MDEG:
        raise ValueError(f"angle must be an integer from 0 to {MAX_MDEG} millidegrees")
    return trig_micro(1000*mdeg)


@lru_cache(maxsize=4096)
def trig_micro(udeg):
    """Same enclosure at integer microdegrees, including sub-millidegree tilts."""
    if type(udeg) is not int or not 0 <= udeg <= 1000*MAX_MDEG:
        raise ValueError("angle must be an integer from 0 to 25000000 microdegrees")
    left, right = (p*udeg/180_000_000 for p in (PI_LO, PI_HI))

    def series(x, odd, last):
        return sum((-1)**k * x**(2*k+odd)/factorial(2*k+odd)
                   for k in range(last+1))

    def interval(lo, hi):
        return F(lo*SCALE//1, SCALE), F(ceil(hi*SCALE), SCALE)

    return (interval(series(right, 0, 7), series(left, 0, 8)),
            interval(series(left, 1, 7), series(right, 1, 8)))


def event_upper(n, width, *, one_group=False):
    """Apply the shifted-score theorem to the least favorable experiment."""
    if width <= 0:
        return F(1, 2)
    s = F(963 if one_group else 1127, 1000)
    e_max = F(4042, BASE)
    denominators = [1-T] if one_group else [1-T, 1+T]
    variance = sum(d/(2*(d*d-e_max*e_max)) for d in denominators)
    if variance > s*s or 1-T-e_max < F(1, 2):
        raise ArithmeticError("score constants outside the proved range")
    root = F(ceil_sqrt((n+1)*10**18), 10**9)
    z = s*root*width/2
    penalty = (2+2*F(798, 1000)*s)*(1+(n-1).bit_length())*width/48
    return min(F(1), cdf_upper(z)+penalty)


def cancellation(spec, angle):
    """Can opposite tilts hide the entire contrast in the positive ZZ group?"""
    (_, hi), (sin_lo, _) = trig(angle)
    a, b = spec.indices
    return 4*T*sin_lo >= F(b-a, BASE)*hi


def upper(spec, angle):
    """Any allowed policy, including a decoder retaining the control record."""
    a, b = spec.indices
    (_, c_hi), _ = trig(angle)
    return event_upper(spec.copies, (b*c_hi-a)/BASE)


def quota_rule(spec, edge):
    """Use the first observations of each sign, charging a fair guess on a miss."""
    a, _ = spec.indices
    mid = (a+edge)/2
    u, v, _ = spec.rule
    k = ceil(sum(w*q*(1+mid/y)/2 for w, q, y in zip((u, v), spec.quotas, spec.labels)))
    return u, v, k


def choose_a(spec, index, rule):
    """Allow a fractional index after attenuation."""
    h, d = F(index).as_integer_ratio()
    parts = [Binomial(q, y*d+h, y*d-h) for q, y in zip(spec.quotas, spec.labels)]
    return below(*parts, *rule)


@lru_cache(maxsize=4096)
def lower(spec, angle):
    """Guaranteed success using an explicit quota test at the rounded endpoint."""
    if spec.flip:
        raise ValueError("axis study requires an ideal ZZ label")
    a, b = spec.indices
    (c_lo, _), _ = trig(angle)
    edge = b*c_lo
    if edge <= a:
        return F(1, 2)
    rule = quota_rule(spec, edge)
    a_lo = choose_a(spec, a, rule)[0]
    b_hi = choose_a(spec, edge, rule)[1]
    meet_lo = quota_probability(spec.copies, 0)[0]
    return F(1, 2) + meet_lo*max(F(0), a_lo-b_hi)/2


def status(lo, hi, xy, cap):
    if hi == F(1, 2):
        return "indistinguishable"
    if F(down(lo)) > F(up(cap)):
        return "beats_separable"
    if F(up(hi)) < F(down(xy)):
        return "xy_better"
    return "unresolved"


def comparison(n, gap, angle):
    spec = Design(n, gap)
    a, b = spec.indices
    xy, _, _ = ideal(n, gap)
    cap = event_ceiling(n, a, b)
    lo, hi = lower(spec, angle), upper(spec, angle)
    if not F(1, 2) <= lo <= hi <= 1:
        raise ArithmeticError("invalid minimax enclosure")
    edge = b*trig(angle)[0][0]
    bare_hi = event_upper(n, F(b-a, BASE), one_group=True) if cancellation(spec, angle) else hi
    return dict(copies=n, gap=gap, a=a, b=b, mdeg=angle, xy_lo=down(xy[0]),
                separable_hi=up(cap), controlled_lo=down(lo), controlled_hi=up(hi),
                fixed_axis_hi=up(min(hi, bare_hi)), comparison=status(lo, hi, xy[0], cap),
                quota_test=(dict(quotas=spec.quotas, rule=quota_rule(spec, edge))
                            if edge > a else None))


def log_interval(x):
    """Bound log(1+x) using 7 terms and a geometric tail."""
    if abs(x) >= F(1, 100):
        raise ValueError("contrast outside the log series range")
    value = sum((-1)**(k+1)*x**k/k for k in range(1, 8))
    tail = abs(x)**8/(8*(1-abs(x)))
    return value-tail, value+tail


def decide(n, gap, angle, counts):
    """Endpoint likelihood on ALL corrected counts (ZZ, XY), in ++,+-,-+,-- order."""
    a, b = Design(n, gap).indices
    if (len(counts) != 4 or any(type(k) is not int or k < 0 for k in counts)
            or sum(counts) != n):
        raise ValueError("four nonnegative integer counts must sum to copies")
    (c_lo, c_hi), _ = trig(angle)
    if b*c_hi <= a:
        return {"decision": "fair_guess", "log_b_over_a": None}
    if b*c_lo <= a:
        return {"decision": "undetermined", "log_b_over_a": None}
    low = high = F(0)
    for k, z, x in zip(counts, (1, 1, -1, -1), (1, -1, 1, -1)):
        args = [x*(b*c-a)/(BASE*(1+T*z)+x*a) for c in (c_lo, c_hi)]
        low += k*log_interval(min(args))[0]
        high += k*log_interval(max(args))[1]
    return {"decision": "B" if low >= 0 else "A" if high < 0 else "undetermined",
            "log_b_over_a": decimal_bounds(low, high, 15)}


def bracket(predicate, left=0, right=MAX_MDEG):
    """Return a certified true point with a false left neighbor."""
    if predicate(left) or not predicate(right):
        raise ArithmeticError("search requires a bracket")
    while right-left > 1:
        middle = (left+right)//2
        if predicate(middle):
            right = middle
        else:
            left = middle
    return right


def witnesses(n, gap):
    spec = Design(n, gap)
    example = comparison(n, gap, 3000)
    cap, xy = F(example["separable_hi"]), F(example["xy_lo"])
    bare = bracket(lambda q: cancellation(spec, q))
    blind = bracket(lambda q: upper(spec, q) == F(1, 2))
    loss = bracket(lambda q: F(up(upper(spec, q))) < xy, right=blind)
    win = bracket(lambda q: F(down(lower(spec, q))) <= cap, right=loss) - 1
    # Only these verified witnesses enter the claim. The minimax value is
    # monotone by set inclusion, regardless of cutoff rounding in the search.
    win_row = comparison(n, gap, win)
    loss_row = comparison(n, gap, loss)
    bare_row = comparison(n, gap, bare)
    if (win_row["comparison"] != "beats_separable" or loss_row["comparison"] != "xy_better"
            or F(bare_row["fixed_axis_hi"]) >= xy
            or not bare <= win < loss < blind):
        raise ArithmeticError("uncertified angle ordering")
    return dict(copies=n, gap=gap, a=example["a"], b=example["b"],
                xy_lo=example["xy_lo"], separable_hi=example["separable_hi"],
                bare_mdeg=bare, bare_hi=bare_row["fixed_axis_hi"],
                win_mdeg=win, win_lo=win_row["controlled_lo"],
                loss_mdeg=loss, loss_hi=loss_row["controlled_hi"], blind_mdeg=blind,
                three_lo=example["controlled_lo"], three_hi=example["controlled_hi"],
                three_status=example["comparison"])


def grid():
    stream = StringIO()
    rows = [witnesses(n, gap) for n in BUDGETS for gap in GAPS]
    writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    actions = p.add_mutually_exclusive_group()
    actions.add_argument("--check", action="store_true", help="recompute all 18 design rows")
    actions.add_argument("--write", action="store_true", help="replace the published table")
    p.add_argument("--copies", type=int, help="number of pairs (default 9000000)")
    p.add_argument("--gap", type=int, help="odd distance between indices (default 81)")
    p.add_argument("--mdeg", type=int, help="absolute tolerance in millidegrees (default 3000)")
    p.add_argument("--counts", nargs=4, type=int, metavar=("PP", "PM", "MP", "MM"),
                   help="full corrected joint counts with private fair control, ZZ sign first")
    args = p.parse_args()
    if args.check or args.write:
        if any(x is not None for x in (args.copies, args.gap, args.mdeg, args.counts)):
            p.error("grid mode takes no custom inputs")
        text = grid()
        if args.write:
            OUTPUT.write_text(text, encoding="ascii", newline="\n")
        if text != OUTPUT.read_text(encoding="ascii"):
            raise SystemExit("axis-drift.csv differs from the recomputed grid")
        print(OUTPUT.name, len(text.splitlines())-1, "rows checked")
        return
    n = 9_000_000 if args.copies is None else args.copies
    gap = 81 if args.gap is None else args.gap
    angle = 3000 if args.mdeg is None else args.mdeg
    try:
        result = comparison(n, gap, angle)
        if args.counts is not None:
            result["endpoint_test"] = decide(n, gap, angle, args.counts)
        print(json.dumps(result, indent=2))
    except ValueError as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
