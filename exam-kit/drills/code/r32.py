"""Round 32 (20 Dec): architecture cycle 4, harder. Run: python r32.py"""
from _drill import *
import numpy as np, design_kit as dk

@drill('R32.1', 'onboard processing vs raw downlink: power + link budget (quiet vs SEP)')
def r321():
    for label, rate in [('quiet ~1/s', 1.0), ('SEP x1000', 1000.0)]:
        r = dk.onboard_tradeoff(rate, bits_per_event=64*8, reduction=0.02, e_compute_J_per_event=2e-4, e_tx_J_per_bit=1e-6, downlink_bps=32e3)
        print(f'{label:11s}: raw {r["raw_bps"]/1e3:7.1f} kbit/s ({r["link_raw"]*100:6.1f} % link, {r["P_raw_W"]*1e3:6.1f} mW) | onboard {r["reduced_bps"]/1e3:6.2f} kbit/s ({r["link_onboard"]*100:5.1f} %, {r["P_onboard_W"]*1e3:6.1f} mW)')
    print('=> quiet: send raw events (cheap, full science); SEP: switch to onboard histograms (Flux-mode style) - the LINK forces it, not power. Energy numbers assumed.')
    q = dk.onboard_tradeoff(1, 512, .02, 2e-4, 1e-6, 32e3); s = dk.onboard_tradeoff(1000, 512, .02, 2e-4, 1e-6, 32e3)
    assert q['link_raw'] < 0.05 and s['link_raw'] > 1 and s['link_onboard'] < 1

@drill('R32.2', 'ADR: time-series store choice with weighted matrix + sensitivity')
def r322():
    opts = {'PostgreSQL+TimescaleDB': dict(sql=5, ops_skill=4, compression=4, events_scale=3, cost=4, offline=4),
            'InfluxDB':               dict(sql=2, ops_skill=3, compression=4, events_scale=3, cost=4, offline=4),
            'Parquet+DuckDB files':   dict(sql=4, ops_skill=4, compression=5, events_scale=5, cost=5, offline=5)}
    w = dict(sql=3, ops_skill=3, compression=2, events_scale=2, cost=1, offline=1)   # live ops needs SQL + team skill (assumed)
    base, flips = dk.decision_matrix(opts, w)
    print('ranking:', [(k, round(v, 2)) for k, v in base]); print('winner flips if weight x m:', {k: v for k, v in flips.items() if v})
    print('=> hybrid: Timescale for live HK/alerts, Parquet+DuckDB for event archive/reprocessing; record as ADR with the flip points')
    assert base[0][0] in opts

@drill('R32.3', 'event at the Moon -> scientist dashboard: latency distribution (P95)')
def r323():
    P = 117.8 * 60
    st = {'onboard buffer to next downlink': lambda r, n: r.uniform(0, 0.8 * P, n) * (r.random(n) < 0.2),   # 20 % occulted (assumed): wait
          'light time': lambda r, n: np.full(n, 1.28),
          'ground station -> partner delivery': lambda r, n: r.lognormal(np.log(1800), 0.8, n),               # ~30 min median, heavy tail (assumed)
          'ingest + calibrate': lambda r, n: r.gamma(2, 15, n),
          'dashboard refresh': lambda r, n: r.uniform(0, 5, n)}
    per, tot = dk.latency_mc(st)
    for k, v in per.items(): print(f'  {k:36s} median {v:8.1f} s')
    print(f'TOTAL P50 {tot[50]/60:.1f} min, P95 {tot[95]/60:.1f} min, P99 {tot[99]/60:.1f} min -> dominated by partner delivery; promise "P95 < {np.ceil(tot[95]/3600)} h" not "real time"')
    assert tot[95] > tot[50] and max(per, key=per.get) == 'ground station -> partner delivery'
