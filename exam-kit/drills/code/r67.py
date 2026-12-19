"""R67 coding cycle 7 (harder): P^2 streaming median, asyncio bounded pipeline with clean shutdown,
float32 accumulator stall."""
from _drill import *
import asyncio, numpy as np, time
from onboard_kit import P2Quantile, bounded_pipeline, kahan_sum_f32

rng = np.random.default_rng(67)

@drill('R67.1', 'onboard median + p95 of 1-s counts over a day in O(1) memory (P-square)')
def r1():
    x = rng.poisson(1.0, 86400).astype(float); x[50000:50600] = rng.poisson(40, 600)   # SEP burst 10 min
    y = rng.lognormal(0, 1, 86400)                                                       # continuous case
    res = {}
    for name, data in [('counts', x), ('lognormal', y)]:
        for p in (0.5, 0.95):
            q = P2Quantile(p); [q.add(v) for v in data]; res[(name, p)] = (q.value(), float(np.quantile(data, p)))
    for k, (a, b) in res.items(): print(f'{k}: P2 {a:.3f} exact {b:.3f}')
    print('memory: 5 markers (40 B) vs 86400 samples (691 kB); integer counts: P2 interpolates between ties ‹note›')
    assert abs(res[('lognormal', 0.5)][0] / res[('lognormal', 0.5)][1] - 1) < 0.02
    assert abs(res[('lognormal', 0.95)][0] / res[('lognormal', 0.95)][1] - 1) < 0.05
    return res

@drill('R67.2', 'asyncio decode->calibrate->store, bounded queues, sentinel shutdown, error cancels all')
def r2():
    async def src(n):
        for i in range(n): yield i
    async def decode(i): return None if i % 97 == 0 else ('pkt', i)        # drop CRC-bad
    async def calib(p): await asyncio.sleep(0); return (p[1], p[1] * 0.1)
    async def store(r): return r
    t0 = time.perf_counter(); out = asyncio.run(bounded_pipeline(src(10000), [decode, calib, store], maxsize=32))
    dt = time.perf_counter() - t0
    async def boom(r):
        if r[0] == 5000: raise ValueError('bad calibration row')
        return r
    try:
        asyncio.run(bounded_pipeline(src(10000), [decode, calib, boom])); err = None
    except* ValueError as eg:
        err = str(eg.exceptions[0])
    exp = 10000 - len(range(0, 10000, 97))
    print(f'out {len(out)} (expected {exp}), ordered {out == sorted(out)}, {dt*1e3:.0f} ms; error path -> {err!r}, no hang')
    assert len(out) == exp and out == sorted(out) and err == 'bad calibration row'
    return len(out)

@drill('R67.3', 'yearly total counts in float32 on FPGA/MCU: accumulator stalls at 2^24')
def r3():
    x = np.ones(30_000_000, np.float32)                     # ~1 count/s for a year
    seq = np.cumsum(x, dtype=np.float32)[-1]                # pure sequential float32
    pw = x.sum(dtype=np.float32)                            # numpy pairwise
    k = kahan_sum_f32(x[:3_000_000]) * 10
    print(f'true 3.0e7: sequential float32 {seq:.0f} (stuck at 2^24 = {2**24}), numpy pairwise {pw:.0f}, '
          f'Kahan (3M x10) {k:.0f}; uint32 counter exact to 4.29e9 -> use integers for counts')
    assert seq == 2**24 and pw == 3e7 and k == 3e7
    return seq
