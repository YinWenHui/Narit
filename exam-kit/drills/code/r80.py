"""R80 pipeline cycle 8 (final, harder): segmented space packets with interleaved APIDs + loss, RS interleave burst tolerance, idempotent incremental rollup under replay."""
from _drill import *
import sqlite3, numpy as np
from pipeline_kit import reassemble_segments, rs_interleave_ok, ROLLUP_DDL, apply_batch

rng = np.random.default_rng(80)

@drill('R80.1', 'large memory-dump/waveform split into segmented packets, 2 APIDs interleaved, one continuation lost')
def r1():
    pk = []; truth = {}
    for apid, base in ((0x101, 100), (0x102, 16380)):          # 0x102 wraps 16383 -> 0
        for g in range(3):
            segs = [bytes([apid & 0xFF, g, i]) * 10 for i in range(5)]; s0 = (base + 5 * g) % 16384
            truth[(apid, s0)] = b''.join(segs)
            for i, sgm in enumerate(segs):
                pk.append((apid, (s0 + i) % 16384, 1 if i == 0 else (2 if i == 4 else 0), sgm))
    a1 = [p for p in pk if p[0] == 0x101]; a2 = [p for p in pk if p[0] == 0x102]
    pk = [p for pair in zip(a1, a2) for p in pair]                # APIDs interleaved packet by packet (order kept per APID)
    lost = next(i for i, p in enumerate(pk) if p[0] == 0x102 and p[2] == 0 and p[1] == (16380 + 5 + 2) % 16384)
    pk.pop(lost); pk.append((0x101, 999, 0, b'x'))             # stray orphan continuation
    done, bad = reassemble_segments(pk)
    ok = all(truth[(a, s)] == b for a, s, b in done)
    print(f'complete groups {len(done)}/6, byte-exact {ok}; discarded: {bad}')
    print('rule: drop/flag the WHOLE group on a gap (no partial dumps), per-APID state, seq compare mod 16384, flush open groups at pass end')
    assert len(done) == 5 and ok and any('gap' in r for _, _, r in bad) and any('orphan' in r for _, _, r in bad)

@drill('R80.2', 'RS(255,223) interleave I=1 vs I=5: which bit bursts (deep fade / pointing jitter) still decode?')
def r2():
    for I in (1, 5, 8):
        mx = max(b for b in range(1, 4000) if all(rs_interleave_ok(st, b, I)[0] for st in range(0, 64)))
        print(f'I={I}: worst-case correctable burst {mx} bits (theory (t*I-1)*8+1 = {(16*I-1)*8+1})')
        assert mx == (16 * I - 1) * 8 + 1
    print('frame 255*5 = 1275 B: at 1 Mbps a 633-bit burst = 0.63 ms; longer fades need frame-level retransmit/replay, not FEC')

@drill('R80.3', 'incremental daily rollup with UPSERT n = n + excluded.n: replayed batch after a crash double-counts; ledger fixes it')
def r3():
    batches = {f'b{i}': [(f'2026-12-{1 + i // 4:02d}', int(rng.integers(0x100, 0x104)), float(rng.exponential(20))) for _ in range(500)] for i in range(12)}
    truth = sqlite3.connect(':memory:'); truth.execute('CREATE TABLE ev(day, apid, e)')
    for r in batches.values(): truth.executemany('INSERT INTO ev VALUES (?,?,?)', r)
    want = truth.execute('SELECT day, apid, COUNT(*), ROUND(SUM(e), 6) FROM ev GROUP BY 1, 2 ORDER BY 1, 2').fetchall()
    res = {}
    for mode in (False, True):
        con = sqlite3.connect(':memory:'); con.executescript(ROLLUP_DDL)
        order = list(batches) + ['b3', 'b7', 'b7']             # at-least-once delivery: replays after crash/redelivery
        applied = [apply_batch(con, b, batches[b], idempotent=mode) for b in order]
        got = con.execute('SELECT day, apid, n, ROUND(sum_e, 6) FROM rollup_day ORDER BY 1, 2').fetchall()
        res[mode] = got == want
        print(f'idempotent={mode}: rollup == full recompute {got == want}; total n {sum(g[2] for g in got)} (true {sum(w[2] for w in want)}); replays applied {sum(applied[12:])}')
    print('also: ledger + upsert in ONE transaction; periodic full-recompute reconciliation catches drift; float sums -> fsum/ints for exact match')
    assert res[True] and not res[False]
