// node tests/methods.test.js
const M = require("../docs/assets/methods.js");
const assert = require("assert");
const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg}: ${a} vs ${b}`);

near(M.invNorm(0.95), 1.6449, 1e-4, "invNorm");
near(M.tInv(0.975, 10), 2.228, 5e-3, "t 10");
near(M.tInv(0.975, 30), 2.042, 2e-3, "t 30");
// Owen exact one-sided tolerance factors (p=0.95, gamma=0.75): n=10 -> 2.104, n=30 -> 1.869
near(M.toleranceK(5), 2.4634, 0.005, "k n=5");
near(M.toleranceK(10), 2.1037, 0.005, "k n=10");
near(M.toleranceK(100), 1.7576, 0.005, "k n=100");
near(M.toleranceK(30), 1.8686, 0.005, "k n=30");

// synthetic welded data: FAT 90 mean-ish, m=3, s=0.2
let seed = 1; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const g = () => Math.sqrt(-2 * Math.log(rnd())) * Math.cos(2 * Math.PI * rnd());
const logC = Math.log10(120 ** 3 * 2e6);
const pts = [];
for (let i = 0; i < 60; i++) {
  const S = 60 + 140 * rnd();
  let N = 10 ** (logC - 3 * Math.log10(S) + 0.2 * g());
  let runout = 0;
  if (N > 5e6) { N = 5e6; runout = 1; }
  pts.push({ S, N, runout });
}
const iiw = M.iiw(pts);
assert.ok(iiw.ok); near(iiw.m, 3, 0, "fixed m");
console.log("IIW", iiw.S2e6.toFixed(1), iiw.S2e6k.toFixed(1), iiw.label, "fail", iiw.nFail, "runout", iiw.nRunout);
const free = M.iiw(pts, { free: true }); console.log("IIW free m", free.m.toFixed(2));
const e = M.astmE739(pts); console.log("E739", e.label, e.r2.toFixed(3));
const b = M.bayesCensored(pts); console.log("Bayes", b.label, "S2e6", b.S2e6.toFixed(1), "char", b.S2e6k.toFixed(1), "acc", b.accRate.toFixed(2));
near(b.m, 3, 0.4, "bayes slope near 3");
near(b.S2e6, 120, 12, "bayes median S2e6 near true 120");
// censoring should pull the curve up relative to failures-only
assert.ok(b.S2e6 >= iiw.S2e6 - 3, "censored mean not lower than failures-only");
near(M.iiwCurveS(90, 2e6), 90, 1e-9, "FAT def");
near(M.ec3CurveS(90, 5e6), 0.737 * 90, 0.5, "EC3 knee");
const p = M.paris([{ dK: 10, dadN: 5.21e-13 * 1000 }, { dK: 20, dadN: 5.21e-13 * 8000 }, { dK: 40, dadN: 5.21e-13 * 64000 }]);
near(p.m, 3, 1e-9, "paris m"); near(p.C, 5.21e-13, 1e-16, "paris C");
console.log("all tests passed");
