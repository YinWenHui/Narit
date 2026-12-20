"""Cross-check: calc_kit one-liners reproduce the hand-written bank solutions (B1.2, B4.2, B5.1-5.3, B5.6, B8.1-8.4, B10.3, B10.5)."""
from _common import *
import calc_kit as ck, gnc_kit as gk
lb = ck.link_budget(10, 20, 8.45e9, 4e5, dish_m=13, Tsys_K=100, losses_dB=3.0); print('B8.1', lb)
close(lb['FSPL_dB'], 223.0, 0.1); close(lb['CN0_dBHz'], 71.6, 0.1); close(lb['R_max_bps'] / 1e3, 4053, 15)
close(ck.false_alarm_threshold(1, 50), 5.17, 0.01); close(ck.false_alarm_threshold(1, 50, persist=3), 2.74, 0.01)
d = ck.dead_time(4e4, 2e-6, 1e-6); close(d['true_nonparalyzable'], 43478, 1); close(d['true_paralyzable'], 43649, 1); close(d['pileup_prob'], 0.083, 0.001)
close(ck.geometric_factor(2, 2, 5), 4.858, 0.001); close(ck.rigidity(100, 'p')['R_GV'], 0.445, 0.001); close(ck.rigidity(400, 'alpha')['R_GV'], 0.886, 0.001)
close(ck.bethe_si(50, 'p')['dE_keV'], 691.3, 0.2); close(ck.bethe_si(200, 'alpha')['dE_keV'], 2750.6, 0.3)
close(ck.counting_time(0.2, 0.5), 12000, 1); close(ck.counting_time(0.2, 0.5, bg_known=True), 7000, 1)
close(ck.adc_bits(120, 0.02), 13, 0); close(ck.doppler_hz(8.45e9, 1.634) / 1e3, 46.0, 0.1)
close(ck.data_volume(50e3, 16 * 3600, compression=2)['MB'], 180, 0.01)
close(ck.rocket_propellant(1000, 42.7, 220), 19.6, 0.1); close(ck.visibility_hours(18.8, 0), 10.96, 0.01)
print('BGO check: p 100 MeV dE/dx in BGO', round(ck.bethe_si(100, 'p', material='BGO')['dEdx_MeV_cm'], 2), 'MeV/cm (Bethe estimate, compare PSTAR before quoting)')
print('calc_kit cross-check: ALL PASS')
