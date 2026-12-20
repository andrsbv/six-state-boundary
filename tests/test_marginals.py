"""Calibration checks independent of the selected Bell reference."""
from contextlib import redirect_stdout
from io import StringIO
from itertools import product
import json
from math import comb
from pathlib import Path
import shutil
import subprocess
import unittest

from sixstate.__main__ import main
from sixstate.crossbasis import SETTINGS, _interval, _right_tail, read_settings
from sixstate.marginals import marginals, TAIL

ROOT = Path(__file__).resolve().parents[1]


def data(name):
    with (ROOT / f"examples/{name}.csv").open() as f:
        return read_settings(f)


def uniform():
    return {key: (100,)*4 for key in SETTINGS}


class MarginalTests(unittest.TestCase):
    def test_sources_and_cli(self):
        stream = StringIO()
        with redirect_stdout(stream):
            main(["marginals", str(ROOT / "examples/waterloo.csv")])
        result = json.loads(stream.getvalue())
        self.assertEqual(result["tail"], .01/24)
        rows = result["contrasts"]
        self.assertEqual(rows[0]["counts"], [[6325, 6710], [6283, 6446]])
        self.assertEqual(rows[3]["counts"], [[6344, 6359], [6658, 6597]])
        self.assertEqual([x["status"] for x in rows], ["contains_one"]*6)
        rows = marginals(data("toronto"))["contrasts"]
        self.assertEqual([x["status"] for x in rows],
                         ["different", "missing", "different", "different", "different", "missing"])
        self.assertAlmostEqual(rows[3]["delta_pp"], 3.1859832, places=6)
        self.assertIsNone(rows[1]["odds"])
        self.assertIsNone(rows[1]["counts"][1])

    def test_only_one_distribution_changes(self):
        t = uniform()
        # All within-setting cross products agree. Only the first X share moves.
        t["XY"] = (180, 180, 20, 20)
        rows = marginals(t)["contrasts"]
        self.assertEqual([v["status"] for v in rows], ["different"]+["contains_one"]*5)
        self.assertEqual(rows[0]["delta_pp"], 40.)
        self.assertEqual(t["XY"][0]*t["XY"][3], t["XY"][1]*t["XY"][2])
        # Strong within-setting dependence with every marginal unchanged.
        t["XY"] = (180, 20, 20, 180)
        self.assertGreater(_interval(*t["XY"])[0], 1)
        self.assertTrue(all(v["delta_pp"] == 0 for v in marginals(t)["contrasts"]))

    def test_transpose_and_matched_invariance(self):
        t = data("waterloo")
        rows = marginals(t)["contrasts"]
        t["XX"] = (0, 0, 1, 2)
        self.assertEqual(marginals(t)["contrasts"], rows)
        flipped = {k[::-1]: (a, c, b, d) for k, (a, b, c, d) in t.items()}
        for row, other in zip(rows[3:]+rows[:3], marginals(flipped)["contrasts"]):
            for key in ("counts", "delta_pp", "odds", "status"):
                self.assertEqual(row[key], other[key])

    def test_zero_and_missing_are_distinct(self):
        t = uniform()
        t["XY"] = t["XZ"] = (0, 0, 15, 15)
        item = marginals(t)["contrasts"][0]
        self.assertEqual(item["status"], "uninformative")
        self.assertEqual(item["odds"], (0., None))
        t["XY"] = (15, 15, 0, 0)
        self.assertEqual(marginals(t)["contrasts"][0]["status"], "different")
        del t["XZ"]
        self.assertEqual(marginals(t)["contrasts"][0]["status"], "missing")
        t["XX"] = (True, 1, 2, 3)
        with self.assertRaises(ValueError):
            marginals(t)

    def test_all_small_supports(self):
        # Independent binomial-coefficient weights, including endpoint tables.
        for r, s in product(range(1, 7), repeat=2):
            for zero in range(r+s+1):
                support = range(max(0, zero-s), min(r, zero)+1)
                for odds in (.125, 1., 8.):
                    w = {x: comb(r, x)*comb(s, zero-x)*odds**x for x in support}
                    rejected = 0.
                    for x in support:
                        counts = (x, r-x, zero-x, s-zero+x)
                        tail = sum(w[y] for y in support if y >= x)/sum(w.values())
                        self.assertAlmostEqual(_right_tail(*counts, odds), tail, places=13)
                        low, high = _interval(*counts, TAIL)
                        if low > odds or (high is not None and high < odds):
                            rejected += w[x]/sum(w.values())
                    self.assertLessEqual(rejected, 2*TAIL+1e-14)

    @unittest.skipUnless(shutil.which("node"), "requires Node")
    def test_node_agreement(self):
        tables = [data(name) for name in ("waterloo", "toronto", "xy-0", "xy-5000")]
        tables += [dict(uniform(), XY=(0, 0, 50, 50), XZ=(0, 0, 50, 50)),
                   dict(uniform(), XY=(0, 0, 20, 20), XZ=(20, 20, 0, 0))]
        js = """const c = require('./docs/conditional.js');
        console.log(JSON.stringify(JSON.parse(require('fs').readFileSync(0,'utf8')).map(c.marginals)));"""
        browser = json.loads(subprocess.check_output(["node", "-e", js], cwd=ROOT,
                                                     input=json.dumps(tables), text=True))
        for t, result in zip(tables, browser):
            py = json.loads(json.dumps(marginals(t)))
            for a, b in zip(result["contrasts"], py["contrasts"]):
                if a["odds"]:
                    for k in range(2):
                        self.assertAlmostEqual(a["odds"][k], b["odds"][k], places=10)
                a.pop("odds")
                b.pop("odds")
                self.assertAlmostEqual(a.pop("delta_pp"), b.pop("delta_pp"), places=10)
            self.assertEqual(result, py)
