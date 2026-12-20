"""R77 coding cycle 8 (harder): pipeline DAG order + cycle report, downlink knapsack vs greedy, sliding median."""
from _drill import *
import numpy as np, pandas as pd, time
from onboard_kit import topo_order, knapsack_downlink, greedy_downlink, sliding_median

rng = np.random.default_rng(77)

@drill('R77.1', 'pipeline config: run order of 9 jobs, then a bad edit creates a cycle')
def r1():
    deps = {'l0_ingest': [], 'calib_load': [], 'l1_events': ['l0_ingest', 'calib_load'], 'l1_hk': ['l0_ingest'],
            'qa_flags': ['l1_events', 'l1_hk'], 'l2_flux': ['l1_events', 'qa_flags'], 'quicklook': ['l1_hk', 'l2_flux'],
            'archive': ['l2_flux'], 'portal': ['archive', 'quicklook']}
    order = topo_order(deps)
    ok = all(order.index(p) < order.index(n) for n, ps in deps.items() for p in ps)
    bad = dict(deps, calib_load=['qa_flags'])                    # someone makes calibration depend on QA
    try: topo_order(bad); msg = None
    except ValueError as e: msg = str(e)
    print('order:', order, '| valid', ok); print('bad edit ->', msg)
    assert ok and msg and 'calib_load' in msg and 'qa_flags' in msg
    return order, msg

@drill('R77.2', 'pass budget 6 MB: pick products by science value, greedy ratio vs exact DP')
def r2():
    items = [('alarm_log', 50, 40), ('sep_hist', 2000, 66), ('raw_events_hour', 3100, 95),
             ('calib_run', 2850, 88), ('hk_full', 900, 20)]   # KB, value ‹U›
    B = 6000
    g = greedy_downlink(items, B); d = knapsack_downlink(items, B)
    print(f'greedy value/byte: {g[0]} {g[1]}\nexact DP        : {d[0]} {d[1]}')
    big = [(f'p{i}', int(rng.integers(50, 3000)), int(rng.integers(1, 100))) for i in range(60)]
    t0 = time.perf_counter(); dv = knapsack_downlink(big, 20000)[0]; tdp = time.perf_counter() - t0
    gv = greedy_downlink(big, 20000)[0]
    print(f'60 items, 20 MB in KB units: DP {dv} vs greedy {gv} ({(dv/gv-1)*100:+.1f} %), DP {tdp*1e3:.0f} ms (O(n*B))')
    assert d[0] > g[0] and dv >= gv
    return g, d

@drill('R77.3', 'despike count rate with 61-s sliding median, check vs pandas')
def r3():
    x = rng.poisson(1.0, 20000).astype(float); x[rng.choice(20000, 30, replace=False)] += 200   # single-sample spikes
    t0 = time.perf_counter(); m = np.array(sliding_median(x.tolist(), 61)); t1 = time.perf_counter() - t0
    p = pd.Series(x).rolling(61).median().to_numpy()
    same = np.allclose(m[60:], p[60:])
    resid = x - np.nan_to_num(m, nan=1.0); spikes = (resid > 50).sum()
    print(f'bisect sliding median {t1*1e3:.0f} ms, equals pandas {same}; spikes flagged {spikes}/30; '
          f'rolling MEAN would raise baseline by up to {200/61:.1f} counts near each spike')
    assert same and spikes == 30
    return spikes
