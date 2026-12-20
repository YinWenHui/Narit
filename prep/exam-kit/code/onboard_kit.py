"""onboard_kit: integer/FPGA-style helpers from drill round 27 (no floats where the payload has none).
log_bin_int(adc, mant_bits)      -> pseudo-log histogram bin with leading-zero count + mantissa (integer only)
unwrap_counter(c, bits)          -> unwrap a free-running N-bit timestamp counter
match_clock_domains(ta, tb, ...) -> estimate offset+drift between two clocks, two-pointer event matching
trigger_golden / trigger_fast    -> bit-accurate coincidence trigger with dead time, loop vs numpy (must agree)"""
import numpy as np

def log_bin_int(adc, mant_bits=3):
    """Integer-only log2 binning: bin = (msb_index << m) | next m bits below the MSB. 2^m bins per octave,
    relative width 2^-m (m=3 -> 12.5 %). adc <= 0 -> bin 0. Works on python ints / numpy int arrays."""
    a = np.asarray(adc, np.int64); a = np.where(a < 1, 1, a)
    e = np.floor(np.log2(a)).astype(np.int64)            # on FPGA: priority encoder / CLZ; here only to test
    e2 = np.zeros_like(a); x = a.copy()                  # integer MSB search (what the HDL does)
    for s in (32, 16, 8, 4, 2, 1):
        m = (x >> s) > 0; e2 = np.where(m, e2 + s, e2); x = np.where(m, x >> s, x)
    assert np.array_equal(e, e2)
    sh = e2 - mant_bits
    mant = np.where(sh >= 0, (a >> np.maximum(sh, 0)), a << np.maximum(-sh, 0)) & ((1 << mant_bits) - 1)
    return (e2 << mant_bits) | mant

def log_bin_edges(nbins, mant_bits=3):
    """Lower ADC edge of each integer bin (for plotting the histogram the payload sends)."""
    b = np.arange(nbins); e, m = b >> mant_bits, b & ((1 << mant_bits) - 1)
    return 2.0 ** e * (1 + m / 2 ** mant_bits)

def unwrap_counter(c, bits=32):
    """Free-running counter that wraps at 2^bits; assumes < half a period between samples."""
    c = np.asarray(c, np.int64); d = np.diff(c); P = 1 << bits
    d = np.where(d < -P // 2, d + P, np.where(d > P // 2, d - P, d))
    return np.concatenate([[c[0]], c[0] + np.cumsum(d)])

def match_clock_domains(ta, tb, window, max_offset=10.0, coarse_bin=1e-3, chunk=300):
    """ta, tb: sorted times (s) of the same events seen by two subsystems with different clocks
    (tb = ta*(1+drift) + offset + jitter, plus unmatched extras). Offset can be >> event spacing (1 ev/s), so:
    1) coarse offset = peak of ALL pairwise differences |tb-ta| < max_offset over the first `chunk` events
       (nearest-neighbour differences fail when offset > spacing: drill R27.2 bug);
    2) grow the fitted span x2 each step, matching with a window that shrinks as the drift fit improves;
    3) final two-pointer match within `window`. Returns (pairs [(i,j)], offset, drift_ppm)."""
    ta, tb = np.asarray(ta, float), np.asarray(tb, float)
    a0 = ta[:chunk]; lo = np.searchsorted(tb, a0 - max_offset); hi = np.searchsorted(tb, a0 + max_offset)
    d = np.concatenate([tb[l:h] - x for x, l, h in zip(a0, lo, hi)])
    h, e = np.histogram(d, bins=np.arange(-max_offset, max_offset + coarse_bin, coarse_bin)); k = np.argmax(h)
    a, b = 1.0, 0.5 * (e[k] + e[k + 1]); n = chunk; w = 2 * coarse_bin
    while True:
        m = min(n, len(ta)); pairs = _two_pointer(ta[:m] * a + b, tb, w)
        if len(pairs) > 10:
            ii, jj = np.array(pairs).T; a, b = np.polyfit(ta[ii], tb[jj], 1)
        if m == len(ta): break
        n *= 2; w = max(window, w / 2)
    return _two_pointer(ta * a + b, tb, window), b, (a - 1) * 1e6

def _two_pointer(pa, tb, w):
    out, j = [], 0
    for i, x in enumerate(pa):
        while j < len(tb) and tb[j] < x - w: j += 1
        if j < len(tb) and abs(tb[j] - x) <= w: out.append((i, j)); j += 1
    return out

def trigger_golden(top, bot, bgo, win=4, dead=80):
    """Clock-by-clock reference model (what the VHDL must reproduce). top/bot/bgo: 0/1 arrays per 25-ns clock.
    Each discriminator pulse opens a `win`-clock gate; trigger when top AND bot AND bgo gates overlap and not dead.
    After a trigger the system is dead for `dead` clocks (non-paralyzable). Returns trigger clock indices."""
    gt = gb = gg = 0; deadc = 0; out = []
    for k in range(len(top)):
        gt = win if top[k] else max(gt - 1, 0); gb = win if bot[k] else max(gb - 1, 0); gg = win if bgo[k] else max(gg - 1, 0)
        if deadc: deadc -= 1; continue
        if gt and gb and gg: out.append(k); deadc = dead; gt = gb = gg = 0
    return np.array(out, int)

def trigger_fast(top, bot, bgo, win=4, dead=80):
    """Vectorised equivalent: gate = OR of the last `win` clocks (cumsum), candidate = AND, then dead-time pass
    over candidates only (sparse). Gates are cleared after a trigger in the golden model -> reproduced by
    requiring a fresh pulse inside each gate after the dead time ends."""
    def last_pulse(x):          # index of most recent pulse at or before k (-inf if none)
        idx = np.where(np.asarray(x) > 0, np.arange(len(x)), -10**9); return np.maximum.accumulate(idx)
    lt, lb, lg = last_pulse(top), last_pulse(bot), last_pulse(bgo)
    oldest = np.minimum(np.minimum(lt, lb), lg); cand = np.nonzero(np.arange(len(top)) - oldest < win)[0]
    out, free_at, cleared = [], 0, -1
    for k in cand:
        if k < free_at or oldest[k] <= cleared: continue          # dead, or a gate pulse already used/cleared
        out.append(k); free_at = k + dead + 1; cleared = k
    return np.array(out, int)


# ---------------------------------------------------------------- drill R37 helpers
def tmr_vote(a, b, c):
    """Bitwise majority of three copies (ints or numpy uint arrays): (a&b)|(a&c)|(b&c)."""
    return (a & b) | (a & c) | (b & c)

def tmr_fail_prob(n_bits, seu_per_bit_day, scrub_s, days):
    """P(at least one uncorrectable word bit) when two of three copies of the SAME bit flip within one scrub
    interval. Per bit per interval p = rate*T; P2 ~ 3 p^2. Over the mission: 1 - (1 - 3p^2)^(n_bits*intervals)."""
    p = seu_per_bit_day * scrub_s / 86400; k = days * 86400 / scrub_s
    return 1 - np.exp(n_bits * k * np.log1p(-3 * p * p))

def tmr_mc(n_bits, seu_per_bit_day, scrub_s, days, seed=0):
    """Monte Carlo: Poisson flips per copy per interval, uncorrectable if same bit flipped in >= 2 copies."""
    rng = np.random.default_rng(seed); lam = 3 * n_bits * seu_per_bit_day * scrub_s / 86400
    k = int(days * 86400 / scrub_s); fails = 0
    nflips = rng.poisson(lam, k)
    for nf in nflips[nflips >= 2]:
        bits = rng.integers(0, n_bits, nf); copies = rng.integers(0, 3, nf)
        seen = {}
        for b, c in zip(bits, copies): seen.setdefault(b, set()).add(c)
        fails += any(len(s) >= 2 for s in seen.values())
    return fails, k

def plan_modes(requests):
    """Mode timeline from requests (t0, t1, mode, prio): at any time the highest-priority active request wins;
    ties -> earliest start. Sweep line over start/end points with a heap. Returns merged [(t0, t1, mode)]."""
    import heapq
    pts = sorted({t for r in requests for t in r[:2]}); out = []
    for a, b in zip(pts[:-1], pts[1:]):
        act = [r for r in requests if r[0] <= a and r[1] >= b]
        if not act: continue
        m = min(act, key=lambda r: (-r[3], r[0]))[2]
        if out and out[-1][2] == m and out[-1][1] == a: out[-1] = (out[-1][0], b, m)
        else: out.append((a, b, m))
    return out

class CountMinTopK:
    """Fixed-memory heavy hitters (hot strips / noisy channels) for a stream: Count-Min sketch (width w, depth d)
    + candidate dict of size k. Estimates overcount by <= e*N/w with prob 1 - exp(-d)."""
    def __init__(self, w=256, d=4, k=10, seed=0):
        rng = np.random.default_rng(seed); self.w, self.k = w, k
        self.a = rng.integers(1, 2**31 - 1, d); self.b = rng.integers(0, 2**31 - 1, d); self.T = np.zeros((d, w), np.int64)
        self.top = {}; self.n = 0
    def _h(self, x): return ((self.a * x + self.b) % 2147483647) % self.w
    def add(self, x):
        h = self._h(x); r = np.arange(len(h)); self.T[r, h] += 1; self.n += 1
        est = int(self.T[r, h].min())
        if x in self.top or len(self.top) < self.k: self.top[x] = est
        else:
            mn = min(self.top, key=self.top.get)
            if est > self.top[mn]: del self.top[mn]; self.top[x] = est
    def items(self): return sorted(self.top.items(), key=lambda kv: -kv[1])


# ---------------------------------------------------------------- drill R47 helpers
def ccsds_pn(n_bytes):
    """CCSDS TM pseudo-randomizer sequence, h(x) = x^8 + x^7 + x^5 + x^3 + 1, all-ones seed, period 255 bytes
    (CCSDS 131.0-B). Randomize/derandomize = XOR the frame (after the ASM) with this sequence."""
    reg = [1] * 8; out = bytearray()
    for _ in range(n_bytes):
        b = 0
        for _ in range(8):
            bit = reg[0]; b = (b << 1) | bit
            fb = reg[0] ^ reg[3] ^ reg[5] ^ reg[7]; reg = reg[1:] + [fb]
        out.append(b)
    return bytes(out)

def rice_encode(vals, block=16):
    """Adaptive Rice coding (CCSDS 121.0 idea) of signed residuals: zig-zag map, per block choose k minimising bits,
    write 4-bit k + unary(q) + k-bit remainder. Returns (bitstring, n_bits)."""
    z = [((v << 1) if v >= 0 else ((-v << 1) - 1)) for v in (int(x) for x in vals)]
    bits = []
    for i in range(0, len(z), block):
        blk = z[i:i + block]
        k = min(range(15), key=lambda k: sum((v >> k) + 1 + k for v in blk))
        bits.append(format(k, '04b'))
        for v in blk: bits.append('1' * (v >> k) + '0' + (format(v & ((1 << k) - 1), f'0{k}b') if k else ''))
    s = ''.join(bits); return s, len(s)

def rice_decode(s, n, block=16):
    out, p = [], 0
    while len(out) < n:
        k = int(s[p:p + 4], 2); p += 4
        for _ in range(min(block, n - len(out))):
            q = 0
            while s[p] == '1': q += 1; p += 1
            p += 1; r = int(s[p:p + k], 2) if k else 0; p += k; v = (q << k) | r
            out.append(v >> 1 if v % 2 == 0 else -((v + 1) >> 1))
    return out

def q15_iir_lowpass(x_q15, alpha_q15):
    """y[n] = y[n-1] + alpha*(x[n] - y[n-1]) in Q15 integer arithmetic with rounding + saturation (onboard baseline).
    Keep a 32-bit accumulator with 15 extra fraction bits (y_acc) -> no dead band / limit cycle."""
    acc = int(x_q15[0]) << 15; out = []
    for x in x_q15:
        acc += alpha_q15 * ((int(x) << 15) - acc) >> 15
        y = (acc + (1 << 14)) >> 15; out.append(max(-32768, min(32767, y)))
    return np.array(out)

def q15_iir_naive(x_q15, alpha_q15):
    """Same filter but state kept in Q15 only (truncate each step) -> dead band: stops (|x-y|*alpha < 2^15)."""
    y = int(x_q15[0]); out = []
    for x in x_q15: y = y + ((alpha_q15 * (int(x) - y)) >> 15); out.append(y)
    return np.array(out)


# ---------------------------------------------------------------- drill R57 helpers: GF(2^8) + Reed-Solomon (CCSDS-like)
_GF_EXP = [0] * 512; _GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x; _GF_LOG[_x] = _i; _x <<= 1
    if _x & 0x100: _x ^= 0x187          # primitive polynomial x^8+x^7+x^2+x+1 (CCSDS 131.0 field)
for _i in range(255, 512): _GF_EXP[_i] = _GF_EXP[_i - 255]

def gf_mul(a, b): return 0 if a == 0 or b == 0 else _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]

def rs_generator(nsym, fcr=112, gen=11):
    """g(x) = prod (x - alpha^(gen*(fcr+i))) — CCSDS uses fcr=112, roots step 11 (conventional basis, no dual basis here)."""
    g = [1]
    for i in range(nsym):
        r = _GF_EXP[(gen * (fcr + i)) % 255]; ng = [0] * (len(g) + 1)
        for j, c in enumerate(g): ng[j] ^= c; ng[j + 1] ^= gf_mul(c, r)
        g = ng
    return g

def rs_encode(msg, nsym=32, **kw):
    """Systematic RS encode: parity = remainder of msg * x^nsym / g(x). RS(255,223) -> nsym=32, corrects 16 bytes."""
    g = rs_generator(nsym, **kw); buf = list(msg) + [0] * nsym
    for i in range(len(msg)):
        c = buf[i]
        if c:
            for j in range(1, len(g)): buf[i + j] ^= gf_mul(g[j], c)
    return bytes(msg) + bytes(buf[len(msg):])

def rs_syndromes(cw, nsym=32, fcr=112, gen=11):
    """All zero <=> valid codeword. Non-zero -> errors detected (decoder: Berlekamp-Massey + Chien + Forney)."""
    out = []
    for i in range(nsym):
        r = _GF_EXP[(gen * (fcr + i)) % 255]; s = 0
        for c in cw: s = gf_mul(s, r) ^ c
        out.append(s)
    return out

def calib_lookup_vec(ev_strip, ev_t, cal_strip, cal_t0, cal_gain):
    """Vectorised 'calibration valid at event time' per strip: sort calib by (strip, t0); combined key strip*BIG + t;
    searchsorted right - 1 -> latest t0 <= t within the same strip (else NaN). O((N+M) log M)."""
    BIG = 1e12; key = np.asarray(cal_strip) * BIG + np.asarray(cal_t0); o = np.argsort(key); key = key[o]; g = np.asarray(cal_gain)[o]
    k = np.searchsorted(key, np.asarray(ev_strip) * BIG + np.asarray(ev_t), 'right') - 1
    ok = (k >= 0) & (np.asarray(cal_strip)[o][np.clip(k, 0, None)] == np.asarray(ev_strip))
    return np.where(ok, g[np.clip(k, 0, None)], np.nan)


# ---- R67: P-square streaming quantile, asyncio bounded pipeline, float32 accumulation ----
class P2Quantile:
    """Jain & Chlamtac P^2 algorithm: one quantile in O(1) memory (5 markers). Good for onboard
    'median count rate' without storing samples."""
    def __init__(self, p):
        self.p = p; self.x = []; self.n = [0, 1, 2, 3, 4]
        self.np = [0, 2 * p, 4 * p, 2 + 2 * p, 4]; self.dn = [0, p / 2, p, (1 + p) / 2, 1]
    def add(self, v):
        x = self.x
        if len(x) < 5:
            x.append(v); x.sort(); return
        if v < x[0]: x[0] = v; k = 0
        elif v >= x[4]: x[4] = v; k = 3
        else: k = next(i for i in range(4) if x[i] <= v < x[i + 1])
        for i in range(k + 1, 5): self.n[i] += 1
        for i in range(5): self.np[i] += self.dn[i]
        for i in (1, 2, 3):
            d = self.np[i] - self.n[i]
            if (d >= 1 and self.n[i + 1] - self.n[i] > 1) or (d <= -1 and self.n[i - 1] - self.n[i] < -1):
                s = 1 if d > 0 else -1
                q = x[i] + s / (self.n[i + 1] - self.n[i - 1]) * (
                    (self.n[i] - self.n[i - 1] + s) * (x[i + 1] - x[i]) / (self.n[i + 1] - self.n[i]) +
                    (self.n[i + 1] - self.n[i] - s) * (x[i] - x[i - 1]) / (self.n[i] - self.n[i - 1]))
                if not x[i - 1] < q < x[i + 1]:       # parabolic out of bounds -> linear
                    q = x[i] + s * (x[i + s] - x[i]) / (self.n[i + s] - self.n[i])
                x[i] = q; self.n[i] += s
    def value(self):
        if len(self.x) < 5:
            import math
            return sorted(self.x)[min(len(self.x) - 1, int(math.ceil(self.p * len(self.x))) - 1)] if self.x else None
        return self.x[2]


async def bounded_pipeline(source, stages, maxsize=64):
    """source: async iterator; stages: list of async fn(item)->item or None (drop).
    One task per stage, bounded queues (backpressure), sentinel shutdown, errors propagate.
    Returns list of outputs in order."""
    import asyncio
    STOP = object(); qs = [asyncio.Queue(maxsize) for _ in range(len(stages) + 1)]
    async def feed():
        async for it in source: await qs[0].put(it)
        await qs[0].put(STOP)
    async def work(i, fn):
        while True:
            it = await qs[i].get()
            if it is STOP: await qs[i + 1].put(STOP); return
            r = await fn(it)
            if r is not None: await qs[i + 1].put(r)
    out = []
    async def sink():
        while True:
            it = await qs[-1].get()
            if it is STOP: return
            out.append(it)
    async with asyncio.TaskGroup() as tg:        # Python 3.11+: first error cancels all
        tg.create_task(feed()); [tg.create_task(work(i, f)) for i, f in enumerate(stages)]; tg.create_task(sink())
    return out


def kahan_sum_f32(x):
    """Compensated summation in float32 arithmetic."""
    import numpy as np
    s = np.float32(0); c = np.float32(0)
    for v in np.asarray(x, np.float32):
        y = v - c; t = np.float32(s + y); c = np.float32((t - s) - y); s = t
    return s


# ---- R77: topo sort with cycle report, 0/1 knapsack downlink, sliding median ----
def topo_order(deps):
    """deps: {node: [prerequisites]}. Kahn's algorithm with deterministic order.
    Raises ValueError naming one actual cycle path if not a DAG."""
    import heapq
    nodes = set(deps) | {p for v in deps.values() for p in v}
    indeg = {n: 0 for n in nodes}; out = {n: [] for n in nodes}
    for n, ps in deps.items():
        for p in ps: indeg[n] += 1; out[p].append(n)
    h = [n for n in nodes if indeg[n] == 0]; heapq.heapify(h); order = []
    while h:
        n = heapq.heappop(h); order.append(n)
        for m in out[n]:
            indeg[m] -= 1
            if indeg[m] == 0: heapq.heappush(h, m)
    if len(order) == len(nodes): return order
    left = {n for n in nodes if indeg[n] > 0}                   # walk prerequisites inside the leftover set
    n = min(left); seen = []
    while n not in seen:
        seen.append(n); n = next(p for p in deps.get(n, []) if p in left)
    cyc = seen[seen.index(n):] + [n]
    raise ValueError('cycle: ' + ' <- '.join(cyc))


def knapsack_downlink(items, budget):
    """items: [(name, bytes, value)]. Exact 0/1 knapsack DP over bytes (scale to KB first if large).
    Returns (value, chosen names)."""
    n = len(items); best = [0] * (budget + 1); keep = [[False] * (budget + 1) for _ in range(n)]
    for i, (_, w, v) in enumerate(items):
        for b in range(budget, w - 1, -1):
            if best[b - w] + v > best[b]: best[b] = best[b - w] + v; keep[i][b] = True
    b = budget; chosen = []
    for i in range(n - 1, -1, -1):
        if keep[i][b]: chosen.append(items[i][0]); b -= items[i][1]
    return best[budget], chosen[::-1]


def greedy_downlink(items, budget):
    used = val = 0; chosen = []
    for name, w, v in sorted(items, key=lambda x: -x[2] / x[1]):
        if used + w <= budget: used += w; val += v; chosen.append(name)
    return val, chosen


def sliding_median(x, w):
    """Running median over a trailing window of w samples, O(w) insert via bisect but tiny constants;
    out[i] for i >= w-1 (NaN before). Use for despiking/baselines in streams."""
    import bisect, math
    win = []; out = []
    for i, v in enumerate(x):
        bisect.insort(win, v)
        if i >= w: win.pop(bisect.bisect_left(win, x[i - w]))
        if i >= w - 1:
            m = len(win); out.append(win[m // 2] if m % 2 else 0.5 * (win[m // 2 - 1] + win[m // 2]))
        else: out.append(math.nan)
    return out
