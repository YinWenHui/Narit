"""R38 telemetry plotting + anomaly, cycle 4 (harder). Synthetic HK ‹U›."""
from _drill import *
import numpy as np
import matplotlib.pyplot as plt
from tmkit import stuck_flags, bitflip_flags, duty_per_window, trend_test, noise_ratio
from stream_kit import minmax_decimate

rng = np.random.default_rng(38)

@drill('R38.1', 'stuck thermistor + single-event bit flips in 12-bit HK')
def r1():
    N = 6 * 3600; t = np.arange(N)
    T = 2000 + 40 * np.sin(2 * np.pi * t / 7200)          # orbit thermal swing in ADC counts
    raw = np.round(T + rng.normal(0, 0.8, N)).astype(int)  # quantised, sigma 0.8 LSB
    raw[3 * 3600:3 * 3600 + 1200] = raw[3 * 3600]           # stuck 20 min
    flips = [(1000, 9), (9000, 6), (15000, 11)]
    for i, b in flips: raw[i] ^= (1 << b)
    tr = raw[:3600]
    p_same = np.mean(np.diff(tr) == 0)
    L = int(np.ceil(np.log(0.1 / 86400) / np.log(p_same)))   # < 0.1 false run / day
    naive = stuck_flags(raw[:3 * 3600], 5).sum()
    st = stuck_flags(raw, L)
    f, bit = bitflip_flags(raw)
    found = [(int(i), int(bit[i])) for i in np.where(f)[0]][:10]
    print(f'P(same) healthy {p_same:.2f}; min_run L={L}; naive L=5 flags {naive} healthy samples')
    print(f'stuck flagged {st.sum()} samples (true 1200), start {np.argmax(st)} s')
    print('bit flips found (idx, bit):', found)
    assert abs(st.sum() - 1200) <= 2 and naive > 0
    assert [(i, b) for i, b in found] == flips
    return L

@drill('R38.2', 'heater duty-cycle creep over 60 days: Theil-Sen + Mann-Kendall vs limit')
def r2():
    P = 2 * 3600; days = 60; N = days * 86400 // 10; t = np.arange(N) * 10.0
    phase = (t % P) / P
    duty_true = 0.40 + 0.06 * t / t[-1] + 0.02 * np.sin(2 * np.pi * t / (27.3 * 86400))
    on = (rng.random(N) < duty_true).astype(int)
    tm, d = duty_per_window(t, on, P)
    d[rng.choice(len(d), 8, replace=False)] = 0.95          # 8 safe-mode orbits (heaters forced on)
    r_ts = trend_test(d, tm / 86400)
    ols = np.polyfit(tm / 86400, d, 1)[0]
    lim = (d[d < 0.9] > 0.6).sum()
    # 27.3-day term over 2.2 cycles biases the plain slope -> robust fit with seasonal terms
    from sklearn.linear_model import HuberRegressor
    td = tm / 86400; w = 2 * np.pi * td / 27.3
    hub = HuberRegressor().fit(np.c_[td, np.sin(w), np.cos(w)], d)
    hs = hub.coef_[0]
    print(f'orbits {len(d)}; Theil-Sen {r_ts["slope"]*30*100:.2f} %/30d [{r_ts["lo"]*30*100:.2f},{r_ts["hi"]*30*100:.2f}] '
          f'(true 3.00); OLS {ols*30*100:.2f} %/30d; MK tau {r_ts["tau"]:.2f} p {r_ts["p"]:.1e}; limit 0.6 hits {lim}')
    print(f'Huber + 27.3 d sin/cos: {hs*30*100:.2f} %/30d (true 3.00)')
    fig, ax = plt.subplots(figsize=(8, 3)); ax.plot(tm / 86400, d, '.', ms=2)
    ax.plot(tm / 86400, r_ts['slope'] * tm / 86400 + np.median(d - r_ts['slope'] * tm / 86400), 'r')
    ax.set_xlabel('day'); ax.set_ylabel('heater duty per orbit'); fig.tight_layout()
    fig.savefig(f'{OUT}/r38_duty.png', dpi=80); plt.close(fig)
    assert abs(hs * 30 - 0.03) < 0.003 and r_ts['p'] < 1e-6 and lim == 0
    return r_ts

@drill('R38.3', 'noise doubles on bias-voltage channel: mean-decimated plot hides, min-max shows')
def r3():
    N = 4 * 86400; t = np.arange(N, dtype=float)
    x = 100 + rng.normal(0, 0.05, N); x[2 * 86400:] += rng.normal(0, 0.087, N - 2 * 86400)  # sigma 0.05 -> 0.10
    nr = noise_ratio(x, 600, 86400)
    first = int(np.argmax(nr > 1.5))
    m = x[:N // 600 * 600].reshape(-1, 600).mean(1)
    tt, xx = minmax_decimate(t, x, 1000)
    half = len(m) // 2
    mean_ratio = m[half:].std() / m[:half].std()
    xx = np.asarray(xx); hx = len(xx) // 2
    mm_ratio = np.ptp(xx[hx:]) / np.ptp(xx[:hx])
    print(f'noise ratio > 1.5 first at {first/3600:.2f} h (true 48.00 h); mean-decimated std ratio {mean_ratio:.2f} '
          f'(sigma/sqrt(600) -> looks tiny, {m[:half].std()*1000:.1f} mV); min-max range ratio {mm_ratio:.2f}')
    pp_mean, pp_mm = np.ptp(m), np.ptp(xx)
    print(f'peak-to-peak on screen: mean-decimated {pp_mean*1000:.0f} mV vs min-max {pp_mm*1000:.0f} mV')
    assert abs(first - 2 * 86400) < 600 and mm_ratio > 1.6 and pp_mean < 0.1 * pp_mm
    return first
