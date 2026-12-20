// Round 4 test: node r04_test.js  (Playwright preinstalled)
const { chromium } = require('playwright'); const path = require('path');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1100, height: 760 } });
  const errs = []; p.on('pageerror', e => errs.push(String(e))); p.on('console', m => m.type() === 'error' && errs.push(m.text()));
  const t0 = Date.now();
  await p.goto('file://' + path.resolve(__dirname, '../../code/ops_console.html#nosim'));
  // R4.1 correctness: feed known events, no decay
  const r1 = await p.evaluate(() => { document.getElementById('tau').value = 0;
    for (let i = 0; i < 1000; i++) feed({ layer: 0, x: 3, y: 5, t: 1000 }); for (let i = 0; i < 10; i++) feed({ layer: 1, x: 31, y: 31, t: 1000 });
    const vmax = drawHM(0); const px = document.getElementById('hm0').getContext('2d').getImageData(3*8+4, 5*8+4, 1, 1).data;
    return { vmax, px: Array.from(px), c1: cnt[1][31*32+31] }; });
  console.log('R4.1 hitmap', JSON.stringify(r1)); if (r1.vmax !== 1000 || r1.px[0] !== 255 || r1.c1 !== 10) throw 'hitmap wrong';
  // R4.1 throughput: 2000 ev/s sim for 3 s, measure fps
  const fps = await p.evaluate(async () => { document.getElementById('tau').value = 10; startSim(2000); const f0 = frames, s = performance.now();
    await new Promise(r => setTimeout(r, 3000)); stopSim(); return (frames - f0) / ((performance.now() - s) / 1000); });
  console.log('R4.1 fps at 2000 ev/s:', fps.toFixed(1)); if (fps < 20) throw 'too slow';
  // R4.2 ring buffer
  const r2 = await p.evaluate(() => { const R = new Ring(5); [10, 10.5, 11, 14, 14.2].forEach(t => R.add(t)); const a = R.series();
    const old = R.add(8); R.add(20); return { a, old, b: R.series() }; });
  console.log('R4.2 ring', JSON.stringify(r2));
  if (JSON.stringify(r2.a) !== '[2,1,0,0,2]' || r2.old !== false || JSON.stringify(r2.b) !== '[0,0,0,0,1]') throw 'ring wrong';
  // R4.3 alarm state machine
  const r3 = await p.evaluate(() => { const s = [];
    s.push(alarmInput('x', true, 0)); s.push(alarmInput('x', false, 1)); s.push(ack('x'));           // unack-active, unack-rtn, normal
    s.push(alarmInput('x', true, 2)); s.push(ack('x')); s.push(alarmInput('x', false, 3));          // unack-active, ack-active, normal
    s.push(alarmInput('x', true, 4)); s.push(shelve('x', 60, 4)); s.push(alarmInput('x', true, 30)); s.push(alarmInput('x', true, 70)); // shelved, shelved, then unack-active
    return s; });
  console.log('R4.3 states', r3.join(' > '));
  const exp = 'unack-active,unack-rtn,normal,unack-active,ack-active,normal,unack-active,shelved,shelved,unack-active';
  if (r3.join(',') !== exp) throw 'alarm FSM wrong';
  await p.goto('file://' + path.resolve(__dirname, '../../code/ops_console.html')); await p.waitForTimeout(2500);
  await p.screenshot({ path: path.resolve(__dirname, '../out/r04_ops_console.png') });
  console.log('JS errors:', errs.length ? errs : 'none', '| total s', ((Date.now() - t0) / 1000).toFixed(1));
  await b.close(); if (errs.length) process.exit(1);
})().catch(e => { console.error('FAIL', e); process.exit(1); });
