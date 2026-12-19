// node r17_test.js : decode in browser worker == Python ingest stats; IndexedDB survives reload; brushing filters
const { chromium } = require('playwright'); const path = require('path'); const fs = require('fs');
(async () => {
  const c = JSON.parse(fs.readFileSync(path.resolve(__dirname, '../out/r17_case.json')));
  const b = await chromium.launch(); const ctx = await b.newContext(); const p = await ctx.newPage(); const errs = [];
  p.on('pageerror', e => errs.push(String(e)));
  const url = 'http://localhost:8765/tm_decoder.html';   // IndexedDB needs an http origin (file:// is opaque in Chromium)
  await p.goto(url); await p.fill('#hex', c.hex); const t0 = Date.now(); await p.click('#go');
  await p.waitForFunction(() => document.getElementById('stat').textContent.includes('packets'));
  const st = JSON.parse(await p.textContent('#stat')); console.log('browser', JSON.stringify(st), (Date.now() - t0) + ' ms'); console.log('python ', JSON.stringify(c.truth));
  for (const k of ['packets', 'crc_bad', 'gaps', 'duplicates']) if (st[k] !== c.truth[k]) throw `mismatch ${k}`;
  await p.reload(); await p.waitForFunction(() => document.querySelectorAll('#tbl tr').length > 1);
  const n = await p.evaluate(() => document.querySelectorAll('#tbl tr').length - 1); console.log('rows after reload (IndexedDB):', n);
  const nsel = await p.evaluate(() => selectRange(10, 20)); console.log('rows in t=10..20 brush:', nsel);
  await p.screenshot({ path: path.resolve(__dirname, '../out/r17_tm_decoder.png'), fullPage: false });
  console.log('JS errors:', errs.length ? errs : 'none'); await b.close(); if (errs.length || n < 1 || nsel < 1) process.exit(1);
})().catch(e => { console.error('FAIL', e); process.exit(1); });
