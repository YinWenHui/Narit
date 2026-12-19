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
