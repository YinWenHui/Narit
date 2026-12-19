"""Round 51 (stream B): spacecraft basics cycle 5, harder than R41. CE-7 orbiter, ~200 km lunar orbit."""
from _drill import drill, RESULTS
import numpy as np
import gnc_kit as g

@drill('R51.1', 'LLO station keeping: periapsis decay -> dv/yr and propellant')
def r511():
    R = g.R_M; ra = R + 200
    for decay_km_per_month in (5, 20):                               # mascon-driven periapsis drift (assumed range, see R21.1)
        dv1 = g.periapsis_raise_dv(ra, R + 200 - decay_km_per_month, R + 200)
        dv_yr = dv1 * 12 * 2                                          # restore + symmetric re-circularise approx (x2, assumed)
        print(f'periapsis drift {decay_km_per_month:2d} km/month: {dv1:.2f} m/s per correction, ~{dv_yr:.0f} m/s/yr -> '
              f'propellant {g.rocket_mass(dv_yr, 2000, 300):.0f} kg/yr for 2000 kg at Isp 300 s (assumed)')
    print('-> drift that would hit the surface in months; frozen orbits / higher altitude cut station-keeping')

@drill('R51.2', 'optimal Wahba (SVD/q-method) with 3 weighted sensors vs TRIAD (noise test)')
def r512():
    rng = np.random.default_rng(51); q_true = g.q_norm([0.8, 0.1, -0.4, 0.43])
    refs = [np.array([1., 0, 0]), np.array([0., 1, 0]), np.array([0, .6, .8])]
    sig = [np.radians(0.01), np.radians(1.0), np.radians(1.0)]       # star tracker axis, Sun sensor, Moon-nadir sensor (assumed)
    errs_d, errs_t = [], []
    for _ in range(500):
        bs = []
        for r, s in zip(refs, sig):
            b = g.q_rotate(g.q_conj(q_true), r) + rng.normal(0, s, 3); bs.append(b / np.linalg.norm(b))
        qd = g.wahba_svd(bs, refs, [1 / s ** 2 for s in sig]); qt = g.triad(bs[0], bs[1], refs[0], refs[1])
        errs_d.append(g.q_angle_between(qd, q_true)); errs_t.append(g.q_angle_between(qt, q_true))
    print(f'TRIAD (star tracker primary + Sun): {np.median(errs_t):.4f} deg median; Wahba SVD (3 weighted): {np.median(errs_d):.4f} deg median')
    print('swap TRIAD primary to Sun sensor:', round(float(np.median([g.q_angle_between(g.triad(g.q_rotate(g.q_conj(q_true), refs[1]), g.q_rotate(g.q_conj(q_true), refs[0]), refs[1], refs[0]), q_true)])), 4), '(noise-free sanity)')
    assert np.median(errs_d) <= np.median(errs_t) * 1.05

@drill('R51.3', 'gravity-gradient torque at LLO + momentum dumping by thrusters (no magnetorquers)')
def r513():
    T = g.gravity_gradient_torque(g.R_M + 200, dI_kgm2=400, theta_deg=10)   # orbiter inertia diff + 10 deg offset (assumed)
    srp = 4.56e-6 * 10 * 0.3 * 1.3                                          # SRP: 10 m2 panel, 0.3 m CP offset (assumed)
    for name, tq in (('gravity gradient', T), ('solar pressure', srp)):
        h_day = tq * 86400
        print(f'{name}: {tq:.2e} Nm -> {h_day:.2f} Nms/day if secular; 20 Nms wheels saturate in {20 / tq / 86400:.1f} d')
    imp = 20 / 1.0                                                           # dump 20 Nms with 1 m thruster arm -> N s
    m = imp / (220 * 9.80665)
    print(f'dump 20 Nms with 1 m arm: {imp:.0f} N s impulse, {m*1000:.0f} g hydrazine (Isp 220) per dump (x2 if no pure couple)')
    assert T > 0

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
