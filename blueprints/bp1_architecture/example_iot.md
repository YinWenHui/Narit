# Smart facility / factory monitoring (OT → IT), SCADA-style

**Actors:** operators, maintenance, energy manager, management dashboards

## 1. Requirements and assumptions
- Functional: ingest → validate → archive raw → process/calibrate → store → query/visualise → alert → distribute.
- Non-functional: no silent data loss, reprocessable, traceable (raw file + calib version + software version on every product), secure.
- ASSUMED numbers (not given in the question): rate=50, event_bytes=32, hk_bytes_s=0, downlink_kbps=10000, pass_h=24, retention_y=5

## 2. Architecture (Edge → Middleware → Application)
```mermaid
flowchart LR
  subgraph E[Edge]
    E0["PLCs / meters / sensors"]
    E1["edge gateway - polling, buffering, local …"]
    E0 --> E1
  end
  subgraph M[Middleware]
    M0["SCADA / historian"]
    M1["MQTT or OPC UA pub/sub to IT network"]
    M2["ETL to SQL warehouse"]
    M0 --> M1
    M1 --> M2
  end
  subgraph A[Application]
    A0["dashboards"]
    A1["anomaly detection + predictive maintenance"]
    A2["work-order automation"]
    A0 --> A1
    A1 --> A2
  end
  E1 -->|link / network| M0
  M2 --> A0
  A2 -.commands, thresholds, models.-> E0
```

| layer | components | key decisions |
|---|---|---|
| Edge | PLCs / meters / sensors (Modbus, BACnet, OPC UA); edge gateway: polling, buffering, local alarms | do as little as possible onboard, but enough to fit the downlink and protect the instrument |
| Middleware | SCADA / historian (time-series); MQTT or OPC UA pub/sub to IT network (DMZ); ETL to SQL warehouse | idempotent ingest, raw is immutable, versioned calibration |
| Application | dashboards (Power BI / web); anomaly detection + predictive maintenance; work-order automation | separate HK monitoring from science products; AI only with fallback rules |

## 3. Sizing (computed)
- generated: 50 events/s × 32 B + HK 0 B/s = 1.6 kB/s = 12.8 kbit/s
- per day: 138 MB; per year: 50.5 GB; archive for 5 y (×2 copies): 505 GB
- downlink: 10000 kbit/s × 24 h/day = 108 GB/day → generated/downlink = 0.00
- fits with 100 % margin (keep ≥ 30 % for SEP storms and retransmits)

## 4. Failure modes (FMEA-lite)
| failure | detection + mitigation |
|---|---|
| gateway offline | store-and-forward buffer, watchdog |
| clock skew between sites | NTP/PTP, store UTC |
| OT network attack | IEC 62443 zones/conduits, DMZ, read-only data diode where needed |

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
I split the system into Edge, Middleware and Application. The edge reduces and protects data (the link has
margin), the middleware guarantees nothing is lost or silently changed (CRC, sequence counters, immutable raw,
versioned calibration), and the application turns data into decisions (dashboards, AI anomaly detection with
FDIR, science products). Every number marked ASSUMED should be replaced by the ICD value.