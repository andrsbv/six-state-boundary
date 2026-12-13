"""Build the two-source, fixed-table comparison without external data access."""
import argparse
import csv
from hashlib import sha256
from io import StringIO
from pathlib import Path
import sys

from optical import compare

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sixstate.crossbasis import MATCHED, SETTINGS, _intervals, _evaluate, _window, read_settings  # noqa: E402

SOURCES = {
    "waterloo": ("phi-", "7d613faba49ffc73be2bdd35c3b4ce1aa75b98b236bd7b2a8c48da3bbe0486a7"),
    "toronto": ("phi+", "d63390c3be0c1c27c8fbbac7877068522f075937a1eb83d422a1cf2b80e15909"),
}
LEVELS = (1., 1.10, 1.25, 1.50, 2.)
OUT = ROOT / "experiments" / "cross-basis"


def load(name):
    frame, digest = SOURCES[name]
    data = (ROOT/"examples"/(name+".csv")).read_bytes().replace(b"\r\n", b"\n")
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"{name} input differs from the analysis plan")
    return read_settings(StringIO(data.decode("ascii"))), frame


def fmt(x):
    if x is None:
        return ""
    return f"{x:.9f}" if isinstance(x, float) else x


def tables():
    settings = [("source", "family", "pair", "total", "flip", "odds_low", "odds_high", "control_k")]
    windows = [("source", "family", "k", "pair", "low_n00", "high_n00", "shift_n00")]
    decisions = [("source", "family", "k", "matched", "d_min", "d_max", "conflicts",
                  "missing", "joint", "first_k_observed", "first_k_zero_matched")]
    matched = [("source", "frame", "matched_total", "method", "first_gamma",
                "first_zero_gamma", "strict_sign")]
    for source in SOURCES:
        counts, frame = load(source)
        sample = [counts[k] for k in MATCHED]
        result = compare(sample, frame, 1.)
        for method in ("kl", "cp"):
            m = result["methods"][method]["balanced"]
            lo, hi = m["first_feasible"], m["first_zero"]
            check = compare(sample, frame, (lo+hi)/2)["methods"][method]["balanced"]
            matched.append((source, frame, sum(map(sum, sample)), method, lo, hi, check["decision"]))
        for family in (9, 18):
            rows = _intervals(counts, frame, family)
            for name in SETTINGS:
                if name not in rows:
                    settings.append((source, family, name, None, None, None, None, None))
                    continue
                row = rows[name]
                settings.append((source, family, name, sum(counts[name]), int(row["flip"]),
                                 *row["odds"], row.get("min_k")))
            for k in LEVELS:
                d = _evaluate(rows, k)
                for pair, row in rows.items():
                    if pair not in MATCHED:
                        band = _window(row["counts"], k, .01/(2*family))
                        windows.append((source, family, k, pair, *band["range_n00"],
                                        band["shift_n00"]))
                decisions.append((source, family, k, d["matched"]["decision"],
                                  *d["matched"]["margin"], " ".join(d["conflicts"]),
                                  " ".join(d["missing"]), d["decision"],
                                  d["min_k_observed_controls"], d["first_zero_matched"]))
    return {"matched.csv": matched, "settings.csv": settings, "decisions.csv": decisions,
            "windows.csv": windows}


def write(rows):
    buf = StringIO()
    csv.writer(buf, lineterminator="\n").writerows([fmt(x) for x in row] for row in rows)
    return buf.getvalue()


def check_tables(out=OUT, *, check=True):
    if not check:
        out.mkdir(parents=True, exist_ok=True)
    for name, rows in tables().items():
        path, data = out/name, write(rows)
        if check:
            if path.read_text(encoding="ascii") != data:
                raise ValueError(f"{path} has changed")
        else:
            path.write_text(data, encoding="ascii", newline="\n")
        print(f"{name}  {len(rows)-1} rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="write tables here instead of checking")
    args = parser.parse_args()
    check_tables(args.out or OUT, check=args.out is None)
