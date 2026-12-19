"""Topic 3: 6 operating modes + 4-layer ground software.
STATED (ASR 2.3, 3.2): modes Storage, Standby, On-Orbit Calibration, Observation, Flux, Baseline.
  Storage: heater keeps -40..+50 C, T/power/status to CE-7 via RS-422, used in Earth-Moon transfer, non-essential off.
  Standby: self-diagnostic, engineering status every 1 s; malfunction -> automatic Storage, wait for instructions.
  Calibration: ASIC current + temperature, adjust ASIC trigger thresholds + ADC gain from background, compare with ground.
  Observation: continuous events + T/V/I monitoring.  Flux: high-rate flux, less trajectory/energy detail.
  Baseline: background during occultation/shielding -> noise, offsets, thermal drift.
  Software layers: Specification&Execution -> Data -> Analytic -> Visualization (one framework for all modes).
INFERRED (not in paper): every transition other than Standby->Storage-on-fault is by telecommand; the guards below.
"""
import numpy as np
from dataclasses import dataclass, field

MODES = ("STORAGE", "STANDBY", "CALIBRATION", "OBSERVATION", "FLUX", "BASELINE")
SCIENCE = {"CALIBRATION", "OBSERVATION", "FLUX", "BASELINE"}

@dataclass
class ModeManager:
    mode: str = "STORAGE"
    log: list = field(default_factory=list)
    def command(self, target, t, hk):
        ok, why = self._guard(target, hk)
        self.log.append((t, self.mode, target, ok, why))
        if ok: self.mode = target
        return ok
    def _guard(self, target, hk):
        if target not in MODES: return False, "unknown mode"
        if self.mode == "STORAGE" and target != "STANDBY": return False, "STORAGE exits only to STANDBY"
        if target in SCIENCE and self.mode not in {"STANDBY"} | SCIENCE: return False, "science only from STANDBY/science"
        if target in SCIENCE and not (-40 <= hk["T"] <= 50): return False, "temperature outside -40..+50 C"
        return True, "ok"
    def tick(self, t, hk):
        """autonomous rule (stated): Standby self-test fault -> Storage. Extended (inferred) to science modes."""
        if self.mode != "STORAGE" and hk.get("fault"):
            self.log.append((t, self.mode, "STORAGE", True, "auto: fault " + hk["fault"])); self.mode = "STORAGE"

# ---------- 4-layer pipeline, Observation mode, with an ASSUMED 8-byte hex event record ----------
# record: u16 strip_word (layer<<8 | channel) | u16 adc | u32 time_us   (ASSUMED)
def spec_exec_layer(hex_stream: str):
    """acquire raw Hex, split into records (S&E layer)."""
    b = bytes.fromhex(hex_stream); return [b[i:i+8] for i in range(0, len(b) - len(b) % 8, 8)]

def data_layer(records):
    """Hex -> Dec, structure."""
    a = np.array([[int.from_bytes(r[0:1], "big"), int.from_bytes(r[1:2], "big"),
                   int.from_bytes(r[2:4], "big"), int.from_bytes(r[4:8], "big")] for r in records])
    return dict(layer=a[:, 0], ch=a[:, 1], adc=a[:, 2], t_us=a[:, 3])

def analytic_layer(d, baseline, k=0.75):
    """baseline subtraction + adaptive threshold (paper eq 3-4), per channel."""
    x = d["adc"] - baseline[d["layer"], d["ch"]]
    keep = np.zeros(len(x), bool)
    for key in set(zip(d["layer"], d["ch"])):
        m = (d["layer"] == key[0]) & (d["ch"] == key[1])
        mu, sd = x[m].mean(), x[m].std()
        keep[m] = x[m] > mu + k*sd
    return dict(x=x[keep], t=d["t_us"][keep]/1e6, layer=d["layer"][keep], ch=d["ch"][keep])

def visualization_layer(ev, bins=np.arange(150, 300, 2), dt=10.0):
    h, e = np.histogram(ev["x"], bins)
    tb = np.arange(0, ev["t"].max() + dt, dt); rate, _ = np.histogram(ev["t"], tb)
    return dict(hist=h, edges=e, rate=rate/dt, tbins=tb)

def make_obs_hex(n=6000, seed=2):
    """synthetic: 50% baseline-only triggers + 50% Am-241 alpha hits at ~254 ADC above baseline (paper Table 3 scale)."""
    from paper_data import TABLE2_BASELINE
    rng = np.random.default_rng(seed)
    base = np.array([TABLE2_BASELINE[l] for l in ("L1", "L2", "L6", "L7")])
    lay = rng.integers(0, 4, n); ch = rng.integers(0, 16, n)
    sig = np.where(rng.random(n) < 0.5, 0, 254 - rng.exponential(4, n) + rng.normal(0, 3, n))
    adc = np.rint(base[lay, ch] + rng.normal(0, 2.9, n) + sig).astype(int)
    t = np.sort(rng.uniform(0, 120, n))*1e6
    recs = b"".join(bytes([l, c]) + int(a).to_bytes(2, "big") + int(tt).to_bytes(4, "big") for l, c, a, tt in zip(lay, ch, adc, t))
    return recs.hex(), base

def main():
    mm = ModeManager()
    script = [(0, "OBSERVATION", {"T": 20}), (1, "STANDBY", {"T": -45}), (2, "CALIBRATION", {"T": -45}),
              (3, "CALIBRATION", {"T": 5}), (4, "BASELINE", {"T": 5}), (5, "OBSERVATION", {"T": 5}), (6, "FLUX", {"T": 6})]
    for t, tgt, hk in script: mm.command(tgt, t, hk)
    mm.tick(7, {"T": 6, "fault": "ASIC overcurrent"})
    for row in mm.log: print(row)
    hx, base = make_obs_hex()
    ev = analytic_layer(data_layer(spec_exec_layer(hx)), base)
    vis = visualization_layer(ev)
    pk = vis["edges"][np.argmax(vis["hist"])]
    print("records", len(hx)//16, "| kept after threshold", len(ev["x"]), "| peak bin ADC", pk, "| mean rate/s", vis["rate"].mean().round(2))
    return mm.mode

if __name__ == "__main__":
    main()
