/* Optical bench. User coordinates are in percentage points throughout.
 * SixState uses probabilities. This is the only conversion boundary.
 */
const BenchModel = ((S) => {
  "use strict";
  const lo = 26, hi = 31, end = 5;
  const clamp = (value,min,max) => Math.max(min,Math.min(max,value));
  function check(x,min,max) {
    if (!Number.isFinite(x) || x < min || x > max) throw new RangeError("Outside the bench");
  }
  function read(mean, shift) {
    check(mean,lo,hi);
    check(shift,0,end);
    const m=mean/100, d=shift/100;
    const q=[m-d,m,m+d], raw=S.margin(q);
    return {q, D:Math.abs(raw)<S.EPS ? 0 : raw};
  }
  // Inverse problem: at fixed d, solve 5m² − (5+2d)m + 1+d+2d² = 0.
  // Only the smaller root lies on this bench. Its derivative is positive.
  function criticalMean(shift) {
    check(shift,0,end);
    const d=shift/100;
    return 10*(5+2*d-Math.sqrt(5-36*d*d));
  }
  function path(mean) {
    const a=read(mean,0), b=read(mean,end);
    const slice=S.slice(mean/100);
    const edge=slice.root===null ? null : Math.max(0,(slice.root-mean/100)*100);
    // Distinguish a cut outside the instrument from a cut that doesn't exist.
    const cut=a.D===0 ? 0 : b.D===0 ? end :
      a.D<0 && b.D>0 ? clamp(edge,0,end) : null;
    return {a,b,edge,cut};
  }
  // Independent bounded perturbations of the two *controls*, in pp.
  // D decreases with mean and increases with shift throughout the bench.
  function bounds(mean,shift,radius) {
    check(mean,lo,hi);
    check(shift,0,end);
    check(radius,0,.5);
    function corner(sign) {
      const m=clamp(mean-sign*radius,lo,hi);
      const d=clamp(shift+sign*radius,0,end);
      return {mean:m, shift:d, D:read(m,d).D};
    }
    const low=corner(-1), high=corner(1);
    const outcome=low.D>0 ? "positive" : high.D<0 ? "negative" :
      low.D<0 && high.D>0 ? "both" : "touch";
    return {low,high,outcome};
  }
  function fromQuery(params) {
    const number=(key,fallback,min,max)=>{
      const s=params.get(key);
      if(!s || s.length>32 || !/^(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(s))return fallback;
      const x=Number(s);
      return x>=min && x<=max && Number.isFinite(x)?x:fallback;
    };
    const mean=number("avg",28,lo,hi);
    const shift=params.get("shift")==="edge" ? (path(mean).cut ?? end) : number("shift",end,0,end);
    return {mean,shift};
  }
  function query(mean,shift,lang) {
    const {D}=read(mean,shift);
    return new URLSearchParams({avg:mean,shift:D===0?"edge":shift,lang}).toString();
  }
  function atlas(mean,shift,lang) {
    const {q}=read(mean,shift);
    const reference=read(mean,shift===0 ? end : 0);
    return "atlas.html?"+new URLSearchParams({
      m:mean/100,w:S.weights(q).join(","),pin:reference.q.join(","),lang,seed:8
    });
  }
  // Moving from a root between ticks should reach either neighbouring tick.
  function step(value,direction,min=0,max=end) {
    const x=value*100;
    const slot=Math.abs(x-Math.round(x))<1e-8 ? Math.round(x) : x;
    return clamp((direction>0?Math.floor(slot)+1:Math.ceil(slot)-1)/100,min,max);
  }
  return Object.freeze({lo,hi,end,read,path,criticalMean,bounds,fromQuery,query,atlas,step});
})(typeof module !== "undefined" && module.exports ? require("./model.js") : SixState);
if(typeof module !== "undefined" && module.exports) module.exports=BenchModel;
