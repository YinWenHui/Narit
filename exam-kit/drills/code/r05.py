"""Round 5 (19 Dec): AI algorithms for space, harder. Run: python r05.py"""
from _drill import *
import numpy as np, ai_edge_kit as ak
from sklearn.neural_network import MLPRegressor
from sklearn.metrics import roc_auc_score
from scipy import stats

@drill('R5.1', 'onboard autoencoder: int8 quantization budget + accuracy loss')
def r51():
    rng = np.random.default_rng(0); n, p = 6000, 12
    Z = rng.normal(size=(n, 3)); A = rng.normal(size=(3, p)); X = Z @ A + 0.1 * rng.normal(size=(n, p))   # 12 HK ch driven by 3 factors
    mu, sd = X[:4000].mean(0), X[:4000].std(0); Xs = (X - mu) / sd
    ae = MLPRegressor(hidden_layer_sizes=(8, 3, 8), activation='relu', max_iter=600, random_state=0).fit(Xs[:4000], Xs[:4000])
    Xt = Xs[4000:].copy(); y = np.zeros(len(Xt)); idx = rng.choice(len(Xt), 60, replace=False)
    Xt[idx, rng.integers(0, p, 60)] += rng.choice([-1, 1], 60) * 2.5; y[idx] = 1       # broken correlation, 2.5 sd (inside limits)
    f = lambda Xin: ((Xin - ae.predict(Xin)) ** 2).mean(1)
    q = lambda Xin: ((Xin - ak.int8_forward(Xin, ae.coefs_, ae.intercepts_)) ** 2).mean(1)
    sf, sq = f(Xt), q(Xt)
    print(f'AUC float {roc_auc_score(y, sf):.4f}  int8 {roc_auc_score(y, sq):.4f}  score corr {np.corrcoef(sf, sq)[0,1]:.4f}')
    b = ak.mlp_budget([12, 8, 3, 8, 12], clock_hz=50e6, mac_per_cycle=0.5)
    print('budget int8 @50 MHz, 0.5 MAC/cycle:', b, '| float32 weights =', b['params'] * 4, 'B')
    assert abs(roc_auc_score(y, sf) - roc_auc_score(y, sq)) < 0.02

@drill('R5.2', 'threshold for 1 false alarm per 30 days from 2 days of scores (EVT/POT)')
def r52():
    rng = np.random.default_rng(1); fs = 1.0
    gen = lambda n: stats.t.rvs(df=5, size=n, random_state=rng)                 # heavy-tailed nominal score (assumed)
    train = np.abs(gen(2 * 86400)); target = 1 / (30 * 86400 * fs)               # per-sample false-alarm prob
    thr, info = ak.pot_threshold(train, target, q0=0.98)
    thr_gauss = train.mean() + stats.norm.isf(target) * train.std()
    true_thr = stats.t.isf(target / 2, df=5)                                     # |t5| exact
    print(f'p={target:.2e}  POT thr {thr:.2f} (xi={info["xi"]:.3f})  Gaussian k-sigma thr {thr_gauss:.2f}  true {true_thr:.2f}  max seen {train.max():.2f}')
    big = np.abs(gen(30 * 86400)); print('FA in 30 days of new data: POT', int((big > thr).sum()), '| Gaussian', int((big > thr_gauss).sum()))
    assert abs(thr - true_thr) / true_thr < 0.25 and (big > thr_gauss).sum() > (big > thr).sum()

@drill('R5.3', 'Mahalanobis when channels ~ samples: shrinkage')
def r53():
    rng = np.random.default_rng(2); p = 40; n = 50
    C = 0.7 ** np.abs(np.subtract.outer(range(p), range(p))); L = np.linalg.cholesky(C)
    Xtr = rng.normal(size=(n, p)) @ L.T; Xte = rng.normal(size=(2000, p)) @ L.T
    S = np.cov(Xtr, rowvar=False); Si = np.linalg.inv(S); d_emp = np.einsum('ij,jk,ik->i', Xte - Xtr.mean(0), Si, Xte - Xtr.mean(0))
    d_lw, a = ak.mahalanobis_shrunk(Xtr, Xte); chi = stats.chi2.isf(0.001, p)
    print(f'cond(S)={np.linalg.cond(S):.0f}  shrinkage={a:.2f}  FA rate @chi2 0.1%: empirical {np.mean(d_emp > chi):.3f}  Ledoit-Wolf {np.mean(d_lw > chi):.3f} (target 0.001)')
    assert np.mean(d_emp > chi) > np.mean(d_lw > chi)
