"""Round 49 (stream B): detector signals cycle 5, harder than R39. Quiet trigger ~1 ev/s."""
from _drill import drill, RESULTS
import numpy as np
import pulse_kit as pk
from scipy.stats import norm

@drill('R49.1', 'optimal filter with 1/f + white noise vs max and trapezoid-like average')
def r491():
    rng = np.random.default_rng(49); L = 512; t = np.arange(L)
    tmpl = np.where(t >= 100, np.exp(-(t - 100) / 60) - np.exp(-(t - 100) / 5), 0); tmpl /= tmpl.max()
    def noise(n):
        w = rng.normal(0, 1, (n, L)); f = np.fft.rfftfreq(L); amp = 1 / np.sqrt(np.maximum(f, 1 / L))  # 1/f + white
        return np.fft.irfft(np.fft.rfft(w, axis=1) * amp * 0.3, n=L, axis=1) + rng.normal(0, 0.5, (n, L))
    of = pk.optimal_filter(tmpl, noise(400))
    A = 10.0; X = A * tmpl + noise(1000)
    est = {'max - pre-baseline': X[:, 100:200].max(1) - X[:, :90].mean(1),
           'window avg / template avg': (X[:, 100:250].mean(1) - X[:, :90].mean(1)) / tmpl[100:250].mean(),
           'optimal filter': np.array([of(x) for x in X])}
    for k, v in est.items(): print(f'  {k:26s}: mean {v.mean():6.2f} (true 10), resolution {v.std()/A*100:5.1f} %')
    assert est['optimal filter'].std() < min(v.std() for k, v in est.items() if k != 'optimal filter')

@drill('R49.2', 'search for a weak line: local vs global significance (look-elsewhere)')
def r492():
    rng = np.random.default_rng(492); nb, b = 200, 5.0
    q_obs, pos = pk.line_search_lrt(rng.poisson(b, nb) + np.r_[np.zeros(120), [6, 7], np.zeros(78)].astype(int), b)
    zloc = np.sqrt(q_obs); qmax = np.array([pk.line_search_lrt(rng.poisson(b, nb), b)[0] for _ in range(2000)])
    p_glob = (qmax >= q_obs).mean(); zglob = norm.isf(max(p_glob, 1 / 2000))
    print(f'bump at bin {pos}: local Z {zloc:.2f} (p {norm.sf(zloc):.1e}) -> global p {p_glob:.3f} = Z {zglob:.2f} '
          f'(trials factor ~ {p_glob / norm.sf(zloc):.0f}) from 2000 background-only toys')
    assert zglob < zloc

@drill('R49.3', 'DSSD strip crosstalk: estimate from single-strip events, correct, check')
def r493():
    rng = np.random.default_rng(493); n = 8
    C = np.eye(n) + 0.04 * (np.eye(n, k=1) + np.eye(n, k=-1)) + 0.01 * (np.eye(n, k=2) + np.eye(n, k=-2))
    single = []
    for _ in range(4000):
        i = int(rng.integers(n)); s = np.zeros(n); s[i] = rng.uniform(200, 2000)
        single.append((i, C @ s + rng.normal(0, 2, n)))
    Ch = pk.crosstalk_matrix(single, n)
    true = np.zeros(n); true[3], true[4] = 1500, 600                     # charge sharing between 2 strips
    meas = C @ true + rng.normal(0, 2, n); corr = np.linalg.solve(Ch, meas)
    print(f'max |C_est - C| {np.abs(Ch - C).max():.4f}; measured {np.round(meas).astype(int).tolist()} -> corrected {np.round(corr).astype(int).tolist()}')
    print(f'neighbour ghosts > 3 sigma thr (6 ADC): before {int((np.delete(meas, [3,4]) > 6).sum())}, after {int((np.delete(corr, [3,4]) > 6).sum())}')
    assert np.abs(Ch - C).max() < 0.005 and np.all(np.abs(np.delete(corr, [3, 4])) < 8)

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
