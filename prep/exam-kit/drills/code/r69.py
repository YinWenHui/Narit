"""R69 detector signals cycle 7 (harder): optimal shaping vs leakage growth, baseline at SEP rate,
background-model systematic on peak position. Numbers ‹U›."""
from _drill import *
import numpy as np
from pulse_kit import enc_vs_tau, baseline_estimates, fit_peak_bkg

rng = np.random.default_rng(69)

@drill('R69.1', 'DSSD leakage x10 after 2 years: re-optimise shaping time (ENC)')
def r1():
    tau = np.logspace(-1, 1.5, 400)
    a, b0 = 4.0e5, 2.5e4              # e^2*us and e^2/us at BOL ‹U›
    res = {}
    for name, b in [('BOL', b0), ('2 yr (I_leak x10)', 10 * b0)]:
        enc = enc_vs_tau(tau, a, b, 300.0 ** 2); k = np.argmin(enc)
        res[name] = (tau[k], enc[k], float(enc_vs_tau(4.0, a, b, 300.0 ** 2)))
        print(f'{name:18s}: tau_opt {tau[k]:.2f} us (theory {np.sqrt(a/b):.2f}), ENC_min {enc[k]:.0f} e-, '
              f'ENC at fixed 4 us {res[name][2]:.0f} e- (x3.62 eV = {res[name][2]*3.62e-3*2.355:.1f} keV FWHM)')
    assert res['2 yr (I_leak x10)'][0] < res['BOL'][0] and res['2 yr (I_leak x10)'][2] > res['2 yr (I_leak x10)'][1] * 1.2
    print('-> make shaping time a commandable parameter; cooling halves leakage per ~7 C ‹U›')
    return res

@drill('R69.2', 'baseline during SEP (2000 ev/s): continuous average biased, gated median not')
def r2():
    fs, T = 1e6, 0.5; n = int(fs * T); t = np.arange(400)
    shape = (np.exp(-t / 50) - np.exp(-t / 5)); shape /= shape.max()
    res = {}
    for rate in (20.0, 2000.0):
        k = rng.poisson(rate * T); idx = np.sort(rng.integers(500, n - 500, k)); amp = rng.uniform(50, 500, k)
        w = rng.normal(100, 2, n)
        for i, A in zip(idx, amp): w[i:i + 400] += A * shape
        trig = idx[np.r_[True, np.diff(idx) > 70]] if k else idx
        g = baseline_estimates(w, trig, mode='gated'); c = baseline_estimates(w, trig, mode='continuous')
        res[rate] = (np.median(g) - 100, c[0] - 100 if len(c) else 0)
        print(f'rate {rate:6.0f}/s: gated baseline error {res[rate][0]:+.2f} ADC, continuous {res[rate][1]:+.2f} ADC')
    assert abs(res[20.0][1]) < 1 and abs(res[2000.0][0]) < 1.5 and res[2000.0][1] > 10
    return res

@drill('R69.3', 'weak line position: lin vs quad background -> systematic band, not just stat error')
def r3():
    x = np.arange(200, 300, 1.0)
    truth = 251.0
    lam = 0.25 * (60 * np.exp(-(x - 200) / 60) + 4e-3 * (x - 250) ** 2 + 80 * np.exp(-0.5 * ((x - truth) / 4) ** 2))  # low stats
    y = rng.poisson(lam).astype(float)
    fits = {b: fit_peak_bkg(x, y, b) for b in ('const', 'lin', 'quad')}
    for b, (mu, s, c) in fits.items(): print(f'{b:5s}: mu {mu:.2f} ± {s:.2f} stat, chi2/ndf {c:.2f}')
    ok = {b: v for b, v in fits.items() if v[2] < 1.3}
    mus = [v[0] for v in ok.values()]
    syst = (max(mus) - min(mus)) / 2 if len(mus) > 1 else 0
    print(f'acceptable models {list(ok)}: report mu = {np.mean(mus):.2f} ± {fits["quad"][1]:.2f} (stat) ± {syst:.2f} (syst, bkg model)')
    print(f'truth {truth}: deviation {np.mean(mus) - truth:+.2f}; stat-only interval would claim ±{fits["quad"][1]:.2f}')
    assert 'quad' in ok and len(ok) >= 2 and abs(np.mean(mus) - truth) < 3 * np.hypot(fits['quad'][1], syst)
    return fits
