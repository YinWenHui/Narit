# exam-kit (NARIT written test, Mon 21 Dec 2026 09:30)
Start here: `EXAM-PACK.md` (all answer sheets in one file; upload to a claude.ai Project as knowledge).

| file | what | tested |
|---|---|---|
| code/tmkit.py | telemetry parse/plot, anomaly detectors (limit, z, MAD, IQR, jump, stuck, drift, CUSUM, EWMA, AR residual, IForest, PCA), metrics, detector signal tools (pedestal, threshold, coincidence, clustering, Gaussian/EMG fit, calibration), synthetic data | yes, 19 Dec |
| code/pipeline_kit.py | CCSDS packet build/parse, CRC-16, gap check, SQLite ingest, 7 SQL queries | yes |
| code/astro_kit.py | FITS, star detection, aperture photometry, light curve (LS, BLS), magnitudes, alt-az | yes |
| code/ml_kit.py | curve_fit, regression ladder, PID classifier, autoencoder anomaly, PyTorch LSTM/Transformer template (template not run) | yes except torch |
| code/telemetry_viewer.html | open in browser, paste values, plot + flags, no internet needed | yes (Chromium) |
| code/csharp/TmKit.cs (+csproj) | C# parse/stats/flags/calib/CCSDS/CRC | yes, .NET 8 |
| sample-data/*.csv | synthetic HK telemetry + labels, alpha ADC spectrum | — |
| out/*.png | example plots | — |

Python: `pip install numpy pandas scipy matplotlib scikit-learn` then `from tmkit import *` (put tmkit.py next to the notebook). Colab: upload tmkit.py first.

## Timed bank (added 2026-12-19)
| file | what | tested |
|---|---|---|
| bank/solve_b1.py … solve_b5.py | 83 worked solutions, T1–T10 + batches 4–5 weak topics (questions in wiki exam-bank-*.md) | yes, 83/83 |
| bank/csharp/Bank.cs (+csproj) | 5 C# answers with self-tests (`dotnet run`) | yes, .NET 8 |
| bank/check_calc_kit.py | calc_kit reproduces bank numbers | yes |
| code/calc_kit.py | one-call link budget, Doppler, data volume, rigidity, Bethe ΔE, geometric factor, dead time, counting time, dose, visibility | yes |
Run: `cd bank && python solve_b1.py` (needs `pip install mongomock` for B6.4 only).
