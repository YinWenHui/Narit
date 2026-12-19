"""lite.py — NO-INSTALL fallback for the NARIT exam (pure Python standard library, 3.8+).
Use when numpy/scipy/matplotlib/Anaconda/Colab fail.  `python -i lite.py` then call functions.
Results match the full kits (tested by test_lite.py). Plots are written as SVG (open in any browser)."""
import math, re, struct, statistics as st, cmath

# ------------------------------------------------------------ parse + stats
def parse_values(text):
    """Paste a table (csv / tabs / spaces, optional header). Returns dict col -> list[float]."""
    rows = [re.split(r"[,\t; ]+", l.strip()) for l in text.strip().splitlines() if l.strip()]
    def isnum(s):
        try: float(s); return True
        except ValueError: return False
    head = rows[0] if not all(isnum(c) for c in rows[0]) else [f"c{i}" for i in range(len(rows[0]))]
    data = rows[1:] if head is rows[0] else rows
    cols = {h: [] for h in head}
    for r in data:
        for h, v in zip(head, r): cols[h].append(float(v) if isnum(v) else float("nan"))
    return cols

def stats(x):
    x = [v for v in x if v == v]
    return dict(n=len(x), mean=st.fmean(x), std=st.stdev(x) if len(x) > 1 else 0.0, min=min(x),
                max=max(x), median=st.median(x), mad_sigma=1.4826 * st.median([abs(v - st.median(x)) for v in x]))

def rolling_median(x, w=31):
    h = w // 2; return [st.median(x[max(0, i-h):i+h+1]) for i in range(len(x))]

def flags_all(x, lo=None, hi=None, k=3.5, max_step=None, stuck_n=8, detrend=None):
    """Limit, robust z (MAD), jump, stuck. detrend=w uses residual from rolling median (use for slow cycles).
    Returns list of (index, value, [reasons])."""
    r = [a - b for a, b in zip(x, rolling_median(x, detrend))] if detrend else list(x)
    med = st.median(r); s = 1.4826 * st.median([abs(v - med) for v in r]) or 1e-12
    out = {}
    def add(i, r): out.setdefault(i, []).append(r)
    for i, v in enumerate(x):
        if lo is not None and v < lo: add(i, "below_lo")
        if hi is not None and v > hi: add(i, "above_hi")
        if abs(r[i] - med) / s > k: add(i, f"robust_z={abs(r[i]-med)/s:.1f}")
        if max_step is not None and i and abs(v - x[i-1]) > max_step: add(i, "jump")
    run = 1
    for i in range(1, len(x)):
        run = run + 1 if x[i] == x[i-1] else 1
        if run == stuck_n: [add(j, "stuck") for j in range(i - stuck_n + 1, i + 1)]
        elif run > stuck_n: add(i, "stuck")
    return [(i, x[i], out[i]) for i in sorted(out)]

def moving_average(x, w=3): return [st.fmean(x[max(0, i-w+1):i+1]) for i in range(len(x))]

def linfit(x, y):
    """Least squares y = a*x + b. Returns a, b, r2."""
    mx, my = st.fmean(x), st.fmean(y)
    sxx = sum((a - mx) ** 2 for a in x); sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    a = sxy / sxx; b = my - a * mx
    ss = sum((yy - my) ** 2 for yy in y); res = sum((yy - (a * xx + b)) ** 2 for xx, yy in zip(x, y))
    return a, b, (1 - res / ss) if ss else 1.0

# ------------------------------------------------------------ SVG plot (no matplotlib)
def svg_plot(series, path="plot.svg", lo=None, hi=None, title="", xlabel="sample", ylabel="value", t=None, flags=()):
    """series: list or dict name->list. Writes SVG with limit lines + red flagged points. Open in browser."""
    if not isinstance(series, dict): series = {"y": list(series)}
    W, H, L, R, T, B = 800, 400, 60, 20, 30, 45
    ys = [v for s in series.values() for v in s if v == v] + [v for v in (lo, hi) if v is not None]
    y0, y1 = min(ys), max(ys); y1 = y1 if y1 > y0 else y0 + 1; pad = 0.05 * (y1 - y0); y0 -= pad; y1 += pad
    n = max(len(s) for s in series.values()); t = t or list(range(n)); x0, x1 = min(t), max(t) or 1
    X = lambda v: L + (v - x0) / ((x1 - x0) or 1) * (W - L - R); Y = lambda v: H - B - (v - y0) / (y1 - y0) * (H - T - B)
    cols = ["#1f77b4", "#2ca02c", "#9467bd", "#ff7f0e", "#8c564b"]; g = []
    for i in range(6):
        yv = y0 + i * (y1 - y0) / 5; g.append(f'<line x1="{L}" x2="{W-R}" y1="{Y(yv):.1f}" y2="{Y(yv):.1f}" stroke="#eee"/><text x="{L-5}" y="{Y(yv)+4:.1f}" font-size="11" text-anchor="end">{yv:.3g}</text>')
        xv = x0 + i * (x1 - x0) / 5; g.append(f'<text x="{X(xv):.1f}" y="{H-B+15}" font-size="11" text-anchor="middle">{xv:.3g}</text>')
    for v, c in ((lo, "lo"), (hi, "hi")):
        if v is not None: g.append(f'<line x1="{L}" x2="{W-R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="red" stroke-dasharray="6 4"/><text x="{W-R}" y="{Y(v)-3:.1f}" font-size="11" fill="red" text-anchor="end">{c}={v}</text>')
    for k, (name, s) in enumerate(series.items()):
        pts = " ".join(f"{X(t[i]):.1f},{Y(v):.1f}" for i, v in enumerate(s) if v == v)
        g.append(f'<polyline fill="none" stroke="{cols[k%5]}" stroke-width="1.6" points="{pts}"/><text x="{L+10+k*120}" y="{T-8}" font-size="12" fill="{cols[k%5]}">— {name}</text>')
        for i in flags:
            if i < len(s): g.append(f'<circle cx="{X(t[i]):.1f}" cy="{Y(s[i]):.1f}" r="4" fill="red"/>')
    g.append(f'<text x="{W/2}" y="{H-8}" font-size="12" text-anchor="middle">{xlabel}</text><text x="14" y="{H/2}" font-size="12" transform="rotate(-90 14 {H/2})" text-anchor="middle">{ylabel}</text><text x="{W/2}" y="16" font-size="14" text-anchor="middle" font-weight="bold">{title}</text>')
    open(path, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="sans-serif"><rect width="100%" height="100%" fill="white"/><rect x="{L}" y="{T}" width="{W-L-R}" height="{H-T-B}" fill="none" stroke="#999"/>{"".join(g)}</svg>')
    return path

# ------------------------------------------------------------ packets (same layout as pipeline_kit)
def crc16_ccitt(data, init=0xFFFF):
    crc = init
    for b in data:
        crc ^= b << 8
        for _ in range(8): crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc

def parse_header(pkt):
    w1, w2, ln = struct.unpack(">HHH", pkt[:6])
    return dict(version=w1 >> 13, type="TC" if (w1 >> 12) & 1 else "TM", sec_hdr=(w1 >> 11) & 1,
                apid=w1 & 0x7FF, seq_flags=w2 >> 14, seq_count=w2 & 0x3FFF, data_len=ln + 1)

def decode_hex(hexstr, fmt_by_apid=None, has_crc=True):
    b = bytes.fromhex(re.sub(r"(0x)|[^0-9a-fA-F]", "", hexstr)); fmt_by_apid = fmt_by_apid or {0x101: ">IhHH", 0x102: ">IHBB"}
    out, last, i = [], {}, 0
    while i + 6 <= len(b):
        h = parse_header(b[i:i+6]); body = b[i+6:i+6+h["data_len"]]; i += 6 + h["data_len"]
        if len(body) < h["data_len"]: h["truncated"] = True; out.append(h); break
        data = body[:-2] if has_crc else body
        if has_crc: h["crc_ok"] = struct.unpack(">H", body[-2:])[0] == crc16_ccitt(data)
        p = last.get(h["apid"]); h["gap"] = 0 if p is None else (h["seq_count"] - p - 1) % 16384; last[h["apid"]] = h["seq_count"]
        f = fmt_by_apid.get(h["apid"])
        if f and struct.calcsize(f) == len(data): h["values"] = struct.unpack(f, data)
        h["hex_payload"] = data.hex(); out.append(h)
    return out

# ------------------------------------------------------------ detector / counting stats
def linear_calibration(adc, energy):
    """E = gain*ADC + offset. Returns gain, offset, r2."""
    g, o, r2 = linfit(adc, energy); return dict(gain=g, offset=o, r2=r2)

def gauss_moments(centers, counts):
    """Peak mean/sigma from binned data by weighted moments (use a window around one peak)."""
    n = sum(counts); mu = sum(c * w for c, w in zip(centers, counts)) / n
    sg = math.sqrt(sum(w * (c - mu) ** 2 for c, w in zip(centers, counts)) / n)
    return dict(mu=mu, sigma=sg, fwhm=2.3548 * sg, resolution_pct=100 * 2.3548 * sg / mu, n=n)

def resolution_pct(sigma, mu): return 100 * 2.3548 * sigma / mu

def poisson_sf(n, mu):
    """P(N >= n | mu), exact."""
    if n <= 0: return 1.0
    term = math.exp(-mu); cdf = term
    for k in range(1, n): term *= mu / k; cdf += term
    return max(0.0, 1 - cdf)

def norm_isf(p):
    """sigma such that P(Z > sigma) = p (bisection on erfc)."""
    lo, hi = -10.0, 40.0
    for _ in range(200):
        m = (lo + hi) / 2
        if 0.5 * math.erfc(m / math.sqrt(2)) > p: lo = m
        else: hi = m
    return (lo + hi) / 2

def poisson_significance(n_obs, bg_rate, dt):
    mu = bg_rate * dt; p = poisson_sf(n_obs, mu)
    return dict(mu=mu, p_value=p, sigma_equiv=norm_isf(p), simple=(n_obs - mu) / math.sqrt(mu))

def accidental_rate(r1, r2, window_s): return 2 * window_s * r1 * r2
def deadtime_true_rate(m, tau, paralyzable=False):
    if not paralyzable: return m / (1 - m * tau)
    n = m
    for _ in range(100): n = m * math.exp(n * tau)
    return n

# ------------------------------------------------------------ ML metrics
def prf(tp, fp, fn, tn=None):
    p = tp / (tp + fp) if tp + fp else 0; r = tp / (tp + fn) if tp + fn else 0
    d = dict(precision=p, recall=r, f1=2 * p * r / (p + r) if p + r else 0)
    if tn is not None: d.update(fpr=fp / (fp + tn), accuracy=(tp + tn) / (tp + fp + fn + tn))
    return d

def auc(scores_pos, scores_neg):
    """ROC-AUC = P(score_pos > score_neg) (Mann–Whitney), ties count 0.5."""
    s = sum((a > b) + 0.5 * (a == b) for a in scores_pos for b in scores_neg)
    return s / (len(scores_pos) * len(scores_neg))

# ------------------------------------------------------------ calc (S8)
C_KMS = 299792.458
def light_time(km): return km / C_KMS                                  # s
def download_time(n_bytes, bps): return n_bytes * 8 / bps               # s
def adc_lsb(v_range, bits): return v_range / 2 ** bits                  # V; quant noise = lsb/sqrt(12)
def fspl_db(km, mhz): return 20 * math.log10(km) + 20 * math.log10(mhz) + 32.44
def db(x): return 10 * math.log10(x)

# ------------------------------------------------------------ GNC (S12) quaternion scalar-first [w,x,y,z]
MU_E, R_E, MU_M, R_M = 398600.4418, 6378.137, 4902.800, 1737.4
def q_norm(q): n = math.sqrt(sum(c * c for c in q)); return [c / n for c in q]
def q_mul(a, b):
    w1, x1, y1, z1 = a; w2, x2, y2, z2 = b
    return [w1*w2-x1*x2-y1*y2-z1*z2, w1*x2+x1*w2+y1*z2-z1*y2, w1*y2-x1*z2+y1*w2+z1*x2, w1*z2+x1*y2-y1*x2+z1*w2]
def q_conj(q): return [q[0], -q[1], -q[2], -q[3]]
def q_angle_deg(a, b):
    d = abs(sum(x * y for x, y in zip(q_norm(a), q_norm(b)))); return math.degrees(2 * math.acos(min(1.0, d)))
def q_to_euler_zyx(q):
    w, x, y, z = q_norm(q)
    return dict(yaw=math.degrees(math.atan2(2*(w*z+x*y), 1-2*(y*y+z*z))),
                pitch=math.degrees(math.asin(max(-1, min(1, 2*(w*y-z*x))))),
                roll=math.degrees(math.atan2(2*(w*x+y*z), 1-2*(x*x+y*y))))
def q_from_axis_angle(axis, deg):
    n = math.sqrt(sum(a*a for a in axis)); h = math.radians(deg) / 2
    return [math.cos(h)] + [a / n * math.sin(h) for a in axis]
def orbit_period_s(a_km, mu=MU_E): return 2 * math.pi * math.sqrt(a_km ** 3 / mu)
def v_circ(r_km, mu=MU_E): return math.sqrt(mu / r_km)
def hohmann(r1, r2, mu=MU_E):
    dv1 = math.sqrt(mu/r1) * (math.sqrt(2*r2/(r1+r2)) - 1); dv2 = math.sqrt(mu/r2) * (1 - math.sqrt(2*r1/(r1+r2)))
    return dict(dv1=dv1, dv2=dv2, total=dv1 + dv2, t_transfer_s=math.pi * math.sqrt(((r1+r2)/2) ** 3 / mu))

# ------------------------------------------------------------ period finding (S2/S11)
def _solve3(A, y):
    """Gaussian elimination for 3x3."""
    M = [row[:] + [v] for row, v in zip(A, y)]
    for c in range(3):
        p = max(range(c, 3), key=lambda r: abs(M[r][c])); M[c], M[p] = M[p], M[c]
        if abs(M[c][c]) < 1e-300: return None
        for r in range(3):
            if r != c:
                f = M[r][c] / M[c][c]; M[r] = [u - f * v for u, v in zip(M[r], M[c])]
    return [M[i][3] / M[i][i] for i in range(3)]

def _sine_fit_power(y, t, f):
    """Floating-mean sinusoid least squares (generalised Lomb-Scargle): returns RSS reduction."""
    w = 2 * math.pi * f; c = [math.cos(w * ti) for ti in t]; s = [math.sin(w * ti) for ti in t]; n = len(t)
    A = [[sum(a*a for a in c), sum(a*b for a, b in zip(c, s)), sum(c)],
         [0, sum(b*b for b in s), sum(s)], [0, 0, n]]
    A[1][0] = A[0][1]; A[2][0] = A[0][2]; A[2][1] = A[1][2]
    rhs = [sum(a*v for a, v in zip(c, y)), sum(b*v for b, v in zip(s, y)), sum(y)]
    sol = _solve3(A, rhs)
    return 0.0 if sol is None else sum(p * q for p, q in zip(sol, rhs))

def dominant_period(x, dt=1.0, pmin=None, pmax=None, n=1500, t=None):
    """Generalised Lomb-Scargle (floating mean sine fit) over a frequency grid + local refine.
    Works for uneven sampling (pass t). O(N*n): ~2000 points x 1500 trials ~ 5-10 s in pure Python."""
    t = t or [i * dt for i in range(len(x))]; m = st.fmean(x); y = [v - m for v in x]; T = t[-1] - t[0]
    fmin = 1 / (pmax or T); fmax = 1 / (pmin or 2 * dt)
    grid = [fmin + (fmax - fmin) * j / (n - 1) for j in range(n)]
    best = max(((_sine_fit_power(y, t, f), f) for f in grid))
    df = (fmax - fmin) / (n - 1); lo, hi = max(best[1] - df, 1e-12), best[1] + df
    for _ in range(40):  # golden-section refine
        a = hi - (hi - lo) * 0.618; b = lo + (hi - lo) * 0.618
        if _sine_fit_power(y, t, a) > _sine_fit_power(y, t, b): hi = b
        else: lo = a
    f = (lo + hi) / 2; return dict(period=1 / f, freq=f)

# ============================================================ drill-kit mirrors (19 Dec, stdlib versions of calc_kit,
# design_kit, sql_kit, stream_kit, pulse_kit, ai_edge_kit, tmkit R7 helpers). Same signatures as the kits.
K_DB = -228.6
MASS = {'p': (938.272, 1), 'alpha': (3727.379, 2), 'e': (0.51100, 1), 'd': (1875.613, 1), 'he3': (2808.391, 2)}

def fspl_db_hz(f_Hz, d_km):                       # calc_kit.fspl_db signature (lite.fspl_db takes km, MHz)
    lam = C_KMS * 1e3 / f_Hz; return 20 * math.log10(4 * math.pi * d_km * 1e3 / lam)
def dish_gain_dbi(d_m, f_Hz, eff=0.6):
    lam = C_KMS * 1e3 / f_Hz; return db(eff * (math.pi * d_m / lam) ** 2)
def link_budget(P_W, Gt_dBi, f_Hz, d_km, dish_m=None, Gr_dBi=None, Tsys_K=100, losses_dB=3.0,
                ebn0_req_dB=2.5, margin_dB=3.0, rate_bps=None, eff=0.6):
    """C/N0 = EIRP - FSPL - losses + G/T - k ; R_max for Eb/N0_req + margin; margin at rate_bps."""
    Gr = Gr_dBi if Gr_dBi is not None else dish_gain_dbi(dish_m, f_Hz, eff)
    L = fspl_db_hz(f_Hz, d_km); eirp = db(P_W) + Gt_dBi; gt = Gr - db(Tsys_K); cn0 = eirp - L - losses_dB + gt - K_DB
    out = dict(EIRP_dBW=eirp, FSPL_dB=L, Gr_dBi=Gr, G_T_dBK=gt, CN0_dBHz=cn0, R_max_bps=10 ** ((cn0 - ebn0_req_dB - margin_dB) / 10))
    if rate_bps: out['EbN0_dB'] = cn0 - db(rate_bps); out['margin_dB'] = out['EbN0_dB'] - ebn0_req_dB
    return {k: round(v, 3) for k, v in out.items()}
def rigidity(T_MeV, particle='p'):
    m, Z = MASS[particle]; pc = math.sqrt(T_MeV ** 2 + 2 * T_MeV * m)
    return dict(pc_MeV=pc, R_GV=pc / Z / 1000, beta=pc / (T_MeV + m), gamma=1 + T_MeV / m)
def bethe_si(T_MeV, particle='p', thickness_um=300, material='Si'):
    ZA, I, rho = {'Si': (14 / 28.0855, 173e-6, 2.33), 'BGO': (0.4207, 534.1e-6, 7.13)}[material]
    m, z = MASS[particle]; me = 0.51100; K = 0.307075
    g = 1 + T_MeV / m; b2 = 1 - 1 / g ** 2; Tmax = 2 * me * b2 * g ** 2 / (1 + 2 * g * me / m + (me / m) ** 2)
    S = K * z ** 2 * ZA / b2 * (0.5 * math.log(2 * me * b2 * g ** 2 * Tmax / I ** 2) - b2)
    return dict(S_MeVcm2_g=S, dEdx_MeV_cm=S * rho, dE_keV=S * rho * thickness_um * 1e-4 * 1e3)
def geometric_factor(r1_cm, r2_cm, l_cm):
    a = r1_cm ** 2 + r2_cm ** 2 + l_cm ** 2; return 0.5 * math.pi ** 2 * (a - math.sqrt(a * a - 4 * r1_cm ** 2 * r2_cm ** 2))
def _lambertw0(x):
    w = 0.0 if x > -0.3 else -0.5
    for _ in range(100): e = math.exp(w); w -= (w * e - x) / (e * (w + 1))
    return w
def dead_time(m_cps, tau_s, shaping_s=None):
    n_np = m_cps / (1 - m_cps * tau_s); n_p = -_lambertw0(-m_cps * tau_s) / tau_s
    out = dict(true_nonparalyzable=n_np, true_paralyzable=n_p, live_fraction=m_cps / n_np)
    if shaping_s: out['pileup_prob'] = 1 - math.exp(-2 * n_np * shaping_s)
    return out
def simulate_dead_time(t_s, tau_s, paralyzable=False):
    keep, dead = [], -float('inf')
    for x in t_s:
        if x >= dead: keep.append(x); dead = x + tau_s
        elif paralyzable: dead = x + tau_s
    return keep
def counting_time(S_cps, B_cps, rel_precision=0.05, bg_known=False):
    return (S_cps + (1 if bg_known else 2) * B_cps) / (rel_precision * S_cps) ** 2
def data_volume(rate_bps, seconds, compression=1.0, overhead=0.0):
    b = rate_bps * seconds / compression * (1 + overhead) / 8; return dict(MB=b / 1e6, GB=b / 1e9)
def doppler_hz(f_Hz, v_radial_km_s): return f_Hz * v_radial_km_s / C_KMS
def adc_bits(full_scale, step): return math.ceil(math.log2(full_scale / step))
def visibility_hours(lat_deg, dec_deg, mask_deg=10.0, sidereal_h=24.84):
    la, d, e = map(math.radians, (lat_deg, dec_deg, mask_deg)); c = (math.sin(e) - math.sin(la) * math.sin(d)) / (math.cos(la) * math.cos(d))
    return 2 * math.degrees(math.acos(max(-1, min(1, c)))) / 360 * sidereal_h
def rocket_propellant(m0_kg, dv_m_s, isp_s): return m0_kg * (1 - math.exp(-dv_m_s / (isp_s * 9.80665)))
def false_alarm_threshold(per_day, channels=1, fs_hz=1.0, persist=1):
    """Two-sided Gaussian k-sigma for a false-alarm budget per day; persist = n consecutive exceedances."""
    p = per_day / (86400 * fs_hz * channels); return norm_isf(p ** (1 / persist) / 2)
def n_of_m(flags, n=3, m=5):
    out, c = [], 0
    for i, f in enumerate(flags):
        c += bool(f) - (bool(flags[i - m]) if i >= m else 0); out.append(c >= n)
    return out
def n_of_m_fa_prob(p, n, m):
    return sum(math.comb(m, k) * p ** k * (1 - p) ** (m - k) for k in range(n, m + 1))
def kalman1d(z, q=1e-4, r=0.25, x0=None, p0=1.0, gate=None):
    x = st.median([v for v in z[:20] if v == v]) if x0 is None else x0; P = p0; xs, Ps, rej = [], [], []   # robust start (mirrors tmkit fix)
    for zi in z:
        P += q; S = P + r; inn = zi - x; bad = zi != zi or (gate is not None and abs(inn) > gate * math.sqrt(S))
        rej.append(bad and zi == zi)
        if not bad: K = P / S; x += K * inn; P *= (1 - K)
        xs.append(x); Ps.append(P)
    return xs, Ps, rej
def xcorr_lag(x, y, max_lag=None, diff=False):
    a, b = list(x), list(y)
    if diff: a = [a[i+1] - a[i] for i in range(len(a) - 1)]; b = [b[i+1] - b[i] for i in range(len(b) - 1)]
    def z(v): m = st.fmean(v); s = st.pstdev(v) or 1; return [(u - m) / s for u in v]
    a, b = z(a), z(b); n = len(a); max_lag = max_lag or n // 4
    c = [sum(a[i] * b[i + L] for i in range(n - L)) / (n - L) for L in range(max_lag + 1)]
    return max(range(len(c)), key=c.__getitem__)
def mlp_budget(layers, clock_hz=100e6, mac_per_cycle=1.0, bytes_per_w=1, act_bytes=1):
    params = sum(a * b + b for a, b in zip(layers[:-1], layers[1:])); macs = sum(a * b for a, b in zip(layers[:-1], layers[1:]))
    return dict(params=params, macs=macs, weight_bytes=params * bytes_per_w, act_bytes=2 * max(layers) * act_bytes,
                latency_us=macs / mac_per_cycle / clock_hz * 1e6)
def quantize_int8(W):
    """Symmetric per-tensor int8: scale = max|W|/127. W = list of lists. Returns (Wq, scale)."""
    mx = max(abs(v) for row in W for v in row) or 1.0; sc = mx / 127
    return [[max(-127, min(127, round(v / sc))) for v in row] for row in W], sc
def store_forward(gen_bps, passes_per_day, pass_min, downlink_bps, missed_passes=1, margin=2.0,
                  ground_outage_h=0.0, light_time_s=1.3, ground_proc_s=60):
    """Same model as design_kit.store_forward; returns dict (MB, h)."""
    day = 86400; pass_s = pass_min * 60; gap = day / passes_per_day - pass_s
    onboard = gen_bps * (gap + pass_s) * (missed_passes + 1) * margin / 8
    return dict(onboard_MB=onboard / 1e6, per_pass_MB=gen_bps * (gap + pass_s) / 8e6, pass_capacity_MB=downlink_bps * pass_s / 8e6,
                drain_ok=gen_bps * (day / passes_per_day) <= downlink_bps * pass_s, max_gap_h=gap / 3600,
                alarm_latency_h=(gap + light_time_s + ground_proc_s) / 3600,
                ground_queue_MB=min(downlink_bps * min(ground_outage_h * 3600, pass_s), gen_bps * (gap + pass_s)) / 8e6)
def fmea(rows, top=None):
    """rows: (component, failure_mode, effect, S, O, D, detection, mitigation). Markdown table sorted by RPN."""
    out = sorted(((r[3] * r[4] * r[5],) + tuple(r) for r in rows), key=lambda x: -x[0])[:top]
    lines = ['| # | component | failure mode | effect | S | O | D | RPN | detection | mitigation |', '|---|---|---|---|---|---|---|---|---|---|']
    for i, (rpn, c, m, e, s, o, d, det, mit) in enumerate(out, 1): lines.append(f'| {i} | {c} | {m} | {e} | {s} | {o} | {d} | **{rpn}** | {det} | {mit} |')
    return '\n'.join(lines)
def retention(channels, rate_hz, years, bytes_per_row=24, tiers=(('raw', 1, 90), ('1min', 60, 730), ('1h', 3600, None)), rollup_row_bytes=40):
    out = {}
    for name, step, keep in tiers:
        days = keep if keep else years * 365.25; rows = channels * days * 86400 / (step if name != 'raw' else 1 / rate_hz)
        out[name] = rows * (bytes_per_row if name == 'raw' else rollup_row_bytes) / 1e9
    out['total'] = sum(out.values()); out['raw_all_years_no_retention'] = channels * rate_hz * 86400 * 365.25 * years * bytes_per_row / 1e9
    return out
def minmax_decimate(t, y, max_points=2000):
    n = len(y)
    if n <= max_points: return list(t), list(y)
    nb = max_points // 2; step = n / nb; ot, oy = [], []
    for b in range(nb):
        seg = range(int(b * step), int((b + 1) * step)); imin = min(seg, key=y.__getitem__); imax = max(seg, key=y.__getitem__)
        for i in sorted({imin, imax}): ot.append(t[i]); oy.append(y[i])
    return ot, oy
def trapezoid(x, k, m, tau):
    """Jordanov trapezoid with pole-zero correction (same recursion as pulse_kit). Height ~ amplitude."""
    n = len(x); l = k + m; d = lambda i, j: x[j - i] if j - i >= 0 else 0.0
    p = r = s = 0.0; out = []
    for j in range(n):
        dkl = x[j] - d(k, j) - d(l, j) + d(k + l, j); p += dkl; r = p + tau * dkl; s += r; out.append(s / (tau * k))
    return out

# ---- R9-R13 mirrors (pipeline_kit time, gnc_kit triad/eclipse, design_kit budgets)
def cuc_decode(b, coarse=4, fine=2):
    return int.from_bytes(b[:coarse], "big") + int.from_bytes(b[coarse:coarse + fine], "big") / 256 ** fine
def cuc_encode(t, coarse=4, fine=2):
    c = int(t); f = int(round((t - c) * 256 ** fine))
    if f == 256 ** fine: c, f = c + 1, 0
    return c.to_bytes(coarse, "big") + f.to_bytes(fine, "big")
def time_correlate(obt, ert, light_time=0.0, n_bins=20):
    """OBT -> UTC: delays only ADD, so fit the lower envelope min(ERT-OBT) per OBT bin. Returns a, drift_ppm, fn."""
    e = [x - light_time for x in ert]; lo, hi = min(obt), max(obt) + 1e-9; w = (hi - lo) / n_bins; xs, ys = [], []
    for k in range(n_bins):
        idx = [i for i, o in enumerate(obt) if lo + k * w <= o < lo + (k + 1) * w]
        if idx: j = min(idx, key=lambda i: e[i] - obt[i]); xs.append(obt[j]); ys.append(e[j])
    b, a, _ = linfit(xs, ys); return dict(a=a, drift_ppm=(b - 1) * 1e6, fn=lambda o: a + b * o)
def obt_epochs(obt, ert, max_back=1.0, max_jump=None):
    e = [0]
    for i in range(1, len(obt)):
        back = obt[i] < obt[i-1] - max_back; jump = max_jump is not None and (obt[i] - obt[i-1]) > (ert[i] - ert[i-1]) + max_jump
        e.append(e[-1] + (back or jump))
    return e
def eclipse_max_minutes(alt_km, R=R_M, mu=MU_M):
    """(period min, longest shadow min at beta=0, beta* deg above which no eclipse); cylindrical shadow."""
    T = orbit_period_s(R + alt_km, mu); beta_star = math.degrees(math.asin(R / (R + alt_km)))
    return T / 60, T / 60 * beta_star / 180, beta_star
def _cross(a, b): return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
def _unit(a): n = math.sqrt(sum(c*c for c in a)); return [c / n for c in a]
def q_from_dcm(R):
    tr = R[0][0] + R[1][1] + R[2][2]; c = [tr, R[0][0], R[1][1], R[2][2]]; i = c.index(max(c))
    if i == 0: w = .5*math.sqrt(1+tr); x = (R[2][1]-R[1][2])/(4*w); y = (R[0][2]-R[2][0])/(4*w); z = (R[1][0]-R[0][1])/(4*w)
    elif i == 1: x = .5*math.sqrt(1+2*R[0][0]-tr); w = (R[2][1]-R[1][2])/(4*x); y = (R[0][1]+R[1][0])/(4*x); z = (R[0][2]+R[2][0])/(4*x)
    elif i == 2: y = .5*math.sqrt(1+2*R[1][1]-tr); w = (R[0][2]-R[2][0])/(4*y); x = (R[0][1]+R[1][0])/(4*y); z = (R[1][2]+R[2][1])/(4*y)
    else: z = .5*math.sqrt(1+2*R[2][2]-tr); w = (R[1][0]-R[0][1])/(4*z); x = (R[0][2]+R[2][0])/(4*z); y = (R[1][2]+R[2][1])/(4*z)
    q = [w, x, y, z]; return q_norm(q if w >= 0 else [-v for v in q])
def triad(b1, b2, r1, r2):
    """Body vectors b1 (primary, exact) + b2 (secondary) and reference directions r1, r2 -> q (body->ref), scalar first."""
    def frame(a, b):
        a = _unit(a); c = _unit(_cross(a, b)); return [a, c, _cross(a, c)]   # columns
    Fr, Fb = frame(r1, r2), frame(b1, b2)
    R = [[sum(Fr[k][i] * Fb[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return q_from_dcm(R)
def event_budget(rate_hz, ch_hit, bytes_hit=3, hdr=14, hk_bps=200, overhead=1.15):
    return (rate_hz * (hdr + ch_hit * bytes_hit) * 8 + hk_bps) * overhead
def backlog_drain(gen_per_day, capacity_per_day, outage_days, burst_factor=1.0, burst_days=0.0):
    backlog = gen_per_day * outage_days + gen_per_day * (burst_factor - 1) * burst_days; spare = capacity_per_day - gen_per_day
    return dict(backlog=backlog, spare_per_day=spare, drain_days=(backlog / spare if spare > 0 else float('inf')))

# ---- R15-R21 mirrors (gnc slew/wheel, ai_edge psi, tmkit poisson_cusum, pulse_kit calib_fit/energy_unc)
def slew_time_bang_bang(angle_deg, I_kgm2, torque_Nm, w_max_rad_s=None):
    th = math.radians(angle_deg); t = 2 * math.sqrt(th * I_kgm2 / torque_Nm); w_peak = torque_Nm / I_kgm2 * t / 2
    if w_max_rad_s and w_peak > w_max_rad_s: t = th / w_max_rad_s + w_max_rad_s * I_kgm2 / torque_Nm
    return t
def wheel_saturation_time(h_max_Nms, secular_torque_Nm): return h_max_Nms / abs(secular_torque_Nm)
def psi(ref, cur, bins=10):
    """Population Stability Index on quantile bins of ref (<0.1 stable, 0.1-0.25 watch, >0.25 shift)."""
    r = sorted(ref); n = len(r)
    def q(p):  # numpy linear quantile
        h = (n - 1) * p; i = int(math.floor(h)); return r[i] if i >= n - 1 else r[i] + (h - i) * (r[i + 1] - r[i])
    e = sorted(set(q(i / bins) for i in range(bins + 1))); e[0], e[-1] = -float('inf'), float('inf')
    def hist(v):
        c = [0] * (len(e) - 1)
        for x in v:
            for j in range(len(e) - 1):
                if e[j] <= x < e[j + 1] or (j == len(e) - 2 and x == e[-1]): c[j] += 1; break
        return c
    P = [c / len(ref) + 1e-6 for c in hist(ref)]; Q = [c / len(cur) + 1e-6 for c in hist(cur)]
    return sum((b - a) * math.log(b / a) for a, b in zip(P, Q))
def poisson_cusum(counts, lam0, lam1, h=5.0, dt=1.0):
    """Poisson LLR CUSUM for rate lam0 -> lam1. Returns (first alarm index or -1, S list)."""
    s, S, first = 0.0, [], -1
    for i, n in enumerate(counts):
        s = max(0.0, s + n * math.log(lam1 / lam0) - (lam1 - lam0) * dt); S.append(s)
        if first < 0 and s > h: first = i
    return first, S
def _inv(A):
    n = len(A); M = [row[:] + [float(i == j) for j in range(n)] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c])); M[c], M[p] = M[p], M[c]; d = M[c][c]; M[c] = [v / d for v in M[c]]
        for r in range(n):
            if r != c: f = M[r][c]; M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    return [row[n:] for row in M]
def _wpolyfit(x, y, deg, w):
    """Weighted LS, coeffs highest power first; cov unscaled = (J^T W^2 J)^-1 (numpy polyfit w=1/sigma)."""
    J = [[xi ** k for k in range(deg, -1, -1)] for xi in x]; m = deg + 1
    A = [[sum(w[i] ** 2 * J[i][a] * J[i][b] for i in range(len(x))) for b in range(m)] for a in range(m)]
    rhs = [sum(w[i] ** 2 * J[i][a] * y[i] for i in range(len(x))) for a in range(m)]; C = _inv(A)
    return [sum(C[a][b] * rhs[b] for b in range(m)) for a in range(m)], C
def _polyval(c, x): return sum(ci * x ** (len(c) - 1 - k) for k, ci in enumerate(c))
def _polyder_val(c, x): d = len(c) - 1; return sum(ci * (d - k) * x ** (d - k - 1) for k, ci in enumerate(c) if d - k > 0)
def calib_fit(adc, E, sig_adc, deg=1):
    """Effective-variance weighted fit E(ADC). Returns coeffs (high first), cov, chi2, dof, AIC (same as pulse_kit)."""
    c, _ = _wpolyfit(adc, E, deg, [1.0] * len(adc))
    for _ in range(3):
        sE = [abs(_polyder_val(c, a)) * s for a, s in zip(adc, sig_adc)]; c, C = _wpolyfit(adc, E, deg, [1 / v for v in sE])
    chi2 = sum(((e - _polyval(c, a)) / v) ** 2 for a, e, v in zip(adc, E, sE)); dof = len(adc) - (deg + 1)
    return c, C, chi2, dof, chi2 + 2 * (deg + 1)
def energy_unc(c, C, adc):
    J = [adc ** k for k in range(len(c) - 1, -1, -1)]
    return math.sqrt(sum(J[i] * C[i][j] * J[j] for i in range(len(c)) for j in range(len(c))))

if __name__ == "__main__":
    print(__doc__); print("functions:", ", ".join(k for k, v in dict(globals()).items() if callable(v) and not k.startswith("_") and v.__module__ == "__main__"))
