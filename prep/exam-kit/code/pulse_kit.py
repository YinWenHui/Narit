"""pulse_kit: digital pulse processing for DSSD/BGO-type preamp signals (added drill round 8, 19 Dec 2026).
make_pulses(...)         synthetic charge-preamp trace: step rise + exp decay (tau), noise, Poisson arrivals
trapezoid(x, k, m, tau)  Jordanov trapezoidal shaper with pole-zero (decay) correction; flat top height = amplitude
fast_trigger(x, ...)     short trapezoid + threshold -> pulse times; pile-up flag if two triggers < window
fit_doublet(...)         two tailed lines, FIXED separation (ADC) + FIXED intensity ratio
flattop_flags(...)       unresolved pile-up via bent flat top"""
import numpy as np
from scipy.optimize import curve_fit

def make_pulses(n=200_000, rate_per_sample=2e-4, tau=500.0, rise=10, amps=(1.0,), probs=None, noise=0.01, seed=0):
    rng = np.random.default_rng(seed); t = np.flatnonzero(rng.random(n) < rate_per_sample)
    a = rng.choice(amps, size=t.size, p=probs); x = np.zeros(n)
    k = np.arange(n)
    imp = np.zeros(n); imp[t] = a
    h = np.exp(-np.arange(int(8 * tau)) / tau); r = np.minimum(np.arange(int(8 * tau)) / rise, 1.0)
    from scipy.signal import fftconvolve
    x = fftconvolve(imp, h * r)[:n] + rng.normal(0, noise, n)
    return x, t, a

def trapezoid(x, k, m, tau):
    """Jordanov & Knoll (1994) recursive trapezoid. k = rise length, m = flat top, tau = decay (samples). Output height ~ amplitude*k."""
    x = np.asarray(x, float); n = x.size; l = k + m
    def d(i): return np.concatenate([np.zeros(i), x[:-i]]) if i else x
    dkl = x - d(k) - d(l) + d(k + l)
    M = tau                                           # pole-zero: removes exponential decay so the top is flat
    p = np.cumsum(dkl); r = p + M * dkl
    return np.cumsum(r) / (M * k)

def energy_from_trap(trap, t_trig, k, m):
    """Sample the flat top at trigger + k + m//2 (peaking time)."""
    idx = np.clip(np.asarray(t_trig) + k + m // 2, 0, trap.size - 1); return trap[idx]

def fast_trigger(x, k=10, tau=500.0, thr=0.3, holdoff=10):
    """k should be >= pulse rise time (else the fast trap never reaches full height). Returns crossing index (lags true start by ~k/2..k)."""
    f = trapezoid(x, k, 0, tau); above = f > thr
    starts = np.flatnonzero(above[1:] & ~above[:-1]) + 1
    out = []; last = -10**9
    for s in starts:
        if s - last >= holdoff: out.append(s); last = s
    return np.array(out) - 1

def pileup_flags(t_trig, window):
    t = np.asarray(t_trig); dt_prev = np.diff(t, prepend=-10**9); dt_next = np.diff(t, append=10**9)
    return (dt_prev < window) | (dt_next < window)

def tail_gauss(x, A, mu, s, tau):        # Gaussian with low-side exp tail = tmkit.emg (numerically stable)
    import tmkit; return tmkit.emg(x, A, mu, s, tau)

def fit_doublet(x, y, sep_adc, ratio, p0):
    """Two low-tail lines with FIXED separation sep_adc (= dE / gain from an earlier 2-source calibration) and FIXED
    intensity ratio I2/I1. Free: A, mu1, sigma, tau (shared). Do NOT also free gain+offset: a 17-ADC doublet
    with sigma ~9 ADC cannot calibrate gain (degenerate; drill R8.3 got gain -9 %).  Returns params, cov, model."""
    def model(xx, A, mu1, s, tau):
        return tail_gauss(xx, A, mu1, s, tau) + tail_gauss(xx, A * ratio, mu1 - sep_adc, s, tau)
    p, C = curve_fit(model, x, y, p0=p0, sigma=np.sqrt(np.maximum(y, 1)), maxfev=20000)
    return dict(zip(['A', 'mu1', 'sigma', 'tau'], p)), C, model

def flattop_flags(trap, t_trig, k, m, tol=0.03):
    """Unresolved pile-up (2 pulses closer than the fast-trigger resolution) bends the flat top:
    compare trapezoid at start vs end of the flat top; |diff|/height > tol -> flag."""
    t = np.asarray(t_trig); n = trap.size
    a = trap[np.clip(t + k + 2, 0, n - 1)]; b = trap[np.clip(t + k + m - 2, 0, n - 1)]
    return np.abs(a - b) > tol * np.maximum(np.abs(b), 1e-9)

# ---- added drill round 19 (19 Dec): calibration with uncertainty, in-flight MIP (Landau) peak, temperature gain correction ----
def calib_fit(adc, E, sig_adc, deg=1):
    """Weighted polynomial fit E(ADC) with peak-position errors sig_adc propagated through the slope (effective variance).
    Returns coeffs (highest power first), covariance, chi2, dof, AIC."""
    adc, E, s = map(lambda a: np.asarray(a, float), (adc, E, sig_adc))
    c = np.polyfit(adc, E, deg)
    for _ in range(3):                                         # effective variance: sigma_E = |dE/dADC| * sigma_ADC
        sE = np.abs(np.polyval(np.polyder(c), adc)) * s
        c, C = np.polyfit(adc, E, deg, w=1 / sE, cov='unscaled')
    chi2 = float(np.sum(((E - np.polyval(c, adc)) / sE) ** 2)); dof = len(adc) - (deg + 1)
    return c, C, chi2, dof, chi2 + 2 * (deg + 1)

def energy_unc(c, C, adc):
    """1-sigma calibration uncertainty of E at given ADC (covariance propagation, J C J^T)."""
    adc = np.atleast_1d(np.asarray(adc, float)); J = np.vstack([adc ** k for k in range(len(c) - 1, -1, -1)]).T
    return np.sqrt(np.einsum('ij,jk,ik->i', J, C, J))

def fit_moyal(values, bins=200, rng=None):
    """Fit a Moyal (Landau approximation) to energy-loss values of MIPs. Returns MPV, width and their errors."""
    from scipy.stats import moyal
    cnt, ed = np.histogram(values, bins=bins, range=rng); x = 0.5 * (ed[1:] + ed[:-1])
    f = lambda xx, A, mpv, w: A * moyal.pdf(xx, mpv, w)
    p0 = [cnt.sum() * (ed[1] - ed[0]), x[np.argmax(cnt)], np.std(values) / 3]
    p, Cv = curve_fit(f, x, cnt, p0=p0, sigma=np.sqrt(np.maximum(cnt, 1)))
    return dict(mpv=p[1], width=p[2], mpv_err=np.sqrt(Cv[1, 1]), width_err=np.sqrt(Cv[2, 2]))

def temp_gain_correct(adc, temp, peak_fn, nbins=6, T_ref=None):
    """Bin events by detector temperature, measure the reference peak in each bin (peak_fn(values)->position),
    fit position = a + b*T, return corrected ADC scaled to T_ref, plus (b/a per degC) and per-bin table."""
    temp = np.asarray(temp, float); adc = np.asarray(adc, float)
    edges = np.quantile(temp, np.linspace(0, 1, nbins + 1)); Tc, P = [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (temp >= lo) & (temp <= hi); Tc.append(temp[m].mean()); P.append(peak_fn(adc[m]))
    b, a = np.polyfit(Tc, P, 1); T_ref = np.mean(Tc) if T_ref is None else T_ref
    corr = adc * (a + b * T_ref) / (a + b * temp)
    return corr, b / (a + b * T_ref), list(zip(Tc, P))
