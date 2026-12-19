"""Round 26 (20 Dec): AI algorithms cycle 3, harder. Run: python r26.py"""
from _drill import *
import numpy as np, ai_edge_kit as ak

@drill('R26.1', 'conformal prediction interval for HK forecast under heteroscedastic noise')
def r261():
    rng = np.random.default_rng(0); n = 6000; t = np.arange(n)
    phase = (t % 707) / 707                                   # 117.8-min orbit at 10 s cadence
    noise_sd = np.where(phase < 0.4, 0.05, 0.4)               # eclipse half quiet, sunlit half noisy (assumed)
    y = 20 + 15*np.sin(2*np.pi*phase) + rng.normal(0, noise_sd)
    pred = 20 + 15*np.sin(2*np.pi*phase)                      # model = orbit profile (learned elsewhere)
    res = y - pred; cal, test = slice(0, 3000), slice(3000, None)
    qg = 3.29 * res[cal].std()                                # Gaussian 99.9 % using global sd
    qc = ak.conformal_threshold(res[cal], alpha=0.001)
    scale = np.where(phase < 0.4, res[cal][phase[cal] < 0.4].std(), res[cal][phase[cal] >= 0.4].std())
    qn = ak.conformal_threshold(res[cal], 0.001, scale_cal=scale[cal])
    for name, half in [('gaussian global sd', np.full(n, qg)), ('conformal global', np.full(n, qc)), ('conformal phase-normalised', qn*scale)]:
        cov = np.mean(np.abs(res[test]) <= half[test]); q_quiet = np.mean(np.abs(res[test][phase[test] < .4]) <= half[test][phase[test] < .4])
        print(f'{name:28s} coverage {cov*100:6.2f} % | quiet-phase band ±{half[test][phase[test]<.4].mean():.2f} C (a 0.5 C fault there is {"caught" if half[test][phase[test]<.4].mean() < 0.5 else "MISSED"})')
    assert np.mean(np.abs(res[test]) <= (qn*scale)[test]) >= 0.997 and (qn*scale)[phase < .4].mean() < 0.5

@drill('R26.2', 'fault isolation: which channel? PCA vs RBC vs conditional, and fault size needed')
def r262():
    rng = np.random.default_rng(1)
    for name, W, noise in [('2 factors, distinct', np.array([[1, .9, .8, 0, 0, .5], [0, .2, .3, 1, .9, .6]]), .05),
                           ('1 dominant factor', np.array([[3, 1, 1, 1, 1, 1.]]), .2)]:
        p = W.shape[1]; X = rng.normal(size=(3000, W.shape[0])) @ W + noise * rng.normal(size=(3000, p))
        for size in (0.2, 0.4, 0.8):
            h = {'pca': 0, 'rbc': 0, 'conditional': 0}
            for k in range(120):
                j = k % p; x = rng.normal(size=W.shape[0]) @ W + noise * rng.normal(size=p); x[j] += size * X[:, j].std()
                for m in h: h[m] += ak.isolate_fault(X[:2000], x, m)[0] == j
            print(f'{name:20s} bias {size:.1f} sd: ' + ', '.join(f'{m} {v/120*100:3.0f} %' for m, v in h.items()))
    print('=> methods tie here; isolation accuracy is set by fault size vs residual noise -> report "isolatable fault size", confirm with per-channel tests / redundancy')

@drill('R26.3', 'Bayesian online changepoint on 1 trigger/s counts: rate -30 % without knowing the new rate')
def r263():
    rng = np.random.default_rng(2); dt = 10                    # 10-s bins at ~1 trigger/s
    lam = np.r_[np.full(300, 1.0), np.full(300, 0.7)] * dt     # drop at bin 300 (t = 3000 s)
    c = rng.poisson(lam); p_cp, rl = ak.bocpd_poisson(c, hazard=1/500, a0=10, b0=1)
    det = next((t for t in range(310, 600) if rl[t] < t - 250), None)
    print(f'MAP run length resets at bin {det} (true 300) -> delay {(det-300)*dt if det else None} s; false resets before change: {int(np.sum(rl[50:300] < np.arange(50,300) - 100))}')
    assert det is not None and det - 300 < 40
