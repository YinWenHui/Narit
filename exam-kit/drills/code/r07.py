"""Round 7 (stream B): HK plotting + anomaly detection, harder. Run: python r07.py"""
from _drill import drill, RESULTS, OUT
import numpy as np, matplotlib.pyplot as plt, os
import tmkit as tk
from scipy.stats import norm

@drill('R7.1', 'contextual anomaly: leakage current vs temperature')
def r71():
    rng = np.random.default_rng(7); n = 3 * 5400                     # 3 orbits of 90 min at 1 Hz
    t = np.arange(n); T = 15 + 10 * np.sin(2 * np.pi * t / 5400) + rng.normal(0, .2, n)
    I = 2.0 * np.exp((T - 20) / 7 * np.log(2)) * (1 + rng.normal(0, .02, n))   # nA, doubles every 7 C
    bad = (t > 12000) & (t < 12600); I[bad] *= 1.3                    # +30 % at the cold phase
    lim = (I > 6.0) | (I < 0.5)                                       # plain limits
    f, r, c = tk.context_residual_flags(I, T, n_train=5400, k=5, log=True)
    print(f'fit doubling T = {np.log(2)/c[1]:.2f} C; limits hit bad {lim[bad].mean():.0%}, '
          f'context hit bad {f[bad].mean():.0%}, FA outside {f[~bad].mean():.4%}')
    assert f[bad].mean() > .9 and lim[bad].mean() == 0 and f[~bad].mean() < 1e-3
    fig, ax = plt.subplots(3, 1, figsize=(10, 7), sharex=True)
    ax[0].plot(t/60, T, lw=.5); ax[0].set_ylabel('T [C]')
    ax[1].plot(t/60, I, lw=.5); ax[1].axhline(6, c='r', ls='--'); ax[1].set_ylabel('I_leak [nA]')
    ax[2].plot(t/60, r, lw=.5); ax[2].set_ylabel('log resid'); ax[2].set_xlabel('time [min]')
    for a in ax: a.axvspan(12000/60, 12600/60, color='orange', alpha=.3)
    ax[2].plot(t[f]/60, r[f], 'r.', ms=2); fig.tight_layout(); fig.savefig(os.path.join(OUT, 'r07_context.png'), dpi=110)

@drill('R7.2', 'SAA-aware rate anomaly (position baseline)')
def r72():
    rng = np.random.default_rng(72); P = 5400; n = 34 * P; t = np.arange(n)
    lat = 42 * np.sin(2 * np.pi * t / P); lon = ((t * 360 / P + t * 360 / 86400 * 15) % 360) - 180  # drifting ground track
    saa = np.exp(-(((lat + 25) / 12) ** 2 + ((lon + 50) / 35) ** 2))
    lam = 50 * (1 + .3 * np.abs(lat) / 42) + 3000 * saa; rate = rng.poisson(lam).astype(float)
    ev = (t > 33 * P + 1000) & (t < 33 * P + 1120); rate[ev] += 400   # real event away from SAA
    train = t < 32 * P  # 2 days so the drifting ground track covers every bin
    z_glob = (rate - np.median(rate[train])) / (1.4826 * np.median(np.abs(rate[train] - np.median(rate[train]))))
    g = z_glob > 5; f, z, src = tk.geo_baseline_flags(rate, lat, lon, train, k=5)
    f = tk.n_of_m(f, 3, 5)
    test = ~train; g = tk.n_of_m(g, 3, 5)
    print(f'test samples with own lat/lon baseline: {(src[test] == 2).mean():.1%}')
    print(f'global z: FA {g[test & ~ev].sum()} samples, event hit {g[ev].mean():.0%} | '
          f'geo baseline: FA {f[test & ~ev].sum()}, event hit {f[ev].mean():.0%}')
    assert f[ev].mean() > .8 and f[test & ~ev].sum() < g[test & ~ev].sum() / 20

@drill('R7.3', 'N-of-M persistence: false alarms/day vs detection delay')
def r73():
    k = 3.0; p = norm.sf(k); day = 86400
    for n, m in [(1, 1), (2, 3), (3, 5), (5, 5)]:
        pa = tk.n_of_m_fa_prob(p, n, m)
        rng = np.random.default_rng(n * 10 + m); x = rng.normal(size=day); x[50000:] += 2.0   # 2-sigma step at 50000
        al = tk.n_of_m(x > k, n, m); fa = al[:50000].sum() / 50000 * day
        # delay: first alarm-run after step (single sample hit prob at mean shift 2: P(z>1)=0.159)
        d = np.argmax(al[50000:])
        print(f'{n}-of-{m}: theory FA {pa*day:9.3g}/day, sim {fa:8.1f}/day, delay {d} s')
    print('rule: raise k for FA, add N-of-M for transients; a 2-sigma step needs CUSUM/EWMA, not k-sigma.')

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
