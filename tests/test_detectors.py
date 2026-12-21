"""Check the two-detector JSON bridge offline, without fitting any state."""

import csv
import itertools
import json
import random
import unittest
from copy import deepcopy
from pathlib import Path

from sixstate.crossbasis import read_settings
from sixstate.detectors import fixture, restore

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "experiments/detectors"


def table(path):
    with path.open(encoding="ascii", newline="") as f:
        return read_settings(f)


class DetectorTests(unittest.TestCase):
    def test_orientation_and_source(self):
        t = table(DATA / "illinois-adjusted.csv")
        rows = fixture(t)["data"]
        # Read by basis label independently of the exporter's column order.
        by_label = {
            "".join(d["basis"]): (d["detectors_used"], d["counts"][2]) for d in rows
        }
        self.assertEqual(len(by_label), 36)
        self.assertEqual(by_label["HV"], ([0, 3], 150))
        self.assertEqual(by_label["VH"], ([2, 1], 220))
        self.assertEqual(by_label["AL"], ([2, 3], 19544))
        self.assertEqual(by_label["LD"], ([2, 1], 21207))
        self.assertEqual(by_label["DL"], ([0, 3], 19975))
        self.assertEqual(by_label["RR"], ([0, 1], 38717))
        with self.assertRaisesRegex(ValueError, "all nine settings"):
            fixture(table(ROOT / "examples/toronto.csv"))

    def test_source_cells_by_polarizer_label(self):
        # Independently read as H,V,D,A,R,L on each side. This layout
        # differs from both the XYZ block CSV and detector permutation.
        # Altepeter, James & Kwiat, Fig. 7(b), p. 30 (adjusted values).
        illinois = (
            (40230, 150, 19970, 20533, 21988, 18910),
            (220, 39094, 18542, 20050, 18003, 21054),
            (20556, 19706, 333, 39918, 20475, 19975),
            (20010, 18629, 38011, 440, 18931, 19544),
            (19900, 19649, 17423, 21755, 38717, 401),
            (20761, 19330, 21207, 18804, 483, 39382),
        )
        # Lavoie et al., Table III, p. 9. D/A stand for +/-.
        waterloo = (
            (4547, 1736, 3195, 3053, 3142, 3026),
            (2274, 4626, 3463, 3544, 3539, 3464),
            (3244, 3039, 1935, 4188, 3208, 3117),
            (3261, 3185, 4277, 2098, 3385, 3325),
            (3560, 3207, 3282, 3183, 4310, 2283),
            (3266, 3308, 3062, 3176, 2204, 4230),
        )
        for source, cells in [(DATA / "illinois-adjusted.csv", illinois),
                              (ROOT / "examples/waterloo.csv", waterloo)]:
            actual = {tuple(r["basis"]): r["counts"][2]
                      for r in fixture(table(source))["data"]}
            labels = "HVDARL"
            for i, first in enumerate(labels):
                for j, second in enumerate(labels):
                    with self.subTest(source=source.name, pair=first + second):
                        self.assertEqual(actual[first, second], cells[i][j])

    def test_every_order_and_full_shuffles(self):
        for name in [DATA / "illinois-adjusted.csv", ROOT / "examples/waterloo.csv"]:
            t = table(name)
            data = json.loads(json.dumps(fixture(t)))
            rows = data["data"]
            for order in itertools.permutations(range(4)):
                perm = [rows[j + k] for j in range(0, 36, 4) for k in order]
                self.assertEqual(restore(dict(data, data=perm)), t)
            for seed in range(32):
                shuffled = rows.copy()
                random.Random(seed).shuffle(shuffled)
                self.assertEqual(restore(dict(data, data=shuffled)), t)

    def test_ambiguous_and_incompatible_inputs(self):
        original = fixture(table(ROOT / "examples/waterloo.csv"))
        for swap in [True, False]:
            d = deepcopy(original)
            d["data"][1]["detectors_used"] = [0, 1]
            if swap:
                d["data"].reverse()
            with self.assertRaisesRegex(ValueError, "detectors_used"):
                restore(d)
        for key, value in [
            ("counts", [0, 0, True]),
            ("counts", [0, 1, 100]),
            ("counts", [0, 0, -1]),
            ("integration_time", 2),
            ("integration_time", True),
            ("basis", ["H", "V"]),
            ("basis", ["bad", "H"]),
            ("relative_intensity", 1.1),
            ("detectors_used", [False, True]),
        ]:
            d = deepcopy(original)
            d["data"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                restore(d)
        with self.assertRaises(ValueError):
            restore(dict(original, data=original["data"][:-1]))
        with self.assertRaises(ValueError):
            restore(dict(original, relative_efficiency=[]))

    def test_recorded_fits(self):
        # Verify classification and coverage of the archived replay, without
        # pretending that CI ran the optional third-party MLE implementation.
        expected = {"".join(p) for p in itertools.permutations("0123")}
        expected.update(f"seed-{seed}" for seed in range(32))
        for revision in ("base", "pr71"):
            with (DATA / f"{revision}.csv").open(
                encoding="ascii", newline=""
            ) as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 112)
            for name in ("illinois", "waterloo"):
                group = [r for r in rows if r["source"] == name]
                self.assertEqual({r["order"] for r in group}, expected)
                self.assertEqual(
                    sum(int(r["same_fit"]) for r in group),
                    4 if revision == "base" else 56,
                )
                for r in group:
                    self.assertFalse(r["error"])
                    self.assertEqual(
                        int(r["same_fit"]), int(float(r["max_abs"]) <= 1e-4)
                    )
                    self.assertEqual(
                        int(r["mapping"]),
                        int(revision == "pr71" or r["order"] == "0123"),
                    )
