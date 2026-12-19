"""R63 database cycle 7 (harder): mergeable quantiles, plan regression with skew, composable distinct counts."""
from _drill import *
import sqlite3, time, numpy as np
from sql_kit import HIST_DDL, HIST_Q_SQL, log_bin, bin_value, plan, bitset, bitset_or_count

rng = np.random.default_rng(63)

@drill('R63.1', 'weekly p95 Moon->dashboard latency from hourly rollups (avg of p95 is wrong)')
def r1():
    hours = 168; lat = []
    db = sqlite3.connect(':memory:'); db.execute(HIST_DDL)
    for h in range(hours):
        n = 200 if h % 24 < 18 else 20                                 # quiet nights: few samples
        x = rng.lognormal(np.log(40 if h % 24 < 18 else 300), 0.5, n)   # night: delivery backlog, slow
        lat.append(x)
        cnt = {}
        for v in x: k = log_bin(v); cnt[k] = cnt.get(k, 0) + 1
        db.executemany('INSERT INTO lat_hist VALUES (?,?,?)', [(h, k, c) for k, c in cnt.items()])
    allx = np.concatenate(lat); true = np.percentile(allx, 95)
    avg_p95 = np.mean([np.percentile(x, 95) for x in lat])
    k = db.execute(HIST_Q_SQL, {'h0': 0, 'h1': hours - 1, 'q': 0.95}).fetchone()[0]
    est = bin_value(k)
    rows = db.execute('SELECT COUNT(*) FROM lat_hist').fetchone()[0]
    print(f'true weekly p95 {true:.0f} s; avg of hourly p95 {avg_p95:.0f} s (wrong); merged histogram {est:.0f} s '
          f'({(est/true-1)*100:+.1f} %); rollup rows {rows} vs raw {len(allx)}')
    assert abs(est / true - 1) < 0.05 and abs(avg_p95 / true - 1) > 0.2
    return true, est, avg_p95

@drill('R63.2', 'skewed mode column: planner picks idx_mode (95 % OBS) until ANALYZE')
def r2():
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE ev(t REAL, mode TEXT, adc INT)')
    n = 400000; modes = np.where(rng.random(n) < 0.95, 'OBS', np.where(rng.random(n) < 0.5, 'CAL', 'SAFE'))
    db.executemany('INSERT INTO ev VALUES (?,?,?)', zip(np.arange(n, dtype=float).tolist(), modes.tolist(), rng.integers(0, 16384, n).tolist()))
    db.execute('CREATE INDEX idx_mode ON ev(mode)'); db.execute('CREATE INDEX idx_t ON ev(t)')
    q = "SELECT COUNT(*), AVG(adc) FROM ev WHERE mode = ? AND t BETWEEN ? AND ?"
    args = ('OBS', 100000, 101000)
    def timed():
        t0 = time.perf_counter(); [db.execute(q, args).fetchone() for _ in range(5)]; return (time.perf_counter() - t0) / 5 * 1e3
    p0, t0 = plan(db, q, args), timed()
    db.execute('ANALYZE'); p1, t1 = plan(db, q, args), timed()
    print(f'before ANALYZE: {p0} {t0:.1f} ms\nafter  ANALYZE: {p1} {t1:.2f} ms')
    assert t1 < t0
    return p0, p1, t0, t1

@drill('R63.3', 'distinct active strips per week from daily rollups (COUNT DISTINCT not additive)')
def r3():
    days = []
    for d in range(7):
        hot = rng.choice(2048, 300, replace=False); days.append(set(hot.tolist()))
    sum_daily = sum(len(s) for s in days); true = len(set().union(*days))
    db = sqlite3.connect(':memory:'); db.execute('CREATE TABLE strip_day(day INT, bits BLOB)')
    db.executemany('INSERT INTO strip_day VALUES (?,?)', [(d, bitset(s, 2048)) for d, s in enumerate(days)])
    blobs = [r[0] for r in db.execute('SELECT bits FROM strip_day WHERE day BETWEEN 0 AND 6')]
    got = bitset_or_count(blobs)
    print(f'sum of daily distinct {sum_daily} (wrong), true weekly distinct {true}, OR of 256-byte daily bitsets {got}')
    assert got == true and sum_daily > true
    return got
