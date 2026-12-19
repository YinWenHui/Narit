"""ai_edge_kit: onboard-AI math (added drill round 5, 19 Dec 2026).
mlp_budget(layers, clock_hz, mac_per_cycle, bytes_per_w)  params, MACs, memory, latency for a dense net
quantize_int8(W) / int8_forward(...)                        symmetric per-tensor int8 weights, int32 accumulate, float rescale
pot_threshold(scores, target_p, q0=0.98)                    Peaks-Over-Threshold (GPD) threshold for a tiny false-alarm prob
mahalanobis_shrunk(Xtrain, X)                               Ledoit-Wolf covariance (stable when channels ~ samples)"""
import numpy as np
from scipy import stats

def mlp_budget(layers, clock_hz=100e6, mac_per_cycle=1.0, bytes_per_w=1, act_bytes=1):
    """layers: e.g. [12, 8, 3, 8, 12]. Returns dict."""
    params = sum(a * b + b for a, b in zip(layers[:-1], layers[1:]))
    macs = sum(a * b for a, b in zip(layers[:-1], layers[1:]))
    return dict(params=params, macs=macs, weight_bytes=params * bytes_per_w,
                act_bytes=2 * max(layers) * act_bytes, latency_us=macs / mac_per_cycle / clock_hz * 1e6)

def quantize_int8(W):
    s = np.abs(W).max() / 127.0 if np.abs(W).max() > 0 else 1.0
    return np.clip(np.round(W / s), -127, 127).astype(np.int8), s

def int8_forward(x, Ws, bs, act='relu', last_linear=True, x_scale=None):
    """Ws, bs: float lists. Weights -> int8; inputs -> int8 per layer (dynamic scale); int32 accumulate."""
    h = np.asarray(x, float)
    for i, (W, b) in enumerate(zip(Ws, bs)):
        qW, sW = quantize_int8(W)
        sx = (np.abs(h).max() / 127.0) or 1.0
        qx = np.clip(np.round(h / sx), -127, 127).astype(np.int32)
        acc = qx @ qW.astype(np.int32)                 # int32 accumulator (what an MCU/NPU does)
        h = acc * (sx * sW) + b
        if not (last_linear and i == len(Ws) - 1): h = np.maximum(h, 0) if act == 'relu' else np.tanh(h)
    return h

def pot_threshold(scores, target_p, q0=0.98):
    """P(score > thr) = target_p using GPD fitted to exceedances over u = quantile(q0). Works when target_p << 1/len(scores)."""
    s = np.asarray(scores, float); u = np.quantile(s, q0); exc = s[s > u] - u
    xi, _, sigma = stats.genpareto.fit(exc, floc=0)
    pu = exc.size / s.size
    thr = u + stats.genpareto.ppf(1 - target_p / pu, xi, loc=0, scale=sigma)
    return thr, dict(u=u, xi=xi, sigma=sigma, n_exc=exc.size)

def mahalanobis_shrunk(Xtrain, X):
    from sklearn.covariance import LedoitWolf
    lw = LedoitWolf().fit(Xtrain); return lw.mahalanobis(X), lw.shrinkage_

# ---- added drill round 15 (19 Dec): drift monitor, tree -> FPGA rules, downlink triage ----
def psi(ref, cur, bins=10):
    """Population Stability Index on quantile bins of ref. <0.1 stable, 0.1-0.25 watch, >0.25 shift (rule of thumb)."""
    edges = np.unique(np.quantile(ref, np.linspace(0, 1, bins + 1))); edges[0], edges[-1] = -np.inf, np.inf
    p = np.histogram(ref, edges)[0] / len(ref) + 1e-6; q = np.histogram(cur, edges)[0] / len(cur) + 1e-6
    return float(np.sum((q - p) * np.log(q / p)))

def drift_monitor(ref, stream, win=500, psi_thr=0.25, ks_alpha=1e-3, persist=2):
    """Slide non-overlapping windows over stream; flag when PSI > thr AND KS p < alpha for `persist` windows in a row.
    Returns list of (start_index, psi, ks_p, flag) and first alarm index or None."""
    out = []; run = 0; first = None
    for i in range(0, len(stream) - win + 1, win):
        w = stream[i:i + win]; P = psi(ref, w); p = stats.ks_2samp(ref, w).pvalue
        hit = P > psi_thr and p < ks_alpha; run = run + 1 if hit else 0
        if run >= persist and first is None: first = i
        out.append((i, P, p, hit))
    return out, first

def tree_to_rules(tree, feature_names, scale=None, class_names=None, int_inputs=True):
    """sklearn DecisionTreeClassifier -> nested if/else with INTEGER thresholds (FPGA/MCU friendly).
    int_inputs: features are integer ADC counts -> x <= 197.5 becomes x <= 197 (exact). scale: feature -> LSB size
    if the tree was trained in physical units. Branches whose leaves all give the same class are collapsed."""
    t = tree.tree_
    def leaf_class(n):
        if t.children_left[n] == -1: return {int(np.argmax(t.value[n][0]))}
        return leaf_class(t.children_left[n]) | leaf_class(t.children_right[n])
    lines = []
    def rec(n, d):
        ind = '  ' * d; lc = leaf_class(n)
        if len(lc) == 1:
            c = lc.pop(); lines.append(f'{ind}return {class_names[c]!r}' if class_names else f'{ind}return {c}'); return
        f = feature_names[t.feature[n]]; thr = t.threshold[n]
        if scale and f in scale: thr = thr / scale[f]
        if int_inputs or (scale and f in scale): thr = int(np.floor(thr))
        lines.append(f'{ind}if {f} <= {thr}:'); rec(t.children_left[n], d + 1)
        lines.append(f'{ind}else:'); rec(t.children_right[n], d + 1)
    rec(0, 0); return '\n'.join(lines)

def budget_triage(scores, budget_frac):
    """Keep the top budget_frac of events by priority score (onboard downlink triage). Returns boolean mask."""
    k = int(len(scores) * budget_frac); keep = np.zeros(len(scores), bool)
    if k: keep[np.argpartition(-np.asarray(scores), k - 1)[:k]] = True
    return keep

# ---- added drill round 26 (20 Dec): conformal intervals, fault isolation, Bayesian changepoint ----
def conformal_threshold(resid_cal, alpha=0.01, scale_cal=None):
    """Split conformal: |residual| (optionally / local scale) quantile with finite-sample correction.
    Coverage >= 1-alpha for exchangeable data, no Gaussian assumption. Returns q; interval = pred +- q*scale."""
    r = np.abs(np.asarray(resid_cal, float)); r = r / scale_cal if scale_cal is not None else r
    n = r.size; k = int(np.ceil((n + 1) * (1 - alpha))); return np.sort(r)[min(k, n) - 1]

def isolate_fault(Xtrain, x, method='conditional'):
    """Which channel is faulty in sample x? 'pca': largest squared reconstruction error (can SMEAR to healthy channels);
    'rbc': PCA reconstruction-based contribution e_j^2 / (I-P)_jj (fixes smearing, Alcala & Qin 2009 ‹U›);
    'conditional': for each channel j predict x_j from the others (linear regression on train), largest |z| residual."""
    Xtrain = np.asarray(Xtrain, float); mu, sd = Xtrain.mean(0), Xtrain.std(0); Z = (Xtrain - mu) / sd; z = (np.asarray(x) - mu) / sd
    if method == 'pca':
        U, S, Vt = np.linalg.svd(Z, full_matrices=False); k = int(np.searchsorted(np.cumsum(S**2) / np.sum(S**2), 0.95) + 1)
        P = Vt[:k].T @ Vt[:k]; e = z - z @ P; return int(np.argmax(e**2)), e**2
    if method == 'rbc':   # reconstruction-based contribution: normalise by how much of channel j lies in the residual space
        U, S, Vt = np.linalg.svd(Z, full_matrices=False); k = int(np.searchsorted(np.cumsum(S**2) / np.sum(S**2), 0.95) + 1)
        Q = np.eye(Z.shape[1]) - Vt[:k].T @ Vt[:k]; e = Q @ z; sc = e**2 / np.diag(Q); return int(np.argmax(sc)), sc
    sc = []
    for j in range(Z.shape[1]):
        o = np.delete(np.arange(Z.shape[1]), j); A = np.c_[Z[:, o], np.ones(len(Z))]
        w, *_ = np.linalg.lstsq(A, Z[:, j], rcond=None); res = Z[:, j] - A @ w
        sc.append(abs(z[j] - np.r_[z[o], 1] @ w) / res.std())
    return int(np.argmax(sc)), np.array(sc)

def bocpd_poisson(counts, hazard=1/1000, a0=1.0, b0=1.0, rmax=600):
    """Bayesian online changepoint detection (Adams & MacKay 2007) for Poisson counts per bin, Gamma(a0,b0) prior on rate.
    Returns P(run length small) per bin and MAP run length. No post-change rate needed (unlike CUSUM)."""
    from scipy.special import gammaln
    T = len(counts); R = np.zeros(rmax + 1); R[0] = 1.0; a = np.array([a0]); b = np.array([b0])
    p_cp = np.zeros(T); rl = np.zeros(T, int)
    for t, x in enumerate(counts):
        n = len(a)
        # negative binomial predictive
        lp = gammaln(a + x) - gammaln(a) - gammaln(x + 1) + a * np.log(b / (b + 1)) - x * np.log(b + 1)
        pred = np.exp(lp); g = R[:n] * pred * (1 - hazard); cp = np.sum(R[:n] * pred * hazard)
        newR = np.r_[cp, g][:rmax + 1]; newR /= newR.sum()
        a = np.r_[a0, a + x][:rmax + 1]; b = np.r_[b0, b + 1][:rmax + 1]; R = np.zeros(rmax + 1); R[:len(newR)] = newR
        rl[t] = int(np.argmax(newR)); p_cp[t] = newR[:10].sum()
    return p_cp, rl


# ---- R36: sim-to-flight shift, active learning, small-label CI ----
def gain_from_peak(x_ref, x_flight, bins=200, lo=None, hi=None):
    """Estimate multiplicative gain flight/ref from the mode of a reference
    population (e.g. MIP electrons). Returns gain. Uses log-space histogram mode."""
    lx, lf = np.log(np.asarray(x_ref)), np.log(np.asarray(x_flight))
    lo = min(lx.min(), lf.min()) if lo is None else lo
    hi = max(lx.max(), lf.max()) if hi is None else hi
    def mode(v):
        h, e = np.histogram(v, bins=bins, range=(lo, hi))
        k = np.convolve(h, np.ones(5) / 5, 'same').argmax()
        m0 = 0.5 * (e[k] + e[k + 1])          # coarse mode, then robust refine
        w = v[(v > m0 - 0.4) & (v < m0 + 0.4) & (v >= lo) & (v <= hi)]
        return float(np.median(w))
    return float(np.exp(mode(lf) - mode(lx)))


def active_learning(X, y, fit_predict_proba, budget, strategy='margin', n0=10, step=5,
                    seed=0, X_test=None, y_test=None, score=None):
    """Pool-based active learning. fit_predict_proba(Xl, yl, Xq) -> proba (n, C).
    strategy 'random' | 'margin' (smallest top1-top2). Returns list of (n_labels, score)."""
    rng = np.random.default_rng(seed)
    idx = list(rng.choice(len(X), n0, replace=False))
    hist = []
    while True:
        if score is not None:
            hist.append((len(idx), score(fit_predict_proba, X[idx], y[idx], X_test, y_test)))
        if len(idx) >= budget:
            return hist
        pool = np.setdiff1d(np.arange(len(X)), idx)
        if strategy == 'random' or len(set(y[idx])) < 2:
            pick = rng.choice(pool, step, replace=False)
        else:
            P = np.sort(fit_predict_proba(X[idx], y[idx], X[pool]), axis=1)
            margin = P[:, -1] - P[:, -2] if P.shape[1] > 1 else -P[:, -1]
            pick = pool[np.argsort(margin)[:step]]
        idx += list(pick)


def bootstrap_ci(y, s, thr, metric='recall', n=2000, alpha=0.05, seed=0):
    """Bootstrap CI of recall/precision at a fixed threshold. Few positives -> wide CI."""
    rng = np.random.default_rng(seed); y = np.asarray(y); s = np.asarray(s)
    def m(yy, ss):
        p = ss >= thr; tp = (p & (yy == 1)).sum()
        d = (yy == 1).sum() if metric == 'recall' else p.sum()
        return tp / d if d else np.nan
    v = np.array([m(y[i], s[i]) for i in (rng.integers(0, len(y), len(y)) for _ in range(n))])
    v = v[~np.isnan(v)]
    return m(y, s), float(np.quantile(v, alpha / 2)), float(np.quantile(v, 1 - alpha / 2))


# ---- R46: probability calibration + cost threshold, distillation ----
def ece(p, y, bins=10):
    """Expected calibration error (equal-width bins) + reliability table rows (p_mean, y_rate, n)."""
    p = np.asarray(p, float); y = np.asarray(y, float)
    k = np.minimum((p * bins).astype(int), bins - 1); rows = []; e = 0.0
    for b in range(bins):
        m = k == b
        if m.any():
            rows.append((p[m].mean(), y[m].mean(), int(m.sum())))
            e += m.mean() * abs(p[m].mean() - y[m].mean())
    return e, rows


def cost_threshold(c_fp, c_fn):
    """Bayes threshold on a CALIBRATED probability: alert if p > c_fp / (c_fp + c_fn)."""
    return c_fp / (c_fp + c_fn)


def expected_cost(y, p, thr, c_fp, c_fn):
    a = np.asarray(p) > thr; y = np.asarray(y).astype(bool)
    return (c_fp * (a & ~y).sum() + c_fn * (~a & y).sum()) / len(y)


def distill(teacher, student, X_unlab, X_lab=None, y_lab=None, soft=False):
    """Train student on teacher labels over a large unlabelled (or synthetic) set.
    soft=True: regress teacher probability (needs a regressor student)."""
    t = teacher.predict_proba(X_unlab)[:, 1] if soft else teacher.predict(X_unlab)
    X = X_unlab if X_lab is None else np.vstack([X_unlab, X_lab])
    y = t if X_lab is None else np.r_[t, y_lab]
    return student.fit(X, y)


# ---- R56: contaminated training (MCD), multiple testing (BH), grouped permutation importance ----
def robust_maha(Xtrain, X, support_fraction=0.75, seed=0):
    """Mahalanobis distance^2 with Minimum Covariance Determinant fit (robust to anomalies inside training).
    Returns (d2_robust, d2_classic)."""
    from sklearn.covariance import MinCovDet, EmpiricalCovariance
    mcd = MinCovDet(support_fraction=support_fraction, random_state=seed).fit(Xtrain)
    emp = EmpiricalCovariance().fit(Xtrain)
    return mcd.mahalanobis(X), emp.mahalanobis(X)


def bh_reject(p, q=0.05):
    """Benjamini-Hochberg FDR control: boolean reject mask."""
    p = np.asarray(p); n = len(p); o = np.argsort(p)
    ok = p[o] <= q * np.arange(1, n + 1) / n
    k = np.max(np.where(ok)[0]) + 1 if ok.any() else 0
    r = np.zeros(n, bool); r[o[:k]] = True
    return r


def group_permutation_importance(model, X, y, groups, score, n_rep=5, seed=0):
    """Permute whole groups of correlated columns together. groups: {name: [col idx]}.
    Returns {name: mean score drop}. Single-column permutation underestimates correlated features."""
    rng = np.random.default_rng(seed); base = score(y, model.predict(X)); out = {}
    for g, cols in groups.items():
        drops = []
        for _ in range(n_rep):
            Xp = X.copy(); idx = rng.permutation(len(X)); Xp[:, cols] = X[idx][:, cols]
            drops.append(base - score(y, model.predict(Xp)))
        out[g] = float(np.mean(drops))
    return out

# --- drill R66 (AI cycle 7): noisy labels, sim->flight covariate shift, unsupervised population count ---
def confident_learning(X, y, make_model, cv=5, seed=0):
    """Find likely label errors (Northcutt confident learning, simple form): out-of-fold probabilities, per-class
    threshold t_k = mean p_k over samples labelled k; flag i if some other class j has p_j >= t_j and p_j > p_y.
    Returns (flag mask, estimated noise rate)."""
    import numpy as np
    from sklearn.model_selection import cross_val_predict
    P = cross_val_predict(make_model(), X, y, cv=cv, method='predict_proba')
    K = P.shape[1]; t = np.array([P[y == k, k].mean() for k in range(K)])
    above = P >= t; above[np.arange(len(y)), y] = False
    other = np.where(above, P, -1).max(1)
    flag = other > P[np.arange(len(y)), y]
    return flag, flag.mean()

def shift_weights(X_src, X_tgt, make_clf, clip=20.0):
    """Covariate shift: train domain classifier (src=0, tgt=1); w(x) = p/(1-p) * n_src/n_tgt (clipped).
    Also returns effective sample size (sum w)^2 / sum w^2 and the domain AUC (0.5 = no shift)."""
    import numpy as np
    from sklearn.model_selection import cross_val_predict
    from sklearn.metrics import roc_auc_score
    X = np.vstack([X_src, X_tgt]); d = np.r_[np.zeros(len(X_src)), np.ones(len(X_tgt))]
    p = cross_val_predict(make_clf(), X, d, cv=5, method='predict_proba')[:, 1]
    ps = np.clip(p[:len(X_src)], 1e-6, 1 - 1e-6)
    w = np.minimum(ps / (1 - ps) * len(X_src) / len(X_tgt), clip)
    return w, w.sum()**2 / (w**2).sum(), roc_auc_score(d, p)

def gmm_bic_select(X, kmax=6, seed=0):
    """Choose number of populations by BIC with full-covariance GMMs. Returns (best_k, {k: bic}, model)."""
    from sklearn.mixture import GaussianMixture
    bic = {}; best = None
    for k in range(1, kmax + 1):
        g = GaussianMixture(k, covariance_type='full', n_init=3, random_state=seed).fit(X); bic[k] = g.bic(X)
        if best is None or bic[k] < bic[best[0]]: best = (k, g)
    return best[0], bic, best[1]

# --- drill R76 (AI cycle 8): label shift (BBSE), adaptive conformal (ACI), nested CV optimism ---
def bbse_priors(C_val, y_val_pred_probs_or_preds, target_preds, K):
    """Black-Box Shift Estimation (Lipton 2018). C[i,j] = P(pred=i, y=j) on labelled source val; mu = P(pred=i) on target.
    Solve C w = mu -> w_j = q(y=j)/p(y=j) (clip >= 0). Returns (w, target priors q)."""
    import numpy as np
    mu = np.bincount(target_preds, minlength=K) / len(target_preds)
    w = np.clip(np.linalg.lstsq(C_val, mu, rcond=None)[0], 0, None)
    p = C_val.sum(0); q = w * p; return w, q / q.sum()

def confusion_joint(y, pred, K):
    import numpy as np
    C = np.zeros((K, K))
    for t, p_ in zip(y, pred): C[p_, t] += 1
    return C / len(y)

def aci_intervals(pred, y, scores_init, alpha=0.1, gamma=0.005, win=500):
    """Adaptive Conformal Inference (Gibbs & Candes 2021): alpha_t += gamma*(alpha - err_t); interval = pred ± quantile
    of recent |residuals| at level 1-alpha_t. Returns (covered bool array, widths)."""
    import numpy as np
    hist = list(scores_init); a = alpha; cov = np.empty(len(y), bool); wid = np.empty(len(y))
    for t in range(len(y)):
        level = min(max(1 - a, 0.0), 1.0); r = np.array(hist[-win:])
        q = np.inf if level >= 1 else np.quantile(r, level)
        e = abs(y[t] - pred[t]); cov[t] = e <= q; wid[t] = 2 * q
        a += gamma * (alpha - (0 if cov[t] else 1)); hist.append(e)
    return cov, wid
