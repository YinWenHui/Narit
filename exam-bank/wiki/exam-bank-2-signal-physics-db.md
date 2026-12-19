---
type: topic
tags: [narit, exam, bank, timed, detector, physics, sql, nosql]
sources: [kit-tmkit, kit-pipeline, g]
updated: 2026-12-19
---
# Timed bank batch 2: T4 detector signals, T5 particle/space-weather physics, T6 SQL/NoSQL (19 Qs)
Links: [[LLM-Wiki/wiki/topics/exam-bank-1-ops]] [[LLM-Wiki/wiki/topics/exam-bank-rubric]] [[LLM-Wiki/wiki/topics/exam-s4-detector-signal]] [[LLM-Wiki/wiki/topics/exam-s5-physics]] [[LLM-Wiki/wiki/topics/exam-s6-sql-nosql]]
Questions = guesses ‹U›. Data synthetic; geometry/fluxes are GIVEN values in the question, not MATCH specs. Numbers = real output of `exam-kit/bank/solve_b2.py` (2026-12-19, 19/19 PASS; SQLite 3.53, mongomock 4.3).

## T4 Detector signals

### B4.1 (12 min, 15 pts) Three-source alpha spectrum → 3-point calibration
EN: ADC spectrum of Pu-239 + Am-241 + Cm-244 (main lines 5.157 / 5.486 / 5.805 MeV ‹G›). Fit, calibrate, check linearity, give resolution.
TH: สเปกตรัมจากต้นกำเนิดแอลฟา 3 ชนิด จงฟิต สอบเทียบ ตรวจความเป็นเชิงเส้น และหาความละเอียดพลังงาน
Solution: `fits = tk.fit_all_peaks(adc, 3, model='emg', bins=600)`; use `mu_gauss` (line position), not the peak top (tail shifts the mode ~13 ADC low). `tk.linear_calibration(mu_gauss, E)` → gain 0.002487 MeV/ADC (true 0.0025, −0.5 %), residuals −0.9/+1.8/−0.9 keV (linear OK), resolution 2.5/2.3/2.1 %.
Interpretation: offset 0.049 MeV vs true 0.020: three lines span only 0.65 MeV, so the offset is an extrapolation to ADC 0 → poorly constrained; add a pulser/low-energy point. Real sources have satellite lines (e.g. Am-241 5.443 MeV ~13 % ‹G›) that bias single-peak fits.

### B4.2 (6 min, 8 pts) Dead time and pile-up
Measured 40 000 cps, τ_dead 2 µs, shaping 1 µs. Non-paralyzable n = m/(1−mτ) = **43 478 /s** (live 92 %); paralyzable m = n·e^(−nτ) → n = −W(−mτ)/τ = **43 649 /s**; pile-up P = 1−e^(−2nτ_s) = **8.3 %**. Code uses `scipy.special.lambertw`.

### B4.3 (8 min, 10 pts) Common-mode noise in a DSSD
32 strips, intrinsic noise 3 ADC, common shift σ 8 ADC per event. `tk.common_mode(adc, ped)` (new): per-event median over strips. Noise 8.48 → **2.97 ADC**, fake hits (>15 ADC) 3547 → **0**, efficiency 1.000 both. Say why: ground/HV/readout-chip pickup moves all strips together; correct per chip group in practice.

### B4.4 (10 min, 12 pts) Two particles → ghost hits
X clusters (3.25, q 240), (11.0, q 410); Y clusters (7.0, q 405), (12.46, q 242). 2×2 = 4 combinations, 2 are ghosts. Match by charge (same particle deposits equal charge on both sides of a DSSD): cost |qx−qy|/(qx+qy), `scipy.optimize.linear_sum_assignment` → (3.25, 12.46) and (11.0, 7.0). Clusters by `tk.cluster_strips`.

### B4.5 (8 min, 8 pts) Coincidence window from jitter
Jitter σ 20 ns per detector → Δt σ = 28 ns → window ±3σ = **±85 ns**. Singles 1000/s each → accidentals 2wR₁R₂ = **0.17 /s**. Simulation with `tk.coincidence`: 50.02 /s found vs 50 true + 0.17 accidental ✓.

### B4.6 (10 min, 12 pts) n/γ pulse-shape discrimination (ALIGN CLYC type)
Pulses: fast 30 ns + slow 400 ns light; neutrons have more slow light (assumed fractions 0.25 vs 0.10). `r = tk.tail_total(P, t, t_tail=150)`; `tk.psd_fom(r_γ, r_n)` (new). Tail/total γ 0.427, n 0.565, **FOM 8.8** (synthetic, clean; real CLYC FOM is much lower ‹G›). Rule FOM > 1.27 ≈ 3σ separation. ML upgrade: classifier on pulse features, trained on calibration sources + GEANT4 ‹G›.

## T5 Particle / space-weather physics (formulas ‹G›)

### B5.1 (8 min, 10 pts) Telescope geometric factor
Two coaxial discs r₁=r₂=2 cm, l=5 cm (ASSUMED). Sullivan: G = (π²/2)[r₁²+r₂²+l² − √((r₁²+r₂²+l²)² − 4r₁²r₂²)] = **4.86 cm² sr**. Given J = 0.5 /(cm² sr s): 2.43 /s, 2.1e5 /day, 1 % precision (10⁴ counts) in 1.1 h. Small-detector approx π²r₁²r₂²/l² = 6.3 → too high here (l not ≫ r).

### B5.2 (6 min, 6 pts) Rigidity and β
pc = √(T² + 2Tmc²); R = pc/(Ze). p 100 MeV: pc 444.6 MeV, **R 0.445 GV**, β 0.428. α 400 MeV (100 MeV/n): pc 1772.5 MeV, **R 0.886 GV**, β 0.429 (same velocity). e 10 MeV: β 0.999. Moon: no global magnetic field → no geomagnetic cutoff ‹G›.

### B5.3 (10 min, 12 pts) Bethe ΔE in 300 µm Si (PID basis)
Bethe without shell/density corrections (K 0.307075, I 173 eV, Z/A 14/28.09): p 50 MeV S 9.89 MeV cm²/g → ΔE **691 keV**; p 100 MeV 409 keV; α 200 MeV 2751 keV; α 400 MeV 1627 keV. α/p at same MeV/n = **3.98 ≈ z²**. Cross-check with NIST PSTAR/ASTAR before quoting (not checked today ‹U›).

### B5.4 (6 min, 8 pts) SEP fluence → dose
J(t) = 1e3·e^(−t/10 h) /(cm² s sr), 72 h, isotropic over 2π → ×π. Fluence **1.13e8 p/cm²**; dose = 1.602e-10·Φ·S = **0.16 Gy** (S = 9 MeV cm²/g assumed, single LET, unshielded). Say: real dose needs spectrum + shielding (SPENVIS/OLTARIS ‹G›).

### B5.5 (8 min, 8 pts) Solar modulation (force-field)
J(T) = J_LIS(T+Φ)·T(T+2m)/((T+Φ)(T+Φ+2m)). With an illustrative power-law LIS ‹U›: J/J_LIS at 100 MeV = 0.056 (φ 400 MV) vs 0.007 (φ 1000 MV) → solar max/min ratio **0.12**. Message: GCR low at solar max, high at solar min (anti-correlated) ‹G›; exact ratio depends on LIS.

### B5.6 (5 min, 6 pts) Counting time with background
S 0.2 cps net, B 0.5 cps, equal time on/off: σ_net = √((S+2B)/t) → 5 % precision t = (S+2B)/(0.05S)² = **12 000 s each (3.3 h)**; with known background **7000 s**.

## T6 SQL / NoSQL (all executed)

### B6.1 (6 min, 8 pts) Lost packets with seq wrap
```sql
SELECT apid, prev, seq, ((seq - prev + 16384) % 16384) - 1 AS lost FROM (
  SELECT apid, seq, LAG(seq) OVER (PARTITION BY apid ORDER BY rx) AS prev FROM pl)
WHERE prev IS NOT NULL AND ((seq - prev + 16384) % 16384) - 1 > 0;
```
[16381,16382,0,1,4,5] → (16382→0 lost 1), (1→4 lost 2). Order by receive time/OBT, never by seq.

### B6.2 (8 min, 10 pts) As-of join: which calibration applies
```sql
SELECT e.t, e.adc, c.version, ROUND(c.gain*e.adc + c.offset, 4) AS E_MeV
FROM ev e JOIN calib c ON c.valid_from = (SELECT MAX(valid_from) FROM calib WHERE valid_from <= e.t);
```
t 100/4999 → v1, 5000/8000 → v2, 9500 → v3 (E 5.485/5.446/5.485 MeV). PostgreSQL alt: `LATERAL (… ORDER BY valid_from DESC LIMIT 1)`; MSSQL `CROSS APPLY (SELECT TOP 1 …)`.

### B6.3 (6 min, 6 pts) 1-min downsample + completeness
`SELECT t/60 minute, COUNT(*) n, ROUND(100.0*COUNT(*)/60,1) pct_complete, MIN, AVG, MAX … GROUP BY minute` → minute 1 = 50 % complete (30 s gap). Always show completeness next to averages.

### B6.4 (8 min, 8 pts) MongoDB aggregation
```js
db.ev.aggregate([{$match:{E:{$gte:10}}},
 {$group:{_id:{h:{$hour:"$t"},pid:"$pid"}, n:{$sum:1}, meanE:{$avg:"$E"}}},
 {$sort:{"_id.h":1,"_id.pid":1}}])
```
Tested with mongomock (counts match the Python check). Index `{t:1, pid:1}`.

### B6.5 (6 min, 8 pts) Dedupe keeping latest ingest
`DELETE FROM l1 WHERE id IN (SELECT id FROM (SELECT id, ROW_NUMBER() OVER (PARTITION BY apid,seq,obt ORDER BY ingest_ts DESC) rn FROM l1) WHERE rn>1);` → 5 rows → 3.

### B6.6 (5 min, 6 pts) Prove the index is used
EXPLAIN QUERY PLAN: before `SCAN hk`; after `CREATE INDEX ix_hk_ch_t ON hk(channel_id, t)` → `SEARCH hk USING INDEX ix_hk_ch_t (channel_id=? AND t>? AND t<?)`. Equality column first, range column second. MSSQL: actual execution plan (Index Seek vs Scan).

### B6.7 (8 min, 8 pts) p95 without PERCENTILE_CONT
```sql
SELECT day, ch, MIN(v) AS p95 FROM (SELECT day, ch, v,
  CUME_DIST() OVER (PARTITION BY day, ch ORDER BY v) cd FROM hk) WHERE cd >= 0.95 GROUP BY day, ch;
```
= numpy `percentile(…, method='inverted_cdf')` exactly (23.4032). PostgreSQL `percentile_cont(0.95) WITHIN GROUP (ORDER BY v)` interpolates (slightly different).
