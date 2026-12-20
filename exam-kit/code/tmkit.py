"""
tmkit.py - NARIT written-test toolkit (telemetry, anomaly/FDIR, detector signals).
One file, numpy/pandas/scipy/matplotlib/sklearn only. Tested 2026-12-19.

Quick use (Colab / Jupyter / python):
    from tmkit import *
    df = parse_values(TEXT)                 # paste any table/list from the exam
    plot_ts(df, limits={"temp_C": (-20, 50)}, save="out.png")
    flags = detect_all(df["temp_C"])         # limit + zscore + MAD + roc + cusum
    print(metrics(y_true, y_pred))

Every function has a docstring with the formula, so answers can quote it.
"""
from __future__ import annotations
import io, re, math
import numpy as np
import pandas as pd

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except Exception:  # plotting optional
    plt = None

# --------------------------------------------------------------------------
# 1. INPUT: turn whatever the exam gives into a DataFrame
# --------------------------------------------------------------------------
def parse_values(text: str, time_col: str | None = None) -> pd.DataFrame:
    """Parse pasted values: CSV, TSV, space table, or a bare list '1, 2, 3'.
    - Header row is auto-detected (non-numeric first row).
    - A column named time/timestamp/t/utc is parsed to datetime (or kept numeric).
    """
    text = text.strip()
    lines = [l for l in text.splitlines() if l.strip()]
    if len(lines) == 1:  # bare list
        nums = [float(x) for x in re.split(r"[,\s;]+", lines[0]) if x]
        return pd.DataFrame({"t": np.arange(len(nums)), "value": nums})
    sep = "," if "," in lines[0] else ("\t" if "\t" in lines[0] else r"\s+")
    first = re.split(sep if sep != r"\s+" else r"\s+", lines[0].strip())
    has_header = any(_not_number(x) for x in first)
    df = pd.read_csv(io.StringIO("\n".join(lines)), sep=sep, engine="python",
                     header=0 if has_header else None)
    if not has_header:
        df.columns = ["t"] + [f"v{i}" for i in range(1, df.shape[1])] if df.shape[1] > 1 else ["value"]
    df.columns = [str(c).strip() for c in df.columns]
    tc = time_col or next((c for c in df.columns if c.lower() in
                           ("time", "timestamp", "t", "utc", "datetime", "date")), None)
    if tc is not None and not pd.api.types.is_numeric_dtype(df[tc]):   # pandas>=3 uses StringDtype, not object
        try:
            df[tc] = pd.to_datetime(df[tc])
        except Exception:
            pass
    for c in df.columns:   # bank fix 2026-12-19: '---', 'NaN', 'n/a', '' in a numeric column -> NaN (else column is text and is not plotted)
        if c == tc or pd.api.types.is_numeric_dtype(df[c]): continue
        v = pd.to_numeric(df[c].astype(str).str.strip(), errors="coerce")
        if v.notna().mean() >= 0.6: df[c] = v
    return df

def _not_number(x: str) -> bool:
    try:
        float(x); return False
    except ValueError:
        return True

def time_axis(df: pd.DataFrame):
    """Return (x, name) for the time column if present, else the index."""
    for c in df.columns:
        if c.lower() in ("time", "timestamp", "t", "utc", "datetime", "date"):
            return df[c], c
    return pd.Series(df.index, index=df.index), "index"

# --------------------------------------------------------------------------
# 2. PLOTS
# --------------------------------------------------------------------------
def plot_ts(df, cols=None, limits: dict | None = None, flags: dict | None = None,
            title="Telemetry", save: str | None = "plot.png", subplots=True):
    """Time-series plot. limits={'col': (lo, hi)} draws red dashed limit lines.
    flags={'col': bool_array} marks anomalies as red x."""
    x, xname = time_axis(df)
    cols = cols or [c for c in df.columns if c != xname and np.issubdtype(df[c].dtype, np.number)]
    n = len(cols) if subplots else 1
    fig, axes = plt.subplots(n, 1, figsize=(10, 2.6 * n), sharex=True, squeeze=False)
    for i, c in enumerate(cols):
        ax = axes[i if subplots else 0, 0]
        ax.plot(x, df[c], lw=1.2, label=c)
        if limits and c in limits:
            lo, hi = limits[c]
            if lo is not None: ax.axhline(lo, color="r", ls="--", lw=1, label=f"low {lo}")
            if hi is not None: ax.axhline(hi, color="r", ls="--", lw=1, label=f"high {hi}")
        if flags and c in flags:
            m = np.asarray(flags[c], bool)
            ax.scatter(np.asarray(x)[m], df[c].values[m], color="r", marker="x", zorder=3, label="anomaly")
        ax.set_ylabel(c); ax.grid(alpha=.3); ax.legend(loc="upper right", fontsize=8)
    axes[0, 0].set_title(title); axes[-1, 0].set_xlabel(xname)
    fig.tight_layout()
    if save: fig.savefig(save, dpi=130)
    return fig

def plot_hist(values, bins=100, title="Histogram", xlabel="ADC / energy", save="hist.png", fits=()):
    """Histogram; fits = list of fit_peak() results to overlay (rescaled to this bin width)."""
    fig, ax = plt.subplots(figsize=(8, 4))
    h, e, _ = ax.hist(values, bins=bins, histtype="step", lw=1.3, label="data"); bw = e[1] - e[0]
    for i, r in enumerate(fits or []):
        xx = np.linspace(*r["range"], 400)
        ax.plot(xx, r["func"](xx, *r["params"]) * bw / r["bw"], "-", lw=1.8,
                label=f"fit {i+1}: peak {r['mu']:.1f}, R {r['resolution_pct']:.2f}%")
    ax.legend(fontsize=8); ax.set_title(title); ax.set_xlabel(xlabel); ax.set_ylabel("counts"); ax.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(save, dpi=130) if save else None
    return fig

def plot_scatter(x, y, c=None, title="", xlabel="x", ylabel="y", logx=False, logy=False, save="scatter.png"):
    """Scatter (e.g. dE vs E for particle ID). c = class labels -> colors."""
    fig, ax = plt.subplots(figsize=(6, 5))
    sc = ax.scatter(x, y, c=c, s=6, cmap="tab10")
    if logx: ax.set_xscale("log")
    if logy: ax.set_yscale("log")
    ax.set_xlabel(xlabel); ax.set_ylabel(ylabel); ax.set_title(title); ax.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(save, dpi=130) if save else None
    return fig

def plot_heatmap(mat, title="", xlabel="strip X", ylabel="strip Y", save="heatmap.png"):
    """2D hitmap e.g. DSSD X-strip vs Y-strip counts."""
    fig, ax = plt.subplots(figsize=(5, 4.5))
    im = ax.imshow(mat, origin="lower", cmap="viridis"); fig.colorbar(im, ax=ax, label="counts")
    ax.set_xlabel(xlabel); ax.set_ylabel(ylabel); ax.set_title(title)
    fig.tight_layout(); fig.savefig(save, dpi=130) if save else None
    return fig

# --------------------------------------------------------------------------
# 3. STATS / PREP
# --------------------------------------------------------------------------
def summary(df) -> pd.DataFrame:
    """count, mean, std, min, max, missing, plus sample rate guess."""
    s = df.describe().T
    s["missing"] = df.isna().sum()
    return s

def resample_fill(df, rule="1s", time_col="time", how="mean", fill="interpolate", max_gap=None):
    """Regularise irregular telemetry: resample + fill gaps (interpolate/ffill).
    max_gap (e.g. '5s'): do NOT invent data inside a gap longer than max_gap (left NaN -> plot breaks)."""
    d = df.set_index(time_col).resample(rule).agg(how)
    f = d.interpolate(limit_area="inside") if fill == "interpolate" else d.ffill()
    if max_gap is not None:
        for t0, t1, _ in find_gaps(df, max_gap, time_col):
            f.loc[(f.index > t0) & (f.index < t1)] = np.nan
    return f

def find_gaps(df, max_gap="2s", time_col="time"):
    """Data gaps: list of (t_before, t_after, gap_seconds) where consecutive timestamps differ by > max_gap.
    max_gap: '2s' style string for datetime time, or a number for numeric time."""
    t = df[time_col]
    if pd.api.types.is_datetime64_any_dtype(t):
        d = t.diff().dt.total_seconds(); lim = pd.Timedelta(max_gap).total_seconds()
    else:
        d = t.diff(); lim = float(max_gap)
    idx = np.where(d.values > lim)[0]
    return [(t.iloc[i - 1], t.iloc[i], float(d.iloc[i])) for i in idx]

def rolling(s: pd.Series, w=10):
    """Rolling mean/std (window w samples)."""
    return s.rolling(w, min_periods=1).mean(), s.rolling(w, min_periods=2).std()

def moving_average(x, w=5):
    return np.convolve(x, np.ones(w) / w, mode="same")

# --------------------------------------------------------------------------
# 4. ANOMALY DETECTION (FDIR "detect" step)
# --------------------------------------------------------------------------
def limit_check(s, lo=None, hi=None):
    """Classic OOL (out-of-limit): flag if x<lo or x>hi. Onboard FDIR level 1."""
    s = np.asarray(s, float); m = np.zeros(len(s), bool)
    if lo is not None: m |= s < lo
    if hi is not None: m |= s > hi
    return m

def zscore_flags(s, k=3.0, window=None):
    """|x-mu|/sigma > k. window=None -> global; int -> rolling (past only, causal)."""
    s = pd.Series(np.asarray(s, float))
    if window:
        mu = s.shift(1).rolling(window, min_periods=3).mean()
        sd = s.shift(1).rolling(window, min_periods=3).std()
    else:
        mu, sd = s.mean(), s.std()
    z = (s - mu) / sd
    return (z.abs() > k).fillna(False).values, z.values

def mad_flags(s, k=3.5, floor=0.0):
    """Robust z = 0.6745 (x - median) / MAD > k (Iglewicz-Hoaglin). Robust to outliers.
    floor = minimum MAD (e.g. sensor resolution) so quantised/smooth data do not explode z."""
    x = np.asarray(s, float); med = np.median(x); mad = max(np.median(np.abs(x - med)), floor)
    rz = 0.6745 * (x - med) / (mad if mad > 0 else 1e-12)
    return np.abs(rz) > k, rz

def iqr_flags(s, k=1.5, floor=0.0):
    """Tukey fences: x < Q1-k*IQR or x > Q3+k*IQR. floor = minimum IQR (sensor resolution)."""
    x = np.asarray(s, float); q1, q3 = np.percentile(x, [25, 75]); i = max(q3 - q1, floor)
    return (x < q1 - k * i) | (x > q3 + k * i)

def roc_flags(s, max_step):
    """Rate-of-change / jump check: |x[t]-x[t-1]| > max_step."""
    d = np.abs(np.diff(np.asarray(s, float), prepend=np.asarray(s, float)[0]))
    return d > max_step

def stuck_flags(s, n=10, tol=0.0):
    """Stuck-at sensor: value unchanged (within tol) for >= n samples."""
    x = np.asarray(s, float); m = np.zeros(len(x), bool); run = 0
    for i in range(1, len(x)):
        run = run + 1 if abs(x[i] - x[i - 1]) <= tol else 0
        if run >= n - 1: m[i - run:i + 1] = True
    return m

def cusum(s, target=None, k=0.5, h=5.0, sd=None):
    """Two-sided CUSUM for slow drift. S+ = max(0, S+ + z - k), S- = max(0, S- - z - k); alarm when > h.
    z = (x - target)/sd. target=None -> mean of first 20 %; sd=None -> std of first 20 % if target is None,
    else 1.0 (so with a target, pass sd= or standardise x yourself). k=0.5 detects a 1-sigma shift fastest."""
    x = np.asarray(s, float); mu = np.mean(x[:max(10, len(x)//5)]) if target is None else target
    if sd is None: sd = np.std(x[:max(10, len(x)//5)]) if target is None else 1.0
    sd = sd or 1.0; z = (x - mu) / sd
    sp = sn = 0.0; out = np.zeros(len(x), bool); SP = []; SN = []
    for i, zi in enumerate(z):
        sp = max(0, sp + zi - k); sn = max(0, sn - zi - k); SP.append(sp); SN.append(sn)
        if sp > h or sn > h: out[i] = True
    return out, np.array(SP), np.array(SN)

def ewma_flags(s, lam=0.2, L=3.0, n_train=None):
    """EWMA control chart: z_t = lam x_t + (1-lam) z_{t-1}; limits mu +- L sigma sqrt(lam/(2-lam))."""
    x = np.asarray(s, float); n_train = n_train or max(10, len(x)//5)
    mu, sd = x[:n_train].mean(), x[:n_train].std() or 1.0
    z = np.empty(len(x)); z[0] = mu
    for i in range(1, len(x)): z[i] = lam * x[i] + (1 - lam) * z[i - 1]
    lim = L * sd * math.sqrt(lam / (2 - lam))
    return np.abs(z - mu) > lim, z

def forecast_residual_flags(s, lags=10, k=4.0, n_train=None):
    """Telemanom-style without deep learning: fit AR(lags) by least squares on the
    training part, predict 1 step ahead, flag |residual| > k * sigma_res(train).
    (Telemanom = LSTM forecaster + dynamic threshold on smoothed errors, Hundman 2018.)"""
    x = np.asarray(s, float); n = len(x); n_train = n_train or n // 2
    X = np.column_stack([x[i:n - lags + i] for i in range(lags)]); y = x[lags:]
    tr = slice(0, n_train - lags)
    A = np.column_stack([X, np.ones(len(X))])
    coef, *_ = np.linalg.lstsq(A[tr], y[tr], rcond=None)
    pred = A @ coef; res = y - pred
    sd = np.std(res[tr]) or 1e-12
    flags = np.zeros(n, bool); flags[lags:] = np.abs(res) > k * sd
    full_pred = np.full(n, np.nan); full_pred[lags:] = pred
    return flags, full_pred

def iforest_flags(df_or_X, contamination=0.01, n_train=None, seed=0):
    """Isolation Forest (multivariate). Train on first n_train rows (assumed normal)."""
    from sklearn.ensemble import IsolationForest
    X = np.asarray(df_or_X, float); X = X.reshape(-1, 1) if X.ndim == 1 else X
    n_train = n_train or len(X)
    m = IsolationForest(contamination=contamination, random_state=seed).fit(X[:n_train])
    return m.predict(X) == -1, -m.score_samples(X)

def pca_recon_flags(X, n_comp=1, k=4.0, n_train=None):
    """Multivariate: PCA on standardised normal data; flag reconstruction error > mu+k*sd.
    Same idea as an autoencoder, linear."""
    from sklearn.decomposition import PCA
    from sklearn.preprocessing import StandardScaler
    X = np.asarray(X, float); n_train = n_train or len(X) // 2
    sc = StandardScaler().fit(X[:n_train]); Z = sc.transform(X)
    p = PCA(n_comp).fit(Z[:n_train]); R = p.inverse_transform(p.transform(Z))
    err = ((Z - R) ** 2).sum(1); thr = err[:n_train].mean() + k * err[:n_train].std()
    return err > thr, err

def detrend_residual(s, w=31):
    """Remove normal slow behaviour (orbit/thermal cycle): r = x - rolling_median(x, w, centred).
    Statistical detectors must run on r, not on x, when the signal has a cycle."""
    x = pd.Series(np.asarray(s, float))
    base = x.rolling(w, center=True, min_periods=w).median().bfill().ffill()
    return (x - base).values

def periodic_baseline(s, period, n_train):
    """Expected value by phase of a known cycle (e.g. orbit period in samples), learnt on the
    first n_train samples (assumed normal). Returns baseline array; residual = x - baseline.
    Catches slow drift that a rolling median would absorb."""
    x = np.asarray(s, float); ph = np.arange(len(x)) % period
    prof = pd.Series(x[:n_train]).groupby(ph[:n_train]).mean()
    return prof.reindex(range(period)).interpolate(limit_direction="both").values[ph]

def drift_flags(s, period, n_train, w=20, k=1.5):
    """Drift detector: residual r = x - periodic_baseline; flag where rolling mean of r/sd(train)
    over w samples exceeds k (|mean shift| > k sigma). Clears itself when the drift ends.
    (CUSUM is the textbook alternative: cusum(r/sd, target=0) but it must be reset after an alarm.)"""
    x = np.asarray(s, float); r = x - periodic_baseline(x, period, n_train)
    sd = np.std(r[:n_train]) or 1.0
    m = pd.Series(r / sd).rolling(w, min_periods=w // 2).mean().abs()
    return (m > k).values, r

def stuck_frame(df, cols, n=5):
    """All channels unchanged together for >= n samples -> whole HK frame repeated:
    suspect telemetry/OBC/packetiser freeze rather than one sensor."""
    m = np.ones(len(df), bool)
    for c in cols: m &= stuck_flags(df[c], n)
    return m

def detect_all(s, lo=None, hi=None, max_step=None, k=4.5, detrend=31, stuck_n=10):
    """Run the standard battery and return a DataFrame of flags (one column per method).
    limit/roc/stuck run on raw x; zscore/mad/iqr run on the detrended residual (detrend=None to skip).
    cusum/ewma need a stationary baseline: run on raw only if the signal has no cycle (detrend=None)."""
    x = np.asarray(s, float); r = detrend_residual(x, detrend) if detrend else x
    dx = np.abs(np.diff(x)); q = float(dx[dx > 0].min()) if (dx > 0).any() else 0.0   # sensor resolution
    out = {"zscore": zscore_flags(r, k)[0].copy(), "mad": mad_flags(r, k, floor=2 * q)[0].copy(),
           "iqr": iqr_flags(r, 3.0, floor=2 * q).copy()}
    if detrend:  # first/last detrend//2 samples have no centred window: not evaluated
        e = detrend // 2
        for key in out: out[key][:e] = False; out[key][-e:] = False
    out["stuck"] = stuck_flags(x, stuck_n)
    if not detrend:
        out["cusum"] = cusum(x)[0]; out["ewma"] = ewma_flags(x)[0]
    if lo is not None or hi is not None: out["limit"] = limit_check(s, lo, hi)
    if max_step is not None: out["roc"] = roc_flags(s, max_step)
    d = pd.DataFrame(out); d["any"] = d.any(axis=1); d["votes"] = d.drop(columns="any").sum(axis=1)
    return d

def to_events(flags, min_gap=1):
    """Collapse point flags into (start, end) index ranges. Ops think in events, not points."""
    f = np.asarray(flags, bool); ev = []; i = 0
    while i < len(f):
        if f[i]:
            j = i
            while j + 1 < len(f) and (f[j + 1] or (min_gap > 1 and f[j + 1:j + min_gap].any())): j += 1
            ev.append((i, j)); i = j + 1
        else: i += 1
    return ev

# --------------------------------------------------------------------------
# 5. METRICS
# --------------------------------------------------------------------------
def metrics(y_true, y_pred) -> dict:
    """Point-wise confusion-matrix metrics.
    P = TP/(TP+FP), R = TP/(TP+FN), F1 = 2PR/(P+R), FPR = FP/(FP+TN), Acc = (TP+TN)/N."""
    t = np.asarray(y_true, bool); p = np.asarray(y_pred, bool)
    TP = int((t & p).sum()); FP = int((~t & p).sum()); FN = int((t & ~p).sum()); TN = int((~t & ~p).sum())
    P = TP / (TP + FP) if TP + FP else 0.0; R = TP / (TP + FN) if TP + FN else 0.0
    F1 = 2 * P * R / (P + R) if P + R else 0.0
    return dict(TP=TP, FP=FP, FN=FN, TN=TN, accuracy=(TP + TN) / len(t), precision=P, recall=R,
                f1=F1, FPR=FP / (FP + TN) if FP + TN else 0.0,
                specificity=TN / (TN + FP) if TN + FP else 0.0,
                balanced_acc=(R + (TN / (TN + FP) if TN + FP else 0)) / 2)

def event_metrics(true_events, pred_flags):
    """Event-wise recall (an event is caught if any flag inside it) + detection delay (samples)
    + false-alarm events (predicted events overlapping no true event). ESA-ADB style idea."""
    pf = np.asarray(pred_flags, bool); caught = 0; delays = []
    for s, e in true_events:
        idx = np.where(pf[s:e + 1])[0]
        if len(idx): caught += 1; delays.append(int(idx[0]))
    pe = to_events(pf)
    fa = sum(1 for s, e in pe if not any(s <= te and e >= ts for ts, te in true_events))
    return dict(events=len(true_events), caught=caught,
                event_recall=caught / len(true_events) if true_events else 0.0,
                mean_delay=float(np.mean(delays)) if delays else None, false_alarm_events=fa)

def time_split(df, train=0.6, val=0.2):
    """Chronological split (NO shuffle) to avoid leakage in time series."""
    n = len(df); a = int(n * train); b = int(n * (train + val))
    return df.iloc[:a], df.iloc[a:b], df.iloc[b:]

# --------------------------------------------------------------------------
# 6. DETECTOR SIGNALS (MATCH-type: DSSD + BGO, alpha calibration)
# --------------------------------------------------------------------------
def pedestal(waveform, n_pre=20):
    """Baseline/pedestal = mean of first n_pre samples (pre-trigger). Noise = std."""
    w = np.asarray(waveform, float); return w[:n_pre].mean(), w[:n_pre].std()

def pedestal_per_channel(adc_matrix, robust=True):
    """Per-strip pedestal (axis 0 = events). Ideally from random/no-hit triggers.
    robust=True: median and 1.4826*MAD, so real hits in the sample do not bias it.
    Then: signal = ADC - pedestal; hit if signal > k*noise (k ~ 5)."""
    A = np.asarray(adc_matrix, float)
    if not robust: return A.mean(0), A.std(0)
    med = np.median(A, 0); return med, 1.4826 * np.median(np.abs(A - med), 0)

def threshold_events(signal, thr, holdoff=5):
    """Leading-edge trigger: indices where signal crosses thr upward, then dead for holdoff samples.
    Returns list of (start_idx, peak_idx, peak_amp)."""
    x = np.asarray(signal, float); ev = []; i = 1
    while i < len(x):
        if x[i] >= thr and x[i - 1] < thr:
            j = i
            while j + 1 < len(x) and x[j + 1] >= thr: j += 1
            p = i + int(np.argmax(x[i:j + 1])); ev.append((i, p, float(x[p]))); i = j + holdoff
        else: i += 1
    return ev

def find_peaks_simple(x, height=None, distance=5, prominence=None):
    """scipy.signal.find_peaks wrapper -> (indices, heights)."""
    from scipy.signal import find_peaks
    idx, prop = find_peaks(np.asarray(x, float), height=height, distance=distance, prominence=prominence)
    return idx, np.asarray(x)[idx]

def coincidence(times_a, times_b, window):
    """Pairs (i,j) with |tA_i - tB_j| <= window. Sorted two-pointer, O(n+m).
    Used to require a hit in layer A AND layer B (reject noise, define a track)."""
    a = np.asarray(times_a); b = np.asarray(times_b); oa = np.argsort(a); ob = np.argsort(b)
    a, b = a[oa], b[ob]; out = []; j0 = 0
    for i, t in enumerate(a):
        while j0 < len(b) and b[j0] < t - window: j0 += 1
        j = j0
        while j < len(b) and b[j] <= t + window: out.append((int(oa[i]), int(ob[j]))); j += 1
    return out

def cluster_strips(adc_row, thr):
    """DSSD clustering: adjacent strips above thr form a cluster.
    Returns list of (centroid_strip, total_charge). Centroid = sum(i*q)/sum(q)."""
    q = np.asarray(adc_row, float); on = q > thr; cl = []; i = 0
    while i < len(q):
        if on[i]:
            j = i
            while j + 1 < len(q) and on[j + 1]: j += 1
            idx = np.arange(i, j + 1); w = q[i:j + 1]; cl.append((float((idx * w).sum() / w.sum()), float(w.sum()))); i = j + 1
        else: i += 1
    return cl

def gauss(x, A, mu, sigma):
    return A * np.exp(-0.5 * ((x - mu) / sigma) ** 2)

def gauss_bg(x, A, mu, sigma, b0, b1):
    return gauss(x, A, mu, sigma) + b0 + b1 * x

def emg(x, A, mu, sigma, tau):
    """Exponentially modified Gaussian with LOW-energy tail (alpha peaks in Si lose energy in the
    dead layer / window). A = area-like scale, mu,sigma = Gaussian part, tau = tail length.
    Implemented as mirrored scipy.stats.exponnorm (numerically stable)."""
    from scipy.stats import exponnorm
    K = max(abs(tau), 1e-9) / max(abs(sigma), 1e-9)
    return A * exponnorm.pdf(-np.asarray(x, float), K, loc=-mu, scale=abs(sigma))

def hyper_emg(x, A, mu, sigma, *taus_etas):
    """Single-sided (low-energy tail) Hyper-EMG, as in MATCH papers (Panyalert 2025 IEEE LSENS eq.4;
    ASR 2026 eq.5; Purushothaman 2017):  f = A * sum_i eta_i * alpha_i * exp(beta_i) * erfc(gamma_i)
    alpha_i = 1/(2 tau_i), beta_i = sigma^2/(2 tau_i^2) - (mu - x)/tau_i,
    gamma_i = (sigma^2/tau_i - (mu - x)) / (sqrt(2) sigma).
    Pass taus then etas: hyper_emg(x, A, mu, sigma, tau1, tau2, eta1) -> eta2 = 1 - eta1.
    Stable form: exp(beta) erfc(gamma) = exp(beta - gamma^2) * erfcx(gamma)."""
    from scipy.special import erfcx
    x = np.asarray(x, float); n = (len(taus_etas) + 1) // 2
    taus = [abs(t) + 1e-12 for t in taus_etas[:n]]
    etas = list(taus_etas[n:]) + [1 - sum(taus_etas[n:])]
    out = np.zeros_like(x)
    for tau, eta in zip(taus, etas):
        beta = sigma ** 2 / (2 * tau ** 2) - (mu - x) / tau
        gam = (sigma ** 2 / tau - (mu - x)) / (np.sqrt(2) * abs(sigma))
        out += eta / (2 * tau) * np.exp(np.clip(beta - gam ** 2, -700, 700)) * erfcx(gam)
    return A * out

def hyper_emg2(x, A, mu, sigma, tau1, tau2, eta1):
    """Hyper-EMG with 2 tails (fixed signature for curve_fit)."""
    return hyper_emg(x, A, mu, sigma, tau1, tau2, eta1)

def baseline_threshold(raw, baseline_raw=None, k=0.75):
    """MATCH Baseline-Mode recipe (Panyalert 2025/2026): (1) Gaussian-fit baseline histogram
    (from source-free data) -> mu_baseline; (2) x_signal = x_raw - mu_baseline; (3) recompute
    mu_signal, sigma_signal; (4) keep x_signal > mu_signal + k*sigma_signal, k ~ 0.5-1.0.
    Returns (kept_values, mu_baseline, threshold)."""
    raw = np.asarray(raw, float)
    b = np.asarray(baseline_raw, float) if baseline_raw is not None else raw
    h, e = np.histogram(b, bins=200); c = 0.5 * (e[1:] + e[:-1])
    try:
        from scipy.optimize import curve_fit
        i = int(np.argmax(h)); p, _ = curve_fit(gauss, c, h, p0=[h[i], c[i], np.std(b) / 3 or 1])
        mu_b = float(p[1])
    except Exception:
        mu_b = float(np.median(b))
    xs = raw - mu_b; thr = xs.mean() + k * xs.std()
    return xs[xs > thr], mu_b, float(thr)

def fit_peak(values_or_centers, counts=None, model="gauss", bins=200, rng=None, p0=None):
    """Fit one peak. Pass raw values (histogrammed here) or (centers, counts).
    Returns dict(params, errors, mu (peak position), mu_gauss (Gaussian centre = line energy,
    use this for calibration when a tail model is fitted), fwhm, resolution_pct, chi2_red, aic, func, bw).
    FWHM = 2.3548 sigma; resolution = FWHM / mu * 100%.  AIC = 2k + n ln(RSS/n)."""
    from scipy.optimize import curve_fit
    if counts is None:
        h, e = np.histogram(values_or_centers, bins=bins, range=rng); c = 0.5 * (e[1:] + e[:-1])
    else:
        c, h = np.asarray(values_or_centers, float), np.asarray(counts, float)
    hs = np.convolve(h, [0.25, 0.5, 0.25], mode="same") if len(h) > 5 else h   # bank fix: smooth for start values (low-stat
    i = int(np.argmax(hs)); mu0 = c[i]; A0 = max(h[i], hs[i])                      # histograms gave a 1-bin "peak" -> bad s0)
    lo_i = i
    while lo_i > 0 and hs[lo_i - 1] > hs[i] / 2: lo_i -= 1
    hi_i = i
    while hi_i < len(h) - 1 and hs[hi_i + 1] > hs[i] / 2: hi_i += 1
    s0 = max((c[hi_i] - c[lo_i]) / 2.355, (c[1] - c[0]))   # contiguous half-max around the top only (2 peaks safe)
    f = {"gauss": gauss, "gauss_bg": gauss_bg, "emg": emg, "hyper_emg": hyper_emg2}[model]
    p0 = p0 or {"gauss": [A0, mu0, s0], "gauss_bg": [A0, mu0, s0, 0, 0], "emg": [A0 * s0 * 2.5, mu0 + 0.5 * s0, s0, s0],
                "hyper_emg": [A0 * s0 * 2.5, mu0 + 0.5 * s0, s0, s0, 4 * s0, 0.7]}[model]
    sel = (c > mu0 - 6 * s0) & (c < mu0 + 4 * s0)
    sig = np.sqrt(np.maximum(h[sel], 1))
    p, cov = curve_fit(f, c[sel], h[sel], p0=p0, sigma=sig, maxfev=20000)
    res = h[sel] - f(c[sel], *p); dof = max(sel.sum() - len(p), 1)
    chi2 = float(((res / sig) ** 2).sum() / dof); rss = float((res ** 2).sum()); n = int(sel.sum())
    sigma = abs(p[2]); mu = p[1]
    if model in ("emg", "hyper_emg"):  # numeric FWHM of the shape
        xx = np.linspace(c[sel].min(), c[sel].max(), 4000); yy = f(xx, *p); top = yy.max()
        above = xx[yy >= top / 2]; fwhm = float(above.max() - above.min()); mu = float(xx[np.argmax(yy)])
    else:
        fwhm = 2.3548 * sigma
    return dict(params=p, errors=np.sqrt(np.diag(cov)), mu=float(mu), mu_gauss=float(p[1]),
                bw=float(c[1] - c[0]), range=(float(c[sel].min()), float(c[sel].max())), sigma=float(sigma), fwhm=fwhm,
                resolution_pct=100 * fwhm / mu, chi2_red=chi2, aic=2 * len(p) + n * math.log(rss / n), func=f)

def fit_all_peaks(values, n_peaks=2, model="emg", bins=400, rng=None, min_sep_bins=8):
    """Find the n highest peaks in a histogram of raw values and fit each one in its own window.
    Returns list of fit_peak dicts sorted by position. Use for multi-line spectra (Am-241 + Pu-239)."""
    from scipy.signal import find_peaks
    h, e = np.histogram(values, bins=bins, range=rng); c = 0.5 * (e[1:] + e[:-1])
    pk, pr = find_peaks(h, distance=min_sep_bins, prominence=max(h.max() * 0.05, 3))
    top = sorted(pk[np.argsort(pr["prominences"])[::-1][:n_peaks]])
    out = []
    for j, k in enumerate(top):
        left = c[(top[j - 1] + k) // 2] if j > 0 else c[0]
        right = c[(k + top[j + 1]) // 2] if j < len(top) - 1 else c[-1]
        m = (values >= left) & (values <= right)
        out.append(fit_peak(np.asarray(values)[m], model=model, bins=max(30, int(bins * (right - left) / (c[-1] - c[0]))), rng=(left, right)))
    return out

def linear_calibration(adc_peaks, energies):
    """E = gain * ADC + offset by least squares; returns gain, offset, R^2, residuals.
    With 2 points it is exact; with >=3 report residuals (non-linearity)."""
    x = np.asarray(adc_peaks, float); y = np.asarray(energies, float)
    A = np.column_stack([x, np.ones_like(x)]); (g, o), *_ = np.linalg.lstsq(A, y, rcond=None)
    pred = g * x + o; ss_res = ((y - pred) ** 2).sum(); ss_tot = ((y - y.mean()) ** 2).sum()
    return dict(gain=float(g), offset=float(o), r2=float(1 - ss_res / ss_tot) if ss_tot else 1.0,
                residuals=(y - pred).tolist())

def resolution_from_sigma(sigma, mu):
    """Energy resolution (%) = 2.3548 * sigma / mu * 100."""
    return 2.3548 * sigma / mu * 100

def psd(x, fs):
    """Power spectrum (Welch). Good for noise frequencies (50 Hz). NOT for a slow period with few cycles
    (nperseg=256 limits resolution) -> use dominant_period()."""
    from scipy.signal import welch
    return welch(np.asarray(x, float), fs=fs, nperseg=min(256, len(x)))


def dominant_period(x, dt=1.0, pmin=None, pmax=None, n=20000, refine=True):
    """Best period of an evenly OR unevenly sampled series. Fine-grid Lomb-Scargle (no FFT bin limit),
    then optional sine curve_fit refine. x: values, or (t, values) tuple for uneven sampling.
    Returns dict(period, amplitude, offset, power_peak). Check harmonics: also try period*2."""
    from scipy.signal import lombscargle
    from scipy.optimize import curve_fit
    if isinstance(x, tuple): t, y = map(lambda a: np.asarray(a, float), x)
    else: y = np.asarray(x, float); t = np.arange(len(y)) * dt
    m = np.isfinite(y); t, y = t[m], y[m]; span = t[-1] - t[0]
    pmin = pmin or 2 * np.median(np.diff(t)); pmax = pmax or span / 1.5
    periods = np.geomspace(pmin, pmax, n); w = 2 * np.pi / periods
    P = lombscargle(t, y - y.mean(), w, normalize=True); i = int(np.argmax(P)); per = periods[i]
    res = dict(period=float(per), power_peak=float(P[i]))
    if refine:
        f = lambda tt, A, T, ph, c: A * np.sin(2 * np.pi * tt / T + ph) + c
        try:
            popt, _ = curve_fit(f, t, y, p0=[y.std() * 1.4, per, 0, y.mean()], maxfev=20000)
            res.update(period=float(abs(popt[1])), amplitude=float(abs(popt[0])), offset=float(popt[3]))
        except Exception: pass
    return res

def poisson_significance(n_obs, bg_rate, dt):
    """Is n_obs counts in dt seconds above background bg_rate (counts/s)? Exact Poisson tail + Gaussian sigma.
    Returns dict(mu, p_value=P(N>=n_obs), sigma_equiv, simple=(n-mu)/sqrt(mu)). Quote p_value/sigma_equiv."""
    from scipy import stats
    mu = bg_rate * dt; p = float(stats.poisson.sf(n_obs - 1, mu))
    return dict(mu=mu, p_value=p, sigma_equiv=float(stats.norm.isf(p)), simple=(n_obs - mu) / np.sqrt(mu))

def angle_from_hits(x1, y1, z1, x2, y2, z2):
    """Track direction from two hit positions (two DSSD planes). Returns (theta_deg from z-axis, phi_deg)."""
    dx, dy, dz = x2 - x1, y2 - y1, z2 - z1; r = math.sqrt(dx * dx + dy * dy + dz * dz)
    return math.degrees(math.acos(abs(dz) / r)), math.degrees(math.atan2(dy, dx))

def rate_from_events(t_events, dt=1.0, t0=None, t1=None):
    """Count rate from event timestamps: bin width dt -> (bin_centres, rate, rate_err=sqrt(N)/dt)."""
    t = np.asarray(t_events, float); t0 = t.min() if t0 is None else t0; t1 = t.max() if t1 is None else t1
    edges = np.arange(t0, t1 + dt, dt); n, _ = np.histogram(t, edges)
    return 0.5 * (edges[1:] + edges[:-1]), n / dt, np.sqrt(n) / dt

def onset_detect(rate, n_bg=60, nsig=4.0, persist=3, dt=1.0):
    """SEP / burst onset: background mu, sd from first n_bg bins (Poisson: sd ~ sqrt(mu*dt)/dt);
    onset = first index where rate > mu + nsig*sd for `persist` consecutive bins
    (persistence = fewer false alarms; same idea as Posner-style SEP onset criteria)."""
    r = np.asarray(rate, float); mu = r[:n_bg].mean(); sd = max(r[:n_bg].std(), np.sqrt(max(mu, 1e-9) / dt))
    above = r > mu + nsig * sd; run = 0
    for i, a in enumerate(above):
        run = run + 1 if a else 0
        if run >= persist: return i - persist + 1, mu, sd
    return None, mu, sd

# --------------------------------------------------------------------------
# 7. SAMPLE DATA (for practice and for demo when exam gives only a description)
# --------------------------------------------------------------------------
def make_hk(n=600, seed=1):
    """Synthetic housekeeping telemetry, 1 Hz: temp_C (orbital sinus), bus_V, current_A, count_rate.
    Injected anomalies: spike @150, drift 300-380 (temp), stuck 420-450 (bus_V), SEP-like rate burst 500-540.
    Returns df, labels(bool array), events list."""
    rng = np.random.default_rng(seed); t = pd.date_range("2027-01-01", periods=n, freq="s")
    k = np.arange(n)
    temp = 20 + 8 * np.sin(2 * np.pi * k / 200) + rng.normal(0, .4, n)
    bus = 28 + rng.normal(0, .05, n); cur = 1.2 + .1 * np.sin(2 * np.pi * k / 200) + rng.normal(0, .02, n)
    rate = rng.poisson(50, n).astype(float)
    lab = np.zeros(n, bool); ev = []
    temp[150] += 12; lab[150] = True; ev.append((150, 150))
    temp[300:380] += np.linspace(0, 10, 80); lab[330:380] = True; ev.append((330, 379))
    bus[420:450] = bus[419]; lab[420:450] = True; ev.append((420, 449))
    rate[500:540] += 400 * np.exp(-np.arange(40) / 12); lab[500:540] = True; ev.append((500, 539))
    df = pd.DataFrame({"time": t, "temp_C": temp.round(3), "bus_V": bus.round(3),
                       "current_A": cur.round(3), "count_rate": rate})
    return df, lab, ev

def make_alpha_spectrum(n=20000, seed=2, gain=0.0025, offset=0.02):
    """Synthetic ADC values for a mixed Am-241 (5.486 MeV main line) + Pu-239 (5.157 MeV) alpha source,
    with low-energy tails. True calibration E[MeV] = gain*ADC + offset."""
    rng = np.random.default_rng(seed)
    E = np.concatenate([rng.normal(5.486, .045, n // 2) - rng.exponential(.08, n // 2),
                        rng.normal(5.157, .045, n // 2) - rng.exponential(.08, n // 2)])
    return (E - offset) / gain

def make_dssd_events(n=2000, strips=8, seed=3, noise=3.0, thr=15.0):
    """Synthetic 2-plane DSSD (X and Y strips per plane). Returns (adc_x[n,strips], adc_y[n,strips]) with pedestal 100."""
    rng = np.random.default_rng(seed); ped = 100.0
    ax = rng.normal(ped, noise, (n, strips)); ay = rng.normal(ped, noise, (n, strips))
    hx = rng.integers(0, strips, n); hy = rng.integers(0, strips, n); q = rng.gamma(4, 20, n) + 40
    ax[np.arange(n), hx] += q; ay[np.arange(n), hy] += q * rng.normal(1, .05, n)
    share = rng.random(n) < .3; nb = np.clip(hx + 1, 0, strips - 1)
    ax[np.arange(n)[share], nb[share]] += .3 * q[share]
    return ax, ay


# --------------------------------------------------------------------------
# 8. BANK ADDITIONS 2026-12-19 (found missing while solving the mock bank)
# --------------------------------------------------------------------------
def plot_dual(t, y1, y2, label1="y1", label2="y2", shade=(), xlabel="time [s]", title="", save="dual.png"):
    """Two y-axes (e.g. temperature + power) and shaded intervals (eclipse, safe mode): shade=[(t0, t1), ...]."""
    fig, ax = plt.subplots(figsize=(10, 3.8)); ax.plot(t, y1, color="C0", lw=1.3); ax.set_ylabel(label1, color="C0")
    ax2 = ax.twinx(); ax2.plot(t, y2, color="C1", lw=1.1, ls="--"); ax2.set_ylabel(label2, color="C1")
    for i, (a, b) in enumerate(shade): ax.axvspan(a, b, color="0.85", zorder=0, label="shaded" if i == 0 else None)
    ax.set_xlabel(xlabel); ax.set_title(title); ax.grid(alpha=.3); fig.tight_layout()
    if save: fig.savefig(save, dpi=130)
    return fig

def xcorr_lag(x, y, max_lag=None, diff=False):
    """Lag (samples) at which y best follows x: positive = y lags x (heater -> temperature, command -> response).
    Argmax of the normalised cross-correlation for lags 0..max_lag. diff=True correlates first differences
    (use for spiky inputs). For a first-order system the lag depends on the input shape: report the
    physical time constant from a step-response fit (T0 + dT(1-exp(-t/tau))) as the main answer."""
    a = np.asarray(x, float); b = np.asarray(y, float)
    if diff: a, b = np.diff(a), np.diff(b)
    a = (a - a.mean()) / (a.std() or 1); b = (b - b.mean()) / (b.std() or 1); n = len(a)
    max_lag = max_lag or n // 4; lags = np.arange(0, max_lag + 1)
    c = [np.dot(a[:n - L], b[L:]) / (n - L) for L in lags]
    return int(lags[int(np.argmax(c))])

def common_mode(adc_matrix, ped, hit_k=None, noise=None):
    """DSSD common-mode noise (CMN) correction, per event: signal = ADC - pedestal - median over strips.
    The median ignores the few hit strips; for many hits pass hit_k + noise to exclude strips > hit_k*noise
    before taking the mean. Correlated (common) noise comes from grounding/HV/readout chips (e.g. per VA chip)."""
    s = np.asarray(adc_matrix, float) - np.asarray(ped, float)
    if hit_k is None or noise is None: return s - np.median(s, axis=1, keepdims=True)
    m = np.where(s < hit_k * np.asarray(noise, float), s, np.nan); return s - np.nanmean(m, axis=1, keepdims=True)

def tail_total(pulses, t, t_tail, t0=None, t_end=None):
    """Pulse-shape discrimination by charge comparison: ratio = Q(t_peak+t_tail .. end) / Q(start .. end).
    Neutrons (n) in CLYC/organic scintillators have more slow light -> larger ratio than gammas.
    pulses: (n_pulses, n_samples) baseline-subtracted; t: sample times (same unit as t_tail)."""
    P = np.atleast_2d(np.asarray(pulses, float)); t = np.asarray(t, float); out = np.empty(len(P))
    for i, p in enumerate(P):
        k = int(np.argmax(p)); tot = (t >= (t0 if t0 is not None else t[0])) & (t <= (t_end if t_end is not None else t[-1]))
        tail = tot & (t >= t[k] + t_tail); out[i] = p[tail].sum() / p[tot].sum()
    return out

def psd_fom(a, b):
    """Figure of merit for two-class separation (PSD): FOM = |mu_a - mu_b| / (FWHM_a + FWHM_b), FWHM = 2.3548 sigma.
    FOM > 1.27 ~ 3-sigma separation for Gaussian peaks of equal width (common rule of thumb)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    return abs(a.mean() - b.mean()) / (2.3548 * (a.std() + b.std()))

def kalman1d(z, q=1e-4, r=0.25, x0=None, p0=1.0, gate=None):
    """1-D random-walk Kalman filter (temperature, bias, slow drift). Model x_k = x_{k-1} + w (var q),
    z_k = x_k + v (var r). Predict: P += q. Update: K = P/(P+r); x += K (z - x); P = (1-K) P.
    gate=k: reject a measurement if |innovation| > k*sqrt(P+r) (outlier/glitch gating, keeps the filter clean).
    Returns (x_est, P, rejected_mask). Tuning: r = sensor noise variance; q small = smooth, large = fast."""
    z = np.asarray(z, float); x = float(np.nanmedian(z[:20])) if x0 is None else x0; P = p0   # robust start: a glitch as
    # first sample + gating would lock the filter out forever (bank B11.1 found this)
    xs = np.empty(len(z)); Ps = np.empty(len(z)); rej = np.zeros(len(z), bool)
    for i, zi in enumerate(z):
        P += q; S = P + r; inn = zi - x
        if not np.isfinite(zi) or (gate is not None and abs(inn) > gate * math.sqrt(S)): rej[i] = np.isfinite(zi)
        else: K = P / S; x += K * inn; P *= (1 - K)
        xs[i] = x; Ps[i] = P
    return xs, Ps, rej

def scurve_fit(thr, counts, n_inj):
    """ASIC threshold scan: efficiency(thr) = 0.5 erfc((thr - mu)/(sqrt(2) sigma)) for a fixed injected charge.
    mu = 50 % point (pulse height in DAC units), sigma = noise in DAC units (-> ENC with the DAC->charge factor).
    counts = hits out of n_inj injections per threshold step. Binomial-weighted least squares."""
    from scipy.optimize import curve_fit
    from scipy.special import erfc
    x = np.asarray(thr, float); p = np.asarray(counts, float) / n_inj
    f = lambda xx, mu, s: 0.5 * erfc((xx - mu) / (np.sqrt(2) * abs(s)))
    err = np.sqrt(np.clip(p * (1 - p), 1 / n_inj, None) / n_inj)
    mu0 = x[np.argmin(np.abs(p - 0.5))]; popt, cov = curve_fit(f, x, p, p0=[mu0, max((x[1] - x[0]) * 2, 1e-3)], sigma=err)
    e = np.sqrt(np.diag(cov)); return dict(mu=float(popt[0]), sigma=float(abs(popt[1])), mu_err=float(e[0]), sigma_err=float(e[1]))

if __name__ == "__main__":
    df, lab, ev = make_hk(); print(summary(df))


# ---------------------------------------------------------------- drill R7 helpers
def context_residual_flags(y, X, n_train, k=4.0, log=False):
    """Contextual anomaly: value is only wrong GIVEN its context (e.g. leakage current vs temperature).
    Fit y ~ X (least squares, + intercept) on the first n_train rows, robust (MAD) sigma of residuals,
    flag |resid| > k sigma. log=True fits log(y) (leakage ~ exp(T/T0)). Returns (flags, resid, coef)."""
    y = np.asarray(y, float); X = np.column_stack([np.ones(len(y)), np.asarray(X, float)])
    yy = np.log(y) if log else y
    coef, *_ = np.linalg.lstsq(X[:n_train], yy[:n_train], rcond=None)
    r = yy - X @ coef; s = 1.4826 * np.median(np.abs(r[:n_train] - np.median(r[:n_train])))
    return np.abs(r) > k * s, r, coef

def geo_baseline_flags(rate, lat, lon, train, dlat=10, dlon=20, k=5.0, min_n=5):
    """Position-dependent baseline (SAA, radiation belts): median + MAD of rate per lat/lon bin from
    training orbits; flag rate far above its own bin's normal. Expected SAA peaks are NOT flagged.
    Bins never seen in training fall back to the latitude band (then global) baseline -> needs >= 1 day
    of training so the drifting ground track covers the map (drill R7.2 lesson).
    Returns (flags, z, src) with src 2=lat/lon bin, 1=lat band, 0=global."""
    rate, lat, lon, train = map(np.asarray, (rate, lat, lon, train))
    kb = np.floor((lat + 90) / dlat).astype(int); key = kb * 1000 + np.floor((lon + 180) / dlon).astype(int)
    def table(keys):
        d = {}
        for kk in np.unique(keys[train]):
            v = rate[train & (keys == kk)]
            if len(v) >= min_n:
                md = np.median(v); d[kk] = (md, max(1.4826 * np.median(np.abs(v - md)), np.sqrt(max(md, 1))))
        return d
    t2, t1 = table(key), table(kb)
    v = rate[train]; g = (np.median(v), 1.4826 * np.median(np.abs(v - np.median(v))))
    m = np.empty(len(rate)); s = np.empty(len(rate)); src = np.zeros(len(rate), int)
    for i, (a, b) in enumerate(zip(key, kb)):
        if a in t2: (m[i], s[i]), src[i] = t2[a], 2
        elif b in t1: (m[i], s[i]), src[i] = t1[b], 1
        else: m[i], s[i] = g
    z = (rate - m) / s
    return z > k, z, src

def n_of_m(flags, n=3, m=5):
    """Persistence filter: alarm at i if >= n of the last m samples are flagged."""
    f = np.asarray(flags, int); c = np.convolve(f, np.ones(m, int))[:len(f)]
    return c >= n

def n_of_m_fa_prob(p, n, m):
    """Per-sample false-alarm prob of an n-of-m filter given single-sample prob p (independent): P[Bin(m,p) >= n]."""
    from scipy.stats import binom
    return float(binom.sf(n - 1, m, p))


# ---------------------------------------------------------------- track fit (drill R16.2)
def fit_track(x, y, z, sx=0.115, sy=0.115):
    """Straight line x = ax + bx z, y = ay + by z through >= 3 layer points (cm). Weighted LSQ.
    sx default = 0.4 cm pitch / sqrt(12). Returns dict(ax,bx,ay,by,zenith_deg,chi2,ndf)."""
    x, y, z = map(lambda v: np.asarray(v, float), (x, y, z)); A = np.column_stack([np.ones_like(z), z])
    (ax, bx), *_ = np.linalg.lstsq(A, x, rcond=None); (ay, by), *_ = np.linalg.lstsq(A, y, rcond=None)
    chi2 = float((((x - ax - bx * z) / sx) ** 2).sum() + (((y - ay - by * z) / sy) ** 2).sum())
    return dict(ax=ax, bx=bx, ay=ay, by=by, zenith_deg=float(np.degrees(np.arctan(np.hypot(bx, by)))),
                chi2=chi2, ndf=2 * len(z) - 4)

def best_track(layer_hits, z_by_layer, max_comb=4096, **kw):
    """layer_hits: {layer: [(x,y), ...]} (noise/delta hits -> several per layer). Try every combination of one hit
    per layer (itertools.product, capped), keep min chi2/ndf. Needs >= 3 layers. Returns (fit, chosen hits)."""
    import itertools
    layers = [l for l in sorted(layer_hits) if layer_hits[l]]
    if len(layers) < 3: return None, None
    best = (np.inf, None, None)
    for k, combo in enumerate(itertools.product(*(layer_hits[l] for l in layers))):
        if k >= max_comb: break
        f = fit_track([c[0] for c in combo], [c[1] for c in combo], [z_by_layer[l] for l in layers], **kw)
        s = f['chi2'] / max(f['ndf'], 1)
        if s < best[0]: best = (s, f, combo)
    return best[1], best[2]


# ---------------------------------------------------------------- drill R18 helpers (low-count + multichannel)
def poisson_cusum(counts, lam0, lam1, h=5.0, dt=1.0):
    """Poisson log-likelihood-ratio CUSUM for a rate change lam0 -> lam1 (either direction) on counts per bin
    of width dt. Optimal for small counts where Gaussian z is wrong (1 ev/s: most bins 0 or 1).
    S = max(0, S + n*ln(lam1/lam0) - (lam1-lam0)*dt). Returns (first alarm index or -1, S array)."""
    n = np.asarray(counts, float); inc = n * np.log(lam1 / lam0) - (lam1 - lam0) * dt
    S = np.zeros(len(n)); s = 0.0; first = -1
    for i, v in enumerate(inc):
        s = max(0.0, s + v); S[i] = s
        if first < 0 and s > h: first = i
    return first, S

def peer_ratio_flags(X, n_train, k=6.0, w=1):
    """Peer comparison for N identical channels (16 SiPM bias currents, strip rates): divide each channel by the
    median of all channels at the same time -> common mode (temperature, orbit, SEP) cancels. Then z of the
    log-ratio vs its own training baseline (robust). w>1 smooths with a rolling mean. Returns (flags, z) shape (T, N)."""
    X = np.asarray(X, float); L = np.log(X); L = L - np.median(L[:n_train], 0)   # each ch to its own baseline FIRST,
    r = L - np.median(L, axis=1, keepdims=True)   # else a drifting ch changing median rank shifts all ch (R18.2 bug)
    if w > 1:   # trailing (causal) mean, no zero-padding edge artefact (drill R18.2 bug)
        c = np.cumsum(np.vstack([np.zeros((1, r.shape[1])), r]), 0); i = np.arange(1, len(r) + 1)
        lo = np.maximum(i - w, 0); r = (c[i] - c[lo]) / (i - lo)[:, None]
    med = np.median(r[:n_train], 0); s = 1.4826 * np.median(np.abs(r[:n_train] - med), 0)
    z = (r - med) / np.where(s > 0, s, 1e-12)
    if w > 1: z[:w - 1] = 0.0   # warm-up: window not full yet
    return np.abs(z) > k, z

def layer_consistency(counts, base_frac):
    """Is a rate rise physical (all layers rise together, shares unchanged) or one noisy layer?
    counts: per-layer counts in a window; base_frac: quiet per-layer share. Pearson chi2 vs expected shares,
    dof = L-1. Returns (chi2, p_value, layer with largest pull)."""
    from scipy.stats import chi2 as _c
    c = np.asarray(counts, float); e = c.sum() * np.asarray(base_frac, float); pull = (c - e) / np.sqrt(e)
    x2 = float((pull ** 2).sum()); return x2, float(_c.sf(x2, len(c) - 1)), int(np.argmax(np.abs(pull)))

# ---------------------------------------------------------------- drill R28 (20 Dec): irregular cadence, mode-aware limits, orbit folding
def rate_jump_flags(t, x, max_rate, min_dt=None):
    """Jump detector in units per SECOND (not per sample): |dx/dt| > max_rate. Samples after a gap > min_dt are not
    compared (unknown evolution across the gap). Works for variable cadence (1 s nominal, 10 s safe mode, occultation gaps)."""
    t = np.asarray(t, float); x = np.asarray(x, float); dt = np.diff(t); dx = np.diff(x)
    r = np.abs(dx) / np.maximum(dt, 1e-9); f = r > max_rate
    if min_dt is not None: f &= dt <= min_dt
    return np.r_[False, f]

def mode_limit_flags(t, x, mode, limits, settle_s=0.0):
    """limits: dict mode -> (lo, hi) or None (no check). Samples within settle_s after a mode change are not checked."""
    t = np.asarray(t, float); x = np.asarray(x, float); mode = np.asarray(mode)
    chg = np.r_[True, mode[1:] != mode[:-1]]; last = np.maximum.accumulate(np.where(chg, t, -np.inf))
    out = np.zeros(len(x), bool)
    for m, lim in limits.items():
        if lim is None: continue
        sel = (mode == m) & (t - last >= settle_s); lo, hi = lim
        out |= sel & ((x < lo) | (x > hi))
    return out

def plot_gappy(t, x, max_gap, ax=None, **kw):
    """Plot with line BREAKS at gaps > max_gap (no fake interpolation across Earth occultation / safe mode)."""
    import matplotlib.pyplot as plt
    t = np.asarray(t, float); x = np.asarray(x, float).copy(); ax = ax or plt.gca()
    br = np.r_[False, np.diff(t) > max_gap]; tt = np.insert(t, np.flatnonzero(br), np.nan); xx = np.insert(x, np.flatnonzero(br), np.nan)
    ax.plot(tt, xx, **kw); return ax

def orbit_fold(t, x, period, nbins=60):
    """Superposed-epoch matrix: rows = orbit number, cols = phase bin (mean). Reveals orbit-to-orbit drift hidden by the cycle."""
    t = np.asarray(t, float); k = (t // period).astype(int); ph = ((t % period) / period * nbins).astype(int)
    M = np.full((k.max() + 1, nbins), np.nan)
    for i in range(k.max() + 1):
        for j in range(nbins):
            m = (k == i) & (ph == j)
            if m.any(): M[i, j] = x[m].mean()
    return M


# ---- R38: stuck sensor, bit flips, duty-cycle trend, noise-level change ----
def stuck_flags(x, min_run, tol=0.0):
    """Flag runs of identical (|dx|<=tol) samples longer than min_run.
    Pick min_run from P(run>=L | healthy noise), e.g. quantised noise with step q."""
    x = np.asarray(x, float); same = np.r_[False, np.abs(np.diff(x)) <= tol]
    out = np.zeros(len(x), bool); start = None
    for i, s in enumerate(np.r_[same, False]):
        if s and start is None: start = i - 1
        if not s and start is not None:
            if i - start >= min_run: out[start:i] = True
            start = None
    return out


def bitflip_flags(raw, k=6.0, w=5):
    """Single-sample spikes whose jump from the local median equals +-2^b (raw ADC ints).
    Returns (flags, bit). bit=-1 when no power-of-two match."""
    raw = np.asarray(raw, np.int64)
    from scipy.ndimage import median_filter
    med = median_filter(raw, size=2 * w + 1, mode='nearest')
    d = raw - med; mad = max(1.4826 * np.median(np.abs(d)), 1.0)  # floor 1 LSB: quantised noise gives MAD 0
    flags = np.abs(d) > k * mad; bit = np.full(len(raw), -1)
    for i in np.where(flags)[0]:
        b = int(np.round(np.log2(abs(d[i])))) if d[i] else -1
        if b >= 0:
            # exact flip: raw XOR med has a single bit set near b
            x = int(raw[i]) ^ int(med[i])
            if x & (x - 1) == 0: bit[i] = x.bit_length() - 1
            elif abs(abs(d[i]) - 2 ** b) <= 3 * mad: bit[i] = b
    return flags, bit


def duty_per_window(t, on, win):
    """Heater on-fraction per window (e.g. per orbit). Returns (t_mid, duty)."""
    t = np.asarray(t, float); on = np.asarray(on, float)
    k = ((t - t[0]) // win).astype(int)
    n = np.bincount(k); s = np.bincount(k, on)
    m = n > 0
    return t[0] + (np.arange(len(n))[m] + 0.5) * win, s[m] / n[m]


def trend_test(y, x=None):
    """Theil-Sen slope + Mann-Kendall p-value (no ties correction). Robust to outliers."""
    from scipy import stats
    y = np.asarray(y, float); x = np.arange(len(y)) if x is None else np.asarray(x, float)
    slope, icpt, lo, hi = stats.theilslopes(y, x)
    tau, p = stats.kendalltau(x, y)
    return dict(slope=slope, lo=lo, hi=hi, tau=tau, p=p)


def noise_ratio(x, w, n_train):
    """Rolling robust noise (MAD of first differences / sqrt2) relative to training level."""
    import pandas as pd
    d = pd.Series(np.diff(np.asarray(x, float), prepend=x[0]))
    mad = d.abs().rolling(w, center=True, min_periods=w // 2).median() * 1.4826 / np.sqrt(2)
    base = np.median(np.abs(d[1:n_train])) * 1.4826 / np.sqrt(2)
    return (mad / base).to_numpy()


# ---- R48: online thermal time constant (RLS), alarm hysteresis/delay, gap-unbiased orbit mean ----
def rls_arx1(y, u, lam=0.999, dt=1.0, p0=1e3):
    """Recursive least squares on y[k] = a*y[k-1] + b*u[k-1] + c (first-order thermal model).
    Returns arrays a, tau = -dt/ln(a), gain = b/(1-a). lam = forgetting factor (memory ~ 1/(1-lam) samples)."""
    th = np.array([0.9, 0.0, 0.0]); P = np.eye(3) * p0
    A = np.full(len(y), np.nan); B = np.full(len(y), np.nan)
    for k in range(1, len(y)):
        if np.isnan(y[k]) or np.isnan(y[k - 1]): continue
        phi = np.array([y[k - 1], u[k - 1], 1.0])
        K = P @ phi / (lam + phi @ P @ phi)
        th = th + K * (y[k] - phi @ th); P = (P - np.outer(K, phi) @ P) / lam
        A[k], B[k] = th[0], th[1]
    with np.errstate(invalid='ignore', divide='ignore'):
        tau = -dt / np.log(A); gain = B / (1 - A)
    return A, tau, gain


def alarm_hysteresis(x, hi, deadband=0.0, on_delay=1, off_delay=1):
    """Alarm state with deadband (clear below hi-deadband) and on/off delay timers (samples).
    Returns (state bool array, n_activations)."""
    st = np.zeros(len(x), bool); on = False; c_on = c_off = 0; n = 0
    for i, v in enumerate(x):
        if not on:
            c_on = c_on + 1 if v > hi else 0
            if c_on >= on_delay: on = True; n += 1; c_off = 0
        else:
            c_off = c_off + 1 if v < hi - deadband else 0
            if c_off >= off_delay: on = False; c_on = 0
        st[i] = on
    return st, n


def phase_weighted_mean(t, x, period, nbins=36):
    """Orbit mean robust to phase-correlated gaps: mean of per-phase-bin means
    (each orbit phase gets equal weight). Returns (unbiased_mean, naive_mean, coverage per bin)."""
    t = np.asarray(t, float); x = np.asarray(x, float); ok = ~np.isnan(x)
    b = ((t[ok] % period) / period * nbins).astype(int)
    s = np.bincount(b, x[ok], nbins); n = np.bincount(b, minlength=nbins)
    m = n > 0
    return float((s[m] / n[m]).mean()), float(x[ok].mean()), n / max(n.max(), 1)


# ---- R58: Lomb-Scargle on gappy data, matrix-profile discord, orbit envelope ----
def ls_peaks(t, y, fmin, fmax, n=20000, top=3):
    """Lomb-Scargle (uneven sampling / gaps) -> top peaks (freq, power) and false-alarm prob of the best."""
    from astropy.timeseries import LombScargle
    ls = LombScargle(t, y); f = np.linspace(fmin, fmax, n); p = ls.power(f)
    idx = []; w = max(5 * (f[1] - f[0]), 3.0 / (np.max(t) - np.min(t)))   # skip window sidelobes (~1/T span)
    for i in np.argsort(p)[::-1]:
        if all(abs(f[i] - f[j]) > w for j in idx): idx.append(i)
        if len(idx) == top: break
    return [(f[i], p[i]) for i in idx], float(ls.false_alarm_probability(p[idx[0]]))


def discord(x, m):
    """Naive matrix profile (z-normalised Euclidean, exclusion zone m/2) via sliding dot products.
    O(n^2) with FFT-free numpy rows: fine for n <= ~20 000. Returns (index, distance, profile)."""
    x = np.asarray(x, float); n = len(x) - m + 1
    W = np.lib.stride_tricks.sliding_window_view(x, m)
    Z = (W - W.mean(1, keepdims=True)) / (W.std(1, keepdims=True) + 1e-12)
    mp = np.full(n, np.inf); ex = m // 2
    for i in range(n):
        d = np.sqrt(np.maximum(2 * m * (1 - Z @ Z[i] / m), 0))
        d[max(0, i - ex):i + ex + 1] = np.inf; mp[i] = d.min()
    k = int(np.argmax(np.where(np.isfinite(mp), mp, -1)))
    return k, float(mp[k]), mp


def phase_envelope(ref_orbits, lo=1, hi=99):
    """ref_orbits: (n_orbits, n_phase). Returns (q_lo, median, q_hi) per phase bin (fan chart)."""
    return np.percentile(ref_orbits, [lo, 50, hi], axis=0)


def outside_fraction(orbit, env):
    q_lo, _, q_hi = env
    return float(((orbit < q_lo) | (orbit > q_hi)).mean())

# --- drill R68 (telemetry cycle 7): LTTB plotting, confounded slow trend, pair-correlation break ---
def lttb(t, y, n_out):
    """Largest-Triangle-Three-Buckets downsampling (Steinarsson 2013), vectorised per bucket. Returns indices."""
    import numpy as np
    N = len(y)
    if n_out >= N or n_out < 3: return np.arange(N)
    edges = np.linspace(1, N - 1, n_out - 1).astype(int); idx = [0]; a = 0
    for i in range(n_out - 2):
        s, e = edges[i], edges[i + 1]
        ns, ne = edges[i + 1], (edges[i + 2] if i + 2 < len(edges) else N)
        cx, cy = t[ns:ne].mean(), y[ns:ne].mean()
        area = np.abs((t[a] - cx) * (y[s:e] - y[a]) - (t[a] - t[s:e]) * (cy - y[a]))
        a = s + int(area.argmax()); idx.append(a)
    idx.append(N - 1); return np.array(idx)

def trend_with_covariates(t_days, y, covars):
    """OLS y = c0 + slope*t + sum b_k cov_k. Returns (slope per day, 1-sigma, naive slope without covariates).
    Use for slow degradation hidden under beta-angle/seasonal thermal swings. Note: residuals are autocorrelated;
    inflate sigma (e.g. by sqrt((1+r1)/(1-r1))) before claiming significance."""
    import numpy as np
    X = np.column_stack([np.ones_like(t_days), t_days] + list(covars))
    b, *_ = np.linalg.lstsq(X, y, rcond=None); r = y - X @ b
    r1 = np.corrcoef(r[:-1], r[1:])[0, 1]; s2 = r.var(ddof=X.shape[1]) * (1 + r1) / (1 - r1)
    cov = s2 * np.linalg.inv(X.T @ X); naive = np.polyfit(t_days, y, 1)[0]
    return b[1], np.sqrt(cov[1, 1]), naive

def pair_break_ewma(a, b, n_train, lam=0.02, k=5.0):
    """Two sensors that should track (same plate): fit b = c0 + c1 a on training, EWMA of residual / sigma.
    Flags slow divergence while both stay inside limits. Returns (ewma z, first alarm index or None)."""
    import numpy as np
    c1, c0 = np.polyfit(a[:n_train], b[:n_train], 1); r = b - (c0 + c1 * a); s = r[:n_train].std()
    z = np.empty(len(r)); m = 0.0
    for i, v in enumerate(r / s): m = lam * v + (1 - lam) * m; z[i] = m
    lim = k * np.sqrt(lam / (2 - lam)); hit = np.nonzero(np.abs(z[n_train:]) > lim)[0]
    return z, (int(hit[0]) + n_train if len(hit) else None)

# --- drill R78 (telemetry cycle 8): Bayesian blocks, CUSUM ARL design, lead-lag root cause ---
def bayesian_blocks_events(t, p0=0.01):
    """Scargle 2013 Bayesian blocks for event (TTE) data, O(N^2) DP, no astropy needed. Returns block edges.
    Fitness per block N(log N - log T); prior ncp = 4 - log(73.53 p0 N^-0.478)."""
    import numpy as np
    t = np.sort(np.asarray(t, float)); N = len(t)
    edges = np.r_[t[0], 0.5 * (t[1:] + t[:-1]), t[-1]]; L = t[-1] - edges
    ncp = 4 - np.log(73.53 * p0 * N ** -0.478)
    best = np.zeros(N); last = np.zeros(N, int)
    for R in range(N):
        T = L[:R + 1] - L[R + 1]; Nk = np.cumsum(np.ones(R + 1)[::-1])[::-1]
        fit = Nk * (np.log(Nk) - np.log(T)) - ncp
        fit[1:] += best[:R]; i = int(np.argmax(fit)); last[R] = i; best[R] = fit[i]
    cp = []; ind = N
    while ind > 0: cp.append(ind); ind = last[ind - 1]
    cp.append(0); return edges[np.array(cp[::-1])]

def cusum_arl(k, h, shift=0.0, n_runs=400, max_n=200000, seed=0):
    """Monte Carlo average run length of a one-sided Gaussian CUSUM S=max(0,S+x-k) > h, x~N(shift,1).
    Vectorised over runs. Also Siegmund approx for ARL0 (shift=0)."""
    import numpy as np
    rng = np.random.default_rng(seed); S = np.zeros(n_runs); rl = np.full(n_runs, max_n); alive = np.ones(n_runs, bool)
    for i in range(max_n):
        S[alive] = np.maximum(0, S[alive] + rng.normal(shift, 1, alive.sum()) - k)
        hit = alive & (S > h); rl[hit] = i + 1; alive &= ~hit
        if not alive.any(): break
    d = k - shift; b = h + 1.166
    sieg = (np.exp(2 * d * b) - 2 * d * b - 1) / (2 * d * d) if d != 0 else b * b
    return rl.mean(), sieg

def lead_lag(x, y, max_lag):
    """Lag (samples) maximising cross-correlation of first differences: >0 means x leads y. Returns (lag, r)."""
    import numpy as np
    dx = np.diff(x); dy = np.diff(y); dx = (dx - dx.mean()) / dx.std(); dy = (dy - dy.mean()) / dy.std()
    best = (0, -2)
    for L in range(-max_lag, max_lag + 1):
        a, b = (dx[:len(dx) - L], dy[L:]) if L >= 0 else (dx[-L:], dy[:len(dy) + L])
        r = float(np.mean(a * b))
        if r > best[1]: best = (L, r)
    return best
