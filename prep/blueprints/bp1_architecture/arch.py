"""B1 Architecture blueprint generator: question -> filled Edge/Middleware/Application answer (Markdown + Mermaid).
  python arch.py --list                                    show profiles
  python arch.py payload                                   MATCH-like payload -> ground -> science (default numbers)
  python arch.py payload --rate 2000 --event-bytes 16 --downlink-kbps 100 --pass-h 6 --title "ALIGN neutron detector"
  python arch.py observatory | ml | iot                    other profiles
  python arch.py payload --out answer.md                   write to file
Numbers you do not pass are ASSUMPTIONS and are printed as such. Sizing is computed, not guessed.
"""
import argparse, textwrap, sys

PROFILES = {
 "payload": dict(
   title="Lunar particle-detector payload: onboard → ground → science and alerts (MATCH-like)",
   actors="scientists (Mahidol/NARIT), operators, space-weather users, partner agency (data via CNSA ground segment ‹U›)",
   edge=["DSSD + BGO sensors → ASIC/ADC", "FPGA: trigger, coincidence, pedestal subtraction, zero suppression",
         "payload processor: event building, HK sampling, limit + stuck checks, histogram mode if over budget",
         "CCSDS packetiser (APID HK / SCI), onboard buffer, time tags"],
   mw=["ground station → frames → CCSDS packets (CRC, sequence gaps, duplicates)", "immutable L0 archive (object storage, checksums)",
       "decom + calibration (versioned) → L1 to time-series DB (B2 schema)", "message bus for near-real-time (e.g. Kafka/MQTT, ASSUMED)"],
   app=["HK monitoring dashboard + alerts (B3/B4)", "AI anomaly detection + FDIR log (B5)",
        "L2 science: particle ID, flux, spectra; space-weather alerts", "data distribution: API, Parquet/FITS/CDF exports, DOIs"],
   rate=1000, event_bytes=16, hk_bytes_s=64, downlink_kbps=50, pass_h=8, retention_y=3,
   failure=[("packet loss / CRC errors", "sequence counter + CRC per packet; re-request or mark gap; never interpolate science"),
            ("onboard buffer overflow (SEP storm)", "priority queues: HK > alerts > histograms > raw events; prescale"),
            ("single-event upset / latch-up", "EDAC memory, watchdog, current limit + power cycle (FDIR)"),
            ("calibration drift (temperature)", "versioned calib table + periodic in-flight calibration; reprocess from L0"),
            ("time-tag error", "time correlation onboard clock → UTC with every pass; store raw clock"),
            ("ground DB down", "L0 files are the source of truth; ingest is idempotent → replay"),
            ("bad model alarm flood", "N-of-M persistence, alarm budget per day, human-in-the-loop ack")]),
 "observatory": dict(
   title="Telescope / observatory data pipeline (images → catalogue → alerts)",
   actors="astronomers, night operators, public outreach, archive users",
   edge=["CCD/CMOS camera + controller, FITS writer with header (WCS, exposure, filter)", "weather + dome sensors, scheduler",
         "edge PC: quick-look, focus/seeing metric, compression"],
   mw=["file transfer with checksum to data centre", "raw archive (FITS, immutable)", "calibration: bias, dark, flat → reduced frames",
       "astrometry + photometry → source catalogue DB"],
   app=["transient / variable-star detection + alerts", "light-curve + period tools (astro_kit)", "web archive + API, outreach pages"],
   rate=0.02, event_bytes=32 * 1024 * 1024, hk_bytes_s=200, downlink_kbps=100000, pass_h=24, retention_y=10,
   failure=[("clouds / bad seeing", "quality flags from FWHM + sky level; skip frames automatically"),
            ("disk full at site", "ring buffer + priority transfer; alert at 80 %"),
            ("wrong FITS header", "schema validation on ingest; reject to quarantine"),
            ("network outage to site", "local store-and-forward; checksum on resume")]),
 "ml": dict(
   title="AI/ML platform for mission data (train → validate → deploy → monitor)",
   actors="data scientists, mission engineers, operators",
   edge=["onboard or edge inference: quantised model (int8), fixed thresholds, watchdog fallback to rules"],
   mw=["feature store / curated datasets from L1 DB", "experiment tracking + model registry (e.g. MLflow, ASSUMED)",
       "CI: unit tests, data validation, reproducible training (pinned seeds, versions)"],
   app=["batch + streaming scoring service", "drift monitoring, alarm budget, human review UI", "retraining trigger, model card, uplink package"],
   rate=10, event_bytes=256, hk_bytes_s=64, downlink_kbps=50, pass_h=8, retention_y=5,
   failure=[("data drift (new mission phase)", "monitor input stats; shadow-mode new model before switching"),
            ("label scarcity", "unsupervised + semi-supervised; operator feedback loop"),
            ("model false alarms", "threshold on validation FA/day; fusion with rules"),
            ("onboard radiation bit-flips in weights", "checksums, TMR on critical params, reload from ROM")]),
 "iot": dict(
   title="Smart facility / factory monitoring (OT → IT), SCADA-style",
   actors="operators, maintenance, energy manager, management dashboards",
   edge=["PLCs / meters / sensors (Modbus, BACnet, OPC UA)", "edge gateway: polling, buffering, local alarms"],
   mw=["SCADA / historian (time-series)", "MQTT or OPC UA pub/sub to IT network (DMZ)", "ETL to SQL warehouse"],
   app=["dashboards (Power BI / web)", "anomaly detection + predictive maintenance", "work-order automation"],
   rate=50, event_bytes=32, hk_bytes_s=0, downlink_kbps=10000, pass_h=24, retention_y=5,
   failure=[("gateway offline", "store-and-forward buffer, watchdog"), ("clock skew between sites", "NTP/PTP, store UTC"),
            ("OT network attack", "IEC 62443 zones/conduits, DMZ, read-only data diode where needed")]),
}


def sizing(p):
    ev_Bps = p["rate"] * p["event_bytes"]; tot_Bps = ev_Bps + p["hk_bytes_s"]
    day = tot_Bps * 86400; dl_day = p["downlink_kbps"] * 1000 / 8 * p["pass_h"] * 3600
    year = day * 365; ratio = day / dl_day if dl_day else float("inf")
    f = lambda b: next(f"{b / 10 ** e:.3g} {u}" for e, u in ((12, "TB"), (9, "GB"), (6, "MB"), (3, "kB"), (0, "B")) if b >= 10 ** e or e == 0)
    lines = [f"generated: {p['rate']} events/s × {p['event_bytes']} B + HK {p['hk_bytes_s']} B/s = {f(tot_Bps)}/s = {tot_Bps * 8 / 1000:.4g} kbit/s",
             f"per day: {f(day)}; per year: {f(year)}; archive for {p['retention_y']} y (×2 copies): {f(year * p['retention_y'] * 2)}",
             f"downlink: {p['downlink_kbps']} kbit/s × {p['pass_h']} h/day = {f(dl_day)}/day → generated/downlink = {ratio:.2f}"]
    if ratio > 1:
        lines.append(f"**does not fit** (×{ratio:.1f}): reduce onboard: histograms instead of raw events, zero suppression, "
                     f"prescale low-energy triggers, lossless compression (~2×, ASSUMED), priority queue")
    else:
        lines.append(f"fits with {100 * (1 - ratio):.0f} % margin (keep ≥ 30 % for SEP storms and retransmits)")
    return lines, ratio


def lab(s, n=46):
    s = s.split('(')[0].replace(':', ' -').replace('"', "'").strip()
    return s if len(s) <= n else s[:n].rsplit(' ', 1)[0] + ' …'


def mermaid(p):
    def block(name, items, pre):
        return "\n".join([f"  subgraph {pre}[{name}]"] +
                         [f"    {pre}{i}[\"{lab(s)}\"]" for i, s in enumerate(items)] +
                         [f"    {pre}{i} --> {pre}{i + 1}" for i in range(len(items) - 1)] + ["  end"])
    return "\n".join(["```mermaid", "flowchart LR", block("Edge", p["edge"], "E"), block("Middleware", p["mw"], "M"),
                      block("Application", p["app"], "A"), f"  E{len(p['edge']) - 1} -->|link / network| M0",
                      f"  M{len(p['mw']) - 1} --> A0", f"  A{len(p['app']) - 1} -.commands, thresholds, models.-> E0", "```"])


CHECK = [
 ("Requirements", "users + use cases; functional (ingest, store, query, alert, export); non-functional: latency (alert < X min), throughput, availability, retention, accuracy"),
 ("Data flow", "source → transport → validation → raw archive → processing levels (L0/L1/L2) → serving; who owns each step"),
 ("Interfaces", "ICD per packet/APID, API contracts (OpenAPI), file formats (CSV/Parquet/FITS/CDF), time standard UTC"),
 ("Failure modes", "see FMEA table; every failure has detection + mitigation + test"),
 ("Scaling", "stateless services behind a queue; partition DB by time; rollups; reprocess from immutable raw"),
 ("Security", "authN/Z (roles: operator/scientist/admin), TLS, signed commands, network zones, audit log, backups 3-2-1, secrets not in code"),
 ("Validation", "synthetic + recorded data replay, HIL with sources (as MATCH paper did ‹V›), regression tests, acceptance metrics"),
 ("Operations", "monitoring of the pipeline itself (lag, backlog, error rate), runbooks, on-call, alarm budget"),
 ("Plan", "MVP in 4–6 weeks: ingest + DB + dashboard; then AI detection; then automation"),
]


def render(p, sz, ratio, assumed):
    out = [f"# {p['title']}", "",
           f"**Actors:** {p['actors']}", "",
           "## 1. Requirements and assumptions",
           "- Functional: ingest → validate → archive raw → process/calibrate → store → query/visualise → alert → distribute.",
           "- Non-functional: no silent data loss, reprocessable, traceable (raw file + calib version + software version on every product), secure.",
           f"- ASSUMED numbers (not given in the question): {', '.join(assumed) if assumed else 'none'}", "",
           "## 2. Architecture (Edge → Middleware → Application)", mermaid(p), "",
           "| layer | components | key decisions |", "|---|---|---|",
           f"| Edge | {'; '.join(p['edge'])} | do as little as possible onboard, but enough to fit the downlink and protect the instrument |",
           f"| Middleware | {'; '.join(p['mw'])} | idempotent ingest, raw is immutable, versioned calibration |",
           f"| Application | {'; '.join(p['app'])} | separate HK monitoring from science products; AI only with fallback rules |", "",
           "## 3. Sizing (computed)"] + [f"- {s}" for s in sz] + ["",
           "## 4. Failure modes (FMEA-lite)", "| failure | detection + mitigation |", "|---|---|"] + \
          [f"| {a} | {b} |" for a, b in p["failure"]] + ["",
           "## 5. Design checklist"] + [f"- [ ] **{a}**: {b}" for a, b in CHECK] + ["",
           "## 6. One-paragraph summary",
           textwrap.fill(f"I split the system into Edge, Middleware and Application. The edge reduces and protects data "
                         f"({'it must reduce data ~' + format(ratio, '.1f') + '×' if ratio > 1 else 'the link has margin'}), the middleware "
                         f"guarantees nothing is lost or silently changed (CRC, sequence counters, immutable raw, versioned calibration), and the "
                         f"application turns data into decisions (dashboards, AI anomaly detection with FDIR, science products). Every number "
                         f"marked ASSUMED should be replaced by the ICD value.", 110)]
    return "\n".join(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("profile", nargs="?", default="payload")
    ap.add_argument("--list", action="store_true"); ap.add_argument("--title"); ap.add_argument("--out")
    for k in ("rate", "event_bytes", "hk_bytes_s", "downlink_kbps", "pass_h", "retention_y"):
        ap.add_argument("--" + k.replace("_", "-"), type=float)
    a = ap.parse_args()
    if a.list:
        for k, v in PROFILES.items(): print(f"{k:12s} {v['title']}")
        sys.exit()
    p = dict(PROFILES[a.profile]); assumed = []
    if a.title: p["title"] = a.title
    for k in ("rate", "event_bytes", "hk_bytes_s", "downlink_kbps", "pass_h", "retention_y"):
        v = getattr(a, k)
        if v is None: assumed.append(f"{k}={p[k]}")
        else: p[k] = v
    sz, ratio = sizing(p); md = render(p, sz, ratio, assumed)
    if a.out: open(a.out, "w").write(md); print("wrote", a.out)
    else: print(md)
