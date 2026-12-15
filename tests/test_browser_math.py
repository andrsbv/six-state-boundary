"""Exercise the actual JavaScript kernels from Python. No browser required."""
import csv
import io
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from sixstate import channel, envelope, replay, sensitivity
from sixstate.evidence import mixture

ROOT = Path(__file__).resolve().parents[1]


def js(source):
    command = 'const s = require("./docs/model.js");\n' + source
    return subprocess.check_output(["node", "-e", command], text=True, cwd=ROOT)


@unittest.skipUnless(shutil.which("node"), "Node required for cross-language checks")
class CrossCheck(unittest.TestCase):
    def test_bench_and_inverse(self):
        subprocess.run(["node", "tests/bench.cjs"], check=True, cwd=ROOT, capture_output=True)

    def test_slice_geometry(self):
        rows = json.loads(js("""
        const out = [];
        for(let i=0;i<=500;i++) {
          const m=i/1000, q=s.rates(m,[.07,.23,.70]);
          const z=s.slice(m);
          out.push([q,s.margin(q),z.min,z.max,s.rates(m,s.weights(q))]);
        }
        console.log(JSON.stringify(out));
        """))
        for i, (q, d, low, high, again) in enumerate(rows):
            self.assertAlmostEqual(channel(q)["margin"], d)
            for a, b in zip(q, again):
                self.assertAlmostEqual(a, b)
            for v, expected in zip((low, high), envelope(i/1000)["range"]):
                self.assertAlmostEqual(v, expected)

    def test_browser_bisection_matches_closed_form(self):
        rows = json.loads(js("""
        const out=[];
        for(let i=0;i<=500;i++){
          for(const w of [[.1,.1,.8],[.7,.24,.06],[1/3,1/3,1/3]]){
            const q=s.rates(i/1000,w);
            out.push([q, s.sensitivity(q)]);
          }
        }
        console.log(JSON.stringify(out));
        """))
        for q, results in rows:
            py = sensitivity(q)
            for key in ("free", "fixed"):
                if py[key] is None:
                    self.assertIsNone(results[key])
                else:
                    self.assertAlmostEqual(results[key]["radius"], py[key]["radius"], places=11)
                    self.assertAlmostEqual(channel(results[key]["rates"])["margin"], 0, places=11)

    def test_endpoint_and_interior_roots(self):
        vals = json.loads(js("""
        const out=[];
        for(let n of [1, 17, 1000, 1024000, 10000000])
          for(let k of [0,1,Math.floor(.28*n),n-1,n])out.push([k,n,...s.interval(k,n)]);
        console.log(JSON.stringify(out));
        """))
        for k, n, lo, hi in vals:
            for v, expected in zip((lo, hi), mixture(k, n)):
                self.assertAlmostEqual(v, expected, places=8)

    def test_example_is_live_output(self):
        csv_text = js("""
        const e=s.experiment([.28,.28,.28],8);
        while(!e.done()) e.advance();
        process.stdout.write(e.csv());
        """)
        example = (ROOT / "examples/seed-8.csv").read_text()
        # Last bits of the log-gamma approximation can depend on the JS engine.
        records = list(csv.DictReader(io.StringIO(csv_text)))
        expected = list(csv.DictReader(io.StringIO(example)))
        self.assertEqual(len(records), len(expected))
        for a, b in zip(records, expected):
            for k in a:
                if k in ("lower", "upper"):
                    self.assertAlmostEqual(float(a[k]), float(b[k]), places=8)
                else:
                    self.assertEqual(a[k], b[k])
        result = replay(io.StringIO(csv_text))
        self.assertEqual(result["first_stop"]["pairs"], 1536000)
        self.assertEqual(result["first_stop"]["decision"], "negative")

    def test_projected_replay(self):
        from sixstate.projected import projected
        csv_text = js("""
        const e=s.experiment([.28,.28,.28],8,"projected");
        while(!e.done()) e.advance();
        process.stdout.write(e.csv());
        """)
        for row in csv.DictReader(io.StringIO(csv_text)):
            n = int(row["nx"])
            r = projected([n]*3, [int(row["e"+i]) for i in "xyz"])
            self.assertEqual(row["method"], "projected")
            self.assertEqual(row["decision"], r["decision"])
            for field, want in zip(("lower", "upper"), r["interval"]):
                self.assertAlmostEqual(float(row[field]), want, places=12)
        self.assertEqual(replay(io.StringIO(csv_text), method="projected")["first_stop"]["pairs"], 768000)

    def test_stopping_and_censoring(self):
        csvs = json.loads(js("""
        let out=[];
        for(let q of [[.23,.28,.33], [s.threshold,s.threshold,s.threshold], [0,0,0], [.5,.5,.5]]){
          const e=s.experiment(q,8);while(!e.done())e.advance();
          e.advance();out.push(e.csv());
        }
        console.log(JSON.stringify(out));
        """))
        for csv_text, want in zip(csvs, ["positive", "undecided", "positive", "negative"]):
            result = replay(io.StringIO(csv_text))
            self.assertEqual(result["last"]["decision"], want)
            self.assertLessEqual(result["rows"], 11)
            if want == "undecided":
                self.assertEqual(result["rows"], 11)
