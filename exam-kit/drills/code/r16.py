"""Round 16 (stream B): coding rotation 2, harder than R6. Run: python r16.py"""
from _drill import drill, RESULTS
import numpy as np, random
import pipeline_kit as pk, tmkit as tk, stream_kit as sk

@drill('R16.1', 'bit-packed zero-suppressed event format: encode/decode + resync')
def r161():
    rng = random.Random(16); evs = []
    for k in range(200):
        nh = rng.randint(0, 12)
        evs.append((k * 137, [(rng.randrange(7), rng.randrange(16), rng.randrange(16384)) for _ in range(nh)]))
    blob = bytearray(pk.pack_events(evs))
    fixed = len(evs) * (7 + 7 * 16 * 2)                                              # header + all 112 ch x 16 bit
    print(f'packed {len(blob)} B vs fixed-format {fixed} B (x{fixed/len(blob):.1f} smaller), 22 bit/hit')
    good, st = pk.unpack_events(bytes(blob)); assert good == evs, 'roundtrip'
    blob[500] ^= 0x10; blob = blob[:1000] + bytes(b'\x00\xEB\x90\x05junk') + blob[1000:]
    got, st = pk.unpack_events(bytes(blob)); ok = sum(e in evs for e in got)
    print('after bit flip + junk:', st, f'{ok}/{len(got)} decoded events are exact originals')
    assert ok == len(got) and len(got) >= 197

@drill('R16.2', 'track fit through 4 DSSD layers with noise hits (combinatorial chi2)')
def r162():
    rng = np.random.default_rng(16); Z = {1: 0.0, 2: -1.0, 6: -6.0, 7: -7.0}   # cm, assumed spacing
    pitch = 0.4; cen = lambda v: (np.clip(np.floor(v / pitch + 4), 0, 7) - 3.5) * pitch   # 8 strips, 4 mm
    errs, good = [], 0
    for _ in range(500):
        while True:                                                  # keep only tracks inside all 4 active areas
            th, ph = np.radians(rng.uniform(0, 25)), rng.uniform(0, 2 * np.pi); x0, y0 = rng.uniform(-1.6, 1.6, 2)
            bx, by = np.tan(th) * np.cos(ph), np.tan(th) * np.sin(ph)
            if all(abs(x0 + bx * z) < 1.6 and abs(y0 + by * z) < 1.6 for z in Z.values()): break
        hits = {l: [(cen(x0 + bx * z), cen(y0 + by * z))] for l, z in Z.items()}
        for l in rng.choice(list(Z), 2, replace=False): hits[l].append((cen(rng.uniform(-1.6, 1.6)), cen(rng.uniform(-1.6, 1.6))))
        f, combo = tk.best_track(hits, Z)
        good += all(c == hits[l][0] for c, l in zip(combo, sorted(Z)))
        errs.append(f['zenith_deg'] - np.degrees(th))
    e = np.array(errs)
    print(f'true hits chosen {good/5:.1f} %, zenith error mean {e.mean():+.2f} deg, rms {e.std():.2f} deg '
          f'(1 strip / 7 cm lever arm ~ {np.degrees(np.arctan(pitch/np.sqrt(12)*np.sqrt(2)/7)):.1f} deg)')
    assert good / 500 > .8 and e.std() < 3

@drill('R16.3', 'telecommand verification: timeouts, retries, dedupe, late reports')
def r163():
    sent = []; v = sk.TcVerifier(lambda i, c: sent.append((i, c)), t_acc=5, t_exe=30, max_retry=2)
    v.submit(1, 'HV_ON', 0); v.submit(2, 'MODE_FLUX', 0); v.submit(3, 'BAD', 0); v.submit(4, 'CAL', 0)
    v.report(1, 'accept', 1); v.report(1, 'exec', 10)                    # normal
    v.report(3, 'accept', 1, ok=False)                                   # rejected (no retry!)
    v.report(4, 'accept', 2)                                             # exec never comes
    for t in range(0, 200, 1):
        v.tick(t)
        if t == 12: v.report(2, 'exec', t)                               # accept lost, 2 retries (t=5,10), exec at 12
    v.report(1, 'exec', 150)                                             # late duplicate: ignored
    print(v.states(), '| sends:', [i for i, _ in sent])
    assert v.states() == {1: ('DONE', 1), 2: ('DONE', 3), 3: ('REJECTED', 1), 4: ('FAILED', 3)}

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
