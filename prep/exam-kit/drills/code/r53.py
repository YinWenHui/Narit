"""Round 53 (stream B): database cycle 6, harder than R43. Quiet trigger ~1 ev/s."""
from _drill import drill, RESULTS
import numpy as np, sqlite3, json, time
import sql_kit as sq

@drill('R53.1', 'incremental daily view by triggers: insert, late data, delete, reprocess update')
def r531():
    con = sqlite3.connect(':memory:'); con.executescript(sq.DAILY_MV_DDL); rng = np.random.default_rng(53)
    rows = [(float(t), int(rng.integers(1, 8)), float(rng.lognormal(3, 1))) for t in np.cumsum(rng.exponential(1.0, 300000))]
    t0 = time.perf_counter(); con.executemany('INSERT INTO ev(t, layer, e) VALUES (?,?,?)', rows); t_ins = time.perf_counter() - t0
    con.executemany('INSERT INTO ev(t, layer, e) VALUES (?,?,?)', [(86400 * 1.5, 3, 10.0)] * 50)            # late data for day 1
    con.execute('DELETE FROM ev WHERE id % 97 = 0')                                                         # bad events removed
    con.execute('UPDATE ev SET e = e * 0.98 WHERE layer = 4')                                               # recalibration
    con.execute('UPDATE ev SET layer = 5 WHERE layer = 6 AND id % 3 = 0')                                   # re-assigned layer
    mv = con.execute('SELECT day, layer, n, ROUND(s, 6) FROM daily WHERE n > 0 ORDER BY 1, 2').fetchall()
    truth = con.execute('SELECT CAST(t/86400 AS INT), layer, COUNT(*), ROUND(SUM(e), 6) FROM ev GROUP BY 1, 2 ORDER BY 1, 2').fetchall()
    bad = sum(1 for a, b in zip(mv, truth) if a[:3] != b[:3] or abs(a[3] - b[3]) > 1e-3)
    print(f'300k inserts with triggers {t_ins:.2f} s; view rows {len(mv)} == recompute {len(truth)}, mismatches {bad} after late insert/delete/updates')
    assert len(mv) == len(truth) and bad == 0

@drill('R53.2', 'top-3 hottest strips per layer per day: window vs correlated subquery')
def r532():
    con = sqlite3.connect(':memory:'); rng = np.random.default_rng(532); n = 400000
    p = np.ones(16); p[[5, 11]] = [4, 2]; p /= p.sum()
    con.execute('CREATE TABLE hits(t REAL, layer INT, strip INT)')
    con.executemany('INSERT INTO hits VALUES (?,?,?)', zip(np.cumsum(rng.exponential(1.0, n)).tolist(), rng.integers(1, 8, n).tolist(), rng.choice(16, n, p=p).tolist()))
    ms_w, rw = sq.timed(con, sq.TOPN_WINDOW_SQL, dict(k=3), n=1); ms_c, rc = sq.timed(con, sq.TOPN_CORRELATED_SQL, dict(k=3), n=1)
    print(f'window {len(rw)} rows {ms_w*1e3:.0f} ms | correlated {len(rc)} rows {ms_c*1e3:.0f} ms | same {rw == rc}; day 0 layer 1: {rw[:3]}')
    assert rw == rc and rw[0][2] == 5

@drill('R53.3', 'HK as JSON blobs: json_extract scan vs generated column + index')
def r533():
    con = sqlite3.connect(':memory:'); rng = np.random.default_rng(533); n = 200000
    con.execute('CREATE TABLE hk(t INT, doc TEXT)')
    con.executemany('INSERT INTO hk VALUES (?,?)', [(i, json.dumps({'hv': 100 + float(rng.normal(0, .5)), 'temp': 20 + float(rng.normal()), 'mode': 'OBS' if i % 50 else 'CAL'})) for i in range(n)])
    q = "SELECT COUNT(*) FROM hk WHERE json_extract(doc, '$.hv') > 101.5"
    ms1, r1 = sq.timed(con, q, n=1)
    con.execute("ALTER TABLE hk ADD COLUMN hv REAL GENERATED ALWAYS AS (json_extract(doc, '$.hv')) VIRTUAL")
    con.execute('CREATE INDEX hk_hv ON hk(hv)')
    ms2, r2 = sq.timed(con, 'SELECT COUNT(*) FROM hk WHERE hv > 101.5', n=3)
    print(f'json_extract scan {r1[0][0]} rows {ms1*1e3:.0f} ms | generated column + index {r2[0][0]} rows {ms2*1e3:.2f} ms (x{ms1/ms2:.0f}) | plan {sq.explain(con, "SELECT COUNT(*) FROM hk WHERE hv > 101.5")}')
    assert r1 == r2 and ms2 < ms1

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
