// node test_dashboard.js   (needs: B3 running on :8000 with SEED=1 for the API part; set NO_API=1 to skip)
const { chromium } = require('playwright'); const path = require('path');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1300, height: 1800 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  let fail = 0; const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fail++; };
  // A: offline file:// + sample data
  await p.goto('file://' + path.resolve(__dirname, 'dashboard.html'));
  await p.click('#btnSample');
  const rows = await p.$$eval('#stats tr[data-ch]', r => r.map(x => [x.dataset.ch, +x.querySelector('.nflag').textContent]));
  console.log(rows); const f = Object.fromEntries(rows);
  ok(rows.length === 4, '4 channels plotted from sample');
  ok(f.temp_det_C >= 1 && f.bus_V >= 30 && f.hv_bias_V >= 20 && f.count_rate >= 5, 'spike, dip, stuck, burst flagged');
  ok(await p.$$eval('canvas', c => c.length) === 4, '4 canvases');
  await p.screenshot({ path: path.join(__dirname, 'shot_offline.png') });
  // A2: pasted CSV with ISO time + custom limits
  await p.fill('#csv', 'time,temp_C\n2027-01-01T00:00:00Z,20\n2027-01-01T00:00:10Z,35\n2027-01-01T00:00:20Z,21');
  await p.fill('#limits', 'temp_C:-10:30'); await p.click('#btnPlot');
  ok((await p.textContent('#stats tr[data-ch="temp_C"] .nflag')) === '1', 'pasted CSV limit flag');
  await p.fill('#csv', 'time,x\nfoo,1\nbar,2'); await p.click('#btnPlot');
  ok((await p.textContent('#status')).startsWith('CSV error'), 'bad CSV reported');
  if (!process.env.NO_API) {
    await p.goto('http://localhost:8000/'); await p.waitForFunction(() => document.querySelector('#status').textContent.startsWith('API http'), null, { timeout: 30000 });
    ok((await p.textContent('#status')).match(/[6-9] channels/), 'API mode: ' + await p.textContent('#status'));
    ok(await p.$$eval('#alerts tr', r => r.length) > 1, 'alerts table filled');
    await p.screenshot({ path: path.join(__dirname, 'shot_api.png') });
    await p.fill('#csv', 'time,pushed_ch\n1798761600,1\n1798761610,2'); await p.click('#btnPush');
    await p.waitForFunction(() => document.querySelector('#status').textContent.startsWith('sent'));
    ok((await p.textContent('#status')).includes('2 samples'), 'push CSV to API');
  }
  ok(errs.length === 0, 'no JS errors ' + errs.join(';'));
  await b.close(); process.exit(fail ? 1 : 0);
})();
