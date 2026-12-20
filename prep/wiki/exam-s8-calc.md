---
type: topic
tags: [narit, exam, calculation, link-budget, orbit, rank-8]
sources: [p-match]
updated: 2026-12-19
---
# S8 Calculations: data volume, link, light time, orbit, ADC (rank 8, score 18)
Links: [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-s3-pipeline]] [[LLM-Wiki/wiki/topics/ai-roles-in-match]]
All numbers below computed in Python 2026-12-19. Constants ‹G›. Mission-specific link parameters for CE-7 are NOT public ‹U› → always write "assume".

## Constants ‹G›
c = 299 792.458 km/s · Earth–Moon mean distance 384 400 km · Moon R = 1737.4 km · GM_moon μ = 4902.8 km³/s² · GM_earth 398 600 km³/s² · k_B = −228.6 dBW/K/Hz · e = 1.602e−19 C · Si ε = 3.6 eV/pair

## Results to quote
- One-way light time Earth–Moon = 384 400 / 299 792 = 1.28 s (round trip 2.56 s)
- Lunar orbit at 200 km (MATCH orbit ~200 km ‹V› [p-match]): a = 1937.4 km, T = 2π√(a³/μ) = 7652 s = 127.5 min; v = √(μ/a) = 1.59 km/s (circular assumption ‹U›)
- FSPL(dB) = 20log10(d_km) + 20log10(f_GHz) + 92.45 → Moon at 8.4 GHz: 222.6 dB
- Dish gain G = 10log10(η(πD/λ)²): 34 m, 8.4 GHz, η 0.6 → 67.3 dBi
- Link budget (assumed: Pt 10 W = 10 dBW, Gt 20 dBi, Gr 68 dBi, losses 3 dB, Ts 50 K): Pr = 10+20+68−222.6−3 = −127.6 dBW; C/N0 = Pr − k − 10log10(Ts) = −127.6 + 228.6 − 17.0 = 84.0 dB-Hz; max rate R = 10^((C/N0 − Eb/N0_req − margin)/10), with 2.5 dB + 3 dB margin → ≈ 70 Mbit/s (theoretical; real limited by modem/bandwidth)
- Shannon C = B log2(1+SNR): B 1 MHz, SNR 10 dB → 3.46 Mbit/s
- ADC LSB = Vref/2^N: 12-bit, 2.5 V → 0.61 mV; dynamic range 20log10(2^N) ≈ 6.02N dB → 72 dB
- Data volume: rate × time / 8; e.g. 2 Mbit/s × 8 h = 7.2 GB/day
- Event data: 16 B/event × 1000 ev/s = 128 kbit/s = 1.38 GB/day → reduce onboard if downlink smaller
- 5.486 MeV α in Si → 1.52×10⁶ e–h pairs → 0.24 pC
- Poisson counting: σ_N = √N; relative error 1/√N (100 counts → 10%; 10 000 → 1%); rate error √N/Δt
- Dead time (non-paralysable): true n = m/(1 − mτ)
- Orbit period anywhere: T = 2π√(a³/μ); LEO 400 km Earth (μ 398 600.4) → 92.6 min ‹G›
- Power: E (Wh) = P × t; battery autonomy t = C(Wh) × DoD / P_load; size for the longest eclipse of the orbit (geometry dependent, compute from orbit) ‹G›

## Python one-liner calculator
```python
import math
T=lambda a,mu=4902.8: 2*math.pi*math.sqrt(a**3/mu)            # s, a in km
fspl=lambda d_km,f_ghz: 20*math.log10(d_km)+20*math.log10(f_ghz)+92.45
gain=lambda D,f_ghz,eta=.6: 10*math.log10(eta*(math.pi*D/(0.299792458/f_ghz))**2)
cn0=lambda Pt_dbw,Gt,Gr,L,Ts,d,f: Pt_dbw+Gt+Gr-fspl(d,f)-L+228.6-10*math.log10(Ts)
print(T(1937.4)/60, fspl(384400,8.4), gain(34,8.4), cn0(10,20,68,3,50,384400,8.4))
```
