/* fe_kit.js — front-end helpers from drill round 25 (no dependencies; works in browser <script> and Node).
   adaptiveRate(times, minCounts, maxBin)  -> bins with Poisson 68 % interval (low rates: ~1 ev/s)
   lttb(xs, ys, n)                         -> Largest-Triangle-Three-Buckets downsample (keeps shape + spikes)
   AlarmView                               -> alarm-flood UI model: dedupe, count, sort, toast cap + rate limit */
(function (root) {
  // Poisson central 68 % interval (Gehrels-style approximations, good to a few % for n>=1)
  function poissonCI(n) {
    const lo = n === 0 ? 0 : n * Math.pow(1 - 1 / (9 * n) - 1 / (3 * Math.sqrt(n)), 3);
    const m = n + 1, hi = m * Math.pow(1 - 1 / (9 * m) + 1 / (3 * Math.sqrt(m)), 3);
    return [lo, hi];
  }
  // Grow each bin until it holds >= minCounts events or reaches maxBin seconds. Rate + error band per bin.
  function adaptiveRate(times, minCounts = 20, maxBin = 600, t0 = null, t1 = null) {
    const out = []; if (!times.length) return out;
    let start = t0 ?? times[0], i = 0, n = 0; const end = t1 ?? times[times.length - 1];
    while (start < end) {
      let stop = start; n = 0;
      while (i < times.length && n < minCounts && times[i] - start < maxBin) { n++; stop = times[i]; i++; }
      const w = Math.max(n < minCounts ? Math.min(maxBin, end - start) : stop - start, 1e-9);
      const [lo, hi] = poissonCI(n);
      out.push({ t0: start, t1: start + w, n, rate: n / w, lo: lo / w, hi: hi / w });
      start += w; if (n === 0 && w <= 1e-9) break;
    }
    return out;
  }
  function lttb(xs, ys, n) {
    const N = xs.length; if (n >= N || n < 3) return xs.map((x, i) => i);
    const idx = [0], every = (N - 2) / (n - 2); let a = 0;
    for (let i = 0; i < n - 2; i++) {
      const s = Math.floor((i + 1) * every) + 1, e = Math.min(Math.floor((i + 2) * every) + 1, N);
      let ax = 0, ay = 0; for (let j = s; j < e; j++) { ax += xs[j]; ay += ys[j]; } ax /= (e - s); ay /= (e - s);
      const rs = Math.floor(i * every) + 1, re = Math.floor((i + 1) * every) + 1; let best = -1, bi = rs;
      for (let j = rs; j < re; j++) {
        const area = Math.abs((xs[a] - ax) * (ys[j] - ys[a]) - (xs[a] - xs[j]) * (ay - ys[a]));
        if (area > best) { best = area; bi = j; }
      }
      idx.push(bi); a = bi;
    }
    idx.push(N - 1); return idx;
  }
  const SEV = { critical: 3, warning: 2, info: 1 };
  class AlarmView {
    constructor({ windowS = 300, maxToasts = 3, toastEveryS = 10 } = {}) {
      this.w = windowS; this.maxT = maxToasts; this.gap = toastEveryS; this.rows = new Map(); this.lastToast = -1e18; this.toasts = []; this.suppressedToasts = 0;
    }
    push(a) {           // a = {t, channel, rule, sev, text}
      const k = a.channel + '|' + a.rule, r = this.rows.get(k);
      if (r && a.t - r.last <= this.w) { r.count++; r.last = a.t; if (SEV[a.sev] > SEV[r.sev]) r.sev = a.sev; }
      else this.rows.set(k, { ...a, first: a.t, last: a.t, count: 1, acked: false });
      // toasts: critical always (up to cap), others rate-limited -> no flood of pop-ups
      if (a.sev === 'critical' || a.t - this.lastToast >= this.gap) {
        this.toasts.push(k); this.lastToast = a.t; if (this.toasts.length > this.maxT) this.toasts.shift();
      } else this.suppressedToasts++;
    }
    list() {            // unacked first, then severity, then most recent
      return [...this.rows.values()].sort((x, y) => (x.acked - y.acked) || (SEV[y.sev] - SEV[x.sev]) || (y.last - x.last));
    }
    ack(channel, rule) { const r = this.rows.get(channel + '|' + rule); if (r) r.acked = true; }
  }

  // ---------------------------------------------------------------- drill R35 helpers
  // Equal-area sky binning (Lambert azimuthal, one hemisphere) + exposure-corrected flux map.
  function lambertBin(dx, dy, dz, n) {          // unit vector with dz<0 (moving downward through top) -> cell index
    const k = Math.sqrt(2 / (1 - dz)), X = k * dx / Math.SQRT2, Y = k * dy / Math.SQRT2;   // disk radius 1
    const i = Math.min(n - 1, Math.floor((X + 1) / 2 * n)), j = Math.min(n - 1, Math.floor((Y + 1) / 2 * n));
    return j * n + i;
  }
  function fluxMap(counts, exposure, minExp = 1e-9) {   // counts/exposure with Poisson error; NaN where unexposed
    return counts.map((c, i) => exposure[i] > minExp ? { f: c / exposure[i], e: Math.sqrt(Math.max(c, 1)) / exposure[i] } : { f: NaN, e: NaN });
  }
  // Virtualised table: which rows to render for a scroll position (fixed row height), with overscan.
  function visibleRows(scrollTop, viewportH, rowH, total, overscan = 5) {
    const first = Math.max(0, Math.floor(scrollTop / rowH) - overscan);
    const last = Math.min(total - 1, Math.ceil((scrollTop + viewportH) / rowH) + overscan);
    return { first, last, padTop: first * rowH, padBottom: (total - 1 - last) * rowH };
  }
  // Colour-blind check: sRGB -> CVD simulation (Machado 2009, severity 1) -> CIELAB delta E 2000-lite (76).
  const CVD = { deutan: [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
                protan: [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]] };
  const lin = c => { c /= 255; return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
  function toLab([r, g, b], cvd) {
    let v = [lin(r), lin(g), lin(b)];
    if (cvd) { const M = CVD[cvd]; v = M.map(row => Math.min(1, Math.max(0, row[0] * v[0] + row[1] * v[1] + row[2] * v[2]))); }
    const X = (0.4124 * v[0] + 0.3576 * v[1] + 0.1805 * v[2]) / 0.95047, Y = 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2],
          Z = (0.0193 * v[0] + 0.1192 * v[1] + 0.9505 * v[2]) / 1.08883;
    const f = t => t > 216 / 24389 ? Math.cbrt(t) : (24389 / 27 * t + 16) / 116;
    return [116 * f(Y) - 16, 500 * (f(X) - f(Y)), 200 * (f(Y) - f(Z))];
  }
  function minDeltaE(colors, cvd) {             // smallest pairwise distance in a palette as seen with a CVD
    let m = Infinity; const L = colors.map(c => toLab(c, cvd));
    for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++) m = Math.min(m, Math.hypot(L[i][0] - L[j][0], L[i][1] - L[j][1], L[i][2] - L[j][2]));
    return m;
  }

  // ---------------------------------------------------------------- drill R45 helpers
  // "Nice" time-axis ticks for any span (1 s .. years), UTC; label format follows the step.
  const STEPS = [1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 900, 1800, 3600, 7200, 10800, 21600, 43200, 86400,
                 2 * 86400, 7 * 86400, 14 * 86400, 30 * 86400, 91 * 86400, 182 * 86400, 365 * 86400];
  function timeTicks(t0, t1, maxTicks = 8, tzOffsetS = 0) {   // seconds since epoch; tzOffsetS e.g. 7*3600 for Bangkok
    const span = t1 - t0, step = STEPS.find(s => span / s <= maxTicks) ?? STEPS[STEPS.length - 1];
    const first = Math.ceil((t0 + tzOffsetS) / step) * step - tzOffsetS, out = [];
    for (let t = first; t <= t1 + 1e-9; t += step) {
      const d = new Date((t + tzOffsetS) * 1000).toISOString();
      const lab = step >= 86400 ? d.slice(0, 10) : step >= 60 ? d.slice(11, 16) : d.slice(11, 19);
      out.push({ t, label: lab });
    }
    return { step, ticks: out };
  }
  // LRU tile cache with a byte budget (time-series chunks), returns hit/miss stats; prefetch neighbours on miss.
  class TileCache {
    constructor(budgetBytes, fetchFn) { this.budget = budgetBytes; this.used = 0; this.map = new Map(); this.fetch = fetchFn; this.hits = 0; this.miss = 0; this.fetched = 0; }
    _put(k, v) { this.map.set(k, v); this.used += v.byteLength;
      while (this.used > this.budget) { const [ok, ov] = this.map.entries().next().value; this.map.delete(ok); this.used -= ov.byteLength; } }
    get(k, prefetch = 0) {
      if (this.map.has(k)) { const v = this.map.get(k); this.map.delete(k); this.map.set(k, v); this.hits++; return v; }
      this.miss++; const v = this.fetch(k); this.fetched++; this._put(k, v);
      for (let d = 1; d <= prefetch; d++) for (const n of [k - d, k + d]) if (!this.map.has(n)) { this._put(n, this.fetch(n)); this.fetched++; }
      return v;
    }
  }

  // ---------------------------------------------------------------- drill R55 helpers
  // Calendar-aware ticks for long spans (fixes R45 caveat): month / 3-month / 6-month / year steps in the display zone.
  function calendarTicks(t0, t1, maxTicks = 8, tzOffsetS = 0) {
    const months = [1, 2, 3, 6, 12, 24, 60]; const span = (t1 - t0) / (30.44 * 86400);
    const m = months.find(k => span / k <= maxTicks) ?? 120;
    const d0 = new Date((t0 + tzOffsetS) * 1000); let y = d0.getUTCFullYear(), mo = d0.getUTCMonth();
    mo = Math.ceil((y * 12 + mo + (d0.getUTCDate() > 1 || d0.getUTCHours() > 0 ? 1 : 0)) / m) * m; y = Math.floor(mo / 12); mo %= 12;
    const out = [];
    for (;;) {
      const t = Date.UTC(y, mo, 1) / 1000 - tzOffsetS; if (t > t1) break;
      out.push({ t, label: m >= 12 ? String(y) : `${y}-${String(mo + 1).padStart(2, '0')}` });
      mo += m; y += Math.floor(mo / 12); mo %= 12;
    }
    return { stepMonths: m, ticks: out };
  }
  // Latest-wins search box: debounce + abort the previous request so a slow old response never overwrites a new one.
  function latestWins(fetchFn, debounceMs = 250) {
    let timer = null, ctrl = null, seq = 0; const state = { shown: null, requests: 0, aborted: 0 };
    state.input = q => new Promise(res => {
      clearTimeout(timer);
      timer = setTimeout(async () => {
        if (ctrl) { ctrl.abort(); state.aborted++; }
        ctrl = new AbortController(); const my = ++seq; state.requests++;
        try { const r = await fetchFn(q, ctrl.signal); if (my === seq) state.shown = r; res(r); }
        catch (e) { res(null); }
      }, debounceMs);
    });
    return state;
  }
  // Symmetric log scale for counts/rates with zeros (log axis cannot show 0): y' = sign(y) log10(1 + |y|/c).
  const symlog = (y, c = 1) => Math.sign(y) * Math.log10(1 + Math.abs(y) / c);
  const symlogInv = (v, c = 1) => Math.sign(v) * c * (Math.pow(10, Math.abs(v)) - 1);

  // ---- R65: WCAG contrast, min-max pyramid, grid hit-test ----
  const relLum = (hex) => {
    const c = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255)
      .map(v => v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4));
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  };
  const contrast = (a, b) => { const x = relLum(a), y = relLum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  // WCAG 2.x: normal text >= 4.5, large text / UI graphics >= 3
  const bestText = (bg, cands = ['#000000', '#ffffff']) => cands.reduce((m, c) => contrast(c, bg) > contrast(m, bg) ? c : m, cands[0]);

  class MinMaxPyramid {   // level k: bucket of 2^k samples -> (min, max); spikes survive every level
    constructor(y) {
      const y0 = y instanceof Float32Array ? y : Float32Array.from(y);
      this.levels = [{ min: y0, max: y0 }];   // level 0 shares the raw array (no copy)
      while (this.levels[this.levels.length - 1].min.length > 1) {
        const p = this.levels[this.levels.length - 1], n = Math.ceil(p.min.length / 2);
        const mn = new Float32Array(n), mx = new Float32Array(n);
        for (let i = 0; i < n; i++) {
          const a = 2 * i, b = Math.min(2 * i + 1, p.min.length - 1);
          mn[i] = Math.min(p.min[a], p.min[b]); mx[i] = Math.max(p.max[a], p.max[b]);
        }
        this.levels.push({ min: mn, max: mx });
      }
    }
    query(i0, i1, maxPts) {   // choose coarsest level with <= maxPts buckets in [i0, i1)
      let k = 0; while (((i1 - i0) >> k) > maxPts) k++;
      const L = this.levels[k], a = i0 >> k, b = Math.min(L.min.length, Math.ceil(i1 / (1 << k)));
      return { level: k, min: L.min.subarray(a, b), max: L.max.subarray(a, b) };
    }
  }

  class GridIndex {   // uniform grid over screen pixels for nearest-point tooltip
    constructor(xs, ys, cell = 16) {
      this.cell = cell; this.xs = xs; this.ys = ys; this.m = new Map();
      for (let i = 0; i < xs.length; i++) {
        const key = ((xs[i] / cell) | 0) * 65536 + ((ys[i] / cell) | 0);   // numeric key: no string alloc
        (this.m.get(key) || this.m.set(key, []).get(key)).push(i);
      }
    }
    nearest(x, y, r = 5) {
      const c = this.cell, cx = (x / c) | 0, cy = (y / c) | 0, k = Math.ceil(r / c); let best = -1, bd = r * r;
      for (let i = cx - k; i <= cx + k; i++) for (let j = cy - k; j <= cy + k; j++) {
        const l = this.m.get(i * 65536 + j); if (!l) continue;
        for (const p of l) { const d = (this.xs[p] - x) ** 2 + (this.ys[p] - y) ** 2; if (d <= bd) { bd = d; best = p; } }
      }
      return best;
    }
  }

  // ---- R75: URL view state, undo/redo with merge, sorted insert for late packets ----
  const VIEW_V = 1, VIEW_DEFAULT = { v: 1, t0: 0, t1: 3600, ch: ['rate_total'], mode: 'ALL', log: false };
  const encodeView = (st) => {
    const p = new URLSearchParams();
    p.set('v', VIEW_V); p.set('t0', Math.round(st.t0)); p.set('t1', Math.round(st.t1));
    p.set('ch', st.ch.join('.')); if (st.mode !== 'ALL') p.set('m', st.mode); if (st.log) p.set('log', '1');
    return '#' + p.toString();
  };
  const decodeView = (hash, allowedCh) => {
    const p = new URLSearchParams(String(hash || '').replace(/^#/, '')); const out = { ...VIEW_DEFAULT }, warn = [];
    if (p.get('v') && +p.get('v') !== VIEW_V) warn.push('version ' + p.get('v'));
    const t0 = Number(p.get('t0')), t1 = Number(p.get('t1'));
    if (Number.isFinite(t0) && Number.isFinite(t1) && t1 > t0 && p.has('t0')) { out.t0 = t0; out.t1 = t1; } else if (p.has('t0')) warn.push('bad range');
    if (p.get('ch')) { const c = p.get('ch').split('.').filter(x => allowedCh.includes(x)); if (c.length) out.ch = c; else warn.push('no valid channel'); }
    if (['ALL', 'OBS', 'CAL', 'SAFE'].includes(p.get('m'))) out.mode = p.get('m');
    out.log = p.get('log') === '1';
    return { state: out, warn };
  };

  class History {   // command pattern; consecutive edits of same target within mergeMs collapse into one undo step
    constructor(limit = 100, mergeMs = 500) { this.u = []; this.r = []; this.limit = limit; this.mergeMs = mergeMs; }
    exec(cmd, state, now = Date.now()) {
      const last = this.u[this.u.length - 1];
      if (last && last.key === cmd.key && now - last.at < this.mergeMs) { last.after = cmd.after; last.at = now; }
      else { this.u.push({ ...cmd, at: now }); if (this.u.length > this.limit) this.u.shift(); }
      this.r = []; state[cmd.key] = cmd.after; return state;
    }
    undo(state) { const c = this.u.pop(); if (!c) return state; state[c.key] = c.before; this.r.push(c); return state; }
    redo(state) { const c = this.r.pop(); if (!c) return state; state[c.key] = c.after; this.u.push(c); return state; }
  }

  class SortedSeries {   // keeps t ascending; late packet -> binary-search insert, reports dirty index for partial redraw
    constructor(cap) { this.t = new Float64Array(cap); this.y = new Float32Array(cap); this.n = 0; }
    insert(t, y) {
      let lo = 0, hi = this.n;
      if (this.n === 0 || t >= this.t[this.n - 1]) lo = this.n;        // fast path: in-order append
      else while (lo < hi) { const m = (lo + hi) >> 1; if (this.t[m] <= t) lo = m + 1; else hi = m; }
      if (lo < this.n) { this.t.copyWithin(lo + 1, lo, this.n); this.y.copyWithin(lo + 1, lo, this.n); }
      this.t[lo] = t; this.y[lo] = y; this.n++; return lo;                // dirty from lo
    }
  }
  const api = { poissonCI, adaptiveRate, lttb, AlarmView, lambertBin, fluxMap, visibleRows, toLab, minDeltaE, timeTicks, TileCache, calendarTicks, latestWins, symlog, symlogInv, relLum, contrast, bestText, MinMaxPyramid, GridIndex, encodeView, decodeView, History, SortedSeries };
  if (typeof module !== 'undefined') module.exports = api; else root.feKit = api;
})(this);
