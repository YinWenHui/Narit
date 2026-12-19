---
type: topic
tags: [narit, exam, bank, timed, fdir, plot, pipeline]
sources: [kit-tmkit, kit-pipeline, g]
updated: 2026-12-19
---
# Timed bank batch 1: T1 anomaly/FDIR, T2 plot from values, T3 ground pipeline (18 Qs)
Links: [[LLM-Wiki/wiki/topics/exam-bank-rubric]] [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-s1-anomaly-fdir]] [[LLM-Wiki/wiki/topics/exam-s2-telemetry-plot]] [[LLM-Wiki/wiki/topics/exam-s3-pipeline]]
Questions = Claude's guesses ‹U›, harder than mock 1–3 and qbank-short (no repeats). Data synthetic. Every number below = real output of `exam-kit/bank/solve_b1.py` (run 2026-12-19, 18/18 PASS). Time = target to finish incl. writing. Rubric code: see exam-bank-rubric (C=concept, M=method, R=result, I=interpretation, P=presentation).

## T1 Anomaly detection / FDIR

### B1.1 (10 min, 12 pts) Redundant sensors drift
EN: Three thermistors TA, TB, TC on one panel (1 Hz, 1200 s, orbit cycle 200 s, ±8 °C). One sensor slowly degrades. Detect, isolate which one, give detection delay.
TH: เทอร์มิสเตอร์ 3 ตัวบนแผงเดียวกัน ตัวหนึ่งค่าค่อย ๆ เพี้ยน จงตรวจจับ ระบุตัวที่เสีย และบอกเวลาที่ใช้ตรวจจับ
Solution: analytical redundancy. Residuals rAB=TA−TB, rAC, rBC cancel the orbit cycle. Standardise with first 600 s, `tk.cusum(r/sd, target=0, k=0.5, h=8)`. Alarms: AB 729 s, BC 733 s, AC none → B is in both alarming pairs, A–C quiet → **B faulty**. Drift began 700 s → delay 29 s at 0.29 °C error (0.01 °C/s ramp).
Point: single-channel detectors on TB fight the 16 °C orbit swing; pair residuals remove common-mode physics (same idea as parity-space FDI ‹G›). Needs ≥3 sensors to isolate (2 only detect).
Trap: forgetting to standardise (kit `cusum` with target uses sd=1 unless `sd=` given; fixed doc + `sd` arg 2026-12-19).

### B1.2 (5 min, 8 pts) Threshold from a false-alarm budget
EN: 50 channels at 1 Hz, ops accept 1 false alarm/day total. Gaussian noise. Threshold k (σ)? With 3-consecutive persistence?
TH: 50 ช่อง 1 Hz ยอมให้แจ้งเตือนผิดได้ 1 ครั้ง/วัน ต้องตั้ง threshold กี่ σ ถ้าต้องเกิน 3 ครั้งติดกัน?
Solution: p = 1/(86400·50) = 2.31e-7 per sample; two-sided k = Φ⁻¹(1−p/2) = **5.17σ**. Persistence 3 (independent samples): p₁³ = p → p₁ = 6.1e-3 → **k = 2.74σ**. Simulation 50 channel-days at 2.74σ: 0 alarms (budget 1).
Point: persistence trades delay (+2 s) for a much lower threshold → catches smaller faults. Caveat: autocorrelated noise breaks independence → verify on real data.

### B1.3 (6 min, 8 pts) Point metrics hide missed events
EN: 1000 samples, true events [100–149], [500–509], [800]. Detector flags all of 100–149 plus 5 isolated points. Compute point P/R/F1 and event recall. Which do you report?
Solution: `tk.metrics` → P 0.909, R 0.820, F1 0.862. `tk.event_metrics` → caught 1/3, event recall 0.33, 5 false-alarm events. Report event recall, detection delay, false alarms/day; point metrics are dominated by long events (point-adjust inflates further ‹G›).

### B1.4 (12 min, 15 pts) Write FDIR logic: 2-of-3 vote + persistence + isolation
EN: Three current sensors on one load, limit 1.5 A. Write code: isolate a sensor that disagrees with the median by > 0.2 A for 5 samples; trip the LCL when ≥2 of 3 healthy sensors exceed the limit for 3 samples. Test: sensor 2 offset +0.6 A from t=30, real over-current t=80–83, glitch on sensor 0 at t=50.
TH: เขียนโค้ด FDIR โหวต 2 ใน 3 + persistence + แยกเซนเซอร์ที่เสีย
Solution (function `fdir` in solve_b1.py, 20 lines): log = [(34, ISOLATE sensor 2), (82, RECOVER trip LCL + power-cycle)]. Glitch ignored (persistence), faulty sensor not allowed to vote after isolation, real fault caught 2 s after onset (persist 3).
Rubric extras: state machine diagram (NOMINAL → SUSPECT → ISOLATED/RECOVERY), log every action, ground can override.

### B1.5 (6 min, 8 pts) Detect a 1σ mean shift
EN: Bus current 1.20 A, σ 0.05 A, +0.05 A step at t=300 of 600. Compare z>3, CUSUM, EWMA.
Solution: z>3 first alarm +100 s (luck), CUSUM (k 0.5, h 5) **+12 s**, EWMA (λ 0.1, L 3) **+11 s**; 0 false alarms before the step for all. Shewhart (z) is for big spikes; CUSUM/EWMA for small persistent shifts.

### B1.6 (4 min, 6 pts) Science event or instrument fault?
EN: Count rate jumps 8×. How do you decide SEP (keep) vs noisy channel (fault)?
Solution rule table: ≥2 layers up AND coincidence rate up AND HK current flat → science (SEP/GCR change), alert scientists; one layer up, coincidences flat → noisy strip: mask, raise threshold, alert ops; current/voltage abnormal → power FDIR; else human review. Cross-check with public space-weather (GOES proton flux) ‹G›.

## T2 Plot from given values

### B2.1 (8 min, 10 pts) Messy table: bad tokens, gap, spike
EN: Ten rows `time,temp_C,bus_V` with `---`, `NaN`, a 7 s gap and a 48.5 °C value. Plot correctly and report problems.
Solution: `df = tk.parse_values(TEXT)` (fixed 2026-12-19: `---` → NaN, time parsed on pandas 3); `tk.find_gaps(df,'2s')` → gap 10:00:05→10:00:12 (7 s); `tk.resample_fill(df,'1s',max_gap='5s')` interpolates the 1-sample holes but leaves 6 NaN in the gap (do not invent data); MAD flags 10:00:14 (48.5 °C, single sample → glitch). Plot `out/bank/b21.png`.
Kit bug found + fixed: before, `parse_values` left `temp_C` as text (not plotted, no error) and on pandas ≥3 did not parse time.

### B2.2 (6 min, 6 pts) Dual axis + eclipse shading
`tk.plot_dual(t, T, P, 'temp [C]', 'solar power [W]', shade=[(2000,4100)])` (new). Points: two units → two axes, shaded eclipse, legend, time units.

### B2.3 (6 min, 6 pts) Spectrum with log y and energy axis
`ax.hist(adc,300,histtype='step'); ax.set_yscale('log'); ax.secondary_xaxis('top', functions=(lambda a:g*a+o, lambda e:(e-o)/g))`. Log y shows tails + background; top axis gives MeV without re-binning.

### B2.4 (8 min, 10 pts) Heater → temperature lag and time constant
EN: Heater 5 W square wave (600 s on/off), temperature at 1 Hz. Find delay, time constant, gain.
Solution: `tk.xcorr_lag(P, T, 400)` → 63 s (lag depends on input shape; sine theory atan(ωτ)/ω = 84 s). Physical answer: step fit T0+ΔT(1−e^(−t/τ)) → **τ 89.4 s (true 90), ΔT 10.0 °C, gain 2.0 °C/W**. Report τ, not the xcorr lag.

### B2.5 (5 min, 6 pts) Raw hex → °C with polynomial calibration
`x=int('0A3C',16)=2620; T=−60+0.03x+1e-6x²` → 25.464 °C; series 25.46 … 26.81 °C. State the calibration source and valid range.

### B2.6 (3 min, 4 pts) Critique a bad plot
No units/UTC, no limits, line across a data gap, auto-zoom exaggerates 0.02 V noise, anomalies not marked, no legend/source, rainbow colours.

## T3 Ground data pipeline

### B3.1 (10 min, 12 pts) Two ground stations, overlap, seq wrap
EN: Station A misses one packet; station B overlaps. Counter wraps 16383→0. Merge without duplicates, in order.
Solution: `out = pk.decode_hex(hexA+hexB)` → copies from B flagged `dup` (4), seq 2 flagged `late` (fills A's gap), gap never 16383; `pk.dedupe_order(out)` → 16380,16381,16382,16383,0,1,2,3,4,5. Identity = (APID, seq, payload/time), not seq alone.
Kit bug found + fixed: `decode_hex` reported a duplicate as gap 16383 and a late packet as gap ~16378 → added unwrap (`useq`), `dup`, `late`.

### B3.2 (5 min, 6 pts) Seq audit
`pk.seq_check([16380,16381,16383,0,1,1,3,2])` → lost [16382], dup [1], out_of_order [2]. Rule: unwrap with half-range (±8192).

### B3.3 (8 min, 10 pts) Reassemble segmented packets
seq_flags 01 first, 00 continuation, 10 last, 11 unsegmented ‹G› (CCSDS 133.0-B; not re-read today). `pk.reassemble(stream)` (new) → 768-byte frame from seq 10–12, complete; with middle segment lost → seqs [10,12] complete=False (keep, flag, do not use for science).

### B3.4 (6 min, 8 pts) Onboard time → UTC
Five time-correlation pairs. `np.polyfit(obt, utc, 1)` → UTC = 1.000007505·OBT − 1000.007 → **clock drift 7.5 ppm** (0.65 s/day), max residual 1.6 ms. Apply to every L1 timestamp; store correlation version.

### B3.5 (6 min, 8 pts) Idempotent ingest
`PRIMARY KEY(apid, obt, seq)` + `INSERT … ON CONFLICT DO NOTHING` → 3 replays still 10 rows (SQLite tested). MSSQL: `MERGE` or `IF NOT EXISTS`. Why: crash recovery + 2 stations + reprocessing must not double count.

### B3.6 (5 min, 6 pts) Throughput: 100 k packets
`pk.decode_hex` 0.65 s (was 1.54 s before table CRC); new `pk.decode_fixed_np(blob,'>IhHH')` 0.008 s for fixed-length packets (vectorised header + CRC). Say: profile first, vectorise or move to C#/Rust, stream in chunks, parallel per APID.
