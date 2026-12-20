#!/usr/bin/env bash
# One-command full-stack demo: B2 schema → B3 API (seeded 24 h synthetic HK) → B5 AI/FDIR alerts → B4 dashboard.
# Usage: bash demo_fullstack.sh [port]   then open http://localhost:<port>   (Ctrl+C to stop)
cd "$(dirname "$0")"; PORT=${1:-8000}; PY=${PY:-python3}
export DB_PATH=${DB_PATH:-/tmp/bp_demo.db}; rm -f "$DB_PATH"; export SEED=1
(cd bp3_backend && $PY -m uvicorn app:app --port "$PORT" --log-level warning) & PID=$!
trap 'kill $PID 2>/dev/null' EXIT
for i in $(seq 1 30); do curl -s "localhost:$PORT/health" >/dev/null 2>&1 && break; sleep 1; done
curl -s "localhost:$PORT/health"; echo
$PY bp5_ai_anomaly/push_alerts.py "http://localhost:$PORT"
echo "Dashboard: http://localhost:$PORT   API docs: http://localhost:$PORT/docs   (Ctrl+C to stop)"
[ -n "$NO_WAIT" ] || wait $PID
