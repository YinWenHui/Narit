"""R50 pipeline design cycle 5 (harder): quality bitmask propagation, VC frame-count unwrap, hash-chained archive."""
from _drill import *
import sqlite3, numpy as np
from pipeline_kit import QF, QF_BLOCKING, QF_SQL, unwrap_frame_count, hash_chain, verify_chain

rng = np.random.default_rng(50)

@drill('R50.1', 'quality flags: L0 -> L1 OR-propagation, SQL good-fraction per hour')
def r1():
    n = 7200; t = np.arange(n, dtype=float)
    l0 = np.zeros(n, int)
    l0[rng.choice(n, 20, replace=False)] |= QF['CRC_BAD']
    l0[3000:3300] |= QF['HV_RAMP']; l0[5000:6800] |= QF['ECLIPSE']     # eclipse = info only, not blocking
    l0[rng.choice(n, 50, replace=False)] |= QF['SATURATED']
    l1 = l0 | np.where(t > 6500, QF['CAL_EXTRAP'], 0)                  # calib valid only to t=6500
    db = sqlite3.connect(':memory:'); db.execute('CREATE TABLE l1(t REAL, qf INT)')
    db.executemany('INSERT INTO l1 VALUES (?,?)', zip(t.tolist(), l1.tolist()))
    good = db.execute(QF_SQL['good'], {'block': QF_BLOCKING}).fetchone()[0]
    per = {k: db.execute(QF_SQL['by_flag'], {'name': k, 'bit': v}).fetchone()[1] for k, v in QF.items()}
    hours = db.execute(QF_SQL['l2_hour'], {'block': QF_BLOCKING}).fetchall()
    wrong = int((l1 == 0).sum())                     # naive "qf == 0" would drop eclipse data
    print(f'good rows {good}/{n} (naive qf==0 keeps only {wrong}); per flag {per}'); print('hours:', hours)
    assert good == int(((l1 & QF_BLOCKING) == 0).sum()) and good > wrong and hours[1][3] < 0.95
    return good

@drill('R50.2', 'VC frame counter 8-bit wraps: 40-s outage (404 lost) looks like 147')
def r2():
    period = 0.1                                                         # 10 frames/s ‹U›
    true = np.r_[np.arange(0, 1000), np.arange(1000 + 404, 3000)]        # outage: 404 frames lost (40.4 s)
    true = np.delete(true, [100, 101, 2500])                             # plus 3 single losses
    ert = true * period + rng.normal(0, 0.005, len(true))                # receive time jitter 5 ms
    fc = true % 256
    naive = np.diff(fc) % 256 - 1; naive_lost = int(naive.sum())
    absn, lost = unwrap_frame_count(fc, ert, period)
    print(f'true lost {407}; naive modulo-unwrap lost {naive_lost}; ERT-assisted lost {int(lost.sum())}; '
          f'biggest gap {int(lost.max())} frames')
    assert int(lost.sum()) == 407 and naive_lost < 407 and (absn - absn[0] == true - true[0]).all()
    return int(lost.sum())

@drill('R50.3', 'archive integrity: hash-chained L0 manifest, detect edit / delete / reorder')
def r3():
    recs = [(f'L0_2027-03-{d:02d}.bin', rng.bytes(4096)) for d in range(1, 11)]
    heads = hash_chain(recs)
    edited = list(recs); edited[6] = (edited[6][0], edited[6][1][:-1] + b'\x00')
    deleted = recs[:3] + recs[4:]
    reordered = recs[:2] + [recs[3], recs[2]] + recs[4:]
    r = dict(intact=verify_chain(recs, heads), edit=verify_chain(edited, heads),
             delete=verify_chain(deleted, heads), reorder=verify_chain(reordered, heads))
    print('first mismatch index:', r, '| publish head', heads[-1][1][:16], '... daily outside the archive')
    assert r == dict(intact=None, edit=6, delete=3, reorder=2)
    return r
