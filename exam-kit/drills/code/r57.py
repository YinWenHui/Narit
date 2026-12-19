"""Round 57 (stream B): coding cycle 6, harder than R47. Quiet trigger ~1 ev/s, lunar orbit."""
from _drill import drill, RESULTS
import numpy as np, time, random
import onboard_kit as ok, pipeline_kit as pk

@drill('R57.1', 'Reed-Solomon RS(255,223) over GF(2^8): encode + syndrome error detection')
def r571():
    rng = random.Random(57); msg = bytes(rng.getrandbits(8) for _ in range(223))
    cw = ok.rs_encode(msg); s0 = ok.rs_syndromes(cw)
    bad = bytearray(cw); bad[17] ^= 0x5A; s1 = ok.rs_syndromes(bytes(bad))
    print(f'codeword {len(cw)} B (223 data + 32 parity, corrects up to 16 byte errors); syndromes valid all-zero {not any(s0)}; '
          f'after 1 byte error non-zero {sum(1 for x in s1 if x)}/32; overhead {32/223:.1%}')
    assert len(cw) == 255 and not any(s0) and any(s1)
    print('(CCSDS also uses dual-basis representation + interleave depth I=1..8; decoding = Berlekamp-Massey/Chien/Forney)')

@drill('R57.2', 'calibration-at-event-time for 1M events: loop vs vectorised searchsorted')
def r572():
    rng = np.random.default_rng(572); n_ev = 1_000_000; strips = 112
    cs = np.repeat(np.arange(strips), 5); ct0 = np.tile([0, 2e5, 4e5, 6e5, 8e5], strips) + rng.uniform(0, 1e4, strips * 5); cg = rng.uniform(.9, 1.1, strips * 5)
    es = rng.integers(0, strips, n_ev); et = rng.uniform(0, 1e6, n_ev)
    t0 = time.perf_counter(); g = ok.calib_lookup_vec(es, et, cs, ct0, cg); tv = time.perf_counter() - t0
    idx = rng.choice(n_ev, 2000, replace=False); t0 = time.perf_counter(); gl = []
    for i in idx:
        m = (cs == es[i]) & (ct0 <= et[i]); gl.append(cg[m][np.argmax(ct0[m])] if m.any() else np.nan)
    tl = (time.perf_counter() - t0) / 2000 * n_ev
    same = np.allclose(np.array(gl), g[idx], equal_nan=True)
    print(f'vectorised 1M events {tv*1e3:.0f} ms; loop (extrapolated) {tl:.0f} s (x{tl/tv:.0f}); identical on 2000 samples {same}; '
          f'events before first calib -> NaN: {int(np.isnan(g).sum())}')
    assert same

@drill('R57.3', 'property-based testing finds codec edge cases (hypothesis)')
def r573():
    from hypothesis import given, settings, strategies as st, HealthCheck
    found = []
    hit = st.tuples(st.integers(0, 15), st.integers(0, 15), st.integers(0, 16383))
    @settings(max_examples=300, deadline=None, suppress_health_check=list(HealthCheck))
    @given(st.lists(st.tuples(st.integers(0, 2**32 - 1), st.integers(0, 300).flatmap(lambda n: st.lists(hit, min_size=n, max_size=n))), min_size=1, max_size=3))
    def prop_pack(evs):
        try:
            got, _ = pk.unpack_events(pk.pack_events(evs)); assert got == evs
        except (AssertionError, Exception) as e:
            found.append((type(e).__name__, max((len(h) for _, h in evs), default=0))); raise
    try: prop_pack()
    except Exception: pass
    @settings(max_examples=100, deadline=2000)
    @given(st.lists(st.integers(-2**22, 2**22), max_size=40))
    def prop_rice(v):
        s, _ = ok.rice_encode(v); assert ok.rice_decode(s, len(v)) == v
    rice_bug = None
    try: prop_rice()
    except Exception as e: rice_bug = type(e).__name__
    print(f'pack_events: first failing case type {found[-1] if found else None} (nhit field is 8 bits -> >255 hits per event overflows)')
    print(f'rice: {"FAIL " + rice_bug if rice_bug else "passes"} on huge residuals (k capped at 14: a residual of 2^22 costs 2^8 unary bits -> add an escape/raw code)')
    assert found and found[-1][1] > 255

if __name__ == '__main__':
    for pid, t, dt in RESULTS: print(f'{pid} {dt:.2f}s {t}')
