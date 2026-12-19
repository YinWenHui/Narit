"""Round 9 (stream B): pipeline design CCSDS/ingest/SQL, harder. Run: python r09.py"""
from _drill import drill, RESULTS
import numpy as np, sqlite3
import pipeline_kit as pk, sql_kit as sq

@drill('R9.1', 'time correlation OBT->UTC with variable ground delay (CUC)')
def r91():
    rng = np.random.default_rng(9); drift = 35e-6; utc0 = 1_000_000.0
    obt = np.sort(rng.uniform(0, 86400, 3000)); utc = utc0 + obt * (1 + drift)
    ert = utc + 0.004 + rng.exponential(2.0, len(obt)) * (rng.random(len(obt)) < .6)  # 40% direct, 60% queued
    obt_rx = np.array([pk.cuc_decode(pk.cuc_encode(o)) for o in obt])                 # 2-byte fine = 15 us
    ls = np.polyfit(obt_rx, ert - 0.004, 1)
    tc = pk.time_correlate(obt_rx, ert, light_time=0.004)
    err_ls = np.abs(np.polyval(ls, obt) - utc).max(); err_tc = np.abs(tc['fn'](obt) - utc).max()
    print(f'drift true 35 ppm; LSQ {(ls[0]-1)*1e6:.1f} ppm max err {err_ls*1e3:.0f} ms | '
          f'envelope {tc["drift_ppm"]:.2f} ppm max err {err_tc*1e3:.2f} ms')
    print('uncorrected after 1 day:', f'{86400*drift:.2f} s')
    assert err_tc < 2e-3 and err_ls > 0.5

@drill('R9.2', 'onboard reboot: OBT reset splits clock epochs')
def r92():
    ert = np.arange(0, 600, 1.0); obt = 5000 + ert.copy()
    obt[300:] = ert[300:] - 300 + 12.0            # reboot at ERT 300: OBT restarts ~12 s after boot
    e = pk.obt_epochs(obt, ert); print('epochs', np.unique(e), 'reset at idx', np.argmax(e))
    assert np.argmax(e) == 300 and e.max() == 1
    print('naive sort by OBT would interleave', ((obt[300:] < obt[:300].max()).sum()), 'post-reboot packets into old data')

@drill('R9.3', 'ingest idempotent + SQL gap report with 14-bit wrap and epochs')
def r93():
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE packets(apid INT, epoch INT, seq INT, obt REAL, ert REAL, data BLOB, '
                'PRIMARY KEY(apid, epoch, seq, obt))')
    rows = []; ert = 0.0
    for apid, start in [(100, 16370), (200, 0)]:
        for k in range(40):
            seq = (start + k) % 16384
            if apid == 100 and k in (20, 21, 22): continue                  # 3 lost after wrap
            if apid == 200 and k == 10: continue                            # 1 lost
            ert += 1; rows.append((apid, 0, seq, float(k), ert, b'x'))
    rows += rows[5:8]                                                       # station replay duplicates
    con.executemany('INSERT OR IGNORE INTO packets VALUES (?,?,?,?,?,?)', rows)
    n = con.execute('SELECT COUNT(*) FROM packets').fetchone()[0]
    g = sq.gap_report(con); print('rows', n, 'gaps', g)
    assert n == 76 and g == [(100, 0, 19 + 16370 - 16384, 23 + 16370 - 16384, 3), (200, 0, 9, 11, 1)]

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
