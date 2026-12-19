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
