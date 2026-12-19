"""pytest -q test_tasks.py"""
import random, math, pytest
from tasks import *


def test_t01():
    assert moving_average([1, 2, 3, 4, 5], 3) == [2, 3, 4]
    x = [random.random() for _ in range(200)]
    assert sliding_max(x, 7) == [max(x[i:i + 7]) for i in range(194)]
    with pytest.raises(ValueError): moving_average([1], 2)

def test_t02():
    a, b, c = [(1, "a"), (5, "a")], [(2, "b"), (3, "b")], [(0, "c"), (9, "c")]
    assert [t for t, _ in merge_streams(a, b, c)] == [0, 1, 2, 3, 5, 9]

def test_t03():
    assert missing_seq([16381, 16382, 0, 1, 4]) == [16383, 2, 3]
    assert missing_seq([1, 2, 3]) == []

def test_t04():
    w1 = 0x0101                                            # version 0, type 0, sec 0, APID 0x101
    assert get_bits(w1, 0, 3) == 0 and get_bits(w1, 5, 11) == 0x101
    assert get_bits(0xC029, 0, 2) == 3 and get_bits(0xC029, 2, 14) == 0x29
    assert set_bits(0, 5, 11, 0x7FF) == 0x07FF and get_bits(set_bits(0xFFFF, 3, 1, 0), 3, 1) == 0

def test_t05():
    ts = [0, 1, 1, 2, 5, 8]
    assert first_at_or_after(ts, 1) == 1 and first_at_or_after(ts, 6) == 5 and first_at_or_after(ts, 99) == 6
    assert count_in_range(ts, 1, 5) == 3

def test_t06():
    r = RingBuffer(3)
    for v in [1, 2, 3, 4]: r.push(v)
    assert r.items() == [2, 3, 4] and r.mean() == 3

def test_t07():
    s = [5, 5, 5, 0, 0, 7]; assert rle_decode(rle_encode(s)) == s and rle_encode([]) == []

def test_t08():
    rnd = random.Random(0); z = [10 + rnd.gauss(0, .5) for _ in range(500)]
    est = kalman_1d(z); assert abs(est[-1] - 10) < 0.15

def test_t09():
    t, y = interp_uniform([0, 1, 3], [0, 10, 30], 0.5)
    assert t[-1] == 3 and y == [0, 5, 10, 15, 20, 25, 30]

def test_t10():
    import numpy as np
    v = np.random.default_rng(1).normal(5.0, 0.1, 100000); c, fwhm = histogram_peak(v, 200)
    assert abs(c - 5.0) < 0.02 and abs(fwhm - 2.3548 * 0.1) < 0.02

def test_t11():
    assert hysteresis_events([0, 5, 9, 8, 6, 4, 2, 9, 9], on=7, off=3) == [(2, 5), (7, 8)]

def test_t12():
    assert merge_intervals([(1, 3), (2, 6), (8, 10), (9, 12)]) == [(1, 6), (8, 12)]
    assert total_overlap([(0, 5), (10, 20)], [(3, 12)]) == 4

def test_t13():
    assert top_k_strips([(1, 1), (2, 2), (1, 1), (3, 3), (2, 2), (1, 1)], 2) == [((1, 1), 3), ((2, 2), 2)]

def test_t14():
    log = """2027-01-01T00:00:00Z [INFO] ingest: ok
2027-01-01T00:00:01Z [ERROR] crc: packet 12 bad
garbage line
2027-01-01T00:00:02Z [ERROR] crc: packet 13 bad
2027-01-01T00:00:03Z [WARN] hk.temp: high"""
    lv, err, bad = parse_log(log)
    assert lv == {"INFO": 1, "ERROR": 2, "WARN": 1} and err == {"crc": ["packet 12 bad", "packet 13 bad"]} and bad == 1

def test_t15():
    assert xor_checksum(b"\x01\x02\x03") == 0 and fletcher16(b"abcde") == 0xC8F0
    for d in ([0, 0, 0, 0], [1, 0, 1, 1], [1, 1, 1, 1]):
        cw = hamming74_encode(d)
        for i in range(7):
            flipped = cw.copy(); flipped[i] ^= 1; assert hamming74_decode(flipped)[0] == d

def test_t16():
    ok, err = validate_limits('[{"channel":"bus_V","lo":27,"hi":29,"unit":"V"},{"channel":"t","lo":5,"hi":1,"unit":"C"},{"lo":1}]')
    assert len(ok) == 1 and any("lo >= hi" in e for e in err) and any("channel missing" in e for e in err)
    assert validate_limits("{bad")[1][0].startswith("invalid JSON")

def test_t17():
    pk = [bytes([i, i + 1]) for i in range(50)]; assert pipeline_threads(pk) == [(2 * i + 1) % 256 for i in range(50)]

def test_t18():
    a, b, r2 = linear_fit([2055, 2186], [5.157, 5.486]); assert abs(a - 0.0025115) < 1e-6 and r2 == 1
    upd = welford(); xs = [2, 4, 4, 4, 5, 5, 7, 9]
    for x in xs: n, m, v = upd(x)
    assert m == 5 and abs(v - 32 / 7) < 1e-12
    assert abs(haversine_km(0, 0, 0, 180, R=6371.0) - math.pi * 6371.0) < 1e-6
