#!/usr/bin/env python3
"""Turn data/raw/ into data/season.json, the one file every table is built from.

Nothing in the newsletter should be typed by hand. If a number is not in
season.json, add the calculation here.
"""
import json, os, random, statistics
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '..', 'data', 'raw')
OUT = os.environ.get('MBM_SEASON_OUT') or os.path.join(HERE, '..', 'data', 'season.json')   # MBM_SEASON_OUT: the week-end Front Office build keeps its own copy

OWNERS = {1: 'Ian', 2: 'Tanner', 3: 'Brad', 4: 'Will', 5: 'Craig', 6: 'Ty',
          7: 'Hayden', 8: 'PJ', 9: 'Ethan', 10: 'Sko', 11: 'John T', 12: 'Pelan'}
# Sleeper display names -> first names, for past seasons
DISPLAY = {'ihoby': 'Ian', 'tannermgage': 'Tanner', 'BSedlak': 'Brad', 'wdisinger': 'Will',
           'craigmccubbin1': 'Craig', 'tybaker3': 'Ty', 'Hquandt14': 'Hayden', 'pjwill2': 'PJ',
           'egal': 'Ethan', 'skojec02': 'Sko', 'johntra21': 'John T', 'ScottPelan': 'Pelan'}
FLEX = {'RB', 'WR', 'TE'}
ICE_LINE = 0.0
NEAR_MISS_LINE = 2.0
SIM_RUNS = 60000
SIM_SD = 27.0
SIM_TAU = 10.0      # spread of true team strength across the league (points per week)
SIM_WEEK_SD = 25.0  # a team's week-to-week noise around its true strength
SIM_DRIFT = 5.0     # how far true strength wanders each week (injuries, waivers, byes)
REG_WEEKS = 14
PLAYOFF_TEAMS = 6


def load(name):
    with open(os.path.join(RAW, name)) as f:
        return json.load(f)


def r2(x):
    return round(x + 1e-9, 2)


# ---------- players ----------
PLAYERS = load('players.json')


def pname(pid):
    p = PLAYERS.get(pid)
    if not p:
        return pid
    if p.get('position') == 'DEF':
        return f'{p.get("team", pid)} DEF'
    return p.get('full_name') or f'{p.get("first_name","")} {p.get("last_name","")}'.strip()


def ppos(pid):
    return PLAYERS.get(pid, {}).get('position', '?')


# ---------- lineups ----------
def best_lineup(players, pts, slots):
    """Greedy best lineup. Fixed slots take the top players at that position,
    then FLEX takes the best remaining RB/WR/TE. Greedy is optimal because
    FLEX eligibility is a superset of the fixed slots it competes with."""
    by_pos = defaultdict(list)
    for p in players:
        by_pos[ppos(p)].append(p)
    for pos in by_pos:
        by_pos[pos].sort(key=lambda p: -pts.get(p, 0))
    used, total = [], 0.0
    for s in slots:
        if s in ('BN', 'FLEX'):
            continue
        cands = [p for p in by_pos.get(s, []) if p not in used]
        if cands:
            used.append(cands[0]); total += pts.get(cands[0], 0)
    for s in slots:
        if s != 'FLEX':
            continue
        cands = [p for pos in FLEX for p in by_pos.get(pos, []) if p not in used]
        if cands:
            b = max(cands, key=lambda p: pts.get(p, 0))
            used.append(b); total += pts.get(b, 0)
    return used, r2(total)


def median_of(scores):
    s = sorted(scores, reverse=True)
    return r2((s[5] + s[6]) / 2)


# ---------- one week ----------
def build_week(w, slots, tx_by_week, stats, proj=None):
    proj = proj or {}
    def pj(pid): return (proj.get(pid) or {}).get('pts_ppr') or 0
    m = load(f'matchups_{w}.json')
    teams = {t['roster_id']: t for t in m}
    scores = {rid: r2(t['points']) for rid, t in teams.items()}
    opp = {}
    for rid, t in teams.items():
        for rid2, t2 in teams.items():
            if rid != rid2 and t['matchup_id'] == t2['matchup_id']:
                opp[rid] = rid2
    med = median_of(scores.values())
    ranked = sorted(scores, key=lambda r: -scores[r])

    out = {'week': w, 'median': med, 'teams': {}, 'games': [], 'ices': [], 'near_misses': [],
           'lineup_calls': [], 'waivers': [], 'free_pickups': [], 'drops': []}

    seen = set()
    for rid in ranked:
        o = opp[rid]
        if (o, rid) not in seen:
            seen.add((rid, o))
            out['games'].append({'a': OWNERS[rid], 'a_pts': scores[rid], 'b': OWNERS[o], 'b_pts': scores[o],
                                 'margin': r2(scores[rid] - scores[o])})

    for rid, t in teams.items():
        pts = t['players_points']
        best, best_total = best_lineup(t['players'], pts, slots)
        allplay_w = sum(1 for r in scores if r != rid and scores[r] < scores[rid])
        out['teams'][OWNERS[rid]] = {
            'pts': scores[rid], 'opp': OWNERS[opp[rid]], 'opp_pts': scores[opp[rid]],
            'h2h': 'W' if scores[rid] > scores[opp[rid]] else 'L' if scores[rid] < scores[opp[rid]] else 'T',
            'median': 'W' if scores[rid] > med else 'L',
            'rank': ranked.index(rid) + 1,
            'allplay': [allplay_w, 11 - allplay_w],
            'best_pts': best_total, 'eff': r2(100 * scores[rid] / best_total) if best_total else 0,
            'bench_pts': r2(sum(pts.get(p, 0) for p in t['players'] if p not in t['starters'])),
            'starters': [{'id': p, 'name': pname(p), 'pos': ppos(p), 'pts': r2(pts.get(p, 0))} for p in t['starters']],
            'bench': [{'id': p, 'name': pname(p), 'pos': ppos(p), 'pts': r2(pts.get(p, 0))} for p in t['players'] if p not in t['starters']],
        }
        for i, p in enumerate(t['starters']):
            if not p or p == '0':   # an empty slot scores zero and counts as an Ice
                out['ices'].append({'owner': OWNERS[rid], 'player': 'Empty slot', 'pos': slots[i], 'pts': 0.0, 'id': f'empty-{rid}-{i}'})
                continue
            v = r2(pts.get(p, 0))
            row = {'owner': OWNERS[rid], 'player': pname(p), 'pos': ppos(p), 'pts': v, 'id': p}
            if v <= ICE_LINE:
                out['ices'].append(row)
            elif v <= NEAR_MISS_LINE:
                out['near_misses'].append(row)

        # Did it matter: the single best swap and whether it would have changed a result
        best_swap = None
        for i, s in enumerate(t['starters']):
            slot = slots[i]
            elig = {slot} if slot != 'FLEX' else FLEX
            for b in t['players']:
                if b in t['starters'] or ppos(b) not in elig:
                    continue
                gain = r2(pts.get(b, 0) - pts.get(s, 0))
                if gain > 0 and (best_swap is None or gain > best_swap['gain']):
                    best_swap = {'owner': OWNERS[rid], 'started': pname(s), 'started_pts': r2(pts.get(s, 0)), 'started_id': s, 'started_pos': ppos(s),
                                 'benched': pname(b), 'benched_pts': r2(pts.get(b, 0)), 'benched_id': b, 'benched_pos': ppos(b), 'gain': gain,
                                 'started_proj': r2(pj(s)), 'benched_proj': r2(pj(b)), 'chalk': pj(s) >= pj(b)}
        # the right calls: a starter who was projected below an eligible bench option and outscored him anyway.
        # Starting the obvious guy is not a call, so a start with no lower projection behind it does not count.
        best_call = None
        for i, s in enumerate(t['starters']):
            slot = slots[i]; elig = {slot} if slot != 'FLEX' else FLEX
            alts = [b for b in t['players'] if b not in t['starters'] and ppos(b) in elig and pj(b) > pj(s)]
            if not alts: continue
            b = max(alts, key=lambda p: pj(p)); margin = r2(pts.get(s, 0) - pts.get(b, 0))
            if margin > 0 and (best_call is None or margin > best_call['margin']):
                best_call = {'owner': OWNERS[rid], 'started': pname(s), 'started_pts': r2(pts.get(s, 0)), 'started_id': s, 'started_pos': ppos(s),
                             'benched': pname(b), 'benched_pts': r2(pts.get(b, 0)), 'benched_id': b, 'benched_pos': ppos(b), 'margin': margin,
                             'started_proj': r2(pj(s)), 'benched_proj': r2(pj(b))}
        if best_call:
            out.setdefault('right_calls', []).append(best_call)
        if best_swap:
            new = r2(scores[rid] + best_swap['gain'])
            new_scores = dict(scores); new_scores[rid] = new
            new_med = median_of(new_scores.values())
            flipped = []
            if scores[rid] < scores[opp[rid]] <= new:
                flipped.append('h2h')
            if scores[rid] < med and new > new_med:
                flipped.append('median')
            best_swap['flipped'] = flipped
            # could the best possible lineup have changed anything at all
            full = dict(scores); full[rid] = best_total
            fm = median_of(full.values())
            best_swap['best_lineup_flips'] = [x for x, ok in (('h2h', scores[rid] < scores[opp[rid]] <= best_total),
                                                             ('median', scores[rid] < med and best_total > fm)) if ok]
            out['lineup_calls'].append(best_swap)

    # the best player nobody rostered this week, by position: the bar a waiver claim has to clear
    rostered = {p for t in teams.values() for p in t['players']}
    repl = {}
    for pid, st_ in stats.get(w, {}).items():
        v = st_.get('pts_ppr')
        if v is None or pid in rostered or pid not in PLAYERS or not PLAYERS[pid].get('active', True):
            continue
        pos = ppos(pid)
        if pos not in repl or v > repl[pos]['pts']:
            repl[pos] = {'id': pid, 'player': pname(pid), 'pts': r2(v)}
    out['replacement'] = repl

    # transactions credited to this week
    bids_on = defaultdict(list)
    for tx in tx_by_week.get(w, []):
        if tx['type'] == 'waiver':
            for pid in (tx.get('adds') or {}):
                bids_on[pid].append((tx.get('settings') or {}).get('waiver_bid', 0))
    for tx in tx_by_week.get(w, []):
        rid = tx['roster_ids'][0] if tx['roster_ids'] else None
        if rid is None:
            continue
        t = teams[rid]
        cut = [{'id': d, 'player': pname(d), 'pos': ppos(d), 'pts': r2(stats.get(w, {}).get(d, {}).get('pts_ppr', 0) or 0)}
               for d in (tx.get('drops') or {})] if tx['status'] == 'complete' else []
        for pid in (tx.get('adds') or {}):
            scored = r2(t['players_points'].get(pid, stats.get(w, {}).get(pid, {}).get('pts_ppr', 0) or 0))
            row = {'id': pid, 'owner': OWNERS[rid], 'player': pname(pid), 'pos': ppos(pid), 'pts': scored,
                   'started': pid in t['starters'], 'created': tx['created'], 'status': tx['status'],
                   'cut': cut, 'tx': tx['transaction_id']}
            if tx['type'] == 'waiver':
                bid = (tx.get('settings') or {}).get('waiver_bid', 0)
                row['bid'] = bid
                others = sorted((b for b in bids_on[pid] if b != bid or bids_on[pid].count(b) > 1), reverse=True)
                if tx['status'] == 'complete':
                    nxt_bid = next((b for b in sorted(bids_on[pid], reverse=True) if b < bid), None)
                    row['next_bid'] = nxt_bid
                    row['over'] = bid - (nxt_bid + 1) if nxt_bid is not None else bid   # dollars left on the table
                    rp = repl.get(row['pos'])
                    row['repl'] = rp
                    cut_pts = max((c['pts'] for c in cut), default=0)
                    low_id = min((s for s in t['starters'] if s and s != '0'), key=lambda s: t['players_points'].get(s, 0))
                    low_starter = t['players_points'].get(low_id, 0)
                    row['low_starter'] = {'id': low_id, 'player': pname(low_id), 'pos': ppos(low_id), 'pts': r2(low_starter)}
                    # the rule: A beat the best free option, B beat the guy you cut, C benched but outscored a starter,
                    # D started and scored less than what you cut (or benched and did not), F paid and got nothing
                    if scored <= 0 and row['started']: row['grade'] = 'I'   # below F: you started him and drank for it
                    elif scored <= 0: row['grade'] = 'F'
                    elif row['started'] and rp and scored > rp['pts']: row['grade'] = 'A'
                    elif row['started'] and scored > cut_pts: row['grade'] = 'B'
                    elif not row['started'] and scored > low_starter: row['grade'] = 'C'
                    else: row['grade'] = 'D'
                out['waivers'].append(row)
            else:
                out['free_pickups'].append(row)
        if tx['status'] == 'complete':
            for pid in (tx.get('drops') or {}):
                scored = r2(stats.get(w, {}).get(pid, {}).get('pts_ppr', 0) or 0)
                out['drops'].append({'id': pid, 'owner': OWNERS[rid], 'player': pname(pid), 'pos': ppos(pid), 'pts': scored,
                                     'created': tx['created']})
    out['ices'].sort(key=lambda x: x['pts'])
    out['near_misses'].sort(key=lambda x: x['pts'])
    return out


# ---------- standings ----------
def standings(weeks, rosters, h2h_wins):
    rows = []
    for r in rosters:
        s = r['settings']; rid = r['roster_id']; name = OWNERS[rid]
        pf = s['fpts'] + s.get('fpts_decimal', 0) / 100
        pa = s['fpts_against'] + s.get('fpts_against_decimal', 0) / 100
        ap_w = sum(wk['teams'][name]['allplay'][0] for wk in weeks)
        ap_l = sum(wk['teams'][name]['allplay'][1] for wk in weeks)
        games = s['wins'] + s['losses'] + s.get('ties', 0)
        expected = games * ap_w / (ap_w + ap_l) if ap_w + ap_l else 0
        rows.append({'owner': name, 'roster_id': rid, 'w': s['wins'], 'l': s['losses'], 't': s.get('ties', 0),
                     'pf': r2(pf), 'pa': r2(pa), 'allplay': [ap_w, ap_l],
                     'luck': r2(s['wins'] - expected),
                     'faab_used': s.get('waiver_budget_used', 0),
                     'h2h_w': sum(1 for wk in weeks if wk['teams'][name]['h2h'] == 'W'),
                     'med_w': sum(1 for wk in weeks if wk['teams'][name]['median'] == 'W'),
                     'avg': r2(pf / len(weeks)) if weeks else 0})
    # tiebreak: points, then head to head
    rows.sort(key=lambda x: (-x['w'], -x['pf']))
    for i in range(len(rows) - 1):
        a, b = rows[i], rows[i + 1]
        if a['w'] == b['w'] and a['pf'] == b['pf'] and h2h_wins[b['owner']][a['owner']] > h2h_wins[a['owner']][b['owner']]:
            rows[i], rows[i + 1] = b, a
    for i, r in enumerate(rows):
        r['rank'] = i + 1
    return rows


# ---------- simulation ----------
def simulate(weeks, schedule, rosters, league_mean):
    names = list(OWNERS.values())
    k = len(weeks)
    # Bayesian: true strength ~ N(league mean, tau^2), each week ~ N(true, week_sd^2).
    # After k weeks the posterior mean is a shrunk average and the posterior sd says how unsure we still are.
    w = k * SIM_TAU ** 2 / (k * SIM_TAU ** 2 + SIM_WEEK_SD ** 2) if k else 0
    post_sd = (SIM_TAU ** 2 * SIM_WEEK_SD ** 2 / (k * SIM_TAU ** 2 + SIM_WEEK_SD ** 2)) ** 0.5 if k else SIM_TAU
    avg = {n: statistics.mean(wk['teams'][n]['pts'] for wk in weeks) for n in names}
    mean = {n: w * avg[n] + (1 - w) * league_mean for n in names}
    base_w = {OWNERS[r['roster_id']]: r['settings']['wins'] for r in rosters}
    base_pf = {OWNERS[r['roster_id']]: r['settings']['fpts'] + r['settings'].get('fpts_decimal', 0) / 100 for r in rosters}
    remaining = [schedule[wk] for wk in range(k + 1, REG_WEEKS + 1)]
    title = defaultdict(int); playoff = defaultdict(int); last = defaultdict(int)
    rng = random.Random(2026)
    for _ in range(SIM_RUNS):
        # each run is one possible truth: draw every team's real strength, then let it drift week to week
        true = {n: rng.gauss(mean[n], post_sd) for n in names}
        wins = dict(base_w); pf = dict(base_pf)
        for pairs in remaining:
            for n in names: true[n] += rng.gauss(0, SIM_DRIFT)
            sc = {n: rng.gauss(true[n], SIM_WEEK_SD) for n in names}
            med = statistics.median(sc.values())
            for n in names:
                pf[n] += sc[n]
                if sc[n] > med: wins[n] += 1
            for a, b in pairs:
                if sc[a] > sc[b]: wins[a] += 1
                else: wins[b] += 1
        order = sorted(names, key=lambda n: (-wins[n], -pf[n]))
        for n in order[:PLAYOFF_TEAMS]: playoff[n] += 1
        last[order[-1]] += 1
        # playoff: top 2 byes, single elimination, better mean wins more often
        alive = order[:PLAYOFF_TEAMS]
        def game(a, b):
            return a if rng.gauss(true[a], SIM_WEEK_SD) > rng.gauss(true[b], SIM_WEEK_SD) else b
        r2w = [game(alive[2], alive[5]), game(alive[3], alive[4])]
        f = [game(alive[0], r2w[1]), game(alive[1], r2w[0])]
        title[game(f[0], f[1])] += 1
    return {n: {'title': r2(100 * title[n] / SIM_RUNS), 'playoff': r2(100 * playoff[n] / SIM_RUNS),
                'bib': r2(100 * last[n] / SIM_RUNS), 'sim_mean': r2(mean[n])} for n in names}


# ---------- the wire: every winning claim, regraded every week the owner has held him ----------
def wire(weeks, stats, last):
    rid_of = {v: k for k, v in OWNERS.items()}
    mups = {j: {t['roster_id']: t for t in load(f'matchups_{j}.json')} for j in range(1, last + 1)}
    out = []
    for wk in weeks:
        for c in wk['waivers']:
            if c['status'] != 'complete' or not c.get('grade'): continue
            pid = c['id']; rid = rid_of[c['owner']]; cut = (c.get('cut') or [None])[0]
            rec = {'id': pid, 'owner': c['owner'], 'player': c['player'], 'pos': c['pos'], 'bid': c['bid'], 'week': wk['week'],
                   'week_grade': c['grade'], 'over': c.get('over'), 'next_bid': c.get('next_bid'), 'losers': c.get('losers'),
                   'cut': cut['player'] if cut else None, 'held': 0, 'started': 0, 'pts': 0.0, 'pts_started': 0.0, 'free_started': 0.0, 'cut_started': 0.0,
                   'bench_beat': 0, 'bottles': 0, 'dropped': None, 'log': []}
            for j in range(wk['week'], last + 1):
                t = mups[j].get(rid)
                if not t or pid not in (t.get('players') or []): rec['dropped'] = j; break
                pts = r2(t['players_points'].get(pid, stats.get(j, {}).get(pid, {}).get('pts_ppr', 0) or 0))
                st = pid in t['starters']
                free = (weeks[j - 1]['replacement'].get(c['pos']) or {}).get('pts', 0)
                cpts = r2(stats.get(j, {}).get(cut['id'], {}).get('pts_ppr', 0) or 0) if cut else 0
                low = min((t['players_points'].get(x, 0) for x in t['starters'] if x and x != '0'), default=0)
                rec['held'] += 1; rec['pts'] = r2(rec['pts'] + pts)
                if st:
                    rec['started'] += 1; rec['pts_started'] = r2(rec['pts_started'] + pts); rec['free_started'] = r2(rec['free_started'] + free); rec['cut_started'] = r2(rec['cut_started'] + cpts)
                    if pts <= 0: rec['bottles'] += 1
                elif pts > low: rec['bench_beat'] += 1
                rec['log'].append({'week': j, 'pts': pts, 'started': st, 'free': free, 'cut': cpts, 'low': r2(low)})
            r = rec
            if r['started'] and r['pts_started'] <= 0: g = 'I'
            elif r['started'] and r['pts_started'] > r['free_started']: g = 'A'
            elif r['started'] and r['pts_started'] > r['cut_started']: g = 'B'
            elif r['bench_beat'] and not r['started']: g = 'C'
            elif r['pts'] > 0: g = 'D'
            else: g = 'F'
            r['grade'] = g
            out.append(r)
    return out


# ---------- preview ----------
def preview(week, slots, projections, schedule):
    from math import erf, sqrt
    m = load(f'matchups_{week}.json')
    proj = {}
    for t in m:
        pts = {p: (projections.get(p, {}).get('pts_ppr') or 0) for p in t['players']}
        # projected total for the lineup currently set; empty slots project as zero
        cur = sum(pts.get(p, 0) for p in t['starters'] if p and p != '0')
        _, best = best_lineup(t['players'], pts, slots)
        proj[OWNERS[t['roster_id']]] = {'current': r2(cur), 'best': r2(best)}
    games = []
    for a, b in schedule[week]:
        pa, pb = proj[a]['best'], proj[b]['best']
        z = (pa - pb) / (SIM_SD * sqrt(2))
        p = 0.5 * (1 + erf(z / sqrt(2)))
        games.append({'a': a, 'a_proj': pa, 'b': b, 'b_proj': pb, 'a_win': r2(100 * p), 'b_win': r2(100 * (1 - p))})
    med = median_of([v['best'] for v in proj.values()])
    return {'week': week, 'games': games, 'projected_median': med, 'teams': proj}


# ---------- history ----------
def history():
    out = []
    for h in load('history.json'):
        u = {x['user_id']: DISPLAY.get(x['display_name'], x['display_name']) for x in h['users']}
        rows = []
        for r in h['rosters']:
            s = r['settings']
            rows.append((s['wins'], s['fpts'] + s.get('fpts_decimal', 0) / 100, s['losses'], u.get(r['owner_id'])))
        rows.sort()   # fewest wins, then fewest points: regular season last place is rows[0]
        champ = [u.get(next((r['owner_id'] for r in h['rosters'] if r['roster_id'] == x['w']), None))
                 for x in h['winners_bracket'] if x.get('p') == 1]
        out.append({'season': h['season'], 'champ': champ[0] if champ else None,
                    'last': rows[0][3], 'last_record': f'{rows[0][0]}-{rows[0][2]}',
                    'standings': [{'owner': n, 'w': w, 'l': l, 'pf': r2(pf)} for w, pf, l, n in reversed(rows)]})
    return out


# ---------- all time (regular season, 2023 to now) ----------
def alltime(weeks, season):
    path = os.path.join(RAW, 'history', 'allgames.json')
    games = [g for g in (json.load(open(path)) if os.path.exists(path) else []) if not g['playoff'] and g['opp']]
    # all-time ices by position and by NFL team. Team is the player's current team in Sleeper's map,
    # since the map does not keep history; defenses are their own team and exact.
    ice_pos = defaultdict(int); ice_team = defaultdict(int)
    def credit(pid):
        p = PLAYERS.get(pid, {})
        ice_pos[p.get('position', '?')] += 1
        team = pid if p.get('position') == 'DEF' else (p.get('team') or 'FA')
        ice_team[team] += 1
    for g in games:
        st = [s for s in g['starters'] if s and s != '0']
        for s in st:
            if g['pp'].get(s) is not None and g['pp'][s] <= ICE_LINE: credit(s)
        g['ice_n'] = sum(1 for s in st if g['pp'].get(s) is not None and g['pp'][s] <= ICE_LINE)
        g['minus4'] = any((g['pp'].get(s) or 0) <= -4 for s in st)
        g['bench'] = r2(sum(v for p, v in g['pp'].items() if p not in g['starters']))
    for wk in weeks:
        for n, t in wk['teams'].items():
            for p in t['starters']:
                if p['pts'] <= ICE_LINE: credit(p['id'])
            games.append({'season': season, 'week': wk['week'], 'owner': n, 'pts': t['pts'], 'opp': t['opp'], 'opp_pts': t['opp_pts'],
                          'ice_n': sum(1 for p in t['starters'] if p['pts'] <= ICE_LINE), 'minus4': any(p['pts'] <= -4 for p in t['starters']),
                          'bench': t['bench_pts']})
    rec = defaultdict(lambda: {'w': 0, 'l': 0, 'pf': 0.0, 'n': 0, 'ices': 0, 'minus4': False})
    h2h = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for g in games:
        r = rec[g['owner']]; won = g['pts'] > g['opp_pts']
        r['w' if won else 'l'] += 1; r['pf'] += g['pts']; r['n'] += 1; r['ices'] += g['ice_n']; r['minus4'] = r['minus4'] or g['minus4']
        h2h[g['owner']][g['opp']][0 if won else 1] += 1
    standings = sorted([{'owner': o, 'w': r['w'], 'l': r['l'], 'avg': r2(r['pf'] / r['n'])} for o, r in rec.items()],
                       key=lambda x: (-x['w'] / (x['w'] + x['l']), -x['avg']))
    # all-play: every week, each score against the other eleven. Luck is real wins minus the wins that rate predicts.
    byw = defaultdict(list)
    for g in games: byw[(str(g['season']), g['week'])].append(g)
    ap = defaultdict(lambda: [0, 0, 0]); mw = defaultdict(lambda: [0, 0])   # mw: a median game each week, a win for the top half
    for gs in byw.values():
        med = statistics.median(x['pts'] for x in gs)
        for g in gs:
            if g['pts'] != med: mw[g['owner']][0 if g['pts'] > med else 1] += 1
            for x in gs:
                if x is not g: ap[g['owner']][0 if g['pts'] > x['pts'] else 1 if g['pts'] < x['pts'] else 2] += 1
    allplay = []
    for o, (w, l, t) in ap.items():
        pct = (w + t / 2) / (w + l + t); r = rec[o]
        allplay.append({'owner': o, 'w': w, 'l': l, 't': t, 'pct': round(pct, 4), 'rw': r['w'], 'rl': r['l'], 'luck': round(r['w'] - r['n'] * pct, 1)})
    allplay.sort(key=lambda x: -x['pct'])
    median = sorted([{'owner': o, 'mw': mw[o][0], 'ml': mw[o][1], 'w': rec[o]['w'] + mw[o][0], 'l': rec[o]['l'] + mw[o][1], 'avg': rec[o]['pf'] / rec[o]['n']} for o in rec],
                    key=lambda x: (-x['w'] / (x['w'] + x['l']), -x['avg']))
    owned = []
    for a in h2h:
        for b, (w, l) in h2h[a].items():
            if a < b and w + l >= 3 and (min(w, l) == 0 or abs(w - l) >= 3):
                owned.append({'a': a, 'b': b, 'w': w, 'l': l} if w >= l else {'a': b, 'b': a, 'w': l, 'l': w})
    owned.sort(key=lambda x: (-(x['w'] - x['l']), -x['w']))
    wins = [g for g in games if g['pts'] > g['opp_pts']]
    def gm(g, extra=None): return {'owner': g['owner'], 'opp': g['opp'], 'season': g['season'], 'week': g['week'], 'pts': r2(g['pts']), 'margin': r2(g['pts'] - g['opp_pts'])}
    losses = [g for g in games if g['pts'] < g['opp_pts']]
    records = {'high': gm(max(games, key=lambda g: g['pts'])), 'low': gm(min(games, key=lambda g: g['pts'])),
               'blowout': gm(max(wins, key=lambda g: g['pts'] - g['opp_pts'])), 'closest': gm(min(wins, key=lambda g: g['pts'] - g['opp_pts'])),
               'loss_high': gm(max(losses, key=lambda g: g['pts'])), 'win_low': gm(min(wins, key=lambda g: g['pts'])),
               'bench': gm(max(games, key=lambda g: g['bench'])) | {'bench': max(g['bench'] for g in games)}}
    # streaks: the longest run of wins and of losses, credited to the game that ended the run's growth
    ordered = sorted(games, key=lambda g: (g['season'], g['week']))
    def tied(cands, key):
        """The record plus everyone else who matched it, oldest first."""
        top = max(c[key] for c in cands)
        holders = sorted([c for c in cands if c[key] == top], key=lambda c: (c['season'], c['week'] or 0))
        return holders[0] | {'also': holders[1:]}
    for kind, test in (('win_streak', lambda g: g['pts'] > g['opp_pts']), ('lose_streak', lambda g: g['pts'] < g['opp_pts'])):
        cur = defaultdict(int); runs = []   # every run, credited to the game that finished it at its peak
        for g in ordered:
            cur[g['owner']] = cur[g['owner']] + 1 if test(g) else 0
            if test(g):
                runs.append({'n': cur[g['owner']], 'owner': g['owner'], 'season': g['season'], 'week': g['week']})
        records[kind] = tied(runs, 'n')
    # ice streaks (weeks in a row with one) and droughts (weeks in a row without), across seasons
    for kind, test in (('ice_streak', lambda g: g['ice_n'] > 0), ('ice_drought', lambda g: g['ice_n'] == 0)):
        cur = defaultdict(int); runs = []
        for g in ordered:
            cur[g['owner']] = cur[g['owner']] + 1 if test(g) else 0
            if test(g):
                runs.append({'n': cur[g['owner']], 'owner': g['owner'], 'season': g['season'], 'week': g['week']})
        records[kind] = tied(runs, 'n')
    # season marks: finished seasons only for totals and records, any season for a single week
    by_season = defaultdict(lambda: {'pts': 0.0, 'w': 0, 'l': 0, 'ices': 0})
    for g in games:
        s = by_season[(g['season'], g['owner'])]
        s['pts'] += g['pts']; s['w' if g['pts'] > g['opp_pts'] else 'l'] += 1; s['ices'] += g['ice_n']
    done = {k: v for k, v in by_season.items() if k[0] != season}
    def sm(k, v, key): return {'owner': k[1], 'season': k[0], 'week': None, key: v[key] if key != 'pts' else r2(v['pts']), 'w': v['w'], 'l': v['l']}
    if done:
        k = max(done, key=lambda k: done[k]['pts']); records['season_pts'] = sm(k, done[k], 'pts')
        k = max(done, key=lambda k: (done[k]['w'], done[k]['pts'])); records['season_best'] = sm(k, done[k], 'w')
        k = min(done, key=lambda k: (done[k]['w'], done[k]['pts'])); records['season_worst'] = sm(k, done[k], 'w')
    # Ices in a season can be tied or broken mid-season, so every season counts; the week is when the owner reached the mark
    last_ice = {}
    for g in ordered:
        if g['ice_n']: last_ice[(g['season'], g['owner'])] = g['week']
    records['ices_season'] = tied([sm(k, v, 'ices') | {'week': last_ice.get(k) if k[0] == season else None} for k, v in by_season.items() if v['ices']], 'ices')
    records['ices_week'] = tied([gm(g) | {'ices': g['ice_n']} for g in games], 'ices')
    # every meeting between two owners, oldest first, for the series dots on next week's pairings
    meetings = defaultdict(list)
    for g in ordered:
        meetings[f'{g["owner"]}|{g["opp"]}'].append({'season': g['season'], 'week': g['week'], 'won': g['pts'] > g['opp_pts']})
    return {'seasons': sorted({g['season'] for g in games}), 'standings': standings, 'allplay': allplay, 'median': median,
            'h2h': {a: {b: v for b, v in d.items()} for a, d in h2h.items()}, 'owned': owned, 'records': records,
            'ices': {o: r['ices'] for o, r in rec.items()}, 'minus4': sorted(o for o, r in rec.items() if r['minus4']),
            'ices_by_pos': dict(ice_pos), 'ices_by_team': dict(ice_team), 'meetings': dict(meetings)}


# ---------- the auction, graded against points so far ----------
def auction(last):
    """The auction graded in Room Dollars (build/valuemodel.py): each position's pot is what the room spent there,
    split by points above the last starter, bend fitted on draft night, capped at the room's top price."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('valuemodel', os.path.join(HERE, 'valuemodel.py')); vm = importlib.util.module_from_spec(spec); spec.loader.exec_module(vm)
    picks = load('picks.json')
    rostered = defaultdict(float)   # (roster, player): points while on the drafter's roster
    starts = defaultdict(int)
    for w in range(1, last + 1):
        for t in load(f'matchups_{w}.json'):
            for p in (t.get('players') or []):
                rostered[(t['roster_id'], p)] += t['players_points'].get(p, 0) or 0
            for p in t['starters']:
                if p and p != '0': starts[ppos(p)] += 1
    counts = {pos: max(1, round(n / last)) for pos, n in starts.items() if pos in ('QB', 'RB', 'WR', 'TE', 'K', 'DEF')}   # the last starter at each position the league starts
    rows = [{'id': p['player_id'], 'price': int(p['metadata'].get('amount') or 0), 'player': pname(p['player_id']), 'pos': ppos(p['player_id']),
             'owner': OWNERS[p['roster_id']], 'pts': r2(rostered.get((p['roster_id'], p['player_id']), 0))} for p in picks]
    m = vm.fit(last, auction={'rows': rows, 'counts': counts})
    out = []
    for r in m['rows']:
        out.append({'id': r['id'], 'price': r['price'], 'player': r['player'], 'pos': r['rpos'], 'owner': r['owner'], 'pts': r['pts'], 'proj': r2(r['held_draft']),
                    'value': r2(r['now']), 'value_uncapped': r2(r['now_uncapped']), 'pvalue': r2(r['draft_night']), 'should': r2(r['draft_night']),
                    'draft_source': r['draft_night_source'], 'par': r2(r['par_now']), 'par_draft': None if r['par_draft'] is None else r2(r['par_draft']),
                    'surplus': r2(r['now'] - r['price']), 'capped': r['now_uncapped'] > r['now'] + 1e-9})
    out.sort(key=lambda x: (-x['price'], -x['pts']))
    spend = defaultdict(int); surplus = defaultdict(float); value = defaultdict(float); pvalue = defaultdict(float)
    for x in out:
        spend[x['owner']] += x['price']; surplus[x['owner']] += x['surplus']; value[x['owner']] += x['value']; pvalue[x['owner']] += x['pvalue']
    return {'rows': out, 'spend': dict(spend), 'surplus': {o: r2(v) for o, v in surplus.items()}, 'value': {o: r2(v) for o, v in value.items()},
            'pvalue': {o: r2(v) for o, v in pvalue.items()}, 'counts': counts, 'info': m['info'], 'cap': m['cap'], 'pot': m['pot'],
            'baseline': {pos: m['info'][pos]['line_now'] for pos in m['info']}, 'pool': sum(x['price'] for x in out) - len(out)}


def main():
    league = load('league.json')
    slots = league['roster_positions']
    last = league['settings']['last_scored_leg']
    nxt = league['settings']['leg']
    rosters = load('rosters.json')
    if int(os.environ.get('MBM_LAST') or 0) > last:
        # The week-end Front Office build: every game is final but Sleeper has not scored the week, so its records are added here
        # the way Sleeper will: a win or loss against the opponent, and another against the league median.
        for w in range(last + 1, int(os.environ['MBM_LAST']) + 1):
            ms = load(f'matchups_{w}.json'); pts = {m['roster_id']: float(m.get('points') or 0) for m in ms}; opp = {}
            for m in ms:
                for n in ms:
                    if n['matchup_id'] == m['matchup_id'] and n['roster_id'] != m['roster_id']: opp[m['roster_id']] = n['roster_id']
            ranked = sorted(pts.values()); med = (ranked[len(ranked) // 2 - 1] + ranked[len(ranked) // 2]) / 2
            for r in rosters:
                s = r['settings']; me = pts.get(r['roster_id'], 0.0); them = pts.get(opp.get(r['roster_id']), 0.0)
                for mine, other in ((me, them), (me, med)):
                    k = 'wins' if mine > other else 'losses' if mine < other else 'ties'; s[k] = s.get(k, 0) + 1
                for key, add in (('fpts', me), ('fpts_against', them)):
                    tot = round((s.get(key, 0) + s.get(key + '_decimal', 0) / 100 + add) * 100); s[key] = tot // 100; s[key + '_decimal'] = tot % 100
        last = int(os.environ['MBM_LAST']); nxt = last + 1
    last = min(last, REG_WEEKS); nxt = min(nxt, REG_WEEKS + 1)   # the season file is the regular season; playoff weeks are not in it
    if nxt <= last: nxt = last + 1   # Sleeper has scored the week but not rolled the league to the next one yet (Monday night to Wednesday)

    # schedule for every regular season week
    schedule = {}
    for w in range(1, REG_WEEKS + 1):
        m = load(f'matchups_{w}.json')
        pairs, seen = [], set()
        for t in m:
            for t2 in m:
                if t['roster_id'] < t2['roster_id'] and t['matchup_id'] == t2['matchup_id'] and t['matchup_id'] not in seen:
                    seen.add(t['matchup_id']); pairs.append((OWNERS[t['roster_id']], OWNERS[t2['roster_id']]))
        schedule[w] = pairs

    # Transactions by the week they count for. Sleeper's `leg` is the week a
    # claim was placed, not the week it played (a Sunday claim clears Wednesday
    # and plays the following week). So: waivers go by processing time, free
    # agent adds by pickup time, and the week is the Tuesday to Tuesday window
    # holding that moment. Week 1's window opens the Tuesday before kickoff.
    import datetime
    wk1_open = datetime.datetime.fromisoformat(league['season'] + '-09-08')   # Tue before Week 1
    def week_of(tx):
        ms = tx['status_updated'] if tx['type'] == 'waiver' else tx['created']
        days = (datetime.datetime.fromtimestamp(ms / 1000) - wk1_open).days
        return days // 7 + 1 if days >= 0 else 0   # 0 = preseason, ignored
    tx_by_week, seen = defaultdict(list), set()
    for w in range(1, last + 2):
        try:
            txs = load(f'transactions_{w}.json')
        except FileNotFoundError:
            continue
        for tx in txs:
            if tx['transaction_id'] in seen:
                continue
            seen.add(tx['transaction_id'])
            tx_by_week[week_of(tx)].append(tx)
    stats = {w: load(f'stats_{w}.json') for w in range(1, last + 1)}

    def projections_for(w):
        try: return load(f'projections_{w}.json')
        except FileNotFoundError: return {}
    weeks = [build_week(w, slots, tx_by_week, stats, projections_for(w)) for w in range(1, last + 1)]

    # claims that cleared for the coming week: no points yet, just the prices
    next_waivers = []
    nbids = defaultdict(list)
    for tx in tx_by_week.get(nxt, []):
        if tx['type'] == 'waiver':
            for pid in (tx.get('adds') or {}): nbids[pid].append((tx.get('settings') or {}).get('waiver_bid', 0))
    for tx in tx_by_week.get(nxt, []):
        if tx['type'] != 'waiver' or not tx['roster_ids']:
            continue
        rid = tx['roster_ids'][0]
        for pid in (tx.get('adds') or {}):
            bid = (tx.get('settings') or {}).get('waiver_bid', 0)
            nb = next((b for b in sorted(nbids[pid], reverse=True) if b < bid), None) if tx['status'] == 'complete' else None
            next_waivers.append({'id': pid, 'owner': OWNERS[rid], 'player': pname(pid), 'pos': ppos(pid), 'bid': bid, 'status': tx['status'],
                                 'next_bid': nb, 'over': (bid - (nb + 1) if nb is not None else bid) if tx['status'] == 'complete' else None,
                                 'cut': [{'id': d, 'player': pname(d), 'pos': ppos(d)} for d in (tx.get('drops') or {})] if tx['status'] == 'complete' else [],
                                 'created': tx['created']})

    h2h = defaultdict(lambda: defaultdict(int))
    for wk in weeks:
        for n, t in wk['teams'].items():
            if t['h2h'] == 'W':
                h2h[n][t['opp']] += 1
    st = standings(weeks, rosters, h2h)

    # ice tally
    tally = defaultdict(lambda: defaultdict(int))
    for wk in weeks:
        for ice in wk['ices']:
            tally[ice['owner']][ice['pos']] += 1
            tally[ice['owner']]['total'] += 1
    # penalty Ices: a blown proof deadline adds to the tally and stays there, paid or not (build/icedue.py)
    try:
        import sys as _s; _s.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import icedue as _ice
        for _o, _n in _ice.penalties().items(): tally[_o]['Penalty'] += _n; tally[_o]['total'] += _n
    except Exception: pass

    # points bought, season to date
    bought = defaultdict(lambda: {'spent': 0, 'pts_started': 0.0, 'pts_benched': 0.0, 'claims': 0})
    for wk in weeks:
        for c in wk['waivers']:
            if c['status'] != 'complete':
                continue
            b = bought[c['owner']]
            b['spent'] += c['bid']; b['claims'] += 1
            b['pts_started' if c['started'] else 'pts_benched'] += c['pts']
    for b in bought.values():
        b['pts_started'] = r2(b['pts_started']); b['pts_benched'] = r2(b['pts_benched'])
        b['per_point'] = r2(b['spent'] / b['pts_started']) if b['pts_started'] else None

    the_wire = wire(weeks, stats, last)
    league_mean = statistics.mean(t['pts'] for wk in weeks for t in wk['teams'].values())
    sim = simulate(weeks, schedule, rosters, league_mean)

    at = alltime(weeks, league['season'])
    try:
        projections = load(f'projections_{nxt}.json')
        prev = preview(nxt, slots, projections, schedule)
        for g in prev['games']:
            g['h2h'] = at['h2h'].get(g['a'], {}).get(g['b'], [0, 0])
            g['series'] = at['meetings'].get(f'{g["a"]}|{g["b"]}', [])
    except FileNotFoundError:
        prev = None

    season = {
        'league': {'name': league['name'], 'season': league['season'], 'last_scored_week': last, 'current_week': nxt,
                   'playoff_teams': league['settings']['playoff_teams'], 'playoff_week_start': league['settings']['playoff_week_start'],
                   'faab': league['settings']['waiver_budget'], 'median_scoring': bool(league['settings'].get('league_average_match')),
                   'slots': slots, 'tiebreak': 'points, then head to head'},
        'owners': OWNERS,
        'schedule': schedule,
        'weeks': weeks,
        'next_waivers': next_waivers,
        'standings': st,
        'ice_tally': {n: dict(v) for n, v in tally.items()},
        'ice_total': sum(v['total'] for v in tally.values()),
        'points_bought': dict(bought),
        'wire': the_wire,
        'sim': {'runs': SIM_RUNS, 'sd': SIM_SD, 'method': 'real schedule, median scoring, true strength drawn from a posterior around the shrunk mean and allowed to drift',
                'league_mean': r2(league_mean), 'odds': sim},
        'preview': prev,
        'history': history(),
        'alltime': at,
        'auction': auction(last),
    }
    with open(OUT, 'w') as f:
        json.dump(season, f, indent=1)
    print(f'wrote {OUT}: {last} weeks, {season["ice_total"]} ices, preview week {nxt}')


if __name__ == '__main__':
    main()
