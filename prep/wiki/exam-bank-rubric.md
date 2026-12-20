---
type: topic
tags: [narit, exam, bank, rubric, timed, mock]
sources: [kit-tmkit, kit-pipeline, kit-gnc, kit-csharp, g]
updated: 2026-12-19
---
# Timed bank: grading rubric, 2 timed papers, slow question types, kit fixes
Links: [[LLM-Wiki/wiki/topics/exam-bank-5-weak-topics-2]] [[LLM-Wiki/wiki/topics/exam-bank-4-weak-topics]] [[LLM-Wiki/wiki/topics/exam-bank-1-ops]] [[LLM-Wiki/wiki/topics/exam-bank-2-signal-physics-db]] [[LLM-Wiki/wiki/topics/exam-bank-3-cs-calc-ml-gnc]] [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-day-workflow]]
Bank = 88 questions (T1–T10 in ranking order + batches 4–5 on drill weak spots), all answers executed 2026-12-19: Python 83/83 PASS (`exam-kit/bank/solve_b1.py` … `solve_b5.py`, exit code 1 on any failure), C# 5/5 PASS (`bank/csharp/Bank.cs`), calc_kit cross-check PASS (`bank/check_calc_kit.py`). Run all: `cd exam-kit/bank && python solve_b1.py && python solve_b2.py && python solve_b3.py && python check_calc_kit.py`. NARIT's real marking scheme is unknown ‹U›; this rubric is a self-grading tool.

## 1. Rubric (every question)
| part | weight | full marks when | typical loss |
|---|---|---|---|
| C concept | 20 % | names the right idea (e.g. analytical redundancy, as-of join, Lambert-W dead time) | wrong model family |
| M method | 30 % | formula or code shown, runnable, inputs stated | code that does not run → max half of M |
| R result | 30 % | number + unit within tolerance (calc ±2 %, fits ±5 %, ranking/flags exact) | missing unit −1, wrong order of magnitude = 0 |
| I interpretation | 15 % | one line "so what": action, risk, limit of validity | no action / no caveat |
| P presentation | 5 % | assumptions listed, plot labelled (units, UTC, limits, legend), status of facts | ‹U› stated as fact −2 |
Type add-ons: **design** (E/M/A diagram 30 %, data flow + storage 25 %, failure modes + mitigation 25 %, validation/metrics 20 %); **code** (runs 40 %, correct on given test 30 %, edge cases 20 %, comments 10 %); **plot** (correct data 40 %, labels/units 20 %, anomalies marked 20 %, 2-line interpretation 20 %); **Thai question** → answer in Thai with English terms in brackets, same rubric.
Time rule: stop at target × 1.5, write what you have + next step (partial credit beats a blank).

## 2. Timed paper A: hands-on (90 min, 100 pts)
| # | Q | pts | min |
|---|---|---|---|
| 1 | B1.1 redundant-sensor drift isolation | 12 | 10 |
| 2 | B2.1 messy values, gaps, plot | 10 | 8 |
| 3 | B3.1 two stations, dup + seq wrap | 12 | 10 |
| 4 | B4.1 three-source calibration | 15 | 12 |
| 5 | B6.2 as-of join to calibration | 10 | 8 |
| 6 | B6.6 index + EXPLAIN | 6 | 5 |
| 7 | B8.1 X-band link budget | 15 | 12 |
| 8 | B9.5 Kalman with gating | 12 | 10 |
| 9 | B10.3 lunar Hohmann + propellant | 8 | 6 |
| | read all 5 min + check 4 min | | 9 |
Pass mark (self-set): 70. Target with kit: ≥85 in ≤80 min.

## 3. Timed paper B: Thai/mixed, concept + code (90 min, 97 pts)
ข้อสอบชุด B (ตอบภาษาไทย ใส่ศัพท์อังกฤษในวงเล็บ)
| # | Q | pts | min |
|---|---|---|---|
| 1 | B1.4 FDIR โหวต 2 ใน 3 + persistence (เขียนโค้ด) | 15 | 12 |
| 2 | B1.3 point vs event metrics | 8 | 6 |
| 3 | B2.4 heater→temperature τ | 10 | 8 |
| 4 | B3.3 reassemble segmented packets | 10 | 8 |
| 5 | B4.3 common-mode noise DSSD | 10 | 8 |
| 6 | B5.3 Bethe ΔE, p vs α | 12 | 10 |
| 7 | B6.7 p95 ใน SQL | 8 | 8 |
| 8 | B7.1 C# rolling z-score class | 12 | 10 |
| 9 | B9.2 extrapolation trap (ML vs physics) | 12 | 10 |
| | read + check | | 10 |

## 3b. Timed paper C: weak topics (detector signals, CCSDS, streaming), 90 min, 100 pts
| # | Q | pts | min |
|---|---|---|---|
| 1 | B11.1 pedestal drift, tracked pedestal | 12 | 10 |
| 2 | B11.3 gain equalisation 32 strips | 12 | 10 |
| 3 | B11.4 S-curve → ENC | 10 | 8 |
| 4 | B11.5 resolution budget | 8 | 6 |
| 5 | B12.2 packets across frames (FHP) | 15 | 12 |
| 6 | B12.4 BER → PER | 6 | 6 |
| 7 | B13.2 conflating queue for slow client | 10 | 8 |
| 8 | B13.5 alert suppression | 10 | 8 |
| 9 | B13.6 asyncio batching | 10 | 8 |
| 10 | B13.4 Little's law | 7 | 5 |
| | read + check | | 9 |

## 4. Score log (fill while practising)
| date | paper | score | time | weakest topic | fix |
|---|---|---|---|---|---|
| | A | | | | |
| | B | | | | |

## 5. Slow question types found (kit runtime is never the bottleneck: max 3.1 s; the slow part is typing formulas/logic)
| type | before | fix (2026-12-19) | now |
|---|---|---|---|
| link budget, Doppler, data volume, ADC bits, visibility, rocket eq., false-alarm threshold | 6–12 min by hand, unit slips (bank's own first draft of B10.5 had a 24/24.84 inversion) | NEW `code/calc_kit.py` one-liners, cross-checked | 2–3 min |
| particle physics: rigidity, Bethe ΔE (Si, BGO), geometric factor, dead time, counting time, dose | 8–10 min | same `calc_kit.py` | 2–3 min |
| pasted values with `---`, `NaN`, gaps | silent failure: column not plotted | `parse_values` coerces, `find_gaps`, `resample_fill(max_gap=)` | 1 call |
| packet streams with duplicates / wrap / segments / 100 k packets | dup = "16383 lost" | `decode_hex` dup/late/useq, `seq_check`, `dedupe_order`, `reassemble`, `decode_fixed_np`, table CRC (2.4× faster) | 1 call |
| DSSD common mode, n/γ PSD, Kalman, dual-axis plot, lag | write from scratch 8–10 min | `common_mode`, `tail_total`, `psd_fom`, `kalman1d`, `plot_dual`, `xcorr_lag` | 1 call |
| CUSUM with known target | silently used sd=1 | `cusum(..., sd=)` + doc | fixed |
| C# | needs .NET SDK; first build ~30 s | check `dotnet --version` on the laptop Sunday | not fixable here |
| MongoDB | no server on laptop | write the pipeline; test with `pip install mongomock` | ok |
| multi-line alpha peaks with satellites | `fit_all_peaks` fits one line per peak | NOT fixed: say "satellite lines bias μ; use multi-component Hyper-EMG" | open |
| SQL as-of join, percentiles, gaps | memory | copy from B6.1–B6.7 | ok |
| low-stat per-strip peak fits (400 events) | 4/32 fits diverged silently | `fit_peak` smoothed start values (batch 4) | 0/160 bad |
| gated Kalman starting on a hit | filter locked out forever | `kalman1d` median start (batch 4, lite.py mirrored) | fixed |
| packets across transfer frames, S-curve, conflation, streaming quantile, alert suppression | write from scratch | `frames_to_packets`, `scurve_fit`, `ConflatingQueue`, `HistQuantile`, `AlertSuppressor`, `ck.quadrature/per_from_ber` | 1 call |

## 6. Kit changes made by the bank (all tests re-run: check_env OK, mock2_solve OK, bank 59/59)
tmkit.py: parse_values (pandas 3 time + bad tokens), resample_fill(max_gap), find_gaps, cusum(sd), plot_dual, xcorr_lag, common_mode, tail_total, psd_fom, kalman1d. pipeline_kit.py: table CRC, decode_hex (useq/dup/late), dedupe_order, seq_check, reassemble, decode_fixed_np. New: calc_kit.py, bank/ (solvers + C#). Batch 4: fit_peak start values, kalman1d init, scurve_fit; pipeline_kit packets_to_frames/frames_to_packets; stream_kit ConflatingQueue/HistQuantile/AlertSuppressor; calc_kit quadrature/per_from_ber/ber_for_per. Regression: drills r01–r09, console router 58/58, lite 76/0. Batch 5: calc_kit highland, flux_from_counts; pipeline_kit unpack_bits/pack_bits, tc_status, route_by_service; stream_kit ReorderBuffer, DedupeCache, backoff_schedule, EwmaRate; frames_to_packets starts unsynchronised (code review). Regression: drills r01–r15, router 58/58, lite 88/0.
