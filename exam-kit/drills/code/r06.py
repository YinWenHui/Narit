"""Round 6 (stream B): coding Python/C#, hard. Run: python r06.py"""
from _drill import drill, RESULTS
import numpy as np, random
import pipeline_kit as pk, calc_kit as ck, stream_kit as sk

@drill('R6.1', 'ASM frame sync in noisy byte stream')
def r61():
    rng = random.Random(6); FL = 64; frames = []
    for n in range(50):
        body = bytes([n]) + bytes(rng.getrandbits(8) for _ in range(FL - 3))
        frames.append(pk.ASM + body + pk.crc16_ccitt(body).to_bytes(2, 'big'))
    s = bytearray(b''.join(frames[:10]) + bytes(rng.getrandbits(8) for _ in range(37))   # garbage burst
                  + b''.join(frames[10:30]) + pk.ASM + b'\x00' * 5                          # false ASM, truncated
                  + b''.join(frames[30:]))
    s[len(frames[0]) * 3 + 20] ^= 0xFF                                                     # bit error in frame 3
    got, st = pk.frame_sync(bytes(s), FL)
    ids = [b[0] for _, b in got]
    print('frames ok', len(got), 'missing', sorted(set(range(50)) - set(ids)), st)
    assert len(got) == 49 and 3 not in ids

@drill('R6.2', 'downlink scheduler: prio + deadline + byte budget')
def r62():
    P = [dict(id='alarm', size=200, prio=3, deadline=100, t=5), dict(id='hk1', size=4000, prio=2, deadline=60, t=1),
         dict(id='hk2', size=4000, prio=2, deadline=50, t=2), dict(id='sci1', size=30000, prio=1, deadline=500, t=0),
         dict(id='sci2', size=8000, prio=1, deadline=500, t=3), dict(id='old', size=100, prio=3, deadline=5, t=0)]
    r = sk.downlink_plan(P, budget_bytes=20000, now=10)
    print('sent, kept, expired, used =', r)
    assert r[0] == ['alarm', 'hk2', 'hk1', 'sci2'] and r[2] == ['old']

@drill('R6.3', 'dead-time simulator vs formula')
def r63():
    rng = np.random.default_rng(6); n_true, tau, T = 2e5, 2e-6, 2.0
    t = np.cumsum(rng.exponential(1 / n_true, int(n_true * T)))
    for par in (False, True):
        m = len(ck.simulate_dead_time(t, tau, par)) / t[-1]
        pred = n_true / (1 + n_true * tau) if not par else n_true * np.exp(-n_true * tau)
        print(f'paralyzable={par}: measured {m:,.0f} cps, formula {pred:,.0f}, err {abs(m-pred)/pred:.2%}')
        assert abs(m - pred) / pred < 0.01
    print('correction back:', ck.dead_time(n_true / (1 + n_true * tau), tau)['true_nonparalyzable'])

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
