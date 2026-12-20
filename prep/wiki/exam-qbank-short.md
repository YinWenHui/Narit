---
type: topic
tags: [narit, exam, short-answer, qbank]
sources: [g, kit-tmkit, p-asr2026-full, p-lsens-full]
updated: 2026-12-19
---
# Short-answer bank: 48 likely 1–3 line questions (answer in < 60 s)
Links: [[LLM-Wiki/wiki/topics/exam-day-workflow]] [[LLM-Wiki/wiki/glossary]] [[LLM-Wiki/wiki/topics/exam-th-en-terms]]
All ‹G› general knowledge unless tagged. Questions are guesses ‹U›. Pattern: definition → one example from space/MATCH → one pitfall.

## ML / AI (12)
1. Overfitting? Model fits noise; train ≫ val score. Fix: more data, regularisation (L2, dropout), simpler model, early stopping, CV.
2. Bias–variance? Bias = underfit (too simple); variance = overfit (too sensitive). Total error = bias² + variance + noise.
3. Why time-based split for telemetry? Random split leaks future/neighbour samples (autocorrelation) → optimistic score. Use TimeSeriesSplit / train on early, test on later.
4. Precision vs recall? P = TP/(TP+FP) "alarms that are real"; R = TP/(TP+FN) "real events caught". FDIR safety → favour recall, but ops cost = false alarms/day.
5. F1? 2PR/(P+R). Use for imbalanced data; better still PR-AUC + event-level metrics.
6. ROC-AUC vs PR-AUC? ROC looks good on heavy imbalance; PR-AUC exposes false alarms. Anomalies rare → PR-AUC.
7. Supervised vs unsupervised anomaly detection? Supervised needs labelled faults (rare in space); unsupervised learns "normal" (autoencoder, IForest, forecasting residual).
8. LSTM vs Transformer? LSTM: recurrent, sequential, good short/medium memory, small data. Transformer: attention, parallel, long context, needs more data/compute.
9. Autoencoder anomaly score? Reconstruction error; threshold on validation-normal quantile (e.g. 99.9 %).
10. Feature scaling why? Distance/gradient methods (kNN, SVM, NN) sensitive to scale; fit scaler on TRAIN only.
11. Data leakage example? Normalising with whole-dataset mean; using post-event labels as features; overlapping windows across split.
12. Physics-informed NN (PINN)? Loss includes residual of governing equations → less data, physically consistent; good for surrogate models of instruments.

## Statistics / signal (10)
13. Poisson counting error? σ = √N; rate error = √N/t. Low counts → use exact Poisson, not Gaussian (`tk.poisson_significance`) ‹V› [kit-tmkit].
14. FWHM vs σ? FWHM = 2.3548σ; resolution = FWHM/E (MATCH paper reports ~3 % class values via Hyper-EMG) ‹S› see S10.
15. Why median/MAD over mean/std for outliers? Robust: breakdown 50 % vs 0 %; σ ≈ 1.4826·MAD.
16. Nyquist? fs > 2·f_max else aliasing; anti-alias filter before ADC.
17. ADC LSB? Range/2^N; 14-bit over 0–2 V → 122 µV. Quantisation noise σ = LSB/√12.
18. Pedestal? Baseline ADC output with no signal; subtract per channel; noise = its σ.
19. Coincidence window? Count hits in two detectors within Δt → reject noise/background; accidental rate ≈ 2·Δt·R1·R2.
20. Dead time? Time detector can't record after an event; non-paralyzable true rate n = m/(1 − mτ).
21. χ²_red ≈ 1 means? Model fits within errors; ≫1 underfit/wrong errors; ≪1 overestimated errors/overfit.
22. AIC? 2k − 2 ln L; lower better; penalises extra parameters (choose Gauss vs EMG vs Hyper-EMG).

## Data / software (12)
23. SQL vs NoSQL? SQL: fixed schema, joins, ACID (config, calibration, commands). NoSQL: document/time-series/key-value, flexible, horizontal scale (raw events, logs, HK streams).
24. Time-series DB? Optimised for append + time-range queries + downsampling (InfluxDB, TimescaleDB).
25. Index? B-tree on query columns (t, channel_id); speeds reads, slows writes.
26. ETL vs ELT? Transform before vs after load; warehouses favour ELT; keep raw L0 immutable either way.
27. Data levels L0–L3? L0 raw packets; L1 decoded/time-tagged; L2 calibrated physical units; L3 derived products (flux, maps) ‹G›.
28. CCSDS space packet header? 6 bytes: version 3b, type 1b, sec-hdr flag 1b, APID 11b, seq flags 2b, seq count 14b, length 16b (= data bytes − 1) ‹V› [p-fprime-spp].
29. CRC vs checksum? CRC (polynomial division) detects burst errors; CRC-16/CCITT-FALSE check value 0x29B1 ‹V› [kit-pipeline].
30. REST vs WebSocket vs SSE? REST request/response; WebSocket two-way persistent; SSE one-way server push, auto-reconnect (good for telemetry view).
31. Docker why? Reproducible env for ground SW; same image dev → ops.
32. Git branching? main protected; feature branches + PR review; tag releases tied to calibration/software versions.
33. C# vs Python here? C#: typed, fast, desktop/ASP.NET tools, Unity 3D. Python: science stack, ML, prototyping. Common pattern: Python analysis + C#/web front end.
34. Unit test example? Feed packet with known CRC/fields → assert parsed values; regression test calibration output on fixed spectrum.

## Space / instrument (14)
35. Telemetry vs telecommand? TM down (HK + science), TC up (commands).
36. Housekeeping? Health data: temperatures, voltages, currents, counters, mode.
37. FDIR? Fault Detection, Isolation, Recovery; levels from unit to system; safe mode.
38. SEU / latch-up? SEU = bit flip by ion (fix: EDAC, TMR, scrubbing); SEL = high-current short (fix: current limit + power cycle). MATCH FPGA uses TMR ‹V› [p-asr2026-full].
39. Why calibrate with Am-241/Pu-239? Known alpha lines 5.486 / 5.157 MeV → ADC→energy gain/offset ‹V› [p-asr2026-full].
40. ΔE–E particle ID? Thin detector loss ΔE ∝ Z²/v² vs total E separates p, α, e bands.
41. GCR vs SEP vs albedo? Galactic (steady, high E, anti-correlated with solar cycle) vs solar bursts (hours–days) vs secondaries from lunar surface.
42. Forbush decrease? Sudden GCR drop after CME passage.
43. Why Moon has more radiation hazard than LEO? No magnetosphere/atmosphere shielding beyond Earth's field + albedo secondaries.
44. Light time Earth–Moon? ~1.28 s one way → no real-time joystick; autonomy.
45. Orbit period formula? T = 2π√(a³/μ); lunar 200 km ≈ 127.5 min ‹V› [kit-gnc].
46. Quaternion vs Euler? Quaternion: no gimbal lock, 4 numbers, smooth interpolation (slerp). Euler: intuitive, singular at pitch ±90°.
47. EM/QM/FM? Engineering / Qualification / Flight model.
48. Why ground processing for AI first? Flight HW limits (power, rad, verification); ground can reprocess, retrain, audit; onboard only deterministic or frozen, verified small models.
