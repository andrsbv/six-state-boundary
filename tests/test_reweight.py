import csv
from fractions import Fraction
from itertools import permutations
import unittest

from experiments.pooling.reweight import HERE, line, records, scan, excess
from experiments.residuals.study import tables
from sixstate.residuals import OFF_AXIS


def reference(table, give, take, k):
    """Normalize each setting separately, then form the weighted marginals."""
    probs = [Fraction(0) for _ in range(4)]
    total = 0
    for name in OFF_AXIS:
        if name not in table:
            continue
        cells = table[name]
        n = sum(cells)
        weight = n + k * ((name == take) - (name == give))
        total += weight
        for i, x in enumerate(cells):
            probs[i] += weight * Fraction(x, n)
    assert sum(probs) == total
    _, b, c, d = (x/total for x in probs)
    return 1_000_000 * (d - (c+d)*(b+d))


class WeightTransfers(unittest.TestCase):
    def test_every_direction_and_boundary(self):
        summary = {"waterloo": (0, None), "illinois": (14, (1592, "YX", "ZY")),
                   "toronto": (9, (19001, "ZX", "XZ"))}
        with (HERE / "weights.csv").open(encoding="ascii") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 80)
        self.assertEqual(sum(int(r["limit"]) for r in rows), 5_879_483)
        for name, table in tables():
            expected = set(permutations([p for p in OFF_AXIS if p in table], 2))
            flips = []
            for row in (r for r in rows if r["source"] == name):
                give, take = row["give"], row["take"]
                expected.remove((give, take))
                start, step, limit = line(table, give, take)
                self.assertEqual(sum(step), 0)
                self.assertEqual(limit, int(row["limit"]))
                first = int(row["first_opposite"] or 0)
                for k in {0, limit, first, max(0, first-1)}:
                    self.assertEqual(excess(start, step, k), reference(table, give, take, k))
                if first:
                    sign = reference(table, give, take, 0)
                    self.assertGreater(sign * reference(table, give, take, first-1), 0)
                    self.assertLess(sign * reference(table, give, take, first), 0)
                    flips.append((first, give, take))
            self.assertFalse(expected)
            self.assertEqual((len(flips), min(flips, default=None)), summary[name])

    def test_interior_reversal_zero_and_missing_pair(self):
        base = dict.fromkeys(["XX", "YY", "ZZ"], (1, 1, 1, 1))
        # Both endpoints are negative. Only step 3 of 10 is positive.
        table = dict(base, XY=(0, 2, 3, 5), YZ=(2, 1, 1, 0))
        self.assertEqual(scan(*line(table, "XY", "YZ")), (3, 1, 0))
        # At step 1 the pooled table is exactly independent. Step 2 reverses.
        table = dict(base, XY=(2, 0, 0, 2), YZ=(0, 1, 1, 0))
        self.assertEqual(scan(*line(table, "XY", "YZ")), (2, 3, 1))
        table["XY"] = (1, 0, 0, 1)
        self.assertEqual(scan(*line(table, "XY", "YZ")), (None, 0, 0))
        for pair in (("XY", "XY"), ("XY", "XX"), ("ZX", "XY")):
            with self.assertRaises(ValueError):
                line(table, *pair)

    def test_snapshot(self):
        self.assertEqual((HERE / "weights.csv").read_bytes(), records())
