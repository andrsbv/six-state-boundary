"""Update or check the two-seed family results embedded in the offline page."""
import argparse
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(directory):
    grouped = defaultdict(list)
    with (ROOT / "experiments" / directory / "matched.csv").open() as f:
        for row in csv.DictReader(f):
            if row["case"] != "all":
                grouped[row["case"].rsplit("-", 1)[0]].append(row)
    result = {}
    for rows in grouped.values():
        label = " / ".join(f"{100 * float(rows[0][k]):g}" for k in ("qx", "qy", "qz"))
        ratio = (sum(float(r["mean_adaptive"]) for r in rows) /
                 sum(float(r["mean_equal"]) for r in rows))
        result[label] = round(100 * (1 - ratio), 5)
    return result


def study():
    """Embed both seeds side by side, with the same coordinates as the experiment."""
    grid = {}
    for folder in ("pilot-data", "validation-data"):
        with (ROOT / "experiments" / folder / "projection.csv").open() as f:
            for row in csv.DictReader(f):
                key = tuple(float(row[k]) for k in ("qx", "qy", "qz", "target"))
                grid.setdefault(key, []).append(
                    [float(row["saving_pct"]), round(float(row["exact_mean"])),
                     round(float(row["projected_mean"])), int(row["exact_unresolved"]),
                     int(row["projected_unresolved"])])
    assert len(grid) == 36 and all(len(v) == 2 for v in grid.values())
    return [[*k, *v] for k, v in sorted(grid.items(), key=lambda x: (x[0][2], x[0][3]))]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    first, second = read("pilot-data"), read("validation-data")
    assert first.keys() == second.keys() and len(first) == 7
    data = [[k, first[k], second[k]] for k in first]
    file = ROOT / "docs" / "app.js"
    src = file.read_text(encoding="utf-8")
    out, count = re.subn(r"(?m)^    const data=.*;$",
                         "    const data=" + json.dumps(data) + ";", src)
    assert count == 1
    out, count = re.subn(r"(?m)^  const grid=.*;$", "  const grid=" +
                         json.dumps(study(), separators=(",", ":")) + ";", out)
    assert count == 1
    if a.check and out != src:
        raise SystemExit("Update embedded family percentages with python scripts/results.py")
    if not a.check:
        file.write_text(out, encoding="utf-8")


if __name__ == "__main__":
    main()
