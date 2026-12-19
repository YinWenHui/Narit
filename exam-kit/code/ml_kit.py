"""
ml_kit.py - "math modelling via AI architectures" exam snippets (sklearn + scipy only). Tested 2026-12-19.
Sections: A physics fit (curve_fit) · B regression ladder (linear → poly → RF → MLP) with time split ·
C classifier + confusion matrix (particle ID from dE,E) · D window features + autoencoder anomaly score ·
E LSTM / Transformer template in PyTorch (NOT run here: torch not installed in the test box).
"""
import numpy as np
from scipy.optimize import curve_fit
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.preprocessing import PolynomialFeatures, StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.neural_network import MLPRegressor, MLPClassifier
from sklearn.metrics import mean_squared_error, r2_score, confusion_matrix, classification_report
from sklearn.model_selection import TimeSeriesSplit, cross_val_score, train_test_split

rng = np.random.default_rng(0)

# ---------------------------------------------------------------- A. physics model fit
def exp_decay(t, A, tau, c):  # e.g. SEP flux decay, battery discharge, detector afterglow
    return A * np.exp(-t / tau) + c

def demo_curve_fit():
    t = np.arange(0, 60); y = exp_decay(t, 400, 12, 50) + rng.normal(0, 8, t.size)
    p, cov = curve_fit(exp_decay, t, y, p0=[y.max() - y.min(), 10, y.min()])
    err = np.sqrt(np.diag(cov))
    return dict(A=p[0], tau=p[1], c=p[2], tau_err=err[1])

# ---------------------------------------------------------------- B. regression ladder
def demo_regression():
    """Target: temperature from (sun angle, heater duty, power) — synthetic nonlinear 'thermal model'."""
    n = 1500; sun = rng.uniform(0, 180, n); duty = rng.uniform(0, 1, n); pw = rng.uniform(5, 15, n)
    y = 10 + 15 * np.cos(np.radians(sun)) ** 2 + 8 * duty + 0.6 * pw + 2 * duty * np.cos(np.radians(sun)) + rng.normal(0, .5, n)
    X = np.column_stack([sun, duty, pw])
    Xtr, Xte, ytr, yte = X[:1200], X[1200:], y[:1200], y[1200:]          # ordered split
    models = {"linear": make_pipeline(StandardScaler(), LinearRegression()),
              "poly3": make_pipeline(StandardScaler(), PolynomialFeatures(3), LinearRegression()),
              "random_forest": RandomForestRegressor(n_estimators=200, random_state=0),
              "mlp": make_pipeline(StandardScaler(), MLPRegressor(hidden_layer_sizes=(64, 64), max_iter=2000, random_state=0))}
    out = {}
    for k, m in models.items():
        m.fit(Xtr, ytr); p = m.predict(Xte)
        out[k] = dict(rmse=float(np.sqrt(mean_squared_error(yte, p))), r2=float(r2_score(yte, p)))
    return out

# ---------------------------------------------------------------- C. classifier: particle ID from (E, dE)
def make_pid(n=3000):
    """Synthetic dE-E bands: dE ~ k*z^2*m / E (Bethe-like 1/beta^2 ~ m/E), classes e, p, alpha."""
    cls = rng.integers(0, 3, n); E = rng.uniform(5, 100, n)
    k = np.array([0.02, 6.0, 4 * 6.0 * 4])[cls]                           # e, p, alpha(z^2=4, m~4m_p)
    dE = k / E * rng.lognormal(0, .15, n) + (cls == 0) * rng.normal(.25, .05, n)
    return np.column_stack([np.log(E), np.log(np.abs(dE) + 1e-3)]), cls

def demo_classifier():
    X, y = make_pid(); Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=.3, random_state=0, stratify=y)
    m = RandomForestClassifier(n_estimators=200, random_state=0).fit(Xtr, ytr); p = m.predict(Xte)
    return confusion_matrix(yte, p), classification_report(yte, p, target_names=["e", "p", "alpha"], digits=3)

# ---------------------------------------------------------------- D. windows + autoencoder anomaly score
def windows(x, w=20, step=5):
    """Sliding windows -> features matrix (raw window values)."""
    return np.stack([x[i:i + w] for i in range(0, len(x) - w + 1, step)])

def window_features(Wm):
    """Classic features per window: mean, std, min, max, slope, last-first."""
    t = np.arange(Wm.shape[1])
    slope = np.polyfit(t, Wm.T, 1)[0]
    return np.column_stack([Wm.mean(1), Wm.std(1), Wm.min(1), Wm.max(1), slope, Wm[:, -1] - Wm[:, 0]])

def demo_autoencoder():
    """MLP autoencoder (bottleneck 4) trained on NORMAL windows only; score = reconstruction MSE;
    threshold = 99th percentile of train scores."""
    t = np.arange(4000); x = np.sin(2 * np.pi * t / 200) + rng.normal(0, .05, t.size)
    x[3000:3040] += np.linspace(0, 1.5, 40)      # anomaly in test region
    W = windows(x, 40, 10); split = 250           # first 250 windows (t<2500) normal for training
    sc = StandardScaler().fit(W[:split]); Z = sc.transform(W)
    ae = MLPRegressor(hidden_layer_sizes=(16, 4, 16), max_iter=3000, random_state=0).fit(Z[:split], Z[:split])
    score = ((ae.predict(Z) - Z) ** 2).mean(1); thr = np.percentile(score[:split], 99)
    flagged = np.where(score > thr)[0]
    return dict(threshold=float(thr), flagged_windows=flagged.tolist(),
                flagged_time_ranges=[(int(i * 10), int(i * 10 + 40)) for i in flagged])

# ---------------------------------------------------------------- E. PyTorch template (not executed)
TORCH_LSTM_TEMPLATE = r'''
import torch, torch.nn as nn
class LSTMForecaster(nn.Module):            # Telemanom-style: predict next value, anomaly = big error
    def __init__(self, n_in, hidden=64, layers=2):
        super().__init__(); self.lstm = nn.LSTM(n_in, hidden, layers, batch_first=True); self.head = nn.Linear(hidden, n_in)
    def forward(self, x):                    # x: (batch, seq_len, n_in)
        out, _ = self.lstm(x); return self.head(out[:, -1])
class TinyTransformer(nn.Module):
    def __init__(self, n_in, d=32, heads=4, layers=2, seq=64):
        super().__init__(); self.inp = nn.Linear(n_in, d); self.pos = nn.Parameter(torch.zeros(1, seq, d))
        self.enc = nn.TransformerEncoder(nn.TransformerEncoderLayer(d, heads, 4*d, batch_first=True), layers); self.head = nn.Linear(d, n_in)
    def forward(self, x): return self.head(self.enc(self.inp(x) + self.pos[:, :x.size(1)])[:, -1])
# train: model = LSTMForecaster(n_ch); opt = torch.optim.Adam(model.parameters(), 1e-3); loss = nn.MSELoss()
# for epoch in range(20):
#     for xb, yb in loader: opt.zero_grad(); l = loss(model(xb), yb); l.backward(); opt.step()
# score: err = (model(X) - Y).abs().mean(1); threshold on train/val errors (e.g. mean + 4 sd, or nonparametric)
'''

if __name__ == "__main__":
    print("A curve_fit:", demo_curve_fit())
    print("B regression:", demo_regression())
    cm, rep = demo_classifier(); print("C confusion:\n", cm, "\n", rep)
    print("D autoencoder:", demo_autoencoder())
    X = np.arange(100.).reshape(-1, 1); y = 2 * X.ravel() + rng.normal(0, 1, 100)
    print("TimeSeriesSplit CV R2:", cross_val_score(LinearRegression(), X, y, cv=TimeSeriesSplit(5)).round(3))
