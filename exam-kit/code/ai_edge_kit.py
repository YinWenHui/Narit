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
