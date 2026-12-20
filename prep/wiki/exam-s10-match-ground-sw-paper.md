---
type: topic
tags: [narit, exam, match, ground-software, paper, must-know]
sources: [p-asr2026-full, p-lsens-full]
updated: 2026-12-19
---
# S10 MATCH ground-software + calibration papers: full-text facts (MUST KNOW)
Links: [[LLM-Wiki/wiki/topics/exam-s3-pipeline]] [[LLM-Wiki/wiki/topics/exam-s4-detector-signal]] [[LLM-Wiki/wiki/topics/match-papers]] [[LLM-Wiki/wiki/entities/ce7-match]] [[LLM-Wiki/wiki/topics/exam-ranking]]
Both full PDFs read 2026-12-19 from owner's Drive (Knowledge Interview folder). PDF text extraction garbles some symbols; numbers below are the ones clearly legible. All lines ‹V› [p-asr2026-full] unless marked [p-lsens-full].

## Paper A: Panyalert et al., "Ground software architecture for a lunar particle detector: Implementation with a DSSD", Adv. Space Res. 77 (2026) 8492–8509, DOI 10.1016/j.asr.2025.09.089
- Received 2025-06-19, accepted 2025-09-28, online 2025-10-02; CC BY-NC-ND; corresponding author P. Torteeka (NARIT) ‹V›
- Collaboration for prototype: NARIT + Mahidol (MU) + CIOMP; authors also Jilin U, IMP (CAS), KMITL (Patcharin Kamsing), NSSC; last author Wiphu Rujopakarn ‹V›
- Paper text: CE-7 "scheduled for launch around 2026", comprises orbiter, lander, relay satellite, rover, flyby spacecraft; landing South Pole-Aitken basin below 85° S ‹V› (as written in 2025; launch now 2027 per NARIT 2026-08 → conflict c1; relay sat → conflict c2)
- Orbit ~200 km, period ~2 h; Moon seen as disk of angular radius ~64° in FoV ‹V›
- Functional requirements: particle identification, flux detection, energy detection, track detection, correlation analysis ‹V›
- Ranges: p 25–100 MeV, α 60–400 MeV, e 1–120 MeV; requirement table: position resolution 4 mm (DSSD), intrinsic detection efficiency ≥ 80 % (full energy deposited), particle identification rate ≥ 70 % ‹V› (angle values garbled in extraction, not quoted)
- Detection: DSSD measures position + ΔE; BGO calorimeter measures residual E; PID by ΔE–E; pulse-shape analysis helps; layered design + collimated FoV act as anticoincidence ‹V›
- 7-layer stack, up–down symmetric: L1 PSD1, L2 PSD2 (8×8 DSSD, active 32 × 32 mm) · L3 dE1 BGO 46 × 46 × 6 mm, 16 photodiodes · L4 S1 BGO 10 mm, 12 photodiodes · L5 dE2 (= dE1) · L6 PSD3, L7 PSD4 (exit trackers, albedo ions) ‹V›
- DSSDs = trigger units, coincidence with scintillators validates timing + trajectory; FPGA timing synced to CE-7 orbital data ‹V›
- 6 modes: Storage (heater keeps −40…+50 °C; T/power/status to orbiter via RS-422; used in Earth–Moon transfer) · Standby (self-diagnostic, engineering status every 1 s; malfunction → auto Storage) · On-Orbit Calibration (ASIC current + temperature, adjust ASIC trigger thresholds + ADC gain from background, compare to ground data) · Observation (continuous events + T/V/I monitoring) · Flux (high-rate flux, rapid mapping, space-weather trend) · Baseline (background during occultation/shielding → noise, offsets, thermal drift) ‹V›
- Electronics: 6 functions on 7 PCBs: preamp for Si L1–L2, scint L3–L5, Si L6–L7, FPGA comm/processing, power regulation, bias control ‹V›
- DSSD readout: VATA160 ASIC, 4 mm strip width, 16 channels per layer (8 X + 8 Z strips), triggers for L1 and L7; 14-bit ADC; FPGA encodes + compresses, sends via JFM4VS55RT chip; FPGA uses TMR against single-event effects; calibration/self-test circuit injects pulses ‹V›
- BGO readout: 16 SiPMs per layer on 4 faces summed into 4 channels; dual gain (high/low); 12-bit ADC; RS-422; MCU controls gain, temperature, SiPM bias ‹V›
- Software = 4 layers: (1) Specification & Execution: acquire raw Hex + metadata (timestamp, channel ID), decode → (2) Data: Hex → decimal, data structures → (3) Analytic: Gaussian filtering, adaptive thresholding, calibration to ground reference → (4) Visualization: flux vs time, energy histograms ‹V›
- All modes share one modular framework (decode, process, visualise); current version offline ground analysis; future: onboard / near-real-time ‹V›
- Baseline packet: 2064 bytes = 16-byte header + 2048-byte baseline segment; 15 samples × 4 DSSD layers (L1, L2, L6, L7) × 16 channels ‹V›
- Algorithm: Gaussian fit of baseline histogram → μ_baseline; x_signal = x_raw − μ_baseline; recompute μ_signal, σ_signal; adaptive threshold x_signal > μ_signal + k·σ_signal with k ≈ 0.5–1.0; reject sub-threshold; single-side Hyper-EMG fit → peak, width, FWHM, resolution, R², χ², AIC ‹V› [p-asr2026-full, p-lsens-full]
- Fit tool: MATLAB lsqcurvefit (nonlinear least squares) with physical bounds; initial μ, σ, A from histogram ‹V›
- HIL: electrical prototype (EM) + FPGA + host PC; Am-241 (5.49 MeV) and Pu-239 (5.16 MeV); vacuum chamber < 1 Pa, ≈ 22 °C; > 30 000 events per DSSD layer ‹V›
- Baseline means per channel differ (≈ 280–585 ADC) due to strip capacitance, analog gain, routing ‹V› (Table 2)
- After filtering, per-strip mean ADC converges (Am ≈ 247–258); spread (STD across strips) falls 94–98 %: L1-Z 44.84→2.41 (Am), 32.94→2.52 (Pu); L2-X 38.00→1.40, 34.68→1.52; L6-X 46.31→1.06, 45.25→1.15; L7-Z 65.58→2.54, 65.45→2.94 ‹V›
- Outlier strips under Pu-239: L1-Z strips 1, 3, 4; L2-X strips 1, 7 (very low signal) → likely hardware (preamp, bonding, leakage) → need per-channel calibration + long-term channel diagnostics ‹V›
- Table 4 mean resolution (Am / Pu): L1-Z 3.29 / 3.35 % · L2-X 2.77 / 2.71 % · L6-X 3.74 / 3.33 % · L7-Z 2.96 / 3.41 %; R² > 0.98 everywhere; overall range 2.5–4.3 % ‹V›
- Future work: per-channel calibration, per-particle energy calibration (p, α, e), near-real-time ground processing (event tagging, calibration tracking), monitoring of pedestal stability, gain variation, per-channel occupancy ‹V› ← exactly where an AI/computing engineer adds value
- Context cited: ARTEMIS used onboard filtering + bulk downlink; edge-AI frameworks emerging (Del Castillo 2024) for onboard event classification, adaptive filtering, autonomous anomaly detection ‹V›
- Funding: TSRI ST670003/0497, STF680018/0497; thanks CNSA ‹V›

## Paper B: Panyalert et al., "Signal Calibration and Energy Resolution Optimization of a DSSD for Lunar-Based Particle Detection", IEEE Sensors Letters vol 9 no 7 (July 2025) art. 7003404, DOI 10.1109/LSENS.2025.3580433 ‹V› [p-lsens-full]
- Received 2025-05-29, accepted 2025-06-13, published 2025-06-17; CC BY 4.0 ‹V›
- EM of MATCH DSSD; VATA160 + 14-bit ADC; FPGA trigger logic + coincidence timing ‹V›
- 4 models: Gaussian; Gaussian + exponential tail (B·exp(−λ(x−μ))); EMG; single-sided Hyper-EMG; constrained NLLS (Levenberg–Marquardt) ‹V›
- Calibration energies Am-241 5486 keV, Pu-239 5157 keV → linear energy conversion ‹V›
- Layers 1, 7 measure Z strips; 2, 6 measure X strips; 8 strips each; sources at 4 positions ‹V›
- Am-241: Hyper-EMG wins 22/32 AIC, χ²_red 1.64 ± 4.44, resolution 3.09 ± 0.45 %; Pu-239: best model varies by layer (Hyper-EMG, G+Exp, EMG); Gaussian always worst (χ²/DoF up to 10.5); all R² > 0.98 → choose by χ²/DoF + AIC, not R² ‹V›
- Low-energy tail cause: charge trapping or edge losses ‹V›

## Exam lines (EN / TH)
- "The MATCH ground pipeline is a 4-layer architecture: decode → structure → analytic (baseline subtraction, adaptive threshold, Hyper-EMG calibration) → visualisation (flux vs time, spectra)."
- "Where I'd add value: per-channel calibration automation, drift/occupancy monitoring with anomaly detection, near-real-time event tagging, and ML particle ID from ΔE–E + track features, keeping deterministic rules onboard."
- TH: ซอฟต์แวร์ภาคพื้นดินของ MATCH มี 4 ชั้น: ถอดรหัส Hex → จัดโครงสร้างข้อมูล → วิเคราะห์ (ลบ baseline, threshold แบบปรับตัว, ฟิต Hyper-EMG) → แสดงผล (flux ตามเวลา, ฮิสโตแกรมพลังงาน)

## Code
`tmkit.baseline_threshold(raw, baseline_raw, k=0.75)` reproduces the recipe; `tmkit.hyper_emg / hyper_emg2` implements eq. (paper form, numerically stable); `fit_peak(..., model="hyper_emg")`. Tested 2026-12-19: 1-tail Hyper-EMG == EMG; on single-tail synthetic data AIC correctly prefers EMG over 2-tail Hyper-EMG (798 vs 802) → shows AIC penalising extra parameters.
