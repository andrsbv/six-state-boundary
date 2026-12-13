"""Recompute the fixed study and invert full-support log probabilities independently."""
import csv
from io import StringIO
import unittest

import numpy as np
from scipy.optimize import brentq
from scipy.special import gammaln
from scipy.stats import hypergeom
from scipy.stats.contingency import odds_ratio

from basis_study import ROOT, SOURCES, check_tables, load
from sixstate.crossbasis import MATCHED, _interval, _intervals, _evaluate
from sixstate.coincidences import read_table
from sixstate.model import channel


def oracle(cells, family):
    """All possible tables at these margins, no recurrence or tail pruning."""
    a, b, c, d = cells
    r, s, delta = a+b, a+c, d-a
    x = np.arange(max(0, -delta), min(r, s)+1, dtype=float)
    base = -sum(gammaln(1+v) for v in (x, r-x, s-x, delta+x))
    idx = int(a-x[0])

    def residual(log_odds, lower):
        logs = base + (x-a)*log_odds
        mass = np.exp(logs-logs.max())
        tail = mass[idx:] if lower else mass[:idx+1]
        return tail.sum()/mass.sum() - .01/(2*family)

    return [np.exp(brentq(residual, -60, 60, args=(side,), xtol=1e-13))
            for side in (True, False)]


class TestBasisStudy(unittest.TestCase):
    def test_frozen_tables(self):
        check_tables()
        table, _ = load("waterloo")
        original = (ROOT/"examples/lavoie-2010.csv").read_text()
        lines = ["basis,n00,n01,n10,n11"]
        lines += [s[0]+","+",".join(map(str, table[s])) for s in MATCHED]
        self.assertEqual("\n".join(lines)+"\n", original)
        self.assertEqual(read_table(StringIO(original)), tuple(table[s] for s in MATCHED))
        toronto, _ = load("toronto")
        self.assertNotIn("YZ", toronto)
        self.assertEqual(sum(map(sum, toronto.values())), 1237087)
        self.assertEqual(sum(map(sum, table.values())), 116942)

    def test_all_34_conditional_intervals(self):
        for source in SOURCES:
            counts, frame = load(source)
            for family in (9, 18):
                estimates = _intervals(counts, frame, family)
                for setting, cells in counts.items():
                    a, b, c, d = cells
                    if ((source == "waterloo" and setting == "XX") or
                            (source == "toronto" and setting == "YY")):
                        cells = b, a, d, c
                    expected = oracle(cells, family)
                    np.testing.assert_allclose(estimates[setting]["odds"], expected,
                                               atol=1e-10, rtol=1e-8)
                for k in (1, 1.10, 1.25, 1.50, 2.):
                    r = _evaluate(estimates, k)["matched"]
                    for i, field in enumerate(["at_min_margin", "at_max_margin"]):
                        self.assertAlmostEqual(channel(r[field])["margin"], r["margin"][i])

    def test_all_fixed_margin_windows(self):
        # Direct normalized CDFs on the full support at both odds limits.
        with (ROOT/"experiments/cross-basis/windows.csv").open() as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), 110)
        for row in rows:
            a, b, c, d = load(row["source"])[0][row["pair"]]
            r, s = a+b, a+c
            x = np.arange(max(0, a-d), min(r, s)+1)
            base = -sum(gammaln(1+v) for v in (x, r-x, s-x, x+d-a))
            t = .01/(2*int(row["family"]))
            ends = []
            for sign in (-1, 1):
                logp = base + sign*x*np.log(float(row["k"]))
                mass = np.exp(logp-logp.max())
                if sign == 1:
                    mass = mass[::-1]
                pos = np.searchsorted(mass.cumsum(), t*mass.sum())
                ends.append(x[pos if sign == -1 else -1-pos])
            self.assertEqual(list(map(int, (row["low_n00"], row["high_n00"]))), ends)
            self.assertEqual(int(row["shift_n00"]), max(ends[0], min(a, ends[1]))-a)

    def test_conditional_package_on_small_tables(self):
        for row in ((14, 2, 5, 7), (52, 81, 19, 37), (1, 9, 11, 3)):
            ci = odds_ratio(np.reshape(row, (2, 2))).confidence_interval(confidence_level=1-.01/9)
            np.testing.assert_allclose(_interval(*row), [ci.low, ci.high], rtol=1e-8)

    def test_fragile_control(self):
        cells = load("waterloo")[0]["YZ"]
        a, b, c, d = cells
        # Doubled smaller inclusive tail, not probability-ordered Fisher.
        p = 2*hypergeom.sf(a-1, a+b+c+d, a+b, a+c)
        self.assertAlmostEqual(p, .00076539986508, places=12)
        self.assertLess(9*p, .01)
        self.assertGreater(18*p, .01)
        self.assertLess(_interval(*cells, tail=.01/36)[0], 1.)
        self.assertGreater(_interval(*cells)[0], 1.)
