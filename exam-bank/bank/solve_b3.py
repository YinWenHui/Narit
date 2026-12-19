"""Bank batch 3: T8 calculations, T9 AI/math modelling, T10 attitude + orbits. (T7 C# = bank/csharp/Bank.cs)
Run: python solve_b3.py"""
from _common import *
import numpy as np
from scipy.optimize import curve_fit
from sklearn.neural_network import MLPRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import KFold, TimeSeriesSplit, cross_val_score
from sklearn.metrics import confusion_matrix, recall_score, precision_score, mean_squared_error
import tmkit as tk, gnc_kit as gk

rng = np.random.default_rng(11)
C = 299792.458  # km/s

# ============================ T8 CALCULATIONS ============================
@q('B8.1 X-band link budget Moon -> Earth, max data rate', 12)
def b81():
    f = 8.45e9; lam = 299792458 / f; d = 400e6                          # m (max Earth-Moon ~ 405 000 km + margin)
    Pt = 10 * np.log10(10); Gt = 20.0; Lline = 2.0                       # 10 W, 20 dBi (ASSUMED), 2 dB losses
    D, eta = 13.0, 0.6; Gr = 10 * np.log10(eta * (np.pi * D / lam) ** 2); Tsys = 100.0
    fspl = 20 * np.log10(4 * np.pi * d / lam); k = -228.6                # dBW/K/Hz
    cn0 = Pt + Gt - Lline - fspl - 1.0 + Gr - 10 * np.log10(Tsys) - k    # 1 dB atmos/pointing
    ebn0_req, margin = 2.5, 3.0                                            # coded (e.g. turbo/LDPC ~2.5 dB) + 3 dB margin
    R = 10 ** ((cn0 - ebn0_req - margin) / 10)
    print(f'FSPL {fspl:.1f} dB, Gr {Gr:.1f} dBi, G/T {Gr-10*np.log10(Tsys):.1f} dB/K, C/N0 {cn0:.1f} dBHz -> max R {R/1e3:.0f} kbit/s')
    close(fspl, 223.0, 0.2)

@q('B8.2 onboard buffer between ground passes', 6)
def b82():
    gen = 50e3 * 0.5                                                      # 50 kbit/s raw, compression 2:1
    day_bits = gen * 86400; pass_h, rate = 8.0, 1e6 * 0.8                # one 8 h pass/day, 1 Mbit/s, 80 % efficiency
    down = rate * pass_h * 3600; buf_bits = gen * (24 - pass_h) * 3600
    print(f'generated {day_bits/8e6:.0f} MB/day, downlink capacity {down/8e6:.0f} MB/day ({down/day_bits:.1f}x), '
          f'buffer for 16 h gap {buf_bits/8e6:.0f} MB (+50 % margin -> {1.5*buf_bits/8e6:.0f} MB)')
    close(buf_bits / 8e6, 180, 0.5)

@q('B8.3 ADC bits for 1-120 MeV with 20 keV low-end step', 5)
def b83():
    dr = 120 / 0.020; bits = int(np.ceil(np.log2(dr)))
    print(f'dynamic range {dr:.0f} -> {bits} bits single gain; or two gains: low-gain 120 MeV/4096 = {120/4096*1e3:.0f} keV, '
          f'high-gain 0-10 MeV/4096 = {10/4096*1e3:.1f} keV with 12-bit ADCs')
    assert bits == 13

@q('B8.4 Doppler at X-band from lunar orbiter', 6)
def b84():
    v_orb = gk.v_circ(gk.R_M + 100, gk.MU_M)                             # km/s
    v_rot = 2 * np.pi * 6378 * np.cos(np.radians(18.8)) / 86164           # Earth rotation at 18.8 N (station lat ASSUMED)
    f = 8.45e9
    for nm, v in (('orbiter max', v_orb), ('Earth rotation', v_rot), ('worst sum', v_orb + v_rot + 1.0)):
        print(f'{nm:15s} v {v:.3f} km/s  Doppler {f*v/C/1e3:7.1f} kHz')
    print('Moon orbital speed around Earth ~1.0 km/s is mostly transverse; radial part varies (ASSUMED 1 km/s bound)')
    close(v_orb, 1.633, 0.002)

@q('B8.5 eclipse battery sizing (lunar 100 km)', 8)
def b85():
    T = gk.period(gk.R_M + 100, gk.MU_M)
    for beta in (0, 40, 60, 80):
        fr = gk.beta_eclipse_fraction(100, beta, R=gk.R_M); print(f'beta {beta:2d} deg: eclipse {fr*100:5.1f} % = {fr*T/60:5.1f} min')
    fr0 = gk.beta_eclipse_fraction(100, 0, R=gk.R_M); P = 30.0; dod = 0.3; eff = 0.9
    E = P * fr0 * T / 3600 / eff; cap = E / dod
    print(f'payload 30 W through worst eclipse: {E:.1f} Wh -> battery {cap:.0f} Wh at 30 % DoD')
    close(fr0 * T / 60, 47.0, 1.0)

# ============================ T9 AI / MATH MODELLING ============================
@q('B9.1 SEP decay: exponential vs power law (AIC)', 8)
def b91():
    t = np.arange(1, 48, 0.5)                                            # hours after peak
    y = 800 * t ** -1.3 * rng.lognormal(0, 0.08, t.size)                 # truth: power law
    fe = lambda t, A, tau: A * np.exp(-t / tau); fp = lambda t, A, g: A * t ** -g
    out = {}
    for nm, f, p0 in (('exp', fe, [800, 5]), ('power', fp, [800, 1])):
        p, _ = curve_fit(lambda t, *a: np.log(np.abs(f(t, *a)) + 1e-300), t, np.log(y), p0=p0, maxfev=20000)
        rss = np.sum((np.log(y) - np.log(f(t, *p))) ** 2); n = t.size; aic = n * np.log(rss / n) + 4
        out[nm] = aic; print(f'{nm:6s} params {np.round(p, 3)}  AIC {aic:.1f}')
    assert out['power'] < out['exp'] - 10

@q('B9.2 extrapolation trap: MLP vs physics features', 10)
def b92():
    def gain(T): return 2186 * (1 - 0.0012 * (T - 20)) + 0.5 * rng.normal(size=np.shape(T))
    Ttr = rng.uniform(-10, 20, 400); Tte = rng.uniform(25, 40, 100)
    lin = LinearRegression().fit(Ttr[:, None], gain(Ttr))
    from sklearn.compose import TransformedTargetRegressor
    from sklearn.ensemble import RandomForestRegressor
    mlp = TransformedTargetRegressor(make_pipeline(StandardScaler(), MLPRegressor(hidden_layer_sizes=(64, 64), activation='tanh', max_iter=3000, random_state=0)),
                                     transformer=StandardScaler()).fit(Ttr[:, None], gain(Ttr))   # scaled target (fair)
    rf = RandomForestRegressor(200, random_state=0).fit(Ttr[:, None], gain(Ttr))
    yte = gain(Tte)
    for nm, m in (('linear (physics)', lin), ('MLP tanh', mlp), ('random forest', rf)):
        print(f'{nm:16s} RMSE in-range {np.sqrt(mean_squared_error(gain(Ttr), m.predict(Ttr[:, None]))):6.2f}  '
              f'out-of-range (25-40 C) {np.sqrt(mean_squared_error(yte, m.predict(Tte[:, None]))):6.2f} ADC')
    e = lambda m: np.sqrt(mean_squared_error(yte, m.predict(Tte[:, None])))
    assert e(lin) < 1.0 and e(rf) > 5 * e(lin)

@q('B9.3 rare class (alpha 2 %): class weights + right metric', 8)
def b93():
    n = 5000; y = (rng.random(n) < 0.02).astype(int)
    X = np.c_[rng.normal(0, 1, n) + 1.8 * y, rng.normal(0, 1, n) + 1.2 * y]
    Xtr, Xte, ytr, yte = X[:3500], X[3500:], y[:3500], y[3500:]
    for cw in (None, 'balanced'):
        m = LogisticRegression(class_weight=cw).fit(Xtr, ytr); p = m.predict(Xte)
        print(f'class_weight={str(cw):8s} acc {(p==yte).mean():.3f} recall {recall_score(yte,p):.2f} precision {precision_score(yte,p,zero_division=0):.2f} cm {confusion_matrix(yte,p).ravel()}')
    print('accuracy of "always proton" =', round(1 - yte.mean(), 3))

@q('B9.4 leakage: random K-fold vs TimeSeriesSplit', 8)
def b94():
    n = 2000; x = np.cumsum(rng.normal(0, 1, n))                         # random walk (strong autocorrelation)
    X = np.c_[np.arange(n)]; y = x                                       # predict value from time index
    from sklearn.ensemble import RandomForestRegressor
    m = RandomForestRegressor(100, random_state=0)
    r_kf = cross_val_score(m, X, y, cv=KFold(5, shuffle=True, random_state=0), scoring='r2').mean()
    r_ts = cross_val_score(m, X, y, cv=TimeSeriesSplit(5), scoring='r2').mean()
    print(f'R2 random KFold {r_kf:.3f} (looks perfect)  vs TimeSeriesSplit {r_ts:.3f} (real forecasting skill)')
    assert r_kf > 0.95 and r_ts < 0.5

@q('B9.5 Kalman filter with outlier gating', 10)
def b95():
    n = 500; truth = 20 + np.cumsum(rng.normal(0, 0.02, n)); z = truth + rng.normal(0, 0.5, n)
    z[[100, 250, 400]] += 8                                              # 3 glitches
    xk, P, rej = tk.kalman1d(z, q=0.02 ** 2, r=0.5 ** 2, gate=4.0)
    ma = tk.moving_average(z, 15)
    rm = lambda a: np.sqrt(np.mean((a[20:-20] - truth[20:-20]) ** 2))
    print(f'RMSE raw {rm(z):.3f}  moving avg(15) {rm(ma):.3f}  Kalman {rm(xk):.3f}  rejected idx {np.where(rej)[0].tolist()}')
    assert set([100, 250, 400]) <= set(np.where(rej)[0]) and rm(xk) < rm(ma)

@q('B9.6 system identification: thermal ODE from data', 10)
def b96():
    dt = 10.0; n = 1500; Tenv = -20.0; k_true, C_true = 0.004, 800.0     # 1/s, J/K
    P = np.where((np.arange(n) // 120) % 2 == 0, 8.0, 0.0); T = np.empty(n); T[0] = 10
    for i in range(1, n): T[i] = T[i - 1] + dt * (-k_true * (T[i - 1] - Tenv) + P[i - 1] / C_true)
    Tm = T + rng.normal(0, 0.02, n)
    dTdt = np.diff(Tm) / dt; A = np.c_[-(Tm[:-1] - Tenv), P[:-1]]       # dT/dt = -k (T - Tenv) + P/C
    (k, invC), *_ = np.linalg.lstsq(A, dTdt, rcond=None)
    print(f'k {k:.5f} 1/s (true {k_true}), C {1/invC:.0f} J/K (true {C_true}), steady state at 8 W: {Tenv + 8/(1/invC*k):.1f} C')
    close(k, k_true, 4e-4); close(1 / invC, C_true, 60)

# ============================ T10 ATTITUDE + ORBITS ============================
@q('B10.1 gyro propagation with bias vs star tracker', 8)
def b101():
    q0 = np.array([1.0, 0, 0, 0]); w = np.array([0, 0, 0.01]); bias = np.array([0.001, 0, 0]); dt = 0.1
    qt, qg = q0.copy(), q0.copy()
    for _ in range(600): qt = gk.q_propagate(qt, w, dt); qg = gk.q_propagate(qg, w + bias, dt)
    err = gk.q_angle_between(qt, qg); print(f'after 60 s: yaw truth {gk.q_to_euler_zyx(qt)[0]:.2f} deg, gyro-only error {err:.2f} deg '
                                            f'(bias 0.001 rad/s x 60 s = {np.degrees(0.06):.2f} deg)')
    exact = np.degrees(0.001 * 2 * np.sin(0.01 * 60 / 2) / 0.01)          # |int R(t) b dt|: error axis turns with the body
    print(f'exact rotating-bias error {exact:.3f} deg'); close(err, exact, 0.01)

@q('B10.2 star tracker sun exclusion check', 6)
def b102():
    q = gk.q_from_axis_angle([1, 0, 0], 70)                              # body->inertial (ASSUMED convention, state it)
    bore_i = gk.q_rotate(q, np.array([0, 0, 1.0])); sun_i = np.array([0, -1.0, 0])
    ang = np.degrees(np.arccos(np.clip(bore_i @ sun_i, -1, 1))); print(f'boresight (inertial) {np.round(bore_i,3)}, sun angle {ang:.1f} deg -> '
                                                                       f'{"VIOLATION" if ang < 30 else "ok"} (exclusion 30 deg)')
    close(ang, 20.0, 0.1)

@q('B10.3 Hohmann 200 -> 100 km lunar + propellant', 6)
def b103():
    r1, r2 = gk.R_M + 200, gk.R_M + 100; dv1, dv2, tt = gk.hohmann(r1, r2, gk.MU_M)
    dv = abs(dv1) + abs(dv2); m0, isp = 1000.0, 220.0; mp = m0 * (1 - np.exp(-dv * 1e3 / (isp * 9.80665)))
    print(f'dv1 {dv1*1e3:.1f} m/s dv2 {dv2*1e3:.1f} m/s total {dv*1e3:.1f} m/s, transfer {tt/60:.1f} min, propellant {mp:.1f} kg (1000 kg, Isp 220 s)')
    close(dv * 1e3, 42.7, 0.1)

@q('B10.4 gimbal lock: two Euler sets, one attitude', 5)
def b104():
    def q_from_euler(y, p, r):
        return gk.q_mul(gk.q_mul(gk.q_from_axis_angle([0, 0, 1], y), gk.q_from_axis_angle([0, 1, 0], p)), gk.q_from_axis_angle([1, 0, 0], r))
    qa = q_from_euler(30, 90, 10); qb = q_from_euler(50, 90, 30)        # yaw - roll equal -> same attitude at pitch 90
    print('angle between attitudes:', round(gk.q_angle_between(qa, qb), 6), 'deg; euler back:', np.round(gk.q_to_euler_zyx(qa), 2))
    close(gk.q_angle_between(qa, qb), 0.0, 1e-4)

@q('B10.5 Moon visibility from a Thai station', 6)
def b105():
    lat = np.radians(18.8); emask = np.radians(10)                      # station latitude ASSUMED (northern Thailand)
    for dec in (-28.6, 0, 28.6):
        d = np.radians(dec); c = (np.sin(emask) - np.sin(lat) * np.sin(d)) / (np.cos(lat) * np.cos(d))
        H0 = np.degrees(np.arccos(np.clip(c, -1, 1))); h = 2 * H0 / 360 * 24.84   # Moon hour angle turns 360 deg per 24.84 h
        print(f'Moon dec {dec:+5.1f}: visible above 10 deg for {h:.1f} h per pass')
        import calc_kit as ck; close(h, ck.visibility_hours(18.8, dec), 1e-9)
    print('-> one station sees the Moon ~8-12 h/day; plus lunar far side gaps when orbiter is behind the Moon')

@q('B10.6 lunar orbit: period, speed, far-side blackout', 5)
def b106():
    for alt in (100, 200):
        r = gk.R_M + alt; T = gk.period(r, gk.MU_M); v = gk.v_circ(r, gk.MU_M)
        blk = np.degrees(np.arccos(gk.R_M / r)); frac = (180 - 2 * blk) / 360          # behind Moon as seen from Earth, beta 0
        print(f'{alt} km: T {T/60:.1f} min, v {v:.3f} km/s, Earth-blocked ~{frac*100:.0f} % = {frac*T/60:.0f} min/orbit (edge-on geometry)')
    close(gk.period(gk.R_M + 200, gk.MU_M) / 60, 127.5, 0.3)

if __name__ == '__main__':
    for f in [b81, b82, b83, b84, b85, b91, b92, b93, b94, b95, b96, b101, b102, b103, b104, b105, b106]: f()
    report('b3')
