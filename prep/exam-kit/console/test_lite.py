"""Cross-check lite.py (stdlib) against the full kits. Run in cloud/Anaconda: python test_lite.py
Without numpy it still runs the known-answer checks (KA lines)."""
import math, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "code"))
import lite as L
ok = bad = 0
def chk(name, a, b, tol):
    global ok, bad
    good = abs(a - b) <= tol; ok += good; bad += (not good)
    print(("OK  " if good else "BAD ") + f"{name}: lite={a:.6g} ref={b:.6g}")
# known answers (no numpy needed)
chk("KA crc16('123456789')", L.crc16_ccitt(b"123456789"), 0x29B1, 0)
r = L.decode_hex("0101C0050004616263514A")[0]; chk("KA decode apid", r["apid"], 257, 0); chk("KA decode seq", r["seq_count"], 5, 0)
r = L.decode_hex("0101c029000b000003e8092e6d6a032ca1bf 0101c02b000b000003e9092f6d65032fafdd"); chk("KA gap", r[1]["gap"], 1, 0); chk("KA crc_ok", r[1]["crc_ok"], 1, 0)
chk("KA lunar 200 km period min", L.orbit_period_s(L.R_M + 200, L.MU_M) / 60, 127.54, 0.05)
chk("KA q pointing error deg", L.q_angle_deg([0.9239,0,0,0.3827], [0.9063,0,0,0.4226]), 5.0, 0.05)
chk("KA light time Moon s", L.light_time(384400), 1.2822, 1e-3)
chk("KA 2GB @2Mbit/s s", L.download_time(2e9, 2e6), 8000, 0)
chk("KA ADC 14b/2V uV", L.adc_lsb(2, 14) * 1e6, 122.07, 0.01)
p = L.prf(30, 10, 20); chk("KA precision", p["precision"], 0.75, 1e-9); chk("KA recall", p["recall"], 0.6, 1e-9); chk("KA f1", p["f1"], 0.6667, 1e-4)
c = L.linear_calibration([2055, 2186], [5.157, 5.486]); chk("KA gain keV/ADC", c["gain"] * 1000, 2.5115, 1e-3)
h = L.hohmann(L.R_E + 400, 42164); chk("KA hohmann LEO->GEO total km/s", h["total"], 3.85, 0.02)
try:
    import numpy as np, tmkit as tk, gnc_kit as gk
except Exception as e:
    print("numpy/kits not available, skipped cross-checks:", e)
else:
    ps = tk.poisson_significance(15, 2, 3); pl = L.poisson_significance(15, 2, 3)
    chk("XC poisson p", pl["p_value"], ps["p_value"], 1e-12); chk("XC poisson sigma", pl["sigma_equiv"], ps["sigma_equiv"], 1e-6)
    q = [0.9063, 0.1, -0.2, 0.4226]; e1 = gk.q_to_euler_zyx(q); e2 = L.q_to_euler_zyx(q)
    chk("XC yaw", e2["yaw"], e1[0], 1e-9); chk("XC pitch", e2["pitch"], e1[1], 1e-9); chk("XC roll", e2["roll"], e1[2], 1e-9)
    hk = gk.hohmann(7000, 42164); chk("XC hohmann dv1", L.hohmann(7000, 42164)["dv1"], hk[0], 1e-9)
    x = list(20 + 3 * np.sin(2 * np.pi * np.arange(2000) * 10 / 7650)); r = L.dominant_period(x, dt=10, pmin=1000, pmax=20000)
    chk("XC dominant period (true 7650)", r["period"], tk.dominant_period(np.array(x), dt=10)["period"], 60)
    rng = np.random.default_rng(0); v = rng.normal(2186, 25, 20000); cnt, ed = np.histogram(v, bins=60, range=(2086, 2286)); ce = (ed[:-1] + ed[1:]) / 2
    g = L.gauss_moments(list(ce), list(cnt)); f = tk.fit_peak(ce, cnt, model="gauss")
    mu_ref = f["mu"] if isinstance(f, dict) and "mu" in f else 2186
    chk("XC peak mu", g["mu"], mu_ref, 1.0); chk("XC peak sigma (true 25)", g["sigma"], 25, 1.0)
    df, lab, ev = tk.make_hk()
    fl = [i for i, _, _ in L.flags_all(list(df["temp_C"]), k=4.5, detrend=31)]; chk("XC spike@150 found (temp, detrend)", 150 in fl, 1, 0)
    fl = [i for i, _, rs in L.flags_all(list(df["bus_V"]), stuck_n=10) if "stuck" in rs]; chk("XC stuck 420-449 found (bus)", min(fl) if fl else -1, 420, 1)
    fl = [i for i, _, _ in L.flags_all(list(df["count_rate"]), k=5)]; chk("XC SEP burst ~500 found (rate)", min(fl) if fl else -1, 500, 3)
    pos = list(rng.normal(2, 1, 30)); neg = list(rng.normal(0, 1, 300))
    from sklearn.metrics import roc_auc_score
    chk("XC auc", L.auc(pos, neg), roc_auc_score([1]*30 + [0]*300, pos + neg), 1e-9)
try:
    import numpy as np, calc_kit as ck, design_kit as dk, sql_kit as sk, stream_kit as stk, pulse_kit as pu, ai_edge_kit as ae, tmkit as tk2
except Exception as e:
    print("drill kits not available, skipped:", e)
else:
    a = L.link_budget(10, 20, 8.45e9, 4e5, dish_m=13, rate_bps=2e6); b = ck.link_budget(10, 20, 8.45e9, 4e5, dish_m=13, rate_bps=2e6)
    for k in b: chk(f"DK link_budget {k}", a[k], b[k], 1e-3 * max(1, abs(b[k])))
    for k, v in ck.rigidity(100, 'alpha').items(): chk(f"DK rigidity {k}", L.rigidity(100, 'alpha')[k], v, 1e-9)
    for mat in ('Si', 'BGO'): chk(f"DK bethe dE {mat}", L.bethe_si(50, 'p', 300, mat)['dE_keV'], ck.bethe_si(50, 'p', 300, mat)['dE_keV'], 1e-6)
    chk("DK geometric_factor", L.geometric_factor(2, 2, 5), ck.geometric_factor(2, 2, 5), 1e-9)
    for k, v in ck.dead_time(4e4, 2e-6, 1e-6).items(): chk(f"DK dead_time {k}", L.dead_time(4e4, 2e-6, 1e-6)[k], v, 1e-6 * abs(v))
    chk("DK counting_time", L.counting_time(0.2, 0.5), ck.counting_time(0.2, 0.5), 1e-9)
    chk("DK data_volume GB", L.data_volume(5e4, 86400, 2, .1)['GB'], ck.data_volume(5e4, 86400, 2, .1)['GB'], 1e-12)
    chk("DK adc_bits", L.adc_bits(5, 1e-3), ck.adc_bits(5, 1e-3), 0)
    chk("DK visibility_hours", L.visibility_hours(18.8, -20), ck.visibility_hours(18.8, -20), 1e-9)
    chk("DK rocket_propellant", L.rocket_propellant(1000, 1500, 300), ck.rocket_propellant(1000, 1500, 300), 1e-6)
    chk("DK false_alarm_threshold", L.false_alarm_threshold(1, 50), ck.false_alarm_threshold(1, 50), 1e-6)
    chk("DK false_alarm_threshold persist3", L.false_alarm_threshold(1, 50, persist=3), ck.false_alarm_threshold(1, 50, persist=3), 1e-6)
    chk("DK n_of_m_fa_prob", L.n_of_m_fa_prob(0.0027, 3, 5), tk2.n_of_m_fa_prob(0.0027, 3, 5), 1e-15)
    rng = np.random.default_rng(1); fl = list(rng.random(500) < 0.2)
    chk("DK n_of_m identical", int(L.n_of_m(fl, 3, 5) == list(tk2.n_of_m(fl, 3, 5))), 1, 0)
    z = list(20 + rng.normal(0, .5, 300)); z[150] = 40
    xa, _, ra = L.kalman1d(z, gate=4); xb, _, rb = tk2.kalman1d(z, gate=4)
    chk("DK kalman max diff", max(abs(p - q) for p, q in zip(xa, xb)), 0, 1e-9); chk("DK kalman gate rejects spike", int(ra[150]), int(rb[150]), 0)
    xx = list(rng.normal(0, 1, 400)); yy = [0] * 7 + xx[:-7]
    chk("DK xcorr_lag (true 7)", L.xcorr_lag(xx, yy, 30), tk2.xcorr_lag(xx, yy, 30), 0)
    for k, v in ae.mlp_budget([12, 8, 3, 8, 12], 50e6, 0.5).items(): chk(f"DK mlp_budget {k}", L.mlp_budget([12, 8, 3, 8, 12], 50e6, 0.5)[k], v, 1e-9)
    sf = dk.store_forward(1.5e5, 2, 90, 2e6, ground_outage_h=4); sl = L.store_forward(1.5e5, 2, 90, 2e6, ground_outage_h=4)
    chk("DK store_forward onboard MB", sl['onboard_MB'], sf.onboard_bytes / 1e6, 1e-9); chk("DK store_forward drain", int(sl['drain_ok']), int(sf.drain_ok), 0)
    chk("DK store_forward latency h", sl['alarm_latency_h'], sf.alarm_latency_s / 3600, 1e-12)
    rows = [("ASIC", "latch-up", "data loss", 9, 3, 4, "current", "power cycle"), ("DB", "outage", "gap", 5, 4, 2, "heartbeat", "queue")]
    chk("DK fmea identical", int(L.fmea(rows) == dk.fmea(rows)), 1, 0)
    for k, v in sk.retention(40, 1, 10).items(): chk(f"DK retention {k}", L.retention(40, 1, 10)[k], v, 1e-9)
    t = list(range(20000)); y = list(rng.normal(0, 1, 20000)); y[12345] = 50
    chk("DK minmax_decimate identical", int(L.minmax_decimate(t, y, 2000) == stk.minmax_decimate(t, y, 2000)), 1, 0)
    x, *_ = pu.make_pulses(n=5000) if isinstance(pu.make_pulses(n=5000), tuple) else (pu.make_pulses(n=5000),)
    x = list(np.asarray(x, float)); ta = L.trapezoid(x, 20, 10, 500.); tb = pu.trapezoid(np.array(x), 20, 10, 500.)
    chk("DK trapezoid max diff", max(abs(p - q) for p, q in zip(ta, tb)), 0, 1e-6)
    ev = sorted(rng.uniform(0, 1, 200000)); chk("DK simulate_dead_time count", len(L.simulate_dead_time(ev, 2e-6)), len(ck.simulate_dead_time(ev, 2e-6)), 0)
    import gnc_kit as gk2, pipeline_kit as pk2
    chk("R9 cuc roundtrip", L.cuc_decode(L.cuc_encode(12345.678)), pk2.cuc_decode(pk2.cuc_encode(12345.678)), 0)
    chk("R9 cuc bytes identical", int(L.cuc_encode(987.654321) == pk2.cuc_encode(987.654321)), 1, 0)
    obt = list(np.arange(0, 3000, 1.0)); ert = list(1000 + np.array(obt) * (1 + 20e-6) + 1.28 + np.where(rng.random(3000) < .6, rng.uniform(0, 10, 3000), 0))
    a1 = L.time_correlate(obt, ert, 1.28); a2 = pk2.time_correlate(obt, ert, 1.28)
    chk("R9 time_correlate drift ppm (true 20)", a1["drift_ppm"], a2["drift_ppm"], 1e-6); chk("R9 time_correlate UTC@1500", a1["fn"](1500), float(a2["fn"](1500)), 1e-6)
    ob = [0, 1, 2, 3, 0.5, 1.5]; er = [0, 1, 2, 3, 4, 5]; chk("R9 obt_epochs identical", int(L.obt_epochs(ob, er) == list(pk2.obt_epochs(ob, er))), 1, 0)
    e1, e2 = L.eclipse_max_minutes(100), gk2.eclipse_max_minutes(100)
    for i, nm in enumerate(("period", "max shadow", "beta*")): chk(f"R10 eclipse {nm}", e1[i], float(e2[i]), 1e-6)
    qa = L.triad([0, 0, 1], [1, 0, 0], [0.3, 0.2, 0.93], [0.8, -0.5, 0.1]); qb = gk2.triad([0, 0, 1], [1, 0, 0], [0.3, 0.2, 0.93], [0.8, -0.5, 0.1])
    chk("R10 triad angle diff deg", L.q_angle_deg(qa, list(qb)), 0, 1e-6)
    for _ in range(50):
        q = list(rng.normal(size=4)); q = L.q_norm(q); R = gk2.q_to_dcm(np.array(q)).tolist()
        if L.q_angle_deg(L.q_from_dcm(R), list(gk2.q_from_dcm(np.array(R)))) > 1e-6: chk("R10 q_from_dcm", 1, 0, 0); break
    else: chk("R10 q_from_dcm 50 random", 0, 0, 0)
    chk("R11 event_budget", L.event_budget(7.5, 6), dk.event_budget(7.5, 6), 1e-9)
    b1, b2 = L.backlog_drain(10, 40, 3, 100, 1), dk.backlog_drain(10, 40, 3, 100, 1); chk("R11 backlog drain days", b1["drain_days"], b2["drain_days"], 1e-12)
    chk("R21 slew 90deg s", L.slew_time_bang_bang(90, 25, 0.01, math.radians(1)), gk2.slew_time_bang_bang(90, 25, 0.01, math.radians(1)), 1e-9)
    chk("R21 slew 10deg s", L.slew_time_bang_bang(10, 25, 0.01, math.radians(1)), gk2.slew_time_bang_bang(10, 25, 0.01, math.radians(1)), 1e-9)
    chk("R21 wheel saturation s", L.wheel_saturation_time(0.4, 2e-6), gk2.wheel_saturation_time(0.4, 2e-6), 1e-6)
    ref = list(rng.normal(0, 1, 2000)); cur = list(rng.normal(0.5, 1.2, 800)); chk("R15 psi", L.psi(ref, cur), ae.psi(np.array(ref), np.array(cur)), 1e-9)
    cnt = list(rng.poisson(1.0, 3600)) + list(rng.poisson(0.7, 3600)); f1, S1 = L.poisson_cusum(cnt, 1.0, 0.7, 8); f2, S2 = tk2.poisson_cusum(cnt, 1.0, 0.7, 8)
    chk("R18 poisson_cusum first alarm", f1, f2, 0); chk("R18 poisson_cusum S max diff", max(abs(a - b) for a, b in zip(S1, S2)), 0, 1e-9)
    adc3, E3, s3 = [2055.2, 2186.1, 2313.9], [5.157, 5.486, 5.805], [0.3, 0.25, 0.4]
    for deg in (1, 2):
        cl, Cl, x2l, dl, al = L.calib_fit(adc3, E3, s3, deg); cp, Cp, x2p, dp, ap = pu.calib_fit(adc3, E3, s3, deg)
        chk(f"R19 calib_fit deg{deg} slope/coef0", cl[0], float(cp[0]), 1e-9 * max(1, abs(cp[0]))); chk(f"R19 calib_fit deg{deg} AIC", al, ap, 1e-6)
        if deg == 1:
            for x in (2186, 1000): chk(f"R19 energy_unc @{x} MeV", L.energy_unc(cl, Cl, x), float(pu.energy_unc(cp, Cp, x)[0]), 1e-9)
L.svg_plot({"temp": [20, 21, 22, 35, 22, 21]}, "/tmp/lite_test.svg", lo=-10, hi=30, flags=[3], title="test"); print("OK  svg written /tmp/lite_test.svg")
print(f"\n{ok} OK, {bad} BAD"); sys.exit(1 if bad else 0)
