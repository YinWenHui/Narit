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
  const api = { poissonCI, adaptiveRate, lttb, AlarmView };
  if (typeof module !== 'undefined') module.exports = api; else root.feKit = api;
})(this);
