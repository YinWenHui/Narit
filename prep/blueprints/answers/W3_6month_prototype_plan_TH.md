# W3 คำตอบตัวอย่าง: "วางแผนพัฒนาซอฟต์แวร์ต้นแบบ (prototype) ระบบแสดงผลข้อมูล payload ภายใน 6 เดือน" (10 คะแนน)
ต่อยอดตารางใน EXAM-PACK mock 3 ข้อ 2 โดยผูกกับ blueprint ที่ทดสอบแล้ว (B1–B5) เพื่อให้แผน "จับต้องได้" ~8 นาที

---

**เป้าหมาย:** ภายใน 6 เดือน มีระบบต้นแบบรับข้อมูล telemetry (packet/CSV) → เก็บในฐานข้อมูล → API → dashboard แสดงผล + แจ้งเตือนความผิดปกติ (AI/FDIR) ใช้กับข้อมูลจำลองและข้อมูลทดสอบ HIL ได้ (สมมติฐาน: ทีม 2–3 คน, ข้อมูลจริงยังไม่ครบ ‹U›)

```mermaid
gantt
  title Prototype payload display system (6 months)
  dateFormat YYYY-MM-DD
  axisFormat %b
  section M1 Requirements
  Users, ICD, data dictionary, KPI          :a1, 2027-01-04, 30d
  section M2 Data layer
  Ingest (CRC, seq gap) + DB schema (B2/B3) :a2, after a1, 30d
  section M3 Processing
  Calibration v1 + limit/stuck rules        :a3, after a2, 30d
  section M4 UI
  Dashboard + alerts + ack (B4)             :a4, after a3, 30d
  section M5 AI + test
  AI anomaly + FDIR (B5), HIL/replay tests  :a5, after a4, 30d
  section M6 Handover
  Docs, training, demo, roadmap             :a6, after a5, 30d
```

| เดือน | งานหลัก | deliverable / เกณฑ์ผ่าน (KPI) |
|---|---|---|
| 1 | เก็บ requirement กับนักวิทย์และวิศวกร subsystem, ICD, รูปแบบ packet, ช่องสัญญาณ + limit | requirement doc, data dictionary, KPI ตกลงร่วมกัน |
| 2 | ingest (CRC, sequence gap, idempotent) + ฐานข้อมูล (SQLite → PostgreSQL) + ข้อมูลจำลอง | API `/ingest`, `/telemetry` ผ่าน unit test; ไม่มีข้อมูลหายแบบเงียบ |
| 3 | decom + calibration มีเวอร์ชัน, rule พื้นฐาน (limit, stuck, rate) | L1/L2 + alert rules v1; reprocess จาก L0 ได้ |
| 4 | dashboard (ค่าล่าสุด, กราฟ+limit, alert + ack), live update | ใช้งานได้ offline/online; ผู้ใช้ทดสอบ ≥ 2 คน |
| 5 | AI anomaly detection + FDIR (robust z, CUSUM, stuck, PCA), ทดสอบด้วย fault injection + HIL | event recall, delay, false alarm/วัน ตาม KPI |
| 6 | เอกสาร (EN/TH), คู่มือ, สอนผู้ใช้/intern, demo, roadmap ระยะถัดไป | ส่งมอบ, demo ต่อทีม, backlog เฟส 2 |

**วิธีบริหาร:** sprint 2 สัปดาห์, demo ทุก sprint, Git + CI รัน test อัตโนมัติ, issue tracker, สรุปความเสี่ยงทุกเดือน

**ความเสี่ยงและการรับมือ:**
- ข้อมูลจริง/ICD มาช้า → ใช้ simulator + ข้อมูลจำลอง (มีแล้วใน blueprint) และออกแบบ schema แบบ narrow เพิ่มช่องสัญญาณได้ไม่ต้องแก้ตาราง
- requirement เปลี่ยน → sprint สั้น, จัดลำดับ backlog กับผู้ใช้
- แจ้งเตือนมากเกินไป (alarm flood) → รวมเป็น episode + N-of-M (ในการทดสอบ: limit check ให้ 31 แถวต่อเหตุการณ์ไฟตก, FDIR ให้ 1 แถว)
- ทีมหลายประเทศ/หลายภาษา → เอกสารสองภาษา, ประชุมประจำ, ICD เป็นแหล่งความจริงเดียว

**สรุป:** ทำ "ข้อมูลไหลครบทั้งเส้น" ให้ได้ก่อน (เดือน 2–4) แล้วจึงเพิ่ม AI ในเดือน 5 โดยวัดผลด้วย KPI ที่ตกลงตั้งแต่เดือน 1
