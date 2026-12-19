-- B2 schema, PostgreSQL 13+ (tested on 16). TIMESTAMPTZ everywhere (store UTC).
-- Optional TimescaleDB lines are commented: use them if the extension exists.
CREATE TABLE IF NOT EXISTS channel (
  id SMALLINT PRIMARY KEY, name TEXT UNIQUE NOT NULL, unit TEXT, lo REAL, hi REAL, subsystem TEXT);
CREATE TABLE IF NOT EXISTS hk_sample (
  channel_id SMALLINT NOT NULL REFERENCES channel(id), t TIMESTAMPTZ NOT NULL, value REAL,
  q_flag SMALLINT NOT NULL DEFAULT 0,
  PRIMARY KEY (channel_id, t));
-- BRIN = tiny index for append-only time-ordered data (good for years of HK)
CREATE INDEX IF NOT EXISTS ix_hk_t_brin ON hk_sample USING BRIN (t);
-- SELECT create_hypertable('hk_sample', 't', chunk_time_interval => INTERVAL '1 day');   -- TimescaleDB
-- Plain-PG alternative: PARTITION BY RANGE (t) with one partition per month.
CREATE TABLE IF NOT EXISTS calib (
  version INT PRIMARY KEY, gain REAL NOT NULL, "offset" REAL NOT NULL, valid_from TIMESTAMPTZ NOT NULL, note TEXT);
CREATE TABLE IF NOT EXISTS event (
  id BIGSERIAL PRIMARY KEY, t TIMESTAMPTZ NOT NULL, layer SMALLINT, strip_x SMALLINT, strip_y SMALLINT,
  adc INT, energy_mev REAL, calib_version INT REFERENCES calib(version));
CREATE INDEX IF NOT EXISTS ix_event_t ON event(t);
CREATE INDEX IF NOT EXISTS ix_event_strip ON event(strip_x, strip_y);
CREATE TABLE IF NOT EXISTS packet_log (
  apid SMALLINT, seq INT, t_recv TIMESTAMPTZ, crc_ok BOOLEAN, gap_before INT,
  PRIMARY KEY (apid, seq, t_recv));
CREATE TABLE IF NOT EXISTS alert (
  id BIGSERIAL PRIMARY KEY, t TIMESTAMPTZ, channel_id SMALLINT REFERENCES channel(id), value REAL,
  rule TEXT, severity TEXT CHECK (severity IN ('info','warning','critical')), ack_by TEXT, ack_t TIMESTAMPTZ);
CREATE INDEX IF NOT EXISTS ix_alert_t ON alert(t);
CREATE TABLE IF NOT EXISTS hk_5min (
  channel_id SMALLINT, bucket TIMESTAMPTZ, n INT, vmin REAL, vavg REAL, vmax REAL, PRIMARY KEY (channel_id, bucket));
-- MSSQL notes: TIMESTAMPTZ -> DATETIME2(3) (UTC by convention), BIGSERIAL -> BIGINT IDENTITY, BRIN -> clustered index on (channel_id,t)
-- or a columnstore index for events; date_trunc -> DATETRUNC (SQL Server 2022) or DATEADD(hour, DATEDIFF(hour,0,t),0).
