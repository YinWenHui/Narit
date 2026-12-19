"""design_kit: fast helpers for architecture/design questions (added by drill round 1, 19 Dec 2026).
fmea(rows)            -> markdown failure-mode table with RPN = S*O*D, sorted
mermaid_eam(...)      -> Edge/Middleware/Application Mermaid flowchart text
store_forward(...)    -> onboard + ground buffer sizing, drain time, worst-case alarm latency
group_alarms(...)     -> collapse an alarm storm into root-cause incidents (dependency tree + time window)
All numbers you pass in are YOUR assumptions: label them (assumed) in the answer."""
import numpy as np
from dataclasses import dataclass

def fmea(rows, top=None):
    """rows: list of (component, failure_mode, effect, S, O, D, detection, mitigation); S,O,D in 1..10.
    D = 10 means hard to detect. Returns markdown table sorted by RPN (desc)."""
    out = []
    for r in rows:
        c, m, e, s, o, d, det, mit = r
        out.append((s * o * d, c, m, e, s, o, d, det, mit))
    out.sort(key=lambda x: -x[0])
    if top: out = out[:top]
    lines = ['| # | component | failure mode | effect | S | O | D | RPN | detection | mitigation |',
             '|---|---|---|---|---|---|---|---|---|---|']
    for i, (rpn, c, m, e, s, o, d, det, mit) in enumerate(out, 1):
        lines.append(f'| {i} | {c} | {m} | {e} | {s} | {o} | {d} | **{rpn}** | {det} | {mit} |')
    return '\n'.join(lines)

def mermaid_eam(edge, middleware, application, links, title=None):
    """edge/middleware/application: dict id->label. links: list of (src, dst, label or '').
    Returns Mermaid 'flowchart LR' with 3 subgraphs. Paste into Notion/Obsidian/mermaid.live."""
    def sg(name, d):
        body = '\n'.join(f'    {k}["{v}"]' for k, v in d.items())
        return f'  subgraph {name}\n{body}\n  end'
    s = ['flowchart LR']
    if title: s.insert(0, f'%% {title}')
    s += [sg('Edge', edge), sg('Middleware', middleware), sg('Application', application)]
    for a, b, lab in links:
        s.append(f'  {a} -->|{lab}| {b}' if lab else f'  {a} --> {b}')
    return '\n'.join(s)

@dataclass
class SF:
    gen_bps: float; onboard_bytes: float; ground_outage_s: float; downlink_bps: float
    max_gap_s: float; pass_s: float; drain_ok: bool; alarm_latency_s: float
    def report(self):
        mb = 1e6
        return (f'generation {self.gen_bps/1e3:.2f} kbit/s | onboard buffer {self.onboard_bytes/mb:.1f} MB '
                f'| per-pass volume {self.gen_bps*(self.max_gap_s+self.pass_s)/8/mb:.1f} MB vs pass capacity {self.downlink_bps*self.pass_s/8/mb:.1f} MB '
                f'-> drain {"OK" if self.drain_ok else "NOT OK"} | ground queue for outage {self.ground_outage_s/3600:.1f} h '
                f'= {min(self.downlink_bps*min(self.ground_outage_s, self.pass_s), self.gen_bps*(self.max_gap_s+self.pass_s))/8/mb:.1f} MB (backlog actually sent) | worst alarm latency {self.alarm_latency_s/3600:.2f} h')

def store_forward(gen_bps, passes_per_day, pass_min, downlink_bps, missed_passes=1, margin=2.0,
                  ground_outage_h=0.0, light_time_s=1.3, ground_proc_s=60):
    """gen_bps: total generated bit/s (HK+science+overhead). Evenly spaced passes assumed.
    Onboard buffer = data generated over (missed_passes+1) gaps * margin.
    Ground queue = what arrives during a DB outage (bounded by pass length)."""
    day = 86400; pass_s = pass_min * 60
    max_gap = day / passes_per_day - pass_s
    onboard = gen_bps * (max_gap + pass_s) * (missed_passes + 1) * margin / 8
    drain_ok = gen_bps * (day / passes_per_day) <= downlink_bps * pass_s
    latency = max_gap + light_time_s + ground_proc_s   # event just after LOS waits for next AOS
    return SF(gen_bps, onboard, ground_outage_h * 3600, downlink_bps, max_gap, pass_s, drain_ok, latency)

def group_alarms(alarms, parent, window_s=5.0):
    """alarms: list of (t_s, channel). parent: dict channel->upstream channel (e.g. 'bias_V'->'psu_28V').
    Alarms within window_s whose ancestor also alarmed are folded under the top-most alarmed ancestor.
    Returns list of incidents: {'root','t0','children'}."""
    def chain(ch):
        out = [ch]
        while ch in parent: ch = parent[ch]; out.append(ch)
        return out
    alarms = sorted(alarms); incidents = []
    for t, ch in alarms:
        placed = False
        for inc in incidents:
            if t - inc['t0'] <= window_s and (inc['root'] in chain(ch) or ch in inc['children']):
                inc['children'].append(ch); placed = True; break
        if not placed:
            # if this alarm is an ancestor of an open incident's root, it becomes the new root
            # merge ALL open incidents under this ancestor (siblings may have alarmed first; Codex review PR 7)
            hit = [inc for inc in incidents if t - inc['t0'] <= window_s and ch in chain(inc['root'])]
            if hit:
                m = {'root': ch, 't0': min(i['t0'] for i in hit), 'children': []}
                for inc in hit: m['children'] += [inc['root']] + inc['children']; incidents.remove(inc)
                incidents.append(m); placed = True
        if not placed: incidents.append({'root': ch, 't0': t, 'children': []})
    return incidents


# ---------------------------------------------------------------- drill R11 helpers
def merge_best(copies, key=('apid', 'seq', 'obt')):
    """Multi-station / multi-delivery merge: several copies of the same frame arrive (station A, B, CNSA
    re-delivery). Keep ONE per key: CRC-ok beats bad, then fewer bit errors (if known), then earliest arrival.
    copies: dicts with key fields + crc_ok, arrival, src. Returns (best list, stats)."""
    best = {}
    for c in copies:
        k = tuple(c[f] for f in key); r = (not c['crc_ok'], c.get('bit_err', 0), c['arrival'])
        if k not in best or r < best[k][0]: best[k] = (r, c)
    out = [v[1] for v in best.values()]
    st = dict(copies=len(copies), unique=len(out), bad_kept=sum(not c['crc_ok'] for c in out),
              by_src={s: sum(c['src'] == s for c in out) for s in sorted({c['src'] for c in copies})})
    return out, st

def event_budget(rate_hz, ch_hit, bytes_hit=3, hdr=14, hk_bps=200, overhead=1.15):
    """Payload data rate: events * (header + hit channels * bytes) + HK, * packet/frame overhead. Returns bit/s."""
    return (rate_hz * (hdr + ch_hit * bytes_hit) * 8 + hk_bps) * overhead

def backlog_drain(gen_per_day, capacity_per_day, outage_days, burst_factor=1.0, burst_days=0.0):
    """Ground ingest backlog after an outage (+ optional burst, e.g. solar particle event).
    Backlog = outage * gen + extra burst volume; drains at (capacity - gen). Returns dict."""
    extra = gen_per_day * (burst_factor - 1) * burst_days
    backlog = gen_per_day * outage_days + extra; spare = capacity_per_day - gen_per_day
    return dict(backlog=backlog, spare_per_day=spare, drain_days=(backlog / spare if spare > 0 else float('inf')))


# ---------------------------------------------------------------- drill R22 helpers (19 Dec): availability, queueing, zones
def availability(chain):
    """chain: list of stages in SERIES; each stage = float A or list of floats (redundant PARALLEL units, any one is enough).
    Returns end-to-end availability and per-stage values. A = MTBF/(MTBF+MTTR)."""
    per = []
    for s in chain:
        if isinstance(s, (list, tuple)):
            u = 1.0
            for a in s: u *= (1 - a)
            per.append(1 - u)
        else: per.append(float(s))
    tot = 1.0
    for a in per: tot *= a
    return tot, per

def erlang_c(lam, mu, c):
    """M/M/c: probability an arrival waits, mean wait Wq (same time unit as 1/mu). lam arrivals/s, mu service/s per worker."""
    import math
    a = lam / mu; rho = a / c
    if rho >= 1: return 1.0, float('inf'), rho
    s = sum(a**k / math.factorial(k) for k in range(c)); top = a**c / math.factorial(c) / (1 - rho)
    pw = top / (s + top); return pw, pw / (c * mu - lam), rho

def workers_for_wait(lam, mu, max_wait_s, c_max=256):
    for c in range(1, c_max + 1):
        pw, wq, rho = erlang_c(lam, mu, c)
        if wq <= max_wait_s: return c, pw, wq, rho
    return None


# ---------------------------------------------------------------- drill R32 helpers (20 Dec): edge trade, decision matrix, latency MC
def onboard_tradeoff(events_per_s, bits_per_event, reduction, e_compute_J_per_event, e_tx_J_per_bit, downlink_bps):
    """Process onboard (send reduction*bits) vs send raw. Returns dict of power (W) and downlink use (fraction)."""
    raw_bps = events_per_s * bits_per_event; red_bps = raw_bps * reduction
    return dict(raw_bps=raw_bps, reduced_bps=red_bps,
                P_raw_W=raw_bps * e_tx_J_per_bit, P_onboard_W=red_bps * e_tx_J_per_bit + events_per_s * e_compute_J_per_event,
                link_raw=raw_bps / downlink_bps, link_onboard=red_bps / downlink_bps)

def decision_matrix(options, weights):
    """options: name -> {criterion: score 1..5}; weights: criterion -> weight. Returns ranking and, per criterion,
    the weight multiplier (x0.25..x4) at which the winner changes (None = robust)."""
    def rank(w):
        tot = {o: sum(w[c] * s[c] for c in w) / sum(w.values()) for o, s in options.items()}
        return sorted(tot.items(), key=lambda kv: -kv[1])
    base = rank(weights); win = base[0][0]; flips = {}
    for c in weights:
        flips[c] = None
        for m in (0.25, 0.5, 2, 3, 4):
            w = dict(weights); w[c] *= m; r = rank(w)[0][0]
            if r != win: flips[c] = (m, r); break
    return base, flips

def latency_mc(stages, n=100000, seed=0):
    """stages: name -> callable(rng, n) returning samples (s). Returns per-stage median and total P50/P95/P99."""
    import numpy as np
    rng = np.random.default_rng(seed); tot = 0; per = {}
    for k, f in stages.items():
        x = f(rng, n); per[k] = float(np.median(x)); tot = tot + x
    return per, {p: float(np.percentile(tot, p)) for p in (50, 95, 99)}


# ---- R42: SPOF finder, backup RPO/RTO, multi-year storage plan ----
def spof(edges, src, dst):
    """Nodes whose removal breaks every src->dst path (single points of failure).
    edges: list of (a, b) directed. Brute force BFS per node (fine for < 200 nodes)."""
    from collections import defaultdict, deque
    g = defaultdict(list)
    for a, b in edges: g[a].append(b)
    nodes = {n for e in edges for n in e} - {src, dst}
    def reach(skip):
        seen, q = {src}, deque([src])
        while q:
            u = q.popleft()
            for v in g[u]:
                if v != skip and v not in seen: seen.add(v); q.append(v)
        return dst in seen
    assert reach(None), 'no path at all'
    return sorted(n for n in nodes if not reach(n))


def backup_options(gb_per_day, options):
    """options: {name: dict(interval_h, offsite(bool), restore_mb_s, full_tb or None)}.
    Worst-case RPO = interval (+ offsite lag); RTO = data to restore / restore speed.
    offsite_rpo_h: worst data loss if the whole site is lost (inf when no offsite copy).
    Returns rows (name, rpo_h, rpo_site_loss_h, rto_h, survives_site_loss)."""
    rows = []
    for n, o in options.items():
        rpo = o['interval_h']
        size_mb = o['restore_tb'] * 1e6
        rto = size_mb / o['restore_mb_s'] / 3600 + o.get('setup_h', 0)
        rpo_site = o.get('offsite_rpo_h', rpo + o.get('offsite_lag_h', 0) if o['offsite'] else float('inf'))
        rows.append((n, rpo, rpo_site, round(rto, 1), o['offsite']))
    return rows


def storage_plan(gb_day_raw, years, versions_kept=2, replicas=2, growth_per_year=0.0,
                 l1_factor=1.5, l2_factor=0.2, ext_years=0):
    """Cumulative archive TB per year: raw L0 kept forever, L1/L2 x versions_kept, x replicas.
    growth_per_year: rate increase (e.g. higher cadence). Returns list of (year, TB)."""
    out, tot, rate = [], 0.0, gb_day_raw
    for y in range(1, years + ext_years + 1):
        yr = rate * 365 / 1e3
        tot += yr * (1 + versions_kept * (l1_factor + l2_factor))
        out.append((y, round(tot * replicas, 2))); rate *= 1 + growth_per_year
    return out


# ---- R52: TCO on-prem vs cloud, quorum stale-read probability, load-shedding plan ----
def tco(years, onprem, cloud):
    """onprem: dict(capex, opex_y, refresh_y=None, refresh_capex=0); cloud: dict(tb0, tb_growth_y,
    usd_tb_month, egress_tb_month, usd_egress_tb, compute_usd_month). Returns per-year cumulative lists."""
    a, c, A, C = [], [], 0.0, 0.0
    for y in range(1, years + 1):
        A += (onprem['capex'] if y == 1 else 0) + onprem['opex_y']
        if onprem.get('refresh_y') and y > 1 and (y - 1) % onprem['refresh_y'] == 0: A += onprem['refresh_capex']
        tb = cloud['tb0'] + cloud['tb_growth_y'] * (y - 0.5)
        C += 12 * (tb * cloud['usd_tb_month'] + cloud['egress_tb_month'] * cloud['usd_egress_tb'] + cloud['compute_usd_month'])
        a.append(round(A)); c.append(round(C))
    return a, c


def quorum_stale(N, R, W, lag_mean_s, read_after_s, n=200000, seed=0):
    import numpy as np
    """Monte Carlo: write acked after W of N replicas; others apply after Exp(lag_mean) delay.
    Read at read_after_s contacts R random replicas; stale if none has the write yet.
    R + W > N -> always fresh (overlap)."""
    rng = np.random.default_rng(seed)
    lag = rng.exponential(lag_mean_s, (n, N)); lag.sort(axis=1)
    lag[:, :W] = 0.0                                   # the W fastest are synchronous
    has = lag <= read_after_s
    pick = np.argsort(rng.random((n, N)), axis=1)[:, :R]
    fresh = np.take_along_axis(has, pick, axis=1).any(axis=1)
    return 1 - fresh.mean()


def shed_plan(features, capacity):
    """features: list of (name, priority (1 = most important), load). Keep by priority until capacity.
    Returns (kept, shed, used)."""
    kept, shed, used = [], [], 0.0
    for name, pr, load in sorted(features, key=lambda f: f[1]):
        if used + load <= capacity: kept.append(name); used += load
        else: shed.append(name)
    return kept, shed, used


# ---------------------------------------------------------------- drill R62 helpers
def restore_critical_path(tasks):
    """tasks: {name: (duration_h, [deps])}. Earliest finish per task (topological), critical path to the latest.
    Returns (total_h, path list, finish dict)."""
    fin, pred = {}, {}
    def f(n):
        if n in fin: return fin[n]
        d, deps = tasks[n]; best, bp = 0.0, None
        for p in deps:
            if f(p) > best: best, bp = fin[p], p
        fin[n] = best + d; pred[n] = bp; return fin[n]
    for n in tasks: f(n)
    end = max(fin, key=fin.get); path = [end]
    while pred[path[-1]]: path.append(pred[path[-1]])
    return fin[end], path[::-1], fin

def burn_rate_alert(good, slo=0.999, windows=((1, 14.4), (6, 6.0)), step_h=1/60, min_bad=3):
    """Multi-window burn-rate alerting (SRE): burn = error rate / (1 - slo). Alert when the burn over BOTH the long
    window and its 1/12 short window exceeds the threshold (fast-page 1 h @ 14.4 = 2 % budget in 1 h; 6 h @ 6).
    good: boolean per step. min_bad: also need >= min_bad bad steps in the long window (coarse 1-min SLI at 99.9 %:
    14.4x over 1 h = 0.86 bad min, so ONE blip would page). Returns list of (window_h, first alert index or None)."""
    g = np.asarray(good, float); bad = 1 - g; out = []
    for w_h, thr in windows:
        n = max(1, int(w_h / step_h)); ns = max(1, n // 12)
        c = np.cumsum(np.r_[0, bad]); idx = np.arange(len(g))
        lo = np.maximum(idx + 1 - n, 0); los = np.maximum(idx + 1 - ns, 0)
        burn = (c[idx + 1] - c[lo]) / (idx + 1 - lo) / (1 - slo); burn_s = (c[idx + 1] - c[los]) / (idx + 1 - los) / (1 - slo)
        hit = np.nonzero((burn > thr) & (burn_s > thr) & (idx + 1 >= n) & (c[idx + 1] - c[lo] >= min_bad))[0]
        out.append((w_h, int(hit[0]) if len(hit) else None))
    return out

def time_budget(items, requirement):
    """items: [(name, value, 'bias'|'random')] same unit. Total = sum|bias| + RSS(random) (conservative mix).
    Returns (total, margin = requirement/total, dominant item)."""
    b = sum(abs(v) for _, v, k in items if k == 'bias'); r = np.sqrt(sum(v * v for _, v, k in items if k == 'random'))
    dom = max(items, key=lambda x: abs(x[1]))[0]; tot = b + r; return tot, requirement / tot, dom

# --- drill R72 (architecture cycle 8): fault tree w/ common cause, Markov availability w/ coverage, CRDT merge ---
def fault_tree(cut_sets, p):
    """Top-event probability from minimal cut sets (rare-event approx + exact by inclusion-exclusion if <= 12 sets).
    cut_sets: list of sets of basic-event names; p: {event: probability}. Returns (rare_approx, exact, ranked [(set, prob)])."""
    from itertools import combinations
    from math import prod
    cs = [frozenset(c) for c in cut_sets]; pc = [(c, prod(p[e] for e in c)) for c in cs]
    rare = sum(v for _, v in pc); exact = None
    if len(cs) <= 12:
        exact = 0.0
        for k in range(1, len(cs) + 1):
            for comb in combinations(cs, k): exact += (-1) ** (k + 1) * prod(p[e] for e in frozenset().union(*comb))
    return rare, exact, sorted(pc, key=lambda x: -x[1])

def beta_factor(p_total, beta):
    """Common-cause split: independent part (1-beta) p, common-cause part beta p (fails all redundant units)."""
    return (1 - beta) * p_total, beta * p_total

def markov_standby(lam, mu, coverage, mu_manual=None):
    """Active/standby pair, failure rate lam each (active only), repair mu, failover succeeds with prob coverage;
    uncovered failure -> service down until manual recovery mu_manual (default mu).
    States: 0 both ok, 1 one failed (serving), 2 down (both failed), 3 down (uncovered, failover failed).
    Returns (availability, downtime min/yr, state probs)."""
    import numpy as np
    mm = mu if mu_manual is None else mu_manual
    Q = np.zeros((4, 4))
    Q[0, 1] = lam * coverage; Q[0, 3] = lam * (1 - coverage)
    Q[1, 0] = mu; Q[1, 2] = lam
    Q[2, 1] = mu
    Q[3, 1] = mm
    np.fill_diagonal(Q, -Q.sum(1))
    A = np.vstack([Q.T, np.ones(4)]); b = np.r_[np.zeros(4), 1]
    pi = np.linalg.lstsq(A, b, rcond=None)[0]; av = pi[0] + pi[1]
    return av, (1 - av) * 525960, pi

class GCounter:
    """CRDT grow-only counter: per-site slots, merge = element-wise max (commutative, idempotent, associative)."""
    def __init__(self, site): self.site, self.c = site, {}
    def inc(self, n=1): self.c[self.site] = self.c.get(self.site, 0) + n
    def merge(self, other):
        for k, v in other.c.items(): self.c[k] = max(self.c.get(k, 0), v)
    def value(self): return sum(self.c.values())
