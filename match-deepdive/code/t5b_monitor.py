"""Topic 5b: long-term channel diagnostics = pedestal stability, gain variation, per-channel occupancy
(ASR Sec 4.4 names exactly these three as future ground-software tools). Design below is INFERRED and tested on a
simulation: 64 DSSD channels, 30 days, 10-min HK cadence, 2-h orbit thermal cycle (orbit period from ASR),
event rate from ICRC (0.034 cps total), gain tracked with the onboard test-pulse injector (ASR Sec 3.1).
"""
import numpy as np
from sklearn.ensemble import IsolationForest
from paper_data import TABLE2_BASELINE, ICRC_RATES

DT_MIN = 10; DAYS = 30; N = DAYS*24*60//DT_MIN; NCH = 64; TRAIN_DAYS = 5
FAULTS = {7: ("pedestal_step", 10.0), 22: ("gain_drift", 15.0), 40: ("hot_strip", 20.0), 55: ("dead", 25.0)}

def simulate(seed=11):
    rng = np.random.default_rng(seed)
    t_day = np.arange(N)*DT_MIN/1440
    T = 10 + 8*np.sin(2*np.pi*t_day*24/2.0) + 3*np.sin(2*np.pi*t_day/27.3)     # orbit (2 h) + lunar month
    base = np.concatenate([TABLE2_BASELINE[l] for l in ("L1", "L2", "L6", "L7")])
    kT = rng.normal(0.6, 0.1, NCH)                     # ADC per degC pedestal coefficient (assumed)
    gT = rng.normal(-0.002, 0.0003, NCH)               # relative gain per degC (assumed, SiPM/ASIC-like)
    ped = base[None, :] + kT[None, :]*(T[:, None] - 10) + rng.normal(0, 0.3, (N, NCH))   # 10-min mean pedestal
    noise = np.full((N, NCH), 2.9) + rng.normal(0, 0.05, (N, NCH))
    pulse = 1000*(1 + gT[None, :]*(T[:, None] - 10)) + rng.normal(0, 1.0, (N, NCH))      # test-pulse amplitude, ADC
    lam = ICRC_RATES["e"] + ICRC_RATES["p"] + ICRC_RATES["alpha"]
    lam_ch = lam*2*DT_MIN*60/16                        # ~2 strips per layer per event, 16 ch per layer
    occ = rng.poisson(lam_ch, (N, NCH)).astype(float)
    for c, (kind, d0) in FAULTS.items():
        m = t_day >= d0
        if kind == "pedestal_step": ped[m, c] += 6.0
        if kind == "gain_drift": pulse[m, c] *= 1 - 0.004*(t_day[m] - d0)
        if kind == "hot_strip": occ[m, c] = rng.poisson(lam_ch*4, m.sum())
        if kind == "dead": occ[m, c] = 0; noise[m, c] = 0.8; ped[m, c] = base[c] - 40
    return t_day, T, ped, noise, pulse, occ

def temp_residual(y, T, train):
    """per-channel linear model y = a + b*T on the training window; return standardised residual."""
    X = np.c_[np.ones(train.sum()), T[train]]
    coef, *_ = np.linalg.lstsq(X, y[train], rcond=None)
    r = y - (coef[0] + coef[1:]*T[:, None] if y.ndim == 2 else 0)
    sd = r[train].std(0)
    return r/sd

def cusum_alarm(z, k=1.0, h=10.0):
    """two-sided CUSUM on standardised residuals. returns first alarm index per channel (or -1)."""
    n, m = z.shape; sp = np.zeros(m); sn = np.zeros(m); first = np.full(m, -1)
    for i in range(n):
        sp = np.maximum(0, sp + z[i] - k); sn = np.maximum(0, sn - z[i] - k)
        hit = ((sp > h) | (sn > h)) & (first < 0); first[hit] = i
    return first

def occupancy_daily(occ, t_day):
    d = np.floor(t_day).astype(int); daily = np.array([occ[d == i].sum(0) for i in range(DAYS)])
    exp = np.median(daily, axis=1, keepdims=True)                     # fleet median as expectation
    z = (daily - exp)/np.sqrt(np.maximum(exp, 1))                     # Poisson z
    return daily, z

def evaluate(first_idx, t_day, label):
    out = {}
    for c in range(NCH):
        if first_idx[c] >= 0:
            out[c] = round(float(t_day[first_idx[c]]), 2)
    tp = {c: out.get(c) for c in FAULTS if c in out and out[c] >= FAULTS[c][1]}
    fp = {c: d for c, d in out.items() if c not in FAULTS or d < FAULTS[c][1]}
    return dict(method=label, detected=tp, false_alarms=fp)

def main():
    t_day, T, ped, noise, pulse, occ = simulate()
    train = t_day < TRAIN_DAYS
    zped = temp_residual(ped, T, train)
    zpul = temp_residual(pulse, T, train)
    # naive: fixed limits on raw pedestal (+-5 ADC around training mean) -> thermal cycle causes alarms
    raw_dev = np.abs(ped - ped[train].mean(0))
    first_naive = np.array([np.argmax(raw_dev[:, c] > 5) if (raw_dev[:, c] > 5).any() else -1 for c in range(NCH)])
    res = [evaluate(first_naive, t_day, "naive fixed limit on pedestal"),
           evaluate(cusum_alarm(zped), t_day, "pedestal: T-regression + CUSUM"),
           evaluate(cusum_alarm(zpul), t_day, "gain (test pulse): T-regression + CUSUM")]
    daily, zocc = occupancy_daily(occ, t_day)
    first_occ = np.array([np.argmax(np.abs(zocc[:, c]) > 5) if (np.abs(zocc[:, c]) > 5).any() else -1 for c in range(NCH)])
    res.append(dict(method="occupancy: daily Poisson z vs fleet median (|z|>5)",
                    detected={c: int(first_occ[c]) for c in FAULTS if first_occ[c] >= 0},
                    false_alarms={c: int(first_occ[c]) for c in range(NCH) if first_occ[c] >= 0 and c not in FAULTS}))
    # multivariate daily features -> Isolation Forest trained on the first 5 days
    d = np.floor(t_day).astype(int)
    feats = []
    for i in range(DAYS):
        m = d == i
        feats.append(np.stack([zped[m].mean(0), noise[m].mean(0), zpul[m].mean(0), zocc[i]], 1))
    F = np.array(feats)                                             # (days, ch, 4)
    iso = IsolationForest(n_estimators=300, contamination="auto", random_state=0).fit(F[:TRAIN_DAYS].reshape(-1, 4))
    score = -iso.score_samples(F.reshape(-1, 4)).reshape(DAYS, NCH)
    thr = score[:TRAIN_DAYS].max()*1.05          # 5% above the worst training score
    first_if = np.array([np.argmax(score[:, c] > thr) if (score[:, c] > thr).any() else -1 for c in range(NCH)])
    res.append(dict(method="Isolation Forest on daily [ped_resid, noise, pulse_resid, occ_z]",
                    detected={c: int(first_if[c]) for c in FAULTS if first_if[c] >= 0},
                    false_alarms={c: int(first_if[c]) for c in range(NCH) if first_if[c] >= 0 and c not in FAULTS}))
    tr = F[:TRAIN_DAYS].reshape(-1, 4); med = np.median(tr, 0); mad = 1.4826*np.median(np.abs(tr - med), 0)
    zmax = np.abs((F - med)/mad).max(2)                             # (days, ch)
    first_rz = np.array([np.argmax(zmax[:, c] > 10) if (zmax[:, c] > 10).any() else -1 for c in range(NCH)])
    res.append(dict(method="robust-z (median/MAD of training days) on same 4 features, any |z|>10",
                    detected={c: int(first_rz[c]) for c in FAULTS if first_rz[c] >= FAULTS[c][1]},
                    false_alarms={c: int(first_rz[c]) for c in range(NCH) if first_rz[c] >= 0 and (c not in FAULTS or first_rz[c] < FAULTS[c][1])}))
    print("faults injected (channel: kind, start day):", FAULTS)
    print("expected hits per channel per day:", round(float(np.median(daily)), 1))
    for r in res:
        print(f"- {r['method']}\n    detected {r['detected']}\n    false alarms {len(r['false_alarms'])} {dict(list(r['false_alarms'].items())[:6])}")
    return res

if __name__ == "__main__":
    main()
