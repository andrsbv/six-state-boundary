"""Sensitivity to interval construction for the matched cells of Lavoie et al."""
import argparse
import csv
import json
import math
from pathlib import Path
import sys

from scipy.stats import beta

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sixstate import __version__, coincidences  # noqa: E402
from sixstate.coincidences import PARITY, _band, _prepare, _summarize, read_table  # noqa: E402
from sixstate.evidence import RISK  # noqa: E402

SOURCE = ROOT / "examples/lavoie-2010.csv"


def exact(k, n):
    """Equal-tail Clopper-Pearson at the same per-tail budget as KL."""
    tail = RISK/18
    return (float(beta.ppf(tail, k, n-k+1)) if k else 0.,
            float(beta.isf(tail, k+1, n-k)) if k < n else 1.)


def report():
    with SOURCE.open(encoding="ascii", newline="") as f:
        table = read_table(f)
    yield ("interval", "model", "first_feasible", "first_zero", "gamma",
           "decision", "d_min", "d_max", "overlap_min", "overlap_max")
    for label, band in (("KL", _band), ("CP", exact)):
        axes = _prepare(table, "phi-", band)
        for gamma in (1., 1.15, 1.17, 1.185, 1.20):
            for model, row in _summarize(axes, gamma).items():
                def fmt(x):
                    return "" if x is None else f"{x:.9f}"
                yield (label, model, fmt(row["first_feasible"]), fmt(row["first_zero"]),
                       str(gamma), row["decision"], *map(fmt, row.get("margin", [None]*2)),
                       *map(fmt, row.get("bell_overlap", [None]*2)))


def compare(table, frame, gamma):
    primary = coincidences(table, frame=frame, gamma=gamma)
    kl = {m: primary[m] for m in ("balanced", "pooled")}
    cp = _summarize(_prepare(table, frame, exact), gamma)
    return {"schema": "sixstate.optical-comparison.v1", "version": __version__,
            "scope": primary["scope"], "risk_per_method": RISK,
            "gamma_limit": primary["gamma_limit"], "frame": frame, "gamma": gamma,
            "table": table, "methods": {"kl": kl, "cp": cp}}


def verify(record):
    """Recompute a browser export from the embedded inputs. No provenance check."""
    if (not isinstance(record, dict) or not isinstance(record.get("table"), list)
            or not all(isinstance(row, list) for row in record["table"])
            or not isinstance(record.get("frame"), str)):
        raise ValueError("Malformed comparison")

    def check(a, b, path):
        if isinstance(a, dict) and isinstance(b, dict) and a.keys() == b.keys():
            for key in a:
                check(a[key], b[key], f"{path}.{key}")
        elif isinstance(a, (list, tuple)) and isinstance(b, list) and len(a) == len(b):
            for i, (x, y) in enumerate(zip(a, b)):
                check(x, y, f"{path}[{i}]")
        elif type(a) is float and type(b) in (float, int) and abs(b) < 1e10:
            if not math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9):
                raise ValueError(f"Numerical mismatch at {path}")
        elif type(a) is not type(b) or a != b:
            raise ValueError(f"Mismatch at {path}")

    expected = compare(record["table"], record["frame"], record.get("gamma"))
    # The v1 matched analysis is unchanged. Keep earlier reports replayable.
    if record.get("version") in ("0.4.0", "0.5.0", "0.6.0"):
        expected["version"] = record["version"]
    check(expected, record, "report")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--verify", type=Path, help="recalculate a comparison JSON")
    source.add_argument("--file", type=Path, help="analyze your own aggregate CSV")
    parser.add_argument("--frame", choices=PARITY)
    parser.add_argument("--gamma", type=float)
    args = parser.parse_args()
    try:
        if args.file:
            if args.frame is None or args.gamma is None:
                parser.error("--file requires --frame and --gamma")
            with args.file.open(encoding="utf-8-sig", newline="") as f:
                result = compare(read_table(f), args.frame, args.gamma)
            print(json.dumps(result, allow_nan=False, indent=2))
        elif args.frame is not None or args.gamma is not None:
            parser.error("--frame and --gamma require --file")
        elif args.verify:
            with args.verify.open(encoding="utf-8") as f:
                raw = f.read(65537)
            if len(raw) > 65536:
                raise ValueError("Comparison exceeds 65536 characters")
            verify(json.loads(raw))
            print("All four analyses match the supplied counts and assumptions.")
        else:
            csv.writer(sys.stdout, lineterminator="\n").writerows(report())
    except (ValueError, OSError, csv.Error, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
