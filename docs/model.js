/* Pure numerical functions shared by the offline atlas and the Node checks. */
const SixState = (() => {
  "use strict";
  const sum = a => a.reduce((x, y) => x + y, 0);
  const EPS = 1e-12;
  const threshold = (5 - Math.sqrt(5)) / 10;
  const margin = q => {
    const s = sum(q);
    return Math.max(...q.map(t => (1 - s + t) ** 2 - t * (1 - t)));
  };

  function slice(m) {
    if (!Number.isFinite(m) || m < 0 || m > .5) throw new Error("Invalid mean");
    const s = 3 * m, cap = Math.min(.5, s / 2), size = 3 * cap - s;
    const f = t => (1 - s + t) ** 2 - t * (1 - t);
    const min = f(m), max = f(cap), b = 1 - 2 * s;
    const mixed = min <= EPS && max >= -EPS;
    const root = mixed ? (-b + Math.sqrt(Math.max(0, b*b - 8*(1-s)**2))) / 4 : null;
    // Homothetic boundary about the centroid, as a fraction of the full triangle.
    const radius = root === null ? (min > 0 ? 0 : 1) :
      Math.max(0, Math.min(1, 3 * (root-m) / size));
    return {m, cap, size, min, max, root, radius, fidelity: 1 - s / 2};
  }

  function rates(m, weights) {
    const {cap, size} = slice(m);
    return weights.map(w => Math.max(0, Math.min(.5, cap - size * w)));
  }

  function weights(q) {
    const m = sum(q) / 3, {cap, size} = slice(m);
    if (q.length !== 3 || q.some(v => !Number.isFinite(v) || v < 0 || v > cap + EPS)) {
      throw new Error("Unphysical channel");
    }
    return size < EPS ? [1/3, 1/3, 1/3] : q.map(v => (cap-v) / size);
  }

  // Independent numerical counterpart of sixstate.sensitivity. Keep the
  // moving box corner inside the physical region throughout the search.
  function sensitivity(q) {
    weights(q);
    const m=sum(q)/3, t=Math.max(...q), d=margin(q);
    function witness(rates){
      return {rates, radius:Math.max(...rates.map((x,i)=>Math.abs(x-q[i])))};
    }
    if(Math.abs(d)<=EPS)return {free:witness(q.slice()),fixed:witness(q.slice())};
    let a=0, b=d>0 ? .5-t : Math.min(0,2*t-sum(q));
    for(let k=0;k<55;k++){
      const mid=(a+b)/2;
      if(margin(q.map(x=>x+mid))*d>0)a=mid;
      else b=mid;
    }
    const free=witness(q.map(x=>Math.max(0,Math.min(.5,x+b))));
    if(m<threshold || m>1/3)return {free,fixed:null};
    const root=slice(m).root, axis=q.indexOf(t);
    if(d<0){
      const scale=(sum(q)-root)/(sum(q)-t);
      return {free,fixed:witness(q.map((x,i)=>i===axis?root:x*scale))};
    }
    const excess=sum(q.map(x=>Math.max(x-root,0)));
    const room=sum(q.map(x=>Math.max(root-x,0)));
    return {free,fixed:witness(q.map(x=>x>=root?root:x+(root-x)*excess/room))};
  }

  // Lanczos approximation for positive arguments >= 1/2.
  function logGamma(x) {
    const coefficients = [676.5203681218851, -1259.1392167224028,
      771.3234287776531, -176.61502916214059, 12.507343278686905,
      -.13857109526572012, 9.984369578019572e-6, 1.5056327351493116e-7];
    let a = .99999999999980993;
    for (let i = 0; i < coefficients.length; i++) a += coefficients[i] / (x+i);
    const t = x + 6.5;
    return .5 * Math.log(2 * Math.PI) + (x-.5) * Math.log(t) - t + Math.log(a);
  }

  function interval(s, n) {
    if (![s,n].every(Number.isSafeInteger) || n < 1 || n > 10000000 || s < 0 || s > n)
      throw new Error("Invalid counts");
    const offset = logGamma(s+.5) + logGamma(n-s+.5) - logGamma(n+1) - Math.log(300 * Math.PI);
    function bound(out) {
      let inside = s/n;
      for (let i = 0; i < 48; i++) {
        const p = (out + inside) / 2;
        if (p === inside || p <= 0 || p >= 1) break;
        if (offset - s*Math.log(p) - (n-s)*Math.log1p(-p) <= 0) inside = p;
        else out = p;
      }
      return out;
    }
    return [bound(0), bound(1)];
  }

  function assess(counts, n) {
    const bounds = counts.map(s => interval(s,n));
    const lo = bounds.map(p => p[0]), hi = bounds.map(p => Math.min(.5, p[1]));
    const valid = lo.every((v,i) => v <= hi[i] && v <= hi[(i+1)%3] + hi[(i+2)%3] + 1e-13);
    if (!valid) return {decision: "incompatible", low: null, high: null};
    const low = margin(hi), high = margin(lo);
    const decision = low > 1e-10 ? "positive" : high < -1e-10 ? "negative" : "undecided";
    return {low, high, decision};
  }

  // A reproducible simulation PRNG (Mulberry32). Never generate key material.
  function generator(seed) {
    let state = seed >>> 0;
    return () => {
      state = (state + 0x6D2B79F5) | 0;
      let t = state;
      t = Math.imul(t ^ t >>> 15, t | 1);
      t ^= t + Math.imul(t ^ t >>> 7, t | 61);
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }

  // Same predeclared 11 looks and curvature correction as sixstate/projected.py.
  function projected(counts,n) {
    if (!Number.isInteger(Math.log2(n/1000)) || n<1000 || n>1024000 ||
        counts.length!==3 || counts.some(k=>!Number.isSafeInteger(k)||k<0||k>n))
      throw new Error("Invalid projected look");
    const r=Math.sqrt(Math.log(12*11/.01)/(2*n)), x=counts.map(k=>k/n);
    const lo=x.map(v=>Math.max(0,v-r)), hi=x.map(v=>Math.min(.5,v+r));
    if(lo.some((v,i)=>v>hi[i] || v>hi[(i+1)%3]+hi[(i+2)%3]+1e-13))
      return {decision:"incompatible",low:null,high:null};
    const widths=lo.map((v,i)=>r*Math.sqrt((1-2*v)**2+8*(1-lo[(i+1)%3]-lo[(i+2)%3])**2));
    const d=x.map(t=>(1-sum(x)+t)**2-t*(1-t));
    const low=Math.max(...d.map((v,i)=>v-widths[i]))-5*r*r;
    const high=Math.max(...d.map((v,i)=>v+widths[i]));
    return {low,high,decision:low>1e-10?"positive":high< -1e-10?"negative":"undecided"};
  }

  function experiment(q, seed, method="mixture") {
    if(!["mixture","projected"].includes(method)) throw new Error("Unknown method");
    const decide=method==="projected" ? projected : assess;
    weights(q);
    const probabilities = q.slice(), rng = generator(seed);
    const rows = [], counts = [0,0,0];
    const done = () => rows.length === 11 ||
      (rows.length > 0 && rows[rows.length-1].decision !== "undecided");
    function advance() {
      if (done()) return;
      const n = 1000 * (2 ** rows.length);
      const start = rows.length ? n / 2 : 0;
      for (let k = start; k < n; k++) {
        for (let i = 0; i < 3; i++) if (rng() < probabilities[i]) counts[i]++;
      }
      rows.push({n, counts: counts.slice(), ...decide(counts,n)});
    }
    function csv() {
      const out = ["nx,ny,nz,ex,ey,ez,lower,upper,decision,seed,qx,qy,qz,method"];
      for (const {n,counts,low,high,decision} of rows) {
        out.push([n,n,n,...counts,low,high,decision,seed,...probabilities,method].join(","));
      }
      return out.join("\n") + "\n";
    }
    advance();
    return {rows, done, advance, csv};
  }

  return {EPS, threshold, slice, rates, weights, sensitivity, margin, interval, assess, projected, experiment};
})();
if (typeof module !== "undefined") module.exports = SixState;
