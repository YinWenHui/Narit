"""R56 AI cycle 6 (harder): contaminated training data, 400-channel multiple testing, correlated-feature
importance. Synthetic ‹U›."""
from _drill import *
import numpy as np
from scipy import stats
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.metrics import r2_score
from ai_edge_kit import robust_maha, bh_reject, group_permutation_importance

rng = np.random.default_rng(56)

@drill('R56.1', 'training month already holds 6 % heater-fault samples: classic vs MCD covariance')
def r1():
    C = np.array([[1, .8, .3], [.8, 1, .2], [.3, .2, 1]])
    clean = rng.multivariate_normal([0, 0, 0], C, 4700)
    fault = rng.multivariate_normal([2.5, -2.5, 0], C * 0.3, 300)       # breaks the T1-T2 correlation
    Xtr = np.vstack([clean, fault])
    Xte = np.vstack([rng.multivariate_normal([0, 0, 0], C, 5000), rng.multivariate_normal([2.5, -2.5, 0], C * 0.3, 100)])
    yte = np.r_[np.zeros(5000), np.ones(100)]
    thr = stats.chi2.ppf(0.999, 3)
    d_rob, d_cls = robust_maha(Xtr, Xte)
    rec = lambda d: (d[yte == 1] > thr).mean(); fa = lambda d: (d[yte == 0] > thr).mean()
    print(f'classic: recall {rec(d_cls):.2f} FA {fa(d_cls):.4f} | MCD: recall {rec(d_rob):.2f} FA {fa(d_rob):.4f}')
    assert rec(d_rob) > 0.95 and rec(d_cls) < 0.5
    return rec(d_cls), rec(d_rob)

@drill('R56.2', '400 HK channels tested every 10 min: per-channel alpha vs Bonferroni vs BH')
def r2():
    n_ch, n_win, n_bad = 400, 144, 3; fa = {'raw': 0, 'bonf': 0, 'bh': 0}; hit = dict(fa)
    for w in range(n_win):
        z = rng.normal(0, 1, n_ch); bad = w >= 72
        if bad: z[:n_bad] += 4.5                                     # 3 channels shift after 12 h
        p = 2 * stats.norm.sf(np.abs(z))
        for k, rej in [('raw', p < 1e-3), ('bonf', p < 0.05 / n_ch), ('bh', bh_reject(p, 0.05))]:
            fa[k] += rej[n_bad:].sum() + (0 if bad else rej[:n_bad].sum()); hit[k] += rej[:n_bad].sum() if bad else 0
    for k in fa: print(f'{k:5s}: false alarms/day {fa[k]:4d}, true detections {hit[k]}/{72 * n_bad}')
    assert fa['raw'] > fa['bh'] >= fa['bonf'] and hit['bh'] >= hit['bonf']
    return fa, hit

@drill('R56.3', 'which input drives count-rate model? permutation importance with 3 correlated temps')
def r3():
    n = 6000; base = rng.normal(0, 1, n)
    T = np.c_[base + rng.normal(0, .1, n), base + rng.normal(0, .1, n), base + rng.normal(0, .1, n)]   # 3 thermistors same plate
    hv = rng.normal(0, 1, n); thr = rng.normal(0, 1, n)
    y = 1.0 * base + 0.6 * hv + 0.4 * thr + rng.normal(0, .2, n)
    X = np.c_[T, hv, thr]
    m = RandomForestRegressor(200, min_samples_leaf=5, random_state=0, n_jobs=-1).fit(X[:4000], y[:4000])
    pi = permutation_importance(m, X[4000:], y[4000:], n_repeats=5, random_state=0).importances_mean
    single = dict(zip(['T1', 'T2', 'T3', 'hv', 'thr'], pi.round(3)))
    grp = group_permutation_importance(m, X[4000:], y[4000:], {'temps': [0, 1, 2], 'hv': [3], 'thr': [4]}, r2_score)
    print('single-column:', single); print('grouped      :', {k: round(v, 3) for k, v in grp.items()})
    assert max(single['T1'], single['T2'], single['T3']) < single['hv'] and grp['temps'] > grp['hv']
    return single, grp
