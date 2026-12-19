"""B2 query bank: each query = (id, question it answers, sql for SQLite, sql for PostgreSQL).
Only time functions differ, so queries are written once with two helpers:
  B(col, seconds) -> time bucket expression     E(expr) -> interval/difference in seconds
Printed by `python db.py --print` (also written to queries_sqlite.sql / queries_postgres.sql)."""

class Dialect:
    def __init__(self, name): self.name = name
    def B(self, col, sec):
        if self.name == "sqlite": return f"(CAST({col} AS INTEGER)/{sec})*{sec}"
        unit = {60: "minute", 3600: "hour", 86400: "day"}.get(sec)
        return f"date_trunc('{unit}', {col})" if unit else f"to_timestamp(floor(extract(epoch from {col})/{sec})*{sec})"
    def E(self, expr): return expr if self.name == "sqlite" else f"extract(epoch from ({expr}))"
    def P(self): return "?" if self.name == "sqlite" else "%s"


def Q(d: Dialect):
    B, E = d.B, d.E
    return [
("Q01", "Latest value per channel (dashboard tiles)", f"""
SELECT c.name, s.value, s.t FROM (
  SELECT channel_id, value, t, ROW_NUMBER() OVER (PARTITION BY channel_id ORDER BY t DESC) rn FROM hk_sample) s
JOIN channel c ON c.id = s.channel_id WHERE rn = 1 ORDER BY c.name"""),
("Q02", "Hourly min/avg/max/count per channel", f"""
SELECT c.name, {B('s.t', 3600)} AS hour, COUNT(*) n, MIN(value) vmin, ROUND(CAST(AVG(value) AS NUMERIC), 3) vavg, MAX(value) vmax
FROM hk_sample s JOIN channel c ON c.id = s.channel_id
GROUP BY c.name, {B('s.t', 3600)} ORDER BY c.name, hour"""),
("Q03", "Out-of-limit samples (join to limits table)", """
SELECT c.name, s.t, s.value, c.lo, c.hi FROM hk_sample s JOIN channel c ON c.id = s.channel_id
WHERE s.value < c.lo OR s.value > c.hi ORDER BY s.t"""),
("Q04", "Out-of-limit EPISODES (gaps-and-islands): start, end, length, worst value", """
WITH f AS (SELECT s.channel_id, s.t, s.value, CASE WHEN s.value < c.lo OR s.value > c.hi THEN 1 ELSE 0 END ool
           FROM hk_sample s JOIN channel c ON c.id = s.channel_id),
g AS (SELECT *, ROW_NUMBER() OVER (PARTITION BY channel_id ORDER BY t)
              - ROW_NUMBER() OVER (PARTITION BY channel_id, ool ORDER BY t) grp FROM f)
SELECT c.name, MIN(g.t) t_start, MAX(g.t) t_end, COUNT(*) n, MIN(g.value) vmin, MAX(g.value) vmax
FROM g JOIN channel c ON c.id = g.channel_id WHERE ool = 1 GROUP BY c.name, grp ORDER BY t_start"""),
("Q05", "Data gaps (missing samples): gap > 2x cadence", f"""
SELECT * FROM (SELECT channel_id, t, {E('t - LAG(t) OVER (PARTITION BY channel_id ORDER BY t)')} AS dt_s FROM hk_sample) x
WHERE dt_s > 20 ORDER BY t"""),
("Q06", "Rolling 1 h mean (window over 360 rows at 10 s cadence)", """
SELECT t, value, AVG(value) OVER (ORDER BY t ROWS BETWEEN 359 PRECEDING AND CURRENT ROW) AS mean_1h
FROM hk_sample WHERE channel_id = 1 ORDER BY t LIMIT 5 OFFSET 3000"""),
("Q07", "Rolling z-score outliers |z|>6 vs trailing 30-sample stats (spikes, dips, bursts)", """
WITH w AS (SELECT channel_id, t, value,
   AVG(value) OVER r m, AVG(value*value) OVER r m2, COUNT(*) OVER r k FROM hk_sample
   WINDOW r AS (PARTITION BY channel_id ORDER BY t ROWS BETWEEN 30 PRECEDING AND 1 PRECEDING))
SELECT c.name, w.t, w.value, ROUND(CAST((w.value - m) / sqrt(m2 - m*m) AS NUMERIC), 1) z
FROM w JOIN channel c ON c.id = w.channel_id
WHERE k >= 20 AND m2 - m*m > 1e-9 AND abs(w.value - m) / sqrt(m2 - m*m) > 6 ORDER BY w.t"""),
("Q08", "Stuck sensor: >=20 identical consecutive samples", """
WITH f AS (SELECT channel_id, t, value, CASE WHEN value = LAG(value) OVER (PARTITION BY channel_id ORDER BY t) THEN 1 ELSE 0 END same
           FROM hk_sample),
g AS (SELECT *, ROW_NUMBER() OVER (PARTITION BY channel_id ORDER BY t)
              - ROW_NUMBER() OVER (PARTITION BY channel_id, same ORDER BY t) grp FROM f)
SELECT c.name, MIN(g.t) t_start, MAX(g.t) t_end, COUNT(*) + 1 n, MIN(g.value) value
FROM g JOIN channel c ON c.id = g.channel_id WHERE same = 1 GROUP BY c.name, grp HAVING COUNT(*) >= 19 ORDER BY t_start"""),
("Q09", "Pivot narrow -> wide (one row per time, one column per channel)", """
SELECT t,
  MAX(CASE WHEN channel_id = 1 THEN value END) temp_det_C,
  MAX(CASE WHEN channel_id = 3 THEN value END) bus_V,
  MAX(CASE WHEN channel_id = 6 THEN value END) count_rate
FROM hk_sample GROUP BY t ORDER BY t LIMIT 3"""),
("Q10", "Event count rate per minute + SEP onset (rate > 3x first-hour baseline for >=3 min)", f"""
WITH r AS (SELECT {B('t', 60)} AS minute, COUNT(*) n FROM event GROUP BY {B('t', 60)}),
b AS (SELECT AVG(n) base FROM r WHERE minute < (SELECT MIN(minute) FROM r) + {"3600" if d.name == "sqlite" else "INTERVAL '1 hour'"}),
f AS (SELECT r.minute, r.n, CASE WHEN r.n > 3 * b.base THEN 1 ELSE 0 END hi FROM r, b),
g AS (SELECT *, ROW_NUMBER() OVER (ORDER BY minute) - ROW_NUMBER() OVER (PARTITION BY hi ORDER BY minute) grp FROM f)
SELECT MIN(minute) onset, MAX(minute) last_high, COUNT(*) minutes, MAX(n) peak_per_min FROM g
WHERE hi = 1 GROUP BY grp HAVING COUNT(*) >= 3 ORDER BY onset"""),
("Q11", "Energy histogram, 0.5 MeV bins", """
SELECT FLOOR(energy_mev / 0.5) * 0.5 AS e_lo, COUNT(*) n FROM event GROUP BY FLOOR(energy_mev / 0.5) ORDER BY e_lo LIMIT 12"""),
("Q12", "Hot strips (noisy channel candidates): top 5 (x,y) by count", """
SELECT strip_x, strip_y, COUNT(*) n FROM event GROUP BY strip_x, strip_y ORDER BY n DESC, strip_x, strip_y LIMIT 5"""),
("Q13", "Re-calibrate with the calibration version valid at event time", """
SELECT e.id, e.adc, c.version, ROUND(CAST(c.gain * e.adc + c.offset AS NUMERIC), 4) e_mev
FROM event e JOIN calib c ON c.version = (SELECT MAX(version) FROM calib WHERE valid_from <= e.t)
ORDER BY e.id LIMIT 5""".replace("c.offset", "c.offset" if d.name == "sqlite" else 'c."offset"')),
("Q14", "Packet quality per APID: count, CRC errors, lost packets", f"""
SELECT apid, COUNT(*) packets, SUM(CASE WHEN crc_ok {'= 1' if d.name == 'sqlite' else ''} THEN 0 ELSE 1 END) crc_bad, SUM(gap_before) lost
FROM packet_log GROUP BY apid"""),
("Q15", "Hourly Pearson r current_A vs temp_elec_C (a sudden change in r = broken relationship)", f"""
SELECT {B('a.t', 3600)} AS hr, COUNT(*) n,
  ROUND(CAST((AVG(a.value*b.value) - AVG(a.value)*AVG(b.value)) /
   sqrt((AVG(a.value*a.value) - AVG(a.value)*AVG(a.value)) * (AVG(b.value*b.value) - AVG(b.value)*AVG(b.value))) AS NUMERIC), 3) r
FROM hk_sample a JOIN hk_sample b ON a.t = b.t AND b.channel_id = 2
WHERE a.channel_id = 4 GROUP BY {B('a.t', 3600)} ORDER BY hr LIMIT 24"""),
("Q16", "Downsample into hk_5min (retention job; idempotent upsert)", f"""
INSERT INTO hk_5min (channel_id, bucket, n, vmin, vavg, vmax)
SELECT channel_id, {B('t', 300)}, COUNT(*), MIN(value), AVG(value), MAX(value) FROM hk_sample GROUP BY channel_id, {B('t', 300)}
ON CONFLICT (channel_id, bucket) DO UPDATE SET n = excluded.n, vmin = excluded.vmin, vavg = excluded.vavg, vmax = excluded.vmax"""),
("Q17", "Unacknowledged alerts by channel and severity", """
SELECT c.name, a.severity, COUNT(*) n, MIN(a.t) first_t, MAX(a.t) last_t FROM alert a JOIN channel c ON c.id = a.channel_id
WHERE a.ack_by IS NULL GROUP BY c.name, a.severity ORDER BY n DESC"""),
]
