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
