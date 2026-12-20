"""R73 database cycle 8 (harder): operator logbook full-text search, write skew on mode bookings, EAV vs wide HK."""
from _drill import *
import sqlite3, time, threading, os, tempfile, numpy as np
from sql_kit import FTS_DDL, FTS_SEARCH_SQL, SCHED_DDL, book_mode

rng = np.random.default_rng(73)

@drill('R73.1', 'search 200k operator log entries: LIKE vs FTS5 (porter stemming, bm25 rank)')
def r1():
    db = sqlite3.connect(':memory:'); db.executescript(FTS_DDL)
    words = 'heater cycle nominal pass downlink gain shift strip noisy reboot reset voltage ramp calibration eclipse'.split()
    rows = [(f'2027-01-{1 + i % 28:02d}', 'op', ' '.join(rng.choice(words, 8))) for i in range(200000)]
    rows[123456] = ('2027-01-15', 'op', 'HV ramping stopped at 80 V, strip L3S7 noisy after reboot')
    db.executemany('INSERT INTO logbook(t, author, body) VALUES (?,?,?)', rows)
    t0 = time.perf_counter(); n_like = db.execute("SELECT COUNT(*) FROM logbook WHERE body LIKE '%ramping%' AND body LIKE '%stopped%'").fetchone()[0]; t_like = time.perf_counter() - t0
    t0 = time.perf_counter(); hit = db.execute(FTS_SEARCH_SQL, {'q': 'ramp AND stop', 'k': 3}).fetchall(); t_fts = time.perf_counter() - t0
    miss = db.execute("SELECT COUNT(*) FROM logbook WHERE body LIKE '%ramp stop%'").fetchone()[0]
    print(f'LIKE both words {n_like} rows in {t_like*1e3:.0f} ms; FTS "ramp AND stop" (stems ramping/stopped) {hit} in {t_fts*1e3:.2f} ms; '
          f'naive phrase LIKE finds {miss}')
    assert hit and hit[0][0] == 123457 and t_fts < t_like / 10
    return t_like, t_fts

@drill('R73.2', 'two operators book overlapping CAL mode at the same moment: write skew')
def r2():
    res = {}
    for imm in (None, False, True):
        p = os.path.join(tempfile.mkdtemp(), 's.db'); d = sqlite3.connect(p); d.execute(SCHED_DDL); d.commit(); d.close()
        out = {}
        ths = [threading.Thread(target=lambda w=w, a=a: out.__setitem__(w, book_mode(p, w, 'CAL', a, a + 3600, immediate=imm)))
               for w, a in (('A', 1000), ('B', 2000))]
        [t.start() for t in ths]; [t.join() for t in ths]
        d = sqlite3.connect(p); n = d.execute('SELECT COUNT(*) FROM sched').fetchone()[0]
        res[imm] = (out, n); print(f'{ {None: "no transaction ", False: "BEGIN DEFERRED ", True: "BEGIN IMMEDIATE"}[imm]}: results {out}, rows {n}')
    assert res[None][1] == 2 and res[False][1] == 1 and res[True][1] == 1
    return res

@drill('R73.3', '300 HK channels, each at its own cadence: long (EAV) vs wide table')
def r3():
    n_t = 3600; ch = 300
    cad = rng.choice([1, 8, 32, 64], ch)
    long_rows = [(int(t), c, float(rng.normal())) for c in range(ch) for t in range(0, n_t, int(cad[c]))]
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE hk_long(t INT, ch INT, v REAL, PRIMARY KEY(ch, t)) WITHOUT ROWID')
    db.executemany('INSERT INTO hk_long VALUES (?,?,?)', long_rows)
    cols = ', '.join(f'c{c} REAL' for c in range(ch))
    db.execute(f'CREATE TABLE hk_wide(t INT PRIMARY KEY, {cols})')
    W = np.full((n_t, ch), np.nan)
    for t, c, v in long_rows: W[t, c] = v
    db.executemany(f'INSERT INTO hk_wide VALUES ({",".join(["?"] * (ch + 1))})',
                   [(t, *[None if np.isnan(x) else x for x in W[t]]) for t in range(n_t)])
    fill = np.isfinite(W).mean()
    q1 = lambda: db.execute('SELECT AVG(v) FROM hk_long WHERE ch=42 AND t BETWEEN 1000 AND 2000').fetchone()
    q2 = lambda: db.execute('SELECT AVG(c42) FROM hk_wide WHERE t BETWEEN 1000 AND 2000').fetchone()
    tm = lambda f: (lambda t0: ([f() for _ in range(50)], (time.perf_counter() - t0) / 50 * 1e3)[1])(time.perf_counter())
    print(f'wide table fill {fill*100:.0f} % (rest NULL); long rows {len(long_rows)}; one-channel query long {tm(q1):.3f} ms vs wide {tm(q2):.3f} ms; '
          f'add channel: long = 0 DDL, wide = ALTER TABLE; SQLite column limit 2000 (default)')
    assert fill < 0.5
    return fill
