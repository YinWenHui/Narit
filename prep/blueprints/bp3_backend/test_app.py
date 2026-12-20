"""pytest -q test_app.py  (fresh temp DB, synthetic data)"""
import os, sys, tempfile, importlib
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "t.db"); os.environ["SEED"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "common"))
from fastapi.testclient import TestClient
import app as A, synth
c = TestClient(A.app)


def test_health_seeded():
    j = c.get("/health").json(); assert j["status"] == "ok" and j["samples"] == 8640 * 6


def test_channels(): assert [x["name"] for x in c.get("/channels").json()][:2] == ["temp_det_C", "temp_elec_C"]


def test_ingest_samples_and_validation():
    r = c.post("/ingest/samples", json=[{"t": 1, "channel": "new_ch", "value": 3.5}, {"t": 2, "channel": "bus_V", "value": 30.0}])
    assert r.json() == {"inserted": 2, "alerts": 1}
    assert c.post("/ingest/samples", json=[{"t": "x", "channel": "a", "value": 1}]).status_code == 422
    # idempotent: same sample again does not duplicate
    c.post("/ingest/samples", json=[{"t": 1, "channel": "new_ch", "value": 3.5}])
    assert len(c.get("/telemetry", params={"channel": "new_ch"}).json()["v"]) == 1


def test_ingest_csv():
    csv = "time,temp_X,bus_V\n2027-01-02T00:00:00Z,20.5,28.0\n2027-01-02T00:00:10Z,21.0,26.0\n"
    j = c.post("/ingest/csv", content=csv, headers={"content-type": "text/csv"}).json()
    assert j["inserted"] == 4 and j["alerts"] == 1
    assert c.post("/ingest/csv", content="time,a\nbad,1\n").status_code == 400


def test_ingest_packets_crc_and_gaps():
    hexs = b"".join(synth.hk_packets(20, drop=(5,), corrupt=(9,))).hex()
    j = c.post("/ingest/packets", json={"hex": hexs}).json()
    assert j == {"packets": 19, "crc_bad": 1, "lost": 1, "samples": 54}
    assert c.post("/ingest/packets", json={"hex": "zz"}).status_code == 400


def test_query_stats_latest():
    t = c.get("/telemetry", params={"channel": "bus_V", "start": 1798761600, "end": 1798761700}).json()
    assert len(t["t"]) == 11 and t["lo"] == 27.0
    assert len(c.get("/stats", params={"channel": "temp_det_C"}).json()) == 24
    assert len(c.get("/telemetry/latest").json()) >= 6
    assert c.get("/telemetry", params={"channel": "nope"}).status_code == 404


def test_anomalies_find_injected():
    a = c.get("/anomalies", params={"channel": "hv_bias_V"}).json()
    assert any("stuck" in p["why"] for p in a["points"])
    s = c.get("/anomalies", params={"channel": "temp_elec_C"}).json()
    t_spike = int(synth.T0.timestamp()) + 15000
    assert any(p["t"] == t_spike and "robust_z" in p["why"] for p in s["points"])
    b = c.get("/anomalies", params={"channel": "bus_V"}).json()
    assert sum("limit" in p["why"] for p in b["points"]) >= 31


def test_alerts_ack():
    al = c.get("/alerts").json(); assert al
    assert c.post(f"/alerts/{al[0]['id']}/ack").status_code == 200
    assert c.post("/alerts/999999/ack").status_code == 404


def test_stream_sse():
    with c.stream("GET", "/stream", params={"n": 2, "interval": 0}) as r:
        body = "".join(r.iter_text())
    assert body.count("data: ") == 2


def test_post_alerts_from_ai():
    j = c.post("/alerts", json=[{"t": 1798800000, "channel": "temp_det_C", "value": 9.1, "rule": "AI CUSUM drift", "severity": "warning"}]).json()
    assert j == {"inserted": 1}
    assert any(a["rule"] == "AI CUSUM drift" for a in c.get("/alerts", params={"limit": 1000}).json())
    assert c.post("/alerts", json=[{"t": 1, "channel": "nope", "rule": "x"}]).status_code == 404
    assert c.post("/alerts", json=[{"t": 1, "channel": "bus_V", "rule": "x", "severity": "panic"}]).status_code == 422


def test_concurrent_reads_are_consistent():
    """Regression: one shared SQLite connection gave wrong 404s when the dashboard fetched 6 channels at once."""
    from concurrent.futures import ThreadPoolExecutor
    names = [x["name"] for x in c.get("/channels").json()][:6] * 5
    with ThreadPoolExecutor(12) as ex:
        res = list(ex.map(lambda n: (n, c.get("/telemetry", params={"channel": n, "limit": 100000})), names))
    assert all(r.status_code == 200 and r.json()["channel"] == n and len(r.json()["v"]) >= 8640 for n, r in res)
