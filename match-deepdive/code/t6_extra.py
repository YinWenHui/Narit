"""Round 2 worked examples (asked after the drills): DSSD/BGO details, SAA vs lunar orbit, dead time, link budget.
Tags: [S]=paper/official source, [I]=inferred/assumed, [G]=general physics.
Sources: ASR, LSENS, ICRC (see paper_data.py); IAEA ENSDF decay data Am-241/Pu-239 (www-nds.iaea.org/act_ddl);
arXiv 2301.02189 (Moon in magnetotail 5-6 d/orbit); Fermi LAT on-orbit calibration arXiv 0904.2226 (SAA handling);
Wikipedia Queqiao-2 / Chinese Deep Space Network (secondary).
"""
import numpy as np
from scipy.optimize import curve_fit
from paper_data import VATA160, ICRC_RATES

# ---------------- A. DSSD / BGO ----------------
AM_LINES = [(5486, 84.45), (5443, 13.23), (5388, 1.66)]          # keV, % [S IAEA]
PU_LINES = [(5156.59, 70.79), (5143.82, 17.14), (5105.81, 11.87)] # keV, % [S IAEA]

def multiplet_bias(lines, sigma_keV, tail_keV=45, n=400000, seed=0):
    """single-Gaussian-like centroid (peak fit) vs main line, at MATCH resolution. returns (weighted mean, fitted peak)."""
    rng = np.random.default_rng(seed)
    E = np.array([l[0] for l in lines]); p = np.array([l[1] for l in lines]); p = p/p.sum()
    x = rng.choice(E, n, p=p) - rng.exponential(tail_keV, n)*(rng.random(n) < 0.5) + rng.normal(0, sigma_keV, n)
    h, e = np.histogram(x, np.arange(E[0] - 600, E[0] + 300, 5.0)); c = 0.5*(e[1:] + e[:-1])
    top = h > 0.5*h.max()
    g = lambda xx, A, mu, s: A*np.exp(-(xx - mu)**2/(2*s**2))
    pp, _ = curve_fit(g, c[top], h[top], p0=[h.max(), c[np.argmax(h)], sigma_keV])
    return float((E*p).sum()), float(pp[1])

def two_point_with_bias(sigma_keV=70):
    """2-point gain error if you assign the main-line energy to a fitted multiplet peak."""
    _, am_pk = multiplet_bias(AM_LINES, sigma_keV); _, pu_pk = multiplet_bias(PU_LINES, sigma_keV, seed=1)
    true_gain = 1.0                                # keV per keV (ideal detector)
    g_naive = (5486 - 5156.59)/(am_pk - pu_pk)     # what you'd compute
    off = 5486 - g_naive*am_pk                     # intercept, same convention as t4 per_strip_calibration
    return am_pk, pu_pk, (g_naive/true_gain - 1)*100, off

def bgo_dual_gain(ratio=16.0, n=20000, seed=2):
    """[I] HG/LG 12-bit channels, ratio unknown -> estimate from overlap (HG not saturated, LG > 20 counts), merge."""
    rng = np.random.default_rng(seed)
    E = np.exp(rng.uniform(np.log(0.5), np.log(400), n))      # MeV deposited (assumed range)
    k_hg = 40.0                                                # HG counts per MeV (assumed)
    hg = np.clip(np.rint(E*k_hg + rng.normal(0, 2, n)), 0, 4095)
    lg = np.clip(np.rint(E*k_hg/ratio + rng.normal(0, 2, n)), 0, 4095)
    ov = (hg < 3800) & (lg > 20)
    r_est = np.median(hg[ov]/lg[ov])
    slope = np.polyfit(lg[ov], hg[ov], 1)[0]
    merged = np.where(hg < 3800, hg, lg*slope)
    err = np.abs(merged/k_hg - E)/E
    return dict(ratio_true=ratio, ratio_median=float(r_est), ratio_fit=float(slope), hg_saturates_MeV=4095/k_hg,
                lg_max_MeV=4095*ratio/k_hg, merged_err_p95_pct=float(np.percentile(err[E > 2], 95)*100))

def accidental_coincidence(r1, r2, window_s):
    return 2*window_s*r1*r2

# ---------------- B. SAA vs lunar orbit ----------------
R_MOON = 1737.4  # km [G]
def moon_sky_fraction(h_km=200.0):
    """fraction of the full sky blocked by the Moon from altitude h. [I from S: ASR quotes ~64 deg radius at 200 km]"""
    a = np.arcsin(R_MOON/(R_MOON + h_km))
    return np.degrees(a), (1 - np.cos(a))/2

def earth_occultation_fraction(h_km=200.0):
    """worst case (orbit plane contains Earth direction): fraction of each orbit with Moon between orbiter and Earth. [I]"""
    a = np.arcsin(R_MOON/(R_MOON + h_km))
    return 2*a/(2*np.pi)

def context_baseline_demo(seed=4, days=60):
    """[I] analogue of drill R7.2 (SAA-aware baseline) for MATCH: the 'known cause' in lunar orbit is the
    magnetotail crossing (5-6 d per lunar orbit [S arXiv 2301.02189]). Assume low-energy electron rate drops 30 %
    inside the tail (assumption, sign/size not from a MATCH paper). Hourly counts; real anomaly +25 % for 6 h on day 40."""
    rng = np.random.default_rng(seed)
    t = np.arange(days*24)/24.0
    phase = (t % 29.53)/29.53
    tail = (phase > 0.45) & (phase < 0.45 + 5.5/29.53)            # ~5.5 d around full Moon
    lam = ICRC_RATES["e"]*3600*20                                  # x20 = assumed larger acceptance for HK rate (hourly ~2160)
    mu = lam*np.where(tail, 0.7, 1.0)
    anom = (t >= 40) & (t < 40.25); mu = mu*np.where(anom, 1.25, 1.0)
    n = rng.poisson(mu)
    train = t < 30
    z_glob = (n - np.median(n[train]))/(1.4826*np.median(np.abs(n[train] - np.median(n[train]))))
    med_in, med_out = np.median(n[train & tail]), np.median(n[train & ~tail])
    base = np.where(tail, med_in, med_out)
    z_ctx = (n - base)/np.sqrt(base)
    def score(z, k=5):
        f = np.abs(z) > k
        return int((f & anom).sum()), int(anom.sum()), int((f & ~anom).sum())
    return dict(global_hits_FA=score(z_glob), context_hits_FA=score(z_ctx), tail_hours=int(tail.sum()))

# ---------------- C. dead time ----------------
def simulate_dead(rate, tau, T=20.0, seed=5, paralyzable=False):
    rng = np.random.default_rng(seed)
    t = np.cumsum(rng.exponential(1/rate, int(rate*T*1.1))); t = t[t < T]
    kept = 0; dead_until = -1.0
    for x in t:
        if x >= dead_until:
            kept += 1; dead_until = x + tau
        elif paralyzable:
            dead_until = x + tau
    return kept/T

def dead_time_table(tau=VATA160["dead_time_s"]):
    rows = []
    for n in (100, 1000, 3000, 10000, 30000):
        m_np = n/(1 + n*tau); m_p = n*np.exp(-n*tau)
        rows.append((n, m_np, simulate_dead(n, tau), m_p, simulate_dead(n, tau, paralyzable=True)))
    return rows, 1/(np.e*tau)

def livetime_correction(counts, live_fraction):
    """[I] preferred method in flight: FPGA live-time counter (clock ticks while not busy) -> rate = counts / live time."""
    return counts/live_fraction

# ---------------- D. link budget ----------------
K_DB = -228.6
def fspl_db(d_km, f_ghz): return 20*np.log10(d_km) + 20*np.log10(f_ghz) + 92.45
def dish_gain_dbi(D_m, f_ghz, eff=0.6):
    lam = 0.299792458/f_ghz; return 10*np.log10(eff*(np.pi*D_m/lam)**2)
def link(eirp_dbw, d_km, f_ghz, gt_dbk, losses_db, req_ebn0_db, margin_db):
    cn0 = eirp_dbw - fspl_db(d_km, f_ghz) + gt_dbk - K_DB - losses_db
    rate = 10**((cn0 - req_ebn0_db - margin_db)/10)
    return cn0, rate

def store_forward(gen_bps, gap_h, margin=2.0):
    return gen_bps*gap_h*3600/8*margin

def main():
    print("== A. DSSD/BGO")
    for name, L in (("Am-241", AM_LINES), ("Pu-239", PU_LINES)):
        wm, pk = multiplet_bias(L, 70)
        print(f"{name}: main {L[0][0]} keV, intensity-weighted mean {wm:.1f}, fitted peak at sigma 70 keV {pk:.1f} (bias {pk-L[0][0]:+.1f} keV)")
    am, pu, gerr, off = two_point_with_bias()
    print(f"2-point gain using main-line energies on fitted peaks: gain error {gerr:+.2f} %, offset {off:+.1f} keV")
    g = 1 + gerr/100
    print("  calibrated-energy error (keV) at true 170 / 1000 / 5463 keV:", [round((g - 1)*e + off, 1) for e in (170, 1000, 5463)])
    print("BGO dual gain:", bgo_dual_gain())
    print("accidental coincidence, window 1 us (assumed): quiet", accidental_coincidence(0.1, 0.1, 1e-6), "/s ; SEP 3000x3000 cps",
          accidental_coincidence(3000, 3000, 1e-6), "/s")
    print("== B. SAA vs lunar orbit")
    ang, frac = moon_sky_fraction(); print(f"Moon angular radius from 200 km {ang:.1f} deg; blocks {frac*100:.1f} % of the sky")
    print(f"worst-case Earth occultation per 2 h orbit: {earth_occultation_fraction()*100:.1f} % = {earth_occultation_fraction()*120:.0f} min")
    print("context (magnetotail) baseline vs global baseline (hits, anomaly hours, false-alarm hours):", context_baseline_demo())
    print("== C. dead time 100 us (n, nonpar formula, nonpar sim, par formula, par sim)")
    rows, mmax = dead_time_table()
    for r in rows: print("  ", r[0], *(round(v, 1) for v in r[1:]))
    print(f"   paralyzable max observable rate 1/(e tau) = {mmax:.0f} cps -> above it measured rate FALLS (two true rates per measured)")
    print("   live-time method: 2537 counts in 1 s with live fraction 0.746 ->", round(livetime_correction(2537, 0.746)))
    print("== D. link budget (all link parameters ASSUMED; distance [G])")
    for d in (363300, 384400, 405500):
        print(f"   FSPL X 8.4 GHz at {d} km = {fspl_db(d, 8.4):.1f} dB")
    g35 = dish_gain_dbi(35, 8.4); gt = g35 - 10*np.log10(50)
    cn0, rate = link(20, 405500, 8.4, gt, 3, 2.5, 3)
    print(f"   35 m dish gain {g35:.1f} dBi, G/T {gt:.1f} dB/K; EIRP 20 dBW -> C/N0 {cn0:.1f} dBHz -> max rate {rate/1e6:.2f} Mbit/s")
    for gen in (22, 6560, 223000):
        print(f"   MATCH {gen} bit/s: share of that link {gen/rate*100:.4f} %, buffer for 12 h gap x2 margin {store_forward(gen, 12)/1e6:.2f} MB")
    print(f"   one-way light time {384400/299792.458:.2f} s")

if __name__ == "__main__":
    main()
