"""The GM desk, deep version. Projections from the play-level stats (nflverse), not from a service; a backtest against Sleeper's
market; a Monte Carlo of the rest of the season under this league's rules (head-to-head plus the median, six-team playoffs);
moves scored by the change in title and playoff odds; owner tendencies from every transaction and lineup since 2023; waiver
bids priced against the other eleven budgets; a ledger that settles every call against what happened.

Usage: python3 build/gm2.py [Owner] [--backtest] [--settle] [--page]
Raw data lives in data/nfl (nflverse weekly stats 2023-2026, snap counts, games with Vegas lines, injuries, player map) and
data/nfl/sleeper_proj_hist.json (Sleeper's own weekly projections, the market). K and DEF are the one place the market is used
for the projection itself, since the raw files carry no kicking or team-defense lines.
"""
import csv, json, os, sys, math, random, time, itertools, datetime, collections, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NFL = os.path.join(ROOT, 'data', 'nfl')
ARGS = [a for a in sys.argv[1:] if a.startswith('--')]
ME = next((a for a in sys.argv[1:] if not a.startswith('--')), 'Tanner')
L = json.load(open(os.path.join(ROOT, 'data', 'raw', 'league.json'))); SEASON = int(L['season']); LEAGUE = L['league_id']
S = json.load(open(os.path.join(ROOT, 'data', 'season.json')))
P = json.load(open(os.path.join(ROOT, 'data', 'raw', 'players.json')))
SC = L['scoring_settings']
OWN = {s['roster_id']: s['owner'] for s in S['standings']}; OWNERS = list(OWN.values()); STAND = {s['owner']: s for s in S['standings']}
SLOTS = [p for p in L['roster_positions'] if p != 'BN']; BENCH = L['roster_positions'].count('BN'); FLEX = {'FLEX': ('RB', 'WR', 'TE')}
PLAYOFF_START = int(L['settings'].get('playoff_week_start') or 15); PLAYOFF_TEAMS = int(L['settings'].get('playoff_teams') or 6)
DEADLINE = int(L['settings'].get('trade_deadline') or 11); BUDGET = int(L['settings'].get('waiver_budget') or 100)
SKILL = ('QB', 'RB', 'WR', 'TE'); LAST_REG = PLAYOFF_START - 1; LAST = 17
def get(u):
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60))

# ---------------- ids: nflverse gsis -> sleeper ----------------
GSIS2SL = {}
for pid, p in P.items():
    g = p.get('gsis_id')
    if g: GSIS2SL[g.strip()] = pid
NAME2SL = {}
for pid, p in P.items():
    if p.get('full_name') and p.get('position') in SKILL: NAME2SL.setdefault((p['full_name'].lower(), p['position']), pid)
def sl(row):
    g = row.get('player_id', '').strip()
    if g in GSIS2SL: return GSIS2SL[g]
    return NAME2SL.get((row.get('player_display_name', '').lower(), row.get('position', '')))
def pname(pid): return (P.get(pid) or {}).get('full_name') or pid
def ppos(pid): return (P.get(pid) or {}).get('position') or ('DEF' if pid.isupper() and len(pid) <= 3 else '?')
def pteam(pid): return (P.get(pid) or {}).get('team')
def pinj(pid): return (P.get(pid) or {}).get('injury_status') or ''

# ---------------- raw weekly stats -> league points ----------------
def fpts(r):
    f = lambda k: float(r.get(k) or 0)
    return (f('passing_yards') * SC.get('pass_yd', 0) + f('passing_tds') * SC.get('pass_td', 0) + f('passing_interceptions') * SC.get('pass_int', 0)
            + f('passing_2pt_conversions') * SC.get('pass_2pt', 0) + f('carries') * 0 + f('rushing_yards') * SC.get('rush_yd', 0) + f('rushing_tds') * SC.get('rush_td', 0)
            + f('rushing_2pt_conversions') * SC.get('rush_2pt', 0) + f('receptions') * SC.get('rec', 0) + f('receiving_yards') * SC.get('rec_yd', 0)
            + f('receiving_tds') * SC.get('rec_td', 0) + f('receiving_2pt_conversions') * SC.get('rec_2pt', 0)
            + (f('rushing_fumbles_lost') + f('receiving_fumbles_lost') + f('sack_fumbles_lost')) * SC.get('fum_lost', 0) + f('special_teams_tds') * SC.get('st_td', 0))
TEAMFIX = {'LA': 'LAR', 'WSH': 'WAS', 'JAC': 'JAX', 'OAK': 'LV', 'SD': 'LAC', 'STL': 'LAR'}   # nflverse codes -> Sleeper codes
STATS = collections.defaultdict(dict)   # (season, pid) -> {week: row}
for season in (2023, 2024, 2025, 2026):
    for r in csv.DictReader(open(os.path.join(NFL, f'stats_player_week_{season}.csv'))):
        if r['season_type'] != 'REG' or r['position'] not in SKILL: continue
        pid = sl(r)
        if not pid: continue
        r['_pts'] = fpts(r); STATS[(season, pid)][int(r['week'])] = r
SNAP = collections.defaultdict(dict)   # (season, name, team) -> {week: pct}
for season in (2023, 2024, 2025, 2026):
    for r in csv.DictReader(open(os.path.join(NFL, f'snap_counts_{season}.csv'))):
        if r['game_type'] != 'REG' or r['position'] not in SKILL: continue
        try: SNAP[(season, r['player'].lower(), TEAMFIX.get(r['team'], r['team']))][int(r['week'])] = float(r['offense_pct'] or 0)
        except ValueError: pass
GAMES = []
for g in csv.DictReader(open(os.path.join(NFL, 'games.csv'))):
    if g['game_type'] != 'REG': continue
    g['home_team'] = TEAMFIX.get(g['home_team'], g['home_team']); g['away_team'] = TEAMFIX.get(g['away_team'], g['away_team']); GAMES.append(g)
def implied(season, week):
    """team -> implied points from the posted total and spread; None when no line yet."""
    out = {}
    for g in GAMES:
        if int(g['season']) != season or int(g['week']) != week or not g.get('total_line') or not g.get('spread_line'): continue
        t, sp = float(g['total_line']), float(g['spread_line'])   # spread_line is from the home side: positive = home favored
        out[g['home_team']] = (t + sp) / 2; out[g['away_team']] = (t - sp) / 2
    return out
IMPLIED = {(s, w): implied(s, w) for s in (2023, 2024, 2025, 2026) for w in range(1, 19)}
SCHED = collections.defaultdict(dict)   # (season, team) -> {week: opponent}
for g in GAMES:
    s = int(g['season']); w = int(g['week']); SCHED[(s, g['home_team'])][w] = g['away_team']; SCHED[(s, g['away_team'])][w] = g['home_team']
def team_avg_implied(season, team):
    v = [IMPLIED[(season, w)].get(team) for w in range(1, 19)]; v = [x for x in v if x]
    return sum(v) / len(v) if v else 22.0
INJ = {}
for r in csv.DictReader(open(os.path.join(NFL, f'injuries_{SEASON}.csv'))):
    if r['season_type'] == 'REG': INJ[(int(r['week']), r['gsis_id'])] = r['report_status'] or ('Q' if 'Limited' in (r['practice_status'] or '') else '')
SL2GSIS = {v: k for k, v in GSIS2SL.items()}

# ---------------- the projection: opportunity x efficiency, shaded by the line ----------------
PRIOR = {  # per-opportunity priors by position, from the 2023-2025 raw files (recomputed below)
    'QB': {}, 'RB': {}, 'WR': {}, 'TE': {}}
def _agg(rows, keys): return {k: sum(float(r.get(k) or 0) for r in rows) for k in keys}
def compute_priors():
    for pos in SKILL:
        rows = [r for (s, pid), wk in STATS.items() for r in wk.values() if r['position'] == pos and s < SEASON]
        a = _agg(rows, ['attempts', 'passing_yards', 'passing_tds', 'passing_interceptions', 'carries', 'rushing_yards', 'rushing_tds', 'targets', 'receptions', 'receiving_yards', 'receiving_tds'])
        PRIOR[pos] = {'ypa': a['passing_yards'] / max(1, a['attempts']), 'td_pa': a['passing_tds'] / max(1, a['attempts']), 'int_pa': a['passing_interceptions'] / max(1, a['attempts']),
                      'ypc': a['rushing_yards'] / max(1, a['carries']), 'td_pc': a['rushing_tds'] / max(1, a['carries']),
                      'catch': a['receptions'] / max(1, a['targets']), 'ypt': a['receiving_yards'] / max(1, a['targets']), 'td_pt': a['receiving_tds'] / max(1, a['targets'])}
compute_priors()
W_RECENT = [1.0, 0.85, 0.7, 0.55, 0.45, 0.35, 0.3, 0.25]   # weight on the most recent games played, newest first
PRIOR_N = {'ypa': 150, 'td_pa': 200, 'int_pa': 200, 'ypc': 60, 'td_pc': 80, 'catch': 30, 'ypt': 40, 'td_pt': 60}
def history(pid, season, before_week):
    """Games played by this man before the week, newest first: this season first, then last season at half weight."""
    out = []
    for w in sorted((w for w in STATS.get((season, pid), {}) if w < before_week), reverse=True): out.append((STATS[(season, pid)][w], 1.0))
    for w in sorted(STATS.get((season - 1, pid), {}), reverse=True)[:8]: out.append((STATS[(season - 1, pid)][w], 0.5))
    return out
def project(pid, season, week, allow_injury=True):
    """Expected league points for one man in one week, with the opportunity and the shading explained."""
    pos = ppos(pid)
    if pos not in SKILL: return 0.0, {}
    hist = history(pid, season, week)
    if not hist: return 0.0, {}
    # opportunity per game: recency-weighted counts over games actually played (a 0-snap game is a DNP, not a usage data point)
    def wavg(key, cap=8):
        num = den = 0.0; k = 0
        for r, sw in hist:
            if float(r.get('attempts') or 0) + float(r.get('carries') or 0) + float(r.get('targets') or 0) == 0: continue
            wt = W_RECENT[min(k, len(W_RECENT) - 1)] * sw; num += wt * float(r.get(key) or 0); den += wt; k += 1
            if k >= cap: break
        return (num / den) if den else 0.0
    att, car, tgt = wavg('attempts'), wavg('carries'), wavg('targets')
    # efficiency, regressed to the position prior
    def eff(num_key, den_key, prior_key):
        n = sum(float(r.get(num_key) or 0) * sw for r, sw in hist); d = sum(float(r.get(den_key) or 0) * sw for r, sw in hist)
        pr = PRIOR[pos][prior_key]; k = PRIOR_N[prior_key]
        return (n + pr * k) / (d + k)
    ypa, tdpa, intpa = eff('passing_yards', 'attempts', 'ypa'), eff('passing_tds', 'attempts', 'td_pa'), eff('passing_interceptions', 'attempts', 'int_pa')
    ypc, tdpc = eff('rushing_yards', 'carries', 'ypc'), eff('rushing_tds', 'carries', 'td_pc')
    catch, ypt, tdpt = eff('receptions', 'targets', 'catch'), eff('receiving_yards', 'targets', 'ypt'), eff('receiving_tds', 'targets', 'td_pt')
    base = (att * (ypa * SC['pass_yd'] + tdpa * SC['pass_td'] + intpa * SC['pass_int'])
            + car * (ypc * SC['rush_yd'] + tdpc * SC['rush_td'])
            + tgt * (catch * SC['rec'] + ypt * SC['rec_yd'] + tdpt * SC['rec_td']) - 0.08 * (car + tgt) * 0.02 * 2)
    # the line: this week's implied team total against the team's season average
    team = pteam(pid) if season == SEASON else TEAMFIX.get(hist[0][0].get('team'), hist[0][0].get('team'))
    shade = 1.0; it = IMPLIED.get((season, week), {}).get(team)
    if it: shade = max(0.8, min(1.2, it / team_avg_implied(season, team)))
    # bye or no game
    if team and week not in SCHED.get((season, team), {}): return 0.0, {'bye': True}
    pts = base * shade
    # injury report for this week
    st = ''
    if allow_injury and season == SEASON:
        st = INJ.get((week, SL2GSIS.get(pid, '')), '') or ('Out' if pinj(pid) in ('Out', 'IR', 'PUP') and week == CUR_WEEK else '')
        if st in ('Out', 'Doubtful'): pts = 0.0
        elif st in ('Questionable', 'Q'): pts *= 0.85
    return round(pts, 2), {'att': round(att, 1), 'car': round(car, 1), 'tgt': round(tgt, 1), 'shade': round(shade, 2), 'implied': it, 'status': st, 'games': len(hist)}

# ---------------- the market (Sleeper) ----------------
MKT = json.load(open(os.path.join(NFL, 'sleeper_proj_hist.json'))) if os.path.exists(os.path.join(NFL, 'sleeper_proj_hist.json')) else {}
state = get('https://api.sleeper.app/v1/state/nfl'); CUR_WEEK = int(state['week'])
mkt_cache = os.path.join(ROOT, 'data', f'proj_{SEASON}.json')
MKT_NOW = json.load(open(mkt_cache)) if os.path.exists(mkt_cache) else {}
def market(pid, week):
    v = MKT_NOW.get(pid, {}).get(str(week))
    if v is None: v = MKT.get(f'{SEASON}-{week}', {}).get(pid)
    return v or 0.0

# ---------------- backtest ----------------
BLENDS = (0.3, 0.5, 0.7)
def backtest():
    out = {}
    for season, weeks in ((2024, range(4, 18)), (2025, range(4, 18)), (2026, range(3, CUR_WEEK))):
        err = {'model': [], 'market': [], 'naive': []}; n = 0
        for w in weeks:
            mk = MKT.get(f'{season}-{w}', {})
            for pid in {pid for (s, pid) in STATS if s == season}:
                row = STATS[(season, pid)].get(w)
                actual = row['_pts'] if row else None
                m, info = project(pid, season, w, allow_injury=False)
                if actual is None or info.get('bye') or m < 6: continue   # players the model would have had in a lineup conversation
                mv = mk.get(pid)
                if mv is None: continue
                hist = [r['_pts'] for r, _ in history(pid, season, w)[:4]]
                naive = sum(hist) / len(hist) if hist else 0
                err['model'].append(actual - m); err['market'].append(actual - mv); err['naive'].append(actual - naive); n += 1
                for bw in BLENDS: err.setdefault(f'blend{bw}', []).append(actual - (bw * m + (1 - bw) * mv))
        def mae(x): return sum(abs(v) for v in x) / max(1, len(x))
        def rmse(x): return math.sqrt(sum(v * v for v in x) / max(1, len(x)))
        def bias(x): return sum(x) / max(1, len(x))
        out[season] = {'n': n, **{k: (mae(v), rmse(v), bias(v)) for k, v in err.items()}}
    return out
# residual pool for the simulation: actual / model for players projected 6+, by position, from the two full seasons
def residual_pool():
    pool = {pos: [] for pos in SKILL}
    for season in (2024, 2025):
        for w in range(4, 18):
            for (s, pid), wk in STATS.items():
                if s != season or w not in wk: continue
                m, info = project(pid, season, w, allow_injury=False)
                if m < 6 or info.get('bye'): continue
                pool[ppos(pid)].append(wk[w]['_pts'] / m)
    for pos in pool:
        if len(pool[pos]) < 50: pool[pos] = [0.5, 0.8, 1.0, 1.2, 1.5]
    return pool

if __name__ == '__main__' and '--backtest' in ARGS:
    bt = backtest()
    print('Backtest, weekly points, players the model projected at 6 or more (MAE / RMSE / bias):')
    for season, r in bt.items():
        print(f"  {season}: n={r['n']}  " + '   '.join(f"{k} {v[0]:.2f}/{v[1]:.2f}/{v[2]:+.2f}" for k, v in r.items() if k != 'n'))
    json.dump({str(k): v for k, v in bt.items()}, open(os.path.join(ROOT, 'data', 'gm_backtest.json'), 'w'))
    sys.exit()

# ======================================================================================================================
# Part 2: the projection that ships, the simulation, the moves, the owners, the bids, the ledger, the page
# ======================================================================================================================
BLEND = 0.3   # the backtest: the raw model alone trails the market by about a third of a point a week; a 30/70 blend ties it and keeps the reasoning
rosters = get(f'https://api.sleeper.app/v1/league/{LEAGUE}/rosters')
ROSTER = {OWN[r['roster_id']]: [p for p in (r.get('players') or []) if p] for r in rosters if r['roster_id'] in OWN}
STARTERS = {OWN[r['roster_id']]: [p for p in (r.get('starters') or [])] for r in rosters if r['roster_id'] in OWN}
FAAB_LEFT = {OWN[r['roster_id']]: BUDGET - int((r.get('settings') or {}).get('waiver_budget_used') or 0) for r in rosters if r['roster_id'] in OWN}
ALL_ROSTERED = {p for ps in ROSTER.values() for p in ps}
WEEKS = list(range(CUR_WEEK, LAST + 1))
POOL = residual_pool()
def _sd(v):
    m = sum(v) / len(v); return math.sqrt(sum((x - m) ** 2 for x in v) / max(1, len(v) - 1))
SDR = {pos: min(1.0, max(0.35, _sd([min(3.0, x) for x in POOL[pos]]))) for pos in SKILL}; SDR['K'] = 0.6; SDR['DEF'] = 0.75
_pcache = {}
def PROJ(pid, week):
    """What ships: the blend for skill players, the market for kickers and defenses, injuries and byes applied. Returns (mean, info)."""
    k = (pid, week)
    if k in _pcache: return _pcache[k]
    pos = ppos(pid); mk = market(pid, week)
    if pos in SKILL:
        m, info = project(pid, SEASON, week)
        if info.get('bye'): val = 0.0
        elif info.get('status') in ('Out', 'Doubtful'): val = 0.0
        elif not mk: val = 0.0   # the market does not project him this week: hurt, suspended, cut or not on a roster; its absence is the signal
        elif m == 0 and not info: val = mk * 0.9   # no history (a rookie before his first game): lean on the market, lightly
        else: val = BLEND * m + (1 - BLEND) * mk * (0.85 if info.get('status') in ('Questionable', 'Q') else 1.0)
        if pinj(pid) in ('IR', 'PUP') and week <= CUR_WEEK + 3: val = 0.0
        info = dict(info, market=mk, model=m)
    else:
        val = 0.0 if (pinj(pid) == 'Out' and week == CUR_WEEK) else mk; info = {'market': mk}
    _pcache[k] = (round(val, 2), info); return _pcache[k]
def pmean(pid, week): return PROJ(pid, week)[0]
PO_ODDS = (S.get('sim', {}).get('odds', {}).get(ME, {}).get('playoff') or 50) / 100
WT = {w: (1.0 if w < PLAYOFF_START else PO_ODDS) for w in WEEKS}
def best_lineup(players, w):
    avail = {p: pmean(p, w) for p in players}; out = {}; total = 0.0
    order = [i for i, s in enumerate(SLOTS) if s not in FLEX] + [i for i, s in enumerate(SLOTS) if s in FLEX]
    for i in order:
        ok = FLEX.get(SLOTS[i], (SLOTS[i],)); cands = sorted((p for p in avail if ppos(p) in ok), key=lambda p: -avail[p])
        if cands: p = cands[0]; out[i] = p; total += avail.pop(p)
    return total, out
def team_week(players, w):
    """Mean and standard deviation of the best lineup's score, players independent."""
    tot, line = best_lineup(players, w); var = 0.0
    for p in line.values(): var += (pmean(p, w) * SDR.get(ppos(p), 0.6)) ** 2
    return tot, math.sqrt(var)
def value(players): return sum(WT[w] * best_lineup(players, w)[0] for w in WEEKS)
def ros(pid): return sum(WT[w] * pmean(pid, w) for w in WEEKS)

# ---------------- the season, simulated ----------------
SCHEDULE = {int(w): v for w, v in S['schedule'].items()}
def simulate(rosters_by_owner, n=4000, seed=7):
    """Rest of the regular season (head to head plus the median) then the six-team bracket; seeds by wins, then points.
    Common random numbers: the same seed gives every scenario the same luck, so differences between scenarios are the move, not the dice."""
    rng = random.Random(seed)
    owners = OWNERS; idx = {o: i for i, o in enumerate(owners)}
    base_w = [STAND[o]['w'] for o in owners]; base_pf = [STAND[o]['pf'] for o in owners]
    tw = {o: {w: team_week(rosters_by_owner[o], w) for w in WEEKS} for o in owners}
    games = {w: SCHEDULE.get(w, []) for w in WEEKS if w <= LAST_REG}
    made = [0] * 12; byes = [0] * 12; titles = [0] * 12; wins_tot = [0.0] * 12; finals = [0] * 12
    for _ in range(n):
        wins = base_w[:]; pf = base_pf[:]
        for w in range(CUR_WEEK, LAST_REG + 1):
            sc = [rng.gauss(*tw[o][w]) for o in owners]
            srt = sorted(sc); cut = (srt[5] + srt[6]) / 2   # the median game: the average of the sixth and seventh scores
            for i in range(12):
                pf[i] += sc[i]
                if sc[i] > cut: wins[i] += 1
            for a, b in games[w]:
                ia, ib = idx[a], idx[b]
                if sc[ia] > sc[ib]: wins[ia] += 1
                elif sc[ib] > sc[ia]: wins[ib] += 1
        order = sorted(range(12), key=lambda i: (-wins[i], -pf[i]))
        seeds = order[:PLAYOFF_TEAMS]
        for i in seeds: made[i] += 1
        for i in seeds[:2]: byes[i] += 1
        for i in range(12): wins_tot[i] += wins[i]
        # bracket: week 15 the 3-6 and 4-5 games, week 16 the 1 and 2 seeds against the winners (1 gets the lower seed), week 17 the final
        def game(i, j, w):
            return i if rng.gauss(*tw[owners[i]][w]) >= rng.gauss(*tw[owners[j]][w]) else j
        w1 = game(seeds[2], seeds[5], PLAYOFF_START); w2 = game(seeds[3], seeds[4], PLAYOFF_START)
        lo, hi = (w1, w2) if seeds.index(w1) > seeds.index(w2) else (w2, w1)
        f1 = game(seeds[0], lo, PLAYOFF_START + 1); f2 = game(seeds[1], hi, PLAYOFF_START + 1)
        finals[f1] += 1; finals[f2] += 1
        champ = game(f1, f2, PLAYOFF_START + 2); titles[champ] += 1
    return {o: {'playoff': made[i] / n, 'bye': byes[i] / n, 'final': finals[i] / n, 'title': titles[i] / n, 'wins': wins_tot[i] / n} for i, o in enumerate(owners)}

# ---------------- the other eleven, as they behave ----------------
def tendencies():
    out = {o: {'trades': 0, 'partners': [], 'claims': 0, 'bids': [], 'overpay': [], 'free': 0, 'pos': collections.Counter(), 'drafted_held': 0, 'held_total': 0} for o in OWNERS}
    txs = []
    for y in (2023, 2024, 2025):
        try: txs += [(y, t) for t in json.load(open(os.path.join(ROOT, 'data', 'raw', 'history', f'tx_{y}.json')))]
        except Exception: pass
    import glob
    for f in glob.glob(os.path.join(ROOT, 'data', 'raw', 'transactions_*.json')): txs += [(SEASON, t) for t in json.load(open(f))]
    bywk = collections.defaultdict(list)
    for y, t in txs:
        if t.get('type') == 'waiver': bywk[(y, t.get('leg'), tuple(sorted((t.get('adds') or {}).keys())))].append(t)
    for y, t in txs:
        rids = [r for r in (t.get('roster_ids') or []) if r in OWN]
        if t.get('type') == 'trade' and t.get('status') == 'complete':
            for r in rids:
                out[OWN[r]]['trades'] += 1; out[OWN[r]]['partners'] += [OWN[x] for x in rids if x != r]
        elif t.get('type') == 'waiver' and t.get('status') == 'complete' and rids:
            o = OWN[rids[0]]; bid = int((t.get('settings') or {}).get('waiver_bid') or 0)
            out[o]['claims'] += 1; out[o]['bids'].append(bid)
            for pid in (t.get('adds') or {}): out[o]['pos'][ppos(pid)] += 1
            others = [int((x.get('settings') or {}).get('waiver_bid') or 0) for x in bywk[(y, t.get('leg'), tuple(sorted((t.get('adds') or {}).keys())))] if x is not t and x.get('status') == 'failed']
            if others: out[o]['overpay'].append(bid - max(others))
        elif t.get('type') == 'free_agent' and t.get('status') == 'complete' and rids:
            out[OWN[rids[0]]]['free'] += 1
            for pid in (t.get('adds') or {}): out[OWN[rids[0]]]['pos'][ppos(pid)] += 1
    # attachment: men he drafted this year and still holds
    try:
        picks = json.load(open(os.path.join(ROOT, 'data', 'raw', 'picks.json')))
        for pk in picks:
            o = OWN.get(pk.get('roster_id'))
            if o: out[o]['held_total'] += 1; out[o]['drafted_held'] += pk['player_id'] in ROSTER.get(o, [])
    except Exception: pass
    prof = {}
    for o, t in out.items():
        avg_bid = sum(t['bids']) / len(t['bids']) if t['bids'] else 0
        prof[o] = {'trades': t['trades'], 'partners': sorted(set(t['partners'])), 'claims': t['claims'], 'free': t['free'], 'avg_bid': round(avg_bid, 1),
                   'overpay': round(sum(t['overpay']) / len(t['overpay']), 1) if t['overpay'] else None, 'buys': dict(t['pos'].most_common(3)),
                   'drafted_held': f"{t['drafted_held']}/{t['held_total']}" if t['held_total'] else '', 'faab_left': FAAB_LEFT.get(o)}
        notes = []
        if t['trades'] == 0: notes.append('has never made a trade')
        elif t['trades'] >= 3: notes.append(f"the league's one dealer, {t['trades']} trades")
        else: notes.append(f"{t['trades']} trade{'s' if t['trades'] > 1 else ''} since 2023, with " + ', '.join(sorted(set(t['partners']))))
        if t['overpay'] and sum(t['overpay']) / len(t['overpay']) >= 5: notes.append(f"overpays the field by about ${sum(t['overpay']) / len(t['overpay']):.0f} on the wire")
        if t['pos']: notes.append('buys ' + ' and '.join(f"{p}s" for p, _ in t['pos'].most_common(2)))
        if t['held_total'] and t['drafted_held'] / t['held_total'] > 0.75: notes.append('keeps the men he drafted')
        prof[o]['read'] = '; '.join(notes)
    return prof
TEND = tendencies()

# ---------------- moves ----------------
mine = ROSTER[ME]; base_val = value(mine)
SIM_N = int(os.environ.get('GM_SIMS', '3000'))
BASE = simulate(ROSTER, SIM_N)
def scenario(changes):
    """changes: {owner: new roster list}; returns the sim for the changed league."""
    R2 = dict(ROSTER); R2.update(changes); return simulate(R2, SIM_N)
FA = [p for p in set(list(MKT_NOW.keys()) + [pid for (s, pid) in STATS if s == SEASON]) if p not in ALL_ROSTERED and ppos(p) in SKILL + ('K', 'DEF') and (pteam(p) or ppos(p) == 'DEF') and pinj(p) not in ('IR', 'PUP')]
FA_BY_POS = {ps: sorted((p for p in FA if ppos(p) == ps), key=lambda p: -ros(p)) for ps in SKILL + ('K', 'DEF')}
REPL = {ps: (ros(FA_BY_POS[ps][0]) if FA_BY_POS[ps] else 0) for ps in FA_BY_POS}
drop_order = sorted(mine, key=lambda p: ros(p) - REPL.get(ppos(p), 0))

# waivers, priced against the other eleven
wire = []
for ps in SKILL + ('K', 'DEF'):
    for fa in FA_BY_POS[ps][:10]:
        best, bd = -1e9, None
        for d in drop_order[:6]:
            if ppos(d) in ('K', 'DEF') and ppos(fa) != ppos(d): continue
            g = value([p for p in mine if p != d] + [fa]) - base_val
            if g > best: best, bd = g, d
        if best > 1: wire.append({'pid': fa, 'drop': bd, 'gain': best})
wire.sort(key=lambda x: -x['gain'])
def rival_bid(o, fa):
    """What another owner would plausibly pay: his need for the man, scaled by how he bids and what he has left."""
    theirs = ROSTER[o]; worst = min(theirs, key=lambda p: ros(p) - REPL.get(ppos(p), 0))
    need = value([p for p in theirs if p != worst] + [fa]) - value(theirs)
    if need < 3: return 0
    t = TEND[o]; typical = max(3, min(15, t['avg_bid']))
    cap = 6 if ppos(fa) in ('K', 'DEF') else 12 if ppos(fa) == 'TE' else 40
    return int(min(FAAB_LEFT.get(o, 0), cap, round(typical * min(2.0, need / 12))))
for x in wire[:8]:
    rivals = sorted(((rival_bid(o, x['pid']), o) for o in OWNERS if o != ME), reverse=True)
    x['rivals'] = [(o, b) for b, o in rivals if b > 0][:3]
    top = rivals[0][0] if rivals else 0
    worth = min(round(x['gain'] * 0.9), 6 if ppos(x['pid']) in ('K', 'DEF') else 60)   # never pay more than the gain is worth, and a kicker is never worth real money
    x['bid'] = int(min(FAAB_LEFT.get(ME, BUDGET), max(1, min(worth, max(top + 1, round(x['gain'] * 0.4)))))) if x['gain'] > 3 else 1
for x in wire[:4]:
    r = scenario({ME: [p for p in mine if p != x['drop']] + [x['pid']]}); x['d_title'] = r[ME]['title'] - BASE[ME]['title']; x['d_playoff'] = r[ME]['playoff'] - BASE[ME]['playoff']

# trades: both lineups better by the mean, then the ones that matter to the odds
mine_sk = [p for p in mine if ppos(p) in SKILL]; CORE = set(sorted(mine_sk, key=lambda p: -ros(p))[:2])
SPOT = wire[0]['gain'] if wire else 0
cands = []
for other, theirs in ROSTER.items():
    if other == ME: continue
    theirs_sk = [p for p in theirs if ppos(p) in SKILL]; tbase = value(theirs)
    give_sets = [(a,) for a in mine_sk] + list(itertools.combinations(sorted(mine_sk, key=lambda p: -ros(p))[:9], 2))
    get_sets = [(b,) for b in theirs_sk] + list(itertools.combinations(sorted(theirs_sk, key=lambda p: -ros(p))[:9], 2))
    for give in give_sets:
        for got in get_sets:
            m2 = [p for p in mine if p not in give] + list(got); t2 = [p for p in theirs if p not in got] + list(give)
            if len(m2) > len(SLOTS) + BENCH or len(t2) > len(SLOTS) + BENCH: continue
            gm = value(m2) - base_val + (SPOT if len(m2) < len(mine) else 0)
            if gm < 6 or (any(p in CORE for p in give) and gm < 40): continue
            gt = value(t2) - tbase
            if gt < 2 or sum(ros(p) for p in give) < 0.75 * sum(ros(p) for p in got): continue
            qb_out = [p for p in give if ppos(p) == 'QB']; qb_in = [p for p in got if ppos(p) == 'QB']
            if qb_out and max(ros(p) for p in qb_out) == max(ros(p) for p in mine if ppos(p) == 'QB') and (not qb_in or max(ros(p) for p in qb_in) < 0.85 * max(ros(p) for p in qb_out)): continue
            cands.append({'other': other, 'give': give, 'got': got, 'gm': gm, 'gt': gt, 'm2': m2, 't2': t2})
cands.sort(key=lambda c: -(c['gm'] + 0.5 * c['gt']))
shortlist = []; per = collections.Counter()
for c in cands:
    if per[c['other']] >= 3: continue
    per[c['other']] += 1; shortlist.append(c)
    if len(shortlist) >= 30: break
for c in shortlist:
    r = scenario({ME: c['m2'], c['other']: c['t2']})
    c['d_title'] = r[ME]['title'] - BASE[ME]['title']; c['d_playoff'] = r[ME]['playoff'] - BASE[ME]['playoff']
    c['o_title'] = r[c['other']]['title'] - BASE[c['other']]['title']; c['o_playoff'] = r[c['other']]['playoff'] - BASE[c['other']]['playoff']
    t = TEND[c['other']]; c['accept'] = ('cold' if t['trades'] == 0 else 'warm' if t['trades'] >= 2 else 'cool')
    want = [ppos(p) for p in c['give']]; c['fits'] = any(t['buys'].get(ps) for ps in want)
def trade_score(c): return c['d_title'] * 100 + c['d_playoff'] * 40 + (3 if c['accept'] == 'warm' else 0) + (2 if c['fits'] else 0)
shortlist.sort(key=trade_score, reverse=True)
top5 = []; seen = collections.Counter()
for c in shortlist:
    if c['d_title'] <= 0 and c['d_playoff'] <= 0: continue
    if c['o_title'] + c['o_playoff'] < -0.01: continue
    if seen[c['other']] >= 1: continue
    if c['accept'] == 'cold' and len(top5) < 3 and any(x['accept'] != 'cold' and x['d_title'] > 0 and x not in top5 and seen[x['other']] == 0 for x in shortlist[shortlist.index(c) + 1:]): continue
    seen[c['other']] += 1; top5.append(c)
    if len(top5) >= 5: break

# this week's lineup and the byes
cur = {i: (STARTERS[ME][i] if i < len(STARTERS[ME]) and STARTERS[ME][i] not in ('', '0') else None) for i, s in enumerate(SLOTS)}
best_pts, best_line = best_lineup(mine, CUR_WEEK)
def bye_weeks(pid):
    team = pteam(pid)
    return [w for w in WEEKS if w <= LAST_REG and team and w not in SCHED.get((SEASON, team), {})]

# ---------------- the ledger ----------------
LEDGER = os.path.join(ROOT, 'data', 'gm_ledger.json')
ledger = json.load(open(LEDGER)) if os.path.exists(LEDGER) else []
def settle():
    """Score every past call against what happened: lineup calls by actual points, pickups by the pickup's actual points against the drop's."""
    for e in ledger:
        if e.get('settled') or e['week'] >= CUR_WEEK: continue
        w = e['week']
        def actual(pid):
            r = STATS.get((SEASON, pid), {}).get(w); return r['_pts'] if r else market(pid, w) if ppos(pid) in ('K', 'DEF') else 0.0
        if e['kind'] == 'start':
            e['actual_start'] = actual(e['start']); e['actual_sit'] = actual(e['sit']); e['hit'] = e['actual_start'] >= e['actual_sit']; e['settled'] = True
        elif e['kind'] == 'pickup':
            e['actual_pickup'] = actual(e['pid']); e['actual_drop'] = actual(e['drop']); e['hit'] = e['actual_pickup'] >= e['actual_drop']; e['settled'] = True
if '--settle' in ARGS: settle()
stamp = datetime.date.today().isoformat()
if not any(e['week'] == CUR_WEEK and e['kind'] == 'start' for e in ledger):
    for i, s in enumerate(SLOTS):
        b, c = best_line.get(i), cur.get(i)
        if b and c and b != c and b not in cur.values(): ledger.append({'date': stamp, 'week': CUR_WEEK, 'kind': 'start', 'start': b, 'sit': c, 'proj_start': pmean(b, CUR_WEEK), 'proj_sit': pmean(c, CUR_WEEK)})
    for x in wire[:3]:
        ledger.append({'date': stamp, 'week': CUR_WEEK, 'kind': 'pickup', 'pid': x['pid'], 'drop': x['drop'], 'bid': x['bid'], 'gain': round(x['gain'], 1)})
    for c in top5:
        ledger.append({'date': stamp, 'week': CUR_WEEK, 'kind': 'trade', 'other': c['other'], 'give': list(c['give']), 'got': list(c['got']), 'd_title': round(c['d_title'], 4), 'd_playoff': round(c['d_playoff'], 4)})
json.dump(ledger, open(LEDGER, 'w'), indent=0)
settled = [e for e in ledger if e.get('settled')]
record = {'n': len(settled), 'hits': sum(1 for e in settled if e.get('hit'))}

# ---------------- the page ----------------
BT = json.load(open(os.path.join(ROOT, 'data', 'gm_backtest.json'))) if os.path.exists(os.path.join(ROOT, 'data', 'gm_backtest.json')) else {}
def pj(pid):
    return {'id': pid, 'name': pname(pid), 'pos': ppos(pid), 'team': pteam(pid), 'inj': pinj(pid), 'ros': round(ros(pid), 1),
            'weeks': {w: pmean(pid, w) for w in WEEKS}, 'market': {w: market(pid, w) for w in WEEKS}, 'bye': bye_weeks(pid),
            'info': {k: v for k, v in PROJ(pid, CUR_WEEK)[1].items() if k in ('att', 'car', 'tgt', 'shade', 'implied', 'status', 'games')}}
page = {
    'me': ME, 'week': CUR_WEEK, 'built': datetime.datetime.now().strftime('%A %B %-d, %-I:%M %p'), 'faab': FAAB_LEFT.get(ME), 'budget': BUDGET, 'deadline': DEADLINE,
    'record': {'w': STAND[ME]['w'], 'l': STAND[ME]['l'], 'pf': STAND[ME]['pf'], 'rank': STAND[ME]['rank']},
    'odds': {o: BASE[o] for o in OWNERS}, 'slots': SLOTS,
    'lineup': {'best': {i: best_line.get(i) for i in range(len(SLOTS))}, 'set': {i: cur.get(i) for i in range(len(SLOTS))}, 'best_pts': round(best_pts, 1),
               'set_pts': round(sum(pmean(p, CUR_WEEK) for p in cur.values() if p), 1)},
    'roster': [pj(p) for p in sorted(mine, key=lambda p: -ros(p))],
    'replacement': {k: round(v, 1) for k, v in REPL.items()},
    'wire': [{'pid': x['pid'], 'name': pname(x['pid']), 'pos': ppos(x['pid']), 'team': pteam(x['pid']), 'ros': round(ros(x['pid']), 1), 'drop': pname(x['drop']), 'drop_id': x['drop'],
              'gain': round(x['gain'], 1), 'bid': x.get('bid'), 'rivals': x.get('rivals', []), 'd_title': x.get('d_title'), 'd_playoff': x.get('d_playoff')} for x in wire[:8]],
    'trades': [{'other': c['other'], 'give': [pname(p) for p in c['give']], 'got': [pname(p) for p in c['got']], 'give_ids': list(c['give']), 'got_ids': list(c['got']),
                'gm': round(c['gm'], 1), 'gt': round(c['gt'], 1), 'd_title': round(c['d_title'], 4), 'd_playoff': round(c['d_playoff'], 4), 'o_title': round(c['o_title'], 4), 'o_playoff': round(c['o_playoff'], 4),
                'accept': c['accept'], 'fits': c['fits'], 'read': TEND[c['other']]['read']} for c in shortlist],
    'top5': [shortlist.index(c) for c in top5],
    'owners': TEND, 'backtest': BT, 'blend': BLEND, 'sd': SDR, 'ledger': ledger[-60:], 'ledger_record': record,
    'players': {p: pj(p) for o, ps in ROSTER.items() for p in ps},
    'rosters': {o: ps for o, ps in ROSTER.items()}, 'fa': {ps: [pj(p) for p in FA_BY_POS[ps][:8]] for ps in FA_BY_POS},
}
json.dump(page, open(os.path.join(ROOT, 'data', 'gm', f'gm_page_wk{CUR_WEEK}.json'), 'w'))
print(f"base odds {ME}: playoff {BASE[ME]['playoff']:.1%} title {BASE[ME]['title']:.1%}; {len(cands)} trade candidates, {len(shortlist)} simulated, {len(top5)} on the list; wire {len(wire)}")
for c in top5: print(f"  {c['other']}: give {[pname(p) for p in c['give']]} for {[pname(p) for p in c['got']]}  title {c['d_title']:+.1%} playoff {c['d_playoff']:+.1%} | his title {c['o_title']:+.1%} playoff {c['o_playoff']:+.1%} [{c['accept']}]")
for x in wire[:5]: print(f"  wire: {pname(x['pid'])} for {pname(x['drop'])} +{x['gain']:.1f} bid ${x.get('bid')} rivals {x.get('rivals')}" + (f" title {x['d_title']:+.1%}" if 'd_title' in x else ''))
