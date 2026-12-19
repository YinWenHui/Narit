---
type: topic
tags: [narit, exam, workflow, router, fallback]
sources: [kit-console, p-hr]
updated: 2026-12-19
---
# Exam-day console: router, master prompt v2, runbook, fallback, pre-flight
Links: [[LLM-Wiki/wiki/topics/exam-day-workflow]] [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/index]]
Files: `LLM-Wiki/exam-kit/console/` (cloud copy /mnt/project-files/exam-kit/console/). Built + tested 2026-12-19 ‹V› [kit-console].

## Files
| file | use | test result 2026-12-19 |
|---|---|---|
| RUNBOOK.md | 1-page minute plan 08:45–11:00, mode table (AI allowed? typed/handwritten?) | — |
| MASTER-PROMPT-v2.md | replaces v1: ANSWER-first, built-in router, points→length, multi-part, `short`/`check`/`th` commands | not run on claude.ai (no access from cloud) ‹U› → test Sunday |
| router.py | `python router.py "question"` → route id, sheet, tool, first command, lite fallback, add-on | router_tests 58/58; held-out 20/20 (18/20 first pass); router_drills 39/39 (R1–R8: 14/24 first pass → 24/24; R9–R13 added 15:45Z: 7/15 first pass → 15/15 after OBT/CUC, rollup, document DB, batching/rollback keywords) |
| lite.py + lite_boot.py | stdlib-only kit: parse, stats, flags (limit/robust-z/jump/stuck, detrend), SVG plot, CCSDS decode/CRC, calibration, peak moments, Poisson, P/R/F1, AUC, S8 calcs, quaternion/orbit/Hohmann, Lomb-Scargle period | test_lite.py 88 OK 0 BAD vs full + drill kits (calc_kit, design_kit, sql_kit, stream_kit, pulse_kit, ai_edge_kit, tmkit R7); 15/15 known answers with numpy blocked |
| cheatsheet.html | ONE offline file (laptop+phone): router (same weights as router.py), 22 calculators (incl. lunar eclipse + battery, backlog drain, link budget, rigidity+Bethe, geometric factor, false-alarm/N-of-M, MLP budget, store-forward, retention, paralyzable dead time), master prompt copy, full EXAM-PACK search, runbook/fallback/pre-flight | Playwright offline: router 117/117 = Python, calculators 27/27 checks = lite.py, 0 JS errors, 0 network requests |
| FALLBACK.md | failure → action table (Wi-Fi, claude.ai, usage limit, Python, matplotlib, astropy, dotnet, Notion, OneDrive, laptop) | — |
| PREFLIGHT.md | Sunday-night checklist with expected outputs | — |
| build_cheatsheet.py | rebuild cheatsheet after EXAM-PACK changes (build_pack.sh calls it) | — |

## Route ids (router.py, cheatsheet)
S1 anomaly/FDIR (+SAA, false-alarm budget, Mahalanobis) · S2 plot values · S3 design/pipeline · PKT packet/CRC · S4 calibration/spectrum/Poisson · S5 physics/ALIGN · S6 SQL/NoSQL · S7 C# · S8 calc · S9 ML · S10 MATCH paper · S11 astro · S12 GNC/orbit · FACT NARIT/CE-7/CE-8 · WEB dashboard/3D · ESSAY · AIROLE onboard vs ground/MCU budget · STREAM late data/exactly-once/pagination/downlink scheduling (stream_kit, B3) · PULSE shaping/pile-up/dead time (pulse_kit) · ANY → search pack.
Weights: language words decisive (C# 9, SQL 6). Ties → earlier route. Thai keywords included.

## Drill-kit known answers (lite = kits, 19 Dec) ‹V› [kit-console]
- link_budget(10 W, 20 dBi, 8.45 GHz, 4e5 km, 13 m dish, 100 K, 3 dB) → C/N0 71.578 dBHz, R_max 4.05 Mbit/s, margin 6.07 dB at 2 Mbit/s
- 100 MeV p: R 0.4446 GV, β 0.428; Bethe dE in 300 µm Si: 50 MeV 691 keV, 100 MeV 409 keV · geometric factor r=2,2 cm l=5 cm 4.858 cm² sr
- 1 FA/day, 50 ch, 1 Hz → k 5.17σ single, 2.74σ with 3 consecutive · MLP 12-8-3-8-12 → 271 params, 240 MACs, 9.6 µs @50 MHz 0.5 MAC/cycle
- store-forward 150 kbit/s, 2×90 min @2 Mbit/s → 3240 MB onboard (1 missed pass, 2×), drain OK, latency 10.5 h · 40 ch 1 Hz 10 y tiers 9.29 GB vs 303 GB raw

- 100 km lunar orbit: longest shadow 46.47 min, β* 71.01°; 15 W, 30 % DoD, 90 % → battery ≥ 43.0 Wh · backlog 3-day outage + 1-day ×100 burst at 4× capacity → 34 days

## Known answers used as tests ‹V› [kit-console]
- CRC-16/CCITT-FALSE("123456789") = 0x29B1 · packet 0101C0050004616263514A → APID 257, TM, seq 5, CRC ok
- Am-241 2186 / Pu-239 2055 ADC, σ 25 → gain 2.5115 keV/ADC, offset −0.00403 MeV, R 2.695 % FWHM (lines 5.486/5.157 MeV ‹G›)
- 15 counts in 3 s on 2 /s background → p = 1.400e-3, 2.989 σ (simple formula 3.67 σ overstates)
- Lunar circular orbit: 100 km → 117.79 min; 200 km → 127.54 min · LEO 400 km → GEO Hohmann 3.854 km/s
- q_c [0.9239,0,0,0.3827] vs q_m [0.9063,0,0,0.4226] → 4.998° · Earth–Moon light time 1.2822 s · 2 GB @ 2 Mbit/s = 8000 s

## Risks / assumptions
- AI-tool permission unknown ‹U› → runbook B mode table covers 4 cases.
- Answer submission typed vs handwritten unknown ‹U› → SHORT mode if handwritten.
- Claude usage limit with 122 KB pack in context ‹U› → new chat every 3–4 Qs, phone app as second account path.
- Cheatsheet embeds an EXAM-PACK snapshot: rebuild after pack changes (`bash tools/build_pack.sh` does it).
