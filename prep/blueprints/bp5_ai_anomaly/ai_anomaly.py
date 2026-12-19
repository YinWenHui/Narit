"""B5 Space-AI anomaly detection blueprint: 7 methods on the same synthetic MATCH-like HK day, one scoreboard.
Train on a NOMINAL day (seed 11, no anomalies), test on a FAULTY day (seed 7, 6 injected anomalies).
  python ai_anomaly.py            -> scoreboard (event recall per anomaly type, false-alarm events, delay) + plot
  python ai_anomaly.py --no-lstm  -> skip the PyTorch model (if torch is not installed)
Methods
  M1 limit check                         (what every spacecraft already has)
  M2 rolling robust z (median/MAD)       (spikes, dips, bursts; robust to orbit cycle)
  M3 CUSUM on orbit-baseline residual    (slow drifts)
  M4 stuck / flat-line detector          (frozen sensor)
  M5 Isolation Forest, multivariate      (unknown point anomalies across channels)
  M6 PCA reconstruction error            (broken correlations between channels)
  M7 Telemanom-style LSTM forecaster + nonparametric dynamic threshold (Hundman et al., KDD 2018)
  M8 onboard-light: int16 fixed-point AR(4) residual per channel (MCU/FPGA-friendly)
  FDIR: persistence (N-of-M) confirmation -> isolation -> recovery action table
All numbers are synthetic; they show method behaviour, not MATCH performance.
"""
import os, sys, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "common"))
import synth

CH = list(synth.CHANNELS)


def load():
    _, tr, _, _ = synth.hk(seed=11, clean=True)
    t, te, lab, an = synth.hk(seed=7)
    return np.column_stack([tr[c] for c in CH]), np.column_stack([te[c] for c in CH]), t, lab, an


# ------------------------------------------------------------------ helpers
def rolling_median(x, w):
    pad = np.pad(x, (w // 2, w // 2), mode="edge")
    return np.median(np.lib.stride_tricks.sliding_window_view(pad, w), axis=1)


def mad(x): return 1.4826 * np.median(np.abs(x - np.median(x))) + 1e-12


def orbit_baseline(train_col, n_test, period=int(synth.ORBIT_S / 10)):
    """Mean nominal profile per orbit phase from training data (onboard: a lookup table)."""
    ph = np.arange(len(train_col)) % period
    prof = np.array([train_col[ph == p].mean() for p in range(period)])
    return prof[np.arange(n_test) % period]


# ------------------------------------------------------------------ methods: each returns bool flags [n, n_ch]
def m1_limit(X, **_):
    lo = np.array([synth.CHANNELS[c][1] for c in CH]); hi = np.array([synth.CHANNELS[c][2] for c in CH])
    return (X < lo) | (X > hi)


def m2_robust_z(X, k=6.0, w=31, **_):
    F = np.zeros_like(X, bool)
    for j in range(X.shape[1]):
        r = X[:, j] - rolling_median(X[:, j], w); F[:, j] = np.abs(r) / mad(r) > k
    return F


def m3_cusum(X, Xtr, k=0.5, h=40.0, **_):
    """Two-sided CUSUM on residual vs orbit-phase baseline learned from the nominal day.
    Count-rate channel excluded (Poisson + science events; use rate-onset test instead)."""
    F = np.zeros_like(X, bool)
    for j, c in enumerate(CH):
        if c == "count_rate": continue
        base = orbit_baseline(Xtr[:, j], len(X)); sd = (Xtr[:, j] - orbit_baseline(Xtr[:, j], len(Xtr))).std()
        z = (X[:, j] - base) / sd; sp = sn = 0.0
        for i, v in enumerate(z):
            sp = max(0, sp + v - k); sn = max(0, sn - v - k)
            if sp > h or sn > h: F[i, j] = True; sp = sn = 0.0       # alarm, then restart
    return F


def m4_stuck(X, n=20, **_):
    F = np.zeros_like(X, bool)
    for j in range(X.shape[1]):
        run = 0
        for i in range(1, len(X)):
            run = run + 1 if X[i, j] == X[i - 1, j] else 0
            if run >= n - 1: F[i - run:i + 1, j] = True
    return F


def features(X, Xtr):
    """Per-channel residual vs orbit baseline + first difference, standardised on the nominal day."""
    R = np.column_stack([X[:, j] - orbit_baseline(Xtr[:, j], len(X)) for j in range(X.shape[1])])
    Rtr = np.column_stack([Xtr[:, j] - orbit_baseline(Xtr[:, j], len(Xtr)) for j in range(X.shape[1])])
    D, Dtr = np.diff(X, axis=0, prepend=X[:1]), np.diff(Xtr, axis=0, prepend=Xtr[:1])
    Ftr = np.hstack([Rtr, Dtr]); F = np.hstack([R, D]); mu, sd = Ftr.mean(0), Ftr.std(0) + 1e-9
    return (F - mu) / sd, (Ftr - mu) / sd


def m5_iforest(X, Xtr, q=0.9995, **_):
    from sklearn.ensemble import IsolationForest
    F, Ftr = features(X, Xtr)
    m = IsolationForest(n_estimators=200, random_state=0).fit(Ftr)
    thr = np.quantile(-m.score_samples(Ftr), q)                  # threshold = 99.95 % of nominal scores
    s = -m.score_samples(F) > thr
    return np.repeat(s[:, None], X.shape[1], 1)                  # multivariate: no channel attribution


def m6_pca(X, Xtr, n_comp=3, q=0.9999, **_):
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-9
    Z, Ztr = (X - mu) / sd, (Xtr - mu) / sd
    _, _, Vt = np.linalg.svd(Ztr, full_matrices=False); P = Vt[:n_comp].T
    err = lambda A: ((A - A @ P @ P.T) ** 2)
    e_tr, e = err(Ztr), err(Z)
    thr = np.quantile(e_tr.sum(1), q)
    flag = e.sum(1) > thr
    en = e / e_tr.mean(0)                                          # error relative to each channel's nominal error
    F = np.zeros_like(X, bool); F[np.where(flag)[0], en[flag].argmax(1)] = True   # isolation: largest relative error
    return F


# ---- M7 Telemanom-style -------------------------------------------------
def dynamic_threshold(e, z_range=np.arange(2.5, 12.5, 0.5), min_len=1):
    """Hundman et al. 2018 nonparametric threshold: pick eps = mean + z*std that maximises
    (dMean/mean + dStd/std) / (#anomalous points + #sequences^2)."""
    mu, sd = e.mean(), e.std() + 1e-12; best, best_eps = -np.inf, mu + z_range[-1] * sd
    for z in z_range:
        eps = mu + z * sd; below = e[e < eps]; above = e >= eps
        if not above.any() or len(below) < 2: continue
        seqs = np.sum(np.diff(np.r_[0, above.astype(int)]) == 1)
        score = ((mu - below.mean()) / mu + (sd - below.std()) / sd) / (above.sum() + seqs ** 2)
        if score > best: best, best_eps = score, eps
    return best_eps


def prune(e, flags, p=0.13):
    """Telemanom pruning: drop anomalous sequences whose max error is within p of the next highest (keeps clear outliers)."""
    idx = np.where(flags)[0]
    if not len(idx): return flags
    cuts = np.split(idx, np.where(np.diff(idx) > 1)[0] + 1)
    mx = sorted([(e[c].max(), k) for k, c in enumerate(cuts)], reverse=True)
    normal_max = e[~flags].max() if (~flags).any() else 0
    vals = [m for m, _ in mx] + [normal_max]; keep = set()
    for i in range(len(mx)):
        if (vals[i] - vals[i + 1]) / vals[i] > p: keep |= {k for _, k in mx[:i + 1]}
    out = np.zeros_like(flags)
    for k in keep: out[cuts[k]] = True
    return out


def m7_lstm(X, Xtr, win=30, epochs=12, hidden=32, seed=0, smooth=0.2, **_):
    import torch, torch.nn as nn
    torch.manual_seed(seed); np.random.seed(seed)
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-9
    Z, Ztr = ((X - mu) / sd).astype(np.float32), ((Xtr - mu) / sd).astype(np.float32)
    def windows(A):
        W = np.lib.stride_tricks.sliding_window_view(A, (win, A.shape[1]))[:, 0]
        return torch.tensor(W[:-1].copy()), torch.tensor(A[win:].copy())
    xtr, ytr = windows(Ztr); xte, yte = windows(Z)

    class Net(nn.Module):
        def __init__(s):
            super().__init__(); s.l = nn.LSTM(X.shape[1], hidden, batch_first=True); s.o = nn.Linear(hidden, X.shape[1])
        def forward(s, x): return s.o(s.l(x)[0][:, -1])
    net = Net(); opt = torch.optim.Adam(net.parameters(), 3e-3); lossf = nn.MSELoss()
    n_val = len(xtr) // 5; idx = np.arange(len(xtr) - n_val)
    for ep in range(epochs):
        np.random.shuffle(idx); net.train()
        for b in range(0, len(idx), 128):
            j = idx[b:b + 128]; opt.zero_grad(); loss = lossf(net(xtr[j]), ytr[j]); loss.backward(); opt.step()
    net.eval()
    with torch.no_grad():
        e = (net(xte) - yte).abs().numpy()
        val_loss = float(lossf(net(xtr[-n_val:]), ytr[-n_val:]))
    F = np.zeros_like(X, bool)
    for j in range(X.shape[1]):
        es = np.zeros(len(e)); acc = e[0, j]
        for i, v in enumerate(e[:, j]): acc = smooth * v + (1 - smooth) * acc; es[i] = acc   # EWMA smoothing
        fl = es >= dynamic_threshold(es); F[win:, j] = prune(es, fl)
    m7_lstm.val_loss = val_loss
    return F


# ---- M8 onboard-light ---------------------------------------------------
def m8_onboard_ar(X, Xtr, p=4, k=8, **_):
    """AR(p) one-step predictor fitted on the ground, coefficients quantised to Q12 int16;
    onboard runs integer multiply-add only (p MACs per channel per sample) + |residual| > k*sigma_train."""
    F = np.zeros_like(X, bool)
    for j in range(X.shape[1]):
        s = Xtr[:, j]; sc = 100.0                                   # 0.01 engineering-unit LSB (assumed)
        A = np.column_stack([s[p - i - 1:len(s) - i - 1] for i in range(p)]); y = s[p:]
        c = np.linalg.lstsq(np.c_[A, np.ones(len(A))], y, rcond=None)[0]
        q = np.round(c[:p] * 4096).astype(np.int32); q0 = int(round(c[p] * sc))
        def predict_int(v):                                         # what the MCU does
            vi = np.round(v * sc).astype(np.int64)
            out = np.zeros(len(v), np.int64)
            for i in range(p, len(v)): out[i] = (int(np.dot(q, vi[i - p:i][::-1])) >> 12) + q0
            return out, vi
        ptr, vtr = predict_int(s); sig = np.std((vtr - ptr)[p:]) + 1
        pt, vt = predict_int(X[:, j]); F[p:, j] = (np.abs(vt - pt)[p:]) > k * sig
    return F


# ------------------------------------------------------------------ evaluation
def events_from(flag, gap=6):
    idx = np.where(flag)[0]
    if not len(idx): return []
    cuts = np.split(idx, np.where(np.diff(idx) > gap)[0] + 1); return [(c[0], c[-1]) for c in cuts]


def evaluate(F, anomalies, margin=30):
    """Event-level: anomaly detected if any flag (any channel) in [start, end+margin]. False alarm = flagged event
    overlapping no anomaly window. Delay = first flag - start (samples of 10 s)."""
    anyf = F.any(1); res = {}
    for kind, ch, a, b in anomalies:
        hit = np.where(anyf[a:b + margin + 1])[0]
        res[kind] = int(hit[0]) if len(hit) else None
    ev = events_from(anyf)
    fa = sum(1 for s, e in ev if not any(s <= b + margin and e >= a for _, _, a, b in anomalies))
    return res, fa


class FDIR:
    """Detection -> confirmation (N of M) -> isolation (channel) -> recovery (action table). ASSUMED actions."""
    ACTIONS = {"bus_V": "switch to redundant power line / load-shed heaters", "hv_bias_V": "ramp HV down, flag science data invalid",
               "temp_det_C": "check heater; if drift persists use cold-redundant sensor", "temp_elec_C": "reduce duty cycle",
               "current_A": "latch-up check: power-cycle payload (SEL protection)", "count_rate": "science event: raise SEP alert, not a fault"}

    def __init__(self, n=2, m=5, clear=60): self.n, self.m, self.clear = n, m, clear

    def run(self, F, t):
        """Per channel: NOMINAL -> (N of last M samples flagged) -> ALARM, action logged once;
        ALARM -> NOMINAL after `clear` quiet samples (10 min). Single-sample flags never trigger an action."""
        log = []; state = np.zeros(F.shape[1], bool); quiet = np.zeros(F.shape[1], int)
        for i in range(len(F)):
            for j in range(F.shape[1]):
                w = F[max(0, i - self.m + 1):i + 1, j]; quiet[j] = 0 if F[i, j] else quiet[j] + 1
                if not state[j] and w.sum() >= self.n:
                    state[j] = True; log.append(dict(t=float(t[i]), channel=CH[j], action=self.ACTIONS[CH[j]]))
                elif state[j] and quiet[j] >= self.clear:
                    state[j] = False
        return log


METHODS = [("M1 limit", m1_limit), ("M2 robust z", m2_robust_z), ("M3 CUSUM drift", m3_cusum), ("M4 stuck", m4_stuck),
           ("M5 IsolationForest", m5_iforest), ("M6 PCA recon", m6_pca), ("M7 LSTM Telemanom", m7_lstm), ("M8 onboard AR int16", m8_onboard_ar)]


def scoreboard(use_lstm=True, verbose=True):
    Xtr, X, t, lab, an = load(); rows = {}; flags = {}
    for name, fn in METHODS:
        if "LSTM" in name and not use_lstm: continue
        F = fn(X, Xtr=Xtr); flags[name] = F; rows[name] = evaluate(F, an)
    kinds = [a[0] for a in an]
    if verbose:
        print(f"{'method':22s}" + "".join(f"{k:>11s}" for k in kinds) + "   false-alarm events")
        for name, (res, fa) in rows.items():
            print(f"{name:22s}" + "".join(f"{('d=' + str(res[k])) if res[k] is not None else '-':>11s}" for k in kinds) + f"   {fa}")
        print("cells: d = detection delay in samples (10 s each) after anomaly start; '-' = missed")
    return rows, flags, (Xtr, X, t, lab, an)


def plot(flags, data, path):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    Xtr, X, t, lab, an = data; h = t / 3600
    fig, ax = plt.subplots(len(CH), 1, figsize=(12, 13), sharex=True)
    show = ["M2 robust z", "M3 CUSUM drift", "M6 PCA recon", "M7 LSTM Telemanom"]
    for j, c in enumerate(CH):
        ax[j].plot(h, X[:, j], lw=.6, color="#4e79a7"); ax[j].set_ylabel(f"{c}\n[{synth.CHANNELS[c][0]}]", fontsize=8)
        for kind, ch, a, b in an:
            if ch == c: ax[j].axvspan(h[a], h[min(b, len(h) - 1)] + .05, color="orange", alpha=.3)
        for k, m in enumerate(show):
            if m in flags:
                i = np.where(flags[m][:, j])[0]; ax[j].plot(h[i], X[i, j], "o", ms=2.5, label=m if j == 0 else None, color=f"C{k + 1}")
    ax[0].legend(fontsize=7, ncol=4, loc="upper right"); ax[-1].set_xlabel("time [h], synthetic day; orange = injected anomaly")
    fig.suptitle("B5: anomaly detectors on synthetic MATCH-like HK (train: nominal day, test: faulty day)")
    fig.tight_layout(); fig.savefig(path, dpi=110); plt.close(fig)


if __name__ == "__main__":
    rows, flags, data = scoreboard(use_lstm="--no-lstm" not in sys.argv)
    if "M7 LSTM Telemanom" in flags: print(f"LSTM validation MSE (standardised) = {m7_lstm.val_loss:.4f}")
    per_ch = flags["M1 limit"] | flags["M2 robust z"] | flags["M3 CUSUM drift"] | flags["M4 stuck"]
    res, fa = evaluate(per_ch | flags["M6 PCA recon"], data[4]); print("FUSED M1+M2+M3+M4 (+M6 system):", res, "false alarms:", fa)
    log = FDIR().run(per_ch, data[2])                                   # isolation uses per-channel detectors only
    print(f"FDIR actions ({len(log)}):"); [print("  ", f"t={x['t']/3600:5.2f} h", x["channel"], "->", x["action"]) for x in log]
    sys_only = [e for e in events_from(flags["M6 PCA recon"].any(1)) if not per_ch[e[0]:e[1] + 31].any()]
    print(f"PCA system-level warnings with no per-channel confirmation (send to ops review): {len(sys_only)}")
    plot(flags, data, os.path.join(HERE, "b5_detectors.png"))
    json.dump({k: {"detected": v[0], "false_alarm_events": v[1]} for k, v in rows.items()}, open(os.path.join(HERE, "b5_scoreboard.json"), "w"), indent=1, default=int)
    print("wrote b5_detectors.png, b5_scoreboard.json")
