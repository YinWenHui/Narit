"""Run on the exam laptop BEFORE Monday:  python check_env.py
Checks libraries + runs a 20-second smoke test of every kit. Prints OK/FAIL lines and install hints."""
import importlib, os, sys, time, traceback
os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, '.')
import matplotlib; matplotlib.use('Agg')
need = {'numpy': 'conda install numpy', 'scipy': 'conda install scipy', 'pandas': 'conda install pandas',
        'matplotlib': 'conda install matplotlib', 'sklearn': 'conda install scikit-learn',
        'astropy': 'conda install astropy', 'photutils': 'pip install photutils', 'torch': '(optional) pip install torch', 'mongomock': '(optional, bank B6.4 MongoDB drill) pip install mongomock'}
bad = []
for m, hint in need.items():
    try: v = importlib.import_module(m).__version__; print(f'OK   {m} {v}')
    except Exception: print(f'MISS {m}  -> {hint}'); (m not in ('torch', 'mongomock')) and bad.append(m)
def run(name, fn):
    t = time.time()
    try: fn(); print(f'OK   {name} ({time.time()-t:.1f}s)')
    except Exception as e: print(f'FAIL {name}: {e!r}'); traceback.print_exc(limit=1)
import numpy as np
def t_tm():
    import tmkit as tk
    out = tk.make_hk(); df = out[0] if isinstance(out, tuple) else out; tk.detect_all(df[df.columns[1]])
    r = tk.dominant_period(20 + 3*np.sin(2*np.pi*np.arange(2000)*10/7650), dt=10); assert abs(r['period']-7650) < 30
    assert tk.poisson_significance(15, 2, 3)['p_value'] < 2e-3
def t_pk():
    import pipeline_kit as pk
    assert pk.crc16_ccitt(b'123456789') == 0x29B1
    r = pk.decode_hex('0101c029000b000003e8092e6d6a032ca1bf 0101c02b000b000003e9092f6d65032fafdd'); assert r[1]['gap'] == 1 and r[1]['crc_ok']
def t_gnc():
    import gnc_kit as gk
    assert abs(gk.period(gk.R_M+200, gk.MU_M)/60 - 127.54) < .05
    assert abs(gk.q_angle_between([0.9239,0,0,0.3827],[0.9063,0,0,0.4226]) - 5) < .05
def t_ml():
    import ml_kit  # import only
def t_astro():
    import astro_kit as ak
    out = ak.make_star_image(); img = out[0] if isinstance(out, tuple) else out; ak.image_stats(img)
def t_design():
    import design_kit as dk; assert 'RPN' in dk.fmea([('a','b','c',2,3,4,'d','m')]); assert dk.store_forward(16e3,2,90,2e6).drain_ok
def t_sql():
    import sql_kit as sk, sqlite3; c=sqlite3.connect(':memory:'); c.executescript(sk.CALIB_DDL); assert sk.calib_at(c,1,'2026') is None
def t_stream():
    import stream_kit as sk; W=sk.WatermarkWindows(60,0); [W.add(t,1.0) for t in range(120)]; assert len(W.flush())==2
def t_aiedge():
    import ai_edge_kit as ak; assert ak.mlp_budget([12,8,3,8,12])['params']==271
def t_pulse():
    import pulse_kit as pk, numpy as np; x=np.r_[np.zeros(50), np.exp(-np.arange(400)/500.)]; tr=pk.trapezoid(x,20,10,500.); assert abs(tr[50+25]-1)<0.05
def t_gnc2():
    import gnc_kit as g, numpy as np; q=g.triad([0,0,1],[1,0,0],[0,0,1],[1,0,0]); assert np.allclose(q,[1,0,0,0])
for n, f in [('gnc_kit triad', t_gnc2), ('pulse_kit', t_pulse), ('ai_edge_kit', t_aiedge), ('stream_kit', t_stream), ('sql_kit', t_sql), ('design_kit', t_design), ('tmkit', t_tm), ('pipeline_kit', t_pk), ('gnc_kit', t_gnc), ('ml_kit import', t_ml), ('astro_kit', t_astro)]: run(n, f)
print('\nHTML (open by double-click): telemetry_viewer.html, live_dashboard.html, attitude_viewer.html; three_orbit.html needs internet')
print('ALL GOOD' if not bad else f'Install missing: {bad}')
