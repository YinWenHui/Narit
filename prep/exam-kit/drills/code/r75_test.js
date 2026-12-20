// R75 front end cycle 8 (harder): shareable view links, undo/redo with merge, late packets in live plot
const fk = require('../../code/fe_kit.js'); const assert = require('assert');
let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
// R75.1
const CH = ['rate_total', 'rate_top', 'hv_i', 'temp_det'];
const st = { v: 1, t0: 1734650000, t1: 1734653600, ch: ['rate_top', 'hv_i'], mode: 'CAL', log: true };
const h = fk.encodeView(st); const back = fk.decodeView(h, CH);
const bad = fk.decodeView('#v=2&t0=99&t1=10&ch=evil<script>.rate_top&m=DROP', CH);
console.log('R75.1', h, h.length, 'chars | roundtrip', JSON.stringify(back.state) === JSON.stringify(st), '| bad link ->', JSON.stringify(bad));
assert(JSON.stringify(back.state) === JSON.stringify(st) && bad.state.ch.join() === 'rate_top' && bad.state.t1 === 3600 && bad.warn.length === 2);
console.log('R75.1 ok');
// R75.2
const H = new fk.History(50, 500); let S = { thr: 10, label: '' }; let t = 0;
for (let v = 11; v <= 30; v++) S = H.exec({ key: 'thr', before: v - 1, after: v }, S, t += 20);   // slider drag 20 steps, 20 ms apart
S = H.exec({ key: 'label', before: '', after: 'heater test' }, S, t += 2000);
const steps = H.u.length; S = H.undo(S); const a1 = { ...S }; S = H.undo(S); const a2 = { ...S }; S = H.redo(S);
console.log('R75.2 undo steps', steps, '(20 drag events merged) | undo1', JSON.stringify(a1), 'undo2', JSON.stringify(a2), 'redo', JSON.stringify(S));
assert(steps === 2 && a2.thr === 10 && S.thr === 30 && a1.label === '');
// merge bug check: before of merged step must stay the ORIGINAL before (10), not 29
console.log('R75.2 ok');
// R75.3
const N = 200000, ser = new fk.SortedSeries(N); const ts = [];
for (let i = 0; i < N; i++) ts.push(i + (rnd() < 0.02 ? -rnd() * 300 : 0));   // 2 % late up to 5 min (other station)
let t0 = Date.now(); let minDirty = Infinity; for (const x of ts) minDirty = Math.min(minDirty, ser.insert(x, 1)); const tIns = Date.now() - t0;
let ok = true; for (let i = 1; i < ser.n; i++) if (ser.t[i] < ser.t[i - 1]) { ok = false; break; }
t0 = Date.now(); const arr = []; for (let i = 0; i < 20000; i++) { arr.push(ts[i]); if (i % 10 === 0) arr.sort((a, b) => a - b); } const tSort = (Date.now() - t0) * N / 20000;
console.log(`R75.3 sorted insert 200k (2 % late): ${tIns} ms, ordered ${ok}; naive sort every 10 packets ≈ ${tSort.toFixed(0)} ms extrapolated`);
assert(ok && tIns * 5 < tSort);
console.log('R75.3 ok');
