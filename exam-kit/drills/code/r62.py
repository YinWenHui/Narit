"""Round 62 (stream B): architecture cycle 7, harder than R52. MATCH ground segment, quiet trigger ~1 ev/s."""
from _drill import drill, RESULTS
import numpy as np
import design_kit as dk

@drill('R62.1', 'disaster recovery: restore order + critical path after losing the NARIT data centre')
def r621():
    T = {'network+VPN to CNSA': (4, []), 'cloud VMs from IaC': (1, []), 'secrets/keys from escrow': (2, []),
         'DB from snapshot': (3, ['cloud VMs from IaC', 'secrets/keys from escrow']),
         'L0 archive re-sync (object store)': (10, ['cloud VMs from IaC']),
         'ingest service': (1, ['DB from snapshot', 'network+VPN to CNSA']),
         'backlog replay since snapshot': (5, ['ingest service']),
         'quick-look dashboard + alarms': (1, ['ingest service']),
         'L1/L2 reprocessing': (8, ['backlog replay since snapshot', 'L0 archive re-sync (object store)']),
         'public archive': (2, ['L1/L2 reprocessing'])}
    tot, path, fin = dk.restore_critical_path(T)
    print(f'full service in {tot:.0f} h via: ' + ' -> '.join(path))
    print(f'operations (alarms) back after {fin["quick-look dashboard + alarms"]:.0f} h; science after {fin["L1/L2 reprocessing"]:.0f} h')
    assert tot == 21 and fin['quick-look dashboard + alarms'] == 7

@drill('R62.2', 'SLO + error budget burn-rate alerting for data freshness')
def r622():
    rng = np.random.default_rng(62); m = 30 * 24 * 60                   # 30 days of 1-min freshness checks
    good = rng.random(m) > 0.0003                                       # normal background (~0.03 % bad)
    good[10000:10090] = False                                           # 90-min outage (fast burn)
    slow = (rng.random(m) > 0.004); good[30000:40000] &= slow[30000:40000]   # 7-day slow degradation 0.4 %
    budget = (1 - 0.999) * m; used = (~good).sum()
    al = dk.burn_rate_alert(good, 0.999)
    print(f'SLO 99.9 % fresh-within-5-min: budget {budget:.0f} bad minutes/30 d, used {used} ({used/budget:.0%})')
    for w, i in al: print(f'  {w} h window alert at minute {i} ' + ('' if i is None else f'({(i - (10000 if i < 30000 else 30000))} min after start)'))
    naive = np.nonzero(~good)[0][:1]; print(f'naive "alert on any bad minute": first at {naive[0]}, total pages would be {int((~good).sum())}')
    assert al[0][1] is not None and 10000 <= al[0][1] < 10090

@drill('R62.3', 'end-to-end time uncertainty budget: event time on the Moon -> UTC in the archive')
def r623():
    items = [('OBT->UTC correlation residual (R9.1)', 0.05, 'random'), ('onboard clock jitter between correlations', 0.02, 'random'),
             ('one-way light time model (~1.28 s, R21.2)', 0.001, 'bias'), ('ground station UTC (GPS) ', 0.0001, 'random'),
             ('event latch to OBT tick (40 MHz -> 25 ns)', 0.000025, 'random'), ('CUC fine resolution 2^-16 s', 0.0000153, 'random'),
             ('leap-second handling error (if wrong)', 1.0, 'bias')]
    for req in (1.0, 0.1):
        tot, mar, dom = dk.time_budget(items[:-1], req); print(f'requirement {req*1e3:.0f} ms: total {tot*1e3:.1f} ms, margin x{mar:.1f}, dominant: {dom}')
    tot, mar, dom = dk.time_budget(items, 0.1); print(f'with a leap-second bug: {tot*1e3:.0f} ms (x{mar:.2f}) -> use TAI internally, convert to UTC only for display')
    assert dk.time_budget(items[:-1], 0.1)[1] > 1

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
