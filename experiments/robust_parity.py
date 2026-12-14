"""Fixed joint decision under outcome-independent ZZ readout errors.

The expected fraction of flipped labels must be at most 1/4. The error
pattern can be correlated over time. See docs/robust-parity.md.
"""
import argparse
import csv
from fractions import Fraction as F
from io import StringIO
import json
from math import ceil, isqrt
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.integer_mass import decimal_bounds  # noqa: E402
from experiments.parity import BASE, BUDGETS, GAPS, Design, event_ceiling  # noqa: E402

OUTPUT = Path(__file__).with_name("robust-parity.csv")
T, BETA = F(46, 100), F(23, 100)
BUDGET = F(1, 4)
REMAINDER = F(762, 1000)
PHI_ZERO_LO = F(39894, 100000)


def sqrt_down(x):
    """Floor sqrt(x) at 12 decimal places without floating point."""
    if not isinstance(x, F) or x < 0:
        raise ValueError("need a nonnegative fraction")
    scale = 10**12
    return F(isqrt(x.numerator * scale**2 // x.denominator), scale)


def cdf_lower(z):
    """Odd Taylor truncation of exp(-x²/2), integrated from 0 to z."""
    if not isinstance(z, F) or not 0 <= z <= 2:
        raise ValueError("need a rational argument in [0, 2]")
    total = term = z
    for k in range(1, 14):
        term *= -z*z/(2*k)
        total += term/(2*k+1)
    return F(1, 2) + PHI_ZERO_LO * max(0, total)


def success_lower(copies, gap):
    """Uniform lower bound on either conditional success, including ties."""
    a, b = Design(copies, gap).indices
    largest_e = F(b, BASE)
    variance_min = 1 + BETA**2 - 2*BETA*T - largest_e**2
    # Verify both simplifications in the proof before using them.
    if variance_min < F(917, 1000)**2 or 1+BETA+largest_e > F(1247, 1000):
        raise ArithmeticError("moment bounds outside the proved range")
    if F(56, 100)*1247 > REMAINDER*917:
        raise ArithmeticError("Berry-Esseen remainder too small")
    d2 = copies * F(b-a, 2*BASE)**2
    if d2 > 3*variance_min:
        raise ArithmeticError("Gaussian lower curve need not be convex")
    variance_at_budget = 1 + BETA**2 - 2*BETA*T*(1-2*BUDGET)
    z = sqrt_down(d2 / variance_at_budget)
    return cdf_lower(z) - REMAINDER / sqrt_down(F(copies))


def cutoff(copies, gap):
    """Smallest integer score selecting B (the score is scaled by 100)."""
    a, b = Design(copies, gap).indices
    return ceil(F(100*copies*(a+b), 2*BASE))


def classify(copies, gap, counts):
    """Order is (Z+,X+), (Z+,X-), (Z-,X+), (Z-,X-) on ALL copies."""
    k = cutoff(copies, gap)
    if (len(counts) != 4 or any(type(x) is not int or x < 0 for x in counts)
            or sum(counts) != copies):
        raise ValueError("four nonnegative integer counts must sum to copies")
    pp, pm, mp, mm = counts
    score = 77*(pp-pm) + 123*(mp-mm)
    return score, "B" if score >= k else "A"


def dependent_example(copies, gap):
    """Flip half of the ideal (+,+) outcomes, independently between pairs.

    This violates outcome independence. Upper-bound correctness under A
    by the second moment of the centered score, and under B by one.
    """
    a, b = Design(copies, gap).indices
    ea, eb = F(a, BASE), F(b, BASE)
    p_a, p_b = (1+T+ea)/8, (1+T+eb)/8
    shift = 2*BETA*p_a - (eb-ea)/2
    if not (shift > 0 and p_a <= p_b < BUDGET):
        raise ArithmeticError("counterexample outside the proved range")
    a_success_hi = min(F(1), (1+BETA)**2 / (copies*shift**2))
    return p_b, (1+a_success_hi)/2


def record(copies, gap):
    a, b = Design(copies, gap).indices
    lo = success_lower(copies, gap)
    cap = event_ceiling(copies, a, b)
    flip, bad = dependent_example(copies, gap)
    lower = decimal_bounds(lo, lo)[0]
    upper = decimal_bounds(cap, cap)[1]
    return dict(copies=copies, gap=gap, a=a, b=b, first_b=cutoff(copies, gap),
                fixed_rule_lo=lower, event_hi=upper,
                comparison="separated" if F(lower) > F(upper) else "inconclusive",
                dependent_flip_hi=decimal_bounds(flip, flip)[1],
                dependent_success_hi=decimal_bounds(bad, bad)[1])


def grid():
    stream = StringIO()
    rows = [record(n, gap) for n in BUDGETS for gap in GAPS]
    writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check", action="store_true", help="verify the 18 published bounds")
    action.add_argument("--write", action="store_true", help="write the 18 published bounds")
    parser.add_argument("--copies", type=int, help="number of pairs (default 9000000)")
    parser.add_argument("--gap", type=int, help="odd index distance (default 81)")
    parser.add_argument("--counts", nargs=4, type=int, metavar=("PP", "PM", "MP", "MM"),
                        help="all four joint counts, ZZ sign first, XY sign second")
    args = parser.parse_args()
    if args.check or args.write:
        if any(x is not None for x in (args.copies, args.gap, args.counts)):
            parser.error("grid mode takes no custom inputs")
        text = grid()
        if args.write:
            OUTPUT.write_text(text, encoding="ascii", newline="\n")
        if text != OUTPUT.read_text(encoding="ascii"):
            raise SystemExit("robust-parity.csv differs from the recomputed grid")
        print(OUTPUT.name, len(text.splitlines())-1, "rows checked")
        return
    n = 9_000_000 if args.copies is None else args.copies
    gap = 81 if args.gap is None else args.gap
    try:
        result = record(n, gap)
        result["model"] = ("Expected ZZ flip fraction <= 25%, independent of ideal outcomes. "
                           "The dependent example deliberately violates independence.")
        if args.counts is not None:
            score, decision = classify(n, gap, args.counts)
            result.update(counts=args.counts, score=score, decision=decision)
        print(json.dumps(result, indent=2))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
