# 🤖 AI Agent Team for one deep-space payload, end to end (MATCH example, AI engineer POV)

Written 19 Dec 2026 for the NARIT AI and Computing Engineer interview, Mon 21 Dec 2026. This is **my proposed design**, not how NARIT, CNSA or CE-7 actually work.

**Labels:** ✅ = confirmed by a source · 🟡 = general space-engineering knowledge · 🔶 = my design choice or assumption, not confirmed for MATCH/CE-7

Builds on the Notion pages *Foundation: ระบบยานอวกาศ, payload CE-7 MATCH และจุดที่ AI เข้าไปช่วย* (MATCH hardware and where AI fits), *Catalog: โมเดล AI ในตลาดที่ใช้กับงานอวกาศได้ (onboard ถึง ground) ปี 2569* (model catalog) and *พื้นฐานซอฟต์แวร์และ AI สำหรับระบบอวกาศ (payload, lander, rover)* (AI foundations). Payload numbers come from a private sheet, *MATCH payload data - Panyalert 2026 Tables 1 and 4*, read from Panyalert et al., Advances in Space Research 77 (2026), [doi:10.1016/j.asr.2025.09.089](https://doi.org/10.1016/j.asr.2025.09.089).

## 0. The payload facts the design is built on

| Fact | Value | Label |
| --- | --- | --- |
| Payload | MATCH, Moon-Aiming Thai-Chinese Hodoscope, on the Chang'e-7 orbiter | ✅ |
| Detector stack | 7 layers: 2 DSSD (facing out) + 3 BGO + 2 DSSD (facing Moon); ASIC 32 ch, SiPM, ADC, FPGA | ✅ NARIT, ASR 2026 |
| FPGA job | threshold, real-event check, particle type/source tag, packetize, talk to spacecraft | ✅ [spaceth.co](http://spaceth.co) |
| Ground software | event detection, signal processing, energy calibration with Hyper-EMG fit, direction reconstruction | ✅ Panyalert et al. ASR 2026 |
| Requirements (Table 1) | p 25–100 MeV, α 60–400 MeV, e 1–120 MeV; angle ≤±30° spectrum / ≤±60° flux; position 4×4 mm; efficiency ≥80%; BGO resolution ≤9%; PID rate ≥70% | ✅ ASR 2026 (auto-read, verify vs PDF) |
| Calibration result (Table 4) | DSSD layers with ²⁴¹Am / ²³⁹Pu: mean R² 0.989–0.996, resolution 2.7–3.7% | ✅ ASR 2026 (auto-read) |
| Launch | CE-7 slipped from Aug 2026, now NET 2027 | ✅ checked 19 Dec |
| Data rate, bus interface, data path CN → TH | not public | 🔶 |

## 1. Team chart

> 🧭 Key rule of the whole design: **LLM agents live on the ground only.** On the spacecraft there are no agents, only deterministic FPGA logic and, at most, a small frozen model that the ground team verified. The agents **build, test and watch** what runs onboard. They never send commands to the spacecraft by themselves. 🔶

```mermaid
flowchart TB
  H["👤 Human-in-the-loop board<br/>PI · payload engineer · ops lead"]
  O["🧠 Mission Orchestrator<br/>plans, routes, tracks state, enforces gates"]
  K[("📚 Shared Knowledge + Memory<br/>requirements, ICD, papers, past anomalies")]
  V["🔍 Verifier / Critic Agent<br/>independent check of every output"]
  A1["1 Requirements"]
  A2["2 Design & Simulation"]
  A3["3 Onboard SW & FDIR"]
  A4["4 Ground Software"]
  A5["5 Data Pipeline"]
  A6["6 Calibration & Validation"]
  A7["7 Anomaly & Space Weather"]
  A8["8 Reporting"]
  H <--> O
  O --> A1 & A2 & A3 & A4 & A5 & A6 & A7 & A8
  A1 & A2 & A3 & A4 & A5 & A6 & A7 & A8 --> V
  V --> O
  K -.-> A1 & A2 & A3 & A4 & A5 & A6 & A7 & A8
  A1 --> A2 --> A3 --> A4 --> A5 --> A6 --> A7 --> A8 --> H
```

### Orchestrator and shared services

| Member | Role | Inputs | Outputs | Tools | Hands off to |
| --- | --- | --- | --- | --- | --- |
| **Mission Orchestrator** | Breaks a goal into tasks, picks the agent, keeps mission state (phase, open issues, versions), applies gates and budgets | Goals from humans, agent results, verifier verdicts, mission phase | Task plan, routed tasks, status board, escalations | Task queue, state store, policy rules, cost/time budget | Specialist agents; HITL board for every gated decision |
| **Verifier / Critic** | Checks outputs against requirements, sources and tests; never the same model run that produced the output | Any agent output + its evidence | Pass / fail / needs-human, with reasons | Test runner, requirement trace, source lookup, unit checks | Orchestrator |
| **Knowledge + Memory** (service, not agent) | Single source of truth: requirements, ICD, packet spec, papers, calibration history, anomaly log | Documents, agent write-backs | Retrieved facts with citation and version | RAG index, versioned doc store | All agents |
| **HITL board** (humans) | Approves anything that touches uplink, onboard software, calibration release, or public data | Orchestrator escalations, reports | Approve / reject / change request | Review console, dashboards | Orchestrator |

### Agent 1: Requirements

| Member | Role | Inputs | Outputs | Tools | Hands off to |
| --- | --- | --- | --- | --- | --- |
| **Requirements Agent** | Turns science goals into testable requirements and keeps traceability | Science goals, Table 1 values, spacecraft ICD | Requirement set with IDs, trace matrix | Doc parser, trace DB | Design & Sim; Verifier |
| ↳ Req Parser | Extract shall-statements, units, ranges | PDFs, ICD | Structured requirements (JSON) | LLM + schema validation | Trace Builder |
| ↳ Trace Builder | Link each requirement → design item → test → data product | Requirements, test list | Trace matrix, gaps list | Graph DB / spreadsheet | Orchestrator |
| ↳ Compliance Checker | Compare test results to limits (e.g. PID rate ≥70%) | Test results | Compliance report | Python rules | Verifier |

### Agent 2: Payload Design & Simulation

| Member | Role | Inputs | Outputs | Tools | Hands off to |
| --- | --- | --- | --- | --- | --- |
| **Design & Sim Agent** | Runs and manages detector simulation to check design and make training data | Requirements, geometry, materials | Response matrices, simulated events, trade studies | Geant4, ROOT/Python, HPC queue | Onboard SW; Calibration |
| ↳ Sim Runner | Set up and run Geant4 jobs per particle/energy/angle | Geometry, source config | Simulated hits per layer (ΔE, E, strip) | Geant4, batch scheduler | Response Builder |
| ↳ Response Builder | Build energy/angle response and efficiency maps | Sim output | Response matrix, efficiency vs energy | numpy, ROOT | Requirements (check), Calibration |
| ↳ Synthetic Data Generator | Make labelled datasets incl. noise, dead strips, pile-up | Sim + noise models | Training/test sets with labels | Python, data versioning | Onboard SW, Anomaly |

### Agent 3: Onboard Software & FDIR (ground-side builder, edge-side output)

| Member | Role | Inputs | Outputs | Tools | Hands off to |
| --- | --- | --- | --- | --- | --- |
| **Onboard SW & FDIR Agent** | Designs and verifies what runs on the FPGA: triggers, event filter, PID tag, FDIR rules | Requirements, sim data, resource budget | Verified bitstream candidates, FDIR table, test evidence | HLS tools, hls4ml, HIL bench | HITL (mandatory) → Ground SW |
| ↳ Trigger Tuner | Pick thresholds/coincidence windows to cut noise but keep efficiency ≥80% | Sim + bench noise | Threshold table | Python optimisation | Model Compressor |
| ↳ Model Compressor | Shrink an event classifier (real vs noise, p/α/e) to fit FPGA | Trained model, LUT/DSP budget | Quantized model, accuracy loss report | hls4ml, quantization-aware training | HIL Tester |
| ↳ FDIR Rule Author | Write simple safe rules: over-temp, stuck strip, rate saturation → safe mode | HK limits, failure analysis | FDIR rule table with recovery actions | Rule DSL, FMEA sheet | HIL Tester |
| ↳ HIL Tester | Run code on engineering model with injected faults | Bitstream, fault scripts | Pass/fail log, coverage | HIL rig, radiation-test data | Verifier → HITL |

### Agent 4: Ground Software

| Member | Role | Inputs | Outputs | Tools | Hands off to |
| --- | --- | --- | --- | --- | --- |
| **Ground SW Agent** | Builds and maintains decoder, event reconstruction, direction, and tests | Packet spec, ASR 2026 architecture | Versioned ground software, release notes | git, CI, Python/C++ | Data Pipeline |
| ↳ Packet Decoder Dev | Generate/maintain decoder from packet definition | Packet/ICD spec | Decoder + unit tests | XTCE-style spec, code gen 🟡 | CI Guard |
| ↳ Reconstruction Dev | Event building, track/direction from DSSD hits | Decoded hits, geometry | Direction + energy per event | numpy, ROOT | CI Guard |
| ↳ CI Guard | Regression tests on replay of real + simulated data | Code changes | Test report, block/allow merge | CI runner | Verifier |

### Agent 5: Data Pipeline

| Member | Role | Inputs | Outputs | Tools | Hands off to |
| --- | --- | --- | --- | --- | --- |
| **Data Pipeline Agent** | Runs L0 → L1 → L2 processing, keeps lineage | Raw packets from ground station / data centre | L0 raw, L1 calibrated events, L2 flux/spectra | Message queue, object store, SQL/time-series DB | Calibration; Anomaly; Reporting |
| ↳ Ingest | Receive files/packets, check CRC, gaps, duplicates, time order | Downlinked data | L0 archive + gap report | Queue, checksum | Level Processor |
| ↳ Level Processor | Apply ground software + current calibration version | L0 + calib version | L1/L2 products, each tagged with software and calib version | Workflow engine | Data Quality |
| ↳ Data Quality | Flag bad periods: saturation, SAA-like noise, eclipse, missing HK | L1 + HK | Quality flags | Rules + stats | Anomaly, Reporting |
| ↳ Time Keeper | Convert onboard time to UTC, track clock drift | Time-correlation packets | Time model | Python 🟡 | Level Processor |

### Agent 6: Calibration & Validation

| Member | Role | Inputs | Outputs | Tools | Hands off to |
| --- | --- | --- | --- | --- | --- |
| **Cal/Val Agent** | Keeps energy scale and efficiency right over the mission | Spectra, sim response, temperature HK | Calibration versions with evidence | lmfit/scipy, MLflow-style registry | HITL (release) → Pipeline |
| ↳ Peak Fitter | Fit source/in-flight peaks with Hyper-EMG, report R² and resolution | Spectra per layer | Gain/offset per strip, resolution (target ~3% as in Table 4) | Hyper-EMG fit ✅ method from ASR 2026 | Drift Tracker |
| ↳ Drift Tracker | Watch gain vs temperature and time (radiation damage) | Fit history, HK temperature | Drift model, recalibration trigger | Regression, change-point | Cal/Val Agent |
| ↳ Cross-Validator | Compare MATCH flux to simulation and other public particle data during quiet times | L2 flux, reference data | Agreement report | Stats tests | Verifier |

### Agent 7: Anomaly Detection & Space Weather

| Member | Role | Inputs | Outputs | Tools | Hands off to |
| --- | --- | --- | --- | --- | --- |
| **Anomaly Agent** | Finds instrument problems and science events, explains likely cause | HK telemetry, L1/L2 rates, quality flags | Ranked anomaly tickets, event alerts | Time-series DB, ML models | Reporting; HITL for actions |
| ↳ HK Anomaly Detector | Multivariate anomaly on temperature, voltage, current, rates | HK time series | Anomaly score + contributing channels | Isolation Forest / autoencoder / LSTM-Transformer 🟡 | Root-Cause Triage |
| ↳ Science Event Detector | Detect SEP onset, Forbush decrease, Jupiter electron periods | Count rates, spectra | Event catalog, near-real-time alert | Change-point + classifier | Reporting |
| ↳ Root-Cause Triage | Match anomaly to past cases and FDIR table, suggest next check | Anomaly + knowledge base | Hypotheses with confidence, never a command | RAG over anomaly log | HITL |

### Agent 8: Reporting

| Member | Role | Inputs | Outputs | Tools | Hands off to |
| --- | --- | --- | --- | --- | --- |
| **Reporting Agent** | Turns everything into what humans read | All agent outputs, KPIs | Daily ops report, weekly science quicklook, dashboards | Templates, BI tool, plotting | HITL board |
| ↳ Ops Reporter | Daily health: data volume, gaps, anomalies, open tickets | Pipeline + anomaly | Daily report | Template + LLM summary with numbers from DB only | HITL |
| ↳ Science Quicklook | Spectra, flux plots, event list | L2 products | Quicklook pages | matplotlib, dashboard | Scientists |
| ↳ Dashboard Updater | Keep KPI dashboard live (requirement KPIs, cal status) | Metrics | Dashboard | Grafana / Power BI 🟡 | Everyone |

### Lifecycle: which agents are active when

| Phase | Lead agents | Human gate |
| --- | --- | --- |
| Requirements | 1 | Requirement baseline sign-off |
| Design & simulation | 2, 1 | Design review |
| Onboard SW + FDIR build | 3, 2 | Flight software acceptance (HIL evidence) |
| Ground SW build | 4, 5 | Release review |
| Ground cal (²⁴¹Am / ²³⁹Pu) | 6 | Calibration baseline |
| Launch + commissioning (NET 2027) | 5, 6, 7 | Every config change |
| Routine ops | 5, 6, 7, 8 | Recalibration, data release, any uplink request |

## 2. Architecture: Edge → Middleware → Application

```mermaid
flowchart LR
  subgraph EDGE["EDGE: payload + spacecraft (no LLM)"]
    DET["DSSD + BGO detectors"] --> FE["ASIC / SiPM / ADC"]
    FE --> FPGA["FPGA: trigger, event filter,<br/>small PID model (frozen), packetize"]
    FPGA --> FDIR["Onboard FDIR rules<br/>safe mode, rate limit"]
    FPGA --> OBC["CE-7 orbiter data handling"]
    OBC --> TTC["TT&C downlink"]
  end
  TTC --> RL["Relay / deep-space ground station"]
  RL --> DC["Mission data centre (CN) 🔶"]
  subgraph MID["MIDDLEWARE: data + agent platform"]
    ING["Ingest + L0 archive"] --> BUS[["Message bus / workflow engine"]]
    BUS --> PROC["L1/L2 processors"]
    PROC --> TSDB[("Time-series DB + product store")]
    REG[("Model + calibration registry")]
    KB[("Knowledge base / RAG")]
    ORCH["Agent orchestrator + verifier"]
    ORCH <--> BUS
    ORCH <--> REG
    ORCH <--> KB
  end
  DC --> ING
  subgraph APP["APPLICATION: people"]
    DASH["Ops + KPI dashboards"]
    ALERT["Space-weather alerts"]
    REP["Reports + science archive"]
    HITL["HITL review console"]
  end
  TSDB --> DASH
  ORCH --> ALERT
  ORCH --> REP
  ORCH <--> HITL
  HITL -. "approved change only, via official CE-7 ops" .-> TTC
```

| Layer | What lives there | AI in this layer |
| --- | --- | --- |
| Edge | Detectors, FPGA, onboard FDIR | Tiny frozen classifier at most; deterministic rules; radiation-safe (SEU) design 🟡 |
| Middleware | Ingest, processing, DBs, registry, agent platform | All agents; models versioned; every product tagged with software + calib version |
| Application | Dashboards, alerts, reports, HITL console | LLM summaries grounded on DB numbers; humans decide |

Same pattern as my SCADA work: Sensor/PLC → SCADA/SQL → Power BI/alert. Here: Detector/FPGA → pipeline/DB → dashboard/alert.

## 3. Design principles

1. **Agents on the ground, determinism in space.** Onboard code is small, tested, and bounded. 🔶
2. **No agent can command the spacecraft.** Uplink requests go through humans and the official CE-7 operations path.
3. **Every number has a source.** Agents cite requirement ID, data version or paper; LLM text never invents a value; numbers come from the DB.
4. **Generator ≠ checker.** The Verifier is a separate agent with its own tests.
5. **Versioned and replayable.** Raw L0 is never overwritten; any L1/L2 can be rebuilt from L0 + software version + calibration version.
6. **Physics first, ML second.** Rules and fits (Hyper-EMG, ΔE–E) are the baseline; ML must beat them on a held-out set and fall back to them if it fails.
7. **Confidence and labels everywhere.** Same ✅ / 🟡 / 🔶 idea as these notes; alerts carry a confidence score.
8. **Least privilege tools.** Each agent only gets the tools it needs (read-only DB for Reporting, no write to registry, etc.).
9. **Budgets.** Time, compute and token limits per task; the Orchestrator stops loops.
10. **Data sovereignty.** Respect the Thai–Chinese data agreement; no data to external APIs without approval; prefer self-hosted models for mission data. 🔶

## 4. Failure modes and how the team handles them

| # | What can fail | Effect | How the team handles it |
| --- | --- | --- | --- |
| 1 | LLM hallucinates a spec value | Wrong threshold or report | Knowledge base is the only source; Verifier checks every number against cited source; unknown → 🔶 + human |
| 2 | Agent loop or runaway cost | Wasted compute, no result | Orchestrator budgets, max steps, timeout → escalate |
| 3 | Bad calibration released | All L1/L2 wrong | Calibration needs HITL approval; products tagged by calib version; reprocess from L0 |
| 4 | Gain drift (temperature, radiation damage) | Energy scale slowly wrong | Drift Tracker triggers recalibration; in-flight reference peaks |
| 5 | Onboard ML model misclassifies after launch | Real events dropped | Keep raw-event sampling mode; onboard tag is advisory; ground re-classifies; fallback to rule trigger |
| 6 | Single-event upset on FPGA | Stuck/noisy channel, wrong packets | FDIR rules + HK anomaly detector; scrub/reset via human-approved procedure 🟡 |
| 7 | Packet loss, gaps, duplicates | Missing or double counts | Ingest checks CRC/sequence; gap report; quality flags |
| 8 | Clock / time-tag error | Events at wrong time, bad cross-check | Time Keeper model + check against known events |
| 9 | Alarm fatigue (too many false alerts) | Humans ignore real alerts | Thresholds tuned on history; alert ranking; weekly false-alarm review |
| 10 | Model drift in anomaly detector | Misses new failure type | Retrain with labelled tickets; monitor precision/recall; rule backstop |
| 11 | Prompt injection via documents or tickets | Agent does something unsafe | Treat retrieved text as data; tool allow-lists; no write/command tools for LLM agents that read external text |
| 12 | Two agents disagree (e.g. anomaly says fault, cal says drift) | Confusing guidance | Orchestrator holds both hypotheses, asks Verifier, escalates with both |
| 13 | Key person leaves / knowledge lost | Slow recovery | Everything written to knowledge base; runbooks generated and reviewed |

## 5. How I would explain this in the interview

### 60-second pitch (English)

"For one payload like MATCH, I would build a ground-based AI agent team with one orchestrator and eight specialist agents that follow the payload lifecycle: requirements, simulation, onboard software and FDIR, ground software, the data pipeline, calibration, anomaly detection and reporting. Onboard, I keep things deterministic: the FPGA does triggering and a small frozen classifier at most, because radiation and resources are tight and we cannot debug from the Moon. The agents work on the ground. They generate simulated training data with Geant4, tune triggers, compress models for the FPGA, run the L0 to L2 pipeline, keep the Hyper-EMG calibration up to date, and watch housekeeping and count rates for anomalies and solar particle events. Every output is checked by a separate verifier agent and every number links to a requirement or a data version. Humans approve anything that touches the spacecraft or released data. It is the same Edge, Middleware, Application pattern I built for SCADA in factories, applied to space."

### 60 วินาที (ไทย)

"สำหรับ payload หนึ่งตัวอย่าง MATCH ผมจะออกแบบทีม AI agent บนภาคพื้นดิน มี orchestrator หนึ่งตัวกับ agent เฉพาะทางแปดตัวตามวงจรชีวิต payload ตั้งแต่ requirement, จำลอง, ซอฟต์แวร์บนยานและ FDIR, ground software, data pipeline, calibration, ตรวจความผิดปกติ และรายงาน บนยานผมให้ทำงานแบบ deterministic คือ FPGA ทำ trigger และโมเดลเล็กที่ freeze แล้วเท่านั้น ส่วน agent อยู่ภาคพื้นดิน มี verifier แยกตรวจทุกผลลัพธ์ ตัวเลขทุกตัวอ้างถึง requirement หรือเวอร์ชันข้อมูล และคนต้องอนุมัติทุกอย่างที่แตะยานหรือข้อมูลที่ปล่อยออกไป เหมือนระบบ SCADA ที่ผมทำในโรงงาน แค่ย้ายมาใช้กับอวกาศ"

### Likely follow-up questions

<details>
<summary>Why not put the agents onboard?</summary>

Radiation, power and compute are tight; LLM output is not deterministic and hard to verify; a wrong onboard action at the Moon cannot be undone quickly. Onboard gets small, verified, bounded logic. The 1.3 s light time to the Moon is short, so ground loops are fine for most decisions; deeper missions would push more autonomy onboard, still rule-bounded.
</details>

<details>
<summary>How do you train models when you have no flight data yet?</summary>

Geant4 simulation of p/α/e across energy and angle, plus ground source data (²⁴¹Am, ²³⁹Pu) and beam tests if available. Add noise, dead strips and pile-up in the synthetic generator. After launch, fine-tune on quiet-time data with physics checks, and keep the rule-based method as fallback.
</details>

<details>
<summary>How would you put a classifier on the FPGA?</summary>

Start from a small MLP or BDT on ΔE per layer, quantization-aware training, convert with an HLS flow such as hls4ml, check LUT/DSP/latency budget, then HIL test with fault injection. Ship it as advisory with a raw-sampling mode so the ground can recheck. 🔶
</details>

<details>
<summary>How do you know the calibration is good?</summary>

R² and resolution per layer, like Table 4 of the ASR 2026 paper (resolution about 2.7–3.7%). Track them over time; if drift passes a limit, the Drift Tracker opens a recalibration task that a human approves.
</details>

<details>
<summary>Which anomaly detection method would you use?</summary>

Start simple: limit checks + Isolation Forest or an autoencoder on housekeeping, change-point detection on count rates. Move to LSTM/Transformer only if the simple ones miss cases. Measure with labelled past anomalies and a false-alarm budget.
</details>

<details>
<summary>What is the biggest risk in your design?</summary>

Trusting an agent's text as fact. I handle it with grounding on the knowledge base, a separate verifier, and human gates. Second risk is data access: the data path from the Chinese data centre to Thailand is not public yet, so the pipeline must work with batch files, not only live streams. 🔶
</details>

<details>
<summary>How does your background fit?</summary>

SCADA and BMS work = telemetry, anomaly alerts and dashboards (Edge → Middleware → Application). Battery/AI BMS = time-series anomaly models. mu Space = payload power. Photodetector research = pulse and charge signals similar to DSSD.
</details>

<details>
<summary>What would you build first in month one?</summary>

The data pipeline skeleton with replay of simulated and ground-test data, plus the Peak Fitter as a tested service. Everything else plugs into those two.
</details>

## 6. Open questions to check before Monday

- 🔶 Real MATCH data rate and packet format (not public)
- 🔶 Who processes MATCH data first: CNSA data centre or NARIT/Mahidol team
- 🔶 Whether the FPGA already runs any ML, or only thresholds and logic
- ✅ Re-check Table 1 and Table 4 numbers against the PDF before quoting
