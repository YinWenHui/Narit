"""R70 pipeline cycle 7 (harder): COP-1 FARM on TC uplink, two-station merge across a seq-count wrap, deterministic reprocessing."""
from _drill import *
import sqlite3, numpy as np
from pipeline_kit import farm1, MERGE_STATIONS_SQL, GAPS_SQL, l1_digest

rng = np.random.default_rng(70)

@drill('R70.1', 'TC uplink with COP-1: frame 5 lost, then a stale replay from a previous session -> what does FARM do?')
def r1():
    arr = [0, 1, 2, 3, 4, 6, 7, 5, 6, 7, 8, 7, 9]                 # 5 lost then retransmitted (go-back-N: 5,6,7), late dup 7
    acc, log = farm1(arr, vr=0, w=10)
    for e in log: print('  N(S)=%3d %-16s V(R)=%3d retx=%d lockout=%d' % e)
    assert acc == list(range(10))
    _, l3 = farm1([0, 1, 2, 3, 4, 5, 6, 7, 8, 3], w=10)
    print('dup N(S)=3 when V(R)=9: behind by 6 > NW=5 ->', l3[-1][1], '(even an old duplicate locks out: keep W vs RTT consistent)')
    assert l3[-1][1] == 'LOCKOUT'
    acc2, log2 = farm1([0, 1, 200, 2], vr=0, w=10)                 # frame far outside the window (old session)
    print('stale frame 200 ->', log2[2][1], '; then frame 2 ->', log2[3][1], '(ground must send Unlock + Set V(R) BC frames)')
    assert log2[2][1] == 'LOCKOUT' and acc2 == [0, 1]

@drill('R70.2', 'two ground stations overlap; APID seq count wraps (14-bit) inside the overlap: merge best copy + gap report in SQL')
def r2():
    dt = 1.0; N = 20000; seq0 = 16000                             # starts near the wrap
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE raw(apid INT, seq INT, obt REAL, station TEXT, crc_ok INT, rs_corr INT, ert REAL)')
    rows = []
    lost = set(rng.choice(N, 15, replace=False).tolist())
    for st, (a, b) in (('A', (0, 12000)), ('B', (9000, N))):
        for i in range(a, b):
            if i in lost: continue
            crc = int(rng.random() > 0.01); rows.append((300, (seq0 + i) % 16384, i * dt, st, crc, int(rng.integers(0, 9)), i * dt + 1.3 + (st == 'B') * 0.01))
    db.executemany('INSERT INTO raw VALUES (?,?,?,?,?,?,?)', rows)
    best = db.execute(MERGE_STATIONS_SQL, {'dt': dt}).fetchall()
    naive = db.execute('SELECT COUNT(*) FROM (SELECT DISTINCT apid, seq FROM raw)').fetchone()[0]
    db.execute('CREATE TABLE best AS ' + MERGE_STATIONS_SQL.split('-- best copy')[0] + MERGE_STATIONS_SQL.split('\n', 2)[2], {'dt': dt})
    gaps = db.execute(GAPS_SQL).fetchall(); nmiss = sum(g[3] for g in gaps)
    bad = sum(1 for r in best if r[5] == 0)
    print(f'rows {len(rows)}, merged unique {len(best)} (true {N - len(lost)}); naive DISTINCT(apid,seq) {naive} -> wrap aliases packets')
    print(f'gaps found {len(gaps)} totalling {nmiss} packets (true lost {len(lost)}); kept bad-CRC copies {bad} (single-station packets; overlap picks the good copy) -> flag QF CRC_BAD, do not drop')
    assert len(best) == N - len(lost) and nmiss == len(lost) and naive < len(best)

@drill('R70.3', 'reprocessing the same L0 twice gives different L1 checksums: find and fix the nondeterminism')
def r3():
    e = rng.lognormal(3, 2, 200000)                               # deposited energies, wide dynamic range
    runs = []
    for workers in (1, 4, 7):
        parts = np.array_split(rng.permutation(e), workers)        # event order depends on scheduler
        partial = [l1_digest(p.tolist(), 'naive')[1] for p in parts]
        runs.append((workers, l1_digest(partial, 'naive'), l1_digest(np.concatenate(parts).tolist(), 'fsum')))
    for w, nv, fs in runs: print(f'workers {w}: naive sum {nv[1]:.10f} hash {nv[0]} | fsum hash {fs[0]}')
    print('fix: exact/ordered reduction (math.fsum, sort before sum, integer ADC counts), pin library versions, seed RNGs, record config hash in lineage')
    assert len({r[1][0] for r in runs}) > 1 and len({r[2][0] for r in runs}) == 1
