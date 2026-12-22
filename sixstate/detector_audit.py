"""Locate detector conflicts in Six-State Boundary's two-qubit JSON fixtures."""

import argparse
import json
import sys

from .detectors import DETECTORS, ORDER, _parse


def audit(payload):
    """Report all assignments within each setting. Row numbers start at one."""
    _, assignments = _parse(payload)
    seen = {}
    mismatches = []
    for setting, number, basis, ids, expected in assignments:
        seen.setdefault((setting, ids), []).append({"row": number, "basis": basis})
        if ids != expected:
            mismatches.append(
                {
                    "setting": setting,
                    "row": number,
                    "basis": basis,
                    "actual": list(ids),
                    "expected": list(expected),
                }
            )

    missing, collisions = [], []
    for setting in ORDER:
        for ids in DETECTORS:
            uses = seen.get((setting, ids), [])
            info = {"setting": setting, "detectors": list(ids)}
            if not uses:
                missing.append(info)
            elif len(uses) > 1:
                collisions.append(dict(info, records=uses))
    return {
        "valid": not mismatches,
        "collisions": collisions,
        "missing": missing,
        "mismatches": mismatches,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="fixture file, or - for standard input")
    args = parser.parse_args()
    try:
        if args.file == "-":
            result = audit(json.load(sys.stdin))
        else:
            with open(args.file, encoding="utf-8") as stream:
                result = audit(json.load(stream))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
