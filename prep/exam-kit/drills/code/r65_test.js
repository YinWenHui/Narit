// R65 front end cycle 7 (harder): WCAG contrast on dark ops theme, min-max pyramid zoom, 50k-point tooltip hit-test
const fk = require('../../code/fe_kit.js');
const assert = require('assert');
let t0 = Date.now();
// R65.1
const bg = '#1e1e1e';
const theme = { okGreen: '#2e7d32', warnAmber: '#ff8f00', alarmRed: '#c62828', dimGrey: '#5f6368', text: '#e0e0e0' };
const res = Object.fromEntries(Object.entries(theme).map(([k, c]) => [k, +fk.contrast(c, bg).toFixed(2)]));
console.log('R65.1 contrast on', bg, res, '| text on red badge best:', fk.bestText(theme.alarmRed), fk.contrast(fk.bestText(theme.alarmRed), theme.alarmRed).toFixed(2));
assert(res.alarmRed < 3 && res.dimGrey < 3 && res.okGreen < 4.5 && res.text > 4.5 && res.warnAmber > 4.5);
console.log('R65.1 ok', Date.now() - t0, 'ms');
// R65.2
t0 = Date.now();
const N = 1 << 22; const y = new Float32Array(N);
let s = 1; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
for (let i = 0; i < N; i++) y[i] = Math.sin(i / 50000) + 0.05 * (rnd() - 0.5);
y[3141592] = 9;                                    // single-sample spike
const P = new fk.MinMaxPyramid(y); const tb = Date.now() - t0;
const cases = [[0, N], [3000000, 3300000], [3141000, 3142000]].map(([a, b]) => {
  const t = Date.now(); const q = P.query(a, b, 2000); let mx = -1e9; for (const v of q.max) mx = Math.max(mx, v);
  return { range: b - a, level: q.level, pts: q.max.length, spike: mx, ms: Date.now() - t };
});
console.log('R65.2 build', tb, 'ms, mem', (P.levels.slice(1).reduce((a, l) => a + l.min.length * 8, 0) / 1e6).toFixed(1), 'MB extra over 16.8 MB raw;', JSON.stringify(cases));
assert(cases.every(c => c.pts <= 2000 && c.spike === 9));
console.log('R65.2 ok');
// R65.3
t0 = Date.now();
const M = 50000, xs = new Float32Array(M), ys = new Float32Array(M);
for (let i = 0; i < M; i++) { xs[i] = rnd() * 1600; ys[i] = rnd() * 900; }
const G = new fk.GridIndex(xs, ys, 16);
const probes = Array.from({ length: 2000 }, () => [rnd() * 1600, rnd() * 900]);
let ta = Date.now(); const g = probes.map(([x, y]) => G.nearest(x, y, 5)); ta = Date.now() - ta;
let tl = Date.now(); const l = probes.map(([x, y]) => { let b = -1, bd = 25; for (let i = 0; i < M; i++) { const d = (xs[i] - x) ** 2 + (ys[i] - y) ** 2; if (d <= bd) { bd = d; b = i; } } return b; }); tl = Date.now() - tl;
const agree = g.every((v, i) => v === l[i] || (v >= 0 && l[i] >= 0 && Math.hypot(xs[v] - probes[i][0], ys[v] - probes[i][1]) === Math.hypot(xs[l[i]] - probes[i][0], ys[l[i]] - probes[i][1])));
console.log(`R65.3 2000 mousemoves: grid ${ta} ms vs linear ${tl} ms (${(tl / Math.max(ta, 1)).toFixed(0)}x), agree ${agree}, hits ${g.filter(v => v >= 0).length}`);
assert(agree && ta * 10 < tl);
console.log('R65.3 ok');
