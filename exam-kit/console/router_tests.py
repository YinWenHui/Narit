"""Router test set: 48 sample questions (EN + TH) -> expected route id(s). Run: python router_tests.py
A case passes if the top route is in the accepted set. Sources: mock-1/2/3, qbank, new variants."""
from router import route
CASES = [
 # S1 anomaly / FDIR
 ("Design an anomaly detection method for housekeeping telemetry of a lunar payload.", {"S1"}),
 ("Explain how you would build FDIR for a particle detector: detection, isolation, recovery.", {"S1"}),
 ("The detector temperature slowly drifts over weeks. Which method detects drift and why?", {"S1"}),
 ("จงอธิบายวิธีตรวจจับความผิดปกติของข้อมูล telemetry ของยานอวกาศ", {"S1"}),
 ("A sensor value stays exactly constant for 40 samples. What fault is this and how do you flag it?", {"S1"}),
 ("Compare z-score, MAD and isolation forest for outlier detection on spacecraft data.", {"S1"}),
 # S2 plot
 ("Here are 20 HK samples at 1 Hz (temp_C, bus_V, current_A). Plot them and describe the trend.", {"S2","S1"}),
 ("จงพล็อตกราฟข้อมูลต่อไปนี้ และอธิบายแนวโน้มที่เห็น", {"S2"}),
 ("Using the table below, draw a chart of battery voltage versus time.", {"S2"}),
 # S3 design
 ("Design the ground data pipeline for MATCH from downlink to dashboard.", {"S3"}),
 ("Propose a data warehouse architecture for MATCH L0 to L3 products.", {"S3"}),
 ("จงออกแบบสถาปัตยกรรมระบบภาคพื้นดินสำหรับรับข้อมูลจากดาวเทียม", {"S3"}),
 # PKT
 ("Decode this CCSDS packet: 0101C0050004616263514A. Give APID, type and sequence count.", {"PKT"}),
 ("Compute the CRC-16-CCITT of the bytes 31 32 33 34 35 36 37 38 39.", {"PKT"}),
 ("Two hex packets are given; check whether a packet is missing using the sequence count.", {"PKT"}),
 # S4
 ("Am-241 peak at ADC 2186, Pu-239 at ADC 2055, sigma 25 ADC. Gain, offset, energy resolution?", {"S4"}),
 ("Binned counts of an alpha peak are given. Fit and report mean, FWHM and resolution.", {"S4"}),
 ("Background is 2 counts/s and 15 counts are observed in 3 s. Is this significant?", {"S4"}),
 ("What is a pedestal and how do you subtract it per channel?", {"S4"}),
 ("จงอธิบายการสอบเทียบพลังงาน (energy calibration) ของดีเทคเตอร์จากสเปกตรัม", {"S4"}),
 ("Two detectors with rates 1 kHz and 2 kHz and a 100 ns coincidence window: accidental rate?", {"S4"}),
 # S5
 ("What is the difference between solar energetic particles and galactic cosmic rays?", {"S5"}),
 ("Why measure neutrons on the lunar surface? Explain ALIGN's detectors.", {"S5"}),
 ("อธิบายรังสีคอสมิกและผลต่ออุปกรณ์อิเล็กทรอนิกส์บนยานอวกาศ", {"S5"}),
 # S6
 ("Write an SQL query for the hourly maximum temperature and count of out-of-limit samples.", {"S6"}),
 ("Design a MongoDB document for a detector event.", {"S6"}),
 ("จงเขียนคำสั่ง SQL หาค่าเฉลี่ยรายชั่วโมงจากตาราง telemetry", {"S6"}),
 # S7
 ("Write a C# function that parses a byte array into a packet header.", {"S7"}),
 ("Using LINQ in C#, compute mean and standard deviation of a list of readings.", {"S7"}),
 # S8
 ("How long does it take to download 2 GB at 2 Mbit/s? What is the Earth-Moon light time?", {"S8"}),
 ("A 14-bit ADC covers 0-2 V. Calculate the LSB and quantisation noise.", {"S8"}),
 ("Estimate the free space path loss for a 2.2 GHz link to the Moon (link budget).", {"S8"}),
 ("จงคำนวณปริมาณข้อมูลต่อวัน ถ้าอุปกรณ์ส่งข้อมูล 50 kbit/s", {"S8"}),
 # S9
 ("Detector flags 40 windows, 30 are real anomalies, 50 real in total. Precision, recall, F1?", {"S9"}),
 ("Compare LSTM and Transformer for telemetry forecasting.", {"S9"}),
 ("How do you avoid overfitting when training a neural network on limited data?", {"S9"}),
 ("จงอธิบายการสร้างแบบจำลองทางคณิตศาสตร์ด้วยปัญญาประดิษฐ์ สำหรับข้อมูลดีเทคเตอร์", {"S9"}),
 # S10
 ("List the operating modes of MATCH and the four software layers described in the ground software paper.", {"S10"}),
 ("Which ASIC does MATCH use and how was hardware-in-the-loop testing done?", {"S10"}),
 # S11
 ("Given a FITS image, detect stars and do aperture photometry.", {"S11"}),
 ("Find the period of a variable star from its light curve; beware of aliases.", {"S11"}),
 # S12
 ("Commanded quaternion [0.9239,0,0,0.3827], measured [0.9063,0,0,0.4226]. Pointing error?", {"S12"}),
 ("Lunar orbit at 100 km altitude: orbital period and orbits per day.", {"S12","S8"}),
 ("Compute the Hohmann transfer delta-v from 400 km to GEO.", {"S12"}),
 ("จงคำนวณคาบการโคจรของดาวเทียมที่ความสูง 500 กม.", {"S12","S8"}),
 # FACT
 ("When is Chang'e-7 expected to launch and what is MATCH's role on it?", {"FACT","S10"}),
 ("ฉางเอ๋อ 8 จะลงจอดที่ไหน และ สดร. ส่งอุปกรณ์อะไรไป", {"FACT"}),
 # WEB
 ("Build a web dashboard that shows live telemetry with colour-coded limits.", {"WEB"}),
 ("How would you make a 3D web model of the payload in the browser?", {"WEB","S12"}),
 # ESSAY
 ("Essay: why do you want this role and what would be your contribution in the first 6 months?", {"ESSAY"}),
 ("เรียงความ: AI จะช่วยงานสำรวจอวกาศห้วงลึกได้อย่างไร และบทบาทของตัวคุณ", {"ESSAY"}),
 # AIROLE
 ("Onboard versus ground processing for a lunar particle detector: discuss the trade-offs.", {"AIROLE","S3"}),
 ("Packets arrive late and out of order. Design a crash-safe consumer that computes 1-minute averages exactly once.", {"STREAM"}),
 ("The browser must plot 10 million points; how do you downsample and paginate the API?", {"STREAM","WEB"}),
 ("Only 50 MB can be downlinked per pass; choose which packets to send using priorities.", {"STREAM"}),
 ("Apply a trapezoidal shaping filter with pole-zero correction to preamp pulses and flag pile-up.", {"PULSE"}),
 ("At 50 kcps with 2 us dead time, what fraction of events is lost (paralyzable vs non-paralyzable)?", {"PULSE","S4"}),
 ("Find the attached sync marker 1ACFFC1D in the byte stream and extract fixed-length frames.", {"PKT"}),
]
if __name__ == "__main__":
    ok = 0
    for q, exp in CASES:
        r = route(q); got = r["best"]["id"]; p = got in exp; ok += p
        if not p: print(f"FAIL got {got} want {exp}: {q[:70]}  hits={r['hits']}")
    print(f"{ok}/{len(CASES)} passed")
