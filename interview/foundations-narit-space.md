## ★ พื้นฐานที่กรรมการอาจถาม (ภาพรวม ไม่ใช่โค้ด)

<callout icon="🧱" color="yellow_bg">
</callout>

### F1 งานอวกาศทั้งหมดของ NARIT: ไทม์ไลน์ (🎯 คำถาม "รู้จักงานอวกาศของเราแค่ไหน" 70%)

```mermaid
flowchart LR
  T21["5 เม.ย. 2564<br/>ลงนาม TSC<br/>NARIT = เลขานุการ ✅ TSC"]:::tsc --> T23a["เม.ย. 2566<br/>NARIT + มหิดล<br/>เสนอ MATCH ให้ CE-7 ✅ ILRS"]:::ce7
  T23a --> T23b["25 ก.ย. 2566<br/>MoU NARIT–DSEL ใต้ CNSA<br/>เริ่มโครงการทางการ ✅ ILRS"]:::ce7
  T23b --> T24a["ต้นปี 2567<br/>เริ่มพัฒนา MATCH ร่วมกัน ✅ NEWS"]:::ce7
  T24a --> T24b["5 เม.ย. 2567<br/>อว.–CNSA MoU 2 ฉบับ<br/>รวม ILRS 🟡 CNSA-N"]:::ce7
  T24b --> T24c["ต.ค. 67–ก.ค. 68<br/>MATCH EM → QM ✅ NEWS"]:::ce7
  T24c --> T25a["24 เม.ย. 2568<br/>ALIGN ได้รับเลือกขึ้น CE-8 🟡 CNSA-N"]:::ce8
  T25a --> T25b["29 ส.ค. 2568<br/>ส่งมอบ MATCH ที่ NSSC ปักกิ่ง ✅ NEWS"]:::ce7
  T25b --> T26a["18 เม.ย. 2569<br/>TSC-1 EM 60%<br/>ผ่าน TVAC, รังสี, สั่น ✅ GOV"]:::tsc
  T26a --> T26b["24 ส.ค. 2569<br/>CE-7 เลื่อนเป็น 2570<br/>ถัดไป ALIGN ✅ PR"]:::ce7
  T26b --> T27["2570<br/>CE-7 ปล่อย วันยังไม่ประกาศ ✅ PR<br/>TSC-1 เป้าปล่อย ✅ GOV"]:::now
  T27 --> T28["~2571–2572<br/>CE-8 + ALIGN 🟡 CNSA-N"]:::ce8
  classDef tsc fill:#dcfce7,stroke:#15803d
  classDef ce7 fill:#dbeafe,stroke:#1d4ed8
  classDef ce8 fill:#ede9fe,stroke:#6d28d9
  classDef now fill:#fecaca,stroke:#b91c1c
```

<i>สีเขียว = ดาวเทียมไทย TSC · ฟ้า = CE-7 MATCH · ม่วง = CE-8 ALIGN · แดง = ปีที่จะเกิดถัดไป</i>

- NARIT มี <b>2 สายงานอวกาศ</b>: (1) <b>ดาวเทียมไทยเอง</b> TSC-1 (2) <b>deep space กับจีน</b> MATCH → ALIGN ภายใต้ ILRS
- หน้า Space System Technologies ของ NARIT ยังมีงาน <b>Payload Deployable Mechanism</b> และ <b>CMOS-Digital Sun Sensor</b> ✅ [SST] (ยังไม่ได้อ่านรายละเอียด)
- ตำแหน่งนี้อยู่ใต้ <b>Deep Space Exploration Engineering CoE</b> ✅ [JD] และ NARIT บอกว่ากำลังสร้าง deep space engineering lab ✅ [PR]

### F2 ใครเกี่ยวกับใคร (relationship)

```mermaid
flowchart TB
  MHESI["อว. MHESI"] --> NARIT(("NARIT")):::n
  MHESI -- "MoU 2567 🟡" --> CNSA["CNSA"]
  CNSA --> DSEL["DSEL"]
  CNSA --> ILRS["ILRS<br/>นำโดย CNSA + Roscosmos ✅ ILRS"]
  NARIT -- "MoU 25 ก.ย. 2566 ✅" --> DSEL
  NARIT --- MU["ม.มหิดล<br/>Prof. Ruffolo ✅ MATCH"]
  NARIT --- RMUTT["มทร.ธัญบุรี ✅ MATCH"]
  NARIT --> MATCH["CE-7 MATCH<br/>บน orbiter ✅"]:::p
  NARIT --> ALIGN["CE-8 ALIGN<br/>neutron, lander 🟡"]:::p
  MATCH -. "ส่งมอบที่" .-> NSSC["NSSC CAS<br/>+ CIOMP, IMP, Jilin ✅ NEWS"]
  ILRS --> MATCH
  ILRS --> ALIGN
  NARIT -- "เลขานุการ ✅ TSC" --> TSC["Thai Space Consortium<br/>6 หน่วยงาน + 7 มหาวิทยาลัย<br/>+ 1 กลาโหม ✅ TSC"]
  TSC --> TSC1["TSC-1 ~100 kg SSO 500–600 km<br/>hyperspectral + space weather payload<br/>NARIT = ground station ✅ TSC1"]:::p
  NARIT --> COE["Deep Space Exploration<br/>Engineering CoE ✅ JD"] --> ROLE["ตำแหน่ง AI and<br/>Computing Engineer"]:::r
  classDef n fill:#1f2937,color:#fff
  classDef p fill:#dbeafe,stroke:#1d4ed8
  classDef r fill:#fecaca,stroke:#b91c1c
```

- จุดเชื่อมที่น่าพูด: <b>space weather</b> อยู่ทั้งใน MATCH ✅ และ TSC-1 ✅ [TSC1] → งาน AI ด้านข้อมูลอนุภาคใช้ข้ามโครงการได้ 🟡 (ข้อเสนอของเรา)
- NARIT เป็น ground station ของ TSC-1 ✅ [TSC1] → งาน ground software / pipeline มีที่ใช้ในไทยด้วย ไม่ใช่แค่ข้อมูลจากจีน 🟡
- 🚫 หน้า ILRS ของ NARIT ยังเขียน "เข้าวงโคจรปี 2026" (หน้าเก่า) ให้ยึด press release 24 ส.ค. 2569 ว่าเลื่อนเป็น 2027

### F3 ภาพรวมทั้งภารกิจ (big picture ไม่ใช่โค้ด)

```mermaid
flowchart LR
  subgraph SP["Space segment"]
    PL["Payload<br/>เครื่องวัด เช่น MATCH"] --> BUS["Spacecraft bus<br/>ไฟ ความร้อน ทิศ คอมพิวเตอร์ วิทยุ"]
  end
  BUS -- "downlink: HK + science" --> GS["Ground station<br/>จานรับ"]
  GS -- "uplink: คำสั่ง" --> BUS
  GS --> MCC["Mission control<br/>ดูสุขภาพยาน ส่งคำสั่ง"]
  GS --> SDC["Data centre<br/>เก็บ + แยกข้อมูล"]
  SDC --> PT["ทีม payload<br/>ground SW: event, calib"]:::me
  PT --> US["ผู้ใช้<br/>นักวิทย์ space weather"]
  classDef me fill:#fecaca,stroke:#b91c1c
```

<i>🟡 ความรู้ทั่วไป · กล่องแดง = ที่ตำแหน่งนี้น่าจะทำงาน (สมมติฐาน 🟡 ตาม [NEWS] ที่บอกว่าทีมไทยทำ data processing SW + calibration ✅) · เส้นทางข้อมูลจีน → ไทย ❓</i>

- Payload = เครื่องมือที่ทำภารกิจ · Bus = ทุกอย่างที่ทำให้ payload ทำงานได้
- ข้อมูลมี 3 ชนิด: <b>housekeeping</b> (สุขภาพเครื่อง) · <b>science</b> (ผลวัด) · <b>telecommand</b> (คำสั่งขาขึ้น) 🟡
- ดวงจันทร์ไกล ~384,000 km สัญญาณใช้ ~1.28 วินาทีทางเดียว 🟡 · downlink จำกัด จึงต้องคัดข้อมูลบนยาน 🟡

### F4 Payload MATCH วัดอนุภาคอย่างไร (สั้น)

```mermaid
flowchart LR
  P["อนุภาค<br/>p, α, e"] --> D["DSSD<br/>ตำแหน่ง + ΔE<br/>→ ทิศ"] --> B["BGO<br/>พลังงานรวม E"]
  D --> E["ASIC / SiPM / ADC"]
  B --> E
  E --> F["FPGA<br/>trigger, ตัด noise,<br/>แพ็กเก็ต"] --> Y["ยาน → โลก"] --> G["Ground SW<br/>event detection,<br/>signal proc, calibration ✅ ASR"]
  G --> R["ΔE–E แยกชนิดอนุภาค 🟡<br/>ทิศจากหลายชั้น 🟡"]
```

<i>DSSD + BGO ✅ [ASR] · ASIC, SiPM, ADC, FPGA ✅ [AGENT] อ้าง spaceth.co + ASR · ΔE–E เป็นหลักการทั่วไป 🟡</i>

- พูดสั้น: <b>"DSSD บอกว่าอนุภาคมาทางไหน BGO บอกว่าแรงแค่ไหน FPGA คัดและส่ง ภาคพื้นดินแปลงเป็นฟิสิกส์"</b>
- ทำไมต้อง calibrate: ค่า ADC ไม่ใช่พลังงาน ต้องเทียบกับแหล่งที่รู้ค่า (Am-241, Pu-239 alpha) ✅ [ASR]
- ด้านบนหันออก ด้านล่างหันเข้าดวงจันทร์ (วัด albedo) ✅ [MATCH]

### F5 วงจรชีวิต payload + การทดสอบ

```mermaid
flowchart LR
  R["Requirement"] --> EM["EM<br/>ทดสอบไฟฟ้า สื่อสาร<br/>สั่น EMC ✅ NEWS"] --> QM["QM<br/>81 ชิ้น Mg MB15<br/>ทดสอบซ้ำ ✅ NEWS"] --> FM["FM<br/>เครื่องบินจริง ✅ NEWS"] --> DL["ส่งมอบ<br/>29 ส.ค. 68 ✅"] --> CAL["calibrate energy + direction<br/>ปรับ SW หาทิศ ✅ NEWS"] --> L["รอปล่อย 2027 ✅ PR"] --> OP["ปฏิบัติการ + วิเคราะห์ 🟡"]:::me
  classDef me fill:#fecaca,stroke:#b91c1c
```

- TSC-1 ผ่าน thermal vacuum, radiation, vibration ในช่วง EM ✅ [GOV] = ชุดทดสอบมาตรฐานของงานอวกาศ
- งาน AI engineer น่าจะหนักช่วง calibration → operations 🟡

### F6 คำถามพื้นฐานที่ตอบได้ใน 1 ประโยค

| คำถาม | ตอบสั้น | ป้าย |
| --- | --- | --- |
| Payload ต่างจาก bus ยังไง | payload ทำภารกิจ bus ดูแลไฟ ความร้อน ทิศ คอมพิวเตอร์ วิทยุ | 🟡 |
| Telemetry ต่างจาก telecommand | telemetry ยาน → โลก (HK + science) · telecommand โลก → ยาน | 🟡 |
| Housekeeping คืออะไร | ข้อมูลสุขภาพเครื่อง อุณหภูมิ แรงดัน กระแส count rate | 🟡 |
| ทำไมต้องคัดข้อมูลบนยาน | downlink จำกัด และติดต่อได้เป็นช่วง | 🟡 |
| SEP / GCR / albedo | อนุภาคจากดวงอาทิตย์ / จากนอกระบบสุริยะ / สะท้อนจากผิวดวงจันทร์ | 🟡 |
| ทำไม space weather สำคัญ | รังสีทำลายอิเล็กทรอนิกส์และเป็นอันตรายต่อนักบินอวกาศ | 🟡 + ✅ [NEWS] เป้าหมาย MATCH |
| FDIR | ตรวจพบ แยกสาเหตุ ฟื้นคืน ความผิดปกติ | 🟡 |
| Data level L0/L1/L2 | ดิบ / สอบเทียบแล้ว / เป็นผลทางฟิสิกส์ เช่น flux | 🟡 |
| EM / QM / FM | ต้นแบบไฟฟ้า / รับรองแบบ / เครื่องบินจริง | ✅ [NEWS] |
| ILRS | สถานีวิจัยดวงจันทร์นานาชาติ นำโดย CNSA + Roscosmos | ✅ [ILRS] |
| ALIGN วัดอะไร | นิวตรอนที่ผิวดวงจันทร์ บน lander CE-8 | 🟡 [CNSA-N] + ✅ ชื่อโครงการถัดไป [PR] |
