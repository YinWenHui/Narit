# NARIT blueprint library: question in → blueprint out
Built 19 Dec 2026 for the written test (Mon 21 Dec, 09:30–11:00). Everything here was run and tested in a cloud container on 19 Dec; results are listed per blueprint. Data is synthetic and MATCH-like; every number not taken from a paper is ASSUMED.
Complements (does not repeat) the exam kit: `exam-kit/EXAM-PACK.md` (theory sheets S1–S12, mocks) and `exam-kit/code/` (tmkit, pipeline_kit, gnc_kit, astro_kit, ml_kit, TmKit.cs).

## 60-second routing
1. `python bp.py "<paste question>"` → ranked blueprints + demo command + a ready prompt for Claude. (Or use the table below by eye.)
2. Open the blueprint README → copy its **answer skeleton** → fill it for the question.
3. Run the **one command** → paste real output/plots into the answer.
4. Full-stack question? Answer in order **B1 diagram → B2 schema → B3 API → B4 UI → B5 AI → risks**.

| the question mentions… | blueprint | one command | tested |
|---|---|---|---|
| design, architecture, ground segment, pipeline, data flow, scalability, ออกแบบ/สถาปัตยกรรม | **B1** `bp1_architecture/` | `python bp1_architecture/arch.py payload --rate 1000 --downlink-kbps 50` | 3/3 + 9/9 diagrams |
| database, schema, SQL, index, time-series, NoSQL, ฐานข้อมูล | **B2** `bp2_database/` | `python bp2_database/db.py` (`--pg URL`) | 16/16 SQLite + PG16 |
| API, REST, back end, FastAPI/Flask, ingest packets, server | **B3** `bp3_backend/` | `cd bp3_backend && SEED=1 uvicorn app:app --port 8000` | 10/10 |
| dashboard, web page, HTML/JS, display, HMI, แดชบอร์ด | **B4** `bp4_frontend/` | open `bp4_frontend/dashboard.html` → Load sample data | 9/9 browser |
| anomaly, FDIR, health monitoring, LSTM, isolation forest, onboard ML, ความผิดปกติ | **B5** `bp5_ai_anomaly/` | `python bp5_ai_anomaly/ai_anomaly.py` | 10/10 |
| write a program/function, algorithm, complexity, C#, LINQ, bits, checksum, เขียนโปรแกรม | **B6** `bp6_coding/` | `pytest -q bp6_coding/python` · `dotnet run` in `bp6_coding/csharp` | Py 18/18, C# 20/20 |
| plot given values, calibration, spectra, packets hex, quaternion, orbit, light curve | exam-kit (not here) | see EXAM-PACK router | — |

Full-stack demo in one command: `bash demo_fullstack.sh` → API seeded with 24 h of HK, AI/FDIR alerts pushed in, dashboard at http://localhost:8000.
Not a blueprint question (calibration, calc, plot, orbit, astro, MATCH facts, essay)? `bp.py` now hands over to the exam-kit router and prints the EXAM-PACK sheet + command (all 33 mock questions route sensibly).

Whole library: `bash run_all.sh` (all PASS on 19 Dec; optional parts skip cleanly if node/dotnet/torch are missing).

## Exam-morning flow with Claude (paste)
> I have an exam question. Use the NARIT blueprint library INDEX.md routing. Pick the blueprint(s), then write a near-final answer: restate + ASSUMED numbers; the blueprint's answer skeleton filled for this question; a Mermaid diagram if it is a design question; runnable code adapted from the blueprint with a tiny test and its output; 3 risks; 2-line summary. Mark guesses ‹U›. Keep it under 1 page unless the question asks for more. Question: …

Add-ons: "in Thai with English technical terms" · "C# instead of Python" · "shorter: 5 bullets" · "add the SQL" · "add the API endpoint" · "add the dashboard piece".

## Worked answers (built from the blueprints, real numbers)
- `answers/W1_health_monitoring_design.md` — AI-assisted health monitoring for MATCH (15 pts)
- `answers/W2_data_warehouse.md` — data warehouse L0–L3 + dashboards (16 pts)
- `answers/W3_6month_prototype_plan_TH.md` — แผนพัฒนาต้นแบบ 6 เดือน (Thai, Gantt)

## What each blueprint gives you
- **B1** generator for a full design answer (requirements, E/M/A Mermaid, layer table, computed sizing with downlink fit, FMEA, checklist, summary) for 4 profiles: payload (MATCH-like), observatory, ML platform, IoT/factory. Templates: generic flowchart + packet-to-alert sequence diagram.
- **B2** narrow HK + events + versioned calib + packet log + alerts + rollup; same 17 queries on SQLite and PostgreSQL (latest, hourly, OOL episodes by gaps-and-islands, data gaps, rolling z, stuck, pivot, SEP onset, histogram, hot strips, calib-at-time, packet quality, correlation, downsample upsert, alerts). Dialect cheats incl. SQL Server.
- **B3** FastAPI service: JSON/CSV/hex-packet ingest (CRC, seq gaps), time-range queries, stats, on-the-fly anomalies, alerts + ack, SSE stream, serves B4. Flask minimal variant.
- **B4** one HTML file, no internet: paste/load CSV or connect to B3; canvas charts with limits + flags; tiles; stats; alerts; export flags.
- **B5** 8 detectors + fusion + FDIR state machine on one synthetic day with 6 anomaly types; scoreboard shows which method catches what (no single method catches all 6, fusion does with 0 false alarms); Telemanom-style LSTM with Hundman dynamic threshold; int16 onboard AR; literature with status tags.
- **B6** 19 classic coding tasks with complexity notes, Python + C#.

## Honest limits
- Synthetic data, one seed: delays/false-alarm numbers show method behaviour, not MATCH performance.
- MATCH packet format, rates, downlink and onboard AI are not public ‹U›: always say "assume".
- B3 is a demo (single process, SQLite); production notes are in its README.
