// Round 55 (stream B): front end cycle 6. Run: node r55_test.js
const fk = require('../../code/fe_kit.js'); const assert = require('assert');
// R55.1 calendar ticks
const t0 = Date.UTC(2027, 2, 14, 5) / 1000;
for (const days of [100, 400, 1500]) {
  const r = fk.calendarTicks(t0, t0 + days * 86400, 8, 7 * 3600);
  console.log(`R55.1 ${days} d: step ${r.stepMonths} mo, ticks ${r.ticks.map(x => x.label).join(' ')}`);
  assert(r.ticks.length >= 2 && r.ticks.length <= 8);
  r.ticks.forEach(x => { const d = new Date((x.t + 7 * 3600) * 1000); assert(d.getUTCDate() === 1 && d.getUTCHours() === 0); });
}
// R55.3 symlog with zeros
const ys = [0, 1, 3, 10, 1000, -5]; const back = ys.map(y => fk.symlogInv(fk.symlog(y)));
console.log(`R55.3 symlog(${ys}) = ${ys.map(y => fk.symlog(y).toFixed(2))}; log10(0) = ${Math.log10(0)} -> symlog shows zero-count bins; inverse ok ${back.every((v, i) => Math.abs(v - ys[i]) < 1e-9)}`);
assert(back.every((v, i) => Math.abs(v - ys[i]) < 1e-9) && fk.symlog(0) === 0);
// R55.2 race: user types "L", "L3", "L3s7"; responses arrive out of order (old query slow)
const lat = { 'L': 900, 'L3': 600, 'L3s7': 100 };
const fake = (q, signal) => new Promise((res, rej) => { const t = setTimeout(() => res(`rows for ${q}`), lat[q]); signal.addEventListener('abort', () => { clearTimeout(t); rej(new Error('abort')); }); });
(async () => {
  // naive: every keystroke fires, last response to ARRIVE wins
  let naive = null; const nv = []; for (const q of ['L', 'L3', 'L3s7']) nv.push(new Promise(r => setTimeout(() => fake(q, new AbortController().signal).then(x => { naive = x; r(); }), 0)));
  await Promise.all(nv);
  const lw = fk.latestWins(fake, 0); const ps = [];
  for (const [q, at] of [['L', 0], ['L3', 50], ['L3s7', 120]]) ps.push(new Promise(r => setTimeout(() => lw.input(q).then(r), at)));
  await Promise.all(ps);
  const db = fk.latestWins(fake, 250); const pd = [];
  for (const [q, at] of [['L', 0], ['L3', 50], ['L3s7', 120]]) pd.push(new Promise(r => setTimeout(() => { db.input(q); r(); }, at)));
  await Promise.all(pd); await new Promise(r => setTimeout(r, 500));
  console.log(`R55.2 naive shows "${naive}" (stale!), abort-latest shows "${lw.shown}" (${lw.requests} req, ${lw.aborted} aborted), debounce 250 ms shows "${db.shown}" (${db.requests} req)`);
  assert(naive === 'rows for L' && lw.shown === 'rows for L3s7' && db.shown === 'rows for L3s7' && db.requests === 1);
  console.log('all R55 asserts pass');
})();
