"""Check marginal contrasts and reproduce the 16 pilot and validation tables."""
import csv
import math
from pathlib import Path
import subprocess
import sys
import tempfile

BASE = Path(__file__).resolve().parents[1] / "experiments"


def compare(source, actual):
    def load(path):
        with path.open(newline="", encoding="utf-8") as file:
            return list(csv.reader(file))
    a, b = load(source), load(actual)
    if len(a) != len(b):
        raise ValueError(f"{source.name}: wrong number of rows")
    for i, (left, right) in enumerate(zip(a, b), 1):
        if len(left) != len(right):
            raise ValueError(f"{source.name}:{i}: wrong number of columns")
        for col, (x, y) in enumerate(zip(left, right)):
            if x == y:
                continue
            try:
                # Integer counts and all metadata must match exactly.
                tol = 1e-10 if a[0][col] in ("lower", "upper") else 0
                ok = not x.isdigit() and math.isclose(float(x), float(y), rel_tol=1e-10, abs_tol=tol)
            except ValueError:
                ok = False
            if not ok:
                raise ValueError(f"{source.name}:{i} {a[0][col]}: {x!r} != {y!r}")
    print(f"{source.parent.name}/{source.name}: {len(a)-1} rows verified")


def regenerate(directory, pilot_seed, matched_seed, projection_seed):
    out = Path(directory)
    source = BASE / out.name
    for cmd, seed in [("study.py", pilot_seed), ("matched.py", matched_seed),
                      ("projection.py", projection_seed)]:
        subprocess.run([sys.executable, cmd, "--seed", str(seed), "--out", str(out)],
                       cwd=BASE, stdout=subprocess.DEVNULL, check=True)
    if out.name == "pilot-data":
        for script, name in [("exact_baseline.py", "exact.csv"), ("lower_bound.py", "lower_bound.csv")]:
            result = subprocess.check_output([sys.executable, script], cwd=BASE)
            (out/name).write_bytes(result)
    if {p.name for p in out.glob("*.csv")} != {p.name for p in source.glob("*.csv")}:
        raise ValueError("Table inventory changed")
    for p in sorted(out.glob("*.csv")):
        compare(source/p.name, p)


if __name__ == "__main__":
    subprocess.run([sys.executable, str(BASE/"marginal_study.py"), "--check"], check=True)
    with tempfile.TemporaryDirectory() as d:
        regenerate(Path(d)/"pilot-data", 20261211, 794351, 168237)
        regenerate(Path(d)/"validation-data", 8459317, 446207, 954863)
