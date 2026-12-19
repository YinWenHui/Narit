"""Round 18 (stream B): HK plotting + anomaly rotation 2, harder than R7. Quiet trigger ~1 ev/s (lunar orbit, no SAA)."""
from _drill import drill, RESULTS, OUT
import numpy as np, os, matplotlib.pyplot as plt
import tmkit as tk
from scipy.stats import norm

@drill('R18.1', 'low-count rate drop at 1 ev/s: Gaussian z vs Poisson CUSUM')
def r181():
    rng = np.random.default_rng(18); T = 6 * 3600; lam = np.full(T, 1.0); lam[3 * 3600:] = 0.7   # 30 % trigger loss
    n = rng.poisson(lam); t0 = 3 * 3600
    # naive: 10-s bins, z < -3 with Gaussian sd
    b = n[: T // 10 * 10].reshape(-1, 10).sum(1); z = (b - 10) / np.sqrt(10)
    first_z = np.argmax(z < -3) * 10; fa_z = (z[: t0 // 10] < -3).sum()
    # Poisson CUSUM, h chosen for ~1 false alarm / 30 days (ARL0 ~ e^h scale; tuned by sim below)
    for h in (8, 12, 15):
        f, S = tk.poisson_cusum(n, 1.0, 0.7, h=h); fq, _ = tk.poisson_cusum(rng.poisson(1.0, 30 * 86400), 1.0, 0.7, h=h)
        print(f'CUSUM h={h}: delay {(f - t0) / 60:6.1f} min, first false alarm in 30 quiet days at '
              f'{"none" if fq < 0 else f"{fq/86400:.1f} d"}')
    print(f'Gaussian z 10-s bins: first alarm at {first_z/3600:.2f} h (before change: {fa_z} false alarms in 3 h); '
          f'P(N<=0 | 10) exact {np.exp(-10):.1e} vs normal {norm.cdf(-10/np.sqrt(10)):.1e}')
    f, S = tk.poisson_cusum(n, 1.0, 0.7, h=15)
    fig, ax = plt.subplots(2, 1, figsize=(10, 5), sharex=True)
    ax[0].plot(np.arange(len(b)) * 10 / 3600, b / 10, lw=.5); ax[0].set_ylabel('rate [1/s], 10-s bins')
    ax[1].plot(np.arange(T) / 3600, S); ax[1].axhline(15, c='r', ls='--'); ax[1].set_ylabel('Poisson CUSUM')
    for a in ax: a.axvline(3, c='orange')
    ax[1].set_xlabel('time [h]'); fig.tight_layout(); fig.savefig(os.path.join(OUT, 'r18_cusum.png'), dpi=100)
    assert 0 < f - t0 < 1800

@drill('R18.2', '16 SiPM bias currents: slow single-channel drift under common-mode temperature swing')
def r182():
    rng = np.random.default_rng(182); T = 10 * 1440; t = np.arange(T)                      # 10 days, 1/min
    temp = 10 * np.sin(2 * np.pi * t / (1440 * 14.75)) + 2 * np.sin(2 * np.pi * t / 120)   # lunar day + orbit
    base = rng.uniform(0.8, 1.2, 16)
    X = base * np.exp(0.06 * temp)[:, None] * (1 + rng.normal(0, .005, (T, 16)))
    drift = np.clip((t - 4 * 1440) / 1440, 0, None) * 0.01; X[:, 5] *= 1 + drift            # ch5 +1 %/day from day 4
    zabs = (X[:, 5] - X[:1440, 5].mean()) / X[:1440, 5].std()
    f, z = tk.peer_ratio_flags(X, n_train=1440, k=6, w=30)
    first = np.argmax(f[:, 5]); other = f[:, [i for i in range(16) if i != 5]].sum()
    print(f'absolute z on ch5 ranges {zabs.min():.1f}..{zabs.max():.1f} (temperature dominates); '
          f'peer-ratio: ch5 flagged after {(first - 4 * 1440) / 1440:.2f} d of drift (= {drift[first]*100:.2f} %), other ch flags {other}')
    assert first > 4 * 1440 and drift[first] < 0.02 and other == 0

@drill('R18.3', 'rate jump: real solar event (all layers) vs one noisy layer')
def r183():
    rng = np.random.default_rng(183); frac = np.array([.2, .2, .1, .1, .1, .2, .1])           # quiet share per layer (assumed)
    sep = rng.poisson(600 * frac); noisy = rng.poisson(60 * frac); noisy[2] += 540              # both: ~600 counts / window
    for name, c in (('SEP', sep), ('noisy L3', noisy)):
        x2, p, L = tk.layer_consistency(c, frac); print(f'{name}: counts {c.tolist()} chi2 {x2:.1f} p={p:.2g} max pull layer L{L+1}')
    assert tk.layer_consistency(sep, frac)[1] > 1e-3 and tk.layer_consistency(noisy, frac)[1] < 1e-10

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
