// Headless test of cheatsheet.html (offline): JS router == Python router on all 72 cases, calculators == lite.py, no errors, no network.
// Run: python -c "import json,router_tests as a,router_holdout as b,router_drills as d;from router import route;json.dump([{'q':q,'py':route(q)['best']['id'],'exp':sorted(e)} for q,e in a.CASES+b.CASES+[(q,e) for _,q,e in d.CASES]],open('/tmp/cases.json','w'),ensure_ascii=False)"
//      NODE_PATH=$(npm root -g) node test_cheatsheet.js
const { chromium } = require('playwright'); const path = require('path'); const cases = require('/tmp/cases.json');
// expected strings by calculator title prefix (values from lite.py / kits)
const EXPECT = { 'Light time': '1.2822 s', 'ADC LSB': '122.070 µV', '2-point': 'gain = 2.5115 keV/ADC', 'Poisson': 'P(N ≥ 15) = 1.4004e-3', 'Precision': 'F1 = 0.6667',
  'Hohmann': 'total = 3.8540 km/s', 'Quaternion': 'pointing error = 4.9976°', 'CCSDS': '"apid": 257', 'Free-space': 'FSPL = 210.98 dB', 'Dead time': '22222.2 /s',
  'Link budget': 'C/N0 = 71.578 dBHz', 'Link budget ': 'margin = 6.068 dB', 'Rigidity': 'R = 0.4446 GV', 'Rigidity ': 'dE in layer = 408.9 keV', 'Geometric': '= 4.8577 cm² sr',
  'Geometric ': '12000.0 s', 'False-alarm': 'k = 5.172 σ (single) · 2.740 σ (3 consecutive)', 'Onboard NN': 'params 271', 'Onboard NN ': 'latency 9.600 µs',
  'Store-and-forward': 'onboard buffer = 3240.0 MB', 'Store-and-forward ': 'worst alarm latency 10.517 h', 'Storage': 'total 9.287 GB', 'Doppler': 'propellant = 399.42 kg', 'Dead time ': 'paralyzable 22366.5 /s', 'Lunar orbit eclipse': 'longest shadow (β=0) 46.469 min', 'Lunar orbit eclipse ': 'battery ≥ 43.03 Wh', 'Backlog': 'drain = 34.00 days', 'Slew': 'slew 90° = 133.63 s (rate-limited trapezoid)', 'Slew ': 'after 200000 s = 55.56 h' };
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({ offline: true }); const p = await ctx.newPage();
  const errs = []; let ext = 0; p.on('pageerror', e => errs.push(e.message)); p.on('request', r => { if (!r.url().startsWith('file:')) ext++; });
  await p.goto('file://' + path.resolve(__dirname, 'cheatsheet.html'));
  const res = await p.evaluate(cs => cs.map(c => { const id = (route(c.q).best || { id: 'ANY' }).id; return { id, py: c.py, ok: c.exp.includes(id) }; }), cases);
  const calc = await p.evaluate(() => CALCS.map((c, i) => c[0] + ' :: ' + document.getElementById('co' + i).textContent));
  let bad = 0; for (const [key, s] of Object.entries(EXPECT)) { const c = calc.find(x => x.startsWith(key.trim())); if (!c || !c.includes(s)) { bad++; console.log('BAD calc', key, '|', c); } }
  console.log(`router ${res.filter(r => r.ok).length}/${res.length}, JS≠PY ${res.filter(r => r.id !== r.py).length}; calculators ${Object.keys(EXPECT).length - bad}/${Object.keys(EXPECT).length}; errors ${errs.length}; network ${ext}`);
  await b.close(); process.exit(bad || errs.length || ext ? 1 : 0);
})();
