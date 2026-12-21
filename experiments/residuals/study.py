"""Regenerate exact primary results and exploratory leave-one-setting-out checks."""
import argparse
import csv
from io import StringIO
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from sixstate.crossbasis import read_settings
from sixstate.residuals import OFF_AXIS, TERMS, analyze

SOURCES = {
    "waterloo": ROOT / "examples/waterloo.csv",
    "illinois": ROOT / "experiments/detectors/illinois-adjusted.csv",
    "toronto": ROOT / "examples/toronto.csv",
}


def tables():
    for name, path in SOURCES.items():
        with path.open(encoding="ascii", newline="") as f:
            yield name, read_settings(f)


def records():
    totals, cells = StringIO(), StringIO()
    summary = csv.writer(totals, lineterminator="\n")
    detail = csv.writer(cells, lineterminator="\n")
    summary.writerow(["source", "reference", "omit", "missing", "settings", *TERMS, "score",
                      *[k + "_share" for k in TERMS], "largest"])
    detail.writerow(["source", "reference", "setting", "n", "mu", "n_minus_mu",
                     "a", "b", "c", "n_c_minus_a_b", *TERMS, "score"])
    for name, table in tables():
        for mode in ("shared", "local"):
            for omit in [None] + [s for s in OFF_AXIS if s in table]:
                report = analyze(table, mode, omit)
                summary.writerow([name, mode, omit, " ".join(report["missing"]), len(report["rows"]),
                                  *report["parts"].values(), report["score"], *report["shares"].values(),
                                  " ".join(report["largest"])])
                if omit:
                    continue
                for s in OFF_AXIS:
                    row = report["rows"].get(s)
                    vals = ([row["observed"], row["expected"], *row["contrasts"].values(),
                             row["centered_numerator"], *row["parts"].values(), row["score"]]
                            if row else [""] * 12)
                    detail.writerow([name, mode, s, *vals])
    return {"summary.csv": totals.getvalue(), "settings.csv": cells.getvalue()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    for_check = parser.parse_args().check
    for filename, text in records().items():
        path = HERE / filename
        if for_check:
            if path.read_bytes() != text.encode("ascii"):
                raise SystemExit(f"Rebuild {filename} with experiments/residuals/study.py")
        else:
            path.write_bytes(text.encode("ascii"))
