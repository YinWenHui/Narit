# Technical follow-up chains (diagram-first)

Legend: ✅ source-checked · 🟡 general knowledge / proposal. Sources: [SOURCES.md](SOURCES.md)

### T1 "ถ้าจะใส่ AI บนยาน จะทำให้ปลอดภัยยังไง"

```mermaid
flowchart TB
  Q["Onboard AI ปลอดภัยไหม"] --> L1["ชั้นล่างสุด: rule + limit check + watchdog + safe mode 🟡<br/>AI แค่เสนอ rule override ได้เสมอ"]
  L1 --> L2["Cross-check sensor ห้ามทิ้งเงียบ<br/>บทเรียน HAKUTO-R M1 2023 ✅"]
  L2 --> L3["Time budget ตายตัว<br/>CogniSAT-6 look-ahead → ถ่ายใหม่ 60–90 s ✅ JPL"]
  L3 --> L4["เช็ก remove-before-flight + degrade ได้<br/>IM-1: สวิตช์ laser ลืมปลด, patch NDL ไม่สำเร็จ<br/>ลงด้วย IMU + optical nav แล้วล้ม ✅ NASA NTRS"]
  L4 --> L5["MATCH ตอนนี้: SW วิเคราะห์ offline บนพื้นดิน ✅ ASR<br/>onboard = future work → เสนอแบบเป็นขั้น 🟡"]
```

### T2 "ออกแบบ anomaly detection ให้ MATCH"

```mermaid
flowchart LR
  E["Edge: payload<br/>count rate, HV, temp, mode ✅ ASR"] --> M["Middleware: decode RS-422/packet ✅<br/>เก็บ L0 raw ไว้เสมอ 🟡"]
  M --> A1["Ground rule: limit + rate-of-change 🟡"]
  M --> A2["Ground ML: Isolation Forest / forecast residual 🟡<br/>เช่น Chronos-2 zero-shot"]
  A1 --> O["Operator review + ack 🟡"]
  A2 --> O
  O --> F["แยกให้ได้: SEP จริง vs detector fault<br/>เทียบ HK + ข้อมูลดวงอาทิตย์ 🟡"]
```

- คำถามต่อที่น่าจะตาม: "แยก solar particle event จริงกับ noise ยังไง" → ดู count rate หลายชั้นพร้อมกัน + HK ปกติ = event จริง; HV/temp ผิดปกติด้วย = สงสัย fault 🟡

### T3 "ถ้าให้ทำ simulation / dashboard ของภารกิจ"

```mermaid
flowchart LR
  P["คำนวณ offline<br/>GMAT/Orekit วงโคจร, Geant4 อนุภาค 🟡"] --> S["packet schema เดียวกับของจริง 🟡"]
  S --> U1["Open MCT: telemetry plots ✅ Apache-2.0"]
  S --> U2["Three.js / CesiumJS: 3D ✅"]
  U1 --> R["ใช้ซ้อม ops + ทดสอบ AI ก่อนข้อมูลจริงมา (CE-7 NET 2027 ✅ PR)"]
  U2 --> R
```

- ประโยคเดียว: "ไม่สร้าง engine ใหม่ ใช้ของ open source + schema เดียวกับ ground software จริง"
