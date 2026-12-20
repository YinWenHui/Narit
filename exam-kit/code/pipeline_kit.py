"""
pipeline_kit.py - ground data pipeline demo for a MATCH-like payload. Stdlib only (struct, sqlite3).
Raw CCSDS Space Packets -> decode -> check (CRC, sequence gaps) -> engineering units -> SQL -> query.
Tested 2026-12-19.

CCSDS Space Packet primary header (6 bytes = 48 bits, big-endian):
  version(3) | type(1: 0=TM,1=TC) | sec_hdr_flag(1) | APID(11)      -> 16 bits
  seq_flags(2: 3=unsegmented) | seq_count(14)                      -> 16 bits
  data_length(16) = (number of bytes in packet data field) - 1     -> 16 bits
"""
import struct, sqlite3, random, math

# ---------------------------------------------------------------- CRC
def _crc_table():
    t = []
    for i in range(256):
        c = i << 8
        for _ in range(8): c = ((c << 1) ^ 0x1021) & 0xFFFF if c & 0x8000 else (c << 1) & 0xFFFF
        t.append(c)
    return t
CRC_TABLE = _crc_table()

def crc16_ccitt(data: bytes, init=0xFFFF) -> int:
    """CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF): the CRC used for CCSDS TC frames / PUS packet error control.
    Table-driven (256 entries), ~6x faster than the bit loop; check value crc16_ccitt(b'123456789') == 0x29B1."""
    crc = init
    for b in data: crc = ((crc << 8) & 0xFFFF) ^ CRC_TABLE[((crc >> 8) ^ b) & 0xFF]
    return crc

# ---------------------------------------------------------------- packet build / parse
def build_packet(apid: int, seq: int, payload: bytes, tm=True, sec_hdr=False) -> bytes:
    w1 = (0 << 13) | ((0 if tm else 1) << 12) | ((1 if sec_hdr else 0) << 11) | (apid & 0x7FF)
    w2 = (0b11 << 14) | (seq & 0x3FFF)
    body = payload + struct.pack(">H", crc16_ccitt(payload))
    return struct.pack(">HHH", w1, w2, len(body) - 1) + body

def parse_header(pkt: bytes) -> dict:
    w1, w2, ln = struct.unpack(">HHH", pkt[:6])
    return dict(version=w1 >> 13, type="TC" if (w1 >> 12) & 1 else "TM", sec_hdr=(w1 >> 11) & 1,
                apid=w1 & 0x7FF, seq_flags=w2 >> 14, seq_count=w2 & 0x3FFF, data_len=ln + 1)

def split_stream(stream: bytes):
    """Cut a byte stream of back-to-back packets using the length field."""
    i = 0
    while i + 6 <= len(stream):
        n = 6 + struct.unpack(">H", stream[i + 4:i + 6])[0] + 1
        yield stream[i:i + n]; i += n


def decode_hex(hexstr: str, fmt_by_apid=None, has_crc=True):
    """One call for exam 'decode these packets' questions. Strips spaces/0x, splits by length field,
    returns list of dicts: header fields, crc_ok, gap (lost packets before this one), useq (unwrapped seq),
    dup=True (identical copy already seen, e.g. second ground station), late=True (arrived out of order), values."""
    import re
    b = bytes.fromhex(re.sub(r'(0x)|[^0-9a-fA-F]', '', hexstr))
    fmt_by_apid = fmt_by_apid or {APID_HK: HK_FMT, APID_SCI: SCI_FMT}
    out, last, seen = [], {}, {}
    for pkt in split_stream(b):
        h = parse_header(pkt); body = pkt[6:]
        if len(body) < h['data_len']:
            h['truncated'] = True; out.append(h); break
        data = body[:-2] if has_crc else body
        if has_crc: h['crc_ok'] = struct.unpack('>H', body[-2:])[0] == crc16_ccitt(data)
        # seq bookkeeping (bank fix 2026-12-19): unwrap the 14-bit counter, flag duplicates and late packets.
        # Before: a duplicate showed gap 16383 and a late packet showed a ~16k gap.
        a = h['apid']; key = (a, h['seq_count'], body.hex())
        if key in seen: h['dup'] = True; h['gap'] = 0; h['useq'] = seen[key]; out.append(h); continue
        prev = last.get(a)
        if prev is None: u = h['seq_count']; h['gap'] = 0
        else:
            d = ((h['seq_count'] - prev % 16384 + 8192) % 16384) - 8192; u = prev + d
            h['gap'] = max(d - 1, 0)
            if d <= 0: h['late'] = True
        h['useq'] = u; seen[key] = u
        if prev is None or u > prev: last[a] = u
        f = fmt_by_apid.get(h['apid'])
        if f and struct.calcsize(f) == len(data): h['values'] = struct.unpack(f, data)
        h['hex_payload'] = data.hex(); out.append(h)
    return out

# ---------------------------------------------------------------- payload layouts (ASSUMED, not MATCH's real ICD)
APID_HK, APID_SCI = 0x101, 0x102
HK_FMT = ">IhHH"   # time_s (u32), temp raw (i16, 0.01 C/LSB), bus raw (u16, 1 mV/LSB), rate (u16 counts/s)
SCI_FMT = ">IHBB"  # time_s, adc (u16), strip_x (u8), strip_y (u8)

def hk_to_eng(raw):
    t, temp, bus, rate = raw
    return dict(t=t, temp_C=temp * 0.01, bus_V=bus * 0.001, count_rate=rate)

# ---------------------------------------------------------------- ingest
SCHEMA = """
CREATE TABLE IF NOT EXISTS packet_log(id INTEGER PRIMARY KEY, apid INT, seq INT, t INT, crc_ok INT, gap_before INT);
CREATE TABLE IF NOT EXISTS hk(t INT PRIMARY KEY, temp_C REAL, bus_V REAL, count_rate INT, q_flag INT DEFAULT 0);
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, t INT, adc INT, strip_x INT, strip_y INT, energy_MeV REAL);
CREATE TABLE IF NOT EXISTS calib(version INT PRIMARY KEY, gain REAL, offset REAL, valid_from INT, note TEXT);
CREATE TABLE IF NOT EXISTS alerts(id INTEGER PRIMARY KEY, t INT, channel TEXT, value REAL, rule TEXT, ack INT DEFAULT 0);
CREATE INDEX IF NOT EXISTS ix_events_t ON events(t);
"""
LIMITS = {"temp_C": (-20, 50), "bus_V": (27.0, 29.0)}

def ingest(stream: bytes, db: sqlite3.Connection, calib=(0.0025, 0.02)):
    db.executescript(SCHEMA)
    db.execute("INSERT OR REPLACE INTO calib VALUES (1, ?, ?, 0, 'alpha Am-241/Pu-239 linear')", calib)
    last = {}; seen = set(); stats = dict(packets=0, crc_bad=0, gaps=0, duplicates=0)
    for pkt in split_stream(stream):
        h = parse_header(pkt); body = pkt[6:6 + h["data_len"]]; data, crc = body[:-2], struct.unpack(">H", body[-2:])[0]
        ok = crc16_ccitt(data) == crc; stats["packets"] += 1; stats["crc_bad"] += (not ok)
        key = (h["apid"], h["seq_count"], bytes(body))
        if ok and key in seen:                                 # replay / second-station copy: skip (Codex review PR 5)
            stats["duplicates"] = stats.get("duplicates", 0) + 1; continue
        if ok: seen.add(key)
        exp = (last.get(h["apid"], h["seq_count"] - 1) + 1) & 0x3FFF; gap = (h["seq_count"] - exp) & 0x3FFF
        stats["gaps"] += gap; last[h["apid"]] = h["seq_count"]
        t = struct.unpack(">I", data[:4])[0] if len(data) >= 4 else None
        db.execute("INSERT INTO packet_log(apid,seq,t,crc_ok,gap_before) VALUES (?,?,?,?,?)", (h["apid"], h["seq_count"], t, int(ok), gap))
        if not ok: continue                                    # never ingest corrupt data
        if h["apid"] == APID_HK:
            e = hk_to_eng(struct.unpack(HK_FMT, data))
            db.execute("INSERT OR REPLACE INTO hk VALUES (:t,:temp_C,:bus_V,:count_rate,0)", e)
            for ch, (lo, hi) in LIMITS.items():
                if not lo <= e[ch] <= hi:
                    db.execute("INSERT INTO alerts(t,channel,value,rule) VALUES (?,?,?,?)", (e["t"], ch, e[ch], f"OOL [{lo},{hi}]"))
        elif h["apid"] == APID_SCI:
            t, adc, sx, sy = struct.unpack(SCI_FMT, data)
            db.execute("INSERT INTO events(t,adc,strip_x,strip_y,energy_MeV) VALUES (?,?,?,?,?)", (t, adc, sx, sy, calib[0] * adc + calib[1]))
    db.commit(); return stats

def demo_stream(n_hk=120, n_sci=500, seed=4, corrupt=2, drop=3):
    """Synthetic downlink: HK at 1 Hz, science events; some corrupted and some dropped packets."""
    rnd = random.Random(seed); pk = []
    for i in range(n_hk):
        temp = 20 + 5 * math.sin(i / 20) + rnd.gauss(0, .2) + (35 if i == 60 else 0)
        pk.append(build_packet(APID_HK, i, struct.pack(HK_FMT, i, int(temp * 100), int(28000 + rnd.gauss(0, 20)), rnd.randint(40, 60))))
    for j in range(n_sci):
        adc = int(rnd.choice([2186, 2055]) + rnd.gauss(0, 18))
        pk.append(build_packet(APID_SCI, j, struct.pack(SCI_FMT, rnd.randint(0, n_hk - 1), adc, rnd.randint(0, 7), rnd.randint(0, 7))))
    for k in rnd.sample(range(len(pk)), drop): pk[k] = b""                  # lost packets
    for k in rnd.sample([i for i in range(len(pk)) if pk[i]], corrupt):      # bit flip in payload
        b = bytearray(pk[k]); b[8] ^= 0x10; pk[k] = bytes(b)
    return b"".join(pk)

QUERIES = {
 "hourly-style stats (per 60 s)": "SELECT t/60 AS minute, COUNT(*) n, ROUND(AVG(temp_C),2) avg_T, ROUND(MAX(temp_C),2) max_T, ROUND(MIN(bus_V),3) min_V FROM hk GROUP BY minute",
 "out-of-limit alerts": "SELECT t, channel, ROUND(value,2), rule FROM alerts ORDER BY t",
 "data quality per APID": "SELECT apid, COUNT(*) packets, SUM(1-crc_ok) crc_bad, SUM(gap_before) lost FROM packet_log GROUP BY apid",
 "energy histogram (0.1 MeV bins)": "SELECT ROUND(energy_MeV,1) AS E, COUNT(*) n FROM events GROUP BY E ORDER BY E",
 "hit map DSSD": "SELECT strip_x, strip_y, COUNT(*) n FROM events GROUP BY strip_x, strip_y ORDER BY n DESC LIMIT 5",
 "rolling 10 s avg temp (window fn)": "SELECT t, ROUND(AVG(temp_C) OVER (ORDER BY t ROWS BETWEEN 9 PRECEDING AND CURRENT ROW),2) AS T10 FROM hk WHERE t BETWEEN 55 AND 65",
 "z-score spike (CTE)": "WITH s AS (SELECT AVG(temp_C) m, AVG(temp_C*temp_C)-AVG(temp_C)*AVG(temp_C) v FROM hk) SELECT t, ROUND(temp_C,2), ROUND((temp_C-m)/sqrt(v),1) z FROM hk, s WHERE ABS(temp_C-m)/sqrt(v) > 3",
}


# ---------------------------------------------------------------- bank additions 2026-12-19
def dedupe_order(decoded):
    """Drop duplicates from decode_hex output and sort per APID by unwrapped sequence (useq)."""
    return sorted([d for d in decoded if not d.get('dup')], key=lambda d: (d['apid'], d['useq']))

def seq_check(seqs, modulo=16384):
    """Sequence-counter audit for one APID (arrival order). Unwraps the 14-bit counter.
    Returns dict(lost=[seq...] never received, dup=[seq...] received twice, out_of_order=[seq...] arrived late)."""
    seen, dup, ooo = set(), [], []; u_prev = None
    for s in seqs:
        u = s if u_prev is None else u_prev + ((s - u_prev % modulo + modulo // 2) % modulo) - modulo // 2
        if u in seen: dup.append(s); continue
        if u_prev is not None and u < u_prev: ooo.append(s)
        seen.add(u); u_prev = u if u_prev is None else max(u_prev, u)
    lost = sorted(set(range(min(seen), max(seen) + 1)) - seen)
    return dict(lost=[x % modulo for x in lost], dup=dup, out_of_order=ooo, received=len(seen))

def reassemble(stream: bytes, has_crc=True):
    """Join segmented packets (seq_flags 1=first, 0=continuation, 2=last, 3=unsegmented) per APID.
    A group is complete only if it starts with 1, ends with 2 and the seq counts are consecutive.
    Returns list of dict(apid, seqs, data, complete)."""
    groups, open_ = [], {}
    for pkt in split_stream(stream):
        h = parse_header(pkt); body = pkt[6:6 + h['data_len']]; data = body[:-2] if has_crc else body
        a, fl, sq = h['apid'], h['seq_flags'], h['seq_count']
        if fl == 3: groups.append(dict(apid=a, seqs=[sq], data=data, complete=True)); continue
        if fl == 1 or a not in open_:
            if a in open_: open_[a]['complete'] = False; groups.append(open_.pop(a))
            open_[a] = dict(apid=a, seqs=[sq], data=data, complete=(fl == 1))
        else:
            g = open_[a]; g['complete'] &= (sq - g['seqs'][-1]) % 16384 == 1; g['seqs'].append(sq); g['data'] += data
        if fl == 2: groups.append(open_.pop(a))
    for g in open_.values(): g['complete'] = False; groups.append(g)
    return groups

def decode_fixed_np(blob: bytes, fmt: str, pkt_len=None, has_crc=True):
    """Fast path for a stream of FIXED-length packets (numpy, ~50x faster than the loop for 1e5+ packets).
    Returns a numpy structured array with apid, seq, crc_ok and the payload fields (f0, f1, ...)."""
    import numpy as np
    pkt_len = pkt_len or 7 + struct.unpack(">H", blob[4:6])[0]       # from the first header's length field
    a = np.frombuffer(blob[:len(blob) // pkt_len * pkt_len], np.uint8).reshape(-1, pkt_len)
    w1 = a[:, 0].astype(np.uint16) << 8 | a[:, 1]; w2 = a[:, 2].astype(np.uint16) << 8 | a[:, 3]
    npl = struct.calcsize(fmt); data = a[:, 6:6 + npl]
    vals = np.frombuffer(data.tobytes(), dtype=np.dtype([(f'f{i}', c) for i, c in enumerate(
        [ {'I': '>u4', 'i': '>i4', 'H': '>u2', 'h': '>i2', 'B': 'u1', 'b': 'i1', 'f': '>f4', 'd': '>f8', 'Q': '>u8', 'q': '>i8'}[ch]
          for ch in fmt.lstrip('<>!=')])]))
    out = np.zeros(len(a), dtype=[('apid', 'u2'), ('seq', 'u2'), ('crc_ok', '?')] + vals.dtype.descr)
    out['apid'] = w1 & 0x7FF; out['seq'] = w2 & 0x3FFF
    for n in vals.dtype.names: out[n] = vals[n]
    if has_crc:
        tab = np.array(CRC_TABLE, np.uint16); crc = np.full(len(a), 0xFFFF, np.uint16)
        for j in range(npl): crc = ((crc << 8) & 0xFFFF) ^ tab[((crc >> 8) ^ data[:, j]) & 0xFF]
        got = a[:, 6 + npl].astype(np.uint16) << 8 | a[:, 7 + npl]; out['crc_ok'] = crc == got
    else: out['crc_ok'] = True
    return out

if __name__ == "__main__":
    db = sqlite3.connect(":memory:")
    db.create_function("sqrt", 1, math.sqrt)
    print(ingest(demo_stream(), db))
    for name, q in QUERIES.items():
        print("\n--", name); [print(r) for r in db.execute(q).fetchall()[:8]]


# ---------------------------------------------------------------- frame sync (drill R6.1)
ASM = bytes.fromhex("1ACFFC1D")
def frame_sync(stream: bytes, frame_len: int, asm: bytes = ASM, has_crc=True, flywheel=True):
    """Find fixed-length transfer frames after an Attached Sync Marker in a noisy byte stream.
    frame = ASM + body(frame_len) ; last 2 bytes of body = CRC16-CCITT over the rest.
    Search state: scan for ASM; Lock state (flywheel): expect next ASM exactly after the frame.
    A frame is accepted only if its CRC passes (so a false ASM inside data is rejected).
    Returns (frames, stats) with frames=[(offset, body_without_crc)]."""
    out, st = [], dict(found=0, crc_bad=0, resync=0, skipped_bytes=0)
    i, locked, L = 0, False, len(asm) + frame_len
    while i + L <= len(stream):
        if stream[i:i + len(asm)] != asm:
            if locked: st['resync'] += 1; locked = False
            j = stream.find(asm, i + 1)
            if j < 0: st['skipped_bytes'] += len(stream) - i; break
            st['skipped_bytes'] += j - i; i = j; continue
        body = stream[i + len(asm):i + L]
        ok = (not has_crc) or crc16_ccitt(body[:-2]) == int.from_bytes(body[-2:], "big")
        if ok:
            out.append((i, body[:-2] if has_crc else body)); st['found'] += 1
            i += L; locked = flywheel
        else:
            st['crc_bad'] += 1; locked = False; i += 1   # false/corrupt ASM: slide one byte
    return out, st


# ---------------------------------------------------------------- onboard time (drill R9)
import numpy as np

def cuc_decode(b: bytes, coarse=4, fine=2) -> float:
    """CCSDS Unsegmented Time Code (CUC, no P-field): `coarse` bytes of seconds + `fine` bytes of 2^-8k s."""
    c = int.from_bytes(b[:coarse], "big"); f = int.from_bytes(b[coarse:coarse + fine], "big")
    return c + f / 256 ** fine

def cuc_encode(t: float, coarse=4, fine=2) -> bytes:
    c = int(t); f = int(round((t - c) * 256 ** fine))
    if f == 256 ** fine: c, f = c + 1, 0
    return c.to_bytes(coarse, "big") + f.to_bytes(fine, "big")

def time_correlate(obt, ert, light_time=0.0, n_bins=20):
    """Map onboard time (OBT, s) -> UTC from ground receive times (ERT, s) with variable delay >= 0.
    ERT = UTC_gen + light_time + delay; delay only ADDS, so fit the LOWER ENVELOPE: min(ERT-OBT) per OBT bin,
    then line fit -> UTC = a + (1+drift)*OBT. Least squares on all points is biased by queueing delay.
    Returns dict(a, drift_ppm, fn)."""
    obt, ert = np.asarray(obt, float), np.asarray(ert, float) - light_time
    edges = np.linspace(obt.min(), obt.max() + 1e-9, n_bins + 1); xs, ys = [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (obt >= lo) & (obt < hi)
        if m.any(): j = np.argmin(ert[m] - obt[m]); xs.append(obt[m][j]); ys.append(ert[m][j])
    b, a = np.polyfit(xs, ys, 1)
    return dict(a=a, drift_ppm=(b - 1) * 1e6, fn=lambda o: a + b * np.asarray(o, float))

def obt_epochs(obt, ert, max_back=1.0, max_jump=None):
    """Split a packet stream (in receive order) into clock epochs: a new epoch starts when OBT goes back
    by more than max_back s (onboard reset/reboot) or jumps forward more than ERT advanced + max_jump.
    Each epoch needs its own time correlation. Returns epoch id per packet."""
    obt, ert = np.asarray(obt, float), np.asarray(ert, float); e = np.zeros(len(obt), int)
    for i in range(1, len(obt)):
        back = obt[i] < obt[i - 1] - max_back
        jump = max_jump is not None and (obt[i] - obt[i - 1]) > (ert[i] - ert[i - 1]) + max_jump
        e[i] = e[i - 1] + (back or jump)
    return e

# ---------------------------------------------------------------- bank batch 4 (2026-12-19): transfer frames + FHP
IDLE_APID = 0x7FF
def packets_to_frames(packets, data_len=64, vcid=0):
    """Pack variable-length packets back-to-back into fixed transfer-frame data fields (TM/AOS style).
    First Header Pointer (FHP) = offset of the first packet header that STARTS in the frame, 0x7FF if none.
    The tail is filled with one idle packet (APID 0x7FF). Returns list of dict(vcid, vcfc, fhp, data)."""
    stream = b"".join(packets); starts = []; o = 0
    for p in packets: starts.append(o); o += len(p)
    pad = (-len(stream)) % data_len
    if pad and pad < 8: pad += data_len
    if pad:
        starts.append(len(stream)); stream += build_packet(IDLE_APID, 0, b"\x55" * (pad - 8))
    frames = []; si = 0
    for k in range(0, len(stream), data_len):
        while si < len(starts) and starts[si] < k: si += 1
        fhp = starts[si] - k if si < len(starts) and starts[si] < k + data_len else 0x7FF
        frames.append(dict(vcid=vcid, vcfc=(k // data_len) % 256, fhp=fhp, data=stream[k:k + data_len]))
    return frames

def frames_to_packets(frames, keep_idle=False):
    """Extract packets from frames of ONE virtual channel. On a frame-count gap the partial packet is discarded and
    extraction resynchronises at the next frame's FHP (never guess across a lost frame). Returns (packets, stats)."""
    out, buf, exp, sync = [], b"", None, False; st = dict(frames=0, frame_gaps=0, dropped_bytes=0, idle=0)
    # start UNsynchronised: the first frame may begin mid-packet, so acquire at its FHP like after a gap (Codex review PR 6)
    for f in frames:
        st['frames'] += 1
        if exp is not None and f['vcfc'] != exp:
            st['frame_gaps'] += 1; st['dropped_bytes'] += len(buf); buf = b""; sync = False
        exp = (f['vcfc'] + 1) % 256
        if not sync:
            if f['fhp'] == 0x7FF: st['dropped_bytes'] += len(f['data']); continue
            st['dropped_bytes'] += f['fhp']; buf = f['data'][f['fhp']:]; sync = True
        else: buf += f['data']
        while len(buf) >= 6:
            n = 7 + struct.unpack(">H", buf[4:6])[0]
            if len(buf) < n: break
            p, buf = buf[:n], buf[n:]
            if parse_header(p)['apid'] == IDLE_APID and not keep_idle: st['idle'] += 1; continue
            out.append(p)
    return out, st


# ---------------------------------------------------------------- bank batch 5 (2026-12-19): bit fields, TC, routing
def unpack_bits(data: bytes, widths):
    """MSB-first bit-field unpacking (packed HK words, e.g. three 12-bit ADC values in 36 bits)."""
    v = int.from_bytes(data, 'big'); total = len(data) * 8; out = []; pos = total
    for w in widths: pos -= w; out.append((v >> pos) & ((1 << w) - 1))
    return out

def pack_bits(values, widths):
    """Inverse of unpack_bits; pads to whole bytes at the end (LSB side)."""
    v = 0; n = 0
    for x, w in zip(values, widths): v = (v << w) | (x & ((1 << w) - 1)); n += w
    pad = (-n) % 8; return (v << pad).to_bytes((n + pad) // 8, 'big')

def tc_status(tc_seqs, reports):
    """Match telecommands (by seq count) with verification reports [(seq, 'ACC'|'REJ'|'DONE'|'FAIL')]
    (PUS service 1 style: acceptance then completion). Result per TC: DONE, FAILED, REJECTED, ACCEPTED_PENDING, NO_ACK."""
    rank = {'ACC': 1, 'DONE': 3, 'REJ': 4, 'FAIL': 4}; name = {'ACC': 'ACCEPTED_PENDING', 'DONE': 'DONE', 'REJ': 'REJECTED', 'FAIL': 'FAILED'}
    best = {}
    for s, r in reports:
        if s not in best or rank[r] > rank[best[s]]: best[s] = r
    return {s: name[best[s]] if s in best else 'NO_ACK' for s in tc_seqs}

def route_by_service(items, routes):
    """Dispatch (service, subtype, ...) tuples to handlers by (service, subtype); unknown -> 'quarantine' (keep, alert, never drop)."""
    out = {v: [] for v in routes.values()}; out['quarantine'] = []
    for it in items: out[routes.get((it[0], it[1]), 'quarantine')].append(it)
    return out


# ---------------------------------------------------------------- bit-packed events (drill R16.1)
class BitWriter:
    def __init__(self): self.acc = 0; self.n = 0
    def write(self, v, bits):
        assert 0 <= v < (1 << bits), (v, bits); self.acc = (self.acc << bits) | v; self.n += bits
    def bytes(self):
        pad = (-self.n) % 8; return (self.acc << pad).to_bytes((self.n + pad) // 8, "big")

class BitReader:
    """MSB-first bit reader over bytes. read(bits) -> int; raises EOFError past the end."""
    def __init__(self, b: bytes): self.v = int.from_bytes(b, "big"); self.N = len(b) * 8; self.p = 0
    def read(self, bits):
        if self.p + bits > self.N: raise EOFError
        self.p += bits; return (self.v >> (self.N - self.p)) & ((1 << bits) - 1)
    def align(self): self.p += (-self.p) % 8
    def left(self): return self.N - self.p

EV_SYNC = 0xEB90
def pack_events(events):
    """events: list of (t_us:int32, [(layer 0-15, strip 0-15, adc 0-16383), ...]).
    Format per event: sync16, nhit8, time32, nhit x (layer4 strip4 adc14) = 22 bits/hit, byte-aligned, + XOR8."""
    out = b""
    for t, hits in events:
        w = BitWriter(); w.write(EV_SYNC, 16); w.write(len(hits), 8); w.write(t, 32)
        for l, s, a in hits: w.write(l, 4); w.write(s, 4); w.write(a, 14)
        b = w.bytes(); x = 0
        for c in b: x ^= c
        out += b + bytes([x])
    return out

def unpack_events(blob: bytes):
    """Decode pack_events output; on bad checksum or bad sync, resync at the next 0xEB90. Returns (events, stats)."""
    ev, st, i = [], dict(ok=0, bad=0, skipped=0), 0
    while i + 8 <= len(blob):
        if int.from_bytes(blob[i:i + 2], "big") != EV_SYNC:
            j = blob.find(b"\xEB\x90", i + 1); j = len(blob) if j < 0 else j
            st['skipped'] += j - i; i = j; continue
        nh = blob[i + 2]; L = (16 + 8 + 32 + 22 * nh + 7) // 8
        body = blob[i:i + L]; x = 0
        for c in body: x ^= c
        if i + L >= len(blob) or x != blob[i + L]:
            st['bad'] += 1; i += 1; continue
        r = BitReader(body); r.read(16); r.read(8); t = r.read(32)
        ev.append((t, [(r.read(4), r.read(4), r.read(14)) for _ in range(nh)])); st['ok'] += 1; i += L + 1
    return ev, st


# ---------------------------------------------------------------- schema evolution (drill R20.1)
class DecoderRegistry:
    """Decode HK whose layout changes with payload firmware. Key = (apid, layout id) where the layout id is a byte
    in the data field (preferred) or else chosen by OBT effective-from. Unknown layout or wrong length -> quarantine
    (keep raw bytes + reason), never drop: decode later when the ICD arrives. fmt = struct format, names = fields."""
    def __init__(self): self.reg = {}
    def add(self, apid, layout, fmt, names, scale=None):
        assert struct.calcsize(fmt) and len(names) == len(struct.unpack(fmt, bytes(struct.calcsize(fmt))))
        self.reg[(apid, layout)] = (fmt, names, scale or {})
    def decode(self, apid, data: bytes):
        layout = data[0]; k = (apid, layout)
        if k not in self.reg: return None, f'unknown layout {layout}'
        fmt, names, sc = self.reg[k]; n = struct.calcsize(fmt)
        if len(data) - 1 != n: return None, f'length {len(data)-1} != {n}'
        v = dict(zip(names, struct.unpack(fmt, data[1:])))
        for f, (a, b) in sc.items(): v[f] = a * v[f] + b
        v['layout'] = layout; return v, None

# ---------------------------------------------------------------- drill R30 (20 Dec): DAG rebuild, dropbox manifest, Parquet layout
import hashlib as _hl, json as _json, os as _os

def dag_rebuild(dag, inputs_hash, built):
    """dag: product -> list of inputs (files, configs, or other products). inputs_hash: leaf name -> content hash.
    built: product -> hash recorded at last build (hash of its inputs' hashes). Returns (to_rebuild in topological order,
    new hashes). Rebuild only when an input's content hash changed (make-like, but content-based, not mtime)."""
    order, seen = [], set()
    def visit(n):
        if n in seen or n not in dag: return
        for d in dag[n]: visit(d)
        seen.add(n); order.append(n)
    for n in dag: visit(n)
    h = dict(inputs_hash); todo = []
    for n in order:
        h[n] = _hl.sha256('|'.join(f'{d}:{h[d]}' for d in sorted(dag[n])).encode()).hexdigest()[:12]
        if built.get(n) != h[n]: todo.append(n)
    return todo, h

def scan_dropbox(folder):
    """Partner delivery folder. Accept a file only if: <name>.done marker exists AND manifest.json lists it with matching
    size + sha256. Partial uploads (no .done), corrupt or unlisted files are reported, never ingested. Returns dict."""
    man_p = _os.path.join(folder, 'manifest.json'); man = _json.load(open(man_p)) if _os.path.exists(man_p) else {}
    ok, partial, bad, unlisted = [], [], [], []
    for f in sorted(_os.listdir(folder)):
        if f in ('manifest.json',) or f.endswith('.done') or f.endswith('.tmp'): continue
        p = _os.path.join(folder, f)
        if not _os.path.exists(p + '.done'): partial.append(f); continue
        if f not in man: unlisted.append(f); continue
        b = open(p, 'rb').read()
        if len(b) != man[f]['size'] or _hl.sha256(b).hexdigest() != man[f]['sha256']: bad.append(f); continue
        ok.append(f)
    return dict(ok=ok, partial=partial, bad=bad, unlisted=unlisted)


# ---- R40: versioned packet definitions (MIB/XTCE-like) + batched DB writes ----
PKTDEF_DDL = """
CREATE TABLE pktdef(apid INT, fmt_ver INT, valid_from REAL, valid_to REAL,
                    name TEXT, pos INT, width INT, a REAL, b REAL,
                    PRIMARY KEY(apid, fmt_ver, name));
"""

def load_defs(db, rows):
    db.executescript(PKTDEF_DDL)
    db.executemany('INSERT INTO pktdef VALUES (?,?,?,?,?,?,?,?,?)', rows)


def decode_versioned(db, apid, t, data: bytes, force_ver=None):
    """Pick the definition valid at packet time t (or force_ver), unpack fields in pos order,
    apply eng = a*raw + b. Returns (fmt_ver, {name: eng})."""
    if force_ver is None:
        r = db.execute('SELECT fmt_ver FROM pktdef WHERE apid=? AND valid_from<=? AND ?<valid_to '
                       'GROUP BY fmt_ver ORDER BY fmt_ver DESC LIMIT 1', (apid, t, t)).fetchone()
        if r is None: raise KeyError(f'no definition for apid {apid} at {t}')
        ver = r[0]
    else:
        ver = force_ver
    f = db.execute('SELECT name, width, a, b FROM pktdef WHERE apid=? AND fmt_ver=? ORDER BY pos',
                   (apid, ver)).fetchall()
    nbits = sum(w for _, w, _, _ in f)
    if (nbits + 7) // 8 != len(data):   # length check = cheap guard against wrong definition
        raise ValueError(f'apid {apid} fmt_ver {ver} needs {(nbits + 7) // 8} B, packet has {len(data)} B')
    raw = unpack_bits(data, [w for _, w, _, _ in f])
    return ver, {n: a * v + b for (n, _, a, b), v in zip(f, raw)}


def bench_batches(rows, sizes=(1, 100, 10000), path=None):
    """Insert rows into SQLite with commit every `size` rows. Returns {size: rows/s}.
    Use a file path for realistic fsync cost (':memory:' hides it)."""
    import time, os, tempfile
    out = {}
    for s in sizes:
        p = path or os.path.join(tempfile.mkdtemp(), 'b.db')
        db = sqlite3.connect(p); db.execute('CREATE TABLE ev(t REAL, ch INT, adc INT)')
        t0 = time.perf_counter()
        for i in range(0, len(rows), s):
            db.executemany('INSERT INTO ev VALUES (?,?,?)', rows[i:i + s]); db.commit()
        out[s] = len(rows) / (time.perf_counter() - t0); db.close(); os.remove(p)
    return out


# ---- R50: quality bitmask, VC frame count unwrap with receive time, archive hash chain ----
QF = dict(CRC_BAD=1, GAP_BEFORE=2, SATURATED=4, HV_RAMP=8, ECLIPSE=16, CAL_EXTRAP=32, TIME_UNCERT=64)
QF_BLOCKING = QF['CRC_BAD'] | QF['SATURATED'] | QF['HV_RAMP'] | QF['CAL_EXTRAP']   # science-unusable

QF_SQL = {
    # L1 row inherits OR of its L0 flags + own flags; SQLite has bitwise | and &
    'good': "SELECT COUNT(*) FROM l1 WHERE (qf & :block) = 0",
    'by_flag': "SELECT :name, SUM((qf & :bit) != 0) FROM l1",
    'l2_hour': """SELECT CAST(t/3600 AS INT) h, COUNT(*) n, SUM((qf & :block)=0) n_good,
                  1.0*SUM((qf & :block)=0)/COUNT(*) frac_good FROM l1 GROUP BY h""",
}


def unwrap_frame_count(fc, ert, frame_period, modulo=256):
    """VC frame counter wraps every `modulo` frames. Use receive time difference to choose
    the number of wraps: n_lost = round((dt/period - dfc) / modulo)*modulo + dfc - 1.
    Returns (absolute counts, lost frames per gap). Naive modulo unwrap is wrong when gap >= modulo."""
    fc = np.asarray(fc, np.int64); ert = np.asarray(ert, float)
    out = [int(fc[0])]; lost = []
    for i in range(1, len(fc)):
        dfc = (fc[i] - fc[i - 1]) % modulo
        expect = (ert[i] - ert[i - 1]) / frame_period
        k = int(round((expect - dfc) / modulo)); step = dfc + max(k, 0) * modulo
        out.append(out[-1] + step); lost.append(step - 1)
    return np.array(out), np.array(lost)


def hash_chain(records, seed=b'MATCH-L0'):
    """Each manifest entry h_i = sha256(h_{i-1} || sha256(file_i)). Publishing the last head
    (e.g. daily, in a signed email/ticket) makes any later edit/delete/reorder detectable."""
    h = _hl.sha256(seed).hexdigest(); heads = []
    for name, blob in records:
        h = _hl.sha256((h + _hl.sha256(blob).hexdigest()).encode()).hexdigest(); heads.append((name, h))
    return heads


def verify_chain(records, heads, seed=b'MATCH-L0'):
    """Return index of first mismatch (or None if intact)."""
    re = hash_chain(records, seed)
    for i, (a, b) in enumerate(zip(re, heads)):
        if a != b: return i
    return None if len(re) == len(heads) else min(len(re), len(heads))


# ---------------------------------------------------------------- drill R60 helpers
def vc_demux(frames, idle_vcid=63):
    """Split interleaved transfer frames by virtual channel; per-VC 8-bit frame counter gap/duplicate check
    (counters are independent per VC — a global counter check gives false gaps). frames: dicts(vcid, vcfc, data).
    Returns ({vcid: [frames]}, stats{vcid: dict(n, gaps_frames, dup)}), idle VC dropped."""
    out, st, last = {}, {}, {}
    for f in frames:
        v = f['vcid']
        if v == idle_vcid: continue
        s = st.setdefault(v, dict(n=0, gaps_frames=0, dup=0))
        if v in last:
            d = (f['vcfc'] - last[v]) % 256
            if d == 0: s['dup'] += 1; continue
            s['gaps_frames'] += d - 1
        last[v] = f['vcfc']; s['n'] += 1; out.setdefault(v, []).append(f)
    return out, st

STAGING_VALIDATE_SQL = """
-- data contract on load: rows from staging go to hk (typed, constrained) or to reject with ALL reasons (never silently dropped)
WITH v AS (
  SELECT rowid AS rid, *,
    TRIM(CASE WHEN apid NOT IN (SELECT apid FROM apids) THEN 'unknown_apid ' ELSE '' END ||
         CASE WHEN t IS NULL OR t < :t_min OR t > :t_max THEN 'time_out_of_range ' ELSE '' END ||
         CASE WHEN value IS NULL OR value <> value THEN 'null_or_nan ' ELSE '' END ||
         CASE WHEN value IS NOT NULL AND (value < (SELECT lo FROM apids a WHERE a.apid = s.apid) OR value > (SELECT hi FROM apids a WHERE a.apid = s.apid))
              THEN 'physically_impossible ' ELSE '' END ||
         CASE WHEN EXISTS (SELECT 1 FROM hk h WHERE h.apid = s.apid AND h.t = s.t) THEN 'duplicate ' ELSE '' END) AS why
  FROM staging s)
SELECT rid, apid, t, value, why FROM v;"""

# --- drill R70 (pipeline cycle 7): COP-1 FARM, two-station merge with seq-count wrap, deterministic reprocessing ---
def farm1(frames, vr=0, w=10):
    """Simplified CCSDS COP-1 FARM (receiver) for Type-AD TC frames. frames: list of N(S) (mod 256) in arrival order.
    Accept only N(S)==V(R); N(S) ahead within positive window -> discard + retransmit flag; behind (within W) -> discard
    duplicate; outside the window -> Lockout (needs Unlock BC). Returns (accepted list, CLCW-like log [(N(S), action, V(R), retx, lockout)])."""
    acc, log, retx, lock = [], [], False, False
    for ns in frames:
        if lock: log.append((ns, 'discard-lockout', vr, retx, lock)); continue
        d = (ns - vr) % 256
        if d == 0: acc.append(ns); vr = (vr + 1) % 256; retx = False; act = 'accept'
        elif d < w // 2 + 1: retx = True; act = 'discard-ahead'
        elif d > 256 - (w // 2 + 1): act = 'discard-dup'
        else: lock = True; act = 'LOCKOUT'
        log.append((ns, act, vr, retx, lock))
    return acc, log

MERGE_STATIONS_SQL = """
-- best copy per packet from overlapping passes; seq count wraps at 16384 -> key on (apid, unwrapped seq)
WITH b AS (SELECT apid, MIN(obt) AS t0 FROM raw GROUP BY apid),      -- once per APID (correlated subquery per row: 81 s)
u AS (
  SELECT raw.*, seq + 16384 * CAST(ROUND((obt - b.t0 - seq * :dt) / (16384 * :dt)) AS INT) AS useq
  FROM raw JOIN b USING (apid)),
r AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY apid, useq ORDER BY crc_ok DESC, rs_corr ASC, ert ASC) AS rk FROM u)
SELECT apid, useq, seq, obt, station, crc_ok, rs_corr FROM r WHERE rk = 1 ORDER BY apid, useq
"""
GAPS_SQL = """
SELECT apid, prev_useq + 1 AS gap_from, useq - 1 AS gap_to, useq - prev_useq - 1 AS n_missing FROM (
  SELECT apid, useq, LAG(useq) OVER (PARTITION BY apid ORDER BY useq) AS prev_useq FROM best)
WHERE useq - prev_useq > 1
"""

def l1_digest(values, mode='naive'):
    """Deterministic L1 checksum: naive float sum depends on order/partitioning; 'fsum' (exact, order-free) or
    integer counts give bit-identical results across reruns/worker counts."""
    import hashlib, math
    if mode == 'naive':                      # plain left-to-right accumulation, like a C/Java/SQL SUM loop.
        s = 0.0                              # NB: Python >= 3.12 builtin sum() is compensated, numpy sum is pairwise
        for v in values: s += v
    else: s = math.fsum(values)
    return hashlib.sha256(repr(s).encode()).hexdigest()[:12], s

# --- drill R80 (pipeline cycle 8): segmented packets, interleaved RS burst tolerance, idempotent incremental rollup ---
def reassemble_segments(packets):
    """CCSDS Space Packet segmentation: seq flags 1=first, 0=continuation, 2=last, 3=unsegmented.
    packets: [(apid, seq14, flags, payload bytes)] in arrival order, APIDs may interleave. Per APID: a group is valid only
    if first..last with consecutive seq counts. Returns (complete [(apid, first_seq, bytes)], discarded [(apid, first_seq, reason)])."""
    st = {}; done, bad = [], []
    for apid, seq, fl, pl in packets:
        cur = st.get(apid)
        if fl == 3:
            if cur: bad.append((apid, cur['s0'], 'no LAST before unsegmented')); st.pop(apid)
            done.append((apid, seq, pl)); continue
        if fl == 1:
            if cur: bad.append((apid, cur['s0'], 'new FIRST before LAST'))
            st[apid] = {'s0': seq, 'last': seq, 'buf': [pl]}; continue
        if not cur: bad.append((apid, seq, 'orphan continuation/last')); continue
        if seq != (cur['last'] + 1) % 16384:
            bad.append((apid, cur['s0'], f'gap {cur["last"]}->{seq}')); st.pop(apid); continue
        cur['buf'].append(pl); cur['last'] = seq
        if fl == 2: done.append((apid, cur['s0'], b''.join(cur['buf']))); st.pop(apid)
    for apid, cur in st.items(): bad.append((apid, cur['s0'], 'open at end of pass'))
    return done, bad

def rs_interleave_ok(burst_start_bit, burst_bits, I=5, n=255, t=16):
    """RS(255,223) interleaved depth I: symbol k of the frame belongs to codeword k % I. A bit burst touches a range of
    symbols; frame decodes iff every codeword has <= t symbol errors. Returns (ok, max symbol errors per codeword)."""
    s0 = burst_start_bit // 8; s1 = (burst_start_bit + burst_bits - 1) // 8
    per = [0] * I
    for s in range(s0, min(s1, n * I - 1) + 1): per[s % I] += 1
    return max(per) <= t, max(per)

ROLLUP_DDL = """
CREATE TABLE IF NOT EXISTS rollup_day(day TEXT, apid INT, n INT, sum_e REAL, PRIMARY KEY(day, apid));
CREATE TABLE IF NOT EXISTS batch_ledger(batch_id TEXT PRIMARY KEY, applied_utc TEXT);
"""
def apply_batch(con, batch_id, rows, idempotent=True):
    """Incremental rollup: rows [(day, apid, e)]. UPSERT n = n + excluded.n is NOT idempotent (replay double-counts);
    guard by inserting batch_id into a ledger in the SAME transaction. Returns True if applied."""
    with con:
        if idempotent:
            if con.execute('INSERT OR IGNORE INTO batch_ledger VALUES (?, datetime())', (batch_id,)).rowcount == 0: return False
        agg = {}
        for d, a, e in rows: k = (d, a); n, s = agg.get(k, (0, 0.0)); agg[k] = (n + 1, s + e)
        con.executemany("""INSERT INTO rollup_day VALUES (?,?,?,?) ON CONFLICT(day, apid)
                           DO UPDATE SET n = n + excluded.n, sum_e = sum_e + excluded.sum_e""",
                        [(d, a, n, s) for (d, a), (n, s) in agg.items()])
    return True
