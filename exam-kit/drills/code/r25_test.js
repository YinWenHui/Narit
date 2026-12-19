// Round 25 (stream B): front end cycle 3. Run: node r25_test.js
const fk = require('../../code/fe_kit.js'); const assert = require('assert');
let seed = 25; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const T0 = Date.now();
// R25.1 adaptive Poisson binning at ~1 ev/s with a 30 % drop at 1800 s
let t = 0, times = []; while (t < 3600) { t += -Math.log(rnd()) / (t < 1800 ? 1.0 : 0.7); times.push(t); }
const fixed1 = []; for (let s = 0; s < 3600; s++) fixed1.push(0);
times.forEach(x => { if (x < 3600) fixed1[Math.floor(x)]++; });
const zeros = fixed1.filter(v => v === 0).length;
const bins = fk.adaptiveRate(times, 100, 600, 0, 3600);
const before = bins.filter(b => b.t1 <= 1800), after = bins.filter(b => b.t0 >= 1800);
const mean = a => a.reduce((s, b) => s + b.rate, 0) / a.length;
console.log(`R25.1 1-s bins: ${zeros}/3600 empty (plot = noise). adaptive N>=100: ${bins.length} bins, ` +
  `rate before ${mean(before).toFixed(2)} after ${mean(after).toFixed(2)} /s, rel err band ~${((bins[3].hi - bins[3].lo) / 2 / bins[3].rate * 100).toFixed(0)} %`);
assert(zeros > 1000 && mean(before) > 0.9 && mean(after) < 0.8);
assert(Math.abs(fk.poissonCI(100)[1] - 110.6) < 0.5);   // known: upper 68 % for n=100 ~ 110.5
// R25.2 LTTB keeps a single-sample spike; plain stride subsampling misses it
const N = 200000, xs = new Float64Array(N), ys = new Float64Array(N);
for (let i = 0; i < N; i++) { xs[i] = i; ys[i] = Math.sin(i / 5000) + 0.05 * (rnd() - .5); }
ys[123457] = 8;  // SEU-like spike
const idx = fk.lttb(xs, ys, 2000), stride = []; for (let i = 0; i < N; i += 100) stride.push(i);
const maxL = Math.max(...idx.map(i => ys[i])), maxS = Math.max(...stride.map(i => ys[i]));
console.log(`R25.2 200k -> 2000 pts: LTTB max ${maxL.toFixed(2)} (spike kept), stride max ${maxS.toFixed(2)} (spike lost)`);
assert(maxL === 8 && maxS < 2);
// R25.3 alarm flood: 1 bad strip chatters 400 times + 3 warnings + 1 critical
const av = new fk.AlarmView({ windowS: 300, maxToasts: 3, toastEveryS: 10 });
for (let i = 0; i < 400; i++) av.push({ t: i * 0.5, channel: 'L3.strip7', rule: 'rate_hi', sev: 'warning' });
['hv_L1', 'temp_bgo', 'sipm_i5'].forEach((c, k) => av.push({ t: 50 + k, channel: c, rule: 'limit', sev: 'warning' }));
av.push({ t: 120, channel: 'hv_L2', rule: 'trip', sev: 'critical' });
av.ack('L3.strip7', 'rate_hi');
const L = av.list();
console.log(`R25.3 404+1 alarms -> ${L.length} rows; top: ${L[0].channel} (${L[0].sev}); strip7 count ${av.rows.get('L3.strip7|rate_hi').count}, ` +
  `toasts shown ${av.toasts.length}, suppressed ${av.suppressedToasts}`);
assert(L.length === 5 && L[0].channel === 'hv_L2' && L[L.length - 1].channel === 'L3.strip7' && av.toasts.includes('hv_L2|trip'));
console.log(`all R25 asserts pass (${Date.now() - T0} ms)`);
