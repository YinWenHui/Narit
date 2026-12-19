# Exam-day console (NARIT written test, Mon 21 Dec 2026 09:30–11:00)
Start: open `cheatsheet.html` (one offline file: router, 23 calculators, master prompt, full EXAM-PACK search, runbook, fallback, pre-flight).
- `RUNBOOK.md` 90-min plan + mode table · `MASTER-PROMPT-v2.md` · `FALLBACK.md` · `PREFLIGHT.md` (Sunday night)
- `python router.py "question"` → route/sheet/tool · tests: `router_tests.py` 58/58, `router_holdout.py` 20/20, `router_drills.py` 138/138
- `lite.py` stdlib-only kit (+ `lite_boot.py`) · `test_lite.py` 100 OK / 0 BAD vs full + drill kits
- `test_cheatsheet.js` Playwright offline: router 216/216 = Python, 29/29 calculator checks, 0 errors, 0 network
- Full-kit paths need `../code/` (tmkit, pipeline_kit, calc_kit, …); `cheatsheet.html` and `lite.py` need nothing.
- Master copy: project folder `exam-kit/console/`; this repo copy is refreshed on each update.
