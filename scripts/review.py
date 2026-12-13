"""Replay the central XY claims in Python 3.10+ using only the standard library."""
import csv
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.quantum_limit import accuracy_ceiling  # noqa: E402
from sixstate import __version__, crosscheck  # noqa: E402
from sixstate.crossbasis import read_settings  # noqa: E402

SCALE = 10**32
REFERENCE = ROOT/"experiments/detection-data/classification.csv"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def mass_bounds(n, h):
    """Enclose a binomial PMF using integer arithmetic around a mode.

    The values in cells are unnormalized intervals in integer units. Include
    an upper bound on both omitted tails in the normalizer and in any event.
    """
    yes, no = 250000+h, 250000-h
    mode = (n+1)*yes//(yes+no)
    cells = {mode: (SCALE, SCALE)}
    omitted = 0
    for step, end in [(-1, -1), (1, n+1)]:
        lo = hi = SCALE
        for s in range(mode+step, end, step):
            if step == 1:
                top, bottom = (n-s+1)*yes, s*no
            else:
                top, bottom = (s+1)*no, (n-s)*yes
            require(0 < top <= bottom, "mass increased away from the mode")
            lo = lo*top//bottom
            hi = (hi*top+bottom-1)//bottom
            if lo == 0:
                # Each further adjacent ratio is no larger than this one.
                omitted += hi*abs(end-s)
                break
            cells[s] = (lo, hi)
    total_lo = sum(l for l, _ in cells.values())
    total_hi = sum(u for _, u in cells.values())+omitted

    def probability(event):
        lower = sum(l for i, (l, _) in cells.items() if event(i))
        upper = sum(u for i, (_, u) in cells.items() if event(i))+omitted
        return Fraction(lower, total_hi), min(Fraction(1), Fraction(upper, total_lo))
    return probability


def accuracy_bounds(n, cutoff):
    a, b = mass_bounds(n, 3921), mass_bounds(n, 3922)
    # The ratio B/A increases with s. Check both sides of the proposed cut.
    for s, first, second in [(cutoff-1, b, a), (cutoff, a, b)]:
        require(first(lambda i: i == s)[1] < second(lambda i: i == s)[0],
                f"cannot establish likelihood ordering at {s}")
    left, right = a(lambda i: i < cutoff), b(lambda i: i >= cutoff)
    return tuple((x+y)/2 for x, y in zip(left, right))


def decimal_bounds(lo, hi, digits=12):
    scale = 10**digits

    def render(units):
        return f"{units//scale}.{units%scale:0{digits}d}"

    return [render(lo*scale//1), render(-((-hi*scale)//1))]


def review():
    with REFERENCE.open(encoding="ascii") as file:
        rows = [r for r in csv.DictReader(file) if
                (r["n_xy"], r["a"], r["b"]) == ("1000000", "3921", "3922")]
    require(len(rows) == 1, "missing or repeated primary row")
    row = rows[0]
    cutoff = int(row["first_b"])
    lo, hi = accuracy_bounds(1_000_000, cutoff)
    saved = Fraction(row["accuracy"])
    require(saved-Fraction(1, 10**10) < lo <= hi < saved+Fraction(1, 10**10),
            "accuracy outside the stated tolerance")
    require(Fraction("0.50079798") < lo <= hi < Fraction("0.50079799"),
            "primary accuracy outside the published bracket")

    with (ROOT/"examples/xy-0.csv").open(encoding="ascii") as file:
        table = read_settings(file)
    decisions = {}
    for h, expected in [(3921, "positive"), (3922, "incompatible")]:
        table["XY"] = (250000+h, 250000-h, 250000-h, 250000+h)
        report = crosscheck(table, frame="phi+", k=1.05095, family=9)
        require(report["decision"] == expected, f"unexpected table decision at {h}")
        decisions[str(h)] = report["decision"]

    feasible_lo, _ = accuracy_bounds(9_000_000, 4_570_588)
    cap = accuracy_ceiling(3921, 3922, 9_000_000)
    require(Fraction("0.50239") < feasible_lo <= cap < Fraction("0.50338"),
            "collective success outside the published bracket")
    return {"software": __version__, "classification_sha256": hashlib.sha256(
                REFERENCE.read_bytes()).hexdigest(),
            "expected_table_decisions": decisions, "first_b": cutoff,
            "nine_setting_accuracy_bounds": decimal_bounds(lo, hi),
            "arbitrary_measurement_bounds": decimal_bounds(feasible_lo, cap),
            "copies": 9_000_000, "priors": ["1/2", "1/2"],
            "scope": "Internal arithmetic checks for two specified IID states."}


if __name__ == "__main__":
    print(json.dumps(review(), indent=2))
