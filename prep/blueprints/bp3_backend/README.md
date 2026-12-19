# B3 Back end blueprint: telemetry ingest + query API (FastAPI, Flask alt)
Status: tested 2026-12-19, 12/12 pytest pass (FastAPI 11 + Flask 1), plus a live uvicorn run driven by the B4 dashboard.

## Use when the question says
build an API / back end / REST service · ingest packets or telemetry · serve data to a dashboard · microservice · FastAPI / Flask

## One command
```bash
pip install fastapi uvicorn httpx numpy        # flask optional
cd bp3_backend && SEED=1 uvicorn app:app --port 8000     # open http://localhost:8000 (dashboard) and /docs (Swagger)
pytest -q test_app.py test_flask.py
```

## Endpoints (app.py)
| method | path | does |
|---|---|---|
| GET | /health | liveness + counts |
| GET | /channels | channel list + limits |
| POST | /ingest/samples | JSON list `{t, channel, value}`, pydantic-validated (422 on bad input) |
| POST | /ingest/csv | wide CSV body `time,ch1,ch2…` (ISO or unix time), 400 with line number on bad rows |
| POST | /ingest/packets | `{hex}` CCSDS space packets → header, CRC-16/CCITT-FALSE, sequence-gap count, decode HK |
| GET | /telemetry | `?channel&start&end&limit` time range |
| GET | /telemetry/latest | last value per channel |
| GET | /stats | `?channel&bucket=3600` min/avg/max per bucket |
| GET | /anomalies | limit + rolling-median robust z + stuck detection on the fly |
| GET/POST | /alerts, /alerts/{id}/ack | list alerts; external detectors (B5 `push_alerts.py`) POST alerts; acknowledge |
| GET | /stream | Server-Sent Events (live push) |
| GET | / | serves the B4 dashboard (same origin) |

## Architecture (paste into answer)
```mermaid
flowchart LR
  GS[Ground station / file drop] -->|hex packets| P[/POST /ingest/packets/]
  CSV[Operator CSV] --> C[/POST /ingest/csv/]
  P --> V{CRC ok? seq gap?} -->|ok| DB[(SQLite / PostgreSQL B2 schema)]
  V -->|bad| PL[(packet_log)]
  C --> DB
  DB --> R[Rules: limits -> alert table]
  DB --> Q[/GET telemetry, stats, anomalies/]
  Q --> UI[B4 dashboard]
  DB --> S[/GET /stream SSE/] --> UI
```

## Design points to say
- Idempotent ingest: PK (channel_id, t) → re-sent packets do not duplicate.
- Validate at the edge of the API (pydantic, CRC, sequence counter); never silently drop: bad packets are logged in `packet_log`.
- Stateless API + DB = horizontal scaling behind a load balancer; heavy work (ML scoring) goes to a worker queue (e.g. Celery/RQ, ASSUMED choice) not the request path.
- Security (to mention): auth token / OAuth2 on ingest, HTTPS, rate limit, CORS restricted to the dashboard origin in production (here `*` for offline demo), audit log on alert ack.
- Swap SQLite → PostgreSQL by changing the connection (B2 has the PG schema + queries).

## Bug found and fixed (19 Dec, round 2)
One SQLite connection shared by FastAPI's thread pool returned random 404s when the dashboard fetched 6 channels at once. Fix: one connection per thread (`threading.local`, WAL). Regression test `test_concurrent_reads_are_consistent`. Exam line: "sync endpoints run in a thread pool, so DB connections must be per-thread or pooled".

## Known limits (honest)
- Single process, synchronous SQLite: fine for a demo; production = PostgreSQL + connection pool.
- `/anomalies` uses rule + robust statistics only; drift and multi-channel faults need B5 models.
