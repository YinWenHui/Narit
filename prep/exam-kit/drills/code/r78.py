"""R78 telemetry cycle 8 (harder): Bayesian blocks on 1 ev/s event times, CUSUM threshold for a 30-day false-alarm ARL, lead-lag root cause."""
from _drill import *
import time, numpy as np
from tmkit import bayesian_blocks_events, cusum_arl, lead_lag

rng = np.random.default_rng(78)

@drill('R78.1', 'quiet 1 ev/s + 3-min x2 step + 10-s x10 burst: fixed bins vs Bayesian blocks (adaptive) light curve')
def r1():
    def pois_proc(rate, a, b): n = rng.poisson(rate * (b - a)); return rng.uniform(a, b, n)
    t = np.sort(np.r_[pois_proc(1, 0, 1800), pois_proc(1, 600, 780), pois_proc(9, 1200, 1210)])
    t0 = time.perf_counter(); e = bayesian_blocks_events(t, p0=0.01); dt = time.perf_counter() - t0
    rates = np.histogram(t, e)[0] / np.diff(e)
    print(f'{len(t)} events -> {len(e)-1} blocks in {dt:.1f} s: ' + ', '.join(f'[{a:.0f},{b:.0f}) {r:.1f}/s' for a, b, r in zip(e[:-1], e[1:], rates)))
    for w in (1, 60):
        h = np.histogram(t, np.arange(0, 1801, w))[0] / w; print(f'fixed {w:2d}-s bins: max {h.max():.1f}/s, relative noise at 1 ev/s {1/np.sqrt(w):.0%}')
    try:
        from astropy.stats import bayesian_blocks; ea = bayesian_blocks(t, fitness='events', p0=0.01); print(f'astropy: {len(ea)-1} blocks (cross-check)')
    except ImportError: ea = None
    near = lambda x: np.min(np.abs(e - x))
    print('1-s bins: burst visible but step buried in noise; 60-s bins: step clear, burst smeared to x1.15 -> adaptive blocks get both')
    assert near(600) < 20 and near(780) < 20 and near(1200) < 3 and near(1210) < 3 and (ea is None or abs(len(ea) - len(e)) <= 1)

@drill('R78.2', 'design CUSUM on 1-min standardised HK: ARL0 >= 30 days, detect a 1-sigma shift fast; is k/h from tables right?')
def r2():
    k = 0.5; target = 30 * 1440
    for h in (4.0, 5.0, 6.0, 7.0):
        sieg = cusum_arl(k, h, 0.0, n_runs=1)[1]; print(f'h={h}: ARL0 Siegmund {sieg:8.0f} min ({sieg/1440:5.1f} d)')
    h = 4.0
    while cusum_arl(k, h, 0.0, n_runs=1)[1] < target: h += 0.1      # solve Siegmund for ARL0 = 30 d (table h=4/5 is only hours here)
    h = round(h, 1)
    arl0, s0 = cusum_arl(k, h, 0.0, n_runs=200, max_n=400000)
    arl1, _ = cusum_arl(k, h, 1.0, n_runs=400)
    print(f'h={h}: ARL0 MC {arl0:.0f} min ({arl0/1440:.1f} d), delay at 1 sigma {arl1:.1f} min; Shewhart 4-sigma limit (ARL0 22 d) needs ~{1/ (1 - 0.5*(1+__import__("math").erf((4.0-1)/2**0.5))):.0f} min')
    print('caveat: 1-min HK is autocorrelated -> real ARL0 much shorter; prewhiten (AR residuals) or batch-mean first')
    assert arl0 > target * 0.6 and arl1 < 30

@drill('R78.3', 'heater-control fault: power, plate temp, detector noise all alarm within minutes; lead-lag says which was first')
def r3():
    n = 3000; f = np.zeros(n); f[1500:] = 1.0
    power = 2 + 0.5 * f + rng.normal(0, 0.03, n)                                  # heater stuck on (+0.5 W)
    temp = np.zeros(n)
    for i in range(1, n): temp[i] = temp[i-1] + 0.02 * (8 * (power[i-1] - 2) - temp[i-1]) + rng.normal(0, 0.02)   # tau 50 min
    noise = 3 + 0.08 * np.r_[np.zeros(20), temp[:-20]] + rng.normal(0, 0.01, n)   # leakage follows temp after 20 min
    rand = rng.normal(0, 1, n).cumsum() * 0.01
    for (a, an), (b, bn) in (((power, 'power'), (temp, 'temp')), ((temp, 'temp'), (noise, 'noise')), ((power, 'power'), (noise, 'noise'))):
        L, r = lead_lag(a, b, 60); print(f'{an:5s} -> {bn:5s}: lag {L:+3d} min (r {r:.2f})')
    print('power->noise direct pair gives a WRONG sign (r 0.06, indirect + low-pass): trust only strong pairs, chain them, or compare per-channel change-point onsets')
    assert lead_lag(power, temp, 60)[0] >= 0 and lead_lag(temp, noise, 60)[0] > 10
