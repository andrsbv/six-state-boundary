"""Compare one copied detector tuple with its matched, unmodified control.

Run with the corresponding KwiatLab source on PYTHONPATH. See docs/detectors.md.
"""

import argparse
import csv
import sys
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from replay import INPUTS, check_source, fixture, mapping_ok, read_input, read_settings

from sixstate.detectors import ORDER


def trials(path, table, block):
    """Change a single setting, leaving all eight other settings in place."""
    data = fixture(table)
    start = 4 * block
    records = data["data"][start : start + 4]
    reference = np.array([table[s] for s in ORDER])
    stats = dict(
        controls=0, preserved=0, unchanged=0, changed=0, rejected=0, swap_pairs=0, swaps_changed=0
    )
    pairs = {}
    for order in permutations(range(4)):
        data["data"][start : start + 4] = [records[i] for i in order]
        control = read_input(path, data)
        stats["controls"] += 1
        if not mapping_ok(control, table):
            raise RuntimeError(f"Control mismatch in {ORDER[block]} for {order}")
        stats["preserved"] += 1
        for dst, src in permutations(range(4), 2):
            rows = data["data"].copy()
            rows[start + order.index(dst)] = dict(
                records[dst], detectors_used=records[src]["detectors_used"]
            )
            try:
                counts = read_input(path, dict(data, data=rows)).counts
            except ValueError as exc:
                if "duplicate detectors_used" not in str(exc):
                    raise
                stats["rejected"] += 1
                continue
            # Compare the entire count array, including the untouched settings.
            if counts.shape != reference.shape:
                raise ValueError("unexpected count array shape")
            stats["unchanged" if np.array_equal(counts, reference) else "changed"] += 1
            # Erase only the order of the two tied records to identify a pair.
            key = dst, src, tuple(src if i == dst else i for i in order)
            if key in pairs:
                stats["swap_pairs"] += 1
                stats["swaps_changed"] += int(not np.array_equal(pairs.pop(key), counts))
            else:
                pairs[key] = counts.copy()
    if pairs:
        raise RuntimeError("only one order of a tied pair was accepted")
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision", choices=("merged", "guard"))
    args = parser.parse_args()
    check_source(args.revision)
    results = []
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "counts.json"
        for name, filename in INPUTS.items():
            with filename.open(encoding="utf-8", newline="") as stream:
                table = read_settings(stream)
            for index, setting in enumerate(ORDER):
                row = trials(path, table, index)
                expected = 288 if args.revision == "guard" else 0
                if row["rejected"] != expected:
                    raise RuntimeError(f"Unexpected rejections for {name}/{setting}: {row}")
                results.append(dict(source=name, setting=setting, **row))
    output = csv.DictWriter(sys.stdout, fieldnames=results[0], lineterminator="\n")
    output.writeheader()
    output.writerows(results)


if __name__ == "__main__":
    main()
