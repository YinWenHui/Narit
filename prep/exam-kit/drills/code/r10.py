"""Round 10 (19 Dec): spacecraft basics, hard+ (lunar orbit). Run: python r10.py"""
from _drill import *
import numpy as np, gnc_kit as g, calc_kit as ck

@drill('R10.1', '100 km lunar polar orbit: eclipse, beta season, battery for payload')
def r101():
    T, ecl, bstar = g.eclipse_max_minutes(100)
    print(f'period {T:.1f} min, max eclipse {ecl:.1f} min (beta=0), no eclipse when |beta| > {bstar:.1f} deg')
    for b in (0, 30, 60, bstar - 0.5): print(f'  beta {b:5.1f}: eclipse {g.beta_eclipse_fraction(100, b, g.R_M)*T:.1f} min')
    P, dod, eta = 15.0, 0.3, 0.9                          # payload W (ASSUMED), allowed depth of discharge, discharge efficiency
    Wh = P * ecl / 60 / (dod * eta); print(f'battery for {P} W payload over {ecl:.1f} min at DoD {dod}: {Wh:.1f} Wh')
    print('Lunar-eclipse (Earth shadow) event: hours of darkness, sized separately or payload to survival mode ‹U: duration not checked›')
    assert 117 < T < 119 and 46 < ecl < 49 and 70 < bstar < 71.5

@drill('R10.2', 'Earth occultation from lunar polar orbit + daily data volume (direct link)')
def r102():
    T, _, bstar = g.eclipse_max_minutes(100)
    # Earth direction ~ fixed in Moon-fixed frame but rotates once per sidereal month in the inertial orbit frame
    days = np.arange(0, 27.32, 0.25); beta_E = np.degrees(np.arcsin(np.abs(np.sin(2*np.pi*days/27.32))))   # plane sweeps through Earth line twice/month (assumed geometry)
    occ = np.array([g.beta_eclipse_fraction(100, b, g.R_M) for b in beta_E])
    vis = 1 - occ; print(f'Earth visible per orbit: min {vis.min()*100:.0f} % (edge-on), max {vis.max()*100:.0f} %, month mean {vis.mean()*100:.0f} %')
    lb = ck.link_budget(P_W=5, Gt_dBi=6, f_Hz=8.45e9, d_km=405_500, dish_m=12, Tsys_K=100, losses_dB=3.0)
    print('X-band, 5 W, 6 dBi, 12 m dish, apogee 405 500 km:', {k: (round(v, 1) if isinstance(v, float) else v) for k, v in lb.items()})
    rate = 64e3; pass_h = 8                                # ASSUMED: 64 kbit/s, one 8 h ground-station window/day
    vol = rate * pass_h * 3600 * vis.min() / 8 / 1e6; print(f'worst-case daily volume at {rate/1e3:.0f} kbit/s, {pass_h} h station window: {vol:.0f} MB')
    assert vis.min() < 0.65 and abs(vis.max() - 1) < 1e-9

@drill('R10.3', 'TRIAD: detector to zenith, panel to Sun; then pointing error vs measured q')
def r103():
    r_sc = np.array([0, 0, 1837.4]); sun = np.array([1, 0.3, 0.2]); sun /= np.linalg.norm(sun)   # spacecraft over north pole (assumed)
    zen = r_sc / np.linalg.norm(r_sc)
    q = g.triad([0, 0, 1], [1, 0, 0], zen, sun)            # body +Z detector boresight -> zenith (exact), body +X panel normal -> Sun (best)
    bz, bx = g.q_rotate(q, [0, 0, 1]), g.q_rotate(q, [1, 0, 0])
    sun_ang = np.degrees(np.arccos(bx @ sun)); print('q =', np.round(q, 4), '| boresight err', round(float(np.degrees(np.arccos(np.clip(bz @ zen, -1, 1)))), 6), 'deg | panel-Sun angle', round(sun_ang, 2), 'deg (cos loss', round(1 - np.cos(np.radians(sun_ang)), 3), ')')
    q_meas = g.q_mul(q, g.q_from_axis_angle([0.3, 0.9, 0.1], 0.8))
    print('measured vs commanded error', round(g.q_angle_between(q, q_meas), 3), 'deg')
    assert np.allclose(bz, zen, atol=1e-9) and abs(sun_ang - np.degrees(np.arcsin(np.hypot(0, sun[2])))) < 1e-6 and abs(g.q_angle_between(q, q_meas) - 0.8) < 1e-6
    for _ in range(200):                                   # q_from_dcm round-trip on random q
        qr = g.q_norm(np.random.normal(size=4)); qr = qr if qr[0] >= 0 else -qr
        assert np.allclose(g.q_from_dcm(g.q_to_dcm(qr)), qr, atol=1e-9)
    print('q_from_dcm round trip 200/200 ok')
