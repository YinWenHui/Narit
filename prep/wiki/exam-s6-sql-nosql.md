---
type: topic
tags: [narit, exam, sql, nosql, database, rank-6]
sources: [p-job286, kit-pipeline]
updated: 2026-12-19
---
# S6 SQL / NoSQL for telemetry + events (rank 6, score 24)
Links: [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-s3-pipeline]]
JD req 4: "develop and manage SQL or NoSQL databases" ‹V› [p-job286]. Code: `pipeline_kit.py` (SQLite schema + 7 queries, tested).

## Schema (portable SQL; MSSQL notes in brackets)
```sql
CREATE TABLE channel (id INT PRIMARY KEY, name VARCHAR(64) UNIQUE, unit VARCHAR(16), lo REAL, hi REAL, subsystem VARCHAR(32));
CREATE TABLE hk_value (t TIMESTAMP NOT NULL, channel_id INT REFERENCES channel(id), value REAL, q_flag SMALLINT DEFAULT 0,
                       PRIMARY KEY (channel_id, t));            -- long/narrow: one row per sample [MSSQL: DATETIME2(3)]
CREATE TABLE event (id BIGINT PRIMARY KEY, t TIMESTAMP, layer SMALLINT, strip_x SMALLINT, strip_y SMALLINT,
                    adc INT, energy_mev REAL, calib_version INT, pid VARCHAR(8));
CREATE INDEX ix_event_t ON event(t);
CREATE TABLE calib (version INT PRIMARY KEY, gain REAL, offset REAL, valid_from TIMESTAMP, note TEXT);
CREATE TABLE alert (id BIGINT PRIMARY KEY, t TIMESTAMP, channel_id INT, value REAL, rule VARCHAR(64), ack_by VARCHAR(32), ack_t TIMESTAMP);
CREATE TABLE packet_log (apid INT, seq INT, t TIMESTAMP, crc_ok BIT, gap_before INT, PRIMARY KEY (apid, seq, t));
```
Wide table (t, temp, bus_V, …) = simple for few channels; long/narrow (t, channel, value) = scales to thousands of channels, easy to add channels. Mention both, pick narrow for HK ‹G›.

## Query bank (tested in SQLite where marked ✓)
```sql
-- 1 out-of-limit samples ✓(pattern)
SELECT v.t, c.name, v.value FROM hk_value v JOIN channel c ON c.id=v.channel_id WHERE v.value < c.lo OR v.value > c.hi;
-- 2 per-minute stats ✓
SELECT t/60 AS minute, COUNT(*) n, AVG(temp_C), MAX(temp_C), MIN(bus_V) FROM hk GROUP BY minute;
--   [MSSQL] GROUP BY DATEADD(minute, DATEDIFF(minute,0,t),0)   [Postgres] date_trunc('minute', t)  [Timescale] time_bucket('1 minute', t)
-- 3 rolling average (window function) ✓
SELECT t, AVG(temp_C) OVER (ORDER BY t ROWS BETWEEN 9 PRECEDING AND CURRENT ROW) AS t10 FROM hk;
-- 4 z-score outliers with CTE ✓
WITH s AS (SELECT AVG(temp_C) m, STDEV(temp_C) sd FROM hk)          -- SQLite: compute var manually (see kit)
SELECT t, temp_C, (temp_C-m)/sd AS z FROM hk, s WHERE ABS(temp_C-m)/sd > 3;
-- 5 data gaps (missing seconds) using LAG
SELECT t, t - LAG(t) OVER (ORDER BY t) AS dt FROM hk ORDER BY t;     -- then WHERE dt > 1 in outer query
-- 6 energy histogram ✓
SELECT ROUND(energy_mev,1) AS e_bin, COUNT(*) FROM event GROUP BY e_bin ORDER BY e_bin;
-- 7 hottest strips (hot-channel detection) ✓
SELECT strip_x, strip_y, COUNT(*) n FROM event GROUP BY strip_x, strip_y ORDER BY n DESC;
-- 8 lost packets per APID ✓
SELECT apid, COUNT(*) packets, SUM(1-crc_ok) crc_bad, SUM(gap_before) lost FROM packet_log GROUP BY apid;
-- 9 latest value per channel
SELECT channel_id, value, t FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY channel_id ORDER BY t DESC) rn FROM hk_value) x WHERE rn=1;
-- 10 apply calibration version valid at event time
SELECT e.id, c.gain*e.adc + c.offset AS e_mev FROM event e JOIN calib c
  ON c.version = (SELECT MAX(version) FROM calib WHERE valid_from <= e.t);
```

## NoSQL patterns ‹G›
- Document (MongoDB): one doc per packet/event `{t, apid, seq, hk:{temp_C, bus_V}, flags:[...]}`; flexible schema while ICD changes; index on t. Time-series collections in MongoDB ≥5.0.
  `db.hk.find({t:{$gte:ISODate("2027-01-01")}, "hk.temp_C":{$gt:30}})` · `db.event.aggregate([{$bucket:{groupBy:"$energy_mev", boundaries:[5,5.1,5.2,5.3,5.4,5.5,5.6]}}])`
- Time-series DB (InfluxDB/TimescaleDB): measurement=hk, tags=channel/subsystem, field=value; retention + downsampling policies.
- Key-value (Redis): latest value cache for live dashboard, pub/sub for alerts.
- Columnar files (Parquet) + DuckDB/Spark: big event archives, reprocessing.
Choose: SQL when relations/consistency (calib, alerts, metadata); time-series DB for high-rate HK; document store when schema evolves; object storage for raw L0.

## Practice
Q. Design the DB for MATCH ground data and justify SQL vs NoSQL. A: hybrid: raw L0 files (immutable, checksummed) + TimescaleDB/PostgreSQL for HK (narrow table, time partition) + event table/Parquet for science + relational calib/alerts/packet_log; NoSQL only if schema changes often or very high write rate. Indices on time; retention policy; backups.
Q. Find periods where temp rose > 2 °C within 60 s. A: `SELECT t FROM (SELECT t, temp_C - LAG(temp_C,60) OVER (ORDER BY t) d FROM hk) x WHERE d > 2;`

## Gaps-and-islands (runs of out-of-limit), tested SQLite 2026-12-19 ‹V› [kit-pipeline]
```sql
WITH f AS (SELECT t,temp,(temp>30) ool FROM hk),
g AS (SELECT t,temp,ool,t-ROW_NUMBER() OVER (PARTITION BY ool ORDER BY t) grp FROM f)
SELECT MIN(t),MAX(t),COUNT(*),MAX(temp) FROM g WHERE ool=1 GROUP BY grp HAVING COUNT(*)>=2;
```
