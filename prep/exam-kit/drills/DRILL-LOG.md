# Drill log
| round | id | topic | diff | solve time | steps | kit fix |
|---|---|---|---|---|---|---|
| 1 | R1.1 | architecture: E/M/A monitoring + FMEA | medium | ~4 min (est. 3 min with kit) | 3 | design_kit.fmea, mermaid_eam (new) |
| 1 | R1.2 | architecture: store-and-forward sizing, alarm latency | medium | ~2 min (est. 1 min) | 2 | design_kit.store_forward (new) |
| 1 | R1.3 | architecture: alarm storm grouping | medium | ~2 min (est. 1 min) | 2 | design_kit.group_alarms (new) |

## Round 1 (19 Dec 09:37 UTC) architecture design, medium — solver `code/r01.py`
**R1.1 (15 pts)** Design a telemetry monitoring system for a lunar particle detector (MATCH-like) on an orbiter: 40 HK channels at 1 Hz + science events; downlink only via 2 relay passes/day of 90 min. Give an Edge/Middleware/Application diagram and a failure-mode table (≥6 modes, S/O/D, RPN, mitigation).
- Answer: Mermaid from `dk.mermaid_eam` (FEE→FPGA limit checks→payload CPU store-and-forward → ground station → ingest (CRC, seq-gap, dedupe, immutable L0) → durable queue → L1 calibration → TSDB; app = rule engine + AI scores + dashboard/ack + on-call notify; TC path with 2-step confirm). FMEA via `dk.fmea(rows)`: top RPN = AI drift of normal (150), wrong calib/limit version (147, silent), stuck sensor (144), memory overflow (112), SEL latch-up (108, highest severity 9 → onboard handling).
- Lesson: examiners score "detection" column; silent failures (wrong config, stuck sensor) get high D → high RPN. Say S·O·D scale (1–10) and that numbers are assumed ‹U›.

**R1.2 (8 pts)** HK 40 ch × 16 bit @1 Hz in 1 packet/s (12 B header + 2 B CRC), science 30 events/s × 64 B (assumed). 2 passes/day × 90 min at 2 Mbit/s. Size onboard memory for 1 missed pass with 2× margin; does each pass drain the backlog; ground queue for a 4 h DB outage; worst-case alarm latency to ground. Requirement: critical alarm seen ≤ 15 min.
- Answer ‹V computed›: 752 + 15 360 bit/s = 16.1 kbit/s = 174 MB/day; backlog per pass 87 MB vs capacity 1350 MB → drains OK; onboard 348 MB; ground queue 87 MB; worst alarm latency ≈ 10.5 h ⇒ 15-min requirement impossible via ground → critical protection must be onboard (FPGA limit + safe mode), ground = trending/diagnosis.
- One call: `dk.store_forward(gen_bps, 2, 90, 2e6, missed_passes=1, margin=2, ground_outage_h=4).report()`
- Lesson: always turn a latency requirement into "where must the decision live" (edge vs ground). That is the architecture insight graders want.

**R1.3 (6 pts)** After a latch-up power cycle, 25 channels alarm within 2 s. How should the middleware avoid 25 pages to the operator? Show logic.
- Answer: dependency tree (channel → upstream supply), time window 5 s, fold children under top-most alarmed ancestor, one incident with root cause + child list, hold-off for re-alarm, ack once. `dk.group_alarms(alarms, parent, 5)` → 1 incident root psu_28V with 19 children + separate late temp_3 alarm ‹V tested incl. child-first arrival›.
- Lesson: name it "alarm flood suppression / root-cause grouping" (ISA-18.2 style ‹U: standard name, not checked today›).
| 2 | R2.1 | database: slow-query tuning | med-hard | ~3 min (est. 2) | 4 | sql_kit.explain/timed (new) |
| 2 | R2.2 | database: bitemporal per-strip calibration | med-hard | ~4 min (est. 2) | 3 | sql_kit.CALIB_DDL/calib_at (new) + ORDER BY bug caught |
| 2 | R2.3 | database: retention tiers 10 y | med-hard | ~1 min | 1 | sql_kit.retention (new) |

## Round 2 (19 Dec 09:47 UTC) database design, medium-hard — solver `code/r02.py`
**R2.1 (10 pts)** A dashboard query on `hk_sample(channel_id, t, value)` (2.6 M rows here; 500 M in ops) takes seconds: `... JOIN channel c ... WHERE c.name LIKE '%temp_3%' AND datetime(s.t,'unixepoch') >= datetime(?) GROUP BY minute`. Diagnose and fix.
- Answer ‹V›: EXPLAIN shows `SCAN s` + temp B-trees. Causes: function on indexed column (not sargable), leading-wildcard LIKE, no composite index. Fix: `channel_id = (SELECT id ... name='temp_3') AND t >= ? AND t < ?` + index `(channel_id, t, value)` → `SEARCH USING COVERING INDEX`, 261 ms → 0.9 ms (×290). Ops: rollup table `hk_1min`, time partitions, BRIN on t in PG.
**R2.2 (10 pts)** Per-strip calibration changes; on 10 Dec a retroactive correction from 1 Dec was found. Design a schema that (a) reproduces energies exactly as published on 5 Dec and (b) gives best current energies.
- Answer ‹V›: bitemporal insert-only table (valid time + recorded_at). ADC 2186 on strip 7, event 5 Dec: as reported 5.5047 MeV (v2), best now 5.4850 MeV (v2b-retro). ORDER BY valid_from DESC, recorded_at DESC (bug found during drill: the other order picks a late fix for an older period).
**R2.3 (6 pts)** 40 ch @1 Hz for 10 years: storage with raw 90 d, 1-min 2 y, 1-h forever?
- Answer ‹V computed, 24 B/row assumed›: 7.46 + 1.68 + 0.14 = 9.3 GB vs 303 GB raw forever. Drop partitions, don't DELETE.
- Lesson R2: for DB questions show EXPLAIN before/after; versioned config must say "as known at" (bitemporal) to be reproducible.
| 3 | R3.1 | back end: event-time windows, watermark, late data | hard | ~4 min (est. 2) | 3 | stream_kit.WatermarkWindows (new) |
| 3 | R3.2 | back end: crash-safe consumer (offset in txn) | hard | ~2 min (est. 1) | 3 | stream_kit.TxConsumer (new) |
| 3 | R3.3 | back end: keyset paging, min-max decimation, rate limit | hard | ~3 min (est. 1) | 3 | stream_kit.keyset_page/minmax_decimate/TokenBucket (new) |

## Round 3 (19 Dec 09:58 UTC) back end, hard — solver `code/r03.py`
**R3.1 (12 pts)** HK frames from two ground stations reach the ingest service out of order (normally 0–90 s late, 2 % replayed 200–400 s late). Produce correct 1-minute min/mean/max per channel for the live dashboard. Explain your windowing and what happens to late data.
- Answer ‹V›: event-time tumbling windows + watermark (max event time − 120 s). Emit when window end < watermark; late rows update the closed window and emit a correction (dashboard upserts). 30 windows, 36 corrections, final means exact (1e-14). Trade-off: lateness 400 s → 0 corrections, but first result 400 s later. Never use arrival (processing) time for science aggregates.
**R3.2 (10 pts)** The consumer that writes telemetry from the message log to the DB crashes mid-batch. Guarantee no loss and no duplicates.
- Answer ‹V›: at-least-once delivery + idempotent write; store consumer offset in the SAME transaction as the rows (or PK (channel,t) + INSERT OR IGNORE / ON CONFLICT). Crash at 550 → committed offset 499, rows 500 → restart → 1050 rows; rewinding to offset 300 still 1050.
**R3.3 (8 pts)** `GET /telemetry?channel=&start=&end=` for 30 days at 1 Hz (2.6 M points) is slow and crashes the browser. Redesign.
- Answer ‹V›: keyset pagination `(t,id) > cursor` (200 k rows: 128 ms vs OFFSET 202 ms, gap grows with depth), server-side min-max decimation to ≤ 2000 points (keeps the 40σ spike; mean-of-100 shows 0.51), rollup tables for > 1 day, token-bucket rate limit (10/s, burst 20) → 429 + Retry-After, gzip/Arrow for bulk export.
- Lesson R3: back-end marks come from correctness under failure (late, duplicate, crash), not from endpoint lists — say "event time, watermark, idempotent, offset in txn".
| 4 | R4.1 | front end: live strip hit map at 2000 ev/s | harder | ~5 min | 4 | ops_console.html (new) |
| 4 | R4.2 | front end: ring buffer live rate + stale banner | harder | ~2 min | 2 | ops_console.html Ring |
| 4 | R4.3 | front end: alarm state machine ack/RTN/shelve | harder | ~3 min | 3 | ops_console.html alarmInput/ack/shelve |

## Round 4 (19 Dec 10:09 UTC) front end, harder — `code/ops_console.html`, test `code/r04_test.js`, shot `out/r04_ops_console.png`
**R4.1 (12 pts)** MATCH-like payload sends 2000 events/s (layer, strip x, strip y) to the browser over SSE/WebSocket. Show a live hit map for 2 layers × 32×32 strips (assumed) that stays smooth, highlights hot strips, and shows strip id on hover. Explain why your design does not freeze the page.
- Answer ‹V›: never redraw per event. Accumulate into typed arrays; render once per `requestAnimationFrame` via ImageData (32×32 → scaled, smoothing off). Log colour scale so one hot strip doesn't wash out the rest; exponential decay τ = 10 s for a "live" view vs cumulative mode. Test: 1000 hits at (3,5) → vmax 1000, pixel white; 60 fps at 2000 ev/s. For more: Web Worker parses messages, transfer ArrayBuffers; WebGL if > 10⁵ pixels.
**R4.2 (8 pts)** Plot the count rate for the last 10 minutes forever without memory growth; warn when data stops.
- Answer ‹V›: ring buffer of 600 one-second bins indexed by `second % 600`, zero bins as head advances, drop data older than the window (count it); stale banner when last data age > 5 s (shows link loss vs "quiet detector").
**R4.3 (8 pts)** Operators get alarm fatigue. Specify and implement alarm states for the console.
- Answer ‹V›: FSM normal → unack-active → ack-active → normal; return-to-normal before ack → unack-rtn (still needs ack, so transient faults are not lost); shelve for N s with auto-unshelve; display by shape+text+colour (colour-blind safe). Test sequence of 10 transitions matches expected.
- Lesson R4: front-end marks = performance under data rate (batch to frames), bounded memory, and operator UX (stale data, alarm states), not chart libraries.
| 6 | R6.1 | coding: ASM frame sync + CRC + resync | hard | ~4 min | 4 | pipeline_kit.frame_sync (new) |
| 6 | R6.2 | coding: downlink priority scheduler | hard | ~2 min | 2 | stream_kit.downlink_plan (new) |
| 6 | R6.3 | coding: dead-time simulator vs formula | hard | ~2 min | 3 | calc_kit.simulate_dead_time (new) |

## Round 6 (19 Dec 10:17 UTC, stream B) coding Python/C#, hard — solver `code/r06.py`
**R6.1 (12 pts)** Downlink is a raw byte stream of fixed 64-byte frames, each after the sync marker 0x1ACFFC1D, last 2 bytes CRC-16/CCITT. The stream has garbage bursts, bit errors and a false marker inside data. Write a function that returns all good frames and recovers sync.
- Answer ‹V›: 2-state sync (SEARCH: `find(ASM)`; LOCK/flywheel: expect next ASM at +68). Accept only if CRC passes; on CRC fail slide 1 byte (false ASM never accepted). Test: 50 frames, 37-byte burst, bit flip in frame 3, false ASM → 49 good, frame 3 rejected, crc_bad 2, resync 1. C#: same loop over `ReadOnlySpan<byte>`, `span.Slice(i).IndexOf(asm)`, `BinaryPrimitives.ReadUInt16BigEndian`.
**R6.2 (8 pts)** One ground pass can send 20 kB. Queue holds alarms, HK, science with priority and deadline. Write the scheduler.
- Answer ‹V›: drop expired first; heap key (−prio, deadline, t); greedy fill, skip what doesn't fit but keep trying smaller ones. Result: alarm, hk2 (earlier deadline), hk1, sci2 = 16.2 kB; sci1 (30 kB) stays for next pass; `old` expired. O(n log n). C#: `PriorityQueue<T,(int,double,double)>` with negated prio.
**R6.3 (8 pts)** Write a simulator that applies 2 µs dead time to event timestamps and check it against theory at 200 kcps.
- Answer ‹V›: single pass with `dead_until`; paralyzable also extends on rejected events. Measured 142,994 vs n/(1+nτ)=142,857 (0.10 %); paralyzable 134,168 vs n·e^(−nτ)=134,064 (0.08 %). Correct back with calc_kit.dead_time → 200,000.
- Lesson R6: coding marks = state machine + test with nasty cases (burst, false marker, bit flip) + complexity + compare to closed-form. Always say what the function returns on bad input.
| 5 | R5.1 | AI: int8 autoencoder onboard, budget + AUC loss | harder+ | ~3 min | 3 | ai_edge_kit.mlp_budget/int8_forward (new); sklearn 1.10 positional-arg trap |
| 5 | R5.2 | AI: EVT/POT threshold for 1 FA/30 days | harder+ | ~2 min | 2 | ai_edge_kit.pot_threshold (new) |
| 5 | R5.3 | AI: Mahalanobis, p≈n, shrinkage | harder+ | ~2 min | 2 | ai_edge_kit.mahalanobis_shrunk (new) |

## Round 5 (19 Dec 10:21 UTC) AI algorithms for space, harder — solver `code/r05.py`
**R5.1 (12 pts)** A 12-input autoencoder (12-8-3-8-12, ReLU) detects broken correlations in HK. Can it run on the payload MCU (50 MHz, ~0.5 MAC/cycle, a few kB RAM)? Quantize to int8 and show the accuracy cost.
- Answer ‹V›: 271 params, 240 MACs/sample → 271 B int8 weights (1084 B float32), ~24 B activations, ≈ 9.6 µs per sample at 1 Hz → trivially fits. Symmetric per-tensor int8 weights, int8 activations, int32 accumulate, rescale: AUC 0.9989 float vs 0.9989 int8, score corr 0.997. Say: post-training quantization, calibrate scales on nominal data, keep a rule-based fallback + watchdog, weights uplinkable.
- Trap hit: scikit-learn 1.10 rejects positional `MLPRegressor((8,3,8))` (it became `loss`) → always pass `hidden_layer_sizes=`.
**R5.2 (10 pts)** You have only 2 days of nominal anomaly scores at 1 Hz (heavy-tailed). Ops want ≤ 1 false alarm per 30 days. Set the threshold and justify.
- Answer ‹V›: per-sample p = 1/(30·86400) = 3.9e-7, smaller than 1/n of the data (max seen 20.0) → empirical quantile impossible, Gaussian k-σ (5.24) gives 8844 FA/30 d. Peaks-Over-Threshold: fit Generalized Pareto to exceedances above the 98 % quantile (ξ = 0.16 heavy tail) → thr 29.7 (true 34.5) → 2 FA in 30 simulated days. Also add persistence (N of M) to cut FA further. (SPOT/DSPOT = streaming version, Siffer et al. KDD 2017 ‹U: citation from memory›.)
**R5.3 (6 pts)** 40 HK channels, only 50 nominal samples to train a Mahalanobis detector. What goes wrong and what do you do?
- Answer ‹V›: sample covariance ill-conditioned (cond 1270) → χ² threshold at 0.1 % gives 98.9 % false alarms. Ledoit-Wolf shrinkage (α = 0.33) → 3.7 %: much better but still not calibrated → also reduce dimension (PCA), collect more nominal data, set the threshold on a held-out nominal set instead of χ² theory.
- Lesson R5: "harder AI" questions test the math behind the threshold and the deployment budget, not model names. Always give numbers: params, MACs, bytes, latency, FA/day.
| 7 | R7.1 | HK anomaly: contextual (current vs temperature) | harder | ~3 min | 3 | tmkit.context_residual_flags (new) |
| 7 | R7.2 | HK anomaly: SAA-aware position baseline | harder | ~5 min (1 fail) | 4 | tmkit.geo_baseline_flags (new, fallback added) |
| 7 | R7.3 | HK anomaly: N-of-M persistence FA vs delay | harder | ~2 min | 2 | tmkit.n_of_m, n_of_m_fa_prob (new) |

## Round 7 (19 Dec 10:29 UTC, stream B) HK plotting + anomaly, harder — solver `code/r07.py`, plot `out/r07_context.png`
**R7.1 (10 pts)** Si detector leakage current doubles every ~7 °C and swings with the orbit. A +30 % current rise happens in the cold phase and stays inside the limits (0.5–6 nA). Detect it and plot.
- Answer ‹V›: contextual anomaly. Fit log I = a + bT on 1 normal orbit (doubling T recovered 7.00 °C), robust MAD σ of the residual, flag |r| > 5σ. Limits hit 0 %, residual hit 100 %, FA 0 % outside. Plot 3 panels shared x: T, I with limit, residual with flags, anomaly window shaded.
**R7.2 (12 pts)** Count rate has huge SAA peaks (×60) every few orbits. A real 400 cps event happens away from SAA. Build a detector that ignores SAA but catches the event.
- Answer ‹V›: position-dependent baseline: median+MAD per 10°×20° lat/lon bin from training, z vs own bin, 3-of-5 persistence. Global z: 1830 FA samples, geo: 13 FA, event hit 98 % both. **Fail on 1st try**: 6 training orbits covered only 70 % of bins (ground track drifts ~22.5°/orbit) → event in unseen bin, 70 % hit. Fix: ≥ 1 day (here 2 d) of training + fallback to latitude-band then global baseline. Real mission: use McIlwain L / B-field model instead of lat/lon.
**R7.3 (8 pts)** k = 3σ alarms at 1 Hz give too many false alarms. Compare single-sample vs N-of-M, theory and simulation, and the delay for a 2σ step.
- Answer ‹V›: P_FA(N-of-M) = P[Bin(M,p) ≥ N], p = Q(3) = 1.35e-3. FA/day: 1-of-1 117 (sim 88), 2-of-3 0.47, 3-of-5 0.002, 5-of-5 ~0. Delay for 2σ step: 9 s, 24 s, 90 s, 1722 s. Trade-off FA vs latency; for small persistent shifts use CUSUM/EWMA (tmkit.cusum, ewma_flags).
- Lesson R7: say WHY a detector fails (context, known cause like SAA, coverage of training data), not only which algorithm. Check training covers all operating states.
| 8 | R8.1 | detector: trapezoid shaper + pole-zero vs naive | hard+ | ~3 min | 3 | pulse_kit.trapezoid (new) |
| 8 | R8.2 | detector: pile-up detect/reject (fast trigger + flat-top) | hard+ | ~5 min (2 fixes) | 4 | pulse_kit.fast_trigger/pileup_flags/flattop_flags (new) |
| 8 | R8.3 | detector: Am-241 doublet fit, fixed separation + ratio | hard+ | ~4 min (1 fix) | 3 | pulse_kit.fit_doublet (new; gain-degeneracy found) |

## Round 8 (19 Dec 10:35 UTC) detector signals + peak fitting, hard+ — solver `code/r08.py`, plot `out/r08_doublet.png`
**R8.1 (10 pts)** Digitised charge-preamp output (rise 10 samples, decay τ = 500 samples, white noise). Extract pulse amplitude with better resolution than "max minus baseline". Why is pole-zero correction needed?
- Answer ‹V›: Jordanov trapezoid (rise k = 100, flat top m = 30, decay-corrected with M = τ) sampled mid flat-top. Isolated pulses: FWHM 0.70 % vs naive 2.92 % (×4 better: longer averaging of noise). Without pole-zero the top is not flat: mean 0.88 (ballistic deficit + undershoot) and worse resolution. Trade-off: longer k → less noise but more pile-up and dead time.
**R8.2 (10 pts)** At high rate (pile-up fraction ~34 % expected for window 140 samples), two amplitudes 1.0 and 0.6 show a false sum peak at 1.6. Detect and reject pile-up.
- Answer ‹V›: fast trapezoid (k ≥ rise time!) for triggering, slow trapezoid for energy. Flag any pulse with a neighbour within k+m+10 → sum region 67 → 19. Remaining = pairs closer than the fast-trigger pair resolution; add flat-top shape check (start vs end of flat top differ > 3 %) → 0 left, single line kept 492/566. Mistakes during drill: fast k = 4 < rise 10 → 1.2 % trigger efficiency; trigger lag 7 samples must be removed before sampling the slow filter.
**R8.3 (10 pts)** Am-241 spectrum: main line 5.486 MeV and 5.443 MeV line (~13 %/85 %, from memory ‹U› check NNDC) overlap (σ = 9 ADC, 2.5 keV/ADC). Fit correctly and give resolution.
- Answer ‹V›: two low-tail EMGs, separation fixed = ΔE/gain (17.1 ADC), ratio fixed, shared σ and τ → μ1 2186.2 ± 0.15 (true 2186.4), σ 9.04 (true 9.0), FWHM/E 0.97 % (true 0.97 %). Single-EMG fit: μ biased −9 ADC (−23 keV), resolution 1.38 % (overestimated 40 %). Trap: freeing gain + offset in the doublet is degenerate (gain off 9 %) → take gain from 2-source calibration (Am-241 + Pu-239).
- Lesson R8: state physical constraints (known line energies, ratios, rise time) in the fit; unconstrained fits look fine and are wrong.
| 9 | R9.1 | pipeline: OBT→UTC time correlation, CUC | harder+ | ~4 min | 4 | pipeline_kit.cuc_decode/encode, time_correlate (new) |
| 9 | R9.2 | pipeline: reboot OBT reset → clock epochs | harder+ | ~1 min | 2 | pipeline_kit.obt_epochs (new) |
| 9 | R9.3 | pipeline: idempotent ingest + SQL gap report | harder+ | ~3 min | 3 | sql_kit.GAP_SQL/gap_report (new) |

## Round 9 (19 Dec 10:43 UTC, stream B) pipeline CCSDS/ingest/SQL, harder+ — solver `code/r09.py`
**R9.1 (12 pts)** Packets carry onboard time (CUC: 4 B seconds + 2 B fraction). Ground stamps earth-receive time (ERT); 60 % of packets wait in onboard/ground queues (0–10 s). The onboard oscillator drifts. Derive UTC for each packet to ≤ 2 ms.
- Answer ‹V›: delay is one-sided (≥ 0) → fit the LOWER ENVELOPE of ERT − light_time vs OBT (min per OBT bin, then line). Envelope: 35.00 ppm, max err < 0.01 ms; plain least squares: 31.6 ppm, max err 1.3 s. Uncorrected 35 ppm = 3 s/day. CUC 2-byte fine = 15 µs resolution. Store OBT raw + UTC + correlation version (re-derivable).
**R9.2 (6 pts)** After an onboard reboot OBT restarts near 0. What breaks and how do you handle it?
- Answer ‹V›: detect epoch when OBT goes back (> 1 s) or jumps more than ERT advanced; new epoch id, own correlation. Ordering/unique keys must include epoch, else sorting by OBT interleaves 300 post-reboot packets into old data and dedup keys collide.
**R9.3 (10 pts)** Two stations deliver overlapping passes; the seq counter is 14-bit and wraps. Ingest without duplicates and report lost packets per APID in SQL.
- Answer ‹V›: PK (apid, epoch, seq, obt) + INSERT OR IGNORE (PG: ON CONFLICT DO NOTHING) → 76 rows after 3 replayed duplicates. Gap SQL: `LAG(seq) OVER (PARTITION BY apid, epoch ORDER BY ert)`, missing = ((seq − prev + 16384) % 16384) − 1 → APID 100: after 5 next 9, 3 lost (across the wrap 16383→0); APID 200: 1 lost. Seq alone is not unique (wraps every 16384 packets), so the key needs time.
- Lesson R9: pipeline marks = time (OBT vs UTC, drift, reset), identity (what makes a packet unique), and loss accounting in SQL. Always store raw + derived + version.

## Audit note (19 Dec 11:05 UTC, audit thread) — red-team of R1–R9
- R7.2 context ‹V› [p-icrc-match-full]: SAA/McIlwain L apply to Earth orbit only. If the question is MATCH (lunar orbit, ~200 km, ~2 h), there is no SAA. Position-dependent background there = Earth magnetotail/magnetosheath crossing (a few days around full Moon each month; ICRC abstract names "Earth's magnetotail"), SEP events, Jovian electrons (13-month synodic period). Say: "same method, but bin by lunar phase / magnetotail flag, not lat/lon".
- R1.1: "relay passes" is a drill assumption ‹G›; MATCH data goes MATCH → RS-422 → CE-7 orbiter → Chinese ground; the CN→TH path is not public ‹U›. Do not state relay passes as MATCH fact.
- R8.3: Am-241 lines 5.486 MeV (~84.8 %) and 5.443 MeV (~13.1 %) are the standard values ‹S› (NNDC not reachable from here); Pu-239 main 5.157 MeV ‹V› [p-lsens-full].
- R9.2 CUC 2-byte fine = 1/65536 s = 15.3 µs ✓; R9.3 14-bit seq wrap 16384 ✓; R7.1 leakage doubling ~7 °C = common rule of thumb ‹G›.
- Checked OK (no change): R2 bitemporal ORDER BY, R6 dead-time formulas, R8 trapezoid/pole-zero logic.
| 10 | R10.1 | spacecraft: lunar 100 km orbit eclipse, beta, battery | hard++ | ~3 min | 2 | gnc_kit.eclipse_max_minutes (new) |
| 10 | R10.2 | spacecraft: Earth occultation + X-band link + daily volume | hard++ | ~3 min | 3 | uses calc_kit.link_budget |
| 10 | R10.3 | spacecraft: TRIAD attitude, panel-Sun angle, pointing error | hard++ | ~3 min | 3 | gnc_kit.triad, q_from_dcm (new) |

## Round 10 (19 Dec 10:49 UTC) spacecraft basics, lunar orbit, hard++ — solver `code/r10.py` (no SAA at the Moon: no magnetosphere/radiation belts)
**R10.1 (8 pts)** Payload in a 100 km circular polar lunar orbit (R_Moon 1737.4 km, μ 4902.8 km³/s²). Period, longest eclipse, the β above which there is no eclipse, battery energy for a 15 W payload (assumed) at 30 % DoD, 90 % efficiency.
- Answer ‹V computed›: T = 117.8 min; eclipse 46.5 min at β = 0 (44.5 at 30°, 32.3 at 60°); none when |β| > asin(R/(R+h)) = 71.0°; battery 15·46.5/60/(0.3·0.9) = 43 Wh. Polar orbit plane ~inertial → β cycles with the Sun over the year (eclipse seasons). Lunar eclipses (Earth shadow) = hours of darkness → survival mode ‹U duration›.
**R10.2 (10 pts)** Same orbit, direct-to-Earth X-band (8.45 GHz, 5 W, 6 dBi, 12 m ground dish, T_sys 100 K, 3 dB losses; all assumed). Fraction of each orbit with Earth in view, max data rate at apogee 405 500 km, worst-case daily volume with one 8 h station window.
- Answer ‹V computed›: Earth hidden behind the Moon for up to 39 % of an orbit when the orbit plane is edge-on to Earth (twice per sidereal month, ~13.7 d cycle); visible 61–100 %, mean ~73 %. FSPL 223.1 dB, C/N0 53.8 dBHz → R_max ≈ 67 kbit/s at Eb/N0 needed (from kit default) → pick 32 kbit/s for ≥ 3 dB margin (64 kbit/s has only ~0.2 dB). Worst day at 64 kbit/s × 8 h × 61 % ≈ 140 MB (≈ 70 MB at 32 kbit/s). Store-and-forward + relay (Queqiao-2 type ‹U: whether CE-7 uses it for payload data›).
**R10.3 (10 pts)** Point the detector boresight (+Z body) to local zenith and keep the solar-panel normal (+X) as close to the Sun as possible. Give the quaternion, the Sun angle on the panel, and the pointing error if the measured attitude differs by a 0.8° rotation.
- Answer ‹V›: TRIAD with primary = zenith (must hold exactly), secondary = Sun → q = [0.9894, 0, 0, 0.1452]; boresight error 0; panel–Sun angle 10.8° (power loss 1 − cos = 1.8 %); error vs measured = 0.80° (`q_angle_between`). Primary vector choice matters: TRIAD keeps the first vector exact.
- Lesson R10: lunar-orbit answers differ from LEO: no SAA/belts, 2 h period, ~47 min max eclipse, Earth occultation each orbit, 1.3 s light time.
| 11 | R11.1 | arch: E/M/A MATCH ground segment + multi-station merge | hard (rot 2) | ~4 min | 4 | design_kit.merge_best (new) |
| 11 | R11.2 | arch: sizing GCR/SEP, 5-y storage | hard (rot 2) | ~3 min | 3 | design_kit.event_budget (new) |
| 11 | R11.3 | arch: outage + SEP backlog drain, FMEA | hard (rot 2) | ~2 min | 3 | design_kit.backlog_drain (new) |

## Round 11 (19 Dec 10:57 UTC, stream B) architecture rotation 2 — solver `code/r11.py`
Note on R7.2: MATCH is in lunar orbit (~200 km), so no SAA/radiation belts. R7.2 method (position/state baseline) applies to LEO payloads; for MATCH use the quiet-GCR baseline vs solar-event state instead.
**R11.1 (12 pts)** Design the NARIT-side ground segment for MATCH on the CE-7 orbiter. Data reaches Thailand via CNSA ground stations; copies of the same frame can arrive from two stations and a later CNSA re-delivery. Draw E/M/A and explain how you get one clean copy.
- Answer ‹V sim, path assumed ‹U››: Edge = MATCH FPGA → orbiter RS-422 → CN stations; Middleware = CNSA/NSSC L0 delivery → NARIT ingest gateway (checksum manifest) → durable log → immutable L0 → L1 (decode, time-correlate, versioned calib) → PG/Timescale + object store; Application = quick-look + alarms, L2 science, archive. Mermaid in r11.py output. merge_best keyed (apid, seq, obt): CRC-ok > fewer bit errors > earliest. Sim: GS1 alone 95.5 %, GS2 alone 93.2 %, merged 99.8 % good (2055 copies → 999 unique, 1 lost at all sources).
**R11.2 (10 pts)** Size data rate and 5-year storage. Quiet GCR vs a big solar particle event.
- Answer ‹V calc, inputs ‹U››: G ≈ 1.87 cm² sr (32×32 mm ≈ r 1.8 cm discs, 7 cm apart, assumed); GCR ~4 /cm²/s/sr (assumed) → 7.5 ev/s; 14 hit channels × 3 B + 14 B header + HK, ×1.15 → 4.1 kbit/s = 44 MB/day; 5 y L0 81 GB, ×3 levels 242 GB (small: storage is not the problem). SEP ×1000 → 3.9 Mbit/s = 42 GB/day: exceeds any plausible allocation → onboard must switch to Flux mode (counters/histograms, MATCH has this mode ‹V›) and prioritise; dead time still fine (live 98.5 % at 2 µs).
**R11.3 (8 pts)** CNSA delivery stops for 3 days, then a 1-day SEP at ×100 volume arrives in the backlog. How long to recover, and what are the top risks?
- Answer ‹V calc›: backlog 4.5 GB; drain = backlog/(capacity − 44 MB/day): 100 MB/d → 80 d, 500 MB/d → 9.8 d, 2 GB/d → 2.3 d → size ingest for ≥ 10× quiet rate and process HK first, science after. FMEA top RPN: wrong calib version (224) > time correlation (126) > merge duplicates (120) > disk full (72) > delivery outage (70: high occurrence but easy to detect).
- Lesson R11: harder arch marks = one clean copy from many sources, sizing for the worst state (SEP) not the average, recovery time after outage, and naming what you do NOT control (CNSA path) as an assumption + interface agreement (ICD, manifest, latency SLA).
| 12 | R12.1 | database: composable rollups (n/sum/sumsq), late refresh | hard (cycle 2) | ~3 min | 3 | sql_kit ROLLUP_* (new) |
| 12 | R12.2 | database: latest-value upsert, out-of-order writers | hard | ~1 min | 2 | sql_kit LATEST_* (new) |
| 12 | R12.3 | database: NoSQL bucket docs vs relational events | hard | ~3 min | 3 | sql_kit.bucket_docs (new) |

## Round 12 (19 Dec 11:04 UTC) database design cycle 2, hard — solver `code/r12.py`
**R12.1 (10 pts)** A Grafana panel shows hourly temperature computed as the average of the 1-minute averages. During a 15-min link dropout only 1 in 10 samples arrived (and it was a warm period). What's wrong, and design rollups that stay exact, including late data.
- Answer ‹V›: avg of avgs weights sparse minutes equally → 22.48 °C vs true 20.31 °C. Store n, sum, sum², min, max per minute (`ROLLUP_DDL`); hourly avg = Σs/Σn, sd from Σss; min/max of min/max → exact. Late rows: re-run the upsert refresh for the window [now − lateness, now) (continuous-aggregate idea). Also say: a time-weighted mean is a different question (gap-filled), state which one you report.
**R12.2 (6 pts)** A `latest` table feeds dashboard tiles; two ingest workers write out of order. Make it correct.
- Answer ‹V›: `ON CONFLICT(channel) DO UPDATE ... WHERE excluded.t > latest.t` → keeps t=102 value 27.9; naive `INSERT OR REPLACE` shows the stale t=101 value 30.0 as current (a false alarm on the tile).
**R12.3 (10 pts)** Store MATCH-like detector events (t, layer, strip x/y, ADC; 200 k events/h here) in a document DB. Design the document, check size limits, compare with relational for a filtered histogram.
- Answer ‹V›: bucket pattern, one doc per detector per minute, columnar arrays + `fields` list, `n` precomputed: 60 docs, ≤ 100 kB each; 16 MB doc limit → ~9000 ev/s max at 60 s buckets (SEP storm → shorter buckets or rows). Histogram of layer 2, 600–1800 s: relational 11 ms vs JSON unpack 37 ms, same result. Docs win for "give me minute X" and per-bucket counts; relational/columnar (Parquet) wins for per-event filters. Index docs on (det, t0).
- Lesson R12: DB answers score on correctness traps (gaps, late, out-of-order) more than on engine names.
| 13 | R13.1 | back end: micro-batch writer + backpressure | hard (rot 2) | ~4 min | 4 | stream_kit.MicroBatcher (new) |
| 13 | R13.2 | back end: atomic calib version switch | hard (rot 2) | ~2 min | 3 | stream_kit.publish_version (new) |
| 13 | R13.3 | back end: SSE resume Last-Event-ID | hard (rot 2) | ~1 min | 2 | stream_kit.ResumableEventLog (new) |

## Round 13 (19 Dec 11:12 UTC, stream B) back end rotation 2 — solver `code/r13.py`
**R13.1 (12 pts)** In a solar particle event MATCH data arrive ×1000 (≈ 7,500 ev/s, from R11.2). The writer commits each event. What breaks, and redesign it.
- Answer ‹V›: commit-per-row = 1,794 rows/s (fsync per commit) → falls behind 7,500 ev/s. Micro-batch (flush at 500 rows or 200 ms, one transaction, executemany) = 160,925 rows/s (×90), max added latency 200 ms. Bounded queue (capacity 1000 → 500 rejected) → backpressure: pause the reader / leave data in the durable log (Kafka offset not advanced), never drop silently. Scale: partition by APID, COPY in PG.
**R13.2 (10 pts)** New calibration v2 must be applied to a month of L1 while the API keeps serving v1. Users must never see a mix; rollback must be instant.
- Answer ‹V›: versioned rows PK (version, t); backfill v2 in the background (mid-backfill reads still 100 % v1); serve through VIEW joined to a `served` pointer; switch pointer in ONE transaction → 1000 rows all v2. Rollback = point back to v1. API: default current, `?calib=v1` pinned for reproducible papers. (PG: same with a view or table rename in one txn.)
**R13.3 (8 pts)** Operators' browsers drop the SSE stream (Wi-Fi, laptop sleep). On reconnect they must not miss alarms.
- Answer ‹V›: event ids + Last-Event-ID header; server ring of last 600 events: gone 50 s → replay 50 (ids 951–1000); gone 15 min → 'resync' (409/410): client loads REST snapshot (with its last id) then subscribes. Alarms also persisted in DB (state = source of truth, stream = notification).
- Lesson R13: back-end rotation-2 marks = throughput under burst (batching, backpressure), safe reprocessing (versioned + atomic switch), and reconnect semantics (ids, replay, resync).

## Audit note 2 (19 Dec 15:50 UTC, audit thread) — red-team of R10–R13
- R10.1/R10.2 numbers re-computed ✓ (T 117.8 min, eclipse 46.4 min, β 71.0°, 43 Wh, FSPL 223.1 dB, occultation 39 % edge-on, 1.3 s light time).
- R11.2 likely unit slip ‹G›: "GCR ~4 /cm²/s/sr" — the commonly quoted figure is ~4 particles/cm²/s OMNIDIRECTIONAL at 1 AU near solar minimum, i.e. ~0.3 /cm²/s/sr (÷4π). With G 1.87 cm² sr → ~0.6 trigger/s, not 7.5 (×~12 lower). Data rate/storage then ~12× smaller; SEP ×1000 ≈ 600 ev/s. Conclusions (storage not the problem; SEP needs Flux Mode/batching) still hold. Say "order of 1 event/s quiet" and that ICRC's identified-event rates are e 0.03, p 0.003, α 0.001 cps ‹V› [p-icrc-match-full]. R13.1's 7,500 ev/s inherits this input: fine as a stress test, not a MATCH estimate.
- R11.1: CNSA→NARIT delivery path ‹U› correctly marked assumed ✓.
- R12, R13 method answers ✓ (no MATCH facts asserted).
| 15 | R15.1 | AI: label-free drift monitor (PSI + KS) → retrain trigger | hard (cycle 2) | ~2 min | 2 | ai_edge_kit.psi/drift_monitor (new) |
| 15 | R15.2 | AI: dE–E particle ID tree → integer FPGA rules | hard | ~4 min (2 fixes) | 4 | ai_edge_kit.tree_to_rules (new; float-threshold + executable fixes) |
| 15 | R15.3 | AI: onboard downlink triage under budget | hard | ~1 min | 1 | ai_edge_kit.budget_triage (new) |

## Round 15 (19 Dec 15:41 UTC, after pause) AI algorithms cycle 2, hard — solver `code/r15.py`
**R15.1 (8 pts)** No labels in flight. After a thermal change the detector gain slowly drifts. How does the ground AI system notice that its model/calibration is stale and trigger retraining?
- Answer ‹V›: monitor input/score distributions vs a reference window: PSI (> 0.25 = shift) AND two-sample KS (p < 1e-3) for 2 windows in a row. Synthetic Am-241 peak with +2 % gain ramp from event 6000: no alarm before, first alarm at event 8500 (gain +0.83 %). Action: recalibrate (bitemporal calib row, R2.2), re-baseline detector, retrain if needed, keep the old model for comparison (shadow).
**R15.2 (10 pts)** Onboard particle ID (e / p / α) from ΔE–E on an FPGA with no floating point. α is rare (3 %, assumed). Build and export the classifier.
- Answer ‹V›: depth-3 decision tree on integer ADC values → nested integer compares (`tree_to_rules`): acc 0.996 but α recall 0.89; `class_weight='balanced'` → α recall 0.95 (acc 0.992). Boosted model on ground: α recall 0.99 (use it to re-label downlinked events). Exported rules reproduce the tree exactly on 10 000 test events. Drill fixes: thresholds like 197.5 must become `<= 197` for integer inputs; collapse branches with identical leaves.
**R15.3 (6 pts)** Downlink allows only 10 % of events. 0.5 % are scientifically interesting (rare). How do you choose what to send?
- Answer ‹V›: rank by onboard priority score and keep top-k: rare kept 78 % at 10 % budget (random: 10.5 %); 52 % at 2 %. Always also send per-minute counts + histograms of ALL events (unbiased rates) and a 1 % random sample (to measure the classifier's misses, avoid selection bias).
- Lesson R15: in space AI, say how you will know the model is wrong in flight (drift monitor, random sample, shadow mode), not only how you train it.
| 16 | R16.1 | coding: bit-packed event format encode/decode | hard (rot 2) | ~4 min | 4 | pipeline_kit BitWriter/BitReader/pack_events/unpack_events (new) |
| 16 | R16.2 | coding: track fit + hit combinatorics | hard (rot 2) | ~4 min (1 fail) | 4 | tmkit.fit_track/best_track (new) |
| 16 | R16.3 | coding: TC verification state machine | hard (rot 2) | ~2 min | 3 | stream_kit.TcVerifier (new) |

## Round 16 (19 Dec 15:49 UTC, stream B) coding rotation 2 — solver `code/r16.py`
**R16.1 (10 pts)** Define a compact zero-suppressed event format for MATCH (7 layers × 16 ch, 14-bit ADC) and write encoder + decoder that survives corruption.
- Answer ‹V›: per event sync 0xEB90 (16) + nhit (8) + time µs (32) + nhit × [layer 4 | strip 4 | adc 14] = 22 bit/hit, byte-align, XOR8. 200 events: 4,866 B vs 46,200 B fixed (×9.5). Bit flip + junk inserted → 198/198 decoded events exact, 3 rejected by checksum, resync by searching next 0xEB90. C#: `ulong` accumulator + shift/mask, `BinaryPrimitives` for header.
**R16.2 (12 pts)** Reconstruct particle direction from 4 DSSD layers (L1, L2 top; L6, L7 bottom; 8 strips × 4 mm; z spacing assumed 0/−1/−6/−7 cm). Two layers have an extra noise hit.
- Answer ‹V›: weighted LSQ line x(z), y(z), σ = pitch/√12 = 1.15 mm; try every one-hit-per-layer combination (product), keep min χ²/ndf (ndf = 2N−4). True hits chosen 97.6 %, zenith error +0.03° ± 1.17° (expected ~1.3° from strip size / 7 cm lever arm). **Fail on 1st try**: generated tracks leaving the 32 mm active area were clipped to edge strips → −3.2° bias, 4.8° rms. Fix: geometric acceptance (track must cross all active areas; real data: missing layer → no hit, not an edge hit).
**R16.3 (8 pts)** Write the ground-side telecommand verification: acceptance in 5 s, execution in 30 s, retries without double execution.
- Answer ‹V›: FSM SENT → ACCEPTED → DONE / REJECTED / FAILED; timeout → resend SAME TC id (onboard dedupes by id, so HV_ON never runs twice); rejection → no retry (operator decides); late/duplicate reports ignored; exec without accept = DONE. Test: {1 DONE, 2 DONE after 2 retries, 3 REJECTED, 4 FAILED after 3 tries}.
- Lesson R16: coding rotation 2 = bit-level formats + corruption tests, physics-aware tests (acceptance, resolution vs pitch/√12), and protocol state machines with idempotent retries.
| 17 | R17.1 | front end: binary CCSDS decode in a Web Worker (DataView, CRC in JS) | hard (cycle 2) | ~4 min | 3 | tm_decoder.html (new) |
| 17 | R17.2 | front end: offline persistence (IndexedDB) | hard | ~2 min (origin trap) | 2 | tm_decoder.html |
| 17 | R17.3 | front end: linked brushing plot → table, UTC + Bangkok time | hard | ~2 min | 2 | tm_decoder.html |

## Round 17 (19 Dec 15:55 UTC) front end cycle 2, hard — `code/tm_decoder.html`, test `code/r17_test.js` (+ `r17_make.py`), shot `out/r17_tm_decoder.png`
**R17.1 (10 pts)** Operators get raw downlink as hex or .bin. Build an offline page that decodes CCSDS packets (APID, seq, CRC-16, gaps, duplicates, HK/science fields) without freezing the UI, and prove it matches the ground software.
- Answer ‹V›: Web Worker built from an inline Blob (works from file://), ArrayBuffer transferred (no copy), DataView big-endian reads, table-driven CRC-16/CCITT-FALSE, per-APID 14-bit seq wrap, dedupe on (APID, seq, body). 10 kB stream (618 packets incl. 1 replay): browser = Python `pipeline_kit.ingest` exactly (2 CRC bad, 3 lost, 1 duplicate), 160 ms. Definition trap: count "packets received" including duplicates on both sides.
**R17.2 (6 pts)** The page must keep the last decoded pass after a browser reload (no server).
- Answer ‹V›: IndexedDB object store `runs`, put on decode, load on start → 500 rows back after reload. Trap: Chromium gives file:// an opaque origin, IndexedDB may be blocked there → serve with `python -m http.server` (or accept no persistence offline); localStorage is too small/synchronous for MBs.
**R17.3 (6 pts)** Link the HK plot and the packet table: select a time range on the plot, table shows only that range; show UTC and Bangkok time.
- Answer ‹V›: canvas mouse-down/up → time range via inverse x-scale → filter rows → re-render (t 10–20 s → 57 rows); double-click reset; CRC-bad/gap markers on the time axis; times printed `HH:MM:SSZ / HH:MM:SS BKK` (UTC+7, no DST in Thailand). Store and compute in UTC, convert only at display.
- Lesson R17: browser tools must agree with the ground software on definitions (what counts as a packet, a gap, a duplicate) — test both on the same bytes.
| 18 | R18.1 | HK anomaly: Poisson CUSUM at 1 ev/s | harder (rot 2) | ~4 min (1 retune) | 4 | tmkit.poisson_cusum (new) |
| 18 | R18.2 | HK anomaly: peer-ratio multichannel drift | harder (rot 2) | ~5 min (2 bugs) | 4 | tmkit.peer_ratio_flags (new, 2 fixes) |
| 18 | R18.3 | HK anomaly: SEP vs noisy layer chi2 | harder (rot 2) | ~1 min | 2 | tmkit.layer_consistency (new) |

## Round 18 (19 Dec 16:03 UTC, stream B) HK anomaly rotation 2 — solver `code/r18.py`, plot `out/r18_cusum.png`
Rate correction (audit): MATCH quiet cosmic-ray trigger rate ≈ 1 ev/s. R11.2 (7.5 ev/s from assumed G and flux) and R13.1 (SEP 7,500 ev/s) used the higher assumed value: scale by ~1/7.5 (quiet ≈ 6 MB/day; conclusions on batching/backpressure unchanged).
**R18.1 (12 pts)** The quiet trigger rate is ~1 ev/s. A 30 % trigger loss starts at t = 3 h. Detect it fast with < 1 false alarm per month.
- Answer ‹V›: at 1 ev/s, 10-s bins hold ~10 counts → Gaussian z is wrong in the tail (P(N=0|10): exact 4.5e-5 vs normal 7.8e-4) and slow: z < −3 fired 1× falsely before the change, first real alarm 2.56 h. Poisson LLR CUSUM S = max(0, S + n ln(λ1/λ0) − (λ1−λ0)Δt): h = 8 → false alarm within 0.1 d; h = 12 → 7.3 min delay, 0 FA in 30 simulated quiet days; h = 15 → 7.8 min. Rule: delay ≈ h / KL(λ1‖λ0) = h/0.05 s.
**R18.2 (10 pts)** 16 SiPM bias currents of one BGO layer follow temperature (lunar day ±10 °C + orbit). One SiPM starts drifting +1 %/day on day 4. Detect it without temperature false alarms.
- Answer ‹V›: absolute z on ch5 swings −4.8…+7.6 from temperature alone (useless). Peer ratio: log X − own training baseline, minus cross-channel median at each time (common mode cancels), 30-min trailing mean, robust z > 6 → flagged after 0.34 d (0.34 % drift), 0 flags on the other 15 ch. **Bugs found**: (1) dividing by the raw cross-channel median → the drifting channel changes median rank and shifts every channel; fix = baseline each channel first. (2) zero-padded `convolve(mode='same')` → edge spikes; fix = trailing mean + warm-up mask.
**R18.3 (6 pts)** Count rate jumps ×10. Real solar particle event or a noisy layer?
- Answer ‹V›: compare per-layer shares to quiet shares, Pearson χ² dof 6: SEP p = 0.68 (shares kept), noisy L3 χ² = 4276, p ≈ 0, largest pull L3. Caveat ‹U›: a soft SEP spectrum also shifts shares toward the upper layers, so use the coincidence-required rate (≥ 2 layers) as the physical rate and single-layer rate as the noise monitor.
- Lesson R18: low counts → Poisson likelihood, not Gaussian z; many identical channels → compare to peers, not to fixed limits; always check edge/warm-up and rank effects in your own detector.
| 19 | R19.1 | detector: 3-line weighted calibration, lin vs quad, energy uncertainty | harder (cycle 2) | ~3 min | 3 | pulse_kit.calib_fit/energy_unc (new) |
| 19 | R19.2 | detector: in-flight MIP (Landau/Moyal) calibration at ~1 trigger/s | harder | ~2 min (1 text fix) | 2 | pulse_kit.fit_moyal (new) |
| 19 | R19.3 | detector: gain vs temperature over lunar orbit, bin-fit-correct | harder | ~2 min | 2 | pulse_kit.temp_gain_correct (new) |

## Round 19 (19 Dec 16:09 UTC) detector signals cycle 2, harder — solver `code/r19.py` (lunar orbit, quiet trigger ~1/s)
**R19.1 (10 pts)** Three alpha lines (Pu-239 5.157, Am-241 5.486, Cm-244 5.805 MeV; energies from memory ‹U› check NNDC) at ADC 2055.2 ± 0.3, 2186.1 ± 0.25, 2313.9 ± 0.4. Fit the calibration, decide linear vs quadratic, and give the energy uncertainty at ADC 2186 and ADC 1000.
- Answer ‹V›: weighted LSQ with effective variance (σ_E = gain·σ_ADC). Linear: gain 0.0025061 MeV/ADC, offset 0.0069 MeV, χ²/dof 1.59/1, AIC 5.59; quadratic has 0 dof (χ² = 0 means nothing), AIC 6.00 → keep linear. σ_E = 0.44 keV at ADC 2186 (inside the lines) but 5.5 keV at ADC 1000 and 8 keV at ADC 400 (extrapolation; quadratic 167 keV). For non-linearity: ≥ 4 lines or a test-pulse scan over full range.
**R19.2 (8 pts)** In lunar orbit the quiet trigger rate is ~1/s, mostly GCR. How do you check the energy scale in flight, and how long does it take?
- Answer ‹V›: use minimum-ionizing particles: energy loss in thin Si follows a Landau (Moyal approx.), MPV ~84 keV for ~300 µm (assumed ‹U›). With 60 % clean MIPs: 30 min → MPV ± 0.28 %, 2 h (one orbit) → ± 0.12 %, 8 h → ± 0.07 % (statistical). Real limit = systematics (temperature, threshold, path length/angle → use track angle or coincidence cut).
**R19.3 (8 pts)** Detector temperature swings ±25 °C over each 117.8-min orbit (assumed) and gain changes −0.2 %/°C. Show the effect and correct it.
- Answer ‹V›: bin MIPs by temperature (8 bins), fit MPV per bin, linear fit position vs T → −0.201 %/°C (true −0.200), rescale each event to T_ref = 10 °C → summed spectrum width 127 → 119.6 ADC (true 120). Onboard alternative: temperature-compensated bias/gain table uplinked from this fit.
- Lesson R19: in flight there's no source; calibration = physics peaks (MIP) + temperature model + uncertainty bands, and never trust a fit with 0 degrees of freedom.
| 20 | R20.1 | pipeline: HK layout change, decoder registry + quarantine | harder (rot 2) | ~3 min | 3 | pipeline_kit.DecoderRegistry (new) |
| 20 | R20.2 | pipeline: completeness + release gate SQL | harder (rot 2) | ~3 min | 4 | sql_kit COMPLETENESS_SQL/RELEASE_GATE_SQL (new) |
| 20 | R20.3 | pipeline: lineage SQL L2→L1→calib | harder (rot 2) | ~2 min | 3 | sql_kit LINEAGE_SQL (new) |

## Round 20 (19 Dec 16:17 UTC, stream B) pipeline rotation 2 — solver `code/r20.py`
**R20.1 (8 pts)** A payload firmware update adds two HK fields (same APID). Old and new packets both arrive (re-deliveries). Decode both and don't lose anything unknown.
- Answer ‹V›: layout id byte in the data field (ask for it in the ICD; else OBT effective-from table); registry keyed (apid, layout) → struct format + field names + scale. Unknown layout or wrong length → quarantine table (raw hex + reason), re-decode later. Test: 6 decoded (layouts 1, 2: HV 100.0 V, T 21.6 °C), 2 quarantined ('unknown layout 3', 'length 5 != 9').
**R20.2 (12 pts)** Science packets ~1/s (quiet trigger ≈ 1 ev/s). Some passes arrive days late. Decide each day whether daily L2 can be released.
- Answer ‹V›: completeness per APID per day = received / (max useq − min useq + 1) with an unwrapped seq (epoch × 16384 + seq). Normal 99.8 %; day 3 science 96.0 % (missed pass). Gate: release if all APIDs ≥ 99 %; else hold; after 7 days release flagged + reprocess when late data come (version bump). On 03-05: day 3 hold; on 03-12: release_flagged. Caveat: losses at the day edges are invisible to the span → use the previous day's last seq as the start.
**R20.3 (10 pts)** Calibration v3 for strip 7 was wrong between t0 and t1. Which published products must be corrected?
- Answer ‹V›: provenance tables l1.calib_id, l2_inputs(l2_id, l1_id); one query joins bad calib → L1 → L2: flux_day1 (78 bad inputs) and flux_day2 (31), both published → reprocess + erratum. Same idea in a data catalogue (software version, L0 file hash, calib version per product).
- Lesson R20: rotation-2 pipeline marks = change over time (firmware layouts, late data, wrong calib) handled by versioning, quarantine, completeness gates and lineage, not by deleting or overwriting.
| 21 | R21.1 | spacecraft: LLO 28-day propagation, J2 + Earth third body | harder (cycle 2) | ~4 min (1 wrong expectation) | 3 | gnc_kit.propagate_lunar, periapsis_alt_series (new) |
| 21 | R21.2 | spacecraft: X-band Doppler + rate over a lunar orbit, light-time tagging | harder | ~2 min | 2 | gnc_kit.doppler_profile (new) |
| 21 | R21.3 | spacecraft: slew time, rate limit, wheel saturation, no magnetorquers | harder | ~2 min | 2 | gnc_kit.slew_time_bang_bang, wheel_saturation_time (new) |

## Round 21 (19 Dec 16:23 UTC) spacecraft basics cycle 2, lunar orbit — solver `code/r21.py`
**R21.1 (10 pts)** A 100 km circular polar lunar orbit. Propagate 28 days with (a) two-body, (b) + lunar J2 (2.03e-4, from memory ‹U›), (c) + Earth third body. How does periapsis change, and what does that tell you about orbit maintenance?
- Answer ‹V computed›: two-body 100.0 → 100.0 km; +J2 99.6 (osculating); +J2+Earth min 99.5 km. So J2 + point-mass Earth move periapsis < 1 km/month: they are NOT why low lunar orbits decay. My first expectation (Earth pumps eccentricity fast) was wrong. Real LLO decay is driven by mascons (high-degree lunar gravity, GRAIL-type models) → station-keeping manoeuvres ‹U frequency›. Exam point: state model fidelity and which perturbation dominates.
**R21.2 (8 pts)** X-band 8.45 GHz downlink from that orbit. Doppler range and rate over one orbit; light time; how to time-tag detector events.
- Answer ‹V›: v = 1.634 km/s → ±46.0 kHz, max rate 40.9 Hz/s when the orbit plane contains the Earth line (receiver PLL must track); + Moon's ±~0.05 km/s radial motion and Earth rotation (not modelled). Light time 1.282 s mean (1.212–1.353 s). Science times come from OBT→UTC correlation, never ground receive time.
**R21.3 (8 pts)** I = 25 kg m², wheel torque 10 mNm, rate limit 1 °/s (assumed). Slew times for 10/90/180°. A 0.4 Nms wheel sees a 2 µNm secular torque: saturation time and how to desaturate at the Moon.
- Answer ‹V›: bang-bang t = 2√(θI/T): 41.8 / 125.3 / 177.2 s; with 1 °/s limit 41.8 / 133.6 / 223.6 s (trapezoid t = θ/ω + ωI/T). Saturation 0.4/2e-6 = 2.3 days → thruster desaturation (Moon has no global magnetic field, so magnetorquers don't work).
- Lesson R21: "LEO habits" fail at the Moon: no SAA, no magnetorquers, no GPS, mascons dominate orbit decay, Doppler/light time matter for timing.

## Audit note 3 (20 Dec 00:50 Bangkok, audit thread) — red-team of R15–R21
- Re-computed ✓: R18.1 KL 0.0503/s; R19.1 line energies (Pu-239 5.157 ‹V› LSENS; Am-241 5.486 ‹V›; Cm-244 5.805 ‹S›); R21.1 lunar J2 2.03e-4 ‹S›, mascons drive LLO decay ‹S›; R21.2 ±46.0 kHz, 40.9 Hz/s, light time 1.212–1.353 s; R21.3 slews 41.8/125.3/177.2 s, saturation 2.3 d, no magnetorquers at Moon ✓; R15.2 α 3 % ≈ ICRC rate ratio 0.001/0.034 ✓; R17.3 Bangkok UTC+7 no DST ✓.
- R16.1 fix ‹V› [p-asr2026-full]: MATCH is NOT "7 layers × 16 ch, 14-bit". Real: 4 DSSD layers × 16 ch, 14-bit ADC + 3 BGO layers × 4 ch (16 SiPM summed), 12-bit ADC → 76 ch. Format idea still fine; say "4-bit layer + 4-bit channel + 14-bit ADC (BGO uses 12 of 14)".
- R19.2 fix: MPV ~84 keV is for ~300 µm Si. MATCH DSSD is 600 µm ‹V› [p-icrc-match-full] → MIP MPV ≈ 170–180 keV (≈0.29 keV/µm, from Landau theory ‹S›). Statistics-vs-time conclusion unchanged.
- R19.3: 117.8 min = 100 km orbit; MATCH ~200 km → 127.5 min. Assumed value, fine as drill.
| 22 | R22.1 | architecture: end-to-end availability, where to add redundancy | harder (cycle 3) | ~3 min | 2 | design_kit.availability (new) |
| 22 | R22.2 | architecture: ingest worker sizing after pass dump (Erlang C) | harder | ~2 min | 2 | design_kit.erlang_c, workers_for_wait (new) |
| 22 | R22.3 | architecture: security zones TM in / TC out / science users | harder | ~2 min | 2 | reuses mermaid_eam |

## Round 22 (19 Dec 17:40 UTC) architecture cycle 3, harder — solver `code/r22.py` (lunar orbit, quiet trigger ~1/s)
**R22.1 (10 pts)** Ground chain: partner delivery 98 %, ingest 99.5 %, queue 99.9 %, DB 99.9 %, app 99 % (all assumed). End-to-end availability? Budget allows two improvements: which?
- Answer ‹V computed›: series product = 96.34 % (≈ 13 data-days/yr at risk). 2× ingest → 96.82 %, 2× app → 97.31 %, replay/re-request at delivery (cuts its loss 10×) → 98.11 %, all → 99.59 %. Fix the weakest link (external delivery: re-request + immutable L0) before buying servers; an app outage loses VIEW, not data, if the design stores first and displays second.
**R22.2 (8 pts)** A pass dump arrives at 2 Mbit/s in 1 kB packets (244 pkt/s); service time 2 or 5 ms/packet. Workers for mean queue wait ≤ 50 ms? Quiet live rate?
- Answer ‹V›: M/M/c (Erlang C): 2 ms → 1 worker (ρ 49 %, Wq 1.9 ms); 5 ms → 2 workers (ρ 61 %, Wq 3.0 ms). Quiet live ~0.05 pkt/s (1 trigger/s × 30 B + 200 bit/s HK, assumed) → size for dumps and SEP bursts, not the quiet rate; durable queue absorbs the rest. Keep ρ < ~70 % for headroom.
**R22.3 (8 pts)** Draw security zones for TM in, TC out and science users; list the rules.
- Answer: Mermaid from `mermaid_eam` (station → DMZ → one-way diode → ops zone → pull-replicated science zone → public portal; separate TC gateway with 2-person approval + signed TC). Rules: no inbound from science/web to ops, TC path separate, scan+checksum in DMZ, immutable L0 (WORM) against ransomware, MFA/least privilege/vault/separate audit log. (OT/IT segmentation, same idea as IEC 62443 zones and conduits ‹U: standard named from memory›.)
- Lesson R22: harder architecture marks = numbers for availability and capacity + a security boundary, not more boxes.
| 23 | R23.1 | DB: retention DELETE vs DROP partition | hard (cycle 3) | ~3 min | 3 | measured only |
| 23 | R23.2 | DB: resolution router + stitched query | hard (cycle 3) | ~3 min | 4 | sql_kit pick_resolution, STITCH_SQL (new; 1d level added) |
| 23 | R23.3 | DB: event index choice + partial index | hard (cycle 3) | ~3 min | 4 | measured with sql_kit.timed/explain |

## Round 23 (19 Dec 17:43 UTC, stream B) database cycle 3 — solver `code/r23.py`
**R23.1 (8 pts)** HK retention is 90 days raw. The nightly `DELETE … WHERE t < now−90d` is slow and the disk never shrinks. Why, and fix.
- Answer ‹V›: 648 k rows: DELETE 10 days 86 ms and file stays 23.1 MB (free pages kept); VACUUM 119 ms → 14.8 MB (locks DB, rewrites file). Daily partitions: DROP 10 = 10.5 ms (×8), space freed at once. PG: declarative partitioning / Timescale `drop_chunks`; never bulk DELETE time-series.
**R23.2 (10 pts)** The dashboard plots any range from 10 min to 1 year and must stay ≤ 2000 points, and show the last minutes even though the rollup job runs every 10 min.
- Answer ‹V›: router: 600 s → raw, 1 d → 1-min, 30 d → 1-h, 1 y → 1-day (1-h gives 8760 > 2000; added hk_1d level). Stitch: closed minutes from rollup UNION ALL open tail aggregated from raw (cut = last refresh) → 180 min, 172 rollup + 8 raw, max diff 0 vs raw truth; rollup-only would hide the last 8 min.
**R23.3 (12 pts)** Science events at ~1 ev/s (2 years ≈ 63 M rows). Typical query: layer = L, time window 1 day, energy 50–100 MeV. Choose indexes.
- Answer ‹V› (1 M rows): no index 43.8 ms SCAN; (t) 7.6 ms; (layer, t) 4.0 ms; covering (layer, t, energy) 0.45 ms (×98 vs none, ×17 vs (t)). Rule: equality column first, then range, then columns the query reads. Rare class: partial index `ON ev(t) WHERE pid = 2` (1 % alpha) 0.04 ms, tiny. At 63 M: partition by month + BRIN(t) in PG.
- Lesson R23: DB cycle 3 = measure (EXPLAIN + ms), lifecycle (drop partitions), serving (resolution router + stitched freshness), and index column order.
| 24 | R24.1 | back end: API v1→v2 breaking-change check (response vs request) | harder (cycle 3) | ~3 min (1 fix) | 3 | stream_kit.schema_compat (new; direction added) |
| 24 | R24.2 | back end: idempotency keys under retry storms | harder | ~2 min | 2 | stream_kit.IdempotentIngest (new) |
| 24 | R24.3 | back end: circuit breaker + jittered backoff vs naive retry | harder | ~2 min | 2 | stream_kit.CircuitBreaker, backoff_delays (new) |

## Round 24 (19 Dec 17:50 UTC) back end cycle 3, harder — solver `code/r24.py`
**R24.1 (8 pts)** The telemetry API must change: add a quality flag, rename `value`→`val`, send `t` as unix int, make `unit` required, add required `calib_version`. Which changes break the dashboard (reads GET responses) and the partner upload scripts (POST requests)? How do you ship them?
- Answer ‹V›: direction matters. Responses: rename and type change break; added fields (even always present) are safe. Requests: rename, type change, optional→required, new required field break; optional added field safe. Breaking → `/v2`, keep `/v1` ≥ 1 release with Deprecation/Sunset headers, contract tests for both in CI. Drill fix: first version of the checker ignored direction.
**R24.2 (8 pts)** Partner scripts retry POST /ingest when ACKs are lost over a flaky link. Guarantee each batch is stored once.
- Answer ‹V›: Idempotency-Key (deterministic, e.g. file name + checksum), stored with body hash and response in the SAME transaction as the rows; replay returns the stored 201; same key + different body → 422. 278 POSTs for 100 batches → exactly 1000 rows. Keep keys with a TTL (e.g. 7 d).
**R24.3 (8 pts)** The partner delivery API is down for 5 minutes. Your poller retries every 0.5 s. What's wrong and what do you build?
- Answer ‹V›: naive polling hits the failing service 600 times in the outage (and every client does it together). Circuit breaker (open after 5 failures, half-open trial every 30 s) → 14 calls, recovery 2 s after the outage ends; plus exponential backoff with full jitter (0.4, 0.8, 0.8, 1.0, 4.1, 6.5 s …) to avoid a thundering herd. Alert on breaker "open" state.
- Lesson R24: back-end answers at senior level = contracts (versioning), exactly-once effects (idempotency), and failure isolation (breaker, backoff, bulkheads).
| 25 | R25.1 | front end: low-rate adaptive bins + Poisson band | hard (cycle 3) | ~3 min | 3 | fe_kit.js adaptiveRate/poissonCI (new) |
| 25 | R25.2 | front end: LTTB downsampling | hard (cycle 3) | ~2 min | 3 | fe_kit.js lttb (new) |
| 25 | R25.3 | front end: alarm flood UI model | hard (cycle 3) | ~2 min | 3 | fe_kit.js AlarmView (new) |

## Round 25 (19 Dec 17:58 UTC, stream B) front end cycle 3 — new `code/fe_kit.js`, test `code/r25_test.js` (node)
**R25.1 (10 pts)** The quiet trigger rate is ~1 ev/s. The live rate plot with 1-s bins looks like noise. Redesign it so a 30 % drop is visible, with honest error bars.
- Answer ‹V›: 1-s bins: 1567/3600 empty. Adaptive bins (grow until N ≥ 100 or 600 s) + Poisson 68 % interval (Gehrels approx; n=100 → 90.0–110.6): 31 bins, rate 0.98 → 0.72 /s visible, band ±11 %. Show bin width on the x-axis (steps, not points); pair with the Poisson CUSUM alarm (R18.1) for detection.
**R25.2 (8 pts)** Plot 200 k HK samples in a 2000-pixel chart without hiding a single-sample spike (SEU).
- Answer ‹V›: LTTB (Largest-Triangle-Three-Buckets) keeps max 8.00 (spike); stride subsampling every 100 shows max 1.02 (spike lost). Min-max decimation (stream_kit.minmax_decimate) also keeps it; LTTB looks closer to the line shape. Do it server-side for big ranges, client-side for live.
**R25.3 (10 pts)** A chattering strip raises 400 alarms in 200 s and hides a critical HV trip. Design the alarm list + pop-ups.
- Answer ‹V›: dedupe by (channel, rule) within 300 s → 1 row with count 400; sort unacked → severity → most recent → HV_L2 critical on top; acked strip7 to the bottom; pop-ups max 3, non-critical rate-limited to 1/10 s (383 suppressed), critical always shown. Plus shelving (R4.3) for known-bad strip.
- Lesson R25: front-end cycle 3 = statistics-aware display (low counts, error bands), downsampling that keeps extremes, and alarm UX that protects the critical one from the flood.
| 26 | R26.1 | AI: conformal prediction band, heteroscedastic HK | harder (cycle 3) | ~3 min | 3 | ai_edge_kit.conformal_threshold (new) |
| 26 | R26.2 | AI: fault isolation PCA vs RBC vs conditional, isolatable size | harder | ~5 min (hypothesis failed, reframed) | 4 | ai_edge_kit.isolate_fault (new, 3 methods) |
| 26 | R26.3 | AI: Bayesian online changepoint on 1 trigger/s counts | harder | ~2 min | 2 | ai_edge_kit.bocpd_poisson (new) |

## Round 26 (19 Dec 18:04 UTC) AI algorithms cycle 3, harder — solver `code/r26.py` (lunar orbit, ~1 trigger/s)
**R26.1 (8 pts)** An orbit-profile model predicts detector temperature; noise is ±0.05 °C in eclipse and ±0.4 °C in sunlight (assumed). Build an anomaly band with guaranteed ~99.9 % coverage that still catches a 0.5 °C fault in eclipse.
- Answer ‹V›: Gaussian global-σ band: coverage only 99.10 % (tails are not Gaussian) and ±0.99 °C in eclipse → misses 0.5 °C. Split conformal on |residual| (finite-sample quantile ⌈(n+1)(1−α)⌉): 100 % coverage but ±1.28 °C. Conformal on residual / phase scale (normalised): 99.97 % coverage and ±0.16 °C in eclipse → fault caught. Lesson: calibrate the band per regime; conformal gives the coverage guarantee without a distribution assumption (needs exchangeable calibration data).
**R26.2 (8 pts)** A multichannel (PCA) detector alarms. Which channel is faulty? Compare PCA contribution, reconstruction-based contribution (RBC) and conditional (predict each channel from the others).
- Answer ‹V›: my hypothesis "PCA contribution smears, others fix it" did NOT reproduce here: all three tie (2 distinct factors: 78–80 % at 0.2σ bias, ~100 % at 0.4σ; one dominant factor: 35–38 % at 0.2σ, 57 % at 0.4σ, 95–98 % at 0.8σ). Real answer: isolation accuracy is set by fault size vs residual noise and channel redundancy → quote an "isolatable fault size", then confirm with per-channel tests or redundant sensors. (Smearing does appear in some data, e.g. B5 blueprint; RBC is the standard fix ‹U: Alcala & Qin 2009 from memory›.)
**R26.3 (8 pts)** Quiet trigger ~1/s in 10-s bins; the rate drops 30 % at an unknown time to an unknown new level. Detect without tuning to the new rate.
- Answer ‹V›: Bayesian online changepoint (Adams & MacKay 2007), Poisson likelihood with Gamma prior, hazard 1/500 bins: run length resets at bin 328 (true 300) → 280 s delay, 0 false resets before. Unlike CUSUM (R18.1) it needs no post-change rate; cost O(run length) per bin (truncate at 600).
- Lesson R26: say what failed. A tested negative result ("methods tie, fault size dominates") is a stronger exam answer than a textbook claim.
| 27 | R27.1 | coding: integer log-binned histogram | hard (cycle 3) | ~3 min | 3 | onboard_kit.log_bin_int/log_bin_edges (new module) |
| 27 | R27.2 | coding: 2-clock-domain event builder | hard (cycle 3) | ~5 min (1 fail) | 4 | onboard_kit.unwrap_counter/match_clock_domains |
| 27 | R27.3 | coding: golden vs fast trigger model | hard (cycle 3) | ~3 min | 4 | onboard_kit.trigger_golden/trigger_fast |

## Round 27 (19 Dec 18:12 UTC, stream B) coding cycle 3 — solver `code/r27.py`, new `code/onboard_kit.py`
**R27.1 (8 pts)** In Flux mode MATCH sends histograms, not events. Bin 14-bit ADC values on a log scale with integer operations only.
- Answer ‹V›: bin = (MSB index << 3) | 3 bits below the MSB (CLZ / priority encoder + shift + mask). 8 bins per octave, 12.5 % width, 112 bins (224 B with 16-bit counts) vs 16384 linear (32 kB). 100 % of 200 k ADC values fall inside their bin's edges. Examples: 8→24, 100→52, 16383→111.
**R27.2 (12 pts)** DSSD events carry a 32-bit 40 MHz counter (wraps every 107 s); BGO events carry their own clock (3.2 s offset, 50 ppm drift, 50 ns jitter, 5 % missing, 200 noise events). Build matched events.
- Answer ‹V›: unwrap (36 wraps); coarse offset = peak of ALL pairwise differences within ±10 s over the first 300 events; then fit tb = a·ta + b on a span that doubles each step with a shrinking window; final two-pointer match ±2 µs → offset 3.217000 s, drift 50.00 ppm, 3799/3799 matched, 0 wrong. **Fail on 1st try**: nearest-neighbour differences find nothing when the offset (3.2 s) is larger than the event spacing (1 s).
**R27.3 (10 pts)** Write a reference (golden) model of the coincidence trigger (top AND bottom AND BGO within 4 clocks, 80-clock dead time) and a fast version; prove they agree.
- Answer ‹V›: clock-by-clock loop = what the VHDL testbench compares against; numpy version (last-pulse accumulate + sparse dead-time pass) → 413 vs 413 triggers, identical indices on 4 M clocks with 200 kHz noise singles. Accidental estimate 3·R³·τ² ≈ 24 per 0.1 s ‹U› (order of magnitude; window/clearing details change it; 13 extra seen). At quiet ~1 ev/s, accidentals are negligible.
- Lesson R27: cycle-3 coding = integer/bit-level thinking for onboard, robust matching when assumptions (spacing > offset) fail, and golden-model vs optimized-model equivalence tests.
| 28 | R28.1 | telemetry: variable cadence + occultation gaps, per-second jump detector, gap-broken plot | harder (cycle 3) | ~4 min (2 threshold fixes) | 3 | tmkit.rate_jump_flags, plot_gappy (new) |
| 28 | R28.2 | telemetry: mode-aware limits (MATCH modes) + settle time | harder | ~2 min | 2 | tmkit.mode_limit_flags (new) |
| 28 | R28.3 | telemetry: orbit-folded heatmap reveals slow warming | harder | ~3 min (1 data fix) | 2 | tmkit.orbit_fold (new) |

## Round 28 (19 Dec 18:18 UTC) telemetry plotting + anomaly cycle 3, harder — solver `code/r28.py`, plots `out/r28_gappy.png`, `out/r28_fold.png`
**R28.1 (8 pts)** 12 h of detector temperature: 1 s cadence in Observation, 10 s in Standby, no data during Earth occultation (~20 % of each 117.8-min orbit, assumed). Your jump detector fires at every gap. Fix the detector and the plot.
- Answer ‹V›: compare in units per SECOND and do not compare across gaps: |ΔT/Δt| > 0.5 °C/s only when Δt ≤ 15 s → 0 flags; naive per-sample "6 × median |ΔT|" → 8 flags, 6 of them at occultation gaps. Plot with line breaks at gaps (insert NaN) instead of drawing straight lines across occultation. Threshold must exceed both physics (orbit slope ≈ 0.01 °C/s) and the 1-s noise difference (4σ).
**R28.2 (8 pts)** Payload current differs by mode (MATCH modes: Storage, Standby, Calibration, Observation, Flux, Baseline ‹V S10›). One limit set raises alarms at every mode change. Design the check.
- Answer ‹V›: limit table per mode (Observation 0.75–0.85 A, Standby 0.30–0.40, Calibration 1.0–1.2; assumed) + 20 s settle time after each mode change → 1 event = the real +80 mA fault (100 % of its samples); flat limits → 3 events (mode changes, false). Mode must come from the HK status word, not inferred.
**R28.3 (8 pts)** A +0.3 °C/h warming starts after 4 h but is invisible under the ±12 °C orbit swing. Show it.
- Answer ‹V›: superposed-epoch / orbit-fold matrix (orbit # × phase bin) minus the first 2 orbits → offsets 0, 0, 0.25, 0.84, 1.43, 2.02, 2.35 °C; visible from orbit 3 (onset at orbit 2.0). White columns = occultation (no data, not zero).
- Lesson R28: in lunar orbit the data are gappy and mode-dependent: always normalise by Δt, condition limits on mode, and remove the orbit cycle before looking for trends.
| 29 | R29.1 | signals: Poisson ML vs Neyman chi2 low counts | harder (cycle 3) | ~3 min | 4 | pulse_kit.fit_peak_poisson/fit_peak_neyman (new) |
| 29 | R29.2 | signals: background under peak on steep continuum | harder (cycle 3) | ~6 min (1 fail) | 4 | pulse_kit.snip_background (new, smooth added) |
| 29 | R29.3 | signals: SiPM saturation fit + desaturation | harder (cycle 3) | ~2 min | 3 | pulse_kit.sipm_saturation/sipm_desaturate (new) |

## Round 29 (19 Dec 18:27 UTC, stream B) detector signals + peak fitting cycle 3 — solver `code/r29.py`
**R29.1 (10 pts)** At ~1 trigger/s an in-flight calibration peak has only ~150 counts in 100 bins (most bins 0–3 counts). Fit it without bias.
- Answer ‹V› (300 toys): binned Poisson ML (Cash, minimise Σ m − n ln m): area 149.9 (true 150), σ 40.0 keV (true 40), bg 0.30. Neyman χ² (σ = √n, empty bins dropped): area 119.8 (−20 %), σ 34.9 keV, bg 1.08 (×3.6). Both get μ right. One fit: μ = 5.4880 ± 0.0029 MeV (≈ σ/√N). Rule: < ~10 counts/bin → likelihood, not least squares (or unbinned ML).
**R29.2 (10 pts)** A 5000-count line sits on a steep exponential continuum (×7 over 120 channels). Get its net area.
- Answer ‹V›: straight-line sidebands 3273 (−1727, line sits above a convex curve); SNIP (24 iters) +5425 raw, +1843 with 13-bin smoothing (bg low ~1.4 %/bin: min-clipping follows downward Poisson fluctuations and curvature); local fit Gaussian + exponential over ±60 ch: 5056 ± 378 ✓. Rule: SNIP for display/peak search; areas from a local model fit with a justified background shape. **Fail on 1st try**: assumed SNIP unbiased.
**R29.3 (8 pts)** BGO light is read by SiPMs; big alpha/HZE signals saturate. Model and correct it.
- Answer ‹V›: fired = N(1 − e^(−npe/N)); fit N from LED/calibration points → 14455 ± 216 (true 14400, 50 µm cells on 6 mm assumed ‹U›); at 25 k pe only 11770 cells fire (−53 %); a linear calib from low points reads 12.7 k pe. Desaturate npe = −N ln(1 − fired/N): errors within ±4 %; flag fired > 0.9 N (log diverges). Also cell recovery time matters for long BGO pulses (300 ns) ‹U›.
- Lesson R29: low counts → likelihood; background shape must be justified (SNIP is not an area tool); nonlinear sensors need a physical model + saturation flag.
| 30 | R30.1 | pipeline: content-hash DAG, minimal rebuild after calib/code change | harder (cycle 3) | ~2 min | 2 | pipeline_kit.dag_rebuild (new) |
| 30 | R30.2 | pipeline: partner drop folder, manifest + .done, partial/corrupt/unlisted | harder | ~2 min | 2 | pipeline_kit.scan_dropbox (new) |
| 30 | R30.3 | pipeline: L1 Parquet layout, small files vs day partitions, pruning | harder | ~3 min | 3 | uses pyarrow (pip install pyarrow) |

## Round 30 (19 Dec 18:33 UTC) pipeline design cycle 3, harder — solver `code/r30.py` (needs `pip install pyarrow` for R30.3)
**R30.1 (8 pts)** Products: L1_hk(L0_hk, hk_calib), L1_events(L0_sci, strip_calib, pedestal), L2_spectrum(L1_events, code), L2_rates(L1_events, L1_hk), L3_quicklook(L2_spectrum, L2_rates), L3_hk_trend(L1_hk). A new strip calibration arrives; later the spectrum code changes. What do you rebuild, and how does the pipeline know?
- Answer ‹V›: DAG + content hashes (hash of inputs' hashes, not file mtimes): strip calib → L1_events, L2_spectrum, L2_rates, L3_quicklook (not L1_hk, not L3_hk_trend); code change → L2_spectrum, L3_quicklook. Record the hashes per product (provenance, links to R20.3 lineage). Tools: Make/Snakemake/Airflow/Dagster ‹G›.
**R30.2 (6 pts)** Partner (e.g. CNSA delivery) drops pass files into an SFTP folder. Some are still uploading, one was corrupted, one isn't in the manifest. Ingest safely.
- Answer ‹V›: accept a file only with `.done` marker AND manifest size + SHA-256 match → ok 000/002/004, partial 003 (wait), bad 001 (re-request), unlisted stray (quarantine). Writer side: upload as `.tmp`, atomic rename, then `.done`.
**R30.3 (8 pts)** 30 days of L1 events at ~1 trigger/s (2.6 M rows). File layout for analysis queries like "layer 2 on day 17"?
- Answer ‹V›: Parquet (columnar, typed int8/int16, compressed): 32 MB vs ~83 MB CSV (assumed). One file per pass = 360 small files, query 67 ms; compacted + partitioned by day (hive `day=17/`) = 30 partitions, query 4 ms (partition pruning + fewer file opens), same 21 575 rows. Rule: target ~100 MB–1 GB files, compact small pass files daily, partition by time, sort by layer/strip inside.
- Lesson R30: pipeline marks = what is rebuilt when inputs change (provenance), how partial deliveries are rejected, and data layout for the queries scientists actually run.
| 31 | R31.1 | spacecraft: Moon blockage vs telescope FOV | harder (cycle 3) | ~2 min | 3 | gnc_kit.body_blockage/cone_inside_disk (new) |
| 31 | R31.2 | spacecraft: gyro + star tracker Kalman | harder (cycle 3) | ~5 min (1 mistune) | 4 | gnc_kit.gyro_st_kalman (new) |
| 31 | R31.3 | spacecraft: pitch angle via attitude quaternion | harder (cycle 3) | ~2 min | 3 | gnc_kit.pitch_angle (new) |

## Round 31 (19 Dec 18:41 UTC, stream B) spacecraft basics cycle 3 — solver `code/r31.py`
**R31.1 (8 pts)** MATCH is up–down symmetric: L1/L2 face away from the Moon, L6/L7 face the Moon. At ~200 km, what does each end see?
- Answer ‹V calc, geometry ‹U››: Moon half-angle asin(R/(R+h)) = 63.7°, blocks 28 % of the sky (34 % at 100 km, 2 % at 5000 km). Telescope cone ≈ atan(√2·32 mm / 70 mm) = 32.9° (spacing assumed) → bottom cone is fully on the Moon even with 30° nadir error → bottom = lunar albedo/backscatter particles; top = open sky (GCR/SEP). Up/down separation by ToF/dE ordering is needed to tell them apart.
**R31.2 (12 pts)** Gyro with 1°/h bias + 1 Hz star tracker (10″). Estimate attitude; what happens in a 10-min star-tracker outage (Sun/Moon in its FOV)?
- Answer ‹V›: Kalman state [angle, gyro bias], propagate with gyro at 10 Hz, update with ST. Tuned (q_angle = (σ_gyro·dt)², q_bias ≈ 0): bias 1.00″/s, steady error 5.8″ rms, after 10-min outage 10.1″; gyro only: 3603″ (1.0°) after 1 h. **Mis-tuned first try** (generic Q): bias 0.37, 613″ outage error → Q must come from sensor specs.
**R31.3 (8 pts)** Convert MATCH track directions to pitch angles relative to the interplanetary magnetic field.
- Answer ‹V›: v_inertial = q ⊗ v_body ⊗ q*, pitch = acos(v·B/|v||B|). Check: body +x, 90° yaw → inertial +y: pitch 0 to B = +y, 90 to B = +x. Narrow FOV samples a pitch-angle band that moves with attitude → store attitude (per second) with events; frames: body → orbiter → selenocentric/J2000 (SPICE kernels) ‹U›.
- Lesson R31: spacecraft cycle 3 = geometry the instrument actually sees, sensor fusion tuned from specs, and frames/attitude metadata needed for science products.
| 32 | R32.1 | architecture: onboard processing vs raw downlink (power + link), quiet vs SEP | harder (cycle 4) | ~2 min | 2 | design_kit.onboard_tradeoff (new) |
| 32 | R32.2 | architecture: ADR weighted matrix + sensitivity (flip points) | harder | ~2 min | 2 | design_kit.decision_matrix (new) |
| 32 | R32.3 | architecture: Moon→dashboard latency Monte Carlo P50/P95/P99 | harder | ~2 min | 2 | design_kit.latency_mc (new) |

## Round 32 (19 Dec 18:47 UTC) architecture cycle 4, harder — solver `code/r32.py` (lunar orbit, ~1 trigger/s)
**R32.1 (8 pts)** 64-byte events, 32 kbit/s link, onboard reduction to 2 % (histograms), compute 0.2 mJ/event, transmit 1 µJ/bit (all assumed). Quiet (1/s) vs SEP (×1000): process onboard or send raw?
- Answer ‹V computed›: quiet raw 0.5 kbit/s = 1.6 % of link, 0.5 mW → send raw (full science). SEP raw 512 kbit/s = 1600 % of link → must reduce onboard (10 kbit/s, 32 %, ~210 mW). The link, not power, forces the decision → mode switch (MATCH Flux mode is this idea ‹V S10›).
**R32.2 (8 pts)** Write an ADR choosing the time-series store (TimescaleDB / InfluxDB / Parquet+DuckDB) with a weighted matrix, and show how robust it is.
- Answer ‹V›: scores 4.50 Parquet+DuckDB, 4.08 Timescale, 3.08 Influx (weights assumed: SQL 3, skills 3, compression 2, event scale 2, cost 1, offline 1). Sensitivity: winner flips to Timescale only if the SQL weight triples → decision is fairly robust; the realistic answer is hybrid (Timescale for live HK/alerts, Parquet+DuckDB for event archive). Record flip points in the ADR.
**R32.3 (8 pts)** Latency from a particle hit at the Moon to the scientist's dashboard: give P50/P95, not a single number.
- Answer ‹V MC, inputs assumed›: stages = wait for Earth visibility (20 % of events), light time 1.28 s, station→partner delivery (lognormal, median 30 min), ingest+calibrate (~25 s), refresh (≤ 5 s). Total P50 37 min, P95 134 min, P99 212 min, dominated by partner delivery → promise "P95 < 3 h", and spend effort on the delivery agreement, not on faster code.
- Lesson R32: senior architecture answers quantify trade-offs (power vs link, robustness of a choice, latency percentiles) and name the dominant term.
| 33 | R33.1 | DB: WAL vs rollback journal concurrency | harder (cycle 4) | ~3 min | 3 | measured only |
| 33 | R33.2 | DB: as-of join events→attitude | harder (cycle 4) | ~3 min | 4 | sql_kit.ASOF_SQL (new) |
| 33 | R33.3 | DB: rolling z-score in SQL | harder (cycle 4) | ~2 min | 3 | sql_kit.ROLLING_Z_SQL (new) |

## Round 33 (19 Dec 18:55 UTC, stream B) database cycle 4 — solver `code/r33.py`
**R33.1 (8 pts)** The ingest process writes while 3 dashboard users query the same SQLite file. Users see stalls. Fix.
- Answer ‹V›: 2-s test, writer txn 2000 rows + 20 ms: rollback journal 435 reader queries, p95 30.9 ms; WAL 576 queries (+32 %), p95 15.6 ms; no "database is locked" in either at this load (writer holds RESERVED, readers block only during commit). WAL: readers read the last committed snapshot while the writer appends; still 1 writer at a time → single ingest process + `busy_timeout`. PG: MVCC; for many writers move to PG.
**R33.2 (10 pts)** Each science event (~1 ev/s) needs the attitude valid at its time (attitude at 1 Hz, 2 % gaps). Write the join.
- Answer ‹V›: as-of join = latest att.t ≤ e.t (correlated subquery ORDER BY t DESC LIMIT 1; PG `CROSS JOIN LATERAL`; DuckDB `ASOF JOIN`). Without index: 606 events in 1479 ms (scan per event); with INDEX att(t): 86 000 events in 135 ms (×1500 per event). Attitude age p99 1.48 s, max 2.85 s → store age and flag > 2 s (or interpolate quaternions with slerp between neighbours).
**R33.3 (8 pts)** Compute a rolling 60-sample z-score alarm in the database, not in Python.
- Answer ‹V›: `AVG(v)`, `AVG(v*v)`, `COUNT(*)` OVER (PARTITION BY channel ORDER BY t ROWS BETWEEN 60 PRECEDING AND 1 PRECEDING) → z = (v − m)/√(m2 − m²); exclude current row, require n = 60. Flags t = 1200 (z 19.0) and 3300 (−20.3), identical to pandas shift(1).rolling(60). 4 ms for 5000 rows. Caveat: m2 − m² loses precision for large offsets → subtract a channel baseline first.
- Lesson R33: DB cycle 4 = concurrency mode, time-alignment joins with the right index, and analytics pushed into SQL window functions (with numerical caveats).
| 34 | R34.1 | back end: lost update between operators, version/ETag + If-Match → 412 | harder (cycle 4) | ~2 min | 2 | stream_kit.AlertStore (new) |
| 34 | R34.2 | back end: transactional outbox, crash before commit / after publish | harder | ~2 min | 3 | stream_kit.Outbox (new) |
| 34 | R34.3 | back end: role + embargo access (team / partner / public) | harder | ~2 min | 2 | stream_kit.EMBARGO_SQL (new) |

## Round 34 (19 Dec 19:01 UTC) back end cycle 4, harder — solver `code/r34.py`
**R34.1 (8 pts)** Two operators open the same alert. A acknowledges ("known heater cycle"), B, on a stale screen, shelves it for 1 h. What goes wrong and how does the API stop it?
- Answer ‹V›: last-write-wins silently replaces A's ack with B's shelve (lost update). Optimistic concurrency: `ver` column returned as ETag; `UPDATE ... WHERE id=? AND ver=?` (If-Match) → A 200, B 412 Precondition Failed → B re-reads, merges note → 200, ver 3. No locks held across user think time.
**R34.2 (8 pts)** On an alert, the service must store it AND notify on-call via the message bus. A crash can happen between the two. Design it.
- Answer ‹V›: transactional outbox: alert row + outbox row in ONE transaction; a relay publishes unsent rows and marks them sent. Crash before commit → both rolled back (no orphan notification); crash after publish before mark → re-sent once → consumer dedupes by msg_id. Test: 5 alerts stored, 6 publishes, 5 delivered after dedupe. Avoids the dual-write problem (DB ok, bus failed or vice versa).
**R34.3 (6 pts)** NARIT team sees everything; the partner sees products flagged for sharing; the public sees L2+ products 12 months after the data end (assumed policy). Implement and test.
- Answer ‹V›: one policy query/view (`EMBARGO_SQL`; PostgreSQL row-level security in production): team [1–5], partner [2, 3], public [2, 4] on 2026-12-20. Enforce in DB or one API layer, role from the auth token (never a client parameter), log access. Real data policy for MATCH unknown ‹U›.
- Lesson R34: multi-user back ends fail on concurrency (lost updates), dual writes, and authorization. Name the pattern + show the failing case.
| 35 | R35.1 | front end: exposure-corrected sky map | harder (cycle 4) | ~5 min (1 grid fix) | 4 | fe_kit.js lambertBin/fluxMap (new) |
| 35 | R35.2 | front end: virtualised 1 M-row table | harder (cycle 4) | ~1 min | 2 | fe_kit.js visibleRows (new) |
| 35 | R35.3 | front end: colour-blind palette check | harder (cycle 4) | ~2 min | 3 | fe_kit.js toLab/minDeltaE (new) |

## Round 35 (19 Dec 19:09 UTC, stream B) front end cycle 4 — `code/fe_kit.js`, test `code/r35_test.js` (node)
**R35.1 (12 pts)** Show where MATCH particles come from (instrument frame) on a live map. The raw count map is brightest at the centre even for an isotropic sky. Fix it.
- Answer ‹V›: equal-area Lambert azimuthal bins (no polar distortion), exposure (acceptance × time) per cell by Monte Carlo, flux = counts/exposure with Poisson error, hide cells with < 100 counts or no exposure. Test (32×32 grid, 25° FOV, toy acceptance): raw counts vary x96 across cells with >100 counts (acceptance), exposure-corrected flux: 65 cells, mean 0.502, chi2/cell 0.84 (≈1 = flat). Without exposure correction every map shows the acceptance, not the sky. For the 1 ev/s quiet rate, integrate hours–days per map.
**R35.2 (6 pts)** The event table must scroll through 1 M events without freezing the browser.
- Answer ‹V›: virtualise: render only rows in view + 5 overscan (37 DOM rows at row 12345), top/bottom padding keep scrollbar height = 1 M × 24 px; data paged from the API with keyset pagination (R3.3). (Browsers cap element height ~16–33 M px → for > 1 M rows scale the scrollbar.)
**R35.3 (6 pts)** Check that alarm colours are distinguishable for colour-blind operators.
- Answer ‹V›: simulate deuteranopia/protanopia (Machado 2009 matrices, linear RGB) → CIELAB → min pairwise ΔE76: red/green/yellow 66.5 normal but 11.4 deutan (fails); Okabe-Ito vermillion/blue/yellow/black 61.9 / 33.6 / 49.8 (passes). Plus redundant shape + text (R4.3).
- Lesson R35: front-end cycle 4 = correct science display (exposure, equal-area), scale (virtualisation), and verified accessibility, not just looks.

## Round 36 (stream A, 19 Dec 19:16 UTC) — AI algorithms, cycle 4 (harder)
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 36 | R36.1 | sim-to-flight domain shift, dE-E particle ID, gain -20 % | harder (cycle 4) | ~3 min (1 gain-estimator fix) | 4 | ai_edge_kit.gain_from_peak (new) |
| 36 | R36.2 | active learning, 60-label budget, rare alpha 2 % | harder | ~2 min | 3 | ai_edge_kit.active_learning (new) |
| 36 | R36.3 | 8 labelled anomalies: recall CI | harder | ~1 min | 3 | ai_edge_kit.bootstrap_ci (new) + scipy beta |

- R36.1: overall accuracy hides it (0.98 raw) but rare-class alpha F1 drops to 0.76; gain from MIP electron dE peak on UNLABELLED flight data = 0.800, fixed alpha F1 0.99. Fix: histogram-mode alone gave 0.762 (bin granularity) → coarse mode + median in ±0.4 log window.
- R36.2: random sampling usually never labels an alpha (macro-F1 0.66 = alpha F1 0); margin sampling finds it (0.73 mean). Exam line: rare class → uncertainty/margin sampling or stratify by a physics cut.
- R36.3: 2/8 detected; bootstrap [0,0.60] vs Clopper-Pearson [0.03,0.65] → "8 anomalies cannot validate recall"; 0 misses in 29 needed to claim ≥0.9 at 95 %.
- Synthetic shapes ‹U›, not MATCH numbers.
| 37 | R37.1 | coding: TMR + scrub reliability (analytic + MC) | harder (cycle 4) | ~5 min (1 stats fix) | 4 | onboard_kit.tmr_vote/tmr_fail_prob/tmr_mc (new) |
| 37 | R37.2 | coding: mode timeline sweep line | harder (cycle 4) | ~2 min | 3 | onboard_kit.plan_modes (new) |
| 37 | R37.3 | coding: Count-Min top-k hot strips | harder (cycle 4) | ~2 min | 3 | onboard_kit.CountMinTopK (new) |

## Round 37 (19 Dec 19:23 UTC, stream B) coding cycle 4 — solver `code/r37.py`
**R37.1 (12 pts)** MATCH's FPGA uses TMR (‹V› from the paper). Write the voter and choose a configuration scrub interval for 3 years at the Moon.
- Answer ‹V calc, rate ‹U››: vote = (a&b)|(a&c)|(b&c) (tested with single-copy flips). Uncorrectable only if the same bit flips in 2 copies between scrubs: expected = n·k·3p², p = λT → grows linearly with T. 4 Mbit, λ = 1e-7 /bit/day (assumed): scrub 10 s 1.5e-8, 1 h 5.5e-6, 1 day 1.3e-4, 1 week 9.2e-4 over 3 years. Monte Carlo (4 kbit, λ inflated to 1e-2, hourly, 3000 d): 154 failures vs analytic 154 ± 12. **First MC run** used 30 days → 0 failures vs P = 0.785 "mismatch": just too few expected events (1.5); fix = enough statistics and compare expected counts, not probabilities near 1. SEP storm ×10³–10⁴ λ → scrub faster during SEP (mode-dependent).
**R37.2 (8 pts)** Build the instrument mode timeline from overlapping requests (observation, calibration, flux mode on SEP alert, standby) with priorities.
- Answer ‹V›: sweep over all start/end points; in each segment the active request with highest priority wins (tie → earliest start); merge equal neighbours → 0–20 OBS, 20–25 CAL, 25–60 FLUX, 60–70 OBS, 70–80 CAL, 80–100 OBS, 100–120 STANDBY. O(P·R) here; heap of active requests → O((P+R) log R).
**R37.3 (8 pts)** Find the noisiest strips onboard with fixed memory (no per-key table for 10⁶ keys).
- Answer ‹V›: Count-Min sketch 4×128 counters + top-5 candidate set; 200 k hits over 224 channels: CM top-3 = exact top-3 (17, 101, 150), counts ≥ exact (one-sided error, 8656 vs 8006 ≤ e·N/w). Memory fixed (512 counters) whatever the key space.
- Lesson R37: cycle-4 coding = reliability maths checked by Monte Carlo (with enough statistics), scheduling as sweep line, and sketch data structures for bounded memory.

## Round 38 (stream A, 19 Dec 19:30 UTC) — telemetry plotting + anomaly, cycle 4 (harder) — solver `code/r38.py`
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 38 | R38.1 | stuck sensor + bit flips in quantised 12-bit HK | harder (cycle 4) | ~3 min (1 MAD fix) | 4 | tmkit.stuck_flags, bitflip_flags (new) |
| 38 | R38.2 | heater duty-cycle creep over 60 days | harder | ~3 min (1 method fix) | 4 | tmkit.duty_per_window, trend_test (new) + HuberRegressor |
| 38 | R38.3 | noise doubles; decimation hides it | harder | ~1 min | 3 | tmkit.noise_ratio (new) + stream_kit.minmax_decimate |

- R38.1: run length L from healthy P(same): p^L·86400 < 0.1/day → L=13; naive L=5 gives 799 false samples. Bit flip = raw XOR local median has one bit set → found bits 9, 6, 11 exactly. Fix: quantised noise makes MAD 0 → floor 1 LSB (else thousands of false flips).
- R38.2: limit 0.6 never fires; Mann-Kendall p 1e-55. Theil-Sen alone 2.66 %/30d, CI excludes truth 3.00 because the 27.3-day term over 2.2 cycles biases the slope → Huber with sin/cos terms 3.14. Exam line: deseasonalise before trend, robust loss for safe-mode outliers.
- R38.3: rolling MAD of first differences / training level > 1.5 at 47.98 h (true 48 h). Mean-decimated plot shows 23 mV p-p vs 888 mV min-max: noise looks gone on screen → plot min-max envelope.
- Synthetic ‹U›.
| 39 | R39.1 | signals: spectrum unfolding with punch-through | harder (cycle 4) | ~6 min (2 fixes) | 4 | pulse_kit.unfold_bayes (new) |
| 39 | R39.2 | signals: truncated-mean dE/dx | harder (cycle 4) | ~2 min | 3 | pulse_kit.truncated_mean/separation_power (new) |
| 39 | R39.3 | signals: CFD vs leading-edge timing | harder (cycle 4) | ~2 min | 3 | pulse_kit.cfd_time/leading_edge_time (new) |

## Round 39 (19 Dec 19:37 UTC, stream B) detector signals cycle 4 — solver `code/r39.py`
**R39.1 (12 pts)** Recover the GCR proton spectrum 25–400 MeV from BGO energy deposit. Protons above ~100 MeV punch through (deposit falls with energy).
- Answer ‹V›: response matrix R[j,i] = P(meas j | true i) (eff 0.9), iterative Bayesian unfolding (D'Agostini) with few iterations as regularisation. BGO deposit alone: rank 8/12 (high-E punch-through overlaps low-E stoppers) → no method works (naive 156 %, Bayes ≥ 130 % rms error). Add a bottom-layer hit flag (L6/L7 = punched through) as a 2nd measured dimension: rank 11/12, Bayes 4 iterations 7.0 % (20 it 6.7 %, 200 it 8.4 % = noise amplification), naive 104 %. **Fixes during drill**: (1) first test used a flat true spectrum = the flat prior → fake 1 % success; (2) 1-D response degenerate → need extra observable. Falling spectrum E^−2.7 used (shape ‹U›).
**R39.2 (8 pts)** Separate protons and helium using dE/dx from 4 DSSD layers.
- Answer ‹V›: Landau (Moyal) tails inflate the plain mean; truncated mean (drop the largest of 4) p 1.037 ± 0.073, He 2.572 ± 0.181 → 11.1 σ vs mean 9.7 σ, median 9.6 σ. Same idea in ToT/dE-E pipelines; with only 4 samples drop 1.
**R39.3 (8 pts)** Time-stamp BGO/SiPM pulses with amplitudes 0.1–1.0 to < 1 ns.
- Answer ‹V›: leading edge at fixed threshold: walk −3.1 ns per unit amplitude, spread 1.01 ns (0.4–6.5 ns); constant fraction 30 % (time at 0.3·max, interpolated): spread 0.13 ns, no walk; jitter = noise / slope at the crossing. Digital CFD form y = f·x(t) − x(t−d) also in the kit.
- Lesson R39: cycle-4 signals = check observability (rank of the response) before fitting, test with truth ≠ prior, robust estimators for heavy tails, walk-free timing.

## Round 40 (stream A, 19 Dec 19:44 UTC) — pipeline design, cycle 4 (harder) — solver `code/r40.py`
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 40 | R40.1 | firmware update changes HK packet layout | harder (cycle 4) | ~3 min (1 kit guard) | 4 | pipeline_kit.load_defs/decode_versioned (new) |
| 40 | R40.2 | backlog ingest: commit per row vs batched | harder | ~1 min | 2 | pipeline_kit.bench_batches (new) |
| 40 | R40.3 | bad calibration → reprocess list via lineage | harder | ~2 min | 3 | sql_kit.LINEAGE_DDL/AFFECTED_SQL (new) |

- R40.1: definition table (apid, fmt_ver, valid_from/to, field, pos, width, a, b); select by packet OBT. Playback packet OBT 995 received at 1600: by receive time → v2 on v1 bytes. Fix: unpack_bits raised "negative shift" → added explicit length check ("needs 5 B, packet has 4 B"). Same-length reorder passes silently (temp +10 instead of −10) → put fmt_ver in the secondary header / validity check.
- R40.2: file-backed SQLite: 1 758 rows/s per-row commit vs 125 600 (100) vs 923 000 (10 000). 30-day 1 Hz backlog: 25 min vs < 1 s. Commit = fsync; batch per packet file / per N s.
- R40.3: WITH RECURSIVE over lineage(child,parent), UNION dedupes diamond (L2 reads calib directly too) → L1/L2 days 3–5 + L3 month; week-10 quicklook (days 6–7) untouched. Store code sha + calib version per product.
| 41 | R41.1 | spacecraft: beta angle year + eclipse seasons | harder (cycle 4) | ~3 min | 3 | gnc_kit.beta_series (new) |
| 41 | R41.2 | spacecraft: PD slew design + saturation | harder (cycle 4) | ~3 min | 4 | gnc_kit.pd_gains/pd_slew (new) |
| 41 | R41.3 | spacecraft: panel energy factor vs beta | harder (cycle 4) | ~2 min | 3 | gnc_kit.panel_energy_factor (new) |

## Round 41 (19 Dec 19:51 UTC, stream B) spacecraft basics cycle 4 — solver `code/r41.py`
**R41.1 (10 pts)** For a ~200 km polar lunar orbit, how do eclipses and thermal load change over a year?
- Answer ‹V calc, RAAN fixed ‹U››: orbit plane ~fixed inertially, Sun moves 0.986°/day → β sweeps −89…+89° per year. Period 127.5 min; β* = 63.7° (no eclipse above); max eclipse 45.2 min/orbit at β ≈ 0; 107 full-sun days/yr in 2 seasons. Battery sized for β ≈ 0 (longest eclipse every orbit), radiators for |β| → 90° (constant Sun, hottest); MATCH survival heaters matter at β ≈ 0 ‹U›. Lunar eclipses (Earth shadow, hours) are extra worst cases.
**R41.2 (10 pts)** Design a PD attitude controller for a 30° slew (I = 300 kg·m² assumed) and explain what wheel torque saturation does.
- Answer ‹V›: kp = Iωn², kd = 2ζωnI; ts ≈ 4/(ζωn), OS = e^(−πζ/√(1−ζ²)) = 4.6 % at ζ = 0.7. ωn 0.05: predicted 114 s / 4.6 %, sim 119 s / 4.6 % (0.39 Nm peak). ωn 0.2: 29 s predicted, sim 35 s, torque hits 1 Nm limit. ωn 0.2 with 0.05 Nm limit: 68 % overshoot, not settled in 300 s → linear design invalid when saturated; shape the reference (rate-limited / bang-bang, R21.3) or lower gains.
**R41.3 (8 pts)** Compare body-fixed, 1-axis and 2-axis solar panels over β.
- Answer ‹V›: orbit-average cos factor (eclipse included): β 0: zenith-fixed 0.32, 1-axis 0.65, 2-axis 0.65; β 60: 0.16 / 0.42 / 0.85; β 80: 0.06 / 0.17 / 1.00. 1-axis loses cos β at high β → yaw-flip or 2-axis drive; size array for the worst β of the mission.
- Lesson R41: spacecraft cycle 4 = seasonal geometry (β), control design checked against actuator limits, power vs pointing strategy.

## Round 42 (stream A, 19 Dec 19:58 UTC) — architecture, cycle 5 (harder) — solver `code/r42.py`
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 42 | R42.1 | single points of failure Moon → dashboard | harder (cycle 5) | ~2 min | 3 | design_kit.spof (new) |
| 42 | R42.2 | archive backup: RPO / RTO / site loss | harder | ~3 min (2 kit fixes) | 3 | design_kit.backup_options (new) |
| 42 | R42.3 | 5 + 3 year storage plan | harder | ~1 min | 2 | design_kit.storage_plan (new) |

- R42.1: SPOF = node whose removal cuts every path (BFS per node). Before: SFTP, ingest, db, api (+ CE7, CNSA GS/DC). After second pull path (HTTPS), 2 ingest, DB replica, 2 API: only CE7, CNSA_GS, CNSA_DC remain → outside NARIT control, mitigate by contract/SLA + retention at CNSA ‹U›. Queqiao-2 relay path ‹U›.
- R42.2: separate RPO (normal) from site-loss RPO. Fixes: first version added offsite lag to normal RPO and had no site-loss column. Same-room NAS: site loss = everything lost. Tiered: restore hot 0.5 TB first (2.5 h), rebuild rest from L0.
- R42.3: baseline 0.5 GB/d, 2 versions, 2 replicas → 8 TB at 5 y; 3 versions, 3 replicas, +40 %/yr, 3-year extension → 115 TB (x14). Size the design for the pessimistic case, buy disks yearly.
| 43 | R43.1 | DB: gaps-and-islands with telemetry gaps | harder (cycle 5) | ~2 min | 3 | sql_kit.ISLANDS_SQL (new) |
| 43 | R43.2 | DB: interval filtering naive / R*Tree / as-of | harder (cycle 5) | ~6 min (1 fail) | 4 | sql_kit GOOD_EVENTS_* (new) |
| 43 | R43.3 | DB: exact p95 in SQL | harder (cycle 5) | ~1 min | 2 | sql_kit.P95_SQL (new) |

## Round 43 (19 Dec 20:05 UTC, stream B) database cycle 5 — solver `code/r43.py`
**R43.1 (8 pts)** From 1 Hz status rows, list the periods when HV was ON. Telemetry has gaps.
- Answer ‹V›: islands = ROW_NUMBER() OVER (ORDER BY t) − ROW_NUMBER() OVER (PARTITION BY state ORDER BY t); add a gap id = running SUM(dt > 5 s) so a missing 120 s does not merge into one run → ON 100–299, (unknown 300–419), ON 420–599, OFF 600–649, ON 650–949. Never assume state across missing data.
**R43.2 (12 pts)** Count science events taken in OBSERVATION mode and outside bad-quality intervals (1 week, ~600 k events at 1 ev/s, 401 mode intervals, 300 overlapping bad intervals).
- Answer ‹V›: naive EXISTS/NOT EXISTS (scan intervals per event) 12.2 s; R*Tree 47 s and 1 event wrong (**SQLite R*Tree stores 32-bit floats** → boundaries at t ≈ 6e5 s rounded); as-of lookup on INDEX modes(t0) (modes don't overlap) + bounded range `b.t0 BETWEEN t − maxdur AND t` on INDEX badq(t0): 314 ms (×39), exact = numpy 409 515. PG: tstzrange + GiST `&&`/`@>` (exact), or materialise a "good time intervals" table once per release.
**R43.3 (6 pts)** Daily p95 of a HK metric in SQLite (no percentile function).
- Answer ‹V›: ROW_NUMBER() OVER (PARTITION BY day ORDER BY v), COUNT(*) OVER (PARTITION BY day), pick k = ⌈0.95 n⌉ → equals numpy on 5 days. PG percentile_disc / DuckDB quantile_disc.
- Lesson R43: cycle-5 DB = temporal patterns (islands, gaps), interval joins chosen by data shape (non-overlapping → as-of; bounded duration → range), and verify special indexes' precision.

## Round 44 (stream A, 19 Dec 20:12 UTC) — back end, cycle 5 (harder) — solver `code/r44.py`
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 44 | R44.1 | cache stampede on quicklook query | harder (cycle 5) | ~2 min | 3 | stream_kit.SingleFlightCache (new) |
| 44 | R44.2 | SSE fan-out with a slow client | harder | ~2 min (1 kit simplification) | 3 | stream_kit.Broadcaster (new) |
| 44 | R44.3 | lease-based reprocessing job queue | harder | ~2 min | 4 | stream_kit.LEASE_DDL/lease_job/heartbeat/complete_job (new) |

- R44.1: check-then-compute without lock → 200 identical DB queries at expiry. Single-flight (one computes, others wait) → 1 query; stale-while-revalidate → users get old PNG in 0.03 s, 1 background refresh.
- R44.2: never block the publisher on a client socket. Bounded deque per client (100) drops oldest, counts drops, sends RESYNC so the client reloads a snapshot (links R13.3). 50 fast clients got 50 000/50 000.
- R44.3: claim = one atomic UPDATE ... WHERE id=(SELECT ... ready OR lease expired) RETURNING (PostgreSQL: FOR UPDATE SKIP LOCKED). A crashes → C re-leases job 1 (attempt 2); B heartbeats; zombie A completion rejected (fencing by worker id); max_attempts → dead letter. At-least-once → outputs must be idempotent (write to temp + atomic rename).
| 45 | R45.1 | front end: nice time ticks + time zone | harder (cycle 5) | ~3 min | 3 | fe_kit.js timeTicks (new) |
| 45 | R45.2 | front end: worker message batching | harder (cycle 5) | ~3 min | 3 | measured (worker_threads) |
| 45 | R45.3 | front end: LRU tile cache + prefetch | harder (cycle 5) | ~2 min | 3 | fe_kit.js TileCache (new) |

## Round 45 (19 Dec 20:19 UTC, stream B) front end cycle 5 — `code/fe_kit.js`, test `code/r45_test.js` (node)
**R45.1 (8 pts)** Write the time-axis tick generator for a plot that zooms from 45 s to 2 years, showing UTC or Bangkok time.
- Answer ‹V›: step table 1–2–5–10–15–30 s, 1–2–5–10–15–30 min, 1–2–3–6–12 h, 1–2–7–14 d, months, years; pick the smallest step giving ≤ 8 ticks; align ticks in the DISPLAY zone (Bangkok +7 h, no DST) and label by step (HH:MM:SS / HH:MM / date). 45 s → 10 s, 600 s → 2 min, 2 h → 15 min, 3 d → 12 h (Bangkok ticks on 00/12 local), 40 d → 1 week. Caveats found: ≥ 30 d steps must be calendar-aware (months/years, not 30/182 d multiples from epoch); 12-h ticks need the date on the 00:00 tick.
**R45.2 (8 pts)** During an SEP the worker decoding packets sends events to the UI thread. Why does the UI freeze and how do you fix it?
- Answer ‹V› (Node worker_threads ≈ Web Worker): 200 k events as one message each: 364 ms (549 k ev/s, structured clone + event per message); batched 2000 events into a Float64Array per message with transfer (zero-copy): 33 ms (6 M ev/s, ×11). Main thread then draws once per rAF (R4.1). At quiet 1 ev/s nothing matters; design for SEP.
**R45.3 (8 pts)** Users pan a 1-year 1 Hz plot. Cache data chunks in the browser without unbounded memory.
- Answer ‹V›: LRU Map (insertion order = recency) of 1-h tiles (14.4 kB each), evict while bytes > budget; prefetch ±1 neighbour on miss. Panning test (2000 steps, mostly forward): 20-tile budget hit 39.5 % → 69.8 % with prefetch; 3-tile budget 7.9 % (too small). Persist across reloads with IndexedDB (R17.2), invalidate by calib version (R13.2).
- Lesson R45: front end cycle 5 = correct time display, message architecture under burst, and bounded caches measured by hit rate.

## Round 46 (stream A, 19 Dec 20:26 UTC) — AI algorithms, cycle 5 (harder) — solver `code/r46.py`
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 46 | R46.1 | calibrated SEP-onset alert + cost threshold | harder (cycle 5) | ~2 min | 4 | ai_edge_kit.ece/cost_threshold/expected_cost (new) |
| 46 | R46.2 | leakage across windows of one SEP event | harder | ~3 min (1 data fix) | 3 | sklearn GroupKFold |
| 46 | R46.3 | distil teacher into FPGA-size tree | harder | ~3 min (1 method fix) | 4 | ai_edge_kit.distill (new, soft=True) |

- R46.1: threshold p > C_fp/(C_fp+C_fn) is only optimal on CALIBRATED probabilities. Naive Bayes on correlated features ECE 0.035 → isotonic 0.003; p>0.5 cost 1.61/window vs Bayes 0.0196 → 0.49 (empirical best 0.019 = theory).
- R46.2: event-level fingerprint (spectral index, peak energy) shared by 50 windows: random KFold 0.99, GroupKFold by event 0.51 = chance. Split by event (or by time with a gap), never by window. First version's fingerprint was too weak (0.72) → 2 features, less noise.
- R46.3: hard-label distillation was worse than training on 400 labels at F1 (teacher predicts 0 almost everywhere, rare class) → regress the teacher's probability (soft) on 50 k unlabelled windows: PR-AUC 0.37 vs 0.16 (400 labels), 32 leaves → LUT / tree_to_rules. Synthetic ‹U›.
| 47 | R47.1 | coding: CCSDS randomizer LFSR | harder (cycle 5) | ~2 min | 3 | onboard_kit.ccsds_pn (new) |
| 47 | R47.2 | coding: adaptive Rice compression | harder (cycle 5) | ~3 min | 4 | onboard_kit.rice_encode/rice_decode (new) |
| 47 | R47.3 | coding: Q15 fixed-point IIR | harder (cycle 5) | ~2 min | 3 | onboard_kit.q15_iir_lowpass/q15_iir_naive (new) |

## Round 47 (19 Dec 20:33 UTC, stream B) coding cycle 5 — solver `code/r47.py`
**R47.1 (8 pts)** Implement the CCSDS TM pseudo-randomizer and explain why the downlink uses it.
- Answer ‹V›: Fibonacci LFSR h(x) = x⁸+x⁷+x⁵+x³+1, seed all ones, output MSB-first → ff 48 0e c0 9a 0d 70 bc… (matches CCSDS 131.0), period 255 bytes; XOR after the ASM both ways (derandomized == original). Why: long runs of 0/1 (an all-zero frame = 2048-bit run) break the receiver's bit synchroniser; randomized → max run 7 bits.
**R47.2 (10 pts)** Compress 12-bit HK samples losslessly for a tight link. Compare with zlib.
- Answer ‹V›: predictor = delta from previous sample, zig-zag map signed → unsigned, adaptive Rice per 16-sample block (4-bit k + unary quotient + k-bit remainder) → 16 047 bits = 3.92 bit/sample, ×4.08 vs 16-bit raw; zlib on raw ×1.82, zlib on deltas ×3.05; decode exact. Rice is tiny, streaming, error-contained per packet (CCSDS 121.0 family).
**R47.3 (10 pts)** An onboard baseline tracker y += α(x − y) with α = 0.001 in Q15 never reaches the new baseline. Why, fix.
- Answer ‹V›: α_Q15 = 33; naive Q15 state truncates α(x−y) to 0 when |x−y| < 2¹⁵/33 ≈ 992 LSB → stuck at 8 instead of 1000 (dead band). Fix: 32-bit accumulator with 15 extra fraction bits + rounding (+ saturation) → 1000, same as float. Check every fixed-point filter for dead band / limit cycles with a step test.
- Lesson R47: cycle-5 coding = standard bit-level algorithms verified against known vectors, entropy coding vs generic compressors, and fixed-point numerics traps.

## Round 48 (stream A, 19 Dec 20:40 UTC) — telemetry plotting + anomaly, cycle 5 (harder) — solver `code/r48.py`
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 48 | R48.1 | thermal time constant drift, online RLS | harder (cycle 5) | ~3 min | 4 | tmkit.rls_arx1 (new) |
| 48 | R48.2 | chattering alarm near limit | harder | ~2 min | 3 | tmkit.alarm_hysteresis (new) |
| 48 | R48.3 | orbit mean with phase-correlated gaps | harder | ~1 min | 2 | tmkit.phase_weighted_mean (new) |

- R48.1: y[k]=a·y[k−1]+b·u[k−1]+c by RLS (λ=0.9995 ≈ 2000 samples memory); τ=−dt/ln a: 89.9 → 129.9 s, flagged day 20.15; gain b/(1−a)=2.00 C/W. Temperature stays −10..0 C → limit checks never see it. Needs excitation (heater cycling); in steady state RLS can't identify τ.
- R48.2: noise σ 0.08 around 9.8 with limit 10 → 36 alarms/h (ISA-18.2 style target ~ ≤1 per 10 min per operator ‹U›). Deadband alone barely helps (signal crosses back below 9.8 constantly); on-delay 10 s removes noise crossings, 10-min real excursion still alarmed.
- R48.3: occultation/cold-phase gaps bias the plain mean by +3.5 C. Mean of per-phase-bin means = 5.02. Show bin coverage next to the plot.
- Synthetic ‹U›. Plots not kept (Mac/GitHub space).
| 49 | R49.1 | signals: optimal filter in coloured noise | harder (cycle 5) | ~3 min | 4 | pulse_kit.optimal_filter (new) |
| 49 | R49.2 | signals: look-elsewhere effect | harder (cycle 5) | ~2 min | 3 | pulse_kit.line_search_lrt (new) |
| 49 | R49.3 | signals: strip crosstalk correction | harder (cycle 5) | ~2 min | 3 | pulse_kit.crosstalk_matrix (new) |

## Round 49 (19 Dec 20:47 UTC, stream B) detector signals cycle 5 — solver `code/r49.py`
**R49.1 (10 pts)** Pulses sit on 1/f + white noise. Get the best amplitude resolution.
- Answer ‹V›: optimal filter in frequency domain A = Σ S*X/J / Σ|S|²/J with noise PSD J averaged from 400 pulse-free traces: 10.01, 7.0 % resolution; max − baseline 11.35 (biased +13 %: picks noise peaks), 9.8 %; window average 10.04, 16.4 %. Needs: stable template, known arrival time (or fit time too), pile-up-free traces for J.
**R49.2 (8 pts)** A 2-bin excess appears in a 200-bin low-count spectrum (b = 5/bin). How significant is it?
- Answer ‹V›: Poisson LRT q = 2[n ln(n/b) − (n − b)] scanned over all positions: local Z = 4.65 (p 1.6e-6) at bin 120; 2000 background-only toys of the max q → global p ≈ 0.001 (2/2000) → Z ≈ 3.3, trials factor ~300. Report both; claim only with global Z (or a pre-defined position). More toys for small p.
**R49.3 (8 pts)** Neighbouring DSSD strips pick up 4 % (and 1 % next-next) crosstalk, creating ghost hits. Measure and remove it.
- Answer ‹V›: from single-strip events, column i of C = median(measured / measured[i]) → max error 0.0002; correct with solve(C, measured): [1, 13, 65, 1525, 664, 36, 6, 3] → [1, −2, −1, 1501, 604, −4, 0, 3]; ghosts above 6 ADC: 3 → 0. Do it before clustering/charge-sharing position.
- Lesson R49: cycle-5 signals = use the measured noise spectrum, honest significance (look-elsewhere), and calibrate the electronics matrix before physics.

## Round 50 (stream A, 19 Dec 20:54 UTC) — pipeline design, cycle 5 (harder) — solver `code/r50.py`
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 50 | R50.1 | quality bitmask propagation + SQL | harder (cycle 5) | ~2 min (1 test fix) | 3 | pipeline_kit.QF/QF_BLOCKING/QF_SQL (new) |
| 50 | R50.2 | 8-bit VC frame counter wrap over an outage | harder | ~2 min | 3 | pipeline_kit.unwrap_frame_count (new) |
| 50 | R50.3 | tamper-evident archive (hash chain) | harder | ~1 min | 2 | pipeline_kit.hash_chain/verify_chain (new) |

- R50.1: one INT bitmask per row, L1 = OR of L0 flags + own (CAL_EXTRAP when calibration validity ends). Separate blocking flags from info flags: filtering qf==0 throws away eclipse data (4652 vs 6139 good). Per-hour good fraction 0.91 / 0.80 for the L2 quality column.
- R50.2: counter modulo 256 cannot tell 404 lost from 148 lost. Use receive-time difference / frame period to choose the wrap count → 407 lost (404 + 3). Exam line: any small counter needs a second clock to resolve long gaps.
- R50.3: hash chain detects edit, delete, reorder at the first changed index; publish the head daily somewhere the archive admin can't change.
| 51 | R51.1 | spacecraft: LLO station-keeping dv + propellant | harder (cycle 5) | ~2 min | 3 | gnc_kit.periapsis_raise_dv/rocket_mass (new) |
| 51 | R51.2 | spacecraft: optimal Wahba vs TRIAD | harder (cycle 5) | ~5 min (1 rewrite) | 4 | gnc_kit.wahba_svd (new) |
| 51 | R51.3 | spacecraft: GG/SRP torque + thruster dumps | harder (cycle 5) | ~2 min | 3 | gnc_kit.gravity_gradient_torque (new) |

## Round 51 (19 Dec 21:01 UTC, stream B) spacecraft basics cycle 5 — solver `code/r51.py`
**R51.1 (8 pts)** Mascons pull the periapsis of a 200 km lunar orbit down by 5–20 km/month (assumed). Station-keeping Δv and propellant per year?
- Answer ‹V calc, inputs ‹U››: one apoapsis burn restores periapsis: vis-viva Δv = 1.03 m/s (5 km) / 4.13 m/s (20 km); monthly, ×2 for re-circularising ≈ 25–99 m/s/yr → m_p = m0(1 − e^(−Δv/Isp g0)) = 17–66 kg/yr for 2000 kg, Isp 300 s. Frozen-orbit inclinations or higher altitude reduce it; MATCH's mission life depends on the orbiter's propellant, not on MATCH.
**R51.2 (10 pts)** Three attitude sensors: star tracker (0.01°), Sun sensor (1°), Moon-nadir sensor (1°). Combine optimally; compare with TRIAD.
- Answer ‹V›: Wahba problem, weights 1/σ²; SVD solution (≡ Davenport q-method/QUEST optimum) B = Σ w r bᵀ = USVᵀ, R = U diag(1,1,det U det V) Vᵀ. 500 noisy trials: Wahba 0.48° vs TRIAD (star tracker primary + Sun) 0.66° median. (A real star tracker gives a full quaternion; here it is one vector.) **Rewrite during drill**: my first q-method sign/convention hack was fragile → SVD form is convention-safe.
**R51.3 (8 pts)** No magnetic field at the Moon. How does the orbiter unload wheel momentum, and how often?
- Answer ‹V calc, inputs ‹U››: gravity gradient T = 3μ/(2r³)|ΔI| sin 2θ = 1.38e-4 Nm (ΔI 400 kg·m², 10° offset, constant in a nadir-pointing frame → secular), SRP 1.8e-5 Nm (10 m², 0.3 m offset). 20 Nms wheels saturate in 1.7 d (GG) / 13 d (SRP) → thruster dumps: 20 N·s at 1 m arm ≈ 9 g hydrazine each (×2 without pure couples) + small Δv disturbance → MATCH must tolerate brief attitude/thruster events (flag data).
- Lesson R51: spacecraft cycle 5 = propellant budgets from Δv, optimal multi-sensor attitude, and the Moon-specific momentum management (no magnetorquers).

## Round 52 (stream A, 19 Dec 21:08 UTC) — architecture, cycle 6 (harder) — solver `code/r52.py`
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 52 | R52.1 | 8-year TCO on-prem vs cloud, egress | harder (cycle 6) | ~2 min | 3 | design_kit.tco (new) |
| 52 | R52.2 | replicated metadata DB: stale reads vs R/W quorum | harder | ~2 min (1 import fix) | 3 | design_kit.quorum_stale (new) |
| 52 | R52.3 | degradation ladder when half the servers are down | harder | ~1 min | 2 | design_kit.shed_plan (new) |

- R52.1: prices are placeholders ‹U› (USD 23/TB-month storage, 90/TB egress). Storage growth alone: cloud passes on-prem only in year 8; a popular public portal (20 TB/month downloads) makes cloud dearer from year 3 → egress is the hidden driver; hybrid = on-prem archive + CDN/cloud cache for portal.
- R52.2: R + W > N guarantees overlap → no stale reads (costs latency and availability during a partition). R1W1 62 % stale 0.5 s after write. Choose per data: alarm acks / job state quorum, quicklook eventual.
- R52.3: rank by mission priority then load: at 50 % keep L0 archive write, alarm engine, live HK (40 units). Greedy can keep a low-priority small item while dropping a higher one → state the rule explicitly in the runbook (strict priority cut-off).
| 53 | R53.1 | DB: incremental view with triggers | harder (cycle 6) | ~3 min | 4 | sql_kit.DAILY_MV_DDL (new) |
| 53 | R53.2 | DB: top-N per group | harder (cycle 6) | ~2 min | 3 | sql_kit TOPN_WINDOW_SQL/TOPN_CORRELATED_SQL (new) |
| 53 | R53.3 | DB: JSON schema-on-read vs generated column | harder (cycle 6) | ~2 min | 3 | measured |

## Round 53 (19 Dec 21:15 UTC, stream B) database cycle 6 — solver `code/r53.py`
**R53.1 (12 pts)** Keep a daily count/sum per layer always up to date even with late data, deleted bad events and recalibration updates, without recomputing.
- Answer ‹V›: insert-only would break on DELETE/UPDATE → AFTER INSERT/DELETE/UPDATE triggers adjust (n, sum) of the OLD and NEW (day, layer) keys (UPSERT for new keys). 300 k inserts with triggers 0.29 s; after 50 late rows, deleting 1/97, recalibrating layer 4 and moving rows layer 6 → 5: 28 view rows, 0 mismatches vs full recompute. Store sums, not means (R12.1); PG: trigger or Timescale continuous aggregate with refresh window.
**R53.2 (8 pts)** Report the 3 hottest strips per layer per day.
- Answer ‹V›: ROW_NUMBER() OVER (PARTITION BY day, layer ORDER BY n DESC, strip) ≤ 3 (tie-break by strip for deterministic output) → 105 rows; day 0 layer 1: strips 5 (2402), 11 (1236), 8. Correlated "count of better rows < k" gives identical rows, same time here (166 vs 169 ms) because the GROUP BY over 400 k hits dominates and groups have 16 rows; correlated is O(g²) per group → window wins for large groups.
**R53.3 (8 pts)** HK arrives as JSON documents (fields change with firmware). Queries on one field are slow. Fix without losing flexibility.
- Answer ‹V›: keep raw JSON (schema-on-read) but add a VIRTUAL generated column hv = json_extract(doc,'$.hv') + index: 54 ms scan → 0.01 ms index seek (×7500), same 279 rows. PG: jsonb + expression index or GIN. Promote stable fields to real columns; leave rare ones in JSON.
- Lesson R53: cycle-6 DB = correctness of incremental aggregates under change, deterministic ranking queries, and hybrid JSON/relational design.

## Round 54 (stream A, 19 Dec 21:22 UTC) — back end, cycle 6 (harder) — solver `code/r54.py`
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 54 | R54.1 | zero-downtime column rename (expand/contract) | harder (cycle 6) | ~2 min | 6 | stream_kit.MIGRATION_STEPS (new) |
| 54 | R54.2 | fair share across API tenants | harder | ~1 min | 2 | stream_kit.drr (new) |
| 54 | R54.3 | p95 latency root cause from trace spans | harder | ~2 min | 3 | stream_kit.span_breakdown (new) |

- R54.1: never rename in place while v1 runs. Expand (add hv_volts) → trigger fills it for v1 inserts → backfill in 2 500-row batches (short locks) → v2 dual-writes and reads new → contract after v1 is gone. Old reader still got hv=1206 mid-migration.
- R54.2: one queue = head-of-line blocking (ops quicklook waits behind 300 partner jobs). Per-tenant queues + DRR with weights: ops finishes at slot 38, partner keeps 1/4 of capacity. Combine with per-tenant token bucket (R6) for admission.
- R54.3: self time = span duration − union of child intervals (children run in parallel). db_query p50 67 ms but p95 1.86 s and 88 % of slowest-5 % time → fix the 8 % slow queries (index/plan), not render. Shares can sum > 1 because db and s3 overlap.
| 55 | R55.1 | front end: calendar-aware ticks | harder (cycle 6) | ~3 min | 3 | fe_kit.js calendarTicks (new, closes R45 caveat) |
| 55 | R55.2 | front end: request race, abort + debounce | harder (cycle 6) | ~3 min | 4 | fe_kit.js latestWins (new) |
| 55 | R55.3 | front end: symlog axis | harder (cycle 6) | ~1 min | 2 | fe_kit.js symlog/symlogInv (new) |

## Round 55 (19 Dec 21:29 UTC, stream B) front end cycle 6 — `code/fe_kit.js`, test `code/r55_test.js` (node)
**R55.1 (8 pts)** Long-range plots (months–years) put ticks on odd dates. Make the axis calendar-aware in Bangkok time.
- Answer ‹V›: for spans > ~2 months, step in months from {1, 2, 3, 6, 12, 24, 60} with ≤ 8 ticks, ticks at the 1st of the month 00:00 LOCAL (Date.UTC(y, m, 1) − zone offset), labels YYYY-MM or YYYY. 100 d → monthly 2027-04…06; 400 d → 2-monthly; 1500 d → yearly 2028…2031; every tick verified on day 1, 00:00 Bangkok.
**R55.2 (10 pts)** Operators type a channel filter ("L" → "L3" → "L3s7"); sometimes the table shows results for an older query. Why, fix.
- Answer ‹V›: responses arrive out of order (broad query "L" slowest) → last to ARRIVE wins = stale "rows for L". Fix: latest-wins — sequence number + AbortController aborts the previous fetch (3 requests, 2 aborted, shows "L3s7"); plus 250 ms debounce → only 1 request. Server side: cancel the DB query on client disconnect.
**R55.3 (6 pts)** A count-rate plot on log scale hides zero-count bins (log 0 = −∞) — exactly the dropouts operators need to see.
- Answer ‹V›: symlog y' = sign(y)·log10(1 + |y|/c) (linear near 0, log for large): 0→0, 1→0.30, 1000→3.00, −5→−0.78, exact inverse for tick labels. Or mark zero bins explicitly on a log axis.
- Lesson R55: cycle-6 front end = calendar/time-zone correctness, async race conditions, and axis transforms that keep the important values (zeros) visible.

## Round 56 (stream A, 19 Dec 21:36 UTC) — AI algorithms, cycle 6 (harder) — solver `code/r56.py`
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 56 | R56.1 | anomalies hidden inside the training month | harder (cycle 6) | ~2 min | 3 | ai_edge_kit.robust_maha (MCD, new) |
| 56 | R56.2 | 400-channel multiple testing | harder | ~2 min | 3 | ai_edge_kit.bh_reject (new) |
| 56 | R56.3 | feature importance with correlated inputs | harder | ~2 min | 3 | ai_edge_kit.group_permutation_importance (new) |

- R56.1: 6 % fault samples in training inflate the covariance → classic model learns the fault as normal (recall 0.06). MCD (fit on most-central 75 %) → recall 1.00, FA 0.14 %. Say: "training data is never clean; use robust estimators or trim + refit".
- R56.2: 400 tests × 144 windows at 1e-3 → 61 false alarms/day. Bonferroni (α/400) 7/day but loses hits; BH FDR 5 % middle (18/day, 179/216). Combine with persistence (n-of-m, R18) for ops.
- R56.3: correlated thermistors share importance (T1 0.15, T2 0.06, T3 0.32 < hv 0.41) → wrong story "HV matters most". Grouped permutation: temps 1.27. Also random-forest permutation tests unrealistic combos when columns are correlated.
- Synthetic ‹U›.

## Round 58 (stream A, 19 Dec 21:50 UTC) — telemetry plotting + anomaly, cycle 6 (harder) — solver `code/r58.py`
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 58 | R58.1 | periodic interference in gappy count rate | harder (cycle 6) | ~2 min (1 peak-picking fix) | 3 | tmkit.ls_peaks (new, astropy) |
| 58 | R58.2 | wrong-shape anomaly without labels | harder | ~2 min | 2 | tmkit.discord (matrix profile, new) |
| 58 | R58.3 | fan chart + orbit-shape outlier | harder | ~1 min | 3 | tmkit.phase_envelope/outside_fraction (new) |

- R58.1: FFT needs uniform samples; Lomb-Scargle handles gaps. Peak 27.03 mHz (true), FAP ~0. Fix: top-3 list was filled by main-lobe neighbours → exclusion 3/T; remaining side peaks ±0.14 mHz = 1/7200 s orbit-gap alias (window function) — say so, don't report as new lines.
- R58.2: matrix profile = distance of each window to its nearest other window (z-normalised); the max (discord) is the most unusual shape. Found 5183 (window overlaps 5200–5260). Amplitude limits never hit. O(n²): stumpy/MASS for long series.
- R58.3: same min/max, different timing → limit checks blind; per-phase 1–99 % envelope from 30 reference orbits (fan chart) flags 72 % of bins. Plot median + band, overlay current orbit.
- Synthetic ‹U›.
| 57 | R57.1 | coding: Reed-Solomon encode + syndromes | harder (cycle 6) | ~3 min | 4 | onboard_kit gf_mul/rs_generator/rs_encode/rs_syndromes (new) |
| 57 | R57.2 | coding: vectorised calib lookup 1 M events | harder (cycle 6) | ~2 min | 3 | onboard_kit.calib_lookup_vec (new) |
| 57 | R57.3 | coding: property-based tests (hypothesis) | harder (cycle 6) | ~10 min (2 timeouts) | 4 | test only |

## Round 57 (19 Dec 21:43 UTC, stream B) coding cycle 6 — solver `code/r57.py`
**R57.1 (10 pts)** Add Reed-Solomon protection to the downlink frame (RS(255,223) as in CCSDS). Encode and detect errors.
- Answer ‹V› (conventional basis; CCSDS dual-basis not done ‹U›): GF(2⁸) with primitive poly x⁸+x⁷+x²+x+1 (0x187), generator roots α^(11·(112+i)), i = 0..31; systematic encode = remainder of msg·x³² / g(x) → 255 B (223 + 32), overhead 14.3 %, corrects up to 16 byte errors. Syndromes all 0 for a valid codeword, 32/32 non-zero after one byte error. Decoding = Berlekamp-Massey + Chien search + Forney; interleave depth I spreads burst errors.
**R57.2 (8 pts)** Apply the calibration valid at each event's time (per strip, 5 versions) to 1 M events fast.
- Answer ‹V›: combined sort key strip·10¹² + t0, `searchsorted(..., 'right') − 1`, check same strip → 72 ms for 1 M events vs per-event boolean-mask loop ≈ 4 s (×58); identical on 2000 samples; 5118 events before the first calibration → NaN (flag, don't guess). Same idea as SQL as-of join (R33.2).
**R57.3 (10 pts)** Prove the event codec (R16.1) and Rice coder (R47.2) are correct.
- Answer ‹V›: hypothesis property "decode(encode(x)) == x": 150 random event lists and 100 residual lists pass; but random search rarely reaches limits → add explicit boundary tests: nhit 255 OK, 256 → AssertionError (8-bit nhit field: split events or 16-bit field); one 2²² residual in a Rice block costs 756 bits (unary blow-up) → add an escape (raw) code. **Process issue**: first hypothesis runs with 300-hit lists and ±2⁴⁰ residuals timed out (big-int bit writer + shrinking) → keep generated sizes small and test limits explicitly.
- Lesson R57: cycle-6 coding = standard FEC maths, vectorised lookups instead of loops, and tests that cover limits (properties + boundaries).

## Round 59 (stream A, 19 Dec 21:57 UTC) — detector signals + peak fitting, cycle 6 (harder) — solver `code/r59.py`
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 59 | R59.1 | DSSD charge-sharing position (eta) | harder (cycle 6) | ~2 min | 3 | pulse_kit.eta_calibrate (new) |
| 59 | R59.2 | energy-resolution budget, extrapolate | harder | ~3 min (1 conclusion fix) | 4 | pulse_kit.resolution_budget (new) |
| 59 | R59.3 | entrance dead layer from angle scan | harder | ~1 min | 2 | pulse_kit.dead_layer_fit (new) |

- R59.1: η is S-shaped when the charge cloud is small vs pitch → centroid biased toward strip centres (15.6 µm). With uniform illumination x(η) = CDF(η) → 3.6 µm. Binary = pitch/√12 = 28.9 µm.
- R59.2: FWHM² = 2.355²(F·w·E + σ_noise² + (cE)²), w = 3.62 eV, Si F ≈ 0.115. Three lines ≤ 1.3 MeV: F free → 0, c → 0 (degenerate, under-predicts 5.5 MeV). Fix F, add the alpha line → c = 4.9e-4, pred 15.8 vs 15.5 keV. First conclusion printed "c·E dominant" without computing it → corrected: noise dominates (14.1 keV) for this example. ‹U› numbers.
- R59.3: path in dead layer ∝ 1/cos θ → linear in sec θ; slope/dE/dx = 0.49 µm. Correct alpha energies for angle-dependent loss before calibration.
| 60 | R60.1 | pipeline: VC demux + per-VC counters | harder (cycle 6) | ~3 min | 3 | pipeline_kit.vc_demux (new) |
| 60 | R60.2 | pipeline: reprocessing throughput plan | harder (cycle 6) | ~2 min | 3 | measured |
| 60 | R60.3 | pipeline: data contract validation SQL | harder (cycle 6) | ~2 min | 4 | pipeline_kit.STAGING_VALIDATE_SQL (new) |

## Round 60 (19 Dec 22:04 UTC, stream B) pipeline cycle 6 — solver `code/r60.py`
**R60.1 (10 pts)** Frames of HK (VC0), science (VC1) and idle fill (VC63) are interleaved. Count lost frames correctly.
- Answer ‹V›: demux by VCID; each VC has its own 8-bit frame counter → check gaps per VC modulo 256 (works across wrap), drop idle VC63, drop duplicates (diff 0). Naive check over the mixed stream: 70 791 "lost" frames (nonsense); per-VC: VC0 300 frames, 0 lost, 3 dups; VC1 2491 frames, 50 lost (= the injected outage), 12 dups. Outage > 256 frames is invisible to an 8-bit counter → use receive time (R50.2).
**R60.2 (8 pts)** A decoder bug forces reprocessing 1 year of L0. How long, how many workers?
- Answer ‹V measured on toy packets›: parse + CRC + batched idempotent insert = 442 k packets/s single process → 1 year at ~1 ev/s (+5 % HK) = 33 M packets ≈ 1.2 min; two SEP weeks ×100 → ~6 min; partition by day → 8 workers ≈ 1 min. Bottleneck at this rate is I/O and DB, not CPU → measure first; real packets are larger (scale by bytes).
**R60.3 (10 pts)** Partner files sometimes contain bad rows. Load only valid rows and keep a record of every rejected row with ALL its problems.
- Answer ‹V›: staging table → one SQL builds a reason string per row: unknown_apid, time_out_of_range, null_or_nan (value <> value catches NaN), physically_impossible (per-APID lo/hi table), duplicate (exists in hk) → 1 accepted, 6 rejected (one with 2 reasons), 7/7 accounted. Contract table drives rules (no code change for new APIDs).
- Lesson R60: cycle-6 pipeline = demux correctness, measured reprocessing plans, and explicit data contracts with full accounting.

## Round 61 (stream A, 19 Dec 22:11 UTC) — spacecraft basics, cycle 6 (harder) — solver `code/r61.py`
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 61 | R61.1 | attitude knowledge budget vs track resolution | harder (cycle 6) | ~2 min | 3 | gnc_kit.pointing_budget (new) |
| 61 | R61.2 | radiator sizing in lunar IR | harder | ~2 min | 4 | gnc_kit.radiator_area/radiator_temp/view_factor_sphere (new) |
| 61 | R61.3 | orbit-determination error growth | harder | ~2 min (1 expectation fix) | 2 | gnc_kit.along_track_drift (new) |

- R61.1: add biases linearly, RSS the random terms, report 3σ = bias + 3·RSS (0.15°). Thermal misalignment ST→payload dominates. Attitude error ≪ MATCH track resolution (~2° ‹U›) → attitude not the limiting error for pitch angles (R31.3).
- R61.2: εσA(T⁴ − F·T_moon⁴) = Q + αA(albedo). At 200 km F = 0.80; day-side Moon 390 K → a nadir radiator cannot reject heat at −20 °C (net negative). Zenith-facing: 203 cm² for 4 W. ‹U› ε 0.85, α 0.2.
- R61.3: along-track error grows linearly, ds ≈ 1.5·n·Δa·t: 5 m → 1.6 km in 3 days (= 1 s timing). I first expected 5–50 km (wrong); the real LLO limit is gravity-field mismodelling ‹U›. For particle data, 1.6 km is negligible.

## R62 (stream B) architecture cycle 7, hard
- R62.1 DR critical path: full service 21 h (keys from escrow -> DB snapshot -> ingest -> backlog replay -> L1/L2 reprocess -> archive); alarms back at 7 h, science at 19 h. OK.
- R62.2 burn-rate alerting, 99.9 % freshness SLO on 1-min checks: budget 43 bad min/30 d. First run paged on a single random bad minute (1 h x14.4 = 0.86 bad min). Fix: min_bad=3 in long window. Now 1 h and 6 h alerts fire 2 min into the 90-min outage; naive alerting = 143 pages. Slow 0.4 % drift (burn 4x) is below both thresholds: needs a 3-day/1x ticket window.
- R62.3 time budget: 54.9 ms total (dominant OBT->UTC correlation 50 ms), x18 margin vs 1 s, x1.8 vs 100 ms. Leap-second bug alone = 1 s: use TAI internally.

## Round 63 (stream A, 19 Dec 22:25 UTC) — database, cycle 7 (harder) — solver `code/r63.py`
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 63 | R63.1 | weekly p95 from hourly rollups | harder (cycle 7) | ~2 min | 3 | sql_kit.HIST_DDL/HIST_Q_SQL/log_bin (new) |
| 63 | R63.2 | plan regression on a skewed column | harder | ~2 min | 3 | sql_kit.plan (new) + ANALYZE |
| 63 | R63.3 | distinct counts across days | harder | ~1 min | 2 | sql_kit.bitset/bitset_or_count (new) |

- R63.1: percentiles are not composable (nor avg of p95: nights with 20 slow samples weigh like days with 200). Store per-hour log-binned histograms (4.7 % bins) → merge by SUM(n) per bin, cumulative window → p95 112 vs 111 s. Same idea as t-digest / HDR histogram / Prometheus histograms. Compression grows with sample count.
- R63.2: without statistics SQLite prefers equality index idx_mode (matches 95 % rows): 26 ms. ANALYZE writes sqlite_stat1 → range on t chosen: 0.08 ms (300×). Run ANALYZE / PRAGMA optimize after bulk loads; PostgreSQL autovacuum analyze; check EXPLAIN on real data distribution.
- R63.3: COUNT(DISTINCT) per day is not additive (2100 vs 1377). Keep a composable sketch: exact bitset per day for small domains (2048 strips = 256 B), HyperLogLog for large ones.

## R64 (stream B) back end cycle 7, harder
- R64.1 Erlang C: a = 2.4 Erlang; "ceil(load)" = 3 workers gives rho 80 %, p99 wait 556 ms. Need 5 (rho 48 %, p99 75 ms); DES sim agrees (76 ms). A 2x burst with 5 workers gives p99 1.8 s, so it needs a queue cap/shedding or autoscale. OK.
- R64.2 hedged requests: hedge at p95 cuts p99 from 451 ms to 60 ms for about 5 % extra load. Only for idempotent reads, cancel the loser. Too eager doubles load. OK.
- R64.3 optimistic concurrency: naive full-row write lost A's gain. With UPDATE ... WHERE version=?, B gets rowcount 0, i.e. HTTP 412, re-reads and retries, giving (1.05, 0.3, v3). OK.

## Round 65 (stream A, 19 Dec 22:39 UTC) — front end, cycle 7 (harder) — test `code/r65_test.js` (node)
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 65 | R65.1 | WCAG contrast of alarm colours on dark theme | harder (cycle 7) | ~2 min (1 test fix) | 3 | fe_kit.relLum/contrast/bestText (new) |
| 65 | R65.2 | multi-level min-max pyramid for zoom | harder | ~2 min (1 memory fix) | 3 | fe_kit.MinMaxPyramid (new) |
| 65 | R65.3 | fast tooltip hit-test on 50 k points | harder | ~2 min (1 speed fix) | 3 | fe_kit.GridIndex (new) |

- R65.1: contrast = (L1+0.05)/(L2+0.05) with sRGB relative luminance; text needs ≥ 4.5, icons/graphics ≥ 3. Red #c62828 on #1e1e1e = 2.97 (fails even graphics) → lighter red for text, or white text on red badge (5.6). Combine with R35.3 colour-blind check + icon/shape, never colour alone.
- R65.2: level k = min/max over 2^k samples; choose coarsest level with ≤ 2000 buckets → full 4 M range uses level 12 (1024 pts), spike = 9 visible at every zoom, query < 1 ms. Fix: level 0 copied the raw array → share it (extra memory 2× raw, not 4×).
- R65.3: uniform grid (16 px cells), search cells within 5 px radius. String keys "i,j" gave 9×; numeric key i*65536+j → 14×, identical results. Rebuild grid on zoom/pan (or index in data space).

## R66 (stream B) AI cycle 7, harder
- R66.1 confident learning (out-of-fold proba + per-class thresholds): noise estimate 7.7 % vs true 8 %, flag precision about 79 %, recall 76 % (limited by class overlap). First assert precision > 0.8 failed. Retraining without flagged rows gives no accuracy gain: boosted trees are robust to symmetric noise, so the value is the cleaned label list.
- R66.2 importance weighting from a domain classifier: the weighted sim-holdout accuracy is closer to the true flight accuracy than the plain holdout. This only covers covariate shift; a new class (heavy ions) needs an OOD gate.
- R66.3 GMM + BIC: expected 3 populations, got k=2. The rare 3 % electron band merges with protons and purity 0.975 hides it. Lesson: unsupervised k undercounts rare species; use physics features, sim templates or expected rates.

## Round 67 (stream A, 19 Dec 22:53 UTC) — coding (Python), cycle 7 (harder) — solver `code/r67.py`
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 67 | R67.1 | streaming median/p95 in O(1) memory | harder (cycle 7) | ~3 min | 3 | onboard_kit.P2Quantile (new) |
| 67 | R67.2 | async pipeline, backpressure, clean shutdown, error path | harder | ~2 min | 4 | onboard_kit.bounded_pipeline (new, TaskGroup) |
| 67 | R67.3 | float32 accumulation stall | harder | ~1 min | 2 | onboard_kit.kahan_sum_f32 (new) |

- R67.1: P² keeps 5 markers and adjusts them with a parabolic (fallback linear) formula: lognormal median 0.998 = exact, p95 5.154 vs 5.162. For ties in integer counts it returns the tie value. Use when you can't store samples onboard (alt: fixed log histogram, R27.1).
- R67.2: one task per stage, asyncio.Queue(maxsize) → backpressure; STOP sentinel flows through all stages so nothing hangs; asyncio.TaskGroup (3.11+) cancels siblings on first error and raises ExceptionGroup (catch with except*). 9 896 = 10 000 − 104 dropped, order kept.
- R67.3: float32 has 24-bit mantissa: 16 777 216 + 1 = 16 777 216 → yearly total stuck at 2^24. numpy sum is pairwise (exact here), Kahan exact; best: integer counters (uint32/uint64) for counts, float only for derived rates. C#: same with float; use long / decimal.

## R68 (stream B) telemetry plotting + anomaly cycle 7, harder
- R68.1 decimation of 100 d at 1 Hz: stride sampling drops the single-sample glitch. Min-max and LTTB keep it. Kit gap: pure-Python minmax_decimate takes 944 ms, so I added minmax_decimate_np (30 ms). LTTB 46 ms.
- R68.2 slow degradation confounded with the beta-angle season: the naive slope is about 0 (-0.04 C/yr). OLS with |beta| + eclipse covariates gives +0.86 ± 0.26 C/yr (true +1.46, within 2.3 sigma). AR(1) inflation is needed on sigma, and you need at least one full beta cycle before you can claim a trend.
- R68.3 sensor-pair EWMA residual: alarm 15.8 h into the drift (33 mC divergence) while the limits are never hit. Two sensors only tell you that they disagree; a third sensor or a thermal model breaks the tie.

## Audit note 4 (20 Dec 06:10 Bangkok, audit thread) — red-team of R22–R67 (MATCH-claim lines + spot maths)
- MATCH facts used in drills all consistent with papers: 6 modes incl. Flux ‹V›, TMR ‹V›, L1/L2 vs L6/L7 facing ‹V›, 25–100 MeV protons / punch-through above ~100 MeV ‹V›, 4 DSSD layers ‹V›; data policy, CN path, Queqiao-2 path correctly ‹U›.
- Re-computed ✓: R31.1 Moon half-angle 63.7°, 28 % sky; R41 β* 63.7°, eclipse 45.1 min, ~107 full-sun days/yr; R51.1 Δv 1.03/4.13 m/s, 17–66 kg/yr; CCSDS randomizer x⁸+x⁷+x⁵+x³+1 → ff 48 0e c0 9a 0d 70 bc ‹S›.
- No new errors found. Rates use ~1 trigger/s (c17 applied).

## Round 69 (stream A, 19 Dec 23:07 UTC) — detector signals + peak fitting, cycle 7 (harder) — solver `code/r69.py`
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 69 | R69.1 | re-optimise shaping time as leakage grows | harder (cycle 7) | ~2 min | 3 | pulse_kit.enc_vs_tau (new) |
| 69 | R69.2 | baseline estimation at SEP rate | harder | ~2 min (1 test fix) | 3 | pulse_kit.baseline_estimates (new) |
| 69 | R69.3 | background-model systematic on line position | harder | ~3 min (1 setup change) | 4 | pulse_kit.fit_peak_bkg (new) |

- R69.1: series noise ∝ 1/τ, parallel (leakage shot) noise ∝ I·τ → τ_opt = √(a/b). Leakage ×10 (radiation, ‹U›) → τ_opt 4.0 → 1.27 µs; keeping 4 µs costs 28 % ENC. Make shaping time commandable; cooling reduces leakage. Shorter τ also helps pile-up at SEP rates.
- R69.2: whole-record average includes pulse tails → +38 ADC at 2000/s (energy scale shifts −). Gated median of pre-trigger window (gap 10 samples) +0.5 ADC. First version ran 1/s for 0.5 s → zero events (NaN) → 20/s.
- R69.3: fit const/lin/quad background; accept models by χ²/ndf; spread of accepted μ = systematic. Here const is rejected (biased −0.5) and lin/quad agree (syst 0.01 ≪ stat 0.43) — report both terms anyway; at high stats the systematic would dominate.

## R70 (stream B) pipeline (CCSDS, SQL) cycle 7, harder
- R70.1 COP-1 FARM model: my test expected a late duplicate N(S)=3 at V(R)=9 to be discarded. In the spec it is 6 behind, which is beyond NW=5, so it is LOCKOUT. The test was wrong, not FARM. A stale frame from an old session also locks out; recovery is Unlock + Set V(R) BC frames.
- R70.2 merge across a 14-bit wrap: unwrap seq with OBT, ROW_NUMBER (crc_ok desc, rs_corr asc, ert), LAG gaps found 15/15. The first SQL used a correlated MIN(obt) per row and took 81 s; a CTE once per APID takes 0.15 s. Naive DISTINCT(apid,seq) loses 3600 packets to aliasing.
- R70.3 nondeterministic reprocessing: the first test showed NO difference because Python 3.12 sum() is compensated (numpy is pairwise). A plain accumulation loop gives a different hash for 1, 4 and 7 workers; fsum gives identical hashes.

## Round 71 (stream A, 19 Dec 23:21 UTC) — spacecraft basics, cycle 7 (harder) — solver `code/r71.py`
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 71 | R71.1 | attitude at event time from sparse packets | harder (cycle 7) | ~2 min | 3 | gnc_kit.q_continuity/interp_attitude (new) |
| 71 | R71.2 | magnetotail days per lunation | harder | ~1 min | 2 | gnc_kit.magnetotail_days (new) |
| 71 | R71.3 | star-tracker mounting vs Moon/Sun outage | harder | ~4 min (1 model fix) | 4 | gnc_kit.st_outage_fraction (axis option) |

- R71.1: telemetry may send q or −q (same attitude); interpolating across a sign flip passes near zero → 30.7° error. Fix: enforce dot(q_i, q_{i−1}) > 0, then slerp (exact for constant-rate slew) or normalised linear (0.0006° at 8° steps).
- R71.2: tail as cylinder of half-width W at 60.3 R_E → ±asin(W/60.3) around full Moon: 3–7 days per month ‹U›. Flag these periods (plasma-sheet electrons) before comparing quiet-time rates.
- R71.3: first model asserted Moon blocks at tilt 60° — wrong: boresight only needs > 88.7° from nadir. The real limit is the Sun, which sweeps the orbit plane once per orbit: tilting in-plane (toward velocity) doesn't help (19.3 % at β 0); tilting ≥ 45° toward the orbit normal away from the Sun → 0 % at all β; needs a yaw flip when β changes sign. ‹U› exclusion angles 25°/35°.

## R72 (stream B) architecture cycle 8, harder
- R72.1 fault tree, rare-event approximation vs exact inclusion-exclusion: the redundant ingest pair looks like 8e-5, but a beta=0.1 common cause makes it 1e-3, the largest cut set, so P(top) roughly doubles. Fix with separate power/room and diverse patch days.
- R72.2 CTMC with coverage: a redundant pair is 1.8 min/yr at perfect failover, 50 min/yr at c=0.95 with 4 h manual recovery, and 196 min/yr at c=0.8. Downtime is about lam(1-c)T_manual, so testing failover and fast paging matter more than another spare.
- R72.3 a last-write-wins register drops about half the events after a partition; a G-counter (per-site slots, max merge) is exact. Science data itself goes to a single writer per APID plus replay, not to a CRDT.

## Round 73 (stream A, 19 Dec 23:35 UTC) — database, cycle 8 (harder) — solver `code/r73.py`
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 73 | R73.1 | full-text search of operator logbook | harder (cycle 8) | ~2 min | 3 | sql_kit.FTS_DDL/FTS_SEARCH_SQL (new) |
| 73 | R73.2 | write skew on mode bookings | harder | ~3 min (1 kit extension) | 4 | sql_kit.SCHED_DDL/book_mode (new) |
| 73 | R73.3 | long (EAV) vs wide HK table | harder | ~2 min | 3 | — |

- R73.1: FTS5 external-content table + trigger; porter stemming matches ramping/stopped from "ramp AND stop"; bm25 ranking; 10× faster than double LIKE scan and finds what a phrase LIKE misses.
- R73.2: check overlap then insert = race. Autocommit (typical app code / PostgreSQL READ COMMITTED) → both bookings stored. SQLite single-writer: DEFERRED fails one at lock upgrade (SQLITE_BUSY → app must retry), IMMEDIATE serialises cleanly. PostgreSQL: EXCLUDE USING gist (tstzrange &&) or SERIALIZABLE + retry. First version had no autocommit case so the anomaly never showed → added it.
- R73.3: per-channel cadences make a wide table mostly NULL (31 % filled) and need ALTER TABLE per new channel; long table with PRIMARY KEY(ch, t) WITHOUT ROWID is faster for one-channel plots. Wide (or pivot view) for fixed-rate packets decoded together. TSDBs store long internally.

## R74 (stream B) back end cycle 8, harder
- R74.1 retry amplification: 4^3 = 64 DB calls per user request when the DB is dead. Retrying at one layer with a 10 % token budget keeps it about 1x. At a 10 % failure rate, layered retries are harmless (1.1x): storms come from full outages.
- R74.2 hash ring: mod-N 4->5 moves 80 % of keys (cold-cache stampede); a ring with 200 vnodes moves ~23 % with load max/mean 1.15; 1 vnode gives 2.84 imbalance.
- R74.3 AIMD concurrency limit: the first assert (p99 < half of fixed) FAILED. The sawtooth +1/tick overshoot plus 1-tick reaction keeps the AIMD p99 at about 1.5 s; p50 drops 1.5 s -> 0.39 s. Halving (x0.5) beats a gentle x0.9. For p99, use gradient/Vegas-style limits or queue-time-based shedding.

## Round 75 (stream A, 19 Dec 23:49 UTC) — front end, cycle 8 (harder) — test `code/r75_test.js` (node)
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 75 | R75.1 | shareable deep link to a dashboard view | harder (cycle 8) | ~2 min | 3 | fe_kit.encodeView/decodeView (new) |
| 75 | R75.2 | undo/redo for operator edits | harder | ~2 min | 3 | fe_kit.History (new) |
| 75 | R75.3 | late packets in a live plot | harder | ~2 min | 3 | fe_kit.SortedSeries (new) |

- R75.1: state → URLSearchParams in location.hash (no server round-trip, shareable in handover notes). Version field; validate on decode: whitelist channel names (no HTML injection), t1 > t0, enum mode; fall back to defaults and show warnings.
- R75.2: each command stores key/before/after; consecutive edits of same key within 500 ms merge (slider drag = 1 undo step, original before kept); new command clears redo; history capped.
- R75.3: data from the second station arrives up to 5 min late → appending breaks the line plot. Fast path append, else binary search + copyWithin; return dirty index → redraw only from there. 11 ms for 200 k inserts vs re-sorting.

## R76 (stream B) AI cycle 8, harder
- R76.1 BBSE label shift: the first run failed because a plain logistic classifier never predicts the 3 % electron class, so C has a zero row (cond = inf) and BBSE returns 0.001 vs true 0.20. With class_weight=balanced plus a bigger validation set (3k -> 30k, to get ~900 electrons), BBSE gives 0.206, while classify-and-count gives 0.402. Lesson: the estimator needs a classifier that predicts every class, and a well-conditioned C.
- R76.2 ACI: static conformal coverage falls to 0.44 after a noise regime change; ACI holds 0.90 by widening 0.34 -> 0.89.
- R76.3 nested CV: the selection bias was small here (0.734 vs 0.722), while the fold spread was ±0.067. A simple logistic model (0.772) beat the tuned GBDT. The run is slow (42 s, 72-pt grid x 25 fits); shrink the grid in the exam.

## Round 77 (stream A, 20 Dec 00:03 UTC) — coding (Python), cycle 8 (harder) — solver `code/r77.py`
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 77 | R77.1 | job run order + cycle detection | harder (cycle 8) | ~2 min | 3 | onboard_kit.topo_order (new) |
| 77 | R77.2 | downlink product selection: greedy vs DP | harder | ~3 min (1 example fix) | 3 | onboard_kit.knapsack_downlink/greedy_downlink (new) |
| 77 | R77.3 | sliding median despike | harder | ~1 min | 2 | onboard_kit.sliding_median (new) |

- R77.1: Kahn's algorithm with a min-heap → reproducible order; if nodes remain, walk prerequisites inside the leftover set to print a real cycle (l1_events ← calib_load ← qa_flags ← l1_events), not just "cycle exists". Python stdlib: graphlib.TopologicalSorter raises CycleError with the cycle too.
- R77.2: 0/1 knapsack DP over KB, O(n·B): 223 vs greedy-by-ratio 214 (greedy takes small high-ratio items and can't fit the big valuable one). First example had greedy = optimum → designed a counter-example. With many small items greedy is within ~0.5 %; use DP when a few big products dominate.
- R77.3: bisect.insort + remove keeps a sorted window (O(w) shift, fine for w ~ 60); identical to pandas rolling(61).median(); median ignores single-sample spikes so residual flags all 30.

## R78 (stream B) telemetry plotting + anomaly cycle 8, harder
- R78.1 Bayesian blocks: own DP (no astropy needed in the exam) agrees with astropy (5 blocks); finds both the step and the burst edges within seconds.
- R78.2 the first assert FAILED: the textbook h=5 (k=0.5) gives ARL0 of only 938 samples, about 15 h at 1-min sampling. Solving Siegmund for 30 d gives h=8.9; Monte Carlo gives 29.5 d, and the 1-sigma detection delay is 18 min. Autocorrelated HK must be prewhitened first.
- R78.3 lead-lag ordering recovers power -> temp -> noise along the chain, but the direct power->noise pair has the wrong sign (weak, low-pass). Only trust strong pairs, or use per-channel change-point onsets.

## Round 79 (stream A, 20 Dec 00:17 UTC) — detector signals + peak fitting, cycle 8 (harder) — solver `code/r79.py`
| Round | ID | Problem | Difficulty | Time | Steps | Kit |
|---|---|---|---|---|---|---|
| 79 | R79.1 | prescaled trigger + dead time rate reconstruction | harder (cycle 8) | ~2 min (1 setup fix) | 3 | pulse_kit.corrected_rate (new) |
| 79 | R79.2 | Birks quenching fit + energy correction | harder | ~2 min | 3 | pulse_kit.birks_light/fit_birks (new) |
| 79 | R79.3 | isotope (He-3/He-4) separation in dE-E | harder | ~3 min | 4 | pulse_kit.dee_mass (new) |

- R79.1: rate = counts × prescale / live time (from an onboard live-time counter, not computed). Error = √counts × prescale / live → prescale ×64 makes the error 8× larger than unprescaled. First setup had 60 µs dead time (live 99.5 %) despite the "30 %" title → 4 ms readout.
- R79.2: L = S·E/(1 + kB·dE/dx) → E/L = (1 + kB·dE/dx)/S is linear in dE/dx → one lstsq. kB 0.0124 vs 0.0126 cm/MeV ‹U›. Calibrate scintillator with each species or correct by dE/dx, otherwise alpha/proton energies are underestimated.
- R79.3: power-law range R ∝ A/Z²·(E/A)^1.75 gives PI = (E_tot^b − E_res^b)/Δx ∝ A^(b−1)Z², nearly energy-independent → 4.7 σ He-3/He-4 separation; plain dE/E ratio depends on energy. ‹U› toy range law.

## R80 (stream B) pipeline (CCSDS, SQL) cycle 8, harder, FINAL round
- R80.1 segment reassembly per APID with a seq-count wrap: a lost continuation drops the whole group (5/6 complete, byte-exact); the trailing LAST and the stray packet are flagged as orphans. The first test harness had a broken interleave sort; it was fixed (zip per APID).
- R80.2 interleave burst tolerance matches theory (16I-1)*8+1 bits for I = 1, 5 and 8. Fades longer than about 0.6 ms at 1 Mbps need replay, not FEC.
- R80.3 an additive UPSERT rollup is not idempotent: 3 replayed batches give n 7500 vs 6000. A ledger row in the same transaction fixes it, with periodic full-recompute reconciliation.
