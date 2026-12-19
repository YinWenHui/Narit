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
