---
type: topic
tags: [narit, exam, ml, modeling, rank-9, rank-10]
sources: [p-job286, kit-ml, n-define, n-swbasics, p-telemanom]
updated: 2026-12-19
---
# S9 Math modelling via AI + ML basics (rank 9–10)
Links: [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-s1-anomaly-fdir]] [[LLM-Wiki/wiki/glossary]] [[LLM-Wiki/wiki/topics/ai-roles-in-match]]
JD req 4: "knowledge of building mathematical models through AI architectures" ‹V› [p-job286]. Code `exam-kit/code/ml_kit.py` (run 2026-12-19).

## How to answer "build a model of X with AI" (template)
1. Physics/first-principles model first (equation, fit params with `curve_fit`) → interpretable baseline.
2. Data-driven ladder: linear → polynomial → tree ensemble (RF/GBM) → MLP → sequence model (LSTM/TCN/Transformer) only if temporal context matters.
3. Hybrid: physics model + ML on the residual (grey-box), or physics-informed NN (loss = data error + λ·PDE residual) when data are scarce ‹G›.
4. Surrogate model: train NN on simulator outputs (e.g. GEANT4 detector response, thermal model) → fast inference for design/optimisation/onboard ‹G›.
5. Validate: time-ordered split / TimeSeriesSplit CV, held-out mission phase, metrics (RMSE, R², MAE; P/R/F1 for classes), uncertainty (ensembles, quantile regression, MC dropout), residual plots, drift monitoring.
6. Deploy: onboard → quantise INT8, small model, rule fallback; ground → retrain pipeline, versioning.

## Kit results (synthetic, for talking points)
- curve_fit exp decay (SEP-like): τ recovered 11.5 ± 0.24 (true 12)
- thermal regression, ordered split: linear R² 0.18 · poly3 0.93 · RF 0.98 · MLP 0.99 → nonlinear model needed; cheapest adequate model wins onboard
- particle ID from (log E, log ΔE), RF: acc 94.4%, α 100%, e↔p confusion 25/310 → add features (BGO energy, cluster size)
- MLP autoencoder on sine telemetry windows: flags injected drift windows 298–303 (t 2980–3070) + a few 1%-threshold false alarms → tune threshold on validation, require persistence (k of n windows)

## ML basics (quick answers) ‹G›
- train/val/test: fit on train, tune on val, report once on test. Time series: chronological split, no shuffle; scaler fit on train only (leakage).
- overfitting: train ≪ val error → more data, regularisation (L2, dropout), simpler model, early stopping, augmentation. Underfitting: both high → more capacity/features.
- bias–variance trade-off; cross-validation (k-fold; TimeSeriesSplit for time)
- class imbalance (rare anomalies): PR-AUC, F1, class weights, resampling, threshold tuning; accuracy misleading (Define page example 99% acc / 0 recall)
- metrics regression: MAE, RMSE (penalises big errors), R², MAPE (bad near 0)
- LSTM vs Transformer: LSTM sequential, constant memory, good streaming/small; Transformer parallel training, long context, O(n²) attention, needs more data/compute; TCN fast + FPGA-friendly; SSM (Mamba) O(n) ‹G› (also [[LLM-Wiki/wiki/topics/ai-roles-in-match]] and Notion n-swbasics)
- Telemanom = LSTM forecaster + nonparametric dynamic threshold (SMAP/MSL) ‹V› [p-telemanom]
- explainability for operators: feature importance, SHAP, per-channel residual contribution, simple rules alongside model

## PyTorch LSTM/Transformer template
in `ml_kit.TORCH_LSTM_TEMPLATE` (not executed in test box: torch not installed there) ‹U›.

## Practice
Q. Model detector gain vs temperature with AI. A: collect (T, reference-peak ADC) over time → start linear/poly fit (physics: Si/SiPM gain ~linear in T over small range) → if residual structure remains, GBM/MLP with T, bias voltage, time → validate on later period → deploy correction table; monitor drift.
Q. Why might a simple model beat a deep model on spacecraft telemetry? A: few labelled anomalies, nonstationarity, need for verification/explainability, compute limits; ESA-ADB found standard algorithms don't yet meet operator needs ‹V› [p-esaadb].

## Onboard / edge AI numbers (drill R5, folded in 2026-12-19; r05.py passes) ‹V› [kit-drills]
- `ai_edge_kit.mlp_budget([12,8,3,8,12])` → 271 params (int8 = 271 B) + MACs/latency at given clock; `quantize_int8` + `int8_forward` → AUC loss < 0.02 vs float in test.
- `pot_threshold(scores, target_p)`: Extreme Value Theory (peaks-over-threshold, GPD tail) for ≤1 FA/30 days from 2 days of data; test: POT 2 FA vs Gaussian assumption 8844 FA in 30 days.
- `mahalanobis_shrunk`: 40 channels, 50 samples → empirical covariance cond 1270, FA 0.989 at 0.1 % target; Ledoit-Wolf shrinkage FA 0.037. Say: p≈n → shrink or reduce dims.
