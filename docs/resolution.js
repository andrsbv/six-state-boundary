/* Exact binomial model for the two planned contrasts. No normal approximation. */
const XYResolution = (() => {
  "use strict";
  const sizes=[10000,100000,1000000,4000000];
  const pairs={near:[3921,3922],wide:[0,5000]};

  function mass(n,h) {
    const y=250000+h, z=250000-h, p=y/500000;
    const mean=n*p, sd=Math.sqrt(n*p*(1-p));
    const mode=Math.floor((n+1)*p);
    const up=[1], down=[1];
    // Ratios decrease away from the mode. Even for the widest contrast,
    // stop well beyond the decision threshold on each side.
    let total=1, w=1;
    for (let i=mode;i<n && w>1e-110;i++) {
      w*=(n-i)*y/((i+1)*z);
      up.push(w);
      total+=w;
    }
    w=1;
    for (let i=mode;i>0 && w>1e-110;i--) {
      w*=i*z/((n-i+1)*y);
      down.push(w);
      total+=w;
    }
    const at=i=>((i>=mode?up[i-mode]:down[mode-i]) || 0)/total;
    function tail(c,step) {
      let s=0;
      const last=step===1 ? mode+up.length : mode-down.length;
      for (let i=c;step*(last-i)>0;i+=step) s+=at(i);
      return s;
    }
    return {mean,sd,at,tail,peak:1/total};
  }

  function compare(n,contrast) {
    if (!sizes.includes(n) || !Object.hasOwn(pairs,contrast)) throw Error("design");
    const [a,b]=pairs[contrast], A=mass(n,a), B=mass(n,b);
    const gain=Math.log1p((b-a)/(250000+a));
    const loss=Math.log1p((b-a)/(250000-b));
    const crossing=n*loss/(gain+loss);
    const cutoff=Math.ceil(crossing);
    const errorA=A.tail(cutoff,1), errorB=B.tail(cutoff-1,-1);
    const accuracy=1-(errorA+errorB)/2;
    const lower=Math.floor(A.mean-4*A.sd), upper=Math.ceil(B.mean+4*B.sd);
    function posterior(s) {
      if (!Number.isInteger(s) || s<0 || s>n) throw Error("agreements");
      return 1/(1+Math.exp((n-s)*loss-s*gain));
    }
    return {A,B,a,b,n,accuracy,errorA,errorB,cutoff,posterior,lower,upper};
  }
  return {compare,sizes,pairs};
})();
if (typeof module!=="undefined") module.exports=XYResolution;
