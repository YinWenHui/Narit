"""Stdlib SSE telemetry server for live_dashboard.html (no installs).
Run: python sse_server.py [hk.csv]  -> http://localhost:8000/stream (SSE), /latest (JSON), / serves this folder.
With a CSV it replays rows at 10 Hz (columns t,temp_C,bus_V,current_A,count_rate); else simulates."""
import json, math, random, sys, time, csv, os
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
ROWS = list(csv.DictReader(open(sys.argv[1]))) if len(sys.argv) > 1 else None
LATEST = {}
def sample(i):
    if ROWS: r = ROWS[i % len(ROWS)]; return {k: float(v) for k, v in r.items()}
    return {"t": i, "temp_C": round(20 + 4 * math.sin(2 * math.pi * i / 120) + random.gauss(0, .2), 2),
            "bus_V": round(28 + random.gauss(0, .03), 3), "current_A": round(.8 + random.gauss(0, .02), 3),
            "count_rate": int(random.gauss(50, 7))}
class H(SimpleHTTPRequestHandler):
    def end_headers(self): self.send_header("Access-Control-Allow-Origin", "*"); super().end_headers()
    def do_GET(self):
        if self.path.startswith("/stream"):
            self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.send_header("Cache-Control", "no-cache"); self.end_headers()
            i = 0
            try:
                while True:
                    s = sample(i); LATEST.update(s); self.wfile.write(f"data: {json.dumps(s)}\n\n".encode()); self.wfile.flush(); i += 1; time.sleep(.1)
            except (BrokenPipeError, ConnectionResetError): return
        if self.path.startswith("/latest"):
            b = json.dumps(LATEST or sample(0)).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(b); return
        return super().do_GET()
if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__))); print("http://localhost:8000/live_dashboard.html"); ThreadingHTTPServer(("", 8000), H).serve_forever()
