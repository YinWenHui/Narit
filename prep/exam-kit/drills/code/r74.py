"""R74 back end cycle 8 (harder): retry storms across layers + retry budget, consistent hashing for per-APID cache shards, adaptive concurrency limit when the DB slows down."""
from _drill import *
import numpy as np
from stream_kit import retry_amplification, RetryBudget, HashRing, aimd_limit

rng = np.random.default_rng(74)

@drill('R74.1', 'dashboard -> API -> query svc -> DB each retry 3x; DB dies: how many calls hit it? fix with retry budget')
def r1():
    w, e = retry_amplification([3, 3, 3], 1.0); print(f'DB down: worst {w}x calls per user request (4^3); expected {e:.0f}x')
    w2, e2 = retry_amplification([3, 3, 3], 0.1); print(f'DB 10 % failing: expected {e2:.3f}x (fine) -> storms come from full outages/timeouts')
    # simulate 1000 req/s for 60 s, DB fails 100 % from t=20 s: retries only at one layer, with budget 10 %
    rb = RetryBudget(0.1); calls_budget = calls_naive = 0
    for t in range(60):
        for _ in range(1000):
            ok = t < 20
            calls_budget += 1; calls_naive += 1 if ok else 64
            if ok: rb.on_success(); continue
            while rb.try_retry(): calls_budget += 1; break
    print(f'60 s, outage 40 s: naive layered retries {calls_naive:,} DB calls vs single-layer + 10 % budget {calls_budget:,} (x{calls_naive/calls_budget:.0f} less)')
    print('rules: retry at ONE layer (closest to the failure), budget ~10 %, jittered backoff, deadline propagation, no retry on 4xx/non-idempotent')
    assert w == 64 and calls_budget < 1.1 * 60000

@drill('R74.2', 'shard per-APID quicklook cache over 4 -> 5 workers: mod-N vs consistent hashing (moved keys + balance)')
def r2():
    keys = [f'apid{a}:{d}' for a in range(64) for d in range(500)]
    mod = lambda n: [hash(k) % n for k in keys]
    import zlib; h = [zlib.crc32(k.encode()) for k in keys]
    m4 = [x % 4 for x in h]; m5 = [x % 5 for x in h]; moved_mod = np.mean(np.array(m4) != np.array(m5))
    res = {}
    for v in (1, 20, 200):
        r4 = HashRing([f'w{i}' for i in range(4)], v); r5 = HashRing([f'w{i}' for i in range(5)], v)
        a4 = [r4.get(k) for k in keys]; a5 = [r5.get(k) for k in keys]
        moved = np.mean([x != y for x, y in zip(a4, a5)]); cnt = np.unique(a5, return_counts=True)[1]
        res[v] = (moved, cnt.max() / cnt.mean()); print(f'ring vnodes {v:3d}: moved {moved:.1%} (ideal 20 %), max/mean load {cnt.max()/cnt.mean():.2f}')
    print(f'mod-N 4->5: moved {moved_mod:.1%} -> cold-cache stampede on every scale event')
    assert moved_mod > 0.75 and res[200][0] < 0.25 and res[200][1] < 1.2 and res[1][1] > res[200][1]

@drill('R74.3', 'DB slows 4x for 2 min (vacuum/backup): fixed concurrency 100 vs AIMD adaptive limit; latency for admitted requests')
def r3():
    T = 600; arrivals = rng.poisson(60, T)          # 60 req per tick (tick = 1 s)
    def lat(n, t):                                  # DB: 8 parallel slots; service 50 ms, x4 during t in [200, 320)
        s = 0.05 * (4 if 200 <= t < 320 else 1); return s * max(1, n / 8)
    fixed = np.array([(100, lat(min(a, 100), t), max(0, a - 100)) for t, a in enumerate(arrivals)])
    ad = aimd_limit(lat, arrivals, limit0=20, target_lat=0.5, dec=0.5)
    ad9 = aimd_limit(lat, arrivals, limit0=20, target_lat=0.5, dec=0.9)
    sl = slice(200, 320)
    for name, x in (('fixed 100', fixed), ('AIMD x0.9', ad9), ('AIMD x0.5', ad)):
        print(f'{name:9s}: during slowdown p50 {np.median(x[sl,1])*1e3:5.0f} ms p99 {np.quantile(x[sl,1],0.99)*1e3:5.0f} ms, rejected (fast 503) {x[sl,2].sum()/arrivals[sl].sum():.0%}; normal p99 {np.quantile(x[:200,1],0.99)*1e3:.0f} ms')
    print('AIMD sheds early with fast 503 + Retry-After instead of queueing everyone into timeouts; recovers by +1/tick after; gentle decrease (x0.9) oscillates above target -> classic halve')
    assert np.median(ad[sl, 1]) < 0.5 * np.median(fixed[sl, 1]) and np.quantile(ad[sl, 1], 0.99) < np.quantile(fixed[sl, 1], 0.99)
