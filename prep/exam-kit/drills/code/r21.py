"""Round 21 (19 Dec): spacecraft basics cycle 2, lunar orbit, harder. Run: python r21.py"""
from _drill import *
import numpy as np, gnc_kit as g

@drill('R21.1', '100 km lunar polar orbit: 28-day propagation with Earth third body + J2, periapsis change')
def r211():
    a = g.R_M + 100; T = g.period(a, g.MU_M); r0, v0 = g.coe2rv(a, 0.0, 90.0, 0.0, 0.0, 0.0, mu=g.MU_M)
    out = {}
    for name, tb, j2 in [('2-body', False, False), ('+J2', False, True), ('+J2+Earth', True, True)]:
        t, r, v = g.propagate_lunar(r0, v0, 28*86400, dt=60, third_body=tb, j2=j2, earth_dir0=(0.7, 0, 0.7) if False else (1, 0, 0))
        per = g.periapsis_alt_series(t, r, period_s=T); out[name] = per
        print(f'{name:10s}: periapsis alt day 0 {per[0]:.1f} km -> day 28 {per[-1]:.1f} km (min {per.min():.1f})')
    print('=> point-mass Earth + J2 move periapsis < 1 km in 28 d: they are NOT why LLO decays; real LLO has mascons (higher-degree gravity) -> faster decay; plan station-keeping, model with a full lunar gravity field (e.g. GRAIL) ‹U›')
    assert abs(out['2-body'][-1] - 100) < 1 and out['+J2+Earth'].min() < out['2-body'].min()

@drill('R21.2', 'Earth-Moon X-band Doppler over one lunar orbit + light-time event tagging')
def r212():
    a = g.R_M + 100; T = g.period(a, g.MU_M); r0, v0 = g.coe2rv(a, 0, 90, 0, 0, 0, mu=g.MU_M)
    t, r, v = g.propagate(r0, v0, T, dt=20, mu=g.MU_M)
    fD, rr = g.doppler_profile(8.45e9, v, r, earth_dir=(1, 0, 0), v_moon_los=0.0)
    dfdt = np.gradient(fD, t)
    print(f'orbital speed {np.linalg.norm(v0):.3f} km/s -> Doppler {fD.min()/1e3:+.1f} .. {fD.max()/1e3:+.1f} kHz, max rate {np.abs(dfdt).max():.1f} Hz/s (receiver PLL must track)')
    lt = g.D_EM / 299792.458; print(f'one-way light time {lt:.3f} s (perigee 363 300 km {363300/299792.458:.3f} s, apogee 405 500 km {405500/299792.458:.3f} s)')
    print('event time at Moon = ground receive time - light time(t) - pipeline delays; use onboard time (OBT->UTC correlation) instead of receive time for science')
    assert 45e3 < np.abs(fD).max() < 47e3

@drill('R21.3', 'attitude: slew time, rate limit, reaction-wheel saturation and desaturation')
def r213():
    I, Tq = 25.0, 0.01                                   # kg m^2 small spacecraft axis, 10 mNm wheel torque (assumed)
    for ang in (10, 90, 180):
        print(f'slew {ang:3d} deg: bang-bang {g.slew_time_bang_bang(ang, I, Tq):6.1f} s, with 1 deg/s rate limit {g.slew_time_bang_bang(ang, I, Tq, np.radians(1)):6.1f} s')
    h, tau = 0.4, 2e-6                                   # 0.4 Nms wheel, 2 uNm secular gravity-gradient/SRP torque (assumed)
    ts = g.wheel_saturation_time(h, tau); print(f'wheel saturation after {ts/86400:.1f} days -> desaturate with thrusters (no magnetic field at Moon, magnetorquers useless)')
    assert abs(g.slew_time_bang_bang(90, I, Tq) - 2*np.sqrt(np.pi/2*I/Tq)) < 1e-9 and g.slew_time_bang_bang(180, I, Tq, np.radians(1)) > g.slew_time_bang_bang(180, I, Tq)
