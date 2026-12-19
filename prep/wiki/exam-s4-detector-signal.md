---
type: topic
tags: [narit, exam, detector, calibration, dssd, bgo, rank-4]
sources: [p-mahidol-lsens, p-mahidol-asr, p-match, kit-tmkit]
updated: 2026-12-19
---
# S4 Detector signal processing + calibration (rank 4, score 36)
Links: [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/match-papers]] [[LLM-Wiki/wiki/entities/ce7-match]] [[LLM-Wiki/wiki/topics/exam-s5-physics]]
Code: `tmkit.py` §6 (`pedestal_per_channel`, `threshold_events`, `coincidence`, `cluster_strips`, `fit_peak` gauss/emg, `linear_calibration`, `angle_from_hits`, `make_alpha_spectrum`, `make_dssd_events`). Tested 2026-12-19: on synthetic Am+Pu spectrum EMG beats Gaussian (AIC 798 vs 934, χ²_red 1.10 vs 2.31) and 2-peak calibration recovers gain 0.002502 vs true 0.0025.

## MATCH-verified facts
- DSSD calibration letter: Panyalert et al., IEEE Sensors Letters vol 9 no 7 (Jul 2025) art. 7003404, DOI 10.1109/LSENS.2025.3580433 ‹V› [p-lsens-full] chk:2026-12-19 (Mahidol highlight wrote "9, 1": wrong issue)
- Full-text details (VATA160, 14-bit ADC, adaptive threshold k≈0.5–1.0, Table 4 resolutions per layer, modes) → [[LLM-Wiki/wiki/topics/exam-s10-match-ground-sw-paper]]
- Method: vacuum test with alpha sources Am-241 + Pu-239 → energy spectra → baseline correction → histogram → 4 peak models (Gaussian, Gaussian+exponential tail, EMG, Hyper-EMG) fitted by nonlinear least squares → compared by reduced χ² and AIC ‹V› [p-mahidol-lsens]
- Result: Hyper-EMG best, esp. Am-241 (the 3.09% and 22/32 numbers are Am-241 only; Pu-239 best model varies by layer): mean reduced χ² 1.64 ± 4.44, energy resolution 3.09% ± 0.45%, 22/32 AIC wins; Gaussian worst (χ²/DoF up to 10.5) → use tail-aware models ‹V› [p-mahidol-lsens]
- Detector roles: DSSD = position tracking; BGO scintillator stack = energy ‹V› [p-mahidol-asr]
- Ranges: protons 25–100 MeV, alpha 60–400 MeV, electrons 1.0–120 MeV ‹V› [p-match]
- 8 X + 8 Z strips per DSSD layer (16 ch), 4 mm strip width, VATA160 ASIC, BGO dE1/dE2 6 mm + S1 10 mm ‹V› [p-asr2026-full]; PSD 4×4 cm × 600 µm (ICRC wafer; ASR active 32×32 mm, see c15) ‹V› [p-icrc-match-full] chk:2026-12-19

## Signal chain + what each step does ‹G›
particle → ionisation in Si (e–h pairs, ~3.6 eV/pair) / scintillation in BGO (light → SiPM) → charge-sensitive preamp → shaper → ADC → FPGA: pedestal subtraction, common-mode noise correction, threshold (zero suppression, k·σ_noise, k≈3–5), coincidence between layers (time window), event building (cluster strips → hit position), packetise.
Ground: re-pedestal, gain calibration per channel (ADC→keV), clustering, track/direction, PID (ΔE–E), energy reconstruction (BGO), flux = counts/(geometric factor × time × ΔE).

## Formulas
- pedestal μ_ped, noise σ_ped per channel from no-hit/random triggers (robust: median, 1.4826·MAD)
- signal = ADC − μ_ped (− common mode = median of all strips in event)
- hit if signal > kσ_ped (MATCH paper: x_signal > μ_signal + k·σ_signal, k≈0.5–1.0, after baseline subtraction ‹V› [p-lsens-full]); SNR = signal/σ_ped
- cluster centroid x = Σ iq_i / Σ q_i (position resolution better than pitch/√12)
- linear calibration E = g·ADC + o (2 peaks exact; ≥3 peaks → least squares, check residuals/non-linearity)
- FWHM = 2.3548 σ; resolution R = FWHM/E × 100%
- Si e–h pairs N = E/ε, ε≈3.6 eV; e.g. 5.486 MeV α → 1.5×10⁶ e⁻ ≈ 0.24 pC; Fano limit σ = √(F ε E), F≈0.1 → FWHM ≈ 3.6 keV (real detectors far worse due to noise + dead layer) ‹G›
- χ²_red = Σ((y−f)/σ)²/(N−p), good ≈ 1; AIC = 2k + n ln(RSS/n) (lower = better; penalises extra params)
- direction from two hit points: θ = arccos(|Δz|/|Δr|), φ = atan2(Δy, Δx) (`angle_from_hits`)
- acceptance/geometric factor: GEANT4 simulation (MATCH acceptance from Geant4, QGSP_BERT_HP physics list; trigger = hits in PSD1+PSD2 and stop in BGO ‹V› [p-icrc-match-full] chk:2026-12-19)
Alpha lines ‹G›: Am-241 5.486 MeV (main, ~85%) + 5.443 MeV; Pu-239 5.157 MeV (main) + 5.144 + 5.106 MeV. Tail on low-energy side = energy loss in dead layer/source → why EMG/Hyper-EMG fits better than Gaussian.

## Practice
Q1. Am-241 peak at ADC 2186, Pu-239 at ADC 2055. Calibrate. A: g = (5.486−5.157)/(2186−2055) = 0.329/131 = 0.002511 MeV/ADC (2.511 keV/ADC); o = 5.486 − 0.002511·2186 = −0.004 MeV. E(ADC 2100) = 5.27 MeV.
Q2. Peak σ = 25 ADC at 2186 with g above. Resolution? A: FWHM = 2.3548·25 = 58.9 ADC = 0.148 MeV; R = 0.148/5.486 = 2.7%.
Q3. Why did the MATCH team prefer Hyper-EMG over Gaussian? A: alpha peaks in Si have a low-energy tail (energy loss, incomplete charge collection); Gaussian ignores it → biased centroid, worse χ² (up to 10.5); Hyper-EMG gave χ²_red 1.64, R 3.09%, won 22/32 by AIC.
Q4. Write event detection on a waveform. A: `pedestal()` on pre-trigger, subtract, `threshold_events(sig, thr=5*noise)`; report time, peak amplitude; holdoff to avoid double counting.
Q5. Two DSSD layers 20 mm apart, hits (0,0) and (3,4) mm. Incident angle? A: Δr_xy = 5 mm, θ = arctan(5/20) = 14.0°, φ = 53.1° (kit verified).
Q6. Noise hits are too frequent. Options? A: raise threshold (k), require 2-layer coincidence in short window, common-mode subtraction, mask hot strips (rate ≫ median), cluster-size cut.
Q7. Gain drifts with temperature. A: track a reference peak over time (onboard calibration source or known line / MIP peak), fit gain vs temperature, apply correction g(T); alert if drift > tolerance (S1 drift detector).

## TH one-liners
- DSSD บอกตำแหน่ง/ทิศทาง, BGO บอกพลังงาน
- แคลิเบรตด้วยแหล่งแอลฟา Am-241 และ Pu-239 ฟิตพีคแบบ Hyper-EMG ดีที่สุด (ความละเอียด 3.09%)
- ความละเอียดพลังงาน = FWHM/E, FWHM = 2.355σ

## Binned data + significance (added 2026-12-19 after mock 2)
- `fit_peak(centers, counts, model="gauss_bg")` accepts histogram input directly; compare AIC vs plain gauss ‹V› [kit-tmkit]
- `tk.poisson_significance(n, bg_rate, dt)` exact Poisson tail; 15 counts vs μ=6 → p 1.4e-3 ≈ 3.0σ (naive 3.67σ) ‹V› [kit-tmkit]
- `tk.fit_all_peaks(values, n_peaks=2, model="emg")` finds the n most prominent histogram peaks and fits each in its own window. Synthetic Am+Pu spectrum: 2055.2 / 2187.1 ADC, χ²_red 1.65 / 1.33 → gain 0.002496 (true 0.0025). A single fit over both lines gave χ²_red ≈ 12 (wrong). fit_peak now takes its start width only from the contiguous half-max around the tallest bin ‹V› [kit-tmkit] chk:2026-12-19

## Pulse processing + dead time (drills R6/R8, folded in 2026-12-19; r06.py, r08.py pass) ‹V› [kit-drills]
- `pulse_kit.trapezoid(x, k, m, tau)`: trapezoidal shaper with pole-zero (decay τ) correction → flat top ∝ energy; naive shaper without P/Z gives undershoot/ballistic deficit. `energy_from_trap` samples the flat top.
- `fast_trigger` (short shaper, k ≥ rise time) + `pileup_flags(t_trig, window)` + `flattop_flags` (flat-top not flat → pile-up) = detect/reject pile-up.
- `fit_doublet(x, y, sep_adc, ratio, p0)`: Am-241 has two alpha lines 5.486 + 5.443 MeV (~85 % / 13 %) ‹G›; fixed separation+ratio fit recovered μ 2186.20 ± 0.15 (true 2186.38), FWHM/E 0.97 % (true 0.97 %); single EMG biased (μ 2177, 1.38 %).
- `calc_kit.simulate_dead_time(t_s, tau_s, paralyzable)`: 200 kcps true, 2 µs paralyzable → measured 134,168 cps vs formula m = n·e^(−nτ) 134,064 (0.08 %). Non-paralyzable m = n/(1+nτ); correction n = m/(1−mτ).
