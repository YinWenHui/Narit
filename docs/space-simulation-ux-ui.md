# 🚀 Space simulation UX/UI: launch, orbit, payload, 3D and digital twins (2021–2026)

Notes 19 Dec 2026 for the NARIT interview (21 Dec). Goal: tools and real examples that let people simulate a launch, an orbit, or a payload, plus what to reuse for a web-based MATCH payload simulation.

This page does not repeat the 3D library list (Three.js, Babylon.js, CesiumJS, OpenUSD, Omniverse, Isaac Sim, PhysX, Warp) or the 3 ready HTML scenes. Those are in the Notion page *3D Web Starter Kit: ภาพรวมระบบ, payload และยานแบบผ่าดูข้างใน + ไลบรารี 3D (NVIDIA/OpenUSD)*. Flight software frameworks (F Prime, Space ROS, cFS) are in [Space AI software architectures 2022–2026](space-ai-architectures-2022-2026.md). The data path is in the Notion page *System Diagram ใหญ่: Sensor → Controller → Bus → OBC → RF → Ground → Database → Backend → Frontend*.

**Legend:** ✅ checked in the linked source today · 🟡 general knowledge, not re-checked · 🔶 not verified or my inference

## 30-second summary

- **Public 3D mission viewers** (NASA Eyes, AROW, OpenSpace) show trajectories from SPICE/ephemeris data. Good model for a "mission timeline" UX.
- **Mission control UIs** (Open MCT, Yamcs, OpenC3 COSMOS) are open source, web-based, and plug into telemetry. Good model for payload housekeeping and science panels.
- **Physics engines for launch/orbit** (GMAT, Orekit, Basilisk, RocketPy) compute the trajectory; the web UI only replays it. Do the math offline, stream or load the result.
- **Digital twins** at scale use OpenUSD/Omniverse (Lockheed–NVIDIA NOAA twin) or Unreal (NASA DUST). For a 90-minute web demo, use Three.js or CesiumJS instead.
- No public tool found that simulates the full Chang'e 7 + MATCH sequence from launch. 🔶 That gap is the pitch.

## Which tool covers which phase

| Phase | Best examples | Web-ready? |
| --- | --- | --- |
| Launch and ascent | Flight Club, RocketPy, KeepTrack launch sim, Ansys STK | Flight Club ✅ web, KeepTrack ✅ web, others desktop/Python |
| Transfer and lunar orbit | GMAT, Orekit, AROW, NASA Eyes, OpenSpace | AROW + Eyes ✅ browser; GMAT/Orekit export data |
| Payload ops and telemetry | Open MCT, Yamcs, OpenC3 COSMOS, Basilisk + Vizard | Open MCT, Yamcs, COSMOS ✅ web |
| Lunar surface and lighting | Cesium Moon, NASA DUST, Space ROS demos | Cesium Moon ✅ web via CesiumJS |
| Whole-system digital twin | Omniverse/OpenUSD, Unreal, Unity | ❌ desktop/GPU; stream to web |

---

## A. Public 3D mission viewers

| Name | What it simulates | Tech | Open / free | Link |
| --- | --- | --- | --- | --- |
| **NASA's Eyes on the Solar System** (browser version, Sep 2022) | 126 spacecraft and planet paths 1949–2049, Perseverance landing, Artemis I trajectory, guided stories ✅ | Browser 3D, no install ✅. Engine not named on the page 🔶 | Free; Wikipedia lists the Eyes suite as public domain 🟡. Source code not published 🔶 | [JPL news](https://www.jpl.nasa.gov/news/explore-the-solar-system-with-nasas-new-and-improved-3d-eyes/) · [eyes.nasa.gov](https://science.nasa.gov/eyes/) |
| **NASA's Eyes family** (Eyes on the Earth, DSN Now, Experience Curiosity) | Earth satellites, live Deep Space Network links, Curiosity rover drive game ✅ | Eyes on the Earth started on Unity web player; Experience Curiosity = WebGL via Blend4Web ✅ | Free ✅ | [Wikipedia](https://en.wikipedia.org/wiki/NASA%27s_Eyes) |
| **AROW – Artemis Real-time Orbit Website** (Artemis II, 2026) | Live Orion position vs Earth and Moon, distance, mission clock, projected path, from about 1 min after liftoff to reentry; AR tracker in mobile app after upper-stage separation (~3 h) ✅ | Real-time Orion sensor data via JSC Mission Control ✅. Engine not named 🔶 (press says Unity 🔶) | Free; Artemis II ephemeris ZIP downloadable ✅ | [NASA AROW](https://www.nasa.gov/missions/artemis/artemis-ii/track-nasas-artemis-ii-mission-in-real-time/) |
| **OpenSpace** (AMNH, Univ. Utah, Linköping, NASA-funded) | Artemis, JWST, Apollo 11, Voyager, InSight, Perseverance, New Horizons, Rosetta ✅ | Desktop/dome app (C++/OpenGL 🟡), positions from NASA/ESA SPICE kernels ✅ | MIT license ✅ | [Mission visualizations](https://www.openspaceproject.com/features/mission-visualizations.html) · [GitHub](https://github.com/OpenSpace/OpenSpace) |
| [**KeepTrack.space**](http://KeepTrack.space) | Full satellite catalog, orbits, ground tracks, sensor coverage and passes, **launch and breakup simulations**, Walker constellations ✅ | TypeScript + WebGL 2, Web Workers, OOTK orbit lib ✅ | AGPL-3.0 ✅ | [GitHub](https://github.com/thkruz/keeptrack.space) · [Ops centers](https://keeptrack.space/projects/operations-centers) |
| **Cesium Moon** (Aug 2024, renamed Sep 2025) | Lunar terrain + imagery as 3D Tiles from LRO data ✅ | CesiumJS, Cesium for Unreal, Cesium for Unity ✅ | Needs a Cesium ion account ✅ (free tier 🟡) | [Cesium blog](https://cesium.com/blog/2024/08/06/introducing-cesium-moon-terrain/) |

## B. Launch, trajectory and spacecraft simulation engines

| Name | What it simulates | Tech | Open / free | Link |
| --- | --- | --- | --- | --- |
| **Flight Club** | Launch vehicle ascent, staging, booster landing trajectories in the browser ✅ (2016 article) | CesiumJS globe + server-side trajectory sim ✅ | Free web 🟡. Still active in 2026 🔶 | [Cesium blog](https://cesium.com/blog/2016/06/09/flight-club) |
| **RocketPy** | 6-DOF rocket flight: motor, aerodynamics, parachutes, Monte Carlo dispersion 🟡 | Python ✅ | Open source (MIT 🟡) | [PyPI](https://pypi.org/project/rocketpy) |
| **GMAT** (NASA Goddard) | Mission design and orbit determination: launch-to-orbit targeting, transfers, lunar orbit 🟡 | C++ desktop + scripting ✅ | Open source (Apache 2.0 🟡). R2025a released May 2025 ✅; R2026 listed on NASA software catalog ✅ | [R2025a](https://gmat.atlassian.net/wiki/spaces/GW/blog/2025/05/16/2962227204/Announcing+GMAT+R2025a+Release) · [R2026](https://software.nasa.gov/software/GSC-19640-1) |
| **Orekit** (CS Group) | Orbit propagation, events, attitude, ground station visibility 🟡 | Java library (Python wrapper 🟡) | Apache 2.0 🟡. v13.0 Apr 2025, v13.1 Aug 2025 ✅ | [Orekit 13.1](https://orekit.org/news/2025/08/01/orekit-13.1-released.html) |
| **Basilisk + Vizard** (CU Boulder AVS Lab) | Spacecraft dynamics, GNC, sensors, actuators; Vizard shows states in 3D with HUD and device panels ✅ | Basilisk = C/C++ + Python 🟡; Vizard = Unity ✅ | Basilisk open source (ISC 🟡); Vizard freeware, v2.2.0 Aug 2024 ✅ | [Vizard](https://hanspeterschaub.info/basilisk/Vizard/Vizard.html) · [Basilisk](https://hanspeterschaub.info/basilisk/) |
| **Ansys STK / Digital Mission Engineering** | Launch, orbit, comms, sensors, mission-level what-if ✅ | Desktop; uses Cesium 3D Tiles for terrain ✅ | Commercial; free STK edition exists 🟡 | [Ansys + Cesium](https://cesium.com/blog/2023/11/14/ansys-enhances-mission-modeling-with-cesium/) · [STK](https://ansys.com/products/missions/ansys-stk) |

## C. Mission control and ground UIs

| Name | What it does | Tech | Open / free | Link |
| --- | --- | --- | --- | --- |
| **Open MCT** (NASA Ames) | Web mission control: telemetry plots, tables, layouts, timelines; used for spacecraft data and rover ops ✅ | JavaScript, npm/webpack, plugin API (most core is plugins) ✅ | Apache 2.0 ✅ | [GitHub](https://github.com/nasa/openmct) |
| **Yamcs** (Space Applications Services) | Mission control server: TM/TC, archive, alarms, built-in web UI ✅ | Java (JDK 17+), CCSDS/ECSS, XTCE module ✅ | AGPL-3.0, commercial license available ✅ | [GitHub](https://github.com/yamcs/Yamcs) |
| **OpenC3 COSMOS** | Command and telemetry server, limits monitor, script runner, telemetry grapher, data extractor, all in browser ✅ | Ruby + Python, Redis, containers (Compose) ✅ | "OpenC3 Builder's License" (check terms) ✅ | [GitHub](https://github.com/OpenC3/cosmos) |
| **SpaceX Dragon displays** | Crew flight displays ✅ | Chromium as UI renderer + JavaScript, web components, custom reactive framework; flight software stays outside ✅ (Jun 2020) | Proprietary | [InfoQ](https://www.infoq.com/news/2020/06/javascript-spacex-dragon/) |

## D. Digital twins and 3D engines (real projects)

| Name | What it simulates | Tech | Open / free | Link |
| --- | --- | --- | --- | --- |
| **NOAA Earth Observations Digital Twin** (Lockheed Martin + NVIDIA, announced Nov 2022, final report Jan 2025) | Global environment from satellite + ground data, anomaly detection ✅ | OpenRosetta3D (AI fusion) → Omniverse Nucleus / USD → Agatha 3D viewer ✅ | Government project, not open 🟡 | [NVIDIA](https://nvidianews.nvidia.com/news/lockheed-martin-nvidia-digital-twin-for-noaa) · [Final report PDF](https://nesdis.noaa.gov/s3/2025-01/LM-NVIDIA-EODT-FinalReport-dmg-final-20250110.pdf) |
| **NASA DUST** (Digital Lunar Exploration Sites Unreal Simulation Tool, JSC) | Lunar south pole terrain and lighting for landing and traverse studies (HLS, EHP) ✅ | Unreal Engine (by name 🟡), LRO DEMs + SPICE ✅ | General Public Release on request ✅; not open source 🔶 | [NASA software](https://software.nasa.gov/software/MSC-27522-1) · [Unreal Fest 2023 slides](https://ntrs.nasa.gov/api/citations/20230013520/downloads/UnrealFest2023%20presentation.pdf) |
| **Space ROS demos** | Canadarm manipulator (MoveIt2) and Curiosity rover in simulation ✅ | ROS 2 + Docker ✅, Gazebo 🟡 | Open source 🟡 | [Demos](https://space-ros.github.io/docs/rolling/Demos.html) |
| **Omniverse / Isaac Sim / OpenUSD** | Physics, sensors, robots | See the *3D Web Starter Kit* Notion page | See starter kit | — |

---

## Reusable for a web-based MATCH payload simulation

Idea: one web page that plays the Chang'e 7 timeline and shows what MATCH sees and sends at each step. Chang'e 7 is NET 2027 (checked earlier) and payload layout is illustrative only. 🔶

### Map to Edge / Middleware / Application

| Layer | What to reuse | How |
| --- | --- | --- |
| Edge (simulated payload) | Payload scene B from the starter kit | Particle hits in DSSD/BGO, event counter, simple FPGA trigger rule; generate fake events with a Geant4-like rate table 🔶 |
| Middleware (packets) | Yamcs XTCE idea or a small JSON packet schema | Wrap each event and housekeeping sample as a CCSDS-style packet with APID, time, counters; send over WebSocket |
| Application (UI) | Open MCT plugin pattern + AROW/Eyes timeline UX + CesiumJS/Cesium Moon | Left: 3D mission (launch → TLI → lunar orbit). Right: Open MCT-style plots (count rate, temperature, HV). Bottom: mission clock with phase markers |

### Launch-to-science timeline for the demo

1. Launch and ascent: show vehicle path; payload OFF, only temperature telemetry. Use a precomputed trajectory (RocketPy or GMAT) as JSON, like Flight Club and KeepTrack do.
2. Trans-lunar transfer: radiation belt pass → count rate spike in MATCH plot. Use GMAT/Orekit ephemeris exported to CZML for CesiumJS.
3. Lunar orbit and commissioning: HV ramp, calibration, first ΔE–E plot.
4. Science ops: normal rate, button for a solar particle event (already in starter-kit prompt).
5. Ground: packets land in an Open MCT-style dashboard; anomaly flag and operator acknowledgement (links to pattern 10 in the [architectures page](space-ai-architectures-2022-2026.md)).

### Concrete reusable pieces

- **Trajectory data pattern:** compute offline (GMAT/Orekit/RocketPy), ship as ephemeris file, replay in browser. AROW publishes ephemeris ZIPs the same way ✅.
- **Telemetry UI:** Open MCT (Apache 2.0) can be forked; write one plugin that reads the WebSocket stream. Safer license than AGPL for internal reuse 🟡.
- **Lunar context:** Cesium Moon tiles in CesiumJS; needs ion account ✅.
- **3D payload:** keep Three.js files from the starter kit; no new engine needed.
- **Digital twin story for interview:** "Physics in GMAT/Orekit and Geant4, model in OpenUSD, ops view on the web with Open MCT + Three.js/Cesium, fed by the same packet schema as the real ground segment."

### Interview line

"I would not build a new engine. I would reuse open tools: GMAT or Orekit for the trajectory, Open MCT for telemetry, CesiumJS or Three.js for 3D, and one shared packet schema so the simulator and the real MATCH ground software speak the same language."

## Not verified

- Rendering engine of AROW and of browser NASA Eyes (press mentions of Unity not confirmed on NASA pages).
- Flight Club still running in 2026; RocketPy, GMAT, Orekit, Basilisk licenses from memory.
- Northrop Grumman + NVIDIA space AI/digital twin (June 2025): article could not be opened, so not listed.
- No Chinese (CNSA/BACC) public 3D mission UI found in this search.
- NASA DUST open-source status and exact engine version.
