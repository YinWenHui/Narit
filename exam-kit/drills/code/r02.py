"""Round 2 (19 Dec): database design, medium-hard. Run: python r02.py"""
from _drill import *
import sqlite3, numpy as np, sql_kit as sk

@drill('R2.1', 'slow dashboard query: diagnose + tune (2.6M rows)')
def r21():
    con = sqlite3.connect(':memory:'); rng = np.random.default_rng(0)
    con.executescript("""CREATE TABLE channel(id INTEGER PRIMARY KEY, name TEXT, unit TEXT);
      CREATE TABLE hk_sample(channel_id INT, t INTEGER, value REAL);""")   # t = unix s; no index, no PK (the 'bad' design)
    con.executemany('INSERT INTO channel VALUES(?,?,?)', [(i, f'temp_{i}' if i < 10 else f'volt_{i}', 'C') for i in range(30)])
    N = 86400; t = np.arange(0, 86400*1, 1)[::1]
    for ch in range(30):
        con.executemany('INSERT INTO hk_sample VALUES(?,?,?)', zip([ch]*N, t.tolist(), rng.normal(20, 1, N).tolist()))
    T0, T1 = 86400 - 3600, 86400
    bad = """SELECT c.name, (s.t/60)*60 AS m, AVG(s.value) FROM hk_sample s JOIN channel c ON c.id=s.channel_id
             WHERE c.name LIKE '%temp_3%' AND datetime(s.t,'unixepoch') >= datetime(?, 'unixepoch') GROUP BY c.name, m ORDER BY m"""
    good = """SELECT (t/60)*60 AS m, AVG(value) FROM hk_sample
              WHERE channel_id = (SELECT id FROM channel WHERE name = 'temp_3') AND t >= ? AND t < ? GROUP BY m ORDER BY m"""
    print('rows', con.execute('select count(*) from hk_sample').fetchone()[0])
    print('BAD plan :', sk.explain(con, bad, (T0,)));  tb, rb = sk.timed(con, bad, (T0,), 1)
    con.execute('CREATE INDEX ix_hk ON hk_sample(channel_id, t, value)')   # composite + covering
    print('GOOD plan:', sk.explain(con, good, (T0, T1))); tg, rg = sk.timed(con, good, (T0, T1))
    print(f'bad {tb*1e3:.0f} ms  good {tg*1e3:.2f} ms  speedup x{tb/tg:.0f}  rows {len(rb)} vs {len(rg)}')
    assert len(rb) == len(rg) == 60 and any('USING COVERING INDEX' in p for p in sk.explain(con, good, (T0, T1)))
    assert abs(rb[0][2] - rg[0][1]) < 1e-9

@drill('R2.2', 'bitemporal per-strip calibration (retroactive fix, reproducibility)')
def r22():
    con = sqlite3.connect(':memory:'); con.executescript(sk.CALIB_DDL)
    rows = [  # strip, valid_from, valid_to, recorded_at, version, gain, offset
      (7, '2026-11-01', '9999-12-31', '2026-11-01T09:00', 'v1', 0.002500, 0.000),
      (7, '2026-12-01', '9999-12-31', '2026-12-01T09:00', 'v2', 0.002520, -0.004),   # new cal after thermal change
      (7, '2026-12-01', '9999-12-31', '2026-12-10T15:00', 'v2b-retro', 0.002511, -0.004),  # correction found 10 Dec, applies from 1 Dec
      (7, '2026-11-01', '9999-12-31', '2026-12-12T10:00', 'v1b-retro', 0.002505, 0.001)]  # TRAP: later-recorded fix for an OLDER period must not win for Dec events  # correction found 10 Dec, applies from 1 Dec
    con.executemany('INSERT INTO strip_calib VALUES(?,?,?,?,?,?,?)', rows)
    ev = '2026-12-05T12:00'
    as_reported = sk.calib_at(con, 7, ev, known_at='2026-12-05T23:59'); best = sk.calib_at(con, 7, ev)
    old = sk.calib_at(con, 7, '2026-11-20T00:00')
    print('event 5 Dec as reported on 5 Dec:', as_reported, '| best now:', best, '| Nov event:', old)
    adc = 2186; print(f'E(ADC {adc}) reported {as_reported[0]*adc+as_reported[1]:.4f} MeV, best {best[0]*adc+best[1]:.4f} MeV')
    assert as_reported[2] == 'v2' and best[2] == 'v2b-retro' and old[2] == 'v1b-retro'
    assert sk.calib_at(con, 7, '2026-11-20', known_at='2026-12-01')[2] == 'v1'
    print('plan:', sk.explain(con, sk.CALIB_AT_SQL, (7, ev, ev, '9999')))

@drill('R2.3', 'retention tiers + storage for 10 years')
def r23():
    r = sk.retention(channels=40, rate_hz=1, years=10)
    print({k: round(v, 2) for k, v in r.items()}, 'GB')
    assert 7 < r['raw'] < 8 and r['raw_all_years_no_retention'] > 300
