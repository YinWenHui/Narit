"""R40 pipeline design cycle 4 (harder): versioned packet definitions, batched writes, lineage impact."""
from _drill import *
import sqlite3, random
from pipeline_kit import load_defs, decode_versioned, pack_bits, bench_batches
from sql_kit import LINEAGE_DDL, AFFECTED_SQL

T_FW = 1000.0   # firmware update time (OBT s), v2 layout from here ‹U› example

@drill('R40.1', 'firmware changes HK layout: decode by packet-time definition (MIB/XTCE style)')
def r1():
    db = sqlite3.connect(':memory:'); inf = 1e18
    load_defs(db, [
        (0x101, 1, 0, T_FW, 'temp_det', 0, 12, 0.05, -50.0),
        (0x101, 1, 0, T_FW, 'hv',       1, 12, 0.1, 0.0),
        (0x101, 1, 0, T_FW, 'i_leak',   2, 8, 0.5, 0.0),
        (0x101, 2, T_FW, inf, 'hv',     0, 12, 0.1, 0.0),
        (0x101, 2, T_FW, inf, 'temp_det', 1, 12, 0.05, -50.0),
        (0x101, 2, T_FW, inf, 'i_leak', 2, 10, 0.25, 0.0),
        (0x101, 2, T_FW, inf, 'mode',   3, 6, 1, 0)])
    # truth: temp -10 C (raw 800), hv 120 V (raw 1200), leak 20 nA
    p1 = pack_bits([800, 1200, 40], [12, 12, 8])                 # OBT 995, received at 1600 (playback)
    p2 = pack_bits([1200, 800, 80, 3], [12, 12, 10, 6])           # OBT 1005
    ok1 = decode_versioned(db, 0x101, 995.0, p1)
    ok2 = decode_versioned(db, 0x101, 1005.0, p2)
    try:
        decode_versioned(db, 0x101, 1600.0, p1); bad = None       # used receive time -> v2 on v1 bytes
    except ValueError as e:
        bad = str(e)
    # same-length layout change would NOT be caught by length -> show silent garbage
    swap = decode_versioned(db, 0x101, 1005.0, p2, force_ver=2)[1]
    p2_as_if_v1_order = pack_bits([800, 1200, 80, 3], [12, 12, 10, 6])   # v2-length packet, v1 field order
    garb = decode_versioned(db, 0x101, 1005.0, p2_as_if_v1_order)[1]
    print('v1 by OBT     :', ok1); print('v2 by OBT     :', ok2); print('v1 by ERT    :', bad)
    print('same length, wrong order -> silent:', garb)
    assert ok1[1]['temp_det'] == -10 and ok2[1]['temp_det'] == -10 and ok2[1]['i_leak'] == 20
    assert bad and 'needs 5 B' in bad and abs(garb['temp_det'] - (-10)) > 5
    return ok1, ok2, bad

@drill('R40.2', 'ingest 1 Hz x 30 days backlog: commit per row vs batched')
def r2():
    random.seed(40); rows = [(i * 1.0, random.randrange(64), random.randrange(16384)) for i in range(20000)]
    r = bench_batches(rows, sizes=(1, 100, 10000), path=None)
    backlog = 30 * 86400
    for s, v in r.items(): print(f'batch {s:5d}: {v:10.0f} rows/s -> 30 d backlog {backlog / v / 60:7.1f} min')
    assert r[10000] > 5 * r[1]
    return r

@drill('R40.3', 'bad calib v3: which downstream products to reprocess (recursive CTE)')
def r3():
    db = sqlite3.connect(':memory:'); db.executescript(LINEAGE_DDL)
    P, L = [], []
    for d in range(1, 8):
        day = f'2027-03-0{d}'
        P += [(f'L0:{d}', 'L0', day, 'a1'), (f'L1:{d}', 'L1', day, 'a1'), (f'L2:{d}', 'L2', day, 'a1')]
        L += [(f'L1:{d}', f'L0:{d}'), (f'L2:{d}', f'L1:{d}')]
        L.append((f'L1:{d}', 'cal:v3' if 3 <= d <= 5 else 'cal:v2'))
        if 3 <= d <= 5: L.append((f'L2:{d}', 'cal:v3'))           # diamond: L2 flux also reads calib directly
    P += [('L3:2027-03', 'L3', '2027-03', 'a1'), ('QL:week10', 'QL', '2027-03-08', 'a1')]
    L += [('L3:2027-03', f'L2:{d}') for d in range(1, 8)] + [('QL:week10', 'L2:6'), ('QL:week10', 'L2:7')]
    db.executemany('INSERT INTO product VALUES (?,?,?,?)', P); db.executemany('INSERT INTO lineage VALUES (?,?)', L)
    rows = db.execute(AFFECTED_SQL, {'seed': 'cal:v3'}).fetchall()
    for r in rows: print(r)
    ids = [r[0] for r in rows]
    assert ids == ['L1:3', 'L1:4', 'L1:5', 'L2:3', 'L2:4', 'L2:5', 'L3:2027-03'] and 'QL:week10' not in ids
    return ids
