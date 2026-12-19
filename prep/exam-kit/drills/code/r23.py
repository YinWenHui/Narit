"""Round 23 (stream B): database cycle 3, harder than R12. Quiet trigger ~1 ev/s."""
from _drill import drill, RESULTS
import numpy as np, sqlite3, time, os, tempfile
import sql_kit as sq

TMP = tempfile.mkdtemp()

@drill('R23.1', 'retention: DELETE 90 days vs DROP daily partition (time + file size)')
def r231():
    rng = np.random.default_rng(23); days, per_day = 30, 86400 // 4     # 30 days of 4-s HK (scaled down)
    def build(path, partitioned):
        if os.path.exists(path): os.remove(path)
        con = sqlite3.connect(path)
        for d in range(days):
            tb = f'hk_d{d:03d}' if partitioned else 'hk'
            con.execute(f'CREATE TABLE IF NOT EXISTS {tb}(channel INT, t INT, value REAL)')
            t = d * 86400 + np.arange(per_day) * 4
            con.executemany(f'INSERT INTO {tb} VALUES (?,?,?)', [(int(c), int(x), float(v)) for x, c, v in zip(t, t % 40, rng.normal(size=per_day))])
            if not partitioned and d == 0: con.execute('CREATE INDEX hk_t ON hk(t)')
        con.commit(); return con
    a, b = os.path.join(TMP, 'one.db'), os.path.join(TMP, 'part.db')
    ca = build(a, False); cb = build(b, True); s0 = os.path.getsize(a)
    t0 = time.perf_counter(); ca.execute('DELETE FROM hk WHERE t < ?', (10 * 86400,)); ca.commit(); t_del = time.perf_counter() - t0
    s_del = os.path.getsize(a)
    t0 = time.perf_counter()
    for d in range(10): cb.execute(f'DROP TABLE hk_d{d:03d}')
    cb.commit(); t_drop = time.perf_counter() - t0
    t0 = time.perf_counter(); ca.execute('VACUUM'); t_vac = time.perf_counter() - t0
    print(f'{days*per_day:,} rows: DELETE 10 days {t_del*1e3:.0f} ms, file {s0/1e6:.1f}->{s_del/1e6:.1f} MB (space NOT returned) '
          f'+ VACUUM {t_vac*1e3:.0f} ms -> {os.path.getsize(a)/1e6:.1f} MB | DROP 10 partitions {t_drop*1e3:.1f} ms (x{t_del/t_drop:.0f})')
    assert t_drop < t_del and s_del >= s0 * 0.95

@drill('R23.2', 'resolution router + stitched rollup/raw query == raw truth')
def r232():
    for span in (600, 86400, 30 * 86400, 365 * 86400): print(f'span {span:>9} s ->', sq.pick_resolution(span))
    con = sqlite3.connect(':memory:'); con.execute('CREATE TABLE hk(channel TEXT, t INT, value REAL)'); con.executescript(sq.ROLLUP_DDL)
    rng = np.random.default_rng(232); T = 3 * 3600
    con.executemany('INSERT INTO hk VALUES (?,?,?)', [('temp', t, 20 + np.sin(t / 900) + .1 * rng.normal()) for t in range(T)])
    cut = T - 7 * 60 - 25                                                 # refresh job ran up to here (minute-aligned below)
    cut -= cut % 60
    con.execute(sq.ROLLUP_REFRESH_SQL, dict(t0=0, t1=cut))
    st = con.execute(sq.STITCH_SQL, dict(ch='temp', t0=0, t1=T, cut=cut)).fetchall()
    truth = con.execute('SELECT (t/60)*60, AVG(value), MIN(value), MAX(value), COUNT(*) FROM hk GROUP BY 1 ORDER BY 1').fetchall()
    err = max(abs(a[1] - b[1]) for a, b in zip(st, truth))
    print(f'stitched {len(st)} minutes ({cut//60} from rollup, {len(st)-cut//60} from raw tail), max |avg diff| {err:.1e}')
    rollup_only = con.execute("SELECT COUNT(*) FROM hk_1min").fetchone()[0]
    print(f'rollup-only would show {rollup_only} minutes -> last {len(truth)-rollup_only} min missing on the live dashboard')
    assert len(st) == len(truth) and err < 1e-9

@drill('R23.3', 'event index choice for science queries (1 ev/s, 2 years = 63 M rows)')
def r233():
    con = sqlite3.connect(os.path.join(TMP, 'ev.db')); rng = np.random.default_rng(233); N = 1_000_000   # ~11.6 days at 1 ev/s
    con.execute('DROP TABLE IF EXISTS ev'); con.execute('CREATE TABLE ev(id INTEGER PRIMARY KEY, t REAL, layer INT, energy REAL, pid INT)')
    t = np.cumsum(rng.exponential(1.0, N)); layer = rng.integers(1, 8, N); e = rng.lognormal(3, 1, N)
    pid = np.where(rng.random(N) < .01, 2, 1)                                # 1 % alpha
    con.executemany('INSERT INTO ev VALUES (NULL,?,?,?,?)', zip(t.tolist(), layer.tolist(), e.tolist(), pid.tolist())); con.commit()
    q = 'SELECT COUNT(*), AVG(energy) FROM ev WHERE layer = 4 AND t BETWEEN ? AND ? AND energy BETWEEN 50 AND 100'
    a = (t[N // 2], t[N // 2] + 86400)
    qa = 'SELECT COUNT(*) FROM ev WHERE pid = 2 AND t BETWEEN ? AND ?'
    res = {}
    for name, ddl in [('none', None), ('(t)', 'CREATE INDEX i1 ON ev(t)'), ('(layer,t)', 'CREATE INDEX i2 ON ev(layer, t)'),
                      ('(layer,t,energy) covering', 'CREATE INDEX i3 ON ev(layer, t, energy)')]:
        if ddl: con.execute(ddl); con.execute('ANALYZE')
        ms, rows = sq.timed(con, q, a); plan = sq.explain(con, q, a)
        res[name] = ms; print(f'{name:28s} {ms*1e3:7.2f} ms rows={rows[0][0]} | {plan}')
    con.execute('CREATE INDEX ia ON ev(t) WHERE pid = 2'); con.execute('ANALYZE')
    ms, rows = sq.timed(con, qa, a); print(f'alpha partial index: {sq.explain(con, qa, a)} {ms*1e3:.2f} ms n={rows[0][0]}')
    print(f"speed-up covering vs none x{res['none']/res['(layer,t,energy) covering']:.0f}, vs (t) x{res['(t)']/res['(layer,t,energy) covering']:.1f}")
    assert res['(layer,t,energy) covering'] < res['(t)'] < res['none']
