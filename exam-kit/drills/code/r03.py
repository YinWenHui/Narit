"""Round 3 (19 Dec): back end, hard. Run: python r03.py"""
from _drill import *
import random, sqlite3, numpy as np, stream_kit as sk

@drill('R3.1', 'event-time 1-min aggregates from 2 stations, out-of-order, watermark + late corrections')
def r31():
    rnd = random.Random(1); truth = {}
    ev = [(float(t), 20 + 5*np.sin(t/300)) for t in range(0, 1800)]   # 30 min at 1 Hz
    for t, v in ev: truth.setdefault(int(t//60)*60, []).append(v)
    # arrival order: delay 0-90 s normally, 2% delayed 200-400 s (station B replay)
    arr = sorted(ev, key=lambda e: e[0] + (rnd.uniform(200, 400) if rnd.random() < .02 else rnd.uniform(0, 90)))
    W = sk.WatermarkWindows(60, lateness_s=120)
    for t, v in arr: W.add(t, v)
    out = W.flush()
    err = max(abs(out[k][1] - np.mean(truth[k])) for k in truth)
    print(f'windows {len(out)}, late corrections {len(W.corrections)}, max |mean err| after corrections {err:.2e}')
    assert len(out) == 30 and err < 1e-9 and len(W.corrections) > 0
    W2 = sk.WatermarkWindows(60, lateness_s=400)
    for t, v in arr: W2.add(t, v)
    W2.flush(); print('lateness 400 s -> corrections', len(W2.corrections), '(trade-off: latency of first result vs corrections)')

@drill('R3.2', 'crash mid-batch: no loss, no duplicates (offset in same transaction)')
def r32():
    log = [(i, 'temp', float(i), 20.0 + i % 7) for i in range(1050)]
    con = sqlite3.connect(':memory:'); c = sk.TxConsumer(con)
    try: c.process(log, batch=100, crash_after=550)
    except RuntimeError as e: print('crash:', e, '| committed offset', c.committed(), '| rows', con.execute('select count(*) from hk').fetchone()[0])
    assert c.committed() == 499 and con.execute('select count(*) from hk').fetchone()[0] == 500
    c.process(log, batch=100)                                  # restart
    n = con.execute('select count(*) from hk').fetchone()[0]; print('after restart rows', n, 'offset', c.committed())
    assert n == 1050 and c.committed() == 1049
    c2 = sk.TxConsumer(con); con.execute("UPDATE consumer_offset SET off=300"); con.commit()   # replay (offset rewound)
    c2.process(log); assert con.execute('select count(*) from hk').fetchone()[0] == 1050; print('replay from 300 -> still 1050 (idempotent PK)')

@drill('R3.3', 'large-range API: keyset pagination, spike-preserving downsample, rate limit')
def r33():
    con = sqlite3.connect(':memory:'); con.execute('CREATE TABLE hk(channel TEXT, t REAL, value REAL)')
    con.execute('CREATE INDEX ix ON hk(channel, t)'); n = 200_000
    y = np.random.default_rng(0).normal(0, 1, n); y[123_456] = 40     # one spike
    con.executemany('INSERT INTO hk VALUES(?,?,?)', zip(['v']*n, range(n), y.tolist()))
    cur = (-1e18, -1); pages = 0; total = 0
    import time as T; t0 = T.perf_counter()
    while cur:
        rows, cur = sk.keyset_page(con, 'hk', 'v', cur, 5000); total += len(rows); pages += bool(rows)
    tk = T.perf_counter() - t0
    t0 = T.perf_counter()
    for off in range(0, n, 5000): con.execute('SELECT t,value FROM hk WHERE channel=? ORDER BY t LIMIT 5000 OFFSET ?', ('v', off)).fetchall()
    to = T.perf_counter() - t0
    print(f'keyset {pages} pages {total} rows {tk*1e3:.0f} ms | OFFSET {to*1e3:.0f} ms')
    assert total == n
    td, yd = sk.minmax_decimate(list(range(n)), y.tolist(), 2000)
    avg = y[: n//1000*1000].reshape(-1, 100).mean(1)
    print(f'decimated {len(yd)} pts, spike kept: {max(yd):.1f} | plain mean-of-100 max: {avg.max():.2f} (spike hidden)')
    assert len(yd) <= 2000 and max(yd) == 40
    tb = sk.TokenBucket(10, 20); ok = sum(tb.allow(now=0.0) for _ in range(50)); ok2 = sum(tb.allow(now=1.0) for _ in range(50))
    print('token bucket 10/s burst 20: allowed at t=0', ok, ', at t=1', ok2); assert (ok, ok2) == (20, 10)
