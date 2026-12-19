"""Round 1 (19 Dec): architecture design, medium. Run: python r01.py"""
from _drill import *
import design_kit as dk

@drill('R1.1', 'E/M/A telemetry monitoring for lunar particle detector: diagram + FMEA')
def r11():
    E = {'FEE': 'DSSD/BGO FEE + ASIC', 'FPGA': 'FPGA: trigger, ADC, onboard limit checks', 'OBC': 'Payload CPU: packetise HK 1 Hz + events, mass memory, safe-mode rule', 'RLY': 'Orbiter/relay downlink'}
    M = {'GS': 'Ground station: frames', 'ING': 'Ingest: CRC, seq-gap, dedupe, L0 archive (immutable)', 'Q': 'Durable queue (Kafka/NATS, replay)', 'CAL': 'L1 calibrate: ADC->eng units, versioned limits', 'TSDB': 'Time-series DB + object store'}
    A = {'RULE': 'Rule engine: limits, persistence, alarm grouping', 'ML': 'AI: robust-z, CUSUM drift, IForest multichannel', 'UI': 'Dashboard + alarm console (ack)', 'NOTE': 'Notify on-call (critical only)'}
    L = [('FEE','FPGA',''),('FPGA','OBC','events + HK'),('OBC','RLY','CCSDS TM, store-and-forward'),('RLY','GS','passes'),
         ('GS','ING',''),('ING','Q',''),('Q','CAL',''),('CAL','TSDB',''),('Q','RULE','HK stream'),('TSDB','ML','batch'),
         ('RULE','UI',''),('ML','UI','scores'),('RULE','NOTE','critical'),('UI','OBC','TC: mode change (2-step confirm)')]
    print(dk.mermaid_eam(E, M, A, L, 'R1.1 MATCH-like telemetry monitoring'))
    rows = [
     ('FPGA/ASIC','SEL latch-up (radiation)','current spike, loss of channels',9,4,3,'HK current limit onboard, <1 s','onboard power-cycle + log event; ground trend SEL rate'),
     ('Mass memory','overflow during missed passes','science data lost',7,4,4,'fill-level HK channel','size for 2 missed passes x2 margin; priority HK > science'),
     ('Link','missed/short pass, frame errors','gaps, late alarms',5,6,2,'seq-gap check, CRC','replay request, store-and-forward, onboard autonomy for critical'),
     ('Ingest','DB down during pass','data not stored',8,3,2,'queue lag metric','durable queue + immutable L0 file first; replay'),
     ('Calibration','wrong limit/calib version','false alarms or missed faults',7,3,7,'hard (silent)','versioned config, 4-eyes review, regression test on archived data'),
     ('AI detector','drift of normal (aging, season)','false alarms -> alarm fatigue',5,6,5,'FA/day KPI','periodic retrain, rules first, human ack'),
     ('Alarm system','alarm storm after reset','operator misses root cause',6,5,3,'alarm count/min','dependency grouping + hold-off (group_alarms)'),
     ('Clock','onboard time drift/jump','bad event times, coincidence errors',6,3,6,'time-correlation residual','periodic UTC correlation, monotonic check'),
     ('Sensor','stuck HK sensor','false "normal"',6,3,8,'stuck detector (n equal samples)','stuck_flags + redundant sensor compare')]
    print(dk.fmea(rows))

@drill('R1.2', 'store-and-forward sizing + worst-case alarm latency')
def r12():
    hk = 40*16 + 12*8 + 2*8            # 40 ch x 16 bit + CCSDS hdr+sec hdr (12 B) + CRC (2 B) per 1 s packet
    sci = 30 * 64 * 8                   # 30 events/s x 64 B (assumed)
    gen = hk + sci
    print(f'HK {hk} bit/s, science {sci} bit/s, total {gen/1e3:.2f} kbit/s, {gen*86400/8/1e6:.1f} MB/day')
    r = dk.store_forward(gen, passes_per_day=2, pass_min=90, downlink_bps=2e6, missed_passes=1, margin=2, ground_outage_h=4)
    print(r.report())
    assert r.drain_ok
    print('=> 15-min alarm requirement cannot be met through ground (worst %.1f h): critical protection must be ONBOARD (FPGA limit + safe mode); ground gives trending/diagnosis.' % (r.alarm_latency_s/3600))

@drill('R1.3', 'alarm storm after latch-up power cycle')
def r13():
    parent = {f'strip_{i}_occ': 'asic_A_I' for i in range(10)} | {f'temp_{i}': 'heater_I' for i in range(5)}
    parent |= {'asic_A_I': 'psu_5V', 'heater_I': 'psu_28V', 'psu_5V': 'psu_28V', 'bias_V': 'psu_28V'}
    al = [(0.2, 'psu_28V'), (0.5, 'psu_5V'), (0.6, 'asic_A_I'), (0.7, 'bias_V')] + [(0.8+0.1*i, f'strip_{i}_occ') for i in range(10)] \
         + [(1.5+0.05*i, f'temp_{i}') for i in range(5)] + [(1.6, 'heater_I'), (30.0, 'temp_3')]
    inc = dk.group_alarms(al, parent, window_s=5)
    for x in inc: print(f"incident root={x['root']} t0={x['t0']} children={len(x['children'])}")
    assert len(inc) == 2 and inc[0]['root'] == 'psu_28V' and len(inc[0]['children']) == 19
    # unordered arrival: child first, then root
    inc2 = dk.group_alarms([(0.1,'strip_1_occ'),(0.3,'asic_A_I'),(0.4,'psu_5V')], parent)
    print('child-first ->', inc2); assert len(inc2) == 1 and inc2[0]['root'] == 'psu_5V'
