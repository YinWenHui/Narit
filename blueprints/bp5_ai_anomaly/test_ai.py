"""pytest -q test_ai.py   (locks the scoreboard so a later edit cannot silently break a method)"""
import numpy as np, pytest, ai_anomaly as A
Xtr, X, t, lab, an = A.load()
def det(fn): return A.evaluate(fn(X, Xtr=Xtr), an)

def test_limit_only_dip():       r, fa = det(A.m1_limit);  assert r["dip"] == 0 and r["drift"] is None and fa == 0
def test_robust_z_fast_events(): r, fa = det(A.m2_robust_z); assert r["spike"] == 0 and r["sep"] == 0 and fa == 0
def test_cusum_drift():          r, fa = det(A.m3_cusum);  assert r["drift"] is not None and r["drift"] < 100 and fa == 0
def test_stuck():                r, fa = det(A.m4_stuck);  assert r["stuck"] == 0 and fa == 0
def test_pca_correlated():       r, fa = det(A.m6_pca);    assert r["correlated"] == 0 and fa == 0
def test_onboard_ar():           r, fa = det(A.m8_onboard_ar); assert r["spike"] == 0 and r["dip"] == 0 and fa == 0
def test_iforest_runs():         r, fa = det(A.m5_iforest); assert r["correlated"] is not None

def test_dynamic_threshold_finds_outlier():
    e = np.abs(np.random.default_rng(0).normal(0, 1, 2000)); e[1000:1010] += 15
    fl = e >= A.dynamic_threshold(e); assert fl[1000:1010].all() and fl.sum() < 30

def test_fdir_actions():
    pc = A.m1_limit(X) | A.m2_robust_z(X) | A.m3_cusum(X, Xtr) | A.m4_stuck(X)
    log = A.FDIR().run(pc, t); chans = [x["channel"] for x in log]
    assert set(chans) >= {"temp_det_C", "hv_bias_V", "bus_V", "count_rate", "current_A"} and len(log) <= 8

def test_lstm():
    pytest.importorskip("torch")
    r, fa = det(A.m7_lstm); assert r["dip"] is not None and fa <= 2
