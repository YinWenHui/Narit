---
type: topic
tags: [narit, exam, bank, timed, detector, ccsds, streaming]
sources: [kit-tmkit, kit-pipeline, kit-bank, kit-calc, g]
updated: 2026-12-19
---
# Timed bank batch 5: weak topics round 2 (tracking/PID/flux, CCSDS bits + telecommands, stream ordering), 12 Qs
Links: [[LLM-Wiki/wiki/topics/exam-bank-4-weak-topics]] [[LLM-Wiki/wiki/topics/exam-bank-rubric]] [[LLM-Wiki/wiki/topics/exam-s4-detector-signal]] [[LLM-Wiki/wiki/topics/exam-s3-pipeline]]
No overlap with drills R1–R15 or bank B1–B13. Questions = guesses ‹U›; geometry/resolutions are GIVEN inputs. Outputs real: `exam-kit/bank/solve_b5.py` 12/12 PASS (2026-12-19).

## Detector
### B14.1 (8 min, 10 pts) Position resolution: binary vs centroid
EN: 1 mm strip pitch. Position resolution with binary readout vs charge-sharing centroid?
TH: strip กว้าง 1 mm ความละเอียดตำแหน่งแบบ binary เทียบกับ centroid จากการแบ่งประจุ
Binary rms **0.288 mm** = pitch/√12 (0.289); centroid **0.204 mm** (sharing only near strip edges in this model; more sharing → better). Point: resolution follows from readout, not only pitch.
### B14.2 (10 min, 12 pts) Track angle resolution + multiple scattering
Planes 50 mm apart, σx 0.29 mm → geometric σθ = √2σx/d = **0.47°**; Highland for 50 MeV p in 300 µm Si (x/X0 = 0.0032, X0 Si 9.37 cm ‹G›) `ck.highland` → **0.39°**; total in quadrature **0.61°**. Low-energy particles are limited by scattering, not by strips.
### B14.3 (10 min, 12 pts) ΔE–E particle ID from physics (no ML)
Predicted ΔE(E) bands from `ck.bethe_si` for p and α; classify by nearest band in log ΔE. With 8 % ΔE and 2 % E resolution: misID **0.00 %** (p/α bands are far apart at the same total energy). Message: use physics bands first; ML only where bands overlap (e vs p at high E, ³He vs ⁴He, edge-clipped tracks).
### B14.4 (6 min, 6 pts) Live-time-corrected flux
`ck.flux_from_counts(1840, live 0.92, G 4.86, dE 25 MeV, 600 s)` → **0.0274 ± 0.0006 /(cm² sr s MeV)** (rel. 2.3 % = 1/√N). Always divide by live time.

## CCSDS
### B15.1 (8 min, 10 pts) Bit-packed HK words
`AB C1 23 45 6F` = three 12-bit ADC values + flags: `pk.unpack_bits(data,[12,12,12,1,1,2])` → 0xABC, 0x123, 0x456, 1, 1, 3; `pk.pack_bits` round-trips. MSB-first; state bit order.
### B15.2 (5 min, 6 pts) Endianness / sign / float traps
`FF38`: >H 65336, **>h −200**, <h 14591. `41BC0000`: **>f 23.5**, <f 6.8e-41 (nonsense = wrong endianness). CCSDS fields are big-endian ‹G›.
### B15.3 (10 min, 12 pts) Telecommands and verification
Build TC packets (type bit 1) `pk.build_packet(..., tm=False)`; match reports by seq: `pk.tc_status` → 1 DONE, 2 DONE, 3 REJECTED, 4 NO_ACK (timeout → alert/retry policy), 5 ACCEPTED_PENDING. PUS service 1 = request verification ‹G›.
### B15.4 (6 min, 6 pts) Service routing with quarantine
Route (service, subtype): ST[3,25] HK, ST[5,x] events, ST[1,x] verification ‹G›; unknown (17,2) → **quarantine** (keep + alert, never drop). `pk.route_by_service`.

## Streaming
### B16.1 (10 min, 12 pts) Reorder buffer with gap timeout
Arrivals 1,3,2,5,4,8,(3 s later) 9, 6 → `sk.ReorderBuffer(2 s)` emits **1,2,3,4,5, GAP 6–7, 8, 9, LATE 6**. Live view skips LATE; archive stores it and re-runs affected aggregates.
### B16.2 (6 min, 6 pts) Bounded-memory dedupe
`sk.DedupeCache(1000)` (LRU): 5600 keys with replays → 5100 accepted; recent replays rejected, very old replays (0–99) accepted again → DB unique key is the backstop.
### B16.3 (5 min, 6 pts) Reconnect backoff + staleness
`sk.backoff_schedule(0.5, 30)` full jitter (0.07 … 23.7 s); stale after 3× the expected period (1 Hz HK → 3 s): banner + grey last value.
### B16.4 (6 min, 8 pts) Rate from irregular arrivals
`sk.EwmaRate(tau 2 s)`: r ← r·e^(−Δt/τ) + 1/τ → 50.0/s before the step, 389.6/s 10 s after (true 400). τ trades noise √(λ/2τ) against response time.
