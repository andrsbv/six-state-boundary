"""End-to-end report checks and interaction thresholds."""
from io import StringIO
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

from sixstate import crosscheck, verify_crosscheck
from sixstate.crossbasis import SETTINGS, read_settings, _intervals, _matched

ROOT = Path(__file__).resolve().parents[1]


def run(data, **pins):
    return verify_crosscheck(StringIO(json.dumps(data)), **pins)


def sample():
    table = dict.fromkeys(SETTINGS, (50,)*4)
    table["XX"] = table["ZZ"] = (800, 200, 200, 800)
    table["YY"] = (200, 800, 800, 200)
    return table


class TestReport(unittest.TestCase):
    def test_external_inputs_and_choices(self):
        r = crosscheck(sample(), frame="phi+", family=18, k=1.25)
        self.assertTrue(run(r, table=sample(), frame="phi+", k=1.25, family=18)["consistent"])
        self.assertFalse(run(r)["external_counts_checked"])
        for pins in ({"family": 9}, {"k": 1.25000001}, {"frame": "psi-"},
                     {"table": {**sample(), "XY": (51, 50, 50, 49)}}):
            with self.assertRaises(ValueError):
                run(r, **pins)
        r["version"] = "0.6.0"
        self.assertTrue(run(r)["consistent"])
        r.update(schema="sixstate.crossbasis.v1", version="0.5.0")
        r.pop("sensitivity")
        self.assertTrue(run(r)["consistent"])

    def test_discrete_and_numerical_edits(self):
        for path, value in [
            ("decision", "negative"), ("matched.decision", "incomplete"),
            ("matched.margin.0", .76), ("matched.at_min_margin.2", None),
            ("settings.XY.fixed_margins.nearest_counts.0", 49),
            ("settings.XY.counts.0", True), ("settings.XY.counts", None),
            ("settings.XY.flip", 0), ("settings.ZY.odds.1", 1.0003),
            ("sensitivity.first_joint_fit", 1.1), ("sensitivity.at_joint_fit", "undecided"),
            ("extra", True), ("version", "0.2.0"), ("family", 9.0), ("frame", []),
            ("k", None), ("schema", "sixstate.crossbasis.v1"), ("settings", []),
            ("first_zero_matched", float("nan")), ("search_limit", 100.0)
        ]:
            r = json.loads(json.dumps(crosscheck(sample(), frame="phi+")))
            target = r
            *chain, last = path.split(".")
            for key in chain:
                target = target[key]
            target[int(last) if last.isdigit() else last] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                run(r)

    def test_invalid_documents(self):
        for text in ('{"a":1,"a":2}', "[]", '[NaN]', " "*65537, "["*1200+"]"*1200):
            with self.assertRaises(ValueError):
                verify_crosscheck(StringIO(text))

    def test_cli_replay_and_mismatch(self):
        path = ROOT/"examples/waterloo.csv"
        report = subprocess.check_output([sys.executable, "-m", "sixstate", "crosscheck",
                                          str(path), "--frame", "phi-"], text=True)
        for frame, code in [("phi-", 0), ("psi+", 2)]:
            p = subprocess.run([sys.executable, "-m", "sixstate", "verify-crosscheck", "-",
                                "--input", str(path), "--frame", frame, "--k", "1",
                                "--family", "9"], input=report, text=True, capture_output=True)
            self.assertEqual(p.returncode, code)
            if not code:
                self.assertEqual(json.loads(p.stdout)["decision"], "incompatible")
            else:
                self.assertIn("unexpected frame", p.stderr)

    def test_first_admissible_k_is_inside_its_own_window(self):
        with (ROOT/"examples/waterloo.csv").open() as stream:
            data = read_settings(stream)
        a, b, c, d = data["YZ"]
        for row, step in [((a, b, c, d), -1), ((b, a, d, c), 1)]:
            data["YZ"] = row
            k = crosscheck(data, frame="phi-")["settings"]["YZ"]["min_k"]
            for value, shift in [(math.nextafter(k, 1.), step), (k, 0), (math.nextafter(k, 2.), 0)]:
                report = crosscheck(data, frame="phi-", k=value)
                window = report["settings"]["YZ"]["fixed_margins"]
                self.assertEqual("YZ" in report["conflicts"], bool(shift))
                self.assertEqual(window["shift_n00"], shift)
                self.assertEqual(window["nearest_counts"][0], row[0]+shift)
                if value == k:
                    report["version"] = "0.6.0"
                    window["shift_n00"] = step
                    with self.assertRaisesRegex(ValueError, "shift_n00"):
                        run(report)

    def test_first_joint_fit(self):
        with (ROOT/"examples/waterloo.csv").open() as stream:
            table = read_settings(stream)
        result = crosscheck(table, frame="phi-")
        path = result["sensitivity"]
        self.assertEqual(path["at_joint_fit"], "negative")
        self.assertEqual(path["first_joint_fit"], result["min_k_observed_controls"])
        self.assertLess(path["first_undecided_matched"], result["first_zero_matched"])
        rows = _intervals(table, "phi-")
        for sign, delta in [("negative", -1e-6), ("undecided", 1e-6)]:
            self.assertEqual(_matched(rows, path["first_undecided_matched"]+delta)["decision"], sign)
        del table["XY"]
        r = crosscheck(table, frame="phi-")
        self.assertEqual(r["decision"], "incompatible")
        self.assertEqual(r["sensitivity"]["at_joint_fit"], "incomplete")
        self.assertIsNone(r["sensitivity"]["first_joint_fit"])

    def test_limits_and_physical_obstruction(self):
        t = sample()
        for cells, outcome in [((0, 0, 1, 2), "incomplete"),
                               ((0, 500, 500, 0), "outside_search")]:
            t["XY"] = cells
            r = crosscheck(t, frame="phi+")
            self.assertIsNone(r["sensitivity"]["first_joint_fit"])
            self.assertEqual(r["sensitivity"]["at_joint_fit"], outcome)
        t = sample()
        t["XX"] = (200, 800, 800, 200)
        r = crosscheck(t, frame="phi+")
        self.assertEqual(r["decision"], "incompatible")
        self.assertGreater(r["sensitivity"]["first_physical_match"], 1.)
        self.assertEqual(r["sensitivity"]["at_joint_fit"], "undecided")
        t["XX"] = (0, 500, 500, 0)
        r = crosscheck(t, frame="phi+")
        self.assertIsNone(r["sensitivity"]["first_physical_match"])
        self.assertTrue(run(r)["consistent"])
