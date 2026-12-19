---
type: topic
tags: [narit, exam, gnc, orbit, attitude, 3d]
sources: [p-job286, p-job287, p-job288, kit-gnc, g]
updated: 2026-12-19
---
# S12 Spacecraft basics for an AI engineer: attitude (quaternions), orbits, 3D view (rank 8b, score 27)
Links: [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-s8-calc]] [[LLM-Wiki/wiki/topics/exam-s2-telemetry-plot]]

Why added: same NARIT batch hires AI #286 + Aerospace #287 + GNC #288 into one Deep Space CoE ‹V› [p-job286,p-job287,p-job288]; JD duty 1 = model sci instruments + small spacecraft; req 4 = 3D modeling ‹V› [p-job286]. Likelihood of an attitude/orbit/3D question = guess ‹U›.

## Code (tested 2026-12-19)
- `exam-kit/code/gnc_kit.py` (numpy/scipy/mpl): q_mul, q_conj, q_from_axis_angle, q_rotate, q_to_dcm, q_to_euler_zyx, q_angle_between, q_slerp, q_propagate(ω body); period, v_circ, hohmann, kepler_E, coe2rv, propagate(J2 opt, solve_ivp), ground_track, eclipse_cyl, beta_eclipse_fraction, plot_orbit_3d ‹V› [kit-gnc]
- `exam-kit/code/attitude_viewer.html`: offline, no libs. Euler 3-2-1 ↔ quaternion, body axes on canvas, CSV playback (t,qw,qx,qy,qz or t,yaw,pitch,roll) with slerp, off-nadir angle. 0 console errors ‹V› [kit-gnc]
- `exam-kit/code/three_orbit.html`: three.js 0.170 via jsDelivr importmap (needs internet) + OrbitControls; Earth, SSO ring i=97.6°, nadir-pointing LVLH spacecraft. Tested with local copy, 0 errors ‹V› [kit-gnc]

## Verified outputs of gnc_kit self-test ‹V› [kit-gnc]
- rotate x by 90° about z → [0,1,0]; Euler 30/20/10 round-trip exact; slerp half of 0→90° yaw = 45°
- LEO 500 km: T 94.62 min, v 7.613 km/s · Moon 200 km: T 127.54 min, v 1.591 km/s · GEO a 42164.2 km
- Hohmann 300 km LEO → GEO: Δv1 2.426 + Δv2 1.467 = 3.893 km/s, TOF 5.28 h
- Kepler E(M=1, e=0.1) = 1.088598
- two-body 1 rev closure 0.000 km, energy drift 6e-9 (rtol 1e-10)
- SSO 550 km i=97.6° with J2: RAAN drift 0.987°/day (target 0.9856) → confirms SSO
- eclipse fraction β=0, 550 km: numeric 0.370 vs analytic 0.372

## Must-know concepts ‹G›
- Quaternion q=[w,x,y,z], unit norm; q and −q = same attitude (double cover); compose q_total = q2⊗q1 (q1 first). No gimbal lock (Euler 3-2-1 locks at pitch ±90°). 4 numbers vs DCM 9.
- Convention traps: scalar-first vs scalar-last (scipy Rotation = [x,y,z,w]!), active vs passive, body→inertial vs inertial→body. Always state convention in the answer.
- Attitude sensors: star tracker (arcsec), sun sensor, magnetometer, gyro (rate, drifts), Earth horizon sensor. Actuators: reaction wheels (saturate → desaturate with magnetorquers/thrusters), magnetorquers, thrusters.
- Estimation: gyro propagation + star tracker update = (multiplicative) EKF; TRIAD / QUEST / Davenport q for 2+ vector observations.
- Pointing modes: sun-pointing (safe mode), nadir/LVLH, inertial (science), target tracking.
- Orbit elements a, e, i, Ω (RAAN), ω, ν. Two-body + J2 (RAAN/ω drift). SSO uses J2 to precess Ω ≈ +0.9856°/day.
- Lunar orbit: no J2-like stable SSO; mascons perturb low orbits ‹G›; CE-7 orbiter ~200 km (MATCH page) ‹V› see entities.
- Light-time Earth–Moon ≈ 1.28 s → no joystick control; onboard autonomy + FDIR.
- Where AI fits in GNC (say carefully, opinion ‹U›): anomaly detection on wheel current/speed + gyro bias; star-ID / crater-based navigation; learned surrogate for thermal/attitude models on ground; NOT an untested NN in the control loop.

## Answer template: "Given quaternion telemetry, compute pointing error and plot"
```python
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from gnc_kit import q_angle_between, q_to_euler_zyx, q_norm
df = pd.read_csv('att.csv')                       # t,qw,qx,qy,qz,(cmd_w..cmd_z)
Q = df[['qw','qx','qy','qz']].to_numpy(); Q /= np.linalg.norm(Q,axis=1)[:,None]
qc = np.array([1,0,0,0])                          # commanded attitude, or per-row cmd columns
err = np.array([q_angle_between(q,qc) for q in Q])
eul = np.array([q_to_euler_zyx(q) for q in Q])
fig,ax = plt.subplots(2,1,sharex=True,figsize=(9,5))
ax[0].plot(df.t,eul); ax[0].legend(['yaw','pitch','roll']); ax[0].set_ylabel('deg')
ax[1].plot(df.t,err); ax[1].axhline(0.1,ls='--',c='r'); ax[1].set_ylabel('pointing err deg')
ax[1].set_xlabel('t s'); plt.tight_layout(); plt.savefig('att.png',dpi=120)
print('max err', err.max(), 'pct > 0.1 deg', (err>0.1).mean()*100)
```
Flags on top: jumps in q (sign flip! check dot(q_k,q_{k-1})<0 → negate, not an anomaly), norm ≠ 1 (>1e-3 → corrupt frame), wheel speed near limit.

## Quick Linux/dev answers (seen in other NARIT eng postings: Linux, C/C++/Python, LabVIEW) ‹V› [p-sw2568]
- `tail -f log`, `grep -c ERR`, `awk -F, '{s+=$2} END{print s/NR}' hk.csv`, `cron`, `systemctl status`, `ssh`/`scp`, `git log --oneline`, venv + requirements.txt, Docker for reproducible ground SW.
