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