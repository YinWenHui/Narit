---
type: topic
tags: [narit, exam, mock, practice]
sources: [kit-tmkit, kit-pipeline, kit-gnc, p-asr2026-full, p-job286]
updated: 2026-12-19
---
# Mock exam 2 (10 questions, 90 min): hands-on, solved with the kit
Links: [[LLM-Wiki/wiki/topics/exam-mock-1]] [[LLM-Wiki/wiki/topics/exam-day-workflow]] [[LLM-Wiki/wiki/topics/exam-ranking]]
Questions = Claude's guesses ‹U›. Every number below is real kit output (run 2026-12-19). Solver: `exam-kit/code/mock2_solve.py`.
Weak spots found by this mock and FIXED: (a) Welch `psd` gave wrong slow period (2560 s vs 7650 s) → new `tk.dominant_period`; (b) no one-call packet decoder with CRC + gap → new `pk.decode_hex`; (c) Poisson significance helper → `tk.poisson_significance`.

## Q1 (spectrum, 10 pts) Binned counts of an alpha peak given (bin centre ADC, counts), 6-ADC bins 2100–2274. Fit, report μ, FWHM, resolution.
`tk.fit_peak(centers, counts, model='gauss_bg')` → μ 2185.7 ADC, FWHM 55.9 ADC, resolution 2.56 %, χ²_red 0.66, AIC 161.9.
Plain `gauss` → χ²_red 3.78, AIC 186.4 → reject: flat background (~15 counts/bin) biases width up (FWHM 59.5). Say: "background term needed; AIC lower by 24". True values (synthetic): μ 2186, σ 24 → FWHM 56.5 ✓.

## Q2 (packets, 10 pts) Hex: `0101c029000b000003e8092e6d6a032ca1bf 0101c02b000b000003e9092f6d65032faf00`. Decode; layout >IhHH + CRC16.
`pk.decode_hex(hex)` → both APID 0x101 (257) TM, seq_flags 3 (unsegmented), length field 0x000b → 12 data bytes.
- pkt1 seq 41, CRC ok, values t=1000 s, temp 2350→23.50 °C, bus 28010→28.010 V, rate 812
- pkt2 seq 43 → **gap 1 (seq 42 lost)**, **CRC FAIL** → mark q_flag, do not use values (t=1001, 23.51 °C, 28.005 V, 815) for science; keep raw L0.
Hand method: bytes0-1 0x0101 → version 0, type 0 (TM), sec hdr 0, APID 0x101; bytes2-3 0xC029 → flags 11, count 0x029=41.

## Q3 (attitude, 8 pts) Commanded q_c=[0.9239,0,0,0.3827], measured q_m=[0.9063,0,0,0.4226] (scalar first). Pointing error? Euler?
`gk.q_angle_between` → 5.00°; Euler 3-2-1 yaw 45° vs 50° (pitch, roll 0). Error = 2·acos(|q_c·q_m|). State convention (scalar-first, Hamilton).

## Q4 (orbit + data, 8 pts) Lunar orbit 100 km, instrument 50 kbit/s. Period, orbits/day, data per orbit.
T = 2π√(a³/μ), a = 1837.4 km, μ_Moon 4902.8 → **117.8 min**, 12.23 orbits/day, 50e3·7067 s/8 = **44.2 MB/orbit** (~540 MB/day). If downlink only in 40 % of time, need ≥ 125 kbit/s link margin-free; else onboard compression/selection.

## Q5 (time series, 8 pts) 6 h of HK temperature at 10 s. Find the periodic component.
`tk.dominant_period(s, dt=10)` → **7651 s (2.13 h), amplitude 2.99 °C**, uneven sampling also OK (7650.5). Interpret: orbital thermal cycle (sun/shadow) — compare to orbit period; remove with `periodic_baseline` before anomaly detection.
Trap: Welch PSD (nperseg 256) → 2560 s (wrong); plain periodogram → 7200 s (bin-limited, only ~2.8 cycles). Explain resolution Δf = 1/T_span.

## Q6 (statistics, 6 pts) Background 2 counts/s; 15 counts observed in 3 s. Significant?
`tk.poisson_significance(15,2,3)` → μ=6, p = P(N≥15) = **1.4e-3 ≈ 3.0σ**. Naive (n−μ)/√μ = 3.67σ overstates (Gaussian approx bad at low counts). Not a 5σ detection; with trials (many 3-s windows/day) expect false triggers → require persistence (n consecutive bins) as in `onset_detect`.

## Q7 (ML eval, 8 pts) Scores for 1000 normal + 30 anomalous windows. AUC? Threshold for ≤0.1 % false alarms?
sklearn `roc_auc_score` → AUC 0.985; `roc_curve` threshold 3.21 at FPR ≤ 0.1 % → TPR 0.40. Message: high AUC ≠ usable at the operating point; ops choose by false alarms/day. Options: event-level persistence, combine detectors (votes), better features.

## Q8 (SQL, 8 pts) Find runs of ≥2 consecutive samples with temp > 30 °C (start, end, length, peak). Also 3-sample moving average.
```sql
WITH f AS (SELECT t, temp, (temp > 30) AS ool FROM hk),
g AS (SELECT t, temp, ool, t - ROW_NUMBER() OVER (PARTITION BY ool ORDER BY t) AS grp FROM f)
SELECT MIN(t) start_t, MAX(t) end_t, COUNT(*) n, MAX(temp) peak
FROM g WHERE ool = 1 GROUP BY grp HAVING COUNT(*) >= 2 ORDER BY start_t;
-- moving average + delta
SELECT t, temp, AVG(temp) OVER (ORDER BY t ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) ma3,
       temp - LAG(temp) OVER (ORDER BY t) dtemp FROM hk;
```
Test data [20,21,31,32,33,22,21,35,36,20] → (2,4,3,33.0), (7,8,2,36.0) ✓ (SQLite 3 window functions; same in PostgreSQL/MSSQL; t must be consecutive integers, else use ROW_NUMBER twice).

## Q9 (modeling, 8 pts) Peak position vs detector temperature (−10…30 °C). Model and correct gain drift.
`np.polyfit(T, peak, 1)` → slope −2.65 ADC/°C = **−0.121 %/°C** (true −0.12). Correct to 20 °C: peak·g(20)/g(T) → spread 31.4 → 1.9 ADC. Say: physics-simple linear first; only use ML (GBM/NN) if residual shows nonlinearity/hysteresis; validate on held-out temperature range.

## Q10 (design, 16 pts) Design a data warehouse for MATCH L0–L3 + dashboards.
E/M/A: Edge = packets (L0, immutable, object store + packet_log). Middleware = ingest (CRC, gap, dup), decode → L1 events (strip, ADC, time) → L2 calibrated (energy, PID, direction; carries calib_version) → L3 flux/spectra per time bin. Warehouse star schema: fact_event(t, det_layer, strip_x, strip_y, adc, energy, pid, calib_ver, quality), fact_hk(t, channel_id, value, q_flag), fact_flux(t_bin, species, E_bin, flux, err); dims: dim_time, dim_channel(limits, units), dim_calib(version, gain, offset, valid_from), dim_detector(layer, strip, status), dim_orbit(t, lat, lon, alt, sun/shadow). Partition by day; columnar (Parquet/ClickHouse/Timescale) for events; SQL for config/calib. App = dashboard (HK + rates + alerts), reprocessing jobs keyed by calib_version, API for scientists. Rules: never overwrite L0; reproducible versioned products; human approval on calibration release. ‹G› design; MATCH pipeline layers from ASR ‹V› (see S10).
