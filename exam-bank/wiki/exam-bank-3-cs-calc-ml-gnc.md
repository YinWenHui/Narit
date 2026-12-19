---
type: topic
tags: [narit, exam, bank, timed, csharp, calc, ml, gnc]
sources: [kit-tmkit, kit-gnc, kit-csharp, g]
updated: 2026-12-19
---
# Timed bank batch 3: T7 C#, T8 calculations, T9 AI/math modelling, T10 attitude + orbits (22 Qs)
Links: [[LLM-Wiki/wiki/topics/exam-bank-2-signal-physics-db]] [[LLM-Wiki/wiki/topics/exam-bank-rubric]] [[LLM-Wiki/wiki/topics/exam-s7-csharp]] [[LLM-Wiki/wiki/topics/exam-s8-calc]] [[LLM-Wiki/wiki/topics/exam-s9-ml-modeling]] [[LLM-Wiki/wiki/topics/exam-s12-spacecraft-gnc-3d]]
Questions = guesses ‹U›. Hardware numbers (antenna, power, Isp, station latitude) are ASSUMED inputs, not NARIT/MATCH specs. Outputs real: `bank/csharp/Bank.cs` (.NET 8.0.134, 5/5 PASS, 47 ms) and `bank/solve_b3.py` (17/17 PASS), 2026-12-19.

## T7 C# (open `bank/csharp/Bank.cs`, `dotnet run`)
### B7.1 (10 min, 12 pts) Streaming rolling z-score
EN: Write a class that takes telemetry one sample at a time, keeps a 60-sample window, alarms when |z|>4 and does not learn from alarms.
TH: เขียนคลาส C# รับค่า telemetry ทีละค่า หน้าต่าง 60 ค่า แจ้งเตือนเมื่อ |z|>4 และไม่เอาค่าที่ผิดปกติมาเรียนรู้
Solution `RollingZ`: ring buffer + Welford add/remove (O(1)/sample). Spike at i=400 → first alarm 400; window mean/std equal the exact recomputation to 1e-9. Points: score before adding (causal), sample std (n−1), no learning from alarms.
### B7.2 (6 min, 8 pts) LINQ group by minute and particle
`evs.Where(e=>e.E>=10).GroupBy(e=>new{Min=floor to minute, e.Pid}).Select(g=>new{…,N=g.Count(),MeanE=g.Average(e=>e.E)}).OrderByDescending(r=>r.N).Take(3)` → top 10:09 e n=23.
### B7.3 (6 min, 8 pts) Bit fields of a status word
Layout ASSUMED: bits15–14 mode, 13 heater, 12–8 error, 7–0 temp signed 0.5 °C/LSB. `Status.Decode(0xA5F6)` → mode 2 (science), heater on, error 5, **−5.0 °C** (0xF6 = −10 as sbyte); `Encode()` round-trips 0xA5F6. Traps: sign extension via `(sbyte)`, masks before shifts.
### B7.4 (5 min, 6 pts) Robust CSV parsing
`double.TryParse(…, NumberStyles.Float, CultureInfo.InvariantCulture, …)` + `DateTime.TryParse(…, AssumeUniversal)`; skip blank lines; count rejects → 2 rows kept, 3 rejected (`---`, `bad line`, `NaN`). Why invariant culture: a machine with comma decimal separator would read 21.5 as 215.
### B7.5 (6 min, 8 pts) Interface + polymorphism
`interface IDetector { string Name; bool Check(double x); }` with `LimitDetector`, `JumpDetector` (primary constructors, C# 12). Series 20,21,25,31,22 → t2 jump, t3 limit+jump, t4 jump. Adding a detector = new class, no change to the loop (open/closed).

## T8 Calculations
### B8.1 (12 min, 15 pts) X-band link budget Moon → Earth
ASSUMED: 10 W, Gt 20 dBi, 2 dB line, 1 dB atmos/pointing, 13 m dish η 0.6, Tsys 100 K, f 8.45 GHz, d 400 000 km. FSPL = 20log(4πd/λ) = **223.0 dB**; Gr 59.0 dBi; G/T 39.0 dB/K; C/N0 = EIRP − FSPL − L + G/T + 228.6 = **71.6 dBHz**; Eb/N0 needed 2.5 dB coded + 3 dB margin → R_max = 10^((71.6−5.5)/10) ≈ **4.05 Mbit/s**. Show the dB table, state every assumption.
### B8.2 (6 min, 8 pts) Buffer between passes
50 kbit/s, 2:1 compression, one 8 h pass/day at 1 Mbit/s × 80 %: generated 270 MB/day, capacity 2880 MB/day (10.7×), buffer for the 16 h gap **180 MB** (+50 % → 270 MB).
### B8.3 (5 min, 6 pts) ADC bits
1–120 MeV with 20 keV steps → 6000 levels → **13 bits**; better: two gain channels with 12-bit ADCs (low gain 29 keV/LSB to 120 MeV, high gain 2.4 keV/LSB to 10 MeV).
### B8.4 (6 min, 6 pts) Doppler
Lunar 100 km orbit v = 1.634 km/s → **46 kHz** at 8.45 GHz; Earth rotation at 18.8° N 0.44 km/s → 12 kHz; bound incl. 1 km/s Moon radial ASSUMED → 87 kHz. Δf = f·v/c.
### B8.5 (8 min, 10 pts) Eclipse battery
Lunar 100 km, T 117.8 min: eclipse β0 39.4 % (**46.5 min**), β40 42.4 min, β60 32.3 min, β80 none (`gk.beta_eclipse_fraction(100, β, R=gk.R_M)`). 30 W payload / 0.9 eff → 25.8 Wh → **86 Wh** battery at 30 % DoD.

## T9 AI / math modelling
### B9.1 (8 min, 10 pts) SEP decay law
Fit in log space. Exponential AIC −142, power law (A 801, γ 1.30, true 1.3) AIC **−485** → power law by ΔAIC 343. Point: model choice by AIC/BIC + residual plot, not R².
### B9.2 (10 min, 12 pts) Extrapolation trap
Gain drift trained on −10…20 °C, tested 25–40 °C. RMSE out-of-range: linear physics model **0.48 ADC**, MLP (tanh, scaled target) **22.5**, random forest **37.0** (trees cannot extrapolate: flat beyond training range). Message: physics-shaped features or hybrid model; validate on the operating range; flag inputs outside training range.
### B9.3 (8 min, 10 pts) Rare class (alpha 2 %)
Logistic regression: no weights → acc 0.985, recall 0.32; `class_weight='balanced'` → acc 0.881, recall **0.84**, precision 0.11. "Always proton" already has acc 0.983 → accuracy useless; choose threshold by cost (missed alpha vs false alarm), report PR curve.
### B9.4 (8 min, 8 pts) Leakage demo
Random walk, RF on time index: random KFold R² **0.999**, TimeSeriesSplit R² **−1.42**. Shuffled CV leaks neighbours → fake skill.
### B9.5 (10 min, 12 pts) Kalman filter with outlier gating
`tk.kalman1d(z, q=0.02², r=0.5², gate=4)` (new). RMSE raw 0.80, moving average(15) 0.22, Kalman **0.11**; the 3 glitches (idx 100, 250, 400) rejected by the innovation gate |z−x| > 4√(P+r). Explain q vs r tuning.
### B9.6 (10 min, 12 pts) System identification of a thermal model
dT/dt = −k(T−T_env) + P/C. Finite differences + least squares on [−(T−T_env), P] → **k 0.00400 /s, C 799 J/K** (true 0.004, 800); steady state at 8 W −17.5 °C. This is "math model via data": grey-box first, NN only for what physics cannot explain (PINN = add ODE residual to the loss ‹G›).

## T10 Attitude + orbits (gnc_kit, scalar-first Hamilton quaternions)
### B10.1 (8 min, 10 pts) Gyro bias while rotating
ω = 0.01 rad/s about z, bias 0.001 rad/s about x, 60 s, `gk.q_propagate` at 10 Hz → error **3.39°**, not 3.44° (= b·t): the bias axis turns with the body, exact |∫R(t)b dt| = b·2sin(ωT/2)/ω = 3.386°. Fix: star tracker updates + bias estimation (MEKF ‹G›).
### B10.2 (6 min, 6 pts) Star tracker sun exclusion
q = 70° about x (body→inertial, state convention), boresight +Z → (0, −0.94, 0.342); sun −Y → angle **20° < 30° → violation**.
### B10.3 (6 min, 8 pts) Hohmann 200 → 100 km lunar
`gk.hohmann(R_M+200, R_M+100, MU_M)` → −21.2 and −21.5 m/s (both retro), total **42.7 m/s**, 61.3 min; 1000 kg, Isp 220 s → 19.6 kg propellant (rocket equation).
### B10.4 (5 min, 6 pts) Gimbal lock
At pitch 90°, (yaw 30, roll 10) and (yaw 50, roll 30) give the same attitude (angle 0.000000°); only yaw−roll is defined. Quaternions have no singularity.
### B10.5 (6 min, 8 pts) Moon visibility from Thailand
Lat 18.8° N ASSUMED, mask 10°: cos H₀ = (sin e − sin φ sin δ)/(cos φ cos δ), time = 2H₀/360 × 24.84 h (lunar day). Moon dec −28.6° → **9.2 h**, 0° → **11.0 h**, +28.6° → **12.2 h** per pass (`ck.visibility_hours`). Corrected 2026-12-19: first draft multiplied by 24/24.84 instead of 24.84/24 (caught by the calc_kit cross-check). One station ≈ 1 pass/day → need a network (China DSN/ESA) for continuous coverage ‹G›.
### B10.6 (5 min, 6 pts) Lunar orbit numbers
100 km: T 117.8 min, v 1.634 km/s, Earth-blocked up to 39 % (46 min/orbit, edge-on); 200 km: 127.5 min, 1.591 km/s, 35 %. → onboard storage + store-and-forward.
