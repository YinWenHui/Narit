"""Question in → blueprint out (stdlib only).  python bp.py "paste the exam question"   |  python bp.py --test
Prints the ranked blueprints, files to open, the one-command demo and a prompt to give Claude.
Thai keywords included. A question can hit several blueprints (full-stack questions → combine)."""
import sys, re, os

# Optional: the exam-kit console router (sheets S1-S12 etc.) for questions outside the blueprints
HERE = os.path.dirname(os.path.abspath(__file__))
KIT = None
for p in (os.path.join(HERE, "..", "exam-kit", "console"), os.path.join(HERE, "..", "..", "exam-kit", "console")):
    if os.path.exists(os.path.join(p, "router.py")):
        sys.path.insert(0, p)
        try:
            import router as KIT
        except Exception:
            KIT = None
        break
KIT_TO_BP = {"S1": "B5", "AIROLE": "B5", "S9": "B5", "S3": "B1", "STREAM": "B3", "S6": "B2", "S7": "B6", "WEB": "B4"}

BP = {
 "B1": dict(name="Architecture / system design", dir="bp1_architecture",
   cmd="python bp1_architecture/arch.py payload --out answer.md   (profiles: payload, observatory, ml, iot)",
   kw={"design": 2, "architecture": 3, "system": 1, "pipeline": 2, "ground segment": 3, "ground system": 3, "data flow": 3,
       "propose": 2, "scalab": 2, "reliab": 2, "platform": 2, "end-to-end": 2, "infrastructure": 2, "diagram": 2, "edge": 2,
       "middleware": 3, "component": 1, "ออกแบบ": 2, "สถาปัตยกรรม": 3, "ระบบ": 1, "แผนภาพ": 2, "โครงสร้างระบบ": 3}),
 "B2": dict(name="Database / SQL / time-series", dir="bp2_database",
   cmd="python bp2_database/db.py   (--pg URL for PostgreSQL; --print writes the .sql files)",
   kw={"database": 3, "sql": 3, "schema": 3, "table": 1, "query": 2, "index": 2, "nosql": 3, "mongodb": 3, "postgres": 3,
       "time-series": 2, "timescale": 3, "influx": 3, "store": 2, "storage": 2, "warehouse": 2, "join": 2, "group by": 3,
       "ฐานข้อมูล": 3, "ตาราง": 1, "คิวรี": 3, "จัดเก็บ": 2}),
 "B3": dict(name="Back end / API", dir="bp3_backend",
   cmd="cd bp3_backend && SEED=1 uvicorn app:app --port 8000   (then /docs)",
   kw={"api": 3, "rest": 3, "backend": 3, "back end": 3, "back-end": 3, "server": 2, "fastapi": 3, "flask": 3, "endpoint": 3,
       "ingest": 2, "microservice": 3, "service": 1, "http": 2, "json": 1, "websocket": 2, "เซิร์ฟเวอร์": 3, "แบ็กเอนด์": 3}),
 "B4": dict(name="Front end / dashboard", dir="bp4_frontend",
   cmd="open bp4_frontend/dashboard.html  (offline)  or  http://localhost:8000 with B3 running",
   kw={"dashboard": 3, "web": 2, "html": 3, "javascript": 3, "front end": 3, "frontend": 3, "front-end": 3, "ui": 2, "ux": 2,
       "visuali": 2, "display": 2, "monitoring screen": 3, "hmi": 3, "chart": 2, "plot": 1, "แดชบอร์ด": 3, "หน้าเว็บ": 3,
       "เว็บ": 2, "แสดงผล": 2, "กราฟ": 1}),
 "B5": dict(name="AI anomaly detection / FDIR / onboard ML", dir="bp5_ai_anomaly",
   cmd="python bp5_ai_anomaly/ai_anomaly.py   (--no-lstm without torch)",
   kw={"anomal": 3, "fdir": 3, "fault": 2, "health": 2, "lstm": 3, "isolation forest": 3, "autoencoder": 3, "telemanom": 3,
       "onboard": 2, "on-board": 2, "machine learning": 2, "ml": 1, "ai": 2, "deep learning": 2, "neural": 2, "outlier": 3,
       "drift": 2, "predictive maintenance": 3, "detect": 1, "ความผิดปกติ": 3, "ผิดปกติ": 2, "ปัญญาประดิษฐ์": 3, "ตรวจจับ": 2,
       "เรียนรู้ของเครื่อง": 3}),
 "B6": dict(name="Coding task (Python / C#)", dir="bp6_coding",
   cmd="cd bp6_coding/python && pytest -q  |  cd bp6_coding/csharp && dotnet run",
   kw={"write a program": 3, "write a function": 3, "implement": 2, "algorithm": 3, "complexity": 3, "c#": 3, "csharp": 3,
       "python": 1, "linq": 3, "code": 1, "function": 1, "class": 1, "parse": 2, "bit": 1, "checksum": 2, "thread": 2,
       "buffer": 2, "sort": 2, "search": 1, "เขียนโปรแกรม": 3, "โค้ด": 2, "ฟังก์ชัน": 2, "อัลกอริทึม": 3}),
}
PROMPT = ("Use blueprint(s) {ids} from the NARIT blueprint library (INDEX.md). Answer the question below as a near-final "
          "exam answer: restate + ASSUMED numbers, the blueprint's answer skeleton filled for THIS question, Mermaid diagram if "
          "design, runnable code adapted from the blueprint files with a tiny test and its printed output, 3 risks, "
          "and a 2-line summary. Mark guesses ‹U›. Question:\n")


def route(q):
    ql = q.lower(); sc = {}
    for k, b in BP.items():
        s = sum(w for kw, w in b["kw"].items() if (re.search(r"\b" + re.escape(kw) + r"\b", ql) if kw.isascii() and len(kw) <= 3 else kw in ql))
        if s: sc[k] = s
    ranked = sorted(sc.items(), key=lambda kv: -kv[1])
    if not ranked: return [("B1", 0)]
    top = ranked[0][1]
    return [(k, s) for k, s in ranked if s >= max(2, top * 0.3)] or ranked[:1]


def kit_route(q):
    """Best exam-kit route when it beats the blueprints (calc, calibration, plot, orbit, astro, facts, essay)."""
    if KIT is None: return None
    k = KIT.route(q); r = route(q); top = r[0][1]
    if k["score"] and k["best"]["id"] not in KIT_TO_BP and k["score"] >= top:
        return k
    return None


def show(q):
    r = route(q); k = kit_route(q)
    if k:
        b = k["best"]; print(f"→ EXAM-KIT {b['id']}: {b['name']}  (score {k['score']}; not a blueprint question)")
        print(f"     sheet: EXAM-PACK {b['sheet']} · wiki {b.get('wiki', '-')}\n     run  : {b['cmd']}")
        r = [(i, s) for i, s in r if s >= 3]
        if not r: return
        print("  also relevant blueprints:")
    ids = "+".join(i for i, _ in r)
    print(f"→ {ids}")
    for k, s in r:
        b = BP[k]; print(f"  {k} {b['name']} (score {s})\n     open: {b['dir']}/README.md\n     demo: {b['cmd']}")
    if len(r) >= 3: print("  full-stack question: answer order B1 diagram → B2 schema → B3 API → B4 UI → B5 AI → risks")
    print("\nPrompt for Claude:\n" + PROMPT.format(ids=ids) + q.strip())


TESTS = [("Design the ground data system for a lunar particle detector, with data flow and failure handling", "B1"),
         ("Write SQL to find hourly max temperature and out-of-limit periods", "B2"),
         ("Build a REST API with FastAPI that ingests telemetry packets", "B3"),
         ("Create a web dashboard in HTML/JavaScript to show live telemetry", "B4"),
         ("How would you use an LSTM or isolation forest to detect anomalies in spacecraft telemetry? Include FDIR", "B5"),
         ("Write a C# function that finds missing packet sequence numbers; give complexity", "B6"),
         ("ออกแบบสถาปัตยกรรมระบบภาคพื้นดิน", "B1"), ("ออกแบบฐานข้อมูลสำหรับเก็บข้อมูล telemetry", "B2"),
         ("ใช้ปัญญาประดิษฐ์ตรวจจับความผิดปกติ", "B5"), ("เขียนโปรแกรม C# อ่านไฟล์", "B6"),
         ("Am-241 peak at ADC 2186, Pu-239 at ADC 2055, sigma 25 ADC. Gain, offset, resolution?", "KIT:S4"),
         ("Commanded quaternion vs measured quaternion: pointing error?", "KIT:S12"),
         ("Download 2 GB at 2 Mbit/s: how long? Signal delay Earth-Moon?", "KIT:S8"),
         ("Variable star brightness over nights: find the period", "KIT:S11"),
         ("Build an end-to-end system: database, API and dashboard with AI anomaly detection", "B1|B2|B3|B4|B5")]

if __name__ == "__main__":
    if "--test" in sys.argv:
        bad = 0
        for q, want in TESTS:
            if want.startswith("KIT:"):
                kr = kit_route(q); ok = KIT is None or (kr is not None and kr["best"]["id"] == want[4:])
                bad += not ok; print(("PASS " if ok else "FAIL ") + f"{want:16s} got {kr['best']['id'] if kr else '-':14s} {q[:60]}"); continue
            got = {k for k, _ in route(q)}; ok = set(want.split("|")) <= got if "|" in want else route(q)[0][0] == want
            bad += not ok; print(("PASS " if ok else "FAIL ") + f"{want:16s} got {'+'.join(k for k, _ in route(q)):14s} {q[:60]}")
        print(f"{len(TESTS) - bad}/{len(TESTS)} routed correctly"); sys.exit(1 if bad else 0)
    q = " ".join(a for a in sys.argv[1:]) or sys.stdin.read()
    show(q)
