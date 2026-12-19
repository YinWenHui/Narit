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
