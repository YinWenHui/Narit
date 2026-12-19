// Round 45 (stream B): front end cycle 5. Run: node r45_test.js   (R45.2 uses worker_threads = Web Worker analogue)
const fk = require('../../code/fe_kit.js'); const assert = require('assert');
const { Worker } = require('worker_threads');
// R45.1 nice time ticks, UTC vs Bangkok (+7 h, no DST)
const t0 = Date.UTC(2027, 2, 1, 22, 13, 7) / 1000;
for (const span of [45, 600, 7200, 86400 * 3, 86400 * 40, 86400 * 800]) {
  const u = fk.timeTicks(t0, t0 + span), b = fk.timeTicks(t0, t0 + span, 8, 7 * 3600);
  console.log(`R45.1 span ${String(span).padStart(8)} s: step ${String(u.step).padStart(8)} s, ${u.ticks.length} ticks; UTC [${u.ticks.slice(0, 3).map(x => x.label)}] BKK [${b.ticks.slice(0, 3).map(x => x.label)}]`);
  assert(u.ticks.length >= 2 && u.ticks.length <= 8 && u.ticks.every(x => x.t >= t0 && x.t <= t0 + span));
}
const day = fk.timeTicks(t0, t0 + 86400 * 3, 8, 7 * 3600); assert(day.ticks.every(x => ((x.t + 7 * 3600) % 21600) === 0));
// R45.3 tile cache while panning (sequential + back-and-forth), 1 tile = 1 h at 1 Hz x 4 B
const mk = k => new Float32Array(3600);
for (const [pf, budget] of [[0, 20 * 14400], [1, 20 * 14400], [0, 3 * 14400]]) {
  const c = new fk.TileCache(budget, mk); let k = 100;
  for (let i = 0; i < 2000; i++) { k += (i % 50 < 40) ? 1 : -1; c.get(k, pf); }
  console.log(`R45.3 prefetch ${pf}, budget ${budget / 14400} tiles: hit ${(100 * c.hits / (c.hits + c.miss)).toFixed(1)} %, fetched ${c.fetched}, bytes ${c.used}`);
}
// R45.2 worker -> main messages at SEP rate: per-event postMessage vs 50-ms batches with transferable buffer
const N = 200000;
const code = `const { parentPort, workerData } = require('worker_threads'); const N = workerData.N;
 if (workerData.batch) { const B = 2000; for (let i = 0; i < N; i += B) { const a = new Float64Array(B * 3); for (let j = 0; j < B * 3; j++) a[j] = j; parentPort.postMessage(a, [a.buffer]); } }
 else { for (let i = 0; i < N; i++) parentPort.postMessage({ t: i, layer: i % 7, adc: i % 16384 }); }
 parentPort.postMessage('done');`;
const run = batch => new Promise(res => { const t = Date.now(); let n = 0; const w = new Worker(code, { eval: true, workerData: { N, batch } });
  w.on('message', m => { if (m === 'done') { w.terminate(); res([Date.now() - t, n]); } else n += batch ? m.length / 3 : 1; }); });
(async () => {
  const [ms1, n1] = await run(false), [ms2, n2] = await run(true);
  console.log(`R45.2 ${N} events: per-event messages ${ms1} ms (${(N / ms1 * 1000 / 1e3).toFixed(0)} k ev/s), batched+transfer ${ms2} ms (${(N / ms2 * 1000 / 1e3).toFixed(0)} k ev/s) x${(ms1 / Math.max(ms2, 1)).toFixed(0)}`);
  assert(n1 === N && n2 === N && ms2 < ms1);
  console.log('all R45 asserts pass');
})();
