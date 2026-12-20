"""R46 AI cycle 5 (harder): calibrated alerts + cost, grouped leakage across SEP events, distillation
for onboard. Synthetic data ‹U›."""
from _drill import *
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.calibration import CalibratedClassifierCV
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import KFold, GroupKFold, cross_val_score
from ai_edge_kit import ece, cost_threshold, expected_cost, distill

rng = np.random.default_rng(46)

def onset_data(n):
    """features: log rate ratio, hardness ratio, slope; 4 % onset windows ‹U›."""
    y = rng.random(n) < 0.04
    X = rng.normal(0, 1, (n, 3)); X[y] += [1.4, 1.0, 0.8]
    X = np.c_[X, X[:, 0] + rng.normal(0, 0.3, n), X[:, 1] * 0.9 + rng.normal(0, 0.3, n)]  # correlated -> NB overconfident
    return X, y.astype(int)

@drill('R46.1', 'SEP-onset alert: calibrate probabilities, then cost threshold (miss = 50 x false alarm)')
def r1():
    Xtr, ytr = onset_data(20000); Xca, yca = onset_data(10000); Xte, yte = onset_data(40000)
    nb = GaussianNB().fit(Xtr, ytr)
    iso = CalibratedClassifierCV(GaussianNB(), method='isotonic', cv=5).fit(np.r_[Xtr, Xca], np.r_[ytr, yca])
    p_raw, p_cal = nb.predict_proba(Xte)[:, 1], iso.predict_proba(Xte)[:, 1]
    e_raw, e_cal = ece(p_raw, yte)[0], ece(p_cal, yte)[0]
    thr = cost_threshold(1, 50)
    c = {k: expected_cost(yte, p, t, 1, 50) for k, p, t in
         [('raw p>0.5', p_raw, 0.5), ('raw p>Bayes', p_raw, thr), ('cal p>0.5', p_cal, 0.5), ('cal p>Bayes', p_cal, thr)]}
    grid = np.linspace(0.001, 0.5, 300); best = grid[np.argmin([expected_cost(yte, p_cal, t, 1, 50) for t in grid])]
    print(f'ECE raw NB {e_raw:.3f} -> isotonic {e_cal:.3f}; Bayes thr {thr:.4f}, empirical best {best:.3f}')
    for k, v in c.items(): print(f'  {k:12s} cost/window {v:.4f}')
    assert e_cal < e_raw / 2 and c['cal p>Bayes'] < c['cal p>0.5'] and c['cal p>Bayes'] <= c['raw p>Bayes'] * 1.05
    return c

@drill('R46.2', 'leakage across one SEP event: KFold on windows vs GroupKFold by event')
def r2():
    # 60 events, each 50 windows; each event has its own spectral index (shared within event)
    ev = np.repeat(np.arange(60), 50); gamma = rng.normal(0, 1, 60)[ev]; e0 = rng.normal(0, 1, 60)[ev]  # spectral index, peak energy
    y = (rng.random(60) < 0.5)[ev].astype(int)                 # label per event (e.g. CME-driven or not)
    X = np.c_[gamma + rng.normal(0, 0.02, len(ev)), e0 + rng.normal(0, 0.02, len(ev)), rng.normal(0, 1, (len(ev), 2))]
    X[:, 2] += 0.4 * y                                         # weak real signal
    m = RandomForestClassifier(200, random_state=0, n_jobs=-1)
    a_kf = cross_val_score(m, X, y, cv=KFold(5, shuffle=True, random_state=0)).mean()
    a_gk = cross_val_score(m, X, y, cv=GroupKFold(5), groups=ev).mean()
    print(f'KFold windows {a_kf:.3f} (memorises event fingerprint) vs GroupKFold by event {a_gk:.3f} (real)')
    assert a_kf > 0.9 and a_kf - a_gk > 0.2
    return a_kf, a_gk

@drill('R46.3', 'distil GBM teacher into depth-5 tree for FPGA, only 400 labels')
def r3():
    Xl, yl = onset_data(400); Xu, _ = onset_data(50000); Xte, yte = onset_data(40000)
    Xl2, yl2 = onset_data(20000)                                # teacher gets ground/sim labels ‹U›
    teacher = HistGradientBoostingClassifier(random_state=0).fit(Xl2, yl2)
    from sklearn.tree import DecisionTreeRegressor
    from sklearn.metrics import average_precision_score as ap
    s_lab = DecisionTreeClassifier(max_depth=5, random_state=0, class_weight='balanced').fit(Xl, yl)
    s_hard = distill(teacher, DecisionTreeClassifier(max_depth=5, random_state=0), Xu)
    s_soft = distill(teacher, DecisionTreeRegressor(max_depth=5, random_state=0), Xu, soft=True)
    f = {'teacher (GBM)': ap(yte, teacher.predict_proba(Xte)[:, 1]),
         'tree on 400 labels': ap(yte, s_lab.predict_proba(Xte)[:, 1]),
         'tree, hard teacher labels': ap(yte, s_hard.predict_proba(Xte)[:, 1]),
         'tree, soft teacher prob': ap(yte, s_soft.predict(Xte))}
    for k, v in f.items(): print(f'  {k:26s} PR-AUC {v:.3f}')
    print(f'soft student leaves {s_soft.get_n_leaves()} (<= 32 -> small LUT / tree_to_rules); '
          'hard labels lose ranking: teacher says 0 almost everywhere (rare class)')
    assert f['tree, soft teacher prob'] > f['tree on 400 labels'] and f['tree, soft teacher prob'] > f['tree, hard teacher labels']
    return f
