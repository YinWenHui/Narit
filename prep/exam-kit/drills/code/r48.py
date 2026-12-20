"""R48 telemetry plotting + anomaly cycle 5 (harder). Synthetic HK ‹U›."""
from _drill import *
import numpy as np
import matplotlib.pyplot as plt
from tmkit import rls_arx1, alarm_hysteresis, phase_weighted_mean

rng = np.random.default_rng(48)

@drill('R48.1', 'detector plate: thermal time constant 90 -> 130 s (contact degraded), online RLS')
def r1():
    dt = 10.0; N = int(30 * 86400 / dt); t = np.arange(N) * dt
    u = (rng.random(N // 30 + 1) < 0.5).repeat(30)[:N] * 5.0       # heater 0/5 W, 300 s blocks (excitation)
    tau = np.where(t < 20 * 86400, 90.0, 130.0); K = 2.0              # C/W
    T = np.zeros(N); T[0] = -10
    for k in range(1, N):
        a = np.exp(-dt / tau[k]); T[k] = a * T[k - 1] + (1 - a) * (-10 + K * u[k - 1])
    y = T + rng.normal(0, 0.02, N)
    A, tau_hat, gain = rls_arx1(y, u, lam=0.9995, dt=dt)
    d = lambda day: np.nanmedian(tau_hat[int(day * 86400 / dt):int((day + 1) * 86400 / dt)])
    first = t[np.argmax((t > 20 * 86400) & (tau_hat > 110))] / 86400
    print(f'tau day 10 {d(10):.1f} s, day 25 {d(25):.1f} s (true 90 / 130); gain day 25 {np.nanmedian(gain[-5000:]):.2f} C/W; '
          f'tau>110 s first at day {first:.2f}; temp limits never hit (range {y.min():.1f}..{y.max():.1f} C)')
    fig, ax = plt.subplots(figsize=(8, 3)); ax.plot(t / 86400, tau_hat, lw=0.5); ax.set_ylim(50, 180)
    ax.set_xlabel('day'); ax.set_ylabel('tau RLS [s]'); fig.tight_layout(); fig.savefig(f'{OUT}/r48_tau.png', dpi=80); plt.close(fig)
    assert abs(d(10) - 90) < 5 and abs(d(25) - 130) < 8 and first < 20.5
    return d(10), d(25)

@drill('R48.2', 'chattering HV-current alarm near limit: deadband + on-delay, alarms/hour')
def r2():
    N = 3600 * 6; x = 9.8 + 0.05 * np.sin(2 * np.pi * np.arange(N) / 7200) + rng.normal(0, 0.08, N)  # limit 10 uA
    x[4 * 3600:4 * 3600 + 600] += 0.6                                  # real 10-min excursion
    res = {}
    for name, kw in [('plain', {}), ('deadband 0.2', dict(deadband=0.2)),
                     ('deadband 0.2 + on-delay 10 s', dict(deadband=0.2, on_delay=10, off_delay=30))]:
        st, n = alarm_hysteresis(x, 10.0, **kw); res[name] = (n / 6, st[4 * 3600 + 60:4 * 3600 + 600].all())
        print(f'{name:30s} {n/6:7.1f} alarms/h; real excursion held {res[name][1]}')
    assert res['plain'][0] > 30 and res['deadband 0.2 + on-delay 10 s'][0] <= 1 and res['deadband 0.2 + on-delay 10 s'][1]
    return res

@drill('R48.3', 'orbit-average temperature with gaps only in Earth-occultation (cold side) -> biased')
def r3():
    P = 7200.0; t = np.arange(0, 14 * 86400, 16.0); ph = (t % P) / P
    x = 5 + 12 * np.cos(2 * np.pi * ph) + rng.normal(0, 0.3, len(t))   # true mean 5 C
    gap = (ph > 0.35) & (ph < 0.65) & (rng.random(len(t)) < 0.85)       # cold half mostly missing ‹U›
    x[gap] = np.nan
    pw, naive, cov = phase_weighted_mean(t, x, P)
    print(f'true mean 5.00 C; naive mean of samples {naive:.2f} C; phase-weighted {pw:.2f} C; min bin coverage {cov.min():.2f}')
    assert abs(pw - 5) < 0.1 and naive - 5 > 2
    return pw, naive
