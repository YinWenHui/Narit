"""R36 AI algorithms cycle 4 (harder): sim-to-flight shift, active learning, small-label CI.
All data synthetic (‹U› shapes, not MATCH numbers)."""
from _drill import *
import numpy as np
from scipy import stats
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.ensemble import IsolationForest
from ai_edge_kit import gain_from_peak, active_learning, bootstrap_ci

rng = np.random.default_rng(36)

def dEE(n, cls, gain=1.0, noise=0.05):
    """Synthetic dE-E telescope: e = MIP dE ~0.12 MeV; p, alpha dE ~ k Z^2 / E^0.75."""
    if cls == 0:   E = rng.uniform(0.5, 5, n); dE = 0.12 * rng.lognormal(0, 0.15, n)
    elif cls == 1: E = rng.uniform(2, 30, n);  dE = 1.5 * E ** -0.75 * 6
    else:          E = rng.uniform(8, 60, n);  dE = 4 * 1.5 * E ** -0.75 * 6 * 1.1
    dE = dE * rng.lognormal(0, noise, n); E = E * rng.lognormal(0, noise, n)
    return np.c_[np.log(dE * gain), np.log(E * gain)]

def sample(ns, gain=1.0, noise=0.05):
    X = np.vstack([dEE(n, c, gain, noise) for c, n in enumerate(ns)])
    y = np.repeat([0, 1, 2], ns); return X, y

@drill('R36.1', 'sim-to-flight gain shift: detect + fix by MIP peak')
def r1():
    Xs, ys = sample([4000, 3000, 400])                 # GEANT4-like training set
    Xf, yf = sample([4000, 3000, 400], gain=0.80, noise=0.08)  # flight: gain -20 %, noise up
    clf = HistGradientBoostingClassifier(random_state=0).fit(Xs, ys)
    Xt, yt = sample([2000, 1500, 200])
    a_sim = accuracy_score(yt, clf.predict(Xt))
    a_raw = accuracy_score(yf, clf.predict(Xf))
    # fix: gain from electron MIP dE peak (unlabelled flight data, low-E dE mode)
    g = gain_from_peak(np.exp(Xs[:, 0]), np.exp(Xf[:, 0]), lo=np.log(0.03), hi=np.log(0.4))
    Xc = Xf - np.log(g)
    a_fix = accuracy_score(yf, clf.predict(Xc))
    f1a = f1_score(yf, clf.predict(Xf), average=None)[2]; f1c = f1_score(yf, clf.predict(Xc), average=None)[2]
    print(f'acc sim {a_sim:.3f} | flight raw {a_raw:.3f} | gain est {g:.3f} (true 0.800) | fixed {a_fix:.3f}')
    print(f'alpha F1 raw {f1a:.3f} -> fixed {f1c:.3f}')
    assert abs(g - 0.8) < 0.02 and f1c > f1a + 0.1
    return dict(acc_sim=a_sim, raw=a_raw, gain=g, fixed=a_fix)

@drill('R36.2', 'active learning 60 labels, rare alpha 2 %: margin vs random')
def r2():
    X, y = sample([3000, 2000, 100], noise=0.10)
    Xt, yt = sample([3000, 2000, 100], noise=0.10)
    def fpp(Xl, yl, Xq):
        m = LogisticRegression(max_iter=500).fit(Xl, yl)
        P = np.zeros((len(Xq), 3)); P[:, m.classes_] = m.predict_proba(Xq); return P
    def sc(f, Xl, yl, Xq, yq):
        if len(set(yl)) < 2: return 0.0
        return f1_score(yq, fpp(Xl, yl, Xq).argmax(1), average='macro')
    res = {}
    for s in ('random', 'margin'):
        runs = [active_learning(X, y, fpp, 60, s, seed=k, X_test=Xt, y_test=yt, score=sc)[-1][1] for k in range(10)]
        res[s] = (np.mean(runs), np.min(runs))
    for s, (m, lo) in res.items(): print(f'{s:7s} macro-F1 @60 labels mean {m:.3f} worst {lo:.3f}')
    assert res['margin'][0] > res['random'][0]
    return res

@drill('R36.3', '8 labelled anomalies: recall CI bootstrap vs Clopper-Pearson')
def r3():
    Xn = rng.normal(0, 1, (5000, 4)); Xa = rng.normal(0, 1, (8, 4)) + np.array([3, 0, 0, 2])
    X = np.vstack([Xn, Xa]); y = np.r_[np.zeros(5000), np.ones(8)].astype(int)
    iso = IsolationForest(random_state=0).fit(Xn[:3000])
    s = -iso.score_samples(X)
    thr = np.quantile(s[:5000], 0.99)                 # 1 % false-alarm budget
    r, lo, hi = bootstrap_ci(y, s, thr, 'recall')
    k = int(((s >= thr) & (y == 1)).sum())
    cp = stats.beta.ppf([0.025, 0.975], [k, k + 1], [8 - k + 1, 8 - k]); cp = np.nan_to_num(cp, nan=1.0)
    print(f'recall {k}/8 = {r:.2f}; bootstrap 95% [{lo:.2f},{hi:.2f}]; Clopper-Pearson [{cp[0]:.2f},{cp[1]:.2f}]')
    n_need = int(np.ceil(np.log(0.05) / np.log(0.9)))
    print(f'to claim recall >= 0.9 with 0 misses need {n_need} anomalies (rule of 3 style)')
    assert cp[1] - cp[0] > 0.3
    return dict(recall=r, boot=(lo, hi), cp=tuple(cp), n_need=n_need)

