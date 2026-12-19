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
