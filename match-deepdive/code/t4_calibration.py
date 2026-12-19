"""Topic 4: calibration and energy resolution, using the papers' own tables.
Needs numpy + scipy.
"""
import numpy as np
from scipy.optimize import curve_fit
from scipy.special import erfc
from paper_data import (TABLE2_BASELINE, TABLE3, STD_REPORTED, PU_OUTLIERS, TABLE4, LSENS_T1,
                        E_AM241_KEV, E_PU239_KEV, FIG8_SIGMA_APPROX)

LAYER_OF = {"L1-Z": ("L1", "Z"), "L2-X": ("L2", "X"), "L6-X": ("L6", "X"), "L7-Z": ("L7", "Z")}

def check_channel_mapping():
    """raw - filtered should equal the subtracted baseline. Test both mappings: Z = ch9-16 (Table 2 / Sec 4.2)
    vs Z = ch1-8 (Fig 10 caption)."""
    res = {}
    for mapping in ("Z=ch9-16", "Z=ch1-8"):
        errs = []
        for (ld, src), (raw, filt) in TABLE3.items():
            L, d = LAYER_OF[ld]
            b = np.array(TABLE2_BASELINE[L])
            zfirst = mapping == "Z=ch1-8"
            sl = slice(0, 8) if (d == "Z") == zfirst else slice(8, 16)
            errs.append(np.abs(np.array(raw) - np.array(filt) - b[sl]))
        res[mapping] = float(np.mean(np.concatenate(errs)))
    return res

def reproduce_std():
    rows = []
    for key, (raw, filt) in TABLE3.items():
        ld, src = key
        raw, filt = np.array(raw), np.array(filt)
        m = np.ones(8, bool)
        if src == "Pu" and ld in PU_OUTLIERS: m[np.array(PU_OUTLIERS[ld]) - 1] = False
        for ddof in (0, 1):
            rows.append((ld, src, ddof, raw[m].std(ddof=ddof), filt[m].std(ddof=ddof), *STD_REPORTED[key]))
    return rows

def robust_z(x):
    med = np.median(x); mad = 1.4826*np.median(np.abs(x - med))
    return (x - med)/(mad if mad > 0 else 1e-9)

def per_strip_calibration(zcut=5.0):
    """(a) Fig-14 style single-point gain E/ADC; (b) two-point gain+offset from Am & Pu; (c) robust-z QA flags."""
    out = {}
    for ld in LAYER_OF:
        am = np.array(TABLE3[(ld, "Am")][1]); pu = np.array(TABLE3[(ld, "Pu")][1])
        g_am = E_AM241_KEV/am; g_pu = E_PU239_KEV/pu
        g2 = (E_AM241_KEV - E_PU239_KEV)/(am - pu); off = E_AM241_KEV - g2*am
        z_pu = robust_z(g_pu)
        ratio = am/pu   # ideal 5486/5157 = 1.0638 if offset = 0
        out[ld] = dict(g_am=g_am, g_pu=g_pu, g2=g2, off=off, z_pu=z_pu, flag=np.where(np.abs(z_pu) > zcut)[0] + 1,
                       ratio=ratio)
    return out

def resolution_budget(keV_per_adc=None):
    """Table 4 resolution -> FWHM in keV and ADC; remove electronic noise (Fig 8 sigma) in quadrature."""
    if keV_per_adc is None:
        keV_per_adc = E_AM241_KEV/np.mean([np.mean(TABLE3[(ld, "Am")][1]) for ld in LAYER_OF])
    s_noise = np.mean(FIG8_SIGMA_APPROX)*keV_per_adc
    rows = []
    for (ld, src), (r2, res, lo, hi) in TABLE4.items():
        E = E_AM241_KEV if src == "Am" else E_PU239_KEV
        fwhm = res/100*E; sig = fwhm/2.3548
        other = np.sqrt(max(sig**2 - s_noise**2, 0))
        rows.append((ld, src, res, fwhm, fwhm/keV_per_adc, s_noise, other))
    return keV_per_adc, rows

def lsens_checks():
    wins = {"Am": {}, "Pu": {}}
    for (L, model), (am, pu, (wa, wp)) in LSENS_T1.items():
        wins["Am"][model] = wins["Am"].get(model, 0) + wa; wins["Pu"][model] = wins["Pu"].get(model, 0) + wp
    r2 = [v[0][0] for v in LSENS_T1.values()] + [v[1][0] for v in LSENS_T1.values()]
    low_chi = [(k, v[0][1]) for k, v in LSENS_T1.items() if v[0][1] < 0.1]
    return wins, (min(r2), max(r2)), low_chi

# ---------- peak models (LSENS eq 1-4) ----------
def gauss(x, A, mu, s): return A*np.exp(-(x - mu)**2/(2*s**2))
def g_exp(x, A, mu, s, B, lam):  # paper eq 2 written for x<mu side (low-energy tail)
    return gauss(x, A, mu, s) + np.where(x < mu, B*np.exp(-lam*(mu - x)), 0.0)
def emg_left(x, A, mu, s, tau):
    # low-energy (left) tail EMG, = Hyper-EMG with one tail
    return A/(2*tau)*np.exp(s**2/(2*tau**2) + (x - mu)/tau)*erfc((s/tau + (x - mu)/s)/np.sqrt(2))
def hyper_emg_left(x, A, mu, s, t1, t2, eta):
    return eta*emg_left(x, A, mu, s, t1) + (1 - eta)*emg_left(x, A, mu, s, t2)

def fwhm_numeric(f, p, lo, hi):
    x = np.linspace(lo, hi, 20001); y = f(x, *p); h = y.max()/2; idx = np.where(y >= h)[0]
    return x[idx[-1]] - x[idx[0]], x[np.argmax(y)]

def fit_models(seed=4, n=30000):
    """synthetic Am-241 spectrum at the paper's ADC scale (peak ~254, sigma ~3, low tail): fit 4 models, rank by AIC."""
    rng = np.random.default_rng(seed)
    x = 254 + rng.normal(0, 3.0, n) - np.where(rng.random(n) < 0.7, rng.exponential(2.0, n), rng.exponential(9.0, n))
    edges = np.arange(200, 275, 1.0); y, _ = np.histogram(x, edges); c = 0.5*(edges[1:] + edges[:-1])
    sy = np.sqrt(np.maximum(y, 1))
    mods = {"Gaussian": (gauss, [y.max(), 252, 3]),
            "G+Exp": (g_exp, [y.max(), 252, 3, y.max()/10, 0.2]),
            "EMG": (emg_left, [y.sum(), 254, 3, 3]),
            "HyperEMG": (hyper_emg_left, [y.sum(), 254, 3, 2, 9, 0.7])}
    bounds = {"Gaussian": ([0, 200, 0.1], [np.inf, 300, 30]),
              "G+Exp": ([0, 200, 0.1, 0, 1e-3], [np.inf, 300, 30, np.inf, 10]),
              "EMG": ([0, 200, 0.1, 0.05], [np.inf, 300, 30, 50]),
              "HyperEMG": ([0, 200, 0.1, 0.05, 0.05, 0], [np.inf, 300, 30, 50, 80, 1])}
    rows = []
    for name, (f, p0) in mods.items():
        p, _ = curve_fit(f, c, y, p0=p0, sigma=sy, absolute_sigma=True, bounds=bounds[name], maxfev=40000)
        r = (y - f(c, *p))/sy; chi2 = float(np.sum(r**2)); dof = len(c) - len(p)
        rss = float(np.sum((y - f(c, *p))**2))
        aic = chi2 + 2*len(p)   # same weighted Gaussian likelihood (known sigma_i) that curve_fit minimised
        r2 = 1 - rss/np.sum((y - y.mean())**2)
        fw, peak = fwhm_numeric(f, p, 200, 275)
        rows.append((name, chi2/dof, r2, aic, fw, peak, fw/peak*100))
    # chi2 with inflated errors (what chi2/dof << 1 would mean)
    return rows

def main():
    print("channel mapping mean|raw-filt-baseline|:", check_channel_mapping())
    print("\nSTD of strip means (layer, src, ddof, raw, filt, paper_raw, paper_filt)")
    for r in reproduce_std(): print("  ", r[0], r[1], r[2], *(round(v, 2) for v in r[3:]))
    cal = per_strip_calibration()
    print("\nper-strip calibration")
    for ld, d in cal.items():
        print(f"  {ld} gain_Am keV/ADC {np.round(d['g_am'],2)}")
        print(f"  {ld} gain_Pu keV/ADC {np.round(d['g_pu'],2)} robust-z flags strips {d['flag'].tolist()}")
        print(f"  {ld} 2-pt gain {np.round(d['g2'],1)} offset keV {np.round(d['off'],0)} Am/Pu ratio {np.round(d['ratio'],3)}")
    k, rows = resolution_budget()
    print(f"\nresolution budget (keV/ADC={k:.2f}); cols: layer src res% FWHM_keV FWHM_ADC sigma_noise_keV sigma_other_keV")
    for r in rows: print("  ", r[0], r[1], *(round(v, 1) for v in r[2:]))
    wins, r2rng, low = lsens_checks()
    print("\nLSENS AIC wins", wins, "| R2 range", r2rng, "| chi2/dof<0.1:", low)
    print("\nsynthetic fit (model, chi2/dof, R2, AIC, FWHM_ADC, peak_ADC, res%)")
    for r in fit_models(): print("  ", r[0], *(round(v, 3) for v in r[1:]))

if __name__ == "__main__":
    main()
