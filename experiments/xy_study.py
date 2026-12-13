"""Deterministic Pauli tables with a single variable XY correlation."""
import argparse
import csv
from io import StringIO
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sixstate.crossbasis import SETTINGS, _window, crosscheck  # noqa: E402

BASE = 250_000


def counts(h):
    """Exact expected counts. h changes the XY correlation by h / BASE."""
    if type(h) is not int or not 0 <= h <= 5000:
        raise ValueError("h must be an integer between 0 and 5000")
    data = dict.fromkeys(SETTINGS, (BASE,)*4)
    data["XX"] = data["ZZ"] = (365000, 135000, 135000, 365000)
    data["YY"] = (135000, 365000, 365000, 135000)
    data["XY"] = (BASE+h, BASE-h, BASE-h, BASE+h)
    return data


def boundaries(family):
    baseline = crosscheck(counts(0), frame="phi+", family=family)

    def first_outside(k):
        high = _window((BASE,)*4, k, .01/(2*family))["range_n00"][1]
        return high-BASE+1

    return first_outside(1.), first_outside(baseline["sensitivity"]["first_undecided_matched"])


def csv_text(rows):
    stream = StringIO()
    csv.writer(stream, lineterminator="\n").writerows(rows)
    return stream.getvalue()


def outputs():
    for h in (0, 5000):
        data = [("setting", "n00", "n01", "n10", "n11")]
        data.extend((pair, *row) for pair, row in counts(h).items())
        yield f"examples/xy-{h}.csv", csv_text(data)
    table = [("family", "h", "xy_correlation", "matched_low", "matched_high",
              "at_k_one", "first_joint_fit", "first_undecided_matched", "at_joint_fit")]
    for family in (9, 18):
        first, last = boundaries(family)
        for h in (0, first-1, first, last-1, last, 5000):
            report = crosscheck(counts(h), frame="phi+", family=family)
            path = report["sensitivity"]
            table.append((family, h, f"{h/BASE:.6f}",
                          *(f"{v:.9f}" for v in report["matched"]["margin"]),
                          report["decision"], f'{path["first_joint_fit"]:.9f}',
                          f'{path["first_undecided_matched"]:.9f}', path["at_joint_fit"]))
    yield "experiments/xy-thresholds.csv", csv_text(table)


def check(write=False):
    for name, data in outputs():
        path = ROOT/name
        if write:
            path.write_text(data, encoding="ascii", newline="\n")
        elif path.read_text(encoding="ascii") != data:
            raise ValueError(f"unexpected table at {path}")
        print(name, len(data.splitlines())-1, "rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace the study outputs")
    check(parser.parse_args().write)
