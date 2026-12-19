"""Round 13 (stream B): back end rotation 2, harder than R3. Run: python r13.py"""
from _drill import drill, RESULTS
import numpy as np, sqlite3, time, os, tempfile
import stream_kit as sk

@drill('R13.1', 'SEP burst x1000: micro-batch writer + backpressure')
def r131():
    path = os.path.join(tempfile.mkdtemp(), 'b.db')
    def mk():
        con = sqlite3.connect(path); con.execute('DROP TABLE IF EXISTS ev')
        con.execute('CREATE TABLE ev(t REAL, layer INT, strip INT, adc INT)'); con.commit(); return con
    rows = [(i * 1e-3, i % 7, i % 16, i % 4096) for i in range(20000)]
    con = mk(); t0 = time.perf_counter()
    for r in rows[:2000]: con.execute('INSERT INTO ev VALUES (?,?,?,?)', r); con.commit()
    per_row = 2000 / (time.perf_counter() - t0)
    con = mk()
    def w(b):
        with con: con.executemany('INSERT INTO ev VALUES (?,?,?,?)', b)
    mb = sk.MicroBatcher(w, 500, 0.2); t0 = time.perf_counter()
    for r in rows: mb.put(r, r[0])
    mb.flush(rows[-1][0]); batched = len(rows) / (time.perf_counter() - t0)
    print(f'commit per row: {per_row:,.0f} rows/s | micro-batch 500: {batched:,.0f} rows/s (x{batched/per_row:.0f}), '
          f'{mb.batches} batches, max wait {mb.max_lat*1e3:.0f} ms (data time)')
    quiet = 7.5; sep = quiet * 1000                                   # ev/s from R11.2
    print(f'SEP {sep:,.0f} ev/s vs per-row capacity {per_row:,.0f}: {"OK" if per_row > sep else "FAILS"}; batched {"OK" if batched > sep else "FAILS"}')
    q = sk.MicroBatcher(lambda b: None, 10**9, 10**9, capacity=1000)
    acc = sum(q.put(i, 0) for i in range(1500)); print('bounded queue: accepted', acc, 'rejected', q.rejected, '-> pause reader (backpressure)')
    assert batched > 5 * per_row and q.rejected == 500

@drill('R13.2', 'reprocess with new calibration while serving: atomic version switch')
def r132():
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE l1(version TEXT, t REAL, energy REAL, PRIMARY KEY(version, t))')
    con.executemany('INSERT INTO l1 VALUES (?,?,?)', [('v1', i, 5.0 + i * 1e-3) for i in range(1000)])
    sk.publish_version(con, 'l1', 'v1')
    for i in range(1000):                                             # v2 backfill in chunks, NOT visible yet
        con.execute('INSERT INTO l1 VALUES (?,?,?)', ('v2', i, 4.98 + i * 1e-3))
        if i == 500:
            vs = con.execute('SELECT DISTINCT version FROM l1_current').fetchall(); assert vs == [('v1',)]
    con.commit(); sk.publish_version(con, 'l1', 'v2')
    r = con.execute('SELECT COUNT(*), MIN(version), MAX(version), ROUND(AVG(energy),4) FROM l1_current').fetchone()
    print('after switch:', r, '| rollback = publish_version(v1); pinned API: ?calib=v1')
    assert r[:3] == (1000, 'v2', 'v2')

@drill('R13.3', 'SSE reconnect: Last-Event-ID replay vs resync')
def r133():
    log = sk.ResumableEventLog(keep=600)                              # 10 min at 1 msg/s
    for i in range(1000): log.append({'t': i})
    st1, ev1 = log.resume(950); st2, _ = log.resume(100); st3, ev3 = log.resume(1000)
    print(f'client gone 50 s: {st1}, replay {len(ev1)} events first id {ev1[0][0]} | gone 15 min: {st2} | up to date: {st3} {len(ev3)}')
    assert st1 == 'ok' and len(ev1) == 50 and ev1[0][0] == 951 and st2 == 'resync' and ev3 == []

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
