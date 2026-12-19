"""Topic 5d (bonus): ML particle ID on dE-E. STATED: PID via dE-E (ASR 2.1, ICRC 3.2); requirement PID rate >= 70 %
(ASR Table 1); ICRC Fig 4: alphas separate cleanly, e and p overlap at low energy. Training data in reality = GEANT4
(QGSP_BERT_HP, ICRC 3) + calibration. HERE: toy physics model (Bethe mean loss + Moyal/Landau fluctuation,
BGO 9 % FWHM, partial electron shower containment). Numbers show the method, not MATCH performance.
"""
import numpy as np
from scipy.stats import moyal
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import confusion_matrix
from t1_chain import mean_loss, landau_mpv_keV, MP, MA, ME, SI

SI_CM = 2*0.06                                            # PSD1+PSD2, 600 um each (ICRC)
def toy_events(n=6000, seed=1):
    rng = np.random.default_rng(seed); X = []; y = []
    spec = {"e": (ME, 1, 4, 120), "p": (MP, 1, 25, 130), "alpha": (MA, 2, 60, 400)}   # ICRC peak-acceptance ranges
    for lab, (M, z, lo, hi) in spec.items():
        E = np.exp(rng.uniform(np.log(lo), np.log(hi), n))
        if lab == "e":
            mpv = 2*landau_mpv_keV(10.0, ME, 600)/1e3                   # MeV, ~0.35
            dE = moyal.rvs(loc=mpv, scale=0.09*mpv*3, size=n, random_state=rng)
            contain = np.clip(1.0 - 0.006*E + rng.normal(0, 0.08, n), 0.2, 1.0)   # leakage grows with E (~2 X0 BGO)
        else:
            mean = np.array([mean_loss(e, M, z, SI_CM, n=40)[0] for e in E])
            dE = mean*(1 + 0.08*moyal.rvs(size=n, random_state=rng))
            contain = np.ones(n)
        dE = dE + rng.normal(0, np.sqrt(2)*0.062, n)                       # 2 layers x 62 keV noise (Fig 8 sigma x gain)
        Emeas = (E - dE)*contain*(1 + rng.normal(0, 0.09/2.3548, n))         # BGO <= 9 % FWHM (Table 1)
        X.append(np.c_[np.log(dE.clip(1e-3)), np.log(Emeas.clip(1e-2)), np.log(dE.clip(1e-3)) + 0.5*np.log(Emeas.clip(1e-2))])
        y += [lab]*n
    return np.vstack(X), np.array(y)

def cut_based(X):
    """classic dE-E band cut on the toy: log dE thresholds (tuned by eye on training data)."""
    ldE = X[:, 0]
    return np.where(ldE < np.log(0.9), "e", np.where(X[:, 2] < 3.6, "p", "alpha"))

def mip_trigger_efficiency(k_sigma=(3, 4, 5), seed=2, n=200000):
    """single 600-um layer, MIP electron, noise sigma 62 keV (alpha-test gain). fraction above k*sigma."""
    rng = np.random.default_rng(seed)
    mpv = landau_mpv_keV(10.0, ME, 600)
    e = moyal.rvs(loc=mpv, scale=0.09*mpv*3, size=n, random_state=rng) + rng.normal(0, 62, n)
    return {k: round(float((e > k*62).mean()), 3) for k in k_sigma}, round(mpv, 1)

def main():
    print("MIP electron per-layer trigger efficiency at alpha-test gain (thr = k*62 keV), MPV keV:", mip_trigger_efficiency())
    X, y = toy_events()
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, random_state=0, stratify=y)
    clf = HistGradientBoostingClassifier(max_iter=200, random_state=0).fit(Xtr, ytr)
    labs = ["e", "p", "alpha"]
    for name, pred in (("cut", cut_based(Xte)), ("GBT", clf.predict(Xte))):
        cm = confusion_matrix(yte, pred, labels=labs); acc = np.diag(cm)/cm.sum(1)
        print(name, "per-class PID rate", dict(zip(labs, acc.round(3))), "| confusion rows=true", cm.tolist())
    # low-energy electron vs proton region only (where ICRC reports overlap)
    low = Xte[:, 1] < np.log(30)
    m = low & (yte != "alpha")
    print("E_meas<30 MeV, e/p only: GBT acc", round(float((clf.predict(Xte[m]) == yte[m]).mean()), 3), "n", int(m.sum()))

if __name__ == "__main__":
    main()
