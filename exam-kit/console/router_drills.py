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
 ('R9.1', 'Packets carry onboard time (CUC: 4 B seconds + 2 B fraction). Ground stamps earth-receive time (ERT); 60 % of packets wait in onboard/ground queues (0–10 s). The onboard oscillator drifts. Derive UTC for each packet to ≤ 2 ms.', {'S3', 'PKT'}),  # R9-R13 added 19 Dec 15:45Z, expected set before run
 ('R9.2', 'After an onboard reboot OBT restarts near 0. What breaks and how do you handle it?', {'PKT'}),  # R9-R13 added 19 Dec 15:45Z, expected set before run
 ('R9.3', 'Two stations deliver overlapping passes; the seq counter is 14-bit and wraps. Ingest without duplicates and report lost packets per APID in SQL.', {'STREAM', 'S6', 'PKT'}),  # R9-R13 added 19 Dec 15:45Z, expected set before run
 ('R10.1', 'Payload in a 100 km circular polar lunar orbit (R_Moon 1737.4 km, μ 4902.8 km³/s²). Period, longest eclipse, the β above which there is no eclipse, battery energy for a 15 W payload (assumed) at 30 % DoD, 90 % efficiency.', {'S12'}),  # R9-R13 added 19 Dec 15:45Z, expected set before run
 ('R10.2', 'Same orbit, direct-to-Earth X-band (8.45 GHz, 5 W, 6 dBi, 12 m ground dish, T_sys 100 K, 3 dB losses; all assumed). Fraction of each orbit with Earth in view, max data rate at apogee 405 500 km, worst-case daily volume with one 8 h station window.', {'S8', 'S12'}),  # R9-R13 added 19 Dec 15:45Z, expected set before run
 ('R10.3', 'Point the detector boresight (+Z body) to local zenith and keep the solar-panel normal (+X) as close to the Sun as possible. Give the quaternion, the Sun angle on the panel, and the pointing error if the measured attitude differs by a 0.8° rotation.', {'S12'}),  # R9-R13 added 19 Dec 15:45Z, expected set before run
 ('R11.1', 'Design the NARIT-side ground segment for MATCH on the CE-7 orbiter. Data reaches Thailand via CNSA ground stations; copies of the same frame can arrive from two stations and a later CNSA re-delivery. Draw E/M/A and explain how you get one clean copy.', {'S3'}),  # R9-R13 added 19 Dec 15:45Z, expected set before run
 ('R11.2', 'Size data rate and 5-year storage. Quiet GCR vs a big solar particle event.', {'S8', 'S6'}),  # R9-R13 added 19 Dec 15:45Z, expected set before run
 ('R11.3', 'CNSA delivery stops for 3 days, then a 1-day SEP at ×100 volume arrives in the backlog. How long to recover, and what are the top risks?', {'STREAM', 'S3', 'S8'}),  # R9-R13 added 19 Dec 15:45Z, expected set before run
 ('R12.1', "A Grafana panel shows hourly temperature computed as the average of the 1-minute averages. During a 15-min link dropout only 1 in 10 samples arrived (and it was a warm period). What's wrong, and design rollups that stay exact, including late data.", {'S6'}),  # R9-R13 added 19 Dec 15:45Z, expected set before run
 ('R12.2', 'A `latest` table feeds dashboard tiles; two ingest workers write out of order. Make it correct.', {'STREAM', 'S6'}),  # R9-R13 added 19 Dec 15:45Z, expected set before run
 ('R12.3', 'Store MATCH-like detector events (t, layer, strip x/y, ADC; 200 k events/h here) in a document DB. Design the document, check size limits, compare with relational for a filtered histogram.', {'S6'}),  # R9-R13 added 19 Dec 15:45Z, expected set before run
 ('R13.1', 'In a solar particle event MATCH data arrive ×1000 (≈ 7,500 ev/s, from R11.2). The writer commits each event. What breaks, and redesign it.', {'STREAM'}),  # R9-R13 added 19 Dec 15:45Z, expected set before run
 ('R13.2', 'New calibration v2 must be applied to a month of L1 while the API keeps serving v1. Users must never see a mix; rollback must be instant.', {'STREAM', 'S6'}),  # R9-R13 added 19 Dec 15:45Z, expected set before run
 ('R13.3', "Operators' browsers drop the SSE stream (Wi-Fi, laptop sleep). On reconnect they must not miss alarms.", {'STREAM', 'WEB'}),  # R9-R13 added 19 Dec 15:45Z, expected set before run
 ('R15.1', 'No labels in flight. After a thermal change the detector gain slowly drifts. How does the ground AI system notice that its model/calibration is stale and trigger retraining?', {'S9', 'AIROLE', 'S1'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
 ('R15.2', 'Onboard particle ID (e / p / α) from ΔE–E on an FPGA with no floating point. α is rare (3 %, assumed). Build and export the classifier.', {'S9', 'AIROLE', 'S5'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
 ('R15.3', 'Downlink allows only 10 % of events. 0.5 % are scientifically interesting (rare). How do you choose what to send?', {'S9', 'AIROLE', 'STREAM'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
 ('R16.1', 'Define a compact zero-suppressed event format for MATCH (7 layers × 16 ch, 14-bit ADC) and write encoder + decoder that survives corruption.', {'PKT'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
 ('R16.2', 'Reconstruct particle direction from 4 DSSD layers (L1, L2 top; L6, L7 bottom; 8 strips × 4 mm; z spacing assumed 0/−1/−6/−7 cm). Two layers have an extra noise hit.', {'S4', 'S5'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
 ('R16.3', 'Write the ground-side telecommand verification: acceptance in 5 s, execution in 30 s, retries without double execution.', {'STREAM', 'PKT'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
 ('R17.1', 'Operators get raw downlink as hex or .bin. Build an offline page that decodes CCSDS packets (APID, seq, CRC-16, gaps, duplicates, HK/science fields) without freezing the UI, and prove it matches the ground software.', {'WEB', 'PKT'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
 ('R17.2', 'The page must keep the last decoded pass after a browser reload (no server).', {'WEB'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
 ('R17.3', 'Link the HK plot and the packet table: select a time range on the plot, table shows only that range; show UTC and Bangkok time.', {'WEB', 'S2'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
 ('R18.1', 'The quiet trigger rate is ~1 ev/s. A 30 % trigger loss starts at t = 3 h. Detect it fast with < 1 false alarm per month.', {'S1'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
 ('R18.2', '16 SiPM bias currents of one BGO layer follow temperature (lunar day ±10 °C + orbit). One SiPM starts drifting +1 %/day on day 4. Detect it without temperature false alarms.', {'S1'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
 ('R18.3', 'Count rate jumps ×10. Real solar particle event or a noisy layer?', {'S1', 'S5'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
 ('R19.1', 'Three alpha lines (Pu-239 5.157, Am-241 5.486, Cm-244 5.805 MeV; energies from memory ‹U› check NNDC) at ADC 2055.2 ± 0.3, 2186.1 ± 0.25, 2313.9 ± 0.4. Fit the calibration, decide linear vs quadratic, and give the energy uncertainty at ADC 2186 and ADC 1000.', {'S4'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
 ('R19.2', 'In lunar orbit the quiet trigger rate is ~1/s, mostly GCR. How do you check the energy scale in flight, and how long does it take?', {'S4'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
 ('R19.3', 'Detector temperature swings ±25 °C over each 117.8-min orbit (assumed) and gain changes −0.2 %/°C. Show the effect and correct it.', {'S1', 'S4'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
 ('R20.1', "A payload firmware update adds two HK fields (same APID). Old and new packets both arrive (re-deliveries). Decode both and don't lose anything unknown.", {'PKT'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
 ('R20.2', 'Science packets ~1/s (quiet trigger ≈ 1 ev/s). Some passes arrive days late. Decide each day whether daily L2 can be released.', {'S6', 'STREAM'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
 ('R20.3', 'Calibration v3 for strip 7 was wrong between t0 and t1. Which published products must be corrected?', {'S6'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
 ('R21.1', 'A 100 km circular polar lunar orbit. Propagate 28 days with (a) two-body, (b) + lunar J2 (2.03e-4, from memory ‹U›), (c) + Earth third body. How does periapsis change, and what does that tell you about orbit maintenance?', {'S12'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
 ('R21.2', 'X-band 8.45 GHz downlink from that orbit. Doppler range and rate over one orbit; light time; how to time-tag detector events.', {'S12', 'S8'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
 ('R21.3', 'I = 25 kg m², wheel torque 10 mNm, rate limit 1 °/s (assumed). Slew times for 10/90/180°. A 0.4 Nms wheel sees a 2 µNm secular torque: saturation time and how to desaturate at the Moon.', {'S12'}),  # R15-R21 added 19 Dec 17:45Z, expected set before run
]
if __name__ == "__main__":
    ok = 0
    for rid, q, exp in CASES:
        r = route(q); got = r['best']['id']; p = got in exp; ok += p
        if not p: print(f"MISS {rid} got {got} (2nd {r['second']['id'] if r['second'] else '-'}) want {exp}: {q[:60]} hits={r['hits']}")
    print(f"{ok}/{len(CASES)} drill questions routed correctly")
