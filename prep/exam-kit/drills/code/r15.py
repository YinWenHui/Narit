"""Round 15 (19 Dec): AI algorithms cycle 2, hard. Run: python r15.py"""
from _drill import *
import numpy as np, ai_edge_kit as ak
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import recall_score, accuracy_score

@drill('R15.1', 'label-free drift monitor: detector gain drifts after thermal change -> retrain trigger')
def r151():
    rng = np.random.default_rng(0)
    ref = rng.normal(2186, 25, 5000)                                   # Am-241 peak ADC under reference conditions
    gain = np.r_[np.ones(6000), np.linspace(1, 1.02, 6000)]            # +2 % gain drift starts at event 6000
    stream = rng.normal(2186, 25, 12000) * gain
    res, first = ak.drift_monitor(ref, stream, win=500, psi_thr=0.25, ks_alpha=1e-3, persist=2)
    for i, P, p, h in res[::2]: print(f'  win@{i:5d} PSI {P:5.2f} KS p {p:8.1e} {"DRIFT" if h else ""}')
    print('first alarm at event', first, f'(gain then +{(gain[first]-1)*100:.2f} %)')
    assert first is not None and 6000 <= first <= 10000 and not any(h for i, P, p, h in res if i < 6000)

@drill('R15.2', 'dE-E particle ID: depth-3 tree -> integer FPGA rules vs boosted model, rare alpha recall')
def r152():
    rng = np.random.default_rng(1); n = 30000
    cls = rng.choice(3, n, p=[.80, .17, .03])                          # e, p, alpha (fractions ASSUMED)
    E = np.where(cls == 0, rng.exponential(3, n), np.where(cls == 1, rng.uniform(5, 60, n), rng.uniform(10, 80, n)))
    dE = np.where(cls == 0, 0.3, np.where(cls == 1, 4.0, 16.0)) * (1 + E) ** -0.7 * 10 * rng.lognormal(0, .15, n)   # Bethe-like: heavier -> more dE
    X = np.c_[dE, E]; Xadc = np.floor(X / 0.05).astype(int)            # 0.05 MeV per ADC LSB (assumed)
    tr, te = slice(0, 20000), slice(20000, None)
    gb = HistGradientBoostingClassifier(random_state=0).fit(X[tr], cls[tr])
    for cw in (None, 'balanced'):
        dt = DecisionTreeClassifier(max_depth=3, class_weight=cw, random_state=0).fit(Xadc[tr], cls[tr]); pr = dt.predict(Xadc[te])
        print(f'tree d3 class_weight={cw}: acc {accuracy_score(cls[te], pr):.4f}, alpha recall {recall_score(cls[te], pr, labels=[2], average=None)[0]:.3f}, nodes {dt.tree_.node_count}')
    pg = gb.predict(X[te]); print(f'boosted (ground): acc {accuracy_score(cls[te], pg):.4f}, alpha recall {recall_score(cls[te], pg, labels=[2], average=None)[0]:.3f}')
    rules = ak.tree_to_rules(dt, ['dE_adc', 'E_adc'], class_names=['e', 'p', 'alpha']); print(rules)
    ns = {}; exec('def f(dE_adc, E_adc):\n' + '\n'.join('  ' + l for l in rules.splitlines()), ns)
    lab = {'e': 0, 'p': 1, 'alpha': 2}; pr_rules = np.array([lab[ns['f'](a, b)] for a, b in Xadc[te]])
    print('integer rules == tree predictions:', bool((pr_rules == dt.predict(Xadc[te])).all())); assert (pr_rules == dt.predict(Xadc[te])).all()
    assert recall_score(cls[te], dt.predict(Xadc[te]), labels=[2], average=None)[0] > 0.9

@drill('R15.3', 'downlink triage: keep 10 % of events, protect rare class')
def r153():
    rng = np.random.default_rng(2); n = 100000; rare = rng.random(n) < 0.005    # 0.5 % interesting events (e.g. high-dE)
    score = np.where(rare, rng.normal(2.0, 1.0, n), rng.normal(0, 1.0, n))      # onboard classifier score, imperfect
    for b in (0.02, 0.05, 0.10):
        keep = ak.budget_triage(score, b); rnd = rng.random(n) < b
        print(f'budget {b*100:4.0f} %: rare kept {keep[rare].mean()*100:5.1f} % (score triage) vs {rnd[rare].mean()*100:5.1f} % (random)')
    keep = ak.budget_triage(score, 0.10); assert keep[rare].mean() > 0.6
    print('also downlink: per-minute counts + histograms of ALL events (unbiased rates), and a 1 % random sample to monitor the classifier')
