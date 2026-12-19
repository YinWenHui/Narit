"""Round 34 (20 Dec): back end cycle 4, harder. Run: python r34.py"""
from _drill import *
import sqlite3, json, stream_kit as sk

@drill('R34.1', 'two operators edit the same alert: lost update vs ETag/If-Match')
def r341():
    con = sqlite3.connect(':memory:'); s = sk.AlertStore(con); con.execute("INSERT INTO alert(id,state,note) VALUES(1,'unack','')"); con.commit()
    a = s.get(1); b = s.get(1)                                         # both read version 1
    r1 = s.update(1, a[3], state='ack', note='A: known heater cycle')  # A wins
    r2 = s.update(1, b[3], state='shelved', note='B: shelve 1 h')     # B used stale version -> 412
    print('A ->', r1, '| B ->', r2, '| row', s.get(1))
    b2 = s.get(1); r3 = s.update(1, b2[3], note=b2[2] + ' | B: agreed'); print('B re-reads and merges ->', r3, s.get(1))
    assert (r1, r2, r3) == (200, 412, 200) and s.get(1)[3] == 3
    print('naive last-write-wins would have silently replaced A\'s ack with B\'s shelve')

@drill('R34.2', 'transactional outbox: alert row + notification without dual-write loss')
def r342():
    con = sqlite3.connect(':memory:'); ob = sk.Outbox(con); got = []; seen = set()
    def publish(mid, p):
        got.append(mid)
    def consumer_dedupe(ids):
        out = []
        for m in ids:
            if m not in seen: seen.add(m); out.append(m)
        return out
    for i in range(5): ob.raise_alert('bus_V', 26.5 + i * .1)
    try: ob.raise_alert('temp', 60, crash_before_commit=True)
    except RuntimeError: pass
    try: ob.relay(publish, crash_after_publish_at=2)
    except RuntimeError: pass
    ob.relay(publish)                                                   # relay restarts
    n_alert = con.execute('SELECT COUNT(*) FROM alert2').fetchone()[0]; delivered = consumer_dedupe(got)
    print(f'alerts stored {n_alert} (crashed one rolled back with its message), published {len(got)} msgs incl. 1 re-send, after consumer dedupe {len(delivered)}')
    assert n_alert == 5 and len(got) == 6 and len(delivered) == 5

@drill('R34.3', 'who sees what: NARIT team / partner / public with 12-month embargo')
def r343():
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE product(id INT, level INT, t_end TEXT, partner_share INT)')
    con.executemany('INSERT INTO product VALUES(?,?,?,?)', [(1, 1, '2025-06-01', 0), (2, 2, '2025-06-01', 1), (3, 2, '2026-10-01', 1), (4, 3, '2025-11-30', 0), (5, 3, '2025-12-25', 0)])
    for role in ('narit_team', 'partner', 'public'):
        ids = [r[0] for r in con.execute(sk.EMBARGO_SQL, dict(role=role, now='2026-12-20', embargo_days=365))]
        print(f'{role:10s} sees {ids}')
    pub = [r[0] for r in con.execute(sk.EMBARGO_SQL, dict(role='public', now='2026-12-20', embargo_days=365))]
    assert pub == [2, 4]
    print('enforce in the DB (PostgreSQL RLS policies) or one API layer, never only in the UI; role from the auth token, not a query parameter')
