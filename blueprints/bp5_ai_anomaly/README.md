# B5 Space-AI anomaly detection blueprint (telemetry + FDIR)
Status: tested 2026-12-19, 11/11 pytest pass (includes the PyTorch LSTM). Runtime ≈ 15 s on CPU. Data = synthetic MATCH-like HK (ASSUMED values). Plot: `b5_detectors.png`.
Theory, formulas, the general detector chooser and practice questions are in EXAM-PACK **S1**. This folder adds runnable, side-by-side evidence.

## Use when the question says
AI for anomaly detection · health monitoring · FDIR · onboard ML · LSTM / autoencoder / isolation forest on telemetry · "which method would you choose and why"

## One command
```bash
pip install numpy scikit-learn matplotlib torch     # torch optional: python ai_anomaly.py --no-lstm
python ai_anomaly.py        # scoreboard + FDIR log + plot
pytest -q test_ai.py
```

## Full-stack bridge
`python push_alerts.py http://localhost:8000` posts the 6 FDIR alerts to the B3 API so the dashboard shows them (`bash ../demo_fullstack.sh` does everything). Screenshot `fullstack_alerts.png`: the bus-voltage dip produced 31 per-sample limit alerts but 1 FDIR alert → argue for episode grouping and an alarm budget.

## Setup (say this in the answer)
Train on a **nominal** day (no anomalies), test on a **faulty** day with 6 injected anomalies: spike (temp_elec), slow drift (temp_det, +9 °C over 83 min, stays inside limits), stuck sensor (hv_bias), bus-voltage dip, SEP count-rate burst, correlated fault (current + elec temp up together, each within limits). 10 s cadence, 24 h, lunar-orbit thermal cycle 127.5 min.

## Scoreboard (real output, synthetic data)
Cells: detection delay in samples (×10 s) after the anomaly starts; "-" = missed. FA = false-alarm events in 24 h.

| method | spike | drift | stuck | dip | SEP | correlated | FA |
|---|---|---|---|---|---|---|---|
| M1 limit check | - | - | - | 0 | - | - | 0 |
| M2 rolling robust z (median/MAD) | 0 | - | - | - | 0 | 0 | 0 |
| M3 CUSUM on orbit-baseline residual | 0 | 44 | - | 0 | (excluded) | 2 | 0 |
| M4 stuck detector | - | - | 0 | - | - | - | 0 |
| M5 Isolation Forest (12 features) | - | 290 | - | - | 7 | 25 | 6 |
| M6 PCA reconstruction (3 PCs) | 0 | - | - | 0 | 0 | 0 | 0 |
| M7 LSTM forecaster + Telemanom dynamic threshold | - | - | - | 4 | 29 | 5 | 0 |
| M8 onboard int16 AR(4) residual | 0 | 501 | - | 0 | 0 | 0 | 0 |
| **Fusion M1+M2+M3+M4 (+M6 system)** | **0** | **44** | **0** | **0** | **0** | **0** | **0** |

FDIR (N-of-M = 2 of 5 confirmation, latch, 10-min clear): 6 actions, one per real event; the single-sample spike gets no action by design (transient), the SEP is routed as a **science alert, not a fault**.

## When to use which (the exam answer)
| situation | pick | why (seen in the table) |
|---|---|---|
| hard safety limits, onboard, certified | M1 limit + N-of-M persistence | simple, verifiable; misses everything inside limits (5/6 here) |
| spikes, dips, bursts, periodic signal | M2 rolling median + MAD | robust to orbit cycle and outliers, zero training |
| slow degradation (heater, sensor ageing, gain drift) | M3 CUSUM on residual vs learned orbit profile | only method that caught the drift early (7 min); one-step forecasters follow the drift |
| frozen sensor / ADC latch | M4 run-length | nothing else caught it (a stuck value is "perfectly predictable") |
| relationships between channels | M6 PCA (or autoencoder) | catches correlated fault with 0 FA; **isolation by PCA contribution can blame the wrong channel** (smearing), so confirm with per-channel tests |
| many channels, unknown fault types, ground | M7 Telemanom-style LSTM per channel + dynamic threshold | learns dynamics without labels; needs lots of nominal data, GPU-free OK; multivariate model spread the SEP into temp channels here → use one model per channel as in the paper |
| exploratory, ground, tabular features | M5 Isolation Forest | cheap, unsupervised; **scores saturate**: an 88-σ single-feature spike scored like nominal tails → missed; 6 FA |
| onboard MCU/FPGA | M8 fixed-point AR or tiny model | p multiply-adds per sample, integer only, coefficients uplinked from ground |
| final design | **layered fusion + FDIR** | no single method caught all 6; fusion caught 6/6 with 0 FA |

## Architecture (Edge → Middleware → Application)
```mermaid
flowchart LR
  subgraph Edge[Edge: onboard payload/OBC]
    S[sensors HK + detector rates] --> L[M1 limits + M4 stuck + M8 int AR]
    L --> P[N-of-M persistence] --> R[recovery table: safe mode, HV off, power cycle]
  end
  subgraph MW[Middleware: ground ingest]
    D[downlink, CRC, gaps] --> DB[(B2 time-series DB)]
  end
  subgraph App[Application: ground analytics]
    DB --> F[M2 robust z + M3 CUSUM + M6 PCA + M7 LSTM]
    F --> FU[fusion + isolation + FDIR log] --> UI[B4 dashboard, alerts, ops review]
    FU --> RT[retrain on new nominal data, uplink thresholds/coeffs]
  end
  R --> D
  RT -.uplink.-> L
```

## FDIR layers to name
Detection (flag) → Confirmation (N of M, cross-check with redundant sensor) → Isolation (which unit: per-channel test, analytic redundancy) → Recovery (action table, safe mode) → Ground root cause + model update. Hierarchy: unit → subsystem → system → ground ‹G›.

## Literature (status-tagged)
- Telemanom: Hundman et al., KDD 2018, LSTM + nonparametric dynamic threshold, SMAP/MSL data ‹V› (see S1).
- ESA-ADB: Kotowski et al. 2024, arXiv 2406.17826, real ESA telemetry benchmark ‹V› (see S1).
- OPS-SAT benchmark: Ruszczak et al. 2024, arXiv 2407.04730, labelled telemetry from ESA's OPS-SAT cubesat, data on Zenodo, baselines incl. classic ML ‹S› (checked arXiv/Zenodo listing 19 Dec, not read in full).
- Φ-Sat-1 (ESA, 2020): first onboard deep neural network demonstrator in EO (cloud detection on a Movidius VPU) ‹S› (paper title checked 19 Dec).
- NASA Inductive Monitoring System (IMS, Iverson, NASA Ames): clusters nominal multi-parameter data, flags distance from nominal clusters; NASA lists Shuttle/ISS-related applications ‹S› (NTRS / technology.nasa.gov listing checked 19 Dec, details not verified).
- MATCH: no public evidence of onboard AI ‹U›. Say "proposed", not "MATCH uses".

## Honest limits
Synthetic data, one seed; delays and FA counts will change on real telemetry. The LSTM is small (32 units, 12 epochs, window 30) to run in seconds; validation MSE 0.27 (standardised) is dominated by Poisson noise on count_rate.
