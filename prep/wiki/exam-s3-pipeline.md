---
type: topic
tags: [narit, exam, ground-software, pipeline, ccsds, rank-3]
sources: [p-mahidol-asr, p-fprime-spp, p-job286, kit-pipeline, n-sysdiag]
updated: 2026-12-19
---
# S3 Ground data pipeline design for a MATCH-type payload (rank 3, score 40)
Links: [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-s1-anomaly-fdir]] [[LLM-Wiki/wiki/topics/exam-s6-sql-nosql]] [[LLM-Wiki/wiki/entities/ce7-match]] [[LLM-Wiki/wiki/topics/match-papers]]
Code: `exam-kit/code/pipeline_kit.py` (CCSDS packet build/parse, CRC-16, gap check, SQLite ingest, 7 queries; tested 2026-12-19).

## Verified anchors
- MATCH ground SW paper: scalable ground software architecture for event detection, signal processing, data calibration, optimised for constrained onboard resources; validated by HIL with alpha sources under mission-equivalent conditions; DSSD = position tracking, BGO stack = energy ‹V› [p-mahidol-asr] chk:2026-12-19
- Science goals: space-weather science + alerts; Jovian + GCR electrons; lunar albedo ions (alpha, protons); first continuous MeV-range (published; conflicts c9) cosmic electron measurements from lunar orbit (expected) ‹V› [p-mahidol-asr] chk:2026-12-19
- MATCH real packet format/ICD, data rate, ground station chain: NOT public ‹U›. Say "assume" in answers.
- CCSDS Space Packet fields: APID 11 bits, packet type bit (0=TM, 1=TC), sec-header flag 1 bit, sequence flags 2 bits, sequence count 14 bits ‹S› [p-fprime-spp] chk:2026-12-19; header total 6 bytes, length field = data-field bytes − 1, version 3 bits ‹G›
- CRC-16/CCITT-FALSE check value for "123456789" = 0x29B1 (kit test passes) ‹G›

## Reference architecture (Edge → Middleware → Application)
| layer | blocks | key points |
|---|---|---|
| Edge (onboard) | DSSD strips + BGO → SiPM/preamp → ASIC (32 ch per DSSD PCB = 2 layers × 16 ch, V [p-asr2026-full]) → ADC → FPGA trigger/coincidence → payload packetiser → spacecraft OBC/bus → RF downlink (via CE-7 orbiter, CNSA ground network ‹U›) | onboard: pedestal subtraction, zero suppression, event building, HK sampling, OOL flags; budget-limited |
| Middleware (ground ingest) | ground station → frame sync, de-randomise, RS/LDPC decode ‹G› → Space Packets → APID router → decom (raw→eng units via calib table) → quality checks (CRC, seq gaps, time order, duplicates) → archive raw L0 (immutable) | idempotent ingest, replayable from L0, time correlation (onboard clock→UTC) |
| Application | L1 calibrated events (ADC→MeV via versioned calib) → L2 science products (particle ID, direction, flux/spectra) → space-weather alerts → dashboards, HK monitoring (S1), anomaly/ML, data distribution to Mahidol/NSSC | provenance: product records raw file + calib version + software version |
Data levels (NASA EOSDIS convention ‹G›): L0 raw reconstructed instrument data (comm artefacts removed) · L1A time-tagged + calib coeffs attached · L1B calibrated physical units · L2 derived variables · L3 gridded/aggregated · L4 model output. CLEP uses its own level names ‹U›; say "e.g. NASA convention".

## Design principles to name (scores marks)
raw data immutable + reprocessable · versioned calibration (`calib` table with valid_from) · idempotent ingest (primary keys on (apid, seq, t)) · check CRC + gaps, never silently drop · separate HK and science streams (APID) · time correlation + leap seconds · monitoring of the pipeline itself (latency, backlog) · schema registry/ICD as single source · tests with synthetic + HIL data (paper did HIL) · security (signed TC, access control) · open formats (CSV/Parquet/HDF5/FITS for science; FITS = astronomy standard ‹G›)

## Storage choice (also see S6)
- HK telemetry: time-series DB (TimescaleDB/InfluxDB) or SQL table (t, channel, value) partitioned by time
- events: columnar (Parquet) + SQL index on t; millions of rows/day
- metadata/calib/alerts: relational (PostgreSQL/MSSQL)
- raw L0: object storage/files, checksum, never modified
- big-data processing: batch (Spark/Dask) for reprocessing; stream (Kafka) for near-real-time alerts ‹G›

## Data volume quick calc (assumed numbers, show method)
event size 16 B × 1000 events/s = 16 kB/s = 128 kbit/s → 1.38 GB/day; HK 64 B/s ≈ 5.5 MB/day. If downlink budget 50 kbit/s for 8 h/day = 180 MB/day → must reduce onboard (histograms instead of events, thresholds, compression, prescaling) ‹G› (see [[LLM-Wiki/wiki/topics/exam-s8-calc]])

## Practice
Q1. Draw the data flow from MATCH detector to scientist. A: table above; Mermaid:
```mermaid
flowchart LR
 D[DSSD+BGO] --> A[ASIC/ADC] --> F[FPGA trigger+event build] --> P[packetiser HK/SCI APIDs] --> O[CE-7 orbiter OBC] --> G[ground station]
 G --> I[ingest: frames->packets, CRC, gaps] --> L0[(raw L0 archive)] --> C[decom + calibration v#] --> L1[(L1 events/HK DB)]
 L1 --> S[L2 science: PID, direction, flux] --> U[scientists / space-weather alerts]
 L1 --> M[HK monitoring + anomaly detection] --> DB2[dashboard + alerts]
```
Q2. Packet hex `0101 C005 0004 616263 514A`. Decode. A: w1=0x0101 → version 0, TM, no sec hdr, APID 0x101=257; w2=0xC005 → seq flags 3 (unsegmented), seq 5; len 0x0004 → 5 data bytes = "abc" + CRC 0x514A. (`parse_header`)
Q3. Seq counts 10, 11, 14 on same APID. A: 2 packets lost (12, 13); log gap, request retransmission if possible, mark data gap; counter wraps at 16384 (14 bits).
Q4. How do you make calibration changes safe? A: never overwrite L0; calib table versioned with validity time; reprocess L1 with new version; products record calib + software version; regression tests on reference dataset.
Q5. Where does AI fit in the pipeline? A: event classification (PID) + direction reconstruction at L2, HK anomaly detection at monitoring, automated peak fitting/gain-drift tracking in calibration, data-quality flagging; onboard only small, verified models. (see [[LLM-Wiki/wiki/topics/ai-roles-in-match]])

## TH one-liners
- ข้อมูลดิบ (L0) ห้ามแก้ เก็บไว้ประมวลผลซ้ำได้เสมอ; ค่าแคลิเบรตต้องมีเวอร์ชัน
- แยกช่อง HK (สุขภาพเครื่อง) กับ science (event) ด้วย APID
- ตรวจ CRC และเลข sequence ทุกแพ็กเก็ต เพื่อรู้ว่าข้อมูลหายหรือเสีย

## One-call decoder (added 2026-12-19 after mock 2)
- `pk.decode_hex("0101c029...")` → per packet: header, crc_ok, gap (lost seq per APID, mod 16384), values (if APID fmt known), hex_payload ‹V› [kit-pipeline]

## Drill-kit additions (R3/R6, folded in 2026-12-19; all asserts pass in drills/code r03.py, r06.py) ‹V› [kit-drills]
- `pk.frame_sync(stream, frame_len, asm=1ACFFC1D, has_crc=True, flywheel=True)`: search marker, accept frame only if CRC ok, flywheel = expect next marker at +frame_len, re-search after miss → survives garbage bursts, bit flips, false marker inside data.
- `sk.WatermarkWindows(win_s, allowed_late_s)`: event-time windows; watermark = max_t − allowed_late; late beyond watermark → side output / correction, not silent drop. Say: event time, watermark, idempotent.
- `sk.TxConsumer`: commit offset in the SAME DB transaction as rows → crash = replay without duplicates (exactly-once effect).
- `sk.keyset_page` (WHERE (t,id) > last ORDER BY LIMIT; 200k rows 144 ms vs OFFSET 221 ms in test), `sk.minmax_decimate` (2000 pts keep spike 40.0; mean-of-100 hides it as 0.51), `sk.TokenBucket` (10/s burst 20).
- `sk.downlink_plan(packets, budget_bytes)`: heap by priority then deadline, fills byte budget; alarms > HK > science; expired packets dropped with log.
