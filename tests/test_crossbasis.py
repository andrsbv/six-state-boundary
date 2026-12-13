"""Small exact checks for the conditional confidence sets and decision gates."""
from fractions import Fraction
from io import StringIO
from itertools import product
import json
from math import comb
from pathlib import Path
import subprocess
import sys
import unittest

from sixstate import crosscheck
from sixstate.crossbasis import MATCHED, SETTINGS, _interval, _right_tail, _window, read_settings

ROOT = Path(__file__).resolve().parents[1]
HEADER = "setting,n00,n01,n10,n11\n"


def exact_weights(n, r, c, odds):
    xs = range(max(0, r+c-n), min(r, c)+1)
    weights = {x: comb(r, x)*comb(n-r, c-x)*odds**x for x in xs}
    total = sum(weights.values())
    return {x: w/total for x, w in weights.items()}


def sample(q):
    # Phi+ has odd parity in Y. Mismatched probabilities are uniform.
    a, b = 10000-q, q
    rows = dict.fromkeys(SETTINGS, (5000,)*4)
    rows["XX"] = rows["ZZ"] = (a, b, b, a)
    rows["YY"] = (b, a, a, b)
    return rows


class Conditional(unittest.TestCase):
    def test_rational_enumeration_and_family_bound(self):
        for n in (2, 5, 9, 14):
            for r, c in product(range(n+1), repeat=2):
                intervals = {}
                for ratio in (Fraction(1, 9), Fraction(1), Fraction(13, 3)):
                    weights = exact_weights(n, r, c, ratio)
                    miss = 0
                    for x, prob in weights.items():
                        cells = (x, r-x, c-x, n-r-c+x)
                        actual = _right_tail(*cells, float(ratio))
                        tail = sum(v for i, v in weights.items() if i >= x)
                        self.assertAlmostEqual(actual, float(tail), places=13)
                        if x not in intervals:
                            intervals[x] = _interval(*cells)
                        low, high = intervals[x]
                        if low > ratio or (high is not None and high < ratio):
                            miss += prob
                    self.assertLessEqual(miss, Fraction(1, 900))

    def test_integer_windows_by_exact_enumeration(self):
        for r, c in product(range(16), repeat=2):
            for k in (1, 2):
                weights = [exact_weights(15, r, c, Fraction(q)) for q in (Fraction(1, k), k)]
                # Store the endpoints where the left and right tail first fit.
                allowed = [x for x in weights[0]
                           if sum(p for i, p in weights[0].items() if i <= x) >= Fraction(1, 1800)
                           and sum(p for i, p in weights[1].items() if i >= x) >= Fraction(1, 1800)]
                for a in (min(weights[0]), max(weights[0])):
                    row = (a, r-a, c-a, 15-r-c+a)
                    win = _window(row, k)
                    self.assertEqual(win["range_n00"], (min(allowed), max(allowed)))
                    u, v, w, z = win["nearest_counts"]
                    self.assertEqual((u+v, u+w, u+v+w+z), (r, c, 15))
                    self.assertEqual(u, min(allowed, key=lambda x: abs(x-a)))

    def test_symmetries_and_zeros(self):
        for a, b, c, d in [(4, 5, 8, 1), (820, 95, 25, 30), (0, 3, 4, 0)]:
            lo, hi = _interval(a, b, c, d)
            self.assertEqual((lo, hi), _interval(a, c, b, d))
            v, w = _interval(c, d, a, b)
            self.assertAlmostEqual(v*hi, 1.)
            if lo:
                self.assertAlmostEqual(w*lo, 1.)
            else:
                self.assertIsNone(w)
        self.assertEqual(_interval(0, 0, 17, 23), (0., None))
        self.assertEqual(_interval(10_000_000, 0, 0, 0), (0., None))

    def test_gate_precedence(self):
        rows = sample(600)
        self.assertEqual(crosscheck(rows, frame="phi+")["decision"], "positive")
        self.assertEqual(crosscheck(sample(3400), frame="phi+")["decision"], "negative")
        # A conflict suppresses an otherwise positive decision, even with missing data.
        del rows["YZ"]
        self.assertEqual(crosscheck(rows, frame="phi+")["decision"], "incomplete")
        rows["XY"] = (1, 9999, 9999, 1)
        result = crosscheck(rows, frame="phi+")
        self.assertEqual(result["matched"]["decision"], "positive")
        self.assertEqual(result["decision"], "incompatible")
        self.assertEqual(result["conflicts"], ["XY"])
        rows["XY"] = rows["YZ"] = (0, 0, 1, 2)
        self.assertEqual(crosscheck(rows, frame="phi+")["uninformative"], ["XY", "YZ"])
        self.assertEqual(crosscheck(rows, frame="phi+")["decision"], "incomplete")
        rows = {s: sample(600)[s] for s in MATCHED}
        self.assertIsNone(crosscheck(rows, frame="phi+")["min_k_observed_controls"])

    def test_relabel_outcomes_with_frame(self):
        rows = sample(350)
        rows["XX"] = (9999, 22, 37, 10001)
        shifted = rows.copy()
        for key in ("XX", "YY"):
            a, b, c, d = rows[key]
            shifted[key] = (b, a, d, c)
        first = crosscheck(rows, frame="phi+")
        second = crosscheck(shifted, frame="phi-")
        self.assertEqual(first["matched"], second["matched"])
        self.assertEqual(crosscheck(rows, frame="phi-")["decision"], "incompatible")

    def test_input_checks(self):
        body = "XX,1,1,1,1\nYY,1,1,1,1\nZZ,1,1,1,1\n"
        for bad in [body[:11], body+body, body.replace("YY", "Y"), body.replace("XX", "XA"),
                    body.replace("1", "0"), body.replace("1", "1.5"), body.replace("1", "-2"),
                    body.replace("1", "99999999"), body.replace(",1,1,", ",1,")]:
            with self.assertRaises(ValueError):
                read_settings(StringIO(HEADER+bad))
        valid = read_settings(StringIO(HEADER+body))
        for k in (True, float("nan"), 0, 101, float("inf")):
            with self.assertRaises(ValueError):
                crosscheck(valid, frame="phi-", k=k)
        for family in (1, 17, False, 18.):
            with self.assertRaises(ValueError):
                crosscheck(valid, frame="phi-", family=family)

    def test_published_cases_and_stdin(self):
        expected = [("waterloo", "phi-", "negative", ["YZ"]),
                    ("toronto", "phi+", "positive", ["XY", "XZ", "YX", "ZX", "ZY"])]
        for name, frame, sign, conflicts in expected:
            data = (ROOT/f"examples/{name}.csv").read_text()
            run = subprocess.run([sys.executable, "-m", "sixstate", "crosscheck",
                                  "-", "--frame", frame], text=True, input=data,
                                 check=True, capture_output=True)
            report = json.loads(run.stdout)
            self.assertEqual(report["decision"], "incompatible")
            self.assertEqual(report["matched"]["decision"], sign)
            self.assertEqual(report["conflicts"], conflicts)
            if name == "waterloo":
                info = report["settings"]["YZ"]["fixed_margins"]
                self.assertEqual(info["range_n00"], [3368, 3556])
                self.assertEqual(info["nearest_counts"], [3556, 3211, 3270, 3304])
                self.assertEqual(crosscheck(read_settings(StringIO(data)), frame=frame,
                                            family=18)["conflicts"], [])
            else:
                self.assertEqual(report["missing"], ["YZ"])
                self.assertEqual(crosscheck(read_settings(StringIO(data)), frame=frame,
                                            k=2)["decision"], "incomplete")
