"""R58 telemetry plotting + anomaly cycle 6 (harder). Synthetic ‹U›."""
from _drill import *
import numpy as np
from tmkit import ls_peaks, discord, phase_envelope, outside_fraction

rng = np.random.default_rng(58)

@drill('R58.1', 'periodic interference in count rate, 30 % gaps: Lomb-Scargle finds wheel coupling')
def r1():
    t = np.sort(rng.uniform(0, 6 * 3600, 15000))                            # irregular, then gaps
    keep = ~(((t % 7200) > 4000) & ((t % 7200) < 6200)); t = t[keep]       # occultation gaps each orbit
    f_wheel = 1 / 37.0                                                       # wheel speed 1620 rpm/ ... ‹U›: 27 mHz beat
    rate = rng.poisson(1.0 * 60 * (1 + 0.15 * np.sin(2 * np.pi * f_wheel * t)), len(t)) / 60
    peaks, fap = ls_peaks(t, rate, 1 / 7200 * 0.5, 0.1)
    print(f'samples {len(t)} (gappy); top peaks (mHz, power): {[(round(f*1e3, 2), round(p, 3)) for f, p in peaks]}; '
          f'best FAP {fap:.1e}; true {f_wheel*1e3:.2f} mHz')
    assert abs(peaks[0][0] - f_wheel) < 2e-4 and fap < 1e-6
    return peaks

@drill('R58.2', 'unseen-shape anomaly in HV current: matrix-profile discord (no threshold, no labels)')
def r2():
    t = np.arange(8000); x = np.sin(2 * np.pi * t / 200) + 0.1 * rng.normal(size=8000)   # regular ramp cycle
    x[5200:5260] = np.sin(2 * np.pi * np.arange(60) / 200 * 3) * 0.9 + 0.1 * rng.normal(size=60)  # wrong shape, same amplitude
    k, d, mp = discord(x, 100)
    limit_hits = (np.abs(x) > 1.4).sum()
    print(f'discord at {k} (injected 5200-5260), distance {d:.2f} vs median profile {np.median(mp[np.isfinite(mp)]):.2f}; '
          f'amplitude limit 1.4 hits {limit_hits}')
    assert 5100 <= k <= 5260 and limit_hits == 0
    return k

@drill('R58.3', 'fan chart of 30 reference orbits; new orbit flagged by fraction outside 1-99 % band')
def r3():
    ph = np.linspace(0, 1, 120, endpoint=False)
    ref = np.array([5 + 12 * np.cos(2 * np.pi * ph) + rng.normal(0, .4, 120) + rng.normal(0, .3) for _ in range(30)])
    env = phase_envelope(ref)
    normal = 5 + 12 * np.cos(2 * np.pi * ph) + rng.normal(0, .4, 120)
    late = 5 + 12 * np.cos(2 * np.pi * (ph - 0.03)) + rng.normal(0, .4, 120)   # eclipse 3.6 min late: phase shift
    fr = (outside_fraction(normal, env), outside_fraction(late, env))
    print(f'outside band: normal orbit {fr[0]:.2f}, phase-shifted orbit {fr[1]:.2f}; same min/max -> limits blind '
          f'(late range {late.min():.1f}..{late.max():.1f})')
    assert fr[0] < 0.1 and fr[1] > 0.3
    return fr
