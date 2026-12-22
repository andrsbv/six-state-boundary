"""Export a complete 3×3 table as a two-detector Quantum-Tomography JSON fixture.

Detector labels, unit exposure and zero singles are synthetic. Never enable
accidental correction on these fixtures. See docs/detectors.md for scope.
"""

import argparse
import csv
import json
from pathlib import Path

from .crossbasis import _validate, read_settings

LABELS = {"Z": "HV", "X": "DA", "Y": "RL"}
ORDER = tuple(a + b for a in LABELS for b in LABELS)
DETECTORS = ((0, 1), (0, 3), (2, 1), (2, 3))


def fixture(table):
    """Build 36 records in canonical setting and detector order."""
    _validate(table)
    if set(table) != set(ORDER):
        raise ValueError("all nine settings are required, with no imputation")
    data = []
    for pair in ORDER:
        first, second = (LABELS[key] for key in pair)
        for k, value in enumerate(table[pair]):
            data.append(
                {
                    "basis": [first[k // 2], second[k % 2]],
                    "detectors_used": list(DETECTORS[k]),
                    "counts": [0, 0, value],
                    "integration_time": 1,
                }
            )
    return {
        "n_qubits": 2,
        "n_detectors_per_qubit": 2,
        "n_measurements_per_qubit": 6,
        "measurement_states": {
            "H": [1, 0],
            "V": [0, 1],
            "D": [1, 1],
            "A": [1, -1],
            "R": [1, "1j"],
            "L": [1, "-1j"],
        },
        "data": data,
    }


def _parse(payload):
    """Validate the shared schema, leaving the detector assignment to the caller."""
    template = fixture({s: (1, 0, 0, 0) for s in ORDER})
    schema = template.pop("data")
    if not isinstance(payload, dict) or set(payload) != set(template) | {"data"}:
        raise ValueError("expected only the fields of a two-detector fixture")
    # JSON numbers such as 1.0 and booleans such as true compare equal
    # to Python integers. The fixture schema preserves the original types.
    metadata = {key: payload[key] for key in template}
    if json.dumps(metadata, sort_keys=True) != json.dumps(template, sort_keys=True):
        raise ValueError(
            "unsupported detector configuration or polarization convention"
        )
    rows = payload["data"]
    if not isinstance(rows, list) or len(rows) != 36:
        raise ValueError("need exactly 36 detector records")
    expected = {tuple(r["basis"]): (i, r) for i, r in enumerate(schema)}
    cells = [None] * 36
    assignments = []
    for number, row in enumerate(rows, 1):
        labels = row.get("basis") if isinstance(row, dict) else None
        if (
            not isinstance(labels, list)
            or len(labels) != 2
            or not all(isinstance(x, str) for x in labels)
            or tuple(labels) not in expected
        ):
            raise ValueError("unknown polarization pair")
        i, reference = expected[tuple(labels)]
        if cells[i] is not None:
            raise ValueError("duplicate outcome in setting " + ORDER[i // 4])
        ids, counts = row.get("detectors_used"), row.get("counts")
        if (not isinstance(ids, list) or not all(type(x) is int for x in ids)
                or tuple(ids) not in DETECTORS):
            raise ValueError("inconsistent detectors_used for " + "".join(labels))
        if (
            not isinstance(counts, list)
            or len(counts) != 3
            or counts[:2] != [0, 0]
            or not all(type(x) is int for x in counts)
            or type(row.get("integration_time")) is not int
            or row["integration_time"] != 1
            or set(row) != set(reference)
        ):
            raise ValueError(
                "only unit-exposure fixtures with zero singles are supported"
            )
        cells[i] = counts[2]
        assignments.append((ORDER[i // 4], number, "".join(labels), tuple(ids), DETECTORS[i % 4]))
    table = {s: tuple(cells[4 * i : 4 * i + 4]) for i, s in enumerate(ORDER)}
    _validate(table)
    return table, assignments


def restore(payload):
    """Invert this exact fixture schema in any order. Reject ambiguous metadata."""
    table, assignments = _parse(payload)
    for _, _, basis, ids, expected in assignments:
        if ids != expected:
            raise ValueError("inconsistent detectors_used for " + basis)
    return table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="setting,n00,n01,n10,n11")
    args = parser.parse_args()
    try:
        with args.csv.open(encoding="utf-8", newline="") as stream:
            print(json.dumps(fixture(read_settings(stream)), indent=2))
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
