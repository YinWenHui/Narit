-- B2 schema, SQLite 3.35+ (time = INTEGER unix seconds UTC). Mirrors schema_postgres.sql.
-- Narrow (long) HK table: one row per sample -> scales to thousands of channels without ALTER TABLE.
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS channel (
  id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, unit TEXT, lo REAL, hi REAL, subsystem TEXT);
CREATE TABLE IF NOT EXISTS hk_sample (
  channel_id INTEGER NOT NULL REFERENCES channel(id), t INTEGER NOT NULL, value REAL,
  q_flag INTEGER NOT NULL DEFAULT 0,                 -- 0 ok, 1 suspect, 2 bad (CRC/limit/manual)
  PRIMARY KEY (channel_id, t)) WITHOUT ROWID;        -- idempotent ingest: re-sending a packet = no duplicate
CREATE INDEX IF NOT EXISTS ix_hk_t ON hk_sample(t);
CREATE TABLE IF NOT EXISTS calib (
  version INTEGER PRIMARY KEY, gain REAL NOT NULL, offset REAL NOT NULL, valid_from INTEGER NOT NULL, note TEXT);
CREATE TABLE IF NOT EXISTS event (
  id INTEGER PRIMARY KEY, t REAL NOT NULL, layer INTEGER, strip_x INTEGER, strip_y INTEGER,
  adc INTEGER, energy_mev REAL, calib_version INTEGER REFERENCES calib(version));
CREATE INDEX IF NOT EXISTS ix_event_t ON event(t);
CREATE INDEX IF NOT EXISTS ix_event_strip ON event(strip_x, strip_y);
CREATE TABLE IF NOT EXISTS packet_log (
  apid INTEGER, seq INTEGER, t_recv INTEGER, crc_ok INTEGER, gap_before INTEGER,
  PRIMARY KEY (apid, seq, t_recv));
CREATE TABLE IF NOT EXISTS alert (
  id INTEGER PRIMARY KEY, t INTEGER, channel_id INTEGER REFERENCES channel(id), value REAL,
  rule TEXT, severity TEXT CHECK (severity IN ('info','warning','critical')), ack_by TEXT, ack_t INTEGER);
CREATE INDEX IF NOT EXISTS ix_alert_t ON alert(t);
-- downsampled table for long-range dashboards (retention: keep raw 30 d, 5-min aggregates forever)
CREATE TABLE IF NOT EXISTS hk_5min (
  channel_id INTEGER, bucket INTEGER, n INTEGER, vmin REAL, vavg REAL, vmax REAL, PRIMARY KEY (channel_id, bucket));
