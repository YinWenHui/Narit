"""Exam start: python -i lite_boot.py   (from console/). Loads lite.py always, full kits if they import."""
import os, sys
here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [here, os.path.join(here, "..", "code")]
from lite import *
import lite as L
try:
    import tmkit as tk, pipeline_kit as pk, gnc_kit as gk; print("full kits loaded: tk, pk, gk  (+ lite as L)")
    try:
        import calc_kit as ck, design_kit as dk, sql_kit as sk, stream_kit as stk, pulse_kit as pu, ai_edge_kit as ae; print("drill kits loaded: ck, dk, sk, stk, pu, ae")
    except Exception as e2: print("drill kits NOT loaded:", e2)
except Exception as e:
    print("full kits NOT loaded (", e, ") -> use lite functions: L.decode_hex, L.flags_all, L.svg_plot, ...")
from router import show as route   # route("question text")
print('ready. route("question") · L.flags_all(x, lo, hi, detrend=31) · L.svg_plot(x, "p.svg", lo, hi)')
