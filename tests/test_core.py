import csv
import io
import itertools
import json
import math
import subprocess
import sys
import unittest
from pathlib import Path

from sixstate import assess, channel, envelope, replay
from sixstate.evidence import MAX_N, mixture
from sixstate.model import THRESHOLD

ROOT = Path(__file__).resolve().parents[1]


class Geometry(unittest.TestCase):
    def test_same_mean(self):
        a, b = channel([.28]*3), channel([.23,.28,.33])
        for c in (a, b):
            self.assertAlmostEqual(c["mean"], .28)
            self.assertAlmostEqual(c["pauli_IXYZ"][0], .58)
        self.assertAlmostEqual(a["margin"], -.008)
        self.assertAlmostEqual(b["margin"], .019)
        self.assertEqual(a["maximizers"], list("XYZ"))
        self.assertEqual(b["maximizers"], ["Z"])

    def test_complete_regime_partition(self):
        cases = [(0., "all-positive"), (THRESHOLD, "nonnegative-with-boundary"),
                 (.28, "both-signs"), (1/3, "nonpositive-with-boundary"),
                 (.4, "all-negative"), (.5, "all-negative")]
        for m, value in cases:
            self.assertEqual(envelope(m)["regime"], value)

    def test_extremizers_and_root(self):
        for k in range(501):
            e = envelope(k/1000)
            for witness, d in zip(("min_example", "max_example"), e["range"]):
                c = channel(e[witness])
                self.assertAlmostEqual(c["mean"], e["mean"])
                self.assertAlmostEqual(c["margin"], d)
            t = e["zero_at_max_error"]
            if t is not None:
                x = (3*e["mean"] - t) / 2
                self.assertAlmostEqual(channel((x, x, t))["margin"], 0)

    def test_grid_against_weights_and_envelope(self):
        count = 0
        for ix, iy, iz in itertools.product(range(21), repeat=3):
            if 2 * max(ix, iy, iz) > ix + iy + iz:
                continue
            c = channel([ix/40, iy/40, iz/40])
            a, *p = c["pauli_IXYZ"]
            ref = max((a-v)**2-(a+v)*(1-a-v) for v in p)
            self.assertAlmostEqual(ref, c["margin"])
            lo, hi = envelope(c["mean"])["range"]
            self.assertLessEqual(lo-1e-13, ref)
            self.assertLessEqual(ref, hi+1e-13)
            count += 1
        self.assertGreater(count, 4000)

    def test_invalid(self):
        for q in [[0, 0, .01], [0]*4, [0, 0, True], [.6, .4, .4],
                  [math.nan]*3, [math.inf]*3, [-.1, .1, .2]]:
            with self.assertRaises(ValueError):
                channel(q)
        for m in (math.nan, math.inf, -.1, .501, False):
            with self.assertRaises(ValueError):
                envelope(m)


class Evidence(unittest.TestCase):
    def test_intervals(self):
        for n in (1, 1000, MAX_N):
            for s in (0, 1, n//2, n-1, n):
                lo, hi = mixture(s, n)
                self.assertLessEqual(lo, s/n)
                self.assertGreaterEqual(hi, s/n)
                self.assertAlmostEqual(1 - hi, mixture(n-s, n)[0], places=8)
        for s, n in [(1,0), (0,MAX_N+1), (-1,2), (3,2), (.5,1)]:
            with self.assertRaises(ValueError):
                mixture(s, n)

    def test_replay_all_uniform_and_adaptive_pilot_rows(self):
        for directory in ["pilot-data", "validation-data"]:
            with (ROOT / "experiments" / directory / "paths.csv").open() as f:
                for row in csv.DictReader(f):
                    if row["policy"] == "planned":
                        continue
                    t, e = (list(map(int, row[key].split("|"))) for key in ("counts", "errors"))
                    r = assess(t, e)
                    for v, k in zip(r["interval"], ["lower", "upper"]):
                        self.assertAlmostEqual(v, float(row[k]), places=8)
                    self.assertEqual(r["decision"], {"0":"undecided", "1":"positive",
                                     "-1":"negative"}[row["decision"]])

    def test_physical_abstention(self):
        r = assess([100000]*3, [0, 0, 45500])
        self.assertEqual(r["decision"], "incompatible")
        self.assertIsNone(r["interval"])

    def test_replay_untrusted_labels_and_bad_increments(self):
        header = "nx,ny,nz,ex,ey,ez,decision\n"
        row = "100,100,100,0,0,0,negative\n"
        result = replay(io.StringIO(header+row))
        self.assertEqual(result["first_stop"]["decision"], "positive")
        for data in [header, header+row+row, header+row+"101,101,101,0,0,2,bad\n",
                     header+"100,100,100,0,0,0,oops,extra\n", "nx,nx,ny,nz,ex,ey,ez\n"]:
            with self.assertRaises(ValueError):
                replay(io.StringIO(data))

    def test_cli(self):
        def cli(*args):
            return subprocess.run([sys.executable, "-m", "sixstate", *args], cwd=ROOT,
                                  capture_output=True, text=True)
        clean = cli("channel", ".23", ".28", ".33")
        self.assertEqual(json.loads(clean.stdout)["side"], "positive")
        bad = cli("channel", "0", "0", "0.3")
        self.assertEqual(bad.returncode, 2)
        self.assertNotIn("Traceback", bad.stderr)


if __name__ == "__main__":
    unittest.main()
