"""R68 telemetry cycle 7 (harder): plotting 8.6 M points without losing a spike, slow trend confounded with beta angle, sensor-pair divergence inside limits."""
from _drill import *
import time, numpy as np
from tmkit import lttb, trend_with_covariates, pair_break_ewma
from stream_kit import minmax_decimate, minmax_decimate_np

rng = np.random.default_rng(68)

@drill('R68.1', '100 days of 1 Hz rate (8.6 M pts) -> 2000-pt plot: stride vs min-max vs LTTB keep the 1-s HV glitch?')
def r1():
    N = 100 * 86400; t = np.arange(N, dtype=float); y = 1.0 + 0.2 * np.sin(2 * np.pi * t / 7200) + rng.normal(0, 0.05, N)
    g = 4_321_987; y[g] = 9.0                                    # single-sample glitch
    res = {}
    for name, f in (('stride', lambda: np.arange(0, N, N // 2000)), ('min-max py', lambda: minmax_decimate(t, y, 2000)), ('min-max np', lambda: minmax_decimate_np(t, y, 2000)),
                    ('LTTB', lambda: lttb(t, y, 2000))):
        t0 = time.perf_counter(); r = f(); dt = time.perf_counter() - t0
        if isinstance(r, tuple): kept = bool(np.any(np.asarray(r[1]) == 9.0))
        else: kept = g in set(r.tolist())
        res[name] = kept; print(f'{name:10s}: {dt*1e3:6.0f} ms, glitch kept {kept}')
    print('rule: stride hides spikes; min-max per pixel column guarantees the envelope; LTTB keeps shape+spike (1 pt/bucket, can drop the opposite extreme); vectorise or it costs ~1 s/plot; server-side decimate, raw on zoom')
    assert not res['stride'] and res['min-max py'] and res['min-max np'] and res['LTTB']

@drill('R68.2', 'detector plate temperature: is there a slow degradation, or only the beta-angle season?')
def r2():
    d = np.arange(0, 365, 0.25); beta = 70 * np.sin(2 * np.pi * d / 173 + 0.6)       # beta-angle cycle (~173 d for lunar orbit, assumed)
    ecl = np.clip(1 - np.abs(beta) / 50, 0, 1)                                         # eclipse fraction proxy
    true_slope = 0.004                                                                # 0.004 C/day = 1.5 C/year (coating degradation)
    ar = np.zeros(len(d)); e = rng.normal(0, 0.3, len(d))
    for i in range(1, len(d)): ar[i] = 0.8 * ar[i - 1] + e[i]
    y = -15 + true_slope * d + 0.04 * np.abs(beta) - 3 * ecl + ar
    obs = d < 240                                                                     # only 240 days so far (partial cycle)
    s, se, naive = trend_with_covariates(d[obs], y[obs], [np.abs(beta[obs]), ecl[obs]])
    print(f'naive slope {naive*365:+.2f} C/yr (confounded), with |beta| + eclipse covariates {s*365:+.2f} ± {se*365:.2f} C/yr (true {true_slope*365:+.2f})')
    print('caution: residual AR(1) inflates sigma; partial beta cycle -> naive slope biased; need >= 1 full cycle before calling it')
    assert abs(s - true_slope) < 3 * se and abs(naive - true_slope) > abs(s - true_slope)

@drill('R68.3', 'two thermistors on the same BGO plate: one drifts 0.5 C over 10 days, both inside limits')
def r3():
    n = 30 * 1440; t = np.arange(n); base = -10 + 2 * np.sin(2 * np.pi * t / 118) + 0.5 * np.sin(2 * np.pi * t / 1440 / 7)
    a = base + rng.normal(0, 0.05, n); b = 0.98 * base + 0.3 + rng.normal(0, 0.05, n)
    start = 15 * 1440; b[start:] += np.minimum((t[start:] - start) / (10 * 1440), 1) * 0.5
    z, alarm = pair_break_ewma(a, b, n_train=7 * 1440)
    lim_ok = (b.min() > -14) and (b.max() < -5)
    print(f'limits [-14, -5] C never violated: {lim_ok}; EWMA pair-residual alarm at +{(alarm - start)/60:.1f} h after drift start (drift then {min((alarm-start)/(10*1440),1)*0.5*1e3:.0f} mC)')
    print('next: which sensor? use a 3rd sensor / thermal model as tie-breaker (2 sensors only say they disagree)')
    assert lim_ok and alarm is not None and start < alarm < start + 2 * 1440
