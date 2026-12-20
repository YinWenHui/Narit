"""R54 back end cycle 6 (harder): zero-downtime migration, fair share across tenants, latency by trace spans."""
from _drill import *
import sqlite3, numpy as np, pandas as pd
from stream_kit import MIGRATION_STEPS, drr, span_breakdown

rng = np.random.default_rng(54)

@drill('R54.1', 'rename hv (raw counts) -> hv_volts while v1 ingest keeps writing (expand/contract)')
def r1():
    db = sqlite3.connect(':memory:'); db.execute('CREATE TABLE hk(t REAL, hv INT)')
    db.executemany('INSERT INTO hk(t, hv) VALUES (?,?)', [(i, 1200 + i % 7) for i in range(10000)])
    S = dict(MIGRATION_STEPS)
    db.execute(S['expand']); db.execute(S['trigger'])
    db.execute('INSERT INTO hk(t, hv) VALUES (10000, 1205)')                 # v1 writer during migration
    for a in range(1, 10002, 2500):                                         # small batches, short locks
        db.execute(S['backfill'], {'a': a, 'b': a + 2499}); db.commit()
    db.execute('INSERT INTO hk(t, hv, hv_volts) VALUES (10001, 1206, 120.6)')   # v2 dual-writer
    null = db.execute('SELECT COUNT(*) FROM hk WHERE hv_volts IS NULL').fetchone()[0]
    bad = db.execute('SELECT COUNT(*) FROM hk WHERE abs(hv_volts - hv*0.1) > 1e-9').fetchone()[0]
    v1 = db.execute('SELECT hv FROM hk WHERE t=10001').fetchone()[0]           # old reader still works
    db.execute('DROP TRIGGER hk_sync'); db.execute('ALTER TABLE hk DROP COLUMN hv')   # contract (SQLite >= 3.35)
    cols = [r[1] for r in db.execute('PRAGMA table_info(hk)')]
    print(f'nulls {null}, mismatches {bad}, v1 reader got {v1}; after contract columns {cols}')
    assert null == 0 and bad == 0 and cols == ['t', 'hv_volts']
    return cols

@drill('R54.2', 'partner script floods the export API: deficit round robin vs FIFO')
def r2():
    jobs = {'partner_bulk': [('p', i) for i in range(300)], 'ops_quicklook': [('o', i) for i in range(20)],
            'scientist': [('s', i) for i in range(30)]}
    fifo = [(k, it) for k in ['partner_bulk', 'ops_quicklook', 'scientist'] for it in jobs[k]]   # arrival order
    order = drr(jobs, {'partner_bulk': 1, 'ops_quicklook': 2, 'scientist': 1})
    pos = lambda o, k: max(i for i, (t, _) in enumerate(o) if t == k)
    print(f'FIFO: ops done at slot {pos(fifo, "ops_quicklook")}, scientist {pos(fifo, "scientist")}; '
          f'DRR: ops {pos(order, "ops_quicklook")}, scientist {pos(order, "scientist")}; partner still gets 1/4 while others wait')
    assert pos(order, 'ops_quicklook') < 45 and pos(fifo, 'ops_quicklook') >= 300
    return pos(order, 'ops_quicklook')

@drill('R54.3', '/api/quicklook p95 2.4 s: which span? (trace self time, parallel children)')
def r3():
    rows = []
    for tr in range(400):
        t0 = 0.0; auth = 0.01; slow_db = rng.random() < 0.08
        db_e = 0.05 + (1.8 if slow_db else 0) + rng.exponential(0.02)
        cache = 0.005; render = 0.15 + rng.exponential(0.05); s3 = 0.12 + rng.exponential(0.03)
        end = auth + max(db_e, s3) + render + 0.02
        rows += [(tr, 'request', None, 0, end), (tr, 'auth', 'request', 0, auth),
                 (tr, 'db_query', 'request', auth, auth + db_e), (tr, 's3_fetch', 'request', auth, auth + s3),
                 (tr, 'cache_check', 'request', auth, auth + cache),
                 (tr, 'render_png', 'request', auth + max(db_e, s3), auth + max(db_e, s3) + render)]
    sp = pd.DataFrame(rows, columns=['trace_id', 'span', 'parent', 'start', 'end'])
    agg = span_breakdown(sp)
    print(agg.round(3).to_string())
    assert agg.index[0] == 'db_query' and agg.loc['db_query', 'p50'] < 0.2
    return agg
