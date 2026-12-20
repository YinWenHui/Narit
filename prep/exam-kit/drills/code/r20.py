"""Round 20 (stream B): pipeline rotation 2, harder than R9. Quiet trigger ~1 ev/s, lunar orbit."""
from _drill import drill, RESULTS
import numpy as np, sqlite3, struct
import pipeline_kit as pk, sql_kit as sq

@drill('R20.1', 'firmware update changes HK layout mid-mission: registry + quarantine')
def r201():
    reg = pk.DecoderRegistry()
    reg.add(0x101, 1, '>HhH', ['hv_raw', 'temp_raw', 'rate'], {'hv_raw': (0.05, 0), 'temp_raw': (0.01, 0)})
    reg.add(0x101, 2, '>HhHHB', ['hv_raw', 'temp_raw', 'rate', 'rate_coinc', 'mode'], {'hv_raw': (0.05, 0), 'temp_raw': (0.01, 0)})
    pk_ = [bytes([1]) + struct.pack('>HhH', 2000, 2150, 1)] * 3 + [bytes([2]) + struct.pack('>HhHHB', 2000, 2160, 1, 1, 3)] * 3 \
        + [bytes([3]) + b'\x00' * 9, bytes([2]) + b'\x00' * 5]
    ok, quar = [], []
    for d in pk_:
        v, err = reg.decode(0x101, d); (ok if v else quar).append(v or (err, d.hex()))
    print('decoded', len(ok), 'layouts', sorted({v['layout'] for v in ok}), 'hv', ok[0]['hv_raw'], 'V, T', ok[3]['temp_raw'], 'C')
    print('quarantined', quar)
    assert len(ok) == 6 and len(quar) == 2 and ok[3]['mode'] == 3

@drill('R20.2', 'daily completeness from seq span + release gate (late data)')
def r202():
    con = sqlite3.connect(':memory:'); con.execute('CREATE TABLE packets(apid INT, day TEXT, useq INT)')
    rng = np.random.default_rng(20); rows = []
    for apid, per_day in ((0x101, 86400), (0x200, 86400)):          # HK 1/s and science ~1 ev/s -> 1 pkt/s
        for d in range(4):
            seqs = np.arange(d * per_day, (d + 1) * per_day)
            loss = 0.002 if not (apid == 0x200 and d == 2) else 0.04   # day 2 science: big gap (pass missed, not yet re-delivered)
            keep = seqs[rng.random(len(seqs)) > loss]
            rows += [(apid, f'2027-03-0{d+1}', int(s)) for s in keep]
    con.executemany('INSERT INTO packets VALUES (?,?,?)', rows)
    for r in con.execute(sq.COMPLETENESS_SQL).fetchall()[:2] + con.execute(sq.COMPLETENESS_SQL).fetchall()[-2:]: print(r)
    for today in ('2027-03-05', '2027-03-12'):
        g = con.execute(sq.RELEASE_GATE_SQL, dict(min_pct=99.0, max_wait=7, today=today)).fetchall(); print(today, g)
    g = dict((d, dec) for d, _, dec in con.execute(sq.RELEASE_GATE_SQL, dict(min_pct=99.0, max_wait=7, today='2027-03-05')))
    assert g['2027-03-03'] == 'hold' and g['2027-03-01'] == 'release'

@drill('R20.3', 'lineage: which published L2 used bad calib v3 strip 7')
def r203():
    con = sqlite3.connect(':memory:'); con.executescript("""
      CREATE TABLE calib(calib_id INTEGER PRIMARY KEY, strip INT, version TEXT);
      CREATE TABLE l1(l1_id INTEGER PRIMARY KEY, t REAL, strip INT, calib_id INT REFERENCES calib);
      CREATE TABLE l2(l2_id INTEGER PRIMARY KEY, name TEXT, published INT);
      CREATE TABLE l2_inputs(l2_id INT REFERENCES l2, l1_id INT REFERENCES l1, PRIMARY KEY(l2_id, l1_id));""")
    for s in range(16):
        for v in ('v2', 'v3'): con.execute('INSERT INTO calib(strip, version) VALUES (?,?)', (s, v))
    cid = {r[1:]: r[0] for r in con.execute('SELECT calib_id, strip, version FROM calib')}
    rng = np.random.default_rng(203)
    for i in range(5000):
        t = i * 60.0; s = int(rng.integers(16)); v = 'v3' if t >= 100000 else 'v2'
        con.execute('INSERT INTO l1 VALUES (?,?,?,?)', (i, t, s, cid[(s, v)]))
    for d in range(4):                                             # daily flux products, each uses ~a day of L1
        con.execute('INSERT INTO l2 VALUES (?,?,?)', (d, f'flux_day{d}', 1 if d < 3 else 0))
        con.executemany('INSERT INTO l2_inputs VALUES (?,?)', [(d, i) for i in range(d * 1440, min((d + 1) * 1440, 5000))])
    r = con.execute(sq.LINEAGE_SQL, dict(ver='v3', strip=7, t0=100000, t1=200000)).fetchall()
    print('affected L2 (id, name, published, bad inputs):', r)
    assert [x[0] for x in r] == [1, 2]

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
