/* Integer interval arithmetic for the four-count endpoint test. */
"use strict";
const AxisTest = (() => {
  const scale = 10n ** 15n;
  const precision = 10n ** 24n;
  const pi = 3141592653589793n;
  const floor = (a, b) => a / b - (a % b < 0n ? 1n : 0n);
  const ceil = (a, b) => -floor(-a, b);

  function cosine(mdeg, upper) {
    // Partial sum with denominator (2j)! * d^(2j).
    const n = BigInt(mdeg) * (upper ? pi : pi + 1n);
    const d = 180000n * scale;
    let top = 1n, bottom = 1n;
    for (let j = 1n; j <= (upper ? 8n : 7n); ++j) {
      const factor = 2n*j*(2n*j-1n)*d*d;
      top = factor*top + (j%2n ? -1n : 1n)*n**(2n*j);
      bottom *= factor;
    }
    return (upper ? ceil : floor)(scale*top, bottom);
  }

  function logBound(n, d, upper) {
    // Seven terms over 420*d^7, followed by a geometric remainder.
    const mag = n < 0n ? -n : n;
    if (mag*100n >= d) throw new RangeError("log1p out of range");
    let top = 0n;
    for (let k = 1n; k <= 7n; ++k) {
      top += (k%2n ? 1n : -1n)*(420n/k)*n**k*d**(7n-k);
    }
    const tailDen = 8n*(d-mag);
    const num = top*tailDen + (upper ? 1n : -1n)*420n*mag**8n;
    return (upper ? ceil : floor)(precision*num, 420n*d**7n*tailDen);
  }

  function decide(n, gap, mdeg, counts) {
    if (!Number.isInteger(n) || n < 1000 || n > 10000000 ||
        !Number.isInteger(mdeg) || mdeg < 0 || mdeg > 25000 ||
        !Number.isInteger(gap) || gap < 1 || gap > 241 || gap%2 !== 1 ||
        !Array.isArray(counts) || counts.length !== 4 ||
        counts.some(k => !Number.isSafeInteger(k) || k < 0 || k > n) ||
        counts.reduce((sum,k) => sum+k,0) !== n) throw new RangeError("Invalid design or counts");
    const a = BigInt((7843-gap)/2), b = BigInt((7843+gap)/2);
    const lo = b*cosine(mdeg,false) - a*scale;
    const hi = b*cosine(mdeg,true) - a*scale;
    if (hi <= 0n) return {decision:"fair_guess"};
    if (lo <= 0n) return {decision:"undetermined"};
    let low = 0n, high = 0n;
    for (let i = 0; i < 4; i++) {
      const d = scale*((i < 2 ? 365000n : 135000n) + (i%2 ? -a : a));
      low += BigInt(counts[i])*logBound(i%2 ? -hi : lo, d, false);
      high += BigInt(counts[i])*logBound(i%2 ? -lo : hi, d, true);
    }
    // Convert only for display after determining the sign with integers.
    return {decision:low >= 0n ? "B" : high < 0n ? "A" : "undetermined",
            low:Number(low)/1e24, high:Number(high)/1e24};
  }
  return {decide};
})();
if (typeof module !== "undefined") module.exports = AxisTest;
