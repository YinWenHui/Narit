"""stream_kit: back-end streaming patterns, stdlib only (added drill round 3, 19 Dec 2026).
WatermarkWindows  event-time tumbling windows + watermark (max_event_time - allowed_lateness); late data -> corrections
TxConsumer        at-least-once delivery made effectively-once: data + consumer offset committed in ONE DB transaction
keyset_page       cursor pagination (WHERE (t,id) > cursor) instead of OFFSET
minmax_decimate   keep min+max per bucket so spikes survive downsampling (<= max_points)
TokenBucket       rate limiter for an ingest/query API
Mention the production names: Kafka/Redpanda (log + offsets), Flink/Spark watermarks, Postgres, FastAPI."""
import math, sqlite3, time
from collections import defaultdict

class WatermarkWindows:
    def __init__(self, width_s=60, lateness_s=120):
        self.w, self.L = width_s, lateness_s
        self.open = defaultdict(lambda: [0, 0.0, math.inf, -math.inf])   # win -> [n, sum, min, max]
        self.closed = {}; self.corrections = []; self.max_t = -math.inf
    def watermark(self): return self.max_t - self.L
    def add(self, t, v):
        self.max_t = max(self.max_t, t); win = int(t // self.w) * self.w
        if win in self.closed:                         # too late: window already emitted -> correction record
            n, s, lo, hi = self.closed[win]; self.closed[win] = [n + 1, s + v, min(lo, v), max(hi, v)]
            self.corrections.append((win, t, v)); return
        a = self.open[win]; a[0] += 1; a[1] += v; a[2] = min(a[2], v); a[3] = max(a[3], v)
        wm = self.watermark()
        for k in [k for k in self.open if k + self.w <= wm]:   # window end passed watermark -> emit
            self.closed[k] = self.open.pop(k)
    def flush(self):
        for k in list(self.open): self.closed[k] = self.open.pop(k)
        return {k: (n, s / n, lo, hi) for k, (n, s, lo, hi) in sorted(self.closed.items())}

class TxConsumer:
    """Consume (offset, channel, t, value) from a log. Store rows + last offset atomically. Restart resumes at offset+1."""
    def __init__(self, con: sqlite3.Connection, group='ingest'):
        self.con, self.g = con, group
        con.executescript("""CREATE TABLE IF NOT EXISTS hk(channel TEXT, t REAL, value REAL, PRIMARY KEY(channel,t));
                             CREATE TABLE IF NOT EXISTS consumer_offset(grp TEXT PRIMARY KEY, off INTEGER);""")
    def committed(self):
        r = self.con.execute('SELECT off FROM consumer_offset WHERE grp=?', (self.g,)).fetchone(); return r[0] if r else -1
    def process(self, log, batch=100, crash_after=None):
        start = self.committed() + 1; done = 0
        for i in range(start, len(log), batch):
            chunk = log[i:i + batch]
            with self.con:                             # one transaction: data + offset
                self.con.executemany('INSERT OR IGNORE INTO hk VALUES(?,?,?)', [r[1:] for r in chunk])
                if crash_after is not None and done + len(chunk) > crash_after:
                    raise RuntimeError('simulated crash before commit')   # rollback: neither rows nor offset saved
                self.con.execute('INSERT INTO consumer_offset VALUES(?,?) ON CONFLICT(grp) DO UPDATE SET off=excluded.off',
                                 (self.g, chunk[-1][0]))
            done += len(chunk)
        return done

def keyset_page(con, table, channel, after=(-1e18, -1), limit=500):
    """Returns rows + next cursor. Needs index (channel, t, rowid). O(log n) per page; OFFSET is O(offset)."""
    rows = con.execute(f'SELECT t, rowid, value FROM {table} WHERE channel=? AND (t, rowid) > (?, ?) ORDER BY t, rowid LIMIT ?',
                       (channel, after[0], after[1], limit)).fetchall()
    return rows, ((rows[-1][0], rows[-1][1]) if rows else None)

def minmax_decimate(t, y, max_points=2000):
    """Keep first, min, max (time-ordered) per bucket -> <= max_points; preserves spikes (plain averaging hides them)."""
    n = len(y)
    if n <= max_points: return list(t), list(y)
    nb = max_points // 2; step = n / nb; ot, oy = [], []
    for b in range(nb):
        i0, i1 = int(b * step), int((b + 1) * step)
        seg = range(i0, i1); imin = min(seg, key=y.__getitem__); imax = max(seg, key=y.__getitem__)
        for i in sorted({imin, imax}): ot.append(t[i]); oy.append(y[i])
    return ot, oy

class TokenBucket:
    def __init__(self, rate_per_s, burst): self.r, self.cap, self.tok, self.ts = rate_per_s, burst, burst, None
    def allow(self, now=None):
        now = time.monotonic() if now is None else now
        if self.ts is not None: self.tok = min(self.cap, self.tok + (now - self.ts) * self.r)
        self.ts = now
        if self.tok >= 1: self.tok -= 1; return True
        return False                                 # -> HTTP 429 + Retry-After


def downlink_plan(packets, budget_bytes, now=0.0):
    """Choose what to send in one pass (drill R6.2). packets: dicts(id, size, prio, deadline, t).
    Rule: drop expired (deadline < now); then highest prio first, within prio earliest deadline,
    then oldest t (FIFO). Greedy fill; a packet that does not fit is skipped, smaller ones may still go.
    O(n log n) via heapq. Returns (sent_ids, kept_ids, expired_ids, used_bytes)."""
    import heapq
    expired = [p['id'] for p in packets if p['deadline'] < now]
    h = [(-p['prio'], p['deadline'], p['t'], p['id'], p['size']) for p in packets if p['deadline'] >= now]
    heapq.heapify(h); sent, kept, used = [], [], 0
    while h:
        _, _, _, pid, sz = heapq.heappop(h)
        if used + sz <= budget_bytes: sent.append(pid); used += sz
        else: kept.append(pid)
    return sent, kept, expired, used


# ---------------------------------------------------------------- bank batch 4 (2026-12-19)
class ConflatingQueue:
    """Per-client queue for live views: keeps only the LATEST value per key (channel). A slow WebSocket/SSE client
    gets current state, never an unbounded backlog. Backlog <= number of keys. (Archive consumers must NOT conflate.)"""
    def __init__(self): self.d = {}; self.max_backlog = 0; self.conflated = 0
    def put(self, key, value):
        if key in self.d: self.conflated += 1; del self.d[key]
        self.d[key] = value; self.max_backlog = max(self.max_backlog, len(self.d))
    def drain(self): items = list(self.d.items()); self.d.clear(); return items

class HistQuantile:
    """Streaming quantile with fixed memory: fixed-bin histogram over [lo, hi) + under/overflow counters.
    Error <= one bin width inside the range. (Production alternatives: t-digest, HDR histogram, DDSketch.)"""
    def __init__(self, lo, hi, bins=1000):
        import numpy as _np
        self.np, self.lo, self.hi, self.bins = _np, lo, hi, bins; self.c = _np.zeros(bins, _np.int64); self.under = self.over = 0
    def add_many(self, x):
        x = self.np.asarray(x, float); self.under += int((x < self.lo).sum()); self.over += int((x >= self.hi).sum())
        self.c += self.np.histogram(x, bins=self.bins, range=(self.lo, self.hi))[0]
    def quantile(self, q):
        n = self.under + self.c.sum() + self.over; target = q * n - self.under
        if target <= 0: return self.lo
        cum = self.np.cumsum(self.c); i = int(self.np.searchsorted(cum, target))
        if i >= self.bins: return self.hi
        w = (self.hi - self.lo) / self.bins; prev = cum[i - 1] if i else 0
        return self.lo + w * (i + (target - prev) / max(self.c[i], 1))

class AlertSuppressor:
    """Repeat-alert suppression per (channel, rule): emit the first alert, then suppress repeats for window_s,
    BUT always emit on severity escalation and on CLEAR (a CLEAR ends the episode). Counts suppressed alerts."""
    RANK = {'INFO': 0, 'WARN': 1, 'CRIT': 2}
    def __init__(self, window_s=300): self.w = window_s; self.last = {}; self.suppressed = 0
    def emit(self, t, channel, rule, sev):
        k = (channel, rule); prev = self.last.get(k)
        if sev == 'CLEAR':
            if prev is None: return False
            del self.last[k]; return True
        if prev is None or self.RANK[sev] > self.RANK[prev[1]] or t - prev[0] >= self.w:
            self.last[k] = (t, sev); return True
        self.suppressed += 1; return False


# ---------------------------------------------------------------- drill R13 helpers
class MicroBatcher:
    """Bounded queue + micro-batch writer (drill R13.1). Flush when `max_rows` collected or oldest row waited
    `max_wait_s`. put() returns False when the queue is full -> caller applies backpressure (slow/stop the
    reader, never drop silently). write_fn(rows) does ONE transaction per batch."""
    def __init__(self, write_fn, max_rows=500, max_wait_s=0.2, capacity=50_000):
        self.w, self.n, self.wait, self.cap = write_fn, max_rows, max_wait_s, capacity
        self.buf, self.t0, self.rejected, self.batches, self.max_lat = [], None, 0, 0, 0.0
    def put(self, row, now):
        if len(self.buf) >= self.cap: self.rejected += 1; return False
        if not self.buf: self.t0 = now
        self.buf.append(row)
        if len(self.buf) >= self.n or now - self.t0 >= self.wait: self.flush(now)
        return True
    def tick(self, now):
        if self.buf and now - self.t0 >= self.wait: self.flush(now)
    def flush(self, now):
        if not self.buf: return
        self.max_lat = max(self.max_lat, now - self.t0); self.w(self.buf); self.batches += 1; self.buf = []

class ResumableEventLog:
    """SSE/WebSocket resume (drill R13.3): server keeps the last `keep` events with monotonically increasing ids.
    Client reconnects with Last-Event-ID. If still in the buffer -> replay missed events; if too old ->
    ('resync', None): client must reload a snapshot (REST) then subscribe from snapshot's id (HTTP 409/410)."""
    def __init__(self, keep=1000): self.keep = keep; self.buf = []; self.next_id = 1
    def append(self, data):
        self.buf.append((self.next_id, data)); self.next_id += 1
        if len(self.buf) > self.keep: self.buf.pop(0)
        return self.next_id - 1
    def resume(self, last_id):
        if last_id is None: return 'live', []
        if not self.buf or last_id >= self.buf[-1][0]: return 'ok', []
        if last_id < self.buf[0][0] - 1: return 'resync', None
        return 'ok', [e for e in self.buf if e[0] > last_id]

def publish_version(con, table, version):
    """Atomic switch of the served calibration/processing version (drill R13.2): readers query the VIEW
    `<table>_current`; the switch is one transaction, so a reader sees all-old or all-new, never mixed."""
    with con:
        con.execute("CREATE TABLE IF NOT EXISTS served(tbl TEXT PRIMARY KEY, version TEXT)")
        con.execute("INSERT INTO served VALUES (?, ?) ON CONFLICT(tbl) DO UPDATE SET version = excluded.version", (table, version))
        con.execute(f"DROP VIEW IF EXISTS {table}_current")
        con.execute(f"CREATE VIEW {table}_current AS SELECT d.* FROM {table} d JOIN served s "
                    f"ON s.tbl = '{table}' AND d.version = s.version")


# ---------------------------------------------------------------- bank batch 5 (2026-12-19)
class ReorderBuffer:
    """Emit packets in sequence order. Out-of-order arrivals wait; if the oldest buffered item has waited > timeout_s,
    the missing seqs are declared ('GAP', first, last) and emission continues. A packet arriving after its gap was
    declared is emitted as ('LATE', seq) so the archive can still store it (live view ignores it)."""
    def __init__(self, timeout_s=2.0): self.T = timeout_s; self.next = None; self.buf = {}
    def _drain(self):
        out = []
        while self.next in self.buf: self.buf.pop(self.next); out.append(self.next); self.next += 1
        return out
    def _timeout(self, now):
        out = []
        while self.buf and now - min(self.buf.values()) > self.T:
            first = min(self.buf); out.append(('GAP', self.next, first - 1)); self.next = first; out += self._drain()
        return out
    def push(self, now, seq):
        if self.next is None: self.next = seq
        out = self._timeout(now)
        if seq < self.next: return out + [('LATE', seq)]
        self.buf.setdefault(seq, now); return out + self._drain()
    def flush(self, now): return self._timeout(now + 1e18)

class DedupeCache:
    """Bounded-memory duplicate filter (LRU of recent keys). Catches replays within the last max_keys items;
    older replays slip through -> keep a UNIQUE key in the database as the backstop."""
    def __init__(self, max_keys=100000):
        from collections import OrderedDict
        self.d = OrderedDict(); self.n = max_keys
    def __len__(self): return len(self.d)
    def first_seen(self, key):
        if key in self.d: self.d.move_to_end(key); return False
        self.d[key] = None
        if len(self.d) > self.n: self.d.popitem(last=False)
        return True

def backoff_schedule(base=0.5, cap=30.0, n=10, seed=None):
    """Reconnect delays with exponential backoff + full jitter: d_i = U(0, min(cap, base * 2^i))."""
    import random
    r = random.Random(seed); return [r.uniform(0, min(cap, base * 2 ** i)) for i in range(n)]

class EwmaRate:
    """Event-rate estimate from irregular timestamps: r <- r*exp(-dt/tau) + 1/tau at each event (time-decayed counter).
    Unbiased for a steady Poisson rate; responds to a step with time constant tau."""
    def __init__(self, tau_s=5.0): self.tau = tau_s; self.r = 0.0; self.t = None
    def update(self, t):
        if self.t is not None: self.r *= math.exp(-(t - self.t) / self.tau)
        self.r += 1 / self.tau; self.t = t; return self.r


# ---------------------------------------------------------------- telecommand verification (drill R16.3)
class TcVerifier:
    """PUS-style TC verification: each TC (unique id) expects ACCEPT within t_acc and EXEC within t_exe.
    Missing report -> retry the SAME id (receiver must dedupe by id, so a retry never executes twice),
    up to max_retry, then FAILED. States: SENT, ACCEPTED, DONE, REJECTED, FAILED."""
    def __init__(self, send_fn, t_acc=5.0, t_exe=30.0, max_retry=2):
        self.send, self.ta, self.te, self.mr = send_fn, t_acc, t_exe, max_retry; self.tc = {}
    def submit(self, tc_id, cmd, now):
        self.tc[tc_id] = dict(cmd=cmd, state='SENT', t=now, tries=1); self.send(tc_id, cmd)
    def report(self, tc_id, kind, now, ok=True):
        c = self.tc.get(tc_id)
        if c is None or c['state'] in ('DONE', 'REJECTED', 'FAILED'): return   # late/duplicate report: ignore
        if not ok: c['state'] = 'REJECTED'; return
        if kind == 'accept' and c['state'] == 'SENT': c['state'] = 'ACCEPTED'; c['t'] = now
        elif kind == 'exec': c['state'] = 'DONE'                                 # exec implies accepted
    def tick(self, now):
        for i, c in self.tc.items():
            lim = self.ta if c['state'] == 'SENT' else self.te if c['state'] == 'ACCEPTED' else None
            if lim is None or now - c['t'] < lim: continue
            if c['tries'] > self.mr: c['state'] = 'FAILED'; continue
            c['tries'] += 1; c['t'] = now; c['state'] = 'SENT'; self.send(i, c['cmd'])
    def states(self): return {i: (c['state'], c['tries']) for i, c in self.tc.items()}

# ---- added drill round 24 (19 Dec): API contracts, idempotency keys, resilient client ----
def schema_compat(old, new, direction='response'):
    """old/new: dict field -> (type, required bool). Returns BREAKING changes for existing clients.
    direction='response' (server -> client, e.g. GET /telemetry): breaking = field removed/renamed or type changed;
      adding fields (even always-present ones) is safe, clients ignore unknown fields.
    direction='request' (client -> server, e.g. POST /ingest): breaking = new required field, optional -> required,
      type changed; removing a field is safe only if the server ignores unknown fields (say so)."""
    br = []
    for f, (t, req) in old.items():
        if f not in new:
            if direction == 'response': br.append(f'removed/renamed {f}')
        elif new[f][0] != t: br.append(f'type change {f}: {t}->{new[f][0]}')
        elif direction == 'request' and new[f][1] and not req: br.append(f'now required {f}')
    if direction == 'request':
        br += [f'new REQUIRED field {f}' for f, (t, req) in new.items() if f not in old and req]
    return br

class IdempotentIngest:
    """POST /ingest with Idempotency-Key header. Same key + same body -> same stored response (no second insert);
    same key + DIFFERENT body -> 422 (client bug). Key + rows written in ONE transaction."""
    def __init__(self, con):
        import sqlite3; self.con = con
        con.executescript("""CREATE TABLE IF NOT EXISTS idem(key TEXT PRIMARY KEY, body_hash TEXT, status INT, resp TEXT, t REAL);
                             CREATE TABLE IF NOT EXISTS hk(channel TEXT, t REAL, value REAL);""")
    def post(self, key, rows):
        import hashlib, json
        h = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
        with self.con:
            r = self.con.execute('SELECT body_hash, status, resp FROM idem WHERE key=?', (key,)).fetchone()
            if r: return (r[1], r[2]) if r[0] == h else (422, 'key reused with different body')
            self.con.executemany('INSERT INTO hk VALUES(?,?,?)', rows)
            resp = json.dumps({'inserted': len(rows)})
            self.con.execute('INSERT INTO idem VALUES(?,?,?,?,strftime("%s","now"))', (key, h, 201, resp))
        return 201, resp

class CircuitBreaker:
    """closed -> (fail_threshold consecutive failures) -> open (fail fast) -> after reset_s -> half-open (1 trial) -> closed/open."""
    def __init__(self, fail_threshold=5, reset_s=30.0):
        self.th, self.reset, self.state, self.fails, self.opened = fail_threshold, reset_s, 'closed', 0, None
    def call(self, fn, now):
        if self.state == 'open':
            if now - self.opened < self.reset: return 'fast-fail'
            self.state = 'half-open'
        ok = fn(now)
        if ok: self.state, self.fails = 'closed', 0; return 'ok'
        self.fails += 1
        if self.state == 'half-open' or self.fails >= self.th: self.state, self.opened = 'open', now
        return 'fail'

def backoff_delays(n, base=0.5, cap=60.0, seed=0):
    """Exponential backoff with full jitter: delay_k = U(0, min(cap, base*2^k))."""
    import random; r = random.Random(seed); return [r.uniform(0, min(cap, base * 2 ** k)) for k in range(n)]

# ---- added drill round 34 (20 Dec): optimistic concurrency, transactional outbox, embargo/role access ----
class AlertStore:
    """Alerts with a version column (ETag). update(id, expected_version, **fields) succeeds only if nobody changed it since
    the client read it (HTTP If-Match -> 412 Precondition Failed otherwise). Prevents lost updates between operators."""
    def __init__(self, con):
        self.con = con; con.execute('CREATE TABLE IF NOT EXISTS alert(id INTEGER PRIMARY KEY, state TEXT, note TEXT, ver INT DEFAULT 1)')
    def get(self, i): return self.con.execute('SELECT id, state, note, ver FROM alert WHERE id=?', (i,)).fetchone()
    def update(self, i, expected_ver, **f):
        sets = ', '.join(f'{k}=?' for k in f)
        with self.con:
            cur = self.con.execute(f'UPDATE alert SET {sets}, ver=ver+1 WHERE id=? AND ver=?', (*f.values(), i, expected_ver))
        return 200 if cur.rowcount == 1 else 412

class Outbox:
    """Transactional outbox: write the alert row AND an outbox message in ONE transaction; a relay publishes outbox rows
    later and marks them sent. Crash between publish and mark -> re-publish (at-least-once) -> consumer dedupes by msg id."""
    def __init__(self, con):
        self.con = con
        con.executescript("""CREATE TABLE IF NOT EXISTS alert2(id INTEGER PRIMARY KEY, ch TEXT, v REAL);
          CREATE TABLE IF NOT EXISTS outbox(msg_id INTEGER PRIMARY KEY, payload TEXT, sent INT DEFAULT 0);""")
    def raise_alert(self, ch, v, crash_before_commit=False):
        import json
        with self.con:
            cur = self.con.execute('INSERT INTO alert2(ch, v) VALUES(?,?)', (ch, v))
            self.con.execute('INSERT INTO outbox(payload) VALUES(?)', (json.dumps({'alert_id': cur.lastrowid, 'ch': ch, 'v': v}),))
            if crash_before_commit: raise RuntimeError('crash')
    def relay(self, publish, crash_after_publish_at=None):
        rows = self.con.execute('SELECT msg_id, payload FROM outbox WHERE sent=0 ORDER BY msg_id').fetchall()
        for k, (mid, p) in enumerate(rows):
            publish(mid, p)
            if crash_after_publish_at is not None and k == crash_after_publish_at: raise RuntimeError('relay crash')
            with self.con: self.con.execute('UPDATE outbox SET sent=1 WHERE msg_id=?', (mid,))

EMBARGO_SQL = """
-- role-based, time-embargoed view of L2 products (row-level security idea; in PostgreSQL use RLS policies)
SELECT p.* FROM product p
WHERE :role = 'narit_team'
   OR (:role = 'partner' AND p.partner_share = 1)
   OR (:role = 'public' AND p.level >= 2 AND julianday(:now) - julianday(p.t_end) >= :embargo_days)"""


# ---- R44: single-flight cache, slow-consumer fan-out, lease job queue ----
import threading as _th, collections as _co, time as _time

class SingleFlightCache:
    """TTL cache; on miss/expiry only ONE caller computes, others wait (single-flight).
    stale_while_revalidate=True: after expiry serve old value and refresh in background."""
    def __init__(self, fn, ttl, swr=False):
        self.fn, self.ttl, self.swr = fn, ttl, swr
        self.val, self.t, self.calls = None, -1e18, 0
        self.lock, self.busy = _th.Lock(), None
    def _compute(self):
        v = self.fn(); self.calls += 1
        with self.lock: self.val, self.t, ev, self.busy = v, _time.monotonic(), self.busy, None
        ev.set()
    def get(self):
        with self.lock:
            fresh = _time.monotonic() - self.t < self.ttl
            if fresh: return self.val
            have_old = self.val is not None
            if self.busy is None:
                self.busy = _th.Event(); ev = self.busy; mine = True
            else:
                ev = self.busy; mine = False
        if self.swr and have_old:
            if mine: _th.Thread(target=self._compute, daemon=True).start()
            return self.val
        if mine: self._compute()
        else: ev.wait()
        return self.val


class Broadcaster:
    """Fan-out with a bounded queue per client. A slow client loses the oldest messages
    (counted) and gets a 'resync' marker; fast clients never wait for it."""
    def __init__(self, maxlen=100):
        self.q, self.drops, self.maxlen = {}, _co.Counter(), maxlen
    def subscribe(self, cid): self.q[cid] = _co.deque(maxlen=self.maxlen); self.resync = getattr(self, 'resync', set())
    def publish(self, msg):
        for cid, q in self.q.items():
            if len(q) == self.maxlen: self.drops[cid] += 1; self.resync.add(cid)   # deque drops oldest
            q.append(msg)
    def drain(self, cid, n=None):
        q = self.q[cid]; out = []
        if cid in self.resync: out.append('RESYNC'); self.resync.discard(cid)   # client must reload snapshot
        while q and (n is None or len(out) < n): out.append(q.popleft())
        return out


LEASE_DDL = """CREATE TABLE job(id INTEGER PRIMARY KEY, payload TEXT, state TEXT DEFAULT 'ready',
  lease_until REAL DEFAULT 0, worker TEXT, attempts INT DEFAULT 0, done_by TEXT);"""

def lease_job(db, worker, now, lease_s, max_attempts=3):
    """Atomically claim one job: ready, or running with an expired lease. SQLite >= 3.35 RETURNING.
    (PostgreSQL: SELECT ... FOR UPDATE SKIP LOCKED.)"""
    r = db.execute("""UPDATE job SET state='running', lease_until=?, worker=?, attempts=attempts+1
        WHERE id = (SELECT id FROM job WHERE (state='ready' OR (state='running' AND lease_until < ?))
                    AND attempts < ? ORDER BY id LIMIT 1)
        RETURNING id, attempts""", (now + lease_s, worker, now, max_attempts)).fetchone()
    db.commit(); return r

def heartbeat(db, jid, worker, now, lease_s):
    n = db.execute("UPDATE job SET lease_until=? WHERE id=? AND worker=? AND state='running'",
                   (now + lease_s, jid, worker)).rowcount
    db.commit(); return n == 1          # False -> lease lost, stop work

def complete_job(db, jid, worker):
    """Fenced completion: only the current lease holder may complete."""
    n = db.execute("UPDATE job SET state='done', done_by=? WHERE id=? AND worker=? AND state='running'",
                   (worker, jid, worker)).rowcount
    db.commit(); return n == 1


# ---- R54: expand/contract migration, deficit round robin, trace span breakdown ----
MIGRATION_STEPS = [
    # expand: additive only, old app keeps working
    ("expand", "ALTER TABLE hk ADD COLUMN hv_volts REAL"),
    ("dual-write", "-- new app writes hv AND hv_volts; trigger covers old app writers"),
    ("trigger", """CREATE TRIGGER hk_sync AFTER INSERT ON hk WHEN NEW.hv_volts IS NULL
                   BEGIN UPDATE hk SET hv_volts = NEW.hv * 0.1 WHERE rowid = NEW.rowid; END"""),
    ("backfill", "UPDATE hk SET hv_volts = hv * 0.1 WHERE hv_volts IS NULL AND rowid BETWEEN :a AND :b"),
    ("switch-reads", "-- deploy app v2 reading hv_volts; verify counts/checksums"),
    ("contract", "-- after all v1 clients gone: DROP TRIGGER hk_sync; ALTER TABLE hk DROP COLUMN hv"),
]


def drr(queues, quantum, cost=lambda item: 1, rounds=None):
    """Deficit round robin over per-tenant queues {tenant: [items]}. quantum: {tenant: weight}
    (work units per round). Returns served order [(tenant, item)]."""
    import collections
    q = {k: collections.deque(v) for k, v in queues.items()}; deficit = {k: 0.0 for k in q}; out = []
    r = 0
    while any(q.values()) and (rounds is None or r < rounds):
        for k in q:
            if not q[k]: deficit[k] = 0; continue
            deficit[k] += quantum[k]
            while q[k] and cost(q[k][0]) <= deficit[k]:
                it = q[k].popleft(); deficit[k] -= cost(it); out.append((k, it))
        r += 1
    return out


def span_breakdown(spans):
    """spans: DataFrame [trace_id, span, parent, start, end]. Self time = duration minus children
    (union of child intervals). Returns per-span p50/p95 of self time and share of root p95 traces."""
    import pandas as pd
    d = spans.copy(); d['dur'] = d['end'] - d['start']
    def child_cover(row):
        ch = d[(d.trace_id == row.trace_id) & (d.parent == row.span)][['start', 'end']].sort_values('start').values
        tot, cur_s, cur_e = 0.0, None, None
        for s, e in ch:
            if cur_e is None or s > cur_e:
                if cur_e is not None: tot += cur_e - cur_s
                cur_s, cur_e = s, e
            else: cur_e = max(cur_e, e)
        return tot + ((cur_e - cur_s) if cur_e is not None else 0)
    d['self'] = d['dur'] - d.apply(child_cover, axis=1)
    root = d[d.parent.isna()].set_index('trace_id')['dur']
    slow = root[root >= root.quantile(0.95)].index
    agg = d.groupby('span')['self'].quantile([0.5, 0.95]).unstack().rename(columns={0.5: 'p50', 0.95: 'p95'})
    agg['share_in_slow'] = d[d.trace_id.isin(slow)].groupby('span')['self'].sum() / root[slow].sum()
    return agg.sort_values('share_in_slow', ascending=False)

# --- drill R64 (back end cycle 7): queue sizing, hedged requests, optimistic concurrency ---
def erlang_c(lam, mu, c):
    """M/M/c: lam arrivals/s, mu = 1/mean service s, c servers. Returns (rho, P(wait), mean wait s, wait quantile fn).
    P(W > t) = Pw * exp(-(c*mu - lam) t). rho >= 1 -> unstable (returns None)."""
    a = lam / mu; rho = a / c
    if rho >= 1: return None
    s = sum(a**k / math.factorial(k) for k in range(c)); top = a**c / math.factorial(c) / (1 - rho)
    pw = top / (s + top); wq = pw / (c * mu - lam)
    q = lambda p: 0.0 if p <= 1 - pw else math.log(pw / (1 - p)) / (c * mu - lam)
    return rho, pw, wq, q

def min_servers(lam, mu, p, t_max):
    """Smallest c so the p-quantile of queue wait <= t_max."""
    c = max(1, math.ceil(lam / mu))
    while True:
        r = erlang_c(lam, mu, c)
        if r and r[3](p) <= t_max: return c, r
        c += 1

def hedge_latency(samples, hedge_after, rng):
    """Hedged request: send a 2nd copy if the 1st is not back after hedge_after; take the first answer.
    samples: function(n)->latencies. Returns (latencies, extra load fraction)."""
    import numpy as np
    a = samples(20000); b = samples(20000)
    hedged = a > hedge_after
    out = np.where(hedged, np.minimum(a, hedge_after + b), a)
    return out, hedged.mean()

def cas_update(con, table, key, expected_version, **cols):
    """Optimistic concurrency: UPDATE ... SET ..., version = version+1 WHERE id=? AND version=?.
    Returns True if applied, False if someone else changed it (caller re-reads, merges, retries -> HTTP 409/412)."""
    sets = ', '.join(f'{k} = ?' for k in cols) + ', version = version + 1'
    cur = con.execute(f'UPDATE {table} SET {sets} WHERE id = ? AND version = ?', (*cols.values(), key, expected_version))
    return cur.rowcount == 1

def minmax_decimate_np(t, y, max_points=2000):
    """Vectorised min-max decimation (R68 fix: pure-Python version takes ~1 s on 8.6 M pts). Returns (t, y) arrays."""
    import numpy as np
    y = np.asarray(y); t = np.asarray(t); n = len(y); nb = max_points // 2
    if n <= max_points: return t, y
    edges = np.linspace(0, n, nb + 1).astype(int)
    imin = np.minimum.reduceat(y, edges[:-1]); imax = np.maximum.reduceat(y, edges[:-1])
    # argmin/argmax per bucket via a padded reshape when buckets are equal, else fallback loop on edges
    am = np.array([s + y[s:e].argmin() for s, e in zip(edges[:-1], edges[1:])]) if n % nb else edges[:-1] + y.reshape(nb, -1).argmin(1)
    aM = np.array([s + y[s:e].argmax() for s, e in zip(edges[:-1], edges[1:])]) if n % nb else edges[:-1] + y.reshape(nb, -1).argmax(1)
    idx = np.unique(np.r_[am, aM]); return t[idx], y[idx]

# --- drill R74 (back end cycle 8): retry amplification + budget, consistent hashing, adaptive concurrency (AIMD) ---
def retry_amplification(layers_retries, p_fail):
    """Worst-case and expected backend calls per user request when each layer retries independently.
    layers_retries: retries per layer (attempts = r+1). With a dead backend (p_fail=1) calls = prod(r+1)."""
    from math import prod
    worst = prod(r + 1 for r in layers_retries)
    exp = 1.0
    for r in layers_retries:                     # expected attempts at this layer given each attempt fails w.p. q
        q = p_fail; exp *= sum(q ** k for k in range(r + 1)); p_fail = q ** (r + 1)
    return worst, exp

class RetryBudget:
    """Token-bucket retry budget (gRPC/Finagle style): each success deposits ratio tokens; a retry costs 1 token.
    Caps retries at ~ratio of traffic, so a dead backend sees ~(1+ratio)x load, not prod(r+1)x."""
    def __init__(self, ratio=0.1, min_tokens=10): self.ratio, self.tok, self.cap = ratio, float(min_tokens), float(min_tokens) * 10
    def on_success(self): self.tok = min(self.cap, self.tok + self.ratio)
    def try_retry(self):
        if self.tok >= 1: self.tok -= 1; return True
        return False

class HashRing:
    """Consistent hashing with virtual nodes (md5). get(key) -> node. Adding a node moves ~1/(n+1) of keys."""
    def __init__(self, nodes, vnodes=100):
        import bisect, hashlib
        self._b, self._h = bisect, (lambda s: int(hashlib.md5(s.encode()).hexdigest()[:16], 16))
        self.ring = sorted((self._h(f'{n}#{i}'), n) for n in nodes for i in range(vnodes)); self.keys = [k for k, _ in self.ring]
    def get(self, key):
        i = self._b.bisect(self.keys, self._h(str(key))) % len(self.ring); return self.ring[i][1]

def aimd_limit(latency_fn, arrivals, limit0=10, lmin=1, lmax=200, target_lat=0.2, inc=1, dec=0.9):
    """Adaptive concurrency limit (AIMD on latency): each tick, admit up to limit; if observed latency > target -> limit*=dec
    else limit+=inc. latency_fn(inflight, t) -> latency s. Returns arrays (limit, latency, rejected) per tick."""
    import numpy as np
    L = limit0; out = []
    for t, a in enumerate(arrivals):
        adm = min(a, int(L)); lat = latency_fn(adm, t); rej = a - adm
        L = max(lmin, L * dec) if lat > target_lat else min(lmax, L + inc)
        out.append((L, lat, rej))
    return np.array(out)
