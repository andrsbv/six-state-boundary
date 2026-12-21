import csv
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import subprocess
import sys
import unittest

from sixstate.crossbasis import read_settings
from sixstate.residuals import OFF_AXIS, analyze

ROOT = Path(__file__).resolve().parents[1]
MATCHED = dict.fromkeys(["XX", "YY", "ZZ"], (1, 2, 3, 4))


class Residuals(unittest.TestCase):
    def test_against_direct_cells(self):
        for cells in product(range(5), repeat=4):
            if not sum(cells):
                continue
            table = dict(MATCHED, XY=cells, ZX=(1, 4, 2, 8))
            a, b, c, d = cells
            for mode in ("shared", "local"):
                report = analyze(table, mode)
                self.assertEqual(report["rows"]["XY"]["centered_numerator"], 4*(a*d-b*c))
                direct = 0
                for axis in ("XY", "ZX"):
                    mu = F(sum(cells)+15, 2) if mode == "shared" else F(sum(table[axis]))
                    term = sum((v-mu/4)**2 / (mu/2) for v in table[axis])
                    self.assertEqual(report["rows"][axis]["score"], term)
                    direct += term
                self.assertEqual(report["score"], direct)
                self.assertEqual(sum(report["shares"].values()), 1)

    def test_different_exposures_with_uniform_cells(self):
        table = dict(MATCHED, XY=(2,)*4, YX=(6,)*4)
        shared = analyze(table)
        self.assertEqual(shared["parts"]["total"], 4)
        self.assertEqual(shared["largest"], ["total"])
        local = analyze(table, "local")
        self.assertEqual(local["score"], 0)
        self.assertEqual(local["largest"], [])
        self.assertTrue(all(x is None for x in local["shares"].values()))

    def test_independent_product_and_parity_control(self):
        case = analyze(dict(MATCHED, XY=(9, 3, 3, 1)))
        self.assertEqual(case["largest"], ["first", "second"])
        self.assertEqual(case["rows"]["XY"]["centered_numerator"], 0)
        self.assertEqual(case["parts"]["parity"], F(1, 2))
        parity = analyze(dict(MATCHED, XY=(4, 1, 1, 4)))
        self.assertEqual(parity["largest"], ["parity"])
        self.assertEqual(parity["score"], F(9, 5))

    def test_missing_and_excluded(self):
        with (ROOT / "examples/toronto.csv").open() as f:
            table = read_settings(f)
        for mode in ("shared", "local"):
            whole = analyze(table, mode)
            self.assertEqual(whole["missing"], ["YZ"])
            self.assertEqual(whole["largest"], ["second"])
            changes = []
            for axis in whole["rows"]:
                report = analyze(table, mode, axis)
                self.assertEqual(report["missing"], ["YZ"])
                self.assertEqual(report["omitted"], axis)
                self.assertNotIn(axis, report["rows"])
                if report["largest"] != whole["largest"]:
                    changes.append((axis, report["largest"]))
            self.assertEqual(changes, [("ZY", ["parity"])])
        self.assertEqual(analyze(table, omit="ZY")["rows"]["XY"]["expected"], F(620513, 4))
        for omit in ("XX", "YZ", "bad"):
            with self.assertRaises(ValueError):
                analyze(table, omit=omit)
        with self.assertRaises(ValueError):
            analyze(MATCHED)
        with self.assertRaises(ValueError):
            analyze(dict(MATCHED, XY=(1,)*4), omit="XY")
        with self.assertRaises(ValueError):
            analyze(table, "auto")

    def test_exchange_stations(self):
        table = {k: (5, 4, 1, i) for i, k in enumerate(OFF_AXIS)}
        flipped = {k[::-1]: (a, c, b, d) for k, (a, b, c, d) in table.items()}
        original = analyze({**MATCHED, **table})
        other = analyze({**MATCHED, **flipped})
        self.assertEqual(other["parts"]["first"], original["parts"]["second"])
        self.assertEqual(other["parts"]["second"], original["parts"]["first"])
        self.assertEqual(other["parts"]["parity"], original["parts"]["parity"])

    def test_frozen_tables(self):
        folder = ROOT / "experiments/residuals"
        subprocess.run([sys.executable, str(folder / "study.py"), "--check"], check=True)
        with (folder / "summary.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 40)
        largest = {(r["source"], r["reference"]): r["largest"] for r in rows if not r["omit"]}
        self.assertEqual(list(largest.values()), ["first", "first", "parity", "parity", "second", "second"])
        changes = [(r["source"], r["reference"], r["omit"]) for r in rows
                   if r["largest"] != largest[r["source"], r["reference"]]]
        self.assertEqual(changes, [("toronto", "shared", "ZY"), ("toronto", "local", "ZY")])
        with (folder / "settings.csv").open() as f:
            detail = list(csv.DictReader(f))
        self.assertEqual(len(detail), 36)
        self.assertEqual([r["setting"] for r in detail if not r["score"]], ["YZ", "YZ"])

    def test_published_rounding(self):
        with (ROOT / "experiments/residuals/summary.csv").open() as f:
            rows = list(csv.DictReader(f))
        report = (ROOT / "docs/residuals.md").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")

        def share(row, key):
            # Round once from the exact ratio, including after a deletion.
            return f"{float(100 * F(row[key + '_share'])):.2f}%"

        for row in rows:
            if not row["omit"]:
                label = {"first": "A", "second": "B", "parity": "Parity"}[row["largest"]]
                fields = [row["source"].title(), row["reference"].title()]
                fields += [f"{float(F(row[k])):,.2f}" if F(row[k]) else "0"
                           for k in ("total", "first", "second", "parity", "score")]
                fields += [share(row, "total"), label + " " + share(row, row["largest"])]
                self.assertIn("| " + " | ".join(fields) + " |", report)
            if row["source"] == "toronto" and row["omit"] == "ZY":
                self.assertIn(share(row, "parity"), report)
                self.assertIn(share(row, "second"), report)
                if row["reference"] == "shared":
                    self.assertIn(share(row, "parity"), readme)
