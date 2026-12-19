#!/usr/bin/env bash
# Test every blueprint. Usage: bash run_all.sh   (optional: PG_URL=postgresql://... MMDC=path/to/mmdc)
# Needs: python3 + numpy pandas scikit-learn matplotlib fastapi uvicorn httpx pytest (torch, flask, dotnet, node+playwright optional)
cd "$(dirname "$0")"; R=(); PY=${PY:-python3}
step(){ local name="$1"; shift; if "$@" >/tmp/bp_$$.log 2>&1; then R+=("PASS $name"); else R+=("FAIL $name"); tail -15 /tmp/bp_$$.log; fi; }
skip(){ R+=("SKIP $1 ($2)"); }
step "data      synth"            $PY common/synth.py
step "router    bp.py --test"     $PY bp.py --test
step "B1 arch   pytest"           $PY -m pytest -q bp1_architecture/test_arch.py
step "B2 db     pytest"           bash -c "cd bp2_database && $PY -m pytest -q test_db.py"
step "B3 api    pytest"           bash -c "cd bp3_backend && $PY -m pytest -q test_app.py $($PY -c 'import flask' 2>/dev/null && echo test_flask.py)"
if command -v node >/dev/null && node -e "require('playwright')" 2>/dev/null || [ -n "$NODE_PATH" ]; then
  (cd bp3_backend && DB_PATH=/tmp/bp_live.db SEED=1 $PY -m uvicorn app:app --port 8000 >/tmp/bp_uv.log 2>&1 & echo $! >/tmp/bp_uv.pid); sleep 4
  step "B4 ui     playwright"       node bp4_frontend/test_dashboard.js
  kill "$(cat /tmp/bp_uv.pid)" 2>/dev/null; rm -f /tmp/bp_live.db*
else skip "B4 ui" "node+playwright not found: open dashboard.html and click Load sample data"; fi
step "B5 ai     pytest"           bash -c "cd bp5_ai_anomaly && $PY -m pytest -q test_ai.py"
step "B6 py     pytest"           bash -c "cd bp6_coding/python && $PY -m pytest -q test_tasks.py"
if command -v dotnet >/dev/null; then step "B6 c#     dotnet run" bash -c "cd bp6_coding/csharp && dotnet run"; else skip "B6 c#" "dotnet not installed"; fi
if [ -n "$MMDC" ]; then step "mermaid   render all" $PY tools/check_mermaid.py "$MMDC"; else skip "mermaid" "set MMDC"; fi
printf '%s\n' "${R[@]}"; ! printf '%s\n' "${R[@]}" | grep -q ^FAIL
