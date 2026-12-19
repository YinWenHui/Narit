"""Run every worked example and make the figures. python run_all.py  (numpy, scipy, sklearn, matplotlib)"""
import io, contextlib, warnings, os
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..", "out")
import t1_chain, t2_packets, t3_modes_layers, t4_calibration, t5a_autocal, t5b_monitor, t5c_nrt, t5d_pid, t6_extra, t7_rates
from paper_data import TABLE3, TABLE2_BASELINE

def run(mod):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        if mod is t1_chain:
            for k, v in t1_chain.main().items(): print(f"{k:28s} {v}")
        elif mod is t5a_autocal:
            print("threshold lesson:", t5a_autocal.threshold_lesson())
            for fb, m in ((0.5, "paper"), (0.0, "paper"), (0.0, "baseline5sigma")):
                r = t5a_autocal.run(frac_baseline=fb, thr_mode=m)
                print(f"frac_baseline={fb} thr={m}: tp={r['tp']} fp={r['fp']} missed={r['missed']} "
                      f"gain_err_median={r['gain_err_median_pct']:.2f}% 2pt_median={r['gain2pt_err_median_pct']:.2f}%")
        else:
            mod.main()
    return buf.getvalue()

def figs():
    cal = t4_calibration.per_strip_calibration()
    fig, ax = plt.subplots(1, 3, figsize=(15, 4))
    s = np.arange(1, 9)
    for ld, c in zip(("L1-Z", "L2-X", "L6-X", "L7-Z"), ("#1f77b4", "#ff7f0e", "#2ca02c", "#d62728")):
        raw, filt = TABLE3[(ld, "Am")]
        ax[0].plot(s, raw, "o--", color=c, alpha=.5); ax[0].plot(s, filt, "o-", color=c, label=ld)
        ax[1].plot(s, cal[ld]["g_pu"], "o-", color=c, label=ld)
    ax[0].set(title="ASR Table 3, Am-241: raw (dashed) vs filtered", xlabel="strip", ylabel="mean ADC"); ax[0].legend()
    ax[1].set(title="gain E/ADC under Pu-239 (log) - flagged strips", xlabel="strip", ylabel="keV/ADC", yscale="log"); ax[1].legend()
    _, rows = t4_calibration.resolution_budget()
    lab = [f"{r[0]}\n{r[1]}" for r in rows]; noise = [r[5] for r in rows]; other = [r[6] for r in rows]
    x = np.arange(len(rows))
    ax[2].bar(x, np.square(noise), label="electronic noise sigma^2 (Fig 8)"); ax[2].bar(x, np.square(other), bottom=np.square(noise), label="other sigma^2")
    ax[2].set_xticks(x, lab, fontsize=7); ax[2].set(title="resolution budget (keV^2), Table 4", ylabel="sigma^2 keV^2"); ax[2].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "t4_calibration.png"), dpi=130); plt.close(fig)
    # monitoring
    t_day, T, ped, noise, pulse, occ = t5b_monitor.simulate()
    fig, ax = plt.subplots(3, 1, figsize=(11, 7), sharex=True)
    ax[0].plot(t_day, ped[:, 7], lw=.5, label="ch7 pedestal (step day 10)"); ax[0].plot(t_day, ped[:, 6], lw=.5, label="ch6 normal"); ax[0].legend()
    ax[1].plot(t_day, pulse[:, 22], lw=.5, label="ch22 test-pulse (drift from day 15)"); ax[1].legend()
    d, z = t5b_monitor.occupancy_daily(occ, t_day)
    ax[2].plot(d[:, 40], "o-", label="ch40 daily hits (hot from day 20)"); ax[2].plot(d[:, 55], "o-", label="ch55 (dead from day 25)")
    ax[2].plot(np.median(d, 1), "k--", label="fleet median"); ax[2].legend(); ax[2].set_xlabel("day")
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "t5b_monitor.png"), dpi=130); plt.close(fig)
    # SEP
    t, true, counts = t5c_nrt.simulate_sep()
    fig, ax = plt.subplots(figsize=(9, 3.2))
    ax.semilogy(t/60, true, label="true rate"); ax.semilogy(t/60, counts/60 + 1e-3, lw=.6, label="measured (dead time 100 us)")
    ax.axvline(601/60, color="r", ls="--", label="CUSUM alarm"); ax.set(xlabel="hour", ylabel="cps"); ax.legend()
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "t5c_sep.png"), dpi=130); plt.close(fig)

if __name__ == "__main__":
    log = []
    for m in (t1_chain, t2_packets, t3_modes_layers, t4_calibration, t5a_autocal, t5b_monitor, t5c_nrt, t5d_pid, t6_extra, t7_rates):
        log.append(f"===== {m.__name__} =====\n" + run(m))
    figs()
    txt = "\n".join(log); open(os.path.join(OUT, "run_log.txt"), "w").write(txt); print(txt)
