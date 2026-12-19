"""Round 22 (19 Dec): architecture cycle 3, harder. Run: python r22.py"""
from _drill import *
import numpy as np, design_kit as dk

@drill('R22.1', 'end-to-end availability of the MATCH-style ground chain; where to add redundancy')
def r221():
    A = dict(delivery=0.98, station=0.95, ingest=0.995, queue=0.999, db=0.999, app=0.99)    # all ASSUMED per-pass/annual values
    base = [A['delivery'], A['ingest'], A['queue'], A['db'], A['app']]
    tot, per = dk.availability(base); print(f'baseline (single everything): {tot*100:.2f} %  -> lost data-days/yr {(1-tot)*365:.1f}')
    opts = {'2x ingest': [A['delivery'], [A['ingest']]*2, A['queue'], A['db'], A['app']],
            '2x app': [A['delivery'], A['ingest'], A['queue'], A['db'], [A['app']]*2],
            'replay buffer at delivery (re-request)': [1-(1-A['delivery'])*0.1, A['ingest'], A['queue'], A['db'], A['app']],
            'all three': [1-(1-A['delivery'])*0.1, [A['ingest']]*2, A['queue'], A['db'], [A['app']]*2]}
    res = {k: dk.availability(v)[0] for k, v in opts.items()}
    for k, v in res.items(): print(f'  {k:40s} {v*100:.2f} %')
    print('=> weakest link = external delivery (2 %): fix with replay/re-request + L0 archive, not more servers; app outage loses only VIEW, not data (decouple: store first)')
    assert max(res, key=res.get) == 'all three' and res['replay buffer at delivery (re-request)'] > res['2x ingest']

@drill('R22.2', 'ingest workers after a pass dump: Erlang C sizing')
def r222():
    dump_bps, pkt_bytes = 2e6, 1024; lam = dump_bps / 8 / pkt_bytes          # packets/s during the dump (assumed)
    for svc_ms in (2.0, 5.0):
        mu = 1000 / svc_ms; r = dk.workers_for_wait(lam, mu, 0.05)
        c, pw, wq, rho = r; print(f'lam {lam:.0f} pkt/s, service {svc_ms} ms: {c} workers -> utilisation {rho*100:.0f} %, P(wait) {pw:.2f}, mean wait {wq*1e3:.1f} ms')
    quiet = (1 * 30 + 200 / 8) / pkt_bytes        # ~1 trigger/s x 30 B + 200 bit/s HK -> pkt/s when streaming live (assumed)
    print(f'quiet live rate ~{quiet:.3f} pkt/s -> 1 worker idle 99.99 %: size for the DUMP and SEP bursts, autoscale or queue')
    c, *_ = dk.workers_for_wait(lam, 1000/5.0, 0.05); assert c >= int(np.ceil(lam / 200))

@drill('R22.3', 'security zones: telemetry in, commands out, science users (diagram + rules)')
def r223():
    E = {'SC': 'Spacecraft / payload', 'GS': 'Ground station (partner)'}
    M = {'DMZ': 'DMZ: delivery endpoint (SFTP/API, allow-list)', 'DIODE': 'one-way transfer TM -> ops zone', 'OPS': 'Ops zone: ingest, L0 archive, TSDB, alarms', 'TC': 'TC gateway: 2-person approve, signed TC'}
    A = {'SCI': 'Science zone: L1-L3 products, notebooks (read-only replica)', 'WEB': 'Public/partner portal (no ops access)'}
    L = [('SC','GS','TM/TC RF'),('GS','DMZ','TM files'),('DMZ','DIODE',''),('DIODE','OPS','TM'),('OPS','SCI','replicate (pull)'),('SCI','WEB','published only'),('OPS','TC','request'),('TC','GS','signed TC')]
    print(dk.mermaid_eam(E, M, A, L, 'R22.3 zones'))
    rules = ['no inbound connection from SCI/WEB into OPS (pull replication only)', 'TC path separate from TM path; 2-person + signed + logged',
             'partner delivery lands in DMZ, scanned + checksum before diode', 'L0 archive immutable (WORM/object lock) -> ransomware cannot rewrite raw data',
             'MFA + least privilege; secrets in vault; audit log to separate store']
    for r in rules: print(' -', r)
    assert 'DIODE' in dk.mermaid_eam(E, M, A, L)
