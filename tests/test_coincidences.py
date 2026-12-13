"""Invariants and public data regression tests, including adversarial input."""
import csv
from io import StringIO
from itertools import product
from pathlib import Path
import json
import math
import subprocess
import sys
import unittest

from sixstate import channel, coincidences
from sixstate.coincidences import PARITY, _band, _extrema, read_table
from sixstate.model import margins

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/lavoie-2010.csv"
TABLE = read_table(StringIO(EXAMPLE.read_text()))


class TestCoincidences(unittest.TestCase):
    def test_source_transcription_and_phases(self):
        data = coincidences(TABLE, frame="phi-", gamma=1)
        self.assertEqual([a["total"] for a in data["axes"]], [12498, 13027, 13183])
        self.assertEqual([a["errors"] for a in data["axes"]], [4033, 4487, 4010])
        self.assertEqual(data["balanced"]["reason"], "split")
        self.assertNotIn("margin", data["balanced"])
        self.assertEqual(data["pooled"]["decision"], "negative")
        z = data["axes"][2]["error"]
        self.assertEqual(z["cells"], ["01", "10"])
        self.assertEqual(z["counts"], (1736, 2274))
        self.assertAlmostEqual(z["min_gamma"], 1.158188383)
        self.assertAlmostEqual(data["balanced"]["first_zero"], 1.174032520)
        self.assertAlmostEqual(data["pooled"]["first_zero"], 1.141247129)

    def test_sensitivity_and_witnesses(self):
        for gamma, states in ((1.17, ("negative", "undecided")),
                              (1.20, ("undecided", "undecided"))):
            data = coincidences(TABLE, frame="phi-", gamma=gamma)
            for model, state in zip(("balanced", "pooled"), states):
                r = data[model]
                self.assertEqual(r["decision"], state)
                for i, name in enumerate(("at_min_margin", "at_max_margin")):
                    c = channel(r[name])
                    self.assertAlmostEqual(c["margin"], r["margin"][i])
                    self.assertAlmostEqual(c["pauli_IXYZ"][0], r["bell_overlap"][i])

    def test_exhaustive_small_physical_boxes(self):
        # The extremizers here also lie on this lattice. Enumerate all of it.
        grid = [i/8 for i in range(5)]
        points = [(q, max(margins(q))) for q in product(grid, repeat=3)
                  if max(q)*2 <= sum(q)]
        intervals = [(a, b) for a in grid for b in grid if a <= b]
        for box in product(intervals, repeat=3):
            inside = [d for q, d in points if all(l <= t <= h for (l, h), t in zip(box, q))]
            witnesses = _extrema(*zip(*box))
            if not inside:
                self.assertIsNone(witnesses)
                continue
            low, high = witnesses
            self.assertEqual(channel(low)["margin"], max(inside))
            self.assertEqual(channel(high)["margin"], min(inside))
            for q in witnesses:
                self.assertTrue(all(l <= t <= h for (l, h), t in zip(box, q)))

    def test_relabel_and_sparse_counts(self):
        # Measured Bell pairs, in X, Y and Z. Y anti-correlates for Phi+.
        same, opposite = (50000, 0, 0, 50000), (0, 50000, 50000, 0)
        fixtures = {"phi+": (same, opposite, same), "phi-": (opposite, same, same),
                    "psi+": (same, same, opposite), "psi-": (opposite,)*3}
        for name, table in fixtures.items():
            for frame in PARITY:
                result = coincidences(table, frame=frame, gamma=1)["balanced"]
                self.assertEqual(result["decision"], "positive" if frame == name else "incompatible")
                if name != frame:
                    self.assertEqual(result["reason"], "physical")
                    self.assertIsNone(result["first_feasible"])
        self.assertEqual(_band(0, 0), (0, 1))
        for n in (1, 10_000_000):
            self.assertAlmostEqual(_band(0, n)[1], -math.expm1(-math.log(1800)/n), places=10)
            self.assertAlmostEqual(_band(n, n)[0], math.exp(-math.log(1800)/n), places=10)
        sparse = coincidences([[0, 0, 1, 0]]*3, frame="phi-", gamma=1)
        self.assertEqual(sparse["balanced"]["first_zero"], 1)

    def test_malformed_tables_and_parameters(self):
        s = EXAMPLE.read_text()
        for bad in ["", s.replace("n01", "n00"), s+s, s.replace("Z,", "Y,"),
                    s.replace("Y,", "A,"), s.replace(",4626", ""), s.replace("4188", "-1"),
                    s.replace("4188", "1.3"), s.replace("X,", "X,0,")]:
            with self.assertRaises((ValueError, csv.Error)):
                read_table(StringIO(bad))
        for bad in (math.nan, math.inf, -1, 0, True, 101, "1"):
            with self.assertRaises(ValueError):
                coincidences(TABLE, frame="phi-", gamma=bad)
        for bad in ((0, 0, 0, 0), (0, 0, 4), (1, 2, True, 4), (1, -2, 3, 4), (10**7, 1, 1, 2)):
            with self.assertRaises(ValueError):
                coincidences([bad]*3, frame="phi-", gamma=1)
        with self.assertRaises(ValueError):
            coincidences(TABLE, frame="auto", gamma=1)

    def test_round_trip_cli_stdin(self):
        run = subprocess.run([sys.executable, "-m", "sixstate", "coincidences", "-",
                              "--frame", "phi-", "--gamma", "1.2"],
                             text=True, input=EXAMPLE.read_text(), capture_output=True, check=True)
        report = json.loads(run.stdout)
        self.assertEqual(report["balanced"]["decision"], "undecided")
        self.assertEqual(report["table"][1], list(TABLE[1]))


if __name__ == "__main__":
    unittest.main()
