"""Drill questions (exam-kit/drills/DRILL-LOG.md R1-R8) as router cases. Expected routes set BEFORE running the router.
Run: python router_drills.py"""
from router import route
CASES = [
 ('R1.1', 'Design a telemetry monitoring system for a lunar particle detector (MATCH-like) on an orbiter: 40 HK channels at 1 Hz + science events; downlink only via 2 relay passes/day of 90 min. Give an Edge/Middleware/Application diagram and a failure-mode table (≥6 modes, S/O/D, RPN, mitigation).', {'S1', 'S3'}),
 ('R1.2', 'HK 40 ch × 16 bit @1 Hz in 1 packet/s (12 B header + 2 B CRC), science 30 events/s × 64 B (assumed). 2 passes/day × 90 min at 2 Mbit/s. Size onboard memory for 1 missed pass with 2× margin; does each pass drain the backlog; ground queue for a 4 h DB outage; worst-case alarm latency to ground. Requirement: critical alarm seen ≤ 15 min.', {'S3', 'S8'}),
 ('R1.3', 'After a latch-up power cycle, 25 channels alarm within 2 s. How should the middleware avoid 25 pages to the operator? Show logic.', {'S1', 'S3'}),
 ('R2.1', "A dashboard query on `hk_sample(channel_id, t, value)` (2.6 M rows here; 500 M in ops) takes seconds: `... JOIN channel c ... WHERE c.name LIKE '%temp_3%' AND datetime(s.t,'unixepoch') >= datetime(?) GROUP BY minute`. Diagnose and fix.", {'S6'}),
 ('R2.2', 'Per-strip calibration changes; on 10 Dec a retroactive correction from 1 Dec was found. Design a schema that (a) reproduces energies exactly as published on 5 Dec and (b) gives best current energies.', {'S6'}),
 ('R2.3', '40 ch @1 Hz for 10 years: storage with raw 90 d, 1-min 2 y, 1-h forever?', {'S6', 'S8'}),
 ('R3.1', 'HK frames from two ground stations reach the ingest service out of order (normally 0–90 s late, 2 % replayed 200–400 s late). Produce correct 1-minute min/mean/max per channel for the live dashboard. Explain your windowing and what happens to late data.', {'S3', 'STREAM'}),
 ('R3.2', 'The consumer that writes telemetry from the message log to the DB crashes mid-batch. Guarantee no loss and no duplicates.', {'S3', 'STREAM'}),
 ('R3.3', '`GET /telemetry?channel=&start=&end=` for 30 days at 1 Hz (2.6 M points) is slow and crashes the browser. Redesign.', {'WEB', 'S3', 'STREAM'}),
 ('R4.1', 'MATCH-like payload sends 2000 events/s (layer, strip x, strip y) to the browser over SSE/WebSocket. Show a live hit map for 2 layers × 32×32 strips (assumed) that stays smooth, highlights hot strips, and shows strip id on hover. Explain why your design does not freeze the page.', {'WEB'}),
 ('R4.2', 'Plot the count rate for the last 10 minutes forever without memory growth; warn when data stops.', {'WEB'}),
 ('R4.3', 'Operators get alarm fatigue. Specify and implement alarm states for the console.', {'WEB', 'S1'}),
 ('R6.1', 'Downlink is a raw byte stream of fixed 64-byte frames, each after the sync marker 0x1ACFFC1D, last 2 bytes CRC-16/CCITT. The stream has garbage bursts, bit errors and a false marker inside data. Write a function that returns all good frames and recovers sync.', {'PKT'}),
 ('R6.2', 'One ground pass can send 20 kB. Queue holds alarms, HK, science with priority and deadline. Write the scheduler.', {'S3', 'STREAM', 'PKT'}),
 ('R6.3', 'Write a simulator that applies 2 µs dead time to event timestamps and check it against theory at 200 kcps.', {'S4', 'PULSE'}),
 ('R5.1', 'A 12-input autoencoder (12-8-3-8-12, ReLU) detects broken correlations in HK. Can it run on the payload MCU (50 MHz, ~0.5 MAC/cycle, a few kB RAM)? Quantize to int8 and show the accuracy cost.', {'S9', 'AIROLE'}),
 ('R5.2', 'You have only 2 days of nominal anomaly scores at 1 Hz (heavy-tailed). Ops want ≤ 1 false alarm per 30 days. Set the threshold and justify.', {'S1', 'S9'}),
 ('R5.3', '40 HK channels, only 50 nominal samples to train a Mahalanobis detector. What goes wrong and what do you do?', {'S1', 'S9'}),
 ('R7.1', 'Si detector leakage current doubles every ~7 °C and swings with the orbit. A +30 % current rise happens in the cold phase and stays inside the limits (0.5–6 nA). Detect it and plot.', {'S1', 'S2'}),
 ('R7.2', 'Count rate has huge SAA peaks (×60) every few orbits. A real 400 cps event happens away from SAA. Build a detector that ignores SAA but catches the event.', {'S1'}),
 ('R7.3', 'k = 3σ alarms at 1 Hz give too many false alarms. Compare single-sample vs N-of-M, theory and simulation, and the delay for a 2σ step.', {'S1'}),
 ('R8.1', 'Digitised charge-preamp output (rise 10 samples, decay τ = 500 samples, white noise). Extract pulse amplitude with better resolution than "max minus baseline". Why is pole-zero correction needed?', {'S4', 'PULSE'}),
 ('R8.2', 'At high rate (pile-up fraction ~34 % expected for window 140 samples), two amplitudes 1.0 and 0.6 show a false sum peak at 1.6. Detect and reject pile-up.', {'S4', 'PULSE'}),
 ('R8.3', 'Am-241 spectrum: main line 5.486 MeV and 5.443 MeV line (~13 %/85 %, from memory ‹U› check NNDC) overlap (σ = 9 ADC, 2.5 keV/ADC). Fit correctly and give resolution.', {'S4', 'PULSE'}),
]
if __name__ == "__main__":
    ok = 0
    for rid, q, exp in CASES:
        r = route(q); got = r['best']['id']; p = got in exp; ok += p
        if not p: print(f"MISS {rid} got {got} (2nd {r['second']['id'] if r['second'] else '-'}) want {exp}: {q[:60]} hits={r['hits']}")
    print(f"{ok}/{len(CASES)} drill questions routed correctly")
