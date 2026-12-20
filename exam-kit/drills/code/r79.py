"""R79 detector signals cycle 8 (harder): prescaled electron trigger rate, Birks quenching in scintillator,
He-3 / He-4 separation by dE-E power-law PI. Numbers ‹U›."""
from _drill import *
import numpy as np
from pulse_kit import corrected_rate, birks_light, fit_birks, dee_mass

rng = np.random.default_rng(79)

@drill('R79.1', 'SEP: electron trigger prescaled 1/64, readout dead time ~24 %: reconstruct rate + error')
def r1():
    true_rate = 5000.0; real = 60.0; tau = 4e-3                   # slow event readout per accepted trigger, non-paralyzable ‹U›
    acc_rate = true_rate / 64 / (1 + true_rate / 64 * tau) * 1     # prescale before dead time
    live = real * (1 - acc_rate * tau)
    counts = rng.poisson(acc_rate * real)
    r, e, lf = corrected_rate(counts, 64, live, real)
    naive = counts / real
    print(f'counts {counts}, live fraction {lf:.4f}; naive {naive:.1f}/s; corrected {r:.0f} ± {e:.0f}/s (true {true_rate:.0f}); '
          f'relative error {e/r*100:.1f} % — prescale x64 inflates error x8 vs unprescaled')
    assert abs(r - true_rate) < 3 * e
    return r, e

@drill('R79.2', 'BGO/plastic light yield: protons and alphas quenched; fit Birks kB, correct energy')
def r2():
    E = np.r_[np.linspace(10, 100, 10), np.linspace(20, 200, 10)]            # MeV deposited
    dEdx = np.r_[260 / np.linspace(10, 100, 10) ** 0.8, 4 * 260 / (np.linspace(20, 200, 10) / 4) ** 0.8]  # MeV/cm rough ‹U›
    kB_true = 0.0126
    L = birks_light(E, dEdx, S=1.0, kB=kB_true) * (1 + rng.normal(0, 0.01, len(E)))
    S, kB = fit_birks(E, dEdx, L)
    alpha_err = (L[10:] / E[10:] - 1) * 100
    Ecorr = L * (1 + kB * dEdx) / S
    print(f'fit S {S:.3f}, kB {kB:.4f} cm/MeV (true {kB_true}); uncorrected alpha energy low by {alpha_err.min():.0f}..{alpha_err.max():.0f} %; '
          f'after correction max error {np.abs(Ecorr / E - 1).max() * 100:.1f} %')
    assert abs(kB - kB_true) / kB_true < 0.1 and np.abs(Ecorr / E - 1).max() < 0.04
    return kB

@drill('R79.3', 'He-3 vs He-4 in dE-E (Si 300 um + thick E): power-law PI, separation in sigma')
def r3():
    def track(n, A, Z=2):
        epn = rng.uniform(8, 40, n); Et = epn * A                     # MeV/n -> MeV
        R = lambda E: 1.0 * (E / A) ** 1.75 * A / Z ** 2 * 12.0       # um, toy range law ‹U›
        Rt = R(Et); Rres = Rt - 300.0; ok = Rres > 0
        Eres = A * (Rres[ok] / (A / Z ** 2 * 12.0)) ** (1 / 1.75); dE = Et[ok] - Eres
        dE *= 1 + rng.normal(0, 0.03, ok.sum()); Eres *= 1 + rng.normal(0, 0.01, ok.sum())
        return dE, Eres
    d3, e3 = track(3000, 3); d4, e4 = track(30000, 4)               # He-3 ~10 % of He-4 ‹U›
    p3, p4 = dee_mass(d3, e3, 2, 300), dee_mass(d4, e4, 2, 300)
    sep = (np.median(p4) - np.median(p3)) / np.hypot(np.std(p3), np.std(p4))
    cut = 0.5 * (np.median(p3) + np.median(p4))
    cont = (p4 < cut).sum() / max((p3 < cut).sum(), 1)
    ratio_naive = np.median(d4 / e4) / np.median(d3 / e3)
    print(f'PI medians He-3 {np.median(p3):.2f}, He-4 {np.median(p4):.2f}; separation {sep:.1f} sigma; '
          f'He-4 leaking into He-3 selection {cont*100:.1f} % of He-3 sample; simple dE/E ratio is energy-dependent ({ratio_naive:.2f})')
    assert sep > 2.5
    return sep
