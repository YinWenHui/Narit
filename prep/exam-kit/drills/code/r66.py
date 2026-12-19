"""R66 AI cycle 7 (harder): noisy beam-test labels, sim->flight covariate shift, unsupervised particle population count."""
from _drill import *
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier as HGB
from sklearn.linear_model import LogisticRegression
from ai_edge_kit import confident_learning, shift_weights, gmm_bic_select

rng = np.random.default_rng(66)

def particles(n, frac=(0.85, 0.12, 0.03), escale=1.0):
    """features: log dE/dx L1, log dE/dx L6, log E_BGO; classes proton / alpha (Z^2=4 -> +log 4) / electron (low dE/dx, shower)."""
    y = rng.choice(3, n, p=frac); E = rng.lognormal(np.log(50) * escale, 0.8, n)
    dedx = np.where(y == 1, np.log(4), 0.0) + np.where(y == 2, -0.15, 0.0) - 0.3 * np.log(E / 50) * (y != 2)
    f1 = dedx + rng.normal(0, 0.15, n); f2 = dedx + rng.normal(0, 0.15, n) + 0.05
    fb = np.log(E) + np.where(y == 2, 0.4, 0.0) + rng.normal(0, 0.2, n)
    return np.c_[f1, f2, fb], y

@drill('R66.1', 'beam-test labels 8 % wrong (trigger tagging mix-up): find them with confident learning, retrain')
def r1():
    X, y = particles(6000); yn = y.copy(); flip = rng.random(len(y)) < 0.08
    yn[flip] = (y[flip] + rng.integers(1, 3, flip.sum())) % 3
    mk = lambda: HGB(max_iter=100)
    flag, est = confident_learning(X, yn, mk)
    prec = (flag & flip).sum() / flag.sum(); rec = (flag & flip).sum() / flip.sum()
    Xt, yt = particles(20000)
    a_noisy = (mk().fit(X, yn).predict(Xt) == yt).mean(); a_clean = (mk().fit(X[~flag], yn[~flag]).predict(Xt) == yt).mean()
    print(f'true noise 8.0 %, estimated {est:.1%}; flagged precision {prec:.0%}, recall {rec:.0%}')
    print(f'test accuracy: trained on noisy {a_noisy:.3f}, after dropping flagged {a_clean:.3f}; GBDT already robust to symmetric noise -> value is the cleaned label list, not accuracy')
    assert 0.05 < est < 0.11 and prec > 0.7 and a_clean >= a_noisy - 0.002

@drill('R66.2', 'classifier validated on Geant4 sim, flight spectrum is softer: importance weights estimate flight accuracy')
def r2():
    Xs, ys = particles(8000); Xf, yf = particles(4000, frac=(0.80, 0.10, 0.10), escale=0.85)   # flight: softer + more electrons
    clf = LogisticRegression(max_iter=500).fit(Xs[:4000], ys[:4000])
    acc_sim = (clf.predict(Xs[4000:]) == ys[4000:]).mean(); acc_true = (clf.predict(Xf) == yf).mean()
    w, ess, auc = shift_weights(Xs[4000:], Xf, lambda: HGB(max_iter=100))
    acc_w = np.average(clf.predict(Xs[4000:]) == ys[4000:], weights=w)
    print(f'domain AUC {auc:.2f} (0.5 = no shift); ESS {ess:.0f} of 4000')
    print(f'accuracy: sim holdout {acc_sim:.3f}, importance-weighted estimate {acc_w:.3f}, true flight {acc_true:.3f} (unknown in reality)')
    print('note: covariate shift only. Label prior shift (more electrons) is partly in x; a NEW class (heavy ions) breaks it -> OOD gate')
    assert auc > 0.6 and abs(acc_w - acc_true) < abs(acc_sim - acc_true)

@drill('R66.3', 'no labels in flight: how many particle populations? GMM + BIC on (dE/dx, E_BGO)')
def r3():
    X, y = particles(5000)
    k, bic, g = gmm_bic_select(X, kmax=6)
    print('BIC:', {kk: round(v) for kk, v in bic.items()}, '-> k =', k)
    lab = g.predict(X)
    pur = sum(np.bincount(y[lab == c]).max() for c in set(lab)) / len(y)
    e_in_own = max(np.mean(lab[y == 2] == c) * np.mean(y[lab == c] == 2) for c in set(lab))
    print(f'purity vs truth {pur:.3f} but electrons (3 %) have NO own cluster (best recall*precision {e_in_own:.2f}): BIC merges a rare population')
    print('lesson: unsupervised k undercounts rare species; purity hides it. Use physics features / injected sim templates, or test a fixed-k fit vs expected rates')
    assert k == 2 and pur > 0.95 and e_in_own < 0.3
