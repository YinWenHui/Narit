"""Round 27 (stream B): coding cycle 3, harder than R16. Quiet trigger ~1 ev/s, lunar orbit."""
from _drill import drill, RESULTS
import numpy as np
import onboard_kit as ok

@drill('R27.1', 'Flux mode: integer-only log-binned energy histogram (FPGA/MCU, no float)')
def r271():
    rng = np.random.default_rng(27); adc = rng.integers(1, 16384, 200000)              # 14-bit DSSD ADC
    b = ok.log_bin_int(adc, 3); nb = int(b.max()) + 1; h = np.bincount(b, minlength=nb)
    edges = ok.log_bin_edges(nb + 1, 3)
    inside = ((adc >= edges[b]) & (adc < edges[b + 1])).mean()
    print(f'{nb} bins for 14-bit ADC (vs 16384 linear), rel width 12.5 %, all ADC inside own bin edges: {inside:.0%}; '
          f'telemetry {nb * 2} B (16-bit counts) vs {16384 * 2} B linear')
    print('examples adc->bin:', {int(a): int(x) for a, x in zip([1, 7, 8, 9, 100, 1000, 16383], ok.log_bin_int([1, 7, 8, 9, 100, 1000, 16383]))})
    assert inside == 1.0 and nb <= 120

@drill('R27.2', 'event builder across 2 clock domains: 32-bit wrap, offset + 50 ppm drift')
def r272():
    rng = np.random.default_rng(272); n = 4000; t = np.cumsum(rng.exponential(1.0, n))   # 1 ev/s, ~67 min
    f = 40e6; ca = (np.round(t * f).astype(np.int64)) % 2**32                           # DSSD 40 MHz counter wraps every 107 s
    tb = t * (1 + 50e-6) + 3.217 + rng.normal(0, 50e-9, n)                              # BGO clock: offset, drift, jitter
    keep = rng.random(n) > .05; tb = np.sort(np.concatenate([tb[keep], rng.uniform(tb[0], tb[-1], 200)]))  # 5 % lost, 200 noise
    ta = ok.unwrap_counter(ca, 32) / f
    pairs, off, drift = ok.match_clock_domains(ta, tb, window=2e-6)
    true = keep.sum(); good = sum(abs(tb[j] - (t[i] * (1 + 50e-6) + 3.217)) < 1e-6 for i, j in pairs)
    print(f'wraps {np.sum(np.diff(ca) < 0)}; offset {off:.6f} s, drift {drift:.2f} ppm; matched {len(pairs)} of {true} true, correct {good}')
    assert abs(drift - 50) < 1 and good == len(pairs) and len(pairs) >= true - 5

@drill('R27.3', 'golden model vs fast trigger: bit-exact + accidental rate')
def r273():
    rng = np.random.default_rng(273); K = 40_000_000 // 10                  # 0.1 s of 25-ns clocks
    noise = lambda r: (rng.random(K) < r * 25e-9).astype(np.int8)           # per-layer singles rate r [Hz]
    top, bot, bgo = noise(2e5), noise(2e5), noise(2e5)                      # noisy (SEP-like) singles
    for k in rng.integers(0, K - 10, 400): top[k] = bot[k + 1] = bgo[k + 2] = 1   # real particles (scaled up)
    g = ok.trigger_golden(top, bot, bgo); f = ok.trigger_fast(top, bot, bgo)
    acc = 3 * (2e5) ** 3 * (4 * 25e-9) ** 2                                  # 3-fold accidental ~ 3 R^3 tau^2
    print(f'golden {len(g)} triggers, fast {len(f)}, identical {np.array_equal(g, f)}; '
          f'accidental 3-fold expected {acc*0.1:.1f} in 0.1 s at 200 kHz singles')
    assert np.array_equal(g, f)

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
