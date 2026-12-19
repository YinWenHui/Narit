"""pytest -q test_flask.py"""
import os, tempfile
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "f.db")
import flask_app as F
c = F.app.test_client()

def test_flask_roundtrip():
    assert c.get("/health").json == {"status": "ok"}
    assert c.post("/ingest/samples", json=[{"t": 1, "channel": "bus_V", "value": 28.1}, {"t": 2, "channel": "bus_V", "value": 28.2}]).json == {"inserted": 2}
    j = c.get("/telemetry?channel=bus_V").json; assert j["v"] == [28.1, 28.2]
    assert c.post("/ingest/samples", json={"x": 1}).status_code == 400
    assert c.post("/ingest/samples", json=[{"t": 1}]).status_code == 400
