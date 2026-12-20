"""gnc_kit.py — attitude + orbit basics for exam (numpy/scipy/matplotlib only)."""
import numpy as np
MU_E, R_E = 398600.4418, 6378.137      # km^3/s^2, km
MU_M, R_M = 4902.800, 1737.4           # Moon

# ---- quaternions: q = [w, x, y, z], scalar first, Hamilton convention ----
def q_norm(q): q=np.asarray(q,float); return q/np.linalg.norm(q)
def q_mul(a,b):
    w1,x1,y1,z1=a; w2,x2,y2,z2=b
    return np.array([w1*w2-x1*x2-y1*y2-z1*z2, w1*x2+x1*w2+y1*z2-z1*y2,
                     w1*y2-x1*z2+y1*w2+z1*x2, w1*z2+x1*y2-y1*x2+z1*w2])
def q_conj(q): return np.array([q[0],-q[1],-q[2],-q[3]])
def q_from_axis_angle(axis,deg):
    a=np.asarray(axis,float); a/=np.linalg.norm(a); h=np.radians(deg)/2
    return np.r_[np.cos(h), np.sin(h)*a]
def q_rotate(q,v):  # active rotation of vector v by q
    return q_mul(q_mul(q,np.r_[0,v]),q_conj(q))[1:]
def q_to_dcm(q):
    w,x,y,z=q_norm(q)
    return np.array([[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],
                     [2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],
                     [2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]])
def q_to_euler_zyx(q):  # yaw,pitch,roll deg (aerospace 3-2-1)
    w,x,y,z=q_norm(q)
    roll=np.arctan2(2*(w*x+y*z),1-2*(x*x+y*y))
    pitch=np.arcsin(np.clip(2*(w*y-z*x),-1,1))
    yaw=np.arctan2(2*(w*z+x*y),1-2*(y*y+z*z))
    return np.degrees([yaw,pitch,roll])
def q_angle_between(a,b):  # pointing error deg
    d=abs(np.dot(q_norm(a),q_norm(b))); return np.degrees(2*np.arccos(np.clip(d,-1,1)))
def q_slerp(a,b,t):
    a,b=q_norm(a),q_norm(b); d=np.dot(a,b)
    if d<0: b,d=-b,-d
    if d>0.9995: return q_norm(a+t*(b-a))
    th=np.arccos(d); return (np.sin((1-t)*th)*a+np.sin(t*th)*b)/np.sin(th)
def q_propagate(q,omega_body,dt):  # omega rad/s body frame, constant over dt
    w=np.linalg.norm(omega_body)
    if w<1e-12: return q
    dq=np.r_[np.cos(w*dt/2), np.sin(w*dt/2)*np.asarray(omega_body)/w]
    return q_norm(q_mul(q,dq))

# ---- orbits ----
def period(a_km,mu=MU_E): return 2*np.pi*np.sqrt(a_km**3/mu)
def v_circ(r_km,mu=MU_E): return np.sqrt(mu/r_km)
def hohmann(r1,r2,mu=MU_E):
    a=(r1+r2)/2; dv1=np.sqrt(mu/r1)*(np.sqrt(2*r2/(r1+r2))-1)
    dv2=np.sqrt(mu/r2)*(1-np.sqrt(2*r1/(r1+r2))); return dv1,dv2,np.pi*np.sqrt(a**3/mu)
def kepler_E(M,e,tol=1e-12):
    E=M if e<0.8 else np.pi
    for _ in range(50):
        dE=(E-e*np.sin(E)-M)/(1-e*np.cos(E)); E-=dE
        if abs(dE)<tol: break
    return E
def coe2rv(a,e,i,raan,argp,nu,mu=MU_E):  # angles deg -> r,v ECI km, km/s
    i,raan,argp,nu=np.radians([i,raan,argp,nu]); p=a*(1-e*e)
    r_pf=p/(1+e*np.cos(nu))*np.array([np.cos(nu),np.sin(nu),0])
    v_pf=np.sqrt(mu/p)*np.array([-np.sin(nu),e+np.cos(nu),0])
    cO,sO,ci,si,cw,sw=np.cos(raan),np.sin(raan),np.cos(i),np.sin(i),np.cos(argp),np.sin(argp)
    R=np.array([[cO*cw-sO*sw*ci,-cO*sw-sO*cw*ci,sO*si],
                [sO*cw+cO*sw*ci,-sO*sw+cO*cw*ci,-cO*si],
                [sw*si,cw*si,ci]])
    return R@r_pf, R@v_pf
def propagate(r0,v0,t_end,dt=10,mu=MU_E,J2=False):
    from scipy.integrate import solve_ivp
    def f(t,y):
        r=y[:3]; rn=np.linalg.norm(r); a=-mu*r/rn**3
        if J2:
            j2=1.08263e-3; z2=(r[2]/rn)**2; k=1.5*j2*mu*R_E**2/rn**5
            a=a+k*r*np.array([5*z2-1,5*z2-1,5*z2-3])
        return np.r_[y[3:],a]
    t=np.append(np.arange(0,t_end,dt),t_end)
    s=solve_ivp(f,(0,t_end),np.r_[r0,v0],t_eval=t,rtol=1e-10,atol=1e-10)
    return s.t,s.y[:3].T,s.y[3:].T
def ground_track(t,r,gmst0=0.0):
    we=7.2921159e-5; lon=np.degrees(np.arctan2(r[:,1],r[:,0])-we*t-gmst0)
    lat=np.degrees(np.arcsin(r[:,2]/np.linalg.norm(r,axis=1)))
    return lat,(lon+180)%360-180
def eclipse_cyl(r,sun_unit,R=R_E):  # cylindrical shadow, True = in shadow
    s=np.asarray(sun_unit)/np.linalg.norm(sun_unit); proj=r@s
    perp=np.linalg.norm(r-np.outer(proj,s),axis=1); return (proj<0)&(perp<R)
def beta_eclipse_fraction(alt,beta_deg,R=R_E):  # circular orbit eclipse fraction
    r=R+alt; b=np.radians(beta_deg); x=np.sqrt(alt*alt+2*R*alt)/(r*np.cos(b))
    return 0.0 if abs(x)>=1 or np.cos(b)==0 else np.degrees(np.arccos(x))/180
def plot_orbit_3d(r,R=R_E,save=None,title='orbit'):
    import matplotlib.pyplot as plt
    fig=plt.figure(figsize=(6,6)); ax=fig.add_subplot(projection='3d')
    u,v=np.mgrid[0:2*np.pi:30j,0:np.pi:15j]
    ax.plot_wireframe(R*np.cos(u)*np.sin(v),R*np.sin(u)*np.sin(v),R*np.cos(v),lw=.3,color='gray')
    ax.plot(*r.T,lw=1); ax.set_box_aspect([1,1,1]); ax.set_title(title)
    ax.set_xlabel('x km'); ax.set_ylabel('y km'); ax.set_zlabel('z km')
    if save: fig.savefig(save,dpi=110,bbox_inches='tight')
    return fig

if __name__=='__main__':
    q=q_from_axis_angle([0,0,1],90); print('rot x->',np.round(q_rotate(q,[1,0,0]),6))
    print('dcm@x',np.round(q_to_dcm(q)@[1,0,0],6))
    q2=q_mul(q_from_axis_angle([0,0,1],30),q_mul(q_from_axis_angle([0,1,0],20),q_from_axis_angle([1,0,0],10)))
    print('euler zyx',np.round(q_to_euler_zyx(q2),6))
    print('angle',round(q_angle_between(q,q_from_axis_angle([0,0,1],80)),6))
    qp=np.array([1,0,0,0.]);
    for _ in range(100): qp=q_propagate(qp,[0,0,np.radians(0.9)],1)
    print('prop 100s at .9deg/s ->',np.round(q_to_euler_zyx(qp),6))
    print('slerp half',np.round(q_to_euler_zyx(q_slerp([1,0,0,0],q,.5)),6))
    print('LEO 500 km T min',round(period(R_E+500)/60,2),'v',round(v_circ(R_E+500),3))
    print('Moon 200 km T min',round(period(R_M+200,MU_M)/60,2),'v',round(v_circ(R_M+200,MU_M),3))
    print('GEO a km', round((MU_E*(86164.0905/2/np.pi)**2)**(1/3),1))
    dv1,dv2,tof=hohmann(R_E+300,42164); print('Hohmann LEO300->GEO dv',round(dv1,3),round(dv2,3),'tof h',round(tof/3600,2))
    print('Kepler E(M=1,e=.1)',round(kepler_E(1,0.1),6))
    r0,v0=coe2rv(R_E+550,0.001,97.6,0,0,0); print('r0',np.round(r0,2),'|v|',round(np.linalg.norm(v0),4))
    T=period(R_E+550); t,r,v=propagate(r0,v0,T,dt=10)
    print('closure km',round(np.linalg.norm(r[-1]-r0),3))
    E=np.linalg.norm(v,axis=1)**2/2-MU_E/np.linalg.norm(r,axis=1); print('energy drift',f'{np.ptp(E):.2e}')
    lat,lon=ground_track(t,r); print('max lat',round(lat.max(),2))
    sh=eclipse_cyl(r,[1,0,0]); print('eclipse frac (sun in orbit plane-ish)',round(sh.mean(),3),'analytic beta0',round(beta_eclipse_fraction(550,0),3))
    t2,r2,_=propagate(r0,v0,86400,dt=60,J2=True)
    h=np.cross(r2[-1],_[-1]); raan=np.degrees(np.arctan2(h[0],-h[1])); print('J2 RAAN drift deg/day',round(raan,3))
    plot_orbit_3d(r,save='orbit3d.png',title='SSO 550 km, 1 rev')

# ---- added drill round 10 (19 Dec): attitude from two vectors, lunar geometry helpers ----
def q_from_dcm(R):
    """Inverse of q_to_dcm (Shepperd, robust). Returns scalar-first q with w >= 0."""
    R = np.asarray(R, float); tr = np.trace(R)
    cands = [tr, R[0,0], R[1,1], R[2,2]]; i = int(np.argmax(cands))
    if i == 0:
        w = 0.5*np.sqrt(1+tr); x=(R[2,1]-R[1,2])/(4*w); y=(R[0,2]-R[2,0])/(4*w); z=(R[1,0]-R[0,1])/(4*w)
    elif i == 1:
        x = 0.5*np.sqrt(1+2*R[0,0]-tr); w=(R[2,1]-R[1,2])/(4*x); y=(R[0,1]+R[1,0])/(4*x); z=(R[0,2]+R[2,0])/(4*x)
    elif i == 2:
        y = 0.5*np.sqrt(1+2*R[1,1]-tr); w=(R[0,2]-R[2,0])/(4*y); x=(R[0,1]+R[1,0])/(4*y); z=(R[1,2]+R[2,1])/(4*y)
    else:
        z = 0.5*np.sqrt(1+2*R[2,2]-tr); w=(R[1,0]-R[0,1])/(4*z); x=(R[0,2]+R[2,0])/(4*z); y=(R[1,2]+R[2,1])/(4*z)
    q = np.array([w,x,y,z]); return q_norm(q if w >= 0 else -q)

def triad(b1, b2, r1, r2):
    """TRIAD: body vectors b1 (primary, exact), b2 (secondary, best effort) and their reference-frame directions r1, r2.
    Returns q such that q_rotate(q, b) = r (body -> reference). Primary = the more accurate / must-hold constraint."""
    def frame(a, b):
        a = np.asarray(a,float)/np.linalg.norm(a); c = np.cross(a, b); c /= np.linalg.norm(c)
        return np.column_stack([a, c, np.cross(a, c)])
    return q_from_dcm(frame(r1, r2) @ frame(b1, b2).T)

def eclipse_max_minutes(alt_km, R=R_M, mu=MU_M):
    """Longest shadow per orbit (beta = 0) and the |beta| above which there is no eclipse (cylindrical shadow)."""
    T = period(R+alt_km, mu); f = beta_eclipse_fraction(alt_km, 0.0, R)
    beta_star = np.degrees(np.arcsin(R/(R+alt_km)))
    return T/60, f*T/60, beta_star

# ---- added drill round 21 (19 Dec): lunar orbit with Earth third body + lunar J2, slews, wheels, Doppler ----
MU_EARTH_FOR_MOON, D_EM = 398600.4418, 384400.0      # km^3/s^2, mean Earth-Moon distance km
J2_MOON = 2.03e-4                                      # lunar J2 (approx, from memory; assumed)
def propagate_lunar(r0, v0, t_end, dt=60, third_body=True, j2=True, earth_dir0=(1, 0, 0), n_moon=2*np.pi/(27.32*86400)):
    """Moon-centred inertial frame. Earth moves on a circle (radius D_EM) in the x-y plane starting at earth_dir0.
    Third-body acc = mu_E (d/|d|^3 - rE/|rE|^3), d = rE - r. Returns t, r, v. Low-fidelity: ignores mascons (real LLO decays faster ‹U›)."""
    from scipy.integrate import solve_ivp
    e0 = np.asarray(earth_dir0, float) / np.linalg.norm(earth_dir0)
    def rE(t):
        c, s = np.cos(n_moon*t), np.sin(n_moon*t); R = np.array([[c,-s,0],[s,c,0],[0,0,1]]); return D_EM * (R @ e0)
    def f(t, y):
        r = y[:3]; rn = np.linalg.norm(r); a = -MU_M * r / rn**3
        if j2:
            z2 = (r[2]/rn)**2; k = 1.5*J2_MOON*MU_M*R_M**2/rn**5; a = a + k*r*np.array([5*z2-1, 5*z2-1, 5*z2-3])
        if third_body:
            e = rE(t); d = e - r; a = a + MU_EARTH_FOR_MOON * (d/np.linalg.norm(d)**3 - e/np.linalg.norm(e)**3)
        return np.r_[y[3:], a]
    t = np.append(np.arange(0, t_end, dt), t_end)
    s = solve_ivp(f, (0, t_end), np.r_[r0, v0], t_eval=t, rtol=1e-10, atol=1e-9, method='DOP853')
    return s.t, s.y[:3].T, s.y[3:].T

def periapsis_alt_series(t, r, R=R_M, period_s=None):
    """Min altitude per orbit (km)."""
    alt = np.linalg.norm(r, axis=1) - R
    if period_s is None: return alt.min()
    k = (t // period_s).astype(int); return np.array([alt[k == i].min() for i in np.unique(k)])

def slew_time_bang_bang(angle_deg, I_kgm2, torque_Nm, w_max_rad_s=None):
    """Rest-to-rest slew, max torque: accelerate half, decelerate half: t = 2 sqrt(theta I / T).
    If w_max limits (wheel/rate limit), use trapezoid: t = theta/w_max + w_max I / T."""
    th = np.radians(angle_deg); t = 2*np.sqrt(th*I_kgm2/torque_Nm); w_peak = torque_Nm/I_kgm2 * t/2
    if w_max_rad_s and w_peak > w_max_rad_s: t = th/w_max_rad_s + w_max_rad_s*I_kgm2/torque_Nm
    return t

def wheel_saturation_time(h_max_Nms, secular_torque_Nm):
    """Time for a constant (secular) disturbance torque to fill the wheel momentum capacity -> desaturation interval."""
    return h_max_Nms / abs(secular_torque_Nm)

def doppler_profile(f_Hz, v_sc_moon, r_sc_moon, earth_dir, v_moon_los=0.0):
    """One-way downlink Doppler (Hz) for each sample: range rate = v . (r_sc - r_earth) unit, Earth far -> ~ -v . earth_dir.
    v_moon_los: Moon's radial velocity relative to Earth (km/s, ~ +-0.05 from orbit eccentricity) added; Earth rotation ignored."""
    u = np.asarray(earth_dir, float) / np.linalg.norm(earth_dir)
    rr = -(np.asarray(v_sc_moon) @ u) + v_moon_los          # range rate km/s (positive = receding)
    return -f_Hz * rr / 299792.458, rr


# ---------------------------------------------------------------- drill R31 helpers
def body_blockage(alt_km, R=None):
    """Planet disk seen from altitude: half-angle (deg) and fraction of the full sky (4 pi) it blocks."""
    R = R_M if R is None else R; a = np.arcsin(R / (R + alt_km))
    return np.degrees(a), (1 - np.cos(a)) / 2

def cone_inside_disk(cone_half_deg, nadir_offset_deg, disk_half_deg):
    """True if an instrument cone pointed nadir_offset_deg from nadir lies entirely inside the planet disk."""
    return nadir_offset_deg + cone_half_deg <= disk_half_deg

def gyro_st_kalman(theta_true, gyro_rate, st_meas, dt, st_every, q_angle=1e-12, q_bias=1e-14, r_st=None):
    """1-axis attitude Kalman filter: state [angle, gyro bias]. Propagate with gyro (rate - bias) every dt,
    update with star tracker every st_every steps (r_st = variance rad^2). Returns (est angle, est bias).
    TUNE Q FROM SPECS: q_angle = (gyro noise rad/s * dt)^2, q_bias tiny (1e-20). Defaults mis-tuned -> bias 0.37 of
    true, 600" drift in a 10-min star-tracker outage (drill R31.2); tuned -> bias exact, 10"."""
    x = np.zeros(2); P = np.diag([1e-6, 1e-8]); F = np.array([[1, -dt], [0, 1]]); Q = np.diag([q_angle, q_bias])
    H = np.array([[1.0, 0.0]]); est = np.zeros(len(gyro_rate)); bias = np.zeros(len(gyro_rate)); x[0] = st_meas[0]
    for k in range(len(gyro_rate)):
        x = np.array([x[0] + (gyro_rate[k] - x[1]) * dt, x[1]]); P = F @ P @ F.T + Q
        if k % st_every == 0 and not np.isnan(st_meas[k]):
            S = H @ P @ H.T + r_st; K = P @ H.T / S; x = x + (K * (st_meas[k] - x[0])).ravel(); P = (np.eye(2) - K @ H) @ P
        est[k], bias[k] = x
    return est, bias

def pitch_angle(dir_body, q_body_to_inertial, b_inertial):
    """Particle pitch angle (deg) w.r.t. magnetic field: rotate arrival direction body->inertial with q, then
    angle to B. dir_body = direction the particle MOVES (if you have the look direction, negate it)."""
    v = q_rotate(q_body_to_inertial, np.asarray(dir_body, float)); b = np.asarray(b_inertial, float)
    c = np.dot(v, b) / (np.linalg.norm(v) * np.linalg.norm(b)); return float(np.degrees(np.arccos(np.clip(c, -1, 1))))


# ---------------------------------------------------------------- drill R41 helpers
def beta_series(days, inc_deg=90.0, raan0_deg=0.0, raan_rate_deg_day=0.0, eps_deg=1.54):
    """Sun beta angle of a lunar orbit over `days`: Sun direction rotates 360 deg/yr (~0.9856 deg/day) in the
    ecliptic; Moon equator tilted eps (1.54 deg) to the ecliptic (ignored precession). Orbit normal from inc/RAAN
    in the Moon equatorial frame. Returns beta in deg (array)."""
    d = np.arange(days); lam = np.radians(0.9856 * d); e = np.radians(eps_deg)
    s = np.stack([np.cos(lam), np.sin(lam) * np.cos(e), -np.sin(lam) * np.sin(e)], 1)   # Sun in Moon-equator frame
    i = np.radians(inc_deg); O = np.radians(raan0_deg + raan_rate_deg_day * d)
    h = np.stack([np.sin(i) * np.sin(O), -np.sin(i) * np.cos(O), np.full_like(O, np.cos(i))], 1)
    return np.degrees(np.arcsin(np.clip((s * h).sum(1), -1, 1)))

def pd_slew(angle_deg, I, kp, kd, tmax, dt=0.05, t_end=300):
    """Single-axis rigid body + reaction wheel PD: tau = clip(-kp*err - kd*rate, +-tmax). Returns t, theta(deg), tau."""
    n = int(t_end / dt); th = np.zeros(n); w = 0.0; x = 0.0; tg = np.radians(angle_deg); tau = np.zeros(n)
    for k in range(n):
        u = np.clip(-kp * (x - tg) - kd * w, -tmax, tmax); w += u / I * dt; x += w * dt; th[k] = x; tau[k] = u
    return np.arange(n) * dt, np.degrees(th), tau

def pd_gains(I, wn, zeta=0.7):
    """Second-order design: kp = I wn^2, kd = 2 zeta wn I; settling (2 %) ~ 4/(zeta wn); overshoot exp(-pi z/sqrt(1-z^2))."""
    return I * wn ** 2, 2 * zeta * wn * I, 4 / (zeta * wn), np.exp(-np.pi * zeta / np.sqrt(1 - zeta ** 2))

def panel_energy_factor(beta_deg, mode='fixed_orbit_normal_perp', n=720):
    """Orbit-averaged cos(sun incidence) on a solar panel over the SUNLIT part of the orbit (eclipse removed by caller).
    'body_fixed_zenith': panel normal = zenith (nadir-pointing s/c); 'one_axis': rotates about orbit normal to
    track the Sun -> cos(beta); 'two_axis': 1."""
    b = np.radians(beta_deg); u = np.linspace(0, 2 * np.pi, n, endpoint=False)
    sun = np.array([np.cos(b), 0, np.sin(b)])                     # orbit frame: x toward Sun's projection, z orbit normal
    if mode == 'one_axis': return float(np.cos(b))
    if mode == 'two_axis': return 1.0
    zen = np.stack([np.cos(u), np.sin(u), np.zeros_like(u)], 1); c = zen @ sun
    return float(np.mean(np.clip(c, 0, None)))


# ---------------------------------------------------------------- drill R51 helpers
def wahba_svd(b_list, r_list, w_list):
    """Optimal attitude from >= 2 weighted vector pairs (Wahba problem, Markley SVD method; same optimum as
    Davenport q-method / QUEST). B = sum w r b^T = U S V^T; R = U diag(1,1,det U det V) V^T maps body -> ref.
    Returns q with q_rotate(q, b) ~ r (same convention as triad()). Weights = 1/sigma^2."""
    B = sum(w * np.outer(r, b) for b, r, w in zip(b_list, r_list, w_list))
    U, S, Vt = np.linalg.svd(B); d = np.linalg.det(U) * np.linalg.det(Vt)
    return q_from_dcm(U @ np.diag([1, 1, d]) @ Vt)

def periapsis_raise_dv(r_apo, r_peri_old, r_peri_new, mu=None):
    """Single burn at apoapsis to change periapsis (vis-viva). Returns dv (m/s)."""
    mu = MU_M if mu is None else mu
    v = lambda ra, rp: np.sqrt(mu * (2 / ra - 2 / (ra + rp)))
    return abs(v(r_apo, r_peri_new) - v(r_apo, r_peri_old)) * 1000

def rocket_mass(dv_ms, m0_kg, isp_s):
    """Propellant for dv: m_p = m0 (1 - exp(-dv / (Isp g0)))."""
    return m0_kg * (1 - np.exp(-dv_ms / (isp_s * 9.80665)))

def gravity_gradient_torque(r_km, dI_kgm2, theta_deg=45.0, mu=None):
    """Max gravity-gradient torque about one axis: T = 3 mu / (2 r^3) * |Iz - Iy| * sin(2 theta) (SI units)."""
    mu = (MU_M if mu is None else mu) * 1e9; r = r_km * 1e3
    return 1.5 * mu / r ** 3 * dI_kgm2 * np.sin(np.radians(2 * theta_deg))


# ---- R61: pointing budget, radiator in lunar IR, along-track error growth ----
def pointing_budget(items):
    """items: list of (name, value_deg, kind) kind 'bias' (add linearly) or 'random' (RSS, 1-sigma).
    Returns dict(bias, random_1s, total_3s = bias + 3*random, worst = sum all*3 for random)."""
    b = sum(v for _, v, k in items if k == 'bias'); r = np.sqrt(sum(v * v for _, v, k in items if k == 'random'))
    worst = b + 3 * sum(v for _, v, k in items if k == 'random')
    return dict(bias=b, random_1s=r, total_3s=b + 3 * r, worst_linear=worst)


SIGMA_SB = 5.670e-8

def radiator_temp(Q_W, A_m2, eps=0.85, alpha=0.2, F_moon=0.0, T_moon=390.0, solar=0.0, albedo_flux=0.0):
    """Equilibrium radiator temperature: eps*sigma*A*T^4 = Q + eps*sigma*A*F_moon*T_moon^4 + alpha*A*(solar+albedo)."""
    absorbed = eps * SIGMA_SB * A_m2 * F_moon * T_moon ** 4 + alpha * A_m2 * (solar + albedo_flux)
    return ((Q_W + absorbed) / (eps * SIGMA_SB * A_m2)) ** 0.25


def radiator_area(Q_W, T_rad, eps=0.85, alpha=0.2, F_moon=0.0, T_moon=390.0, solar=0.0, albedo_flux=0.0):
    net = eps * SIGMA_SB * (T_rad ** 4 - F_moon * T_moon ** 4) - alpha * (solar + albedo_flux)
    return Q_W / net if net > 0 else float('inf')


def view_factor_sphere(alt_km, R=R_M):
    """Flat plate facing nadir to a sphere: F = (R/(R+h))^2. Plate facing zenith: 0."""
    return (R / (R + alt_km)) ** 2


def along_track_drift(da_m, a_km, t_s, mu=MU_M):
    """Along-track error from semi-major-axis error: ds ≈ -3/2 * n * da * t (grows linearly)."""
    n = np.sqrt(mu / a_km ** 3)
    return 1.5 * n * da_m * t_s


# ---- R71: attitude interpolation for events, magnetotail days, star-tracker Moon/Sun outage ----
def q_continuity(Q):
    """Flip signs so consecutive quaternions have positive dot (q and -q are the same attitude)."""
    Q = np.array(Q, float).copy()
    for i in range(1, len(Q)):
        if np.dot(Q[i], Q[i - 1]) < 0: Q[i] = -Q[i]
    return Q


def interp_attitude(tq, Q, te, method='slerp', fix_sign=True):
    """Attitude at event times te from sparse samples (tq, Q). method 'slerp' or 'linear' (component-wise + normalise)."""
    Q = q_continuity(Q) if fix_sign else np.asarray(Q, float)
    k = np.clip(np.searchsorted(tq, te) - 1, 0, len(tq) - 2)
    u = (te - tq[k]) / (tq[k + 1] - tq[k]); out = np.empty((len(te), 4))
    for j, (kk, uu) in enumerate(zip(k, u)):
        if method == 'slerp': out[j] = q_slerp(Q[kk], Q[kk + 1], uu)
        else: out[j] = q_norm((1 - uu) * Q[kk] + uu * Q[kk + 1])
    return out


def magnetotail_days(tail_halfwidth_RE=30.0, moon_dist_RE=60.3, synodic_d=29.53):
    """Days per lunation the Moon is inside the geomagnetic tail (simple cylinder around anti-sun line). ‹U› width."""
    half_angle = np.degrees(np.arcsin(min(1.0, tail_halfwidth_RE / moon_dist_RE)))
    return 2 * half_angle / 360 * synodic_d, half_angle


def st_outage_fraction(bore_tilt_deg, alt_km, moon_excl_deg=25.0, sun_excl_deg=35.0, beta_deg=0.0, n=720, R=None, axis='velocity'):
    """Star tracker in zenith-pointing LVLH frame, boresight tilted from zenith toward +velocity by tilt.
    Moon centre is at nadir; blocked if angle(bore, nadir) < moon half-angle + moon_excl.
    Sun direction rotates once per orbit in the orbit frame (beta = out-of-plane angle). Returns fraction of orbit blind."""
    R = R_M if R is None else R
    moon_half = np.degrees(np.arcsin(R / (R + alt_km)))
    t = np.radians(bore_tilt_deg)
    bore = (np.array([np.sin(t), 0, np.cos(t)]) if axis == 'velocity'                 # x = velocity, z = zenith
            else np.array([0, -np.sign(beta_deg or 1) * np.sin(t), np.cos(t)]))    # y = orbit normal
    blind = 0
    for th in np.linspace(0, 2 * np.pi, n, endpoint=False):
        b = np.radians(beta_deg)
        sun = np.array([np.cos(b) * np.sin(th), np.sin(b), np.cos(b) * np.cos(th)])  # sun in LVLH over the orbit
        ang_moon = np.degrees(np.arccos(np.clip(-bore[2], -1, 1)))
        ang_sun = np.degrees(np.arccos(np.clip(bore @ sun, -1, 1)))
        sun_vis = not (sun[2] < -np.cos(np.radians(moon_half)))       # sun behind Moon -> no glare
        if ang_moon < moon_half + moon_excl_deg or (sun_vis and ang_sun < sun_excl_deg): blind += 1
    return blind / n, moon_half
