"""Bank batch 5 (weak topics, round 2): detector tracking/PID/flux, CCSDS bit-level + telecommands, streaming
reorder/dedupe/rate. No overlap with drills R1-R13 or bank B1-B13. Run: python solve_b5.py"""
from _common import *
import numpy as np, struct
import tmkit as tk, pipeline_kit as pk, stream_kit as sk, calc_kit as ck

rng = np.random.default_rng(55)

# ============================ DETECTOR ============================
@q('B14.1 DSSD position resolution: binary vs charge-sharing centroid', 8)
def b141():
    pitch = 1.0; n = 20000; x = rng.uniform(5, 6, n)                          # mm, true hit positions inside strip 5
    share_w = 0.15                                                              # charge cloud spills to neighbour within 0.15 mm of edge
    binary = np.floor(x) + 0.5
    f = np.clip((x - np.floor(x) - (1 - share_w)) / (2 * share_w), 0, 1)       # fraction to right strip near right edge
    g = np.clip(((share_w) - (x - np.floor(x))) / (2 * share_w), 0, 1)         # fraction to left strip near left edge
    q = np.stack([g, 1 - f - g, f], 1) + rng.normal(0, 0.01, (n, 3))
    q = np.clip(q, 0, None); cen = np.floor(x) + 0.5 + (q[:, 2] - q[:, 0]) / q.sum(1)
    r_bin, r_cen = np.std(binary - x), np.std(cen - x)
    print(f'binary rms {r_bin:.3f} mm (theory pitch/sqrt12 = {pitch/np.sqrt(12):.3f}); centroid rms {r_cen:.3f} mm')
    close(r_bin, 1 / np.sqrt(12), 0.005); assert r_cen < r_bin

@q('B14.2 track angle resolution + multiple scattering (Highland)', 10)
def b142():
    d, sx = 50.0, 0.29                                                          # mm plane spacing, mm position rms (binary 1 mm)
    s_geo = np.degrees(np.sqrt(2) * sx / d)
    ms = ck.highland(T_MeV=50, particle='p', x_over_X0=0.3 / 93.7)              # 300 um Si, X0(Si) = 9.37 cm (G)
    tot = ck.quadrature(s_geo, ms['theta0_deg'])
    th, ph = tk.angle_from_hits(0, 0, 0, 5.0, 0, 50.0)
    print(f'geometric {s_geo:.2f} deg, multiple scattering 50 MeV p {ms["theta0_deg"]:.2f} deg -> total {tot:.2f} deg; '
          f'example track (5 mm over 50 mm) theta {th:.2f} deg')
    close(s_geo, 0.47, 0.01); assert 0.1 < ms['theta0_deg'] < 1.0

@q('B14.3 physics-based dE-E particle ID (no ML)', 10)
def b143():
    n = 3000; cls = rng.integers(0, 2, n); E = rng.uniform(30, 200, n)        # 0 = p, 1 = alpha; total energy MeV (stopped)
    dE_true = np.array([ck.bethe_si(e, 'alpha' if c else 'p')['dE_keV'] for e, c in zip(E, cls)])
    dE = dE_true * rng.normal(1, 0.08, n); Em = E * rng.normal(1, 0.02, n)   # 8 % dE, 2 % E resolution (given)
    pp = np.array([ck.bethe_si(e, 'p')['dE_keV'] for e in Em]); pa = np.array([ck.bethe_si(e, 'alpha')['dE_keV'] for e in Em])
    pred = (np.abs(np.log(dE / pa)) < np.abs(np.log(dE / pp))).astype(int)
    m = tk.metrics(cls == 1, pred == 1); print(f'alpha precision {m["precision"]:.4f} recall {m["recall"]:.4f}, misID {(pred != cls).mean()*100:.2f} %')
    assert (pred != cls).mean() < 0.01

@q('B14.4 live-time-corrected flux with error', 6)
def b144():
    r = ck.flux_from_counts(counts=1840, live_fraction=0.92, G_cm2sr=4.86, dE_MeV=25.0, dt_s=600)
    print(r); close(r['flux'], 1840 / (0.92 * 4.86 * 25 * 600), 1e-12); close(r['rel_err'], 1 / np.sqrt(1840), 1e-12)

# ============================ CCSDS ============================
@q('B15.1 bit-packed HK: three 12-bit ADC words in 36 bits + flags', 8)
def b151():
    data = bytes.fromhex('ABC123456F')                                           # 40 bits: 12+12+12 + 4 flag bits
    v = pk.unpack_bits(data, [12, 12, 12, 1, 1, 2]); print('fields:', [hex(x) for x in v])
    assert v[:3] == [0xABC, 0x123, 0x456] and v[3:] == [1, 1, 3]   # last nibble 0xF = 1|1|11
    assert pk.pack_bits(v, [12, 12, 12, 1, 1, 2]) == data

@q('B15.2 endianness / signed / float traps', 5)
def b152():
    b = bytes.fromhex('FF38'); print('>H', struct.unpack('>H', b)[0], '>h', struct.unpack('>h', b)[0], '<h', struct.unpack('<h', b)[0])
    f = bytes.fromhex('41BC0000'); print('>f', struct.unpack('>f', f)[0], '<f', struct.unpack('<f', f)[0])
    assert struct.unpack('>h', b)[0] == -200 and struct.unpack('>f', f)[0] == 23.5

@q('B15.3 telecommand + verification report matching', 10)
def b153():
    tcs = {s: pk.build_packet(0x0A1, s, bytes([5, 1, s & 0xFF]), tm=False) for s in range(1, 6)}   # TC type bit = 1
    assert all(pk.parse_header(p)['type'] == 'TC' for p in tcs.values())
    reports = [(1, 'ACC'), (2, 'ACC'), (1, 'DONE'), (3, 'REJ'), (2, 'DONE'), (5, 'ACC')]          # (tc seq, verification)
    st = pk.tc_status(tcs.keys(), reports); print(st)
    assert st == {1: 'DONE', 2: 'DONE', 3: 'REJECTED', 4: 'NO_ACK', 5: 'ACCEPTED_PENDING'}

@q('B15.4 PUS-style service routing with quarantine', 6)
def b154():
    routes = {(3, 25): 'hk', (5, 1): 'event_info', (5, 4): 'event_high', (1, 1): 'tc_accept', (1, 7): 'tc_done'}   # ST[3,25] HK report (G)
    pk_ = [(3, 25), (5, 4), (17, 2), (3, 25), (1, 7)]
    out = pk.route_by_service(pk_, routes); print(out)
    assert out['quarantine'] == [(17, 2)] and len(out['hk']) == 2

# ============================ STREAMING ============================
@q('B16.1 reorder buffer: emit in sequence, declare gaps after timeout', 10)
def b161():
    rb = sk.ReorderBuffer(timeout_s=2.0); arrivals = [(0.0, 1), (0.1, 3), (0.2, 2), (0.3, 5), (0.4, 4), (0.5, 8), (3.0, 9), (3.1, 6)]
    out = []
    for t, s in arrivals: out += rb.push(t, s)
    out += rb.flush(10.0); print(out)
    assert out == [1, 2, 3, 4, 5, ('GAP', 6, 7), 8, 9, ('LATE', 6)]

@q('B16.2 bounded-memory dedupe of a replayed stream', 6)
def b162():
    dc = sk.DedupeCache(max_keys=1000); keys = list(range(5000)) + list(range(4500, 5000)) + list(range(0, 100))
    new = sum(dc.first_seen(k) for k in keys)
    print(f'unique accepted {new} of {len(keys)}; memory {len(dc)} keys; replay of last 500 rejected; very old replays (0-99) accepted again -> need DB unique key as backstop')
    assert new == 5100 and len(dc) == 1000

@q('B16.3 reconnect backoff with jitter + staleness rule', 5)
def b163():
    d = sk.backoff_schedule(base=0.5, cap=30, n=10, seed=1); print('delays s:', [round(x, 2) for x in d])
    assert all(0 <= x <= 30 for x in d) and max(d) > 5
    print('stale if no packet for 3 x expected period (HK 1 s -> 3 s); show banner, keep last value greyed')

@q('B16.4 event rate from irregular arrivals (time-decayed EWMA)', 6)
def b164():
    t = np.cumsum(np.r_[rng.exponential(1 / 50, 5000), rng.exponential(1 / 400, 4000)])   # 50/s then 400/s
    er = sk.EwmaRate(tau_s=2.0); r = [er.update(x) for x in t]
    i_switch = 5000; print(f'rate before {r[i_switch-1]:.1f}/s (true 50), 10 s after switch {r[-1]:.1f}/s (true 400)')
    close(r[i_switch - 1], 50, 8); close(r[-1], 400, 40)

if __name__ == '__main__':
    for f in [b141, b142, b143, b144, b151, b152, b153, b154, b161, b162, b163, b164]: f()
    report('b5')
