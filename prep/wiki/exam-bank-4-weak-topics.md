---
type: topic
tags: [narit, exam, bank, timed, detector, ccsds, streaming]
sources: [kit-tmkit, kit-pipeline, kit-bank, kit-calc, g]
updated: 2026-12-19
---
# Timed bank batch 4: weak topics from the drills (detector signals, CCSDS pipeline, back-end streaming), 17 Qs
Links: [[LLM-Wiki/wiki/topics/exam-bank-rubric]] [[LLM-Wiki/wiki/topics/exam-bank-2-signal-physics-db]] [[LLM-Wiki/wiki/topics/exam-s4-detector-signal]] [[LLM-Wiki/wiki/topics/exam-s3-pipeline]]
No overlap with drills R1–R9 (exam-kit/drills/USED.md) or bank B1–B10. Questions = guesses ‹U›; numbers in questions are GIVEN/assumed. Outputs real: `exam-kit/bank/solve_b4.py` 17/17 PASS (2026-12-19).

## Detector signals
### B11.1 (10 min, 12 pts) Pedestal drifts with temperature over the orbit
EN: 32 strips, pedestals drift up to ±15 ADC over a 2 h orbit, noise 3 ADC. Static pedestal from the first 10 min vs a tracked pedestal.
TH: pedestal ของแต่ละ strip เลื่อนตามอุณหภูมิในรอบวงโคจร จงเปรียบเทียบ pedestal คงที่ กับ pedestal ที่ติดตามตลอดเวลา
Solution: per strip `tk.kalman1d(adc[:,i], q=0.01, r=9, gate=4)`; the gate skips real hits. Residual rms **7.66 → 2.93 ADC**, fake hits >5σ **159 → 0**. Real systems: pedestal from random/no-hit triggers per orbit + temperature model.
Kit bug found + fixed: `kalman1d` started from z[0]; if the first sample is a hit, the gate rejects every later sample and the filter never recovers. Now starts from the median of the first 20 (`lite.py` mirrored).

### B11.2 (8 min, 10 pts) Strip crosstalk
Single-hit events: median ratio neighbour/hit → i+1 **0.0601** (true 0.06), i−1 **0.0398** (0.04). Build X (tridiagonal), unfold `np.linalg.solve(X, m)` → neighbour signal 10.8 → 1.6 ADC. Say: crosstalk biases cluster size, centroid and ΔE.

### B11.3 (10 min, 12 pts) Gain equalisation, 32 strips, one alpha line
`[tk.fit_peak(a, 'gauss', bins=60) for a in strips]` → relative gains (spread 3.2 %, corr. with truth > 0.98); scale each strip by mean/μ_i → summed-peak resolution **5.67 % → 1.92 %**. 32 fits 0.25 s.
Kit bug found + fixed: `fit_peak` start values came from the single highest bin; with 400 events in 60 bins, 4/32 fits diverged (μ off by up to 150 %). Now uses a [¼,½,¼]-smoothed histogram for start values: 0/160 bad in a 5× repeat.

### B11.4 (8 min, 10 pts) ASIC threshold scan (S-curve)
Efficiency = ½·erfc((thr−μ)/(√2σ)). `tk.scurve_fit(thr, k, N)` (new) → μ **29.94 DAC** (true 30), σ **2.98 DAC** (true 3). With 0.1 fC/DAC (given): ENC = 0.298 fC × 6241.5 = **1861 e⁻** → 6.7 keV σ, **15.9 keV FWHM** in Si (3.62 eV/pair ‹G›).

### B11.5 (6 min, 8 pts) Resolution budget (quadrature)
At 5.486 MeV: statistics 2.355√(F·w·E) = 3.6 keV (F 0.115, w 3.62 eV ‹G›); electronics 15.9 keV (B11.4); dead layer 15 and source 30 keV (given). Total `ck.quadrature(...)` = **37.3 keV = 0.68 %**. A measured ~3 % class resolution (MATCH Hyper-EMG values, see S10 ‹V›) means other terms dominate (source/geometry/readout): find them before tuning ML.

### B11.6 (6 min, 6 pts) Rate-dependent peak shift
Linear fit peak vs rate → **−3.96 ppm per cps**, −2.0 % at 5000 cps (baseline shift / pile-up). Correct per time bin using the measured rate; keep it in calibration metadata.

## CCSDS pipeline
### B12.1 (6 min, 6 pts) CUC time → UTC
`2F3A1B40 8000`: coarse 792 337 216 s + fine 0x8000/65536 = 0.5 s; epoch 2000-01-01T12:00 (given) → **2025-02-09T01:40:16.5**. `pk.cuc_decode` (drill R9) + `cuc_encode` round-trip. Say: TAI vs UTC differ by 37 s (leap seconds) ‹G›.

### B12.2 (12 min, 15 pts) Packets spanning transfer frames (First Header Pointer)
40 variable-length packets → 64-byte frame data fields with FHP (`pk.packets_to_frames`, new). `pk.frames_to_packets` (new): all frames → 40/40 identical; frame 5 lost → 37 good packets, 0 corrupted, 77 bytes dropped, resync at the next FHP. Rule: never join data across a frame-count gap; FHP = 0x7FF means "no packet starts here". Starting reception mid-packet (frames[1:]) → 39 valid packets: the decoder starts unsynchronised and acquires at the first FHP (fix after code review, 2026-12-19).

### B12.3 (5 min, 6 pts) Idle packets and efficiency
APID 0x7FF = idle ‹G›. 70 packets, 20 idle removed, payload efficiency 30.1 % (short HK packets pay 8 B header+CRC per 10 B payload → batch samples per packet).

### B12.4 (6 min, 6 pts) BER → PER
PER = 1 − (1 − BER)^(8N): 1024 B at BER 1e-6 → **0.82 %**; PER 1e-3 needs BER **1.22e-7**; undetected after CRC-16 ≈ 1.2e-7 per packet (`ck.per_from_ber`, `ck.ber_for_per`).

### B12.5 (6 min, 8 pts) Lossless compression of events
20 000 events (t µs, ADC, strip). zlib on rows ×2.07; delta-time + column-wise + zlib **×2.88**, round-trip exact. Onboard standard: CCSDS 121.0 Rice/adaptive entropy coder ‹G›. Never lossy on L0.

## Back-end streaming
### B13.1 (8 min, 8 pts) Backpressure
Producer 2000/s, consumer 1500/s, queue 10 000 → full at **20 s**, then 500/s dropped (20 000 in 60 s). Policies: block upstream (archive path), drop-oldest/conflate (live view), spill to disk + scale consumers.
### B13.2 (8 min, 10 pts) Slow WebSocket client
`sk.ConflatingQueue` (new): 5 channels × 100 updates → slow client drains **5 items, all latest**; backlog never > 5. Archive consumers must not conflate.
### B13.3 (6 min, 6 pts) Streaming p95 in bounded memory
`sk.HistQuantile(0,100,1000)` over 1e6 values in 100 chunks → 38.755 vs exact 38.758 (≤ 1 bin). Name t-digest / HDR histogram ‹G›.
### B13.4 (5 min, 6 pts) Little's law sizing
2000 ev/s × 3 ms per event / 0.7 target utilisation → **9 workers**; 200 ms latency → 400 in flight.
### B13.5 (8 min, 10 pts) Alert suppression that keeps escalations
`sk.AlertSuppressor(300)` (new): emits first WARN, CRIT escalation, a different channel, the repeat after the window, CLEAR, and the new episode; 2 suppressed.
### B13.6 (8 min, 10 pts) asyncio ingest with size/time batching
`asyncio.Queue(maxsize=500)`, flush at 100 items or 50 ms idle → 12 batches (100,100,50 …), sum 1000, none > 100. Bounded queue = backpressure for free.
