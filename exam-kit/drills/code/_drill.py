"""Shared header for drill solvers: puts exam-kit/code on path, times each problem."""
import sys, os, time, functools
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'code'))
OUT = os.path.join(HERE, '..', 'out'); os.makedirs(OUT, exist_ok=True)
import matplotlib; matplotlib.use('Agg')
RESULTS = []
def drill(pid, title):
    def deco(fn):
        t0 = time.perf_counter(); print(f'\n=== {pid} {title} ===')
        fn(); dt = time.perf_counter() - t0
        RESULTS.append((pid, title, dt)); print(f'--- {pid} ok, compute {dt:.2f} s')
        return fn
    return deco
