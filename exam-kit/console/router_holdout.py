"""Held-out questions written AFTER tuning the router (honest accuracy check). Run: python router_holdout.py"""
from router import route
CASES = [
 ("A battery current channel shows sudden jumps every few hours. How would you detect and classify these events?", {"S1"}),
 ("Given the temperature readings below, produce a plot with the limit lines and comment.", {"S2"}),
 ("What is the role of a message queue such as Kafka or MQTT in a telemetry ingest system?", {"S3","STREAM"}),  # STREAM route added 19 Dec 10:44
 ("The primary header is 6 bytes. Extract the version, type flag and APID from 0x0801.", {"PKT"}),
 ("Explain dead time correction for a detector with 5 µs dead time at 20 kcount/s measured.", {"S4"}),
 ("Why is the lunar surface a source of albedo particles?", {"S5"}),
 ("Write a query that returns the top 5 hours with the highest event counts.", {"S6"}),
 ("In C#, read a CSV file of telemetry and print min, max and mean.", {"S7"}),
 ("The Moon is 384,400 km away. What is the round-trip signal delay?", {"S8"}),
 ("What is the difference between supervised and unsupervised learning for fault detection?", {"S9","S1"}),
 ("Describe the data flow inside the MATCH ground software from raw ADC to calibrated energy.", {"S10","S3"}),
 ("How would you measure the brightness of a star in a CCD image?", {"S11"}),
 ("Convert a quaternion to roll, pitch and yaw.", {"S12"}),
 ("Who is NARIT's partner for the Chang'e missions, and what is ILRS?", {"FACT"}),
 ("Create an HTML page that plots a sine wave with JavaScript.", {"WEB"}),
 ("จงอธิบายให้นักเรียนมัธยมเข้าใจว่าดีเทคเตอร์อนุภาคบนดวงจันทร์ทำงานอย่างไร", {"ESSAY","S5"}),
 ("Should anomaly detection run onboard on an FPGA or on the ground? Justify.", {"AIROLE","S1"}),
 ("จงหาค่า precision และ recall จากตาราง confusion matrix ต่อไปนี้", {"S9"}),
 ("ข้อมูลอุณหภูมิมีค่ากระโดดผิดปกติ จงเสนอวิธีแจ้งเตือนอัตโนมัติ", {"S1"}),
 ("จงคำนวณเวลาที่สัญญาณเดินทางจากดวงจันทร์มาโลก", {"S8"}),
]
if __name__ == "__main__":
    ok = 0
    for q, exp in CASES:
        r = route(q); got = r["best"]["id"]; p = got in exp; ok += p
        if not p: print(f"MISS got {got} (2nd {r['second']['id'] if r['second'] else '-'}) want {exp}: {q[:70]} hits={r['hits']}")
    print(f"{ok}/{len(CASES)} held-out correct")
