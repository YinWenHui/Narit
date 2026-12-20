# B4 Front end blueprint: offline telemetry dashboard (plain HTML + JS, no CDN)
Status: tested 2026-12-19 in headless Chromium (Playwright), 9/9 checks pass, no JS errors. Screenshots: shot_offline.png, shot_api.png.

## Use when the question says
web page / dashboard / visualise telemetry / HMI / operator display / live monitoring / front end / HTML JS

## One command
- Offline: double-click `dashboard.html` → **Load sample data**, or paste CSV, or choose a CSV file → **Plot CSV**.
- With back end: `cd ../bp3_backend && SEED=1 uvicorn app:app --port 8000` → open http://localhost:8000 (auto-connects).
- Test: `node test_dashboard.js` (needs Playwright; `NO_API=1` to skip API part).

## What it does
- CSV parser (comma/tab/space, ISO-8601 or seconds), per-channel limits (`name:lo:hi`), canvas charts with limit lines and red flagged points, min/max decimation for 100k+ points.
- Same detection as B3 `/anomalies`: limit, rolling-median robust z (k editable), stuck ≥ 20 samples.
- Tiles (latest value, red if out of limits), statistics table, alerts table (API), auto-refresh 5 s, send CSV to API, export flags CSV.

## Answer skeleton for "design a dashboard"
1. Users + tasks: operator (is it healthy now?), engineer (why did it change?), scientist (products).
2. Layout: status tiles on top (red/green), time-series with limits, alert list with acknowledge, drill-down per subsystem.
3. Data path: API (B3) → JSON → charts; live = polling 5 s or SSE `/stream`; large ranges = server rollups (B2 Q16 hk_5min).
4. UX rules: UTC timestamps, units on every axis, colour-blind-safe status + text, no animation on critical values, last-update time visible (stale data warning).
5. Tools: plain JS/canvas (offline, this file), or Grafana on PostgreSQL/Timescale, or Open MCT (NASA, open source) for mission-ops style ‹G›.
