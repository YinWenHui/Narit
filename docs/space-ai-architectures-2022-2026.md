# 🏗️ Space AI software architectures 2022–2026: 13 projects + good design patterns

Notes 19 Dec 2026 for the NARIT AI & Computing Engineer role. Focus: how each system's software is layered and what makes it robust. Skips what is already in the Notion pages *Foundation: ระบบยานอวกาศ, payload CE-7 MATCH และจุดที่ AI เข้าไปช่วย*, *System Diagram ใหญ่: Sensor → Controller → Bus → OBC → RF → Ground → Database → Backend → Frontend*, *พื้นฐานซอฟต์แวร์และ AI สำหรับระบบอวกาศ (payload, lander, rover)* and *Catalog: โมเดล AI ในตลาดที่ใช้กับงานอวกาศได้ (onboard ถึง ground) ปี 2569* (Φsat, AEGIS, Telemanom, ESA-ADB, Chang'e 6, DAMPE, hls4ml).

**Legend:** ✅ checked in a linked source · 🟡 general knowledge, not re-checked · 🔶 my inference or not verified

## Good design patterns (read this first)

1. **Layer autonomy, keep a dumb safe floor.** Every project runs AI or vision on top of a deterministic base: limit checks, safe mode, a hardware watchdog. AI proposes, the rule layer can always override. (CADRE: an FPGA outside autonomy power-cycles the rovers on a fixed schedule ✅)
2. **Never trust one sensor, and never silently drop one.** HAKUTO-R M1 crashed because software flagged a correct altimeter as faulty after a crater rim surprise ✅. Fix: cross-check sensors, and when you reject one, raise an alarm and degrade gracefully instead of trusting the model.
3. **Design for failure, not for success.** Chandrayaan-3 widened the landing zone to 4 × 2.5 km, added fuel, more solar panels, a second on-board computer ✅. Ask "what if sensor/engine/algorithm fails?" for each phase.
4. **Keep a patchable, reconfigurable stack.** IM-1 survived because the team uploaded a patch in about 2 hours and switched to a NASA lidar payload ✅. Design for in-flight sensor swap and software upload.
5. **Onboard = fast and small; ground = big and slow.** Onboard: classify, filter, decide within a time budget (Dynamic Targeting: < 90 s ✅). Ground: foundation models, retraining, analytics. Send results, not raw data (SBC-2: 1.8 GB → 92 KB ✅).
6. **Mode-based autonomy.** Split the mission into phases, each with its own algorithm and sensor set (Hera: far approach / 30–8 km / < 8 km ✅). Easier to verify than one model for everything.
7. **Distributed systems need explicit coordination rules.** Leader election + designated backup + availability over consistency (CADRE ✅); swarm consensus + mesh relay (Starling ✅).
8. **Use a component framework.** F Prime, cFS, Space ROS give you components, message bus, commands, telemetry, events for free, plus tooling for certification (static analysis, MC/DC, traceability ✅ Space ROS).
9. **Verify with simulation that matches the real target.** HAKUTO-R's sims lacked terrain data after a late landing-site change ✅. Every change to the mission must re-run the sim with the new data.
10. **Human approval at the edge of autonomy.** SBC-2 glove AI flags damage, but engineers on Earth review ✅. Same rule for LLM ops assistants on the ground.

### Reference architecture (all 13 projects map onto this)

```mermaid
flowchart LR
  subgraph EDGE["Edge: onboard"]
    S["Sensors: camera, lidar, radar, IMU"] --> P["Perception: vision nav, AI classifier"]
    P --> E["Estimation: sensor fusion, cross-check"]
    E --> D["Decision: planner / mode manager"]
    D --> X["Execution: GNC, payload control"]
    F["FDIR + safe floor: limits, watchdog, safe mode"] -.override.-> D
    F -.override.-> X
  end
  subgraph MID["Middleware: link + ground ingest"]
    L["DTN / relay / mesh"] --> G["Ground station + decoder"]
  end
  subgraph APP["Application: ground"]
    A["Analytics + retraining"] --> H["Operator review + patch upload"]
  end
  X --> L
  G --> A
  H -- "commands, patches, new maps" --> D
```

---

## A. Precision and autonomous landing

### 1. SLIM: Smart Lander for Investigating Moon

- **Org / year:** JAXA, landed 19 Jan 2024 ✅
- **AI role:** Vision-based navigation. Matches descent images to onboard maps built from Kaguya orbiter data ✅
- **Architecture:**
  - Edge: camera → crater/image matching → position fix → GNC. Landing radar for altitude, laser rangefinder for last metres ✅
  - Obstacle detection in final phase 🔶 (title of JAXA flight-results paper, paper not read)
- **Result:** Accuracy under 10 m, maybe 3–4 m. One engine lost its nozzle at ~50 m, landed on its nose ✅
- **Lesson:** Map-based nav works; mechanical faults still need a recovery mode.
- **Sources:** [Space.com](https://www.space.com/japan-slim-moon-precise-landing) · [Planetary Society](https://www.planetary.org/space-missions/slim-japans-precision-lunar-lander) · [JAXA press 25 Jan 2024](https://global.jaxa.jp/press/2024/01/file/jaxa_doc01_20240125_e.pdf)

### 2. Chandrayaan-3 Vikram lander

- **Org / year:** ISRO, landed 23 Aug 2023 🟡
- **AI role:** Hazard detection: LHDAC camera (ISRO SAC) finds a site without boulders or trenches ✅
- **Architecture (failure-based design):**
  - Two on-board computers instead of one ✅
  - Corrected Chandrayaan-2 algorithm failure; stronger legs ✅
  - Landing zone 4 × 2.5 km (was 500 × 500 m), more fuel for a divert, more solar panels, vertical speed limit 2 → 3 m/s ✅
- **Lesson:** Build margin into the envelope, not only into code.
- **Sources:** [ThePrint](https://theprint.in/india/chandrayaan-3-more-rugged-should-land-even-if-everything-goes-wrong-say-scientists/1723405) · [Business Today](https://www.businesstoday.in/latest/trends/story/chandrayaan-3s-failure-based-design-is-key-to-its-moon-landing-heres-what-it-is-395015-2023-08-22)

### 3. HAKUTO-R Mission 1 (failure case)

- **Org / year:** ispace (Japan), crashed 26 Apr 2023 ✅
- **AI role:** Onboard altitude estimation and sensor fault rejection
- **What went wrong:**
  - Landing site changed at the Feb 2021 design review; sims lacked terrain data for the new site ✅
  - Over a crater rim, the altimeter disagreed with the pre-loaded estimate; software treated the sensor as faulty and filtered it out ✅
  - Lander thought it was at ~0 m while ~5 km up, ran out of fuel and fell ✅
- **Lesson:** FDIR that rejects sensors must have a sanity check (e.g. fuel vs expected altitude) and a ground-visible alarm.
- **Sources:** [Universe Today](https://universetoday.com/161661/hakuto-rs-software-got-confused-at-the-last-minute-causing-it-to-crash-into-the-moon) · [Space.com](https://www.space.com/moon-lander-ispace-hakuto-r-crash-lunar-terrain)

### 4. IM-1 Odysseus (recovery case)

- **Org / year:** Intuitive Machines + NASA CLPS, landed 22 Feb 2024 ✅
- **AI role:** Autonomous GNC with laser rangefinders for altitude and horizontal speed
- **What happened:**
  - A physical safety switch on the rangefinders was not removed before launch ✅
  - Team switched to NASA's Doppler lidar payload (a tech demo), uploaded patches during 2 extra orbits ✅
  - Landed but tipped over (too much horizontal speed) ✅
- **Lesson:** Keep sensors swappable in software; check "remove before flight" items in pre-launch tests.
- **Sources:** [TechCrunch](https://techcrunch.com/2024/02/23/quick-thinking-and-a-stroke-of-luck-averted-a-moon-lander-disaster-for-intuitive-machines) · [EE Journal on FPGAs](https://www.eejournal.com/article/intuitive-machines-sticks-its-moon-landing-mostly-with-emergency-help-from-two-on-board-fpgas)

### 5. Blue Ghost Mission 1

- **Org / year:** Firefly Aerospace, landed 2 Mar 2025 in Mare Crisium ✅
- **AI role:** Terrain relative navigation (Space-ng) compares live images from two nav cameras with a lunar surface rendered in real time ✅
- **Architecture:** No GPS, no ground uplink during descent; detected craters, slopes, rocks; made two autonomous hazard-avoidance moves ✅
- **Since then:** Firefly bought Space-ng on 25 Jun 2026; 5 missions will use it ✅
- **Lesson:** Render-and-compare navigation lets you test the same code in a simulator and in flight.
- **Sources:** [TechTimes](https://www.techtimes.com/articles/319197/20260627/firefly-aerospace-brings-moon-landing-ai-navigation-house-after-blue-ghost-success.htm) · [Firefly autonomy](https://fireflyspace.com/spacecraft-autonomy/)

## B. Deep space and small bodies

### 6. Hera

- **Org / year:** ESA, nav by GMV (Spain) with OHB; launched 7 Oct 2024, Mars flyby Mar 2025, Didymos arrival targeted Nov 2026 ✅ (arrival itself not checked 🔶)
- **AI role:** "Self-driving" vision navigation
- **Architecture:**
  - Sensors: Asteroid Framing Camera, star tracker, laser altimeter, thermal IR, IMU ✅
  - Separate image-processing unit next to the main OBC ✅
  - 3 modes: far = dot vs stars; 30–8 km = edge/centroid of Didymos; < 8 km = feature tracking of boulders and craters + dead reckoning ✅
  - Research: CNN-based nav for Hera (Strathclyde) 🔶 not confirmed as flight code
- **Sources:** [ESA self-driving](https://www.esa.int/Space_Safety/Hera/Self-driving_spacecraft_set_for_planetary_defence_expedition) · [ESA early arrival](https://www.esa.int/Space_Safety/Hera/ESA_s_Hera_targets_early_arrival_at_Didymos_asteroids) · [Strathclyde CNN paper](https://strathprints.strath.ac.uk/91059/1/Convolutional-neural-network-based-autonomous-navigation-of-Hera-mission-around-Didymos.pdf)

### 7. Tianwen-2

- **Org / year:** CNSA; launched 28 May 2025, arrived Kamo'oalewa Jul 2026, touch-and-go sample Dec 2026 ✅
- **AI role:** Autonomous descent and attach, because the delay is too long for ground control ✅
- **Architecture:** Not published 🔶. Reports say autonomous landing from 30 m 🔶 (headline only)
- **Why it matters for NARIT:** CNSA partner; ask about their GNC autonomy approach.
- **Sources:** [Planetary Society](https://www.planetary.org/articles/tianwen-2-has-collected-asteroid-samples-from-kamooalewa) · [Herald](https://biz.heraldcorp.com/article/10960401)

## C. Multi-agent and swarm autonomy

### 8. Starling

- **Org / year:** NASA Ames, 4 CubeSats (Blue Canyon buses), launched Jul 2023 🟡, primary mission done May 2024 ✅
- **AI role:** Distributed Spacecraft Autonomy (DSA): first fully distributed onboard reasoning; swarm agrees on ionosphere observation plan without ground ✅
- **Architecture:**
  - MANET: mesh network relays commands to a satellite with a failed ground radio ✅
  - StarFOX: star trackers identify swarm members, estimate orbits ✅
  - ROMEO: onboard maneuver planning ✅
  - 1.5+ extension: torrent-style file sharing across swarm, autoNGC plans avoidance maneuvers ✅
- **Sources:** [NASA primary mission](https://www.nasa.gov/general/swarming-for-success-starling-completes-primary-mission/) · [NASA extension 2025](https://www.nasa.gov/blogs/smallsatellites/2025/09/23/nasa-satellite-swarms-expanded-mission-powers-smarter-operations/) · [SSC24 paper](https://ntrs.nasa.gov/api/citations/20240006994/downloads/SSC24_Starling_Swarm_Flight_Results.pdf)

### 9. CADRE

- **Org / year:** NASA JPL; 3 rovers + base station, target Reiner Gamma on IM-3 ✅. Flight outcome not checked 🔶
- **AI role:** Multi-robot exploration and multistatic ground-penetrating radar
- **Architecture:** ✅ all from arXiv 2502.14803
  - Leader election every 10 s (GHS spanning tree); leader = agent furthest from thermal/power limits; "designated survivor" backup
  - Shared state DB: SQLite + sync layer, availability over consistency (CAP)
  - Planning centralized on leader at 1 Hz (MEXEC, greedy insertion); execution decentralized
  - Built on F Prime; ModalAI VOXL hardware
  - FPGA outside autonomy shuts rovers down at :25/:55, restarts at :00 (thermal safe floor)
- **Sources:** [arXiv 2502.14803](https://arxiv.org/html/2502.14803v1) · [JPL AI CADRE](https://ai.jpl.nasa.gov/public/projects/cadre)

## D. Onboard AI for science return

### 10. Dynamic Targeting on CogniSAT-6

- **Org / year:** NASA JPL + Ubotica + Open Cosmos; CS-6 launched Mar 2024, first flight test mid-Jul 2025 ✅
- **AI role:** Look ahead ~500 km, detect clouds with onboard AI, skip cloudy targets ✅
- **Architecture:**
  - Pipeline: tilt 40–50° forward → acquire → preprocess (fewer bands, decimate) → AI on Intel Myriad X → plan → slew → image nadir ✅
  - Hard budget: whole loop < 90 s, no human ✅
  - Next: storm targeting, thermal anomalies, multi-satellite Federated Autonomous MEasurement ✅
- **Lesson:** Design the AI around a time budget, then trim the input until it fits.
- **Sources:** [NASA JPL Jul 2025](https://www.nasa.gov/technology/ai/how-nasa-is-testing-ai-to-make-earth-observing-satellites-smarter/) · [arXiv 2509.05304](https://arxiv.org/pdf/2509.05304)

### 11. HPE Spaceborne Computer-2 (ISS)

- **Org / year:** HPE + NASA + Microsoft; on ISS May 2021, 24 experiments by Apr 2022 ✅
- **AI role:** Edge compute in orbit: AI glove-damage analyzer; DNA data processing ✅
- **Architecture:** COTS server (HPE Edgeline EL4000 + ProLiant DL360) → AI on board → send only flagged images / compressed results → engineers review ✅
- **Result:** 1.8 GB DNA data → 92 KB, 2 s downlink instead of ~12 h ✅
- **Sources:** [HPE press Apr 2022](https://www.hpe.com/us/en/newsroom/press-release/2022/04/hewlett-packard-enterprise-drives-innovation-at-the-extreme-edge-on-the-international-space-station-with-24-completed-experiments.html)

## E. Autonomy platforms and frameworks

### 12. Gateway Vehicle Systems Manager (VSM)

- **Org / year:** NASA; paper Mar 2024 (IEEE Aerospace) ✅. Program status after 2025 budget debates not checked 🔶
- **AI role:** Station-level autonomy for long comm outages
- **Architecture:** ✅
  - VSM + Autonomous Spacecraft Management Architecture (ASMA)
  - Release 1: fault management + vehicle safety; final: planning and optimization for up to 21 days without ground
  - Strict hierarchical decision structure, distributed automation, Delay Tolerant Networking
- **Sources:** [NTRS 20230014588](https://ntrs.nasa.gov/citations/20230014588)

### 13. Flight software frameworks: F Prime and Space ROS

- **F Prime (NASA JPL, open source 2017):** components + ports + topology; commands, events, telemetry channels built in. Flew on Ingenuity (first flight 19 Apr 2021) and used by CADRE ✅
- **Space ROS (NASA + Open Robotics, 2022–):** ROS 2 hardened for flight: Cobra/IKOS static analysis, Doorstop/FRET requirements, MC/DC coverage, custom allocators, RTEMS build, planned cFS bridge ✅
- **cFS (NASA Goddard):** software bus + apps, common on NASA missions 🟡
- **Sources:** [F Prime intro](https://fprime.jpl.nasa.gov/v3.6.1/docs/user-manual/overview/full-intro) · [NASA on Ingenuity software](https://www.nasa.gov/missions/meet-the-open-source-software-powering-nasas-ingenuity-mars-helicopter/) · [Space ROS differences](https://space-ros.github.io/docs/rolling/Introduction/How-Space-ROS-Differs.html)

---

## How this maps to MATCH / NARIT work 🔶

- **Edge (payload FPGA):** pattern 5 + 10 → small event filter with a fixed time budget, rule-based fallback.
- **Middleware (ground ingest):** pattern 2 → never drop a stream silently; flag and keep raw Level 0.
- **Application (analysis):** pattern 9 → re-run calibration and PID models on Geant4 sims after every change; operator approves alerts.
- **Interview line:** "Good space AI is layered: a small, verifiable model on board with a rule-based safe floor, big models on the ground, and a simulator that matches the real target."

## Not verified

- CADRE flight outcome on IM-3 and Hera's actual Didymos arrival: not checked.
- Tianwen-2 GNC architecture: not public.
- Gateway program status in Dec 2026: not checked.
- SLIM obstacle detection: from a paper title only.
