"""Topic 5c: near-real-time ground processing after each downlink (ASR Sec 5: "near real-time event tagging and
calibration tracking after data downlink"). INFERRED design, tested on simulation:
  1) streaming per-channel pedestal with Welford + exponential forgetting (no re-reading old data)
  2) count-rate onset detector (Poisson CUSUM) for SEP events, with dead-time correction (100 us, ASR Sec 3.1)
  3) long-baseline science check: 13-month Jovian electron modulation (ICRC Sec 3.3) found by Lomb-Scargle
"""
import numpy as np
from scipy.signal import lombscargle
from paper_data import ICRC_RATES, VATA160

class StreamingPedestal:
    """Welford mean/var with forgetting factor; update only with samples flagged as no-hit."""
    def __init__(self, nch, alpha=0.01):
        self.m = None; self.v = None; self.a = alpha
    def update(self, x):                    # x: (nch,)
        if self.m is None: self.m = x.astype(float); self.v = np.full_like(self.m, 9.0); return
        d = x - self.m; self.m += self.a*d; self.v = (1 - self.a)*(self.v + self.a*d*d)
    @property
    def sigma(self): return np.sqrt(self.v)

def poisson_cusum(counts, mu0, mu1, h=8.0):
    """Page CUSUM for a Poisson rate change mu0 -> mu1 (per bin). returns first alarm bin or -1."""
    llr_k = np.log(mu1/mu0); s = 0.0
    for i, n in enumerate(counts):
        s = max(0.0, s + n*llr_k - (mu1 - mu0))
        if s > h: return i
    return -1

def simulate_sep(seed=3, minutes=24*60, onset_min=600, bg=None):
    """1-min counts: quiet background (ICRC rates) then an SEP rise to 2000 cps (assumed) with decay."""
    rng = np.random.default_rng(seed)
    bg = bg or sum(ICRC_RATES.values())
    t = np.arange(minutes)
    true = np.full(minutes, bg)
    m = t >= onset_min
    rise = 1 - np.exp(-(t[m] - onset_min)/30.0); decay = np.exp(-(t[m] - onset_min)/600.0)
    true[m] = bg + 2000*rise*decay
    meas_rate = true/(1 + true*VATA160["dead_time_s"])           # non-paralysable dead time
    counts = rng.poisson(meas_rate*60)
    return t, true, counts

def jovian(seed=5, days=1000):
    """daily electron counts: GCR flat + Jovian component with 13-month (~398.9 d synodic) modulation (amplitude assumed)."""
    rng = np.random.default_rng(seed)
    d = np.arange(days); lam_e = ICRC_RATES["e"]*86400
    jov = 0.3*lam_e*(1 + 0.5*np.sin(2*np.pi*d/398.9))           # assumed 30% Jovian share, +-50% modulation
    gcr = 0.7*lam_e*(1 - 0.05*d/days)                           # slow solar-cycle trend (assumed)
    return d, rng.poisson(jov + gcr)

def main():
    # 1) streaming pedestal tracks a slow drift
    rng = np.random.default_rng(0); sp = StreamingPedestal(64); truth = 400.0
    for i in range(5000):
        truth += 0.002; sp.update(truth + rng.normal(0, 2.9, 64))
    print("streaming pedestal: true", round(truth, 2), "est mean", round(float(sp.m.mean()), 2), "sigma", round(float(sp.sigma.mean()), 2))
    # 2) SEP onset
    t, true, counts = simulate_sep()
    mu0 = sum(ICRC_RATES.values())*60
    alarm = poisson_cusum(counts, mu0, mu0*10)
    meas = counts/60; corr = meas/(1 - meas*VATA160["dead_time_s"])
    k = int(np.argmax(true))
    print(f"SEP: onset 600 min, alarm at {alarm} min (delay {alarm-600} min) | peak true {true[k]:.0f} cps, "
          f"measured {meas[k]:.0f}, dead-time corrected {corr[k]:.0f} (loss {100*(1-meas[k]/true[k]):.1f}%)")
    # false alarms in a quiet day
    _, _, quiet = simulate_sep(seed=9, onset_min=10**9)
    print("quiet day false alarm bin:", poisson_cusum(quiet, mu0, mu0*10))
    # 3) Jovian 13-month period
    d, n = jovian()
    y = n - n.mean(); periods = np.linspace(100, 700, 3000); w = 2*np.pi/periods
    p = lombscargle(d.astype(float), y.astype(float), w, normalize=True)
    print("Lomb-Scargle best period (d):", round(float(periods[np.argmax(p)]), 1), "| true 398.9 | daily counts ~", int(n.mean()))
    return alarm

if __name__ == "__main__":
    main()
