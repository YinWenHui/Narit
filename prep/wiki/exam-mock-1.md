---
type: topic
tags: [narit, exam, mock, practice]
sources: [kit-tmkit, p-asr2026-full, p-lsens-full, p-match, p-pr260824, p-news250830, p-align-pos]
updated: 2026-12-19
---
# Mock exam 1 (12 questions, 90 min) with model answers
Links: [[LLM-Wiki/wiki/topics/exam-day-workflow]] [[LLM-Wiki/wiki/topics/exam-ranking]]
Questions written by Claude as a guess ‹U›. Answers produced with the kit; code outputs are real (run 2026-12-19).

## Q1 (facts, 5 pts) What is CE-7 MATCH? Mission, platform, purpose, detectors, partners, status.
A: Moon-Aiming Thai-Chinese Hodoscope, a space-weather particle detector on the Chang'e-7 **orbiter** (~200 km lunar orbit, ~2 h period) ‹V›. Measures p 25–100 MeV, α 60–400 MeV, e 1–120 MeV ‹V›. DSSD tracks position/ΔE; BGO calorimeter measures residual energy; PID via ΔE–E ‹V›. Built by NARIT + Mahidol with Chinese partners (CNSA, CLEP, DSEL, NSSC, CIOMP, IMP, Jilin U) ‹V›. Delivered to NSSC Beijing 2025-08-29; CE-7 launch postponed to 2027 ‹V›. Source: NARIT MATCH page, ASR 77 (2026).

## Q2 (concept, 8 pts) Onboard vs ground processing for a lunar particle detector: trade-offs.
A: Onboard (FPGA/MCU): trigger, coincidence, pedestal subtraction, zero suppression, compression, HK limit checks → saves downlink, fast reaction; limited by power, rad-hard compute, SEU (MATCH uses TMR in FPGA ‹V›), verification, hard to update. Ground: full calibration (Hyper-EMG fits), PID, flux/spectra, anomaly detection, reprocessing with new calibration; limited by latency and data volume. MATCH today: ground-based processing, modular 4-layer software designed to extend toward near-real-time ‹V›. Recommendation: deterministic rules onboard + ML/statistics on ground; small verified models onboard later.

## Q3 (data + plot, 12 pts) 20 HK samples (1 Hz) given: temp_C, bus_V, current_A. Limits temp −10…30 °C, bus 27–29 V, current 0–1.5 A. Plot, find anomalies, interpret.
Kit output (`detect_all(..., detrend=5, stuck_n=5)` + `stuck_frame`):
- temp_C: t=7 35.2 °C → limit + MAD + IQR; single sample then back to trend → **glitch / SEU / bad sample**, not thermal.
- bus_V 26.10/26.05 V and current_A 1.85/1.86 A at t=10–11 **together** → load over-current with voltage sag → suspect short or **single-event latch-up**; FDIR action: current limiter / power-cycle the unit, log event.
- t=14–19 all three channels constant together (`stuck_frame`) → **whole HK frame repeated** → telemetry/packetiser/OBC freeze, not 3 sensors failing at once; check packet sequence counter.
Plot: `exam-kit/out/mock_q3.png`. Lesson learned while testing: for short quantised data use resolution floor on MAD (now built in) and set stuck_n above normal repeat length.

## Q4 (ML metrics, 6 pts) Detector flags 40 windows; 30 are real anomalies; dataset has 50 real anomalies in 5000 windows. Precision, recall, F1, FPR?
A: TP 30, FP 10, FN 20, TN 4940. P = 0.75, R = 0.60, F1 = 2·0.75·0.6/1.35 = 0.667, FPR = 10/4950 = 0.20 %.

## Q5 (design, 15 pts) Design an AI-assisted health-monitoring system for MATCH.
A (E/M/A): Edge: FPGA/MCU limit checks (T, V, I), self-test in Standby mode, auto-transition to Storage on malfunction ‹V›, HK every 1 s ‹V›. Middleware: decode RS-422/packets → time-series DB (narrow table), CRC + sequence-gap checks, calibrated eng. units, versioned limits. Application: per-channel robust z on detrended residual (spike), CUSUM/rolling-mean vs orbital baseline (drift, 2 h period), multivariate PCA/IForest (V–I inconsistency), stuck/frame-freeze detector, per-strip pedestal/gain/occupancy trends (paper future work ‹V›); alert with plot + suggested action; operator ack; monthly retrain on new normal; metrics: event recall, detection delay, false alarms/day. Risks: few labelled faults (inject synthetic faults), science bursts (SEP) mistaken for faults (cross-check HK), drift of "normal" (retrain), operator trust (explainable rules first).

## Q6 (code, 10 pts) From event timestamps, compute count rate and detect an SEP onset.
A: `c, r, e = rate_from_events(t, dt=5); i, mu, sd = onset_detect(r, n_bg=30, nsig=4, persist=3, dt=5)` → test: background 50 /s, onset found at t = 202.5 s (true 200 s). Explain: Poisson σ = √N, persistence to suppress false alarms.

## Q7 (SQL, 6 pts) Hourly max temperature and number of out-of-limit samples per hour.
```sql
SELECT date_trunc('hour', t) AS hr, MAX(value) AS max_t,
       SUM(CASE WHEN value > 30 OR value < -10 THEN 1 ELSE 0 END) AS n_ool
FROM hk_value WHERE channel_id = (SELECT id FROM channel WHERE name='temp_C')
GROUP BY hr ORDER BY hr;   -- MSSQL: DATEADD(hour, DATEDIFF(hour,0,t),0)
```

## Q8 (calc, 6 pts) Download 2 GB at 2 Mbit/s: time? Signal delay Earth–Moon?
A: 2 GB = 16 Gbit → 8000 s = 2.22 h (no overhead; with 20 % protocol overhead ≈ 2.7 h). One-way delay 384 400 / 299 792 = 1.28 s.

## Q9 (calibration, 8 pts) Am-241 peak at ADC 2186, Pu-239 at ADC 2055, σ(Am) = 25 ADC. Gain, offset, resolution?
A: g = (5.486 − 5.157)/(2186 − 2055) = 0.002511 MeV/ADC; o = −0.004 MeV; FWHM = 2.3548·25 = 58.9 ADC = 0.148 MeV; R = 2.7 % (MATCH measured 2.7–4.3 % with Hyper-EMG ‹V›).

## Q10 (web, 8 pts) Build a web dashboard to show live telemetry.
A: Single HTML + JS: fetch/WebSocket from backend (e.g. FastAPI/ASP.NET Core) → charts (Chart.js/uPlot), limit lines, alert list, status tiles; backend reads time-series DB; working demo now = `live_dashboard.html` (+ `sse_server.py` for real SSE/poll) — see S2 live section; paste-CSV analysis = `telemetry_viewer.html`; production: Grafana/Open MCT/Yamcs (space ops tools) ‹G›.

## Q11 (3D, 6 pts) How would you make a 3D web model of the payload?
A: CAD (STEP) → simplify → export glTF/GLB (Blender) → three.js scene (GLTFLoader, OrbitControls), clickable parts, exploded view, overlay live data on parts (digital-twin style); OpenUSD/Omniverse for high-end; see Notion 3D Web Starter Kit + MATCH 3D demo in repo PR #2.

## Q12 (essay, 10 pts) How can AI/computing help ALIGN on Chang'e-8?
A: ALIGN = Sino-Thai neutron detector on CE-8 lander (EJ-254 thermal, CLYC epithermal–fast with n/γ PSD, BC-408 veto) ‹V›. Paper lists "development of data processing algorithms" as future work ‹V›. AI/computing: (1) n/γ pulse-shape classification (ML on pulse features, trained on calibration sources + GEANT4), (2) background separation (RHU neutrons vs lunar albedo) with simulation-informed models, (3) time-series anomaly/space-weather event detection (SEP, Forbush, magnetotail passages), (4) joint analysis with MATCH orbit data (incoming spectrum vs surface response), (5) robust ground pipeline + dashboards reused from MATCH.

## Self-check after mock
Covered well: Q1–Q9, Q12. Thin: Q10/Q11 depend on owner's skill + Notion 3D kit (not re-tested here). Found + fixed a real tool weakness in Q3 (quantised short data).
