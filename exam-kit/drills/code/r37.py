"""Round 37 (stream B): coding cycle 4, harder than R27. Quiet trigger ~1 ev/s, lunar orbit."""
from _drill import drill, RESULTS
import numpy as np
import onboard_kit as ok

@drill('R37.1', 'TMR + scrubbing for FPGA config: vote, failure probability, scrub interval')
def r371():
    a = np.array([0b1011, 0b1111], np.uint32); b = a ^ np.array([0b0100, 0], np.uint32); c = a ^ np.array([0b0001, 0b1000], np.uint32)
    assert np.array_equal(ok.tmr_vote(a, b, c), a)
    nb, rate = 4_000_000, 1e-7               # 4 Mbit config, SEU/bit/day at Moon (assumed order, GCR, solar min)
    for T in (10, 600, 3600, 86400, 7 * 86400):
        print(f'scrub every {T:>6} s: P(uncorrectable) over 3 years = {ok.tmr_fail_prob(nb, rate, T, 3 * 365):.2e}')
    # Monte Carlo check at an inflated rate (SEP storm x1e4) so failures are observable
    f, k = ok.tmr_mc(4096, 1e-2, 3600, 3000, seed=37)              # inflated rate so failures are countable
    p_ = 1e-2 * 3600 / 86400; exp_ = 4096 * (3000 * 24) * 3 * p_ ** 2     # expected failures = n k 3 p^2
    print(f'MC check 4 kbit, 1e-2/bit/day, hourly scrub, 3000 d: {f} failures in {k} intervals vs analytic {exp_:.0f} ± {np.sqrt(exp_):.0f}')
    assert abs(f - exp_) < 4 * np.sqrt(exp_)
    assert ok.tmr_fail_prob(nb, rate, 3600, 1095) < 1e-3

@drill('R37.2', 'mode timeline from overlapping requests (sweep line, priorities)')
def r372():
    req = [(0, 100, 'OBSERVATION', 1), (20, 30, 'CALIBRATION', 2), (25, 60, 'FLUX(SEP)', 3), (70, 80, 'CALIBRATION', 2),
           (90, 120, 'STANDBY(ECLIPSE?)', 0)]
    tl = ok.plan_modes(req); [print(f'  {a:4.0f}-{b:4.0f} {m}') for a, b, m in tl]
    assert tl == [(0, 20, 'OBSERVATION'), (20, 25, 'CALIBRATION'), (25, 60, 'FLUX(SEP)'),
                  (60, 70, 'OBSERVATION'), (70, 80, 'CALIBRATION'), (80, 100, 'OBSERVATION'), (100, 120, 'STANDBY(ECLIPSE?)')]

@drill('R37.3', 'hot-strip top-k in fixed memory (Count-Min) vs exact')
def r373():
    rng = np.random.default_rng(373); n_ch = 7 * 16 * 2                  # 224 channels (layer x strip x side, assumed)
    p = np.ones(n_ch); hot = [17, 101, 150]; p[hot] = [40, 25, 12]; p /= p.sum()
    x = rng.choice(n_ch, 200000, p=p)
    cm = ok.CountMinTopK(w=128, d=4, k=5)
    for v in x: cm.add(int(v))
    exact = np.bincount(x, minlength=n_ch); top_exact = list(np.argsort(-exact)[:3])
    est = cm.items()[:3]
    print('exact top3', [(int(i), int(exact[i])) for i in top_exact], '| CM top3', est,
          f'| memory {cm.T.size} counters vs {n_ch} exact (scales to 10^6 keys)')
    assert [e[0] for e in est] == [int(i) for i in top_exact] and all(e[1] >= exact[e[0]] for e in est)

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
