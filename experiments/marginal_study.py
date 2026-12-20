"""Regenerate the two-table comparison with fixed axis order and tail budget."""
import argparse
import csv
import io
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sixstate.crossbasis import read_settings
from sixstate.marginals import marginals

DEST = ROOT / "experiments/cross-basis/marginals.csv"


def render():
    stream = io.StringIO()
    out = csv.writer(stream, lineterminator="\n")
    out.writerow(("source", "station", "axis", "setting_1", "setting_2", "zero_1", "one_1",
                  "zero_2", "one_2", "delta_pp", "or_lower", "or_upper", "status"))
    for source in ("waterloo", "toronto"):
        with (ROOT / "examples" / (source + ".csv")).open(encoding="utf-8") as f:
            result = marginals(read_settings(f))
        for row in result["contrasts"]:
            a, b = (v or ("", "") for v in row["counts"])
            interval = row["odds"]
            bounds = (["inf" if v is None else f"{v:.9f}" for v in interval]
                      if interval else ["", ""])
            delta = row["delta_pp"]
            out.writerow((source, row["station"], row["axis"], *row["settings"], *a, *b,
                          "" if delta is None else f"{delta:.7f}", *bounds, row["status"]))
    return stream.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    data = render()
    if parser.parse_args().check:
        if data != DEST.read_text(encoding="utf-8"):
            raise SystemExit("Regenerate with python experiments/marginal_study.py")
        print("All twelve planned comparisons match the reference file.")
    else:
        DEST.write_text(data, encoding="utf-8")
