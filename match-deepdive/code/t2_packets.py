"""Topic 2: data formats and packets.
STATED (ASR Sec 3.2.1): baseline packet = 2064 B = 16 B header + 2048 B baseline segment;
15 samples x 4 DSSD layers (L1,L2,L6,L7) x 16 channels; raw Hex -> Dec; metadata = timestamp, detector ID, channel.
ASSUMED here (not public): field order, sync word, 16-bit big-endian words, 8-byte per-sample time tag, CRC-16.
The assumed layout is chosen because it fills 2048 B exactly: 15*8 (time tags) + 15*64*2 (ADC words) + 8 (trailer) = 2048.
"""
import struct, numpy as np
from paper_data import BASELINE_PACKET, TABLE2_BASELINE, FIG8_SIGMA_APPROX

SYNC = 0xEB90                       # ASSUMED sync word
LAYERS = BASELINE_PACKET["layers"]
NS, NL, NC = BASELINE_PACKET["samples"], len(LAYERS), BASELINE_PACKET["ch_per_layer"]

def crc16_ccitt(data: bytes, init=0xFFFF) -> int:
    crc = init
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc

# header (16 B, ASSUMED): sync u16 | pkt_type u8 | mode u8 | seq u16 | coarse_time u32 | fine_time u16 | length u16 | hdr_crc u16
HDR = ">HBBHIHHH"
assert struct.calcsize(HDR) == 16

def build_baseline_packet(seq, t0_s, adc, mode=5, pkt_type=0x0B):
    """adc: array (15, 4, 16) uint16 (14-bit values). returns 2064 bytes."""
    assert adc.shape == (NS, NL, NC) and adc.max() < 2**14
    body = bytearray()
    for s in range(NS):
        body += struct.pack(">Q", int((t0_s + s*1e-3)*1e6))      # per-sample time tag, us (ASSUMED)
    body += adc.astype(">u2").tobytes()                            # 1920 B
    body += struct.pack(">HHI", NS, crc16_ccitt(bytes(body)), 0)   # trailer 8 B: n_samples, data CRC, spare
    assert len(body) == BASELINE_PACKET["payload"]
    coarse = int(t0_s); fine = int((t0_s - coarse)*65536)
    h = struct.pack(">HBBHIHH", SYNC, pkt_type, mode, seq & 0xFFFF, coarse, fine, len(body))
    h += struct.pack(">H", crc16_ccitt(h))
    return h + bytes(body)

def decode_baseline_packet(pkt: bytes):
    """Specification & Execution layer: split header / signal data, check CRCs, Hex->Dec, layer/channel separation."""
    assert len(pkt) == BASELINE_PACKET["total"], len(pkt)
    sync, ptype, mode, seq, coarse, fine, length, hcrc = struct.unpack(HDR, pkt[:16])
    ok_h = sync == SYNC and hcrc == crc16_ccitt(pkt[:14])
    body = pkt[16:]
    t = np.frombuffer(body[:NS*8], ">u8")/1e6
    adc = np.frombuffer(body[NS*8:NS*8+NS*NL*NC*2], ">u2").reshape(NS, NL, NC).astype(int)
    ns, dcrc, _ = struct.unpack(">HHI", body[-8:])
    ok_d = dcrc == crc16_ccitt(body[:-8])
    return dict(seq=seq, mode=mode, t0=coarse + fine/65536, t=t, adc=adc, header_ok=ok_h, data_ok=ok_d)

def simulate_baseline_stream(n_packets=200, seed=1):
    """use paper Table 2 means + Fig 8 sigma (~2.9 ADC) to make realistic baseline packets."""
    rng = np.random.default_rng(seed)
    mu = np.array([TABLE2_BASELINE[l] for l in LAYERS])               # (4,16)
    sig = np.array(FIG8_SIGMA_APPROX)[None, :].repeat(4, 0)
    pk = []
    for i in range(n_packets):
        adc = np.rint(rng.normal(mu, sig, size=(NS, NL, NC))).clip(0, 16383).astype(np.uint16)
        pk.append(build_baseline_packet(i, 1000.0 + i*0.015, adc))
    return pk, mu, sig

def baseline_from_packets(pkts):
    """Data layer + Analytic layer: stack samples, per-channel Gaussian (moment) estimate."""
    dec = [decode_baseline_packet(p) for p in pkts]
    good = [d for d in dec if d["header_ok"] and d["data_ok"]]
    seqs = np.array([d["seq"] for d in good])
    gaps = np.setdiff1d(np.arange(seqs.min(), seqs.max()+1), seqs)
    a = np.concatenate([d["adc"] for d in good], 0)                   # (N,4,16)
    return a.mean(0), a.std(0, ddof=1), len(dec) - len(good), gaps

def event_size_bytes(n_hit_strips_per_layer=2, zero_suppress=True):
    """ASSUMED science event record to size the downlink. DSSD 4 layers x 16 ch (14-bit in 2 B);
    BGO 3 layers x 4 ch x 2 gains (12-bit in 2 B); 8 B time; 2 B flags."""
    bgo = 3*4*2*2; head = 8 + 2
    if not zero_suppress:
        return head + 4*16*2 + bgo
    return head + 4*n_hit_strips_per_layer*(1 + 2) + bgo      # strip id (1 B) + ADC (2 B)

def main():
    pk, mu, sig = simulate_baseline_stream()
    # corrupt one packet and drop one to exercise checks
    bad = bytearray(pk[7]); bad[500] ^= 0xFF; pk[7] = bytes(bad); del pk[50]
    m, s, n_bad, gaps = baseline_from_packets(pk)
    print("packet bytes", len(pk[0]), "| header", 16, "| ADC words", NS*NL*NC, "->", NS*NL*NC*2, "B")
    print("bad CRC packets", n_bad, "| missing seq", gaps.tolist())
    print("max |mean - Table2| ADC", float(np.abs(m - mu).max()).__round__(3), "| mean sigma", float(s.mean()).__round__(3))
    print("hex of first 16 B:", pk[0][:16].hex(" "))
    raw = event_size_bytes(zero_suppress=False); zs = event_size_bytes()
    print("event bytes raw", raw, "| zero-suppressed", zs, "| reduction", round(1 - zs/raw, 3))
    for r in (0.034, 10, 340):
        print(f"rate {r:>6} ev/s -> {r*zs*86400/1e6:8.3f} MB/day  ({r*zs*8/1e3:.3f} kbit/s)")
    bp_rate = 2064*8/15            # bits per sample if one sample per ... (ratio only)
    print("baseline packet overhead: header share", round(16/2064*100, 2), "% | bits per 64-ch sample", round(bp_rate, 1))
    return dict(n_bad=n_bad, gaps=gaps.tolist(), raw=raw, zs=zs)

if __name__ == "__main__":
    main()
