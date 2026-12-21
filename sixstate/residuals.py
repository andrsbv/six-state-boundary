"""Decompose a four-cell optical discrepancy with exact rational arithmetic."""
import argparse
import csv
from fractions import Fraction
import json
from pathlib import Path

from .crossbasis import SETTINGS, _validate, read_settings

OFF_AXIS = tuple(s for s in SETTINGS if s[0] != s[1])
TERMS = ("total", "first", "second", "parity")


def analyze(table, reference="shared", omit=None):
    """Compare off-axis cells to equal probabilities. Missing settings have no score."""
    _validate(table)
    if reference not in ("shared", "local"):
        raise ValueError("reference must be shared or local")
    if omit is not None and (omit not in OFF_AXIS or omit not in table):
        raise ValueError("can only omit an observed off-axis setting")
    active = [s for s in OFF_AXIS if s in table and s != omit]
    if not active:
        raise ValueError("at least one observed off-axis setting is required")
    mean = Fraction(sum(sum(table[s]) for s in active), len(active))
    rows = {}
    sums = dict.fromkeys(TERMS, Fraction(0))
    for setting in active:
        a, b, c, d = table[setting]
        n = a+b+c+d
        mu = mean if reference == "shared" else Fraction(n)
        first, second, parity = a+b-c-d, a-b+c-d, a-b-c+d
        contrasts = dict(zip(TERMS, (n-mu, first, second, parity)))
        parts = {k: v*v / (2*mu) for k, v in contrasts.items()}
        for k, value in parts.items():
            sums[k] += value
        rows[setting] = {
            "counts": list(table[setting]),
            "observed": n,
            "expected": mu,
            "contrasts": contrasts,
            "centered_numerator": n*parity - first*second,
            "parts": parts,
            "score": sum(parts.values()),
        }
    total = sum(sums.values())
    return {
        "reference": reference,
        "missing": [s for s in OFF_AXIS if s not in table],
        "omitted": omit,
        "rows": rows,
        "parts": sums,
        "score": total,
        "shares": {k: v / total if total else None for k, v in sums.items()},
        "largest": [k for k in TERMS if total and sums[k] == max(sums.values())],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="setting,n00,n01,n10,n11 including XX, YY, ZZ")
    parser.add_argument("--reference", choices=("shared", "local"), default="shared")
    parser.add_argument("--omit", choices=OFF_AXIS)
    args = parser.parse_args()
    try:
        with args.csv.open(encoding="utf-8", newline="") as stream:
            result = analyze(read_settings(stream), args.reference, args.omit)
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, default=str, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
