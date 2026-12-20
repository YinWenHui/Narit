# Kit fixes from drills
| round | file | change | test |
|---|---|---|---|
| 1 | code/design_kit.py (NEW) | fmea(), mermaid_eam(), store_forward(), group_alarms() | r01.py passes, asserts on drain + grouping (child-first order too) |
| 2 | code/sql_kit.py (NEW) | explain, timed, CALIB_DDL + calib_at (bitemporal), RECAL_EVENTS_SQL, retention | r02.py asserts incl. retro-fix trap; ORDER BY bug fixed during drill |
| 2 | blueprints/bp2_database/README.md | appended 'Drill extension' section (tuning, bitemporal, retention) | — |
| 3 | code/stream_kit.py (NEW) | WatermarkWindows, TxConsumer, keyset_page, minmax_decimate, TokenBucket | r03.py asserts (exact means, crash/replay counts, spike kept, bucket counts) |
| 3 | blueprints/bp3_backend/README.md | appended 'Drill extension' (streaming correctness, large ranges) | — |
| 4 | code/ops_console.html (NEW) | hit map, ring buffer, alarm FSM, sim | drills/code/r04_test.js Playwright: correctness + 60 fps + FSM, 0 JS errors |
| 4 | blueprints/bp4_frontend/README.md | appended 'Drill extension' | — |
- R6 (19 Dec 10:20 UTC): pipeline_kit.frame_sync (ASM search+flywheel, CRC gate), stream_kit.downlink_plan (heap scheduler), calc_kit.simulate_dead_time (non-/paralyzable). Tested by drills/code/r06.py (all asserts pass).
| 5 | code/ai_edge_kit.py (NEW) | mlp_budget, quantize_int8, int8_forward, pot_threshold, mahalanobis_shrunk | r05.py asserts (AUC gap <0.02, POT within 25% of true, LW beats empirical) |
- R7 (19 Dec 10:40 UTC): tmkit.context_residual_flags, geo_baseline_flags (lat/lon bin → lat band → global fallback, returns src), n_of_m, n_of_m_fa_prob. Tested by drills/code/r07.py (all asserts pass).
| 8 | code/pulse_kit.py (NEW) | make_pulses, trapezoid, energy_from_trap, fast_trigger, pileup_flags, flattop_flags, fit_doublet | r08.py asserts; fixed during drill: fast k >= rise, trigger lag, doublet gain degeneracy |
- R9 (19 Dec 10:50 UTC): pipeline_kit cuc_decode/cuc_encode/time_correlate (lower-envelope)/obt_epochs (+ numpy import fix), sql_kit GAP_SQL + gap_report. Tested by drills/code/r09.py; check_env.py still passes.
| 10 | code/gnc_kit.py | ADDED q_from_dcm (Shepperd), triad(), eclipse_max_minutes() | r10.py asserts + 200 random q round trips |
- R11 (19 Dec 11:05 UTC): design_kit merge_best, event_budget, backlog_drain. Tested by drills/code/r11.py. Note: MATCH lunar orbit = no SAA (R7.2 is LEO-only).
| 12 | code/sql_kit.py | ADDED ROLLUP_DDL/REFRESH/HOURLY, LATEST_DDL/UPSERT, bucket_docs | r12.py asserts |
| PR5 review | code/pipeline_kit.py | ingest(): skip replayed CRC-good packets (apid,seq,body) before gap count/insert; stats.duplicates | same packet twice → 1 event, gaps 0; check_env ALL GOOD |
- R13 (19 Dec 11:20 UTC): stream_kit MicroBatcher, ResumableEventLog, publish_version. Tested by drills/code/r13.py.
| 15 | code/ai_edge_kit.py | ADDED psi, drift_monitor, tree_to_rules (integer thresholds, collapse same-class branches, executable), budget_triage | r15.py asserts incl. rules == tree on 10k events |
- R16 (19 Dec 16:00 UTC): pipeline_kit BitWriter/BitReader/pack_events/unpack_events, tmkit fit_track/best_track, stream_kit TcVerifier. Tested by drills/code/r16.py.
| 17 | code/tm_decoder.html (NEW) | worker decode + CRC + gaps + dedupe, IndexedDB, brushing | drills/code/r17_test.js: matches pipeline_kit.ingest on 618 packets, reload persistence, brush; 0 JS errors |
- R18 (19 Dec 16:15 UTC): tmkit poisson_cusum, peer_ratio_flags (per-ch baseline before cross-ch median; trailing mean + warm-up), layer_consistency. Tested by drills/code/r18.py. Note: quiet rate ≈ 1 ev/s (audit) supersedes R11.2's 7.5 ev/s.
| 19 | code/pulse_kit.py | ADDED calib_fit (effective variance, cov, AIC), energy_unc, fit_moyal, temp_gain_correct | r19.py asserts (slope within 0.03 %/degC, MPV < 0.5 keV) |
- R20 (19 Dec 16:25 UTC): pipeline_kit DecoderRegistry; sql_kit COMPLETENESS_SQL, RELEASE_GATE_SQL, LINEAGE_SQL. Tested by drills/code/r20.py.
| 21 | code/gnc_kit.py | ADDED propagate_lunar (J2 + Earth 3rd body), periapsis_alt_series, slew_time_bang_bang, wheel_saturation_time, doppler_profile | r21.py asserts (2-body conserves, Doppler 45–47 kHz, slew formula) |
| 22 | code/design_kit.py | ADDED availability (series/parallel), erlang_c, workers_for_wait | r22.py asserts |
- R23 (19 Dec 17:55 UTC): sql_kit pick_resolution (raw/1min/1h/1d), STITCH_SQL. Tested by drills/code/r23.py.
| 24 | code/stream_kit.py | ADDED schema_compat (direction), IdempotentIngest, CircuitBreaker, backoff_delays | r24.py asserts |
- R25 (19 Dec 18:05 UTC): new code/fe_kit.js (poissonCI, adaptiveRate, lttb, AlarmView), browser + Node. Tested by drills/code/r25_test.js.
| 26 | code/ai_edge_kit.py | ADDED conformal_threshold, isolate_fault (pca/rbc/conditional), bocpd_poisson | r26.py asserts; R26.2 hypothesis rejected and recorded |
- R27 (19 Dec 18:25 UTC): new code/onboard_kit.py (log_bin_int, log_bin_edges, unwrap_counter, match_clock_domains with all-pairs coarse offset, trigger_golden, trigger_fast). Tested by drills/code/r27.py.
| 28 | code/tmkit.py | ADDED rate_jump_flags, mode_limit_flags, plot_gappy, orbit_fold | r28.py asserts |
- R29 (19 Dec 18:45 UTC): pulse_kit fit_peak_poisson (Cash + Hessian errors), fit_peak_neyman, snip_background (+smooth, bias documented), sipm_saturation/sipm_desaturate. Tested by drills/code/r29.py.
| 30 | code/pipeline_kit.py | ADDED dag_rebuild (content hash), scan_dropbox (manifest + .done) | r30.py asserts; R30.3 needs pyarrow |
- R31 (19 Dec 18:55 UTC): gnc_kit body_blockage, cone_inside_disk, gyro_st_kalman (Q tuning note), pitch_angle. Tested by drills/code/r31.py.
| 32 | code/design_kit.py | ADDED onboard_tradeoff, decision_matrix (flip points), latency_mc | r32.py asserts |
- R33 (19 Dec 19:05 UTC): sql_kit ASOF_SQL (+PG/DuckDB notes), ROLLING_Z_SQL. Tested by drills/code/r33.py.
| 34 | code/stream_kit.py | ADDED AlertStore (optimistic concurrency), Outbox (transactional outbox + relay), EMBARGO_SQL | r34.py asserts |
- R35 (19 Dec 19:20 UTC): fe_kit.js lambertBin, fluxMap, visibleRows, toLab, minDeltaE (Machado CVD). Tested by drills/code/r35_test.js.
| 36 | code/ai_edge_kit.py | ADDED gain_from_peak, active_learning, bootstrap_ci | r36.py asserts |
- R37 (19 Dec 19:35 UTC): onboard_kit tmr_vote, tmr_fail_prob, tmr_mc, plan_modes, CountMinTopK. Tested by drills/code/r37.py.
| 38 | code/tmkit.py | ADDED stuck_flags, bitflip_flags (MAD floor 1 LSB), duty_per_window, trend_test, noise_ratio | r38.py asserts |
- R39 (19 Dec 19:50 UTC): pulse_kit unfold_bayes, truncated_mean, separation_power, cfd_time, leading_edge_time. Tested by drills/code/r39.py.
| 40 | code/pipeline_kit.py, sql_kit.py | ADDED load_defs/decode_versioned (length guard), bench_batches; LINEAGE_DDL/AFFECTED_SQL | r40.py asserts |
- R41 (19 Dec 20:00 UTC): gnc_kit beta_series, pd_gains, pd_slew, panel_energy_factor. Tested by drills/code/r41.py.
| 42 | code/design_kit.py | ADDED spof, backup_options (normal vs site-loss RPO), storage_plan | r42.py asserts |
- R43 (19 Dec 20:15 UTC): sql_kit ISLANDS_SQL, GOOD_EVENTS_NAIVE/RTREE/FAST_SQL (R*Tree float32 note), P95_SQL. Tested by drills/code/r43.py (~60 s, naive + R*Tree are slow on purpose).
| 44 | code/stream_kit.py | ADDED SingleFlightCache (SWR), Broadcaster (bounded fan-out + RESYNC), lease job queue | r44.py asserts |
- R45 (19 Dec 20:28 UTC): fe_kit.js timeTicks (zone-aligned), TileCache (LRU byte budget + prefetch). Tested by drills/code/r45_test.js.
| 46 | code/ai_edge_kit.py | ADDED ece, cost_threshold, expected_cost, distill (soft) | r46.py asserts |
- R47 (19 Dec 20:42 UTC): onboard_kit ccsds_pn, rice_encode/rice_decode, q15_iir_lowpass/q15_iir_naive. Tested by drills/code/r47.py.
| 48 | code/tmkit.py | ADDED rls_arx1, alarm_hysteresis, phase_weighted_mean | r48.py asserts |
- R49 (19 Dec 20:55 UTC): pulse_kit optimal_filter, line_search_lrt, crosstalk_matrix. Tested by drills/code/r49.py.
| 50 | code/pipeline_kit.py | ADDED QF bitmask + QF_SQL, unwrap_frame_count (ERT-assisted), hash_chain/verify_chain | r50.py asserts |
- R51 (19 Dec 21:12 UTC): gnc_kit wahba_svd, periapsis_raise_dv, rocket_mass, gravity_gradient_torque. Note: wheel_saturation_time returns SECONDS. Tested by drills/code/r51.py.
| 52 | code/design_kit.py | ADDED tco, quorum_stale (Monte Carlo), shed_plan | r52.py asserts |
- R53 (19 Dec 21:22 UTC): sql_kit DAILY_MV_DDL (trigger-maintained view), TOPN_WINDOW_SQL, TOPN_CORRELATED_SQL. Tested by drills/code/r53.py.
| 54 | code/stream_kit.py | ADDED MIGRATION_STEPS (expand/contract), drr, span_breakdown | r54.py asserts |
- R55 (19 Dec 21:36 UTC): fe_kit.js calendarTicks, latestWins (AbortController + debounce), symlog/symlogInv. Tested by drills/code/r55_test.js.
| 56 | code/ai_edge_kit.py | ADDED robust_maha (MCD), bh_reject, group_permutation_importance | r56.py asserts |
| 58 | code/tmkit.py | ADDED ls_peaks (alias-aware peak list), discord (matrix profile), phase_envelope/outside_fraction | r58.py asserts |
- R57 (19 Dec 22:05 UTC): onboard_kit gf_mul, rs_generator, rs_encode, rs_syndromes, calib_lookup_vec. Known limits found by tests: pack_events nhit ≤ 255; Rice needs escape code for huge residuals. Tested by drills/code/r57.py (needs hypothesis).
| 59 | code/pulse_kit.py | ADDED eta_calibrate, resolution_budget (fix_F option), dead_layer_fit | r59.py asserts |
- R60 (19 Dec 22:12 UTC): pipeline_kit vc_demux, STAGING_VALIDATE_SQL. Tested by drills/code/r60.py.
| 61 | code/gnc_kit.py | ADDED pointing_budget, radiator_temp/area, view_factor_sphere, along_track_drift | r61.py asserts |
- R62: design_kit + restore_critical_path, burn_rate_alert (min_bad guard for coarse SLIs), time_budget; added numpy import to design_kit.
| 63 | code/sql_kit.py | ADDED log-histogram quantile rollup (HIST_*), plan(), bitset/bitset_or_count | r63.py asserts |
- R64: stream_kit + erlang_c, min_servers, hedge_latency, cas_update. Tested by drills/code/r64.py.
| 65 | code/fe_kit.js | ADDED relLum/contrast/bestText, MinMaxPyramid (shared level 0), GridIndex (numeric keys) | r65_test.js asserts |
- R66: ai_edge_kit + confident_learning, shift_weights (domain-classifier importance weights + ESS + AUC), gmm_bic_select. Tested by drills/code/r66.py.
| 67 | code/onboard_kit.py | ADDED P2Quantile, bounded_pipeline (asyncio TaskGroup), kahan_sum_f32 | r67.py asserts |
- R68: tmkit + lttb, trend_with_covariates (AR1-inflated sigma), pair_break_ewma; stream_kit + minmax_decimate_np (30x faster). Tested by drills/code/r68.py.
| 69 | code/pulse_kit.py | ADDED enc_vs_tau, baseline_estimates (gated median), fit_peak_bkg (const/lin/quad) | r69.py asserts |
- R70: pipeline_kit + farm1 (COP-1 FARM), MERGE_STATIONS_SQL (wrap-safe, CTE not correlated subquery), GAPS_SQL, l1_digest. Tested by drills/code/r70.py.
| 71 | code/gnc_kit.py | ADDED q_continuity, interp_attitude, magnetotail_days, st_outage_fraction (axis) | r71.py asserts |
- R72: design_kit + fault_tree (cut sets, exact IE), beta_factor, markov_standby (CTMC coverage), GCounter CRDT. Tested by drills/code/r72.py.
| 73 | code/sql_kit.py | ADDED FTS5 logbook DDL/search, SCHED_DDL + book_mode (autocommit/deferred/immediate) | r73.py asserts |
- R74: stream_kit + retry_amplification, RetryBudget, HashRing (vnodes), aimd_limit. Tested by drills/code/r74.py.
| 75 | code/fe_kit.js | ADDED encodeView/decodeView, History (merge), SortedSeries | r75_test.js asserts |
- R76: ai_edge_kit + bbse_priors, confusion_joint, aci_intervals. Tested by drills/code/r76.py (42 s, nested CV).
| 77 | code/onboard_kit.py | ADDED topo_order (cycle path), knapsack_downlink/greedy_downlink, sliding_median | r77.py asserts |
- R78: tmkit + bayesian_blocks_events (no astropy), cusum_arl (MC + Siegmund), lead_lag. Tested by drills/code/r78.py.
| 79 | code/pulse_kit.py | ADDED corrected_rate (prescale+live), birks_light/fit_birks, dee_mass (PI) | r79.py asserts |
- R80: pipeline_kit + reassemble_segments, rs_interleave_ok, ROLLUP_DDL + apply_batch (ledger-guarded upsert). Tested by drills/code/r80.py.
