"""R71 spacecraft basics cycle 7 (harder): attitude at event time (slerp + sign), magnetotail passages,
star-tracker mounting vs Moon/Sun outage. Numbers ‹U›."""
from _drill import *
import numpy as np
from gnc_kit import interp_attitude, q_from_axis_angle, q_angle_between, magnetotail_days, st_outage_fraction, q_norm

rng = np.random.default_rng(71)

@drill('R71.1', 'events at 1 Hz, attitude packets every 8 s during a 60 deg slew: slerp + sign continuity')
def r1():
    w = np.radians(1.0)                       # 1 deg/s slew about a tilted axis
    ax = q_norm([0, 0.3, 0.4, 0.866])[1:]
    truth = lambda t: q_from_axis_angle(ax, np.degrees(w * t) % 360)
    tq = np.arange(0, 61, 8.0); Q = np.array([truth(t) for t in tq])
    Q[2::2] *= -1                             # telemetry encoder emits q or -q (both valid)
    te = np.arange(0, 56, 1.0) + 0.5
    errs = {}
    for name, kw in [('linear, no sign fix', dict(method='linear', fix_sign=False)),
                     ('linear, sign fixed', dict(method='linear')), ('slerp, sign fixed', dict(method='slerp'))]:
        qi = interp_attitude(tq, Q, te, **kw)
        errs[name] = max(q_angle_between(a, truth(t)) for a, t in zip(qi, te))
        print(f'{name:22s}: max error {errs[name]:.4f} deg')
    assert errs['linear, no sign fix'] > 30 and errs['slerp, sign fixed'] < 1e-3 and errs['linear, sign fixed'] < 0.05
    return errs

@drill('R71.2', 'how many days per month is MATCH (with the Moon) inside Earth magnetotail?')
def r2():
    res = {w: magnetotail_days(w) for w in (20, 30, 40)}
    for w, (d, a) in res.items(): print(f'tail half-width {w} R_E at 60.3 R_E: ±{a:.0f}° of full Moon -> {d:.1f} days/lunation')
    print('-> flag tail periods in data (plasma sheet electrons); orbit-around-Moon geometry does not change this')
    assert 3 < res[30][0] < 6
    return res

@drill('R71.3', 'star-tracker mounting at 200 km LLO: zenith vs tilted 30/60 deg, Moon + Sun exclusion')
def r3():
    rows = []
    for axis in ('velocity', 'anti_sun_normal'):
        for tilt in (0, 30, 45, 60):
            for beta in (0, 30, 60):
                f, mh = st_outage_fraction(tilt, 200, beta_deg=beta, axis=axis); rows.append((axis, tilt, beta, f))
    for r in rows:
        if r[1] in (0, 45): print(f'{r[0]:15s} tilt {r[1]:2d}° beta {r[2]:2d}°: blind {r[3]*100:5.1f} % of orbit')
    print(f'Moon half-angle {mh:.1f}° + 25° excl -> boresight must be > {mh+25:.1f}° from nadir, i.e. tilt < {180-mh-25:.1f}° from zenith (never the problem)')
    by = {(a, t, b): f for a, t, b, f in rows}
    worst = {(a, t): max(by[(a, t, b)] for b in (0, 30, 60)) for a in ('velocity', 'anti_sun_normal') for t in (0, 30, 45, 60)}
    print('worst over beta:', {k: round(v * 100, 1) for k, v in worst.items()})
    assert worst[('velocity', 45)] > 0.15 and worst[('anti_sun_normal', 45)] == 0.0
    return rows
