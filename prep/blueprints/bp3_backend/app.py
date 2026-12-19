"""B3 back end: telemetry ingest + query API (FastAPI + SQLite, B2 schema).
Run:   uvicorn app:app --port 8000        (or: python app.py)   docs at http://localhost:8000/docs
Env:   DB_PATH (default ./telemetry.db)   SEED=1 -> preload 24 h synthetic MATCH-like HK on start
Endpoints
  GET  /health                         liveness + row counts
  GET  /channels                       channel list with limits
  POST /ingest/samples   JSON          [{"t": 1798761600, "channel": "bus_V", "value": 28.1}, ...]
  POST /ingest/csv       text/csv      wide CSV: time,ch1,ch2,... (time ISO-8601 or unix s)
  POST /ingest/packets   JSON          {"hex": "0101c000000b..."}  CCSDS HK packets (>IhHH + CRC16)
  GET  /telemetry        ?channel=&start=&end=&limit=
  GET  /telemetry/latest
  GET  /stats            ?channel=&bucket=3600
  GET  /anomalies        ?channel=&k=6   limit + rolling robust-z detection on the fly
  GET  /alerts           ?unacked=true
  POST /alerts           JSON [{t, channel, value, rule, severity}]  (AI/FDIR detectors push here)
  GET  /stream           ?n=5&interval=1  Server-Sent Events with the latest values
  GET  /                   serves ../bp4_frontend/dashboard.html (same origin, no CORS issue)
"""
import os, sys, io, csv, json, time, struct, sqlite3, asyncio, threading, datetime as dt
from typing import List, Optional
import numpy as np
from fastapi import FastAPI, HTTPException, Request, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import synth  # noqa: E402

DB_PATH = os.environ.get("DB_PATH", os.path.join(HERE, "telemetry.db"))
SCHEMA = open(os.path.join(HERE, "..", "bp2_database", "schema_sqlite.sql")).read()
APID_HK = 0x101

app = FastAPI(title="MATCH-like telemetry API (blueprint B3)", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])  # dashboard opened from file://


_local = threading.local()


def db():
    """One SQLite connection per worker thread (FastAPI runs sync endpoints in a thread pool;
    sharing one connection across threads corrupts cursors under concurrent requests)."""
    con = getattr(_local, "con", None)
    if con is None or getattr(_local, "path", None) != DB_PATH:
        con = sqlite3.connect(DB_PATH, timeout=30); con.row_factory = sqlite3.Row
        con.execute("PRAGMA journal_mode=WAL"); _local.con, _local.path = con, DB_PATH
    return con


def init(seed=False):
    con = db(); con.executescript(SCHEMA)
    for i, (n, (u, lo, hi)) in enumerate(synth.CHANNELS.items()):
        con.execute("INSERT OR IGNORE INTO channel VALUES (?,?,?,?,?,?)", (i + 1, n, u, lo, hi, "payload"))
    if seed and con.execute("SELECT COUNT(*) FROM hk_sample").fetchone()[0] == 0:
        t, d, _, _ = synth.hk(); t0 = int(synth.T0.timestamp())
        insert_samples(con, [(int(t0 + t[i]), n, float(d[n][i])) for n in d for i in range(len(t))])
    con.commit(); return con



def chan_map(con):
    return {r["name"]: (r["id"], r["lo"], r["hi"]) for r in con.execute("SELECT * FROM channel")}


def insert_samples(con, rows):
    """rows: (t_unix, channel_name, value). Unknown channels are created. Returns (inserted, alerts)."""
    cm = chan_map(con); n_al = 0
    for _, name, _ in rows:
        if name not in cm:
            nid = (con.execute("SELECT COALESCE(MAX(id),0)+1 FROM channel").fetchone()[0])
            con.execute("INSERT INTO channel (id, name) VALUES (?,?)", (nid, name)); cm[name] = (nid, None, None)
    con.executemany("INSERT OR REPLACE INTO hk_sample (channel_id, t, value) VALUES (?,?,?)",
                    [(cm[n][0], t, v) for t, n, v in rows])          # PK (channel,t): re-sent data is idempotent
    al = [(t, cm[n][0], v, f"OOL [{cm[n][1]},{cm[n][2]}]", "warning") for t, n, v in rows
          if cm[n][1] is not None and not (cm[n][1] <= v <= cm[n][2])]
    con.executemany("INSERT INTO alert (t, channel_id, value, rule, severity) VALUES (?,?,?,?,?)", al)
    con.commit(); return len(rows), len(al)


def parse_time(s: str) -> int:
    try: return int(float(s))
    except ValueError: return int(dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


init(seed=os.environ.get("SEED") == "1")


class _Con:  # CON.x(...) -> this thread's connection
    def __getattr__(self, k): return getattr(db(), k)


CON = _Con()


class Sample(BaseModel):
    t: float = Field(..., description="unix seconds UTC")
    channel: str = Field(..., min_length=1, max_length=64)
    value: float


class HexIn(BaseModel):
    hex: str


class AlertIn(BaseModel):
    t: float
    channel: str
    value: Optional[float] = None
    rule: str = Field(..., max_length=200)
    severity: str = Field("warning", pattern="^(info|warning|critical)$")


@app.get("/health")
def health():
    c = CON.execute("SELECT (SELECT COUNT(*) FROM hk_sample), (SELECT COUNT(*) FROM alert), (SELECT COUNT(*) FROM packet_log)").fetchone()
    return {"status": "ok", "samples": c[0], "alerts": c[1], "packets": c[2], "db": os.path.basename(DB_PATH)}


@app.get("/channels")
def channels():
    return [dict(r) for r in CON.execute("SELECT id, name, unit, lo, hi FROM channel ORDER BY id")]


@app.post("/ingest/samples")
def ingest_samples(samples: List[Sample]):
    n, a = insert_samples(CON, [(int(s.t), s.channel, s.value) for s in samples]); return {"inserted": n, "alerts": a}


@app.post("/ingest/csv")
async def ingest_csv(request: Request):
    text = (await request.body()).decode("utf-8-sig")
    rd = csv.reader(io.StringIO(text.strip()))
    head = next(rd); rows = []
    if len(head) < 2: raise HTTPException(400, "need header: time,channel1,...")
    for ln, r in enumerate(rd, 2):
        try:
            t = parse_time(r[0])
            rows += [(t, h.strip(), float(v)) for h, v in zip(head[1:], r[1:]) if v.strip() not in ("", "nan", "NaN")]
        except (ValueError, IndexError) as e:
            raise HTTPException(400, f"line {ln}: {e}")
    n, a = insert_samples(CON, rows); return {"inserted": n, "alerts": a, "channels": head[1:]}


@app.post("/ingest/packets")
def ingest_packets(body: HexIn):
    """Decode a hex stream of CCSDS space packets (6-byte header, payload >IhHH, CRC-16/CCITT-FALSE)."""
    try: raw = bytes.fromhex("".join(body.hex.split()))
    except ValueError: raise HTTPException(400, "not hex")
    i = 0; out = dict(packets=0, crc_bad=0, lost=0, samples=0); last = CON.execute(
        "SELECT seq FROM packet_log WHERE apid=? ORDER BY rowid DESC LIMIT 1", (APID_HK,)).fetchone()
    last = last[0] if last else None; rows = []
    while i + 6 <= len(raw):
        w1, w2, ln = struct.unpack(">HHH", raw[i:i + 6]); apid, seq = w1 & 0x7FF, w2 & 0x3FFF
        body_ = raw[i + 6:i + 7 + ln]; i += 7 + ln
        if len(body_) < ln + 1: raise HTTPException(400, "truncated packet")
        data, crc = body_[:-2], struct.unpack(">H", body_[-2:])[0]; ok = synth.crc16_ccitt(data) == crc
        gap = 0 if last is None else (seq - last - 1) & 0x3FFF; last = seq
        out["packets"] += 1; out["crc_bad"] += (not ok); out["lost"] += gap
        CON.execute("INSERT OR REPLACE INTO packet_log VALUES (?,?,?,?,?)", (apid, seq, int(time.time()), int(ok), gap))
        if ok and apid == APID_HK and len(data) == struct.calcsize(synth.HK_FMT):
            t, temp, bus, rate = struct.unpack(synth.HK_FMT, data)
            rows += [(t, "temp_elec_C", temp / 100), (t, "bus_V", bus / 1000), (t, "count_rate", float(rate))]
    if rows: out["samples"] = insert_samples(CON, rows)[0]
    CON.commit(); return out


@app.get("/telemetry")
def telemetry(channel: str, start: Optional[float] = None, end: Optional[float] = None, limit: int = Query(5000, le=100000)):
    cm = chan_map(CON)
    if channel not in cm: raise HTTPException(404, f"unknown channel {channel}")
    rows = CON.execute("SELECT t, value FROM hk_sample WHERE channel_id=? AND t>=? AND t<=? ORDER BY t LIMIT ?",
                       (cm[channel][0], start or 0, end or 4e9, limit)).fetchall()
    return {"channel": channel, "lo": cm[channel][1], "hi": cm[channel][2], "t": [r[0] for r in rows], "v": [r[1] for r in rows]}


@app.get("/telemetry/latest")
def latest():
    q = """SELECT c.name, c.unit, c.lo, c.hi, s.t, s.value FROM channel c JOIN hk_sample s ON s.channel_id=c.id
           WHERE s.t = (SELECT MAX(t) FROM hk_sample WHERE channel_id=c.id) ORDER BY c.id"""
    return [dict(r) for r in CON.execute(q)]


@app.get("/stats")
def stats(channel: str, bucket: int = 3600):
    cm = chan_map(CON)
    if channel not in cm: raise HTTPException(404, f"unknown channel {channel}")
    q = f"""SELECT (t/{int(bucket)})*{int(bucket)} b, COUNT(*) n, MIN(value) vmin, AVG(value) vavg, MAX(value) vmax
            FROM hk_sample WHERE channel_id=? GROUP BY b ORDER BY b"""
    return [dict(r) for r in CON.execute(q, (cm[channel][0],))]


def robust_flags(v, k=6.0, w=31):
    """Rolling-median residual + MAD z-score (robust to the orbit cycle). Returns bool array."""
    v = np.asarray(v, float); n = len(v)
    if n < w: return np.zeros(n, bool)
    pad = np.pad(v, (w // 2, w // 2), mode="edge")
    med = np.median(np.lib.stride_tricks.sliding_window_view(pad, w), axis=1)
    r = v - med; mad = 1.4826 * np.median(np.abs(r - np.median(r))) or 1e-9
    return np.abs(r) / mad > k


@app.get("/anomalies")
def anomalies(channel: str, k: float = 6.0):
    d = telemetry(channel, limit=100000); v = np.array(d["v"]); t = np.array(d["t"])
    lim = np.zeros(len(v), bool)
    if d["lo"] is not None: lim = (v < d["lo"]) | (v > d["hi"])
    rz = robust_flags(v, k)
    # stuck: >= 20 identical consecutive samples
    same = np.r_[False, np.diff(v) == 0]; stuck = np.zeros(len(v), bool); run = 0
    for i, s in enumerate(same):
        run = run + 1 if s else 0
        if run >= 19: stuck[i - run:i + 1] = True
    idx = np.where(lim | rz | stuck)[0]
    return {"channel": channel, "n": len(v), "flagged": len(idx),
            "points": [{"t": int(t[i]), "v": float(v[i]), "why": [w for w, f in (("limit", lim), ("robust_z", rz), ("stuck", stuck)) if f[i]]}
                       for i in idx[:2000]]}


@app.get("/alerts")
def alerts(unacked: bool = True, limit: int = 200):
    q = "SELECT a.id, a.t, c.name channel, a.value, a.rule, a.severity, a.ack_by FROM alert a JOIN channel c ON c.id=a.channel_id"
    q += " WHERE a.ack_by IS NULL" if unacked else ""
    return [dict(r) for r in CON.execute(q + " ORDER BY a.t DESC LIMIT ?", (limit,))]


@app.post("/alerts")
def post_alerts(alerts: List[AlertIn]):
    """External detectors (e.g. B5 AI/FDIR) push alerts here; they appear in the dashboard alert table."""
    cm = chan_map(CON); bad = [a.channel for a in alerts if a.channel not in cm]
    if bad: raise HTTPException(404, f"unknown channel(s): {sorted(set(bad))}")
    CON.executemany("INSERT INTO alert (t, channel_id, value, rule, severity) VALUES (?,?,?,?,?)",
                    [(int(a.t), cm[a.channel][0], a.value, a.rule, a.severity) for a in alerts])
    CON.commit(); return {"inserted": len(alerts)}


@app.post("/alerts/{alert_id}/ack")
def ack(alert_id: int, by: str = "operator"):
    cur = CON.execute("UPDATE alert SET ack_by=?, ack_t=? WHERE id=?", (by, int(time.time()), alert_id)); CON.commit()
    if cur.rowcount == 0: raise HTTPException(404, "no such alert")
    return {"acked": alert_id}


@app.get("/stream")
async def stream(n: int = 5, interval: float = 1.0):
    async def gen():
        for _ in range(n):
            yield f"data: {json.dumps(latest())}\n\n"; await asyncio.sleep(interval)
    return StreamingResponse(gen(), media_type="text/event-stream")


@app.get("/")
def index():
    return FileResponse(os.path.join(HERE, "..", "bp4_frontend", "dashboard.html"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
