"""Round 30 (20 Dec): pipeline design cycle 3, harder. Run: python r30.py"""
from _drill import *
import os, json, hashlib, shutil, tempfile, time, numpy as np, pipeline_kit as pk

@drill('R30.1', 'content-hash DAG: minimal rebuild after a calibration change')
def r301():
    dag = {'L1_hk': ['L0_hk', 'hk_calib'], 'L1_events': ['L0_sci', 'strip_calib', 'pedestal'],
           'L2_spectrum': ['L1_events', 'L2_code'], 'L2_rates': ['L1_events', 'L1_hk'], 'L3_quicklook': ['L2_spectrum', 'L2_rates'],
           'L3_hk_trend': ['L1_hk']}
    leaves = dict(L0_hk='a1', hk_calib='c1', L0_sci='s1', strip_calib='k1', pedestal='p1', L2_code='g1')
    todo, h = pk.dag_rebuild(dag, leaves, {}); built = {n: h[n] for n in todo}; print('first run builds', len(todo), todo)
    leaves2 = leaves | {'strip_calib': 'k2'}; todo2, _ = pk.dag_rebuild(dag, leaves2, built); print('strip calib v2 ->', todo2)
    leaves3 = leaves | {'L2_code': 'g2'}; todo3, _ = pk.dag_rebuild(dag, leaves3, built); print('spectrum code change ->', todo3)
    assert todo2 == ['L1_events', 'L2_spectrum', 'L2_rates', 'L3_quicklook'] and 'L1_hk' not in todo2 and todo3 == ['L2_spectrum', 'L3_quicklook']

@drill('R30.2', 'partner drop folder: partial uploads, corrupt files, manifest + .done marker')
def r302():
    d = tempfile.mkdtemp(); man = {}
    for i in range(5):
        b = os.urandom(2000 + i); n = f'pass_{i:03d}.bin'; open(os.path.join(d, n), 'wb').write(b)
        man[n] = dict(size=len(b), sha256=hashlib.sha256(b).hexdigest())
        if i != 3: open(os.path.join(d, n + '.done'), 'w').close()          # pass_003 still uploading
    with open(os.path.join(d, 'pass_001.bin'), 'r+b') as f: f.seek(100); f.write(b'\x00\x01')   # corrupted in transfer
    open(os.path.join(d, 'stray.bin'), 'wb').write(b'x'); open(os.path.join(d, 'stray.bin.done'), 'w').close()
    json.dump(man, open(os.path.join(d, 'manifest.json'), 'w'))
    r = pk.scan_dropbox(d); print(r); shutil.rmtree(d)
    assert r == dict(ok=['pass_000.bin', 'pass_002.bin', 'pass_004.bin'], partial=['pass_003.bin'], bad=['pass_001.bin'], unlisted=['stray.bin'])
    print('ingest only ok[], re-request bad[], wait for partial[], quarantine unlisted[]; writer side: upload as .tmp then atomic rename + .done')

@drill('R30.3', 'L1 events to Parquet: partitioning, small-files problem, compaction, pruning')
def r303():
    import pyarrow as pa, pyarrow.parquet as pq, pyarrow.dataset as ds
    rng = np.random.default_rng(0); n = 30 * 86400                           # 30 days at ~1 trigger/s
    t = np.sort(rng.uniform(0, 30*86400, n)); tbl = pa.table({'t': t, 'day': (t // 86400).astype('int32'), 'layer': rng.integers(0, 4, n).astype('int8'),
        'adc': rng.normal(2186, 25, n).astype('int16'), 'x': rng.integers(0, 32, n).astype('int8'), 'y': rng.integers(0, 32, n).astype('int8')})
    root = tempfile.mkdtemp()
    def size(p): return sum(os.path.getsize(os.path.join(a, f)) for a, _, fs in os.walk(p) for f in fs)
    # (a) one file per pass (~12 passes/day assumed) = small files
    small = os.path.join(root, 'small'); os.makedirs(small)
    edges = np.linspace(0, n, 30*12 + 1).astype(int)
    for k in range(30*12): pq.write_table(tbl.slice(edges[k], edges[k+1]-edges[k]), os.path.join(small, f'p{k:04d}.parquet'))
    # (b) compacted, partitioned by day
    comp = os.path.join(root, 'byday'); pq.write_to_dataset(tbl, comp, partition_cols=['day'])
    q = lambda p, **kw: (lambda t0: (ds.dataset(p, format='parquet', **kw).to_table(filter=(ds.field('day') == 17) & (ds.field('layer') == 2), columns=['adc']).num_rows, time.perf_counter() - t0))(time.perf_counter())
    na, ta = q(small); nb, tb = q(comp, partitioning='hive')
    print(f'{n} events: small files {len(os.listdir(small))} files {size(small)/1e6:.1f} MB, query {ta*1e3:.0f} ms | by-day {len(os.listdir(comp))} partitions {size(comp)/1e6:.1f} MB, query {tb*1e3:.0f} ms (rows {na}={nb})')
    print(f'vs CSV ~{n*32/1e6:.0f} MB (assumed 32 B/row text); columnar + typed ints + compression; partition pruning reads 1 of 30 days')
    shutil.rmtree(root); assert na == nb and tb < ta
