"""R64 back end cycle 7 (harder): M/M/c sizing of the event-query API, hedged requests for tail latency, optimistic concurrency on calibration edits."""
from _drill import *
import sqlite3, numpy as np
from stream_kit import erlang_c, min_servers, hedge_latency, cas_update

rng = np.random.default_rng(64)

@drill('R64.1', 'size workers for the event-query API: p99 queue wait <= 100 ms (Erlang C) + check by simulation')
def r1():
    lam, svc = 30.0, 0.08          # 30 req/s peak (scientists + dashboards), 80 ms mean DB query
    mu = 1 / svc; c, (rho, pw, wq, q) = min_servers(lam, mu, 0.99, 0.100)
    naive = int(np.ceil(lam * svc))
    print(f'offered load a = {lam*svc:.1f} Erlang; naive c = {naive} -> rho {lam*svc/naive:.0%}: ' + str(erlang_c(lam, mu, naive) and f'p99 wait {erlang_c(lam, mu, naive)[3](0.99)*1e3:.0f} ms'))
    print(f'need c = {c}: rho {rho:.0%}, P(wait) {pw:.1%}, mean wait {wq*1e3:.1f} ms, p99 wait {q(0.99)*1e3:.0f} ms')
    # discrete-event check, M/M/c
    n = 200000; arr = np.cumsum(rng.exponential(1/lam, n)); s = rng.exponential(svc, n)
    free = np.zeros(c); w = np.empty(n)
    for i in range(n):
        k = free.argmin(); st = max(arr[i], free[k]); w[i] = st - arr[i]; free[k] = st + s[i]
    print(f'sim: P(wait) {np.mean(w>0):.1%}, p99 wait {np.quantile(w,0.99)*1e3:.0f} ms; Little L_q = lam*Wq = {lam*w.mean():.2f} req queued')
    # burst: 2x load for SEP / press interest
    print('2x burst with same c:', 'UNSTABLE (rho>=1) -> shed/queue cap/autoscale' if erlang_c(2*lam, mu, c) is None else f'p99 {erlang_c(2*lam, mu, c)[3](0.99)*1e3:.0f} ms')
    assert abs(np.quantile(w, 0.99) - q(0.99)) < 0.03 and q(0.99) <= 0.1

@drill('R64.2', 'hedged requests to the archive store: p99 from stragglers, cost of the extra load')
def r2():
    def samples(n):   # 97 % fast (lognormal ~20 ms), 3 % stragglers (GC/disk) ~400 ms
        x = rng.lognormal(np.log(0.02), 0.3, n); st = rng.random(n) < 0.03
        return np.where(st, rng.lognormal(np.log(0.4), 0.3, n), x)
    base = samples(20000); p95 = np.quantile(base, 0.95)
    print(f'no hedge: p50 {np.median(base)*1e3:.0f} ms, p99 {np.quantile(base,0.99)*1e3:.0f} ms (p95 {p95*1e3:.0f} ms)')
    res = {}
    for name, h in (('hedge at p95', p95), ('hedge at 50 ms', 0.05), ('hedge at 10 ms (too eager)', 0.01)):
        out, extra = hedge_latency(samples, h, rng); res[name] = (np.quantile(out, 0.99), extra)
        print(f'{name:28s}: p99 {np.quantile(out,0.99)*1e3:4.0f} ms, extra load {extra:.1%}')
    print('rule: hedge at ~p95 -> <=5 % extra load; only for idempotent reads; cancel the loser; eager hedging doubles load -> overload')
    assert res['hedge at 50 ms'][0] < 0.25 * np.quantile(base, 0.99) and res['hedge at 50 ms'][1] < 0.06

@drill('R64.3', 'two operators edit the same calibration row: lost update vs optimistic concurrency (version / ETag -> 412)')
def r3():
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE calib(id INTEGER PRIMARY KEY, gain REAL, offset REAL, version INTEGER NOT NULL DEFAULT 1)')
    con.execute('INSERT INTO calib(id, gain, offset) VALUES (7, 1.00, 0.0)')
    # naive: both read, both write full row -> A's gain change lost
    a = con.execute('SELECT gain, offset FROM calib WHERE id=7').fetchone(); b = a
    con.execute('UPDATE calib SET gain=?, offset=? WHERE id=7', (1.05, a[1]))      # A changes gain
    con.execute('UPDATE calib SET gain=?, offset=? WHERE id=7', (b[0], 0.3))       # B changes offset, writes stale gain
    lost = con.execute('SELECT gain, offset FROM calib WHERE id=7').fetchone(); print('naive last-write-wins:', lost, '-> gain change LOST')
    con.execute('UPDATE calib SET gain=1.0, offset=0.0, version=1 WHERE id=7')
    va = vb = 1
    okA = cas_update(con, 'calib', 7, va, gain=1.05)
    okB = cas_update(con, 'calib', 7, vb, offset=0.3)                               # stale version -> rejected (HTTP 412)
    print(f'CAS: A applied {okA}, B applied {okB} (B gets 412 Precondition Failed, re-reads)')
    g, o, v = con.execute('SELECT gain, offset, version FROM calib WHERE id=7').fetchone()
    okB2 = cas_update(con, 'calib', 7, v, offset=0.3)
    row = con.execute('SELECT gain, offset, version FROM calib WHERE id=7').fetchone(); print('after B retry:', row)
    assert lost == (1.0, 0.3) and okA and not okB and okB2 and row == (1.05, 0.3, 3)

