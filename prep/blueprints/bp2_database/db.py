"""B2 database blueprint: build schema, load synthetic MATCH-like data, run the 17-query bank.
  python db.py                     -> SQLite file match.db, run all queries, print results
  python db.py --pg postgresql://postgres@localhost/postgres   -> same on PostgreSQL (needs psycopg)
  python db.py --print             -> write queries_sqlite.sql + queries_postgres.sql (copy into an answer)
"""
import os, sys, sqlite3, struct, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import synth
from queries import Q, Dialect

EPOCH0 = int(synth.T0.timestamp())


def connect(pg_url=None):
    if pg_url:
        import psycopg
        return psycopg.connect(pg_url, autocommit=True), Dialect("postgres")
    path = os.path.join(HERE, "match.db")
    if os.path.exists(path): os.remove(path)
    return sqlite3.connect(path), Dialect("sqlite")


def ts(d, sec):  # value to insert for a time column
    return int(EPOCH0 + sec) if d.name == "sqlite" else dt.datetime.fromtimestamp(EPOCH0 + sec, dt.timezone.utc)


def load(con, d):
    cur = con.cursor()
    schema = open(os.path.join(HERE, f"schema_{'sqlite' if d.name == 'sqlite' else 'postgres'}.sql")).read()
    if d.name == "postgres":
        cur.execute("DROP TABLE IF EXISTS hk_5min, alert, packet_log, event, calib, hk_sample, channel CASCADE")
        cur.execute(schema)
    else:
        con.executescript(schema)
    P = d.P()
    chans = list(synth.CHANNELS.items())
    cur.executemany(f"INSERT INTO channel VALUES ({P},{P},{P},{P},{P},{P})",
                    [(i + 1, n, u, lo, hi, "payload") for i, (n, (u, lo, hi)) in enumerate(chans)])
    t, data, _, _ = synth.hk()
    rows = [(ci + 1, ts(d, float(t[i])), float(data[n][i]), 0) for ci, (n, _) in enumerate(chans) for i in range(len(t))]
    cur.executemany(f"INSERT INTO hk_sample VALUES ({P},{P},{P},{P})", rows)
    # alerts = limit violations (the ingest rule a real system would run)
    al = [(ts(d, float(t[i])), ci + 1, float(data[n][i]), f"OOL [{lo},{hi}]", "critical" if n == "bus_V" else "warning")
          for ci, (n, (u, lo, hi)) in enumerate(chans) for i in range(len(t)) if not lo <= data[n][i] <= hi]
    cur.executemany(f"INSERT INTO alert (t, channel_id, value, rule, severity) VALUES ({P},{P},{P},{P},{P})", al)
    cur.executemany(f"INSERT INTO calib VALUES ({P},{P},{P},{P},{P})",
                    [(1, 0.0025, 0.02, ts(d, 0), "pre-flight alpha"), (2, 0.00251, 0.015, ts(d, 43200), "in-flight update")])
    e = synth.events()
    cur.executemany(f"INSERT INTO event (t, layer, strip_x, strip_y, adc, energy_mev, calib_version) VALUES ({P},{P},{P},{P},{P},{P},{P})",
                    [((EPOCH0 + float(e['t'][i])) if d.name == "sqlite" else ts(d, float(e['t'][i])), int(e['layer'][i]),
                      int(e['strip_x'][i]), int(e['strip_y'][i]), int(e['adc'][i]), float(e['energy_MeV'][i]), 1)
                     for i in range(len(e['t']))])
    # packet log from a CCSDS stream with 2 lost + 1 corrupt packet
    last = None; pl = []
    for p in synth.hk_packets(50, drop=(10, 11), corrupt=(30,)):
        w1, w2, ln = struct.unpack(">HHH", p[:6]); apid, seq = w1 & 0x7FF, w2 & 0x3FFF
        body = p[6:7 + ln]; ok = synth.crc16_ccitt(body[:-2]) == struct.unpack(">H", body[-2:])[0]
        gap = 0 if last is None else (seq - last - 1) & 0x3FFF; last = seq
        pl.append((apid, seq, ts(d, seq), ok if d.name == "postgres" else int(ok), gap))
    cur.executemany(f"INSERT INTO packet_log VALUES ({P},{P},{P},{P},{P})", pl)
    # drop 5 samples to create a data gap for Q05
    cur.execute(f"DELETE FROM hk_sample WHERE channel_id = 1 AND t > {P} AND t < {P}", (ts(d, 20000), ts(d, 20060)))
    con.commit()
    return len(rows), len(e['t'])


def run_all(con, d, show=True):
    out = {}
    for qid, desc, sql in Q(d):
        cur = con.cursor(); cur.execute(sql)
        rows = cur.fetchall() if cur.description else [("rows affected", cur.rowcount)]
        out[qid] = rows
        if show:
            print(f"\n-- {qid} {desc}  [{len(rows)} rows]")
            for r in rows[:8]: print("  ", tuple(str(x)[:25] for x in r))
    con.commit()
    return out


if __name__ == "__main__":
    if "--print" in sys.argv:
        for name in ("sqlite", "postgres"):
            with open(os.path.join(HERE, f"queries_{name}.sql"), "w") as f:
                for qid, desc, sql in Q(Dialect(name)): f.write(f"-- {qid} {desc}{sql};\n\n")
        print("wrote queries_sqlite.sql, queries_postgres.sql"); sys.exit()
    url = sys.argv[sys.argv.index("--pg") + 1] if "--pg" in sys.argv else None
    con, d = connect(url)
    n_hk, n_ev = load(con, d)
    print(f"[{d.name}] loaded {n_hk} HK samples, {n_ev} events")
    run_all(con, d)
