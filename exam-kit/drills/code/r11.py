"""Round 11 (stream B): architecture, hard (rotation 2). Run: python r11.py"""
from _drill import drill, RESULTS
import numpy as np, random
import design_kit as dk, calc_kit as ck

@drill('R11.1', 'E/M/A ground segment, multi-station merge')
def r111():
    print(dk.mermaid_eam(
        {'P': 'MATCH FPGA: DSSD+BGO events, HK 1/s', 'OB': 'CE-7 orbiter bus RS-422 + mass memory',
         'GS1': 'CN ground station A', 'GS2': 'CN ground station B'},
        {'CN': 'CNSA/NSSC ground system: L0 delivery (assumed)', 'GW': 'NARIT ingest gateway (SFTP/API pull, checksum manifest)',
         'MQ': 'durable log (Kafka/Redpanda) partition by APID', 'L0': 'L0 store: immutable raw + merge_best',
         'L1': 'L1: decode, time-correlate, calibrate (versioned)', 'DB': 'TimescaleDB/PG: HK + event index; object store: L1/L2 files'},
        {'QL': 'quick-look dashboard + alarms (HK)', 'SCI': 'science L2: fluxes, spectra, direction', 'ARC': 'archive + public release (FITS/CDF)'},
        [('P', 'OB', ''), ('OB', 'GS1', 'X-band pass'), ('OB', 'GS2', 'X-band pass'), ('GS1', 'CN', ''), ('GS2', 'CN', ''),
         ('CN', 'GW', 'cross-border link'), ('GW', 'MQ', ''), ('MQ', 'L0', ''), ('L0', 'L1', 'replayable'),
         ('L1', 'DB', ''), ('DB', 'QL', ''), ('DB', 'SCI', ''), ('SCI', 'ARC', '')],
        title='MATCH ground segment (NARIT side), assumptions marked'))
    rng = random.Random(11); copies = []
    for seq in range(1000):
        for src, p_bad, lag in (('GS1', .03, 0), ('GS2', .05, 2), ('CNSA-redeliver', .0, 86400)):
            if src == 'CNSA-redeliver' and seq % 10: continue            # re-delivery covers 10 %
            if rng.random() < .02: continue                               # frame lost at that source
            copies.append(dict(apid=1, seq=seq, obt=seq, crc_ok=rng.random() > p_bad, arrival=seq + lag, src=src))
    best, st = dk.merge_best(copies); print(st)
    good = lambda src: len({c['seq'] for c in copies if c['src'] == src and c['crc_ok']})
    print(f"good frames: GS1 alone {good('GS1')/10:.1f} %, GS2 alone {good('GS2')/10:.1f} %, "
          f"merged {(st['unique']-st['bad_kept'])/10:.1f} %")
    assert st['unique'] >= 998 and st['bad_kept'] <= 2

@drill('R11.2', 'sizing: event budget, GCR vs SEP, 5-year storage')
def r112():
    G = ck.geometric_factor(1.8, 1.8, 7.0)        # 32x32 mm DSSD ~ r 1.8 cm discs, L1..L7 ~7 cm apart (assumed)
    gcr = 4.0 * G                                   # ~4 /cm2/s/sr GCR at 1 AU solar min (assumed, order of magnitude)
    for name, rate in [('GCR quiet', gcr), ('SEP x1000', gcr * 1000)]:
        bps = dk.event_budget(rate, ch_hit=14)      # 4 DSSD layers x (x,y) ~2 strips each + 3 BGO x 2 SiPM (assumed)
        print(f'{name}: G={G:.2f} cm2 sr, rate {rate:,.1f} ev/s -> {bps/1e3:.2f} kbit/s = {bps*86400/8/1e6:.1f} MB/day')
    q = dk.event_budget(gcr, 14) * 86400 / 8; print(f'5 y raw L0 (quiet) {q*365*5/1e9:.1f} GB; x3 (L0+L1+L2) {3*q*365*5/1e9:.1f} GB')
    print('dead-time check SEP:', {k: round(v, 3) for k, v in ck.dead_time(gcr * 1000, 2e-6).items()})

@drill('R11.3', 'failure: 3-day delivery outage + SEP burst, backlog drain + FMEA')
def r113():
    gen = 44e6                                      # 44 MB/day quiet L0 from R11.2
    for cap in (100e6, 500e6, 2000e6):
        r = dk.backlog_drain(gen, cap, outage_days=3, burst_factor=100, burst_days=1)
        print(f'capacity {cap/1e6:.0f} MB/day -> backlog {r["backlog"]/1e6:.0f} MB, drain {r["drain_days"]:.1f} d')
    print(dk.fmea([
        ('CN->TH delivery', 'outage days', 'no quick-look; alarms late', 7, 5, 2, 'manifest heartbeat, age of newest packet', 'backlog queue, capacity x10 burst, priority HK first'),
        ('L1 calibration', 'wrong calib version', 'wrong fluxes published', 8, 4, 7, 'regression vs reference source runs', 'versioned calib, reprocess from immutable L0'),
        ('time correlation', 'OBT reset / drift', 'events mis-timed vs GOES/ACE', 7, 3, 6, 'epoch detector, cross-check onset times', 'per-epoch correlation, store OBT raw'),
        ('DB', 'disk full during SEP', 'ingest stops', 8, 3, 3, 'disk/queue lag alerts', 'durable log absorbs, retention tiers, object store'),
        ('merge', 'duplicate / bad frame kept', 'double counts', 6, 4, 5, 'count copies per key, CRC stats per source', 'merge_best keyed (apid,seq,obt)')]))

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
