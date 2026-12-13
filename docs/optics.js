/* Fixed-table inference for four coincidence cells per axis.
 * No network, storage or DOM access. Independent binomial tail sums are
 * cross-checked against SciPy. See docs/coincidences.md for assumptions.
 */
const Optics = (() => {
  "use strict";
  const frames = {"phi+": [0,1,0], "phi-": [1,0,0], "psi+": [0,0,1], "psi-": [1,1,1]};
  const cells = [[0,3],[1,2]];
  const risk = .01, limit = 100, tail = risk/18;
  const {min,max,log,log1p,exp} = Math;
  const sum = a => a.reduce((x,y) => x+y, 0);

  // Stirling residual for log(n!), evaluated by direct summation near zero.
  function residual(n) {
    if (n < 12) {
      let s = 0;
      for (let i=2; i<=n; i++) s += log(i);
      return s - (n+.5)*log(n) + n - .5*log(2*Math.PI);
    }
    const z = 1/(n*n);
    return (1/12-z*(1/360-z*(1/1260-z*(1/1680-z/1188))))/n;
  }

  function lower(k, n, method) {
    if (!k) return 0;
    const x = k/n;
    if (k === n) return exp(log(tail)/n);
    const atMode = -.5*log(2*Math.PI*k*(n-k)/n) +
      residual(n)-residual(k)-residual(n-k);
    // At p < k/n the masses decrease geometrically or faster past k.
    function reached(p) {
      const cost = k*log(x/p) + (n-k)*(log1p(-x)-log1p(-p));
      if (method === "kl") return cost <= -log(tail);
      const odds = p/(1-p);
      let mass = exp(atMode-cost), total = mass;
      if (!mass) return false;
      for (let j=k; j<n && total < tail; j++) {
        const r = (n-j)/(j+1)*odds;
        if (r < 1 && mass*r < 1e-14*total*(1-r)) break;
        mass *= r;
        total += mass;
      }
      return total >= tail;
    }
    let outside = 0, inside = x;
    for (let step=0; step<56; step++) {
      const p = (outside+inside)/2;
      if (p === outside || p === inside) break;
      if (reached(p)) inside = p;
      else outside = p;
    }
    return outside;
  }

  function interval(k,n,method) {
    if (!n) return [0,1];
    const guard = method === "kl" ? 1e-12 : 0;
    return [max(0,lower(k,n,method)-guard), min(1,1-lower(n-k,n,method)+guard)];
  }

  function axis(row,expected,method) {
    function group(parity) {
      const pair = cells[parity];
      const counts = pair.map(i=>row[i]);
      const bounds = interval(counts[0],sum(counts),method);
      const d = max(.5,bounds[0],1-bounds[1]);
      return {pair, counts, bounds, d, need:d/(1-d)};
    }
    const error = group(1-expected), correct = group(expected);
    const total = sum(row), errors = sum(error.counts);
    return {total,errors,error,correct,p:interval(errors,total,method)};
  }

  // Re-express the margin directly with the four Bell weights.
  function margin(q) {
    const h = sum(q)/2, a = 1-h;
    return max(...q.map(x=>{
      const b = h-x;
      return (a-b)**2 - (a+b)*(1-a-b);
    }));
  }

  function region(axes, gamma, balanced) {
    const lo = [], hi = [];
    for (const axis of axes) {
      const {error,correct,p} = axis;
      if (balanced && gamma < max(error.need, correct.need))
        return {decision:"incompatible",reason:"split"};
      const e = balanced ? error.d : .5, c = balanced ? correct.d : .5;
      const invert = (x,r) => x/(x+r*(1-x));
      lo.push(invert(p[0], gamma*(1-c)/e));
      hi.push(min(.5, invert(p[1], c/(gamma*(1-e)))));
    }
    const large = hi.map((u,i)=>min(u,hi[(i+1)%3]+hi[(i+2)%3]));
    if (large.some((x,i)=>x<lo[i]))
      return {decision:"incompatible",reason:"physical"};
    const small = lo.slice();
    for (let i=0; i<3; i++) {
      const j=(i+1)%3, k=(i+2)%3;
      if (lo[i] <= lo[j]+lo[k]) continue;
      small[j]=min(hi[j],lo[i]-lo[k]);
      small[k]=max(lo[k],lo[i]-small[j]);
    }
    const low = margin(large), high = margin(small);
    return {decision:low>1e-10 ? "positive" : high< -1e-10 ? "negative" : "undecided",
      margin:[low,high],bell_overlap:[1-sum(large)/2,1-sum(small)/2],
      box:lo.map((l,i)=>[l,hi[i]]),at_min_margin:large,at_max_margin:small};
  }

  function first(axes,balanced,zero) {
    const fits = g=>{
      const r=region(axes,g,balanced);
      return r.margin && (!zero || r.margin[0]<=0 && r.margin[1]>=0);
    };
    let a=1,b=limit;
    if (fits(a)) return a;
    if (!fits(b)) return null;
    for (let k=0; k<52; k++) {
      const mid=(a+b)/2;
      if (fits(mid)) b=mid;
      else a=mid;
    }
    return b;
  }

  function prepare(table,frame) {
    if (!Object.hasOwn(frames,frame) || table.length !== 3 ||
        table.some(row=>row.length!==4 || row.some(v=>!Number.isSafeInteger(v)||v<0)
                  || sum(row)<1 || sum(row)>10000000)) throw new Error("counts");
    const series = [];
    for (const method of ["kl","cp"]) {
      const axes = table.map((r,i)=>axis(r,frames[frame][i],method));
      for (const key of ["balanced","pooled"]) {
        const balanced = key==="balanced";
        const at = g=>region(axes,g,balanced);
        const start = first(axes,balanced,false), zero = first(axes,balanced,true);
        const sign = start === null ? null : at(zero===null ? limit : (start+zero)/2).decision;
        series.push({key,method,axes,at,start,zero,sign});
      }
    }
    function report(gamma) {
      if (!Number.isFinite(gamma) || gamma<1 || gamma>limit) throw new Error("gamma");
      const methods = {kl:{},cp:{}};
      for (const s of series) {
        methods[s.method][s.key]={...s.at(gamma),first_feasible:s.start,first_zero:s.zero};
      }
      return {schema:"sixstate.optical-comparison.v1",version:"0.6.1",
        scope:"One fixed table under model assumptions. No finite-key claim.",
        risk_per_method:risk,gamma_limit:limit,frame,gamma,table,methods};
    }
    return {report,series};
  }

  return {interval, prepare};
})();
if (typeof module !== "undefined") module.exports = Optics;
