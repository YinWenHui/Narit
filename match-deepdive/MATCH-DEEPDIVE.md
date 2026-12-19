# MATCH deep dive: detector chain, packets, modes, calibration, AI add-ons

Written 19 Dec 2026 for the NARIT AI & Computing Engineer test and interview (21 Dec).
Code: `code/` (run `python run_all.py`, needs numpy, scipy, scikit-learn, matplotlib; tested in Python 3.13). Log of every number below: `out/run_log.txt`. Figures: `out/*.png`.

Sources (all read in full on 19 Dec):
- **ASR** = Panyalert et al., "Ground software architecture for a lunar particle detector...", Adv. Space Res. 77 (2026) 8492–8509, doi:10.1016/j.asr.2025.09.089
- **LSENS** = Panyalert et al., "Signal calibration and energy resolution optimization of a DSSD...", IEEE Sens. Lett. 9(7) 7003404 (Jul 2025), doi:10.1109/LSENS.2025.3580433
- **ICRC** = Puprasit et al., "Design, assessment, and calibration of MATCH...", PoS(ICRC2025)1357, https://pos.sissa.it/501/1357/pdf (new: full text found today, 8 pages)
- **ALIGN** = Chaiwongkhot et al., PoS(ICRC2025)1279 (only used for the MATCH–ALIGN link)

Legend: **[S]** the paper states it (source + section). **[I]** my inference or design, not in any paper. **[G]** general physics/engineering knowledge.

What this adds beyond the existing kit (exam-s3, s4, s10, tmkit): the paper tables re-computed (and two errors found in the papers), a noise budget that explains the 2.5–4.3 % resolution, the MIP-electron signal problem, a packet decoder that fits the stated 2064-byte size, a mode state machine, and four AI add-ons tested end to end with numbers.

---

## 1. Detector chain: particle → charge/light → ADC

### Stated facts
- 7-layer up–down symmetric stack: L1 PSD1, L2 PSD2 (DSSD) · L3 dE1 BGO 46×46×6 mm · L4 S1 BGO 10 mm · L5 dE2 BGO 6 mm · L6 PSD3, L7 PSD4 (DSSD). [S ASR 2.2]
- DSSD = 8 × 8 strips, 4 mm pitch, active 32 × 32 mm (ASR) / "4 cm × 4 cm × 600 µm" (ICRC 2). Thickness 600 µm is now confirmed by a paper. [S ICRC 2]
- DSSD gives position + ΔE; BGO gives residual E; PID by ΔE–E; pulse-shape analysis helps; collimated FoV + layers act as anticoincidence. [S ASR 2.1]
- DSSDs are the trigger units; coincidence with the scintillators validates timing and trajectory; FPGA timing synced to CE-7 orbital data. [S ASR 2.2]
- DSSD readout: VATA160 ASIC (32-ch acquisition block per PCB, i.e. 2 layers × 16 ch), noise 1 fC, dynamic range 2.21×10⁻¹⁴ to 1.02×10⁻¹¹ C, dead time < 100 µs, triggers for L1 and L7, outputs level-shifted above 0 V, 14-bit ADC. FPGA encodes + compresses, TMR against SEE, test-pulse injector with adjustable width and amplitude. [S ASR 3.1, Fig 5–6]
- BGO readout: SiPMs on 4 faces summed to 4 channels per layer, dual gain (high/low), 12-bit ADC, MCU controls gain, temperature, SiPM bias. [S ASR 3.1]
- Power and links (Fig 5): 28 V from CE-7 → DC/DC → 12/5 V; 85 V detector bias; two RS-422 links to CE-7, "Engineer Data" and "Scientific Data"; RAM, ROM, OCXO on the FPGA board; thermistor + temperature control. [S ASR Fig 5]
- Requirements (Table 1): p 25–100 MeV, α 60–400 MeV, e 1–120 MeV; angle range ≤ ±30° (spectrum), ≤ ±60° (flux); angle resolution 15° for 85 %, 5° for 20 %; position 4 × 4 mm; intrinsic efficiency ≥ 80 %; BGO energy resolution ≤ 9 %; PID rate ≥ 70 %. [S ASR Table 1]
- GEANT4 (QGSP_BERT_HP): peak acceptance e 4–120, p 25–130, α 60–400 MeV; best angular resolution at θ ≈ 25–50°; trigger for "identified events" = enough energy in PSD1 and PSD2 and stopping in BGO; α band clean, e and p overlap at low energy. [S ICRC 3]
- Expected rates at solar minimum: e 0.03, p 0.003, α 0.001 counts/s. [S ICRC 3.3]

### Diagram
```mermaid
flowchart LR
 P[particle e/p/α] --> D1[PSD1+PSD2 DSSD 600 µm<br/>ΔE + x,y]
 D1 --> B[BGO dE1 6 mm / S1 10 mm / dE2 6 mm<br/>residual E → light]
 B --> D2[PSD3+PSD4<br/>exit / albedo ions]
 D1 -- e–h pairs 3.62 eV --> V[VATA160 CSA+shaper<br/>1 fC noise, <100 µs dead]
 V --> A14[14-bit ADC]
 B -- photons --> S[SiPM ×16 → 4 ch<br/>dual gain] --> A12[12-bit ADC]
 A14 --> F[FPGA: trigger L1/L7, coincidence,<br/>encode, compress, TMR]
 A12 --> M[MCU] --> F
 F -- RS-422 science --> CE7[CE-7 orbiter]
 F -- RS-422 engineering --> CE7
```

### Worked numbers (code: `t1_chain.py`)
| quantity | value | how |
|---|---|---|
| Am-241 α (5.486 MeV) in Si | 242.8 fC | E/3.62 eV × e [G] |
| filtered Am peak (Table 3, 32 strips) | 254.6 ADC | mean of ASR Table 3 [S] |
| → gain | **21.5 keV/ADC ≈ 0.95 fC/ADC** | [I] assumes zero offset after baseline subtraction |
| VATA160 range in Si energy | 0.50 – 230 MeV | 22.1 fC … 10.2 pC [I from S] |
| VATA160 1 fC noise | σ = 22.6 keV | [I] |
| measured baseline σ (Fig 8 GUI, by eye) | ≈ 2.9 ADC ≈ 62 keV | [I, approximate read] |
| noise-only resolution at 5.486 MeV | 2.65 % FWHM | 2.355·62/5486 [I] |
| MIP electron, 600 µm Si, most-probable loss | ≈ 176 keV ≈ 7.8 fC ≈ **8 ADC** | PDG Landau MPV [G] |
| p 25 / 100 MeV, ΔE in PSD1+PSD2 (1.2 mm) | 5.2 / 1.6 MeV | Bethe [G] |
| α 60 / 400 MeV, ΔE in PSD1+PSD2 | 38.8 / 6.5 MeV | Bethe [G] |
| CSDA range in BGO: p 100 MeV / α 400 MeV / p 130 MeV | 19.6 / 19.7 / 30.8 mm | Bethe [G] |
| BGO stack thickness | 22 mm = 1.97 X₀ | X₀(BGO) 11.2 mm [G] |
| photoelectrons for ≤ 9 % FWHM (pure statistics) | ≥ 685 p.e. | (2.355/0.09)² [G] |
| dead time 100 µs: max rate | 10 kcps | [I] |
| measured rate when true = 340 / 3400 cps | 329 / 2537 cps (3 % / 25 % loss) | m = n/(1+nτ) [G] |
| events per day (ICRC rates) | e 2592, p 259, α 86 | ×86400 [I] |

### What the numbers say [I]
1. **The design ranges match the BGO thickness.** A 100 MeV proton and a 400 MeV α (100 MeV/n) both stop in ≈ 20 mm of BGO; the stack is 22 mm. That is why the proton range ends near 100–130 MeV.
2. **Electrons are not contained.** 22 mm BGO is only 2 X₀, so a 120 MeV electron showers and leaks. Electron energy must come from simulation-based unfolding, not a simple sum. Good question to ask the team.
3. **Electronic noise, not the fit model, sets the alpha resolution.** σ_noise ≈ 62 keV gives 2.65 % FWHM alone; the papers measure 2.5–4.3 %.
4. **MIP electrons are hard to see in the DSSD at the alpha-test gain.** A MIP gives ≈ 8 ADC vs ≈ 2.9 ADC noise; a 5σ per-layer threshold keeps only 23 % of MIPs (4σ: 41 %, 3σ: 63 %; `t5d_pid.mip_trigger_efficiency`). The VATA160 lower range (22 fC ≈ 0.5 MeV) is also above a MIP (≈ 7.8 fC). So either flight uses a higher gain / lower threshold, or electron triggers rely on coincidence/BGO. **Ask, do not claim.**
5. **Dead time matters only in SEP storms.** At quiet-time 0.034 cps the loss is 0; at 3400 cps it is 25 %. Flux Mode exists for that regime.
6. Angle from strip centres only (MC, `mc_telescope`, layer gap ASSUMED 10 / 20 mm): RMS error 6.6° / 3.6°. Consistent with a 5–15° requirement.

### Likely questions
- Walk me from a 10 MeV proton to a number on the ground. (ionisation → e–h pairs → VATA160 → 14-bit ADC → FPGA trigger/coincidence → packet → RS-422 → CE-7 → ground decode → baseline subtract → calibrate → PID → flux)
- Why DSSD and BGO together? (ΔE + position from thin Si, E from dense BGO → ΔE–E PID + direction)
- Why are there detectors on both ends? (up–down symmetry: GCR from space, albedo ions from the Moon)
- What limits energy resolution? (electronics noise ≈ 62 keV σ, dead layer/straggling tails, strip-to-strip gain)
- What happens in a big SEP event? (dead time 100 µs, pile-up, switch to Flux Mode, correct with n = m/(1−mτ))

---

## 2. Data formats and packets

### Stated
- Baseline packet = **2064 B = 16 B header + 2048 B baseline segment**; 15 samples × 4 DSSD layers (L1, L2, L6, L7) × 16 channels. Decoder extracts timestamps, detector IDs, amplitudes. [S ASR 3.2.1]
- Raw Hex from FEE incl. timestamps and channel IDs → Hex→Dec → data structures. [S ASR 3.2]
- Two RS-422 streams to CE-7: engineering data and scientific data; Storage/Standby send T/power/status, Standby every 1 s. [S ASR Fig 5, 2.3]
- FPGA "encodes and compresses" before transmission. [S ASR 3.1]
- Channel map: ch 1–8 = X strips, ch 9–16 = Z strips (Table 2, Sec 4.2). Fig 10 caption says the reverse. **Checked today: raw − filtered in Table 3 equals the Table 2 baseline to 0.49 ADC with ch 9–16 = Z, and misses by 90 ADC with the Fig 10 mapping → the Fig 10 caption is wrong.** [I, computed from S]

### Inferred layout that fits 2048 B exactly [I]
15 × 8 B time tags + 960 × 2 B ADC words (14-bit in 16-bit) + 8 B trailer = 2048 B.
Header (16 B, ASSUMED): sync 0xEB90 · type · mode · seq u16 · coarse time u32 · fine time u16 · length u16 · CRC-16.

```mermaid
flowchart LR
 H["Header 16 B<br/>sync|type|mode|seq|time|len|CRC"] --> T["15 × 8 B time tags"] --> W["960 × u16 ADC<br/>[sample][layer L1,L2,L6,L7][ch 1-16]"] --> R["trailer 8 B<br/>n, CRC, spare"]
```

### Worked example (`t2_packets.py`)
- Build 200 packets from the Table 2 baselines with σ 2.9 ADC, corrupt one byte in packet 7, drop packet 50. Decoder: 1 CRC failure, missing seq [7, 50], per-channel mean within 0.13 ADC of Table 2, σ 2.88.
- First header bytes: `eb 90 0b 05 00 00 00 00 03 e8 00 00 08 00 64 e9`.
- Event record sizing (ASSUMED format): 186 B raw, 82 B zero-suppressed (2 hit strips/layer) → 56 % smaller.
- Volume: quiet 0.034 ev/s → 0.24 MB/day; 10 ev/s → 71 MB/day; SEP 340 ev/s → 2.4 GB/day (223 kbit/s). So quiet time is trivial; storms need histogram / rate-only products (Flux Mode logic).

### Likely questions
- Decode this hex header. (sync, type, mode, seq, time, length, CRC; show the bit/byte split)
- How do you detect lost or corrupt packets? (CRC per header and data; sequence gaps, wrap at 2¹⁶ or 2¹⁴ for CCSDS)
- Why keep raw L0? (re-processing with new calibration; never overwrite)
- How much data per day? (rate × bytes; show the three regimes above)

---

## 3. Six operating modes and the 4-layer software

### Stated [S ASR 2.3, 3.2]
| mode | what it does | link |
|---|---|---|
| Storage | heater keeps −40…+50 °C, non-essentials off, T/power/status via RS-422; Earth–Moon transfer | engineering |
| Standby | self-diagnostic, status every 1 s; **malfunction → automatic Storage**, wait for command | engineering |
| On-Orbit Calibration | ASIC current + temperature, all subsystems on, record flux, **adjust ASIC trigger thresholds and ADC gain from background**, compare with ground data | both |
| Observation | continuous events + T/V/I monitoring | science |
| Flux | high-rate flux, less trajectory/energy detail; rapid flux mapping, space-weather trend | science |
| Baseline | background with no significant particles (occultation/shielding) → noise, offsets, thermal drift | science |

Software layers: **Specification & Execution** (acquire Hex + metadata, decode) → **Data** (Hex→Dec, structures) → **Analytic** (Gaussian filtering, adaptive threshold, calibration to ground reference) → **Visualization** (flux vs time, energy histograms). One modular framework for all modes; current version offline; future onboard / near-real-time. HiL-tested modes: Baseline, Observation, Flux, Calibration.

```mermaid
stateDiagram-v2
 [*] --> Storage
 Storage --> Standby: TC (inferred)
 Standby --> Storage: self-test fault (stated, auto)
 Standby --> Calibration: TC
 Standby --> Observation: TC
 Observation --> Flux: TC / high rate (inferred)
 Observation --> Baseline: occultation (inferred)
 Baseline --> Observation
 Calibration --> Observation
 Flux --> Observation
 Observation --> Storage: fault (inferred)
```

```mermaid
flowchart LR
 A[Spec & Execution<br/>raw Hex, timestamp, ch ID] --> B[Data<br/>Hex→Dec, layer/channel arrays]
 B --> C[Analytic<br/>baseline μ, x−μ, thr μ+kσ k 0.5–1, Hyper-EMG]
 C --> D[Visualization<br/>flux vs t, spectra]
```

### Worked example (`t3_modes_layers.py`)
Mode manager with stated rule + inferred guards: Storage→Observation refused; Standby→Calibration refused at −45 °C, accepted at 5 °C; fault in Flux → auto Storage.
4-layer pipeline on 6000 synthetic hex records (8 B each, ASSUMED format): 2929 kept after the paper's threshold, peak at 250 ADC, 24 events/s.

### Likely questions
- Which mode would you use to measure pedestals in orbit, and when? (Baseline, in occultation / shielding)
- What should the software do if Standby self-test fails? (stated: go to Storage and wait)
- How would you make the 4-layer design near-real-time? (stream instead of batch; same layer interfaces; see §5c)

---

## 4. Calibration and energy resolution

### Stated
- Recipe: Gaussian fit of baseline histogram → μ_baseline; x_signal = x_raw − μ_baseline; recompute μ_signal, σ_signal; keep x_signal > μ_signal + k·σ_signal, k ≈ 0.5–1.0; single-side Hyper-EMG fit (MATLAB lsqcurvefit, bounds σ>0, τ>0, 0≤η≤1; τ init 0.5–1.5 μs as printed, η 0.5); report μ, σ, FWHM, resolution, R², χ², AIC. [S ASR 3.2.1, 4.3]
- HiL: vacuum < 1 Pa, ≈ 22 °C, > 30 000 events per layer, Am-241 5486 keV and Pu-239 5157 keV, each layer tested individually. [S ASR 4, LSENS]
- Table 4 mean resolution: L1-Z 3.29/3.35 %, L2-X 2.77/2.71 %, L6-X 3.74/3.33 %, L7-Z 2.96/3.41 % (Am/Pu); R² > 0.98. [S]
- Pu outliers L1-Z strips 1, 3, 4 and L2-X strips 1, 7; causes: low Pu energy → more rejection in filtering; and/or preamp, bonding, leakage. [S ASR 4.4]
- LSENS Table 1 (per layer, 4 models). Hyper-EMG AIC wins: Am 5+6+5+6 = 22/32; Pu 3+5+3+1 = 12/32. [S]
- Future: per-channel calibration; per-particle energy calibration (p, α, e); near-real-time event tagging + calibration tracking; monitor pedestal stability, gain variation, per-channel occupancy. [S ASR 4.4, 5]

### Recomputed from the paper tables (`t4_calibration.py`)
1. **The "94–98 % STD reduction" is the spread of per-strip means, computed as sample STD (ddof = 1).** Recomputing gives exactly 44.84 → 2.41 etc. It measures removal of per-strip baseline offsets, not a reduction of per-event noise. [I] Say it this way in the interview; it shows you read the table.
2. **Channel mapping** (see §2): Fig 10 caption is inconsistent with Tables 2–3. [I]
3. **Outlier strips are recovered automatically**: robust z (median/MAD) on Pu gain E/ADC flags exactly L1-Z 1, 3, 4 and L2-X 1, 7 (the paper's list), plus L7-Z strip 2, which is high under Am too (22.2 keV/ADC) → a real gain difference, not a fault. [I]
4. **Two-point calibration from Table 3 means does not work.** Am and Pu are only 329 keV ≈ 15 ADC apart, so 1 ADC of error moves the gain by ~7 %. L6-X gives offsets of −1.1 to −4.0 MeV and Am/Pu ratios 1.036–1.052 instead of 5486/5157 = 1.064. Table 3 holds means of thresholded data, not fitted centroids. → this is why the paper asks for per-particle calibration at higher energies. [I]
5. **Noise budget**: FWHM of 140–205 keV; electronic σ ≈ 62 keV explains most; "other" σ 0–62 keV (L2-X Pu is fully explained by noise). The Fig 8 σ is read by eye from one DSSD, so treat as ±10 %. [I]
6. **LSENS critique**: G+Exp-tail χ²/DoF = 0.017–0.086 on L1, L2, L6, L7 for Am, far below 1 → bin errors over-estimated or χ² not normalised the usual way; R² spans only 0.982–0.996 so it cannot rank models; AIC and χ² can. Ask how σ_i was defined. [I]
7. ASR Table 4 vs LSENS Hyper-EMG (Am): L1 3.29 vs 3.09 %, L7 2.96 vs 2.92 % → not the same fit set; quote each with its paper. [I]
8. Synthetic spectrum at the paper's scale (peak 254 ADC, σ 3, two-component tail): AIC = χ² + 2k (the same weighted likelihood the fit minimises): Gaussian 2928, EMG 689, G+Exp 406, **Hyper-EMG 72**; χ²/DoF 41 → 0.89; R² 0.978–0.999. Hyper-EMG wins, as in LSENS. Score AIC with the likelihood you fitted: an unweighted-RSS AIC wrongly put EMG ahead of G+Exp here (caught in PR review). [I]

```mermaid
flowchart TD
 B0[Baseline run: Gaussian per channel μ,σ] --> S1[x = raw − μ]
 S1 --> S2{thr = μ_sig + kσ_sig<br/>k 0.5–1}
 S2 -- keep --> F[Hyper-EMG fit per strip]
 F --> Q[QA: R², χ²/DoF, AIC, robust-z gain]
 Q --> G[gain keV/ADC per strip → versioned calib table]
 Q -- outlier --> X[flag strip: dead / weak / noisy]
```

### Likely questions
- Compute resolution from σ = 3.2 ADC at 254 ADC. (FWHM 7.5 ADC, 2.97 %)
- Why Hyper-EMG and not Gaussian? (low-energy tail from charge trapping / edge losses; AIC, χ²)
- Why not use R² to choose the model? (all > 0.98)
- How would you calibrate electrons at 1–120 MeV if the lab only has 5 MeV alphas? (MIP peak in flight, GEANT4, beam test, per-particle calibration)
- What does "94–98 % noise reduction" really measure? (strip-to-strip spread of means)

---

## 5. Where an AI / computing engineer adds value (paper's own next steps)

All of §5 is **[I]**, designed by me and tested on simulations built from the paper scales. Figures in `out/`.

### 5a. Automated per-channel calibration + QA (`t5a_autocal.py`)
64 channels (Table 2 baselines), Am+Pu, 5 faults injected (dead, 2 × low gain, noisy, pedestal shift).
- Constrained 2-peak EMG fit (Pu position tied to Am by 5157/5486) → gain error median **0.12 %**, max 0.49 %; free two-point fit 0.44 %.
- QA by relative deviation from the fleet median (gain > 5 %, width > 1.5×, pedestal residual > 3σ): **5/5 faults found, 0 false flags.**
- **Lesson found by the test:** the paper's threshold μ_sig + kσ_sig depends on the data mix. With 50 % no-hit samples it sits at 215 ADC (Pu line at 240 survives). With no baseline samples it sits at 252 ADC and **removes the Pu line** → 59 false flags. Using 5 × σ_baseline from Baseline Mode instead gives 5/5, 0 false. This matches the paper's own guess that low-energy Pu events were "rejected during the noise filtering stage".

### 5b. Long-term channel diagnostics (`t5b_monitor.py`)
30 days, 10-min HK, 2-h orbit thermal cycle + lunar month, test-pulse gain tracking, ICRC event rate (367 hits/channel/day). Faults: pedestal step ch7 day 10, gain drift ch22 day 15, hot strip ch40 day 20, dead ch55 day 25.
| method | found (day) | false alarms |
|---|---|---|
| fixed ±5 ADC limit on raw pedestal | none useful | 64/64 channels (thermal cycle) |
| pedestal: temperature regression + CUSUM | ch7 d10.0, ch55 d25.0 | 0 |
| gain: test-pulse regression + CUSUM | ch22 d15.45 | 0 |
| occupancy: daily Poisson z vs fleet median | ch40 d20, ch55 d25 | 0 |
| Isolation Forest (4 daily features) | ch55 d25, ch7 d29 only | 0 |
| robust-z on the same 4 features | **all 4 on the onset day** | 0 |
Message: remove known physics (temperature) first, then simple explainable statistics; generic ML (Isolation Forest) did worst here because values far outside the training range get capped scores.

### 5c. Near-real-time ground processing (`t5c_nrt.py`)
- Streaming pedestal (Welford with forgetting α = 0.01): tracks a 10 ADC drift to 0.2 ADC, σ 2.92.
- SEP onset: Poisson CUSUM on 1-min counts, quiet 0.034 cps → alarm **1 min after onset**, no alarm on a quiet day. Dead-time correction: peak 1636 cps true, 1400 measured (14 % loss), 1628 corrected.
- Jovian electrons: 1000 daily counts (≈ 2600/day), Lomb–Scargle finds **398.5 d** vs 398.9 d synodic period. Supports ICRC's "temporal filtering" idea for separating Jovian from GCR electrons.

```mermaid
flowchart LR
 DL[downlink pass] --> DEC[decode + CRC + gaps] --> PED[streaming pedestal<br/>Welford] --> TAG[event tagging<br/>thr, PID] --> RATE[rate + dead-time corr] --> ALR{CUSUM SEP?} -->|yes| AL[alert space weather]
 TAG --> CAL[calibration tracking<br/>test pulse, MIP peak] --> MON[channel health<br/>ped / gain / occupancy]
```

### 5d. ML particle ID (bonus, `t5d_pid.py`)
Toy ΔE–E model (Bethe + Landau, BGO 9 %, electron leakage, 62 keV noise). Cut-based: e 94.4 %, p 99.5 %, α 99.9 %; gradient-boosted trees ≈ 100 %. The toy is easier than GEANT4 (ICRC sees e/p overlap), so the real point is the pipeline: train on GEANT4 + calibration data, report per-class PID rate vs the ≥ 70 % requirement, check on flight MIP/α samples.

### 60-second answer (EN)
"The paper itself lists the next steps: per-channel calibration, per-particle energy calibration, near-real-time event tagging and calibration tracking, and long-term monitoring of pedestal, gain and occupancy. I would build those as a pipeline on top of the existing four layers. I tested a prototype on simulations built from the paper's tables: constrained fits give per-strip gain to about 0.1 %, robust statistics find all injected faults on day one with no false alarms once temperature is regressed out, and a Poisson CUSUM flags an SEP onset within a minute. I also re-computed the paper's tables and found that the threshold rule can remove the lower Pu line when there are few baseline samples, which matches what the authors saw."

### TH สั้น
"งานถัดไปที่เปเปอร์เขียนไว้เอง คือ calibrate ราย channel, calibrate แยกตามชนิดอนุภาค, ประมวลผลแบบ near-real-time และเฝ้าดู pedestal, gain, occupancy ระยะยาว ผมทำต้นแบบทดสอบกับข้อมูลจำลองจากตารางในเปเปอร์แล้ว: gain ต่อ strip ผิดพลาดราว 0.1 %, เจอ fault ที่ฉีดเข้าไปครบตั้งแต่วันแรกโดยไม่มี false alarm หลังตัดผลของอุณหภูมิออก และจับ SEP onset ได้ใน 1 นาที"

---

## Errors and inconsistencies found in the papers [I, computed]
1. ASR Fig 10 caption (ch 1–8 = Z) contradicts Table 2/Sec 4.2 (ch 1–8 = X); Table 3 arithmetic supports Table 2.
2. S1 BGO: "read by 12 photodiodes" (Sec 2.2) vs "each BGO layer comprises 16 SiPMs" (Sec 3.1).
3. DSSD size: active 32 × 32 mm (ASR) vs "4 cm × 4 cm × 600 µm" (ICRC; probably wafer vs active area).
4. Abstract says "first continuous MeV-range cosmic electron measurements"; intro says continuous 100 MeV electron observations "have rarely been reported". The Mahidol highlight's "100-MeV-range" wording is not the abstract.
5. LSENS G+Exp χ²/DoF ≈ 0.02 (≪ 1).
6. Hyper-EMG tail constants τ are "initialized with 0.5–1.5 µs" (ASR 4.3), but the fit is on a pulse-height (ADC) histogram, so τ should be in ADC units. Probably a unit slip; ask if they also fit waveforms in time.
7. ALIGN paper calls MATCH "the ALIGN payload on the Chang'e-7 orbiter" (typo).

## Questions to ask the team (good interview closers)
- Is the flight DSSD gain/threshold different from the alpha HiL setting, given a MIP gives ~8 ADC vs ~3 ADC noise?
- How is electron energy reconstructed with only ~2 X₀ of BGO?
- Is the threshold computed from Baseline-Mode σ or from the signal distribution in flight?
- What is the downlink budget per day, and is Flux Mode triggered by command or onboard rate?

---

## 6. Round 2 worked examples (DSSD/BGO, SAA, dead time, link budget), matched to the drill findings
Code: `code/t6_extra.py` (also in `run_all.py`). Added 19 Dec after the drill rounds (exam-kit/drills/DRILL-LOG.md R1.2, R6.3, R7.2, R8.2, R8.3).
Extra sources: IAEA decay data [Am-241](https://www-nds.iaea.org/act_ddl/data/Am-241_com.pdf), [Pu-239](https://www-nds.iaea.org/act_ddl/data/Pu-239_com.pdf); Moon in magnetotail 5–6 days per orbit, [arXiv 2301.02189](https://arxiv.org/pdf/2301.02189); Fermi LAT SAA handling, [arXiv 0904.2226](https://arxiv.org/pdf/0904.2226); SAA definition and Queqiao-2 relay numbers from Wikipedia (secondary).

### 6A. DSSD / BGO
- **Alpha sources are multiplets** [S IAEA]: Am-241 5486 keV 84.45 %, 5443 keV 13.23 %, 5388 keV 1.66 %; Pu-239 5156.59 keV 70.79 %, 5143.82 keV 17.14 %, 5105.81 keV 11.87 %. At MATCH resolution (σ ≈ 70 keV, FWHM ≈ 165 keV) the lines merge.
- Worked [I]: intensity-weighted means are 5478.6 keV (Am) and 5148.4 keV (Pu). A single-peak fit with a low-energy tail lands about 23 keV (Am) and 24 keV (Pu) below the main line. Because both peaks shift by about the same amount, the two-point **gain** error is only −0.37 %, but the fitted **offset** (off = E_Am − gain·ADC_Am) comes out about **+43 keV** instead of 0. Calibrated energies then read about 42 keV high at 170 keV (MIP region), 39 keV high at 1 MeV, and 23 keV high at the Am peak. Drill R8.3 found the same trap: fit a fixed-ratio multiplet and take the gain from two sources. The papers quote only the main-line energies (5486 and 5157 keV) and do not say whether they modelled the multiplets.
- **BGO dual gain** (high/low gain is stated; the gain ratio and counts per MeV below are my assumptions) [I]: with a high gain of 40 counts per MeV and a ratio of 16, the high-gain channel saturates (4095 counts) at 102 MeV and the low-gain channel reaches 1638 MeV. The ratio is estimated from events where both channels are valid (high gain below 3800, low gain above 20 counts): median 15.99, linear fit 16.01. After merging the two channels, the 95th-percentile energy error is 1.8 %, inside the ≤ 9 % BGO requirement.
- **Accidental coincidences** (the coincidence window is my assumption, 1 µs): R_acc = 2τR₁R₂ → 2×10⁻⁸ /s when quiet; 18 /s when both layers see 3000 cps in a solar particle (SEP) storm. Coincidence logic stops being clean exactly when Flux Mode is needed.

### 6B. SAA versus lunar orbit
- The SAA is where the inner Van Allen belt comes closest to the Earth, down to about 200 km over the South Atlantic [S Wikipedia]. Fermi LAT stops triggering and recording science there; it uses a 12-vertex GPS polygon and loses about 13 % of observing time [S arXiv 0904.2226]. **MATCH in lunar orbit never meets the SAA.** It crosses the radiation belts only during the Earth–Moon transfer, which is exactly when the paper puts it in **Storage Mode** [S ASR 2.3].
- What plays the SAA's role for MATCH (a known, predictable cause of rate changes) [I]:
  1. **The Moon blocks the sky.** Seen from 200 km the Moon's angular radius is 63.7° (the paper says ≈ 64°), so it blocks 27.9 % of the sky. The upward- and downward-facing ends of the stack see different populations: GCR from above, albedo ions from the Moon.
  2. **The magnetotail.** The Moon spends 5–6 days of every orbit around the Earth inside the Earth's magnetotail [S arXiv 2301.02189]. ALIGN and ICRC both name magnetotail effects as a science objective [S].
  3. **Earth occultation of the telemetry link.** In the worst case the Moon hides the orbiter from the Earth for 35.4 % of each 2-hour orbit (42 minutes), so data must be stored and forwarded (the same problem as drill R1.2).
- Worked example [I], the same idea as drill R7.2 (an SAA-aware baseline). Simulated 60 days of hourly counts, with the rate assumed 30 % lower inside the magnetotail (an assumption, not a MATCH result) and a real +25 % event lasting 6 hours. A global baseline catches 6 of 6 event hours but raises 264 false-alarm hours (every hour spent in the tail). A context baseline (a separate median inside and outside the tail) catches 6 of 6 with **0 false alarms**. Lesson from the drill: the training data must cover both states, so train on at least one full lunar month.

### 6C. Dead time (VATA160 < 100 µs, stated)
| true cps | non-paralyzable formula / sim | paralyzable formula / sim |
|---|---|---|
| 100 | 99.0 / 101.2 | 99.0 / 101.2 |
| 1 000 | 909 / 913 | 905 / 909 |
| 3 000 | 2 308 / 2 313 | 2 223 / 2 225 |
| 10 000 | 5 000 / 5 000 | 3 679 / 3 683 |
| 30 000 | 7 500 / 7 503 | 1 494 / 1 493 |
- [I] If the dead time is paralyzable, the measured rate peaks at 1/(eτ) = **3679 cps** and then *falls*, so one measured rate maps to two true rates. In a big SEP storm that would turn a rising storm into an apparent "drop". Fixes: an FPGA live-time counter (rate = counts / live time; 2537 counts at 0.746 live fraction gives 3401 cps), or the busy fraction, or a test-pulser rate scan in Calibration Mode to find out which dead-time model the electronics follow. Simulation agrees with the formulas to within 0.5 % (drill R6.3 found the same).
- Quiet time (0.034 cps from ICRC): dead-time loss is about 3×10⁻⁶, negligible.

### 6D. Link budget and data volume
- Path: MATCH → RS-422 (separate science and engineering links) [S] → CE-7 orbiter → Earth, either directly or via the Queqiao-2 relay. Queqiao-2: 4.2 m antenna, Ka-band to Earth at about 100 Mbit/s on average [S Wikipedia, secondary]. The CE-7 orbiter's own downlink rate is **not public** (not in the CE-7 payload paper).
- Free-space path loss at X-band, 8.4 GHz [G]: 222.1 dB (perigee 363,300 km), 222.6 dB (mean 384,400 km), 223.1 dB (apogee 405,500 km). One-way light time is 1.28 s.
- Example budget (orbiter numbers assumed: EIRP 20 dBW, 3 dB losses, required Eb/N0 2.5 dB plus 3 dB margin). A 35 m ground dish (35 m antennas are listed for China's Kashgar station) gives 67.6 dBi, and with Tsys 50 K that is G/T 50.6 dB/K. Result: C/N0 73.1 dBHz, so about **5.7 Mbit/s**.
- MATCH's share of that link: 22 bit/s when quiet (0.0004 %), 6.6 kbit/s at 10 events/s (0.11 %), 223 kbit/s in an SEP storm (3.9 %). Buffer needed for a 12-hour gap with 2× margin: 0.24 MB, 71 MB and 2.4 GB respectively. So data volume becomes a problem only during SEP storms, which is why Flux Mode (rates rather than full events) exists.

### Likely questions (round 2)
- Why does the Am-241 peak sit slightly below 5486 keV, and does that matter? (The 5443 keV line and the low-energy tail pull it down. The gain barely changes (−0.37 %), but the two-point offset comes out about +43 keV, so low-energy deposits read about 40 keV high. Fit a fixed-ratio multiplet.)
- Does MATCH need SAA handling? (Not in lunar orbit; Storage Mode during the belt crossings on transfer. Its "SAA" is the magnetotail, the Moon blocking the sky, and occultation of the link.)
- What happens to the count rate in a huge SEP storm? (Dead-time saturation; if the dead time is paralyzable the measured rate falls above about 3.7 kcps. Use a live-time counter; switch to Flux Mode.)
- Is MATCH's downlink a bottleneck? (Not in quiet time, about 0.24 MB/day; yes during SEP storms.)

---

## 7. Round 3 worked example: how many events per second? (three levels)
Code: `code/t7_rates.py` (in `run_all.py`). Sources: ICRC PoS(2025)1357 §3.2–3.3 [S]; LISA Pathfinder radiation monitor, GCR protons > 70 MeV 0.329 (Mar 2016) to 0.397 (Dec 2016) /cm²/sr/s, [arXiv 1711.07427](https://arxiv.org/pdf/1711.07427) [S]; Sullivan (1971) two-disc geometric factor G = π²/2·[(r₁²+r₂²+l²) − √((r₁²+r₂²+l²)² − 4r₁²r₂²)] [S formula].
- [S] ICRC counts only **identified events**: enough ΔE in PSD1 **and** PSD2, and the particle **stops in the BGO**. Peak acceptance e 4–120, p 25–130, α 60–400 MeV. Expected rates e 0.03, p 0.003, α 0.001 cps (solar minimum).
- [I] Geometric factor of two 32 × 32 mm squares (Monte Carlo) vs equal-area discs (Sullivan) agree within 2 %: l = 1 cm → 18.2 cm² sr, 3 cm → 7.0, 7 cm → 1.9. The layer spacing is **not published**, so l is an assumption.
- [I] With l = 3 cm and the LPF proton flux (~0.36) + 15 % He + 1 % e: **raw penetrating coincidences ≈ 2.9 cps**, which is **~86× the identified rate (0.034 cps)**. Most triggers are particles that pass straight through (MIP-like), not stopping ones. Implied mean flux inside the acceptance windows ≈ 5×10⁻³ /cm²/sr/s.
- [I] Drill R11.2 assumed 4 /cm²/s/sr × 1.87 cm² sr = 7.5 ev/s. That is ~10× the measured GCR flux, ~3× the raw estimate here and ~220× the ICRC identified rate. Daily volume at 56 B/event: identified 0.16 MB, raw 14 MB, drill 36 MB. The drill's conclusion (storage is not the problem; SEP is) still holds.
- [I] Dead-time loss at the raw rate is 3×10⁻⁴ (τ 100 µs): negligible outside SEPs.
- Interview line: "In the papers' sense an *event* is a particle that stops in the BGO, ~0.03 per second. The trigger rate including pass-through particles is probably ~100× higher, so the onboard filter, not the downlink, sets the science data volume in quiet time."
- Likely questions: What is a geometric factor and its unit? (cm² sr; area × solid angle that converts flux to rate.) Why does the identified rate depend on energy? (A particle must stop in 22 mm of BGO, so only a window of energies counts.) What if the trigger rate is 100× the science rate? (Filter onboard; keep pass-through counts as a rate histogram for monitoring.)
