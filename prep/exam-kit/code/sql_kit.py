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

# ---- added drill round 12 (19 Dec): rollups that compose, latest-value upsert, document bucket pattern ----
ROLLUP_DDL = """CREATE TABLE IF NOT EXISTS hk_1min(channel TEXT, m INTEGER, n INTEGER, s REAL, ss REAL, mn REAL, mx REAL,
  PRIMARY KEY(channel, m));"""   # store n, sum, sum of squares, min, max -> any coarser avg/std/min/max is exact
ROLLUP_REFRESH_SQL = """INSERT INTO hk_1min
SELECT channel, (t/60)*60, COUNT(*), SUM(value), SUM(value*value), MIN(value), MAX(value) FROM hk
WHERE t >= :t0 AND t < :t1 GROUP BY channel, (t/60)*60
ON CONFLICT(channel, m) DO UPDATE SET n=excluded.n, s=excluded.s, ss=excluded.ss, mn=excluded.mn, mx=excluded.mx"""
# refresh window [now - lateness, now) every run -> late rows are folded in (TimescaleDB continuous aggregate idea)
HOURLY_FROM_ROLLUP_SQL = """SELECT channel, (m/3600)*3600 h, SUM(s)/SUM(n) avg, MIN(mn) mn, MAX(mx) mx,
  SQRT(MAX(SUM(ss)/SUM(n) - (SUM(s)/SUM(n))*(SUM(s)/SUM(n)), 0)) sd FROM hk_1min GROUP BY channel, h"""

LATEST_DDL = "CREATE TABLE IF NOT EXISTS latest(channel TEXT PRIMARY KEY, t REAL, value REAL)"
LATEST_UPSERT_SQL = """INSERT INTO latest VALUES(?,?,?)
ON CONFLICT(channel) DO UPDATE SET t=excluded.t, value=excluded.value WHERE excluded.t > latest.t"""   # out-of-order safe

def bucket_docs(events, seconds=60):
    """Document 'bucket pattern' (MongoDB time-series style): one doc per (detector, minute) with arrays.
    events: iterable of dict(t, det, layer, x, y, adc). Returns list of dicts."""
    from collections import defaultdict
    b = defaultdict(lambda: {'n': 0, 'ev': []})
    for e in events:
        k = (e['det'], int(e['t'] // seconds) * seconds); d = b[k]; d['n'] += 1
        d['ev'].append([round(e['t'] - k[1], 6), e['layer'], e['x'], e['y'], e['adc']])
    return [{'_id': f'{k[0]}:{k[1]}', 'det': k[0], 't0': k[1], 'n': v['n'], 'fields': ['dt', 'layer', 'x', 'y', 'adc'], 'ev': v['ev']}
            for k, v in sorted(b.items())]


# ---------------------------------------------------------------- drill R20 SQL
COMPLETENESS_SQL = """
-- per APID per day: received vs expected from the seq-count span (14-bit wrap handled by an unwrapped seq column)
SELECT apid, day, COUNT(*) AS received, MAX(useq) - MIN(useq) + 1 AS expected,
       ROUND(100.0 * COUNT(*) / (MAX(useq) - MIN(useq) + 1), 2) AS pct
FROM packets GROUP BY apid, day ORDER BY apid, day;"""

RELEASE_GATE_SQL = """
-- publish day D when every APID >= :min_pct complete OR D is older than :max_wait days (then publish flagged)
SELECT day, MIN(pct) AS worst_pct,
       CASE WHEN MIN(pct) >= :min_pct THEN 'release'
            WHEN julianday(:today) - julianday(day) >= :max_wait THEN 'release_flagged'
            ELSE 'hold' END AS decision
FROM (""" + COMPLETENESS_SQL.split('\n', 2)[2].rstrip(';') + """) GROUP BY day ORDER BY day;"""

LINEAGE_SQL = """
-- which published L2 products depend on a bad calibration (strip, version, time range)? walk L2 -> L1 -> calib
WITH bad_l1 AS (
  SELECT DISTINCT l1.l1_id FROM l1 JOIN calib c ON c.calib_id = l1.calib_id
  WHERE c.version = :ver AND c.strip = :strip AND l1.t BETWEEN :t0 AND :t1)
SELECT p.l2_id, p.name, p.published, COUNT(*) AS bad_inputs
FROM l2_inputs i JOIN bad_l1 b ON b.l1_id = i.l1_id JOIN l2 p ON p.l2_id = i.l2_id
GROUP BY p.l2_id ORDER BY p.l2_id;"""


# ---------------------------------------------------------------- drill R23 helpers
def pick_resolution(span_s, max_points=2000, levels=(('raw', 1), ('hk_1min', 60), ('hk_1h', 3600), ('hk_1d', 86400))):
    """Choose the coarsest-needed table so the plot gets <= max_points per channel."""
    for name, step in levels:
        if span_s / step <= max_points: return name, step
    return levels[-1]

STITCH_SQL = """
-- closed minutes from the rollup + the still-open tail straight from raw: dashboard never waits for the refresh job
SELECT m AS t, s / n AS avg, mn, mx, n FROM hk_1min WHERE channel = :ch AND m >= :t0 AND m < :cut
UNION ALL
SELECT (t/60)*60, AVG(value), MIN(value), MAX(value), COUNT(*) FROM hk
 WHERE channel = :ch AND t >= MAX(:t0, :cut) AND t < :t1 GROUP BY (t/60)*60
ORDER BY 1;"""


# ---------------------------------------------------------------- drill R33 SQL
ASOF_SQL = """
-- as-of join: each event gets the latest attitude sample at or before its time (needs INDEX att(t))
SELECT e.id, e.t, a.t AS t_att, a.q0, a.q1, a.q2, a.q3, e.t - a.t AS age
FROM ev e JOIN att a ON a.rowid = (SELECT rowid FROM att WHERE t <= e.t ORDER BY t DESC LIMIT 1)
WHERE e.t BETWEEN :t0 AND :t1;"""
# PostgreSQL: ... CROSS JOIN LATERAL (SELECT * FROM att WHERE t <= e.t ORDER BY t DESC LIMIT 1) a
# DuckDB: ASOF JOIN att a ON e.t >= a.t

ROLLING_Z_SQL = """
-- rolling mean/std over the previous :w rows (excluding current) per channel, z-score in SQL (SQLite >= 3.25)
WITH s AS (
  SELECT channel, t, value,
    AVG(value)        OVER w AS m,
    AVG(value*value)  OVER w AS m2,
    COUNT(*)          OVER w AS n
  FROM hk WINDOW w AS (PARTITION BY channel ORDER BY t ROWS BETWEEN 60 PRECEDING AND 1 PRECEDING))
SELECT channel, t, value, (value - m) / SQRT(MAX(m2 - m*m, 1e-12)) AS z
FROM s WHERE n = 60 AND ABS((value - m) / SQRT(MAX(m2 - m*m, 1e-12))) > :k ORDER BY channel, t;"""


# ---- R40.3: lineage graph + recursive impact query ----
LINEAGE_DDL = """
CREATE TABLE product(id TEXT PRIMARY KEY, level TEXT, day TEXT, code_sha TEXT);
CREATE TABLE lineage(child TEXT, parent TEXT, PRIMARY KEY(child, parent));
"""
# all products downstream of any seed (e.g. calib 'cal:v3'), with depth; UNION dedupes diamonds
AFFECTED_SQL = """
WITH RECURSIVE down(id, depth) AS (
  SELECT child, 1 FROM lineage WHERE parent = :seed
  UNION
  SELECT l.child, d.depth + 1 FROM lineage l JOIN down d ON l.parent = d.id
)
SELECT p.id, p.level, p.day, MIN(d.depth) AS depth
FROM down d JOIN product p ON p.id = d.id
GROUP BY p.id ORDER BY p.level, p.day, p.id;
"""


# ---------------------------------------------------------------- drill R43 SQL
ISLANDS_SQL = """
-- gaps-and-islands: contiguous runs of the same state from 1 Hz status rows (HV on/off, mode)
WITH r AS (
  SELECT t, state,
         ROW_NUMBER() OVER (ORDER BY t) - ROW_NUMBER() OVER (PARTITION BY state ORDER BY t) AS grp,
         t - LAG(t) OVER (ORDER BY t) AS dt
  FROM status),
g AS (SELECT t, state, grp, SUM(CASE WHEN dt > :max_gap THEN 1 ELSE 0 END) OVER (ORDER BY t) AS gap_id FROM r)
SELECT state, MIN(t) AS t_start, MAX(t) AS t_end, COUNT(*) AS n FROM g
GROUP BY state, grp, gap_id ORDER BY t_start;"""

GOOD_EVENTS_NAIVE_SQL = """
SELECT COUNT(*) FROM ev e
WHERE EXISTS (SELECT 1 FROM modes m WHERE m.mode = 'OBS' AND e.t >= m.t0 AND e.t < m.t1)
  AND NOT EXISTS (SELECT 1 FROM badq b WHERE e.t >= b.t0 AND e.t < b.t1);"""

GOOD_EVENTS_RTREE_SQL = """
SELECT COUNT(*) FROM ev e
WHERE EXISTS (SELECT 1 FROM modes_rt m WHERE m.t0 <= e.t AND m.t1 > e.t AND m.id IN (SELECT id FROM modes WHERE mode = 'OBS'))
  AND NOT EXISTS (SELECT 1 FROM badq_rt b WHERE b.t0 <= e.t AND b.t1 > e.t);"""
# R43.2 finding: SQLite R*Tree stores 32-bit floats -> boundaries at t ~ 6e5 s rounded (off-by-one event) and slower here.

GOOD_EVENTS_FAST_SQL = """
-- modes are non-overlapping -> as-of lookup (latest t0 <= t) on INDEX modes(t0); bad intervals may overlap but have a
-- known max duration -> range scan t0 BETWEEN t - :maxdur AND t on INDEX badq(t0)
SELECT COUNT(*) FROM ev e
WHERE (SELECT mode FROM modes m WHERE m.t0 <= e.t AND m.t1 > e.t ORDER BY m.t0 DESC LIMIT 1) = 'OBS'
  AND NOT EXISTS (SELECT 1 FROM badq b WHERE b.t0 BETWEEN e.t - :maxdur AND e.t AND b.t1 > e.t);"""

P95_SQL = """
-- exact per-day p95 without a percentile function (SQLite): rank within day, pick ceil(0.95 n)-th
WITH r AS (SELECT day, v, ROW_NUMBER() OVER (PARTITION BY day ORDER BY v) AS k, COUNT(*) OVER (PARTITION BY day) AS n FROM m)
SELECT day, v AS p95 FROM r WHERE k = CAST(0.95 * n + 0.999999 AS INT) ORDER BY day;"""
# PostgreSQL: percentile_disc(0.95) WITHIN GROUP (ORDER BY v); DuckDB: quantile_disc(v, 0.95)


# ---------------------------------------------------------------- drill R53 SQL
DAILY_MV_DDL = """
CREATE TABLE ev(id INTEGER PRIMARY KEY, t REAL, layer INT, e REAL);
CREATE TABLE daily(day INT, layer INT, n INT, s REAL, PRIMARY KEY(day, layer));
-- incremental materialised view: triggers keep daily counts/sums exact on INSERT, DELETE and UPDATE (late data, reprocessing)
CREATE TRIGGER ev_ai AFTER INSERT ON ev BEGIN
  INSERT INTO daily VALUES (CAST(NEW.t/86400 AS INT), NEW.layer, 1, NEW.e)
  ON CONFLICT(day, layer) DO UPDATE SET n = n + 1, s = s + excluded.s; END;
CREATE TRIGGER ev_ad AFTER DELETE ON ev BEGIN
  UPDATE daily SET n = n - 1, s = s - OLD.e WHERE day = CAST(OLD.t/86400 AS INT) AND layer = OLD.layer; END;
CREATE TRIGGER ev_au AFTER UPDATE OF t, layer, e ON ev BEGIN
  UPDATE daily SET n = n - 1, s = s - OLD.e WHERE day = CAST(OLD.t/86400 AS INT) AND layer = OLD.layer;
  INSERT INTO daily VALUES (CAST(NEW.t/86400 AS INT), NEW.layer, 1, NEW.e)
  ON CONFLICT(day, layer) DO UPDATE SET n = n + 1, s = s + excluded.s; END;"""

TOPN_WINDOW_SQL = """
SELECT day, layer, strip, n FROM (
  SELECT day, layer, strip, n, ROW_NUMBER() OVER (PARTITION BY day, layer ORDER BY n DESC, strip) AS rk
  FROM (SELECT CAST(t/86400 AS INT) day, layer, strip, COUNT(*) n FROM hits GROUP BY 1, 2, 3))
WHERE rk <= :k ORDER BY day, layer, n DESC, strip;"""

TOPN_CORRELATED_SQL = """
WITH c AS (SELECT CAST(t/86400 AS INT) day, layer, strip, COUNT(*) n FROM hits GROUP BY 1, 2, 3)
SELECT day, layer, strip, n FROM c a
WHERE (SELECT COUNT(*) FROM c b WHERE b.day = a.day AND b.layer = a.layer AND (b.n > a.n OR (b.n = a.n AND b.strip < a.strip))) < :k
ORDER BY day, layer, n DESC, strip;"""


# ---- R63: mergeable log-histogram quantiles, planner stats (ANALYZE), bitmap distinct rollup ----
import math as _m

def log_bin(x, lo=1e-3, bins_per_decade=50):
    """Log-spaced bin index (relative bin width ~ 10^(1/50)-1 = 4.7 %)."""
    return int(_m.floor(bins_per_decade * _m.log10(max(x, lo) / lo)))

def bin_value(k, lo=1e-3, bins_per_decade=50):
    return lo * 10 ** ((k + 0.5) / bins_per_decade)

HIST_DDL = "CREATE TABLE lat_hist(hour INT, bin INT, n INT, PRIMARY KEY(hour, bin)) WITHOUT ROWID"
HIST_Q_SQL = """
WITH h AS (SELECT bin, SUM(n) n FROM lat_hist WHERE hour BETWEEN :h0 AND :h1 GROUP BY bin),
c AS (SELECT bin, SUM(n) OVER (ORDER BY bin) cum, SUM(n) OVER () tot FROM h)
SELECT MIN(bin) FROM c WHERE cum >= :q * tot
"""

def plan(db, sql, params=()):
    return [r[3] for r in db.execute('EXPLAIN QUERY PLAN ' + sql, params)]

BITMAP_SQL_NOTE = ("SQLite has no bitmap type: store a daily bitset BLOB/INT per layer and OR in Python, "
                   "or PostgreSQL bit(n) with bit_or() aggregate; COUNT(DISTINCT) per day is not additive.")

def bitset(ids, n_bits):
    b = 0
    for i in ids: b |= 1 << int(i)
    return b.to_bytes((n_bits + 7) // 8, 'little')

def bitset_or_count(blobs):
    v = 0
    for b in blobs: v |= int.from_bytes(b, 'little')
    return bin(v).count('1')


# ---- R73: FTS5 logbook search, write-skew on mode schedule, long (EAV) vs wide HK ----
FTS_DDL = """
CREATE TABLE logbook(id INTEGER PRIMARY KEY, t TEXT, author TEXT, body TEXT);
CREATE VIRTUAL TABLE logbook_fts USING fts5(body, content='logbook', content_rowid='id', tokenize='porter');
CREATE TRIGGER logbook_ai AFTER INSERT ON logbook BEGIN
  INSERT INTO logbook_fts(rowid, body) VALUES (new.id, new.body); END;
"""
FTS_SEARCH_SQL = """SELECT l.id, l.t, bm25(logbook_fts) AS score FROM logbook_fts
  JOIN logbook l ON l.id = logbook_fts.rowid WHERE logbook_fts MATCH :q ORDER BY score LIMIT :k"""

SCHED_DDL = "CREATE TABLE sched(id INTEGER PRIMARY KEY, mode TEXT, t0 REAL, t1 REAL, who TEXT)"
OVERLAP_SQL = "SELECT COUNT(*) FROM sched WHERE t0 < :t1 AND :t0 < t1"

def book_mode(path, who, mode, t0, t1, immediate=True, pause=0.05):
    """Check-then-insert. immediate=True takes the write lock BEFORE the check (BEGIN IMMEDIATE) ->
    no write skew. PostgreSQL: EXCLUDE USING gist (tstzrange(t0,t1) WITH &&) or SERIALIZABLE."""
    import time as _t
    db = sqlite3.connect(path, timeout=5, isolation_level=None)
    if immediate is not None: db.execute('BEGIN IMMEDIATE' if immediate else 'BEGIN DEFERRED')   # None = autocommit (like READ COMMITTED app code)
    n = db.execute(OVERLAP_SQL, {'t0': t0, 't1': t1}).fetchone()[0]
    _t.sleep(pause)                                   # operator think time / app latency
    if n:
        if db.in_transaction: db.execute('ROLLBACK')
        db.close(); return False
    try:
        db.execute('INSERT INTO sched(mode,t0,t1,who) VALUES (?,?,?,?)', (mode, t0, t1, who))
        if db.in_transaction: db.execute('COMMIT')
        ok = True
    except sqlite3.OperationalError:                  # deferred: lock upgrade conflict (SQLITE_BUSY)
        if db.in_transaction: db.execute('ROLLBACK')
        ok = False
    db.close(); return ok
