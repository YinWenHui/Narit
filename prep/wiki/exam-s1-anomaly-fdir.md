---
type: topic
tags: [narit, exam, fdir, anomaly-detection, telemetry, rank-1]
sources: [p-telemanom, p-esaadb, p-mahidol-asr, n-swbasics, kit-tmkit]
updated: 2026-12-19
---
# S1 Telemetry anomaly detection + FDIR (rank 1, score 50)
Links: [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-s2-telemetry-plot]] [[LLM-Wiki/wiki/topics/exam-s3-pipeline]] [[LLM-Wiki/wiki/topics/ai-roles-in-match]] [[LLM-Wiki/wiki/glossary]]
Code: `exam-kit/code/tmkit.py` (functions named below, all tested 2026-12-19 on synthetic HK data).

## Answer core (copy-ready, EN)
FDIR = Fault Detection, Isolation, Recovery ‹G›. Detect: is something abnormal? Isolate: which unit/sensor/cause? Recover: safe action (switch to redundant unit, reset, power-cycle, safe mode, notify ground).
Layered design ‹G›:
1. Onboard L1: limit checks (OOL), rate/jump, stuck value, watchdog, CRC/parity; deterministic, verifiable. PUS ST[12] = on-board parameter monitoring ‹S› [p-pus-esa]; events→ST[5], event→action ST[19] ‹G›.
2. Onboard L2 (optional): tiny model (threshold on PCA/autoencoder error, quantised) on FPGA/MCU; must have rule fallback.
3. Ground: statistical + ML detectors on all HK, trend/drift, multivariate correlation, operator dashboard, human-in-the-loop.
Always: anomaly score → threshold → event (merge points) → alert with context → operator acknowledges → root cause → update rules/model.

## Method chooser (anomaly type → detector → tmkit fn)
| anomaly | example | detector | tmkit |
|---|---|---|---|
| point spike | SEU bit flip, glitch | robust z (MAD) on detrended residual | `detect_all` (mad, zscore) |
| out of limit | overtemp | limit check | `limit_check` |
| jump/step | relay switch, short | rate of change | `roc_flags` |
| stuck sensor | ADC freeze | n equal samples | `stuck_flags` |
| slow drift | heater degradation, gain drift | residual vs periodic baseline + rolling mean or CUSUM | `drift_flags`, `cusum` |
| burst in rate | SEP onset (science, not fault!) | z/MAD on raw rate, Poisson test | `detect_all(detrend=None)` |
| multivariate inconsistency | V normal, I high | PCA recon error / Isolation Forest / autoencoder | `pca_recon_flags`, `iforest_flags` |
| contextual (normal value, wrong time) | heater on in sun | forecast residual (AR/LSTM, Telemanom) | `forecast_residual_flags` |
Rule: periodic signals (orbit thermal cycle) → detrend first (`detrend_residual`, `periodic_baseline`), else z-score misses spikes and flags every peak.
Science vs fault: a count-rate burst on MATCH can be a real SEP event; cross-check HK (temp, voltage, other layers) before calling it a fault. ‹G›

## Formulas
- z = (x−μ)/σ; robust z = 0.6745(x−median)/MAD; flag |z|>3 (z) or >3.5 (robust, Iglewicz–Hoaglin) ‹G›
- IQR fences: Q1−1.5·IQR, Q3+1.5·IQR ‹G›
- EWMA: z_t = λx_t+(1−λ)z_{t−1}; limits μ±Lσ√(λ/(2−λ)) ‹G›
- CUSUM: S⁺=max(0,S⁺+z−k), S⁻=max(0,S⁻−z−k); alarm S>h (k≈0.5, h≈4–5) ‹G›
- Precision TP/(TP+FP), Recall TP/(TP+FN), F1=2PR/(P+R), FPR FP/(FP+TN) ‹G›
- Telemetry eval also needs: event-wise recall, detection delay, false alarms per day ‹G› (`event_metrics`)
- Split by TIME (train past, test future), fit scaler/threshold on train only (no leakage) ‹G› (`time_split`)

## Literature anchors (verified)
- Telemanom: Hundman et al. 2018, "Detecting Spacecraft Anomalies Using LSTMs and Nonparametric Dynamic Thresholding", KDD'18 DOI 10.1145/3219819.3219845; LSTM forecasts each channel, unsupervised nonparametric dynamic threshold on errors; data = expert-labelled SMAP + MSL Curiosity telemetry ‹V› [p-telemanom] chk:2026-12-19
- ESA-ADB: Kotowski et al. 2024, "European Space Agency Benchmark for Anomaly Detection in Satellite Telemetry", arXiv 2406.17826; annotated real telemetry from 3 ESA missions (2 in benchmark), hierarchical evaluation; conclusion "new approaches are necessary to address operators' needs" ‹V› [p-esaadb] chk:2026-12-19
- MATCH onboard AI: no public evidence ‹U› [n-swbasics]; MATCH ground SW = event detection, signal processing, calibration ‹V› [p-mahidol-asr]

## Tested result on synthetic HK (tmkit `make_hk`, 600 s, 4 injected events)
spike, drift, stuck, rate burst → event recall 4/4, 2 false-alarm events; point-wise P 0.57 R 1.00 F1 0.73 (point metrics punish event edges → report event metrics too) ‹G› [kit-tmkit]

## Practice questions (with model answers)
Q1. 1000 telemetry windows, 10 anomalies. Model: TP 8, FN 2, FP 8. Accuracy, P, R, F1? Why is accuracy misleading?
A: Acc (8+982)/1000 = 99.0%; P 8/16 = 50%; R 8/10 = 80%; F1 = 2·.5·.8/1.3 = 61.5%. An all-normal model also gets 99.0% with R 0 → use P/R/F1, PR-AUC, event recall.
Q2. Design anomaly detection for MATCH HK telemetry (temp, voltages, currents, count rates).
A: Edge: limit/stuck/jump checks in payload FPGA/OBC, flags in HK packet. Middleware: decode CCSDS packets → time-series DB, resample, quality flags. Application: per-channel robust z on detrended residual + drift (CUSUM vs orbital baseline) + multivariate PCA/IForest across channels; train on commissioning data (normal), time split; thresholds tuned for ≤N false alarms/day; alert → dashboard with context plot; human confirms; distinguish SEP science bursts from faults by cross-checking HK. Metrics: event recall, delay, FA/day.
Q3. Why not put a Transformer onboard? A: rad-hard CPU/FPGA compute and power budget (W), memory, SEU risk, verification/explainability, update over slow uplink; use rules + small quantised model onboard, big models on ground.
Q4. Signal has an orbital temperature cycle; z-score on raw flags every hot phase. Fix? A: detrend: residual = x − baseline (rolling median, or phase-folded mean over orbit period), then robust z on residual; drift = rolling mean/CUSUM of residual.
Q5. No labelled anomalies. How to train/validate? A: unsupervised/semi-supervised (train on known-normal period), inject synthetic faults (spike, drift, stuck, offset) for validation, review top-scored events with operators, use GEANT4/simulator data for detector channels.
Q6. Write code: flag anomalies in a CSV column. A: `df=parse_values(txt); f=detect_all(df['temp_C'], lo, hi); plot_ts(df, flags={'temp_C': f['any']})`.

## TH one-liners
- FDIR = ตรวจพบ (Detect) → แยกแยะสาเหตุ (Isolate) → กู้คืน (Recover)
- บนยานใช้กฎ (limit/stuck/jump) เพราะตรวจสอบได้และกินไฟน้อย; ภาคพื้นดินใช้ ML ตรวจหลายช่องพร้อมกัน
- ข้อมูลมีรอบวงโคจร ต้องลบ baseline ก่อนทำ z-score

## Context-aware detectors (drill R7, folded in 2026-12-19; r07.py passes) ‹V› [kit-drills]
- `tk.context_residual_flags(y, X, n_train, k, log)`: model y from context (e.g. leakage current vs temperature, log scale since I doubles ~every 7 °C ‹G›) and flag residuals → catches +30 % rise that stays inside limits.
- `tk.geo_baseline_flags(rate, lat, lon, train, dlat, dlon, k)`: baseline per lat/lon bin (fallback lat band → global), so known geographic peaks (SAA ×60, Earth orbit case) are not alarms; returns src of baseline used. For lunar orbit same idea with orbit phase / local time ‹U›.
- `tk.n_of_m(flags, n, m)` + `n_of_m_fa_prob(p, n, m)`: persistence filter; 5-of-5 at 3σ → theory 3.9e-10 FA/day; trade = detection delay. Small steps (2σ) need CUSUM/EWMA, not k-sigma.
