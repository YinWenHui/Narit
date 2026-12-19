"""R76 AI cycle 8 (harder): label shift in flight (BBSE), adaptive conformal intervals under drift, nested CV with 120 labelled SEP events."""
from _drill import *
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier as HGB
from sklearn.model_selection import GridSearchCV, cross_val_score, StratifiedKFold
from ai_edge_kit import bbse_priors, confusion_joint, aci_intervals

rng = np.random.default_rng(76)

def particles(n, frac):
    y = rng.choice(3, n, p=frac); E = rng.lognormal(np.log(50), 0.8, n)
    dedx = np.where(y == 1, np.log(4), 0.0) + np.where(y == 2, -0.15, 0.0) - 0.3 * np.log(E / 50) * (y != 2)
    return np.c_[dedx + rng.normal(0, .15, n), dedx + rng.normal(0, .15, n), np.log(E) + 0.4 * (y == 2) + rng.normal(0, .2, n)], y

@drill('R76.1', 'flight has more electrons (SEP) than training: estimate flight class mix with no labels (BBSE) + fix counts')
def r1():
    src = (0.85, 0.12, 0.03); tgt = (0.70, 0.10, 0.20)
    X, y = particles(33000, src); Xf, yf = particles(20000, tgt); true = np.bincount(yf, minlength=3) / len(yf)
    res = {}
    for name, cw in (('plain', None), ('balanced', 'balanced')):
        clf = LogisticRegression(max_iter=500, class_weight=cw).fit(X[:3000], y[:3000])
        C = confusion_joint(y[3000:], clf.predict(X[3000:]), 3); pf = clf.predict(Xf)  # 30k val (~900 electrons)
        w, q = bbse_priors(C, None, pf, 3); naive = np.bincount(pf, minlength=3) / len(pf); res[name] = (q, naive)
        print(f'{name:8s}: true {np.round(true,3)}, classify-and-count {np.round(naive,3)}, BBSE {np.round(q,3)}, cond(C) {np.linalg.cond(C):.0f}')
    print('plain classifier never predicts the 3 % class -> C singular for it, BBSE cannot recover it; balanced weights make it identifiable')
    print('use: report corrected fractions; reweight posteriors p(y|x)*w / sum -> recalibrated')
    q, naive = res['balanced']
    assert np.abs(q - true).sum() < np.abs(naive - true).sum() and abs(q[2] - true[2]) < 0.02 and res['plain'][0][2] < 0.05

@drill('R76.2', 'HK forecast intervals 90 %: static split conformal vs adaptive conformal after a thermal regime change')
def r2():
    n = 6000; t = np.arange(n); y = np.sin(2 * np.pi * t / 118) + rng.normal(0, 0.1, n)
    y[3000:] += rng.normal(0, 0.25, n - 3000)                     # heater cycling -> noise x3.5 after t=3000
    pred = np.sin(2 * np.pi * t / 118)                            # model unaware of the change
    cal = np.abs(y[:1000] - pred[:1000]); qs = np.quantile(cal, 0.9)
    stat_cov = np.abs(y[1000:] - pred[1000:]) <= qs
    cov, wid = aci_intervals(pred[1000:], y[1000:], cal, alpha=0.1, gamma=0.01)
    seg = lambda c: (c[:2000].mean(), c[2000:].mean(), c[2300:].mean())
    print('static split: coverage before {:.2f} / after change {:.2f} / settled {:.2f}'.format(*seg(stat_cov)))
    print('ACI         : coverage before {:.2f} / after change {:.2f} / settled {:.2f}; width {:.2f} -> {:.2f}'.format(*seg(cov), wid[:2000].mean(), wid[2300:].mean()))
    print('ACI guarantees long-run average coverage, not per-time-step; gamma trades reaction speed vs width noise')
    assert seg(stat_cov)[2] < 0.6 and abs(seg(cov)[2] - 0.9) < 0.04

@drill('R76.3', '120 labelled SEP events, tune a GBDT: CV score of the tuned model is optimistic; nested CV gives the honest number')
def r3():
    n = 120; X = rng.normal(size=(n, 30)); logit = 1.2 * X[:, 0] - 0.8 * X[:, 1]; y = (rng.random(n) < 1 / (1 + np.exp(-logit))).astype(int)
    grid = {'max_depth': [2, 3, None], 'learning_rate': [0.03, 0.1, 0.3], 'max_iter': [50, 200], 'min_samples_leaf': [5, 20]}
    inner = StratifiedKFold(5, shuffle=True, random_state=1); outer = StratifiedKFold(5, shuffle=True, random_state=2)
    gs = GridSearchCV(HGB(), grid, cv=inner, scoring='roc_auc').fit(X, y)
    nested = cross_val_score(GridSearchCV(HGB(), grid, cv=inner, scoring='roc_auc'), X, y, cv=outer, scoring='roc_auc')
    Xt = rng.normal(size=(5000, 30)); yt = (rng.random(5000) < 1 / (1 + np.exp(-(1.2 * Xt[:, 0] - 0.8 * Xt[:, 1])))).astype(int)
    from sklearn.metrics import roc_auc_score
    true_auc = roc_auc_score(yt, gs.best_estimator_.predict_proba(Xt)[:, 1])
    lr = cross_val_score(LogisticRegression(max_iter=500), X, y, cv=outer, scoring='roc_auc').mean()
    print(f'best inner-CV AUC {gs.best_score_:.3f} (selection-biased) | nested CV {nested.mean():.3f} ± {nested.std():.3f} | fresh data {true_auc:.3f}')
    print(f'simple regularised logistic CV AUC {lr:.3f} -> with 120 events the fold spread (±0.07) dwarfs tuning gains and the bias; prefer simple models, report nested CV + spread')
    assert gs.best_score_ > nested.mean() and abs(nested.mean() - true_auc) < abs(gs.best_score_ - true_auc) + 0.02
