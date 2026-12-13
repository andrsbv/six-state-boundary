"""Sensitivity to interval construction for the matched cells of Lavoie et al."""
import csv
from pathlib import Path
import sys

from scipy.stats import beta

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sixstate.coincidences import _band, _prepare, _summarize, read_table  # noqa: E402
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


if __name__ == "__main__":
    csv.writer(sys.stdout, lineterminator="\n").writerows(report())
