"""Two parities on each pair versus adaptive separable measurements.

See docs/parity.md. All reported bounds use rational or integer arithmetic.
"""
import argparse
import csv
from dataclasses import dataclass
from fractions import Fraction as F
from functools import lru_cache
from io import StringIO
import json
from math import ceil, gcd, isqrt
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.integer_mass import Binomial, bayes_bounds, below, decimal_bounds  # noqa: E402
from experiments.quantum_limit import accuracy_ceiling  # noqa: E402

BASE = 250_000
GAPS = (1, 41, 81, 121, 161, 241)
BUDGETS = (1_000_000, 4_000_000, 9_000_000)
FLIPS = (0, 10, 25, 50)
OUTPUT = Path(__file__).with_name("parity.csv")
EVENTS = OUTPUT.with_name("event-bounds.csv")


def ceil_sqrt(n):
    root = isqrt(n)
    return root + int(root*root < n)


def comparison_terms(n, a, b):
    """Outward constants for the two bounds in docs/parity.md and docs/event-bound.md."""
    if (any(type(i) is not int for i in (n, a, b))
            or n <= 0 or not 0 <= a < b <= 4042):
        raise ValueError("bound requires n > 0 and 0 <= a < b <= 4042")
    # g bounds sqrt(2/pi), s bounds the conditional score standard deviation.
    g, s = F(399, 500), F(501, 500)
    t, e = F(46, 100), F(b, BASE)
    v = 1 + e*e/((1-4*t*t)*(1-t-e))
    if not (1-t-e >= F(1, 2) and v <= s*s):
        raise ArithmeticError("score bounds outside the proved range")
    harmonic = 1+(n-1).bit_length()
    root = F(ceil_sqrt((n+1)*10**18), 10**9)
    z = s*root*F(b-a, 2*BASE)
    penalty = (2+2*g*s)*harmonic*F(b-a, 48*BASE)
    return z, penalty


def separable_ceiling(n, a, b):
    """Original integrated absolute-score bound."""
    z, penalty = comparison_terms(n, a, b)
    return min(F(1), F(1, 2)+F(399, 1000)*z+penalty)


def cdf_upper(z):
    """Rational upper bound on Phi(z). Integrate the even Taylor upper sum."""
    if not isinstance(z, F) or not 0 <= z <= 2:
        raise ValueError("need a rational argument in [0, 2]")
    total = term = z
    for k in range(1, 13):
        term *= -z*z/(2*k)
        total += term/(2*k+1)
    return min(F(1), F(1, 2)+F(399, 1000)*min(z, total))


def event_ceiling(n, a, b):
    """Bound the final decision event by shifting the smoothing argument."""
    z, penalty = comparison_terms(n, a, b)
    return min(F(1), cdf_upper(z)+penalty)


@dataclass(frozen=True)
class Design:
    copies: int = 9_000_000
    gap: int = 1
    flip: int = 0

    def __post_init__(self):
        if type(self.copies) is not int or not 1000 <= self.copies <= 10_000_000:
            raise ValueError("copies must be an integer from 1000 to 10000000")
        if type(self.gap) is not int or not 1 <= self.gap <= 241 or self.gap % 2 == 0:
            raise ValueError("gap must be an odd integer from 1 to 241")
        if type(self.flip) is not int or not 0 <= self.flip <= 50:
            raise ValueError("flip must be an integer percentage from 0 to 50")

    @property
    def indices(self):
        return (7843-self.gap)//2, (7843+self.gap)//2

    @property
    def labels(self):
        # P(Z=+) and P(Z=-) in units of 1/(2*BASE).
        j = 1150*(100-2*self.flip)
        return BASE+j, BASE-j

    @property
    def quotas(self):
        slack = (ceil_sqrt(100*self.copies)+2)//3
        return tuple(self.copies*y//(2*BASE)-slack for y in self.labels)

    @property
    def rule(self):
        pos, neg = self.labels
        common = gcd(pos, neg)
        u, v = neg//common, pos//common
        # Round up the midpoint between the two expected integer scores.
        center = F(sum(self.indices), 2)
        threshold = sum(w*q*(1+center/c)/2 for w, q, c in
                        zip((u, v), self.quotas, self.labels))
        return u, v, ceil(threshold)

    def classify(self, plus, minus):
        """Inputs are XY-positive counts within the two retained quotas."""
        for x, q in zip((plus, minus), self.quotas):
            if type(x) is not int or not 0 <= x <= q:
                raise ValueError("each count must lie between zero and its quota")
        u, v, k = self.rule
        return "B" if u*plus+v*minus >= k else "A"


@lru_cache(maxsize=64)
def quota_probability(n, flip):
    spec = Design(n, 1, flip)
    p, m = spec.quotas
    return Binomial(n, *spec.labels).probability(lambda x: p <= x <= n-m)


@lru_cache(maxsize=64)
def ideal(n, gap):
    a, b = Design(n, gap).indices
    xy = bayes_bounds(Binomial(n, BASE+a, BASE-a), Binomial(n, BASE+b, BASE-b))
    return xy, separable_ceiling(n, a, b), accuracy_ceiling(a, b, n)


def choice_a(spec, h):
    plus, minus = (Binomial(q, y+h, y-h) for q, y in zip(spec.quotas, spec.labels))
    return below(plus, minus, *spec.rule)


def success(spec):
    """Include the fair guess on every quota miss, without conditioning it away."""
    a, b = spec.indices
    x, y = choice_a(spec, a), choice_a(spec, b)
    meet = quota_probability(spec.copies, spec.flip)
    # The gain over guessing is half the difference in P(choose A).
    gain = (x[0]-y[1], x[1]-y[0])
    candidates = [F(1, 2)+p*g/2 for p in meet for g in gain]
    return min(candidates), max(candidates)


def record(spec):
    n, gap, flip = spec.copies, spec.gap, spec.flip
    a, b = spec.indices
    xy, cap, collective = ideal(n, gap)
    attained = success(spec)
    if xy[0] > cap or attained[0] > collective:
        raise ArithmeticError("attainable result exceeds an upper bound")
    u, v, k = spec.rule
    qpos, qneg = spec.quotas
    meet = quota_probability(n, flip)
    miss_lo, miss_hi = decimal_bounds(1-meet[1], 1-meet[0], 18)
    xy_lo, xy_hi = decimal_bounds(*xy)
    joint_lo, joint_hi = decimal_bounds(*attained)
    cap_hi = decimal_bounds(cap, cap)[1]
    return dict(copies=n, gap=gap, flip_percent=flip, a=a, b=b, quota_plus=qpos,
                quota_minus=qneg, weight_plus=u, weight_minus=v, first_b=k,
                miss_lo=miss_lo, miss_hi=miss_hi, xy_lo=xy_lo, xy_hi=xy_hi,
                adaptive_separable_hi=cap_hi, pair_lo=joint_lo, pair_hi=joint_hi,
                unrestricted_hi=decimal_bounds(collective, collective)[1],
                comparison="separated" if F(joint_lo) > F(cap_hi) else "inconclusive")


def grid():
    stream = StringIO()
    writer = None
    for n in BUDGETS:
        for gap in GAPS:
            for flip in FLIPS:
                row = record(Design(n, gap, flip))
                if writer is None:
                    writer = csv.DictWriter(stream, list(row), lineterminator="\n")
                    writer.writeheader()
                writer.writerow(row)
    return stream.getvalue()


def event_comparison(row):
    cap = event_ceiling(row["copies"], row["a"], row["b"])
    hi = decimal_bounds(cap, cap)[1]
    if F(row["xy_lo"]) > F(hi):
        raise ArithmeticError("all-XY exceeds the event bound")
    if F(row["pair_lo"]) > F(hi):
        status = "separated"
    elif F(row["pair_hi"]) < F(row["xy_lo"]):
        status = "xy_better"
    else:
        status = "inconclusive"
    return dict(event_hi=hi, event_comparison=status)


def event_grid():
    """Keep the follow-up separate from the original 72 rows."""
    stream = StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["copies", "gap", "a", "b", "event_hi"])
    for n in BUDGETS:
        for gap in GAPS:
            a, b = Design(n, gap).indices
            cap = event_ceiling(n, a, b)
            writer.writerow([n, gap, a, b, decimal_bounds(cap, cap)[1]])
    return stream.getvalue()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    actions = p.add_mutually_exclusive_group()
    actions.add_argument("--check", action="store_true", help="recompute the frozen grid")
    actions.add_argument("--write", action="store_true", help="replace the frozen grid")
    p.add_argument("--copies", type=int, help="total number of two-qubit pairs")
    p.add_argument("--gap", type=int, help="odd index distance about 3921.5")
    p.add_argument("--flip", type=int, help="probability of flipping ZZ in integer percent")
    p.add_argument("--counts", type=int, nargs=2, metavar=("PLUS", "MINUS"),
                   help="XY-positive counts in the two complete retained quotas")
    args = p.parse_args()
    if args.check or args.write:
        if any(x is not None for x in (args.copies, args.gap, args.flip, args.counts)):
            p.error("grid mode takes no custom inputs")
        for path, text in [(OUTPUT, grid()), (EVENTS, event_grid())]:
            if args.write:
                path.write_text(text, encoding="ascii", newline="\n")
            if path.read_text(encoding="ascii") != text:
                raise SystemExit(f"{path.name} differs from the recomputed grid")
            print(path.name, len(text.splitlines())-1, "rows checked")
        return
    try:
        spec = Design(**{k: v for k, v in vars(args).items()
                         if k in ("copies", "gap", "flip") and v is not None})
        result = record(spec)
        result.update(event_comparison(result))
        if args.counts is not None:
            result.update(retained_counts=args.counts, decision=spec.classify(*args.counts))
        print(json.dumps(result, indent=2))
    except ValueError as error:
        p.error(str(error))


if __name__ == "__main__":
    main()
