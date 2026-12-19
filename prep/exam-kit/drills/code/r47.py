"""Round 47 (stream B): coding cycle 5, harder than R37. Quiet trigger ~1 ev/s, lunar orbit."""
from _drill import drill, RESULTS
import numpy as np, zlib
import onboard_kit as ok

@drill('R47.1', 'CCSDS pseudo-randomizer LFSR: sequence, period, derandomize a frame')
def r471():
    pn = ok.ccsds_pn(510)
    print('first bytes', pn[:8].hex(' '), '| period 255:', pn[:255] == pn[255:510])
    assert pn[:4] == bytes.fromhex('ff480ec0') and pn[:255] == pn[255:]
    frame = bytes(range(64)) * 4; tx = bytes(a ^ b for a, b in zip(frame, ok.ccsds_pn(len(frame))))
    rx = bytes(a ^ b for a, b in zip(tx, ok.ccsds_pn(len(frame))))
    runs = max(len(r) for r in ''.join(format(b, '08b') for b in bytes(256)).split('1'))
    runs_r = max(len(r) for r in ''.join(format(a ^ b, '08b') for a, b in zip(bytes(256), ok.ccsds_pn(256))).split('1'))
    print(f'derandomized == original: {rx == frame}; longest 0-run in an all-zero frame {runs} bits -> after randomizing {runs_r} bits (bit sync keeps lock)')
    assert rx == frame and runs_r < 16

@drill('R47.2', 'adaptive Rice coding of HK deltas vs zlib')
def r472():
    rng = np.random.default_rng(47); n = 4096
    temp = np.round(2000 + 300 * np.sin(np.arange(n) / 400) + rng.normal(0, 2, n)).astype(np.int64)   # 12-bit HK channel
    d = np.diff(temp, prepend=temp[0]); d[0] = temp[0]                   # first value raw, then deltas
    s, nb = ok.rice_encode(d); back = np.cumsum(ok.rice_decode(s, len(d)))
    raw = n * 16; zl = len(zlib.compress(temp.astype('>i2').tobytes(), 9)) * 8; zld = len(zlib.compress(d.astype('>i2').tobytes(), 9)) * 8
    print(f'raw 16 bit {raw} b; Rice(deltas) {nb} b (x{raw/nb:.2f}, {nb/n:.2f} b/sample); zlib raw x{raw/zl:.2f}, zlib deltas x{raw/zld:.2f}; lossless {np.array_equal(back, temp)}')
    assert np.array_equal(back, temp) and nb < zld

@drill('R47.3', 'Q15 fixed-point IIR baseline: naive dead band vs extended accumulator')
def r473():
    x = np.full(20000, 1000, np.int64); x[:10] = 0                     # baseline steps to 1000 LSB
    a = int(round(0.001 * 32768))                                      # alpha = 0.001 (tau ~1000 samples)
    yn = ok.q15_iir_naive(x, a); ye = ok.q15_iir_lowpass(x, a)
    yf = np.zeros(len(x)); y = 0.0
    for i, v in enumerate(x): y += (a / 32768) * (v - y); yf[i] = y
    print(f'alpha Q15 = {a} (={a/32768:.5f}); final: float {yf[-1]:.1f}, naive Q15 {yn[-1]} (stuck: dead band {32768//a} LSB), extended acc {ye[-1]}')
    assert yn[-1] < 980 and abs(ye[-1] - 1000) <= 1

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
