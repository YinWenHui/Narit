---
type: topic
tags: [narit, exam, workflow, prompts]
sources: [p-hr, n-aiwork, n-examtoc]
updated: 2026-12-19
---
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
