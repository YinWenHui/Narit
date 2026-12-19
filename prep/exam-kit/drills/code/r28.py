"""Round 28 (20 Dec): telemetry plotting + anomaly cycle 3, harder. Run: python r28.py"""
from _drill import *
import numpy as np, tmkit as tk, matplotlib.pyplot as plt

def make(seed=0):
    rng = np.random.default_rng(seed); P = 117.8 * 60
    t = []; cur = 0.0; mode = []
    while cur < 12 * 3600:
        ph = (cur % P) / P
        if 0.55 < ph < 0.75: cur += 30; continue                        # Earth occultation: no data (assumed 20 % of orbit)
        m = 'Standby' if 9000 < cur < 10800 else ('Calibration' if 14000 < cur < 14600 else 'Observation')
        cur += 10.0 if m == 'Standby' else 1.0; t.append(cur); mode.append(m)
    t = np.array(t); mode = np.array(mode)
    T = 5 + 12 * np.sin(2*np.pi*t/P) + 0.08 * rng.normal(size=t.size) + 0.3 * np.clip(t - 4*3600, 0, None) / 3600  # slow warming +0.3 C/h after 4 h (assumed)
    I = np.where(mode == 'Observation', 0.80, np.where(mode == 'Standby', 0.35, 1.10)) + 0.01 * rng.normal(size=t.size)
    I[(t > 20000) & (t < 20060)] += 0.08                                    # real fault: +80 mA for 60 s in Observation
    return t, T, I, mode, P

@drill('R28.1', 'variable cadence + gaps: per-sample jump detector vs per-second rate detector')
def r281():
    t, T, I, mode, P = make()
    d = np.abs(np.diff(T)); per_sample = np.r_[False, d > 6 * np.median(d)]   # typical naive threshold
    per_sec = tk.rate_jump_flags(t, T, max_rate=0.5, min_dt=15)             # 0.5 C/s: > physics (0.01 C/s orbit slope) + 4 sigma of 1-s noise diff
    gaps = np.diff(t) > 15
    print(f'samples {t.size}, gaps >15 s (Earth occultation): {gaps.sum()}, naive per-sample flags {per_sample.sum()} (all at cadence changes/gaps: {per_sample[1:][gaps | (np.diff(t) > 1.5)].sum()}), per-second flags {per_sec.sum()}')
    fig, ax = plt.subplots(2, 1, figsize=(9, 4.5), sharex=True)
    ax[0].plot(t/3600, T, lw=.6, color='0.6', label='naive line (interpolates gaps)'); tk.plot_gappy(t/3600, T, 5/3600, ax=ax[0], lw=.8, color='C0', label='gaps broken')
    ax[0].set_ylabel('det. temp [C]'); ax[0].legend(fontsize=7)
    ax[1].plot(t/3600, I, lw=.6); ax[1].set_ylabel('current [A]'); ax[1].set_xlabel('time [h]')
    fig.tight_layout(); fig.savefig(f'{OUT}/r28_gappy.png', dpi=110)
    assert per_sec.sum() <= 1 and per_sample[1:][gaps].sum() >= 3

@drill('R28.2', 'mode-aware current limits + settle time')
def r282():
    t, T, I, mode, P = make()
    flat = (I < 0.7) | (I > 0.9)                                           # one limit set tuned for Observation
    lim = {'Observation': (0.75, 0.85), 'Standby': (0.30, 0.40), 'Calibration': (1.0, 1.2)}
    ma = tk.mode_limit_flags(t, I, mode, lim, settle_s=20)
    ev = lambda f: len(tk.to_events(f, min_gap=5)) if f.any() else 0
    real = (t > 20000) & (t < 20060)
    print(f'flat limits: {flat.sum()} flagged samples, {ev(flat)} events (mode changes = false alarms) | mode-aware: {ma.sum()} samples, {ev(ma)} event(s), real fault caught {ma[real].mean()*100:.0f} %')
    assert ev(ma) == 1 and ma[real].mean() > 0.9 and ev(flat) > 1

@drill('R28.3', 'orbit-folded heatmap reveals slow warming hidden by the 12 C orbit cycle')
def r283():
    t, T, I, mode, P = make()
    M = tk.orbit_fold(t, T, P, nbins=60); base = np.nanmean(M[:2], axis=0); D = M - base
    drift = np.nanmean(D, axis=1); print('mean offset vs first 2 orbits per orbit [C]:', np.round(drift, 2))
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.2))
    im = ax[0].imshow(M, aspect='auto', cmap='viridis'); ax[0].set_xlabel('orbit phase bin'); ax[0].set_ylabel('orbit #'); plt.colorbar(im, ax=ax[0], label='temp C')
    im = ax[1].imshow(D, aspect='auto', cmap='RdBu_r', vmin=-3, vmax=3); ax[1].set_title('minus first 2 orbits'); ax[1].set_xlabel('phase bin'); plt.colorbar(im, ax=ax[1], label='ΔC')
    fig.tight_layout(); fig.savefig(f'{OUT}/r28_fold.png', dpi=110)
    print(f'warming visible from orbit {int(np.argmax(drift > 0.5))} (true onset 4 h = orbit {4*3600/P:.1f}); invisible in the raw plot because the orbit swing is +-12 C')
    assert drift[-1] > 1.5 and abs(drift[0]) < 0.3
