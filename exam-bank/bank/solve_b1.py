"""Bank batch 1: T1 anomaly/FDIR, T2 plotting from values, T3 ground pipeline. Run: python solve_b1.py"""
from _common import *
import numpy as np, pandas as pd, struct, sqlite3, time as _t
import matplotlib.pyplot as plt
from scipy import stats
from scipy.optimize import curve_fit
import tmkit as tk, pipeline_kit as pk

rng = np.random.default_rng(42)

# ============================ T1 ANOMALY / FDIR ============================
@q('B1.1 redundant-sensor drift isolation', 10)
def b11():
    n = 1200; k = np.arange(n); orb = 8 * np.sin(2 * np.pi * k / 200)
    TA = 20 + orb + rng.normal(0, .15, n); TB = 20 + orb + rng.normal(0, .15, n); TC = 20 + orb + rng.normal(0, .15, n)
    TB[700:] += 0.01 * (k[700:] - 700)                       # sensor B degrades: +0.01 C/s
    # (a) single-channel battery on TB: detrended statistics miss a slow ramp
    d = tk.detect_all(TB, detrend=31); print('detect_all on TB flags after 700:', int(d['any'][700:].sum()))
    # (b) analytical redundancy: pairwise residuals cancel the orbit cycle
    res = {'AB': TA - TB, 'AC': TA - TC, 'BC': TB - TC}; first = {}
    for kname, r in res.items():
        sd = r[:600].std(); al, *_ = tk.cusum(r / sd, target=0, k=0.5, h=8)
        idx = np.where(al)[0]; first[kname] = int(idx[0]) if len(idx) else None
    print('first CUSUM alarm per residual:', first)
    faulty = set('ABC')
    for kname, t0 in first.items():
        if t0 is None: faulty -= set(kname)          # sensors in a quiet pair are healthy
    print('isolated faulty sensor:', faulty)
    assert faulty == {'B'} and first['AB'] is not None and 700 <= first['AB'] < 760
    print('detection delay s:', first['AB'] - 700, '(drift at alarm = %.2f C)' % (0.01 * (first['AB'] - 700)))

@q('B1.2 threshold from false-alarm budget', 5)
def b12():
    fs, ch, budget = 1.0, 50, 1.0                    # 1 Hz, 50 channels, 1 false alarm/day total
    p = budget / (86400 * fs * ch)                   # per-sample per-channel false-alarm prob
    k1 = stats.norm.isf(p / 2)                       # two-sided Gaussian
    p3 = p ** (1 / 3); k3 = stats.norm.isf(p3 / 2)   # 3 consecutive exceedances (independence assumed)
    print(f'p={p:.3g}  k(single)={k1:.2f} sigma  k(3-in-a-row)={k3:.2f} sigma')
    close(k1, 5.18, 0.02); close(k3, 2.74, 0.02)
    # check by simulation for k3 (white noise, 1 channel, 50 days)
    z = rng.normal(size=86400 * 50); e = np.abs(z) > k3
    runs = e[2:] & e[1:-1] & e[:-2]; starts = runs & ~np.r_[False, runs[:-1]]
    print('simulated 3-in-a-row alarms in 50 channel-days:', int(starts.sum()), '(budget: 1 per 50 channel-days)')

@q('B1.3 point vs event metrics trap', 6)
def b13():
    n = 1000; y = np.zeros(n, bool); ev = [(100, 149), (500, 509), (800, 800)]
    for s, e in ev: y[s:e + 1] = True
    pred = np.zeros(n, bool); pred[100:150] = True; pred[[20, 250, 260, 600, 900]] = True
    m = tk.metrics(y, pred); em = tk.event_metrics(ev, pred)
    print({k: round(v, 3) for k, v in m.items() if k in ('precision', 'recall', 'f1', 'FPR')}, em)
    close(m['recall'], 50 / 61, 1e-9); assert em['caught'] == 1 and em['false_alarm_events'] == 5
    # point-adjust (common in papers) would mark the whole long event TP -> inflates scores
    print('lesson: point recall 0.82 but only 1/3 events caught; report event recall + false alarms/day')

@q('B1.4 FDIR 2-of-3 vote + persistence + isolation', 12)
def b14():
    def fdir(I, limit=1.5, persist=3, dis=0.2, dis_n=5):
        """I: (n,3) current from 3 redundant sensors. Returns list of (t, action)."""
        failed = set(); cnt_ool = 0; cnt_dis = np.zeros(3, int); log = []
        for t, row in enumerate(I):
            ok = [i for i in range(3) if i not in failed]
            med = np.median(row[ok])
            for i in ok:                                     # isolation: sensor disagrees with median
                cnt_dis[i] = cnt_dis[i] + 1 if abs(row[i] - med) > dis else 0
                if cnt_dis[i] >= dis_n and len(ok) == 3: failed.add(i); log.append((t, f'ISOLATE sensor {i}'))
            ok = [i for i in range(3) if i not in failed]
            votes = sum(row[i] > limit for i in ok); need = 2 if len(ok) == 3 else len(ok)
            cnt_ool = cnt_ool + 1 if votes >= need else 0
            if cnt_ool == persist: log.append((t, 'RECOVER: trip LCL + power-cycle unit'))
        return log
    n = 120; I = 1.2 + rng.normal(0, .02, (n, 3))
    I[30:, 2] += 0.6                  # sensor 2 offset fault (would vote OOL alone)
    I[80:84, :] += 0.5                # real over-current on all sensors, 4 samples
    I[50, 0] += 1.0                   # one-sample glitch on sensor 0 (must not trigger)
    log = fdir(I); print(log)
    assert log[0] == (34, 'ISOLATE sensor 2') and log[1][1].startswith('RECOVER') and log[1][0] == 82 and len(log) == 2

@q('B1.5 small mean shift: z vs CUSUM vs EWMA', 6)
def b15():
    n = 600; x = 1.20 + rng.normal(0, .05, n); x[300:] += 0.05        # 1-sigma step at t=300
    z, _ = tk.zscore_flags(x, 3); cs, *_ = tk.cusum((x - 1.20) / .05, target=0, k=0.5, h=5)
    ew, _ = tk.ewma_flags(x, lam=0.1, L=3, n_train=250)
    for nm, f in (('z>3', z), ('CUSUM', cs), ('EWMA', ew)):
        pre = int(f[:300].sum()); post = np.where(f[300:])[0]
        print(f'{nm:6s} false alarms before step {pre:3d}  first alarm after step +{post[0] if len(post) else None}')
    assert np.where(cs[300:])[0][0] < 60

@q('B1.6 SEP burst vs instrument fault (rule table)', 4)
def b16():
    # Synthetic: count rates in 3 layers + HK current; case A = SEP (all layers up, coincidences up, HK flat)
    # case B = noisy strip (one layer up, coincidences flat, current up slightly)
    def classify(r_layers, coinc_ratio, dI):
        up = sum(r > 3 for r in r_layers)                    # rate / background
        if up >= 2 and coinc_ratio > 2 and abs(dI) < 0.05: return 'SCIENCE (SEP/GCR change): keep, alert scientists'
        if up == 1 and coinc_ratio < 1.5: return 'INSTRUMENT (noisy channel): mask strip, raise threshold, alert ops'
        if abs(dI) > 0.1: return 'POWER/HK fault: FDIR path'
        return 'UNSURE: human review'
    a = classify([8, 7, 6], 6.5, 0.01); b = classify([9, 1.1, 1.0], 1.05, 0.03); print('A:', a, '\nB:', b)
    assert a.startswith('SCIENCE') and b.startswith('INSTRUMENT')

# ============================ T2 PLOT FROM VALUES ============================
MESSY = """time,temp_C,bus_V
2027-03-01 10:00:00,21.3,28.01
2027-03-01 10:00:01,21.4,28.02
2027-03-01 10:00:02,21.4,28.02
2027-03-01 10:00:03,---,28.00
2027-03-01 10:00:04,21.6,NaN
2027-03-01 10:00:05,21.7,27.99
2027-03-01 10:00:12,22.9,27.95
2027-03-01 10:00:13,23.0,27.94
2027-03-01 10:00:14,48.5,27.96
2027-03-01 10:00:15,23.2,27.93"""

@q('B2.1 messy values: bad tokens, gaps, spike, plot with breaks', 8)
def b21():
    df = tk.parse_values(MESSY)
    print(df.dtypes.to_dict())
    assert np.issubdtype(df['temp_C'].dtype, np.number), 'parse_values must coerce --- to NaN'
    gaps = tk.find_gaps(df, max_gap='2s'); print('gaps:', gaps)
    assert len(gaps) == 1 and gaps[0][2] == 7.0
    r = tk.resample_fill(df, '1s', max_gap='5s'); print(r.round(2).to_string())
    assert r['temp_C'].isna().sum() == 6          # 10:00:06..11 not invented (gap > 5 s)
    flags = tk.mad_flags(df['temp_C'].dropna(), 3.5)[0]; print('MAD spike at', df['time'][df['temp_C'].notna()][flags].tolist())
    tk.plot_ts(r.reset_index(), limits={'temp_C': (-10, 30)}, save=os.path.join(OUT, 'b21.png'))

@q('B2.2 dual axis + eclipse shading', 6)
def b22():
    t = np.arange(0, 7200, 10); ecl = [(2000, 4100)]
    T = 15 + 10 * np.exp(-np.maximum(t - 2000, 0) / 1500) * (t > 2000) - 10 * (1 - np.exp(-np.maximum(t - 2000, 0) / 1500)) * (t < 4100)
    P = np.where((t >= 2000) & (t <= 4100), 0.0, 12.0)
    fig = tk.plot_dual(t, T, P, 'temp [C]', 'solar power [W]', shade=ecl, save=os.path.join(OUT, 'b22.png'))
    assert fig is not None

@q('B2.3 spectrum: log-y histogram + calibrated energy axis', 6)
def b23():
    adc = tk.make_alpha_spectrum(20000)
    g, o = 0.0025, 0.02
    fig, ax = plt.subplots(figsize=(8, 4)); ax.hist(adc, bins=300, histtype='step'); ax.set_yscale('log')
    ax.set_xlabel('ADC'); ax.set_ylabel('counts / bin')
    sec = ax.secondary_xaxis('top', functions=(lambda a: g * a + o, lambda e: (e - o) / g)); sec.set_xlabel('energy [MeV]')
    fig.savefig(os.path.join(OUT, 'b23.png'), dpi=110); print('ok, top axis = E = g*ADC + o')

@q('B2.4 heater-to-temperature lag + time constant', 8)
def b24():
    t = np.arange(0, 3000.0); P = ((t // 600) % 2 == 1) * 5.0        # heater 5 W square wave, 600 s on/off
    T = np.zeros_like(t); tau = 90.0; T[0] = 20
    for i in range(1, len(t)): T[i] = T[i - 1] + (20 + 2 * P[i - 1] - T[i - 1]) / tau
    T += rng.normal(0, .05, len(t))
    lag = tk.xcorr_lag(P, T, max_lag=400); print('xcorr lag (s):', lag)
    m = (t >= 600) & (t < 1200); tt = t[m] - 600
    f = lambda x, T0, dT, ta: T0 + dT * (1 - np.exp(-x / ta)); p, _ = curve_fit(f, tt, T[m], p0=[20, 10, 50])
    print(f'step fit: dT={p[1]:.2f} C  tau={p[2]:.1f} s (true 90)  gain={p[1]/5:.2f} C/W')
    close(p[2], 90, 6); assert 60 < lag < 120   # square wave P=1200 s: phase lag atan(w tau)/w = 84 s

@q('B2.5 raw counts -> engineering units (poly calib) + plot', 5)
def b25():
    raw_hex = '0A3C 0A41 0A47 0A50 0A62 0A61 0A5F 0A58'
    x = np.array([int(h, 16) for h in raw_hex.split()], float)
    a0, a1, a2 = -60.0, 0.03, 1.0e-6                 # given: T = a0 + a1 x + a2 x^2
    T = a0 + a1 * x + a2 * x ** 2; print(dict(zip(raw_hex.split(), T.round(3))))
    close(T[0], -60 + 0.03 * 2620 + 2620 ** 2 * 1e-6, 1e-9)

@q('B2.6 critique a bad plot (short answer)', 3)
def b26():
    print('missing units; no time zone/UTC; limits not drawn; line drawn across data gap; '
          'y-axis auto-zoom exaggerates 0.02 V noise; anomalies not marked; no legend/source; rainbow colours')

# ============================ T3 GROUND PIPELINE ============================
@q('B3.1 two ground stations: dedupe + order across seq wrap', 10)
def b31():
    pkts = [pk.build_packet(0x101, s % 16384, struct.pack('>IhHH', 1000 + i, 2300, 28000, 50))
            for i, s in enumerate(range(16380, 16390))]
    stA = pkts[:6] + pkts[7:]          # station A lost index 6
    stB = pkts[4:9]                     # station B overlaps
    merged = b''.join(stA + stB)
    out = pk.decode_hex(merged.hex()); dups = sum(o.get('dup', False) for o in out)
    print([(o['seq_count'], o['gap'], 'dup' if o.get('dup') else ('late' if o.get('late') else '')) for o in out])
    assert dups == 4 and all(o['gap'] < 100 for o in out), 'dup must not look like a 16383-packet gap'
    uniq = pk.dedupe_order(out); print('unique seq in order:', [u['seq_count'] for u in uniq])
    assert len(uniq) == 10 and [u['seq_count'] for u in uniq][:5] == [16380, 16381, 16382, 16383, 0]

@q('B3.2 sequence counter wrap: lost / duplicate / out-of-order', 5)
def b32():
    seq = [16380, 16381, 16383, 0, 1, 1, 3, 2]
    r = pk.seq_check(seq); print(r)
    assert r['lost'] == [16382] and r['dup'] == [1] and r['out_of_order'] == [2]

@q('B3.3 segmented packets -> reassemble', 8)
def b33():
    big = bytes(range(256)) * 3                   # 768-byte science frame
    segs = [big[i:i + 300] for i in range(0, len(big), 300)]
    raw = []
    for j, s in enumerate(segs):
        fl = 1 if j == 0 else (2 if j == len(segs) - 1 else 0)
        p = bytearray(pk.build_packet(0x102, 10 + j, s)); p[2] = (p[2] & 0x3F) | (fl << 6); raw.append(bytes(p))
    out = pk.reassemble(b''.join(raw)); print([(o['apid'], o['seqs'], len(o['data']), o['complete']) for o in out])
    assert out[0]['data'] == big and out[0]['complete']
    out2 = pk.reassemble(raw[0] + raw[2]); print('missing middle ->', [(o['seqs'], o['complete']) for o in out2])
    assert not out2[0]['complete']

@q('B3.4 onboard time -> UTC correlation, drift ppm', 6)
def b34():
    obt = np.array([1000, 21000, 41000, 61000, 81000], float)            # OBT seconds at TC packets
    utc = np.array([0.000, 20000.150, 40000.302, 60000.449, 80000.601])   # UTC seconds since epoch
    a, b = np.polyfit(obt, utc, 1); ppm = (a - 1) * 1e6; res = utc - (a * obt + b)
    print(f'UTC = {a:.9f} * OBT + {b:.3f}  -> clock drift {ppm:.2f} ppm, max residual {abs(res).max()*1e3:.1f} ms')
    print('event at OBT 50000 ->', round(a * 50000 + b, 3), 's UTC')
    close(ppm, 7.5, 0.2)

@q('B3.5 idempotent ingest (replay safe) in SQL', 6)
def b35():
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE l0(apid INT, seq INT, obt INT, raw BLOB, station TEXT, PRIMARY KEY(apid, obt, seq))')
    rows = [(0x101, i % 16384, 1000 + i, b'x', 'A') for i in range(16380, 16390)]
    for _ in range(3):   # replay 3 times (crash recovery, second station)
        db.executemany('INSERT INTO l0 VALUES (?,?,?,?,?) ON CONFLICT(apid, obt, seq) DO NOTHING', rows)
    n = db.execute('select count(*) from l0').fetchone()[0]; print('rows after 3 replays:', n); assert n == 10
    print('key = (apid, obt, seq): seq alone wraps every 16384 packets')

@q('B3.6 decode throughput 100k packets (slow-path check)', 5)
def b36():
    pk_ = [pk.build_packet(0x101, i % 16384, struct.pack('>IhHH', i, 2300, 28000, 50)) for i in range(100000)]
    blob = b''.join(pk_)
    t0 = _t.perf_counter(); out = pk.decode_hex(blob.hex()); t1 = _t.perf_counter()
    print(f'decode_hex: {len(out)} pkts in {t1-t0:.2f} s')
    t0 = _t.perf_counter(); arr = pk.decode_fixed_np(blob, '>IhHH'); t2 = _t.perf_counter()
    print(f'decode_fixed_np: {len(arr)} pkts in {t2-t0:.3f} s, crc_bad={int((~arr["crc_ok"]).sum())}')
    assert len(out) == 100000 and len(arr) == 100000 and arr['crc_ok'].all()

if __name__ == '__main__':
    for f in [b11, b12, b13, b14, b15, b16, b21, b22, b23, b24, b25, b26, b31, b32, b33, b34, b35, b36]: f()
    report('b1')
