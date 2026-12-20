# Telescope / observatory data pipeline (images → catalogue → alerts)

**Actors:** astronomers, night operators, public outreach, archive users

## 1. Requirements and assumptions
- Functional: ingest → validate → archive raw → process/calibrate → store → query/visualise → alert → distribute.
- Non-functional: no silent data loss, reprocessable, traceable (raw file + calib version + software version on every product), secure.
- ASSUMED numbers (not given in the question): rate=0.02, event_bytes=33554432, hk_bytes_s=200, downlink_kbps=100000, pass_h=24, retention_y=10

## 2. Architecture (Edge → Middleware → Application)
```mermaid
flowchart LR
  subgraph E[Edge]
    E0["CCD/CMOS camera + controller, FITS writer …"]
    E1["weather + dome sensors, scheduler"]
    E2["edge PC - quick-look, focus/seeing metric, …"]
    E0 --> E1
    E1 --> E2
  end
  subgraph M[Middleware]
    M0["file transfer with checksum to data centre"]
    M1["raw archive"]
    M2["calibration - bias, dark, flat → reduced …"]
    M3["astrometry + photometry → source catalogue DB"]
    M0 --> M1
    M1 --> M2
    M2 --> M3
  end
  subgraph A[Application]
    A0["transient / variable-star detection + alerts"]
    A1["light-curve + period tools"]
    A2["web archive + API, outreach pages"]
    A0 --> A1
    A1 --> A2
  end
  E2 -->|link / network| M0
  M3 --> A0
  A2 -.commands, thresholds, models.-> E0
```

| layer | components | key decisions |
|---|---|---|
| Edge | CCD/CMOS camera + controller, FITS writer with header (WCS, exposure, filter); weather + dome sensors, scheduler; edge PC: quick-look, focus/seeing metric, compression | do as little as possible onboard, but enough to fit the downlink and protect the instrument |
| Middleware | file transfer with checksum to data centre; raw archive (FITS, immutable); calibration: bias, dark, flat → reduced frames; astrometry + photometry → source catalogue DB | idempotent ingest, raw is immutable, versioned calibration |
| Application | transient / variable-star detection + alerts; light-curve + period tools (astro_kit); web archive + API, outreach pages | separate HK monitoring from science products; AI only with fallback rules |

## 3. Sizing (computed)
- generated: 0.02 events/s × 33554432 B + HK 200 B/s = 671 kB/s = 5370 kbit/s
- per day: 58 GB; per year: 21.2 TB; archive for 10 y (×2 copies): 423 TB
- downlink: 100000 kbit/s × 24 h/day = 1.08 TB/day → generated/downlink = 0.05
- fits with 95 % margin (keep ≥ 30 % for SEP storms and retransmits)

## 4. Failure modes (FMEA-lite)
| failure | detection + mitigation |
|---|---|
| clouds / bad seeing | quality flags from FWHM + sky level; skip frames automatically |
| disk full at site | ring buffer + priority transfer; alert at 80 % |
| wrong FITS header | schema validation on ingest; reject to quarantine |
| network outage to site | local store-and-forward; checksum on resume |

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