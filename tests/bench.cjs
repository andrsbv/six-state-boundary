const assert = require("node:assert/strict");
const B = require("../docs/bench-model.js");
const S = require("../docs/model.js");
const near = (x,y,tolerance=1e-11)=>assert.ok(Math.abs(x-y)<tolerance, x+" vs "+y);
const initial=B.path(28);
near(initial.cut,1.68857754044952);
assert.equal(B.step(initial.cut,1),1.69);
assert.equal(B.step(initial.cut,-1),1.68);
assert.equal(B.path(26).edge,null);
assert.equal(B.path(31).cut,null);
assert.ok(B.path(31).edge>5);
assert.equal(B.path(B.criticalMean(0)).cut,0);
assert.equal(B.path(B.criticalMean(5)).cut,5);
assert.throws(()=>B.read(27,5.2));
assert.throws(()=>B.path(NaN));
assert.throws(()=>B.criticalMean(-1));
assert.deepEqual(B.fromQuery(new URLSearchParams("avg=28x&shift=Infinity")),{mean:28,shift:5});
function roundTrip(m,d) {
  const {q,D}=B.read(m,d);
  const {mean,shift}=B.fromQuery(new URLSearchParams(B.query(m,d,"es")));
  near(m,mean); near(shift,d);
  const a=new URL(B.atlas(m,d,"es"),"https://example.org/").searchParams;
  S.rates(Number(a.get("m")),a.get("w").split(",").map(Number)).forEach((v,j)=>near(v,q[j]));
  assert.equal(a.get("lang"),"es");
  assert.equal(Math.sign(B.read(mean,shift).D),Math.sign(D));
}
for(let j=0;j<=500;j++) {
  const d=j/100, root=B.criticalMean(d);
  near(B.path(root).cut,d);
  assert.equal(B.read(root,d).D,0);
  assert.ok(B.read(root-.0001,d).D>0 && B.read(root+.0001,d).D<0);
  roundTrip(root,d);
  const m=26+d, {cut}=B.path(m);
  if(cut!==null)roundTrip(m,cut);
  roundTrip(m,0);roundTrip(m,5);
  for(let i=0;i<=500;i++){
    const u=i/10000, v=m/100;
    const {q,D}=B.read(m,i/100);
    const expected=1-5*v+5*v*v+(1-2*v)*u+2*u*u;
    near(D,expected);
    near(q.reduce((a,b)=>a+b,0),3*v);
    S.rates(v,S.weights(q)).forEach((r,k)=>near(r,q[k]));
    assert.equal(Math.sign(D),Math.sign(B.criticalMean(i/100)-m));
  }
}
console.log("251001 points on the bench and 501 inverse roots verified.");
