"""Build the browser's measured results and permutations without the MLE package."""
import csv
import itertools
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sixstate.crossbasis import read_settings
from sixstate.detectors import fixture, ORDER

DATA = ROOT / "experiments/detectors"
DEST = ROOT / "docs/detector-data.js"


def bundle():
    orders = {}
    for perm in itertools.permutations(range(4)):
        key = "".join(map(str, perm))
        orders[key] = [i + k for i in range(0, 36, 4) for k in perm]
    for seed in range(32):
        labels = list(range(36))
        random.Random(seed).shuffle(labels)
        orders[f"seed-{seed}"] = labels
    sources = {}
    for name, path in [("illinois", DATA / "illinois-adjusted.csv"),
                       ("waterloo", ROOT / "examples/waterloo.csv")]:
        with path.open(encoding="ascii", newline="") as stream:
            sources[name] = {"fixture": fixture(read_settings(stream))}
        for revision in ("base", "pr71"):
            readings = {}
            with (DATA / f"{revision}.csv").open(encoding="ascii", newline="") as stream:
                for row in csv.DictReader(stream):
                    if row["source"] != name:
                        continue
                    key = row["order"]
                    gap = float(row["max_abs"])
                    if (key in readings or row["error"] or not 0 <= gap <= 2
                            or int(row["same_fit"]) != int(gap <= 1e-4)):
                        raise ValueError(f"unexpected row in {revision}: {row}")
                    readings[key] = [gap, bool(row["warnings"])]
            if orders.keys() != readings.keys():
                raise ValueError("incomplete permutation inventory")
            sources[name][revision] = readings
    out = {"sources": sources, "settings": ORDER, "orders": orders}
    return "// Generated from the two archived fit tables by scripts/detector_data.py.\n" + \
        "const DETECTORS = " + json.dumps(out, separators=(",", ":")) + ";\n"
