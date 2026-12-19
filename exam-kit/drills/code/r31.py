"""Round 31 (stream B): spacecraft basics cycle 3, harder than R21. MATCH on CE-7 orbiter ~200 km lunar orbit."""
from _drill import drill, RESULTS
import numpy as np
import gnc_kit as g

@drill('R31.1', 'Moon blocks the sky: what MATCH top vs bottom telescope sees at 200 km')
def r311():
    disk, frac = g.body_blockage(200)
    cone = np.degrees(np.arctan(np.hypot(32, 32) / 70))            # widest ray through 32x32 mm DSSDs 7 cm apart (assumed)
    print(f'Moon half-angle {disk:.1f} deg, blocks {frac:.0%} of sky; telescope cone half-angle {cone:.1f} deg')
    for off in (0, 10, 20, 30):
        print(f'  nadir pointing error {off:2d} deg: bottom cone fully on Moon = {g.cone_inside_disk(cone, off, disk)}')
    for h in (100, 200, 1000, 5000): print(f'  alt {h:5d} km: Moon half-angle {g.body_blockage(h)[0]:.1f} deg, sky blocked {g.body_blockage(h)[1]:.0%}')
    print('-> top layers: open sky (GCR/SEP); bottom: lunar albedo protons/neutrons + backscatter = calibration of albedo')
    assert g.cone_inside_disk(cone, 0, disk) and abs(disk - 63.7) < .2

@drill('R31.2', 'gyro + star tracker Kalman: bias 1 deg/h, ST 1 Hz 10 arcsec, ST outage 10 min')
def r312():
    rng = np.random.default_rng(31); dt = 0.1; n = int(3600 / dt); t = np.arange(n) * dt
    w = np.radians(0.06) * np.sin(2 * np.pi * t / 7000)            # slow true rate (orbit-ish)
    th = np.cumsum(w) * dt; bias = np.radians(1 / 3600)            # 1 deg/h
    gyro = w + bias + rng.normal(0, np.radians(0.003), n)          # ARW-like noise per sample (assumed)
    sig = np.radians(10 / 3600); st = th + rng.normal(0, sig, n); st[int(1800 / dt):int(2400 / dt)] = np.nan   # outage
    est, b = g.gyro_st_kalman(th, gyro, st, dt, st_every=10, r_st=sig ** 2, q_angle=(np.radians(0.003) * dt) ** 2, q_bias=1e-20)
    err = np.degrees(est - th) * 3600; gyro_only = np.degrees(np.cumsum(gyro) * dt - th) * 3600
    k0, k1 = int(1000 / dt), int(1800 / dt); ko = int(2399 / dt)
    print(f'bias est {np.degrees(b[-1])*3600:.2f} arcsec/s (true 1.00); error rms steady {err[k0:k1].std():.1f}", '
          f'end of 10-min outage {abs(err[ko]):.1f}"; gyro-only after 1 h {abs(gyro_only[-1]):.0f}" ({abs(gyro_only[-1])/3600:.2f} deg)')
    assert abs(np.degrees(b[-1]) * 3600 - 1) < .2 and err[k0:k1].std() < 10

@drill('R31.3', 'particle direction body -> inertial with attitude quaternion -> pitch angle to IMF')
def r313():
    q = g.q_from_axis_angle([0, 0, 1], 90)                         # body x -> inertial y
    pa = g.pitch_angle([1, 0, 0], q, [0, 1, 0]); pb = g.pitch_angle([1, 0, 0], q, [1, 0, 0])
    print(f'test: body +x with 90 deg yaw -> inertial +y: pitch to B=+y {pa:.1f} (expect 0), to B=+x {pb:.1f} (expect 90)')
    rng = np.random.default_rng(313); B = np.array([1, 1, 0]) / np.sqrt(2)
    d = rng.normal(size=(5000, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; d = d[d[:, 2] < -np.cos(np.radians(33.2))]   # downward-moving through top
    qs = [g.q_from_axis_angle([0, 0, 1], a) for a in (0, 90)]
    for a, qq in zip((0, 90), qs):
        p = np.array([g.pitch_angle(v, qq, B) for v in d]); print(f'yaw {a:2d} deg: {len(p)} tracks, pitch mean {p.mean():.1f} deg, range {p.min():.0f}-{p.max():.0f}')
    print('-> narrow FOV samples a pitch-angle band that depends on attitude: store q with every event (or per second) for PAD science')
    assert abs(pa) < 1e-6 and abs(pb - 90) < 1e-6

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
