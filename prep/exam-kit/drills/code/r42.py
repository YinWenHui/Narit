"""R42 architecture cycle 5 (harder): SPOF hunt, backup RPO/RTO, 5-year storage. Numbers ‹U› examples."""
from _drill import *
from design_kit import spof, backup_options, storage_plan

@drill('R42.1', 'find single points of failure Moon -> NARIT dashboard, then fix')
def r1():
    E = [('MATCH', 'CE7'), ('CE7', 'CNSA_GS'), ('CNSA_GS', 'CNSA_DC'), ('CNSA_DC', 'SFTP'),
         ('SFTP', 'ingest'), ('ingest', 'db'), ('db', 'api'), ('api', 'dash'),
         ('CE7', 'relay_QQ2'), ('relay_QQ2', 'CNSA_GS')]   # Queqiao-2 relay ‹U› used for far side
    s0 = spof(E, 'MATCH', 'dash')
    E2 = E + [('CNSA_DC', 'https_pull'), ('https_pull', 'ingest2'), ('SFTP', 'ingest2'),
              ('ingest', 'db_replica'), ('ingest2', 'db'), ('ingest2', 'db_replica'),
              ('db_replica', 'api2'), ('db', 'api2'), ('api', 'dash'), ('api2', 'dash')]
    s1 = spof(E2, 'MATCH', 'dash')
    print('SPOF before:', s0); print('SPOF after :', s1, '(outside NARIT control: CE7, CNSA_GS, CNSA_DC)')
    assert 'db' in s0 and 'api' in s0 and s1 == ['CE7', 'CNSA_DC', 'CNSA_GS']
    return s0, s1

@drill('R42.2', 'archive backup: RPO/RTO of 3 options, survive site loss (flood/fire)')
def r2():
    opts = {
        'nightly full, same room NAS': dict(interval_h=24, offsite=False, restore_mb_s=200, restore_tb=10),
        'hourly incr + nightly cloud': dict(interval_h=1, offsite_lag_h=24, offsite=True, restore_mb_s=100, restore_tb=10),
        'hourly incr local + weekly tape offsite + L0 re-fetch from CNSA': dict(interval_h=1, offsite=True,
            restore_mb_s=300, restore_tb=0.5, setup_h=2, offsite_rpo_h=168),
    }
    rows = backup_options(0.5, opts)
    for r in rows: print(f'{r[0]:62s} RPO {r[1]:3.0f} h | site-loss RPO {r[2]:5.0f} h | RTO {r[3]:5.1f} h')
    print('Option 3 site-loss RPO 168 h for L1/L2 only; L0 re-fetch from CNSA if they keep it (assumed, ask)')
    print('Trick: restore only hot L1/L2 (0.5 TB) first, rebuild rest from L0 -> RTO hours not days')
    assert rows[0][2] == float('inf') and rows[2][3] < rows[1][3]
    return rows

@drill('R42.3', '5 + 3 extension years storage: versions, replicas, rate +40 %/yr')
def r3():
    a = storage_plan(0.5, 5, versions_kept=2, replicas=2)
    b = storage_plan(0.5, 5, versions_kept=3, replicas=3, growth_per_year=0.4, ext_years=3)
    print('baseline   :', a); print('pessimistic:', b)
    ratio = b[-1][1] / a[-1][1]
    print(f'end-of-life TB: {a[-1][1]} vs {b[-1][1]} -> x{ratio:.0f}; size for pessimistic, buy yearly')
    assert ratio > 5
    return a, b
