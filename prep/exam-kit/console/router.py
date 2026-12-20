"""NARIT exam question router (pure standard library, Python 3.8+).
Usage:  python router.py "paste the question here"      -> best route + runner-up
        python router.py                                 -> interactive (blank line = quit)
        python router.py --json                          -> dump rules (used to build cheatsheet.html)
Each route: sheet in EXAM-PACK.md / wiki page, fastest tool, first command to run, prompt add-on.
Keyword weights: 3 = decisive, 2 = strong, 1 = weak hint. Thai keywords included."""
import json, re, sys

ROUTES = [
 dict(id="S1", name="Anomaly detection / FDIR", sheet="S1", wiki="exam-s1-anomaly-fdir",
      tool="tmkit: detect_all, drift_flags, cusum, ewma_flags, metrics; context_residual_flags (rate vs context), geo_baseline_flags (lat/lon map, SAA-like), n_of_m + n_of_m_fa_prob (persistence), poisson_cusum (rate loss), peer_ratio_flags (one channel drifts vs peers), layer_consistency (SEP vs noisy layer), kalman1d, xcorr_lag; ai_edge_kit.pot_threshold (≤1 FA/month), mahalanobis_shrunk (few samples); calc_kit.false_alarm_threshold; design_kit.group_alarms (alarm storm); blueprint B5",
      cmd="import tmkit as tk; tk.detect_all(df['temp'], lo=-10, hi=30)",
      addon="P-DESIGN if design; else P-PLOT", lite="lite.flags_all(values, lo, hi, detrend=31); lite.n_of_m_fa_prob(p, n, m); lite.false_alarm_threshold(per_day, ch)",
      kw={"anomal":3,"fdir":3,"fault":2,"outlier":3,"alarm":2,"health monitor":3,"failure detect":3,
          "isolation forest":2,"cusum":3,"ewma":3,"drift":2,"stuck":2,"spike":2,"jump":2,"jumps":2,"sudden":1,"glitch":2,"rate drops":3,"mode change":3,"by mode":3,"limit set":3,"warming":2,"invisible":2,"swing":2,"saa":3,"south atlantic":3,"mahalanobis":3,"covariance":2,"false alarm":3,"false-alarm":3,"n-of-m":3,"kalman":3,"leakage current":2,"nominal":1,"alarm storm":3,"operator":1,"z-score":2,"mad":1,
          "ความผิดปกติ":3,"ผิดปกติ":2,"แจ้งเตือน":2,"เตือน":1,"ตรวจจับ":2,"ข้อผิดพลาด":2,"ความล้มเหลว":2}),
 dict(id="S2", name="Plot + analyse given values", sheet="S2", wiki="exam-s2-telemetry-plot",
      tool="telemetry_viewer.html (offline) or tmkit.plot_ts",
      cmd="df = tk.parse_values(open('q.txt').read()); tk.plot_ts(df, limits={'temp':(-10,30)})",
      addon="P-PLOT", lite="lite.svg_plot(values, 'plot.svg', lo, hi)",
      kw={"plot":3,"graph":2,"chart":2,"visuali":2,"trend":2,"values":1,"samples":1,"time series":2,
          "following data":2,"given data":2,"table below":2,"กราฟ":3,"พล็อต":3,"แนวโน้ม":2,"ข้อมูลต่อไปนี้":2,"ตาราง":1}),
 dict(id="S3", name="Ground system / pipeline design", sheet="S3", wiki="exam-s3-pipeline",
      tool="design_kit: mermaid_eam, fmea (RPN), store_forward (buffer/drain/latency), group_alarms, merge_best (multi-station copies), event_budget, backlog_drain; blueprint B1 (bp1_architecture/arch.py); S3 Mermaid",
      cmd="import design_kit as dk; print(dk.store_forward(gen_bps, 2, 90, 2e6).report())", addon="P-DESIGN", lite="lite.store_forward(gen_bps, passes, pass_min, dl_bps); lite.fmea(rows)",
      kw={"design":2,"architecture":3,"pipeline":3,"ground system":3,"ground segment":5,"stations":1,"security":3,"zones":2,"firewall":3,"sftp":3,"manifest":2,"partner":1,"availability":3,"adr":3,"bad rows":3,"valid rows":3,"rejected":2,"timeline":3,"data flow":3,
          "warehouse":2,"monitoring system":3,"failure-mode":3,"failure mode":3,"fmea":3,"rpn":3,"diagram":2,"middleware":3,"level 0":2,"l0":1,"data level":2,"microservice":2,"scalab":2,"ingest":2,
          "ออกแบบ":2,"สถาปัตยกรรม":3,"ระบบภาคพื้นดิน":3,"ไปป์ไลน์":3,"การไหลของข้อมูล":3}),
 dict(id="PKT", name="Packet / bits / CRC / APID", sheet="S3 (One-call decoder)", wiki="exam-s3-pipeline",
      tool="pipeline_kit: decode_hex (useq/dup/late), parse_header, crc16_ccitt, frame_sync (ASM 1ACFFC1D + flywheel), dedupe_order, reassemble; cuc_decode/cuc_encode, time_correlate (OBT→UTC lower envelope), obt_epochs (reboot), BitWriter/BitReader + pack_events/unpack_events (zero-suppressed), DecoderRegistry (firmware versions); stream_kit.TcVerifier; sql_kit.gap_report",
      cmd="import pipeline_kit as pk; pk.decode_hex('0101c0...')", addon="P-CODE", lite="lite.decode_hex(hexstr)",
      kw={"packet":3,"ccsds":3,"apid":3,"crc":3,"hex":2,"header":2,"bit":1,"byte":1,"checksum":3,
          "sequence count":3,"compress":3,"losslessly":3,"zlib":3,"codec":3,"rice":3,"flux mode":2,"integer operations":2,"obt":3,"cuc":3,"onboard time":3,"ert":2,"time correlat":3,"utc":2,"reboot":2,"oscillator":2,"clock drift":2,"frame":1,"frame sync":3,"sync marker":3,"asm":3,"1acffc1d":3,"attached sync":3,"แพ็กเก็ต":3,"ไบต์":1}),
 dict(id="S4", name="Detector signal / calibration / spectrum / counting stats", sheet="S4", wiki="exam-s4-detector-signal",
      tool="pulse→see PULSE route; pulse_kit: calib_fit (lin vs quad, AIC, cov), energy_unc, fit_moyal (GCR MIP in-flight scale), temp_gain_correct; tmkit: fit_track, best_track (direction from layers); calc_kit.dead_time/simulate_dead_time/accidental_rate; tmkit: fit_all_peaks, fit_peak, linear_calibration, resolution_from_sigma, poisson_significance, coincidence",
      cmd="tk.fit_peak(centers, counts, model='gauss'); tk.linear_calibration([2055,2186],[5.157,5.486])",
      addon="P-CALC", lite="lite.linear_calibration(adc, E); lite.gauss_moments(x, w); lite.poisson_sf(n, mu)",
      kw={"calibrat":3,"spectrum":3,"peak":2,"fwhm":3,"resolution":2,"pedestal":3,"am-241":3,"pu-239":3,
          "adc":1,"dssd":2,"bgo":2,"gain":2,"offset":1,"coincidence":3,"dead time":3,"continuum":3,"net area":3,"energy scale":3,"track":2,"direction":1,"threshold":1,
          "poisson":3,"significan":2,"counts":2,"background":1,"hyper-emg":3,"emg":2,"energy resolution":3,
          "สอบเทียบ":3,"สเปกตรัม":3,"ยอด":1,"ความละเอียดพลังงาน":3,"พีค":2}),
 dict(id="S5", name="Particle / space-weather physics, ALIGN", sheet="S5", wiki="exam-s5-physics",
      tool="calc_kit: rigidity, bethe_si (dE in Si/BGO layer), geometric_factor, fluence_dose", cmd="import calc_kit as ck; ck.rigidity(100, 'p'); ck.bethe_si(50, 'p', 300)", addon="P-SHORT or P-TH", lite="lite.rigidity(T_MeV, 'p'); lite.geometric_factor(r1, r2, l); lite.bethe_si(T, 'p', um)",
      kw={"sep":3,"solar energetic":3,"gcr":3,"cosmic ray":3,"albedo":3,"neutron":3,"align":2,"radiation":2,
          "particle":2,"proton":2,"electron":1,"space weather":3,"shield":2,"scintillat":3,"clyc":3,"ej-254":3,
          "particle identification":2,"pitch angle":3,"magnetic field":2,"interplanetary":2,"face the moon":3,"face away":3,"symmetric":2,"rigidity":3,"stopping power":3,"bethe":3,"geometric factor":3,"fluence":3,"dose":2,"pid":1,"รังสี":3,"อนุภาค":2,"นิวตรอน":3,"รังสีคอสมิก":3,"สภาพอวกาศ":3}),
 dict(id="S6", name="SQL / NoSQL", sheet="S6", wiki="exam-s6-sql-nosql",
      tool="query bank (tested SQLite); sql_kit: explain, timed, calib_at (bitemporal calib), retention, gap_report, ROLLUP_DDL/HOURLY (exact rollups: sum+count), LATEST_UPSERT (out-of-order safe), bucket_docs (document DB), COMPLETENESS_SQL/RELEASE_GATE_SQL/LINEAGE_SQL; pipeline_kit.ingest",
      cmd="import sqlite3; con=sqlite3.connect(':memory:')", addon="P-CODE", lite="sqlite3 (stdlib)",
      kw={"sql":6,"query":3,"database":3,"nosql":3,"mongodb":3,"table":1,"index":1,
          "group by":3,"join":3,"status rows":3,"periods when":3,"intervals":3,"hottest":2,"per layer per day":3,"count/sum":3,"per layer":2,"sqlite":3,"percentile":2,"rebuild":6,"file layout":3,"parquet":3,"partition":2,"completeness":3,"release":2,"l2":2,"lineage":3,"published products":3,"products":2,"grafana":3,"rollup":3,"average of":2,"hourly":2,"latest":2,"document db":3,"document":2,"size limit":2,"schema":3,"retroactive":3,"bitemporal":3,"versioned":2,"storage":2,"retention":3,"slow query":3,"explain":1,"select":2,"timescale":2,"influx":2,"ฐานข้อมูล":3,"คิวรี":3,"ตาราง":1}),
 dict(id="S7", name="C#", sheet="S7", wiki="exam-s7-csharp",
      tool="csharp/TmKit.cs (dotnet run)", cmd="cd csharp && dotnet run", addon="P-CODE", lite="—",
      kw={"c#":9,"csharp":9,".net":9,"dotnet":9,"linq":3,"wpf":2,"unity":1}),
 dict(id="S8", name="Calculation (light time, data volume, link, ADC)", sheet="S8", wiki="exam-s8-calc",
      tool="calc_kit: link_budget, fspl_db, dead_time, counting_time, geometric_factor, bethe_si, rigidity, data_volume, downlink_time, false_alarm_threshold; design_kit.store_forward; lite.py", cmd="import calc_kit as ck; ck.link_budget(10, 20, 8.45e9, 4e5, dish_m=13)",
      addon="P-CALC", lite="lite.light_time(km); lite.download_time(bytes, bps); lite.adc_lsb(V, bits); lite.link_budget(P_W, Gt, f_Hz, d_km, dish_m=..); lite.store_forward(...); lite.retention(...)",
      kw={"calculate":2,"how long":2,"how much":1,"data volume":3,"download":2,"bit rate":2,"mbit":2,"kbit":2,"gb":1,
          "light time":3,"p50":3,"p95":2,"data rate":3,"size":2,"storage":2,"passes":2,"backlog":3,"onboard memory":3,"outage":2,"latency":2,"doppler":3,"propellant":3,"dish":2,"delay":2,"link budget":3,"snr":2,"eb/n0":3,"free space":2,"lsb":3,"quantis":2,"quantiz":2,
          "คำนวณ":2,"ปริมาณข้อมูล":3,"เวลาหน่วง":3,"ใช้เวลา":1}),
 dict(id="S9", name="ML / AI modelling / metrics", sheet="S9 (+qbank)", wiki="exam-s9-ml-modeling",
      tool="ml_kit: demo_regression, demo_classifier, demo_autoencoder; tmkit.metrics; ai_edge_kit: psi, drift_monitor (stale model/retrain trigger)",
      cmd="import ml_kit as mk; mk.demo_regression()", addon="P-DESIGN or P-CODE", lite="lite.prf(tp, fp, fn)",
      kw={"machine learning":3,"model":1,"lstm":3,"transformer":3,"neural":3,"regression":2,"classif":2,"overfit":3,"retrain":3,"no labels":3,"concept drift":3,"psi":3,
          "precision":2,"recall":2,"f1":3,"roc":3,"auc":3,"cross-valid":3,"training":2,"autoencoder":3,
          "deep learning":3,"feature":1,"hyperparameter":3,"แบบจำลอง":2,"โมเดล":2,"การเรียนรู้ของเครื่อง":3,"ปัญญาประดิษฐ์":2,"เอไอ":1}),
 dict(id="S10", name="MATCH paper details (modes, SW layers, ASIC)", sheet="S10 (MUST KNOW)", wiki="exam-s10-match-ground-sw-paper",
      tool="— (knowledge; quote paper)", cmd="(no code)", addon="P-SHORT", lite="—",
      kw={"match":1,"operating mode":3,"vata":3,"asic":2,"software layer":3,"ground software":4,
          "hil":2,"hardware-in-the-loop":3,"panyalert":3,"four-layer":2,"โหมด":2,"ซอฟต์แวร์ภาคพื้นดิน":3}),
 dict(id="S11", name="Telescope / astro data", sheet="S11", wiki="exam-s11-astro-data",
      tool="astro_kit: read_fits, detect_stars, aperture_photometry_simple, period_search, bls_period",
      cmd="import astro_kit as ak; ak.period_search(t, f)", addon="P-CODE", lite="lite.dominant_period(values, dt)",
      kw={"telescope":3,"fits":3,"star":2,"photometr":3,"light curve":3,"magnitude":2,"exoplanet":3,"transit":2,
          "variable star":3,"ccd":2,"lomb":3,"periodogram":3,"กล้องโทรทรรศน์":3,"ดาว":2,"ดาวแปรแสง":3,"ความสว่าง":2,"โชติมาตร":3}),
 dict(id="S12", name="Attitude / orbit / GNC / 3D", sheet="S12", wiki="exam-s12-spacecraft-gnc-3d",
      tool="gnc_kit: propagate_lunar (J2 + Earth 3rd body), periapsis_alt_series, slew_time_bang_bang, wheel_saturation_time, doppler_profile, q_angle_between, q_to_euler_zyx, q_from_dcm, triad (zenith + Sun pointing), eclipse_max_minutes (lunar β*), period, hohmann, propagate, eclipse; attitude_viewer.html",
      cmd="import gnc_kit as gk; gk.q_angle_between(qc, qm); gk.period(gk.R_M+100, gk.MU_M)/60",
      addon="P-CALC", lite="lite.q_angle_deg(q1,q2); lite.orbit_period_s(a_km, mu); lite.hohmann(r1, r2, mu)",
      kw={"quaternion":3,"solar panel":3,"β":2,"wheel":3,"slew":3,"torque":3,"desaturat":3,"periapsis":3,"third body":3,"attitude":3,"euler":3,"pointing":2,"orbit":2,"hohmann":3,"j2":3,"sun-synchronous":3,
          "eclipse":3,"ground track":3,"kepler":3,"delta-v":3,"semi-major":3,"inclination":2,"three.js":2,
          "วงโคจร":3,"ท่าทาง":2,"การหมุน":2,"คาบการโคจร":3,"สุริยุปราคา":1}),
 dict(id="FACT", name="NARIT / MATCH / CE-7 / CE-8 facts", sheet="entities ce7-match, ce8-align, chang-e-7, narit", wiki="entities/ce7-match",
      tool="— (knowledge, ‹V› facts only)", cmd="(no code)", addon="P-SHORT", lite="—",
      kw={"narit":2,"chang'e":3,"chang’e":3,"chang-e":3,"change-7":3,"ce-7":3,"ce-8":3,"cnsa":3,"launch":2,"when":1,
          "who":1,"lunar south pole":2,"tsc-1":3,"ilrs":3,"สดร":3,"ฉางเอ๋อ":3,"สถาบันวิจัยดาราศาสตร์":3,"เปิดตัว":1,"ปล่อย":1}),
 dict(id="WEB", name="Web dashboard / 3D page", sheet="S2 live dashboard + S12 3D", wiki="exam-s2-telemetry-plot",
      tool="tm_decoder.html (offline CCSDS decode in worker, IndexedDB, brushing); live_dashboard.html + sse_server.py; ops_console.html (hit map, ring buffer, alarm FSM, 60 fps); three_orbit.html; attitude_viewer.html; blueprints/bp4_frontend",
      cmd="python sse_server.py hk.csv  (then open live_dashboard.html)", addon="P-CODE", lite="—",
      kw={"dashboard":3,"web":2,"html":3,"javascript":3,"websocket":3,"real-time display":3,"real time":1,"3d":2,
          "browser":2,"tick":3,"axis":2,"zoom":2,"pan":2,"cache":2,"colour":2,"color":2,"colour-blind":4,"filter":1,"older query":4,"race":2,"brush":3,"brushing":3,"select a time range":4,"bangkok time":2,"reload":2,"hit map":3,"hover":2,"freeze":3,"memory growth":3,"ring buffer":3,"data stops":3,"stale":2,"sse":3,"fps":3,"alarm states":3,"alarm fatigue":2,"react":2,"ui":1,"ux":1,"แดชบอร์ด":3,"หน้าเว็บ":3,"เว็บ":2}),
 dict(id="ESSAY", name="Essay / motivation / plan", sheet="workflow essay seed + mock-3 Q1/Q2", wiki="exam-day-workflow",
      tool="essay seed (keep to CV wording)", cmd="(no code)", addon="P-TH if Thai", lite="—",
      kw={"essay":3,"why do you":3,"your contribution":3,"motivation":3,"yourself":2,"6-month":3,"six month":3,
          "plan":1,"vision":2,"explain to student":2,"outreach":2,"เรียงความ":3,"ทำไม":1,"แผนงาน":2,"ตัวคุณ":3,"บทบาท":1,"อธิบายให้นักเรียน":3}),
 dict(id="AIROLE", name="Onboard vs ground AI / model choice", sheet="ai-roles-in-match + S9", wiki="ai-roles-in-match",
      tool="ai_edge_kit: mlp_budget, quantize_int8, int8_forward, tree_to_rules (FPGA integer PID), budget_triage (downlink 10 %), pot_threshold (EVT), mahalanobis_shrunk; trade-off table", cmd="import ai_edge_kit as ae; ae.mlp_budget([12,8,3,8,12], 50e6, 0.5)", addon="P-DESIGN", lite="lite.mlp_budget(layers, clock_hz, mac_per_cycle)",
      kw={"onboard":3,"on-board":3,"process onboard":3,"send raw":3,"mcu":3,"int8":3,"quantiz":2,"mac/cycle":3,"edge ai":3,"fpga":2,"radiation-hard":2,"trade-off":2,"tradeoff":2,
          "which model":2,"bandwidth":1,"บนยาน":3,"ภาคพื้นดิน":1}),
 dict(id="STREAM", name="Streaming ingest / late data / downlink scheduling", sheet="blueprints/bp3_backend + drills R3/R6", wiki="exam-s3-pipeline",
      tool="stream_kit: WatermarkWindows (late/out-of-order), TxConsumer (crash-safe, idempotent), keyset_page, minmax_decimate, TokenBucket, downlink_plan (priority heap), MicroBatcher (SEP burst), ResumableEventLog (SSE Last-Event-ID), publish_version (atomic calib switch/rollback); blueprint B3 (FastAPI)",
      cmd="import stream_kit as sk; W=sk.WatermarkWindows(60, 10); W.add(t, v); W.flush()", addon="P-CODE or P-DESIGN", lite="lite.minmax_decimate(t, y, n)",
      kw={"late":2,"out-of-order":3,"out of order":3,"watermark":3,"exactly-once":3,"exactly once":3,"idempotent":3,"replay":2,
          "crash":2,"consumer":3,"retry":3,"retries":3,"post":2,"acks":2,"poller":3,"backoff":3,"outbox":3,"notify":2,"message bus":3,"acknowledges":3,"stale screen":3,"concurrent":2,"overlapping requests":3,"priorities":2,"break":2,"what to send":3,"telecommand":3,"acceptance":2,"workers":2,"commits each":3,"commit":2,"writer":2,"batch":2,"api":2,"rollback":3,"atomic":2,"message log":3,"no loss":2,"duplicates":2,"scheduler":3,"deadline":2,"queue":2,"ingest service":3,"get /":3,"endpoint":2,"kafka":1,"mqtt":1,"stream":2,"streaming":3,"paginat":3,"million points":3,"downsampl":3,"decimat":3,"rate limit":3,
          "token bucket":3,"backpressure":3,"downlink schedul":3,"priority queue":3,"which packets to send":3,"packets to send":3,"per pass":2,"downlinked":2,"priorit":2,"ข้อมูลมาช้า":3,"สตรีม":3}),
 dict(id="PULSE", name="Pulse processing / shaping / pile-up / dead time", sheet="S4 + drills R8/R6", wiki="exam-s4-detector-signal",
      tool="pulse_kit: trapezoid (pole-zero), energy_from_trap, fast_trigger, pileup_flags, flattop_flags, fit_doublet; calc_kit.simulate_dead_time / dead_time",
      cmd="import pulse_kit as pk; tr=pk.trapezoid(x, k=20, m=10, tau=500.)", addon="P-CODE", lite="lite.trapezoid(x, k, m, tau); lite.dead_time(m, tau)",
      kw={"pulse":2,"trapezoid":3,"trapezoidal":3,"shaping":3,"shaper":3,"pole-zero":3,"pole zero":3,"pile-up":3,"pileup":3,
          "pile up":3,"dead time":3,"dead-time":3,"paralyzable":3,"non-paralyzable":3,"flat top":3,"flat-top":3,"waveform":2,
          "rise time":2,"doublet":2,"พัลส์":3,"เวลาตาย":3}),
]
FALLBACK = dict(id="ANY", name="General (no match)", sheet="search EXAM-PACK.md (Ctrl+F key noun)", wiki="index",
                tool="Claude with master prompt", cmd="(none)", addon="P-SHORT", lite="—")

def _norm(q): return " " + re.sub(r"\s+", " ", q.lower().replace("’", "'")) + " "

def score(q):
    t = _norm(q); out = []
    for r in ROUTES:
        s = 0; hits = []
        for k, w in r["kw"].items():
            # short ASCII keys need word boundary, Thai/long keys substring
            if k.isascii() and len(k) <= 4:
                ok = re.search(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])", t)
            else: ok = k in t
            if ok: s += w; hits.append(k)
        out.append((s, r, hits))
    out.sort(key=lambda x: -x[0]); return out

def route(q):
    ranked = score(q)
    best = ranked[0] if ranked[0][0] > 0 else (0, FALLBACK, [])
    second = ranked[1] if ranked[1][0] > 0 and ranked[1][0] >= best[0] * 0.5 else None
    lang = "TH" if re.search(r"[\u0E00-\u0E7F]", q) else "EN"
    return dict(best=best[1], score=best[0], hits=best[2], second=second[1] if second else None, lang=lang)

def show(q):
    r = route(q); b = r["best"]
    print(f"→ {b['id']}  {b['name']}   [score {r['score']}; lang {r['lang']}; hits {', '.join(r['hits'])}]")
    print(f"  sheet: {b['sheet']}   wiki: {b['wiki']}")
    print(f"  tool : {b['tool']}\n  run  : {b['cmd']}\n  lite : {b['lite']}   (no-numpy fallback)")
    print(f"  add  : {b['addon']}" + ("  + P-TH" if r['lang'] == 'TH' else ""))
    if r["second"]: print(f"  also : {r['second']['id']} {r['second']['name']} ({r['second']['sheet']})")

if __name__ == "__main__":
    if "--json" in sys.argv: print(json.dumps(ROUTES, ensure_ascii=False)); sys.exit()
    if len(sys.argv) > 1: show(" ".join(sys.argv[1:])); sys.exit()
    while True:
        try: q = input("question> ")
        except EOFError: break
        if not q.strip(): break
        show(q)
