"""Shared harness for bank solvers: imports kit, times each question, records PASS/FAIL."""
import sys, os, time, traceback, json
HERE = os.path.dirname(os.path.abspath(__file__)); CODE = next(p for p in (os.path.join(HERE, '..', 'code'), os.path.join(HERE, '..', 'kit')) if os.path.isdir(p))
sys.path.insert(0, CODE)
OUT = os.path.join(HERE, '..', 'out', 'bank'); os.makedirs(OUT, exist_ok=True)
import matplotlib; matplotlib.use('Agg')
RESULTS = []
def q(qid, target_min):
    def deco(fn):
        def run():
            t0 = time.perf_counter(); print(f'\n===== {qid} (target {target_min} min)')
            try: fn(); ok = True
            except Exception: traceback.print_exc(); ok = False
            dt = time.perf_counter() - t0
            RESULTS.append(dict(q=qid, ok=ok, runtime_s=round(dt, 2), target_min=target_min))
            print(f'----- {qid}: {"PASS" if ok else "FAIL"} in {dt:.2f} s')
        run.qid = qid; return run
    return deco
def report(name):
    print('\nSUMMARY', name); [print(r) for r in RESULTS]
    json.dump(RESULTS, open(os.path.join(OUT, f'{name}_results.json'), 'w'), indent=1)
    bad = [r for r in RESULTS if not r['ok']]; print('FAILED:', [r['q'] for r in bad])
    if bad: sys.exit(1)   # nonzero exit so `python solve_b1.py && ...` stops on failure (Codex review PR 6)
    return True
def close(a, b, tol): assert abs(a - b) <= tol, f'{a} vs {b} (tol {tol})'
