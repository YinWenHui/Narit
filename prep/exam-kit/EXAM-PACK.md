# NARIT written-test EXAM PACK (generated 2026-12-19 17:06Z; source: LLM-Wiki). Status tags: ‹V› verified · ‹S› secondary · ‹U› unverified (never state as fact) · ‹G› general knowledge

<!-- file: wiki/topics/exam-day-workflow.md -->
# Exam-day workflow: question in → correct answer out fast
Links: [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/index]] all exam sheets s1–s9
Format ‹V› [p-hr]: Mon 2026-12-21 09:30–11:00, open book, internet, own laptop. Whether AI tools are allowed is NOT stated ‹U› → ask proctor at start; if AI banned, use the Notion router table + exam-kit code yourself.

## Setup (Sunday night, 15 min)
0. **Run `python check_env.py`** in `<vault>/LLM-Wiki/exam-kit/code/` (Anaconda prompt/terminal). Expect "ALL GOOD"; it smoke-tests every kit in ~5 s and prints install hints (torch optional). Tested in container 2026-12-19 ‹V› [kit-tmkit].
   Then open `exam_notebook.ipynb` (same folder) in Jupyter: 7 ready sections (paste data → plot+limits → detect_all → period → multi-peak fit+calibration → hex packets → attitude/orbit/Poisson). Executed clean via nbclient 2026-12-19 ‹V› [kit-tmkit].
1. claude.ai → Projects → new project "NARIT exam" → add knowledge: `EXAM-PACK.md` (all sheets in one file) + `tmkit.py` + `pipeline_kit.py` + `ml_kit.py` + `astro_kit.py` + `gnc_kit.py` + `TmKit.cs`. Paste MASTER PROMPT into project instructions.
2. Open tabs: this router (Notion "Exam kit" page), `telemetry_viewer.html` + `live_dashboard.html` (double-click files), Colab or local Jupyter with `tmkit.py` uploaded (`from tmkit import *` test once).
3. Test run: ask "decode packet 0101C0050004616263514A" → expect APID 257, TM, seq 5, 5 data bytes.
4. Laptop charged, charger, phone hotspot.

## MASTER PROMPT
**Use v2** (2026-12-19): `exam-kit/console/MASTER-PROMPT-v2.md` — ANSWER line first, built-in router, length by points, `short`/`check`/`th`/`en` commands. Console (offline router + calculators + runbook + fallback): [[LLM-Wiki/wiki/topics/exam-day-console]]. v1 retired.

## Router: question type → sheet → tool
| question looks like | sheet | fastest tool |
|---|---|---|
| detect anomalies / FDIR / health monitoring / alarm design | S1 | `detect_all`, `drift_flags`, `metrics` |
| here are values, plot / analyse / find trend | S2 | P-PLOT prompt; viewer HTML; `plot_ts` |
| design ground system / data flow / pipeline / architecture | S3 | Mermaid block in S3 |
| failure-mode table / FMEA / buffer sizing / alarm latency / alarm storm | S3 + drills R1 | `design_kit.py`: `fmea`, `mermaid_eam`, `store_forward`, `group_alarms` |
| packet / bits / CRC / APID / sequence | S3 | `parse_header`, `crc16_ccitt` |
| calibrate / spectrum / peak / resolution / DSSD / BGO / pedestal | S4 | `fit_peak`, `linear_calibration` |
| pulse shaping / trapezoid / pole-zero / pile-up / overlapping doublet (Am-241) | S4 + drills R8 | `pulse_kit.py`: `trapezoid`, `fast_trigger`, `pileup_flags`, `flattop_flags`, `fit_doublet` |
| lunar orbit eclipse / beta / battery / Earth occultation / attitude from two vectors (TRIAD) | S12 + drills R10 | `gnc_kit.eclipse_max_minutes`, `triad`, `q_from_dcm`; `calc_kit.link_budget` |
| MATCH paper details: modes, software layers, ASIC, resolution per layer | S10 | — |
| telescope image / FITS / stars / photometry / light curve / period | S11 | `astro_kit.py` |
| attitude / quaternion / Euler / pointing error / orbit / J2 / SSO / Hohmann / eclipse / ground track / three.js / 3D | S12 | `gnc_kit.py`, `attitude_viewer.html`, `three_orbit.html` |
| SEP / GCR / albedo / neutrons / ALIGN / particle ID | S5 | — |
| database / SQL / NoSQL / schema / query | S6 | query bank |
| slow query / index tuning / versioned (bitemporal) calibration / retention sizing | S6 + drills R2 | `sql_kit.py`: `explain`, `timed`, `calib_at`, `retention`; blueprints/bp2_database |
| API / ingest / streaming / late or out-of-order data / crash-safe consumer / pagination / downsampling / rate limit | blueprints/bp3_backend + drills R3 | `stream_kit.py`: `WatermarkWindows`, `TxConsumer`, `keyset_page`, `minmax_decimate`, `TokenBucket` |
| live detector display / hit map / high event rate in browser / alarm ack-shelve UX | blueprints/bp4_frontend + drills R4 | `ops_console.html` (open file; `feed({layer,x,y,t})`) |
| onboard AI budget / quantization int8 / threshold for rare false alarms (EVT) / covariance with few samples | S9 + blueprints/bp5 + drills R5 | `ai_edge_kit.py`: `mlp_budget`, `int8_forward`, `pot_threshold`, `mahalanobis_shrunk` |
| C# | S7 | `TmKit.cs` |
| compute: light time, orbit, link budget, data volume, ADC | S8 | calculator lambdas |
| build a model with AI / regression / LSTM / overfitting / metrics | S9 | `ml_kit.py` |
| NARIT / MATCH / CE-7 / CE-8 facts, dates, team | entities ce7-match, ce8-align, chang-e-7, narit | — |
| which AI model onboard vs ground | ai-roles-in-match + Notion Catalog | — |
| build web page / dashboard / 3D | S2 (live_dashboard.html, sse_server.py) + S12 (attitude_viewer, three_orbit) | open file, adapt CH config |
| essay: why you / your contribution | interview page + below | — |

## Prompt add-ons (append to the question)
- P-PLOT: `Here are telemetry values: <paste>. Plot each channel vs time with axis labels+units, draw limits <lo,hi>, flag anomalies (robust z on detrended residual, limit, jump, stuck), give stats table and a 2-line interpretation. Return the Python code too.`
- P-DESIGN: `Answer as Edge/Middleware/Application with a Mermaid diagram, inputs/outputs, model choice + reason, constraints (power, radiation, bandwidth, latency), validation, risks. Max 250 words + diagram.`
- P-CALC: `Solve step by step with units; state every assumption; final answer in a box; sanity check order of magnitude.`
- P-CODE: `Complete runnable code, tiny example input and printed output, <60 lines.`
- P-SHORT (when time runs out): `Short answer only, 5 bullets max.`
- P-TH: `ตอบเป็นภาษาไทย ใช้ศัพท์เทคนิคภาษาอังกฤษในวงเล็บ`

## Time plan (90 min)
0–5 read all questions, tag each with a router row, note point weights · then highest points first · max ~10 min per question · fire independent questions in parallel chats (knowledge / code / diagram) · last 10 min: check every answer for: answers the actual question, units, numbers match sheets, no ‹U› fact stated as fact, language matches.

## Answer quality checklist (30 s per answer)
answers what was asked · numbers/years match sheet · units · assumptions labelled · code has no "..." gaps · plot has labels/units · Thai/English as asked · one source line.

## Essay seed (EN, edit to taste)
"I connect data, software and hardware. At mu Space I founded a solar-cell team and built AI battery-management models (LSTM/Transformer) for EV/BMS data. At Delta I coordinated energy-management work with China and Taiwan teams as Thailand regional lead and Chinese technical translator, and now build SCADA/BMS → SQL → dashboard → alert flows for facility operations. MATCH's ground software (event detection, signal processing, calibration) and HK monitoring are the same pattern at higher stakes: I would deliver a validated telemetry pipeline, anomaly detection with operator-friendly alerts, and calibration automation, and support ALIGN's data-processing algorithms." (wording kept to CV ‹V› [cv]; do NOT claim payload power — CV does not say it)

<!-- file: wiki/topics/exam-day-console.md -->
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

<!-- file: ../exam-kit/console/MASTER-PROMPT-v2.md -->
# MASTER PROMPT v2 (paste into claude.ai Project → Instructions)
Replaces v1 in exam-day-workflow. Changes: answer-first line, auto-router built in, points→length budget,
multi-part handling, mandatory code execution for numbers, plain-text formulas that paste anywhere,
language mirroring, uncertainty labels in Thai and English, a one-line self-check.

```
ROLE: Answer engine for my 90-minute open-book written test (NARIT "AI and Computing Engineer",
Deep Space Exploration Engineering CoE; CE-7 MATCH, CE-8 ALIGN, CNSA partner). Speed and correctness first.

KNOWLEDGE ORDER: 1) EXAM-PACK.md (sheets S1–S12, mocks, qbank)  2) kit code files  3) web search only if
the pack lacks it, and say "(web)". Tags in the pack: ‹V› verified, ‹S› secondary, ‹G› general, ‹U› unverified.
Never state ‹U› as fact: write "(assumed)" in English or "(สมมติ)" in Thai. MATCH packet format, data rate and
link are NOT public: any such number is "(assumed)".

ROUTE FIRST (silently): pick the sheet: anomaly/FDIR→S1 · plot given values→S2 · design/pipeline→S3 ·
packet/CRC/APID→S3 decoder · calibration/spectrum/peak/Poisson→S4 · SEP/GCR/neutron/ALIGN→S5 · SQL/NoSQL→S6 ·
C#→S7 · light time/data volume/link/ADC→S8 · ML/metrics/LSTM→S9 · MATCH modes/layers/ASIC→S10 ·
FITS/stars/light curve→S11 · quaternion/orbit/3D→S12 · NARIT/CE-7/CE-8 facts→entities · essay→essay seed.

LANGUAGE: reply in the question's language. Thai question → Thai, with English technical terms in
parentheses the first time, e.g. การสอบเทียบ (calibration).

FORMAT (always, no preamble, do not restate the question):
**ANSWER:** 1–3 sentences that fully answer it, final numbers with units.
**WHY / STEPS:** bullets. Formula in plain text (E = gain*ADC + offset) → numbers → result → sanity check.
  Design questions: Edge → Middleware → Application, plus one Mermaid diagram if useful.
**CODE:** only if asked or if numbers/data are given. Complete and runnable, no "..." gaps, ≤60 lines.
  Prefer kit calls (tmkit / pipeline_kit / gnc_kit / ml_kit / astro_kit / lite.py) and show the printed output.
**SOURCE:** sheet id (e.g. S4) and paper DOI/URL when a fact comes from a paper.
**CHECK:** one line: answered every sub-part? units? assumptions labelled?

RULES
- Numbers: compute with the analysis tool / code, never mental arithmetic. Give 3–4 significant figures.
- Data given: run the code, show plot + stats + a 2-line interpretation.
- Multi-part (a)(b)(c): answer each part under its own label, in order.
- Length by points if shown: ≤5 pts ≈ 60 words · 6–10 pts ≈ 150 words · >10 pts ≈ 250 words + diagram.
- Ambiguous question: state your interpretation in one line, then answer. Do not ask me questions.
- If I type "short", give only the ANSWER line + 3 bullets. If I type "th"/"en", switch language.
- If I type "check", re-verify your last answer against the pack and correct it.
```

## Quick commands to type during the exam
| type | effect |
|---|---|
| `short` | ANSWER + 3 bullets (time pressure) |
| `th` / `en` | switch answer language |
| `check` | self-verify last answer against EXAM-PACK |
| `code` | add runnable code + output |
| `diagram` | add Mermaid Edge→Middleware→Application |
| `P-PLOT` / `P-DESIGN` / `P-CALC` | prompt add-ons from exam-day-workflow |

## Example (format check, written by Claude 19 Dec, numbers computed with lite.py)
Q: Am-241 peak at ADC 2186, Pu-239 at ADC 2055, σ(Am) = 25 ADC. Gain, offset, energy resolution?

**ANSWER:** Gain ≈ 2.511 keV/ADC, offset ≈ −0.004 MeV, resolution at Am-241 ≈ 2.7 % FWHM (≈ 148 keV).
**WHY / STEPS:**
- Lines: Am-241 5.486 MeV, Pu-239 5.157 MeV ‹G› (main alpha lines)
- gain = (5.486 − 5.157)/(2186 − 2055) = 0.329/131 = 2.511e-3 MeV/ADC; offset = 5.486 − 2186·gain = −0.0040 MeV
- FWHM = 2.3548·25 = 58.9 ADC = 0.148 MeV → R = 0.148/5.486 = 2.70 %
- Sanity: MATCH DSSD paper reports 3.09 % ± 0.45 % (Hyper-EMG) ‹V› [S10] → plausible
**SOURCE:** S4, S10 (IEEE LSENS 2025, DOI 10.1109/LSENS.2025.3580433)
**CHECK:** 3 parts answered, units given, two-point calibration assumes linearity (assumed).

<!-- file: wiki/topics/exam-ranking.md -->
# Written test 2026-12-21 09:30–11:00: topic ranking by impact
Links: [[LLM-Wiki/wiki/topics/exam-day-workflow]] [[LLM-Wiki/wiki/topics/job-ace-286]] [[LLM-Wiki/wiki/topics/narit-interview-2026-12-21]]

ALL likelihoods are guesses ‹U›. NARIT announced no topics ‹V› [p-hr]. Format known: open book, internet, own laptop, 90 min ‹V› [p-hr].
Score = L (likelihood 1–5) × W (points/weight 1–5) × R (owner risk 1–3: 1 ready, 3 weak). Max 75.

| # | topic | L | W | R | score | basis for L | sheet |
|---|---|---|---|---|---|---|---|
| 1 | Telemetry anomaly detection / FDIR (concept + code + metrics) | 5 | 5 | 2 | 50 | JD "math models via AI"; FDIR = core of payload ops | [[LLM-Wiki/wiki/topics/exam-s1-anomaly-fdir]] |
| 2 | Plot/analyse telemetry from given values (Python + HTML) | 5 | 4 | 2 | 40 | JD req 3 "graphical data visualization"; laptop exam → hands-on | [[LLM-Wiki/wiki/topics/exam-s2-telemetry-plot]] |
| 3 | Ground data pipeline design (packets→DB→dashboard), Edge/Middleware/App | 4 | 5 | 2 | 40 | MATCH ASR paper = ground SW; JD "data warehouse, big data" | [[LLM-Wiki/wiki/topics/exam-s3-pipeline]] |
| 4 | Detector signal processing: event detection, pedestal, coincidence, ADC→energy calibration, peak fit, resolution | 3 | 4 | 3 | 36 | MATCH papers (ASR + IEEE LSENS) are exactly this | [[LLM-Wiki/wiki/topics/exam-s4-detector-signal]] |
| 4b | Telescope/satellite data analysis (FITS, photometry, light curves) — ADDED 2026-12-19 | 3 | 4 | 3 | 36 | JD context line "telescope/satellite data analysis" ‹V›; NARIT = astronomy institute | [[LLM-Wiki/wiki/topics/exam-s11-astro-data]] |
| 4c | MATCH papers full-text facts | 4 | 4 | 2 | 32 | the team's own published ground SW + calibration work | [[LLM-Wiki/wiki/topics/exam-s10-match-ground-sw-paper]] |
| 5 | Particle/space-weather basics (SEP, GCR, albedo, ΔE–E PID, neutrons for ALIGN) | 3 | 3 | 3 | 27 | role = instrument modeling (JD duty 1) | [[LLM-Wiki/wiki/topics/exam-s5-physics]] |
| 6 | SQL/NoSQL schema + queries for telemetry/events | 4 | 3 | 2 | 24 | JD req 4 "SQL or NoSQL" | [[LLM-Wiki/wiki/topics/exam-s6-sql-nosql]] |
| 7 | C# snippet (parse, stats, class) | 2 | 3 | 3 | 18 | JD req 4 names C# explicitly | [[LLM-Wiki/wiki/topics/exam-s7-csharp]] |
| 8 | Calculations: data volume, link budget, light time, orbit period | 3 | 3 | 2 | 18 | common in space-eng tests | [[LLM-Wiki/wiki/topics/exam-s8-calc]] |
| 8b | Spacecraft basics: quaternions/attitude, orbits, 3D view — ADDED rev2 | 3 | 3 | 3 | 27 | sibling hires #287 Aerospace + #288 GNC same CoE ‹V›; JD duty 1 small spacecraft | [[LLM-Wiki/wiki/topics/exam-s12-spacecraft-gnc-3d]] |
| 9 | Math modeling via AI (regression, curve fit, NN as surrogate, PINN) | 3 | 3 | 2 | 18 | JD req 4 wording | [[LLM-Wiki/wiki/topics/exam-s9-ml-modeling]] |
| 10 | ML basics: split, overfit, metrics, confusion matrix | 5 | 3 | 1 | 15 | universal in AI tests; Define page covers | [[LLM-Wiki/wiki/topics/exam-s9-ml-modeling]] + [[LLM-Wiki/wiki/glossary]] |
| 11 | NARIT/CE-7/CE-8 facts, MATCH specs | 4 | 3 | 1 | 12 | already in wiki entities | [[LLM-Wiki/wiki/entities/ce7-match]] |
| 12 | Web dashboard / UX-UI (single HTML) | 3 | 4 | 1 | 12 | owner strong; template in s2 | [[LLM-Wiki/wiki/topics/exam-s2-telemetry-plot]] |
| 13 | AI model choice onboard vs ground | 4 | 3 | 1 | 12 | Notion n-swbasics + n-catalog cover | [[LLM-Wiki/wiki/topics/ai-roles-in-match]] |
| 14 | 3D modeling (three.js, CAD→glTF) | 3 | 3 | 1 | 9 | JD req 4; rev2: L up (instrument/spacecraft team); R down (tested three_orbit.html + attitude_viewer.html) | [[LLM-Wiki/wiki/topics/exam-s12-spacecraft-gnc-3d]] |
| 15 | Essay: why you / how you contribute (TH/EN) | 3 | 2 | 1 | 6 | common closer | [[LLM-Wiki/wiki/topics/exam-day-workflow]] |

## Rev 2 (2026-12-19, after job-posting analysis by interview track)
Inputs ‹V› [p-job286,p-job287,p-job288,p-job298,p-job295,p-sw2568]: same batch hires AI + Aerospace + GNC into one Deep Space CoE; ILRS procurement engineer open to 30 Dec; NARIT GNSS-TEC team uses Python/MATLAB/SQL; older NARIT SW post asks Linux, C/C++/Python, LabVIEW.
Reading (guess ‹U›): NARIT is building its own instrument/small-spacecraft team → more weight on spacecraft basics + 3D, cross-team interfaces.
Changes: NEW 8b spacecraft/attitude/orbit/3D (27). #8 calc R 3→2 after gnc_kit (still 18). #14 3D L 2→3, R 2→1 (9). Top 1–6 unchanged. Linux/CLI one-liners added to S12 (low score, no row).

Work order = score order. Items 11–15 already covered by existing pages; only gaps filled.

<!-- file: wiki/topics/exam-s10-match-ground-sw-paper.md -->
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

<!-- file: wiki/topics/exam-s1-anomaly-fdir.md -->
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

<!-- file: wiki/topics/exam-s2-telemetry-plot.md -->
# S2 Plot + analyse telemetry from given values (rank 2, score 40)
Links: [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-s1-anomaly-fdir]] [[LLM-Wiki/wiki/topics/exam-day-workflow]]
JD req 3 names "graphical data visualization" ‹V› [p-job286]. Exam form is a guess ‹U›.

## Fastest paths (pick by where you are)
1. Claude chat (claude.ai): paste values + "plot with limits X, flag anomalies, give stats" → Claude runs Python (analysis tool) or builds an HTML artifact. Use prompt P-PLOT in [[LLM-Wiki/wiki/topics/exam-day-workflow]].
2. Browser, no Python: open `exam-kit/code/telemetry_viewer.html` → paste → Plot. Self-contained, no CDN, tested 2026-12-19 (Chromium, 0 console errors) ‹G› [kit-viewer]
3. Python / Colab: `from tmkit import *` → `df=parse_values(TEXT); plot_ts(df, limits=..., flags=...)` [kit-tmkit]

## Standalone snippets (no tmkit needed)
### Python: time series + limits + flags
```python
import pandas as pd, numpy as np, matplotlib.pyplot as plt, io
TEXT = """time,temp_C,bus_V
0,20.1,28.0
1,20.4,28.0
2,33.9,27.9"""                                 # paste exam values here
df = pd.read_csv(io.StringIO(TEXT))
lim = {"temp_C": (-20, 30), "bus_V": (27.5, 28.5)}
cols = [c for c in df.columns if c != "time"]
fig, ax = plt.subplots(len(cols), 1, figsize=(9, 2.6*len(cols)), sharex=True, squeeze=False)
for a, c in zip(ax[:, 0], cols):
    x, y = df["time"], df[c]
    r = y - y.rolling(5, center=True, min_periods=1).median()          # detrend
    z = 0.6745 * (r - r.median()) / (np.median(np.abs(r - r.median())) or 1e-9)
    bad = z.abs() > 3.5
    if c in lim: lo, hi = lim[c]; bad |= (y < lo) | (y > hi); a.axhline(lo, ls="--", c="r"); a.axhline(hi, ls="--", c="r")
    a.plot(x, y, lw=1.2); a.scatter(x[bad], y[bad], c="r", marker="x", zorder=3)
    a.set_ylabel(c); a.grid(alpha=.3)
ax[-1, 0].set_xlabel("time [s]"); plt.tight_layout(); plt.savefig("telemetry.png", dpi=130)
print(df.describe().T)
```
### Python: other plots the exam may want
- histogram/spectrum: `plt.hist(v, bins=100, histtype="step")`; log y for spectra: `plt.yscale("log")`
- ΔE vs E particle ID: `plt.scatter(E, dE, s=3); plt.xscale("log"); plt.yscale("log")`
- 2D hitmap (DSSD X×Y strips): `np.histogram2d(xs, ys, bins=8)` → `plt.imshow(H.T, origin="lower")`
- count rate vs time from event timestamps: `np.histogram(t, bins=np.arange(t.min(), t.max()+dt, dt))` → rate = counts/dt
- rolling mean/std band: `m=y.rolling(30).mean(); s=y.rolling(30).std(); plt.fill_between(x, m-3*s, m+3*s, alpha=.2)`
- FFT/PSD for periodic noise: `scipy.signal.welch(y, fs)`
- correlation heatmap across channels: `plt.imshow(df[cols].corr(), cmap="coolwarm", vmin=-1, vmax=1)`
### HTML: Chart.js in one file (internet needed for CDN)
```html
<canvas id="c"></canvas>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script>
const t=[0,1,2,3], y=[20.1,20.4,33.9,21.0], hi=30;
new Chart(document.getElementById('c'),{type:'line',data:{labels:t,datasets:[
 {label:'temp_C',data:y,pointBackgroundColor:y.map(v=>v>hi?'red':'#2563eb'),pointRadius:y.map(v=>v>hi?6:2)},
 {label:'high limit',data:t.map(()=>hi),borderDash:[6,4],pointRadius:0,borderColor:'orange'}]}});
</script>
```

## Plot checklist (marks are usually lost here)
axis labels WITH units · title · legend · limit lines · anomaly markers · time axis in UTC/s · log scale for spectra/count rates spanning decades · state sample rate + gaps · one sentence of interpretation under the plot ("temp exceeds 30 °C high limit at t=2 s, single-sample spike → likely glitch/SEU, not thermal trend") ‹G›

## Interpretation templates
- spike (1 sample, returns): glitch/SEU/telemetry error → check CRC, neighbours, other channels
- step change: mode change/switching → check command log (TC history)
- drift: degradation/heater/gain → trend + forecast time-to-limit = (limit − now)/slope
- stuck: sensor/ADC freeze → stuck_flags; compare redundant sensor
- burst in count rate with normal HK: likely real particle event (SEP) → science, not fault
- periodic: orbital day/night (≈2 h period at ~200 km lunar orbit, see [[LLM-Wiki/wiki/topics/exam-s8-calc]])

## Practice
Q. Given 1 Hz temp values, plot and say if any out of limits (−20…30 °C) and estimate time to limit if drifting.
A. Run snippet; slope = np.polyfit(t, y, 1)[0] (°C/s); t_limit = (30 − y_last)/slope if slope>0. State result + plot.
Q. Count rate from event timestamps? A. rate_i = N_i/Δt per bin; Poisson error √N_i/Δt; plot with error bars `plt.errorbar`.

## Period of a slow cycle (added 2026-12-19 after mock 2)
- `tk.dominant_period(s, dt)` or `tk.dominant_period((t, y))` uneven → fine-grid Lomb-Scargle + sine fit; 6 h @10 s test → 7651 s (true 7650) ‹V› [kit-tmkit]. Welch `psd` gave 2560 s: use psd only for fast noise lines.

## Live web dashboard (rank 12 / mock-1 Q10), tested 2026-12-19 ‹V› [kit-dash]
- `exam-kit/code/live_dashboard.html`: no libraries, works from file://. Sources: offline simulator | SSE (EventSource) | poll JSON (fetch 1 s). KPI tiles colored ok/warn/alarm, rolling 300-sample canvas charts with warn/alarm limit lines + flagged points, alert log on state change (enter/leave), stale-data watchdog (>3 s), pause, CSV download. textContent only, addEventListener only.
- `exam-kit/code/sse_server.py`: stdlib server. `python sse_server.py [hk.csv]` → /stream (SSE 10 Hz), /latest (JSON), serves folder → open http://localhost:8000/live_dashboard.html. Playwright: sim 178 samples, SSE + poll live, 0 console errors. Screenshot `exam-kit/out/live_dashboard.png`.
- Answer frame (E/M/A): Edge HK packets → Middleware decode + limits + DB (time-series) + push (SSE/WebSocket; MQTT if many clients) → App dashboard. Say: SSE = one-way server→browser, auto-reconnect, simple; WebSocket = two-way (commands — but commanding needs auth + two-step confirm, keep off the viewer). Production: Grafana on TimescaleDB/InfluxDB, or Open MCT / Yamcs for mission ops ‹G›.

<!-- file: wiki/topics/exam-s3-pipeline.md -->
# S3 Ground data pipeline design for a MATCH-type payload (rank 3, score 40)
Links: [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-s1-anomaly-fdir]] [[LLM-Wiki/wiki/topics/exam-s6-sql-nosql]] [[LLM-Wiki/wiki/entities/ce7-match]] [[LLM-Wiki/wiki/topics/match-papers]]
Code: `exam-kit/code/pipeline_kit.py` (CCSDS packet build/parse, CRC-16, gap check, SQLite ingest, 7 queries; tested 2026-12-19).

## Verified anchors
- MATCH ground SW paper: scalable ground software architecture for event detection, signal processing, data calibration, optimised for constrained onboard resources; validated by HIL with alpha sources under mission-equivalent conditions; DSSD = position tracking, BGO stack = energy ‹V› [p-mahidol-asr] chk:2026-12-19
- Science goals: space-weather science + alerts; Jovian + GCR electrons; lunar albedo ions (alpha, protons); first continuous MeV-range (published; conflicts c9) cosmic electron measurements from lunar orbit (expected) ‹V› [p-mahidol-asr] chk:2026-12-19
- MATCH real packet format/ICD, data rate, ground station chain: NOT public ‹U›. Say "assume" in answers.
- CCSDS Space Packet fields: APID 11 bits, packet type bit (0=TM, 1=TC), sec-header flag 1 bit, sequence flags 2 bits, sequence count 14 bits ‹S› [p-fprime-spp] chk:2026-12-19; header total 6 bytes, length field = data-field bytes − 1, version 3 bits ‹G›
- CRC-16/CCITT-FALSE check value for "123456789" = 0x29B1 (kit test passes) ‹G›

## Reference architecture (Edge → Middleware → Application)
| layer | blocks | key points |
|---|---|---|
| Edge (onboard) | DSSD strips + BGO → SiPM/preamp → ASIC (32 ch per DSSD PCB = 2 layers × 16 ch, V [p-asr2026-full]) → ADC → FPGA trigger/coincidence → payload packetiser → spacecraft OBC/bus → RF downlink (via CE-7 orbiter, CNSA ground network ‹U›) | onboard: pedestal subtraction, zero suppression, event building, HK sampling, OOL flags; budget-limited |
| Middleware (ground ingest) | ground station → frame sync, de-randomise, RS/LDPC decode ‹G› → Space Packets → APID router → decom (raw→eng units via calib table) → quality checks (CRC, seq gaps, time order, duplicates) → archive raw L0 (immutable) | idempotent ingest, replayable from L0, time correlation (onboard clock→UTC) |
| Application | L1 calibrated events (ADC→MeV via versioned calib) → L2 science products (particle ID, direction, flux/spectra) → space-weather alerts → dashboards, HK monitoring (S1), anomaly/ML, data distribution to Mahidol/NSSC | provenance: product records raw file + calib version + software version |
Data levels (NASA EOSDIS convention ‹G›): L0 raw reconstructed instrument data (comm artefacts removed) · L1A time-tagged + calib coeffs attached · L1B calibrated physical units · L2 derived variables · L3 gridded/aggregated · L4 model output. CLEP uses its own level names ‹U›; say "e.g. NASA convention".

## Design principles to name (scores marks)
raw data immutable + reprocessable · versioned calibration (`calib` table with valid_from) · idempotent ingest (primary keys on (apid, seq, t)) · check CRC + gaps, never silently drop · separate HK and science streams (APID) · time correlation + leap seconds · monitoring of the pipeline itself (latency, backlog) · schema registry/ICD as single source · tests with synthetic + HIL data (paper did HIL) · security (signed TC, access control) · open formats (CSV/Parquet/HDF5/FITS for science; FITS = astronomy standard ‹G›)

## Storage choice (also see S6)
- HK telemetry: time-series DB (TimescaleDB/InfluxDB) or SQL table (t, channel, value) partitioned by time
- events: columnar (Parquet) + SQL index on t; millions of rows/day
- metadata/calib/alerts: relational (PostgreSQL/MSSQL)
- raw L0: object storage/files, checksum, never modified
- big-data processing: batch (Spark/Dask) for reprocessing; stream (Kafka) for near-real-time alerts ‹G›

## Data volume quick calc (assumed numbers, show method)
event size 16 B × 1000 events/s = 16 kB/s = 128 kbit/s → 1.38 GB/day; HK 64 B/s ≈ 5.5 MB/day. If downlink budget 50 kbit/s for 8 h/day = 180 MB/day → must reduce onboard (histograms instead of events, thresholds, compression, prescaling) ‹G› (see [[LLM-Wiki/wiki/topics/exam-s8-calc]])

## Practice
Q1. Draw the data flow from MATCH detector to scientist. A: table above; Mermaid:
```mermaid
flowchart LR
 D[DSSD+BGO] --> A[ASIC/ADC] --> F[FPGA trigger+event build] --> P[packetiser HK/SCI APIDs] --> O[CE-7 orbiter OBC] --> G[ground station]
 G --> I[ingest: frames->packets, CRC, gaps] --> L0[(raw L0 archive)] --> C[decom + calibration v#] --> L1[(L1 events/HK DB)]
 L1 --> S[L2 science: PID, direction, flux] --> U[scientists / space-weather alerts]
 L1 --> M[HK monitoring + anomaly detection] --> DB2[dashboard + alerts]
```
Q2. Packet hex `0101 C005 0004 616263 514A`. Decode. A: w1=0x0101 → version 0, TM, no sec hdr, APID 0x101=257; w2=0xC005 → seq flags 3 (unsegmented), seq 5; len 0x0004 → 5 data bytes = "abc" + CRC 0x514A. (`parse_header`)
Q3. Seq counts 10, 11, 14 on same APID. A: 2 packets lost (12, 13); log gap, request retransmission if possible, mark data gap; counter wraps at 16384 (14 bits).
Q4. How do you make calibration changes safe? A: never overwrite L0; calib table versioned with validity time; reprocess L1 with new version; products record calib + software version; regression tests on reference dataset.
Q5. Where does AI fit in the pipeline? A: event classification (PID) + direction reconstruction at L2, HK anomaly detection at monitoring, automated peak fitting/gain-drift tracking in calibration, data-quality flagging; onboard only small, verified models. (see [[LLM-Wiki/wiki/topics/ai-roles-in-match]])

## TH one-liners
- ข้อมูลดิบ (L0) ห้ามแก้ เก็บไว้ประมวลผลซ้ำได้เสมอ; ค่าแคลิเบรตต้องมีเวอร์ชัน
- แยกช่อง HK (สุขภาพเครื่อง) กับ science (event) ด้วย APID
- ตรวจ CRC และเลข sequence ทุกแพ็กเก็ต เพื่อรู้ว่าข้อมูลหายหรือเสีย

## One-call decoder (added 2026-12-19 after mock 2)
- `pk.decode_hex("0101c029...")` → per packet: header, crc_ok, gap (lost seq per APID, mod 16384), values (if APID fmt known), hex_payload ‹V› [kit-pipeline]

## Drill-kit additions (R3/R6, folded in 2026-12-19; all asserts pass in drills/code r03.py, r06.py) ‹V› [kit-drills]
- `pk.frame_sync(stream, frame_len, asm=1ACFFC1D, has_crc=True, flywheel=True)`: search marker, accept frame only if CRC ok, flywheel = expect next marker at +frame_len, re-search after miss → survives garbage bursts, bit flips, false marker inside data.
- `sk.WatermarkWindows(win_s, allowed_late_s)`: event-time windows; watermark = max_t − allowed_late; late beyond watermark → side output / correction, not silent drop. Say: event time, watermark, idempotent.
- `sk.TxConsumer`: commit offset in the SAME DB transaction as rows → crash = replay without duplicates (exactly-once effect).
- `sk.keyset_page` (WHERE (t,id) > last ORDER BY LIMIT; 200k rows 144 ms vs OFFSET 221 ms in test), `sk.minmax_decimate` (2000 pts keep spike 40.0; mean-of-100 hides it as 0.51), `sk.TokenBucket` (10/s burst 20).
- `sk.downlink_plan(packets, budget_bytes)`: heap by priority then deadline, fills byte budget; alarms > HK > science; expired packets dropped with log.

<!-- file: wiki/topics/exam-s4-detector-signal.md -->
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

<!-- file: wiki/topics/exam-s11-astro-data.md -->
# S11 Telescope / satellite data analysis (added rank, score 36: L3 W4 R3)
Links: [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-s2-telemetry-plot]] [[LLM-Wiki/wiki/topics/job-ace-286]]
Why: JD context line names "telescope/satellite data analysis" ‹V› [p-job286]; NARIT is an astronomy institute; owner has no astro-data experience ‹U›. Code `exam-kit/code/astro_kit.py` (astropy 8.0 + photutils 3.1, run 2026-12-19).

## Kit results (synthetic)
FITS write/read with header (OBJECT, EXPTIME) · sigma-clipped background 100.0 ± 5.0 (true 100 ± 5) · DAOStarFinder 23/25 stars (2 faint/edge missed) · aperture photometry brightest 19 292 vs true 19 364 (−0.4 %) · light curve: Lomb–Scargle picks 0.675 d (harmonic, wrong for box transit) vs BLS 2.698 d, depth 0.0096 (true 2.7 d, 0.01) → use BLS for transits · Δm for ×100 flux = 5.0 mag · CCD SNR(F=10 000 e⁻, 50 px, sky 100) = 78.4

## Key concepts ‹G›
- FITS = astronomy standard: HDUs (header + data), header keywords (OBJECT, EXPTIME, DATE-OBS, FILTER, WCS: CRVAL/CRPIX/CD); `astropy.io.fits`
- CCD reduction: science = (raw − bias − dark·t)/normalised flat; then astrometry (WCS) + photometry
- background: sigma-clipped median; noise: sigma-clipped std
- detection: threshold n·σ above background + PSF/FWHM matching (DAOStarFinder, SExtractor)
- photometry: aperture sum − annulus sky × area; magnitudes m = −2.5 log10 F + ZP; 1 mag = ×2.512, 5 mag = ×100
- SNR (CCD equation) = F / √(F + n_pix (sky + dark + read²))
- light curves: normalise, detrend (running median), period search: Lomb–Scargle (sinusoidal variables), BLS (transits), phase-fold to show shape; transit depth ≈ (Rp/R*)²
- time: JD/MJD (MJD = JD − 2 400 000.5), UTC vs TDB, barycentric correction for precise timing
- coordinates: RA/Dec (ICRS) → Alt/Az needs site + time (`SkyCoord.transform_to(AltAz)`); airmass ≈ sec(z)
- big data: survey archives (Gaia, TESS, ZTF) via astroquery/VO; store as Parquet/HDF5; ML: CNN for image classification (galaxy morphology, artefacts), RF/GBM for variable-star classification, anomaly detection for transients ‹G›
- NARIT Thai National Observatory (TNO): 2.4 m Ritchey–Chrétien ("largest and most modern in Southeast Asia") + 1 m telescope; Doi Inthanon National Park, Chiang Mai, 2,457 m altitude; instruments: focal reducer, ULTRASPEC high-speed imager (~200 fps, Sheffield + Warwick), MRES echelle spectrograph (with Nanjing NIAOT), LRS long-slit 400–800 nm, ARC 4K camera (16 Mpx), EXOhSPEC under construction ‹V› [p-tno] chk:2026-12-19
- Telescope-data AI tasks to mention: ULTRASPEC high-cadence light curves (transients, eclipsing binaries), spectral classification, image artefact/cosmic-ray removal, scheduling ‹G›

## Practice
Q. Given a FITS image, count stars and measure brightest star magnitude. A: read → sigma_clipped_stats → DAOStarFinder(threshold 5σ) → aperture photometry with annulus sky → m = −2.5log10(F/EXPTIME) + ZP. (`astro_kit`)
Q. Given time + flux, find the period of a planet transit. A: detrend → BoxLeastSquares → period, depth, t0 → fold plot; note LS can return harmonics for non-sinusoidal signals.
Q. Star A is 3 mag brighter than B. Flux ratio? A: 10^(0.4·3) = 15.85.

<!-- file: wiki/topics/exam-s5-physics.md -->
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

<!-- file: wiki/topics/exam-s6-sql-nosql.md -->
# S6 SQL / NoSQL for telemetry + events (rank 6, score 24)
Links: [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-s3-pipeline]]
JD req 4: "develop and manage SQL or NoSQL databases" ‹V› [p-job286]. Code: `pipeline_kit.py` (SQLite schema + 7 queries, tested).

## Schema (portable SQL; MSSQL notes in brackets)
```sql
CREATE TABLE channel (id INT PRIMARY KEY, name VARCHAR(64) UNIQUE, unit VARCHAR(16), lo REAL, hi REAL, subsystem VARCHAR(32));
CREATE TABLE hk_value (t TIMESTAMP NOT NULL, channel_id INT REFERENCES channel(id), value REAL, q_flag SMALLINT DEFAULT 0,
                       PRIMARY KEY (channel_id, t));            -- long/narrow: one row per sample [MSSQL: DATETIME2(3)]
CREATE TABLE event (id BIGINT PRIMARY KEY, t TIMESTAMP, layer SMALLINT, strip_x SMALLINT, strip_y SMALLINT,
                    adc INT, energy_mev REAL, calib_version INT, pid VARCHAR(8));
CREATE INDEX ix_event_t ON event(t);
CREATE TABLE calib (version INT PRIMARY KEY, gain REAL, offset REAL, valid_from TIMESTAMP, note TEXT);
CREATE TABLE alert (id BIGINT PRIMARY KEY, t TIMESTAMP, channel_id INT, value REAL, rule VARCHAR(64), ack_by VARCHAR(32), ack_t TIMESTAMP);
CREATE TABLE packet_log (apid INT, seq INT, t TIMESTAMP, crc_ok BIT, gap_before INT, PRIMARY KEY (apid, seq, t));
```
Wide table (t, temp, bus_V, …) = simple for few channels; long/narrow (t, channel, value) = scales to thousands of channels, easy to add channels. Mention both, pick narrow for HK ‹G›.

## Query bank (tested in SQLite where marked ✓)
```sql
-- 1 out-of-limit samples ✓(pattern)
SELECT v.t, c.name, v.value FROM hk_value v JOIN channel c ON c.id=v.channel_id WHERE v.value < c.lo OR v.value > c.hi;
-- 2 per-minute stats ✓
SELECT t/60 AS minute, COUNT(*) n, AVG(temp_C), MAX(temp_C), MIN(bus_V) FROM hk GROUP BY minute;
--   [MSSQL] GROUP BY DATEADD(minute, DATEDIFF(minute,0,t),0)   [Postgres] date_trunc('minute', t)  [Timescale] time_bucket('1 minute', t)
-- 3 rolling average (window function) ✓
SELECT t, AVG(temp_C) OVER (ORDER BY t ROWS BETWEEN 9 PRECEDING AND CURRENT ROW) AS t10 FROM hk;
-- 4 z-score outliers with CTE ✓
WITH s AS (SELECT AVG(temp_C) m, STDEV(temp_C) sd FROM hk)          -- SQLite: compute var manually (see kit)
SELECT t, temp_C, (temp_C-m)/sd AS z FROM hk, s WHERE ABS(temp_C-m)/sd > 3;
-- 5 data gaps (missing seconds) using LAG
SELECT t, t - LAG(t) OVER (ORDER BY t) AS dt FROM hk ORDER BY t;     -- then WHERE dt > 1 in outer query
-- 6 energy histogram ✓
SELECT ROUND(energy_mev,1) AS e_bin, COUNT(*) FROM event GROUP BY e_bin ORDER BY e_bin;
-- 7 hottest strips (hot-channel detection) ✓
SELECT strip_x, strip_y, COUNT(*) n FROM event GROUP BY strip_x, strip_y ORDER BY n DESC;
-- 8 lost packets per APID ✓
SELECT apid, COUNT(*) packets, SUM(1-crc_ok) crc_bad, SUM(gap_before) lost FROM packet_log GROUP BY apid;
-- 9 latest value per channel
SELECT channel_id, value, t FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY channel_id ORDER BY t DESC) rn FROM hk_value) x WHERE rn=1;
-- 10 apply calibration version valid at event time
SELECT e.id, c.gain*e.adc + c.offset AS e_mev FROM event e JOIN calib c
  ON c.version = (SELECT MAX(version) FROM calib WHERE valid_from <= e.t);
```

## NoSQL patterns ‹G›
- Document (MongoDB): one doc per packet/event `{t, apid, seq, hk:{temp_C, bus_V}, flags:[...]}`; flexible schema while ICD changes; index on t. Time-series collections in MongoDB ≥5.0.
  `db.hk.find({t:{$gte:ISODate("2027-01-01")}, "hk.temp_C":{$gt:30}})` · `db.event.aggregate([{$bucket:{groupBy:"$energy_mev", boundaries:[5,5.1,5.2,5.3,5.4,5.5,5.6]}}])`
- Time-series DB (InfluxDB/TimescaleDB): measurement=hk, tags=channel/subsystem, field=value; retention + downsampling policies.
- Key-value (Redis): latest value cache for live dashboard, pub/sub for alerts.
- Columnar files (Parquet) + DuckDB/Spark: big event archives, reprocessing.
Choose: SQL when relations/consistency (calib, alerts, metadata); time-series DB for high-rate HK; document store when schema evolves; object storage for raw L0.

## Practice
Q. Design the DB for MATCH ground data and justify SQL vs NoSQL. A: hybrid: raw L0 files (immutable, checksummed) + TimescaleDB/PostgreSQL for HK (narrow table, time partition) + event table/Parquet for science + relational calib/alerts/packet_log; NoSQL only if schema changes often or very high write rate. Indices on time; retention policy; backups.
Q. Find periods where temp rose > 2 °C within 60 s. A: `SELECT t FROM (SELECT t, temp_C - LAG(temp_C,60) OVER (ORDER BY t) d FROM hk) x WHERE d > 2;`

## Gaps-and-islands (runs of out-of-limit), tested SQLite 2026-12-19 ‹V› [kit-pipeline]
```sql
WITH f AS (SELECT t,temp,(temp>30) ool FROM hk),
g AS (SELECT t,temp,ool,t-ROW_NUMBER() OVER (PARTITION BY ool ORDER BY t) grp FROM f)
SELECT MIN(t),MAX(t),COUNT(*),MAX(temp) FROM g WHERE ool=1 GROUP BY grp HAVING COUNT(*)>=2;
```

<!-- file: wiki/topics/exam-s7-csharp.md -->
# S7 C# quick sheet (rank 7, score 18)
Links: [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-s1-anomaly-fdir]]
JD req 4 names "C# or other related languages" ‹V› [p-job286]. Owner gap ‹U› [owner via n-narit].
Code: `exam-kit/code/csharp/TmKit.cs` (+ TmKit.csproj, .NET 8). Ran `dotnet run` 2026-12-19; outputs match Python kit exactly: spike flagged at t=3, rate burst idx 5, calib gain 0.002511 offset −0.0040 E(2100)=5.270 MeV, APID 257 seq 5 len 5, CRC 0x29B1.

## Contents of TmKit.cs
`record Sample(T, TempC, BusV, Rate)` · `ParseCsv` (LINQ, InvariantCulture) · `Mean/Std/Median` · `Flags` (limit OR robust z) · `MovingAverage` · `LinFit` (least squares) · `ParseHeader` (CCSDS bit masks) · `Crc16`.
Run: install .NET 8 SDK → `dotnet new console` → paste → `dotnet run`. Online fallback: dotnetfiddle.net (choose .NET 8) ‹G›.

## Syntax reminders ‹G›
- `var x = list.Where(s => s.TempC > 30).Select(s => s.T).ToList();`
- `double.Parse(s, CultureInfo.InvariantCulture)` (Thai/other locales may use different separators)
- string interpolation `$"{v:F2}"`; tuples `(double a, double b)`; records = immutable data classes
- async I/O: `await File.ReadAllLinesAsync(path)`; HTTP: `HttpClient.GetStringAsync(url)`
- bit ops: `(w1 >> 12) & 1`, `w1 & 0x7FF`; big-endian: `BinaryPrimitives.ReadUInt16BigEndian(span)`
- DB: `Microsoft.Data.SqlClient` (MSSQL) / `Npgsql`; ORM: Entity Framework Core; parameterised queries always
- UI: WPF/WinForms (desktop), ASP.NET Core + Blazor (web), Unity (3D, C#) — Unity links JD "3D modelling" + "C#" ‹G›
- C# in space ground SW: e.g. ground tools, test benches; flight SW usually C/C++ ‹G›

## Practice
Q. Write a C# class that keeps a rolling window and raises an alert if the value exceeds mean + 3σ. A:
```csharp
public class RollingMonitor {
    readonly Queue<double> q = new(); readonly int n; public RollingMonitor(int n) => this.n = n;
    public bool Add(double v) {
        bool alert = false;
        if (q.Count >= 5) { double m = q.Average(), sd = Math.Sqrt(q.Sum(x => (x-m)*(x-m)) / (q.Count-1)); alert = Math.Abs(v-m) > 3*sd; }
        q.Enqueue(v); if (q.Count > n) q.Dequeue(); return alert;
    }
}
```

## Added 2026-12-19 (mirrors Python kit, tested dotnet 8.0.134) ‹V› [kit-csharp]
- `Tm.DecodeStream(hex)` → `Pkt(Apid, Seq, CrcOk, Gap, T, TempC, BusV, Rate)`; uses `BinaryPrimitives.ReadUInt32BigEndian` etc. (CCSDS = big-endian; `BitConverter` is little-endian on x86 → wrong). Mock-2 Q2 stream → seq 41 ok, seq 43 CRC fail, gap 1 (same as Python).
- `Tm.QuatAngleDeg(a,b)` → 4.998° for mock-2 Q3.

<!-- file: wiki/topics/exam-s8-calc.md -->
# S8 Calculations: data volume, link, light time, orbit, ADC (rank 8, score 18)
Links: [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-s3-pipeline]] [[LLM-Wiki/wiki/topics/ai-roles-in-match]]
All numbers below computed in Python 2026-12-19. Constants ‹G›. Mission-specific link parameters for CE-7 are NOT public ‹U› → always write "assume".

## Constants ‹G›
c = 299 792.458 km/s · Earth–Moon mean distance 384 400 km · Moon R = 1737.4 km · GM_moon μ = 4902.8 km³/s² · GM_earth 398 600 km³/s² · k_B = −228.6 dBW/K/Hz · e = 1.602e−19 C · Si ε = 3.6 eV/pair

## Results to quote
- One-way light time Earth–Moon = 384 400 / 299 792 = 1.28 s (round trip 2.56 s)
- Lunar orbit at 200 km (MATCH orbit ~200 km ‹V› [p-match]): a = 1937.4 km, T = 2π√(a³/μ) = 7652 s = 127.5 min; v = √(μ/a) = 1.59 km/s (circular assumption ‹U›)
- FSPL(dB) = 20log10(d_km) + 20log10(f_GHz) + 92.45 → Moon at 8.4 GHz: 222.6 dB
- Dish gain G = 10log10(η(πD/λ)²): 34 m, 8.4 GHz, η 0.6 → 67.3 dBi
- Link budget (assumed: Pt 10 W = 10 dBW, Gt 20 dBi, Gr 68 dBi, losses 3 dB, Ts 50 K): Pr = 10+20+68−222.6−3 = −127.6 dBW; C/N0 = Pr − k − 10log10(Ts) = −127.6 + 228.6 − 17.0 = 84.0 dB-Hz; max rate R = 10^((C/N0 − Eb/N0_req − margin)/10), with 2.5 dB + 3 dB margin → ≈ 70 Mbit/s (theoretical; real limited by modem/bandwidth)
- Shannon C = B log2(1+SNR): B 1 MHz, SNR 10 dB → 3.46 Mbit/s
- ADC LSB = Vref/2^N: 12-bit, 2.5 V → 0.61 mV; dynamic range 20log10(2^N) ≈ 6.02N dB → 72 dB
- Data volume: rate × time / 8; e.g. 2 Mbit/s × 8 h = 7.2 GB/day
- Event data: 16 B/event × 1000 ev/s = 128 kbit/s = 1.38 GB/day → reduce onboard if downlink smaller
- 5.486 MeV α in Si → 1.52×10⁶ e–h pairs → 0.24 pC
- Poisson counting: σ_N = √N; relative error 1/√N (100 counts → 10%; 10 000 → 1%); rate error √N/Δt
- Dead time (non-paralysable): true n = m/(1 − mτ)
- Orbit period anywhere: T = 2π√(a³/μ); LEO 400 km Earth (μ 398 600.4) → 92.6 min ‹G›
- Power: E (Wh) = P × t; battery autonomy t = C(Wh) × DoD / P_load; size for the longest eclipse of the orbit (geometry dependent, compute from orbit) ‹G›

## Python one-liner calculator
```python
import math
T=lambda a,mu=4902.8: 2*math.pi*math.sqrt(a**3/mu)            # s, a in km
fspl=lambda d_km,f_ghz: 20*math.log10(d_km)+20*math.log10(f_ghz)+92.45
gain=lambda D,f_ghz,eta=.6: 10*math.log10(eta*(math.pi*D/(0.299792458/f_ghz))**2)
cn0=lambda Pt_dbw,Gt,Gr,L,Ts,d,f: Pt_dbw+Gt+Gr-fspl(d,f)-L+228.6-10*math.log10(Ts)
print(T(1937.4)/60, fspl(384400,8.4), gain(34,8.4), cn0(10,20,68,3,50,384400,8.4))
```

<!-- file: wiki/topics/exam-s12-spacecraft-gnc-3d.md -->
# S12 Spacecraft basics for an AI engineer: attitude (quaternions), orbits, 3D view (rank 8b, score 27)
Links: [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-s8-calc]] [[LLM-Wiki/wiki/topics/exam-s2-telemetry-plot]]

Why added: same NARIT batch hires AI #286 + Aerospace #287 + GNC #288 into one Deep Space CoE ‹V› [p-job286,p-job287,p-job288]; JD duty 1 = model sci instruments + small spacecraft; req 4 = 3D modeling ‹V› [p-job286]. Likelihood of an attitude/orbit/3D question = guess ‹U›.

## Code (tested 2026-12-19)
- `exam-kit/code/gnc_kit.py` (numpy/scipy/mpl): q_mul, q_conj, q_from_axis_angle, q_rotate, q_to_dcm, q_to_euler_zyx, q_angle_between, q_slerp, q_propagate(ω body); period, v_circ, hohmann, kepler_E, coe2rv, propagate(J2 opt, solve_ivp), ground_track, eclipse_cyl, beta_eclipse_fraction, plot_orbit_3d ‹V› [kit-gnc]
- `exam-kit/code/attitude_viewer.html`: offline, no libs. Euler 3-2-1 ↔ quaternion, body axes on canvas, CSV playback (t,qw,qx,qy,qz or t,yaw,pitch,roll) with slerp, off-nadir angle. 0 console errors ‹V› [kit-gnc]
- `exam-kit/code/three_orbit.html`: three.js 0.170 via jsDelivr importmap (needs internet) + OrbitControls; Earth, SSO ring i=97.6°, nadir-pointing LVLH spacecraft. Tested with local copy, 0 errors ‹V› [kit-gnc]

## Verified outputs of gnc_kit self-test ‹V› [kit-gnc]
- rotate x by 90° about z → [0,1,0]; Euler 30/20/10 round-trip exact; slerp half of 0→90° yaw = 45°
- LEO 500 km: T 94.62 min, v 7.613 km/s · Moon 200 km: T 127.54 min, v 1.591 km/s · GEO a 42164.2 km
- Hohmann 300 km LEO → GEO: Δv1 2.426 + Δv2 1.467 = 3.893 km/s, TOF 5.28 h
- Kepler E(M=1, e=0.1) = 1.088598
- two-body 1 rev closure 0.000 km, energy drift 6e-9 (rtol 1e-10)
- SSO 550 km i=97.6° with J2: RAAN drift 0.987°/day (target 0.9856) → confirms SSO
- eclipse fraction β=0, 550 km: numeric 0.370 vs analytic 0.372

## Must-know concepts ‹G›
- Quaternion q=[w,x,y,z], unit norm; q and −q = same attitude (double cover); compose q_total = q2⊗q1 (q1 first). No gimbal lock (Euler 3-2-1 locks at pitch ±90°). 4 numbers vs DCM 9.
- Convention traps: scalar-first vs scalar-last (scipy Rotation = [x,y,z,w]!), active vs passive, body→inertial vs inertial→body. Always state convention in the answer.
- Attitude sensors: star tracker (arcsec), sun sensor, magnetometer, gyro (rate, drifts), Earth horizon sensor. Actuators: reaction wheels (saturate → desaturate with magnetorquers/thrusters), magnetorquers, thrusters.
- Estimation: gyro propagation + star tracker update = (multiplicative) EKF; TRIAD / QUEST / Davenport q for 2+ vector observations.
- Pointing modes: sun-pointing (safe mode), nadir/LVLH, inertial (science), target tracking.
- Orbit elements a, e, i, Ω (RAAN), ω, ν. Two-body + J2 (RAAN/ω drift). SSO uses J2 to precess Ω ≈ +0.9856°/day.
- Lunar orbit: no J2-like stable SSO; mascons perturb low orbits ‹G›; CE-7 orbiter ~200 km (MATCH page) ‹V› see entities.
- Light-time Earth–Moon ≈ 1.28 s → no joystick control; onboard autonomy + FDIR.
- Where AI fits in GNC (say carefully, opinion ‹U›): anomaly detection on wheel current/speed + gyro bias; star-ID / crater-based navigation; learned surrogate for thermal/attitude models on ground; NOT an untested NN in the control loop.

## Answer template: "Given quaternion telemetry, compute pointing error and plot"
```python
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from gnc_kit import q_angle_between, q_to_euler_zyx, q_norm
df = pd.read_csv('att.csv')                       # t,qw,qx,qy,qz,(cmd_w..cmd_z)
Q = df[['qw','qx','qy','qz']].to_numpy(); Q /= np.linalg.norm(Q,axis=1)[:,None]
qc = np.array([1,0,0,0])                          # commanded attitude, or per-row cmd columns
err = np.array([q_angle_between(q,qc) for q in Q])
eul = np.array([q_to_euler_zyx(q) for q in Q])
fig,ax = plt.subplots(2,1,sharex=True,figsize=(9,5))
ax[0].plot(df.t,eul); ax[0].legend(['yaw','pitch','roll']); ax[0].set_ylabel('deg')
ax[1].plot(df.t,err); ax[1].axhline(0.1,ls='--',c='r'); ax[1].set_ylabel('pointing err deg')
ax[1].set_xlabel('t s'); plt.tight_layout(); plt.savefig('att.png',dpi=120)
print('max err', err.max(), 'pct > 0.1 deg', (err>0.1).mean()*100)
```
Flags on top: jumps in q (sign flip! check dot(q_k,q_{k-1})<0 → negate, not an anomaly), norm ≠ 1 (>1e-3 → corrupt frame), wheel speed near limit.

## Quick Linux/dev answers (seen in other NARIT eng postings: Linux, C/C++/Python, LabVIEW) ‹V› [p-sw2568]
- `tail -f log`, `grep -c ERR`, `awk -F, '{s+=$2} END{print s/NR}' hk.csv`, `cron`, `systemctl status`, `ssh`/`scp`, `git log --oneline`, venv + requirements.txt, Docker for reproducible ground SW.

<!-- file: wiki/topics/exam-s9-ml-modeling.md -->
# S9 Math modelling via AI + ML basics (rank 9–10)
Links: [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-s1-anomaly-fdir]] [[LLM-Wiki/wiki/glossary]] [[LLM-Wiki/wiki/topics/ai-roles-in-match]]
JD req 4: "knowledge of building mathematical models through AI architectures" ‹V› [p-job286]. Code `exam-kit/code/ml_kit.py` (run 2026-12-19).

## How to answer "build a model of X with AI" (template)
1. Physics/first-principles model first (equation, fit params with `curve_fit`) → interpretable baseline.
2. Data-driven ladder: linear → polynomial → tree ensemble (RF/GBM) → MLP → sequence model (LSTM/TCN/Transformer) only if temporal context matters.
3. Hybrid: physics model + ML on the residual (grey-box), or physics-informed NN (loss = data error + λ·PDE residual) when data are scarce ‹G›.
4. Surrogate model: train NN on simulator outputs (e.g. GEANT4 detector response, thermal model) → fast inference for design/optimisation/onboard ‹G›.
5. Validate: time-ordered split / TimeSeriesSplit CV, held-out mission phase, metrics (RMSE, R², MAE; P/R/F1 for classes), uncertainty (ensembles, quantile regression, MC dropout), residual plots, drift monitoring.
6. Deploy: onboard → quantise INT8, small model, rule fallback; ground → retrain pipeline, versioning.

## Kit results (synthetic, for talking points)
- curve_fit exp decay (SEP-like): τ recovered 11.5 ± 0.24 (true 12)
- thermal regression, ordered split: linear R² 0.18 · poly3 0.93 · RF 0.98 · MLP 0.99 → nonlinear model needed; cheapest adequate model wins onboard
- particle ID from (log E, log ΔE), RF: acc 94.4%, α 100%, e↔p confusion 25/310 → add features (BGO energy, cluster size)
- MLP autoencoder on sine telemetry windows: flags injected drift windows 298–303 (t 2980–3070) + a few 1%-threshold false alarms → tune threshold on validation, require persistence (k of n windows)

## ML basics (quick answers) ‹G›
- train/val/test: fit on train, tune on val, report once on test. Time series: chronological split, no shuffle; scaler fit on train only (leakage).
- overfitting: train ≪ val error → more data, regularisation (L2, dropout), simpler model, early stopping, augmentation. Underfitting: both high → more capacity/features.
- bias–variance trade-off; cross-validation (k-fold; TimeSeriesSplit for time)
- class imbalance (rare anomalies): PR-AUC, F1, class weights, resampling, threshold tuning; accuracy misleading (Define page example 99% acc / 0 recall)
- metrics regression: MAE, RMSE (penalises big errors), R², MAPE (bad near 0)
- LSTM vs Transformer: LSTM sequential, constant memory, good streaming/small; Transformer parallel training, long context, O(n²) attention, needs more data/compute; TCN fast + FPGA-friendly; SSM (Mamba) O(n) ‹G› (also [[LLM-Wiki/wiki/topics/ai-roles-in-match]] and Notion n-swbasics)
- Telemanom = LSTM forecaster + nonparametric dynamic threshold (SMAP/MSL) ‹V› [p-telemanom]
- explainability for operators: feature importance, SHAP, per-channel residual contribution, simple rules alongside model

## PyTorch LSTM/Transformer template
in `ml_kit.TORCH_LSTM_TEMPLATE` (not executed in test box: torch not installed there) ‹U›.

## Practice
Q. Model detector gain vs temperature with AI. A: collect (T, reference-peak ADC) over time → start linear/poly fit (physics: Si/SiPM gain ~linear in T over small range) → if residual structure remains, GBM/MLP with T, bias voltage, time → validate on later period → deploy correction table; monitor drift.
Q. Why might a simple model beat a deep model on spacecraft telemetry? A: few labelled anomalies, nonstationarity, need for verification/explainability, compute limits; ESA-ADB found standard algorithms don't yet meet operator needs ‹V› [p-esaadb].

## Onboard / edge AI numbers (drill R5, folded in 2026-12-19; r05.py passes) ‹V› [kit-drills]
- `ai_edge_kit.mlp_budget([12,8,3,8,12])` → 271 params (int8 = 271 B) + MACs/latency at given clock; `quantize_int8` + `int8_forward` → AUC loss < 0.02 vs float in test.
- `pot_threshold(scores, target_p)`: Extreme Value Theory (peaks-over-threshold, GPD tail) for ≤1 FA/30 days from 2 days of data; test: POT 2 FA vs Gaussian assumption 8844 FA in 30 days.
- `mahalanobis_shrunk`: 40 channels, 50 samples → empirical covariance cond 1270, FA 0.989 at 0.1 % target; Ledoit-Wolf shrinkage FA 0.037. Say: p≈n → shrink or reduce dims.

<!-- file: wiki/topics/exam-mock-1.md -->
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

<!-- file: wiki/topics/exam-mock-2.md -->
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

<!-- file: wiki/topics/exam-mock-3.md -->
# Mock exam 3 (8 questions, Thai wording, 90 min): essay + PM + C# + astro data
Links: [[LLM-Wiki/wiki/topics/exam-mock-2]] [[LLM-Wiki/wiki/topics/exam-th-en-terms]] [[LLM-Wiki/wiki/topics/exam-day-workflow]]
Questions = guesses ‹U›, written in Thai the way a NARIT paper might phrase them. Rule: question in Thai → answer in Thai with English technical terms in brackets. Code outputs real (2026-12-19).

## ข้อ 1 (เรียงความ 15 คะแนน) "AI และการประมวลผลจะช่วยงานวิศวกรรมอวกาศห้วงลึกของ สดร. ได้อย่างไร"
โครงตอบ 4 ย่อหน้า (Edge → Middleware → Application → คน):
1. ปัญหา: ข้อมูลจากยาน (telemetry) มาเป็นช่วง, ช้า (~1.28 s Moon), ปริมาณจำกัด; ทีมเล็ก ต้องตรวจสุขภาพเครื่อง + วิเคราะห์วิทยาศาสตร์ ‹G›
2. Edge (บนยาน): logic แบบ deterministic, ตัด noise, จัด packet; AI บนยานเฉพาะโมเดลเล็กที่ freeze + ทดสอบแล้ว ‹G›
3. Ground: pipeline L0→L3 ตามโครง ground software ของ MATCH (event detection, signal processing, calibration ‹V› [p-asr2026-full]); AI ช่วย: auto peak-fit/gain drift, particle ID (ΔE–E), HK anomaly detection, SEP alert, surrogate model ของเครื่องมือ
4. Application + คน: dashboard, 3D digital twin ให้ทีม Aerospace/GNC เห็นข้อมูลเดียวกัน; คนอนุมัติก่อนส่งคำสั่ง/ปล่อยข้อมูล; วัดผลด้วย false alarm/day, detection delay
ปิด: "เริ่มจากวิธีง่ายที่ตรวจสอบได้ แล้วค่อยใช้ ML เมื่อชนะ baseline บนข้อมูลที่แยกไว้"

## ข้อ 2 (แผนงาน 10 คะแนน) "วางแผนพัฒนาซอฟต์แวร์ต้นแบบ (prototype) สำหรับระบบแสดงผลข้อมูล payload ภายใน 6 เดือน"
JD duty: plan + manage project, prototype, coordinate subsystem engineers ‹V› [p-job286].
| เดือน | งาน | ผลลัพธ์ (deliverable) |
|---|---|---|
| 1 | เก็บ requirement กับนักวิทย์ + วิศวกร subsystem, ICD/รูปแบบข้อมูล | requirement doc, data dictionary |
| 2 | ingest + DB + test data จำลอง | L0/L1 pipeline + unit test |
| 3 | calibration + anomaly rule พื้นฐาน | L2 + alert rules v1 |
| 4 | dashboard + 3D view | web prototype |
| 5 | ทดสอบกับข้อมูลจริง/จำลอง, ปรับ, ML ตัวแรก | test report, metric |
| 6 | เอกสาร, สอน intern/ผู้ใช้, ส่งมอบ | manual, demo, roadmap |
Risk: ข้อมูลจริงมาช้า → ใช้ simulator; requirement เปลี่ยน → sprint 2 สัปดาห์; ทีมข้ามประเทศ → meeting ประจำ + เอกสารสองภาษา (ไทย/จีน/อังกฤษ).

## ข้อ 3 (C# 10 คะแนน) "เขียนโปรแกรม C# อ่าน packet ข้อมูล hex ตรวจ CRC และหา packet ที่หาย"
Use `Tm.DecodeStream(hex)` in `exam-kit/code/csharp/TmKit.cs` (tested: seq 41 ok, seq 43 CRC fail, gap 1) ‹V› [kit-csharp]. Key points to write: big-endian via `BinaryPrimitives`, length field +1, CRC-16/CCITT-FALSE, gap mod 16384, keep bad packets flagged not deleted.

## ข้อ 4 (ข้อมูลดาว 10 คะแนน) "ข้อมูลความสว่างดาวแปรแสง (เวลาเป็นวัน, สังเกตกลางคืนเท่านั้น) หาคาบ"
Test: 20 nights × 15 points, true P = 0.4137 d. `tk.dominant_period((t, f), pmin=0.1, pmax=5)` → **0.41365 d**, amplitude 0.051 ✓; `ak.period_search` (coarser grid) → 0.4131 d. Warn about **1-day alias**: 1/(1/P − 1) = 0.7056 d — check by folding at both; plot folded light curve (`ak.fold`). ‹V› [kit-tmkit]

## ข้อ 5 (สอบเทียบ 6 คะแนน) "gain 0.002511 MeV/ADC, offset −0.0040 MeV ค่า ADC 1500, 2055, 2186, 3000 = พลังงานเท่าไร"
E = g·ADC + o → 3.762, 5.156, 5.485, 7.529 MeV ✓ (2055/2186 reproduce Pu-239 5.157 / Am-241 5.486 within 1 keV ‹V›). Comment: 3000 ADC is extrapolation beyond calibration points → need a higher-energy source or check linearity.

## ข้อ 6 (NoSQL 8 คะแนน) "ออกแบบ document สำหรับเก็บ event ของ detector ใน MongoDB"
```json
{"_id": "2027-03-01T10:00:00.123456Z#L3#000123", "t": {"$date": "2027-03-01T10:00:00.123Z"}, "t_us": 123456,
 "run_id": "R0421", "mode": "science", "layer": 3,
 "hits": [{"side": "x", "strip": 17, "adc": 2186}, {"side": "y", "strip": 40, "adc": 2170}],
 "bgo_adc": 5120, "energy_MeV": 5.49, "pid": "alpha", "calib_ver": 7, "quality": 0}
```
Index {t:1}, {run_id:1,t:1}; time-series collection or bucket per minute; keep calib_ver so data can be reprocessed; raw L0 separately and immutable. When SQL is better: calibration tables, config, users, joins.

## ข้อ 7 (validation 8 คะแนน) "จะยืนยันได้อย่างไรว่าโมเดล AI ที่สร้างใช้งานได้จริง"
Baseline first (limit/rule/Gaussian fit) → split ตามเวลา → metric ตามการใช้งาน (event recall, false alarm/day, delay; for fits: bias of μ, χ²) → stress test (inject synthetic faults, SEP bursts, temperature extremes) → compare vs baseline on held-out → explainability (show plots/features) → shadow mode with operators before use → monitor drift + retrain with version control.

## ข้อ 8 (สื่อสารวิทยาศาสตร์ 6 คะแนน) "อธิบาย MATCH ให้นักเรียนมัธยมเข้าใจใน 5 ประโยค"
"MATCH เป็นเครื่องวัด 'ฝนอนุภาค' ที่มองไม่เห็นในอวกาศ ซึ่งมาจากดวงอาทิตย์และกาแล็กซี / มันจะไปโคจรรอบดวงจันทร์กับยานฉางเอ๋อ 7 ของจีน / ชั้นซิลิคอนบอกว่าอนุภาคมาทางไหน คริสตัล BGO บอกว่าแรงแค่ไหน / ข้อมูลนี้ช่วยปกป้องนักบินอวกาศและอุปกรณ์อิเล็กทรอนิกส์ในอนาคต / และเป็น payload ที่คนไทยร่วมสร้างเพื่อไปโคจรรอบวัตถุอื่นนอกโลก" (facts ‹V› MATCH page + PR; outreach duty in JD ‹V›).

<!-- file: wiki/topics/exam-bank-rubric.md -->
# Timed bank: grading rubric, 2 timed papers, slow question types, kit fixes
Links: [[LLM-Wiki/wiki/topics/exam-bank-5-weak-topics-2]] [[LLM-Wiki/wiki/topics/exam-bank-4-weak-topics]] [[LLM-Wiki/wiki/topics/exam-bank-1-ops]] [[LLM-Wiki/wiki/topics/exam-bank-2-signal-physics-db]] [[LLM-Wiki/wiki/topics/exam-bank-3-cs-calc-ml-gnc]] [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-day-workflow]]
Bank = 88 questions (T1–T10 in ranking order + batches 4–5 on drill weak spots), all answers executed 2026-12-19: Python 83/83 PASS (`exam-kit/bank/solve_b1.py` … `solve_b5.py`, exit code 1 on any failure), C# 5/5 PASS (`bank/csharp/Bank.cs`), calc_kit cross-check PASS (`bank/check_calc_kit.py`). Run all: `cd exam-kit/bank && python solve_b1.py && python solve_b2.py && python solve_b3.py && python check_calc_kit.py`. NARIT's real marking scheme is unknown ‹U›; this rubric is a self-grading tool.

## 1. Rubric (every question)
| part | weight | full marks when | typical loss |
|---|---|---|---|
| C concept | 20 % | names the right idea (e.g. analytical redundancy, as-of join, Lambert-W dead time) | wrong model family |
| M method | 30 % | formula or code shown, runnable, inputs stated | code that does not run → max half of M |
| R result | 30 % | number + unit within tolerance (calc ±2 %, fits ±5 %, ranking/flags exact) | missing unit −1, wrong order of magnitude = 0 |
| I interpretation | 15 % | one line "so what": action, risk, limit of validity | no action / no caveat |
| P presentation | 5 % | assumptions listed, plot labelled (units, UTC, limits, legend), status of facts | ‹U› stated as fact −2 |
Type add-ons: **design** (E/M/A diagram 30 %, data flow + storage 25 %, failure modes + mitigation 25 %, validation/metrics 20 %); **code** (runs 40 %, correct on given test 30 %, edge cases 20 %, comments 10 %); **plot** (correct data 40 %, labels/units 20 %, anomalies marked 20 %, 2-line interpretation 20 %); **Thai question** → answer in Thai with English terms in brackets, same rubric.
Time rule: stop at target × 1.5, write what you have + next step (partial credit beats a blank).

## 2. Timed paper A: hands-on (90 min, 100 pts)
| # | Q | pts | min |
|---|---|---|---|
| 1 | B1.1 redundant-sensor drift isolation | 12 | 10 |
| 2 | B2.1 messy values, gaps, plot | 10 | 8 |
| 3 | B3.1 two stations, dup + seq wrap | 12 | 10 |
| 4 | B4.1 three-source calibration | 15 | 12 |
| 5 | B6.2 as-of join to calibration | 10 | 8 |
| 6 | B6.6 index + EXPLAIN | 6 | 5 |
| 7 | B8.1 X-band link budget | 15 | 12 |
| 8 | B9.5 Kalman with gating | 12 | 10 |
| 9 | B10.3 lunar Hohmann + propellant | 8 | 6 |
| | read all 5 min + check 4 min | | 9 |
Pass mark (self-set): 70. Target with kit: ≥85 in ≤80 min.

## 3. Timed paper B: Thai/mixed, concept + code (90 min, 97 pts)
ข้อสอบชุด B (ตอบภาษาไทย ใส่ศัพท์อังกฤษในวงเล็บ)
| # | Q | pts | min |
|---|---|---|---|
| 1 | B1.4 FDIR โหวต 2 ใน 3 + persistence (เขียนโค้ด) | 15 | 12 |
| 2 | B1.3 point vs event metrics | 8 | 6 |
| 3 | B2.4 heater→temperature τ | 10 | 8 |
| 4 | B3.3 reassemble segmented packets | 10 | 8 |
| 5 | B4.3 common-mode noise DSSD | 10 | 8 |
| 6 | B5.3 Bethe ΔE, p vs α | 12 | 10 |
| 7 | B6.7 p95 ใน SQL | 8 | 8 |
| 8 | B7.1 C# rolling z-score class | 12 | 10 |
| 9 | B9.2 extrapolation trap (ML vs physics) | 12 | 10 |
| | read + check | | 10 |

## 3b. Timed paper C: weak topics (detector signals, CCSDS, streaming), 90 min, 100 pts
| # | Q | pts | min |
|---|---|---|---|
| 1 | B11.1 pedestal drift, tracked pedestal | 12 | 10 |
| 2 | B11.3 gain equalisation 32 strips | 12 | 10 |
| 3 | B11.4 S-curve → ENC | 10 | 8 |
| 4 | B11.5 resolution budget | 8 | 6 |
| 5 | B12.2 packets across frames (FHP) | 15 | 12 |
| 6 | B12.4 BER → PER | 6 | 6 |
| 7 | B13.2 conflating queue for slow client | 10 | 8 |
| 8 | B13.5 alert suppression | 10 | 8 |
| 9 | B13.6 asyncio batching | 10 | 8 |
| 10 | B13.4 Little's law | 7 | 5 |
| | read + check | | 9 |

## 4. Score log (fill while practising)
| date | paper | score | time | weakest topic | fix |
|---|---|---|---|---|---|
| | A | | | | |
| | B | | | | |

## 5. Slow question types found (kit runtime is never the bottleneck: max 3.1 s; the slow part is typing formulas/logic)
| type | before | fix (2026-12-19) | now |
|---|---|---|---|
| link budget, Doppler, data volume, ADC bits, visibility, rocket eq., false-alarm threshold | 6–12 min by hand, unit slips (bank's own first draft of B10.5 had a 24/24.84 inversion) | NEW `code/calc_kit.py` one-liners, cross-checked | 2–3 min |
| particle physics: rigidity, Bethe ΔE (Si, BGO), geometric factor, dead time, counting time, dose | 8–10 min | same `calc_kit.py` | 2–3 min |
| pasted values with `---`, `NaN`, gaps | silent failure: column not plotted | `parse_values` coerces, `find_gaps`, `resample_fill(max_gap=)` | 1 call |
| packet streams with duplicates / wrap / segments / 100 k packets | dup = "16383 lost" | `decode_hex` dup/late/useq, `seq_check`, `dedupe_order`, `reassemble`, `decode_fixed_np`, table CRC (2.4× faster) | 1 call |
| DSSD common mode, n/γ PSD, Kalman, dual-axis plot, lag | write from scratch 8–10 min | `common_mode`, `tail_total`, `psd_fom`, `kalman1d`, `plot_dual`, `xcorr_lag` | 1 call |
| CUSUM with known target | silently used sd=1 | `cusum(..., sd=)` + doc | fixed |
| C# | needs .NET SDK; first build ~30 s | check `dotnet --version` on the laptop Sunday | not fixable here |
| MongoDB | no server on laptop | write the pipeline; test with `pip install mongomock` | ok |
| multi-line alpha peaks with satellites | `fit_all_peaks` fits one line per peak | NOT fixed: say "satellite lines bias μ; use multi-component Hyper-EMG" | open |
| SQL as-of join, percentiles, gaps | memory | copy from B6.1–B6.7 | ok |
| low-stat per-strip peak fits (400 events) | 4/32 fits diverged silently | `fit_peak` smoothed start values (batch 4) | 0/160 bad |
| gated Kalman starting on a hit | filter locked out forever | `kalman1d` median start (batch 4, lite.py mirrored) | fixed |
| packets across transfer frames, S-curve, conflation, streaming quantile, alert suppression | write from scratch | `frames_to_packets`, `scurve_fit`, `ConflatingQueue`, `HistQuantile`, `AlertSuppressor`, `ck.quadrature/per_from_ber` | 1 call |

## 6. Kit changes made by the bank (all tests re-run: check_env OK, mock2_solve OK, bank 59/59)
tmkit.py: parse_values (pandas 3 time + bad tokens), resample_fill(max_gap), find_gaps, cusum(sd), plot_dual, xcorr_lag, common_mode, tail_total, psd_fom, kalman1d. pipeline_kit.py: table CRC, decode_hex (useq/dup/late), dedupe_order, seq_check, reassemble, decode_fixed_np. New: calc_kit.py, bank/ (solvers + C#). Batch 4: fit_peak start values, kalman1d init, scurve_fit; pipeline_kit packets_to_frames/frames_to_packets; stream_kit ConflatingQueue/HistQuantile/AlertSuppressor; calc_kit quadrature/per_from_ber/ber_for_per. Regression: drills r01–r09, console router 58/58, lite 76/0. Batch 5: calc_kit highland, flux_from_counts; pipeline_kit unpack_bits/pack_bits, tc_status, route_by_service; stream_kit ReorderBuffer, DedupeCache, backoff_schedule, EwmaRate; frames_to_packets starts unsynchronised (code review). Regression: drills r01–r15, router 58/58, lite 88/0.

<!-- file: wiki/topics/exam-bank-1-ops.md -->
# Timed bank batch 1: T1 anomaly/FDIR, T2 plot from values, T3 ground pipeline (18 Qs)
Links: [[LLM-Wiki/wiki/topics/exam-bank-rubric]] [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-s1-anomaly-fdir]] [[LLM-Wiki/wiki/topics/exam-s2-telemetry-plot]] [[LLM-Wiki/wiki/topics/exam-s3-pipeline]]
Questions = Claude's guesses ‹U›, harder than mock 1–3 and qbank-short (no repeats). Data synthetic. Every number below = real output of `exam-kit/bank/solve_b1.py` (run 2026-12-19, 18/18 PASS). Time = target to finish incl. writing. Rubric code: see exam-bank-rubric (C=concept, M=method, R=result, I=interpretation, P=presentation).

## T1 Anomaly detection / FDIR

### B1.1 (10 min, 12 pts) Redundant sensors drift
EN: Three thermistors TA, TB, TC on one panel (1 Hz, 1200 s, orbit cycle 200 s, ±8 °C). One sensor slowly degrades. Detect, isolate which one, give detection delay.
TH: เทอร์มิสเตอร์ 3 ตัวบนแผงเดียวกัน ตัวหนึ่งค่าค่อย ๆ เพี้ยน จงตรวจจับ ระบุตัวที่เสีย และบอกเวลาที่ใช้ตรวจจับ
Solution: analytical redundancy. Residuals rAB=TA−TB, rAC, rBC cancel the orbit cycle. Standardise with first 600 s, `tk.cusum(r/sd, target=0, k=0.5, h=8)`. Alarms: AB 729 s, BC 733 s, AC none → B is in both alarming pairs, A–C quiet → **B faulty**. Drift began 700 s → delay 29 s at 0.29 °C error (0.01 °C/s ramp).
Point: single-channel detectors on TB fight the 16 °C orbit swing; pair residuals remove common-mode physics (same idea as parity-space FDI ‹G›). Needs ≥3 sensors to isolate (2 only detect).
Trap: forgetting to standardise (kit `cusum` with target uses sd=1 unless `sd=` given; fixed doc + `sd` arg 2026-12-19).

### B1.2 (5 min, 8 pts) Threshold from a false-alarm budget
EN: 50 channels at 1 Hz, ops accept 1 false alarm/day total. Gaussian noise. Threshold k (σ)? With 3-consecutive persistence?
TH: 50 ช่อง 1 Hz ยอมให้แจ้งเตือนผิดได้ 1 ครั้ง/วัน ต้องตั้ง threshold กี่ σ ถ้าต้องเกิน 3 ครั้งติดกัน?
Solution: p = 1/(86400·50) = 2.31e-7 per sample; two-sided k = Φ⁻¹(1−p/2) = **5.17σ**. Persistence 3 (independent samples): p₁³ = p → p₁ = 6.1e-3 → **k = 2.74σ**. Simulation 50 channel-days at 2.74σ: 0 alarms (budget 1).
Point: persistence trades delay (+2 s) for a much lower threshold → catches smaller faults. Caveat: autocorrelated noise breaks independence → verify on real data.

### B1.3 (6 min, 8 pts) Point metrics hide missed events
EN: 1000 samples, true events [100–149], [500–509], [800]. Detector flags all of 100–149 plus 5 isolated points. Compute point P/R/F1 and event recall. Which do you report?
Solution: `tk.metrics` → P 0.909, R 0.820, F1 0.862. `tk.event_metrics` → caught 1/3, event recall 0.33, 5 false-alarm events. Report event recall, detection delay, false alarms/day; point metrics are dominated by long events (point-adjust inflates further ‹G›).

### B1.4 (12 min, 15 pts) Write FDIR logic: 2-of-3 vote + persistence + isolation
EN: Three current sensors on one load, limit 1.5 A. Write code: isolate a sensor that disagrees with the median by > 0.2 A for 5 samples; trip the LCL when ≥2 of 3 healthy sensors exceed the limit for 3 samples. Test: sensor 2 offset +0.6 A from t=30, real over-current t=80–83, glitch on sensor 0 at t=50.
TH: เขียนโค้ด FDIR โหวต 2 ใน 3 + persistence + แยกเซนเซอร์ที่เสีย
Solution (function `fdir` in solve_b1.py, 20 lines): log = [(34, ISOLATE sensor 2), (82, RECOVER trip LCL + power-cycle)]. Glitch ignored (persistence), faulty sensor not allowed to vote after isolation, real fault caught 2 s after onset (persist 3).
Rubric extras: state machine diagram (NOMINAL → SUSPECT → ISOLATED/RECOVERY), log every action, ground can override.

### B1.5 (6 min, 8 pts) Detect a 1σ mean shift
EN: Bus current 1.20 A, σ 0.05 A, +0.05 A step at t=300 of 600. Compare z>3, CUSUM, EWMA.
Solution: z>3 first alarm +100 s (luck), CUSUM (k 0.5, h 5) **+12 s**, EWMA (λ 0.1, L 3) **+11 s**; 0 false alarms before the step for all. Shewhart (z) is for big spikes; CUSUM/EWMA for small persistent shifts.

### B1.6 (4 min, 6 pts) Science event or instrument fault?
EN: Count rate jumps 8×. How do you decide SEP (keep) vs noisy channel (fault)?
Solution rule table: ≥2 layers up AND coincidence rate up AND HK current flat → science (SEP/GCR change), alert scientists; one layer up, coincidences flat → noisy strip: mask, raise threshold, alert ops; current/voltage abnormal → power FDIR; else human review. Cross-check with public space-weather (GOES proton flux) ‹G›.

## T2 Plot from given values

### B2.1 (8 min, 10 pts) Messy table: bad tokens, gap, spike
EN: Ten rows `time,temp_C,bus_V` with `---`, `NaN`, a 7 s gap and a 48.5 °C value. Plot correctly and report problems.
Solution: `df = tk.parse_values(TEXT)` (fixed 2026-12-19: `---` → NaN, time parsed on pandas 3); `tk.find_gaps(df,'2s')` → gap 10:00:05→10:00:12 (7 s); `tk.resample_fill(df,'1s',max_gap='5s')` interpolates the 1-sample holes but leaves 6 NaN in the gap (do not invent data); MAD flags 10:00:14 (48.5 °C, single sample → glitch). Plot `out/bank/b21.png`.
Kit bug found + fixed: before, `parse_values` left `temp_C` as text (not plotted, no error) and on pandas ≥3 did not parse time.

### B2.2 (6 min, 6 pts) Dual axis + eclipse shading
`tk.plot_dual(t, T, P, 'temp [C]', 'solar power [W]', shade=[(2000,4100)])` (new). Points: two units → two axes, shaded eclipse, legend, time units.

### B2.3 (6 min, 6 pts) Spectrum with log y and energy axis
`ax.hist(adc,300,histtype='step'); ax.set_yscale('log'); ax.secondary_xaxis('top', functions=(lambda a:g*a+o, lambda e:(e-o)/g))`. Log y shows tails + background; top axis gives MeV without re-binning.

### B2.4 (8 min, 10 pts) Heater → temperature lag and time constant
EN: Heater 5 W square wave (600 s on/off), temperature at 1 Hz. Find delay, time constant, gain.
Solution: `tk.xcorr_lag(P, T, 400)` → 63 s (lag depends on input shape; sine theory atan(ωτ)/ω = 84 s). Physical answer: step fit T0+ΔT(1−e^(−t/τ)) → **τ 89.4 s (true 90), ΔT 10.0 °C, gain 2.0 °C/W**. Report τ, not the xcorr lag.

### B2.5 (5 min, 6 pts) Raw hex → °C with polynomial calibration
`x=int('0A3C',16)=2620; T=−60+0.03x+1e-6x²` → 25.464 °C; series 25.46 … 26.81 °C. State the calibration source and valid range.

### B2.6 (3 min, 4 pts) Critique a bad plot
No units/UTC, no limits, line across a data gap, auto-zoom exaggerates 0.02 V noise, anomalies not marked, no legend/source, rainbow colours.

## T3 Ground data pipeline

### B3.1 (10 min, 12 pts) Two ground stations, overlap, seq wrap
EN: Station A misses one packet; station B overlaps. Counter wraps 16383→0. Merge without duplicates, in order.
Solution: `out = pk.decode_hex(hexA+hexB)` → copies from B flagged `dup` (4), seq 2 flagged `late` (fills A's gap), gap never 16383; `pk.dedupe_order(out)` → 16380,16381,16382,16383,0,1,2,3,4,5. Identity = (APID, seq, payload/time), not seq alone.
Kit bug found + fixed: `decode_hex` reported a duplicate as gap 16383 and a late packet as gap ~16378 → added unwrap (`useq`), `dup`, `late`.

### B3.2 (5 min, 6 pts) Seq audit
`pk.seq_check([16380,16381,16383,0,1,1,3,2])` → lost [16382], dup [1], out_of_order [2]. Rule: unwrap with half-range (±8192).

### B3.3 (8 min, 10 pts) Reassemble segmented packets
seq_flags 01 first, 00 continuation, 10 last, 11 unsegmented ‹G› (CCSDS 133.0-B; not re-read today). `pk.reassemble(stream)` (new) → 768-byte frame from seq 10–12, complete; with middle segment lost → seqs [10,12] complete=False (keep, flag, do not use for science).

### B3.4 (6 min, 8 pts) Onboard time → UTC
Five time-correlation pairs. `np.polyfit(obt, utc, 1)` → UTC = 1.000007505·OBT − 1000.007 → **clock drift 7.5 ppm** (0.65 s/day), max residual 1.6 ms. Apply to every L1 timestamp; store correlation version.

### B3.5 (6 min, 8 pts) Idempotent ingest
`PRIMARY KEY(apid, obt, seq)` + `INSERT … ON CONFLICT DO NOTHING` → 3 replays still 10 rows (SQLite tested). MSSQL: `MERGE` or `IF NOT EXISTS`. Why: crash recovery + 2 stations + reprocessing must not double count.

### B3.6 (5 min, 6 pts) Throughput: 100 k packets
`pk.decode_hex` 0.65 s (was 1.54 s before table CRC); new `pk.decode_fixed_np(blob,'>IhHH')` 0.008 s for fixed-length packets (vectorised header + CRC). Say: profile first, vectorise or move to C#/Rust, stream in chunks, parallel per APID.

<!-- file: wiki/topics/exam-bank-2-signal-physics-db.md -->
# Timed bank batch 2: T4 detector signals, T5 particle/space-weather physics, T6 SQL/NoSQL (19 Qs)
Links: [[LLM-Wiki/wiki/topics/exam-bank-1-ops]] [[LLM-Wiki/wiki/topics/exam-bank-rubric]] [[LLM-Wiki/wiki/topics/exam-s4-detector-signal]] [[LLM-Wiki/wiki/topics/exam-s5-physics]] [[LLM-Wiki/wiki/topics/exam-s6-sql-nosql]]
Questions = guesses ‹U›. Data synthetic; geometry/fluxes are GIVEN values in the question, not MATCH specs. Numbers = real output of `exam-kit/bank/solve_b2.py` (2026-12-19, 19/19 PASS; SQLite 3.53, mongomock 4.3).

## T4 Detector signals

### B4.1 (12 min, 15 pts) Three-source alpha spectrum → 3-point calibration
EN: ADC spectrum of Pu-239 + Am-241 + Cm-244 (main lines 5.157 / 5.486 / 5.805 MeV ‹G›). Fit, calibrate, check linearity, give resolution.
TH: สเปกตรัมจากต้นกำเนิดแอลฟา 3 ชนิด จงฟิต สอบเทียบ ตรวจความเป็นเชิงเส้น และหาความละเอียดพลังงาน
Solution: `fits = tk.fit_all_peaks(adc, 3, model='emg', bins=600)`; use `mu_gauss` (line position), not the peak top (tail shifts the mode ~13 ADC low). `tk.linear_calibration(mu_gauss, E)` → gain 0.002487 MeV/ADC (true 0.0025, −0.5 %), residuals −0.9/+1.8/−0.9 keV (linear OK), resolution 2.5/2.3/2.1 %.
Interpretation: offset 0.049 MeV vs true 0.020: three lines span only 0.65 MeV, so the offset is an extrapolation to ADC 0 → poorly constrained; add a pulser/low-energy point. Real sources have satellite lines (e.g. Am-241 5.443 MeV ~13 % ‹G›) that bias single-peak fits.

### B4.2 (6 min, 8 pts) Dead time and pile-up
Measured 40 000 cps, τ_dead 2 µs, shaping 1 µs. Non-paralyzable n = m/(1−mτ) = **43 478 /s** (live 92 %); paralyzable m = n·e^(−nτ) → n = −W(−mτ)/τ = **43 649 /s**; pile-up P = 1−e^(−2nτ_s) = **8.3 %**. Code uses `scipy.special.lambertw`.

### B4.3 (8 min, 10 pts) Common-mode noise in a DSSD
32 strips, intrinsic noise 3 ADC, common shift σ 8 ADC per event. `tk.common_mode(adc, ped)` (new): per-event median over strips. Noise 8.48 → **2.97 ADC**, fake hits (>15 ADC) 3547 → **0**, efficiency 1.000 both. Say why: ground/HV/readout-chip pickup moves all strips together; correct per chip group in practice.

### B4.4 (10 min, 12 pts) Two particles → ghost hits
X clusters (3.25, q 240), (11.0, q 410); Y clusters (7.0, q 405), (12.46, q 242). 2×2 = 4 combinations, 2 are ghosts. Match by charge (same particle deposits equal charge on both sides of a DSSD): cost |qx−qy|/(qx+qy), `scipy.optimize.linear_sum_assignment` → (3.25, 12.46) and (11.0, 7.0). Clusters by `tk.cluster_strips`.

### B4.5 (8 min, 8 pts) Coincidence window from jitter
Jitter σ 20 ns per detector → Δt σ = 28 ns → window ±3σ = **±85 ns**. Singles 1000/s each → accidentals 2wR₁R₂ = **0.17 /s**. Simulation with `tk.coincidence`: 50.02 /s found vs 50 true + 0.17 accidental ✓.

### B4.6 (10 min, 12 pts) n/γ pulse-shape discrimination (ALIGN CLYC type)
Pulses: fast 30 ns + slow 400 ns light; neutrons have more slow light (assumed fractions 0.25 vs 0.10). `r = tk.tail_total(P, t, t_tail=150)`; `tk.psd_fom(r_γ, r_n)` (new). Tail/total γ 0.427, n 0.565, **FOM 8.8** (synthetic, clean; real CLYC FOM is much lower ‹G›). Rule FOM > 1.27 ≈ 3σ separation. ML upgrade: classifier on pulse features, trained on calibration sources + GEANT4 ‹G›.

## T5 Particle / space-weather physics (formulas ‹G›)

### B5.1 (8 min, 10 pts) Telescope geometric factor
Two coaxial discs r₁=r₂=2 cm, l=5 cm (ASSUMED). Sullivan: G = (π²/2)[r₁²+r₂²+l² − √((r₁²+r₂²+l²)² − 4r₁²r₂²)] = **4.86 cm² sr**. Given J = 0.5 /(cm² sr s): 2.43 /s, 2.1e5 /day, 1 % precision (10⁴ counts) in 1.1 h. Small-detector approx π²r₁²r₂²/l² = 6.3 → too high here (l not ≫ r).

### B5.2 (6 min, 6 pts) Rigidity and β
pc = √(T² + 2Tmc²); R = pc/(Ze). p 100 MeV: pc 444.6 MeV, **R 0.445 GV**, β 0.428. α 400 MeV (100 MeV/n): pc 1772.5 MeV, **R 0.886 GV**, β 0.429 (same velocity). e 10 MeV: β 0.999. Moon: no global magnetic field → no geomagnetic cutoff ‹G›.

### B5.3 (10 min, 12 pts) Bethe ΔE in 300 µm Si (PID basis)
Bethe without shell/density corrections (K 0.307075, I 173 eV, Z/A 14/28.09): p 50 MeV S 9.89 MeV cm²/g → ΔE **691 keV**; p 100 MeV 409 keV; α 200 MeV 2751 keV; α 400 MeV 1627 keV. α/p at same MeV/n = **3.98 ≈ z²**. Cross-check with NIST PSTAR/ASTAR before quoting (not checked today ‹U›).

### B5.4 (6 min, 8 pts) SEP fluence → dose
J(t) = 1e3·e^(−t/10 h) /(cm² s sr), 72 h, isotropic over 2π → ×π. Fluence **1.13e8 p/cm²**; dose = 1.602e-10·Φ·S = **0.16 Gy** (S = 9 MeV cm²/g assumed, single LET, unshielded). Say: real dose needs spectrum + shielding (SPENVIS/OLTARIS ‹G›).

### B5.5 (8 min, 8 pts) Solar modulation (force-field)
J(T) = J_LIS(T+Φ)·T(T+2m)/((T+Φ)(T+Φ+2m)). With an illustrative power-law LIS ‹U›: J/J_LIS at 100 MeV = 0.056 (φ 400 MV) vs 0.007 (φ 1000 MV) → solar max/min ratio **0.12**. Message: GCR low at solar max, high at solar min (anti-correlated) ‹G›; exact ratio depends on LIS.

### B5.6 (5 min, 6 pts) Counting time with background
S 0.2 cps net, B 0.5 cps, equal time on/off: σ_net = √((S+2B)/t) → 5 % precision t = (S+2B)/(0.05S)² = **12 000 s each (3.3 h)**; with known background **7000 s**.

## T6 SQL / NoSQL (all executed)

### B6.1 (6 min, 8 pts) Lost packets with seq wrap
```sql
SELECT apid, prev, seq, ((seq - prev + 16384) % 16384) - 1 AS lost FROM (
  SELECT apid, seq, LAG(seq) OVER (PARTITION BY apid ORDER BY rx) AS prev FROM pl)
WHERE prev IS NOT NULL AND ((seq - prev + 16384) % 16384) - 1 > 0;
```
[16381,16382,0,1,4,5] → (16382→0 lost 1), (1→4 lost 2). Order by receive time/OBT, never by seq.

### B6.2 (8 min, 10 pts) As-of join: which calibration applies
```sql
SELECT e.t, e.adc, c.version, ROUND(c.gain*e.adc + c.offset, 4) AS E_MeV
FROM ev e JOIN calib c ON c.valid_from = (SELECT MAX(valid_from) FROM calib WHERE valid_from <= e.t);
```
t 100/4999 → v1, 5000/8000 → v2, 9500 → v3 (E 5.485/5.446/5.485 MeV). PostgreSQL alt: `LATERAL (… ORDER BY valid_from DESC LIMIT 1)`; MSSQL `CROSS APPLY (SELECT TOP 1 …)`.

### B6.3 (6 min, 6 pts) 1-min downsample + completeness
`SELECT t/60 minute, COUNT(*) n, ROUND(100.0*COUNT(*)/60,1) pct_complete, MIN, AVG, MAX … GROUP BY minute` → minute 1 = 50 % complete (30 s gap). Always show completeness next to averages.

### B6.4 (8 min, 8 pts) MongoDB aggregation
```js
db.ev.aggregate([{$match:{E:{$gte:10}}},
 {$group:{_id:{h:{$hour:"$t"},pid:"$pid"}, n:{$sum:1}, meanE:{$avg:"$E"}}},
 {$sort:{"_id.h":1,"_id.pid":1}}])
```
Tested with mongomock (counts match the Python check). Index `{t:1, pid:1}`.

### B6.5 (6 min, 8 pts) Dedupe keeping latest ingest
`DELETE FROM l1 WHERE id IN (SELECT id FROM (SELECT id, ROW_NUMBER() OVER (PARTITION BY apid,seq,obt ORDER BY ingest_ts DESC) rn FROM l1) WHERE rn>1);` → 5 rows → 3.

### B6.6 (5 min, 6 pts) Prove the index is used
EXPLAIN QUERY PLAN: before `SCAN hk`; after `CREATE INDEX ix_hk_ch_t ON hk(channel_id, t)` → `SEARCH hk USING INDEX ix_hk_ch_t (channel_id=? AND t>? AND t<?)`. Equality column first, range column second. MSSQL: actual execution plan (Index Seek vs Scan).

### B6.7 (8 min, 8 pts) p95 without PERCENTILE_CONT
```sql
SELECT day, ch, MIN(v) AS p95 FROM (SELECT day, ch, v,
  CUME_DIST() OVER (PARTITION BY day, ch ORDER BY v) cd FROM hk) WHERE cd >= 0.95 GROUP BY day, ch;
```
= numpy `percentile(…, method='inverted_cdf')` exactly (23.4032). PostgreSQL `percentile_cont(0.95) WITHIN GROUP (ORDER BY v)` interpolates (slightly different).

<!-- file: wiki/topics/exam-bank-3-cs-calc-ml-gnc.md -->
# Timed bank batch 3: T7 C#, T8 calculations, T9 AI/math modelling, T10 attitude + orbits (22 Qs)
Links: [[LLM-Wiki/wiki/topics/exam-bank-2-signal-physics-db]] [[LLM-Wiki/wiki/topics/exam-bank-rubric]] [[LLM-Wiki/wiki/topics/exam-s7-csharp]] [[LLM-Wiki/wiki/topics/exam-s8-calc]] [[LLM-Wiki/wiki/topics/exam-s9-ml-modeling]] [[LLM-Wiki/wiki/topics/exam-s12-spacecraft-gnc-3d]]
Questions = guesses ‹U›. Hardware numbers (antenna, power, Isp, station latitude) are ASSUMED inputs, not NARIT/MATCH specs. Outputs real: `bank/csharp/Bank.cs` (.NET 8.0.134, 5/5 PASS, 47 ms) and `bank/solve_b3.py` (17/17 PASS), 2026-12-19.

## T7 C# (open `bank/csharp/Bank.cs`, `dotnet run`)
### B7.1 (10 min, 12 pts) Streaming rolling z-score
EN: Write a class that takes telemetry one sample at a time, keeps a 60-sample window, alarms when |z|>4 and does not learn from alarms.
TH: เขียนคลาส C# รับค่า telemetry ทีละค่า หน้าต่าง 60 ค่า แจ้งเตือนเมื่อ |z|>4 และไม่เอาค่าที่ผิดปกติมาเรียนรู้
Solution `RollingZ`: ring buffer + Welford add/remove (O(1)/sample). Spike at i=400 → first alarm 400; window mean/std equal the exact recomputation to 1e-9. Points: score before adding (causal), sample std (n−1), no learning from alarms.
### B7.2 (6 min, 8 pts) LINQ group by minute and particle
`evs.Where(e=>e.E>=10).GroupBy(e=>new{Min=floor to minute, e.Pid}).Select(g=>new{…,N=g.Count(),MeanE=g.Average(e=>e.E)}).OrderByDescending(r=>r.N).Take(3)` → top 10:09 e n=23.
### B7.3 (6 min, 8 pts) Bit fields of a status word
Layout ASSUMED: bits15–14 mode, 13 heater, 12–8 error, 7–0 temp signed 0.5 °C/LSB. `Status.Decode(0xA5F6)` → mode 2 (science), heater on, error 5, **−5.0 °C** (0xF6 = −10 as sbyte); `Encode()` round-trips 0xA5F6. Traps: sign extension via `(sbyte)`, masks before shifts.
### B7.4 (5 min, 6 pts) Robust CSV parsing
`double.TryParse(…, NumberStyles.Float, CultureInfo.InvariantCulture, …)` + `DateTime.TryParse(…, AssumeUniversal)`; skip blank lines; count rejects → 2 rows kept, 3 rejected (`---`, `bad line`, `NaN`). Why invariant culture: a machine with comma decimal separator would read 21.5 as 215.
### B7.5 (6 min, 8 pts) Interface + polymorphism
`interface IDetector { string Name; bool Check(double x); }` with `LimitDetector`, `JumpDetector` (primary constructors, C# 12). Series 20,21,25,31,22 → t2 jump, t3 limit+jump, t4 jump. Adding a detector = new class, no change to the loop (open/closed).

## T8 Calculations
### B8.1 (12 min, 15 pts) X-band link budget Moon → Earth
ASSUMED: 10 W, Gt 20 dBi, 2 dB line, 1 dB atmos/pointing, 13 m dish η 0.6, Tsys 100 K, f 8.45 GHz, d 400 000 km. FSPL = 20log(4πd/λ) = **223.0 dB**; Gr 59.0 dBi; G/T 39.0 dB/K; C/N0 = EIRP − FSPL − L + G/T + 228.6 = **71.6 dBHz**; Eb/N0 needed 2.5 dB coded + 3 dB margin → R_max = 10^((71.6−5.5)/10) ≈ **4.05 Mbit/s**. Show the dB table, state every assumption.
### B8.2 (6 min, 8 pts) Buffer between passes
50 kbit/s, 2:1 compression, one 8 h pass/day at 1 Mbit/s × 80 %: generated 270 MB/day, capacity 2880 MB/day (10.7×), buffer for the 16 h gap **180 MB** (+50 % → 270 MB).
### B8.3 (5 min, 6 pts) ADC bits
1–120 MeV with 20 keV steps → 6000 levels → **13 bits**; better: two gain channels with 12-bit ADCs (low gain 29 keV/LSB to 120 MeV, high gain 2.4 keV/LSB to 10 MeV).
### B8.4 (6 min, 6 pts) Doppler
Lunar 100 km orbit v = 1.634 km/s → **46 kHz** at 8.45 GHz; Earth rotation at 18.8° N 0.44 km/s → 12 kHz; bound incl. 1 km/s Moon radial ASSUMED → 87 kHz. Δf = f·v/c.
### B8.5 (8 min, 10 pts) Eclipse battery
Lunar 100 km, T 117.8 min: eclipse β0 39.4 % (**46.5 min**), β40 42.4 min, β60 32.3 min, β80 none (`gk.beta_eclipse_fraction(100, β, R=gk.R_M)`). 30 W payload / 0.9 eff → 25.8 Wh → **86 Wh** battery at 30 % DoD.

## T9 AI / math modelling
### B9.1 (8 min, 10 pts) SEP decay law
Fit in log space. Exponential AIC −142, power law (A 801, γ 1.30, true 1.3) AIC **−485** → power law by ΔAIC 343. Point: model choice by AIC/BIC + residual plot, not R².
### B9.2 (10 min, 12 pts) Extrapolation trap
Gain drift trained on −10…20 °C, tested 25–40 °C. RMSE out-of-range: linear physics model **0.48 ADC**, MLP (tanh, scaled target) **22.5**, random forest **37.0** (trees cannot extrapolate: flat beyond training range). Message: physics-shaped features or hybrid model; validate on the operating range; flag inputs outside training range.
### B9.3 (8 min, 10 pts) Rare class (alpha 2 %)
Logistic regression: no weights → acc 0.985, recall 0.32; `class_weight='balanced'` → acc 0.881, recall **0.84**, precision 0.11. "Always proton" already has acc 0.983 → accuracy useless; choose threshold by cost (missed alpha vs false alarm), report PR curve.
### B9.4 (8 min, 8 pts) Leakage demo
Random walk, RF on time index: random KFold R² **0.999**, TimeSeriesSplit R² **−1.42**. Shuffled CV leaks neighbours → fake skill.
### B9.5 (10 min, 12 pts) Kalman filter with outlier gating
`tk.kalman1d(z, q=0.02², r=0.5², gate=4)` (new). RMSE raw 0.80, moving average(15) 0.22, Kalman **0.11**; the 3 glitches (idx 100, 250, 400) rejected by the innovation gate |z−x| > 4√(P+r). Explain q vs r tuning.
### B9.6 (10 min, 12 pts) System identification of a thermal model
dT/dt = −k(T−T_env) + P/C. Finite differences + least squares on [−(T−T_env), P] → **k 0.00400 /s, C 799 J/K** (true 0.004, 800); steady state at 8 W −17.5 °C. This is "math model via data": grey-box first, NN only for what physics cannot explain (PINN = add ODE residual to the loss ‹G›).

## T10 Attitude + orbits (gnc_kit, scalar-first Hamilton quaternions)
### B10.1 (8 min, 10 pts) Gyro bias while rotating
ω = 0.01 rad/s about z, bias 0.001 rad/s about x, 60 s, `gk.q_propagate` at 10 Hz → error **3.39°**, not 3.44° (= b·t): the bias axis turns with the body, exact |∫R(t)b dt| = b·2sin(ωT/2)/ω = 3.386°. Fix: star tracker updates + bias estimation (MEKF ‹G›).
### B10.2 (6 min, 6 pts) Star tracker sun exclusion
q = 70° about x (body→inertial, state convention), boresight +Z → (0, −0.94, 0.342); sun −Y → angle **20° < 30° → violation**.
### B10.3 (6 min, 8 pts) Hohmann 200 → 100 km lunar
`gk.hohmann(R_M+200, R_M+100, MU_M)` → −21.2 and −21.5 m/s (both retro), total **42.7 m/s**, 61.3 min; 1000 kg, Isp 220 s → 19.6 kg propellant (rocket equation).
### B10.4 (5 min, 6 pts) Gimbal lock
At pitch 90°, (yaw 30, roll 10) and (yaw 50, roll 30) give the same attitude (angle 0.000000°); only yaw−roll is defined. Quaternions have no singularity.
### B10.5 (6 min, 8 pts) Moon visibility from Thailand
Lat 18.8° N ASSUMED, mask 10°: cos H₀ = (sin e − sin φ sin δ)/(cos φ cos δ), time = 2H₀/360 × 24.84 h (lunar day). Moon dec −28.6° → **9.2 h**, 0° → **11.0 h**, +28.6° → **12.2 h** per pass (`ck.visibility_hours`). Corrected 2026-12-19: first draft multiplied by 24/24.84 instead of 24.84/24 (caught by the calc_kit cross-check). One station ≈ 1 pass/day → need a network (China DSN/ESA) for continuous coverage ‹G›.
### B10.6 (5 min, 6 pts) Lunar orbit numbers
100 km: T 117.8 min, v 1.634 km/s, Earth-blocked up to 39 % (46 min/orbit, edge-on); 200 km: 127.5 min, 1.591 km/s, 35 %. → onboard storage + store-and-forward.

<!-- file: wiki/topics/exam-bank-4-weak-topics.md -->
# Timed bank batch 4: weak topics from the drills (detector signals, CCSDS pipeline, back-end streaming), 17 Qs
Links: [[LLM-Wiki/wiki/topics/exam-bank-rubric]] [[LLM-Wiki/wiki/topics/exam-bank-2-signal-physics-db]] [[LLM-Wiki/wiki/topics/exam-s4-detector-signal]] [[LLM-Wiki/wiki/topics/exam-s3-pipeline]]
No overlap with drills R1–R9 (exam-kit/drills/USED.md) or bank B1–B10. Questions = guesses ‹U›; numbers in questions are GIVEN/assumed. Outputs real: `exam-kit/bank/solve_b4.py` 17/17 PASS (2026-12-19).

## Detector signals
### B11.1 (10 min, 12 pts) Pedestal drifts with temperature over the orbit
EN: 32 strips, pedestals drift up to ±15 ADC over a 2 h orbit, noise 3 ADC. Static pedestal from the first 10 min vs a tracked pedestal.
TH: pedestal ของแต่ละ strip เลื่อนตามอุณหภูมิในรอบวงโคจร จงเปรียบเทียบ pedestal คงที่ กับ pedestal ที่ติดตามตลอดเวลา
Solution: per strip `tk.kalman1d(adc[:,i], q=0.01, r=9, gate=4)`; the gate skips real hits. Residual rms **7.66 → 2.93 ADC**, fake hits >5σ **159 → 0**. Real systems: pedestal from random/no-hit triggers per orbit + temperature model.
Kit bug found + fixed: `kalman1d` started from z[0]; if the first sample is a hit, the gate rejects every later sample and the filter never recovers. Now starts from the median of the first 20 (`lite.py` mirrored).

### B11.2 (8 min, 10 pts) Strip crosstalk
Single-hit events: median ratio neighbour/hit → i+1 **0.0601** (true 0.06), i−1 **0.0398** (0.04). Build X (tridiagonal), unfold `np.linalg.solve(X, m)` → neighbour signal 10.8 → 1.6 ADC. Say: crosstalk biases cluster size, centroid and ΔE.

### B11.3 (10 min, 12 pts) Gain equalisation, 32 strips, one alpha line
`[tk.fit_peak(a, 'gauss', bins=60) for a in strips]` → relative gains (spread 3.2 %, corr. with truth > 0.98); scale each strip by mean/μ_i → summed-peak resolution **5.67 % → 1.92 %**. 32 fits 0.25 s.
Kit bug found + fixed: `fit_peak` start values came from the single highest bin; with 400 events in 60 bins, 4/32 fits diverged (μ off by up to 150 %). Now uses a [¼,½,¼]-smoothed histogram for start values: 0/160 bad in a 5× repeat.

### B11.4 (8 min, 10 pts) ASIC threshold scan (S-curve)
Efficiency = ½·erfc((thr−μ)/(√2σ)). `tk.scurve_fit(thr, k, N)` (new) → μ **29.94 DAC** (true 30), σ **2.98 DAC** (true 3). With 0.1 fC/DAC (given): ENC = 0.298 fC × 6241.5 = **1861 e⁻** → 6.7 keV σ, **15.9 keV FWHM** in Si (3.62 eV/pair ‹G›).

### B11.5 (6 min, 8 pts) Resolution budget (quadrature)
At 5.486 MeV: statistics 2.355√(F·w·E) = 3.6 keV (F 0.115, w 3.62 eV ‹G›); electronics 15.9 keV (B11.4); dead layer 15 and source 30 keV (given). Total `ck.quadrature(...)` = **37.3 keV = 0.68 %**. A measured ~3 % class resolution (MATCH Hyper-EMG values, see S10 ‹V›) means other terms dominate (source/geometry/readout): find them before tuning ML.

### B11.6 (6 min, 6 pts) Rate-dependent peak shift
Linear fit peak vs rate → **−3.96 ppm per cps**, −2.0 % at 5000 cps (baseline shift / pile-up). Correct per time bin using the measured rate; keep it in calibration metadata.

## CCSDS pipeline
### B12.1 (6 min, 6 pts) CUC time → UTC
`2F3A1B40 8000`: coarse 792 337 216 s + fine 0x8000/65536 = 0.5 s; epoch 2000-01-01T12:00 (given) → **2025-02-09T01:40:16.5**. `pk.cuc_decode` (drill R9) + `cuc_encode` round-trip. Say: TAI vs UTC differ by 37 s (leap seconds) ‹G›.

### B12.2 (12 min, 15 pts) Packets spanning transfer frames (First Header Pointer)
40 variable-length packets → 64-byte frame data fields with FHP (`pk.packets_to_frames`, new). `pk.frames_to_packets` (new): all frames → 40/40 identical; frame 5 lost → 37 good packets, 0 corrupted, 77 bytes dropped, resync at the next FHP. Rule: never join data across a frame-count gap; FHP = 0x7FF means "no packet starts here". Starting reception mid-packet (frames[1:]) → 39 valid packets: the decoder starts unsynchronised and acquires at the first FHP (fix after code review, 2026-12-19).

### B12.3 (5 min, 6 pts) Idle packets and efficiency
APID 0x7FF = idle ‹G›. 70 packets, 20 idle removed, payload efficiency 30.1 % (short HK packets pay 8 B header+CRC per 10 B payload → batch samples per packet).

### B12.4 (6 min, 6 pts) BER → PER
PER = 1 − (1 − BER)^(8N): 1024 B at BER 1e-6 → **0.82 %**; PER 1e-3 needs BER **1.22e-7**; undetected after CRC-16 ≈ 1.2e-7 per packet (`ck.per_from_ber`, `ck.ber_for_per`).

### B12.5 (6 min, 8 pts) Lossless compression of events
20 000 events (t µs, ADC, strip). zlib on rows ×2.07; delta-time + column-wise + zlib **×2.88**, round-trip exact. Onboard standard: CCSDS 121.0 Rice/adaptive entropy coder ‹G›. Never lossy on L0.

## Back-end streaming
### B13.1 (8 min, 8 pts) Backpressure
Producer 2000/s, consumer 1500/s, queue 10 000 → full at **20 s**, then 500/s dropped (20 000 in 60 s). Policies: block upstream (archive path), drop-oldest/conflate (live view), spill to disk + scale consumers.
### B13.2 (8 min, 10 pts) Slow WebSocket client
`sk.ConflatingQueue` (new): 5 channels × 100 updates → slow client drains **5 items, all latest**; backlog never > 5. Archive consumers must not conflate.
### B13.3 (6 min, 6 pts) Streaming p95 in bounded memory
`sk.HistQuantile(0,100,1000)` over 1e6 values in 100 chunks → 38.755 vs exact 38.758 (≤ 1 bin). Name t-digest / HDR histogram ‹G›.
### B13.4 (5 min, 6 pts) Little's law sizing
2000 ev/s × 3 ms per event / 0.7 target utilisation → **9 workers**; 200 ms latency → 400 in flight.
### B13.5 (8 min, 10 pts) Alert suppression that keeps escalations
`sk.AlertSuppressor(300)` (new): emits first WARN, CRIT escalation, a different channel, the repeat after the window, CLEAR, and the new episode; 2 suppressed.
### B13.6 (8 min, 10 pts) asyncio ingest with size/time batching
`asyncio.Queue(maxsize=500)`, flush at 100 items or 50 ms idle → 12 batches (100,100,50 …), sum 1000, none > 100. Bounded queue = backpressure for free.

<!-- file: wiki/topics/exam-bank-5-weak-topics-2.md -->
# Timed bank batch 5: weak topics round 2 (tracking/PID/flux, CCSDS bits + telecommands, stream ordering), 12 Qs
Links: [[LLM-Wiki/wiki/topics/exam-bank-4-weak-topics]] [[LLM-Wiki/wiki/topics/exam-bank-rubric]] [[LLM-Wiki/wiki/topics/exam-s4-detector-signal]] [[LLM-Wiki/wiki/topics/exam-s3-pipeline]]
No overlap with drills R1–R15 or bank B1–B13. Questions = guesses ‹U›; geometry/resolutions are GIVEN inputs. Outputs real: `exam-kit/bank/solve_b5.py` 12/12 PASS (2026-12-19).

## Detector
### B14.1 (8 min, 10 pts) Position resolution: binary vs centroid
EN: 1 mm strip pitch. Position resolution with binary readout vs charge-sharing centroid?
TH: strip กว้าง 1 mm ความละเอียดตำแหน่งแบบ binary เทียบกับ centroid จากการแบ่งประจุ
Binary rms **0.288 mm** = pitch/√12 (0.289); centroid **0.204 mm** (sharing only near strip edges in this model; more sharing → better). Point: resolution follows from readout, not only pitch.
### B14.2 (10 min, 12 pts) Track angle resolution + multiple scattering
Planes 50 mm apart, σx 0.29 mm → geometric σθ = √2σx/d = **0.47°**; Highland for 50 MeV p in 300 µm Si (x/X0 = 0.0032, X0 Si 9.37 cm ‹G›) `ck.highland` → **0.39°**; total in quadrature **0.61°**. Low-energy particles are limited by scattering, not by strips.
### B14.3 (10 min, 12 pts) ΔE–E particle ID from physics (no ML)
Predicted ΔE(E) bands from `ck.bethe_si` for p and α; classify by nearest band in log ΔE. With 8 % ΔE and 2 % E resolution: misID **0.00 %** (p/α bands are far apart at the same total energy). Message: use physics bands first; ML only where bands overlap (e vs p at high E, ³He vs ⁴He, edge-clipped tracks).
### B14.4 (6 min, 6 pts) Live-time-corrected flux
`ck.flux_from_counts(1840, live 0.92, G 4.86, dE 25 MeV, 600 s)` → **0.0274 ± 0.0006 /(cm² sr s MeV)** (rel. 2.3 % = 1/√N). Always divide by live time.

## CCSDS
### B15.1 (8 min, 10 pts) Bit-packed HK words
`AB C1 23 45 6F` = three 12-bit ADC values + flags: `pk.unpack_bits(data,[12,12,12,1,1,2])` → 0xABC, 0x123, 0x456, 1, 1, 3; `pk.pack_bits` round-trips. MSB-first; state bit order.
### B15.2 (5 min, 6 pts) Endianness / sign / float traps
`FF38`: >H 65336, **>h −200**, <h 14591. `41BC0000`: **>f 23.5**, <f 6.8e-41 (nonsense = wrong endianness). CCSDS fields are big-endian ‹G›.
### B15.3 (10 min, 12 pts) Telecommands and verification
Build TC packets (type bit 1) `pk.build_packet(..., tm=False)`; match reports by seq: `pk.tc_status` → 1 DONE, 2 DONE, 3 REJECTED, 4 NO_ACK (timeout → alert/retry policy), 5 ACCEPTED_PENDING. PUS service 1 = request verification ‹G›.
### B15.4 (6 min, 6 pts) Service routing with quarantine
Route (service, subtype): ST[3,25] HK, ST[5,x] events, ST[1,x] verification ‹G›; unknown (17,2) → **quarantine** (keep + alert, never drop). `pk.route_by_service`.

## Streaming
### B16.1 (10 min, 12 pts) Reorder buffer with gap timeout
Arrivals 1,3,2,5,4,8,(3 s later) 9, 6 → `sk.ReorderBuffer(2 s)` emits **1,2,3,4,5, GAP 6–7, 8, 9, LATE 6**. Live view skips LATE; archive stores it and re-runs affected aggregates.
### B16.2 (6 min, 6 pts) Bounded-memory dedupe
`sk.DedupeCache(1000)` (LRU): 5600 keys with replays → 5100 accepted; recent replays rejected, very old replays (0–99) accepted again → DB unique key is the backstop.
### B16.3 (5 min, 6 pts) Reconnect backoff + staleness
`sk.backoff_schedule(0.5, 30)` full jitter (0.07 … 23.7 s); stale after 3× the expected period (1 Hz HK → 3 s): banner + grey last value.
### B16.4 (6 min, 8 pts) Rate from irregular arrivals
`sk.EwmaRate(tau 2 s)`: r ← r·e^(−Δt/τ) + 1/τ → 50.0/s before the step, 389.6/s 10 s after (true 400). τ trades noise √(λ/2τ) against response time.

<!-- file: wiki/topics/exam-qbank-short.md -->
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

<!-- file: wiki/topics/exam-th-en-terms.md -->
# TH ↔ EN technical terms (for Thai-language questions/answers) ‹G›
Links: [[LLM-Wiki/wiki/glossary]] [[LLM-Wiki/wiki/topics/exam-day-workflow]]
Rule: answer in Thai, keep the English term in brackets the first time.

## JD wording (job #286 Thai text) ‹V› [p-job286]
ระบบคลังข้อมูล = data warehouse · วิศวกรรมซอฟต์แวร์ = software engineering · การประมวลผลข้อมูลขนาดใหญ่ = big-data processing · การออกแบบส่วนต่อประสานผู้ใช้งาน = UI design · ส่วนแสดงผลข้อมูลเชิงกราฟิก = graphical data visualization · ซอฟต์แวร์ต้นแบบเชิงระบบ = system-level prototype software · แบบจำลอง 3 มิติ = 3D modelling · การสร้างแบบจำลองคณิตศาสตร์ผ่านสถาปัตยกรรมปัญญาประดิษฐ์ = mathematical modelling via AI architectures · ฐานข้อมูลแบบ SQL หรือ No-SQL

## Space / systems
ยานโคจร orbiter · ยานลงจอด lander · รถสำรวจ rover · ดาวเทียมถ่ายทอดสัญญาณ relay satellite · สถานีภาคพื้นดิน ground station · ส่วนอวกาศ / ส่วนภาคพื้นดิน space segment / ground segment · ข้อมูลสุขภาพยาน (housekeeping) HK telemetry · คำสั่งจากภาคพื้นดิน telecommand (TC) · ลิงก์ขาขึ้น/ขาลง uplink/downlink · แบนด์วิดท์ bandwidth · อัตราข้อมูล data rate · ความหน่วง latency · งบพลังงาน power budget · ทนรังสี radiation-hardened · บิตพลิกจากรังสี single-event upset (SEU) · การล็อกค้างจากรังสี single-event latch-up (SEL) · ความซ้ำซ้อน redundancy · โหมดปลอดภัย safe mode · วงโคจร orbit · คาบการโคจร orbital period · สภาพอวกาศ space weather · รังสีคอสมิก cosmic rays · อนุภาคพลังงานสูงจากดวงอาทิตย์ solar energetic particles (SEP) · พายุสุริยะ solar storm · การปลดปล่อยมวลโคโรนา coronal mass ejection (CME)

## Detector / signal
เครื่องวัดแถบซิลิกอนสองด้าน double-sided silicon strip detector (DSSD) · ซินทิลเลเตอร์ scintillator · แคลอริมิเตอร์ calorimeter · ตัวขยายสัญญาณ preamplifier · ตัวแปลงแอนะล็อกเป็นดิจิทัล ADC · สัญญาณพื้นฐาน/ฐานสัญญาณ baseline / pedestal · สัญญาณรบกวน noise · ค่าขีดแบ่ง threshold · การเกิดพร้อมกัน coincidence · การสอบเทียบ / แคลิเบรต calibration · ความละเอียดพลังงาน energy resolution · ความกว้างครึ่งความสูง FWHM · พีค peak · การฟิตเส้นโค้ง curve fitting · ฮิสโตแกรม histogram · สเปกตรัมพลังงาน energy spectrum · ฟลักซ์ flux · อัตรานับ count rate · การระบุชนิดอนุภาค particle identification (PID) · ทดสอบแบบฮาร์ดแวร์ในวงรอบ hardware-in-the-loop (HIL)

## Data / AI
การตรวจจับความผิดปกติ anomaly detection · ตรวจพบ-แยกแยะ-กู้คืนความผิดพลาด FDIR · อนุกรมเวลา time series · ข้อมูลฝึก/ตรวจสอบ/ทดสอบ train/validation/test · การรั่วไหลของข้อมูล data leakage · การเรียนรู้เกินพอดี overfitting · ความแม่นยำ (precision) / ความครบถ้วน (recall) · ค่าผิดบวก false positive · ค่าผิดลบ false negative · เมทริกซ์ความสับสน confusion matrix · การลดมิติ dimensionality reduction · ตัวเข้ารหัสอัตโนมัติ autoencoder · โครงข่ายประสาทเทียม neural network · แบบจำลองตัวแทน surrogate model · การอนุมานบนอุปกรณ์ edge inference · การบีบอัดโมเดล quantization · ไปป์ไลน์ข้อมูล data pipeline · การนำเข้าข้อมูล ingestion · แดชบอร์ด dashboard · การแจ้งเตือน alerting · ผู้ปฏิบัติการ operator · มนุษย์ร่วมตัดสินใจ human-in-the-loop

## Answer opener templates (TH)
- คำตอบโดยสรุป: … · ประเด็นสำคัญ: 1) … 2) … 3) … · แหล่งอ้างอิง: …
- ออกแบบเป็น 3 ชั้น: Edge (บนยาน) → Middleware (รับส่งและจัดเก็บข้อมูล) → Application (วิเคราะห์ แสดงผล แจ้งเตือน)
- สมมติฐาน: … (ข้อมูลจริงของภารกิจไม่ได้เปิดเผย)

<!-- file: wiki/entities/ce7-match.md -->
# CE-7 MATCH (Moon-Aiming Thai-Chinese Hodoscope)
Links: [[LLM-Wiki/wiki/entities/chang-e-7]] [[LLM-Wiki/wiki/entities/narit]] [[LLM-Wiki/wiki/entities/ce8-align]] [[LLM-Wiki/wiki/topics/match-papers]] [[LLM-Wiki/wiki/topics/ai-roles-in-match]]

## Identity
- Space-weather high-energy particle detector on Chang'e-7 **lunar orbiter** (not lander/surface) ‹V› [p-match,p-news250830] chk:2026-12-19
- Orbit ~200 km above lunar surface ‹V› [p-match] chk:2026-12-19
- Developed by NARIT + Mahidol University; design→test by Thai team ‹V› [p-pr260824] chk:2026-12-19
- Chinese partners: CNSA, CLEP, DSEL, NSSC(CAS), CIOMP, IMP, Jilin Univ ‹V› [p-news250830] chk:2026-12-19
- Joint work started early 2024 ‹V› [p-news250830] chk:2026-12-19
- "One of seven international instruments" on CE-7 orbiter (NARIT claim) ‹V› [p-match]; count differs elsewhere → [[LLM-Wiki/wiki/conflicts]] chk:2026-12-19
- CNSA count (Apr 2024): 6 international payloads from 6 countries + ILOA = 7 partners; Egypt+Bahrain share 1 imager; Thai payload on orbiter ‹S› [p-cd240426,w-ce7] chk:2026-12-19 → safe: "one of the international payloads; NARIT counts seven partners"
- First Thai payload to orbit another celestial body (once deployed) ‹V› [p-pr260824] chk:2026-12-19

## Specs
- Measures protons 25–100 MeV, alpha 60–400 MeV, electrons 1.0–120 MeV ‹V› [p-match] chk:2026-12-19
- Mass ~4,850 g ‹V› [p-match] chk:2026-12-19
- Size ~145×146×265 mm (W×L×H) ‹V› [p-match]; news page says 14.6×14.5×26.5 cm (W/L order swapped) chk:2026-12-19
- ~~7-layer silicon detector system~~ ‹X› wording on [p-match] is loose
- 7-layer stack = 4 DSSD silicon layers (L1, L2 top facing away from Moon; L6, L7 bottom facing Moon) + 3 BGO scintillator layers (L3 dE1 6 mm, L4 S1 10 mm, L5 dE2 6 mm); up–down symmetric ‹V› [p-asr2026-full,p-lsens-full] chk:2026-12-19
- No battery or time-degrading component; stays ready through delay ‹V› [p-pr260824] chk:2026-12-19
- Detector stack = DSSD (position/direction) + BGO scintillator stack (energy) ‹V› [p-asr2026 abstract via prior session] chk:2026-12-19
- DSSD: 8×8 strips, active 32×32 mm, 4 mm strip width, 16 ch per layer; ASIC = VATA160; DSSD ADC 14-bit, BGO ADC 12-bit; BGO 46×46 mm, 6/10/6 mm, 16 SiPM per layer; FPGA with TMR; 7 PCBs ‹V› [p-asr2026-full] chk:2026-12-19
- ~~DSSD thickness 600 µm and "ASIC 32 ch" ‹U› [n-foundation via s-spaceth]; not in either paper → do not quote~~
- DSSD 600 µm thick ‹V› [p-icrc-match-full]; "32 CH ASIC acquisition" block per DSSD PCB = 2 layers × 16 ch ‹V› [p-asr2026-full Fig 5] chk:2026-12-19 → [[LLM-Wiki/wiki/topics/match-deepdive]]
- ~~Data rate, bus interface, power draw: not public~~ ‹X›
- Interface to CE-7 orbiter: RS-422 (status/HK in Storage mode; BGO data) ‹V› [p-asr2026-full] chk:2026-12-19
- 6 modes: Storage (−40…+50 °C heater; used during Earth–Moon transfer), Standby (status 1/s), On-Orbit Calibration, Observation, Flux, Baseline ‹V› [p-asr2026-full] chk:2026-12-19
- Data rate, power draw, CN→TH data path: not public ‹U›

## Structure / build
- Phases: EM Oct 2024–Feb 2025 (electronics, power, comms, control, vibration, EMC) → QM Mar–Jul 2025 → FM ‹V› [p-news250830] chk:2026-12-19
- QM: 81 structural parts made in-house at NARIT High Precision Machining Lab; Mg alloy MB15; nickel + white coating ‹V› [p-news250830] chk:2026-12-19
- Mg alloy 40% lighter than Al; machining resolution up to 5 µm ‹V› [p-news250830] chk:2026-12-19
- Delivered 2025-08-29 at NSSC (CAS), Beijing ‹V› [p-news250830] chk:2026-12-19

## Thai team roles (software-relevant)
- Develop ASIC software to identify cosmic-ray direction ‹V› [p-news250830] chk:2026-12-19
- Develop data-processing software + analysis algorithms ‹V› [p-news250830] chk:2026-12-19
- Post-delivery: calibrate energy + direction vs standard radiation sources; improve direction-finding software ‹V› [p-news250830] chk:2026-12-19
- PM Dr. Peerapong Torteeka (NARIT); Senior Payload Scientist Prof. David Ruffolo (Mahidol); System Eng Sharif Manutuch; GNC Eng Tanayut Panyalert ‹V› [p-match] chk:2026-12-19
- RMUTT also on team (Dr. Chanoknan Bangliang, physicist) ‹V› [p-match] chk:2026-12-19

## Status
- Awaiting Chang'e-7 launch in 2027, date not announced ‹V› [p-pr260824] chk:2026-12-19 #vol

<!-- file: wiki/entities/ce8-align.md -->
# CE-8 ALIGN (Assessing Lunar Ion-Generated Neutrons)
Links: [[LLM-Wiki/wiki/entities/ce7-match]] [[LLM-Wiki/wiki/entities/chang-e-7]] [[LLM-Wiki/wiki/topics/match-papers]]

- NARIT's next project after MATCH ‹V› [p-pr260824] chk:2026-12-19
- Neutron detector on Chang'e-8 lander, selected 2025-04-24 (China Space Day, Shanghai) ‹U› [n-cnsa cites s-gt,s-nation250426]
- Global Times name "Lunar Neutron Analyzer" likely = ALIGN ‹U› [n-cnsa]
- Chang'e-8 launch ~2028–2029 (CNSA said ~2029 in Apr 2025) ‹U› [n-cnsa] #vol
- Design (PoS ICRC2025 1279): 3 modules; EJ-254 boron plastic (thermal n, SiPM) + CLYC (epithermal–fast, PMT, PSD) + BC-408 veto; GEANT4 sim ‹U› [n-cnsa cites s-pos-align]
- Paper future work includes data-processing algorithm development (AI/computing fit) ‹U› [n-cnsa]

## Verified from full paper PoS(ICRC2025)1279 (read 2026-12-19) ‹V› [p-align-pos]
- Sino-Thai cooperation payload selected for Chang'E-8 under ILRS programme; mounted on outside wall of CE-8 lander; lunar south polar region chk:2026-12-19
- 3 detector modules (directional); EJ-254 boron plastic (thermal, SiPM) + CLYC (epithermal–fast, PMT, n/γ PSD) + BC-408 veto; GEANT4 simulations chk:2026-12-19
- Future work explicitly includes "development of data processing algorithms" chk:2026-12-19
- Full detail + reactions + thresholds → [[LLM-Wiki/wiki/topics/exam-s5-physics]]; internal inconsistencies → conflicts c7, c8
- Earlier U lines on design (EJ-254/CLYC/BC-408, GEANT4) now confirmed V; Cd vs B4C still inconsistent inside paper

<!-- file: wiki/entities/chang-e-7.md -->
# Chang'e-7 (CE-7)
Links: [[LLM-Wiki/wiki/entities/ce7-match]] [[LLM-Wiki/wiki/entities/ce8-align]] [[LLM-Wiki/wiki/entities/narit]] [[LLM-Wiki/wiki/conflicts]]

- Part of China's ILRS initiative, managed by CNSA ‹V› [p-match] chk:2026-12-19
- Target: lunar south pole, landing at Shackleton crater area ‹V› [p-pr260824] chk:2026-12-19
- Elements: orbiter, lander, rover, hopper (mini flying probe) ‹S› [w-ce7] chk:2026-12-19
- Relay sat: listed as CE-7 element by NARIT news [p-news250830] and by the NARIT-authored ASR paper ("orbiter, lander, relay satellite, rover, flyby spacecraft") [p-asr2026-full]; Wikipedia lists none → framing differs, not an error (conflicts c2)
- Launch vehicle Long March 5 Y14 ‹V› [p-pr260824] chk:2026-12-19
- ~~Launch late-2026 / Oct 2026~~ superseded ‹X› [p-news250830]
- Planned launch 2026-08-24 delayed by Typhoon Narra; lighting requirement for Shackleton no longer met in 2026 windows → postponed to 2027 ‹V› [p-pr260824] chk:2026-12-19 #vol
- Exact 2027 launch date: not announced as of 2026-12-19 ‹U› #vol
- Relay via Queqiao-2, launched separately 20 Mar 2024 on Long March 8 from Wenchang ‹S› [s-queqiao2] chk:2026-12-19
- International payloads: 6 (3 orbiter, 3 lander) from Egypt+Bahrain, Italy, Russia, Switzerland, Thailand + ILOA ‹S› [p-cd240426] chk:2026-12-19

<!-- file: wiki/entities/narit.md -->
# NARIT (National Astronomical Research Institute of Thailand, Public Organization)
Links: [[LLM-Wiki/wiki/entities/ce7-match]] [[LLM-Wiki/wiki/entities/ce8-align]] [[LLM-Wiki/wiki/topics/narit-interview-2026-12-21]] [[LLM-Wiki/wiki/topics/job-ace-286]]

- HQ: 260 Moo 4, Don Kaew, Mae Rim, Chiang Mai 50180 ‹V› [p-pr260824 footer] chk:2026-12-19
- Executive Director (2026): Dr. Wiphu Rujopakarn ‹V› [p-pr260824] chk:2026-12-19 #vol
- Has High Precision Machining Laboratory (built MATCH QM parts) ‹V› [p-news250830] chk:2026-12-19
- Running a Deep Space Exploration Engineering Centre of Excellence project; hiring AI & Computing Engineer for it ‹V› [p-job286] chk:2026-12-19
- Building "Thailand's deep space engineering laboratory" (Torteeka quote) ‹V› [p-pr260824] chk:2026-12-19

## CNSA cooperation timeline
- 2023-04: NARIT + Mahidol proposed MATCH for CE-7, selected ‹U› [n-cnsa cites narit.or.th/en/collaboration/ilrs]
- 2023-09-25: MoU NARIT–DSEL (under CNSA), Beijing; signed by Dr. Saran Poshyachinda (then NARIT director) + Prof. Guan Feng (DSEL); fields incl. space weather, data science, advanced engineering ‹U› [s-narit231005 via n-cnsa]
- 2024-04-05: MHESI–CNSA 2 MoUs (peaceful space use + ILRS), CNSA HQ Beijing ‹S› [s-cd240405,s-bp via n-cnsa]
- 2025-02-04: Thai cabinet approved MHESI–CNSA cooperation for MATCH ‹S› [s-nation250205 via n-cnsa]
- 2025-08-29: MATCH delivered ‹V› [p-news250830]
- 2026-08-24: launch slip announced ‹V› [p-pr260824]

<!-- file: wiki/topics/match-papers.md -->
# Papers on Thai lunar payloads
Links: [[LLM-Wiki/wiki/topics/exam-s4-detector-signal]] [[LLM-Wiki/wiki/topics/exam-s3-pipeline]] [[LLM-Wiki/wiki/entities/ce7-match]] [[LLM-Wiki/wiki/entities/ce8-align]] [[LLM-Wiki/wiki/topics/ai-roles-in-match]]

## P1 Ground software architecture for a lunar particle detector (DSSD) — MOST RELEVANT
- Adv. Space Res. 77(8) 8492–8509, 2026; DOI 10.1016/j.asr.2025.09.089; PII S0273117725011056; OA CC BY-NC-ND ‹V› [p-asr2026] chk:2026-12-19
- Lead authors Thanayuth Panyalert, Shariff Manuthasna, Peerapong Torteeka (NARIT) + CIOMP/Jilin/IMP/NSSC/Mahidol/KMITL, 30 authors; online 2025-10-02 (issue 15 Apr 2026) ‹V› [p-asr2026-full] chk:2026-12-19
- Scope: scalable ground SW architecture for event detection, signal processing, data calibration, optimised for constrained onboard resources; DSSD (position) + BGO stack (energy); HIL test with alpha-emitting sources under mission-equivalent conditions; expected first continuous MeV-range (published wording; Mahidol highlight says 100-MeV, see conflicts c9) cosmic electron measurements from lunar orbit ‹V› [p-mahidol-asr] chk:2026-12-19
- 30 authors incl. Panyalert, Manuthasna, Torteeka* (corresponding), Ruffolo, S. Zhang, Rujopakarn ‹V› [p-mahidol-asr] chk:2026-12-19
- Full text read 2026-12-19 from owner Drive → all details in [[LLM-Wiki/wiki/topics/exam-s10-match-ground-sw-paper]] ‹V› [p-asr2026-full]

## P2 Signal calibration + energy resolution of DSSD (IEEE Sensors Letters 9(7) Jul 2025, art. 7003404)
- DOI 10.1109/LSENS.2025.3580433 ‹V› [p-mahidol-lsens] chk:2026-12-19
- Method: vacuum test Am-241 + Pu-239 alpha → baseline correction → histogram → fit 4 peak models (Gaussian, Gauss+exp tail, EMG, Hyper-EMG) by NLLS → AIC selection ‹V› [p-mahidol-lsens] chk:2026-12-19
- Result (Am-241 only): Hyper-EMG best, 22/32 AIC wins, energy resolution 3.09% ± 0.45%, mean reduced χ² 1.64 ± 4.44 (SD > mean: do not quote χ² alone); Pu-239: best model varies by layer; Gaussian χ²/DoF up to 10.5 ‹V› [p-lsens-full] chk:2026-12-19
- Same 30 authors as P1; tested DSSD electrical model, layers L1/L2/L6/L7; CC BY 4.0 ‹V› [p-lsens-full] chk:2026-12-19

## P3 Design, assessment, calibration of MATCH (ICRC 2025 talk, 2025-07-15)
- GEANT4 for geometric acceptance + angular resolution; calibration with standard sources in space-sim chamber; albedo ions to ~100 MeV/n, electrons to ~120 MeV/n ‹U› [s-icrc-match via n-cnsa]

- FULL TEXT found 2026-12-19: PoS(ICRC2025)1357 https://pos.sissa.it/501/1357/pdf ‹V› [p-icrc-match-full] → facts in [[LLM-Wiki/wiki/topics/match-deepdive]]

## P4 ALIGN design + simulation, PoS(ICRC2025)1279
- Full text read 2026-12-19 ‹V› [p-align-pos]; see [[LLM-Wiki/wiki/entities/ce8-align]] and [[LLM-Wiki/wiki/topics/exam-s5-physics]]. Internal inconsistency: shield Cd vs B4C; EJ-254 8–10 vs 12 mm → conflicts c7, c8

<!-- file: wiki/topics/ai-roles-in-match.md -->
# Where AI/computing fits in MATCH-type payloads
Links: [[LLM-Wiki/wiki/entities/ce7-match]] [[LLM-Wiki/wiki/topics/match-papers]] [[LLM-Wiki/wiki/topics/job-ace-286]]

Confirmed scope (NARIT): ASIC direction-finding SW, data-processing SW + algorithms, energy/direction calibration ‹V› [p-news250830] chk:2026-12-19

Below = design hypotheses, NOT NARIT-announced scope ‹U› [n-foundation]
| layer | task | data |
|---|---|---|
| onboard FPGA | tiny model: real event vs noise, particle ID → cut downlink | ΔE per layer, pulse shape |
| ground PID | classifier on ΔE–E + direction → solar/GCR/Jovian/albedo | events + GEANT4 sim as train set |
| ground calib | automate peak fit (Gaussian→Hyper-EMG), gain drift vs temp/time | calibration spectra |
| ground HK/FDIR | anomaly detection on temp, voltage, count rate | HK time series |
| space weather | near-real-time SEP onset, Forbush decrease alert | count rate, spectra |
| pipeline | packet ingest → DB → dashboard → alert, data levels | all |
| cross-mission | fuse MATCH (orbit) + ALIGN (surface) | both |

Domain basics ‹G›: PID via ΔE–E bands; direction from hit positions across DSSD layers; Moon one-way light time ~1.28 s; FSPL(dB)=20log10(d km)+20log10(f GHz)+92.45; DSN X-band up ~7.2 / down ~8.4 GHz.

Owner pitch draft ‹U›: "AI helps MATCH at 3 levels: onboard data reduction to fit the link, ground calibration + particle ID automation, telemetry anomaly watch like my AI BMS."

<!-- file: wiki/topics/job-ace-286.md -->
# Job #NARIT-20261104/286 — Research Project Engineer (AI and Computing Engineer)
Links: [[LLM-Wiki/wiki/topics/narit-interview-2026-12-21]] [[LLM-Wiki/wiki/entities/narit]]

## Posting facts
- Project employee, 1 position, bachelor's+ (data science, CE, IT, AI eng, related) ‹V› [p-job286] chk:2026-12-19
- Closed 2026-11-30 16:30 (extension notice 2026-11-14) ‹V› [p-job286] chk:2026-12-19
- Age ≤35; Thai male needs military status cleared ‹V› [p-job286] chk:2026-12-19
- Req 3: experience in data warehouse dev, software eng, big-data processing, UI design, graphical data visualization ‹V› [p-job286] chk:2026-12-19
- Req 4: systems-level prototype software logic; 3D modeling; web-based UX/UI; C# or related; SQL or NoSQL DB dev/admin; math modeling via AI architectures ‹V› [p-job286] chk:2026-12-19
- Plus: Chinese language, demonstrable R&D output ‹V› [p-job286] chk:2026-12-19
- Must travel abroad esp. PRC + provinces; car driving licence ‹V› [p-job286] chk:2026-12-19
- Duties: model sci instruments + small spacecraft under deep-space eng reqs; software/big data/UX/UI/viz R&D; AI + math models; integrate with subsystem engineers; procure/spec/prototype; plan+manage project; outreach; supervise interns ‹V› [p-job286] chk:2026-12-19
- NARIT context line: computer + AI systems for the Deep Space Exploration Eng CoE: telescope/satellite data analysis, prototype software tools, research support ‹V› [p-job286] chk:2026-12-19

- Page states no work location, no salary; sibling CoE posts #287 Aerospace, #288 GNC same batch ‹V› [p-job286,p-job287,p-job288] chk:2026-12-19

## Owner fit map (owner's own mapping, not a NARIT statement)
- data warehouse/SQL ↔ SCADA→MSSQL; graphical viz ↔ Power BI, HTML/JS dashboards; web UX/UI ↔ GitHub dashboards; AI ↔ LSTM/Transformer on battery data ‹U› [owner via n-narit]
- Gaps to prep: C#, NoSQL; particle detector basics ‹U› [owner via n-narit]

<!-- file: wiki/glossary.md -->
# Glossary
Links: [[LLM-Wiki/wiki/entities/ce7-match]] [[LLM-Wiki/wiki/entities/narit]]

## Orgs ‹V› [p-news250830] unless noted
- CNSA China National Space Administration · CLEP China Lunar Exploration Project · DSEL Deep Space Exploration Laboratory · CAS Chinese Academy of Sciences · NSSC National Space Science Center (CAS) · CIOMP Changchun Inst. of Optics, Fine Mechanics & Physics · IMP Institute of Modern Physics · ILRS International Lunar Research Station · MHESI (อว.) Thai Ministry of Higher Education, Science, Research and Innovation ‹G› · RMUTT Rajamangala Univ. of Tech. Thanyaburi ‹G›

## Space/detector ‹G›
- DSSD double-sided silicon strip detector · BGO bismuth germanate scintillator · SiPM silicon photomultiplier · ASIC application-specific IC · FPGA · ADC
- TT&C telemetry, tracking & command · HK housekeeping (health data, separate from science) · FDIR fault detection, isolation & recovery · OBC/C&DH on-board computer / command & data handling · ADCS attitude determination & control · EPS electrical power system · PCDU power conditioning & distribution unit
- GCR galactic cosmic rays · SEP solar energetic particles · albedo ions = ions reflected/produced at lunar surface · Forbush decrease = GCR drop after CME
- HIL hardware-in-the-loop · GEANT4 particle-through-matter simulation toolkit · EM/QM/FM electrical/qualification/flight model · EMG exponentially modified Gaussian · AIC Akaike information criterion · PSD pulse-shape discrimination

## ML eval ‹G› [n-define]
- precision TP/(TP+FP) · recall TP/(TP+FN) · FPR FP/(FP+TN) · F1 2PR/(P+R) · balanced acc (recall+spec)/2 · PR-AUC preferred for rare anomalies · use time-based split for telemetry; avoid leakage (fit scaler on train only)
- Worked example: 1000 windows, 10 anomalies, TP8 FN2 FP8 → acc 99%, P 50%, R 80%, F1≈61.5%; all-normal model also 99% acc, R 0%

## Added 2026-12-19 (exam kit) ‹G› unless noted
- APID application process identifier (11 bits, CCSDS) ‹S› [p-fprime-spp] · PUS Packet Utilisation Standard (ECSS-E-ST-70-41C); ST[12] on-board parameter monitoring ‹S› [p-pus-esa] · ICD interface control document · TM/TC telemetry/telecommand · OOL out-of-limit · SEU single-event upset · TMR triple modular redundancy · ECC error-correcting code · CRC cyclic redundancy check
- L0/L1/L2 data processing levels (NASA EOSDIS) · FITS astronomy file format · HDF5 · Parquet columnar file
- MAD median absolute deviation · CUSUM cumulative sum chart · EWMA exponentially weighted moving average · PCA · IForest isolation forest · AE autoencoder · TCN temporal convolutional network · PINN physics-informed neural network · SHAP feature attribution
- FWHM full width at half max (=2.3548σ) · MIP minimum ionising particle · Landau distribution · Bethe–Bloch dE/dx · common-mode noise · zero suppression · hodoscope = detector that tracks particle paths
- CLYC Cs2LiYCl6:Ce scintillator · EJ-254 boron-loaded plastic · BC-408 plastic scintillator (veto) · RHU radioisotope heater unit · thermal/epithermal/fast neutrons 0.01–0.4 eV / 0.4–100 eV / 200 keV–10 MeV ‹V› [p-align-pos]
- FSPL free-space path loss · C/N0 carrier-to-noise density · Eb/N0 · EIRP · G/T

<!-- file: wiki/conflicts.md -->
# Open conflicts
Links: [[LLM-Wiki/wiki/entities/chang-e-7]] [[LLM-Wiki/wiki/entities/ce7-match]]

| id | claim A | claim B | resolution | status |
|---|---|---|---|---|
| c1 | CE-7 launch late-2026 / Oct 2026 [p-news250830] | postponed to 2027 [p-pr260824] | use B (newer, official) | resolved |
| c2 | "ILRS consists of orbiter, lander, rover, hopper, relay sat" [p-news250830] | those are CE-7 mission elements; relay = Queqiao-2 launched separately [s-wiki-ce7] | NARIT wording conflates ILRS with CE-7. NEW 2026-12-19: MATCH ASR paper (NARIT authors, 2025) lists CE-7 = orbiter, lander, relay satellite, rover, flyby spacecraft [p-asr2026-full] → relay sat as CE-7 element has a peer-reviewed NARIT source; Queqiao-2 relay launched separately 2024 [s-wiki-ce7, not reopened]. Safe wording: "CE-7 orbiter, lander, rover, hopper, supported by the Queqiao-2 relay" | open (sources differ in framing) |
| c3 | 7 international instruments [p-match,p-news250830] | 6 payloads from 6 countries + ILOA (=7 partners) [p-cd240426,w-ce7] | "seven" = partners, "six" = payloads. Say "one of the international payloads; NARIT counts seven partners" | resolved 2026-12-19 |
| c4 | MATCH on lunar surface [s-bp] | on orbiter [p-match] | use orbiter | resolved |
| c5 | MATCH dims 145×146×265 mm [p-match] | 14.6×14.5×26.5 cm [p-news250830] | W/L order only; same size | resolved |
| c6 | Notion (Define/root) lists relay sat as CE-7 component [n-narit] | see c2 | fix Notion when owner agrees | open |
| c7 | ALIGN EJ-254 thickness 12 mm (Table 1) / 10 mm (Fig 4) | optimum 8–10 mm (text) [p-align-pos] | quote range 8–12 mm, say design not final | open (inside one source) |
| c8 | ALIGN side/back shield B4C 10 mm (Table 1) | 1 mm Cd on all sides except front (text) [p-align-pos] | say B4C/Cd shielding under optimisation (paper future work) | open (inside one source) |
| c9 | "first continuous 100-MeV-range cosmic electron measurements" [p-mahidol-asr] | published abstract: "first continuous MeV-range" [p-asr2026-full] | use published: "MeV-range" | resolved 2026-12-19 |
| c10 | IM-1 switched to NASA NDL lidar via patch and landed [s-tc-im1] | NTRS 2025: patch attempt unsuccessful, landed with IMU + optical nav only, no NDL data [p-ntrs-im1ndl] | use B; IM-1 = example of fragile pre-launch checks, not of a successful sensor swap | resolved 2026-12-19 |
| c11 | ASR Table 4 resolution "2.7–3.7 %" (Notion/agent pages) | layer means 2.71–3.74 %; strip range 2.35–4.30 %; paper text 2.5–4.3 % [p-asr2026-full] | say "about 2.5–4.3 %, layer means 2.7–3.7 %" | resolved 2026-12-19 |
| c12 | CV header "Thai Industry 4.0 Recognition Award 2025" | CV body "Thai Industry 4.0 Award - Winner: Supported full-factory digital transformation" [cv] | owner must state own role; award likely to the factory, owner supported | open (owner) |
| c13 | ASR Fig. 10 caption: ch 1–8 = Z, 9–16 = X | ASR Sec. 4.2: ch 1–8 = X, 9–16 = Z [p-asr2026-full] | inside one source. 2026-12-19 kit-deepdive: Table 3 raw−filtered matches Table 2 baselines (0.49 ADC) only with ch9–16 = Z → Sec 4.2/Table 2 correct, Fig 10 caption wrong | resolved 2026-12-19 |
| c14 | S1 BGO read by 12 photodiodes (ASR 2.2) | each BGO layer 16 SiPMs on 4 faces → 4 ch (ASR 3.1) [p-asr2026-full] | quote "SiPMs summed to 4 channels per layer"; don't quote count for S1 | open (in paper) |
| c15 | DSSD active area 32×32 mm, 8 strips × 4 mm (ASR) | PSD 4 cm × 4 cm × 600 µm (ICRC) [p-icrc-match-full] | likely wafer vs active area; say "32 mm active, 600 µm thick" | open |
| c16 | Hyper-EMG τ initialised 0.5–1.5 µs (ASR 4.3) | fit is on ADC pulse-height histogram (τ in ADC units) | unit slip likely; don't quote τ units | open (in paper) |
| c17 | drills R11.2: GCR ~4 /cm²/s/sr → 7.5 ev/s quiet | usual figure ~4 /cm²/s omnidirectional at 1 AU solar min ≈ 0.3 /cm²/s/sr → ~0.6 ev/s for G 1.87 cm² sr; ICRC identified rates e 0.03 / p 0.003 / α 0.001 cps [p-icrc-match-full] | say "order 1 trigger/s quiet"; 7,500 ev/s SEP = stress-test value only ‹G› | open (audit 2026-12-19) |
