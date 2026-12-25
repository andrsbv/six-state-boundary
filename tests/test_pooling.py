from itertools import product
from math import fsum, log2
from pathlib import Path
import subprocess
import sys
import unittest

from experiments.residuals.study import tables
from sixstate.pooling import CODES, information, relabel, scan
from sixstate.residuals import OFF_AXIS


def entropy(values):
    n = sum(values)
    return -fsum(x/n * log2(x/n) for x in values if x)


def by_entropy(cells):
    a, b, c, d = cells
    return entropy((a+b, c+d)) + entropy((a+c, b+d)) - entropy(cells)


class Pooling(unittest.TestCase):
    def test_entropy_formula_and_independence(self):
        for cells in product(range(5), repeat=4):
            if not sum(cells):
                continue
            a, b, c, d = cells
            value = information(cells)
            self.assertEqual(value == 0, a*d == b*c)
            self.assertAlmostEqual(float(value), by_entropy(cells), delta=2e-15)

    def test_pooled_can_be_higher_or_lower(self):
        table = dict.fromkeys(["XX", "YY", "ZZ"], (1, 1, 1, 1))
        # Perfect correlation and anticorrelation cancel.
        conditional, combined = scan(dict(table, XY=(1, 0, 0, 1), YX=(0, 1, 1, 0)))
        self.assertEqual(conditional, 1)
        self.assertEqual(combined["000000"][1], 0)
        # Two constant settings, each independent, can create a pooled association.
        conditional, combined = scan(dict(table, XY=(2, 0, 0, 0), YX=(0, 0, 0, 2)))
        self.assertEqual(conditional, 0)
        self.assertEqual(combined["000000"][1], 1)

    def test_axis_scope(self):
        values = (1, 2, 3, 4)
        for setting in OFF_AXIS:
            self.assertEqual(relabel(setting, values, "010000"),
                             (3, 4, 1, 2) if setting[0] == "Y" else values)
            self.assertEqual(relabel(setting, values, "000010"),
                             (2, 1, 4, 3) if setting[1] == "Y" else values)

    def test_all_codes_and_single_omissions(self):
        self.assertEqual(len(set(CODES)), 64)
        for name, table in tables():
            observed = [k for k in OFF_AXIS if k in table]
            self.assertEqual(len(observed), 5 if name == "toronto" else 6)
            for drop in [None, *observed]:
                kept = [k for k in observed if k != drop]
                conditional, combined = scan(table, drop)
                self.assertEqual(set(combined), set(CODES))
                for code, (counts, pooled) in combined.items():
                    rows = [relabel(k, table[k], code) for k in kept]
                    n = sum(sum(r) for r in rows)
                    reference = fsum(sum(r) * by_entropy(r) for r in rows) / n
                    self.assertEqual(n, sum(counts))
                    self.assertAlmostEqual(float(conditional), reference, delta=2e-15)
                    self.assertAlmostEqual(float(pooled), by_entropy(counts), delta=2e-15)
                    self.assertLess(pooled, conditional)
                    for mask in (0b111000, 0b000111):
                        other = format(int(code, 2) ^ mask, "06b")
                        self.assertAlmostEqual(float(pooled), float(combined[other][1]), delta=1e-16)

    def test_inputs_and_missing_rows(self):
        toronto = dict(tables())["toronto"]
        with self.assertRaises(ValueError):
            scan(toronto, "YZ")
        with self.assertRaises(ValueError):
            scan({k: toronto[k] for k in ("XX", "YY", "ZZ")})
        for cells in [(0, 0, 0, 0), (2, 3), (-1, 3, 4, 5), (True, 2, 1, 1)]:
            with self.assertRaises(ValueError):
                information(cells)
        with self.assertRaises(ValueError):
            relabel("XY", (1, 2, 3, 4), "123456")

    def test_snapshot(self):
        root = Path(__file__).resolve().parents[1]
        subprocess.run([sys.executable, root / "experiments/pooling/study.py", "--check"],
                       check=True)
