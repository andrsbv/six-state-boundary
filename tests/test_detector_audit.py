"""Exercise the fixture audit and check the archived importer counts independently."""

import csv
import itertools
import json
import subprocess
import sys
import unittest
from pathlib import Path

from sixstate.detector_audit import audit
from sixstate.detectors import DETECTORS, ORDER, fixture, restore

ROOT = Path(__file__).resolve().parents[1]


class DetectorAuditTests(unittest.TestCase):
    def setUp(self):
        self.data = fixture({s: (2, 5, 7, 3) for s in ORDER})
        self.rows = self.data["data"]

    def test_reuse_across_settings_and_shuffling(self):
        self.rows[:] = [row for i in range(4) for row in self.rows[i::4]]
        self.assertEqual(
            audit(self.data),
            {
                "valid": True,
                "collisions": [],
                "missing": [],
                "mismatches": [],
            },
        )
        self.assertEqual(restore(self.data)["YY"], (2, 5, 7, 3))

    def test_nonadjacent_rows_and_multiple_settings(self):
        self.rows[1]["detectors_used"] = [0, 1]
        self.rows[35]["detectors_used"] = [2, 1]
        self.rows[1], self.rows[34] = self.rows[34], self.rows[1]
        before = json.dumps(self.data)
        report = audit(self.data)
        self.assertFalse(report["valid"])
        self.assertEqual(
            report["collisions"],
            [
                {
                    "setting": "ZZ",
                    "detectors": [0, 1],
                    "records": [{"row": 1, "basis": "HH"}, {"row": 35, "basis": "HV"}],
                },
                {
                    "setting": "YY",
                    "detectors": [2, 1],
                    "records": [{"row": 2, "basis": "LR"}, {"row": 36, "basis": "LL"}],
                },
            ],
        )
        self.assertEqual(
            report["missing"],
            [
                {"setting": "ZZ", "detectors": [0, 3]},
                {"setting": "YY", "detectors": [2, 3]},
            ],
        )
        self.assertEqual(json.dumps(self.data), before)
        with self.assertRaises(ValueError):
            restore(self.data)

    def test_bijection_can_still_violate_the_convention(self):
        self.rows[0]["detectors_used"] = [0, 3]
        self.rows[1]["detectors_used"] = [0, 1]
        out = audit(self.data)
        self.assertFalse(out["valid"])
        self.assertEqual((out["missing"], out["collisions"]), ([], []))
        self.assertEqual(len(out["mismatches"]), 2)
        self.assertEqual(
            out["mismatches"][0],
            {"setting": "ZZ", "row": 1, "basis": "HH", "actual": [0, 3], "expected": [0, 1]},
        )

    def test_all_directed_copies(self):
        for index, name in enumerate(ORDER):
            for dst, src in itertools.permutations(range(4), 2):
                row = self.rows[4 * index + dst]
                row["detectors_used"] = list(DETECTORS[src])
                out = audit(self.data)
                self.assertEqual(
                    out["missing"], [{"setting": name, "detectors": list(DETECTORS[dst])}]
                )
                self.assertEqual([r["row"] for r in out["mismatches"]], [4 * index + dst + 1])
                self.assertEqual(
                    [x["detectors"] for x in out["collisions"]], [list(DETECTORS[src])]
                )
                row["detectors_used"] = list(DETECTORS[dst])

    def test_invalid_metadata_is_not_a_wiring_diagnosis(self):
        for key, value in (
            ("counts", [0, 0, -1]),
            ("integration_time", 0),
            ("basis", ["H", "V"]),
            ("detectors_used", [False, 1]),
            ("detectors_used", [0, 4]),
            ("detectors_used", None),
        ):
            bad = [dict(self.rows[0], **{key: value})] + self.rows[1:]
            with self.subTest(key=key), self.assertRaises(ValueError):
                audit(dict(self.data, data=bad))

    def test_cli_exit_codes(self):
        def run(text):
            return subprocess.run(
                [sys.executable, "-m", "sixstate.detector_audit", "-"],
                cwd=ROOT,
                input=text,
                capture_output=True,
                text=True,
            )

        good = run(json.dumps(self.data))
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertTrue(json.loads(good.stdout)["valid"])
        self.rows[2]["detectors_used"] = [0, 1]
        bad = run(json.dumps(self.data))
        self.assertEqual(bad.returncode, 1, bad.stderr)
        self.assertEqual(json.loads(bad.stdout), audit(self.data))
        self.assertEqual(run("[]").returncode, 2)

    def test_archived_counts_against_combinatorics(self):
        # A copy can preserve canonical order only between adjacent slots.
        # Each of the six directed adjacent copies has 12 favorable orders.
        for revision in ("merged", "guard"):
            with (ROOT / "experiments/detectors" / f"{revision}-collisions.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertCountEqual(
                [(r["source"], r["setting"]) for r in rows],
                itertools.product(("illinois", "waterloo"), ORDER),
            )
            for row in rows:
                actual = {k: int(v) for k, v in row.items() if k not in ("source", "setting")}
                guard = revision == "guard"
                self.assertEqual(
                    actual,
                    dict(
                        controls=24,
                        preserved=24,
                        unchanged=0 if guard else 6 * 12,
                        changed=0 if guard else 12 * 24 - 6 * 12,
                        rejected=12 * 24 if guard else 0,
                        swap_pairs=0 if guard else 144,
                        swaps_changed=0 if guard else 144,
                    ),
                )
