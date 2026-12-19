"""R72 architecture cycle 8 (harder): fault tree with common-cause failure, Markov availability with failover coverage, CRDT merge after a Bangkok-Beijing partition."""
from _drill import *
import numpy as np
import design_kit as dk

@drill('R72.1', 'fault tree "no MATCH data at NARIT for > 24 h": redundant ingest looks safe until common cause (same rack/power)')
def r1():
    p_srv = 1e-2                                  # per-day prob a given ingest server is down > 24 h (assumed)
    ind, cc = dk.beta_factor(p_srv, 0.10)         # beta 10 % typical for identical units in same rack
    p = dict(cnsa_link=2e-4, wan=5e-4, srvA=ind, srvB=ind, srv_cc=cc, db=1e-3, db_replica=1e-3, power=3e-4)
    naive = [{'cnsa_link'}, {'wan'}, {'srvA', 'srvB'}, {'db', 'db_replica'}, {'power'}]
    with_cc = naive + [{'srv_cc'}]
    for name, cs in (('independent only', naive), ('with beta=0.1 common cause', with_cc)):
        r, ex, rank = dk.fault_tree(cs, p)
        print(f'{name:28s}: P(top)/day {ex:.2e} (rare-approx {r:.2e}); top cut sets: ' + ', '.join(f"{"+".join(sorted(c))} {v:.1e}" for c, v in rank[:3]))
    r0 = dk.fault_tree(naive, p)[1]; r1_ = dk.fault_tree(with_cc, p)[1]
    print(f'common cause raises P(top) x{r1_/r0:.1f}; server pair alone: independent {ind**2:.1e} vs CC {cc:.1e} (x{cc/ind**2:.0f}) -> separate rooms/power, diverse OS/patch day')
    assert cc > 10 * ind**2 and r1_ > 1.5 * r0

@drill('R72.2', 'active/standby ingest: does failover coverage or repair time dominate availability? (CTMC)')
def r2():
    lam = 1 / (90 * 24); mu = 1 / 4                # MTBF 90 d, MTTR 4 h (per hour rates)
    rows = []
    for cov in (1.0, 0.99, 0.95, 0.80):
        for mm in (1 / 0.25, 1 / 4):               # uncovered failure fixed by on-call in 15 min vs 4 h
            a, dmin, pi = dk.markov_standby(lam, mu, cov, mm); rows.append((cov, mm, a, dmin))
            print(f'coverage {cov:.2f}, manual recovery {1/mm:4.2f} h: A = {a:.6f}, downtime {dmin:6.1f} min/yr')
    single = mu / (lam + mu); print(f'single server: A = {single:.6f}, {(1-single)*525960:.0f} min/yr')
    d = {(c, m): x for c, m, a, x in rows}
    print('lesson: with redundancy, downtime ~ lam*(1-c)*T_manual; test failover regularly (raise c) and page fast (both beat buying more hardware)')
    assert d[(0.95, 1/4)] > 10 * d[(1.0, 1/4)] and d[(0.95, 4.0)] < d[(0.95, 1/4)]

@drill('R72.3', 'Bangkok + Beijing mirrors count events during a 6-h WAN partition: LWW loses counts, G-counter CRDT does not')
def r3():
    rng = np.random.default_rng(72)
    bkk, pek = dk.GCounter('BKK'), dk.GCounter('PEK'); lww = {'v': 0, 't': 0}
    lww_b = dict(lww); lww_p = dict(lww); true = 0
    for t in range(6 * 3600):                      # 1 ev/s quiet rate, each event counted at the site that ingested it
        site = 'BKK' if rng.random() < 0.5 else 'PEK'; true += 1
        if site == 'BKK': bkk.inc(); lww_b = {'v': lww_b['v'] + 1, 't': t}
        else: pek.inc(); lww_p = {'v': lww_p['v'] + 1, 't': t}
    lww_merged = max(lww_b, lww_p, key=lambda x: x['t'])['v']
    bkk.merge(pek); pek.merge(bkk); bkk.merge(pek)  # idempotent, any order
    print(f'true {true}; LWW register after heal {lww_merged} (lost {true - lww_merged}); G-counter {bkk.value()} = {pek.value()}')
    print('note: counters/sets -> CRDT; ordered science data -> single writer per APID + replay, not CRDT')
    assert bkk.value() == pek.value() == true and lww_merged < 0.6 * true
