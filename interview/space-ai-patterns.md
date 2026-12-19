---
type: topic
tags: [space-ai, architecture, simulation, catalog, 3d, general-knowledge]
sources: [n-arch, n-catalog, n-simux, n-3dkit, w-im3, w-firefly-spaceng]
updated: 2026-12-19
---
# Space AI: design patterns, model catalog, sim/UX tools (pointer ingest)
Links: ai-roles-in-match notion-design-pages interview-qa-ranking exam-s12-spacecraft-gnc-3d
Rule: general domain knowledge, no NARIT facts. Claims ✅ on Notion = checked vs secondary/press link by Claude 19 Dec → ‹S›. Re-checked today → ‹V›.

## 10 patterns (n-arch) — interview ammo
1 AI on top of deterministic safe floor (limits, watchdog, safe mode); rule layer overrides ‹G›
2 Cross-check sensors, never silently drop one: HAKUTO-R M1 (26 Apr 2023) rejected correct altimeter after crater rim, ran out of fuel ‹S› [n-arch]
3 Design for failure: Chandrayaan-3 zone 4×2.5 km, 2 OBCs, more fuel ‹S›
~~4 Patchable stack: IM-1 (22 Feb 2024) safety switch left on rangefinders → switched to NASA NDL lidar via patch~~ ‹X› (conflicts c10)
4 Pre-launch checks + graceful degradation: IM-1 (22 Feb 2024) laser rangefinder safety switch left on; NDL patch attempt failed; landed on IMU + optical nav, tipped over ‹V› [p-ntrs-im1ndl] chk:2026-12-19
5 Onboard small+fast / ground big+slow; send results not raw: CogniSAT-6 Dynamic Targeting loop 60–90 s ‹V› [p-jpl-dt] chk:2026-12-19; SBC-2 1.8 GB→92 KB ‹S›
6 Mode-based autonomy (Hera 3 nav modes) ‹S›
7 Distributed: leader election + backup, availability > consistency (CADRE arXiv 2502.14803) ‹S›
8 Component framework: F Prime (Ingenuity, CADRE), cFS, Space ROS ‹S›
9 Sim must match target (HAKUTO-R site change w/o terrain data) ‹S›
10 Human approval at autonomy edge (LLM ops assistant ground-only) ‹G›
- CADRE not flown yet: IM-3 slipped, NET Q1 2027 ‹V› [w-im3] chk:2026-12-19 → don't say "CADRE flew"
- Firefly acquired Space-ng (Blue Ghost TRN) 25 Jun 2026 ‹V› [w-firefly-spaceng] chk:2026-12-19
- Map to MATCH: Edge = small filter + time budget + rule fallback; Mid = never drop stream, keep L0; App = re-run calib/PID on Geant4 after every change ‹U› (Claude proposal)

## Model catalog (n-catalog)
- Onboard: INT8 small NN on FPGA/VPU (hls4ml, Vitis AI; Versal AI Edge XQR Class B 2025) ‹S›; Φsat-2 multi AI apps ‹S›
- Ground TS FMs: Chronos-2 (120M, Apache-2.0, Oct 2025), TimesFM 2.5 (200M, 16K ctx), Moirai 2.0, Lag-Llama 2.45M ‹S›
- Vision: SAM 3/3.1, DINOv3, YOLO26 (14 Jan 2026) ‹S›
- Particle-detector analogue: DAMPE DL track/charge + CNN energy (arXiv 2206.04532, 2503.10521) ‹S›; Surya heliophysics FM 366M (arXiv 2508.14112) ‹S›
- MATCH-specific use rows = proposals ‹U›; no evidence MATCH runs onboard AI ‹V› [p-asr2026-full]
- Answer frame: location → input → model+why → limits (power/radiation/bandwidth/cert) → metric → fallback ‹G›

## Sim/UX tools (n-simux)
- Viewers: NASA Eyes, AROW (Artemis II), OpenSpace (MIT, SPICE), KeepTrack (AGPL), Cesium Moon ‹S›
- Engines: GMAT (R2025a), Orekit 13.x, Basilisk+Vizard, RocketPy ‹S›
- MCS UIs: Open MCT (Apache-2.0), Yamcs (AGPL, XTCE), OpenC3 COSMOS ‹S›
- Twins: Lockheed+NVIDIA NOAA EODT (OpenUSD/Omniverse), NASA DUST (Unreal) ‹S›
- Pitch: compute offline (GMAT/Orekit/Geant4) → one packet schema → Open MCT + Three.js/Cesium ‹U›

## 3D kit (n-3dkit)
- 3 single-file Three.js r170 scenes (system overview, MATCH-like payload, spacecraft cutaway); files in project narit-exam/3d/ ‹U› (not browser-GPU tested)
- OpenUSD Core Spec 1.0 announced 17 Dec 2025 (AOUSD/Linux Foundation) ‹S›; Isaac Sim 5.0 GA 11 Aug 2025 ‹S›; PhysX GPU code open Apr 2025 ‹S›
