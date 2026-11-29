"""Power rankings as a prediction.

Backward strength is expected fantasy points from usage (targets by depth, carries, attempts), not the points that landed, taken
from the best lineup each roster could have set that week, scaled by the owner's measured lineup efficiency. Forward strength is the
roster's projected best lineup over the next four weeks (the GM desk's blend). The two meet in a Bayesian posterior for each team's
weekly score, older weeks decaying; the published rank is the median of that posterior's rank distribution with an 80 percent range.

Before anything ships, the recipe is backtested on 2023-2025 at every week 4 through 13 against the next four weeks (rank correlation
with points scored and head-to-head picks) and against the three naive rankings people use: the standings, points for, last three weeks.

Usage: python3 build/power.py [--backtest] [--settle]
Writes data/power/wk<N>.json (frozen, with predictions), data/power/latest.json, data/power/backtest.json, data/power/record.json.
"""
import json, os, sys, math, random, collections, datetime, csv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MYARGS = [a for a in sys.argv[1:] if a.startswith('--')]
# the projection layer and the live rosters come from the GM desk, up to the simulation
_src = open(os.path.join(ROOT, 'build', 'gm2.py')).read()
_head = _src.split("# ---------------- the season, simulated ----------------")[0]
_head = _head.replace("if __name__ == '__main__' and '--backtest' in ARGS:", "if False:")
sys.argv = [os.path.join(ROOT, 'build', 'gm2.py')]
exec(compile(_head, os.path.join(ROOT, 'build', 'gm2.py'), 'exec'))
ARGS = MYARGS; sys.argv = ['power.py'] + ARGS
SCHEDULE = {int(w): v for w, v in S['schedule'].items()}

OUTD = os.path.join(ROOT, 'data', 'power'); os.makedirs(OUTD, exist_ok=True)
HIST = json.load(open(os.path.join(ROOT, 'data', 'raw', 'history', 'allgames.json')))

# ---------------- expected fantasy points from usage ----------------
def adot_bucket(r):
    t = float(r.get('targets') or 0)
    if t <= 0: return None
    a = float(r.get('receiving_air_yards') or 0) / t
    return 0 if a < 3 else 1 if a < 8 else 2 if a < 15 else 3
VAL = {}   # league-average points per opportunity, 2023-2025
def fit_values():
    tgt = collections.defaultdict(lambda: [0.0, 0.0]); car = collections.defaultdict(lambda: [0.0, 0.0]); att = [0.0, 0.0]
    for (s, pid), wk in STATS.items():
        if s >= SEASON: continue
        for r in wk.values():
            pos = r['position']; b = adot_bucket(r)
            if b is not None:
                pts = float(r.get('receptions') or 0) * SC['rec'] + float(r.get('receiving_yards') or 0) * SC['rec_yd'] + float(r.get('receiving_tds') or 0) * SC['rec_td']
                tgt[(pos, b)][0] += pts; tgt[(pos, b)][1] += float(r['targets'])
            c = float(r.get('carries') or 0)
            if c > 0: car[pos][0] += float(r.get('rushing_yards') or 0) * SC['rush_yd'] + float(r.get('rushing_tds') or 0) * SC['rush_td']; car[pos][1] += c
            a = float(r.get('attempts') or 0)
            if a > 0: att[0] += float(r.get('passing_yards') or 0) * SC['pass_yd'] + float(r.get('passing_tds') or 0) * SC['pass_td'] + float(r.get('passing_interceptions') or 0) * SC['pass_int']; att[1] += a
    VAL['tgt'] = {k: v[0] / v[1] for k, v in tgt.items() if v[1] > 200}
    VAL['car'] = {k: v[0] / v[1] for k, v in car.items() if v[1] > 200}
    VAL['att'] = att[0] / att[1]
fit_values()
def xfp(r):
    """Expected league points for one stat line, from its opportunity alone."""
    pos = r['position']; out = 0.0; t = float(r.get('targets') or 0); b = adot_bucket(r)
    if t: out += t * VAL['tgt'].get((pos, b), VAL['tgt'].get(('WR', 1), 1.6))
    out += float(r.get('carries') or 0) * VAL['car'].get(pos, 0.75) + float(r.get('attempts') or 0) * VAL['att']
    return out
def xfp_week(pid, season, week):
    r = STATS.get((season, pid), {}).get(week)
    return xfp(r) if r else None

# ---------------- rosters and lineups, by week, from the league's own files ----------------
def matchups(season, week):
    f = os.path.join(ROOT, 'data', 'raw', 'history', f'{season}_m{week}.json') if season < SEASON else os.path.join(ROOT, 'data', 'raw', f'matchups_{week}.json')
    try: return json.load(open(f))
    except Exception: return []
def hist_owner(season, rid):
    """Roster ids held steady across seasons in this league; the standings map is the source of truth."""
    return OWN.get(rid)
def optimal(points_by_pid):
    """Best lineup from a {pid: points} map under the league slots."""
    avail = dict(points_by_pid); tot = 0.0
    order = [i for i, s in enumerate(SLOTS) if s not in FLEX] + [i for i, s in enumerate(SLOTS) if s in FLEX]
    for i in order:
        ok = FLEX.get(SLOTS[i], (SLOTS[i],)); c = sorted((p for p in avail if ppos(p) in ok), key=lambda p: -avail[p])
        if c: tot += avail.pop(c[0])
    return tot
def efficiency(season, before_week):
    """Each owner's lineup efficiency: points started over the best lineup available, over every week before this one, this season and the two before, shrunk to the league mean."""
    num = collections.defaultdict(float); den = collections.defaultdict(float)
    for s in (season - 2, season - 1, season):
        for w in range(1, 15):
            if s == season and w >= before_week: break
            for t in matchups(s, w):
                o = hist_owner(s, t['roster_id']); pp = t.get('players_points') or {}
                if not o or not pp or not t.get('starters'): continue
                started = sum(pp.get(p, 0) or 0 for p in t['starters'] if p and p != '0')
                best = optimal({p: (pp.get(p, 0) or 0) for p in (t.get('players') or []) if p})
                if best > 0: num[o] += started; den[o] += best
    lg = sum(num.values()) / max(1, sum(den.values()))
    out = {}
    for o in OWNERS:
        k = 400.0   # a few weeks of points' worth of prior
        out[o] = (num[o] + lg * k) / (den[o] + k) if den[o] else lg
    return out, lg
def backward(season, week, o_rid, roster, pp_actual):
    """One owner's expected-points best lineup in a played week: usage-based xFP for skill players, actual points for K and DEF."""
    pts = {}
    for p in roster:
        if not p: continue
        if ppos(p) in SKILL:
            v = xfp_week(p, season, week)
            if v is not None: pts[p] = v
        else: pts[p] = pp_actual.get(p, 0) or 0
    return optimal(pts)

# ---------------- the ranking at a point in time ----------------
DECAY = 0.85; PRIOR_W = 3.0; TEAM_SD = 22.0
def rank_at(season, week, forward_fn, n_draw=4000, seed=11):
    """Strength going into `week`: posterior mean of each team's weekly expected score. forward_fn(owner) -> projected best-lineup mean for the next four weeks."""
    eff, lg = efficiency(season, week)
    obs = collections.defaultdict(list)
    for w in range(1, week):
        for t in matchups(season, w):
            o = hist_owner(season, t['roster_id'])
            if not o: continue
            v = backward(season, w, t['roster_id'], t.get('players') or [], t.get('players_points') or {})
            if v > 0: obs[o].append((w, v))
    strength = {}; se = {}
    for o in OWNERS:
        prior = forward_fn(o) * eff[o]
        num = PRIOR_W * prior; den = PRIOR_W
        for w, v in obs[o]:
            wt = DECAY ** (week - 1 - w); num += wt * v * eff[o]; den += wt
        strength[o] = num / den; se[o] = TEAM_SD / math.sqrt(den)
    rng = random.Random(seed); ranks = {o: [] for o in OWNERS}
    for _ in range(n_draw):
        d = {o: rng.gauss(strength[o], se[o]) for o in OWNERS}; srt = sorted(OWNERS, key=lambda o: -d[o])
        for i, o in enumerate(srt): ranks[o].append(i + 1)
    out = {}
    for o in OWNERS:
        r = sorted(ranks[o]); out[o] = {'strength': round(strength[o], 1), 'se': round(se[o], 1), 'rank': r[len(r) // 2], 'lo': r[int(len(r) * .1)], 'hi': r[int(len(r) * .9)], 'eff': round(eff[o], 3),
                                        'forward': round(forward_fn(o), 1), 'backward': round(sum(v for _, v in obs[o]) / max(1, len(obs[o])), 1)}
    return out

# ---------------- backtest: 2023-2025, weeks 4-13, against the next four weeks ----------------
def spearman(xs, ys):
    def rk(v):
        s = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v)
        for i, j in enumerate(s): r[j] = i + 1
        return r
    a, b = rk(xs), rk(ys); n = len(a)
    return 1 - 6 * sum((a[i] - b[i]) ** 2 for i in range(n)) / (n * (n * n - 1))
def hist_games(season):
    g = collections.defaultdict(list)
    for x in HIST:
        if x['season'] == str(season) and not x.get('playoff'): g[x['week']].append(x)
    return g
def backtest():
    res = {'model': [], 'standings': [], 'points': [], 'last3': []}; picks = {k: [0, 0] for k in res}
    details = []
    for season in (2023, 2024, 2025):
        games = hist_games(season)
        for week in range(4, 14):
            # what each roster held going into the week: the matchup file of the week before
            held = {}
            for t in matchups(season, week - 1):
                o = hist_owner(season, t['roster_id'])
                if o: held[o] = [p for p in (t.get('players') or []) if p]
            if len(held) < 12: continue
            def fwd(o):
                tot = 0.0; n = 0
                for w in range(week, min(week + 4, 15)):
                    tot += optimal({p: project(p, season, w, allow_injury=False)[0] for p in held[o] if ppos(p) in SKILL}); n += 1
                return tot / max(1, n) + 16.0   # kicker and defense at a league-average pair
            r = rank_at(season, week, fwd, n_draw=400)
            # the naive rankings, from the same information
            scores = collections.defaultdict(list); wins = collections.Counter()
            for w in range(1, week):
                wk = games[w]; by = {x['owner']: x['pts'] for x in wk}
                med = sorted(by.values()); cut = (med[5] + med[6]) / 2 if len(med) >= 7 else 0
                for x in wk:
                    scores[x['owner']].append(x['pts'])
                    if x['pts'] > x['opp_pts']: wins[x['owner']] += 1
                    if x['pts'] > cut: wins[x['owner']] += 1
            rankings = {'model': {o: r[o]['rank'] for o in OWNERS},
                        'standings': {o: i + 1 for i, o in enumerate(sorted(OWNERS, key=lambda o: (-wins[o], -sum(scores[o]))))},
                        'points': {o: i + 1 for i, o in enumerate(sorted(OWNERS, key=lambda o: -sum(scores[o])))},
                        'last3': {o: i + 1 for i, o in enumerate(sorted(OWNERS, key=lambda o: -sum(scores[o][-3:])))}}
            # the next four weeks
            fut = collections.defaultdict(float); h2h = []
            for w in range(week, min(week + 4, 15)):
                for x in games[w]:
                    fut[x['owner']] += x['pts']
                    if x['owner'] < x['opp']: h2h.append((x['owner'], x['opp'], x['pts'] > x['opp_pts']))
            if not fut: continue
            for k, rk_ in rankings.items():
                res[k].append(spearman([rk_[o] for o in OWNERS], [-fut[o] for o in OWNERS]))
                for a, b, a_won in h2h:
                    pick_a = rk_[a] < rk_[b]; picks[k][0] += (pick_a == a_won); picks[k][1] += 1
            details.append({'season': season, 'week': week, 'spearman': {k: round(res[k][-1], 3) for k in res}})
    summary = {k: {'spearman': round(sum(v) / len(v), 3), 'picks': round(picks[k][0] / max(1, picks[k][1]), 3), 'n_weeks': len(v), 'n_games': picks[k][1]} for k, v in res.items()}
    return summary, details

# ---------------- this week, frozen ----------------
def live_forward(o):
    tot = 0.0; n = 0
    for w in range(CUR_WEEK, min(CUR_WEEK + 4, LAST_REG + 1)):
        tot += best_lineup(ROSTER[o], w)[0]; n += 1
    return tot / max(1, n)
def freeze():
    r = rank_at(SEASON, CUR_WEEK, live_forward)
    prev_f = os.path.join(OUTD, f'wk{CUR_WEEK - 1}.json'); prev = json.load(open(prev_f))['ranking'] if os.path.exists(prev_f) else {}
    games = SCHEDULE.get(CUR_WEEK, [])
    preds = []
    for a, b in games:
        sa, sb = r[a]['strength'], r[b]['strength']; sd = math.sqrt(2) * TEAM_SD
        pa = 0.5 * (1 + math.erf((sa - sb) / (sd * math.sqrt(2))))
        preds.append({'a': a, 'b': b, 'p_a': round(pa, 3), 'pick': a if pa >= 0.5 else b})
    order = sorted(OWNERS, key=lambda o: (r[o]['rank'], -r[o]['strength']))
    out = {'season': SEASON, 'week': CUR_WEEK, 'frozen': datetime.datetime.now().strftime('%A %B %-d, %-I:%M %p'),
           'recipe': ("Backward: expected points from usage (targets by depth, carries, attempts) in the best lineup each roster could have set, times the owner's lineup efficiency, older weeks decaying at 0.85. "
                      "Forward: the roster's projected best lineup for the next four weeks, weighted as three weeks of evidence. Rank is the median of the posterior's rank draws; the range is 10th to 90th percentile."),
           'ranking': {o: dict(r[o], prev=prev.get(o, {}).get('rank'), record=f"{STAND[o]['w']}-{STAND[o]['l']}") for o in OWNERS}, 'order': order, 'predictions': preds}
    json.dump(out, open(os.path.join(OUTD, f'wk{CUR_WEEK}.json'), 'w'), indent=1); json.dump(out, open(os.path.join(OUTD, 'latest.json'), 'w'), indent=1)
    return out
def settle():
    """Score every frozen week that has been played: picks against results, rank against points scored that week."""
    rec = {'weeks': [], 'picks': [0, 0], 'spearman': []}
    for f in sorted(os.listdir(OUTD)):
        if not f.startswith('wk') or not f.endswith('.json'): continue
        fz = json.load(open(os.path.join(OUTD, f))); w = fz['week']
        wk = next((x for x in S['weeks'] if x['week'] == w), None)
        if not wk: continue
        pts = {o: wk['teams'][o]['pts'] for o in OWNERS}; hits = 0
        for p in fz['predictions']:
            won = p['a'] if pts[p['a']] > pts[p['b']] else p['b']; hits += (won == p['pick'])
        rho = spearman([fz['ranking'][o]['rank'] for o in OWNERS], [-pts[o] for o in OWNERS])
        rec['weeks'].append({'week': w, 'picks': f"{hits}/{len(fz['predictions'])}", 'spearman': round(rho, 3), 'top': max(OWNERS, key=lambda o: pts[o]), 'top_rank': fz['ranking'][max(OWNERS, key=lambda o: pts[o])]['rank']})
        rec['picks'][0] += hits; rec['picks'][1] += len(fz['predictions']); rec['spearman'].append(rho)
    rec['spearman_avg'] = round(sum(rec['spearman']) / len(rec['spearman']), 3) if rec['spearman'] else None
    json.dump(rec, open(os.path.join(OUTD, 'record.json'), 'w'), indent=1); return rec

if __name__ == '__main__':
    if '--backtest' in ARGS:
        summary, details = backtest()
        json.dump({'summary': summary, 'details': details, 'values': {k: {str(a): round(b, 3) for a, b in v.items()} if isinstance(v, dict) else round(v, 3) for k, v in VAL.items()}}, open(os.path.join(OUTD, 'backtest.json'), 'w'), indent=1)
        print('Backtest 2023-2025, weeks 4-13, scored on the next four weeks:')
        for k, v in summary.items(): print(f"  {k:10} rank correlation {v['spearman']:+.3f}   head-to-head picks {v['picks']:.1%}   ({v['n_weeks']} weeks, {v['n_games']} games)")
    if '--settle' in ARGS:
        rec = settle(); print('record:', rec['picks'], rec['spearman_avg'])
    if '--backtest' not in ARGS:
        out = freeze()
        print(f"Power rankings, Week {CUR_WEEK}:")
        for i, o in enumerate(out['order']):
            r = out['ranking'][o]; print(f"  {i + 1:>2} {o:8} {r['record']:>5}  strength {r['strength']:6.1f} ±{r['se']:.1f}  range {r['lo']}-{r['hi']}  eff {r['eff']:.3f}  fwd {r['forward']:.1f} back {r['backward']:.1f}" + (f"  (was {r['prev']})" if r['prev'] else ''))
        print('  picks:', ', '.join(f"{p['pick']} over {p['b'] if p['pick'] == p['a'] else p['a']} {max(p['p_a'], 1 - p['p_a']):.0%}" for p in out['predictions']))
