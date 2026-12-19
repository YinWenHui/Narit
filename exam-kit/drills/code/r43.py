"""Round 43 (stream B): database cycle 5, harder than R33. Quiet trigger ~1 ev/s."""
from _drill import drill, RESULTS
import numpy as np, sqlite3
import sql_kit as sq

@drill('R43.1', 'gaps-and-islands: HV-on periods from 1 Hz status with telemetry gaps')
def r431():
    con = sqlite3.connect(':memory:'); con.execute('CREATE TABLE status(t INT, state TEXT)')
    s = ['OFF'] * 100 + ['ON'] * 500 + ['OFF'] * 50 + ['ON'] * 300
    t = list(range(len(s))); drop = set(range(300, 420))                 # 120 s telemetry gap inside first ON run
    con.executemany('INSERT INTO status VALUES (?,?)', [(x, y) for x, y in zip(t, s) if x not in drop])
    r = con.execute(sq.ISLANDS_SQL, dict(max_gap=5)).fetchall(); [print('  ', x) for x in r]
    assert [x[0] for x in r] == ['OFF', 'ON', 'ON', 'OFF', 'ON'] and r[1][2] == 299 and r[2][1] == 420
    print('-> the gap splits the ON run: report "unknown" for 300-419, never assume state across missing data')

@drill('R43.2', 'events in OBS mode and not in bad-quality intervals: naive vs R*Tree')
def r432():
    rng = np.random.default_rng(43); con = sqlite3.connect(':memory:'); T = 7 * 86400
    con.execute('CREATE TABLE ev(t REAL)'); con.executemany('INSERT INTO ev VALUES (?)', [(float(x),) for x in np.cumsum(rng.exponential(1.0, 600000)) if x < T])
    edges = np.sort(rng.uniform(0, T, 400)); modes = [(i, float(a), float(b), 'OBS' if i % 4 else 'CAL') for i, (a, b) in enumerate(zip(np.r_[0, edges], np.r_[edges, T]))]
    bad = [(i, float(a), float(a + rng.uniform(10, 600))) for i, a in enumerate(rng.uniform(0, T, 300))]
    con.execute('CREATE TABLE modes(id INT PRIMARY KEY, t0 REAL, t1 REAL, mode TEXT)'); con.executemany('INSERT INTO modes VALUES (?,?,?,?)', modes)
    con.execute('CREATE TABLE badq(id INT PRIMARY KEY, t0 REAL, t1 REAL)'); con.executemany('INSERT INTO badq VALUES (?,?,?)', bad)
    con.execute('CREATE VIRTUAL TABLE modes_rt USING rtree(id, t0, t1)'); con.execute('INSERT INTO modes_rt SELECT id, t0, t1 FROM modes')
    con.execute('CREATE VIRTUAL TABLE badq_rt USING rtree(id, t0, t1)'); con.execute('INSERT INTO badq_rt SELECT id, t0, t1 FROM badq')
    ms_n, rn = sq.timed(con, sq.GOOD_EVENTS_NAIVE_SQL, n=1); ms_r, rr = sq.timed(con, sq.GOOD_EVENTS_RTREE_SQL, n=1)
    con.execute('CREATE INDEX modes_t0 ON modes(t0)'); con.execute('CREATE INDEX badq_t0 ON badq(t0)')
    ms_f, rf = sq.timed(con, sq.GOOD_EVENTS_FAST_SQL, dict(maxdur=600), n=1)
    n_ev = con.execute('SELECT COUNT(*) FROM ev').fetchone()[0]
    # truth with numpy
    tt = np.array([x for (x,) in con.execute('SELECT t FROM ev')])
    ok_ = np.zeros(len(tt), bool)
    for _, a, b, m in modes:
        if m == 'OBS': ok_ |= (tt >= a) & (tt < b)
    for _, a, b in bad: ok_ &= ~((tt >= a) & (tt < b))
    print(f'{n_ev} events, 401 mode / 300 bad intervals: naive {rn[0][0]} in {ms_n*1e3:.0f} ms | R*Tree {rr[0][0]} in {ms_r*1e3:.0f} ms '
          f'(float32 boundaries, slower) | as-of + bounded range {rf[0][0]} in {ms_f*1e3:.0f} ms (x{ms_n/ms_f:.0f}) | numpy truth {ok_.sum()}')
    assert rn[0][0] == rf[0][0] == ok_.sum() and ms_f < ms_n / 5

@drill('R43.3', 'exact per-day p95 in SQL without percentile function')
def r433():
    rng = np.random.default_rng(433); con = sqlite3.connect(':memory:'); con.execute('CREATE TABLE m(day INT, v REAL)')
    data = {d: rng.lognormal(0, .5, int(rng.integers(500, 3000))) for d in range(5)}
    con.executemany('INSERT INTO m VALUES (?,?)', [(d, float(x)) for d, a in data.items() for x in a])
    r = con.execute(sq.P95_SQL).fetchall()
    ref = [(d, float(np.sort(a)[int(np.ceil(0.95 * len(a))) - 1])) for d, a in data.items()]
    print('SQL p95', [(d, round(v, 4)) for d, v in r]); print('numpy  ', [(d, round(v, 4)) for d, v in ref])
    assert all(abs(a[1] - b[1]) < 1e-12 for a, b in zip(r, ref))

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
