# Fallback plan — what to do when something fails
Order of preference for answers: claude.ai Project (laptop) → Claude app on phone (cellular) → cheatsheet.html + kits → cheatsheet.html + lite.py fully offline.
🔶 = guess / not tested on your device.

| fails | you notice | do this (in order) | time cost |
|---|---|---|---|
| Venue Wi-Fi | pages hang > 10 s | 1) phone hotspot (tested Sunday) 2) work offline: cheatsheet.html + lite.py | 1 min |
| claude.ai down / error | red banner, "capacity" | 1) retry once in new chat 2) Claude app on phone over cellular, same Project 3) backup assistant with MASTER-PROMPT-v2 + EXAM-PACK.md attached 🔶 if you have one 4) KIT mode | 2 min |
| Claude usage limit | "limit reached until …" | Same as above. Prevent: new chat per 3–4 questions (short context = fewer tokens), keep chat B for code only 🔶 limits depend on your plan | — |
| Project knowledge not used | answer ignores sheets | Attach EXAM-PACK.md directly in the chat + paste master prompt as first message | 1 min |
| Anaconda / numpy / scipy broken | ImportError | `python3 -i console/lite.py` (stdlib only, 100 checks passed vs full + drill kits). Or Colab: upload kits | 0.5 min |
| matplotlib missing | ImportError | `lite.svg_plot(...)` → open .svg in browser; or telemetry_viewer.html (offline) | 0.5 min |
| astropy/photutils missing | ImportError in astro_kit | `pip install astropy photutils` (needs internet) or `lite.dominant_period` for light curves; describe method for FITS | 1 min |
| C# / dotnet missing | `dotnet: not found` | Write the C# from S7 sheet / TmKit.cs by reading; logic mirrors lite.py functions | — |
| Notion down | page won't load | cheatsheet.html has the full EXAM-PACK, search box, router, calculators | 0 |
| OneDrive files are cloud-only | file icon is a cloud, opens slowly | Prevent Sunday: copy kit to `~/narit-exam` (local, not OneDrive) | — |
| Laptop dies | — | Phone: cheatsheet.html (saved in Files, offline) + Claude app. Ask proctor for a power socket | 3 min |
| Browser blocks local file JS | buttons do nothing in cheatsheet.html | Open in another browser (Chrome ↔ Safari); it uses no external files | 0.5 min |

## Offline assets (all single files, no install)
- `console/cheatsheet.html` — router, 23 calculators, master prompt, runbook, full EXAM-PACK with search. Laptop + phone.
- `console/lite.py` — stdlib Python: parse, stats, anomaly flags, SVG plot, CCSDS decode/CRC, calibration, Poisson, metrics/AUC, light time/ADC/FSPL, quaternion/orbit/Hohmann, period finder; drill-kit mirrors: link budget, rigidity, Bethe dE, geometric factor, dead time (both models), counting time, false-alarm threshold, N-of-M, Kalman, xcorr lag, MLP budget, int8 quantize, store-forward, FMEA, retention, min-max decimate, trapezoid shaper, CUC time + OBT→UTC correlation, reboot epochs, TRIAD, lunar eclipse, event budget, backlog drain, slew time, wheel saturation, PSI drift, Poisson CUSUM, effective-variance calibration fit + energy uncertainty.
- `code/telemetry_viewer.html`, `code/live_dashboard.html`, `code/attitude_viewer.html` — offline. `three_orbit.html` needs internet.
