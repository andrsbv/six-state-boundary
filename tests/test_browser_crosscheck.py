"""Pass complete browser results through the independent Python replay path."""
from io import StringIO
import csv
import json
from pathlib import Path
import random
import shutil
import subprocess
import unittest

from sixstate import verify_crosscheck
from sixstate.crossbasis import SETTINGS, read_settings

ROOT = Path(__file__).resolve().parents[1]


def javascript(source, data=None):
    prelude = """const c = require('./docs/conditional.js');
const data = JSON.parse(require('fs').readFileSync(0, 'utf8'));
"""
    raw = subprocess.check_output(["node", "-e", prelude+source], input=json.dumps(data),
                                  cwd=ROOT, text=True)
    return json.loads(raw)


@unittest.skipUnless(shutil.which("node"), "Node 18+ required")
class TestConditionalJS(unittest.TestCase):
    def test_sampling_plot_against_all_classification_rows(self):
        results = javascript("""
const model=require('./docs/resolution.js');
const results=[];
for (const n of model.sizes) {
  for (const pair of ["near","wide"]) {
    const r=model.compare(n,pair);
    if (r.posterior(r.cutoff-1)>=.5 || r.posterior(r.cutoff)<=.5) throw Error("cutoff");
    if (r.lower>=r.cutoff || r.upper<=r.cutoff) throw Error("extent");
    for (const s of [r.cutoff-23,r.cutoff+41]) {
      const posterior=r.B.at(s)/(r.A.at(s)+r.B.at(s));
      if (Math.abs(posterior-r.posterior(s))>1e-10) throw Error("point probability");
    }
    results.push([n,r.a,r.b,r.cutoff,r.accuracy,r.errorA,r.errorB]);
  }
}
console.log(JSON.stringify(results));
""")
        with (ROOT/"experiments/detection-data/classification.csv").open() as f:
            expected = list(csv.DictReader(f))
        for result, row in zip(results, expected, strict=True):
            self.assertEqual(result[:4], [int(row[k]) for k in ("n_xy", "a", "b", "first_b")])
            for x, name in zip(result[4:], ("accuracy", "choose_b_given_a", "choose_a_given_b")):
                self.assertAlmostEqual(x/float(row[name]), 1., delta=1e-9)

    def test_published_tables_at_all_twenty_settings(self):
        files = {name: (ROOT/f"examples/{name}.csv").read_text()
                 for name in ("toronto", "waterloo")}
        results = javascript("""
const out=[];
for (const [name,csv] of Object.entries(data)) {
  const rows=c.parse(csv);
  if (c.csv(rows)!==csv) throw Error("CSV");
  for (const m of [9,18]) {
    const engine=c.prepare(rows,name==="waterloo"?"phi-":"phi+",m);
    for (const k of [1,1.1,1.25,1.5,2]) out.push([name,engine.report(k)]);
  }
}
console.log(JSON.stringify(out));
""", files)
        with (ROOT/"experiments/cross-basis/decisions.csv").open() as f:
            frozen = {(r["source"], int(r["family"]), float(r["k"])): r for r in csv.DictReader(f)}
        self.assertEqual(len(results), 20)
        for name, report in results:
            table = read_settings(StringIO(files[name]))
            verdict = verify_crosscheck(StringIO(json.dumps(report)), table=table)
            row = frozen.pop((name, report["family"], report["k"]))
            self.assertEqual(verdict["decision"], row["joint"])
        self.assertFalse(frozen)

    def test_first_accepted_k_in_both_directions(self):
        results = javascript("""
const out=[];
for (const [table,frame,key] of [[c.parse(data),"phi-","YZ"],[c.synthetic(3921),"phi+","XY"]]) {
  for (let i=0;i<2;i++) {
    const engine=c.prepare(table,frame);
    const k=engine.report().settings[key].min_k;
    for (const v of [k-Number.EPSILON,k,k+Number.EPSILON]) {
      const r=engine.report(v);
      out.push([r.conflicts.includes(key),r.settings[key].fixed_margins.shift_n00]);
    }
    const [a,b,d,e]=table[key];
    table[key]=[b,a,e,d];
  }
}
console.log(JSON.stringify(out));
""", (ROOT/"examples/waterloo.csv").read_text())
        self.assertEqual(results, [[True, -1], [False, 0], [False, 0],
                                   [True, 1], [False, 0], [False, 0]]*2)

    def test_paired_states_at_both_breaks(self):
        rows = javascript("""
const out=[];
for (const m of [9,18]) {
  const [a,b]=c.breaks(m);
  for (const h of [0,a-1,a,b-1,b,5000]) {
    const t=c.synthetic(h);
    out.push([h,c.csv(t),c.prepare(t,"phi+",m).report()]);
  }
}
console.log(JSON.stringify(out));
""")
        with (ROOT/"experiments/xy-thresholds.csv").open() as f:
            expected = list(csv.DictReader(f))
        self.assertEqual(len(rows), 12)
        for (h, text, r), target in zip(rows, expected):
            self.assertEqual((h, r["family"]), (int(target["h"]), int(target["family"])))
            self.assertEqual(r["decision"], target["at_k_one"])
            self.assertEqual(r["sensitivity"]["at_joint_fit"], target["at_joint_fit"])
            if h in (0, 5000):
                self.assertEqual(text, (ROOT/f"examples/xy-{h}.csv").read_text())
            self.assertAlmostEqual(r["sensitivity"]["first_joint_fit"],
                                   float(target["first_joint_fit"]), places=8)
            self.assertTrue(verify_crosscheck(StringIO(json.dumps(r)))["consistent"])

    def test_missing_constant_zero_and_asymmetric_tables(self):
        rng = random.Random(73251)
        tests = []
        for i in range(32):
            counts = {k: [rng.randint(0, 60) for _ in range(4)] for k in SETTINGS}
            if i % 3 == 0:
                del counts["XZ"]
            if i % 4 == 0:
                counts["YX"] = [0, 0, 5, 10]
            if i % 5 == 0:
                counts["XY"] = [0, 800, 750, 0]
            if i % 6 == 0:
                counts["ZZ"] = [0, 35, 50, 0]
            tests.append([counts, ("phi+", "phi-", "psi+", "psi-")[i % 4],
                          9 if i % 2 else 18, (1, 1.037, 10, 100)[i % 4]])
        tests.append([dict.fromkeys(SETTINGS, [10000000, 0, 0, 0]), "psi-", 9, 1])
        tests.append([dict.fromkeys(SETTINGS, [0, 300, 500, 0]), "psi-", 18, 1])
        reports = javascript("""
console.log(JSON.stringify(data.map(([t,f,m,k])=>c.prepare(t,f,m).report(k))));
""", tests)
        for (t, f, m, k), report in zip(tests, reports):
            self.assertTrue(verify_crosscheck(StringIO(json.dumps(report)), table=t,
                                              frame=f, family=m, k=k)["consistent"])

    def test_bad_files_and_choices(self):
        csv_text = (ROOT/"examples/xy-0.csv").read_text()
        cases = ["", csv_text+"XX,1,2,3,4\n", csv_text+"__proto__,1,2,3,4\n",
                 csv_text.replace("XY", "Xx"), csv_text.replace("365000", "1e3"),
                 csv_text.replace("365000", "+1"), csv_text.replace("365000", "10000000"),
                 csv_text.replace("365000", "1.1"), csv_text.replace("365000", ""),
                 csv_text+" \n", csv_text+"x"*4096, csv_text.replace("XX", "X"),
                 "\n".join(csv_text.splitlines()[:-1])]
        failed = javascript(r"""
const rejects=fn=>{try{fn();return false;}catch{return true;}};
const good=c.parse("\uFEFF"+data.good.replace(/\n/g,"\r\n"));
const engine=c.prepare(good,"phi+");
const checks=data.bad.map(t=>rejects(()=>c.parse(t)));
checks.push(rejects(()=>c.prepare(good,"auto")), rejects(()=>c.prepare(good,"phi+",10)),
            rejects(()=>c.synthetic(5001)),rejects(()=>c.synthetic(.5)));
for (const v of [0,101,NaN,Infinity,true,null,"1"]) checks.push(rejects(()=>engine.report(v)));
console.log(JSON.stringify(checks));
""", {"good": csv_text, "bad": cases})
        self.assertTrue(all(failed))
