"""Synthetic MATCH-like data for every blueprint (numpy only). ASSUMED numbers, not mission values.
- hk(): multichannel housekeeping, 1 sample / 10 s, lunar-orbit thermal cycle (127.5 min, 100 km orbit, general physics),
        labelled anomalies: spike, slow drift, stuck sensor, bus-voltage dip, SEP count-rate burst, correlated fault.
- events(): detector events (DSSD strip x/y, BGO layer, ADC, energy) with an SEP burst.
- packets(): CCSDS-style space packets (6-byte header + payload + CRC-16/CCITT-FALSE) for HK.
Run: python synth.py  -> writes hk.csv, hk_labels.csv, events.csv into ./data
"""
import numpy as np, struct, csv, os, datetime as dt

ORBIT_S = 127.5 * 60           # lunar 100 km circular orbit period (general physics, see exam-s8)
T0 = datetime_0 = dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc)
CHANNELS = {  # name: (unit, lo, hi)  ASSUMED limits
    "temp_det_C": ("degC", -30.0, 35.0),
    "temp_elec_C": ("degC", -20.0, 45.0),
    "bus_V": ("V", 27.0, 29.0),
    "current_A": ("A", 0.0, 1.6),
    "hv_bias_V": ("V", 95.0, 105.0),
    "count_rate": ("cps", 0.0, 2000.0),
}
ANOMALIES = [  # (kind, channel, start_idx, end_idx)
    ("spike", "temp_elec_C", 1500, 1500),
    ("drift", "temp_det_C", 3000, 3500),
    ("stuck", "hv_bias_V", 4200, 4400),
    ("dip", "bus_V", 5200, 5230),
    ("sep", "count_rate", 6200, 6500),
    ("correlated", "current_A", 7300, 7380),   # current up + elec temp up together, each within limits
]


def hk(n=8640, dt_s=10.0, seed=7, clean=False):
    """Return (t_seconds[n], dict channel->array, labels[n] bool, anomalies list). 8640 x 10 s = 24 h.
    clean=True -> nominal day without injected anomalies (use as training data, other seed)."""
    r = np.random.default_rng(seed)
    t = np.arange(n) * dt_s
    ph = 2 * np.pi * t / ORBIT_S
    sun = (np.sin(ph) > -0.3).astype(float)                     # crude sunlit/eclipse switch
    d = {
        "temp_det_C": -5 + 12 * np.sin(ph) + r.normal(0, 0.3, n),
        "temp_elec_C": 18 + 9 * np.sin(ph - 0.4) + r.normal(0, 0.3, n),
        "bus_V": 28.0 + 0.15 * sun + r.normal(0, 0.03, n),
        "current_A": 1.10 + 0.08 * np.sin(ph) + r.normal(0, 0.015, n),
        "hv_bias_V": 100 + r.normal(0, 0.2, n),
        "count_rate": r.poisson(60 + 15 * (1 + np.cos(ph)), n).astype(float),  # albedo-like modulation (assumed)
    }
    lab = np.zeros(n, bool)
    for kind, ch, a, b in ([] if clean else ANOMALIES):
        lab[a:b + 1] = True
        if kind == "spike": d[ch][a] += 25
        if kind == "drift": d[ch][a:b + 1] += np.linspace(0, 9, b - a + 1)
        if kind == "stuck": d[ch][a:b + 1] = d[ch][a - 1]
        if kind == "dip": d[ch][a:b + 1] -= 1.6
        if kind == "sep": d[ch][a:b + 1] += 1500 * np.exp(-np.arange(b - a + 1) / 80)
        if kind == "correlated":
            d["current_A"][a:b + 1] += 0.25; d["temp_elec_C"][a:b + 1] += 4
    return t, {k: np.round(v, 4) for k, v in d.items()}, lab, ([] if clean else ANOMALIES)


def events(n=20000, seed=8, t_span=86400.0, gain=0.0025, offset=0.02):
    """Detector events: t[s], layer (0..1 DSSD, 2..5 BGO), strip_x/y 0..31, adc, energy_MeV.  Assumed geometry."""
    r = np.random.default_rng(seed)
    nb = int(n * 0.85); ns = n - nb
    tb = np.sort(r.uniform(0, t_span, nb))
    ts = 62000 + r.exponential(800, ns)                        # SEP burst at t = 62000 s
    t = np.sort(np.concatenate([tb, ts]))
    E = np.where(r.random(n) < 0.5, r.normal(5.486, 0.05, n), r.gamma(2.0, 1.5, n))
    adc = np.clip(((E - offset) / gain).round(), 0, 4095).astype(int)
    return dict(t=np.round(t, 3), layer=r.integers(0, 6, n), strip_x=r.integers(0, 32, n),
                strip_y=r.integers(0, 32, n), adc=adc, energy_MeV=np.round(gain * adc + offset, 4))


# ---------------- packets (same layout as exam-kit pipeline_kit: HK fmt >IhHH + CRC16) ----------------
def crc16_ccitt(data: bytes, init=0xFFFF) -> int:
    c = init
    for b in data:
        c ^= b << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021) & 0xFFFF if c & 0x8000 else (c << 1) & 0xFFFF
    return c


def build_packet(apid, seq, payload: bytes) -> bytes:
    body = payload + struct.pack(">H", crc16_ccitt(payload))
    w1 = (0 << 13) | (0 << 12) | (0 << 11) | (apid & 0x7FF)
    w2 = (3 << 14) | (seq & 0x3FFF)
    return struct.pack(">HHH", w1, w2, len(body) - 1) + body


HK_FMT = ">IhHH"   # t[s], temp*100 (int16), bus_mV (uint16), count_rate (uint16)


def hk_packets(n=50, apid=0x101, seed=1, drop=(), corrupt=()):
    r = np.random.default_rng(seed); out = []
    for i in range(n):
        if i in drop: continue
        pl = struct.pack(HK_FMT, 1000 + i, int((20 + r.normal(0, .3)) * 100), int(28000 + r.normal(0, 20)), int(r.poisson(50)))
        p = bytearray(build_packet(apid, i, pl))
        if i in corrupt: p[8] ^= 0x10
        out.append(bytes(p))
    return out


def write_csvs(folder="data"):
    os.makedirs(folder, exist_ok=True)
    t, d, lab, _ = hk()
    with open(f"{folder}/hk.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["time"] + list(d))
        for i in range(len(t)):
            ts = (T0 + dt.timedelta(seconds=float(t[i]))).strftime("%Y-%m-%dT%H:%M:%SZ")
            w.writerow([ts] + [d[k][i] for k in d])
    with open(f"{folder}/hk_labels.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["kind", "channel", "start_idx", "end_idx"]); w.writerows(ANOMALIES)
    e = events()
    with open(f"{folder}/events.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(list(e)); w.writerows(zip(*e.values()))
    return folder


if __name__ == "__main__":
    print("wrote", write_csvs(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")))
    assert crc16_ccitt(b"123456789") == 0x29B1; print("crc check ok")
