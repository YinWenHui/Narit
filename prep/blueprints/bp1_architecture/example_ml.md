# AI/ML platform for mission data (train → validate → deploy → monitor)

**Actors:** data scientists, mission engineers, operators

## 1. Requirements and assumptions
- Functional: ingest → validate → archive raw → process/calibrate → store → query/visualise → alert → distribute.
- Non-functional: no silent data loss, reprocessable, traceable (raw file + calib version + software version on every product), secure.
- ASSUMED numbers (not given in the question): rate=10, event_bytes=256, hk_bytes_s=64, downlink_kbps=50, pass_h=8, retention_y=5

## 2. Architecture (Edge → Middleware → Application)
```mermaid
flowchart LR
  subgraph E[Edge]
    E0["onboard or edge inference - quantised model"]
  end
  subgraph M[Middleware]
    M0["feature store / curated datasets from L1 DB"]
    M1["experiment tracking + model registry"]
    M2["CI - unit tests, data validation, …"]
    M0 --> M1
    M1 --> M2
  end
  subgraph A[Application]
    A0["batch + streaming scoring service"]
    A1["drift monitoring, alarm budget, human review …"]
    A2["retraining trigger, model card, uplink package"]
    A0 --> A1
    A1 --> A2
  end
  E0 -->|link / network| M0
  M2 --> A0
  A2 -.commands, thresholds, models.-> E0
```

| layer | components | key decisions |
|---|---|---|
| Edge | onboard or edge inference: quantised model (int8), fixed thresholds, watchdog fallback to rules | do as little as possible onboard, but enough to fit the downlink and protect the instrument |
| Middleware | feature store / curated datasets from L1 DB; experiment tracking + model registry (e.g. MLflow, ASSUMED); CI: unit tests, data validation, reproducible training (pinned seeds, versions) | idempotent ingest, raw is immutable, versioned calibration |
| Application | batch + streaming scoring service; drift monitoring, alarm budget, human review UI; retraining trigger, model card, uplink package | separate HK monitoring from science products; AI only with fallback rules |

## 3. Sizing (computed)
- generated: 10 events/s × 256 B + HK 64 B/s = 2.62 kB/s = 20.99 kbit/s
- per day: 227 MB; per year: 82.8 GB; archive for 5 y (×2 copies): 828 GB
- downlink: 50 kbit/s × 8 h/day = 180 MB/day → generated/downlink = 1.26
- **does not fit** (×1.3): reduce onboard: histograms instead of raw events, zero suppression, prescale low-energy triggers, lossless compression (~2×, ASSUMED), priority queue

## 4. Failure modes (FMEA-lite)
| failure | detection + mitigation |
|---|---|
| data drift (new mission phase) | monitor input stats; shadow-mode new model before switching |
| label scarcity | unsupervised + semi-supervised; operator feedback loop |
| model false alarms | threshold on validation FA/day; fusion with rules |
| onboard radiation bit-flips in weights | checksums, TMR on critical params, reload from ROM |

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
data ~1.3×), the middleware guarantees nothing is lost or silently changed (CRC, sequence counters, immutable
raw, versioned calibration), and the application turns data into decisions (dashboards, AI anomaly detection
with FDIR, science products). Every number marked ASSUMED should be replaced by the ICD value.