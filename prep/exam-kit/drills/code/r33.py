"""Round 33 (stream B): database cycle 4, harder than R23. Quiet trigger ~1 ev/s."""
from _drill import drill, RESULTS
import numpy as np, sqlite3, threading, time, os, tempfile
import sql_kit as sq

TMP = tempfile.mkdtemp()

@drill('R33.1', 'ingest writer vs dashboard readers: rollback journal vs WAL')
def r331():
    for mode in ('DELETE', 'WAL'):
        path = os.path.join(TMP, f'{mode}.db')
        c = sqlite3.connect(path); c.execute(f'PRAGMA journal_mode={mode}'); c.execute('CREATE TABLE hk(t REAL, v REAL)')
        c.executemany('INSERT INTO hk VALUES (?,?)', [(i, 0.0) for i in range(200000)]); c.commit(); c.close()
        stop = time.time() + 2.0; lat, errs = [], [0]
        def writer():
            w = sqlite3.connect(path, timeout=0.05); i = 10**6
            while time.time() < stop:
                w.execute('BEGIN IMMEDIATE'); w.executemany('INSERT INTO hk VALUES (?,?)', [(i + k, 1.0) for k in range(2000)])
                time.sleep(0.02); w.commit(); i += 2000          # long-ish txn (fsync + work)
        def reader():
            r = sqlite3.connect(path, timeout=0.05)
            while time.time() < stop:
                t0 = time.perf_counter()
                try: r.execute('SELECT COUNT(*), MAX(t) FROM hk WHERE t > 150000').fetchone(); lat.append(time.perf_counter() - t0)
                except sqlite3.OperationalError: errs[0] += 1
        th = [threading.Thread(target=writer)] + [threading.Thread(target=reader) for _ in range(3)]
        [x.start() for x in th]; [x.join() for x in th]
        print(f'{mode:6s}: reader queries {len(lat):5d}, "database is locked" {errs[0]:4d}, p95 {np.percentile(lat,95)*1e3:.1f} ms')
    print('-> WAL: readers never block the writer and vice versa (1 writer at a time). PG: MVCC by default.')

@drill('R33.2', 'as-of join events -> latest attitude (1 Hz) with/without index')
def r332():
    con = sqlite3.connect(':memory:'); rng = np.random.default_rng(33)
    con.execute('CREATE TABLE att(t REAL, q0 REAL, q1 REAL, q2 REAL, q3 REAL)'); con.execute('CREATE TABLE ev(id INTEGER PRIMARY KEY, t REAL)')
    ta = np.arange(0, 86400, 1.0); ta = ta[rng.random(len(ta)) > .02]            # 1 Hz attitude, 2 % missing
    con.executemany('INSERT INTO att VALUES (?,1,0,0,0)', [(float(x),) for x in ta])
    te = np.cumsum(rng.exponential(1.0, 86000)); con.executemany('INSERT INTO ev(t) VALUES (?)', [(float(x),) for x in te])
    args = dict(t0=0, t1=600)
    ms0, r0 = sq.timed(con, sq.ASOF_SQL, args, n=1)
    con.execute('CREATE INDEX att_t ON att(t)')
    ms1, r1 = sq.timed(con, sq.ASOF_SQL, dict(t0=0, t1=86400), n=1)
    ages = np.array([r[-1] for r in r1 if r[-1] is not None])
    print(f'no index: {len(r0)} events (10 min) {ms0*1e3:.0f} ms; with index: {len(r1)} events (1 day) {ms1*1e3:.0f} ms; '
          f'attitude age p99 {np.percentile(ages, 99):.2f} s, max {ages.max():.2f} s -> flag age > 2 s')
    print(sq.explain(con, sq.ASOF_SQL, args))
    assert ages.max() < 5 and ms1 / len(r1) < ms0 / len(r0) / 10

@drill('R33.3', 'rolling z-score in SQL window functions == pandas')
def r333():
    import pandas as pd
    con = sqlite3.connect(':memory:'); rng = np.random.default_rng(333); n = 5000
    v = 20 + 0.5 * np.sin(np.arange(n) / 300) + 0.05 * rng.normal(size=n); v[[1200, 3300]] += [1.0, -0.8]
    con.execute('CREATE TABLE hk(channel TEXT, t INT, value REAL)'); con.executemany('INSERT INTO hk VALUES (?,?,?)', [('bgo_T', i, float(x)) for i, x in enumerate(v)])
    ms, rows = sq.timed(con, sq.ROLLING_Z_SQL, dict(k=6), n=1)
    s = pd.Series(v); m = s.shift(1).rolling(60).mean(); sd = s.shift(1).rolling(60).std(ddof=0); z = (s - m) / sd
    pd_idx = list(np.nonzero(np.abs(z.values) > 6)[0])
    print(f'SQL flags at t={[r[1] for r in rows]} ({ms*1e3:.0f} ms), pandas {pd_idx}; z SQL {[round(r[3],1) for r in rows]}')
    assert [r[1] for r in rows] == pd_idx == [1200, 3300]

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
