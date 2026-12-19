"""Round 29 (stream B): detector signals + peak fitting cycle 3, harder than R19. Quiet trigger ~1 ev/s."""
from _drill import drill, RESULTS
import numpy as np
import pulse_kit as pk
from scipy.optimize import curve_fit

@drill('R29.1', 'low-count calibration peak: Poisson ML vs Neyman chi2 (bias over 300 toys)')
def r291():
    rng = np.random.default_rng(29); e = np.linspace(5.0, 6.0, 101); A, mu, s, b = 150, 5.486, 0.04, 0.3
    ml, ny = [], []
    for _ in range(300):
        x = np.concatenate([rng.normal(mu, s, rng.poisson(A)), rng.uniform(5, 6, rng.poisson(b * 100))])
        n, _ = np.histogram(x, e)
        ml.append(pk.fit_peak_poisson(e, n, (100, 5.48, .05, .5))[0])
        try: ny.append(pk.fit_peak_neyman(e, n, (100, 5.48, .05, .5))[0])
        except Exception: pass
    ml, ny = np.array(ml), np.array(ny)
    for name, r in (('Poisson ML', ml), ('Neyman chi2', ny)):
        print(f'{name:12s} area {r[:,0].mean():6.1f} (true 150, bias {100*(r[:,0].mean()/150-1):+.0f} %), '
              f'mu {r[:,1].mean():.4f}, sigma {abs(r[:,2]).mean()*1e3:.1f} keV (true 40), bg {r[:,3].mean():.2f} (true 0.30)')
    p, err, _ = pk.fit_peak_poisson(e, np.histogram(rng.normal(mu, s, 150), e)[0], (100, 5.48, .05, .5))
    print(f'one fit: mu = {p[1]:.4f} ± {err[1]:.4f} MeV (expected σ/√N = {s/np.sqrt(150):.4f})')
    assert abs(ml[:, 0].mean() / 150 - 1) < .05 and ny[:, 0].mean() / 150 - 1 < -0.1

@drill('R29.2', 'peak on steep GCR continuum: straight line vs SNIP vs local exp+gauss fit')
def r292():
    rng = np.random.default_rng(292); x = np.arange(1024.); cont = 4e4 * np.exp(-x / 120) + 30; truth = 5000
    y = rng.poisson(cont + truth * np.exp(-0.5 * ((x - 300) / 6) ** 2) / (6 * np.sqrt(2 * np.pi))).astype(float)
    roi = slice(282, 319)
    lin = np.interp(x[roi], [281, 319], [y[271:281].mean(), y[319:329].mean()]); net_lin = (y[roi] - lin).sum()
    bg = pk.snip_background(y, iters=24, smooth=6); net_snip = (y[roi] - bg[roi]).sum()
    w = slice(240, 360); f = lambda q, A, mu, s, a, k: A * np.exp(-0.5 * ((q - mu) / s) ** 2) / (s * np.sqrt(2 * np.pi)) + a * np.exp(-(q - 300) / k)
    p, C = curve_fit(f, x[w], y[w], p0=[3000, 298, 5, 3000, 100], sigma=np.sqrt(y[w] + 1), absolute_sigma=True)
    print(f'true area {truth}: straight-line {net_lin:.0f} (bias {net_lin-truth:+.0f}), SNIP {net_snip:.0f} '
          f'(bias {net_snip-truth:+.0f}, smoothed: still low-biased bg), local exp+gauss fit {p[0]:.0f} ± {np.sqrt(C[0,0]):.0f}')
    assert abs(p[0] - truth) < 3 * np.sqrt(C[0, 0]) and abs(net_lin - truth) > abs(p[0] - truth)

@drill('R29.3', 'BGO SiPM saturation: fit microcell count, desaturate high signals')
def r293():
    rng = np.random.default_rng(293); N = 14400                         # e.g. 6x6 mm 50 um cells (assumed)
    npe = np.array([200, 1000, 3000, 6000, 10000, 15000, 25000]); obs = rng.poisson(pk.sipm_saturation(npe, N)).astype(float)
    (Nfit,), C = curve_fit(lambda q, n: pk.sipm_saturation(q, n), npe, obs, p0=[1e4], sigma=np.sqrt(obs))
    lin = np.polyfit(npe[:2], obs[:2], 1)
    rec = pk.sipm_desaturate(obs, Nfit)
    print(f'N cells fit {Nfit:.0f} ± {np.sqrt(C[0,0]):.0f} (true {N}); at 25k pe: linear calib from low points reads {obs[-1]/lin[0]:.0f} pe, '
          f'observed {obs[-1]:.0f} fired (-{100*(1-obs[-1]/25000):.0f} %), desaturated {rec[-1]:.0f} pe')
    print('desat error % per point:', np.round(100 * (rec / npe - 1), 1).tolist(), '| flag > 0.9 N as saturated')
    assert abs(Nfit / N - 1) < .05 and np.all(np.abs(rec / npe - 1)[:-1] < .05)

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
