---
type: topic
tags: [narit, exam, mock, thai, practice]
sources: [kit-tmkit, kit-csharp, p-job286, p-asr2026-full, cv]
updated: 2026-12-19
---
# Mock exam 3 (8 questions, Thai wording, 90 min): essay + PM + C# + astro data
Links: [[LLM-Wiki/wiki/topics/exam-mock-2]] [[LLM-Wiki/wiki/topics/exam-th-en-terms]] [[LLM-Wiki/wiki/topics/exam-day-workflow]]
Questions = guesses ‹U›, written in Thai the way a NARIT paper might phrase them. Rule: question in Thai → answer in Thai with English technical terms in brackets. Code outputs real (2026-12-19).

## ข้อ 1 (เรียงความ 15 คะแนน) "AI และการประมวลผลจะช่วยงานวิศวกรรมอวกาศห้วงลึกของ สดร. ได้อย่างไร"
โครงตอบ 4 ย่อหน้า (Edge → Middleware → Application → คน):
1. ปัญหา: ข้อมูลจากยาน (telemetry) มาเป็นช่วง, ช้า (~1.28 s Moon), ปริมาณจำกัด; ทีมเล็ก ต้องตรวจสุขภาพเครื่อง + วิเคราะห์วิทยาศาสตร์ ‹G›
2. Edge (บนยาน): logic แบบ deterministic, ตัด noise, จัด packet; AI บนยานเฉพาะโมเดลเล็กที่ freeze + ทดสอบแล้ว ‹G›
3. Ground: pipeline L0→L3 ตามโครง ground software ของ MATCH (event detection, signal processing, calibration ‹V› [p-asr2026-full]); AI ช่วย: auto peak-fit/gain drift, particle ID (ΔE–E), HK anomaly detection, SEP alert, surrogate model ของเครื่องมือ
4. Application + คน: dashboard, 3D digital twin ให้ทีม Aerospace/GNC เห็นข้อมูลเดียวกัน; คนอนุมัติก่อนส่งคำสั่ง/ปล่อยข้อมูล; วัดผลด้วย false alarm/day, detection delay
ปิด: "เริ่มจากวิธีง่ายที่ตรวจสอบได้ แล้วค่อยใช้ ML เมื่อชนะ baseline บนข้อมูลที่แยกไว้"

## ข้อ 2 (แผนงาน 10 คะแนน) "วางแผนพัฒนาซอฟต์แวร์ต้นแบบ (prototype) สำหรับระบบแสดงผลข้อมูล payload ภายใน 6 เดือน"
JD duty: plan + manage project, prototype, coordinate subsystem engineers ‹V› [p-job286].
| เดือน | งาน | ผลลัพธ์ (deliverable) |
|---|---|---|
| 1 | เก็บ requirement กับนักวิทย์ + วิศวกร subsystem, ICD/รูปแบบข้อมูล | requirement doc, data dictionary |
| 2 | ingest + DB + test data จำลอง | L0/L1 pipeline + unit test |
| 3 | calibration + anomaly rule พื้นฐาน | L2 + alert rules v1 |
| 4 | dashboard + 3D view | web prototype |
| 5 | ทดสอบกับข้อมูลจริง/จำลอง, ปรับ, ML ตัวแรก | test report, metric |
| 6 | เอกสาร, สอน intern/ผู้ใช้, ส่งมอบ | manual, demo, roadmap |
Risk: ข้อมูลจริงมาช้า → ใช้ simulator; requirement เปลี่ยน → sprint 2 สัปดาห์; ทีมข้ามประเทศ → meeting ประจำ + เอกสารสองภาษา (ไทย/จีน/อังกฤษ).

## ข้อ 3 (C# 10 คะแนน) "เขียนโปรแกรม C# อ่าน packet ข้อมูล hex ตรวจ CRC และหา packet ที่หาย"
Use `Tm.DecodeStream(hex)` in `exam-kit/code/csharp/TmKit.cs` (tested: seq 41 ok, seq 43 CRC fail, gap 1) ‹V› [kit-csharp]. Key points to write: big-endian via `BinaryPrimitives`, length field +1, CRC-16/CCITT-FALSE, gap mod 16384, keep bad packets flagged not deleted.

## ข้อ 4 (ข้อมูลดาว 10 คะแนน) "ข้อมูลความสว่างดาวแปรแสง (เวลาเป็นวัน, สังเกตกลางคืนเท่านั้น) หาคาบ"
Test: 20 nights × 15 points, true P = 0.4137 d. `tk.dominant_period((t, f), pmin=0.1, pmax=5)` → **0.41365 d**, amplitude 0.051 ✓; `ak.period_search` (coarser grid) → 0.4131 d. Warn about **1-day alias**: 1/(1/P − 1) = 0.7056 d — check by folding at both; plot folded light curve (`ak.fold`). ‹V› [kit-tmkit]

## ข้อ 5 (สอบเทียบ 6 คะแนน) "gain 0.002511 MeV/ADC, offset −0.0040 MeV ค่า ADC 1500, 2055, 2186, 3000 = พลังงานเท่าไร"
E = g·ADC + o → 3.762, 5.156, 5.485, 7.529 MeV ✓ (2055/2186 reproduce Pu-239 5.157 / Am-241 5.486 within 1 keV ‹V›). Comment: 3000 ADC is extrapolation beyond calibration points → need a higher-energy source or check linearity.

## ข้อ 6 (NoSQL 8 คะแนน) "ออกแบบ document สำหรับเก็บ event ของ detector ใน MongoDB"
```json
{"_id": "2027-03-01T10:00:00.123456Z#L3#000123", "t": {"$date": "2027-03-01T10:00:00.123Z"}, "t_us": 123456,
 "run_id": "R0421", "mode": "science", "layer": 3,
 "hits": [{"side": "x", "strip": 17, "adc": 2186}, {"side": "y", "strip": 40, "adc": 2170}],
 "bgo_adc": 5120, "energy_MeV": 5.49, "pid": "alpha", "calib_ver": 7, "quality": 0}
```
Index {t:1}, {run_id:1,t:1}; time-series collection or bucket per minute; keep calib_ver so data can be reprocessed; raw L0 separately and immutable. When SQL is better: calibration tables, config, users, joins.

## ข้อ 7 (validation 8 คะแนน) "จะยืนยันได้อย่างไรว่าโมเดล AI ที่สร้างใช้งานได้จริง"
Baseline first (limit/rule/Gaussian fit) → split ตามเวลา → metric ตามการใช้งาน (event recall, false alarm/day, delay; for fits: bias of μ, χ²) → stress test (inject synthetic faults, SEP bursts, temperature extremes) → compare vs baseline on held-out → explainability (show plots/features) → shadow mode with operators before use → monitor drift + retrain with version control.

## ข้อ 8 (สื่อสารวิทยาศาสตร์ 6 คะแนน) "อธิบาย MATCH ให้นักเรียนมัธยมเข้าใจใน 5 ประโยค"
"MATCH เป็นเครื่องวัด 'ฝนอนุภาค' ที่มองไม่เห็นในอวกาศ ซึ่งมาจากดวงอาทิตย์และกาแล็กซี / มันจะไปโคจรรอบดวงจันทร์กับยานฉางเอ๋อ 7 ของจีน / ชั้นซิลิคอนบอกว่าอนุภาคมาทางไหน คริสตัล BGO บอกว่าแรงแค่ไหน / ข้อมูลนี้ช่วยปกป้องนักบินอวกาศและอุปกรณ์อิเล็กทรอนิกส์ในอนาคต / และเป็น payload ที่คนไทยร่วมสร้างเพื่อไปโคจรรอบวัตถุอื่นนอกโลก" (facts ‹V› MATCH page + PR; outreach duty in JD ‹V›).
