"""R44 back end cycle 5 (harder): cache stampede, slow SSE consumer, lease-based job queue."""
from _drill import *
import threading, time, sqlite3
from stream_kit import SingleFlightCache, Broadcaster, LEASE_DDL, lease_job, heartbeat, complete_job

@drill('R44.1', '200 dashboards hit an expensive quicklook query when cache expires')
def r1():
    calls = {'n': 0}
    def slow():
        calls['n'] += 1; time.sleep(0.2); return 'png'
    # naive: check-then-compute without lock
    cache = {'v': None}
    def naive():
        if cache['v'] is None:
            v = slow(); cache['v'] = v
        return cache['v']
    def storm(f):
        th = [threading.Thread(target=f) for _ in range(200)]; t0 = time.perf_counter()
        [x.start() for x in th]; [x.join() for x in th]; return time.perf_counter() - t0
    storm(naive); naive_calls = calls['n']
    calls['n'] = 0; sf = SingleFlightCache(slow, ttl=60); d1 = storm(sf.get); sf_calls = calls['n']
    sf.t -= 120   # expire; stale-while-revalidate
    calls['n'] = 0; sw = SingleFlightCache(slow, ttl=60, swr=True); sw.val, sw.t = 'old', time.monotonic() - 120
    d2 = storm(sw.get); time.sleep(0.3)
    print(f'naive: {naive_calls} DB queries; single-flight: {sf_calls} query, wall {d1:.2f} s; '
          f'SWR: {calls["n"]} background query, wall {d2:.2f} s (served stale instantly)')
    assert naive_calls > 50 and sf_calls == 1 and calls['n'] == 1 and d2 < 0.15
    return naive_calls

@drill('R44.2', 'SSE fan-out: one slow client (ground laptop on VPN) must not stall 50 others')
def r2():
    b = Broadcaster(maxlen=100)
    for c in range(50): b.subscribe(f'fast{c}')
    b.subscribe('slow')
    got_fast, got_slow = 0, []
    for i in range(1000):                       # 1 msg/s for 1000 s
        b.publish(i)
        for c in range(50): got_fast += len(b.drain(f'fast{c}'))
        if i % 20 == 0: got_slow += b.drain('slow', 5)   # reads 5 msgs every 20 s
    tail = b.drain('slow')
    print(f'fast clients got {got_fast}/50000; slow dropped {b.drops["slow"]}, RESYNC markers '
          f'{got_slow.count("RESYNC") + tail.count("RESYNC")}, queue bound {b.maxlen} -> memory bounded')
    assert got_fast == 50000 and b.drops['slow'] > 0 and 'RESYNC' in got_slow
    return b.drops['slow']

@drill('R44.3', 'reprocessing job queue with leases: crash, slow worker, zombie completion')
def r3():
    db = sqlite3.connect(':memory:'); db.executescript(LEASE_DDL)
    db.executemany('INSERT INTO job(payload) VALUES (?)', [(f'day{d}',) for d in range(1, 4)])
    a = lease_job(db, 'A', now=0, lease_s=60)          # A takes job 1, then crashes
    b = lease_job(db, 'B', now=10, lease_s=60)         # B takes job 2
    hb = heartbeat(db, 2, 'B', now=50, lease_s=60)     # B heartbeats (slow job) -> keeps lease
    c = lease_job(db, 'C', now=70, lease_s=60)         # job 1 lease expired -> C retakes job 1
    d = lease_job(db, 'D', now=80, lease_s=60)         # gets job 3, not job 2
    zombie = complete_job(db, 1, 'A')                  # A wakes up, tries to complete -> fenced
    ok = complete_job(db, 1, 'C')
    rows = db.execute('SELECT id, state, worker, attempts, done_by FROM job').fetchall()
    print('claims', a, b, c, d, '| heartbeat', hb, '| zombie A complete', zombie, '| C complete', ok); print(rows)
    assert a[0] == 1 and c == (1, 2) and d[0] == 3 and hb and not zombie and ok
    return rows
