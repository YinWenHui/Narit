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

---
<!-- file: bp1_architecture/README.md -->
# B1 Architecture blueprint: Edge → Middleware → Application
Status: tested 2026-12-19. `arch.py` generates a full design answer for 4 profiles; all Mermaid diagrams in the library render (mermaid-cli, `tools/check_mermaid.py`, 7/7).
Example outputs: `example_payload.md` (+ `.png`), `example_observatory.md`, `example_ml.md`, `example_iot.md`.
MATCH-specific facts for the diagram (modes, 4-layer SW, VATA160 etc.) are in EXAM-PACK S10 and S3 (not repeated).

## Use when the question says
design a system / architecture / ground segment / pipeline / platform · data flow · how would you build … · scalability · reliability · propose a solution

## One command
```bash
python arch.py --list
python arch.py payload --rate 2000 --event-bytes 16 --downlink-kbps 100 --pass-h 6 --title "ALIGN neutron detector data system"
python arch.py payload --out answer.md        # then edit + paste
```
Every number not passed on the command line is printed as **ASSUMED**. Sizing (kbit/s, GB/day, archive TB, downlink fit) is computed.

## Answer template (15-point design question, ~12 min)
1. **Restate + assumptions** (1 min): users, scale, what "done" means; list ASSUMED numbers.
2. **Diagram** (3 min): Mermaid flowchart with three subgraphs: Edge, Middleware, Application. Arrows labelled with data (packets, L0, L1, alerts).
3. **Layer table** (3 min): components + key decision per layer.
4. **Sizing** (1 min): rate × size → per day → per year; compare to link/storage.
5. **Failure modes** (2 min): 4–6 rows, detection + mitigation.
6. **Scaling, security, validation** (1 min each line).
7. **Summary + next step** (1 min): MVP first, then AI, then automation.

## Generic Mermaid template (copy, rename nodes)
```mermaid
flowchart LR
  subgraph Edge
    S[Sensors / instrument] --> P[Edge processing: filter, compress, limits] --> T[Packetiser + buffer]
  end
  subgraph Middleware
    I[Ingest: CRC, gaps, dedupe] --> R[(Raw archive, immutable)] --> C[Decode + calibrate v#] --> DB[(Time-series DB)]
    I --> Q[[Message bus]]
  end
  subgraph Application
    DB --> API[REST API] --> UI[Dashboard]
    Q --> AI[AI anomaly + FDIR] --> AL[Alerts / ops]
    DB --> SCI[Science products L2/L3] --> USR[Users / archive]
  end
  T -->|downlink / network| I
  AL -.commands / new thresholds.-> P
```

## Design checklist (tick in the answer)
- **Requirements**: functional (ingest, store, query, alert, export) + non-functional (latency, throughput, availability, retention).
- **Data flow**: source → transport → validate → raw archive → levels → serve; owner per step.
- **Interfaces**: ICD/APIDs, OpenAPI, file formats, UTC time.
- **Failure modes**: each with detection, mitigation, test.
- **Scaling**: stateless services + queue, time partitioning, rollups, replay from raw.
- **Security**: roles, TLS, signed commands, network zones, audit, backups 3-2-1.
- **Validation**: synthetic + replay + HIL, regression tests, acceptance metrics.
- **Operations**: monitor the pipeline itself, runbooks, alarm budget.

## Sequence template (for "how does a packet become an alert?")
```mermaid
sequenceDiagram
  participant P as Payload
  participant G as Ground ingest
  participant D as DB
  participant A as AI/FDIR
  participant O as Operator
  P->>G: CCSDS packet (APID, seq, CRC)
  G->>G: CRC ok? seq gap? duplicate?
  G->>D: store L0 + L1 (idempotent)
  D->>A: new samples
  A->>A: detect → confirm N-of-M → isolate
  A->>O: alert + suggested action
  O->>A: acknowledge / label (feedback for retraining)
```

---
<!-- file: bp2_database/README.md -->
# B2 Database blueprint: telemetry + detector events (SQLite / PostgreSQL)
Status: tested 2026-12-19 on SQLite 3.53 and PostgreSQL 16 (16/16 pytest pass). Data = synthetic, MATCH-like, ASSUMED numbers.

## Use when the question says
design a database / schema / tables · store telemetry · SQL query for … · time-series DB · index · hourly stats · find out-of-limit periods · count rate · histogram · NoSQL vs SQL

## One command
```bash
python db.py                 # SQLite: build, load 51,840 HK samples + 20,000 events, run 17 queries
python db.py --pg postgresql://postgres@localhost/postgres
python db.py --print         # writes queries_sqlite.sql / queries_postgres.sql to paste into the answer
pytest -q test_db.py
```

## Answer skeleton (copy, then adapt)
1. **Requirements**: HK = N channels × rate (e.g. 6 ch @ 0.1 Hz here); science = event list (t, layer, strip, ADC, energy); queries = latest, trends, OOL, rate, spectra; retention.
2. **Model**: narrow HK table `hk_sample(channel_id, t, value, q_flag)` + `channel` limits table; `event` table; `calib` versioned (valid_from); `packet_log`; `alert`; `hk_5min` rollup.
3. **Indexes**: PK (channel_id, t) = idempotent ingest + per-channel range scan; BRIN on t (PG, append-only); `event(t)`, `event(strip_x, strip_y)`.
4. **Scaling**: partition by time (month) or TimescaleDB hypertable; rollups + retention (raw 30 d, 5-min forever, ASSUMED policy); events to Parquet for reprocessing.
5. **Queries**: pick from the table below.
6. **Risks**: clock/time correlation errors, duplicate packets (handled by PK), calibration changes (versioned), float precision (`REAL` vs `DOUBLE`).

```mermaid
erDiagram
  channel ||--o{ hk_sample : has
  channel ||--o{ alert : raises
  calib ||--o{ event : calibrates
  channel { int id PK  text name  text unit  real lo  real hi }
  hk_sample { int channel_id FK  timestamptz t  real value  int q_flag }
  event { bigint id PK  timestamptz t  int layer  int strip_x  int strip_y  int adc  real energy_mev  int calib_version FK }
  calib { int version PK  real gain  real offset  timestamptz valid_from }
  packet_log { int apid  int seq  timestamptz t_recv  bool crc_ok  int gap_before }
  alert { bigint id PK  timestamptz t  int channel_id FK  real value  text rule  text severity  text ack_by }
```

## Query bank (results on synthetic data, same on both engines)
| id | question | technique | result on synthetic data |
|---|---|---|---|
| Q01 | latest value per channel | ROW_NUMBER() PARTITION BY | 6 rows |
| Q02 | hourly min/avg/max | time bucket + GROUP BY | 144 rows |
| Q03 | out-of-limit samples | JOIN limits | 31 rows (bus dip) |
| Q04 | OOL episodes start/end/length | gaps-and-islands (two ROW_NUMBERs) | 1 episode, bus_V, 31 samples |
| Q05 | data gaps | LAG | 1 gap, 60 s |
| Q06 | rolling 1 h mean | AVG() OVER ROWS 359 PRECEDING | — |
| Q07 | spikes/dips | rolling z vs trailing 30 samples | spike z=44 found + some bus_V eclipse steps (false alarms) |
| Q08 | stuck sensor | LAG equality + islands | hv_bias_V, 202 samples |
| Q09 | narrow → wide pivot | MAX(CASE …) | — |
| Q10 | SEP onset in event rate | per-minute count vs 3× baseline, ≥3 min | onset 17:13 UTC (injected at 17:13:20) |
| Q11 | energy histogram | FLOOR(E/0.5) | — |
| Q12 | hot strips | GROUP BY strip_x, strip_y | — |
| Q13 | apply calib valid at time t | correlated subquery on valid_from | — |
| Q14 | packet quality per APID | SUM(CASE) | 48 packets, 1 CRC bad, 2 lost |
| Q15 | hourly correlation r | Pearson from AVGs | — |
| Q16 | downsample job | INSERT … SELECT … ON CONFLICT DO UPDATE | 1,728 rows |
| Q17 | unacknowledged alerts | GROUP BY severity | bus_V critical 31 |

Note for the answer: limit checks (Q03/Q04) **miss the slow drift and the correlated fault** in this data; that is the argument for B5 (AI anomaly detection).

## Dialect cheats
| | SQLite | PostgreSQL | SQL Server |
|---|---|---|---|
| hour bucket | `(t/3600)*3600` (unix int) | `date_trunc('hour', t)` | `DATEADD(hour, DATEDIFF(hour,0,t),0)` / `DATETRUNC` (2022) |
| time diff s | `t2 - t1` | `extract(epoch from t2 - t1)` | `DATEDIFF(second, t1, t2)` |
| upsert | `ON CONFLICT DO UPDATE` | same | `MERGE` |
| stddev | `sqrt(avg(x*x)-avg(x)^2)` | `stddev_samp(x)` | `STDEV(x)` |
| time-series ext | — | TimescaleDB `time_bucket()` | — |
SQL vs NoSQL arguments and Mongo examples: see EXAM-PACK S6 (not repeated here).

---
<!-- file: bp3_backend/README.md -->
# B3 Back end blueprint: telemetry ingest + query API (FastAPI, Flask alt)
Status: tested 2026-12-19, 12/12 pytest pass (FastAPI 11 + Flask 1), plus a live uvicorn run driven by the B4 dashboard.

## Use when the question says
build an API / back end / REST service · ingest packets or telemetry · serve data to a dashboard · microservice · FastAPI / Flask

## One command
```bash
pip install fastapi uvicorn httpx numpy        # flask optional
cd bp3_backend && SEED=1 uvicorn app:app --port 8000     # open http://localhost:8000 (dashboard) and /docs (Swagger)
pytest -q test_app.py test_flask.py
```

## Endpoints (app.py)
| method | path | does |
|---|---|---|
| GET | /health | liveness + counts |
| GET | /channels | channel list + limits |
| POST | /ingest/samples | JSON list `{t, channel, value}`, pydantic-validated (422 on bad input) |
| POST | /ingest/csv | wide CSV body `time,ch1,ch2…` (ISO or unix time), 400 with line number on bad rows |
| POST | /ingest/packets | `{hex}` CCSDS space packets → header, CRC-16/CCITT-FALSE, sequence-gap count, decode HK |
| GET | /telemetry | `?channel&start&end&limit` time range |
| GET | /telemetry/latest | last value per channel |
| GET | /stats | `?channel&bucket=3600` min/avg/max per bucket |
| GET | /anomalies | limit + rolling-median robust z + stuck detection on the fly |
| GET/POST | /alerts, /alerts/{id}/ack | list alerts; external detectors (B5 `push_alerts.py`) POST alerts; acknowledge |
| GET | /stream | Server-Sent Events (live push) |
| GET | / | serves the B4 dashboard (same origin) |

## Architecture (paste into answer)
```mermaid
flowchart LR
  GS[Ground station / file drop] -->|hex packets| P[/POST /ingest/packets/]
  CSV[Operator CSV] --> C[/POST /ingest/csv/]
  P --> V{CRC ok? seq gap?} -->|ok| DB[(SQLite / PostgreSQL B2 schema)]
  V -->|bad| PL[(packet_log)]
  C --> DB
  DB --> R[Rules: limits -> alert table]
  DB --> Q[/GET telemetry, stats, anomalies/]
  Q --> UI[B4 dashboard]
  DB --> S[/GET /stream SSE/] --> UI
```

## Design points to say
- Idempotent ingest: PK (channel_id, t) → re-sent packets do not duplicate.
- Validate at the edge of the API (pydantic, CRC, sequence counter); never silently drop: bad packets are logged in `packet_log`.
- Stateless API + DB = horizontal scaling behind a load balancer; heavy work (ML scoring) goes to a worker queue (e.g. Celery/RQ, ASSUMED choice) not the request path.
- Security (to mention): auth token / OAuth2 on ingest, HTTPS, rate limit, CORS restricted to the dashboard origin in production (here `*` for offline demo), audit log on alert ack.
- Swap SQLite → PostgreSQL by changing the connection (B2 has the PG schema + queries).

## Bug found and fixed (19 Dec, round 2)
One SQLite connection shared by FastAPI's thread pool returned random 404s when the dashboard fetched 6 channels at once. Fix: one connection per thread (`threading.local`, WAL). Regression test `test_concurrent_reads_are_consistent`. Exam line: "sync endpoints run in a thread pool, so DB connections must be per-thread or pooled".

## Known limits (honest)
- Single process, synchronous SQLite: fine for a demo; production = PostgreSQL + connection pool.
- `/anomalies` uses rule + robust statistics only; drift and multi-channel faults need B5 models.

---
<!-- file: bp4_frontend/README.md -->
# B4 Front end blueprint: offline telemetry dashboard (plain HTML + JS, no CDN)
Status: tested 2026-12-19 in headless Chromium (Playwright), 9/9 checks pass, no JS errors. Screenshots: shot_offline.png, shot_api.png.

## Use when the question says
web page / dashboard / visualise telemetry / HMI / operator display / live monitoring / front end / HTML JS

## One command
- Offline: double-click `dashboard.html` → **Load sample data**, or paste CSV, or choose a CSV file → **Plot CSV**.
- With back end: `cd ../bp3_backend && SEED=1 uvicorn app:app --port 8000` → open http://localhost:8000 (auto-connects).
- Test: `node test_dashboard.js` (needs Playwright; `NO_API=1` to skip API part).

## What it does
- CSV parser (comma/tab/space, ISO-8601 or seconds), per-channel limits (`name:lo:hi`), canvas charts with limit lines and red flagged points, min/max decimation for 100k+ points.
- Same detection as B3 `/anomalies`: limit, rolling-median robust z (k editable), stuck ≥ 20 samples.
- Tiles (latest value, red if out of limits), statistics table, alerts table (API), auto-refresh 5 s, send CSV to API, export flags CSV.

## Answer skeleton for "design a dashboard"
1. Users + tasks: operator (is it healthy now?), engineer (why did it change?), scientist (products).
2. Layout: status tiles on top (red/green), time-series with limits, alert list with acknowledge, drill-down per subsystem.
3. Data path: API (B3) → JSON → charts; live = polling 5 s or SSE `/stream`; large ranges = server rollups (B2 Q16 hk_5min).
4. UX rules: UTC timestamps, units on every axis, colour-blind-safe status + text, no animation on critical values, last-update time visible (stale data warning).
5. Tools: plain JS/canvas (offline, this file), or Grafana on PostgreSQL/Timescale, or Open MCT (NASA, open source) for mission-ops style ‹G›.

---
<!-- file: bp5_ai_anomaly/README.md -->
# B5 Space-AI anomaly detection blueprint (telemetry + FDIR)
Status: tested 2026-12-19, 11/11 pytest pass (includes the PyTorch LSTM). Runtime ≈ 15 s on CPU. Data = synthetic MATCH-like HK (ASSUMED values). Plot: `b5_detectors.png`.
Theory, formulas, the general detector chooser and practice questions are in EXAM-PACK **S1**. This folder adds runnable, side-by-side evidence.

## Use when the question says
AI for anomaly detection · health monitoring · FDIR · onboard ML · LSTM / autoencoder / isolation forest on telemetry · "which method would you choose and why"

## One command
```bash
pip install numpy scikit-learn matplotlib torch     # torch optional: python ai_anomaly.py --no-lstm
python ai_anomaly.py        # scoreboard + FDIR log + plot
pytest -q test_ai.py
```

## Full-stack bridge
`python push_alerts.py http://localhost:8000` posts the 6 FDIR alerts to the B3 API so the dashboard shows them (`bash ../demo_fullstack.sh` does everything). Screenshot `fullstack_alerts.png`: the bus-voltage dip produced 31 per-sample limit alerts but 1 FDIR alert → argue for episode grouping and an alarm budget.

## Setup (say this in the answer)
Train on a **nominal** day (no anomalies), test on a **faulty** day with 6 injected anomalies: spike (temp_elec), slow drift (temp_det, +9 °C over 83 min, stays inside limits), stuck sensor (hv_bias), bus-voltage dip, SEP count-rate burst, correlated fault (current + elec temp up together, each within limits). 10 s cadence, 24 h, lunar-orbit thermal cycle 127.5 min.

## Scoreboard (real output, synthetic data)
Cells: detection delay in samples (×10 s) after the anomaly starts; "-" = missed. FA = false-alarm events in 24 h.

| method | spike | drift | stuck | dip | SEP | correlated | FA |
|---|---|---|---|---|---|---|---|
| M1 limit check | - | - | - | 0 | - | - | 0 |
| M2 rolling robust z (median/MAD) | 0 | - | - | - | 0 | 0 | 0 |
| M3 CUSUM on orbit-baseline residual | 0 | 44 | - | 0 | (excluded) | 2 | 0 |
| M4 stuck detector | - | - | 0 | - | - | - | 0 |
| M5 Isolation Forest (12 features) | - | 290 | - | - | 7 | 25 | 6 |
| M6 PCA reconstruction (3 PCs) | 0 | - | - | 0 | 0 | 0 | 0 |
| M7 LSTM forecaster + Telemanom dynamic threshold | - | - | - | 4 | 29 | 5 | 0 |
| M8 onboard int16 AR(4) residual | 0 | 501 | - | 0 | 0 | 0 | 0 |
| **Fusion M1+M2+M3+M4 (+M6 system)** | **0** | **44** | **0** | **0** | **0** | **0** | **0** |

FDIR (N-of-M = 2 of 5 confirmation, latch, 10-min clear): 6 actions, one per real event; the single-sample spike gets no action by design (transient), the SEP is routed as a **science alert, not a fault**.

## When to use which (the exam answer)
| situation | pick | why (seen in the table) |
|---|---|---|
| hard safety limits, onboard, certified | M1 limit + N-of-M persistence | simple, verifiable; misses everything inside limits (5/6 here) |
| spikes, dips, bursts, periodic signal | M2 rolling median + MAD | robust to orbit cycle and outliers, zero training |
| slow degradation (heater, sensor ageing, gain drift) | M3 CUSUM on residual vs learned orbit profile | only method that caught the drift early (7 min); one-step forecasters follow the drift |
| frozen sensor / ADC latch | M4 run-length | nothing else caught it (a stuck value is "perfectly predictable") |
| relationships between channels | M6 PCA (or autoencoder) | catches correlated fault with 0 FA; **isolation by PCA contribution can blame the wrong channel** (smearing), so confirm with per-channel tests |
| many channels, unknown fault types, ground | M7 Telemanom-style LSTM per channel + dynamic threshold | learns dynamics without labels; needs lots of nominal data, GPU-free OK; multivariate model spread the SEP into temp channels here → use one model per channel as in the paper |
| exploratory, ground, tabular features | M5 Isolation Forest | cheap, unsupervised; **scores saturate**: an 88-σ single-feature spike scored like nominal tails → missed; 6 FA |
| onboard MCU/FPGA | M8 fixed-point AR or tiny model | p multiply-adds per sample, integer only, coefficients uplinked from ground |
| final design | **layered fusion + FDIR** | no single method caught all 6; fusion caught 6/6 with 0 FA |

## Architecture (Edge → Middleware → Application)
```mermaid
flowchart LR
  subgraph Edge[Edge: onboard payload/OBC]
    S[sensors HK + detector rates] --> L[M1 limits + M4 stuck + M8 int AR]
    L --> P[N-of-M persistence] --> R[recovery table: safe mode, HV off, power cycle]
  end
  subgraph MW[Middleware: ground ingest]
    D[downlink, CRC, gaps] --> DB[(B2 time-series DB)]
  end
  subgraph App[Application: ground analytics]
    DB --> F[M2 robust z + M3 CUSUM + M6 PCA + M7 LSTM]
    F --> FU[fusion + isolation + FDIR log] --> UI[B4 dashboard, alerts, ops review]
    FU --> RT[retrain on new nominal data, uplink thresholds/coeffs]
  end
  R --> D
  RT -.uplink.-> L
```

## FDIR layers to name
Detection (flag) → Confirmation (N of M, cross-check with redundant sensor) → Isolation (which unit: per-channel test, analytic redundancy) → Recovery (action table, safe mode) → Ground root cause + model update. Hierarchy: unit → subsystem → system → ground ‹G›.

## Literature (status-tagged)
- Telemanom: Hundman et al., KDD 2018, LSTM + nonparametric dynamic threshold, SMAP/MSL data ‹V› (see S1).
- ESA-ADB: Kotowski et al. 2024, arXiv 2406.17826, real ESA telemetry benchmark ‹V› (see S1).
- OPS-SAT benchmark: Ruszczak et al. 2024, arXiv 2407.04730, labelled telemetry from ESA's OPS-SAT cubesat, data on Zenodo, baselines incl. classic ML ‹S› (checked arXiv/Zenodo listing 19 Dec, not read in full).
- Φ-Sat-1 (ESA, 2020): first onboard deep neural network demonstrator in EO (cloud detection on a Movidius VPU) ‹S› (paper title checked 19 Dec).
- NASA Inductive Monitoring System (IMS, Iverson, NASA Ames): clusters nominal multi-parameter data, flags distance from nominal clusters; NASA lists Shuttle/ISS-related applications ‹S› (NTRS / technology.nasa.gov listing checked 19 Dec, details not verified).
- MATCH: no public evidence of onboard AI ‹U›. Say "proposed", not "MATCH uses".

## Honest limits
Synthetic data, one seed; delays and FA counts will change on real telemetry. The LSTM is small (32 units, 12 epochs, window 30) to run in seconds; validation MSE 0.27 (standardised) is dominated by Poisson noise on count_rate.

---
<!-- file: bp6_coding/README.md -->
# B6 Coding blueprint: classic exam coding tasks, Python + C#, tested
Status: tested 2026-12-19. Python 18/18 pytest pass (`python/test_tasks.py`); C# 20/20 self-tests pass (.NET 8.0.134, `dotnet run`).
Domain kits already exist and are NOT repeated: CCSDS/CRC/packet decode (`exam-kit/code/pipeline_kit.py`, `csharp/TmKit.cs`), peak fit/calibration/anomaly (`tmkit.py`), quaternions/orbits (`gnc_kit.py`).

## Use when the question says
write a program / function / algorithm · complexity · data structure · parse a file / log · bits · checksum · stream · thread · C# / LINQ

## One command
```bash
cd python && pytest -q test_tasks.py && python tasks.py
cd csharp && dotnet run          # .NET 6+; PriorityQueue needs .NET 6
```

## Task finder (question → function)
| # | typical wording | Python | C# | idea / complexity |
|---|---|---|---|---|
| T01 | moving average / max over last N samples | `moving_average`, `sliding_max` | `MovingAverage`, `SlidingMax` | running sum O(n); monotonic deque O(n) |
| T02 | merge data from several instruments by time | `merge_streams` | `MergeStreams` | k-way heap merge O(N log k) |
| T03 | find lost packets (counter wraps) | `missing_seq` | `MissingSeq` | modulo 16384 arithmetic |
| T04 | extract APID / flags from a header word | `get_bits`, `set_bits` | `GetBits`, `SetBits` | shift + mask |
| T05 | find events in a time range fast | `first_at_or_after`, `count_in_range` | `FirstAtOrAfter` | binary search O(log n) |
| T06 | keep last N samples onboard, no malloc | `RingBuffer` | `RingBuffer` | circular index |
| T07 | compress repeated values | `rle_encode/decode` | `RleEncode/Decode` | run-length |
| T08 | smooth a noisy sensor | `kalman_1d` | `Kalman1D` | predict/update, gain k = p/(p+r) |
| T09 | resample irregular data to 1 Hz | `interp_uniform` | — | linear interpolation |
| T10 | histogram, find peak and FWHM | `histogram_peak` | — | half-max interpolation; FWHM = 2.355σ |
| T11 | alarm without chattering | `hysteresis_events` | `Hysteresis` | Schmitt trigger on/off thresholds |
| T12 | merge overlapping passes / eclipses; overlap time | `merge_intervals`, `total_overlap` | `MergeIntervals` | sort + sweep; two pointers |
| T13 | most frequent / hottest strips | `top_k_strips` | `TopK` (LINQ GroupBy) | Counter / GroupBy |
| T14 | parse a log, count errors | `parse_log` | `ParseLog` | regex named groups |
| T15 | checksum, error correction, SEU | `xor_checksum`, `fletcher16`, `hamming74_*` | `Fletcher16`, `Crc16Ccitt`, `Hamming74*` | Hamming(7,4) fixes 1-bit flips |
| T16 | validate a JSON config | `validate_limits` | `ValidateLimits` (System.Text.Json) | type + range checks, report all errors |
| T17 | process packets in parallel | `pipeline_threads` | `PipelineThreads` (BlockingCollection) | producer/consumer, ordered results |
| T18 | fit calibration line, streaming stats, distance on Moon | `linear_fit`, `welford`, `haversine_km` | `LinearFit`, `Welford` | least squares; O(1)-memory variance |
| T19 | read CSV, per-column stats | (pandas / tmkit) | `CsvStats` (LINQ) | skip blanks, invariant culture |

## How to answer a coding question (template)
1. Restate input/output + one tiny example. 2. Edge cases (empty, wrap-around, NaN, duplicates, unsorted). 3. Code (≤ 40 lines, typed names). 4. Test: 2–3 asserts including an edge case. 5. Complexity O(time), O(memory) + one line on onboard suitability (memory, determinism).

---
<!-- file: answers/W1_health_monitoring_design.md -->
# W1 Worked answer: "Design an AI-assisted health-monitoring system for MATCH" (15 pts)
Built from B1 + B2 + B3 + B5, numbers from the tested runs on synthetic data (19 Dec). Time to write in the exam: ~12 min.
Router: `python bp.py "Design an AI-assisted health-monitoring system for MATCH"` → B5+B1.

---

**1. Goal and assumptions.** Detect, confirm, isolate and respond to payload faults (thermal, power, HV bias, detector) early enough to protect the instrument and the science data, without flooding operators. ASSUMED (not public ‹U›): 6 HK channels at 0.1 Hz, ~50 kbit/s downlink for 8 h/day, ground contact via the partner agency.

**2. Architecture (Edge → Middleware → Application)**
```mermaid
flowchart LR
  subgraph Edge[Edge: payload / OBC]
    S[HK sensors: T, V, I, HV, rates] --> R[limit + stuck + int16 AR residual]
    R --> P[N-of-M confirm] --> X[safe actions: HV off, power cycle, Storage mode]
  end
  subgraph MW[Middleware: ground ingest]
    G[packets: CRC, seq gaps] --> DB[(time-series DB, narrow HK table)]
  end
  subgraph App[Application: ground analytics]
    DB --> D[robust z + CUSUM vs orbit profile + PCA + stuck]
    D --> F[fusion → FDIR state machine → 1 alert per episode]
    F --> UI[dashboard + ack] --> L[operator labels → retrain, new thresholds]
  end
  X --> G
  L -.uplink.-> R
```

**3. Methods per fault type (evidence from the tested blueprint, 24 h synthetic day, 6 injected faults)**
| fault | detector that caught it | delay |
|---|---|---|
| spike | rolling median + MAD robust z | 0 |
| slow drift inside limits (+9 °C / 83 min) | CUSUM on residual vs learned orbit profile | 44 samples (~7 min) |
| stuck HV sensor | run-length (≥ 20 equal samples) | 0 |
| bus-voltage dip | limit check | 0 |
| SEP burst in count rate | robust z → routed as **science alert, not a fault** | 0 |
| correlated current + temperature rise | robust z, CUSUM, PCA reconstruction | 0–2 |
- Limit checks alone caught 1 of 6. A one-step LSTM forecaster (Telemanom-style) missed the drift and the stuck sensor (it predicts them well). Isolation Forest missed the 88σ spike (score saturation) and gave 6 false alarms.
- **Fusion of limit + robust z + CUSUM + stuck (+ PCA as system-level check): 6/6 detected, 0 false alarms.**

**4. FDIR logic.** Detect (flag) → confirm (2 of last 5 samples) → isolate (per-channel test; PCA only as a system warning because its contributions can blame the wrong channel) → recover (action table: bus → redundant line/load shed; current → latch-up power cycle; HV stuck → ramp down + flag data invalid) → latch until 10 min quiet. Result: 6 actions for 6 real episodes; the single-sample spike gets no action (transient).

**5. Operations.** The demo dashboard showed 31 per-sample limit alerts for the bus dip against **1** FDIR alert for the same episode → alarm budget + episode grouping are part of the design. Operators acknowledge alerts; acks become labels for retraining.

**6. Validation.** Train on nominal data only, test on injected faults (synthetic + HIL, as the MATCH team validated ground software with alpha sources ‹V›); report event recall, detection delay, false alarms per day, not only point F1.

**7. Risks.** Few real fault labels (use fault injection); "normal" changes with mission phase (retrain, shadow mode); SEP mistaken for fault (cross-check rates vs HK); onboard resources (keep onboard to integer rules + AR, AI on ground).

**Summary.** No single detector is enough: a layered, explainable fusion with an FDIR state machine catches every fault class with no false alarms, and AI models are added on the ground where data and compute allow.

---
Run it: `python bp5_ai_anomaly/ai_anomaly.py` (scoreboard + plot) · `bash demo_fullstack.sh` (API + dashboard + AI alerts) · screenshot `bp5_ai_anomaly/fullstack_alerts.png`.

---
<!-- file: answers/W2_data_warehouse.md -->
# W2 Worked answer: "Design a data warehouse for MATCH L0–L3 + dashboards" (16 pts)
Built from B1 (sizing) + B2 (schema, queries) + B3/B4 (serving). ~12 min. Router → B4+B1+B2.

---

**1. Assumptions (ASSUMED, MATCH ICD not public ‹U›).** 1000 events/s × 16 B + 64 B/s HK; downlink 50 kbit/s × 8 h/day; keep 3 years, 2 copies.

**2. Sizing (computed with `arch.py`).** Generated 128.5 kbit/s = 1.39 GB/day = 507 GB/year; the downlink carries only 180 MB/day → **×7.7 too much**: the edge must send histograms / zero-suppressed events / prescaled triggers. The ground archive is then small (< 70 GB/year downlinked); size the warehouse for reprocessing (several versions of L1–L3), not for raw rate.

**3. Levels and stores**
| level | content | store | rule |
|---|---|---|---|
| L0 | raw packets as received | object storage, checksums, `packet_log` table | immutable, never overwritten |
| L1 | decoded events + HK in engineering units | PostgreSQL/Timescale (`hk_sample` narrow, `event`) | idempotent ingest, PK (channel, t) |
| L2 | calibrated energy, PID, direction | columnar (Parquet) + `calib_version` on every row | reprocessable from L0 |
| L3 | flux/spectra per time and energy bin | SQL fact table + rollups | versioned product, DOI on release |

**4. Star schema** (facts + dimensions)
```mermaid
erDiagram
  fact_event }o--|| dim_time : at
  fact_event }o--|| dim_detector : on
  fact_event }o--|| dim_calib : calibrated_by
  fact_hk }o--|| dim_channel : of
  fact_hk }o--|| dim_time : at
  fact_flux }o--|| dim_time : bin
  dim_time ||--o| dim_orbit : position
  fact_event { bigint id  timestamptz t  int layer  int strip_x  int strip_y  int adc  real energy_mev  text pid  int calib_version  int quality }
  fact_hk { int channel_id  timestamptz t  real value  int q_flag }
  fact_flux { timestamptz t_bin  text species  real e_lo  real e_hi  real flux  real err  int product_version }
  dim_calib { int version  real gain  real offset  timestamptz valid_from }
  dim_channel { int id  text name  text unit  real lo  real hi }
  dim_detector { int layer  int strip  text status }
  dim_orbit { timestamptz t  real lat  real lon  real alt_km  bool sunlit }
```

**5. Indexes, partitions, retention.** PK (channel_id, t); BRIN on t (append-only); partition by month (or Timescale hypertable, 1-day chunks); `event(t)`, `event(strip_x, strip_y)`; rollup `hk_5min` via idempotent `INSERT … ON CONFLICT DO UPDATE`; raw HK 30 days hot, rollups forever (ASSUMED policy).

**6. Queries the dashboards need (all tested on SQLite + PostgreSQL 16, B2):** latest value per channel; hourly min/avg/max; out-of-limit **episodes** (gaps-and-islands); data gaps (LAG); stuck sensor; SEP onset from per-minute event rate; energy histogram; hot strips; calibration valid at event time (`valid_from`); packet quality per APID.

**7. Serving.** REST API (FastAPI, B3) for dashboards and scientists; dashboard (B4) for HK + rates + alerts; batch reprocessing jobs keyed by `calib_version`; exports Parquet/CSV (and FITS/CDF for science users ‹G›).

**8. Risks.** Time-correlation errors (store raw clock + UTC); calibration changes (versioned, human approval before release); schema drift in the ICD (schema registry); storage growth from reprocessing (keep N latest versions + released ones).

**Summary.** Immutable L0, versioned L1–L3, a star schema with time and calibration as first-class dimensions, and an API in front: every number on a dashboard can be traced back to a packet and a calibration version.

---
<!-- file: answers/W3_6month_prototype_plan_TH.md -->
# W3 คำตอบตัวอย่าง: "วางแผนพัฒนาซอฟต์แวร์ต้นแบบ (prototype) ระบบแสดงผลข้อมูล payload ภายใน 6 เดือน" (10 คะแนน)
ต่อยอดตารางใน EXAM-PACK mock 3 ข้อ 2 โดยผูกกับ blueprint ที่ทดสอบแล้ว (B1–B5) เพื่อให้แผน "จับต้องได้" ~8 นาที

---

**เป้าหมาย:** ภายใน 6 เดือน มีระบบต้นแบบรับข้อมูล telemetry (packet/CSV) → เก็บในฐานข้อมูล → API → dashboard แสดงผล + แจ้งเตือนความผิดปกติ (AI/FDIR) ใช้กับข้อมูลจำลองและข้อมูลทดสอบ HIL ได้ (สมมติฐาน: ทีม 2–3 คน, ข้อมูลจริงยังไม่ครบ ‹U›)

```mermaid
gantt
  title Prototype payload display system (6 months)
  dateFormat YYYY-MM-DD
  axisFormat %b
  section M1 Requirements
  Users, ICD, data dictionary, KPI          :a1, 2027-01-04, 30d
  section M2 Data layer
  Ingest (CRC, seq gap) + DB schema (B2/B3) :a2, after a1, 30d
  section M3 Processing
  Calibration v1 + limit/stuck rules        :a3, after a2, 30d
  section M4 UI
  Dashboard + alerts + ack (B4)             :a4, after a3, 30d
  section M5 AI + test
  AI anomaly + FDIR (B5), HIL/replay tests  :a5, after a4, 30d
  section M6 Handover
  Docs, training, demo, roadmap             :a6, after a5, 30d
```

| เดือน | งานหลัก | deliverable / เกณฑ์ผ่าน (KPI) |
|---|---|---|
| 1 | เก็บ requirement กับนักวิทย์และวิศวกร subsystem, ICD, รูปแบบ packet, ช่องสัญญาณ + limit | requirement doc, data dictionary, KPI ตกลงร่วมกัน |
| 2 | ingest (CRC, sequence gap, idempotent) + ฐานข้อมูล (SQLite → PostgreSQL) + ข้อมูลจำลอง | API `/ingest`, `/telemetry` ผ่าน unit test; ไม่มีข้อมูลหายแบบเงียบ |
| 3 | decom + calibration มีเวอร์ชัน, rule พื้นฐาน (limit, stuck, rate) | L1/L2 + alert rules v1; reprocess จาก L0 ได้ |
| 4 | dashboard (ค่าล่าสุด, กราฟ+limit, alert + ack), live update | ใช้งานได้ offline/online; ผู้ใช้ทดสอบ ≥ 2 คน |
| 5 | AI anomaly detection + FDIR (robust z, CUSUM, stuck, PCA), ทดสอบด้วย fault injection + HIL | event recall, delay, false alarm/วัน ตาม KPI |
| 6 | เอกสาร (EN/TH), คู่มือ, สอนผู้ใช้/intern, demo, roadmap ระยะถัดไป | ส่งมอบ, demo ต่อทีม, backlog เฟส 2 |

**วิธีบริหาร:** sprint 2 สัปดาห์, demo ทุก sprint, Git + CI รัน test อัตโนมัติ, issue tracker, สรุปความเสี่ยงทุกเดือน

**ความเสี่ยงและการรับมือ:**
- ข้อมูลจริง/ICD มาช้า → ใช้ simulator + ข้อมูลจำลอง (มีแล้วใน blueprint) และออกแบบ schema แบบ narrow เพิ่มช่องสัญญาณได้ไม่ต้องแก้ตาราง
- requirement เปลี่ยน → sprint สั้น, จัดลำดับ backlog กับผู้ใช้
- แจ้งเตือนมากเกินไป (alarm flood) → รวมเป็น episode + N-of-M (ในการทดสอบ: limit check ให้ 31 แถวต่อเหตุการณ์ไฟตก, FDIR ให้ 1 แถว)
- ทีมหลายประเทศ/หลายภาษา → เอกสารสองภาษา, ประชุมประจำ, ICD เป็นแหล่งความจริงเดียว

**สรุป:** ทำ "ข้อมูลไหลครบทั้งเส้น" ให้ได้ก่อน (เดือน 2–4) แล้วจึงเพิ่ม AI ในเดือน 5 โดยวัดผลด้วย KPI ที่ตกลงตั้งแต่เดือน 1

---
<!-- file: bp1_architecture/example_payload.md -->
# Lunar particle-detector payload: onboard → ground → science and alerts (MATCH-like)

**Actors:** scientists (Mahidol/NARIT), operators, space-weather users, partner agency (data via CNSA ground segment ‹U›)

## 1. Requirements and assumptions
- Functional: ingest → validate → archive raw → process/calibrate → store → query/visualise → alert → distribute.
- Non-functional: no silent data loss, reprocessable, traceable (raw file + calib version + software version on every product), secure.
- ASSUMED numbers (not given in the question): rate=1000, event_bytes=16, hk_bytes_s=64, downlink_kbps=50, pass_h=8, retention_y=3

## 2. Architecture (Edge → Middleware → Application)
```mermaid
flowchart LR
  subgraph E[Edge]
    E0["DSSD + BGO sensors → ASIC/ADC"]
    E1["FPGA - trigger, coincidence, pedestal …"]
    E2["payload processor - event building, HK …"]
    E3["CCSDS packetiser"]
    E0 --> E1
    E1 --> E2
    E2 --> E3
  end
  subgraph M[Middleware]
    M0["ground station → frames → CCSDS packets"]
    M1["immutable L0 archive"]
    M2["decom + calibration"]
    M3["message bus for near-real-time"]
    M0 --> M1
    M1 --> M2
    M2 --> M3
  end
  subgraph A[Application]
    A0["HK monitoring dashboard + alerts"]
    A1["AI anomaly detection + FDIR log"]
    A2["L2 science - particle ID, flux, spectra; …"]
    A3["data distribution - API, Parquet/FITS/CDF …"]
    A0 --> A1
    A1 --> A2
    A2 --> A3
  end
  E3 -->|link / network| M0
  M3 --> A0
  A3 -.commands, thresholds, models.-> E0
```

| layer | components | key decisions |
|---|---|---|
| Edge | DSSD + BGO sensors → ASIC/ADC; FPGA: trigger, coincidence, pedestal subtraction, zero suppression; payload processor: event building, HK sampling, limit + stuck checks, histogram mode if over budget; CCSDS packetiser (APID HK / SCI), onboard buffer, time tags | do as little as possible onboard, but enough to fit the downlink and protect the instrument |
| Middleware | ground station → frames → CCSDS packets (CRC, sequence gaps, duplicates); immutable L0 archive (object storage, checksums); decom + calibration (versioned) → L1 to time-series DB (B2 schema); message bus for near-real-time (e.g. Kafka/MQTT, ASSUMED) | idempotent ingest, raw is immutable, versioned calibration |
| Application | HK monitoring dashboard + alerts (B3/B4); AI anomaly detection + FDIR log (B5); L2 science: particle ID, flux, spectra; space-weather alerts; data distribution: API, Parquet/FITS/CDF exports, DOIs | separate HK monitoring from science products; AI only with fallback rules |

## 3. Sizing (computed)
- generated: 1000 events/s × 16 B + HK 64 B/s = 16.1 kB/s = 128.5 kbit/s
- per day: 1.39 GB; per year: 507 GB; archive for 3 y (×2 copies): 3.04 TB
- downlink: 50 kbit/s × 8 h/day = 180 MB/day → generated/downlink = 7.71
- **does not fit** (×7.7): reduce onboard: histograms instead of raw events, zero suppression, prescale low-energy triggers, lossless compression (~2×, ASSUMED), priority queue

## 4. Failure modes (FMEA-lite)
| failure | detection + mitigation |
|---|---|
| packet loss / CRC errors | sequence counter + CRC per packet; re-request or mark gap; never interpolate science |
| onboard buffer overflow (SEP storm) | priority queues: HK > alerts > histograms > raw events; prescale |
| single-event upset / latch-up | EDAC memory, watchdog, current limit + power cycle (FDIR) |
| calibration drift (temperature) | versioned calib table + periodic in-flight calibration; reprocess from L0 |
| time-tag error | time correlation onboard clock → UTC with every pass; store raw clock |
| ground DB down | L0 files are the source of truth; ingest is idempotent → replay |
| bad model alarm flood | N-of-M persistence, alarm budget per day, human-in-the-loop ack |

## 5. Design checklist
- [ ] **Requirements**: users + use cases; functional (ingest, store, query, alert, export); non-functional: latency (alert < X min), throughput, availability, retention, accuracy
- [ ] **Data flow**: source → transport → validation → raw archive → processing levels (L0/L1/L2) → serving; who owns each step
- [ ] **Interfaces**: ICD per packet/APID, API contracts (OpenAPI), file formats (CSV/Parquet/FITS/CDF), time standard UTC
- [ ] **Failure modes**: see FMEA table; every failure has detection + mitigation + test
- [ ] **Scaling**: stateless services behind a queue; partition DB by time; rollups; reprocess from immutable raw
- [ ] **Security**: authN/Z (roles: operator/scientist/admin), TLS, signed commands, network zones, audit log, backups 3-2-1, secrets not in code
- [ ] **Validation**: synthetic + recorded data replay, HIL with sources (as MATCH paper did ‹V›), regression tests, acceptance metrics
- [ ] **Operations**: monitoring of the pipeline itself (lag, backlog, error rate), runbooks, on-call, alarm budget
- [ ] **Plan**: MVP in 4–6 weeks: ingest + DB + dashboard; then AI detection; then automation

## 6. One-paragraph summary
I split the system into Edge, Middleware and Application. The edge reduces and protects data (it must reduce
data ~7.7×), the middleware guarantees nothing is lost or silently changed (CRC, sequence counters, immutable
raw, versioned calibration), and the application turns data into decisions (dashboards, AI anomaly detection
with FDIR, science products). Every number marked ASSUMED should be replaced by the ICD value.