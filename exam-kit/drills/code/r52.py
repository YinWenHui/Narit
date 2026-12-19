"""R52 architecture cycle 6 (harder): TCO break-even, quorum stale reads, degradation ladder. Prices ‹U› examples."""
from _drill import *
from design_kit import tco, quorum_stale, shed_plan

@drill('R52.1', '8-year TCO: on-prem rack vs cloud, egress-driven break-even')
def r1():
    onp = dict(capex=60000, opex_y=9000, refresh_y=5, refresh_capex=40000)
    low = dict(tb0=8, tb_growth_y=12, usd_tb_month=23, egress_tb_month=1, usd_egress_tb=90, compute_usd_month=600)
    high = dict(low, egress_tb_month=20)                    # public portal popular -> 20 TB/month downloads
    a, c1 = tco(8, onp, low); _, c2 = tco(8, onp, high)
    be = lambda c: next((y + 1 for y in range(8) if c[y] > a[y]), None)
    print('on-prem cum USD:', a); print('cloud low egress:', c1, 'cloud crosses on-prem in year', be(c1))
    print('cloud 20 TB/mo egress:', c2, 'crosses in year', be(c2))
    assert be(c2) is not None and (be(c1) is None or be(c1) > be(c2))
    return a, c1, c2

@drill('R52.2', 'metadata DB replicated 3x (HQ, observatory, cloud): stale read probability')
def r2():
    res = {}
    for R, W in [(1, 1), (1, 2), (2, 2), (1, 3)]:
        res[(R, W)] = quorum_stale(3, R, W, lag_mean_s=2.0, read_after_s=0.5)
        print(f'N=3 R={R} W={W} R+W>N={R+W>3}: P(stale read 0.5 s after write) = {res[(R, W)]:.3f}')
    assert res[(2, 2)] == 0 and res[(1, 3)] == 0 and res[(1, 1)] > res[(1, 2)] > 0
    return res

@drill('R52.3', 'half the servers down during SEP storm: what to keep (degradation ladder)')
def r3():
    F = [('L0 archive write', 1, 15), ('alarm engine', 1, 10), ('live HK to ops', 2, 15),
         ('quicklook PNG', 3, 20), ('L1 processing', 3, 30), ('public portal', 5, 25),
         ('reprocessing campaign', 6, 40), ('ML anomaly batch', 4, 25)]
    full = sum(f[2] for f in F)
    for cap in (full, 100, 50):
        k, s, u = shed_plan(F, cap)
        print(f'capacity {cap:3d}: keep {k} (load {u:.0f}); shed {s}')
    k50 = shed_plan(F, 50)[0]
    assert k50[:3] == ['L0 archive write', 'alarm engine', 'live HK to ops'] and 'public portal' not in k50
    return k50
