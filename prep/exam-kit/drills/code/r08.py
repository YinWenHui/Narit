"""Round 8 (19 Dec): detector signals + peak fitting, hard. Run: python r08.py"""
from _drill import *
import numpy as np, pulse_kit as pk, tmkit as tk

TAU = 500.0
@drill('R8.1', 'trapezoid shaper w/ pole-zero vs naive max-baseline: resolution')
def r81():
    x, t, a = pk.make_pulses(4_000_000, 1e-4, TAU, rise=10, amps=(1.0,), noise=0.02, seed=1)
    keep = ~pk.pileup_flags(t, 2000)                      # isolated pulses only, to compare filters fairly
    tr = pk.trapezoid(x, 100, 30, TAU); e_tr = pk.energy_from_trap(tr, t, 100, 30)[keep]
    naive = np.array([x[i:i+30].max() - x[max(i-20,0):i].mean() for i in t])[keep]
    for name, e in [('trapezoid k=100 m=30', e_tr), ('naive max-baseline', naive)]:
        print(f'{name:22s} mean {e.mean():.4f}  FWHM/mean {2.3548*e.std()/e.mean()*100:.2f} %  n={e.size}')
    tr_nopz = pk.trapezoid(x, 100, 30, 1e9)               # pole-zero OFF
    e_nopz = pk.energy_from_trap(tr_nopz, t, 100, 30)[keep]
    print(f'no pole-zero: mean {e_nopz.mean():.3f} (ballistic deficit + undershoot), FWHM {2.3548*e_nopz.std()/e_nopz.mean()*100:.2f} %')
    assert e_tr.std() < 0.5 * naive.std() and abs(e_tr.mean() - 1) < 0.02

@drill('R8.2', 'pile-up: detect with fast trigger, reject, sum peak disappears')
def r82():
    x, t, a = pk.make_pulses(1_000_000, 1.5e-3, TAU, rise=10, amps=(1.0, 0.6), probs=(.5, .5), noise=0.01, seed=2)
    trig = pk.fast_trigger(x, k=10, tau=TAU, thr=0.3, holdoff=6)
    found = np.isin(t, np.concatenate([trig - d for d in range(0, 15)])).mean()
    lag = np.median([trig[np.searchsorted(trig, ti)] - ti for ti in t if np.searchsorted(trig, ti) < trig.size]); print('median trigger lag', lag, 'samples')
    trig = trig - int(lag)                                 # align trigger to pulse start before sampling the slow trapezoid
    K, M = 100, 30; tr = pk.trapezoid(x, K, M, TAU); e = pk.energy_from_trap(tr, trig, K, M)
    pu = pk.pileup_flags(trig, K + M + 10)
    sumpk = lambda v: ((v > 1.45) & (v < 1.75)).sum()
    print(f'true pulses {t.size}, triggers {trig.size}, trigger efficiency {found*100:.1f} %, pile-up flagged {pu.mean()*100:.1f} %')
    print(f'counts in sum region 1.45-1.75: all {sumpk(e)}  after rejection {sumpk(e[~pu])}')
    ft = pk.flattop_flags(tr, trig, K, M, tol=0.03); rej = pu | ft
    print(f'+ flat-top shape check: flagged {rej.mean()*100:.1f} %, sum region left {sumpk(e[~rej])}; single-line peak kept {((e[~rej]>0.95)&(e[~rej]<1.05)).sum()} of {((e>0.95)&(e<1.05)).sum()}')
    print(f'expected pile-up fraction 1-exp(-2 n T) = {(1-np.exp(-2*1.5e-3*(K+M+10)))*100:.1f} %')
    assert sumpk(e[~rej]) <= 0.15 * sumpk(e) and found > 0.97

@drill('R8.3', 'Am-241 doublet 5.486/5.443 MeV: fixed separation+ratio fit vs single EMG')
def r83():
    rng = np.random.default_rng(3); g, o = 0.002511, -0.004; s_adc, tau_adc = 9.0, 12.0
    E1, E2, ratio = 5.486, 5.443, 13.1/84.8                  # line energies/intensities from memory (assumed, check NNDC)
    mu1, mu2 = (E1-o)/g, (E2-o)/g; n = 20000; pick = rng.random(n) < 1/(1+ratio)
    adc = np.where(pick, rng.normal(mu1, s_adc, n), rng.normal(mu2, s_adc, n)) - rng.exponential(tau_adc, n)
    cnt, ed = np.histogram(adc, bins=np.arange(2050, 2230, 2)); xc = 0.5*(ed[1:]+ed[:-1])
    par, C, model = pk.fit_doublet(xc, cnt, (E1-E2)/g, ratio, p0=[cnt.sum()*2, xc[cnt.argmax()], 8, 10])
    single = tk.fit_peak(xc, cnt, model='emg')
    res = 2.3548*par['sigma']*g/E1*100; err = np.sqrt(np.diag(C))
    print(f'doublet fit: mu1 {par["mu1"]:.2f}±{err[1]:.2f} (true {mu1:.2f}), sigma {par["sigma"]:.2f}±{err[2]:.2f} ADC (true {s_adc}), tau {par["tau"]:.1f} (true {tau_adc}) -> FWHM/E {res:.2f} % (true {2.3548*s_adc*g/E1*100:.2f} %)')
    print('single EMG fit:', {k: (round(v, 3) if isinstance(v, float) else v) for k, v in single.items() if k in ('mu','sigma','tau','fwhm','resolution_pct','res_pct')})
    import matplotlib.pyplot as plt; plt.figure(figsize=(7,3.5)); plt.step(xc, cnt, where='mid', label='data')
    xx = np.linspace(2050, 2230, 800); plt.plot(xx, model(xx, *par.values()), label='doublet fit'); plt.xlabel('ADC'); plt.ylabel('counts/2 ADC'); plt.legend(); plt.tight_layout(); plt.savefig(f'{OUT}/r08_doublet.png', dpi=110)
    assert abs(par['sigma'] - s_adc) < 0.5 and abs(par['mu1'] - mu1) < 1.0
