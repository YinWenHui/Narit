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


# ---------------------------------------------------------------- drill R29 helpers
def fit_peak_poisson(x_edges, counts, p0, bg='const'):
    """Binned Poisson maximum-likelihood (Cash) fit of Gaussian + const background. Use when bins have < ~10
    counts (low rate / short runs): least-squares with sigma=sqrt(n) (Neyman) biases area LOW and drops empty bins.
    p0 = (A_area, mu, sigma, b_per_bin). Returns (params, errors from inverse Hessian, cash value)."""
    from scipy.optimize import minimize
    from scipy.stats import norm
    e = np.asarray(x_edges, float); n = np.asarray(counts, float)
    def model(p):
        A, mu, s, b = p; return A * np.diff(norm.cdf(e, mu, abs(s))) + max(b, 0)
    def nll(p):
        m = np.clip(model(p), 1e-12, None); return float((m - n * np.log(m)).sum())
    r = minimize(nll, p0, method='Nelder-Mead', options=dict(xatol=1e-8, fatol=1e-10, maxiter=20000))
    # numerical Hessian for errors
    p = r.x; h = np.maximum(np.abs(p) * 1e-4, 1e-6); H = np.zeros((4, 4))
    for i in range(4):
        for j in range(4):
            ei = np.eye(4)[i] * h[i]; ej = np.eye(4)[j] * h[j]
            H[i, j] = (nll(p + ei + ej) - nll(p + ei - ej) - nll(p - ei + ej) + nll(p - ei - ej)) / (4 * h[i] * h[j])
    err = np.sqrt(np.clip(np.diag(np.linalg.pinv(H)), 0, None)); return p, err, 2 * r.fun

def fit_peak_neyman(x_edges, counts, p0):
    """Least squares with sigma = sqrt(n), empty bins dropped (the common wrong default) — for comparison."""
    from scipy.optimize import curve_fit
    from scipy.stats import norm
    e = np.asarray(x_edges, float); n = np.asarray(counts, float); c = 0.5 * (e[1:] + e[:-1]); w = np.diff(e)
    f = lambda x, A, mu, s, b: A * norm.pdf(x, mu, abs(s)) * w[0] + b
    m = n > 0; p, C = curve_fit(f, c[m], n[m], p0=p0, sigma=np.sqrt(n[m]), absolute_sigma=True, maxfev=20000)
    return p, np.sqrt(np.diag(C))

def snip_background(y, iters=20, lls=True, smooth=0):
    """SNIP (Statistics-sensitive Non-linear Iterative Peak-clipping) background estimate for spectra.
    LLS transform log(log(sqrt(y+1)+1)+1) compresses dynamic range. iters ~ peak FWHM in bins.
    smooth=k: moving average of 2k+1 bins first. Without it min-clipping follows DOWNWARD Poisson
    fluctuations -> background biased low by ~1-2 sigma per bin (drill R29.2: +5400 on a 5000-count peak)."""
    y = np.asarray(y, float)
    if smooth: y = np.convolve(np.pad(y, smooth, mode='edge'), np.ones(2 * smooth + 1) / (2 * smooth + 1), 'valid')
    v = np.log(np.log(np.sqrt(y + 1) + 1) + 1) if lls else y.copy()
    for p in range(1, iters + 1):
        a = v.copy(); a[p:-p] = np.minimum(v[p:-p], 0.5 * (v[:-2 * p] + v[2 * p:])); v = a
    return (np.exp(np.exp(v) - 1) - 1) ** 2 - 1 if lls else v

def sipm_saturation(npe, ncells):
    """Fired cells for npe photo-electrons on a SiPM with ncells microcells (no recovery): N(1 - exp(-npe/N))."""
    return ncells * (1 - np.exp(-np.asarray(npe, float) / ncells))

def sipm_desaturate(nfired, ncells):
    """Inverse: npe = -N ln(1 - nfired/N). Diverges near nfired -> N: flag > 0.9 N as saturated."""
    f = np.clip(np.asarray(nfired, float) / ncells, 0, 0.999999); return -ncells * np.log(1 - f)


# ---------------------------------------------------------------- drill R39 helpers
def unfold_bayes(measured, R, prior=None, iters=4):
    """Iterative Bayesian unfolding (D'Agostini). R[j, i] = P(measured bin j | true bin i) (columns sum to
    efficiency eps_i <= 1). Few iterations = implicit regularisation (stop when the change is small). Returns true counts."""
    m = np.asarray(measured, float); R = np.asarray(R, float); eps = R.sum(0)
    t = np.full(R.shape[1], m.sum() / R.shape[1]) if prior is None else np.asarray(prior, float)
    for _ in range(iters):
        fold = R @ t; fold[fold == 0] = 1e-12
        t = t / np.where(eps > 0, eps, 1) * (R.T @ (m / fold))
    return t

def truncated_mean(dedx, drop_high=1):
    """dE/dx estimator from N layers: drop the `drop_high` largest samples (Landau tail) then average."""
    x = np.sort(np.asarray(dedx, float), axis=-1); return x[..., :x.shape[-1] - drop_high].mean(-1)

def separation_power(a, b):
    """|mean_a - mean_b| / sqrt((var_a + var_b)/2): how many sigma two populations are apart."""
    return abs(np.mean(a) - np.mean(b)) / np.sqrt((np.var(a) + np.var(b)) / 2)

def cfd_time(wave, frac=0.3, delay=None, dt=1.0, thr=None):
    """Digital constant-fraction discriminator: y = frac*x(t) - x(t-delay) (inverted-delayed form), zero crossing by
    linear interpolation after the arming threshold. If delay is None use the amplitude-fraction method:
    time where x crosses frac*max (also walk-free). Returns time in units of dt (NaN if none)."""
    x = np.asarray(wave, float)
    if delay is None:
        lvl = frac * x.max(); k = int(np.argmax(x >= lvl))
        if k == 0: return np.nan
        return (k - 1 + (lvl - x[k - 1]) / (x[k] - x[k - 1])) * dt
    y = frac * x[delay:] - x[:-delay]; arm = np.argmax(x[delay:] > (thr if thr else 0.1 * x.max()))
    s = np.nonzero((y[arm:-1] > 0) & (y[arm + 1:] <= 0))[0]
    if not len(s): return np.nan
    k = arm + s[0]; return (k + delay + y[k] / (y[k] - y[k + 1])) * dt

def leading_edge_time(wave, thr, dt=1.0):
    x = np.asarray(wave, float); k = int(np.argmax(x >= thr))
    return np.nan if k == 0 else (k - 1 + (thr - x[k - 1]) / (x[k] - x[k - 1])) * dt


# ---------------------------------------------------------------- drill R49 helpers
def optimal_filter(template, noise_traces):
    """Frequency-domain optimal (matched) filter for amplitude with COLOURED noise: A = sum(S* X / J) / sum(|S|^2 / J),
    J = noise PSD averaged from pulse-free traces. Returns a function trace -> amplitude (template peak = 1)."""
    S = np.fft.rfft(template); J = np.mean(np.abs(np.fft.rfft(noise_traces, axis=1)) ** 2, 0); J[J == 0] = np.inf
    w = np.conj(S) / J; norm = np.real(np.sum(w * S))
    return lambda x: float(np.real(np.sum(w * np.fft.rfft(x))) / norm)

def line_search_lrt(counts, bkg_per_bin, width_bins=2):
    """Scan a narrow line over all positions on a known flat background; Poisson LRT q = 2[sum n ln(n/b) - (n-b)]
    in a window of width_bins. Returns (max local q, position). Local Z ~ sqrt(q)."""
    n = np.asarray(counts, float); qs = []
    for i in range(len(n) - width_bins + 1):
        o = n[i:i + width_bins].sum(); e = bkg_per_bin * width_bins
        qs.append(2 * (o * np.log(o / e) - (o - e)) if o > e else 0.0)
    qs = np.array(qs); return float(qs.max()), int(qs.argmax())

def crosstalk_matrix(single_strip_events, n):
    """Estimate linear crosstalk C (measured = C @ true) from events where ONLY strip i fired (true signal on i):
    column i = median(measured / measured[i]). Returns C; correct with np.linalg.solve(C, measured)."""
    C = np.eye(n)
    for i in range(n):
        ev = np.array([m for (k, m) in single_strip_events if k == i])
        if len(ev): C[:, i] = np.median(ev / ev[:, [i]], 0)
    return C


# ---- R59: eta position in DSSD, energy-resolution budget, dead-layer from angle scan ----
def eta_calibrate(eta_samples):
    """For uniform illumination, x(eta) = CDF of eta (in pitch units). Returns callable x(eta) in [0,1]."""
    e = np.sort(np.asarray(eta_samples)); c = np.linspace(0, 1, len(e))
    return lambda eta: np.interp(eta, e, c)


def resolution_budget(E_keV, fwhm_keV, w_eV=3.62, F_guess=0.12, fix_F=None):
    """Fit FWHM^2 = 2.355^2 (F*w*E + noise^2 + (c*E)^2) [keV units]. Returns dict(F, noise_keV, c, model).
    Fano and noise are degenerate-ish with few lines: fix F (Si ~0.115) when lines are few."""
    from scipy.optimize import least_squares
    E = np.asarray(E_keV, float); y = (np.asarray(fwhm_keV) / 2.355) ** 2; w = w_eV / 1e3
    def model(p, E):
        F = fix_F if fix_F is not None else p[0]
        return F * w * E + p[1] ** 2 + (p[2] * E) ** 2
    def res(p): return (model(p, E) - y) / y
    r = least_squares(res, [F_guess, 5.0, 1e-3], bounds=([0, 0, 0], [1, 100, 0.1]))
    F = fix_F if fix_F is not None else r.x[0]
    return dict(F=F, noise_keV=r.x[1], c=r.x[2],
                fwhm=lambda En: 2.355 * np.sqrt(model(r.x, np.asarray(En, float))))


def dead_layer_fit(theta_deg, E_meas, dEdx_keV_um):
    """E_meas = E0 - dEdx * t / cos(theta). Linear fit in sec(theta). Returns (E0, t_um, slope)."""
    s = 1 / np.cos(np.radians(theta_deg)); A = np.c_[np.ones_like(s), -s]
    (E0, k), *_ = np.linalg.lstsq(A, np.asarray(E_meas, float), rcond=None)
    return E0, k / dEdx_keV_um, k


# ---- R69: ENC vs shaping time, baseline under high rate, background-model systematic ----
def enc_vs_tau(tau_us, a_series, b_parallel, c_flicker=0.0):
    """ENC^2 = a/tau + b*tau + c (electrons^2). Optimum tau = sqrt(a/b), ENC_min^2 = 2 sqrt(ab) + c.
    b scales with leakage current (b ∝ I_leak); a with C_det^2 * e_n^2."""
    tau = np.asarray(tau_us, float)
    return np.sqrt(a_series / tau + b_parallel * tau + c_flicker)


def baseline_estimates(wave, trig_idx, pre=50, gap=10, mode='gated'):
    """mode 'gated': mean of samples [t-pre-gap, t-gap) before each trigger (pulse-free if rate is low);
    'continuous': mean over whole record (includes pulse tails -> biased up at high rate)."""
    if mode == 'continuous':
        return np.full(len(trig_idx), wave.mean())
    out = []
    for t in trig_idx:
        a, b = max(0, t - pre - gap), max(1, t - gap)
        out.append(np.median(wave[a:b]))   # median: robust to a pulse tail in the window
    return np.array(out)


def fit_peak_bkg(x, y, bkg='lin', p0=None):
    """Gaussian + polynomial background (deg 1 or 2), Poisson weights. Returns (mu, sigma_mu, chi2/ndf)."""
    from scipy.optimize import curve_fit
    deg = {'lin': 1, 'quad': 2, 'const': 0}[bkg]
    def f(x, A, mu, s, *c): return A * np.exp(-0.5 * ((x - mu) / s) ** 2) + np.polyval(c[::-1], x - x.mean())
    c0 = [np.median(y)] + [0.0] * deg
    p0 = p0 or [y.max() - np.median(y), x[np.argmax(y)], (x[-1] - x[0]) / 20]
    p, C = curve_fit(f, x, y, p0=p0 + c0, sigma=np.sqrt(np.maximum(y, 1)), absolute_sigma=True, maxfev=20000)
    r = (y - f(x, *p)) / np.sqrt(np.maximum(y, 1))
    return p[1], np.sqrt(C[1, 1]), float((r ** 2).sum() / (len(x) - len(p)))


# ---- R79: prescale + live-time rate, Birks quenching fit, dE-E mass (isotope) estimate ----
def corrected_rate(counts, prescale, live_s, real_s=None):
    """True rate = counts * prescale / live_time. Poisson error on counts only (prescale is deterministic
    for counter prescalers; random prescaler adds binomial term). Returns (rate, err, livetime_frac)."""
    r = counts * prescale / live_s
    err = np.sqrt(max(counts, 1)) * prescale / live_s
    return r, err, (live_s / real_s if real_s else None)


def birks_light(E_MeV, dEdx_MeV_cm, S=1.0, kB=0.0):
    """Birks: dL/dx = S dE/dx / (1 + kB dE/dx); for constant dE/dx over the track L = S E / (1 + kB dEdx)."""
    return S * np.asarray(E_MeV) / (1 + kB * np.asarray(dEdx_MeV_cm))


def fit_birks(E, dEdx, L):
    """Fit S and kB (cm/MeV) by least squares on 1/L*E = (1 + kB dEdx)/S (linear in dEdx)."""
    y = np.asarray(E) / np.asarray(L); A = np.c_[np.ones(len(y)), np.asarray(dEdx)]
    (a, b), *_ = np.linalg.lstsq(A, y, rcond=None)
    return 1 / a, b / a


def dee_mass(dE, E_res, Z, dx_um, a=1.0, b=1.75):
    """Range-energy power law R = k (E/A)^b * A / Z^2 -> particle identification
    PI = (E_tot^b - E_res^b) / dx ∝ A^(b-1) Z^2. Returns PI (compare to calibrated lines)."""
    Et = np.asarray(dE) + np.asarray(E_res)
    return (Et ** b - np.asarray(E_res) ** b) / dx_um
