/* Fixed-margin odds inference. Pure functions for browsers and Node.
 * See docs/crossbasis.md and experiments/test_basis_study.py.
 */
const Conditional = (() => {
  "use strict";
  const pairs = ["XX","XY","XZ","YX","YY","YZ","ZX","ZY","ZZ"];
  const matched = ["XX","YY","ZZ"];
  const frames = {"phi+":[0,1,0],"phi-":[1,0,0],"psi+":[0,0,1],"psi-":[1,1,1]};
  const header = "setting,n00,n01,n10,n11";
  const {min,max,sqrt,exp} = Math;
  const limit = 100, risk = .01, tol = 1e-10;
  const sum = a => a.reduce((x,y)=>x+y,0);
  const swap = ([a,b,c,d])=>[b,a,d,c];

  function validate(key, row) {
    if (!pairs.includes(key)) throw Error("pair");
    if (!Array.isArray(row) || row.length!==4 || row.some(v=>!Number.isSafeInteger(v) || v<0)
        || sum(row)<1 || sum(row)>10000000) throw Error("counts");
  }

  function parse(text) {
    if (typeof text!=="string" || text.length>4096) throw Error("size");
    const lines = text.replace(/^\uFEFF/,"").replace(/\r\n?/g,"\n").replace(/\n$/,"").split("\n");
    const field = s=>s.replace(/^"([^"]*)"$/,"$1");
    if (lines.shift().split(",").map(field).join(",")!==header) throw Error("header");
    const table = {};
    for (const line of lines) {
      const [key,...fields] = line.split(",").map(field);
      if (Object.hasOwn(table,key)) throw Error("duplicate");
      if (fields.length!==4 || fields.some(s=>!/^[0-9]{1,8}$/.test(s))) throw Error("counts");
      const row = fields.map(Number);
      validate(key,row);
      table[key] = row;
    }
    if (!matched.every(key=>Object.hasOwn(table,key))) throw Error("missing");
    return table;
  }

  function csv(table) {
    return [header,...pairs.filter(key=>Object.hasOwn(table,key))
      .map(key=>[key,...table[key]].join(","))].join("\n")+"\n";
  }

  function synthetic(h) {
    if (!Number.isInteger(h) || h<0 || h>5000) throw Error("shift");
    const t = Object.fromEntries(pairs.map(key=>[key,Array(4).fill(250000)]));
    t.XX = [365000,135000,135000,365000];
    t.YY = swap(t.XX);
    t.ZZ = [...t.XX];
    t.XY = [250000+h,250000-h,250000-h,250000+h];
    return t;
  }

  // Conditional weights depend only on the margins and odds. Use unit mass
  // at a mode and sum outward, including the observed table in the right tail.
  function right([a,b,c,d],odds) {
    const r=a+b, s=a+c, offset=d-a;
    const ratio=x=>(r-x)*(s-x)*odds/((x+1)*(offset+x+1));
    const first=max(0,-offset), last=min(r,s);
    let lo=first, hi=last;
    while (lo<hi) {
      const x=Math.floor((lo+hi)/2);
      if (ratio(x)>1) lo=x+1;
      else hi=x;
    }
    let mass=1, total=1, tail=Number(lo>=a);
    for (let x=lo-1;x>=first;x--) {
      mass/=ratio(x);
      if (mass<1e-25) break;
      total+=mass;
      if (x>=a) tail+=mass;
    }
    mass=1;
    for (let x=lo;x<last;x++) {
      mass*=ratio(x);
      if (mass<1e-25) break;
      total+=mass;
      if (x+1>=a) tail+=mass;
    }
    return tail/total;
  }

  function lower(row,tail) {
    if (!row[0] || !row[3]) return 0;
    let lo=-60, hi=60;
    for (let i=0;i<52;i++) {
      const v=(lo+hi)/2;
      if (right(row,exp(v))<tail) lo=v;
      else hi=v;
    }
    return exp(lo-1e-12);
  }

  // Match the outward bracket at the first admissible K. Over one bracket
  // the log tail changes by at most 1.1e-5 (see sixstate/crossbasis.py).
  function acceptsRight(row,k,tail) {
    const p=right(row,k);
    return Math.abs(p-tail)<=2e-5*tail ? lower(row,tail)<=k : p>=tail;
  }

  function lastAccepted([a,b,c,d], k, tail) {
    let lo=max(0,a-d), hi=min(a+b,a+c);
    while (lo<hi) {
      const x=Math.ceil((lo+hi)/2);
      if (acceptsRight([x,a+b-x,a+c-x,x+d-a],k,tail)) lo=x;
      else hi=x-1;
    }
    return lo;
  }

  function windowAt(row,k,tail) {
    const [a,b,c,d]=row;
    const low=a+b-lastAccepted(swap(row),k,tail), high=lastAccepted(row,k,tail);
    const h=max(low,min(a,high))-a;
    return {range_n00:[low,high],shift_n00:h,nearest_counts:[a+h,b-h,c-h,d+h]};
  }

  function margin(q) {
    const s=sum(q);
    return max(...q.map(v=>(1-s+v)**2-v*(1-v)));
  }

  function project(rows,k) {
    const box=matched.map(axis=>{
      const [a,b]=rows[axis].odds;
      return [b===null?0:1/(1+sqrt(k*b)), min(.5,1/(1+sqrt(a/k)))];
    });
    const small=box.map(v=>v[0]), high=box.map(v=>v[1]);
    const large=high.map((v,i)=>min(v,high[(i+1)%3]+high[(i+2)%3]));
    if (large.some((v,i)=>small[i]>v)) return {decision:"incompatible",box:null};
    for (let i=0;i<3;i++) {
      const j=(i+1)%3, l=(i+2)%3;
      if (small[i]>small[j]+small[l]) {
        small[j]=min(high[j],small[i]-small[l]);
        small[l]=max(small[l],small[i]-small[j]);
        break;
      }
    }
    const lo=margin(large), hi=margin(small);
    return {decision:lo>tol?"positive":hi< -tol?"negative":"undecided",box,
      margin:[lo,hi],at_min_margin:large,at_max_margin:small};
  }

  function first(predicate) {
    let lo=1, hi=limit;
    if (predicate(lo)) return lo;
    if (!predicate(hi)) return null;
    for (let i=0;i<52;i++) {
      const k=(lo+hi)/2;
      if (predicate(k)) hi=k;
      else lo=k;
    }
    return hi;
  }

  // Contrast marginal odds across settings, independently of the interaction
  // bound and Bell reference. The budget covers six slots in each of two tables.
  function marginals(table) {
    for (const [key,row] of Object.entries(table)) validate(key,row);
    if (!matched.every(key=>Object.hasOwn(table,key))) throw Error("missing");
    const family=12, tail=risk/(2*family), contrasts=[], cache=new Map();
    for (const station of ["first","second"]) {
      const first=station==="first";
      for (const axis of "XYZ") {
        const settings=[..."XYZ"].filter(p=>p!==axis).map(p=>first?axis+p:p+axis);
        const counts=settings.map(key=>{
          if (!Object.hasOwn(table,key)) return null;
          const [a,b,c,d]=table[key];
          return first?[a+b,c+d]:[a+c,b+d];
        });
        const item={station,axis,settings,counts,delta_pp:null,odds:null,status:"missing"};
        contrasts.push(item);
        if (counts.includes(null)) continue;
        const cells=counts.flat(), token=cells.join(",");
        if (!cache.has(token)) cache.set(token,[lower(cells,tail),lower(swap(cells),tail)]);
        const [lo,inv]=cache.get(token), [a,b,c,d]=cells;
        item.delta_pp=100*(a*d-b*c)/((a+b)*(c+d));
        item.odds=[lo,inv?1/inv:null];
        item.status=!lo&&!inv?"uninformative":max(lo,inv)>1?"different":"contains_one";
      }
    }
    return {schema:"sixstate.marginals.v1",family,risk,tail,contrasts};
  }

  function prepare(table,frame,family=9) {
    if (!Object.hasOwn(frames,frame) || typeof frame!=="string") throw Error("frame");
    if (![9,18].includes(family)) throw Error("family");
    for (const [key,row] of Object.entries(table)) validate(key,row);
    const missing=pairs.filter(key=>!Object.hasOwn(table,key));
    if (missing.some(key=>matched.includes(key))) throw Error("missing");
    const tail=risk/(2*family), cache=new Map(), rows={}, controls=[], uninformative=[];
    for (const key of pairs) {
      if (missing.includes(key)) continue;
      const counts=[...table[key]], i=matched.indexOf(key);
      const flip=i>=0 && Boolean(frames[frame][i]);
      const cells=flip?swap(counts):counts;
      const token=cells.join(",");
      if (!cache.has(token)) {
        const inv=lower(swap(cells),tail);
        cache.set(token,[lower(cells,tail),inv]);
      }
      const [low,inv]=cache.get(token), high=inv?1/inv:null, informative=low!==0 || inv!==0;
      rows[key]={counts,flip,odds:[low,high],informative};
      if (!informative) uninformative.push(key);
      if (i===-1) {
        rows[key].min_k=max(1,low,inv);
        controls.push(key);
      }
    }
    const need=controls.length?max(...controls.map(s=>rows[s].min_k)):null;
    const fit=first(k=>project(rows,k).box!==null);
    const unresolved=first(k=>project(rows,k).decision==="undecided");
    const zero=first(k=>{
      const band=project(rows,k).margin;
      return band && band[0]<=0 && band[1]>=0;
    });
    const incomplete=Boolean(missing.length || uninformative.length);
    const start=incomplete || fit===null || need>limit?null:max(fit,need);
    const state=incomplete?"incomplete":start===null?"outside_search":project(rows,start).decision;
    const sensitivity={first_physical_match:fit,first_joint_fit:start,
      first_undecided_matched:unresolved,at_joint_fit:state};

    function report(k=1) {
      if (!Number.isFinite(k) || k<1 || k>limit) throw Error("k");
      const settings={}, regional=project(rows,k);
      const conflicts=controls.filter(key=>rows[key].min_k>k);
      const decision=conflicts.length || regional.box===null?"incompatible":
        incomplete?"incomplete":regional.decision;
      for (const [key,row] of Object.entries(rows)) {
        settings[key]={...row,counts:[...row.counts],odds:[...row.odds]};
        if (controls.includes(key)) settings[key].fixed_margins=windowAt(row.counts,k,tail);
      }
      return {schema:"sixstate.crossbasis.v2",version:"0.6.1",frame,family,risk,tail,search_limit:limit,
        scope:"One fixed table under the stated model. No finite-key claim.",
        settings,k,decision,matched:regional,conflicts,missing:[...missing],
        uninformative:[...uninformative],min_k_observed_controls:need,
        first_zero_matched:zero,sensitivity:{...sensitivity}};
    }
    return {report};
  }

  // With the slider's fixed margins the upper count at each break gives the
  // last included integer h. Compute rather than hard-code both thresholds.
  function breaks(family) {
    const table=synthetic(0), r=prepare(table,"phi+",family).report();
    const high=k=>lastAccepted(table.XY,k,r.tail)-250000+1;
    return [high(1),high(r.sensitivity.first_undecided_matched)];
  }

  return {parse,csv,synthetic,prepare,breaks,marginals};
})();
if (typeof module!=="undefined") module.exports=Conditional;
