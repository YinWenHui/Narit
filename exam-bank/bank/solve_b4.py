"""Bank batch 4 (weak topics from drills): T4+ detector signals, T3+ CCSDS pipeline, T13 back-end streaming.
No overlap with drills R1-R8 or bank B1-B10. Run: python solve_b4.py"""
from _common import *
import numpy as np, struct, zlib, asyncio, time as _t, datetime as dt
from collections import deque
import tmkit as tk, pipeline_kit as pk, stream_kit as sk, calc_kit as ck

rng = np.random.default_rng(2026)

# ============================ DETECTOR SIGNALS ============================
@q('B11.1 pedestal drift over the orbit: static vs tracked pedestal', 10)
def b111():
    nev, ns, T = 6000, 32, 6000.0; t = np.arange(nev) * 1.2                      # one event per 1.2 s, 2 h
    kcoef = rng.uniform(0.5, 1.5, ns); ped = 100 + 10.0 * np.sin(2 * np.pi * t / T)[:, None] * kcoef
    adc = ped + rng.normal(0, 3, (nev, ns)); hit = rng.integers(0, ns, nev); adc[np.arange(nev), hit] += 80
    static, _ = tk.pedestal_per_channel(adc[:500])
    dyn = np.column_stack([tk.kalman1d(adc[:, i], q=0.01, r=9.0, gate=4.0)[0] for i in range(ns)])
    mask = np.arange(ns) != hit[:, None]
    for nm, p in (('static (first 10 min)', static), ('tracked (Kalman, gated)', dyn)):
        s = adc - p; rms = s[mask].std(); fake = int((s[mask] > 15).sum())
        print(f'{nm:24s} residual rms {rms:5.2f} ADC, fake hits >5 sigma {fake}')
    s_dyn = (adc - dyn)[mask]; assert s_dyn.std() < 3.3 and ((adc - static)[mask] > 15).sum() > 100

@q('B11.2 strip crosstalk: estimate + unfold', 8)
def b112():
    ns = 16; X = np.eye(ns) + np.diag(np.full(ns - 1, 0.06), -1) + np.diag(np.full(ns - 1, 0.04), 1)   # m = X @ q
    n = 4000; hit = rng.integers(1, ns - 1, n); qv = np.zeros((n, ns)); qv[np.arange(n), hit] = rng.gamma(4, 30, n) + 60
    meas = qv @ X.T + rng.normal(0, 2, (n, ns))
    right = np.median(meas[np.arange(n), hit + 1] / meas[np.arange(n), hit]); left = np.median(meas[np.arange(n), hit - 1] / meas[np.arange(n), hit])
    Xe = np.eye(ns) + np.diag(np.full(ns - 1, right), -1) + np.diag(np.full(ns - 1, left), 1)
    rec = np.linalg.solve(Xe, meas.T).T
    nb = lambda m: np.abs(m[np.arange(n), hit + 1]).mean()
    print(f'crosstalk to i+1 {right:.4f} (true 0.06), to i-1 {left:.4f} (true 0.04); neighbour signal {nb(meas):.1f} -> {nb(rec):.2f} ADC after unfolding')
    close(right, 0.06, 0.003); close(left, 0.04, 0.003); assert nb(rec) < 2.5

@q('B11.3 gain equalisation of 32 strips with one alpha line', 10)
def b113():
    ns = 32; g = rng.normal(1, 0.04, ns); E0 = 5.486; adc = []
    for i in range(ns): adc.append(rng.normal(E0, 0.045, 400) / 0.0025 * g[i])
    t0 = _t.perf_counter(); fits = [tk.fit_peak(a, model='gauss', bins=60) for a in adc]; dtf = _t.perf_counter() - t0
    mu = np.array([f['mu'] for f in fits]); corr = mu.mean() / mu
    allb = np.concatenate(adc); alla = np.concatenate([a * c for a, c in zip(adc, corr)])
    rb = tk.fit_peak(allb, model='gauss', bins=120)['resolution_pct']; ra = tk.fit_peak(alla, model='gauss', bins=120)['resolution_pct']
    print(f'32 fits in {dtf:.2f} s; relative gains spread {mu.std()/mu.mean()*100:.2f} %; summed peak resolution {rb:.2f} % -> {ra:.2f} % after equalisation')
    assert ra < rb * 0.6 and np.corrcoef(mu, g)[0, 1] > 0.98

@q('B11.4 ASIC threshold scan (S-curve) -> noise in electrons', 8)
def b114():
    thr = np.arange(0, 61); mu_t, sd_t, N = 30.0, 3.0, 1000
    from scipy.special import erfc
    eff_true = 0.5 * erfc((thr - mu_t) / (np.sqrt(2) * sd_t)); k = rng.binomial(N, eff_true)
    r = tk.scurve_fit(thr, k, N)
    fC_per_dac = 0.1; enc = r['sigma'] * fC_per_dac * 6241.5                # 1 fC = 6241.5 electrons
    print(f"S-curve 50 % point {r['mu']:.2f} DAC (true 30), noise {r['sigma']:.2f} DAC (true 3) -> ENC {enc:.0f} e- "
          f"({enc*3.62e-3:.2f} keV sigma in Si, FWHM {2.3548*enc*3.62e-3:.1f} keV)")
    close(r['mu'], 30, 0.3); close(r['sigma'], 3, 0.3)

@q('B11.5 energy resolution budget in quadrature', 6)
def b115():
    E = 5.486e6; F, w = 0.115, 3.62                                         # Fano factor, eV per e-h pair in Si (G)
    stat = 2.3548 * np.sqrt(F * w * E) / 1e3; elec = 2.3548 * 1870 * w / 1e3   # ENC from B11.4
    parts = dict(statistics=stat, electronics=elec, dead_layer_straggling=15.0, source_self_absorption=30.0)   # last two GIVEN
    tot = ck.quadrature(*parts.values())
    print({k: round(v, 1) for k, v in parts.items()}, f'total FWHM {tot:.1f} keV = {tot/5486*100:.2f} %')
    close(tot, 37.3, 0.5)

@q('B11.6 rate-dependent peak shift (baseline shift) correction', 6)
def b116():
    rate = np.array([10, 100, 500, 1000, 2000, 5000.0]); peak = 2186 * (1 - 4e-6 * rate) + rng.normal(0, 0.3, rate.size)
    a, b = np.polyfit(rate, peak, 1); print(f'peak = {b:.1f} {a:+.5f}*rate -> shift {a/b*1e6:.2f} ppm per cps; '
                                            f'at 5000 cps {-(a*5000)/b*100:.2f} % (correct per time bin with measured rate)')
    close(a / b * 1e6, -4.0, 0.4)

# ============================ CCSDS PIPELINE ============================
@q('B12.1 CUC time in the secondary header -> UTC', 6)
def b121():
    epoch = dt.datetime(2000, 1, 1, 12, 0, 0)                                # GIVEN mission epoch (TAI-like; leap seconds ignored)
    sec = pk.cuc_decode(bytes.fromhex('2F3A1B408000'), coarse=4, fine=2); utc = epoch + dt.timedelta(seconds=sec)
    print(f'coarse 0x2F3A1B40 = {0x2F3A1B40} s, fine 0x8000 = 0.5 s -> {sec} s after epoch -> {utc.isoformat()} '
          '(no leap seconds: if the epoch is TAI, UTC = TAI - 37 s)')
    assert sec == 0x2F3A1B40 + 0.5 and utc.year == 2025 and pk.cuc_encode(sec) == bytes.fromhex('2F3A1B408000')

@q('B12.2 packets spanning transfer frames (First Header Pointer)', 12)
def b122():
    pk_list = [pk.build_packet(0x101, i, bytes(rng.integers(0, 256, int(rng.integers(5, 90))).astype(np.uint8))) for i in range(40)]
    frames = pk.packets_to_frames(pk_list, data_len=64)
    out_all, st_all = pk.frames_to_packets(frames)
    assert [p for p in out_all] == pk_list, 'lossless reconstruction'
    lost = [f for f in frames if f['vcfc'] != 5]
    out, st = pk.frames_to_packets(lost); good = sum(1 for p in out if p in pk_list)
    print(f'{len(frames)} frames; all frames -> {len(out_all)}/40 packets; frame 5 lost -> {good} packets ok, stats {st}')
    assert good == len(out) and 35 <= good <= 39 and st['frame_gaps'] == 1
    late, st2 = pk.frames_to_packets(frames[1:])                            # reception starts mid-packet: acquire at FHP
    print(f'start at frame 1 (mid-packet) -> {len(late)} packets, all valid {all(p in pk_list for p in late)}')
    assert len(late) >= 37 and all(p in pk_list for p in late)

@q('B12.3 idle packets + link efficiency', 5)
def b123():
    real = [pk.build_packet(0x101, i, struct.pack('>IhHH', i, 2300, 28000, 50)) for i in range(50)]
    idle = [pk.build_packet(0x7FF, i, b'\x55' * 30) for i in range(20)]
    stream = b''.join(real[:25] + idle[:10] + real[25:] + idle[10:])
    d = pk.decode_hex(stream.hex()); use = [x for x in d if x['apid'] != 0x7FF]
    eff = sum(len(x['hex_payload']) // 2 for x in use) / len(stream)
    print(f'{len(d)} packets, {len(d)-len(use)} idle (APID 0x7FF) removed, payload efficiency {eff*100:.1f} %')
    assert len(use) == 50; close(eff, 500 / len(stream), 1e-9)

@q('B12.4 BER -> packet error rate, CRC escape', 6)
def b124():
    r = ck.per_from_ber(1e-6, 1024); need = ck.ber_for_per(1e-3, 1024)
    print(f'1024-B packet at BER 1e-6: PER {r["per"]:.4f}; BER needed for PER 1e-3: {need:.3g}; '
          f'undetected with CRC-16 (approx 2^-16 x PER) {r["undetected_crc16"]:.2e}')
    close(r['per'], 0.00816, 1e-4); close(need, 1.22e-7, 0.01e-7)

@q('B12.5 lossless compression of event data', 6)
def b125():
    n = 20000; t = np.cumsum(rng.exponential(1e6 / 2000, n)).astype(np.uint64)    # us timestamps, 2000 ev/s
    adc = rng.normal(2186, 25, n).astype(np.uint16); strip = rng.integers(0, 64, n).astype(np.uint8)
    raw = np.rec.fromarrays([t, adc, strip], names='t,adc,s').tobytes()
    dts = np.diff(t, prepend=0).astype(np.uint32)
    packed = dts.tobytes() + adc.tobytes() + strip.tobytes()                       # delta time + column-wise layout
    r0 = len(raw) / len(zlib.compress(raw, 9)); r1 = len(raw) / len(zlib.compress(packed, 9))
    back = np.cumsum(np.frombuffer(zlib.decompress(zlib.compress(packed, 9))[:4 * n], np.uint32).astype(np.uint64))
    print(f'raw {len(raw)} B; zlib row-wise x{r0:.2f}; delta-t + column-wise + zlib x{r1:.2f}; lossless {np.array_equal(back, t)}')
    assert r1 > r0 and np.array_equal(back, t)

# ============================ BACK-END STREAMING ============================
@q('B13.1 backpressure: producer faster than consumer', 8)
def b131():
    cap, prod, cons = 10_000, 2000, 1500; q_ = 0; full_at = None; dropped = 0
    for s in range(60):
        q_ += prod; q_ -= min(q_, cons)
        if q_ > cap: dropped += q_ - cap; q_ = cap
        if q_ >= cap and full_at is None: full_at = s + 1
    print(f'queue full after {full_at} s (theory cap/(prod-cons) = {cap/(prod-cons):.0f} s); dropped in 60 s {dropped} '
          f'-> policies: block upstream (archive), drop-oldest/conflate (live view), spill to disk + scale consumers')
    assert full_at == 20 and dropped == 20_000

@q('B13.2 slow WebSocket client: conflating fan-out queue', 8)
def b132():
    cq = sk.ConflatingQueue()
    for i in range(100):
        for ch in ('temp', 'bus_V', 'I', 'rate', 'mode'): cq.put(ch, (i, f'{ch}={i}'))
    got = cq.drain(); print('slow client drains once:', got)
    assert len(got) == 5 and all(v[0] == 99 for _, v in got) and cq.max_backlog == 5

@q('B13.3 streaming p95 with bounded memory', 6)
def b133():
    h = sk.HistQuantile(lo=0, hi=100, bins=1000); data = rng.gamma(4, 5, 1_000_000)
    for chunk in np.array_split(data, 100): h.add_many(chunk)
    est, exact = h.quantile(0.95), float(np.percentile(data, 95))
    print(f'histogram p95 {est:.3f} vs exact {exact:.3f} (bin width 0.1); memory {h.bins} counters vs 1e6 values')
    close(est, exact, 0.1)

@q('B13.4 sizing with Little\'s law', 5)
def b134():
    lam, S, rho = 2000.0, 0.003, 0.7                                          # ev/s, s/event/worker, target utilisation
    workers = int(np.ceil(lam * S / rho)); W = 0.2; L = lam * W
    print(f'workers = ceil(lambda S / rho) = {workers}; with 200 ms end-to-end latency, in-flight items L = lambda W = {L:.0f}')
    assert workers == 9 and L == 400

@q('B13.5 alert suppression without hiding escalation', 8)
def b135():
    sup = sk.AlertSuppressor(window_s=300)
    seq = [(0, 'temp', 'OOL', 'WARN'), (60, 'temp', 'OOL', 'WARN'), (120, 'temp', 'OOL', 'CRIT'), (200, 'temp', 'OOL', 'CRIT'),
           (250, 'bus_V', 'OOL', 'WARN'), (430, 'temp', 'OOL', 'CRIT'), (450, 'temp', 'OOL', 'CLEAR'), (460, 'temp', 'OOL', 'WARN')]
    out = [a for a in seq if sup.emit(*a)]; print('emitted:', out, '| suppressed', sup.suppressed)
    assert [a[0] for a in out] == [0, 120, 250, 430, 450, 460]

@q('B13.6 asyncio ingest with size/time batching', 8)
def b136():
    async def main():
        qq = asyncio.Queue(maxsize=500); batches = []
        async def producer():
            for i in range(1000):
                await qq.put(i)
                if i % 250 == 249: await asyncio.sleep(0.08)               # bursty source with pauses
            await qq.put(None)
        async def consumer(max_n=100, max_wait=0.05):
            buf = []; deadline = None
            while True:
                try: item = await asyncio.wait_for(qq.get(), timeout=max_wait if buf else None)
                except asyncio.TimeoutError: batches.append(len(buf)); buf = []; continue
                if item is None: break
                buf.append(item)
                if len(buf) >= max_n: batches.append(len(buf)); buf = []
            if buf: batches.append(len(buf))
        await asyncio.gather(producer(), consumer()); return batches
    b = asyncio.run(main()); print(f'{len(b)} batches, sizes {b}')
    assert sum(b) == 1000 and max(b) <= 100

if __name__ == '__main__':
    for f in [b111, b112, b113, b114, b115, b116, b121, b122, b123, b124, b125, b131, b132, b133, b134, b135, b136]: f()
    report('b4')
