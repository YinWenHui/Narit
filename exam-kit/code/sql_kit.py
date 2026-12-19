"""sql_kit: slow-query tuning + bitemporal (versioned) calibration helpers, SQLite (added drill round 2, 19 Dec 2026).
explain(con, sql, args)  -> EXPLAIN QUERY PLAN lines (look for SCAN = full scan, SEARCH ... USING INDEX = good)
timed(con, sql, args, n) -> best-of-n seconds + rows
CALIB_DDL / calib_at(con, strip, t_event, known_at=None) -> bitemporal per-strip calibration lookup
retention(...)            -> storage per tier (raw / rollups), bytes per row assumed
Postgres equivalents in comments: EXPLAIN (ANALYZE, BUFFERS); BRIN/btree (channel_id,t); partition DROP."""
import sqlite3, time

def explain(con, sql, args=()):
    return [r[-1] for r in con.execute('EXPLAIN QUERY PLAN ' + sql, args)]

def timed(con, sql, args=(), n=3):
    best = 1e9; rows = None
    for _ in range(n):
        t0 = time.perf_counter(); rows = con.execute(sql, args).fetchall(); best = min(best, time.perf_counter() - t0)
    return best, rows

# Bitemporal: valid time (which events it applies to) x transaction time (when we learned it). Never UPDATE/DELETE rows.
CALIB_DDL = """
CREATE TABLE IF NOT EXISTS strip_calib (
  strip       INTEGER NOT NULL,
  valid_from  TEXT    NOT NULL,              -- event time the calibration applies from (UTC ISO)
  valid_to    TEXT    NOT NULL DEFAULT '9999-12-31',
  recorded_at TEXT    NOT NULL,              -- when this row was entered (transaction time)
  version     TEXT    NOT NULL,              -- e.g. 'v3-retro', links to analysis note / git hash
  gain        REAL    NOT NULL,              -- MeV/ADC
  offset_mev  REAL    NOT NULL,
  PRIMARY KEY (strip, valid_from, recorded_at)
);
CREATE INDEX IF NOT EXISTS ix_calib_lookup ON strip_calib(strip, valid_from, recorded_at);
"""

CALIB_AT_SQL = """
SELECT gain, offset_mev, version FROM strip_calib
WHERE strip = ? AND valid_from <= ? AND ? < valid_to AND recorded_at <= ?
ORDER BY valid_from DESC, recorded_at DESC LIMIT 1"""

def calib_at(con, strip, t_event, known_at=None):
    """Calibration for an event at t_event, as it was known at known_at (default: now = best current)."""
    known_at = known_at or '9999-12-31'
    return con.execute(CALIB_AT_SQL, (strip, t_event, t_event, known_at)).fetchone()

# Event-table version (set-based, for re-processing a whole run):
RECAL_EVENTS_SQL = """
SELECT e.id, e.strip, e.adc,
  (SELECT c.gain*e.adc + c.offset_mev FROM strip_calib c
    WHERE c.strip=e.strip AND c.valid_from<=e.t AND e.t<c.valid_to AND c.recorded_at<=:known
    ORDER BY c.valid_from DESC, c.recorded_at DESC LIMIT 1) AS energy_mev
FROM event e WHERE e.t BETWEEN :t0 AND :t1"""

def retention(channels, rate_hz, years, bytes_per_row=24, tiers=(('raw', 1, 90), ('1min', 60, 730), ('1h', 3600, None)),
              rollup_row_bytes=40):
    """tiers: (name, seconds per row, keep_days or None=forever over `years`). Returns dict name->GB."""
    out = {}
    for name, step, keep in tiers:
        days = keep if keep else years * 365.25
        rows = channels * days * 86400 / (step if name != 'raw' else 1 / rate_hz)
        out[name] = rows * (bytes_per_row if name == 'raw' else rollup_row_bytes) / 1e9
    out['total'] = sum(out.values())
    out['raw_all_years_no_retention'] = channels * rate_hz * 86400 * 365.25 * years * bytes_per_row / 1e9
    return out


GAP_SQL = """
-- per-APID sequence gaps with 14-bit wrap (drill R9.3); needs SQLite >= 3.25 / any PostgreSQL
WITH s AS (
  SELECT apid, epoch, seq, ert,
         LAG(seq) OVER (PARTITION BY apid, epoch ORDER BY ert, seq) AS prev
  FROM packets)
SELECT apid, epoch, prev AS after_seq, seq AS next_seq,
       ((seq - prev + 16384) % 16384) - 1 AS missing
FROM s WHERE prev IS NOT NULL AND ((seq - prev + 16384) % 16384) <> 1
ORDER BY apid, epoch, ert;"""

def gap_report(con):
    """Rows (apid, epoch, after_seq, next_seq, missing). missing = 16383 means a duplicate/replay (diff 0)."""
    return con.execute(GAP_SQL).fetchall()
