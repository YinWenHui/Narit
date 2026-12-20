"""Round 19 (19 Dec): detector signals cycle 2, harder. Quiet trigger ~1/s in lunar orbit. Run: python r19.py"""
from _drill import *
import numpy as np, pulse_kit as pk

@drill('R19.1', '3-line calibration: weighted fit, linear vs quadratic (AIC), energy uncertainty')
def r191():
    E = np.array([5.157, 5.486, 5.805]); sig = np.array([0.3, 0.25, 0.4])    # Pu-239, Am-241, Cm-244 main lines (from memory, assumed; check NNDC)
    adc = np.array([2055.2, 2186.1, 2313.9])                                  # fitted peak positions (assumed), +-sig ADC
    for d in (1, 2):
        c, C, chi2, dof, aic = pk.calib_fit(adc, E, sig, d)
        print(f'deg {d}: coeffs {np.round(c, 8)}  chi2/dof {chi2:.2f}/{dof}  AIC {aic:.2f}  sigma_E(ADC 1000) {pk.energy_unc(c, C, 1000)[0]*1e3:.1f} keV  sigma_E(ADC 2186) {pk.energy_unc(c, C, 2186)[0]*1e3:.2f} keV')
    c1, C1, *_ = pk.calib_fit(adc, E, sig, 1); c2, C2, *_ = pk.calib_fit(adc, E, sig, 2)
    print('3 points + quadratic = 0 dof: chi2 meaningless -> need >= 4 lines or a pulser scan to test non-linearity; extrapolation error grows fast:',
          f'{pk.energy_unc(c1, C1, 400)[0]*1e3:.0f} keV (lin) vs {pk.energy_unc(c2, C2, 400)[0]*1e3:.0f} keV (quad) at ADC 400')
    assert pk.energy_unc(c1, C1, 2186)[0] < pk.energy_unc(c1, C1, 1000)[0]

@drill('R19.2', 'in-flight calibration with only GCR MIPs at ~1 trigger/s: Landau MPV, time to 0.5 %')
def r192():
    from scipy.stats import moyal
    rng = np.random.default_rng(0); mpv_true, w = 84.0, 6.0                    # keV MPV for ~300 um Si (assumed), Moyal width
    f_mip = 0.6                                                               # fraction of triggers that are clean MIPs (assumed)
    for hours in (0.5, 2, 8):
        n = int(rng.poisson(1.0 * 3600 * hours * f_mip)); x = moyal.rvs(mpv_true, w, size=n, random_state=rng)
        r = pk.fit_moyal(x, bins=120, rng=(50, 200))
        print(f'{hours:4.1f} h -> {n:6d} MIPs: MPV {r["mpv"]:.2f} ± {r["mpv_err"]:.2f} keV ({r["mpv_err"]/r["mpv"]*100:.2f} %)')
    print('=> statistical 0.3 % in 30 min, ~0.1 % in ~2 h (one orbit); real limit = systematics (temperature, threshold, track angle) -> bin by temperature, cut on angle')
    assert abs(r['mpv'] - mpv_true) < 0.5 and r['mpv_err'] / r['mpv'] < 0.002

@drill('R19.3', 'gain vs temperature over the lunar orbit: bin by T, fit, correct, resolution gain')
def r193():
    from scipy.stats import moyal
    rng = np.random.default_rng(1); n = 60000
    t = np.sort(rng.uniform(0, 86400, n)); T = 10 + 25 * np.sin(2 * np.pi * t / (117.8 * 60))   # +-25 degC each 117.8-min orbit (assumed)
    k = -0.002                                                                 # -0.2 %/degC gain coefficient (assumed)
    adc = moyal.rvs(84.0, 6.0, size=n, random_state=rng) / 0.05 * (1 + k * (T - 10))   # 0.05 keV/ADC
    peak = lambda v: pk.fit_moyal(v, bins=120, rng=(np.percentile(v, 1), np.percentile(v, 95)))['mpv']
    corr, slope, table = pk.temp_gain_correct(adc, T, peak, nbins=8, T_ref=10)
    print('per-bin (T, MPV ADC):', [(round(a, 1), round(b, 1)) for a, b in table])
    print(f'fitted gain coefficient {slope*100:.3f} %/degC (true {k*100:.3f})')
    w0, w1 = pk.fit_moyal(adc, bins=150, rng=(1000, 3000))['width'], pk.fit_moyal(corr, bins=150, rng=(1000, 3000))['width']
    print(f'summed-spectrum Moyal width: raw {w0:.1f} ADC -> corrected {w1:.1f} ADC (true {6/0.05:.0f})')
    assert abs(slope - k) < 0.0003 and w1 < w0
