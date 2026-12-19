"""Round 41 (stream B): spacecraft basics cycle 4, harder than R31. MATCH on CE-7 orbiter, lunar orbit ~200 km."""
from _drill import drill, RESULTS
import numpy as np
import gnc_kit as g

@drill('R41.1', 'beta angle over a year for a polar lunar orbit -> eclipse seasons + thermal')
def r411():
    b = g.beta_series(365, inc_deg=90, raan0_deg=30)
    ecl = np.array([g.beta_eclipse_fraction(200, x, R=g.R_M) for x in b])
    full = ecl == 0; per = g.period(g.R_M + 200, g.MU_M) / 60
    print(f'period {per:.1f} min; beta range {b.min():.0f}..{b.max():.0f} deg; max eclipse {ecl.max()*per:.1f} min/orbit at beta~0; '
          f'full-sun (no eclipse) {full.sum()} days/yr in {int(np.sum(np.diff(full.astype(int)) == 1) + full[0])} seasons; beta* = {np.degrees(np.arcsin(g.R_M/(g.R_M+200))):.1f} deg')
    print('-> two eclipse seasons + two full-sun seasons per year: battery sized for beta~0, radiator for |beta|~90 (hot)')
    assert abs(b).max() > 85 and full.sum() > 50

@drill('R41.2', 'PD slew design: gains from wn, zeta; torque saturation effect')
def r412():
    I = 300.0                                                   # kg m2 (orbiter axis, assumed)
    for wn, tmax in ((0.05, 1.0), (0.2, 1.0), (0.2, 0.05)):
        kp, kd, ts, os_ = g.pd_gains(I, wn, 0.7); t, th, tau = g.pd_slew(30, I, kp, kd, tmax)
        settle = t[np.nonzero(np.abs(th - 30) > 0.6)[0][-1]] if np.any(np.abs(th - 30) > 0.6) else 0
        print(f'wn {wn:.2f} tmax {tmax:4.2f} Nm: kp {kp:6.2f} kd {kd:6.1f} | predicted ts {ts:5.0f} s OS {os_*100:4.1f} % | '
              f'sim settle {settle:5.0f} s, overshoot {(th.max()-30)/30*100:4.1f} %, peak torque {np.abs(tau).max():.2f} Nm')
    print('-> saturated torque (0.05 Nm): linear design invalid, big overshoot -> rate-limit the reference (R21.3) or use bang-bang profile')

@drill('R41.3', 'solar panel energy factor vs beta: body-fixed vs 1-axis vs 2-axis')
def r413():
    per = g.period(g.R_M + 200, g.MU_M)
    for beta in (0, 30, 60, 80):
        sun = 1 - g.beta_eclipse_fraction(200, beta, R=g.R_M)
        f = {m: g.panel_energy_factor(beta, m) for m in ('body_fixed_zenith', 'one_axis', 'two_axis')}
        print(f'beta {beta:2d}: sunlit {sun:.2f} | orbit-avg factor fixed-zenith {f["body_fixed_zenith"]:.2f}, 1-axis {f["one_axis"]*sun:.2f}, 2-axis {sun:.2f}')
    assert g.panel_energy_factor(0, 'body_fixed_zenith') < g.panel_energy_factor(0, 'one_axis')

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
