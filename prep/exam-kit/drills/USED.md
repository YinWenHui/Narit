# Used drill problems (IDs + one-line gist)
R1.1 E/M/A monitoring diagram + FMEA (orbiter relay, 40 HK ch)
R1.2 store-and-forward sizing 16 kbit/s, 2 passes/day, 15-min alarm latency → onboard
R1.3 alarm storm after latch-up → root-cause grouping
R2.1 slow dashboard query: function on column + LIKE, covering index
R2.2 bitemporal per-strip calibration, retroactive fix, as-reported vs best
R2.3 retention tiers raw/1min/1h storage 10 y
R3.1 two-station out-of-order HK, event-time windows + watermark + late corrections
R3.2 consumer crash mid-batch, offset committed in same txn, replay idempotent
R3.3 30-day query: keyset pagination + min-max decimation + token bucket
R4.1 live strip hit map 2x32x32 at 2000 ev/s, rAF + typed arrays, log scale, decay
R4.2 ring buffer 600 s rate plot + stale-data banner
R4.3 alarm FSM unack/ack/RTN/shelve, colour-blind safe
R6.1 ASM 0x1ACFFC1D frame sync in noisy stream, CRC reject false ASM, flywheel lock
R6.2 downlink scheduler: drop expired, prio > deadline > FIFO, byte budget greedy (heap)
R6.3 dead-time simulator non-paralyzable/paralyzable vs formula
R5.1 int8 autoencoder 12-8-3-8-12 onboard: params/MACs/latency + AUC float vs int8
R5.2 EVT/POT GPD threshold for 1 FA/30 days from 2 days heavy-tailed scores
R5.3 Mahalanobis p=40 n=50: ill-conditioned cov, Ledoit-Wolf shrinkage
R7.1 contextual anomaly: leakage current vs temperature (log fit residual), limits miss +30 % at cold
R7.2 SAA-aware rate anomaly: lat/lon bin baseline, ground-track coverage needs >= 1 day training
R7.3 N-of-M persistence: FA/day (binomial) vs detection delay, 2-sigma step
R8.1 trapezoid shaper + pole-zero vs naive max-baseline (resolution, ballistic deficit)
R8.2 pile-up: fast/slow filters, neighbour window + flat-top check, false sum peak removed
R8.3 Am-241 5.486/5.443 doublet: fixed separation + ratio, single-EMG bias, gain degeneracy
R9.1 time correlation OBT->UTC (CUC 4+2), variable ground delay → lower-envelope fit, 35 ppm drift
R9.2 onboard reboot OBT reset → clock epochs, naive OBT sort interleaves
R9.3 idempotent ingest (PK + INSERT OR IGNORE) + SQL LAG gap report with 14-bit wrap per APID/epoch
R10.1 lunar 100 km polar orbit: period, max eclipse, beta*, battery Wh
R10.2 Earth occultation fraction from lunar polar orbit + X-band link + daily MB
R10.3 TRIAD zenith/Sun attitude quaternion, panel-Sun angle, pointing error
R11.1 E/M/A MATCH ground segment via CNSA delivery, multi-station merge_best (CRC > bit err > earliest)
R11.2 sizing: geometric factor → GCR event rate, event budget, SEP x1000 → Flux mode, 5-y storage
R11.3 3-day delivery outage + SEP burst: backlog drain vs capacity + FMEA ranked
R12.1 avg-of-avg bug with link dropout; n/sum/sumsq/min/max rollup + late-window refresh
R12.2 latest-value upsert WHERE excluded.t > latest.t vs INSERT OR REPLACE
R12.3 NoSQL bucket pattern per minute vs relational events, 16 MB limit, json_each histogram
R13.1 SEP x1000 burst: commit-per-row vs micro-batch (size/time flush), bounded queue backpressure
R13.2 reprocess new calib while serving: versioned rows + atomic view switch, rollback, pinned API
R13.3 SSE reconnect Last-Event-ID: replay from ring vs resync (snapshot + subscribe)
R15.1 label-free drift monitor PSI+KS on Am-241 peak, gain +2 % ramp → retrain trigger
R15.2 dE-E particle ID depth-3 tree → integer FPGA rules, balanced class weight for rare alpha
R15.3 downlink triage top-k by score at 2/5/10 % budget vs random, plus unbiased counts + random sample
R16.1 bit-packed zero-suppressed event format (22 bit/hit) BitWriter/BitReader, XOR, resync on 0xEB90
R16.2 straight-line track fit 4 DSSD layers + noise hits, combinatorial min chi2, acceptance bias
R16.3 TC verification FSM: accept/exec timeouts, retry same id (dedupe), reject no-retry, late reports
R17.1 browser CCSDS decode in Web Worker (DataView, CRC JS) == Python ingest stats incl. replay
R17.2 IndexedDB persistence across reload (file:// opaque-origin trap)
R17.3 linked brushing plot→table, UTC + Bangkok display
R18.1 1 ev/s trigger rate -30 %: Gaussian z on 10-s bins vs Poisson LLR CUSUM, h for 30 d no FA
R18.2 16 SiPM bias currents: peer-ratio (per-ch baseline then cross-ch median) catches +1 %/day drift
R18.3 rate jump real (all layers, shares kept) vs one noisy layer: chi2 of layer shares
R19.1 Pu/Am/Cm 3-line weighted calibration, lin vs quad AIC, sigma_E inside vs extrapolated
R19.2 in-flight MIP Moyal/Landau MPV precision vs time at ~1 trigger/s
R19.3 gain vs temperature over lunar orbit: T-binned MPV fit, -0.2 %/degC, corrected width
R20.1 firmware update changes HK layout: (apid, layout byte) decoder registry + quarantine table
R20.2 daily completeness from seq span (unwrapped) + release gate 99 % or 7 days flagged (SQL)
R20.3 lineage SQL: L2 products that used bad calib v3 strip 7 in a time range
R21.1 LLO 100 km 28-day propagation 2-body/J2/Earth 3rd body → mascons dominate decay
R21.2 X-band Doppler ±46 kHz, rate 41 Hz/s, light time 1.21–1.35 s, OBT tagging
R21.3 slew bang-bang vs rate-limited, wheel saturation 2.3 d, no magnetorquers at Moon
R22.1 series/parallel availability of ground chain, best redundancy = replay at delivery
R22.2 Erlang C workers for pass dump 244 pkt/s, quiet 0.05 pkt/s
R22.3 security zones DMZ, data diode, TC 2-person signed, WORM L0
R23.1 retention DELETE vs DROP partition: time, file size not returned, VACUUM cost
R23.2 resolution router (raw/1min/1h/1d ≤ 2000 pts) + stitched rollup + raw open tail == truth
R23.3 event index choice (none/(t)/(layer,t)/covering) + partial index for rare alpha, EXPLAIN
R24.1 API v1->v2 breaking changes, response vs request direction, /v2 + Deprecation/Sunset
R24.2 idempotency keys + body hash in same txn, 278 retries -> 1000 rows, 422 on reuse
R24.3 circuit breaker 600 -> 14 calls during outage, jittered exponential backoff
R25.1 1 ev/s rate plot: 1-s bins mostly empty → adaptive N≥100 bins + Poisson 68 % band
R25.2 LTTB downsample 200k→2000 keeps 1-sample spike vs stride subsampling
R25.3 alarm flood UI: dedupe (channel,rule) window, unacked>severity>recent sort, toast cap + rate limit
R26.1 conformal band per regime (eclipse/sun) vs Gaussian global sd, coverage + 0.5 C fault
R26.2 fault isolation PCA vs RBC vs conditional: tie, isolatable fault size table
R26.3 BOCPD Poisson-Gamma on 1/s counts, -30 % detected 280 s, no post-change rate needed
R27.1 Flux mode integer-only log-binned histogram (CLZ + 3 mantissa bits), 112 bins for 14-bit ADC
R27.2 event builder 2 clock domains: 32-bit 40 MHz wrap, 3.2 s offset > 1 s spacing, 50 ppm drift
R27.3 FPGA trigger golden model (clock loop) vs numpy fast model bit-exact, dead time, accidentals
R28.1 variable cadence + occultation gaps: per-second jump with gap guard, NaN-broken plot
R28.2 mode-aware limit table (MATCH modes) + settle time vs flat limits
R28.3 orbit-fold superposed-epoch heatmap shows +0.3 C/h warming under +-12 C cycle
R29.1 150-count cal peak: Poisson ML (Cash) unbiased vs Neyman chi2 area -20 %, sigma low, 300 toys
R29.2 peak on steep exp continuum: straight-line sidebands vs SNIP (noise-clipping bias) vs local exp+gauss fit
R29.3 BGO SiPM saturation N(1-exp(-npe/N)): fit N cells, desaturate, flag > 0.9 N
R30.1 content-hash DAG minimal rebuild after strip calib / code change
R30.2 partner drop folder: manifest sha256 + .done marker, partial/bad/unlisted
R30.3 L1 Parquet: 360 small pass files vs day partitions, pruning 67 -> 4 ms
R31.1 Moon disk 63.7 deg at 200 km blocks 28 % of sky; bottom telescope cone (33 deg) sees only Moon (albedo)
R31.2 1-axis gyro + star tracker Kalman [angle, bias], 1 deg/h bias, 10-min ST outage, Q tuning
R31.3 particle direction body→inertial with quaternion → pitch angle to IMF, attitude-dependent band
R32.1 onboard vs raw: quiet 1.6 % link send raw, SEP 1600 % link → onboard histograms
R32.2 ADR weighted matrix TSDB/Influx/Parquet+DuckDB with weight-flip sensitivity
R32.3 Moon→dashboard latency Monte Carlo P50 37 / P95 134 min, partner delivery dominates
R33.1 SQLite rollback journal vs WAL: 1 writer + 3 dashboard readers, throughput + p95 latency
R33.2 as-of join events → latest 1 Hz attitude (correlated subquery / LATERAL / DuckDB ASOF), index, age flag
R33.3 rolling 60-row z-score with SQL window functions == pandas shift+rolling
R34.1 lost update two operators, version/ETag If-Match 412, merge
R34.2 transactional outbox crash before commit / after publish, consumer dedupe 6->5
R34.3 role + 12-month embargo policy SQL team/partner/public (RLS idea)
R35.1 sky map of track directions: equal-area Lambert bins + exposure correction, isotropic → flat chi2
R35.2 virtualised table 1 M events: visible rows + overscan + padding
R35.3 alarm palette under deutan/protan (Machado CVD → Lab ΔE): red/green fails, Okabe-Ito passes
R36.1 sim-to-flight shift: dE-E particle ID trained on sim, flight gain -20 % + noise; alpha F1 0.76 -> 0.99 after MIP-peak gain fix (unlabelled)
R36.2 active learning 60 labels, rare alpha 2 %: margin sampling macro-F1 0.73 vs random 0.66 (random misses alpha)
R36.3 8 labelled anomalies, IsolationForest at 1 % FA: recall 2/8, bootstrap [0,0.60], Clopper-Pearson [0.03,0.65]; 29 needed for 0.9 claim
R37.1 TMR vote + scrubbing: P(uncorrectable) vs scrub interval (linear in T), MC check 154 vs 154
R37.2 instrument mode timeline from overlapping prioritized requests (sweep line)
R37.3 hot-strip top-k with Count-Min sketch + candidate set vs exact, overcount bound
R38.1 quantised 12-bit thermistor: stuck detection min run from P(same)=0.33 -> L=13 (naive L=5 = 799 false), bit flips via XOR single-bit vs median
R38.2 heater duty per orbit 60 d creep +3 %/30d with 27.3 d term + safe-mode outliers: Theil-Sen biased 2.66, Huber + sin/cos 3.14, MK p 1e-55, limit 0.6 never hits
R38.3 bias-voltage noise doubles: rolling MAD-of-diff ratio detects at 47.98 h; mean-decimated plot p-p 23 mV vs min-max 888 mV
R39.1 unfold proton spectrum from BGO deposit with punch-through: 1-D degenerate, + bottom-layer flag → Bayes 4 it 7 %
R39.2 dE/dx 4 DSSD layers Landau tails: truncated mean (drop max) 11.1 σ vs mean 9.7 σ p/He
R39.3 SiPM/BGO pulse timing: leading-edge walk 1.0 ns spread vs CFD 30 % 0.13 ns
R40.1 firmware changes HK layout: versioned packet definitions (MIB/XTCE-like) chosen by packet OBT not receive time; length guard; same-length reorder = silent garbage → fmt_ver in sec header
R40.2 SQLite ingest commit per row 1.8k rows/s vs batch 100 126k vs 10k 923k rows/s; 30-day 1 Hz backlog 25 min vs <1 s
R40.3 bad calib v3 → recursive CTE over lineage (diamond, UNION dedupe): L1/L2 days 3-5 + monthly L3, not weekly QL
R41.1 beta angle over a year, polar LLO 200 km: ±89°, max eclipse 45 min, 107 full-sun days in 2 seasons
R41.2 PD slew gains from wn/zeta (kp=I wn², kd=2ζwnI) vs sim; torque saturation → 68 % overshoot
R41.3 solar panel orbit-avg factor vs beta: body-fixed zenith vs 1-axis vs 2-axis
R42.1 SPOF hunt MATCH→dashboard graph (BFS node removal): 7 SPOFs → after dual ingest/DB replica/2 API only CE7, CNSA GS, CNSA DC (outside NARIT)
R42.2 archive backup options RPO / site-loss RPO / RTO: same-room NAS inf, cloud 25 h / 28 h restore, tiered hot-first + L0 re-fetch 2.5 h
R42.3 storage plan 5 (+3) yr: L0 + L1/L2 versions x replicas, baseline 8 TB vs pessimistic 115 TB (x14)
R43.1 gaps-and-islands HV-on runs (ROW_NUMBER difference) + telemetry-gap split (LAG dt > max_gap)
R43.2 events in OBS mode minus bad-quality intervals: naive EXISTS vs R*Tree (float32!) vs as-of + bounded range x39
R43.3 exact per-day p95 in SQLite via ROW_NUMBER/COUNT window == numpy
R44.1 cache stampede: 200 dashboards, naive 200 queries vs single-flight 1 vs stale-while-revalidate 1 background (0.03 s)
R44.2 SSE fan-out, 1 slow client: bounded per-client deque, drop-oldest + RESYNC marker, 50 fast clients unaffected
R44.3 SQLite lease job queue (UPDATE..RETURNING / SKIP LOCKED): crash → re-lease, heartbeat, fenced zombie completion
R45.1 nice time-axis ticks 45 s..2 y, UTC vs Bangkok +7, label format by step, calendar caveat
R45.2 worker→main at SEP rate: per-event postMessage 549 k ev/s vs batched transferable 6 M ev/s
R45.3 LRU tile cache with byte budget + neighbour prefetch while panning: hit 39.5 → 69.8 %
R46.1 SEP-onset alert: NB overconfident ECE 0.035 → isotonic 0.003; Bayes threshold c_fp/(c_fp+c_fn)=0.0196 cuts cost/window 1.61 → 0.49
R46.2 grouped leakage: windows of the same SEP event in train+test, KFold 0.99 vs GroupKFold by event 0.51
R46.3 distil GBM teacher → depth-5 tree for FPGA: 400 labels PR-AUC 0.16, hard teacher labels 0.27, soft teacher prob 0.37 (teacher 0.43)
R47.1 CCSDS pseudo-randomizer LFSR x^8+x^7+x^5+x^3+1: ff 48 0e c0…, period 255, max 0-run 2048 → 7 bits
R47.2 adaptive Rice coding of HK deltas (zig-zag, per-block k) x4.08 vs zlib deltas x3.05, lossless
R47.3 Q15 IIR baseline: naive Q15 state dead band (stuck at 8 of 1000) vs extended accumulator exact
R48.1 online RLS ARX(1) on heater/temperature tracks thermal tau 90 → 130 s (contact degraded) within 0.15 day, limits never hit
R48.2 chattering alarm at 9.8 vs limit 10: plain 36/h, deadband alone 34/h, deadband + 10 s on-delay 0.2/h, real excursion kept
R48.3 phase-correlated gaps (cold side missing): naive mean 8.52 vs phase-weighted 5.02 C (true 5.00)
R49.1 optimal (matched) filter with measured 1/f + white noise PSD: 7.0 % vs max 9.8 % (biased +13 %) vs window 16.4 %
R49.2 weak line search, Poisson LRT scan: local Z 4.65 → global Z 3.29 from 2000 toys (look-elsewhere)
R49.3 DSSD strip crosstalk matrix from single-strip events, solve → neighbour ghosts 3 → 0
R50.1 quality bitmask: L0→L1 OR-propagation, blocking vs info flags (eclipse), SQL (qf & :block)=0 → 6139 good vs naive qf==0 4652, good fraction per hour
R50.2 8-bit VC frame counter wraps: 40 s outage (404 frames) seen as 147 by modulo; receive-time-assisted unwrap gives 407 exactly
R50.3 hash-chained L0 manifest (h_i = sha256(h_{i-1}||sha256(file))): first mismatch at edit 6 / delete 3 / reorder 2; publish head outside archive
R51.1 LLO station keeping: periapsis drift 5–20 km/month → 1–4 m/s per burn, 25–99 m/s/yr, 17–66 kg/yr
R51.2 optimal Wahba (SVD ≡ q-method/QUEST) 3 weighted sensors 0.48° vs TRIAD 0.66° median
R51.3 gravity-gradient 1.4e-4 Nm + SRP at LLO → wheels saturate 1.7 / 13 d, thruster dump 20 N s ≈ 9 g
R52.1 8-yr TCO on-prem rack (refresh yr 6) vs cloud: low egress crosses in year 8, 20 TB/month public downloads crosses in year 3
R52.2 3 replicas (HQ/observatory/cloud), lag Exp(2 s), read 0.5 s after write: R1W1 62 % stale, R1W2 33 %, R+W>N 0 %
R52.3 degradation ladder by priority/load: at 50 % capacity keep L0 write, alarms, live HK; shed quicklook, L1, ML, portal, reprocessing
R53.1 incremental daily view via SQLite triggers (insert/delete/update) == recompute after late data + reprocessing
R53.2 top-3 hot strips per layer per day: ROW_NUMBER window vs correlated count (same here: aggregate dominates)
R53.3 HK JSON blobs: json_extract scan 54 ms vs generated column + index 0.01 ms
R54.1 zero-downtime rename hv→hv_volts: expand + trigger for v1 writers + batched backfill + dual-write + contract (DROP COLUMN), 0 nulls/mismatches
R54.2 partner bulk export floods API: FIFO ops done at slot 319 vs deficit round robin (weights 1:2:1) slot 38
R54.3 trace spans: self time (minus union of children), p95 share in slowest 5 %: db_query 88 % (8 % slow queries), not render
R55.1 calendar-aware month/year ticks in Bangkok zone (fix of R45 caveat), ticks on the 1st 00:00 local
R55.2 search box race: naive shows stale "L", AbortController latest-wins + debounce shows "L3s7" with 1 request
R55.3 symlog axis for counts with zeros/negatives, exact inverse
R56.1 training data with 6 % fault samples: classic Mahalanobis recall 0.06 vs MinCovDet (MCD) recall 1.00 at chi2 0.999
R56.2 400 channels every 10 min: per-channel 1e-3 → 61 false alarms/day, Bonferroni 7 (164/216 hits), BH FDR 18 (179/216)
R56.3 3 correlated thermistors: single-column permutation splits importance (each < hv), grouped permutation temps 1.27 > hv 0.42
R58.1 gappy count rate (occultation gaps): Lomb-Scargle finds 27.03 mHz wheel coupling, FAP ~0; side peaks ±0.14 mHz = orbit-gap aliases
R58.2 matrix-profile discord (z-norm, m=100) finds wrong-shape HV ramp at 5183 (inj 5200), distance 12.4 vs median 2.1; amplitude limit 0 hits
R58.3 fan chart (1-99 % per phase from 30 orbits): normal orbit 4 % outside, eclipse 3.6 min late 72 % outside; min/max limits blind
R57.1 Reed-Solomon RS(255,223) GF(2^8) poly 0x187, g roots α^(11(112+i)): encode + syndromes (detect), 14.3 % overhead
R57.2 calibration valid at event time for 1 M events: combined-key searchsorted 72 ms vs loop ~4 s
R57.3 hypothesis property tests on codecs: random round-trip OK, boundary nhit 256 overflows, Rice unary blow-up
R59.1 DSSD charge sharing: eta = R/(L+R), CDF-calibrated x(eta) 3.6 um RMS vs centroid 15.6 vs binary 28.9 (pitch 100 um)
R59.2 Si FWHM budget F·w·E + noise² + (cE)²: from ≤1.3 MeV lines F collapses to 0 and c unidentified; fix F=0.115 + alpha line → c ok, noise dominates
R59.3 dead layer from alpha angle scan: E = E0 − dEdx·t·sec θ → t 0.49 um (true 0.50), loss 69 keV at 0°, 137 keV at 60°
R60.1 VC demux: per-VC 8-bit frame counters (global check gives 70k false gaps), idle VC63 dropped, dups
R60.2 reprocess 1 year L0 with new decoder: measured 442 k pkt/s single process → 1.2 min/yr (+SEP ×100 2 weeks 6 min)
R60.3 data contract on load: staging → hk or reject with ALL reasons in one SQL (apid, time, null/NaN, physical, duplicate)
R61.1 attitude knowledge budget (bias linear + random RSS): 0.15° 3σ vs worst-linear 0.17°, MATCH track resolution ~2° → 13x margin
R61.2 detector radiator 4 W at −20 °C, 200 km: view factor to Moon 0.80; zenith 203 cm², nadir on day side impossible (plate → 117 °C)
R61.3 OD: 5 m SMA error → along-track 1.6 km (1.0 s) after 3 days (ds = 1.5 n da t); mascon mismodelling dominates ‹U›
- R62.1 DR restore order + critical path (data centre lost) | R62.2 SLO burn-rate alerting (freshness) | R62.3 end-to-end time uncertainty budget Moon->UTC
R63.1 weekly p95 latency: avg of hourly p95 219 s (wrong, nights over-weighted) vs merged log-histogram rollup 112 s vs true 111 s (SQL window cumsum)
R63.2 skewed mode (95 % OBS): planner uses idx_mode 26 ms until ANALYZE (sqlite_stat1) → idx_t 0.08 ms
R63.3 weekly distinct active strips: sum of daily COUNT DISTINCT 2100 (wrong) vs OR of daily 2048-bit bitsets 1377 = true
R64.1 M/M/c (Erlang C) sizing of event-query API: 30 req/s x 80 ms, naive c=3 p99 wait 556 ms, need c=5 (p99 75 ms, sim 76 ms); 2x burst p99 1.8 s
R64.2 hedged archive reads: p99 451 ms (3 % stragglers) -> hedge at p95 60 ms for 4.9 % extra load; hedge at 10 ms = +99 % load
R64.3 lost update on calibration row (last-write-wins) vs optimistic concurrency version/ETag CAS -> 412 + re-read retry
R65.1 WCAG contrast on dark ops theme #1e1e1e: alarm red 2.97 / grey 2.76 fail, green 3.25 only UI-graphic pass, amber 7.3 ok; white on red badge 5.6
R65.2 min-max pyramid 4 M samples: any zoom ≤ 2000 pts in < 1 ms, 1-sample spike kept at all levels, +2x raw memory
R65.3 tooltip nearest point among 50 k on canvas: uniform grid index (numeric keys) 14x faster than linear, same answers
R66.1 confident learning on 8 % noisy beam-test labels: est 7.7 %, flag precision ~79 %, GBDT accuracy unchanged (robust to symmetric noise)
R66.2 sim->flight covariate shift: domain classifier importance weights estimate flight accuracy (closer than sim holdout), ESS
R66.3 GMM+BIC population count on (dE/dx, E_BGO): picks k=2, 3 % electrons swallowed although purity 0.975
R67.1 P-square streaming quantile (5 markers): median/p95 of a day of 1-s counts and lognormal within 0.2 % of exact, 40 B vs 691 kB
R67.2 asyncio decode→calib→store with bounded queues + sentinel shutdown + TaskGroup error propagation: 9896/9896 ordered, error cancels without hang
R67.3 float32 sequential accumulator stalls at 2^24 (16 777 216 of 3e7); pairwise/Kahan exact; use integer counters
R68.1 8.6 M pts -> 2000-pt plot: stride loses 1-s glitch; min-max (py 944 ms, numpy 30 ms) and LTTB 46 ms keep it
R68.2 plate temperature slow trend under beta-angle season (240 d partial cycle): naive -0.04 C/yr vs covariate OLS +0.86±0.26 (true +1.46), AR(1)-inflated sigma
R68.3 thermistor pair divergence 0.5 C/10 d inside limits: EWMA of pair-regression residual alarms +15.8 h (33 mC); 2 sensors can't say which
R69.1 ENC² = a/τ + bτ + c: leakage ×10 after 2 yr moves τ_opt 4.0 → 1.27 µs; staying at 4 µs gives 1091 vs 850 e⁻ (9.3 vs 7.2 keV FWHM)
R69.2 baseline at 2000 ev/s: continuous mean biased +38 ADC (pulse tails), gated pre-trigger median +0.5 ADC
R69.3 weak line on curved bkg (low stats): const bkg rejected (χ²/ndf 2.7, μ −0.5), lin/quad accepted, syst 0.01 ≪ stat 0.43
R70.1 COP-1 FARM: lost frame -> discard-ahead + retransmit flag, go-back-N accepted; dup behind > NW (=W/2) or stale N(S) -> LOCKOUT, needs Unlock/Set V(R)
R70.2 two-station merge across 14-bit seq wrap in SQL: unwrap via OBT, ROW_NUMBER best copy, LAG gap report 15/15; naive DISTINCT(apid,seq) aliases
R70.3 nondeterministic L1 checksum from worker-count-dependent float sum order; math.fsum / integer counts -> bit-identical
R71.1 attitude at 1 Hz events from 8-s quaternion packets during 1°/s slew: q/−q sign flips → 30.7° error; sign-fixed linear 0.0006°, slerp ~0
R71.2 Moon inside Earth magnetotail: tail half-width 20/30/40 R_E → 3.2/4.9/6.8 days per lunation around full Moon ‹U›
R71.3 star tracker in LLO: Moon (63.7° + 25°) never limits; Sun sweeps orbit plane → 19 % blind at β 0 unless tilted ≥ 45° toward anti-Sun orbit normal (flip with β sign)
R72.1 fault tree "no data >24 h" with minimal cut sets: beta=0.1 common cause on server pair 1.0e-3 vs independent 8.1e-5 (x12), P(top) x1.9
R72.2 CTMC active/standby with failover coverage: c=0.95 + 4 h manual = 50 min/yr vs c=1 1.8 min/yr; single server 972 min/yr
R72.3 BKK/PEK partition 6 h at 1 ev/s: LWW register loses 10746/21600, G-counter CRDT exact; ordered data -> single writer per APID
R73.1 operator logbook 200k entries: FTS5 porter "ramp AND stop" finds "ramping … stopped" in 3 ms (bm25) vs LIKE 32 ms; phrase LIKE misses
R73.2 write skew booking overlapping CAL mode: autocommit check-then-insert → 2 overlapping rows; DEFERRED → BUSY on upgrade, 1 row; IMMEDIATE → 1 row clean
R73.3 300 HK channels at mixed cadence: wide table 31 % filled (NULLs), long/EAV with PK(ch,t) one-channel query 0.009 vs 0.12 ms, no DDL per channel
R74.1 retry storm 3 layers x 3 retries: dead DB gets 64x; single-layer retry + 10 % token retry budget ~1.0x; rules (one layer, jitter, deadline)
R74.2 consistent hashing 4->5 workers: mod-N moves 80 % keys, ring 200 vnodes ~23 % moved & max/mean 1.15; 1 vnode imbalance 2.84
R74.3 DB 4x slowdown: fixed limit 100 p50 1.5 s vs AIMD (halve) p50 0.39 s with 73 % fast 503; p99 still 1.46 s (overshoot + 1-tick lag)
R75.1 shareable view link in URL hash (versioned, 61 chars), round-trip exact; malicious/old link → whitelist channels, defaults + warnings
R75.2 undo/redo command pattern: 20 slider events merged into 1 step (keeps original before), bounded history, redo cleared on new edit
R75.3 live plot with 2 % late packets: binary-search insert into typed arrays 11 ms/200k + dirty index vs re-sort ≈ 3.8 s
R76.1 label shift BBSE (confusion-matrix inversion): plain LR never predicts 3 % electrons -> cond(C)=inf, unrecoverable; balanced LR + 30k val -> 0.206 vs true 0.201 (count 0.402)
R76.2 adaptive conformal (ACI) after HK noise x3.5: static split coverage 0.44, ACI 0.90 (width 0.34 -> 0.89)
R76.3 nested CV with 120 SEP events, 30 features, 72-pt grid: inner 0.734, nested 0.722±0.067, fresh 0.747; logistic 0.772
R77.1 pipeline job DAG: Kahn topo order (deterministic heap), bad edit calib_load←qa_flags reported as exact cycle path
R77.2 6 MB pass: greedy value/byte 214 vs exact 0/1 knapsack DP 223 (greedy fills with small items); 60 items DP 88 ms, +0.5 %
R77.3 61-s sliding median with bisect == pandas rolling median, 30/30 single-sample spikes flagged (rolling mean smears them)
R78.1 Bayesian blocks (own O(N^2) DP == astropy 5 blocks) on 1 ev/s TTE: finds 3-min x2 step and 10-s x10 burst; 1-s bins noise 100 %, 60-s bins smear burst
R78.2 CUSUM k=0.5 design for ARL0 30 d at 1-min: table h=4-5 gives hours; Siegmund solve h=8.9 (MC 29.5 d), 1-sigma delay 18 min vs Shewhart 4-sigma 741 min
R78.3 heater fault lead-lag of differenced channels: power->temp +1, temp->noise +20 min; direct power->noise gives wrong sign (r 0.06)
R79.1 SEP electron trigger prescale 1/64 + 4 ms readout dead time (live 0.76): rate = counts·prescale/live → 5144 ± 85 /s (true 5000), naive 61 /s
R79.2 scintillator Birks quenching: alphas read 37–78 % low; linear fit E/L vs dE/dx → kB 0.0124 (true 0.0126), corrected within 1.9 %
R79.3 He-3/He-4 by dE-E power-law PI (E_tot^1.75 − E_res^1.75)/dx: 4.7 σ separation, 1 % He-4 leakage; dE/E ratio is energy-dependent
R80.1 segmented space packets (flags first/cont/last/unseg), 2 APIDs interleaved + 14-bit wrap + lost continuation: 5/6 groups byte-exact, gap group dropped whole, orphans flagged
R80.2 RS(255,223) interleave depth: worst-case correctable burst (16I-1)*8+1 bits = 121 (I=1), 633 (I=5), 1017 (I=8)
R80.3 incremental daily rollup UPSERT n=n+excluded.n with at-least-once replays: 7500 vs 6000 double-count; batch ledger in same txn -> exact
