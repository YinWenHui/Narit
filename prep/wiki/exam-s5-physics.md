---
type: topic
tags: [narit, exam, physics, space-weather, neutrons, rank-5]
sources: [p-mahidol-asr, p-match, p-align-pos]
updated: 2026-12-19
---
# S5 Particle + space-weather basics for MATCH and ALIGN (rank 5, score 27)
Links: [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/entities/ce7-match]] [[LLM-Wiki/wiki/entities/ce8-align]] [[LLM-Wiki/wiki/topics/exam-s4-detector-signal]] [[LLM-Wiki/wiki/glossary]]

## Radiation sources ‹G› unless cited
| source | what | energy | time behaviour | relevance |
|---|---|---|---|---|
| GCR galactic cosmic rays | ~87% protons, ~12% He, ~1% heavier nuclei + electrons, from outside heliosphere | MeV–beyond TeV, peak ~GeV | slow, anti-correlated with solar cycle (solar max → fewer GCR); Forbush decrease after CME | background dose, MATCH electrons/ions |
| SEP solar energetic particles | protons, ions, electrons from flares/CME shocks | keV–GeV | bursts hours–days; rapid onset | space-weather alerts, astronaut safety |
| Jovian electrons | electrons from Jupiter magnetosphere | MeV | modulated ~13-month synodic period | MATCH target ‹V› [p-mahidol-asr] |
| lunar albedo | secondaries from GCR hitting regolith: protons, alphas, neutrons, gammas | — | follows GCR | MATCH albedo ions ‹V› [p-mahidol-asr]; ALIGN albedo neutrons ‹V› [p-align-pos] |
| Earth magnetotail | Moon passes through it ~ few days each month near full Moon | — | periodic | ALIGN objective: magnetotail effect on GCR transport ‹V› [p-align-pos] |
Moon has no global magnetic field and no thick atmosphere → surface fully exposed ‹V› [p-align-pos].

## MATCH (CE-7 orbiter) recap ‹V› [p-mahidol-asr, p-match] chk:2026-12-19
objectives: space-weather science + alerts; Jovian + GCR electrons; lunar albedo ions (alpha, protons), backscattering · DSSD position + BGO energy · expected first continuous MeV-range (published wording; Mahidol highlight says 100-MeV, see conflicts c9) cosmic electron measurements from lunar orbit · ranges p 25–100 MeV, α 60–400 MeV, e 1.0–120 MeV · 7-layer stack = 4 DSSD silicon (L1–L2 top, away from Moon; L6–L7 bottom, facing Moon, albedo) + 3 BGO crystal (L3–L5) [p-asr2026-full].
Why 2 faces: separate incoming (from sky) vs albedo (from Moon) by direction ‹G›.

## ALIGN (CE-8 lander) facts — read full paper PoS(ICRC2025)1279 on 2026-12-19 ‹V› [p-align-pos]
- Full name: Assessing Lunar Ion-Generated Neutrons; Sino-Thai cooperation, selected for Chang'E-8 under ILRS programme; mounted on outside wall of the CE-8 lander; lunar south polar region
- Authors Mahidol + NARIT + NSSC (CAS) + Chulabhorn Royal Academy; speaker Kullapha Chaiwongkhot (Mahidol)
- Measures cosmic-ray-generated albedo neutrons (sensitive to topography, subsurface composition, hydrogen/water ice) + high-energy particle rates; 3 detector modules for directional distribution; fixed lander = stable platform for time variation
- Objectives: SEP monitoring (real-time radiation warnings, compare with orbital data → temporal vs spatial), GCR flux variation (solar cycle, Forbush), Earth magnetotail effect, albedo neutron flux at ILRS site (synergy with MATCH on CE-7 orbiter), dose + subsurface water ice
- Layers (Table 1): Al shield front 10 mm · EJ-254 boron-doped plastic Ø50×12 mm, thermal n 0.01–0.4 eV, SiPM readout, threshold 300 keV · CLYC (Cs2LiYCl6:Ce) Ø50×50 mm, epithermal→fast 0.4 eV–1 MeV, PMT readout, threshold 600 keV, n/γ pulse-shape discrimination · B4C shield 10 mm sides+back · BC-408 plastic anti-coincidence (veto) 5 mm, threshold 700 keV
- Reactions: ¹⁰B(n,α)⁷Li Q=2.31 MeV (EJ-254) · ⁶Li(n,t)α Q=4.78 MeV (CLYC thermal/epithermal) · ³⁵Cl(n,p)³⁵S Q=0.615 MeV (CLYC fast)
- Neutron classes (Fig 5): thermal 0.01–0.4 eV · epithermal 0.4–100 eV · fast 200 keV–10 MeV
- GEANT4 used for deposited-energy spectra, efficiency vs energy, shielding (B4C, Cd, PE at 1/3/5/10 mm); EJ-254 optimum 8–10 mm; 1 mm Cd on all sides except front
- Inconsistencies inside paper: EJ-254 12 mm (table) vs 8–10 mm optimum (text) vs 10 mm (Fig 4); B4C (table) vs Cd (text) → [[LLM-Wiki/wiki/conflicts]] c7
- Future work: shielding to separate RHU (radioisotope heater unit) neutrons from lunar albedo, engineering design, flight models, calibration, **development of data processing algorithms** (AI/computing fit for this role)
- Funding: TSRI, NRCT, NSTDA; thanks CNSA

## Particle ID basics ‹G›
- ΔE–E telescope: thin layer measures ΔE ∝ z²/β² (Bethe–Bloch), thick layer measures residual E → species form separate bands in ΔE vs E plot (p, d, α, e)
- electrons: low dE/dx (minimum ionising), long tracks, shower in BGO
- MIP in 300 µm Si ≈ 80 keV most probable (Landau distribution, not Gaussian)
- neutrons: no charge → detect via capture/recoil reactions (above); veto layer rejects charged particles (anti-coincidence)
- pulse-shape discrimination (PSD): neutron vs gamma by tail/total charge ratio in CLYC

## Practice
Q1. Why measure neutrons on the lunar surface? A: albedo neutrons come from GCR/SEP hitting regolith; flux + energy reveal hydrogen (water ice) because H moderates neutrons (epithermal dip), and they add to astronaut dose; ALIGN gives ground truth for radiation models at ILRS site.
Q2. How does ALIGN reject cosmic-ray protons? A: BC-408 anti-coincidence shell: an event with a veto hit is charged → rejected.
Q3. MATCH vs ALIGN in one line each. A: MATCH = charged-particle hodoscope (electrons, protons, alphas) on CE-7 orbiter ~200 km, DSSD+BGO; ALIGN = neutron detector (thermal–fast) on CE-8 lander, EJ-254 + CLYC + veto. Together: orbit input spectrum vs surface response.
Q4. Count rate drops 5% for days after a CME, then recovers. Name? A: Forbush decrease (GCR shielded by CME magnetic structure).
Q5. Which data analysis would you build for ALIGN? A: PSD n/γ separation (ML classifier on pulse features), veto logic, rate vs time with solar/magnetotail context, RHU background subtraction, anomaly detection on HK, comparison with GEANT4 predictions.

## TH one-liners
- GCR = รังสีคอสมิกจากนอกระบบสุริยะ, SEP = อนุภาคพลังงานสูงจากดวงอาทิตย์ (เกิดเป็นช่วงสั้น), albedo = อนุภาคทุติยภูมิที่สะท้อน/เกิดจากผิวดวงจันทร์
- ALIGN วัดนิวตรอนบนยานลงจอดฉางเอ๋อ 8 ใช้ EJ-254 (thermal) + CLYC (epithermal–fast) + BC-408 (veto)
