"""Exhaust all integer transfers of weight between two observed optical settings."""
import argparse
import csv
from fractions import Fraction
from io import StringIO
from itertools import permutations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from experiments.residuals.study import tables
from sixstate.crossbasis import _validate
from sixstate.residuals import OFF_AXIS


def line(table, give, take):
    """Scaled cells at step k are start + k * step, with unchanged total."""
    _validate(table)
    rows = {s: table[s] for s in OFF_AXIS if s in table}
    if give == take or give not in rows or take not in rows:
        raise ValueError("need two different observed off-axis settings")
    left, right = rows[give], rows[take]
    n, m = sum(left), sum(right)
    # Clear both denominators before evaluating the pooled determinant.
    start = tuple(n*m*sum(column) for column in zip(*rows.values()))
    step = tuple(n*y - m*x for x, y in zip(left, right))
    return start, step, n


def excess(start, step, k):
    """Exact pooled P(11) minus P(A=1) P(B=1), in parts per million."""
    a, b, c, d = (x + k*y for x, y in zip(start, step))
    return Fraction(1_000_000 * (a*d - b*c), (a+b+c+d)**2)


def scan(start, step, limit):
    """Read every feasible positive step, including the donor's last unit."""
    a, b, c, d = start
    u, v, w, z = step
    baseline = a*d - b*c
    first = None
    opposite = ties = 0
    for k in range(1, limit + 1):
        a, b, c, d = a+u, b+v, c+w, d+z
        value = a*d - b*c
        if value == 0:
            ties += 1
        elif (baseline < 0 < value) or (value < 0 < baseline):
            if first is None:
                first = k
            opposite += 1
    return first, opposite, ties


def records():
    out = StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["source", "give", "take", "total", "limit", "first_opposite",
                     "opposite_steps", "zero_steps", "baseline_ppm", "previous_ppm", "first_ppm"])
    for name, table in tables():
        present = [s for s in OFF_AXIS if s in table]
        total = sum(sum(table[s]) for s in present)
        for give, take in permutations(present, 2):
            start, step, limit = line(table, give, take)
            first, opposite, ties = scan(start, step, limit)
            points = [0, first-1, first] if first else [0, None, None]
            values = [f"{float(excess(start, step, k)):.9f}" if k is not None else "" for k in points]
            writer.writerow([name, give, take, total, limit, first, opposite, ties, *values])
    return out.getvalue().encode("ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    path = HERE / "weights.csv"
    if parser.parse_args().check:
        if path.read_bytes() != records():
            raise SystemExit("Refresh weights.csv with python experiments/pooling/reweight.py")
    else:
        path.write_bytes(records())
