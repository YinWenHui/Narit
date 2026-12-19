"""Topic 5a: automated per-channel calibration with QA flags (paper future work: per-channel calibration,
long-term channel diagnostics). Everything here is INFERRED design, tested on simulation built from paper scales:
baselines = ASR Table 2, noise ~2.9 ADC (Fig 8), gain ~21.5 keV/ADC (Table 3), Am/Pu lines.
"""
import numpy as np
from scipy.optimize import curve_fit
from scipy.special import erfc, erfcx
from paper_data import TABLE2_BASELINE, E_AM241_KEV, E_PU239_KEV

def emg_left(x, A, mu, s, tau):
    """low-energy-tail EMG, numerically stable (erfcx for large argument)."""
    b = (s/tau + (x - mu)/s)/np.sqrt(2)
    a = s**2/(2*tau**2) + (x - mu)/tau
    with np.errstate(over="ignore", invalid="ignore"):
        v = np.where(b > 0, np.exp(-(x - mu)**2/(2*s**2))*erfcx(np.abs(b)), np.exp(np.minimum(a, 700))*erfc(b))
    return A/(2*tau)*v
def two_peaks(x, A1, m1, A2, m2, s, tau):
    return emg_left(x, A1, m1, s, tau) + emg_left(x, A2, m2, s, tau)

def simulate_channels(seed=7, n_events=4000, frac_baseline=0.5):
    rng = np.random.default_rng(seed)
    base = np.concatenate([TABLE2_BASELINE[l] for l in ("L1", "L2", "L6", "L7")])   # 64 channels
    nch = len(base)
    gain = rng.normal(21.5, 0.25, nch)                    # keV/ADC
    offset = rng.normal(0, 10, nch)                       # keV, small residual after pedestal subtraction (assumed)
    noise = rng.normal(2.9, 0.15, nch)
    truth = np.zeros(nch, int)                            # 0 ok, 1 dead, 2 low-gain, 3 noisy, 4 pedestal shift
    for c, k in ((5, 1), (19, 2), (33, 3), (50, 4), (61, 2)): truth[c] = k
    gain[truth == 2] *= 1.25                              # 25% more keV/ADC -> peaks 20% lower in ADC
    noise[truth == 3] *= 3.0
    spectra = []
    for c in range(nch):
        if truth[c] == 1: adc = base[c] + rng.normal(0, noise[c], n_events)        # no signal
        else:
            E = np.where(rng.random(n_events) < 0.5, E_AM241_KEV, E_PU239_KEV)
            E = E - rng.exponential(45, n_events)                                  # low-energy tail (keV)
            adc = base[c] + (E - offset[c])/gain[c] + rng.normal(0, noise[c], n_events)
            nb = int(frac_baseline/(1 - frac_baseline)*n_events) if frac_baseline < 1 else 0
            adc = np.concatenate([adc, base[c] + rng.normal(0, noise[c], nb)])      # no-hit samples (Fig 11 left peak)
        shift = 25 if truth[c] == 4 else 0                                          # pedestal moved since baseline run
        spectra.append(np.rint(adc + shift))
    return base, gain, offset, truth, spectra

def calibrate_channel(raw, ped, k=0.75, thr_mode="paper", sigma_ped=None):
    """baseline subtract -> adaptive threshold (paper eq 4) -> 2-peak EMG fit -> gain/offset + QA."""
    x = raw - ped
    thr = x.mean() + k*x.std() if thr_mode == "paper" else 5*sigma_ped     # paper eq.4 vs k*sigma_baseline
    sig = x[x > thr]
    qa = []
    if len(sig) < 0.1*len(x): return dict(qa=["no_signal"], gain=np.nan, off=np.nan)
    edges = np.arange(np.floor(sig.min()), np.ceil(sig.max()) + 1, 1.0)
    y, _ = np.histogram(sig, edges); c = 0.5*(edges[1:] + edges[:-1])
    R = E_PU239_KEV/E_AM241_KEV
    # initial Am position: the highest bin is either the Am or the Pu line -> test both hypotheses
    p_hi = c[np.argmax(y)]
    cand = [p_hi, p_hi/R]
    score = [np.interp(m, c, y) + np.interp(m*R, c, y) for m in cand]
    m0 = cand[int(np.argmax(score))]
    con = lambda xx, A1, A2, m1, s_, tau: two_peaks(xx, A1, m1, A2, m1*R, s_, tau)   # Pu tied to Am (offset 0)
    w = np.sqrt(np.maximum(y, 1))
    try:
        pc, _ = curve_fit(con, c, y, p0=[y.sum()/2, y.sum()/2, m0, 3, 2], sigma=w, maxfev=20000,
                          bounds=([0, 0, 0.5*m0, 0.3, 0.05], [np.inf, np.inf, 1.5*m0, 30, 30]))
    except RuntimeError:
        return dict(qa=["fit_fail"], gain=np.nan, off=np.nan)
    A1, A2, m1, s, tau = pc
    g0 = E_AM241_KEV/m1
    try:   # free 2-point fit, started from the constrained answer (to show the lever-arm problem)
        pf, _ = curve_fit(two_peaks, c, y, p0=[A1, m1, A2, m1*R, s, tau], sigma=w, maxfev=20000)
        gain = (E_AM241_KEV - E_PU239_KEV)/(pf[1] - pf[3]); off = E_AM241_KEV - gain*pf[1]
    except RuntimeError:
        gain = off = np.nan
    m2 = m1*R; p = [A1, m1, A2, m2, s, tau]
    below = x[x <= thr]
    if len(below) > 50:
        ped_resid = float(np.median(below[np.abs(below - np.median(below)) < 15]))
        if abs(ped_resid) > 3*3.0: qa.append("pedestal_shift")      # 3 sigma of baseline noise (~3 ADC)
    resid = (y - two_peaks(c, *p))/np.sqrt(np.maximum(y, 1)); chi2 = np.sum(resid**2)/(len(c) - 6)
    return dict(gain=gain, off=off, g0=g0, sigma=s, chi2=chi2, m1=m1, m2=m2, qa=qa)

def run(seed=7, frac_baseline=0.5, thr_mode="paper"):
    base, gain, offset, truth, spectra = simulate_channels(seed, frac_baseline=frac_baseline)
    res = [calibrate_channel(s, b, thr_mode=thr_mode, sigma_ped=3.0) for s, b in zip(spectra, base)]
    g = np.array([r.get("g0", np.nan) for r in res]); g2 = np.array([r["gain"] for r in res]); sg = np.array([r.get("sigma", np.nan) for r in res])
    m1 = np.array([r.get("m1", np.nan) for r in res])
    # fleet-level QA: relative deviation from the layer-fleet median (robust, interpretable thresholds)
    medg = np.nanmedian(g); meds = np.nanmedian(sg)
    flags = {}
    for c, r in enumerate(res):
        f = list(r["qa"])
        if "no_signal" not in f and "fit_fail" not in f:
            if abs(g[c]/medg - 1) > 0.05: f.append("gain_outlier")
            if sg[c] > 1.5*meds: f.append("noisy")
        flags[c] = f
    # pedestal-shift check against a fresh baseline run: compare stored pedestal with median of lowest 20% (inferred)
    tp = sum(1 for c in range(64) if truth[c] and flags[c]); fp = sum(1 for c in range(64) if not truth[c] and flags[c])
    fn = [c for c in range(64) if truth[c] and not flags[c]]
    ok = (truth == 0) & np.isfinite(g)
    gain_err = np.abs(g[ok] - gain[ok])/gain[ok]*100
    gain2_err = np.abs(g2[ok] - gain[ok])/gain[ok]*100
    return dict(gain2pt_err_median_pct=float(np.median(gain2_err)), gain2pt_err_p90_pct=float(np.percentile(gain2_err, 90)),flags={c: f for c, f in flags.items() if f}, truth={c: int(t) for c, t in enumerate(truth) if t},
                tp=tp, fp=fp, missed=fn, gain_err_median_pct=float(np.median(gain_err)), gain_err_max_pct=float(gain_err.max()))

def threshold_lesson(seed=7):
    """paper eq.4 threshold uses signal mean/std. If almost every sample is a real pulse (high occupancy, or a run with
    no baseline samples) the threshold lands inside the peaks and removes the lower line (Pu)."""
    out = {}
    for fb in (0.5, 0.0):
        base, gain, offset, truth, sp = simulate_channels(seed, frac_baseline=fb)
        c = 0; x = sp[c] - base[c]
        thr = x.mean() + 0.75*x.std(); pu_adc = E_PU239_KEV/gain[c]
        out[fb] = dict(threshold_ADC=round(float(thr), 1), Pu_peak_ADC=round(float(pu_adc), 1), Pu_survives=bool(thr < pu_adc - 6))
    return out

if __name__ == "__main__":
    import warnings; warnings.filterwarnings("ignore")
    print("threshold lesson:", threshold_lesson())
    for fb, mode in ((0.5, "paper"), (0.0, "paper"), (0.0, "baseline5sigma")):
        r = run(frac_baseline=fb, thr_mode=mode)
        print(f"\n== frac_baseline={fb} threshold={mode}")
        for k, v in r.items(): print(" ", k, v)
