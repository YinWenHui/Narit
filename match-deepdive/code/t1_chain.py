"""Topic 1: particle -> charge/light -> ADC. Worked numbers for MATCH.
Run: python t1_chain.py   (numpy only)
Physics constants are general (PDG); MATCH numbers come from paper_data.py.
"""
import numpy as np
from paper_data import VATA160, TABLE3, E_AM241_KEV, FIG8_SIGMA_APPROX, GEOM, ICRC_RATES

QE = 1.602176634e-19
W_SI_EV = 3.62          # eV per e-h pair in Si (room temp)
ME = 0.51099895         # MeV
MP = 938.272            # MeV
MA = 3727.379           # MeV (alpha)
K = 0.307075            # MeV cm2/mol
SI = dict(ZA=14/28.0855, I=173e-6, rho=2.329, hwp=31.05e-6)    # MeV units
BGO = dict(ZA=0.42065, I=534.1e-6, rho=7.13, hwp=44.0e-6, X0_cm=1.118)

def charge_fC(E_MeV):
    """deposited energy in Si -> collected charge (fC)."""
    return E_MeV*1e6/W_SI_EV*QE*1e15

def energy_from_fC(q_fC):
    return q_fC*1e-15/QE*W_SI_EV/1e6

def _delta(bg, m):
    x = np.log(bg)
    d = 2*np.log(m["hwp"]/m["I"]) + 2*x - 1
    return np.maximum(d, 0.0)

def bethe_dedx(T, M, z, m=SI):
    """mean stopping power MeV/cm for heavy particle kinetic energy T (MeV). Bethe with density correction."""
    g = 1 + T/M; b2 = 1 - 1/g**2; bg = np.sqrt(b2)*g
    Tmax = 2*ME*bg**2/(1 + 2*g*ME/M + (ME/M)**2)
    L = 0.5*np.log(2*ME*bg**2*Tmax/m["I"]**2) - b2 - _delta(bg, m)/2
    return K*z**2*m["ZA"]/b2*L*m["rho"]

def mean_loss(T, M, z, thick_cm, m=SI, n=200):
    """integrate energy loss through a slab; returns (dE, T_out). T_out=0 -> stopped."""
    dx = thick_cm/n; E = T; lost = 0.0
    for _ in range(n):
        if E <= 0.05: lost += E; E = 0; break
        d = bethe_dedx(E, M, z, m)*dx
        d = min(d, E); E -= d; lost += d
    return lost, E

def csda_range_cm(T, M, z, m, dE=0.05):
    """continuous-slowing-down range (cm)."""
    E = np.arange(0.5, T+dE, dE)
    return float(np.sum(dE/bethe_dedx(E, M, z, m)))

def landau_mpv_keV(T, M, thick_um, m=SI):
    """most-probable energy loss in a thin layer (PDG eq.). For electrons treat as heavy with mass ME (ok near MIP)."""
    g = 1 + T/M; b2 = 1 - 1/g**2; bg = np.sqrt(b2)*g
    x = thick_um*1e-4*m["rho"]
    xi = K/2*m["ZA"]*x/b2
    mpv = xi*(np.log(2*ME*bg**2/m["I"]) + np.log(xi/m["I"]) + 0.200 - b2 - _delta(bg, m))
    return mpv*1e3

def deadtime_true(m_rate, tau=VATA160["dead_time_s"]):
    """non-paralysable dead-time correction: true rate from measured."""
    return m_rate/(1 - m_rate*tau)

def deadtime_measured(n_rate, tau=VATA160["dead_time_s"]):
    return n_rate/(1 + n_rate*tau)

def mc_telescope(d_mm, side_mm=32.0, pitch=4.0, n=400_000, seed=0):
    """Monte Carlo of two identical square strip planes separated by d (isotropic downward flux).
    returns geometric factor G (cm2 sr), angular RMS error of strip-centre reconstruction (deg)."""
    rng = np.random.default_rng(seed)
    x1 = rng.uniform(0, side_mm, n); y1 = rng.uniform(0, side_mm, n)
    cth = np.sqrt(rng.uniform(0, 1, n))                # cos-weighted isotropic onto plane
    phi = rng.uniform(0, 2*np.pi, n); sth = np.sqrt(1 - cth**2)
    x2 = x1 + d_mm*sth/cth*np.cos(phi); y2 = y1 + d_mm*sth/cth*np.sin(phi)
    hit = (x2 >= 0) & (x2 < side_mm) & (y2 >= 0) & (y2 < side_mm)
    G = (side_mm/10)**2*np.pi*hit.mean()               # A * pi * fraction (cm2 sr)
    c = lambda v: (np.floor(v/pitch) + 0.5)*pitch      # strip centre
    th_true = np.degrees(np.arccos(cth[hit]))
    dx = c(x2[hit]) - c(x1[hit]); dy = c(y2[hit]) - c(y1[hit])
    th_rec = np.degrees(np.arctan(np.hypot(dx, dy)/d_mm))
    err = th_rec - th_true
    return G, float(np.sqrt(np.mean(err**2))), th_true, th_rec

def main():
    out = {}
    # 1) alpha calibration line -> charge -> ADC
    q_am = charge_fC(E_AM241_KEV/1e3)
    adc_am = np.mean(TABLE3[("L1-Z","Am")][1] + TABLE3[("L2-X","Am")][1] + TABLE3[("L6-X","Am")][1] + TABLE3[("L7-Z","Am")][1])
    fC_per_adc = q_am/adc_am; keV_per_adc = E_AM241_KEV/adc_am
    out["q_am_fC"] = q_am; out["adc_am_mean"] = adc_am; out["fC_per_ADC"] = fC_per_adc; out["keV_per_ADC"] = keV_per_adc
    # 2) VATA160 dynamic range in MeV of deposited energy
    out["vata_range_MeV"] = (energy_from_fC(VATA160["q_min_C"]*1e15), energy_from_fC(VATA160["q_max_C"]*1e15))
    out["vata_noise_keV_sigma"] = energy_from_fC(VATA160["noise_fC"])*1e3
    # 3) noise budget: baseline sigma (Fig 8 approx) -> energy -> resolution at 5.486 MeV
    sig_adc = float(np.mean(FIG8_SIGMA_APPROX)); sig_keV = sig_adc*keV_per_adc
    out["baseline_sigma_ADC"] = sig_adc; out["baseline_sigma_keV"] = sig_keV
    out["noise_only_res_pct"] = 2.3548*sig_keV/E_AM241_KEV*100
    # 4) MIP electron in 600 um Si
    for T in (1.0, 10.0, 100.0):
        mpv = landau_mpv_keV(T, ME, GEOM["si_thick_um"])
        out[f"e{T:g}MeV_mpv_keV"] = mpv; out[f"e{T:g}MeV_mpv_ADC"] = mpv/keV_per_adc; out[f"e{T:g}MeV_mpv_fC"] = charge_fC(mpv/1e3)
    # 5) dE in two 600-um PSDs for protons/alphas at ends of range
    for name, M, z, T in (("p25",MP,1,25.0),("p100",MP,1,100.0),("a60",MA,2,60.0),("a400",MA,2,400.0)):
        dE, Tout = mean_loss(T, M, z, 2*GEOM["si_thick_um"]*1e-4)
        out[f"dE_2PSD_{name}_MeV"] = dE
    # 6) ranges in BGO (does it stop in 22 mm?)
    for name, M, z, T in (("p100",MP,1,100.0),("p130",MP,1,130.0),("a400",MA,2,400.0)):
        out[f"range_BGO_{name}_mm"] = csda_range_cm(T, M, z, BGO)*10
    out["bgo_total_X0"] = sum(GEOM["bgo_mm"])/10/BGO["X0_cm"]
    # 7) BGO photo-statistics needed for <=9% FWHM requirement
    out["npe_for_9pct_FWHM"] = (2.3548/0.09)**2
    # 8) dead time
    out["deadtime"] = {r: deadtime_measured(r) for r in (0.034, 340, 3400)}
    out["max_rate"] = 1/VATA160["dead_time_s"]
    # 9) daily counts from ICRC rates
    out["events_per_day"] = {k: v*86400 for k, v in ICRC_RATES.items()}
    # 10) telescope MC (ASSUMED spacing 10 and 20 mm, not in papers)
    for d in (10.0, 20.0):
        G, rms, *_ = mc_telescope(d)
        out[f"G_d{d:g}"] = G; out[f"ang_rms_d{d:g}"] = rms
    return out

if __name__ == "__main__":
    o = main()
    for k, v in o.items():
        print(f"{k:28s} {v}")
