"""Round 39 (stream B): detector signals cycle 4, harder than R29. Quiet trigger ~1 ev/s."""
from _drill import drill, RESULTS
import numpy as np
import pulse_kit as pk

@drill('R39.1', 'unfold GCR proton spectrum from BGO deposit (punch-through response)')
def r391():
    rng = np.random.default_rng(39); eb = np.geomspace(25, 400, 13); ec = np.sqrt(eb[1:] * eb[:-1]); n = len(ec)
    true = 2e5 * ec ** -2.7 * np.diff(eb)                          # falling spectrum (flat prior is NOT the truth)
    true = true / true.sum() * 60000                                  # ~1 ev/s quiet -> 60k protons in ~17 h (assumed)
    R1 = np.zeros((n, n)); R2 = np.zeros((2 * n, n))                 # 1-D: BGO deposit only; 2-D: + bottom DSSD hit (punch-through)
    for i, e in enumerate(ec):
        dep = e if e < 100 else 100 * (e / 100) ** -0.3 + 15          # punch-through: deposit FALLS with energy (toy)
        s = rng.normal(dep, 0.08 * dep, 20000); h, _ = np.histogram(s, eb); R1[:, i] = h / 20000 * 0.9
        thru = e >= 100; R2[(n if thru else 0):(2 * n if thru else n), i] = R1[:, i]
    rel = lambda u: np.sqrt(np.mean(((u - true) / true) ** 2))
    for name, R in (('BGO deposit only', R1), ('deposit + bottom-layer hit', R2)):
        meas = rng.poisson(R @ true); naive = np.linalg.lstsq(R, meas, rcond=None)[0]
        res = {k: pk.unfold_bayes(meas, R, iters=k) for k in (1, 4, 20, 200)}
        print(f'{name}: rank {np.linalg.matrix_rank(R)}/{n}, naive rms rel err {rel(naive):.2f}; Bayes ' +
              ', '.join(f'{k} it {rel(u):.3f}' for k, u in res.items()))
    assert min(rel(u) for u in res.values()) < 0.1

@drill('R39.2', 'dE/dx from 4 DSSD layers: truncated mean vs plain mean (Landau tails), p vs He')
def r392():
    from scipy.stats import moyal
    rng = np.random.default_rng(392); N = 20000
    def dedx(mpv, n): return moyal.rvs(loc=mpv, scale=0.08 * mpv, size=(n, 4), random_state=rng)
    p, a = dedx(1.0, N), dedx(4.0 * 0.62, N)                          # He at higher momentum: ~2.5x MIP (toy)
    for name, f in (('mean', lambda x: x.mean(1)), ('truncated (drop max)', lambda x: pk.truncated_mean(x, 1)), ('median', lambda x: np.median(x, 1))):
        sp = pk.separation_power(f(p), f(a)); print(f'  {name:22s}: p {f(p).mean():.3f}±{f(p).std():.3f}, He {f(a).mean():.3f}±{f(a).std():.3f}, separation {sp:.1f} sigma')
    assert pk.separation_power(pk.truncated_mean(p), pk.truncated_mean(a)) > pk.separation_power(p.mean(1), a.mean(1))

@drill('R39.3', 'SiPM/BGO timing: leading edge walk vs constant fraction')
def r393():
    rng = np.random.default_rng(393); t = np.arange(0, 400, 1.0)       # 1 ns samples
    def pulse(A, t0): x = np.where(t > t0, A * (np.exp(-(t - t0) / 300) - np.exp(-(t - t0) / 8)), 0); return x + rng.normal(0, 0.004, len(t))
    amps = rng.uniform(0.1, 1.0, 2000); t0s = 100 + rng.normal(0, 0.0, 2000)
    le = np.array([pk.leading_edge_time(pulse(A, 100), 0.05) for A in amps]) - 100
    cf = np.array([pk.cfd_time(pulse(A, 100), 0.3) for A in amps]) - 100
    walk_le = np.polyfit(amps, le, 1)[0]
    print(f'leading edge (thr 0.05): spread {le.std():.2f} ns, range {le.min():.1f}..{le.max():.1f} ns (walk vs amplitude {walk_le:.1f} ns/unit)')
    print(f'CFD 30 %             : spread {cf.std():.2f} ns, range {cf.min():.1f}..{cf.max():.1f} ns (no walk; jitter = noise / slope)')
    assert cf.std() < le.std() / 3

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
