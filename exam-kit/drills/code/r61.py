"""R61 spacecraft basics cycle 6 (harder): pointing budget vs detector FOV, radiator in lunar IR, OD error growth.
Numbers ‹U› (typical, not CE-7 values)."""
from _drill import *
import numpy as np
from gnc_kit import pointing_budget, radiator_temp, radiator_area, view_factor_sphere, along_track_drift, R_M, period

@drill('R61.1', 'pointing/knowledge budget vs MATCH track angular resolution')
def r1():
    know = [('star tracker bias (cal)', 0.01, 'bias'), ('ST noise', 0.005, 'random'),
            ('ST-to-payload thermal misalignment', 0.05, 'bias'), ('payload mount (ground align)', 0.03, 'random'),
            ('timing 10 ms x 0.1 deg/s rate', 0.001, 'random')]
    b = pointing_budget(know)
    track_res = 2.0   # deg, DSSD track fit at ~1 mm/ 30 mm ‹U›
    print(f'knowledge: bias {b["bias"]:.3f}, random 1s {b["random_1s"]:.3f}, 3s total {b["total_3s"]:.3f} deg, '
          f'worst-linear {b["worst_linear"]:.3f}; detector track resolution ~{track_res} deg -> ratio {track_res / b["total_3s"]:.0f}x')
    assert b['total_3s'] < b['worst_linear'] and track_res / b['total_3s'] > 10
    return b

@drill('R61.2', 'detector radiator 4 W at -20 C: nadir- vs zenith-facing at 200 km, lunar day side 390 K')
def r2():
    F = view_factor_sphere(200)
    Q, T = 4.0, 253.0
    A_z = radiator_area(Q, T)                                            # zenith: deep space
    A_n_day = radiator_area(Q, T, F_moon=F, T_moon=390, albedo_flux=0.12 * 1361 * F)
    A_n_night = radiator_area(Q, T, F_moon=F, T_moon=100)
    T_n_day_with_Az = radiator_temp(Q, A_z, F_moon=F, T_moon=390, albedo_flux=0.12 * 1361 * F)
    print(f'F to Moon at 200 km {F:.2f}; area zenith {A_z*1e4:.0f} cm2; nadir night {A_n_night*1e4:.0f} cm2; '
          f'nadir day {A_n_day}; zenith-sized plate facing day-side Moon -> {T_n_day_with_Az-273.15:.0f} C')
    assert A_n_day == float('inf') and T_n_day_with_Az > 273
    return A_z

@drill('R61.3', 'last tracking pass: 5 m SMA error -> along-track error after 3 days, event geolocation')
def r3():
    a = R_M + 200; P = period(a, 4902.8)
    ds = along_track_drift(5, a, 3 * 86400)
    v = np.sqrt(4902.8 / a) * 1e3
    print(f'period {P/60:.1f} min, along-track error after 3 d {ds/1e3:.1f} km = {ds/v:.1f} s timing; '
          f'subsatellite angle {np.degrees(ds/1e3/a):.2f} deg (vs Moon-disk 64 deg FOV block, R31.1)')
    print("but LLO gravity-field (mascon) mismodelling usually dominates OD error growth ‹U›")
    assert 1 < ds / 1e3 < 3
    return ds
