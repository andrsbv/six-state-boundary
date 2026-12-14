"""Ensure the offline likelihood decision agrees with the rational CLI."""
import csv
import json
from pathlib import Path
import random
import shutil
import subprocess
import unittest

from experiments.axis_drift import OUTPUT, decide


@unittest.skipUnless(shutil.which("node"), "Node 18+ required")
class TestAxisBrowser(unittest.TestCase):
    def test_endpoint_decisions_and_evidence(self):
        rng = random.Random(196)
        cases = []
        with OUTPUT.open(encoding="ascii") as stream:
            for row in csv.DictReader(stream):
                n, gap = int(row["copies"]), int(row["gap"])
                d = (n*7843//1_000_000 - 1)//2
                reference = [n*73//200+d, n*73//200-d, n*27//200+d, n*27//200-d]
                blind = int(row["blind_mdeg"])
                for angle in (0, 3000, int(row["bare_mdeg"]), int(row["win_mdeg"]),
                              int(row["loss_mdeg"]), blind-1, blind, 25000):
                    cuts = sorted(rng.sample(range(1, n), 3))
                    random_counts = [y-x for x, y in zip([0]+cuts, cuts+[n])]
                    for counts in (reference, random_counts):
                        cases.append([n, gap, angle, counts])
        script = """
const {decide} = require("./docs/axis-test.js");
const cases = JSON.parse(require("fs").readFileSync(0,"utf8"));
console.log(JSON.stringify(cases.map(args => decide(...args))));
"""
        raw = subprocess.check_output(["node", "-e", script], input=json.dumps(cases),
                                      cwd=Path(__file__).resolve().parents[1], text=True)
        for args, answer in zip(cases, json.loads(raw), strict=True):
            ref = decide(*args)
            self.assertEqual(answer["decision"], ref["decision"], args)
            if ref["log_b_over_a"] is None:
                self.assertNotIn("low", answer)
                continue
            for key, value in zip(("low", "high"), ref["log_b_over_a"]):
                self.assertAlmostEqual(answer[key], float(value),
                                       delta=max(2e-15, abs(float(value))*5e-16))
