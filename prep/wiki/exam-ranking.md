---
type: topic
tags: [narit, exam, ranking]
sources: [p-job286, p-hr, p-mahidol-asr, p-mahidol-lsens, p-align-pos, n-am, n-examtoc]
updated: 2026-12-19
---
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
