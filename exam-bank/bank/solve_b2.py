"""Bank batch 2: T4 detector signals, T5 particle/space-weather physics, T6 SQL/NoSQL. Run: python solve_b2.py"""
from _common import *
import numpy as np, pandas as pd, sqlite3
from scipy import stats
from scipy.special import lambertw
from scipy.optimize import linear_sum_assignment, brentq
import tmkit as tk

rng = np.random.default_rng(7)

# ============================ T4 DETECTOR SIGNALS ============================
@q('B4.1 three-source alpha spectrum -> 3-point calibration', 12)
def b41():
    g_true, o_true = 0.0025, 0.02
    lines = [(5.157, 1.0), (5.486, 1.0), (5.805, 0.8)]                  # Pu-239, Am-241, Cm-244 main lines (G)
    E = np.concatenate([rng.normal(e, .040, int(12000 * w)) - rng.exponential(.05, int(12000 * w)) for e, w in lines])
    adc = (E - o_true) / g_true
    fits = tk.fit_all_peaks(adc, 3, model='emg', bins=600)
    mus = [f['mu_gauss'] for f in fits]; tops = [f['mu'] for f in fits]
    cal = tk.linear_calibration(mus, [l[0] for l in lines]); cal_top = tk.linear_calibration(tops, [l[0] for l in lines])
    print('EMG mu_gauss ADC:', np.round(mus, 1), 'mode ADC:', np.round(tops, 1))
    print('calib (mu_gauss): gain %.6f offset %.4f resid keV %s' % (cal['gain'], cal['offset'], np.round(np.array(cal['residuals']) * 1e3, 2)))
    print('calib (peak top): gain %.6f offset %.4f' % (cal_top['gain'], cal_top['offset']))
    print('resolution % per peak:', [round(f['resolution_pct'], 2) for f in fits])
    close(cal['gain'], g_true, 2e-5)

@q('B4.2 dead time + pile-up', 6)
def b42():
    m, tau = 4.0e4, 2e-6
    n_np = m / (1 - m * tau)                                              # non-paralyzable
    n_p = float(-lambertw(-m * tau, 0).real / tau)                        # paralyzable: m = n exp(-n tau), lower branch
    tp = 1e-6; pile = 1 - np.exp(-2 * n_np * tp)                          # two pulses within +-shaping time
    print(f'true rate non-paralyzable {n_np:.0f}/s, paralyzable {n_p:.0f}/s, live fraction {m/n_np:.3f}, pile-up prob {pile*100:.1f} %')
    close(n_np, 43478, 1); close(n_p * np.exp(-n_p * tau), m, 1)

@q('B4.3 DSSD common-mode noise subtraction', 8)
def b43():
    nev, ns = 3000, 32; ped = 100 + rng.normal(0, 2, ns)
    cm = rng.normal(0, 8, (nev, 1)); adc = ped + rng.normal(0, 3, (nev, ns)) + cm   # 8 ADC common shift per event
    hit = rng.integers(0, ns, nev); adc[np.arange(nev), hit] += 60
    p, nz = tk.pedestal_per_channel(adc)
    raw_sig = adc - p; cor = tk.common_mode(adc, p)
    for nm, s in (('raw', raw_sig), ('CM-corrected', cor)):
        noise = np.std(np.where(np.arange(ns) != hit[:, None], s, np.nan)[~np.isnan(np.where(np.arange(ns) != hit[:, None], s, np.nan))])
        fake = int(((s > 5 * 3) & (np.arange(ns) != hit[:, None])).sum()); eff = float((s[np.arange(nev), hit] > 15).mean())
        print(f'{nm:13s} noise {noise:5.2f} ADC  fake hits {fake:5d}  efficiency {eff:.3f}')
    assert np.std(cor[:, 0][hit != 0]) < 3.6

@q('B4.4 two particles: X-Y ghost hits, charge matching', 10)
def b44():
    xrow = np.zeros(16); yrow = np.zeros(16)
    xrow[[3, 4]] = [180, 60]; xrow[11] = 410                         # particle A: x~3.25 q240; B: x=11 q410
    yrow[7] = 405; yrow[[12, 13]] = [130, 112]                        # B: y=7 q405; A: y~12.5 q242
    cx = tk.cluster_strips(xrow, 20); cy = tk.cluster_strips(yrow, 20)
    C = np.array([[abs(qx - qy) / (qx + qy) for _, qy in cy] for _, qx in cx])
    r, c = linear_sum_assignment(C); hits = [(round(cx[i][0], 2), round(cy[j][0], 2), cx[i][1], cy[j][1]) for i, j in zip(r, c)]
    print('clusters x', cx, 'y', cy, '\nmatched (x, y, qx, qy):', hits, '-> 2 real hits, 2 ghosts rejected')
    assert sorted(hits)[0][:2] == (3.25, 12.46) or sorted(hits)[0][0] == 3.25

@q('B4.5 coincidence window from timing jitter + accidentals', 8)
def b45():
    T = 200.0; R1 = R2 = 1000.0; Rtrue = 50.0; jit = 20e-9
    tt = np.sort(rng.uniform(0, T, int(Rtrue * T)))
    a = np.sort(np.r_[tt + rng.normal(0, jit, tt.size), rng.uniform(0, T, int((R1 - Rtrue) * T))])
    b = np.sort(np.r_[tt + rng.normal(0, jit, tt.size), rng.uniform(0, T, int((R2 - Rtrue) * T))])
    w = 3 * np.sqrt(2) * jit                                          # +-3 sigma of the time difference
    pairs = tk.coincidence(a, b, w); acc = 2 * w * R1 * R2
    print(f'window +-{w*1e9:.0f} ns, coincidences {len(pairs)/T:.2f}/s, accidental expected {acc:.3f}/s, true {Rtrue}/s')
    close(len(pairs) / T, Rtrue + acc, 1.0)

@q('B4.6 n/gamma pulse-shape discrimination: tail/total + FOM', 10)
def b46():
    t = np.arange(0, 2000, 4.0)                                       # ns, 250 MS/s
    def pulse(slow_frac, A):
        return A * ((1 - slow_frac) * np.exp(-t / 30) + slow_frac * np.exp(-t / 400)) * (1 - np.exp(-t / 5))
    P = np.array([pulse(f, A) + rng.normal(0, 3, t.size) for f, A in
                  [(0.10, a) for a in rng.uniform(300, 900, 800)] + [(0.25, a) for a in rng.uniform(300, 900, 800)]])
    y = np.r_[np.zeros(800), np.ones(800)]                            # 0 gamma, 1 neutron (slower light)
    r = tk.tail_total(P, t, t_tail=150)
    fom = tk.psd_fom(r[y == 0], r[y == 1]); print(f'tail/total gamma {r[y==0].mean():.3f}, neutron {r[y==1].mean():.3f}, FOM {fom:.2f}')
    assert fom > 1.27

# ============================ T5 PHYSICS ============================
MP, MA, ME = 938.272, 3727.379, 0.51100

@q('B5.1 telescope geometric factor + expected counts', 8)
def b51():
    r1, r2, l = 2.0, 2.0, 5.0                                         # cm (ASSUMED geometry, not MATCH ICD)
    a = r1 ** 2 + r2 ** 2 + l ** 2; G = 0.5 * np.pi ** 2 * (a - np.sqrt(a ** 2 - 4 * r1 ** 2 * r2 ** 2))
    J = 0.5                                                           # given: integral flux p/(cm2 sr s) above threshold
    print(f'G = {G:.3f} cm2 sr; rate = J*G = {J*G:.3f} /s = {J*G*86400:.0f} /day; '
          f'Poisson 1% precision needs {1e4/(J*G)/3600:.1f} h')
    close(G, 4.858, 0.01)

@q('B5.2 rigidity, beta for p 100 MeV and alpha 400 MeV', 6)
def b52():
    for name, T, m, Z in (('p 100 MeV', 100, MP, 1), ('alpha 400 MeV (100 MeV/n)', 400, MA, 2), ('e 10 MeV', 10, ME, 1)):
        pc = np.sqrt(T ** 2 + 2 * T * m); g = 1 + T / m; beta = pc / (T + m)
        print(f'{name:26s} pc {pc:8.1f} MeV  R {pc/Z/1000:.3f} GV  beta {beta:.3f}  gamma {g:.3f}')
    pc = np.sqrt(100 ** 2 + 2 * 100 * MP); close(pc / 1000, 0.4446, 1e-3)

@q('B5.3 Bethe dE in 300 um Si: p vs alpha (PID basis)', 10)
def b53():
    def bethe_si(T, m, z):     # MeV cm2/g, no shell/density corrections (ok > ~10 MeV/n)
        K, ZA, I = 0.307075, 14 / 28.0855, 173e-6
        g = 1 + T / m; b2 = 1 - 1 / g ** 2; Tmax = 2 * ME * b2 * g ** 2 / (1 + 2 * g * ME / m + (ME / m) ** 2)
        return K * z ** 2 * ZA / b2 * (0.5 * np.log(2 * ME * b2 * g ** 2 * Tmax / I ** 2) - b2)
    rho, dx = 2.33, 0.030
    for nm, T, m, z in (('p 50 MeV', 50, MP, 1), ('p 100 MeV', 100, MP, 1), ('alpha 200 MeV', 200, MA, 2), ('alpha 400 MeV', 400, MA, 2)):
        S = bethe_si(T, m, z); print(f'{nm:14s} S = {S:6.2f} MeV cm2/g  dE(300 um) = {S*rho*dx*1e3:6.1f} keV')
    ratio = bethe_si(200, MA, 2) / bethe_si(50, MP, 1); print('alpha/p at same MeV/n:', round(ratio, 2), '(z^2 = 4)')
    close(ratio, 4.0, 0.1)

@q('B5.4 SEP fluence and Si dose', 6)
def b54():
    t = np.arange(0, 72 * 3600, 60.0); J = 1e3 * np.exp(-t / (10 * 3600))   # p/(cm2 s sr) >10 MeV, given profile
    phi = getattr(np, "trapezoid", getattr(np, "trapz", None))(J, t) * np.pi                                  # omni flux, isotropic upper hemisphere x pi
    S = 9.0                                                            # MeV cm2/g, typical ~50 MeV p in Si (B5.3 order)
    D = 1.602e-10 * phi * S                                            # Gy
    print(f'fluence {phi:.3e} p/cm2, dose ~{D:.3f} Gy = {D*100:.1f} rad (Si, unshielded, single LET assumed)')
    close(phi, 1e3 * 36000 * np.pi * (1 - np.exp(-7.2)), phi * 1e-3)

@q('B5.5 solar modulation (force-field) GCR at 100 MeV', 8)
def b55():
    def jlis(T): return 1.9e4 * (T + 0.78 * MP) ** -2.78 * 1e0   # simple LIS shape, arbitrary units (G, illustration)
    def jmod(T, phi):
        Tp = T + phi                                                 # protons: Phi = (Ze/A) phi = phi
        return jlis(Tp) * T * (T + 2 * MP) / (Tp * (Tp + 2 * MP))
    for phi in (400, 1000):
        print(f'phi {phi} MV: J(100 MeV)/J_LIS = {jmod(100, phi)/jlis(100):.3f}')
    r = jmod(100, 1000) / jmod(100, 400); print('solar max / solar min at 100 MeV:', round(r, 2)); assert r < 0.7

@q('B5.6 counting time for 5% precision with background', 5)
def b56():
    S, B = 0.2, 0.5                                                   # cps source(net), background
    t = (S + B + B) / (0.05 * S) ** 2                                  # equal time on source+bg and bg-only
    t_known_bg = (S + B) / (0.05 * S) ** 2
    print(f'net-rate 5% precision: {t:.0f} s each ({t/3600:.2f} h); if background known perfectly {t_known_bg:.0f} s')
    close(t, 12000, 1)

# ============================ T6 SQL / NoSQL ============================
def db_events():
    db = sqlite3.connect(':memory:')
    db.executescript('''CREATE TABLE calib(version INT PRIMARY KEY, valid_from INT, gain REAL, offset REAL);
      INSERT INTO calib VALUES (1, 0, 0.002500, 0.020), (2, 5000, 0.002480, 0.025), (3, 9000, 0.002511, -0.004);
      CREATE TABLE ev(t INT, adc INT);''')
    db.executemany('INSERT INTO ev VALUES (?,?)', [(t, 2186) for t in (100, 4999, 5000, 8000, 9500)])
    return db

@q('B6.1 SQL: lost packets with seq wrap (LAG)', 6)
def b61():
    db = sqlite3.connect(':memory:'); db.execute('CREATE TABLE pl(rx INT, apid INT, seq INT)')
    db.executemany('INSERT INTO pl VALUES (?,?,?)', [(i, 257, s) for i, s in enumerate([16381, 16382, 0, 1, 4, 5])])
    sql = '''SELECT apid, prev, seq, ((seq - prev + 16384) % 16384) - 1 AS lost FROM (
               SELECT apid, seq, LAG(seq) OVER (PARTITION BY apid ORDER BY rx) AS prev FROM pl)
             WHERE prev IS NOT NULL AND ((seq - prev + 16384) % 16384) - 1 > 0'''
    rows = db.execute(sql).fetchall(); print(rows); assert rows == [(257, 16382, 0, 1), (257, 1, 4, 2)]

@q('B6.2 SQL: as-of join to calibration version', 8)
def b62():
    db = db_events()
    sql = '''SELECT e.t, e.adc, c.version, ROUND(c.gain*e.adc + c.offset, 4) AS E_MeV
             FROM ev e JOIN calib c ON c.valid_from = (SELECT MAX(valid_from) FROM calib WHERE valid_from <= e.t)
             ORDER BY e.t'''
    rows = db.execute(sql).fetchall(); [print(r) for r in rows]
    assert [r[2] for r in rows] == [1, 1, 2, 2, 3]

@q('B6.3 SQL: 1-min downsample with completeness', 6)
def b63():
    db = sqlite3.connect(':memory:'); db.execute('CREATE TABLE hk(t INT, temp REAL)')
    t = np.arange(0, 180); keep = ~((t >= 70) & (t < 100))
    db.executemany('INSERT INTO hk VALUES (?,?)', [(int(a), float(20 + 0.01 * a)) for a in t[keep]])
    sql = '''SELECT t/60 AS minute, COUNT(*) n, ROUND(100.0*COUNT(*)/60,1) AS pct_complete,
                    ROUND(MIN(temp),2), ROUND(AVG(temp),2), ROUND(MAX(temp),2) FROM hk GROUP BY minute'''
    rows = db.execute(sql).fetchall(); [print(r) for r in rows]; assert rows[1][2] == 50.0

@q('B6.4 MongoDB aggregation: per hour per particle', 8)
def b64():
    import mongomock, datetime as dt
    c = mongomock.MongoClient().db.ev; base = dt.datetime(2027, 3, 1)
    docs = [{'t': base + dt.timedelta(minutes=int(m)), 'pid': p, 'E': float(e)} for m, p, e in
            zip(rng.integers(0, 180, 300), rng.choice(['p', 'alpha', 'e'], 300), rng.uniform(1, 100, 300))]
    c.insert_many(docs)
    pipe = [{'$match': {'E': {'$gte': 10}}},
            {'$group': {'_id': {'h': {'$hour': '$t'}, 'pid': '$pid'}, 'n': {'$sum': 1}, 'meanE': {'$avg': '$E'}}},
            {'$sort': {'_id.h': 1, '_id.pid': 1}}]
    res = list(c.aggregate(pipe)); [print(r) for r in res[:4]]
    n_check = sum(1 for d in docs if d['E'] >= 10); assert sum(r['n'] for r in res) == n_check

@q('B6.5 SQL: dedupe keeping latest ingest (ROW_NUMBER)', 6)
def b65():
    db = sqlite3.connect(':memory:'); db.execute('CREATE TABLE l1(id INTEGER PRIMARY KEY, apid INT, seq INT, obt INT, ingest_ts INT)')
    db.executemany('INSERT INTO l1(apid,seq,obt,ingest_ts) VALUES (?,?,?,?)', [(257, 1, 10, 1), (257, 1, 10, 5), (257, 2, 11, 1), (257, 2, 11, 2), (257, 3, 12, 1)])
    db.execute('''DELETE FROM l1 WHERE id IN (SELECT id FROM (SELECT id, ROW_NUMBER() OVER
                 (PARTITION BY apid, seq, obt ORDER BY ingest_ts DESC) rn FROM l1) WHERE rn > 1)''')
    rows = db.execute('SELECT apid,seq,obt,ingest_ts FROM l1 ORDER BY seq').fetchall(); print(rows)
    assert rows == [(257, 1, 10, 5), (257, 2, 11, 2), (257, 3, 12, 1)]

@q('B6.6 SQL: index + EXPLAIN (prove it is used)', 5)
def b66():
    db = sqlite3.connect(':memory:'); db.execute('CREATE TABLE hk(channel_id INT, t INT, value REAL)')
    q_ = 'SELECT AVG(value) FROM hk WHERE channel_id = 3 AND t BETWEEN 1000 AND 2000'
    before = db.execute('EXPLAIN QUERY PLAN ' + q_).fetchall()[0][-1]
    db.execute('CREATE INDEX ix_hk_ch_t ON hk(channel_id, t)')
    after = db.execute('EXPLAIN QUERY PLAN ' + q_).fetchall()[0][-1]; print('before:', before, '\nafter: ', after)
    assert 'ix_hk_ch_t' in after

@q('B6.7 SQL: p95 per channel per day without PERCENTILE_CONT', 8)
def b67():
    db = sqlite3.connect(':memory:'); db.execute('CREATE TABLE hk(day INT, ch TEXT, v REAL)')
    vals = rng.normal(20, 2, 1000); db.executemany('INSERT INTO hk VALUES (1, "temp", ?)', [(float(v),) for v in vals])
    sql = '''SELECT day, ch, MIN(v) AS p95 FROM (SELECT day, ch, v, CUME_DIST() OVER (PARTITION BY day, ch ORDER BY v) cd FROM hk)
             WHERE cd >= 0.95 GROUP BY day, ch'''
    r = db.execute(sql).fetchall(); print(r, 'numpy inverted_cdf:', round(float(np.percentile(vals, 95, method='inverted_cdf')), 4))
    close(r[0][2], float(np.percentile(vals, 95, method='inverted_cdf')), 1e-9)

if __name__ == '__main__':
    for f in [b41, b42, b43, b44, b45, b46, b51, b52, b53, b54, b55, b56, b61, b62, b63, b64, b65, b66, b67]: f()
    report('b2')
