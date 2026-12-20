"""B6 coding tasks (Python 3.8+, stdlib only except T10/T11 numpy). Each task: docstring = the exam-style question.
Run tests: pytest -q test_tasks.py     Demo: python tasks.py
The domain-specific kit (CCSDS/CRC/peak fit/anomaly) is in exam-kit/code; these are the classic coding-test patterns."""
from collections import deque, Counter
import heapq, bisect, re, json, threading, queue, math


# T01 sliding window ------------------------------------------------------------------
def moving_average(x, w):
    """Moving average of window w in O(n) (running sum). Returns len(x)-w+1 values."""
    if w <= 0 or w > len(x): raise ValueError("bad window")
    s = sum(x[:w]); out = [s / w]
    for i in range(w, len(x)): s += x[i] - x[i - w]; out.append(s / w)
    return out


def sliding_max(x, w):
    """Max of every window of size w in O(n) with a monotonic deque."""
    dq, out = deque(), []
    for i, v in enumerate(x):
        while dq and x[dq[-1]] <= v: dq.pop()
        dq.append(i)
        if dq[0] <= i - w: dq.popleft()
        if i >= w - 1: out.append(x[dq[0]])
    return out


# T02 merge sorted streams -----------------------------------------------------------
def merge_streams(*streams):
    """Merge k time-sorted event lists [(t, payload), ...] into one sorted list. O(N log k)."""
    return list(heapq.merge(*streams, key=lambda e: e[0]))


# T03 missing sequence numbers with wrap-around ---------------------------------------
def missing_seq(seqs, modulo=16384):
    """CCSDS 14-bit sequence counter wraps at 16384. Return the missing counts in receive order."""
    miss = []
    for a, b in zip(seqs, seqs[1:]):
        gap = (b - a - 1) % modulo
        miss += [(a + k) % modulo for k in range(1, gap + 1)]
    return miss


# T04 bit fields ------------------------------------------------------------------------
def get_bits(value, msb_offset, length, width=16):
    """Extract `length` bits starting at `msb_offset` counted from the MSB of a `width`-bit word."""
    shift = width - msb_offset - length
    return (value >> shift) & ((1 << length) - 1)


def set_bits(value, msb_offset, length, field, width=16):
    shift = width - msb_offset - length; mask = ((1 << length) - 1) << shift
    return (value & ~mask) | ((field << shift) & mask)


# T05 binary search ---------------------------------------------------------------------
def first_at_or_after(times, t):
    """Index of first timestamp >= t in a sorted list (len(times) if none). O(log n)."""
    lo, hi = 0, len(times)
    while lo < hi:
        mid = (lo + hi) // 2
        if times[mid] < t: lo = mid + 1
        else: hi = mid
    return lo


def count_in_range(times, t0, t1):
    """Number of events with t0 <= t < t1 (two bisects)."""
    return bisect.bisect_left(times, t1) - bisect.bisect_left(times, t0)


# T06 ring buffer -----------------------------------------------------------------------
class RingBuffer:
    """Fixed-size buffer (onboard style, no reallocation): push overwrites oldest; mean of contents."""
    def __init__(self, n): self.buf = [0.0] * n; self.n = n; self.i = 0; self.full = False
    def push(self, v):
        self.buf[self.i] = v; self.i = (self.i + 1) % self.n; self.full |= self.i == 0
    def items(self):
        return self.buf[self.i:] + self.buf[:self.i] if self.full else self.buf[:self.i]
    def mean(self): it = self.items(); return sum(it) / len(it) if it else float("nan")


# T07 run-length encoding --------------------------------------------------------------
def rle_encode(seq):
    """[5,5,5,0,0,7] -> [(5,3),(0,2),(7,1)] (zero-suppression-like compression)."""
    out = []
    for v in seq:
        if out and out[-1][0] == v: out[-1][1] += 1
        else: out.append([v, 1])
    return [tuple(p) for p in out]


def rle_decode(pairs): return [v for v, n in pairs for _ in range(n)]


# T08 1-D Kalman filter -----------------------------------------------------------------
def kalman_1d(z, q=1e-3, r=0.25, x0=None, p0=1.0):
    """Constant-level Kalman filter. q = process noise var, r = measurement noise var."""
    x = z[0] if x0 is None else x0; p = p0; out = []
    for zk in z:
        p += q                       # predict
        k = p / (p + r)              # gain
        x += k * (zk - x); p *= (1 - k)   # update
        out.append(x)
    return out


# T09 resample to a uniform grid --------------------------------------------------------
def interp_uniform(t, y, dt):
    """Linear interpolation of irregular samples (t sorted) onto t0, t0+dt, ..."""
    out_t, out_y, j = [], [], 0; tt = t[0]
    while tt <= t[-1] + 1e-12:
        while j < len(t) - 2 and t[j + 1] < tt: j += 1
        a = (tt - t[j]) / (t[j + 1] - t[j]); out_t.append(tt); out_y.append(y[j] + a * (y[j + 1] - y[j])); tt += dt
    return out_t, out_y


# T10 histogram + peak ------------------------------------------------------------------
def histogram_peak(values, bins=100):
    """Histogram, then the peak bin centre and FWHM by linear interpolation at half maximum (numpy)."""
    import numpy as np
    h, e = np.histogram(values, bins); c = (e[:-1] + e[1:]) / 2; k = int(h.argmax()); half = h[k] / 2
    l = k
    while l > 0 and h[l] > half: l -= 1
    r = k
    while r < len(h) - 1 and h[r] > half: r += 1
    xl = c[l] + (half - h[l]) * (c[l + 1] - c[l]) / (h[l + 1] - h[l])
    xr = c[r - 1] + (h[r - 1] - half) * (c[r] - c[r - 1]) / (h[r - 1] - h[r])
    return float(c[k]), float(xr - xl)


# T11 threshold crossing with hysteresis -----------------------------------------------
def hysteresis_events(x, on, off):
    """Schmitt trigger: alarm ON when x > on, OFF when x < off (off < on). Returns [(start, end)] index pairs."""
    ev, start = [], None
    for i, v in enumerate(x):
        if start is None and v > on: start = i
        elif start is not None and v < off: ev.append((start, i - 1)); start = None
    if start is not None: ev.append((start, len(x) - 1))
    return ev


# T12 merge intervals -------------------------------------------------------------------
def merge_intervals(iv):
    """Merge overlapping [start, end] windows (e.g. ground-station passes, eclipses)."""
    out = []
    for s, e in sorted(iv):
        if out and s <= out[-1][1]: out[-1][1] = max(out[-1][1], e)
        else: out.append([s, e])
    return [tuple(x) for x in out]


def total_overlap(a, b):
    """Total time two sorted, non-overlapping interval lists overlap (two pointers)."""
    i = j = 0; tot = 0
    while i < len(a) and j < len(b):
        lo, hi = max(a[i][0], b[j][0]), min(a[i][1], b[j][1]); tot += max(0, hi - lo)
        if a[i][1] < b[j][1]: i += 1
        else: j += 1
    return tot


# T13 top-k ----------------------------------------------------------------------------
def top_k_strips(hits, k=3):
    """hits = [(x, y), ...] -> k most frequent strips (ties by strip id)."""
    return sorted(Counter(hits).items(), key=lambda kv: (-kv[1], kv[0]))[:k]


# T14 log parsing -----------------------------------------------------------------------
LOG_RE = re.compile(r"^(?P<ts>\S+)\s+\[(?P<lvl>[A-Z]+)\]\s+(?P<src>[\w.-]+):\s*(?P<msg>.*)$")


def parse_log(text):
    """Count log levels and collect ERROR messages per source; malformed lines counted separately."""
    lv = Counter(); errors = {}; bad = 0
    for line in text.strip().splitlines():
        m = LOG_RE.match(line.strip())
        if not m: bad += 1; continue
        lv[m["lvl"]] += 1
        if m["lvl"] == "ERROR": errors.setdefault(m["src"], []).append(m["msg"])
    return dict(lv), errors, bad


# T15 checksums -------------------------------------------------------------------------
def xor_checksum(data: bytes):
    c = 0
    for b in data: c ^= b
    return c


def fletcher16(data: bytes):
    s1 = s2 = 0
    for b in data: s1 = (s1 + b) % 255; s2 = (s2 + s1) % 255
    return (s2 << 8) | s1


def hamming74_encode(d):
    """4 data bits [d1,d2,d3,d4] -> 7-bit codeword [p1,p2,d1,p3,d2,d3,d4] (corrects 1 bit flip, e.g. SEU)."""
    d1, d2, d3, d4 = d
    return [d1 ^ d2 ^ d4, d1 ^ d3 ^ d4, d1, d2 ^ d3 ^ d4, d2, d3, d4]


def hamming74_decode(c):
    c = list(c); s = (c[0] ^ c[2] ^ c[4] ^ c[6]) | ((c[1] ^ c[2] ^ c[5] ^ c[6]) << 1) | ((c[3] ^ c[4] ^ c[5] ^ c[6]) << 2)
    if s: c[s - 1] ^= 1
    return [c[2], c[4], c[5], c[6]], s


# T16 config validation -----------------------------------------------------------------
SCHEMA = {"channel": str, "lo": (int, float), "hi": (int, float), "unit": str}


def validate_limits(json_text):
    """Validate a JSON list of channel limits; return (valid_items, errors)."""
    try: items = json.loads(json_text)
    except json.JSONDecodeError as e: return [], [f"invalid JSON: {e.msg} at line {e.lineno}"]
    ok, err = [], []
    for i, it in enumerate(items if isinstance(items, list) else []):
        e = [f"#{i}: {k} missing/wrong type" for k, t in SCHEMA.items() if not isinstance(it.get(k), t)]
        if not e and it["lo"] >= it["hi"]: e.append(f"#{i}: lo >= hi")
        (err.extend(e) if e else ok.append(it))
    if not isinstance(items, list): err.append("top level must be a list")
    return ok, err


# T17 producer / consumer ---------------------------------------------------------------
def pipeline_threads(packets, n_workers=3):
    """Decode packets in parallel worker threads via a queue; results keep input order."""
    q, res, lock = queue.Queue(), {}, threading.Lock()
    def worker():
        while True:
            item = q.get()
            if item is None: q.task_done(); break
            i, p = item; v = sum(p) % 256          # stand-in for decode work
            with lock: res[i] = v
            q.task_done()
    th = [threading.Thread(target=worker) for _ in range(n_workers)]
    for t in th: t.start()
    for i, p in enumerate(packets): q.put((i, p))
    for _ in th: q.put(None)
    q.join(); [t.join() for t in th]
    return [res[i] for i in range(len(packets))]


# T18 small numerics --------------------------------------------------------------------
def linear_fit(x, y):
    """Least squares y = a*x + b without numpy; returns a, b, r^2 (calibration line)."""
    n = len(x); mx, my = sum(x) / n, sum(y) / n
    sxx = sum((xi - mx) ** 2 for xi in x); sxy = sum((xi - mx) * (yi - my) for xi, yi in zip(x, y))
    a = sxy / sxx; b = my - a * mx
    ss_res = sum((yi - a * xi - b) ** 2 for xi, yi in zip(x, y)); ss_tot = sum((yi - my) ** 2 for yi in y)
    return a, b, 1 - ss_res / ss_tot if ss_tot else 1.0


def welford():
    """Streaming mean/variance (onboard: O(1) memory). Usage: upd = welford(); upd(x) -> (n, mean, var)."""
    st = [0, 0.0, 0.0]
    def upd(x):
        st[0] += 1; d = x - st[1]; st[1] += d / st[0]; st[2] += d * (x - st[1])
        return st[0], st[1], st[2] / (st[0] - 1) if st[0] > 1 else 0.0
    return upd


def haversine_km(lat1, lon1, lat2, lon2, R=1737.4):
    """Great-circle distance; default R = Moon mean radius km (Earth: 6371.0)."""
    p1, p2 = math.radians(lat1), math.radians(lat2); dp = p2 - p1; dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


if __name__ == "__main__":
    print("T01", moving_average([1, 2, 3, 4, 5], 3), sliding_max([1, 3, 2, 5, 4], 2))
    print("T03", missing_seq([16381, 16382, 0, 1, 4]))
    print("T04 APID of 0x0101 ->", get_bits(0x0101, 5, 11))
    print("T07", rle_encode([5, 5, 5, 0, 0, 7]))
    print("T11", hysteresis_events([0, 5, 9, 8, 6, 4, 2, 9, 9], on=7, off=3))
    print("T12", merge_intervals([(1, 3), (2, 6), (8, 10), (9, 12)]))
    print("T15 Hamming fix:", hamming74_decode([b ^ (i == 4) for i, b in enumerate(hamming74_encode([1, 0, 1, 1]))]))
    print("T18", linear_fit([2055, 2186], [5.157, 5.486]))
