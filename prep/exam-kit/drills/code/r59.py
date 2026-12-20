"""R59 detector signals cycle 6 (harder): DSSD charge sharing eta, resolution budget, dead layer. ‹U› numbers."""
from _drill import *
import numpy as np
from pulse_kit import eta_calibrate, resolution_budget, dead_layer_fit

rng = np.random.default_rng(59)

@drill('R59.1', 'DSSD charge sharing: centroid vs eta-corrected position, pitch 100 um ‹U›')
def r1():
    n = 40000; x = rng.uniform(0, 1, n)                    # true position between strip centres (pitch units)
    # nonlinear sharing: charge cloud small vs pitch -> S-shaped
    fr = 1 / (1 + np.exp(-(x - 0.5) / 0.08))
    E = 1000.0; noise = 8.0
    R = E * fr + rng.normal(0, noise, n); L = E * (1 - fr) + rng.normal(0, noise, n)
    eta = R / (L + R)
    cal = eta_calibrate(eta[:20000])
    x_c = eta[20000:]; x_e = cal(eta[20000:]); xt = x[20000:]
    rms = lambda d: np.sqrt(np.mean(d ** 2)) * 100
    print(f'position RMS (um): centroid {rms(x_c - xt):.1f}, eta-corrected {rms(x_e - xt):.1f}, '
          f'binary (nearest strip) {rms(np.round(xt) - xt):.1f}')
    assert rms(x_e - xt) < 0.5 * rms(x_c - xt)
    return rms(x_c - xt), rms(x_e - xt)

@drill('R59.2', 'Si energy resolution budget from 3 lines -> predict FWHM at 5.5 MeV alpha and 60 keV')
def r2():
    E = np.array([59.5, 662.0, 1332.0, 5486.0]); F, w, noise, c = 0.115, 3.62e-3, 6.0, 4e-4
    true = 2.355 * np.sqrt(F * w * E + noise ** 2 + (c * E) ** 2)
    meas = true * (1 + rng.normal(0, 0.02, 4))
    free = resolution_budget(E[:3], meas[:3])
    fixed = resolution_budget(E[:3], meas[:3], fix_F=0.115)
    all4 = resolution_budget(E, meas, fix_F=0.115)
    for name, r in [('F free, 3 gamma ', free), ('F fixed, 3 gamma', fixed), ('F fixed, + alpha', all4)]:
        print(f'{name}: F {r["F"]:.3f} noise {r["noise_keV"]:.2f} keV c {r["c"]:.2e}; '
              f'FWHM 5486 keV pred {float(r["fwhm"](5486)):.1f} (true {true[3]:.1f})')
    fano_term = 2.355 * np.sqrt(F * w * 5486)
    terms = {'Fano': fano_term, 'noise': 2.355 * noise, 'c*E': 2.355 * c * 5486}
    print('at 5.5 MeV FWHM terms (keV):', {k: round(v, 1) for k, v in terms.items()}, '-> dominant', max(terms, key=terms.get))
    print('lesson: c (collection/trapping) is unidentifiable from <=1.3 MeV lines -> needs a high-E line; F free collapses to 0')
    assert free['F'] < 0.05 and fixed['c'] < 1e-4 and abs(all4['c'] - 4e-4) < 1.5e-4
    return all4

@drill('R59.3', 'entrance dead layer from alpha angle scan (Am-241 5486 keV)')
def r3():
    th = np.array([0, 15, 30, 40, 50, 60]); t_true = 0.5; dEdx = 140.0         # keV/um for 5.5 MeV alpha in Si ‹U›
    Em = 5486 - dEdx * t_true / np.cos(np.radians(th)) + rng.normal(0, 1.5, len(th))
    E0, t, k = dead_layer_fit(th, Em, dEdx)
    print(f'E0 {E0:.1f} keV (true 5486), dead layer {t:.3f} um (true 0.500), loss at 0 deg {k:.0f} keV, at 60 deg {2*k:.0f} keV')
    assert abs(t - 0.5) < 0.05
    return t
