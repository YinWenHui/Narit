"""Round 24 (19 Dec): back end cycle 3, harder. Run: python r24.py"""
from _drill import *
import sqlite3, numpy as np, stream_kit as sk

@drill('R24.1', 'API v1 -> v2 change: which edits break the dashboard and partner scripts?')
def r241():
    v1 = {'t': ('str', True), 'channel': ('str', True), 'value': ('float', True), 'unit': ('str', False)}
    cand = {
      'add optional quality flag': v1 | {'q_flag': ('int', False)},
      'rename value -> val':       {k: v for k, v in v1.items() if k != 'value'} | {'val': ('float', True)},
      't as unix int':             v1 | {'t': ('int', True)},
      'unit required':             v1 | {'unit': ('str', True)},
      'add required calib_version': v1 | {'calib_version': ('int', True)}}
    for k, v in cand.items(): print(f'{k:28s} -> response: {sk.schema_compat(v1, v) or "SAFE"} | request: {sk.schema_compat(v1, v, "request") or "SAFE"}')
    print('=> breaking ones go to /v2 (keep /v1 for >= 1 release, Deprecation + Sunset headers), contract tests in CI on both versions')
    assert sk.schema_compat(v1, cand['add optional quality flag']) == [] and sk.schema_compat(v1, cand['rename value -> val']) == ['removed/renamed value'] and sk.schema_compat(v1, cand['add required calib_version']) == [] and sk.schema_compat(v1, cand['add required calib_version'], 'request')

@drill('R24.2', 'idempotency keys: retries over a flaky partner link must not double-insert')
def r242():
    con = sqlite3.connect(':memory:'); api = sk.IdempotentIngest(con); rng = np.random.default_rng(0)
    batches = [[('temp', float(i*10+j), 20.0+j) for j in range(10)] for i in range(100)]
    sent = 0
    for i, b in enumerate(batches):
        for attempt in range(1 + rng.poisson(1.5)):            # client retries because ACKs get lost (assumed 1.5 retries avg)
            st, _ = api.post(f'batch-{i}', b); sent += 1
    n = con.execute('SELECT COUNT(*) FROM hk').fetchone()[0]
    bad = api.post('batch-3', batches[4])
    print(f'{sent} POSTs for 100 batches -> rows {n} (expected 1000); same key different body -> {bad[0]}')
    assert n == 1000 and bad[0] == 422
    print('key = deterministic from content source (e.g. delivery file name + checksum), stored with TTL (e.g. 7 d) in the same txn as data')

@drill('R24.3', 'partner API outage: circuit breaker + backoff vs naive retry, load on the failing service')
def r243():
    down = lambda now: not (100 <= now < 400)                   # dependency down from t=100 to 400 s
    calls_naive = sum(1 for t in np.arange(0, 600, 0.5))        # naive: poll every 0.5 s regardless -> hits it 2/s during outage
    hit_naive = sum(1 for t in np.arange(100, 400, 0.5))
    cb = sk.CircuitBreaker(5, 30); hits = 0; recovered = None; t = 0.0; log = []
    while t < 600:
        r = cb.call(lambda now: (log.append(now) or down(now)), t)
        if r == 'ok' and t >= 400 and recovered is None: recovered = t
        t += 0.5
    hit_cb = sum(1 for x in log if 100 <= x < 400)
    print(f'calls to failing service during outage: naive {hit_naive}, breaker {hit_cb}; recovered at t={recovered} s (outage ended 400)')
    print('backoff with full jitter (s):', [round(d, 2) for d in sk.backoff_delays(6)], '-> avoids thundering herd when 50 clients retry together')
    assert hit_cb < hit_naive / 20 and recovered is not None and recovered - 400 <= 30
