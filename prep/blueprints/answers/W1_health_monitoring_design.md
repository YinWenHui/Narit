# W1 Worked answer: "Design an AI-assisted health-monitoring system for MATCH" (15 pts)
Built from B1 + B2 + B3 + B5, numbers from the tested runs on synthetic data (19 Dec). Time to write in the exam: ~12 min.
Router: `python bp.py "Design an AI-assisted health-monitoring system for MATCH"` → B5+B1.

---

**1. Goal and assumptions.** Detect, confirm, isolate and respond to payload faults (thermal, power, HV bias, detector) early enough to protect the instrument and the science data, without flooding operators. ASSUMED (not public ‹U›): 6 HK channels at 0.1 Hz, ~50 kbit/s downlink for 8 h/day, ground contact via the partner agency.

**2. Architecture (Edge → Middleware → Application)**
```mermaid
flowchart LR
  subgraph Edge[Edge: payload / OBC]
    S[HK sensors: T, V, I, HV, rates] --> R[limit + stuck + int16 AR residual]
    R --> P[N-of-M confirm] --> X[safe actions: HV off, power cycle, Storage mode]
  end
  subgraph MW[Middleware: ground ingest]
    G[packets: CRC, seq gaps] --> DB[(time-series DB, narrow HK table)]
  end
  subgraph App[Application: ground analytics]
    DB --> D[robust z + CUSUM vs orbit profile + PCA + stuck]
    D --> F[fusion → FDIR state machine → 1 alert per episode]
    F --> UI[dashboard + ack] --> L[operator labels → retrain, new thresholds]
  end
  X --> G
  L -.uplink.-> R
```

**3. Methods per fault type (evidence from the tested blueprint, 24 h synthetic day, 6 injected faults)**
| fault | detector that caught it | delay |
|---|---|---|
| spike | rolling median + MAD robust z | 0 |
| slow drift inside limits (+9 °C / 83 min) | CUSUM on residual vs learned orbit profile | 44 samples (~7 min) |
| stuck HV sensor | run-length (≥ 20 equal samples) | 0 |
| bus-voltage dip | limit check | 0 |
| SEP burst in count rate | robust z → routed as **science alert, not a fault** | 0 |
| correlated current + temperature rise | robust z, CUSUM, PCA reconstruction | 0–2 |
- Limit checks alone caught 1 of 6. A one-step LSTM forecaster (Telemanom-style) missed the drift and the stuck sensor (it predicts them well). Isolation Forest missed the 88σ spike (score saturation) and gave 6 false alarms.
- **Fusion of limit + robust z + CUSUM + stuck (+ PCA as system-level check): 6/6 detected, 0 false alarms.**

**4. FDIR logic.** Detect (flag) → confirm (2 of last 5 samples) → isolate (per-channel test; PCA only as a system warning because its contributions can blame the wrong channel) → recover (action table: bus → redundant line/load shed; current → latch-up power cycle; HV stuck → ramp down + flag data invalid) → latch until 10 min quiet. Result: 6 actions for 6 real episodes; the single-sample spike gets no action (transient).

**5. Operations.** The demo dashboard showed 31 per-sample limit alerts for the bus dip against **1** FDIR alert for the same episode → alarm budget + episode grouping are part of the design. Operators acknowledge alerts; acks become labels for retraining.

**6. Validation.** Train on nominal data only, test on injected faults (synthetic + HIL, as the MATCH team validated ground software with alpha sources ‹V›); report event recall, detection delay, false alarms per day, not only point F1.

**7. Risks.** Few real fault labels (use fault injection); "normal" changes with mission phase (retrain, shadow mode); SEP mistaken for fault (cross-check rates vs HK); onboard resources (keep onboard to integer rules + AR, AI on ground).

**Summary.** No single detector is enough: a layered, explainable fusion with an FDIR state machine catches every fault class with no false alarms, and AI models are added on the ground where data and compute allow.

---
Run it: `python bp5_ai_anomaly/ai_anomaly.py` (scoreboard + plot) · `bash demo_fullstack.sh` (API + dashboard + AI alerts) · screenshot `bp5_ai_anomaly/fullstack_alerts.png`.
