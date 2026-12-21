"""Run from the repository root with the pinned KwiatLab source on PYTHONPATH."""

import argparse
import csv
import hashlib
import io
import json
import random
import sys
import warnings
from contextlib import redirect_stdout
from copy import deepcopy
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import QuantumTomography as qt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from sixstate.crossbasis import read_settings
from sixstate.detectors import fixture

INPUTS = {
    "illinois": HERE / "illinois-adjusted.csv",
    "waterloo": ROOT / "examples/waterloo.csv",
}
TOL = 1e-4
REVISIONS = {
    "base": (
        "7e7e24c3c6ca8855c8feba64a9999e8dff281aff",
        "5e3f7f716b18bd2c9e8323794072e0d3283455f9",
        "d9c8b0f92a47238bd2f0c2901010ba752c22b5a5",
    ),
    "merged": (
        "225dee004af8e2082e8a72b2f60eb53b1d78cd37",
        "3c90cccf12907bf4bc82ea0c918b6812ce4f60d4",
        "91dc27f9dbe7c88bdcc26406e331ff1d03087acd",
    ),
    "guard": (
        "225dee004af8e2082e8a72b2f60eb53b1d78cd37 + detector tuple check",
        "03383cb13967aa81daf042c0a59ed64df7785d03",
        "91dc27f9dbe7c88bdcc26406e331ff1d03087acd",
    ),
    "pr71": (
        "42882d806274c6d52d5f36b9c49a376782eb4e73",
        "9b5ebee84f2e987ccb74fc025dbbf6f36804f35e",
        "1f0a7077ca060f0885b9a5f56e058b15c10b04cd",
    ),
}


def check_source(revision):
    """Catch an accidental import from the other tree or a site installation."""
    folder = Path(qt.__file__).resolve().parent
    for name, expected in zip(
        ("TomoClass.py", "Utilities.py"), REVISIONS[revision][1:]
    ):
        data = (folder / name).read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() != expected:
            raise ValueError(f"unexpected {folder / name} for {revision}")


def cases(records):
    for order in permutations(range(4)):
        yield (
            "".join(map(str, order)),
            [records[i + j] for i in range(0, 36, 4) for j in order],
        )
    for seed in range(32):
        shuffled = records.copy()
        random.Random(seed).shuffle(shuffled)
        yield f"seed-{seed}", shuffled


def mapping_ok(tomo, table):
    # Independent oracle. For this convention a row must start with H, D or R
    # on each side. Group ordering is free. Neither file position nor detector
    # sorting is used to identify a setting in the imported array.
    vectors = {
        "Z": np.array([1, 0]),
        "X": np.array([1, 1]) / np.sqrt(2),
        "Y": np.array([1, 1j]) / np.sqrt(2),
    }
    actual = {}
    for states, counts in zip(tomo.measurements, tomo.counts, strict=True):
        axes = []
        for state in states.reshape(2, 2):
            matches = [
                a
                for a, v in vectors.items()
                if np.allclose(state / np.linalg.norm(state), v, rtol=0, atol=1e-12)
            ]
            if len(matches) != 1:
                return False
            axes.extend(matches)
        actual["".join(axes)] = tuple(counts.tolist())
    return actual == table


def read_input(path, payload):
    path.write_text(json.dumps(payload), encoding="utf-8")
    tomo = qt.Tomography()
    # The base revision prints every projection on import.
    with redirect_stdout(io.StringIO()):
        tomo.import_data(str(path))
    return tomo


def compare(path, source, *, require_guard=False):
    with INPUTS[source].open(encoding="utf-8", newline="") as stream:
        table = read_settings(stream)
    payload = fixture(table)
    baseline = None
    for label, data in cases(payload["data"]):
        row = {
            "source": source,
            "order": label,
            "mapping": 0,
            "same_fit": 0,
            "max_abs": "",
            "error": "",
            "warnings": "",
        }
        with warnings.catch_warnings(record=True) as notes:
            warnings.simplefilter("always")
            try:
                tomo = read_input(path, dict(payload, data=data))
                row["mapping"] = int(mapping_ok(tomo, table))
                rho = tomo.run_tomography()[0]
                if rho.shape != (4, 4) or not np.isfinite(rho).all():
                    raise ValueError("invalid fitted matrix")
                if label == "0123":
                    baseline = rho.copy()
                if baseline is None:
                    raise ValueError("no canonical fit")
                gap = float(np.max(np.abs(rho - baseline)))
                row.update(same_fit=int(gap <= TOL), max_abs=f"{gap:.9g}")
            except Exception as exc:  # noqa: BLE001 - preserve failed imports and fits in the CSV
                row["error"] = f"{type(exc).__name__}: {exc}"
            row["warnings"] = " | ".join(dict.fromkeys(str(w.message) for w in notes))
        if label == "0123" and (not row["mapping"] or not row["same_fit"]):
            raise RuntimeError(f"invalid reference: {row}")
        yield row

    bad = deepcopy(payload)
    bad["data"][1]["detectors_used"] = [0, 1]  # HV now collides with HH
    for label in ("HH-first", "HV-first"):
        try:
            counts = read_input(path, bad).counts[0].tolist()
            if require_guard:
                raise AssertionError(f"{source} {label} accepted a duplicate detector tuple")
            print(source, label, "duplicate detector accepted", counts, file=sys.stderr)
        except ValueError as exc:
            if require_guard and "duplicate detectors_used" not in str(exc):
                raise
            print(source, label, "duplicate rejected", exc, file=sys.stderr)
        bad["data"][:2] = bad["data"][1::-1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision", choices=REVISIONS)
    args = parser.parse_args()
    check_source(args.revision)
    with TemporaryDirectory() as root:
        output = csv.DictWriter(
            sys.stdout,
            fieldnames=[
                "source",
                "order",
                "mapping",
                "same_fit",
                "max_abs",
                "error",
                "warnings",
            ],
            lineterminator="\n",
        )
        output.writeheader()
        failed = 0
        for source in INPUTS:
            for row in compare(Path(root) / "input.json", source, require_guard=args.revision == "guard"):
                output.writerow(row)
                failed += not (row["mapping"] and row["same_fit"])
        print("Failed valid cases", failed, file=sys.stderr)
        if args.revision != "base" and failed:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
