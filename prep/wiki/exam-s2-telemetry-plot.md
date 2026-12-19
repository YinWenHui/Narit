---
type: topic
tags: [narit, exam, visualization, python, html, rank-2]
sources: [p-job286, kit-tmkit, kit-viewer]
updated: 2026-12-19
---
# S2 Plot + analyse telemetry from given values (rank 2, score 40)
Links: [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-s1-anomaly-fdir]] [[LLM-Wiki/wiki/topics/exam-day-workflow]]
JD req 3 names "graphical data visualization" ‹V› [p-job286]. Exam form is a guess ‹U›.

## Fastest paths (pick by where you are)
1. Claude chat (claude.ai): paste values + "plot with limits X, flag anomalies, give stats" → Claude runs Python (analysis tool) or builds an HTML artifact. Use prompt P-PLOT in [[LLM-Wiki/wiki/topics/exam-day-workflow]].
2. Browser, no Python: open `exam-kit/code/telemetry_viewer.html` → paste → Plot. Self-contained, no CDN, tested 2026-12-19 (Chromium, 0 console errors) ‹G› [kit-viewer]
3. Python / Colab: `from tmkit import *` → `df=parse_values(TEXT); plot_ts(df, limits=..., flags=...)` [kit-tmkit]

## Standalone snippets (no tmkit needed)
### Python: time series + limits + flags
```python
import pandas as pd, numpy as np, matplotlib.pyplot as plt, io
TEXT = """time,temp_C,bus_V
0,20.1,28.0
1,20.4,28.0
2,33.9,27.9"""                                 # paste exam values here
df = pd.read_csv(io.StringIO(TEXT))
lim = {"temp_C": (-20, 30), "bus_V": (27.5, 28.5)}
cols = [c for c in df.columns if c != "time"]
fig, ax = plt.subplots(len(cols), 1, figsize=(9, 2.6*len(cols)), sharex=True, squeeze=False)
for a, c in zip(ax[:, 0], cols):
    x, y = df["time"], df[c]
    r = y - y.rolling(5, center=True, min_periods=1).median()          # detrend
    z = 0.6745 * (r - r.median()) / (np.median(np.abs(r - r.median())) or 1e-9)
    bad = z.abs() > 3.5
    if c in lim: lo, hi = lim[c]; bad |= (y < lo) | (y > hi); a.axhline(lo, ls="--", c="r"); a.axhline(hi, ls="--", c="r")
    a.plot(x, y, lw=1.2); a.scatter(x[bad], y[bad], c="r", marker="x", zorder=3)
    a.set_ylabel(c); a.grid(alpha=.3)
ax[-1, 0].set_xlabel("time [s]"); plt.tight_layout(); plt.savefig("telemetry.png", dpi=130)
print(df.describe().T)
```
### Python: other plots the exam may want
- histogram/spectrum: `plt.hist(v, bins=100, histtype="step")`; log y for spectra: `plt.yscale("log")`
- ΔE vs E particle ID: `plt.scatter(E, dE, s=3); plt.xscale("log"); plt.yscale("log")`
- 2D hitmap (DSSD X×Y strips): `np.histogram2d(xs, ys, bins=8)` → `plt.imshow(H.T, origin="lower")`
- count rate vs time from event timestamps: `np.histogram(t, bins=np.arange(t.min(), t.max()+dt, dt))` → rate = counts/dt
- rolling mean/std band: `m=y.rolling(30).mean(); s=y.rolling(30).std(); plt.fill_between(x, m-3*s, m+3*s, alpha=.2)`
- FFT/PSD for periodic noise: `scipy.signal.welch(y, fs)`
- correlation heatmap across channels: `plt.imshow(df[cols].corr(), cmap="coolwarm", vmin=-1, vmax=1)`
### HTML: Chart.js in one file (internet needed for CDN)
```html
<canvas id="c"></canvas>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script>
const t=[0,1,2,3], y=[20.1,20.4,33.9,21.0], hi=30;
new Chart(document.getElementById('c'),{type:'line',data:{labels:t,datasets:[
 {label:'temp_C',data:y,pointBackgroundColor:y.map(v=>v>hi?'red':'#2563eb'),pointRadius:y.map(v=>v>hi?6:2)},
 {label:'high limit',data:t.map(()=>hi),borderDash:[6,4],pointRadius:0,borderColor:'orange'}]}});
</script>
```

## Plot checklist (marks are usually lost here)
axis labels WITH units · title · legend · limit lines · anomaly markers · time axis in UTC/s · log scale for spectra/count rates spanning decades · state sample rate + gaps · one sentence of interpretation under the plot ("temp exceeds 30 °C high limit at t=2 s, single-sample spike → likely glitch/SEU, not thermal trend") ‹G›

## Interpretation templates
- spike (1 sample, returns): glitch/SEU/telemetry error → check CRC, neighbours, other channels
- step change: mode change/switching → check command log (TC history)
- drift: degradation/heater/gain → trend + forecast time-to-limit = (limit − now)/slope
- stuck: sensor/ADC freeze → stuck_flags; compare redundant sensor
- burst in count rate with normal HK: likely real particle event (SEP) → science, not fault
- periodic: orbital day/night (≈2 h period at ~200 km lunar orbit, see [[LLM-Wiki/wiki/topics/exam-s8-calc]])

## Practice
Q. Given 1 Hz temp values, plot and say if any out of limits (−20…30 °C) and estimate time to limit if drifting.
A. Run snippet; slope = np.polyfit(t, y, 1)[0] (°C/s); t_limit = (30 − y_last)/slope if slope>0. State result + plot.
Q. Count rate from event timestamps? A. rate_i = N_i/Δt per bin; Poisson error √N_i/Δt; plot with error bars `plt.errorbar`.

## Period of a slow cycle (added 2026-12-19 after mock 2)
- `tk.dominant_period(s, dt)` or `tk.dominant_period((t, y))` uneven → fine-grid Lomb-Scargle + sine fit; 6 h @10 s test → 7651 s (true 7650) ‹V› [kit-tmkit]. Welch `psd` gave 2560 s: use psd only for fast noise lines.

## Live web dashboard (rank 12 / mock-1 Q10), tested 2026-12-19 ‹V› [kit-dash]
- `exam-kit/code/live_dashboard.html`: no libraries, works from file://. Sources: offline simulator | SSE (EventSource) | poll JSON (fetch 1 s). KPI tiles colored ok/warn/alarm, rolling 300-sample canvas charts with warn/alarm limit lines + flagged points, alert log on state change (enter/leave), stale-data watchdog (>3 s), pause, CSV download. textContent only, addEventListener only.
- `exam-kit/code/sse_server.py`: stdlib server. `python sse_server.py [hk.csv]` → /stream (SSE 10 Hz), /latest (JSON), serves folder → open http://localhost:8000/live_dashboard.html. Playwright: sim 178 samples, SSE + poll live, 0 console errors. Screenshot `exam-kit/out/live_dashboard.png`.
- Answer frame (E/M/A): Edge HK packets → Middleware decode + limits + DB (time-series) + push (SSE/WebSocket; MQTT if many clients) → App dashboard. Say: SSE = one-way server→browser, auto-reconnect, simple; WebSocket = two-way (commands — but commanding needs auth + two-step confirm, keep off the viewer). Production: Grafana on TimescaleDB/InfluxDB, or Open MCT / Yamcs for mission ops ‹G›.
