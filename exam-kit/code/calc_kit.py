"""calc_kit.py - one-call exam calculators (added 2026-12-19 after the timed bank showed these were the SLOW
question types: formulas typed by hand). numpy/scipy only. Every function prints nothing and returns a dict
you can paste. Formulas are general knowledge; all hardware inputs must come from the question.

    from calc_kit import *
    link_budget(P_W=10, Gt_dBi=20, f_Hz=8.45e9, d_km=4e5, dish_m=13, Tsys_K=100)
    bethe_si(50, 'p'); rigidity(100, 'p'); geometric_factor(2, 2, 5); dead_time(4e4, 2e-6)
"""
import numpy as np

C_KM_S = 299792.458; K_DB = -228.6                     # Boltzmann constant dBW/K/Hz
MASS = {'p': (938.272, 1), 'alpha': (3727.379, 2), 'e': (0.51100, 1), 'd': (1875.613, 1), 'he3': (2808.391, 2)}

def db(x): return 10 * np.log10(x)

def fspl_db(f_Hz, d_km):
    """Free-space path loss = 20 log10(4 pi d / lambda)."""
    lam = C_KM_S * 1e3 / f_Hz; return 20 * np.log10(4 * np.pi * d_km * 1e3 / lam)

def dish_gain_dbi(d_m, f_Hz, eff=0.6):
    """Parabolic dish gain = 10 log10(eff (pi D / lambda)^2)."""
    lam = C_KM_S * 1e3 / f_Hz; return db(eff * (np.pi * d_m / lam) ** 2)

def link_budget(P_W, Gt_dBi, f_Hz, d_km, dish_m=None, Gr_dBi=None, Tsys_K=100, losses_dB=3.0,
                ebn0_req_dB=2.5, margin_dB=3.0, rate_bps=None, eff=0.6):
    """Downlink budget table. Give dish_m or Gr_dBi. Returns C/N0, max rate for required Eb/N0 + margin,
    and the margin at rate_bps if given. Eb/N0 = C/N0 - 10 log10(R)."""
    Gr = Gr_dBi if Gr_dBi is not None else dish_gain_dbi(dish_m, f_Hz, eff)
    L = fspl_db(f_Hz, d_km); eirp = db(P_W) + Gt_dBi; gt = Gr - db(Tsys_K)
    cn0 = eirp - L - losses_dB + gt - K_DB
    out = dict(EIRP_dBW=eirp, FSPL_dB=L, Gr_dBi=Gr, G_T_dBK=gt, CN0_dBHz=cn0,
               R_max_bps=10 ** ((cn0 - ebn0_req_dB - margin_dB) / 10))
    if rate_bps: out['EbN0_dB'] = cn0 - db(rate_bps); out['margin_dB'] = out['EbN0_dB'] - ebn0_req_dB
    return {k: round(float(v), 3) for k, v in out.items()}

def rigidity(T_MeV, particle='p'):
    """Kinetic energy -> pc, rigidity R = pc/(Ze) [GV], beta, gamma, MeV/nucleon."""
    m, Z = MASS[particle]; pc = np.sqrt(T_MeV ** 2 + 2 * T_MeV * m); g = 1 + T_MeV / m
    return dict(pc_MeV=pc, R_GV=pc / Z / 1000, beta=pc / (T_MeV + m), gamma=g)

def bethe_si(T_MeV, particle='p', thickness_um=300, material='Si'):
    """Mass stopping power (Bethe, no shell/density corrections; OK above ~10 MeV/n) and dE in a layer.
    material: 'Si' (Z/A 0.4985, I 173 eV, rho 2.33) or 'BGO' (Z/A 0.4207, I 534 eV, rho 7.13)."""
    ZA, I, rho = {'Si': (14 / 28.0855, 173e-6, 2.33), 'BGO': (0.4207, 534.1e-6, 7.13)}[material]
    m, z = MASS[particle]; me = 0.51100; K = 0.307075
    g = 1 + T_MeV / m; b2 = 1 - 1 / g ** 2; Tmax = 2 * me * b2 * g ** 2 / (1 + 2 * g * me / m + (me / m) ** 2)
    S = K * z ** 2 * ZA / b2 * (0.5 * np.log(2 * me * b2 * g ** 2 * Tmax / I ** 2) - b2)
    return dict(S_MeVcm2_g=S, dEdx_MeV_cm=S * rho, dE_keV=S * rho * thickness_um * 1e-4 * 1e3)

def geometric_factor(r1_cm, r2_cm, l_cm):
    """Two coaxial discs (Sullivan 1971): G = pi^2/2 [r1^2+r2^2+l^2 - sqrt((r1^2+r2^2+l^2)^2 - 4 r1^2 r2^2)] cm^2 sr."""
    a = r1_cm ** 2 + r2_cm ** 2 + l_cm ** 2; return 0.5 * np.pi ** 2 * (a - np.sqrt(a * a - 4 * r1_cm ** 2 * r2_cm ** 2))

def dead_time(m_cps, tau_s, shaping_s=None):
    """Measured rate m -> true rate: non-paralyzable n = m/(1-m tau); paralyzable m = n exp(-n tau) (Lambert W).
    Pile-up probability within +-shaping: 1 - exp(-2 n t_s)."""
    from scipy.special import lambertw
    n_np = m_cps / (1 - m_cps * tau_s); n_p = float(-lambertw(-m_cps * tau_s, 0).real / tau_s)
    out = dict(true_nonparalyzable=n_np, true_paralyzable=n_p, live_fraction=m_cps / n_np)
    if shaping_s: out['pileup_prob'] = 1 - np.exp(-2 * n_np * shaping_s)
    return out

def counting_time(S_cps, B_cps, rel_precision=0.05, bg_known=False):
    """Time to measure a net rate S with relative precision p over background B (equal on/off time):
    t = (S + 2B)/(p S)^2 ; if background known exactly t = (S + B)/(p S)^2."""
    return ((S_cps + (1 if bg_known else 2) * B_cps) / (rel_precision * S_cps) ** 2)

def accidental_rate(R1, R2, window_s):
    """Accidental coincidences for a +-window: 2 w R1 R2."""
    return 2 * window_s * R1 * R2

def fluence_dose(flux_t, t_s, S_MeVcm2_g, solid_angle_factor=np.pi):
    """Integrate flux (per cm2 s sr) over time -> fluence (x pi for isotropic over a flat detector/half space),
    dose [Gy] = 1.602e-10 * fluence * S."""
    phi = getattr(np, "trapezoid", getattr(np, "trapz", None))(np.asarray(flux_t, float), np.asarray(t_s, float)) * solid_angle_factor   # numpy 1.x has trapz only
    return dict(fluence_cm2=phi, dose_Gy=1.602e-10 * phi * S_MeVcm2_g)

def data_volume(rate_bps, seconds, compression=1.0, overhead=0.0):
    """Bytes generated: rate * t / compression * (1 + overhead). Returns MB and GB (decimal)."""
    b = rate_bps * seconds / compression * (1 + overhead) / 8; return dict(MB=b / 1e6, GB=b / 1e9)

def downlink_time(size_bytes, rate_bps, efficiency=1.0):
    return size_bytes * 8 / (rate_bps * efficiency)

def doppler_hz(f_Hz, v_radial_km_s): return f_Hz * v_radial_km_s / C_KM_S

def adc_bits(full_scale, step): return int(np.ceil(np.log2(full_scale / step)))

def visibility_hours(lat_deg, dec_deg, mask_deg=10.0, sidereal_h=24.84):
    """Hours per pass above an elevation mask for a source at declination dec (Moon: sidereal_h ~24.84 h lunar day,
    stars/sun: 23.93/24). cos H0 = (sin e - sin lat sin dec)/(cos lat cos dec)."""
    la, d, e = np.radians([lat_deg, dec_deg, mask_deg]); c = (np.sin(e) - np.sin(la) * np.sin(d)) / (np.cos(la) * np.cos(d))
    return 2 * np.degrees(np.arccos(np.clip(c, -1, 1))) / 360 * sidereal_h

def rocket_propellant(m0_kg, dv_m_s, isp_s): return m0_kg * (1 - np.exp(-dv_m_s / (isp_s * 9.80665)))

def false_alarm_threshold(per_day, channels=1, fs_hz=1.0, persist=1):
    """Gaussian two-sided threshold k (sigma) for a false-alarm budget; persistence = n consecutive exceedances."""
    from scipy import stats
    p = per_day / (86400 * fs_hz * channels); return float(stats.norm.isf(p ** (1 / persist) / 2))

if __name__ == '__main__':
    print(link_budget(10, 20, 8.45e9, 4e5, dish_m=13, Tsys_K=100, losses_dB=3.0))
    print(rigidity(100, 'p'), bethe_si(50, 'p'), geometric_factor(2, 2, 5), dead_time(4e4, 2e-6, 1e-6))
    print(counting_time(0.2, 0.5), false_alarm_threshold(1, 50), false_alarm_threshold(1, 50, persist=3))


def simulate_dead_time(t_s, tau_s, paralyzable=False):
    """Apply detector dead time to sorted true event times (drill R6.3). O(n) single pass.
    Non-paralyzable: after an accepted event, ignore events for tau.
    Paralyzable: every event (accepted or not) restarts the dead window. Returns accepted times."""
    t = np.asarray(t_s, float); keep = np.zeros(len(t), bool); dead_until = -np.inf
    for k, x in enumerate(t):
        if x >= dead_until: keep[k] = True; dead_until = x + tau_s
        elif paralyzable: dead_until = x + tau_s
    return t[keep]


# ---------------------------------------------------------------- bank batch 4 (2026-12-19)
def quadrature(*terms):
    """Independent contributions add in quadrature: total = sqrt(sum t_i^2) (resolution / noise budgets)."""
    return float(np.sqrt(np.sum(np.square(terms))))

def per_from_ber(ber, packet_bytes):
    """Packet error rate for independent bit errors: PER = 1 - (1 - BER)^(8 N). CRC-16 escape ~ 2^-16 of errored packets."""
    per = 1 - (1 - ber) ** (8 * packet_bytes); return dict(per=per, undetected_crc16=per * 2 ** -16)

def ber_for_per(per, packet_bytes):
    """Inverse of per_from_ber: BER = 1 - (1 - PER)^(1/(8 N))."""
    return 1 - (1 - per) ** (1 / (8 * packet_bytes))


# ---------------------------------------------------------------- bank batch 5 (2026-12-19)
def highland(T_MeV, particle='p', x_over_X0=0.0032):
    """Multiple-scattering angle (Highland/PDG): theta0 = 13.6 MeV/(beta c p) * z * sqrt(x/X0) * (1 + 0.038 ln(x z^2/(X0 beta^2))).
    Valid ~1e-3 < x/X0 < 100 (11 % accuracy). X0(Si) = 9.37 cm, X0(BGO) = 1.12 cm (G)."""
    m, z = MASS[particle]; pc = np.sqrt(T_MeV ** 2 + 2 * T_MeV * m); beta = pc / (T_MeV + m)
    th = 13.6 / (beta * pc) * z * np.sqrt(x_over_X0) * (1 + 0.038 * np.log(x_over_X0 * z ** 2 / beta ** 2))
    return dict(theta0_rad=float(th), theta0_deg=float(np.degrees(th)), beta=float(beta), pc_MeV=float(pc))

def flux_from_counts(counts, live_fraction, G_cm2sr, dE_MeV, dt_s):
    """Differential flux = N / (live * G * dE * dt) [/(cm2 sr s MeV)], Poisson relative error 1/sqrt(N)."""
    f = counts / (live_fraction * G_cm2sr * dE_MeV * dt_s); r = 1 / np.sqrt(counts) if counts else np.inf
    return dict(flux=float(f), rel_err=float(r), err=float(f * r))
