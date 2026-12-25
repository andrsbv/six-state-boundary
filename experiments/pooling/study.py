"""Rebuild the 192 full coding results and 17 leave-one-setting-out summaries."""
import argparse
import csv
from io import StringIO
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from experiments.residuals.study import tables
from sixstate.pooling import scan
from sixstate.residuals import OFF_AXIS


def records():
    full, summary = StringIO(), StringIO()
    writer = csv.writer(full, lineterminator="\n")
    stats = csv.writer(summary, lineterminator="\n")
    writer.writerow(["source", "code_AX_AY_AZ_BX_BY_BZ", "n00", "n01", "n10", "n11",
                     "conditional_bits", "pooled_bits"])
    stats.writerow(["source", "omit", "missing", "total", "conditional_bits",
                    "original_bits", "min_bits", "max_bits", "above_conditional"])
    for name, table in tables():
        missing = " ".join(k for k in OFF_AXIS if k not in table)
        for omit in [None] + [k for k in OFF_AXIS if k in table]:
            conditional, report = scan(table, omit)
            values = [v for _, v in report.values()]
            counts, original = report["000000"]
            stats.writerow([name, omit, missing, sum(counts), f"{conditional:.15f}",
                            f"{original:.15f}", f"{min(values):.15f}", f"{max(values):.15f}",
                            sum(v > conditional for v in values)])
            if omit is None:
                for code, (cells, value) in report.items():
                    writer.writerow([name, code, *cells, f"{conditional:.15f}", f"{value:.15f}"])
    return {"codes.csv": full.getvalue(), "summary.csv": summary.getvalue()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    for filename, text in records().items():
        path = HERE / filename
        if check:
            if path.read_bytes() != text.encode("ascii"):
                raise SystemExit(f"Rebuild {filename} with experiments/pooling/study.py")
        else:
            path.write_bytes(text.encode("ascii"))
