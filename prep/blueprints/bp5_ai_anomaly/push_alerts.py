"""Bridge B5 → B3: run the fused detectors + FDIR on the synthetic faulty day and POST the results to the API,
so the B4 dashboard alert table shows AI/FDIR alerts next to the limit alerts.
  python push_alerts.py [http://localhost:8000]      (B3 must run with SEED=1: same day, same timestamps)"""
import os, sys, json, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "common"))
import ai_anomaly as A, synth

NAMES = {"M1 limit": A.m1_limit, "M2 robust z": A.m2_robust_z, "M3 CUSUM drift": A.m3_cusum, "M4 stuck": A.m4_stuck}


def build_alerts():
    Xtr, X, t, lab, an = A.load(); t0 = synth.T0.timestamp(); out = []
    flags = {n: f(X, Xtr=Xtr) for n, f in NAMES.items()}
    per_ch = flags["M1 limit"] | flags["M2 robust z"] | flags["M3 CUSUM drift"] | flags["M4 stuck"]
    for e in A.FDIR().run(per_ch, t):                         # one confirmed alert per episode
        i = int(e["t"] / 10); j = A.CH.index(e["channel"])
        why = [n for n, F in flags.items() if F[max(0, i - 5):i + 1, j].any()]
        out.append(dict(t=t0 + e["t"], channel=e["channel"], value=float(X[i, j]),
                        rule=f"AI/FDIR {'+'.join(why)} → {e['action']}"[:200],
                        severity="info" if e["channel"] == "count_rate" else "critical" if e["channel"] in ("bus_V", "current_A") else "warning"))
    return out


if __name__ == "__main__":
    url = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000").rstrip("/") + "/alerts"
    al = build_alerts()
    req = urllib.request.Request(url, data=json.dumps(al).encode(), headers={"content-type": "application/json"}, method="POST")
    print(urllib.request.urlopen(req).read().decode(), f"→ {len(al)} AI/FDIR alerts posted to {url}")
    for a in al: print(" ", a["channel"], "|", a["severity"], "|", a["rule"])
