"""B3 minimal Flask version (if the exam says Flask). Same DB + JSON shapes as app.py, 3 endpoints.
Run: python flask_app.py   -> http://localhost:5000
"""
import os, sqlite3
from flask import Flask, request, jsonify, abort

DB = os.environ.get("DB_PATH", "telemetry_flask.db")
app = Flask(__name__)


def con():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS hk(channel TEXT, t INTEGER, value REAL, PRIMARY KEY(channel, t))")
    return c


@app.after_request
def cors(r): r.headers["Access-Control-Allow-Origin"] = "*"; r.headers["Access-Control-Allow-Headers"] = "*"; return r


@app.get("/health")
def health(): return {"status": "ok"}


@app.post("/ingest/samples")
def ingest():
    rows = request.get_json(silent=True)
    if not isinstance(rows, list): abort(400, "expected JSON list")
    try: data = [(str(r["channel"]), int(r["t"]), float(r["value"])) for r in rows]
    except (KeyError, TypeError, ValueError) as e: abort(400, f"bad row: {e}")
    with con() as c: c.executemany("INSERT OR REPLACE INTO hk VALUES (?,?,?)", data)
    return {"inserted": len(data)}


@app.get("/telemetry")
def telemetry():
    ch = request.args.get("channel") or abort(400, "channel required")
    rows = con().execute("SELECT t, value FROM hk WHERE channel=? ORDER BY t", (ch,)).fetchall()
    return jsonify(channel=ch, t=[r[0] for r in rows], v=[r[1] for r in rows])


if __name__ == "__main__":
    app.run(port=5000)
