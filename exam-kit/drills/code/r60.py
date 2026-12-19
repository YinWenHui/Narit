"""Round 60 (stream B): pipeline cycle 6, harder than R50. Quiet trigger ~1 ev/s, lunar orbit."""
from _drill import drill, RESULTS
import numpy as np, sqlite3, struct, time, random
import pipeline_kit as pk

@drill('R60.1', 'virtual-channel demux: per-VC counters, idle frames, duplicates')
def r601():
    rng = random.Random(60); fr = []; fc = {0: 0, 1: 0}
    for k in range(3000):
        v = 0 if k % 10 == 0 else (63 if k % 17 == 0 else 1)            # VC0 HK 10 %, VC1 science, VC63 idle fill
        if v == 63: fr.append(dict(vcid=63, vcfc=0, data=b'')); continue
        fc[v] = (fc[v] + 1) % 256
        if v == 1 and 1200 <= k < 1260: continue                       # 60-frame science outage (counter wraps inside)
        fr.append(dict(vcid=v, vcfc=fc[v], data=b'x'))
        if rng.random() < .005: fr.append(dict(vcid=v, vcfc=fc[v], data=b'x'))   # station duplicate
    g_gap = sum(((b['vcfc'] - a['vcfc']) % 256) - 1 for a, b in zip(fr, fr[1:]) if b['vcid'] != 63 and a['vcid'] != 63 and ((b['vcfc'] - a['vcfc']) % 256) > 1)
    out, st = pk.vc_demux(fr)
    print(f'naive global counter check: {g_gap} "lost" frames (wrong); per-VC: {st}')
    assert st[1]['gaps_frames'] == len([k for k in range(1200, 1260) if not (k % 10 == 0 or k % 17 == 0)]) and st[0]['gaps_frames'] == 0

@drill('R60.2', 'reprocess 1 year of L0 with a new decoder: measured throughput -> workers + wall time')
def r602():
    n = 50000; pk_ = [pk.build_packet(0x200, i % 16384, struct.pack('>IHH', i, i % 7, i % 16384)) for i in range(n)]
    con = sqlite3.connect(':memory:'); con.execute('CREATE TABLE ev(apid INT, seq INT, t INT, layer INT, adc INT, PRIMARY KEY(apid, seq, t))')
    t0 = time.perf_counter(); rows = []
    for p in pk_:
        h = pk.parse_header(p); body = p[6:6 + h['data_len']]
        if pk.crc16_ccitt(body[:-2]) != struct.unpack('>H', body[-2:])[0]: continue
        rows.append((h['apid'], h['seq_count']) + struct.unpack('>IHH', body[:-2]))
        if len(rows) == 5000: con.executemany('INSERT OR IGNORE INTO ev VALUES (?,?,?,?,?)', rows); rows = []
    con.executemany('INSERT OR IGNORE INTO ev VALUES (?,?,?,?,?)', rows); con.commit(); dt = time.perf_counter() - t0
    rate = n / dt; year = 365 * 86400 * 1.0 * 1.05                       # ~1 ev/s + 5 % HK packets
    crc_share = None
    print(f'single process: {rate:,.0f} packets/s -> 1 year ({year/1e6:.1f} M pkts) in {year/rate/60:.1f} min; '
          f'with SEP weeks x100 for 2 weeks: {(year + 13e6*0 + 0.0383*year*99)/rate/60:.0f} min; day partitions -> 8 workers ~{year*(1+0.0383*99)/rate/8/60:.0f} min')
    assert rate > 2000

@drill('R60.3', 'data contract on load: staging -> typed table or reject with all reasons (SQL)')
def r603():
    con = sqlite3.connect(':memory:'); con.executescript("""
      CREATE TABLE apids(apid INT PRIMARY KEY, lo REAL, hi REAL); INSERT INTO apids VALUES (101, -40, 80), (102, 0, 200);
      CREATE TABLE staging(apid INT, t REAL, value REAL); CREATE TABLE hk(apid INT, t REAL, value REAL, PRIMARY KEY(apid, t));
      CREATE TABLE reject(apid INT, t REAL, value REAL, why TEXT);
      INSERT INTO hk VALUES (101, 100, 20.0);
      INSERT INTO staging VALUES (101, 100, 20.0), (101, 101, 21.0), (101, 102, 500), (999, 103, 1), (102, NULL, 5), (102, 104, NULL), (102, 1e12, -3);""")
    rows = con.execute(pk_sql := __import__('pipeline_kit').STAGING_VALIDATE_SQL, dict(t_min=0, t_max=1e10)).fetchall()
    for r in rows:
        if r[4]: con.execute('INSERT INTO reject VALUES (?,?,?,?)', (r[1], r[2], r[3], r[4]))
        else: con.execute('INSERT INTO hk VALUES (?,?,?)', r[1:4])
    for r in rows: print('  ', r[1:], '->', r[4] or 'ACCEPT')
    good = con.execute('SELECT COUNT(*) FROM hk').fetchone()[0]; bad = con.execute('SELECT COUNT(*) FROM reject').fetchone()[0]
    print(f'hk {good} rows (1 old + 1 new), reject {bad} with reasons; staging rows accounted: {good - 1 + bad} / 7')
    assert good == 2 and bad == 6

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
