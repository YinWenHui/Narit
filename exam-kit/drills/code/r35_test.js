// Round 35 (stream B): front end cycle 4. Run: node r35_test.js
const fk = require('../../code/fe_kit.js'); const assert = require('assert');
let seed = 35; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const gauss = () => Math.sqrt(-2 * Math.log(rnd())) * Math.cos(2 * Math.PI * rnd());
// R35.1 isotropic flux through a telescope with acceptance ~ cos(theta) * overlap: raw counts map is NOT flat
const n = 32, N = n * n, counts = new Array(N).fill(0), expo = new Array(N).fill(0);
const accept = dz => { const th = Math.acos(-dz), s = Math.tan(th) * 7 / 3.2; return s >= 1 ? 0 : Math.cos(th) * (1 - s) ** 2; };  // toy overlap, 32 mm / 70 mm
const cz = Math.cos(25 * Math.PI / 180);
for (let k = 0; k < 2000000; k++) {        // exposure by Monte Carlo over directions (uniform on the 25-deg cap = FOV)
  const dz = -(cz + (1 - cz) * rnd()), phi = 2 * Math.PI * rnd(), s = Math.sqrt(1 - dz * dz), a = accept(dz);
  const c = fk.lambertBin(s * Math.cos(phi), s * Math.sin(phi), dz, n); expo[c] += a;
  if (rnd() < a * 0.5) counts[c] += 1;      // events from an isotropic sky
}
const fm = fk.fluxMap(counts, expo).filter(x => !isNaN(x.f) && x.e / x.f < 0.1);
const fl = fm.map(x => x.f), mean = fl.reduce((a, b) => a + b) / fl.length;
const chi = fm.reduce((s, x) => s + ((x.f - mean) / x.e) ** 2, 0) / fm.length;
const cmax = Math.max(...counts), cnz = counts.filter(c => c > 100), cmin = Math.min(...cnz);
console.log(`R35.1 raw counts vary x${(cmax / cmin).toFixed(0)} across cells with >100 counts (acceptance), exposure-corrected flux: ${fm.length} cells, mean ${mean.toFixed(3)}, chi2/cell ${chi.toFixed(2)} (≈1 = flat)`);
assert(cmax / cmin > 5 && chi < 2);
// R35.2 virtualised table of 1 M events
const v = fk.visibleRows(12345 * 24 + 7, 600, 24, 1_000_000);
console.log(`R35.2 1M rows, scroll to row 12345: render rows ${v.first}-${v.last} (${v.last - v.first + 1} DOM rows), padTop ${v.padTop}px`);
assert(v.first === 12340 && v.last - v.first + 1 < 50 && v.padTop + (v.last - v.first + 1) * 24 + v.padBottom === 24_000_000);
// R35.3 alarm colours under colour-vision deficiency
const redGreen = [[220, 50, 47], [40, 160, 60], [230, 200, 0]];       // classic red / green / yellow
const okabe = [[213, 94, 0], [0, 114, 178], [240, 228, 66], [0, 0, 0]]; // Okabe-Ito vermillion / blue / yellow / black
const r = ['normal', 'deutan', 'protan'].map(c => [c, fk.minDeltaE(redGreen, c === 'normal' ? null : c).toFixed(1), fk.minDeltaE(okabe, c === 'normal' ? null : c).toFixed(1)]);
console.log('R35.3 min ΔE (red/green/yellow vs Okabe-Ito):', JSON.stringify(r));
assert(fk.minDeltaE(redGreen, 'deutan') < 20 && fk.minDeltaE(okabe, 'deutan') > 30);
console.log('all R35 asserts pass');
