"""Round 12 (19 Dec): database design cycle 2, hard. Run: python r12.py"""
from _drill import *
import sqlite3, json, time, numpy as np, sql_kit as sk

@drill('R12.1', 'rollups that compose: avg of avgs bug with gaps, n/sum/sumsq rollup, late data refresh')
def r121():
    rng = np.random.default_rng(0); con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE hk(channel TEXT, t INTEGER, value REAL, PRIMARY KEY(channel,t))'); con.executescript(sk.ROLLUP_DDL)
    t = np.arange(0, 3600); keep = ~((t >= 600) & (t < 1500) & (t % 10 != 0))   # link dropout: only 1 in 10 samples for 15 min
    v = 20 + 10 * (t >= 600) * (t < 1500) + rng.normal(0, .5, t.size)          # and that period is warmer
    con.executemany('INSERT INTO hk VALUES(?,?,?)', [('temp', int(a), float(b)) for a, b in zip(t[keep], v[keep])])
    con.execute(sk.ROLLUP_REFRESH_SQL, dict(t0=0, t1=3600))
    true_avg = con.execute("SELECT AVG(value) FROM hk").fetchone()[0]
    avg_of_avg = con.execute('SELECT AVG(s*1.0/n) FROM hk_1min').fetchone()[0]
    good = con.execute(sk.HOURLY_FROM_ROLLUP_SQL).fetchone()
    print(f'true hourly avg {true_avg:.3f} | avg of 1-min avgs {avg_of_avg:.3f} (WRONG with gaps) | sum/n rollup {good[2]:.3f}, sd {good[5]:.3f}')
    assert abs(good[2] - true_avg) < 1e-9 and abs(avg_of_avg - true_avg) > 1
    con.execute("INSERT INTO hk VALUES('temp', 605, 99.0)")                      # late sample arrives
    con.execute(sk.ROLLUP_REFRESH_SQL, dict(t0=600, t1=660))                     # refresh only the lateness window
    assert con.execute("SELECT mx FROM hk_1min WHERE m=600").fetchone()[0] == 99.0; print('late row folded into minute 600: max 99.0')

@drill('R12.2', 'latest-value table with out-of-order writers')
def r122():
    con = sqlite3.connect(':memory:'); con.execute(sk.LATEST_DDL)
    for row in [('bus_V', 100, 28.1), ('bus_V', 102, 27.9), ('bus_V', 101, 30.0), ('bus_V', 102, 27.9)]:   # 101 arrives late
        con.execute(sk.LATEST_UPSERT_SQL, row)
    r = con.execute('SELECT * FROM latest').fetchone(); print('latest after out-of-order writes:', r)
    con2 = sqlite3.connect(':memory:'); con2.execute(sk.LATEST_DDL)
    for row in [('bus_V', 100, 28.1), ('bus_V', 102, 27.9), ('bus_V', 101, 30.0)]: con2.execute('INSERT OR REPLACE INTO latest VALUES(?,?,?)', row)
    print('naive INSERT OR REPLACE gives:', con2.execute('SELECT * FROM latest').fetchone(), '(stale value shown as current)')
    assert r == ('bus_V', 102.0, 27.9)

@drill('R12.3', 'NoSQL bucket documents vs relational rows for detector events')
def r123():
    rng = np.random.default_rng(1); n = 200_000
    ev = [dict(t=float(x), det='MATCH', layer=int(l), x=int(a), y=int(b), adc=int(c)) for x, l, a, b, c in
          zip(np.sort(rng.uniform(0, 3600, n)), rng.integers(0, 4, n), rng.integers(0, 32, n), rng.integers(0, 32, n), rng.normal(2186, 25, n).astype(int))]
    docs = sk.bucket_docs(ev, 60); sizes = [len(json.dumps(d)) for d in docs]
    print(f'{len(docs)} bucket docs, max {max(sizes)/1e3:.0f} kB (MongoDB doc limit 16 MB -> max ~{16e6/(max(sizes)/docs[0]["n"])/60:.0f} ev/s at 60 s buckets)')
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE ev(t REAL, layer INT, x INT, y INT, adc INT)'); con.executemany('INSERT INTO ev VALUES(?,?,?,?,?)', [(e['t'], e['layer'], e['x'], e['y'], e['adc']) for e in ev])
    con.execute('CREATE TABLE doc(id TEXT PRIMARY KEY, t0 INT, n INT, body TEXT)'); con.executemany('INSERT INTO doc VALUES(?,?,?,?)', [(d['_id'], d['t0'], d['n'], json.dumps(d)) for d in docs])
    q_rel = 'SELECT adc/10*10 b, COUNT(*) FROM ev WHERE t BETWEEN 600 AND 1800 AND layer=2 GROUP BY b'
    q_doc = """SELECT json_extract(e.value,'$[4]')/10*10 b, COUNT(*) FROM doc, json_each(doc.body,'$.ev') e
               WHERE doc.t0 >= 600 AND doc.t0 < 1800 AND json_extract(e.value,'$[1]')=2 GROUP BY b"""
    t0 = time.perf_counter(); a = con.execute(q_rel).fetchall(); t1 = time.perf_counter(); b = con.execute(q_doc).fetchall(); t2 = time.perf_counter()
    cnt = con.execute('SELECT COUNT(*) FROM doc').fetchone()[0]
    print(f'histogram layer 2, 600-1800 s: relational {1e3*(t1-t0):.0f} ms, documents+json_each {1e3*(t2-t1):.0f} ms, same result: {a == b}')
    print(f'count per minute: documents = read n field from {cnt} docs (no unpacking); per-event filter needs unpacking -> slower')
    assert a == b and max(sizes) < 16e6
