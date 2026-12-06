#!/usr/bin/env python3
"""The End Zone: every touchdown by a league starter, live, plus the season and lifetime ledgers.

    python3 build/endzone.py --html            # build issues/endzone-week{N}.html
    python3 build/endzone.py --html --check    # scheduled runs: prints CHANGED or UNCHANGED against the last published build

The rule: a starter's own touchdowns (rushing, receiving, return, defensive) count, and passing
touchdowns count for quarterbacks. A Mahomes-to-Kelce score is one for each owner.
"""
import re, json, os, sys, datetime, urllib.request, base64, subprocess, hashlib, glob
import time as _t
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
LEAGUE = '1388943652427943936'
OWNERS = {1: 'Ian', 2: 'Tanner', 3: 'Brad', 4: 'Will', 5: 'Craig', 6: 'Ty', 7: 'Hayden', 8: 'PJ', 9: 'Ethan', 10: 'Sko', 11: 'John T', 12: 'Pelan'}
DISPLAY = {'ihoby': 'Ian', 'tannermgage': 'Tanner', 'BSedlak': 'Brad', 'wdisinger': 'Will', 'craigmccubbin1': 'Craig', 'tybaker3': 'Ty',
           'Hquandt14': 'Hayden', 'pjwill2': 'PJ', 'egal': 'Ethan', 'skojec02': 'Sko', 'johntra21': 'John T', 'ScottPelan': 'Pelan'}
def get(u): return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30))
def cached(path, url):
    if os.path.exists(path): return json.load(open(path))
    d = get(url); json.dump(d, open(path, 'w')); return d

P = json.load(open(os.path.join(ROOT, 'data', 'raw', 'players.json')))
def pname(i): return P.get(i, {}).get('full_name') or (P.get(i, {}).get('team', '') + ' DEF')
def ppos(i): return P.get(i, {}).get('position', '?')
def pteam(i): return i if ppos(i) == 'DEF' else P.get(i, {}).get('team')
POS_ORDER = ['QB', 'RB', 'WR', 'TE', 'K', 'DEF']

def ret_td(st):
    """A player's own return touchdowns. Sleeper files them under st_td and has left kr_td and pr_td empty for
    players since 2023; whichever it fills in, a score is counted once."""
    n = lambda k: int(st.get(k) or 0)
    return max(n('st_td'), n('kr_td') + n('pr_td'))
def tds(pid, st):
    """Touchdowns credited to a starter under the league's End Zone rule. A defense gets its own scores and its
    returns: Sleeper files a team defense's kick, punt and blocked-kick returns under def_st_td, never st_td.
    A player gets his own return (st_td), the same as the cloud's Rundown counts it."""
    n = lambda k: int(st.get(k) or 0); pos = ppos(pid)
    if pos == 'DEF': return n('def_td') + n('def_st_td')
    own = n('rush_td') + n('rec_td') + ret_td(st)
    return own + (n('pass_td') if pos == 'QB' else 0)
try: _SCORE = json.load(open(os.path.join(ROOT, 'data', 'raw', 'league.json')))['scoring_settings']
except Exception: _SCORE = {}
def tdpts(pid, st):
    """Fantasy points a starter's touchdowns were worth, under the same rule the End Zone counts them by."""
    n = lambda k: int(st.get(k) or 0); v = lambda k, d=6: _SCORE.get(k, d); pos = ppos(pid)
    if pos == 'DEF': return n('def_td') * v('def_td') + n('def_st_td') * v('def_st_td')
    return n('rush_td') * v('rush_td') + n('rec_td') * v('rec_td') + ret_td(st) * v('st_td') + (n('pass_td') * v('pass_td', 4) if pos == 'QB' else 0)
def td_kinds(pid, st):
    n = lambda k: int(st.get(k) or 0); pos = ppos(pid); out = []
    if pos == 'DEF':
        if n('def_td'): out.append(f'{n("def_td")} defensive')
        if n('def_st_td'): out.append(f'{n("def_st_td")} return')
        return out
    if pos == 'QB' and n('pass_td'): out.append(f'{n("pass_td")} passing')
    if n('rush_td'): out.append(f'{n("rush_td")} rushing')
    if n('rec_td'): out.append(f'{n("rec_td")} receiving')
    if ret_td(st): out.append(f'{ret_td(st)} return')
    return out

# ---------------- this week ----------------
state = get('https://api.sleeper.app/v1/state/nfl'); W = state['week']; season = state['season']
if '--week' in sys.argv: W = int(sys.argv[sys.argv.index('--week') + 1])   # preview a past week
games = get(f'https://api.sleeper.app/scores/nfl/regular/{season}/{W}')
def _started(gs): return any(g['status'] == 'in_game' or g['status'] == 'complete' or (g.get('metadata') or {}).get('is_over') for g in gs)
if W > 1 and not _started(games) and '--week' not in sys.argv:
    # the new week has not kicked off: keep last week's board on the wall until it does
    W -= 1; games = get(f'https://api.sleeper.app/scores/nfl/regular/{season}/{W}')
SIM = '--sim' in sys.argv
if SIM:
    # a rehearsal: the 3 o'clock games deep in the fourth, one drive inside the 20, the night games still to come
    _late = [gm for gm in games if datetime.datetime.fromtimestamp(int(gm.get('start_time') or 0) / 1000).weekday() == 6 and 14 <= datetime.datetime.fromtimestamp(int(gm.get('start_time') or 0) / 1000).hour < 18]
    for i, gm in enumerate(_late):
        md = gm.setdefault('metadata', {}); gm['status'] = 'in_game'; md['is_over'] = False; md['quarter'] = '4'; md['time_remaining'] = ['4:12', '7:48', '1:03', '11:30'][i % 4]
        _drives = [(md.get('away_team'), md.get('home_team'), 9, '2nd & 6'), (md.get('home_team'), md.get('away_team'), 1, '4th & Goal'), (md.get('away_team'), md.get('home_team'), 17, '1st & 10')]
        if i < len(_drives):
            md['possession'], md['yard_line_territory'], md['yard_line'], md['down_and_distance'] = _drives[i]
        if i == 1: md['home_score'] = 13; md['away_score'] = 41   # one blowout, so garbage time has something to tag
    for gm in games:
        dt = datetime.datetime.fromtimestamp(int(gm.get('start_time') or 0) / 1000)
        if dt.weekday() in (6, 0) and (dt.hour >= 18 or dt.weekday() == 0):
            md = gm.setdefault('metadata', {}); gm['status'] = 'pre_game'; md['is_over'] = False; md['quarter'] = ''; gm['start_time'] = int(_t.time() * 1000) + (3 if dt.weekday() == 6 else 27) * 3600 * 1000
gm_by_team = {}
for gm in games:
    md = gm.get('metadata') or {}; raw = str(md.get('quarter') or '').upper()
    q = int(raw) if raw.isdigit() else 2.5 if raw == 'HALF' else 5 if raw.startswith('OT') else 0
    info = {'over': bool(md.get('is_over')) or gm['status'] == 'complete' or raw == 'F', 'live': gm['status'] == 'in_game', 'quarter': q,
            'clock': md.get('time_remaining') or '', 'raw': raw, 'home': md.get('home_team'), 'away': md.get('away_team'), 'hs': md.get('home_score'), 'as': md.get('away_score'),
            'start': int(gm.get('start_time') or 0)}
    for t in (md.get('home_team'), md.get('away_team')):
        if t: gm_by_team[t] = info
def window_of(gm):
    try: dt = datetime.datetime.fromtimestamp(int(gm.get('start_time') or gm.get('start')) / 1000)
    except Exception: return ''
    wd, h = dt.weekday(), dt.hour
    if wd == 3: return 'Thursday night'
    if wd == 0: return 'Monday night'
    if wd == 6: return 'the London game' if h < 11 else 'the noon games' if h < 14 else "the 3 o'clock games" if h < 18 else 'Sunday night'
    return dt.strftime('%A')
now = datetime.datetime.now()
IN_PLAY = any(g['live'] for g in gm_by_team.values())
WINDOWS = {}
for gm in games:
    lab = window_of(gm)
    if not lab: continue
    md = gm.get('metadata') or {}; hg = gm_by_team.get(md.get('home_team'), {})
    w_ = WINDOWS.setdefault(lab, {'n': 0, 'q4': 0, 'over': True})
    w_['n'] += 1; w_['q4'] += int(bool(hg.get('live')) and not hg.get('over') and hg.get('quarter', 0) >= 4); w_['over'] = w_['over'] and hg.get('over', False)
# Scott Hanson's witching hour: about half of a window's games into the fourth quarter at once
WITCHING = [lab for lab, w_ in WINDOWS.items() if w_['n'] and not w_['over'] and w_['q4'] * 2 >= w_['n']]
week_started = any(g['live'] or g['over'] for g in gm_by_team.values())
week_over = bool(gm_by_team) and all(g['over'] for g in gm_by_team.values())
LIVE = not week_over and (IN_PLAY or (week_started and ((now.weekday() == 6 and now.hour >= 12) or now.weekday() in (0, 1))))
if SIM: LIVE = True
STORM = LIVE and bool(WITCHING)
_future = [gm for gm in games if not gm_by_team.get((gm.get('metadata') or {}).get('home_team'), {}).get('over') and gm['status'] != 'in_game' and int(gm.get('start_time') or 0) > _t.time() * 1000]
NEXT_KICK = min(_future, key=lambda gm: int(gm['start_time'])) if _future else None
if NEXT_KICK is None:
    try:
        _nx = [gm for gm in get(f'https://api.sleeper.app/scores/nfl/regular/{season}/{W + 1}') if int(gm.get('start_time') or 0) > _t.time() * 1000]
        NEXT_KICK = min(_nx, key=lambda gm: int(gm['start_time'])) if _nx else None
    except Exception: NEXT_KICK = None

m = get(f'https://api.sleeper.app/v1/league/{LEAGUE}/matchups/{W}')
STATS = get(f'https://api.sleeper.app/v1/stats/nfl/regular/{season}/{W}')
def gclock(pid):
    g = gm_by_team.get(pteam(pid))
    if not g: return 'BYE'
    if g['over']: return 'FINAL'
    if g['raw'] == 'HALF': return 'HALF'
    if not g['live']: return 'PRE'
    return ('OT ' if g['quarter'] >= 5 else f'Q{int(g["quarter"])} ') + g['clock']

def garbage(pid):
    """Garbage time: fourth quarter, and the game was already decided by 17 or more before this score."""
    g = gm_by_team.get(pteam(pid))
    if not g or not g['live'] or g['quarter'] != 4: return False
    try: hs, as_ = int(g['hs'] or 0), int(g['as'] or 0)
    except Exception: return False
    lead_after = (hs - as_) if pteam(pid) == g['home'] else (as_ - hs)   # the scoring team's lead once this touchdown counted
    before = lead_after - 7 if lead_after > 0 else lead_after + 7        # roughly what it was a moment earlier
    return abs(before) >= 17
def gscore(pid):
    g = gm_by_team.get(pteam(pid))
    return f'{g["away"]} {g["as"]}, {g["home"]} {g["hs"]}' if g and g.get('hs') is not None else ''

owners = {}   # name -> {'tds', 'scorers': [(pid, n)], 'left': games not yet final among starters, 'played': starters whose game is over}
for t in m:
    o = OWNERS[t['roster_id']]; scorers = []; left = 0; done = 0; tdp = 0
    for s in t['starters']:
        if not s or s == '0': continue
        n = tds(s, STATS.get(s) or {})
        if n: scorers.append((s, n)); tdp += tdpts(s, STATS.get(s) or {})
        g = gm_by_team.get(pteam(s))
        if g is None or g['over']: done += 1
        else: left += 1
    scorers.sort(key=lambda x: (-x[1], pname(x[0])))
    owners[o] = {'tds': sum(n for _, n in scorers), 'scorers': scorers, 'left': left, 'done': done, 'tdpts': tdp, 'team_pts': t.get('points') or 0}
board = sorted(owners, key=lambda o: (-owners[o]['tds'], -owners[o]['tdpts'], o))   # touchdowns first, then the points they were worth

# ---------------- the ticker: memory between runs ----------------
RECORDS_ONLY = bool(os.environ.get('MBM_EZ_RECORDS'))   # the end-of-week step (weekend.py): write data/endzone_records.json and stop there
STATE = os.path.join(ROOT, 'data', 'endzone_state.json'); LOG = os.path.join(ROOT, 'data', 'logs', f'endzone_log_wk{W}.json')
if '--week' in sys.argv or RECORDS_ONLY: STATE = '/tmp/endzone_preview_state.json'; LOG = f'/tmp/endzone_preview_log_wk{W}.json'   # neither touches the ticker's own memory
try: st_ = json.load(open(STATE))
except Exception: st_ = {}
if st_.get('week') != W: st_ = {'week': W, 'counts': {}, 'fingerprint': ''}
try: log = json.load(open(LOG))
except Exception: log = []
prev = st_.get('counts', {}); counts_now = {}; prev_k = st_.get('kinds', {}); kinds_now = {}
KIND = {'pass': ('&#127919;', 'Passing'), 'rush': ('&#127939;', 'Rushing'), 'rec': ('&#128588;', 'Receiving'), 'ret': ('&#128257;', 'Return'), 'def': ('&#128737;&#65039;', 'Defense')}
TIER_TAG = {3: ('&#127913;', 'Hat trick'), 4: ('&#9918;', 'Grand slam'), 5: ('&#9994;', 'Fistful'), 6: ('&#127866;', 'Six-pack')}
def kinds_of(pid):
    st = STATS.get(pid) or {}; n = lambda k: int(st.get(k) or 0); pos = ppos(pid)
    if pos == 'DEF': return {'def': n('def_td'), 'ret': n('def_st_td'), 'long': 0, 'first': 0}
    return {'pass': n('pass_td') if pos == 'QB' else 0, 'rush': n('rush_td'), 'rec': n('rec_td'), 'ret': ret_td(st),
            'long': n('pass_td_40p') + n('rec_td_40p') + (1 if n('rush_td_lng') >= 40 else 0), 'first': n('first_td')}
for o in board:
    for pid, n in owners[o]['scorers']:
        counts_now[pid] = n; kn = kinds_of(pid); kinds_now[pid] = kn
        was = prev.get(pid, 0); kp = prev_k.get(pid, {})
        if n > was and LIVE:
            delta = {k: kn.get(k, 0) - kp.get(k, 0) for k in KIND}
            st = STATS.get(pid) or {}; touches = int(st.get('rush_att') or 0) + int(st.get('rec') or 0)
            for k in range(was + 1, n + 1):
                kind = next((x for x in ('def', 'ret', 'pass', 'rec', 'rush') if delta.get(x, 0) > 0), None)
                if kind is None: kind = {'QB': 'pass', 'RB': 'rush', 'DEF': 'def'}.get(ppos(pid), 'rec')
                else: delta[kind] -= 1
                tags = [KIND[kind]]
                if kn.get('long', 0) > kp.get('long', 0) and kind in ('pass', 'rec', 'rush'): tags.append(('&#128163;', '40+ yards'))
                if kn.get('first', 0) > kp.get('first', 0): tags.append(('&#129351;', 'First score of the game'))
                if not log: tags.append(('&#128276;', 'First of the week'))
                if k in TIER_TAG: tags.append(TIER_TAG[k])
                if ppos(pid) == 'RB' and kind == 'rush' and touches <= 4: tags.append(('&#129413;', 'Vulture'))
                own_total = sum(x for p_, x in owners[o]['scorers'] if p_ != pid) + k
                g_ = gm_by_team.get(pteam(pid), {})
                if own_total == 1 and g_.get('quarter', 0) == 4: tags.append(('&#9889;', 'Off the schneid'))
                if garbage(pid): tags.append(('&#128465;&#65039;', 'Garbage time'))
                log.append({'time': now.strftime('%Y-%m-%d %H:%M'), 'clock': now.strftime('%-I:%M %p'), 'game': gclock(pid), 'owner': o, 'id': pid, 'player': pname(pid), 'pos': ppos(pid),
                            'nth': k, 'owner_total': own_total, 'win': window_of(g_), 'garbage': garbage(pid), 'score': gscore(pid), 'tags': tags})
st_['counts'] = counts_now; st_['kinds'] = kinds_now
json.dump(log, open(LOG, 'w'), indent=0)

# awards, from this week's ticker
first = log[0] if log else None; last = log[-1] if log else None
hat = [(pid, n) for pid, n in counts_now.items() if n >= 3]
haul = max(owners.values(), key=lambda v: v['tds'])['tds'] if owners else 0
haulers = [o for o in board if owners[o]['tds'] == haul and haul]
def games_left(o):
    """NFL games still to finish among an owner's starters. Two starters in the same game count once."""
    t = next(t for t in m if OWNERS[t['roster_id']] == o)
    left = set()
    for s_ in t['starters']:
        if not s_ or s_ == '0': continue
        g = gm_by_team.get(pteam(s_))
        if g and not g['over']: left.add((g['away'], g['home']))
    return len(left)
# shutout watch: still no touchdown, and down to the last game they have a starter in
shut_watch = [o for o in board if owners[o]['tds'] == 0 and games_left(o) == 1]
shut_out = [o for o in board if owners[o]['tds'] == 0 and owners[o]['left'] == 0]



# ---------------- ledgers: this season and all time ----------------
RAW = os.path.join(ROOT, 'data', 'raw'); HIST = os.path.join(RAW, 'history')
TIERS = [(6, 'six', 'The Six-Pack'), (5, 'fist', 'The Fistful'), (4, 'slam', 'Grand Slam'), (3, 'hat', 'Hat Trick')]
def tier_of(n): return next((k for lo, k, _ in TIERS if n >= lo), None)
TIER_NAME = {k: name for _, k, name in TIERS}
TROPHY_KEYS = ['top', 'haul', 'low', 'shut', 'cooler', 'kicked', 'vulture']
FEAT_KEYS = ['hat', 'slam', 'fist', 'six']
def touches(st): return int(st.get('rush_att') or 0) + int(st.get('rec') or 0)

def week_totals(matchups, stats, owner_of):
    """Everything one week's lineups say: totals by owner and position, feats, bench, matchup pairs, the top gun, the vulture."""
    out = defaultdict(lambda: defaultdict(int)); pl = []; bench = defaultdict(list); pairs = defaultdict(list); vult = []
    for t in matchups:
        o = owner_of(t['roster_id'])
        if not o: continue
        pairs[t.get('matchup_id')].append((o, t.get('points') or 0))
        for s in (t.get('players') or []):
            if s in t['starters'] or not s or s == '0': continue
            n = tds(s, stats.get(s) or {})
            if n: bench[o].append((s, n))
        for s in t['starters']:
            if not s or s == '0': continue
            st = stats.get(s) or {}; n = tds(s, st)
            if n:
                out[o][ppos(s)] += n; out[o]['total'] += n; out[o]['pts'] += tdpts(s, st); pl.append((o, s, n))
                if ppos(s) == 'RB' and int(st.get('rush_td') or 0) + int(st.get('rec_td') or 0) > 0: vult.append((touches(st), s, o, n))
    # top gun: most touchdowns by one starter; a non-quarterback wins any tie
    pl.sort(key=lambda x: (-x[2], ppos(x[1]) == 'QB', pname(x[1])))
    top = [(n_, s_, o_) for o_, s_, n_ in pl if pl and n_ == pl[0][2]]
    feats = [(n_, s_, o_) for o_, s_, n_ in pl if n_ >= 3]
    vult.sort(key=lambda x: (x[0], -x[3], pname(x[1])))
    vult = [v for v in vult if v[0] == vult[0][0]] if vult else []
    return {'tot': out, 'top': top, 'feats': feats, 'bench': bench, 'pairs': pairs, 'vult': vult, 'pl': pl}
def winners(vals, want_max=True):
    if not vals: return [], 0
    target = max(vals.values()) if want_max else min(vals.values())
    return [o for o in vals if vals[o] == target], target
def margin_list(tot, pairs):
    """Each matchup winner with their touchdown margin over the loser. Negative means kicked to death."""
    out = []
    for mid, ps in pairs.items():
        if len(ps) != 2: continue
        (a, pa), (b, pb) = ps
        if pa == pb: continue
        w_, l_ = (a, b) if pa > pb else (b, a)
        out.append((tot[w_]['total'] - tot[l_]['total'], w_, tot[w_]['total'], l_, tot[l_]['total']))
    out.sort(key=lambda x: (x[0], x[1])); return out
def cooler_list(bench):
    tot_b = {o: sum(n for _, n in v) for o, v in bench.items()}
    if not tot_b: return []
    hi = max(tot_b.values())
    return [(o, hi, bench[o]) for o in tot_b if tot_b[o] == hi and hi]
case_s = defaultdict(lambda: defaultdict(int)); case_l = defaultdict(lambda: defaultdict(int))
def credit(case, wk, names):
    tot = wk['tot']
    for n_, s_, o_ in wk['feats']: case[o_][tier_of(n_)] += 1
    for n_, s_, o_ in wk['top']: case[o_]['top'] += 1
    for o, _, _ in cooler_list(wk['bench']): case[o]['cooler'] += 1
    for t_, s_, o_, n_ in wk['vult']: case[o_]['vulture'] += 1
    ml = margin_list(tot, wk['pairs'])
    if ml:
        for d, w_, _, _, _ in ml:
            if d == ml[0][0]: case[w_]['kicked'] += 1
    vals = {o: tot[o]['total'] for o in names}
    for o in winners(vals)[0]: case[o]['haul'] += 1
    for o in winners(vals, False)[0]: case[o]['low'] += 1
    for o, v in vals.items():
        if v == 0: case[o]['shut'] += 1
season_tot = defaultdict(lambda: defaultdict(int)); week_marks = []; player_marks = []; shutouts = defaultdict(int)
six_club = []; this_wk = None
last_scored = W if week_over else W - 1
season_by = defaultdict(lambda: defaultdict(int))   # (season, owner) -> touchdowns
scorers_of = {}   # (season, week, owner) -> [(player, n)]
def note_marks(wk, names, season_, w):
    for o in names:
        week_marks.append((wk['tot'][o]['total'], o, season_, w)); season_by[str(season_)][o] += wk['tot'][o]['total']
        scorers_of[(str(season_), w, o)] = [(pname(s_), n_) for o_, s_, n_ in wk['pl'] if o_ == o]
    if wk['top']: n_, s_, o_ = wk['top'][0]; player_marks.append((n_, s_, o_, season_, w))
    for n_, s_, o_ in wk['feats']:
        if n_ >= 6: six_club.append((n_, s_, o_, season_, w))
for w in range(1, W + 1):
    mp = os.path.join(RAW, f'matchups_{w}.json')
    if w == W: mw, sw = m, STATS   # the live week: lineups from the API, never the cached pull
    elif not os.path.exists(mp): continue
    else: mw = json.load(open(mp)); sw = cached(os.path.join(RAW, f'stats_{w}.json'), f'https://api.sleeper.app/v1/stats/nfl/regular/{season}/{w}')
    wk = week_totals(mw, sw, lambda rid: OWNERS.get(rid))
    if w == W: this_wk = wk
    for o in OWNERS.values():
        for k, v in wk['tot'][o].items(): season_tot[o][k] += v
        if w <= last_scored and wk['tot'][o]['total'] == 0: shutouts[o] += 1
    if w <= last_scored: credit(case_s, wk, list(OWNERS.values())); note_marks(wk, list(OWNERS.values()), season, w)
life_tot = defaultdict(lambda: defaultdict(int)); life_shut = defaultdict(int); first_season = season
for h in json.load(open(os.path.join(RAW, 'history.json'))):
    first_season = min(first_season, h['season'])
    u = {x['user_id']: DISPLAY.get(x['display_name'], x['display_name']) for x in h['users']}
    rid_owner = {r['roster_id']: u.get(r['owner_id']) for r in h['rosters']}
    names = sorted(o for o in set(rid_owner.values()) if o)      # a fixed order: a set's own order changes from run to run, and owners level on a mark swapped places
    for w in range(1, int(h.get('playoff_week_start') or 15)):
        mp = os.path.join(HIST, f'{h["season"]}_m{w}.json')
        if not os.path.exists(mp): continue
        try: sw = cached(os.path.join(HIST, f'stats_{h["season"]}_{w}.json'), f'https://api.sleeper.app/v1/stats/nfl/regular/{h["season"]}/{w}')
        except Exception: continue
        wk = week_totals(json.load(open(mp)), sw, lambda rid: rid_owner.get(rid))
        credit(case_l, wk, names); note_marks(wk, names, h['season'], w)
        for o in names:
            for k, v in wk['tot'][o].items(): life_tot[o][k] += v
            if wk['tot'][o]['total'] == 0: life_shut[o] += 1
for o in OWNERS.values():
    for k, v in season_tot[o].items(): life_tot[o][k] += v
    life_shut[o] += shutouts[o]
    for k in TROPHY_KEYS + FEAT_KEYS: case_l[o][k] += case_s[o][k]
week_marks.sort(key=lambda x: (-x[0], x[2], x[3])); player_marks.sort(key=lambda x: (-x[0], x[3], x[4])); six_club.sort(key=lambda x: (-x[0], x[3], x[4]))
league_week = sum(v['tds'] for v in owners.values()); league_season = sum(season_tot[o]['total'] for o in OWNERS.values())

# the End Zone's marks go to the site's record book, not this page
if '--week' not in sys.argv:
    json.dump({'season': season, 'first_season': first_season, 'through_week': last_scored,
               'week_owner': [{'n': n_, 'owner': o_, 'season': s_, 'week': w_, 'scorers': scorers_of.get((str(s_), w_, o_), [])} for n_, o_, s_, w_ in week_marks[:5]],
               'week_player': [{'n': n_, 'id': s_, 'player': pname(s_), 'pos': ppos(s_), 'owner': o_, 'season': se_, 'week': w_} for n_, s_, o_, se_, w_ in player_marks[:5]],
               'six_club': [{'n': n_, 'id': s_, 'player': pname(s_), 'pos': ppos(s_), 'owner': o_, 'season': se_, 'week': w_} for n_, s_, o_, se_, w_ in six_club],
               'lifetime': {o: {'tds': life_tot[o]['total'], 'shutouts': life_shut[o], **{k: case_l[o][k] for k in TROPHY_KEYS + FEAT_KEYS}} for o in OWNERS.values()},
               'season_tds': {o: season_tot[o]['total'] for o in OWNERS.values()},
               'season_ledger': {o: {k: season_tot[o].get(k, 0) for k in ('total', 'pts', 'QB', 'RB', 'WR', 'TE', 'K', 'DEF')} for o in OWNERS.values()},   # this season by position, for the Record Book's End Zone chapter
               'season_by': {k: dict(v) for k, v in season_by.items()}},
              open(os.path.join(ROOT, 'data', 'endzone_records.json'), 'w'), indent=0)
if RECORDS_ONLY: print('touchdown records written through week %d' % last_scored); sys.exit()

# ---------------- images ----------------
IMG = os.path.join(HERE, 'photos'); PL = os.path.join(IMG, 'players'); TM = os.path.join(IMG, 'teams')
def b64(path, mime): return f'data:{mime};base64,' + base64.b64encode(open(path, 'rb').read()).decode()
def fetch(url, out, size):
    if not os.path.exists(out):
        try: data = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20).read()
        except Exception: return None
        tmp = out + '.dl'; open(tmp, 'wb').write(data)
        subprocess.run(['sips', '-Z', str(size), '-s', 'formatOptions', '70', tmp, '--out', out], capture_output=True); os.remove(tmp)
    return out if os.path.exists(out) else None
def headshot(pid):
    if ppos(pid) == 'DEF':
        p = fetch(f'https://sleepercdn.com/images/team_logos/nfl/{pid.lower()}.png', os.path.join(TM, f'{pid}.png'), 56); return b64(p, 'image/png') if p else ''
    p = fetch(f'https://sleepercdn.com/content/nfl/players/thumb/{pid}.jpg', os.path.join(PL, f'{pid}.jpg'), 96); return b64(p, 'image/jpeg') if p else ''
_oimg = {}
def owner_img(n):
    if n not in _oimg:
        f = os.path.join(IMG, f'owner-{n.lower().replace(" ", "-")}.jpg'); _oimg[n] = b64(f, 'image/jpeg') if os.path.exists(f) else ''
    return _oimg[n]
# owner photos once, as CSS classes
def slug(n): return n.lower().replace(' ', '-')
OWNER_CSS = ''.join(f'.o-{slug(n)}{{background-image:url({owner_img(n)})}}' for n in OWNERS.values())



# ---------------- the red zone: league starters whose team has the ball inside the 20 ----------------
def redzone_now():
    """[(team, yard line, down and distance, [(owner, pid)])] for live games with the ball inside the opponent's 20."""
    out = []
    for gm in games:
        if gm['status'] != 'in_game': continue
        md = gm.get('metadata') or {}
        poss = (md.get('possession') or '').upper(); terr = (md.get('yard_line_territory') or '').upper()
        try: yl = int(md.get('yard_line') or 0)
        except Exception: yl = 0
        if not poss or not yl or not terr or terr == poss or yl > 20: continue
        ours = [(o, s) for t in m for o in [OWNERS[t['roster_id']]] for s in t['starters'] if s and s != '0' and pteam(s) == poss and ppos(s) != 'DEF']
        defs = [(o, s) for t in m for o in [OWNERS[t['roster_id']]] for s in t['starters'] if s and s != '0' and ppos(s) == 'DEF' and s == terr]
        out.append((poss, yl, md.get('down_and_distance') or '', ours, gm_by_team.get(poss), defs))
    return out
RZ = redzone_now() if IN_PLAY else []


# ---------------- the witching hour ----------------
BOLT = '<svg viewBox="0 0 24 24"><path d="M13 2 4 14h6l-1 8 9-12h-6z"/></svg>'
STORM_CSS = ''
def witch_banner(): return ''

# ---------------- page ----------------
def fold(key, head, body, open_=False):
    """A section that folds at its heading. The reader's choice is remembered on the phone (FOLD_JS)."""
    return f'<details class="bfold" data-k="{key}"{" open" if open_ else ""}><summary><h2>{head}</h2></summary>{body}</details>'
FOLD_JS = '<script>(function(){function k(d){return "ez:fold:"+d.dataset.k}document.querySelectorAll("details[data-k]").forEach(function(d){try{var v=localStorage.getItem(k(d));if(v!==null)d.open=v==="1"}catch(e){}});document.addEventListener("toggle",function(e){var d=e.target;if(d.dataset&&d.dataset.k){try{localStorage.setItem(k(d),d.open?"1":"0")}catch(e2){}}},true)})();</script>'
def ord_(n): return f'{n}{"th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")}'
def pos_pill(p): return f'<i class="pos">{p}</i>'
def on_field(o):
    """Starters this owner has in a game being played right now: the ones who could score."""
    t = next(t for t in m if OWNERS[t['roster_id']] == o)
    return sum(1 for s_ in t['starters'] if s_ and s_ != '0' and (gm_by_team.get(pteam(s_)) or {}).get('live') and not (gm_by_team.get(pteam(s_)) or {}).get('over'))
def tile(o, i):
    v = owners[o]; n = v['tds']
    faces = ''.join(f'<span class="sc"><img src="{headshot(pid)}" alt="">{f"<b>&times;{k}</b>" if k > 1 else ""}</span>' for pid, k in v['scorers'][:6])
    cls = 'zero' if n == 0 else ''
    if IN_PLAY: cls += ' onfield' if on_field(o) else ' idle'
    ribbon = ('<div class="rib out">SHUTOUT</div>' if o in shut_out else '<div class="rib watch">SHUTOUT WATCH</div>' if o in shut_watch and week_started else '')
    if o in haulers and n and len(haulers) == 1: ribbon = '<div class="rib top">BIGGEST HAUL</div>'
    return (f'<div class="tile {cls}" style="--i:{i}" data-o="{slug(o)}"><div class="face o-{slug(o)}"></div>{ribbon}<div class="n">{n}</div><div class="tdp">{v["tdpts"]:g} pts</div><div class="nm">{o}</div>'
            f'<div class="scs">{faces}</div></div>')
board_html = ''.join(tile(o, i) for i, o in enumerate(board))
# on the field: the in-game view. One chip per owner with a starter in a game right now; the board folds away.
live_html = ''
if IN_PLAY:
    _on = sorted((o for o in board if on_field(o)), key=lambda o: (-owners[o]['tds'], -owners[o]['tdpts'], o))
    _off = [o for o in board if not on_field(o)]
    chips = ''.join(f'<div class="lc" data-o="{slug(o)}"><span class="lf o-{slug(o)}"></span><span class="ln">{o}</span>'
                    f'<b>{owners[o]["tds"]}</b><i>{on_field(o)} playing</i></div>' for o in _on)
    rest = ''.join(f'<span class="lo o-{slug(o)}" title="{o}, {owners[o]["tds"]}"></span>' for o in _off)
    live_html = fold('live', f'On the field <small>{len(_on)} owner{"" if len(_on) == 1 else "s"} with starters playing now</small>',
                     f'<div class="lcs">{chips}</div>' + (f'<div class="lrest"><span>Sitting this one out</span>{rest}</div>' if rest else ''))
def detail(o):
    v = owners[o]; rk = board.index(o) + 1; rows = ''
    worth = '%g points off touchdowns' % v['tdpts'] + ((', %.0f%% of his %.1f' % (100 * v['tdpts'] / v['team_pts'], v['team_pts'])) if v['team_pts'] > 0 and v['tdpts'] else '')
    for pid, n in v['scorers']:
        kinds = ', '.join(td_kinds(pid, STATS.get(pid) or {}))
        rows += (f'<div class="dr"><img src="{headshot(pid)}" alt=""><span class="dp"><b>{pname(pid)}</b>{pos_pill(ppos(pid))}<i>{kinds}</i></span>'
                 f'<span class="dg">{gclock(pid)}</span><span class="dn">{n}</span></div>')
    if not rows: rows = '<div class="dr none">No touchdowns' + (' yet' if v['left'] else '') + '</div>'
    by_pos = ' &middot; '.join(f'{p} {season_tot[o][p]}' for p in POS_ORDER if season_tot[o][p]) or 'none'
    return (f'<div class="detail" id="d-{slug(o)}"><div class="dh"><span class="face o-{slug(o)}"></span><div><b>{o}</b><i>{ord_(rk)} on the board this week &middot; {v["left"]} starter{"" if v["left"] == 1 else "s"} still to play</i><i class="worth">{worth}</i></div>'
            f'<span class="dx" data-close="1">&times;</span></div><div class="drs">{rows}</div>'
            f'<div class="dby">{season_tot[o]["total"]} this season: {by_pos} &middot; <a href="owners/{slug(o)}.html" style="color:#fff">{o}&rsquo;s card &rarr;</a></div></div>')
details_html = ''.join(detail(o) for o in board)
DETAIL_JS = '<script>(function(){var open=null;document.addEventListener("click",function(e){var x=e.target.closest("[data-close]");if(x){x.closest(".detail").classList.remove("on");document.querySelectorAll(".tile.on").forEach(function(t){t.classList.remove("on")});open=null;return}var t=e.target.closest(".tile[data-o],.lc[data-o]");if(!t)return;var id="d-"+t.dataset.o;document.querySelectorAll(".detail.on,.tile.on").forEach(function(n){n.classList.remove("on")});if(open===id){open=null;return}open=id;t.classList.add("on");var d=document.getElementById(id);if(d){d.classList.add("on");d.scrollIntoView({behavior:"smooth",block:"nearest"})}});})();</script>'

# the red zone strip
rz_html = ''
def _dist(dd):
    m_ = re.search(r'&\s*(\d+)', dd or ''); return int(m_.group(1)) if m_ else None
def _bug(g, poss):
    dot = '<i class="pdot"></i>'; q = 'OT' if g['quarter'] >= 5 else 'HALF' if g['raw'] == 'HALF' else f'Q{int(g["quarter"])}'
    tm = lambda t, sc: f'<span class="tm{" has" if poss == t else ""}"><img src="{headshot(t)}" alt="">{t}<b>{"" if sc is None else sc}</b>{dot if poss == t else ""}</span>'
    return f'<div class="sbug">{tm(g["away"], g["as"])}{tm(g["home"], g["hs"])}<span class="clk">{q} {g["clock"]}</span></div>'
def field(team, yl, dd, ours, first=False, g=None, defs=()):
    """A broadcast look at the drive: the score bug, the turf with the line of scrimmage and the first-down line, the ball, and the league's starters lined up behind it."""
    x = lambda yard: 40 + (20 - yard) * 26
    opp = (g['away'] if team == g['home'] else g['home']) if g else ''; togo = _dist(dd); goal = bool(re.search('goal', dd or '', re.I)) or togo is None or togo >= yl
    svg = ''.join(f'<rect x="{40 + b * 130}" y="0" width="130" height="160" fill="{"#1a5c27" if b % 2 else "#1f6b2e"}"/>' for b in range(4)) + '<rect x="0" y="0" width="40" height="160" fill="#19552a"/>'
    for y in range(20, 0, -1):
        X = x(y); big = y % 5 == 0
        svg += f'<line x1="{X}" y1="0" x2="{X}" y2="160" stroke="#fff" stroke-opacity="{.8 if big else .28}" stroke-width="{2.5 if big else 1}"/>'
        svg += f'<line x1="{X - 13}" y1="48" x2="{X - 13}" y2="56" stroke="#fff" stroke-opacity=".6" stroke-width="1.5"/><line x1="{X - 13}" y1="104" x2="{X - 13}" y2="112" stroke="#fff" stroke-opacity=".6" stroke-width="1.5"/>'
        if big and y < 20:
            svg += (f'<text x="{X + 12}" y="150" font-size="22" font-weight="900" fill="#fff" fill-opacity=".85" text-anchor="middle" font-family="Archivo,Arial Narrow,sans-serif">{y}</text><path d="M{X + 26} 141 l7 4 -7 4z" fill="#fff" fill-opacity=".85"/>'
                    f'<text x="{X + 12}" y="26" font-size="22" font-weight="900" fill="#fff" fill-opacity=".85" text-anchor="middle" font-family="Archivo,Arial Narrow,sans-serif" transform="rotate(180 {X + 12} 18)">{y}</text>')
    svg += ('<rect x="560" y="0" width="40" height="160" fill="#8a0a0a"/><rect x="560" y="0" width="40" height="160" fill="url(#ezst)"/>'
            f'<image href="{headshot(opp or team)}" x="565" y="50" width="30" height="30" opacity=".9"/><text x="580" y="128" font-size="12" font-weight="900" fill="#fff" text-anchor="middle" transform="rotate(-90 580 128)" letter-spacing="3" font-family="Archivo,sans-serif">{opp or "END ZONE"}</text>'
            '<line x1="560" y1="0" x2="560" y2="160" stroke="#fff" stroke-width="4"/><rect x="556" y="1" width="8" height="12" rx="1" fill="#ff7a00"/><rect x="556" y="147" width="8" height="12" rx="1" fill="#ff7a00"/>')
    if not goal and togo is not None: svg += f'<line x1="{x(yl - togo)}" y1="0" x2="{x(yl - togo)}" y2="160" stroke="#F2C14E" stroke-width="3"/>'
    bx = x(yl)
    svg += (f'<line x1="{bx}" y1="0" x2="{bx}" y2="160" stroke="#2f7bff" stroke-width="3"/>'
            f'<g class="pig" transform="translate({bx + 12} 80) rotate(-25)"><ellipse rx="13" ry="8" fill="#7a3f14" stroke="#fff" stroke-width="1.2"/><line x1="-5" y1="0" x2="5" y2="0" stroke="#fff" stroke-width="1.6"/><line x1="-3" y1="-2.5" x2="-3" y2="2.5" stroke="#fff" stroke-width="1"/><line x1="0" y1="-2.5" x2="0" y2="2.5" stroke="#fff" stroke-width="1"/><line x1="3" y1="-2.5" x2="3" y2="2.5" stroke="#fff" stroke-width="1"/></g>')
    n_ = len(ours); rows = min(3, -(-n_ // 3)); per = -(-n_ // max(1, rows)) if n_ else 1; nb = max(0, (bx - 40 - 28) // 78 + 1); faces = ''
    ys = [50] if rows <= 1 else [33, 73] if rows == 2 else [22, 50, 78]
    for i, (o, pid) in enumerate(ours):
        r_, j = divmod(i, per); px = bx - 40 - j * 78 if j < nb else bx + 50 + (j - nb) * 78; py = ys[min(r_, len(ys) - 1)]
        faces += f'<span class="fp" style="left:{100 * min(px, 548) / 600:.1f}%;top:{py}%;--i:{i}" title="{pname(pid)}, {o}"><img src="{headshot(pid)}" alt=""><i class="o-{slug(o)}"></i><b>{pid if ppos(pid) == "DEF" else pname(pid).split()[-1]}</b></span>'
    dfs = ''.join(f'<span class="fd" title="{o}&rsquo;s {t} defense"><i class="o-{slug(o)}"></i>{o} has the D</span>' for o, t in defs)
    mini = ''.join(f'<img src="{headshot(pid)}" alt="" title="{pname(pid)}, {o}">' for o, pid in ours[:6]) + (f'<em>+{len(ours) - 6}</em>' if len(ours) > 6 else '')
    where = ('Goal to go' if goal else dd) + f' at the {opp} {yl}' + (f' &middot; {n_} league starter{"" if n_ == 1 else "s"} on the field' if n_ else '')
    return (f'<details class="rzg{" hot" if goal and yl <= 5 else ""}"{" open" if first else ""}><summary class="rzt"><img src="{headshot(team)}" alt=""><span>{team} ball</span><span class="dd">{"GOAL TO GO" if goal else dd}</span>'
            f'<span class="mt"><i style="left:{100 * (20 - yl) / 20:.0f}%"></i></span><span class="yl">{yl}</span><span class="mf">{mini}</span><span class="car"></span></summary>'
            f'<div class="drive">{_bug(g, team) if g else ""}<div class="where"><b>{team}</b> {where}</div>'
            f'<div class="turf2"><svg viewBox="0 0 600 160" preserveAspectRatio="none"><defs><pattern id="ezst" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="4" height="8" fill="#ffffff14"/></pattern></defs>{svg}</svg>{faces}{"" if n_ else "<span class=fnone>no league starters on the field</span>"}</div>'
            + (f'<div class="dfs">{dfs}</div>' if dfs else '') + '</div></details>')
if RZ:
    rz_html = f'<details class="rz" data-k="rz" open><summary class="rzh"><span class="beacon"></span>RED ZONE<small>{len(RZ)} drive{"" if len(RZ) == 1 else "s"} inside the 20</small></summary>{"".join(field(r[0], r[1], r[2], r[3], i == 0, r[4], r[5]) for i, r in enumerate(RZ))}</details>'

# the ticker
def tick_tags(e):
    tags = e.get('tags') or [('', ord_(e['nth']) + ' of the day')]
    out = ''
    for em, lab in tags:
        if lab in ('Passing', 'Rushing', 'Receiving', 'Return', 'Defense'): continue
        title = e.get('score') or lab if lab == 'Garbage time' else lab
        out += '<i title="' + title + '">' + ('<em>' + em + '</em>' if em else '') + lab + '</i>'
    return ('<span class="tags">' + out + '</span>') if out else ''
def tick_row(e):
    kind = next((em for em, lab in (e.get('tags') or []) if lab in ('Passing', 'Rushing', 'Receiving', 'Return', 'Defense')), '')
    team = pteam(e['id']) or ''
    return ('<div class="tk"><div class="td"><b>TD</b><em>' + kind + '</em></div><img class="ph" src="' + headshot(e['id']) + '" alt="">'
            '<div class="tp"><div class="nm">' + e['player'] + pos_pill(e['pos']) + '</div><div class="meta"><img src="' + headshot(team) + '" alt="">' + team + ' &middot; ' + e['game'] + ' &middot; ' + e['clock'] + '</div>' + tick_tags(e) + '</div>'
            '<div class="bug"><span class="to o-' + slug(e['owner']) + '"></span><span class="on">' + e['owner'].upper() + '</span><b>' + str(e['owner_total']) + '</b></div></div>')
def feed(entries):
    out = ''; cur = None
    for e in entries:
        w_ = (e.get('win') or '').replace('the ', '').upper()
        if w_ != cur: out += '<div class="tw">' + (w_ or 'THIS WEEK') + '</div>'; cur = w_
        out += tick_row(e)
    return out
WRANK = {'Thursday night': 0, 'Friday': 1, 'Saturday': 2, 'the London game': 2.5, 'the noon games': 3, "the 3 o'clock games": 4, 'Sunday night': 5, 'Monday night': 6}
_feed = sorted(enumerate(log), key=lambda x: (-WRANK.get(x[1].get('win'), 9), -x[0]))   # the latest window on top, newest first inside it
ticker_html = feed(e for _, e in _feed[:60])
crawl_html = ''
if log and LIVE:
    items = ''.join('<span><em>' + next((em for em, lab in (e.get('tags') or []) if lab in ('Passing', 'Rushing', 'Receiving', 'Return', 'Defense')), '&#127944;') + '</em><img src="' + headshot(e['id']) + '" alt=""><b>' + e['player'].split()[-1].upper() + '</b> ' + e['owner'] + ' ' + str(e['owner_total']) + '</span>' for e in reversed(log[-10:]))
    crawl_html = '<div class="crawl"><div class="cl-lab">TD</div><div class="cl-track"><div class="cl-run">' + items + items + '</div></div></div>'
first = log[0] if log else None; last = log[-1] if log else None
tick_notes = ''
if first: tick_notes += f'<span><i>First of the week</i><b>{first["player"]}</b> {first["owner"]} &middot; {first["clock"]}</span>'
if last and len(log) > 1: tick_notes += f'<span><i>Latest</i><b>{last["player"]}</b> {last["owner"]} &middot; {last["clock"]}</span>'
_gt = [e for e in log if e.get('garbage')]
if _gt: tick_notes += f'<span><i>Garbage time</i><b>{len(_gt)}</b> of {len(log)} &middot; fourth quarter, game already decided by 17</span>'

# the shelf: six trophies, every one awarded every week, nothing carried over
TIER_COL = {'top': '#F2C14E', 'haul': '#F2C14E', 'low': '#A7A9AE', 'cooler': '#7FB7DC', 'kicked': '#C9CED6', 'vulture': '#C67C3B'}
CUP = '<svg viewBox="0 0 40 40"><path d="M10 6h20v8a10 10 0 0 1-20 0z" fill="var(--c)"/><path d="M8 8H4v4a6 6 0 0 0 6 6M32 8h4v4a6 6 0 0 1-6 6" fill="none" stroke="var(--c)" stroke-width="3"/><path d="M17 24h6v5h-6zM12 31h16v4H12z" fill="var(--c)"/></svg>'
COOLER = '<svg viewBox="0 0 40 40"><rect x="5" y="14" width="30" height="20" rx="3" fill="var(--c)"/><rect x="8" y="9" width="24" height="7" rx="2" fill="var(--c)" opacity=".7"/><rect x="16" y="6" width="8" height="4" rx="2" fill="var(--c)"/><rect x="5" y="20" width="30" height="3" fill="var(--panel)" opacity=".6"/></svg>'
BOOT = '<svg viewBox="0 0 40 40"><path d="M10 6h10v14l12 6v8H6V20l4-2z" fill="var(--c)"/><path d="M6 30h26" stroke="var(--panel)" stroke-width="2"/></svg>'
BIRD = '<svg viewBox="0 0 40 40"><path d="M6 24c6-10 14-14 22-12l6-4-3 7c2 4 0 10-6 13H12z" fill="var(--c)"/><path d="M12 28l-4 6M18 29l-2 6" stroke="var(--c)" stroke-width="3" stroke-linecap="round"/><circle cx="29" cy="14" r="1.6" fill="var(--panel)"/></svg>'
def tcard(kind, title, who, sub, imgs, n=None, stamp=False, icon=None, badge=''):
    col = TIER_COL.get(kind, '#F2C14E'); imgs = [u for u in imgs if u]
    if len(imgs) <= 1: pic = f'<img src="{imgs[0]}" alt="">' if imgs else ''
    else: pic = '<div class="stack">' + ''.join(f'<img src="{u}" alt="" style="z-index:{9 - j}">' for j, u in enumerate(imgs[:3])) + (f'<em>+{len(imgs) - 3}</em>' if len(imgs) > 3 else '') + '</div>'
    return (f'<div class="tro {kind}{" stamped" if stamp else ""}" style="--c:{col}"><div class="ti">{icon or CUP}</div><i>{title}</i>{f"<u>{badge}</u>" if badge else ""}{pic}<b>{who}</b><span>{sub}</span>'
            + (f'<div class="tn">{n}</div>' if n is not None else '') + ('<div class="stamp">SHUTOUT</div>' if stamp else '') + '</div>')
def more(lst): return f' &middot; +{len(lst) - 1} more' if len(lst) > 1 else ''
def joined(os_): return ' &amp; '.join(os_[:2]) + (f' +{len(os_) - 2}' if len(os_) > 2 else '')
names = list(OWNERS.values()); wk0 = this_wk or {'tot': defaultdict(lambda: defaultdict(int)), 'top': [], 'feats': [], 'bench': {}, 'pairs': {}, 'vult': []}
sofar = '' if week_over else ' so far'
hw = ''
# 1 top gun
if wk0['top']:
    n, pid, o = wk0['top'][0]; ties = wk0['top']; k = tier_of(n)
    hw += tcard('top', 'Top gun' + sofar, joined([pname(t[1]) for t in ties]), joined(list(dict.fromkeys(t[2] for t in ties))) + f' &middot; {n} touchdown{"" if n == 1 else "s"}' + (' each' if len(ties) > 1 else ''),
                [headshot(t[1]) for t in ties], n, badge=TIER_NAME[k] if k else '')
else: hw += tcard('top', 'Top gun' + sofar, 'Nobody yet', 'no touchdowns so far', [], 0)
# 2 haul, 3 low man
hs_, hv = winners({o: owners[o]['tds'] for o in names}) if owners else ([], 0)
hw += tcard('haul', 'Biggest haul' + sofar, joined(hs_), f'{hv} touchdown{"" if hv == 1 else "s"}', [owner_img(o) for o in hs_], hv)
ls_, lv = winners({o: owners[o]['tds'] for o in names}, False) if owners else ([], 0)
shut = lv == 0 and all(o in shut_out for o in ls_) and week_started
hw += tcard('low', 'Low man' + sofar, joined(ls_), f'{lv} touchdown{"" if lv == 1 else "s"}' + (', out of games' if shut else ''), [owner_img(o) for o in ls_], lv, stamp=shut)
# 4 cooler
cl = cooler_list(wk0['bench'])
if cl:
    o, n_b, lst = cl[0]
    names_b = ', '.join(f'{pname(pid)}{" x" + str(k) if k > 1 else ""}' for pid, k in sorted(lst, key=lambda x: -x[1])[:3])
    hw += tcard('cooler', 'Left in the cooler' + sofar, joined([c[0] for c in cl]), f'{n_b} on the bench: {names_b}', [owner_img(c[0]) for c in cl], n_b, icon=COOLER)
else: hw += tcard('cooler', 'Left in the cooler' + sofar, 'Clean benches', 'nothing left behind so far', [], 0, icon=COOLER)
# 5 kicked to death
ml = margin_list(wk0['tot'], wk0['pairs']) if week_over else []
if ml:
    d, w_, wt, l_, lt = ml[0]; ties = [x for x in ml if x[0] == d]
    sub = (f'won with {wt} touchdown{"" if wt == 1 else "s"} to {l_}&rsquo;s {lt}' if d < 0 else f'slimmest edge: {wt} to {l_}&rsquo;s {lt}') + more(ties)
    hw += tcard('kicked', 'Kicked to death', joined([x[1] for x in ties]), sub, [owner_img(x[1]) for x in ties], wt, icon=BOOT)
else: hw += tcard('kicked', 'Kicked to death', 'Decided Monday', 'matchups have to finish first', [], None, icon=BOOT)
# 6 the vulture
if wk0['vult']:
    t_, pid, o, n = wk0['vult'][0]; ties = wk0['vult']
    hw += tcard('vulture', 'The vulture' + sofar, joined([pname(v[1]) for v in ties]), joined(list(dict.fromkeys(v[2] for v in ties))) + f' &middot; {n} touchdown{"" if n == 1 else "s"} on {t_} touch{"" if t_ == 1 else "es"}', [headshot(v[1]) for v in ties], t_, icon=BIRD)
else: hw += tcard('vulture', 'The vulture' + sofar, 'Nobody yet', 'no running back has scored', [], None, icon=BIRD)

# the case
GOOD = ['top', 'haul', 'vulture']
case_rows = ''
for o in sorted(names, key=lambda o: (-sum(case_s[o][k] for k in GOOD), -sum(case_l[o][k] for k in GOOD), o)):
    cells = ''.join(f'<td><b>{case_s[o][k] or "&middot;"}</b><i>{case_l[o][k] or "&middot;"}</i></td>' for k in TROPHY_KEYS)
    case_rows += f'<tr><td class="own"><span class="mini o-{slug(o)}"></span>{o}</td>{cells}</tr>'
CASE_HEAD = ''.join(f'<th>{h}</th>' for h in ['Top Gun', 'Haul', 'Low Man', 'Shutout', 'Cooler', 'Kicked', 'Vulture'])

# the ledger
LPOS = [p for p in ['QB', 'RB', 'WR', 'TE', 'K', 'DEF'] if any(season_tot[o].get(p) for o in OWNERS.values())]
lead = sorted(names, key=lambda o: (-season_tot[o]['total'], -season_tot[o]['pts'], o))   # touchdowns first, then the points they were worth
def ledger_row(o, i):
    cells = ''.join(f'<td>{season_tot[o][p] or "&middot;"}</td>' for p in LPOS)
    return f'<tr><td class="rk">{i + 1}</td><td class="own"><span class="mini o-{slug(o)}"></span>{o}</td><td class="big">{season_tot[o]["total"]}</td><td class="tdpc">{season_tot[o]["pts"]:g}</td>{cells}<td class="life">{life_tot[o]["total"]}</td></tr>'
ledger_html = ''.join(ledger_row(o, i) for i, o in enumerate(lead))

# status and countdown
COUNT_JS = '<script>(function(){var cs=document.querySelectorAll(".count[data-on]");if(!cs.length)return;function t(){cs.forEach(function(c){var on=+c.dataset.on,b=c.querySelectorAll("b");var d=Math.max(0,on-Date.now());var s=Math.floor(d/1000);var v=[Math.floor(s/86400),Math.floor(s%86400/3600),Math.floor(s%3600/60),s%60];for(var i=0;i<4;i++)b[i].textContent=(v[i]<10&&i?"0":"")+v[i];});}t();setInterval(t,1000);})();</script>'
def count_tiles(ms): return f'<div class="count" data-on="{ms}"><span><b>--</b><i>days</i></span><span><b>--</b><i>hrs</i></span><span><b>--</b><i>min</i></span><span><b>--</b><i>sec</i></span></div>'
def next_block(label):
    if not NEXT_KICK: return ''
    ms = int(NEXT_KICK['start_time']); dt = datetime.datetime.fromtimestamp(ms / 1000)
    lab = window_of(NEXT_KICK).replace('the ', '').upper()
    return f'<div class="nextw"><div class="nl">{label}</div><div class="nb">{lab} &middot; {dt.strftime("%-I:%M %p").upper()} {_t.strftime("%Z")}</div>{count_tiles(ms)}</div>'
if LIVE and IN_PLAY:
    live_games = sorted({(g['away'], g['home']) for g in gm_by_team.values() if g['live']})
    status = f'<div class="status live"><span class="beacon"></span>LIVE &middot; {len(live_games)} game{"" if len(live_games) == 1 else "s"} in progress &middot; {league_week} touchdown{"" if league_week == 1 else "s"} so far</div>'
elif LIVE: status = next_block('Next window')
else: status = ''
title_line = f'Week {W}' + (' is in the books' if week_over else '')

_ids = sorted({s_ for t in m for s_ in (t.get('players') or []) + t['starters'] if s_ and s_ != '0'})
_teams = sorted({pteam(s_) for s_ in _ids if pteam(s_)} | {g_['home'] for g_ in gm_by_team.values() if g_.get('home')})
EZ_DATA = '<script>window.EZ=' + json.dumps({'league': LEAGUE, 'season': season, 'week': W, 'owners': {str(k): v for k, v in OWNERS.items()}, 'scoring': _SCORE,
    'players': {s_: {'n': pname(s_), 'pos': ppos(s_), 'team': pteam(s_), 'img': headshot(s_)} for s_ in _ids},
    'teams': {t_: headshot(t_) for t_ in _teams},
    'seasonPrev': {o: {k: season_tot[o][k] - this_wk['tot'][o][k] for k in list(POS_ORDER) + ['total']} for o in OWNERS.values()},
    'seasonPrevTotal': league_season - league_week, 'log': log}, separators=(',', ':')).replace('</', '<\\/') + '</script>'
LPOS_TH = ''.join(f'<th>{p}</th>' for p in LPOS)
html = f"""<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>The End Zone, Week {W}</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@88,400;88,600;88,800;88,900&display=swap">
<style>
:root{{--bg:#0C0C0E;--panel:#17181B;--panel2:#1F2024;--line:#2C2E33;--red:#D50A0A;--red2:#8E0606;--ink:#F5F5F5;--ink2:#A7A9AE;--gold:#F2C14E;--silver:#C9CED6;color-scheme:dark}}
*{{box-sizing:border-box}}
body{{font-stretch:88%;margin:0;padding:0 16px 48px;background:var(--bg);color:var(--ink);font-family:"Archivo","Segoe UI",Helvetica,Arial,sans-serif;
  background-image:radial-gradient(ellipse 900px 380px at 50% -80px,#3a0a0a 0,#0000 70%),linear-gradient(#0C0C0E,#0C0C0E)}}
.wrap{{max-width:640px;margin:0 auto;position:relative}}
header.top{{text-align:center;padding:26px 0 14px;position:relative}}
header.top h1{{font-family:"Archivo",Impact,sans-serif;font-size:54px;font-weight:900;line-height:.95;margin:0;letter-spacing:-.01em;font-stretch:88%;color:#fff;text-shadow:0 0 30px #d50a0a66}}
header.top h1 span{{display:inline-block;background:var(--red);color:#fff;padding:2px 14px 0;border-radius:6px;box-shadow:0 8px 24px #d50a0a55;margin-right:12px}}
header.top .sub{{font-size:11px;letter-spacing:.18em;text-transform:uppercase;color:var(--ink2);margin-top:12px;font-weight:600}}
.bar{{height:6px;background:linear-gradient(90deg,var(--red2),var(--red),var(--red2));border-radius:3px;margin-top:14px;box-shadow:0 0 18px #d50a0a55}}
.status{{text-align:center;font-family:"Archivo",sans-serif;font-size:22px;font-weight:800;letter-spacing:.08em;margin:18px 0 6px;color:#fff}}
.beacon{{display:inline-block;width:10px;height:10px;border-radius:50%;background:var(--red);margin-right:9px;animation:throb 1.4s ease-out infinite;vertical-align:1px}}
@keyframes throb{{0%,100%{{box-shadow:0 0 0 0 #d50a0a88}}50%{{box-shadow:0 0 0 9px #d50a0a00}}}}
h2{{font-family:"Archivo",sans-serif;font-size:19px;letter-spacing:.14em;text-transform:uppercase;margin:28px 0 10px;font-weight:800;color:#fff;display:flex;align-items:center;gap:10px}}h2:before{{content:"";width:6px;height:18px;background:var(--red);border-radius:2px}}h2:after{{content:"";flex:1;height:1px;background:var(--line)}}
h2 small{{font-family:"Archivo",sans-serif;font-size:11px;letter-spacing:.1em;color:var(--ink2);font-weight:600}}
.rz{{margin-top:16px;background:linear-gradient(180deg,#2a0606,#170303);border:2px solid var(--red);border-radius:14px;padding:10px 12px 12px;box-shadow:0 0 0 4px #d50a0a22,0 10px 30px #d50a0a33;animation:siren 1.6s ease-in-out infinite}}
@keyframes siren{{0%,100%{{box-shadow:0 0 0 4px #d50a0a22,0 10px 30px #d50a0a33}}50%{{box-shadow:0 0 0 6px #d50a0a55,0 10px 44px #d50a0a88}}}}
.rzh{{font-family:"Archivo",sans-serif;font-size:24px;font-weight:900;letter-spacing:.18em;color:#fff;display:flex;align-items:center;gap:10px}}.rzh small{{font-size:11px;letter-spacing:.1em;color:#ffb3b3;font-weight:700;margin-left:auto;text-transform:uppercase}}
details.rz>summary{{list-style:none;cursor:pointer}}details.rz>summary::-webkit-details-marker{{display:none}}.rzh:after{{content:"+";flex:none;width:26px;height:26px;border-radius:50%;background:var(--red);color:#fff;font-size:19px;font-weight:900;line-height:26px;text-align:center;margin-left:10px;box-shadow:0 0 0 2px #F2C14E}}details.rz[open] .rzh:after{{content:"\\2013"}}
.rzg{{margin-top:10px;padding-top:10px;border-top:1px solid #d50a0a55}}
.rzt{{font-size:12px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:#ffb3b3;display:flex;align-items:center;gap:10px;cursor:pointer;list-style:none;padding:4px 0}}.rzt::-webkit-details-marker{{display:none}}.rzt img{{width:22px;height:22px}}.rzt .dd{{color:#fff;background:#D50A0A;border-radius:4px;padding:1px 7px;white-space:nowrap}}
.rzt .mt{{flex:1;position:relative;height:8px;border-radius:4px;background:linear-gradient(90deg,#1f6b2e,#1f6b2e 88%,#D50A0A 88%);min-width:60px}}.rzt .mt i{{position:absolute;top:-3px;width:14px;height:14px;border-radius:50%;background:#F2C14E;transform:translateX(-50%);box-shadow:0 0 8px #F2C14E}}
.rzt .yl{{color:#F2C14E;font-size:16px;min-width:24px;text-align:right}}.rzt .mf{{display:flex}}.rzt .mf img{{width:24px;height:24px;border-radius:50%;object-fit:cover;object-position:top;background:#fff;border:2px solid #170303;margin-left:-8px}}.rzt .mf img:first-child{{margin-left:0}}.rzt .mf em{{font-style:normal;font-size:10px;color:var(--ink2);margin-left:4px;align-self:center}}
.rzt .car{{width:8px;height:8px;border-right:2px solid #ffb3b3;border-bottom:2px solid #ffb3b3;transform:rotate(-45deg);transition:transform .2s;flex:none}}.rzg[open] .rzt .car{{transform:rotate(45deg)}}
.drive{{margin-top:8px}}
.sbug{{display:flex;align-items:stretch;gap:0;background:#000;border:1px solid var(--line);border-radius:6px;overflow:hidden;font-family:"Archivo",sans-serif;font-weight:800;font-size:13px;width:max-content;max-width:100%}}
.sbug .tm{{display:flex;align-items:center;gap:6px;padding:5px 10px;color:var(--ink2);border-right:1px solid var(--line)}}.sbug .tm img{{width:18px;height:18px}}.sbug .tm b{{color:#fff;font-size:16px;margin-left:2px}}.sbug .tm.has{{color:#fff;background:#1c0404}}
.sbug .pdot{{width:7px;height:7px;border-radius:50%;background:#F2C14E;box-shadow:0 0 6px #F2C14E}}.sbug .clk{{display:flex;align-items:center;padding:5px 10px;color:#F2C14E;font-size:12px;letter-spacing:.06em}}
.where{{font-size:12px;color:var(--ink2);margin:6px 0 6px;letter-spacing:.02em}}.where b{{color:#fff}}
.turf2{{position:relative;border-radius:8px;overflow:hidden;border:1px solid #ffffff22;box-shadow:inset 0 0 50px #0009,0 6px 20px #000a}}
.turf2 svg{{display:block;width:100%;height:160px}}
.turf2 .pig{{animation:pig 1.1s ease-in-out infinite;transform-box:fill-box;transform-origin:center}}@keyframes pig{{0%,100%{{filter:drop-shadow(0 0 2px #fff8)}}50%{{filter:drop-shadow(0 0 9px #fff)}}}}
.fp{{position:absolute;margin:-29px 0 0 -23px;width:46px;text-align:center;animation:rise .5s both;animation-delay:calc(var(--i) * .08s)}}
.fp img{{width:40px;height:40px;border-radius:50%;object-fit:cover;object-position:top;background:#fff;border:2px solid #fff;box-shadow:0 3px 8px #000c;display:block;margin:0 auto}}
.fp i{{position:absolute;right:-2px;top:26px;width:18px;height:18px;border-radius:50%;background-color:#222;background-size:cover;background-position:center;border:2px solid #000}}
.fp b{{display:block;font-size:9px;font-weight:800;color:#fff;background:#000c;border-radius:3px;padding:1px 3px;margin-top:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;letter-spacing:.02em}}
.fnone{{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);background:#000a;color:var(--ink2);font-size:11px;padding:5px 10px;border-radius:6px;white-space:nowrap}}
.dfs{{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}}.fd{{display:inline-flex;align-items:center;gap:6px;font-size:11px;font-weight:700;color:#fff;background:#0c0c0e;border:1px solid var(--line);border-radius:20px;padding:3px 10px 3px 3px}}.fd i{{width:20px;height:20px;border-radius:50%;background-color:#222;background-size:cover;background-position:center;border:1px solid #fff}}
.rzg.hot .rzt .dd{{animation:hotdd 1s ease-in-out infinite}}@keyframes hotdd{{50%{{background:#ff2a2a;box-shadow:0 0 10px #ff2a2a}}}}
@media(prefers-reduced-motion:reduce){{.turf2 .pig{{animation:none}}.rzg.hot .rzt .dd{{animation:none}}}}
@media(prefers-reduced-motion:reduce){{.rz{{animation:none}}}}
.board{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:16px}}
.tile{{position:relative;background:var(--panel);border:2px solid var(--line);border-radius:12px;padding:10px 8px 8px;text-align:center;overflow:hidden;box-shadow:0 8px 20px #00000088;animation:rise .7s cubic-bezier(.2,.8,.2,1) both;animation-delay:calc(120ms + var(--i) * 70ms);cursor:pointer}}
.tile.on{{border-color:var(--red);box-shadow:0 0 0 2px #d50a0a55,0 8px 20px #00000088}}
@keyframes rise{{from{{opacity:0;transform:translateY(14px)}}to{{opacity:1;transform:none}}}}
.tile .face{{width:58px;height:58px;border-radius:50%;margin:0 auto;background-color:#222;background-size:cover;background-position:center;border:3px solid #fff;box-shadow:0 0 0 2px var(--panel)}}
.tile .tdp{{font-size:10px;font-weight:800;letter-spacing:.12em;text-transform:uppercase;color:var(--gold);margin-top:1px}}.tile.zero .tdp{{visibility:hidden}}.detail .worth{{display:block;color:var(--gold);font-style:normal}}td.tdpc{{color:var(--gold);font-weight:800}}
.tile .n{{font-family:"Archivo",sans-serif;font-size:40px;font-weight:900;line-height:1;margin-top:6px;color:#fff}}
.tile.zero .n{{color:var(--ink2);opacity:.6}}.tile.zero .face{{filter:saturate(.3) brightness(.7)}}
.tile .nm{{font-size:12.5px;font-weight:800;margin-top:2px;color:var(--ink2)}}
.tile .scs{{display:flex;justify-content:center;gap:4px;margin-top:8px;min-height:26px;flex-wrap:wrap}}
.tile .sc{{position:relative;display:inline-block}}.tile .sc img{{width:26px;height:26px;border-radius:50%;object-fit:cover;object-position:top;background:#fff;border:1px solid var(--line)}}
.tile .sc b{{position:absolute;right:-6px;bottom:-4px;background:var(--red);color:#fff;font-size:9px;font-weight:800;border-radius:8px;padding:0 4px;line-height:14px}}
.rib{{position:absolute;top:20px;left:-30px;transform:rotate(-35deg);width:132px;font-size:7px;letter-spacing:.14em;font-weight:800;text-align:center;padding:3px 0;color:#fff}}
.rib.watch{{background:#C9901E;color:#111}}.rib.out{{background:var(--red)}}.rib.top{{background:var(--gold);color:#111}}
.detail{{display:none;margin-top:10px;background:var(--panel);border:2px solid var(--red);border-radius:12px;padding:12px 14px 12px;animation:rise .35s ease both}}.detail.on{{display:block}}
.dh{{display:flex;align-items:center;gap:12px}}.dh .face{{width:44px;height:44px;border-radius:50%;background-color:#222;background-size:cover;background-position:center;border:2px solid #fff;flex:none}}
.dh b{{font-family:"Archivo",sans-serif;font-size:24px;font-weight:800;display:block;line-height:1}}.dh i{{font-style:normal;font-size:11px;color:var(--ink2);display:block;margin-top:3px}}
.dh .dx{{margin-left:auto;font-size:22px;color:var(--ink2);cursor:pointer;padding:0 6px}}
.drs{{margin-top:10px;border-top:1px solid var(--line)}}.dr{{display:flex;align-items:center;gap:10px;padding:8px 0;border-bottom:1px solid var(--line);font-size:13px}}.dr:last-child{{border:0}}
.dr img{{width:32px;height:32px;border-radius:50%;object-fit:cover;object-position:top;background:#fff;flex:none}}.dr .dp{{flex:1;min-width:0}}.dr .dp b{{font-weight:800}}.dr .dp i:not(.pos){{display:block;font-style:normal;font-size:11px;color:var(--ink2);margin-top:2px}}
.dr .dg{{font-size:9.5px;letter-spacing:.1em;font-weight:800;color:var(--ink2)}}.dr .dn{{font-family:"Archivo",sans-serif;font-size:26px;font-weight:800;color:#fff;flex:0 0 34px;text-align:right}}
.dr.none{{color:var(--ink2);justify-content:center;font-size:12.5px}}
.dst{{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:10px}}.dst span{{background:var(--panel2);border:1px solid var(--line);border-radius:8px;padding:8px 6px;text-align:center}}
.dst b{{display:block;font-family:"Archivo",sans-serif;font-size:24px;font-weight:800;color:#fff;line-height:1}}.dst i{{display:block;font-style:normal;font-size:8.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--ink2);margin-top:4px;font-weight:800}}
.dby{{font-size:11.5px;color:var(--ink2);margin-top:10px}}
.ticker{{background:var(--panel);border:2px solid var(--line);border-radius:12px;overflow:hidden}}
.witch{{display:flex;align-items:center;justify-content:center;gap:10px;background:var(--panel);color:#fff;border:1px solid #F2C14E88;border-radius:10px;padding:10px 14px;margin:8px 0;font-family:"Archivo",sans-serif;font-weight:800;font-size:17px;letter-spacing:.06em;text-transform:uppercase;box-shadow:0 0 0 1px #ffffff11 inset,0 6px 18px #00000055}}
.witch svg{{width:22px;height:22px;fill:#F2C14E;filter:drop-shadow(0 0 6px #F2C14E)}}.witch small{{display:block;font-size:11px;letter-spacing:.12em;color:var(--ink2);margin-top:2px;font-weight:700}}
.tw{{font-family:"Archivo",sans-serif;font-size:11px;font-weight:900;letter-spacing:.24em;color:var(--ink2);background:var(--panel2);padding:6px 12px;border-bottom:1px solid var(--line)}}
.tk{{display:grid;grid-template-columns:52px 48px 1fr auto;align-items:center;gap:12px;padding:10px 12px;border-bottom:1px solid var(--line);background:linear-gradient(90deg,#1c0404 0,var(--panel) 52px)}}.tk:last-child{{border:0}}
.tk .td{{display:flex;flex-direction:column;align-items:center;justify-content:center;width:52px;height:52px;border-radius:8px;background:var(--red);color:#fff;box-shadow:0 0 14px #d50a0a66}}.tk .td b{{font-family:"Archivo",sans-serif;font-size:18px;font-weight:900;line-height:1;letter-spacing:.04em}}.tk .td em{{font-style:normal;font-size:15px;line-height:1.2}}
.tk .ph{{width:48px;height:48px;border-radius:50%;object-fit:cover;object-position:top;background:#fff;border:2px solid var(--line)}}
.tk .tp{{min-width:0}}.tk .nm{{font-family:"Archivo",sans-serif;font-size:17px;font-weight:900;color:#fff;line-height:1.1;display:flex;align-items:center;gap:6px;flex-wrap:wrap}}
.tk .meta{{display:flex;align-items:center;gap:5px;font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--ink2);font-weight:700;margin-top:3px}}.tk .meta img{{width:16px;height:16px}}
.tk .tags{{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}}.tk .tags i{{font-style:normal;font-size:10px;font-weight:700;letter-spacing:.02em;color:var(--ink);background:var(--panel2);border:1px solid var(--line);border-radius:999px;padding:2px 8px 2px 5px;white-space:nowrap}}.tk .tags i em{{font-style:normal;font-size:12px;margin-right:4px}}
.tk .bug{{display:grid;grid-template-columns:30px auto;grid-template-rows:auto auto;column-gap:8px;align-items:center;background:#000;border:1px solid var(--line);border-left:4px solid var(--red);border-radius:6px;padding:4px 10px 4px 6px;min-width:96px}}
.tk .bug .to{{grid-row:1/3;width:30px;height:30px;border-radius:50%;background-color:#222;background-size:cover;background-position:center;border:1px solid #fff}}.tk .bug .on{{font-family:"Archivo",sans-serif;font-size:10px;font-weight:900;letter-spacing:.12em;color:var(--ink2);line-height:1}}.tk .bug b{{font-family:"Archivo",sans-serif;font-size:24px;font-weight:900;color:#fff;line-height:1}}
.crawl{{display:flex;align-items:stretch;margin:10px 0 0;border:2px solid var(--line);border-radius:8px;overflow:hidden;background:#000}}.crawl .cl-lab{{background:var(--red);color:#fff;font-family:"Archivo",sans-serif;font-weight:900;font-size:14px;letter-spacing:.14em;padding:8px 12px;display:flex;align-items:center;flex:none}}
.crawl .cl-track{{flex:1;overflow:hidden;position:relative}}.crawl .cl-run{{display:inline-flex;gap:28px;padding:5px 0;white-space:nowrap;animation:crawl 60s linear infinite;will-change:transform}}.crawl .cl-run span{{font-size:13px;color:var(--ink2);display:inline-flex;align-items:center;gap:6px}}.crawl .cl-run b{{color:#fff;font-family:"Archivo",sans-serif;font-weight:900}}.crawl .cl-run img{{width:24px;height:24px;border-radius:50%;object-fit:cover;object-position:top;background:#fff;border:1px solid var(--line)}}.crawl .cl-run em{{font-style:normal}}
@keyframes crawl{{from{{transform:translateX(0)}}to{{transform:translateX(-50%)}}}}.crawl:hover .cl-run{{animation-play-state:paused}}
.tnotes{{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px}}.tnotes span{{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:6px 10px;font-size:11.5px;color:var(--ink2)}}.tnotes i{{font-style:normal;font-size:8.5px;letter-spacing:.16em;text-transform:uppercase;font-weight:800;display:block}}.tnotes b{{color:#fff;margin-right:6px}}
.pos{{font-style:normal;font-size:9px;font-weight:800;letter-spacing:.08em;background:var(--panel2);border:1px solid var(--line);padding:1px 5px;border-radius:3px;margin-left:5px;vertical-align:1px}}
.tros{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}}
.tro{{position:relative;background:linear-gradient(180deg,var(--panel2),var(--panel));border:2px solid var(--line);border-radius:14px;padding:16px 12px 16px;text-align:center;overflow:hidden;box-shadow:0 10px 26px #00000088}}
.tro .ti{{width:46px;height:46px;margin:0 auto 6px}}.tro .ti svg{{width:100%;height:100%}}
.tro i{{display:block;font-style:normal;font-size:10px;letter-spacing:.2em;text-transform:uppercase;font-weight:800;color:var(--c)}}
.tro u{{display:inline-block;text-decoration:none;background:var(--red);color:#fff;font-size:9px;letter-spacing:.16em;font-weight:800;padding:3px 8px;border-radius:4px;margin-top:6px}}
.tro img{{width:66px;height:66px;border-radius:50%;object-fit:cover;object-position:top;background:#fff;border:3px solid var(--c);margin:10px auto 4px;display:block}}
.tro .stack{{display:flex;justify-content:center;margin:10px auto 4px;padding-left:18px}}.tro .stack img{{margin:0 0 0 -18px;position:relative;box-shadow:0 0 0 2px var(--panel)}}
.tro .stack em{{font-style:normal;align-self:center;margin-left:4px;font-family:"Archivo",sans-serif;font-size:20px;font-weight:800;color:var(--c)}}
.tro b{{display:block;font-family:"Archivo",sans-serif;font-size:26px;font-weight:800;line-height:1.05;color:#fff;margin-top:8px}}.tro span{{display:block;font-size:11.5px;color:var(--ink2);margin-top:4px;line-height:1.4}}
.tro .tn{{position:absolute;top:10px;right:12px;font-family:"Archivo",sans-serif;font-size:30px;font-weight:800;color:var(--c);line-height:1}}
.tro .stamp{{position:absolute;left:50%;top:52%;transform:translate(-50%,-50%) rotate(-14deg);font-family:"Archivo",sans-serif;font-size:34px;font-weight:800;letter-spacing:.18em;color:var(--red);border:4px double var(--red);border-radius:6px;padding:2px 12px;background:#17181bcc;opacity:.95;animation:slam .5s cubic-bezier(.2,.9,.3,1.4) both;animation-delay:.6s}}
@keyframes slam{{from{{transform:translate(-50%,-50%) rotate(-14deg) scale(2.2);opacity:0}}to{{transform:translate(-50%,-50%) rotate(-14deg) scale(1);opacity:.95}}}}
.tro.stamped img,.tro.stamped b,.tro.stamped span{{opacity:.5}}
table.ledger{{width:100%;border-collapse:collapse;background:var(--panel);border:2px solid var(--line);border-radius:12px;overflow:hidden;font-size:12.5px}}
table.ledger th{{font-size:9px;letter-spacing:.14em;text-transform:uppercase;color:var(--ink2);font-weight:800;padding:8px 6px;text-align:center;border-bottom:2px solid var(--line)}}
table.ledger td{{padding:7px 6px;text-align:center;border-bottom:1px solid var(--line);font-variant-numeric:tabular-nums}}table.ledger tr:last-child td{{border:0}}
table.ledger td.own{{text-align:left;font-weight:800;white-space:nowrap}}table.ledger td.rk{{color:var(--ink2);font-size:11px}}
table.ledger td.big{{font-family:"Archivo",sans-serif;font-size:22px;font-weight:800;color:#fff}}table.ledger td.life{{font-weight:800;color:var(--ink2)}}
table.case td b{{display:block;font-family:"Archivo",sans-serif;font-size:20px;font-weight:800;color:#fff;line-height:1}}table.case td i{{display:block;font-style:normal;font-size:10px;color:var(--ink2);margin-top:2px}}
.mini{{display:inline-block;width:22px;height:22px;border-radius:50%;background-color:#222;background-size:cover;background-position:center;vertical-align:middle;margin-right:7px;border:1px solid #fff}}
.nextw{{text-align:center;margin:18px 0 6px}}.nextw .nl{{font-size:10px;letter-spacing:.2em;text-transform:uppercase;font-weight:800;color:var(--ink2)}}.nextw .nb{{font-family:"Archivo",sans-serif;font-size:22px;font-weight:800;letter-spacing:.08em;margin-top:2px;color:#fff}}
.count{{display:flex;justify-content:center;gap:10px;margin-top:12px}}.count span{{display:flex;flex-direction:column;align-items:center;min-width:68px;background:var(--panel);border:2px solid var(--line);border-radius:12px;padding:10px 8px 8px}}
.count b{{font-family:"Archivo",sans-serif;font-size:34px;font-weight:800;line-height:1;color:var(--red)}}.count i{{font-style:normal;font-size:9px;letter-spacing:.16em;text-transform:uppercase;font-weight:800;color:var(--ink2);margin-top:4px}}
.off{{text-align:center;padding:36px 10px 6px}}.off .big{{font-family:"Archivo",sans-serif;font-size:40px;font-weight:800;line-height:1}}
.foot{{text-align:center;font-size:11.5px;color:var(--ink2);margin-top:34px;line-height:1.8}}
{OWNER_CSS}
@media(max-width:520px){{h2{{flex-wrap:wrap;row-gap:2px;font-size:17px}}h2 small{{flex-basis:100%;font-size:10px}}.nextw .nb{{font-size:18px}}header.top h1{{font-size:38px}}.board{{grid-template-columns:repeat(3,1fr);gap:7px}}.tile .face{{width:46px;height:46px}}.tile .n{{font-size:34px}}.tile .nm{{font-size:11px}}
.tros{{grid-template-columns:repeat(2,1fr);gap:8px}}.tro{{padding:12px 8px 12px}}.tro img{{width:54px;height:54px}}.tro b{{font-size:20px}}.tro .stamp{{font-size:24px}}
.tk{{grid-template-columns:40px 40px 1fr;gap:8px;padding:8px}}.tk .td{{width:40px;height:40px}}.tk .td b{{font-size:14px}}.tk .td em{{font-size:12px}}.tk .ph{{width:40px;height:40px}}.tk .nm{{font-size:15px}}.tk .bug{{grid-column:1/-1;justify-self:start;min-width:0}}table.ledger{{font-size:11px}}table.ledger td,table.ledger th{{padding:6px 3px}}table.case td i{{display:none}}.count span{{min-width:0;flex:1}}.count b{{font-size:26px}}.dst{{grid-template-columns:repeat(2,1fr)}}.dr .dg{{display:none}}}}
.tile.onfield{{border-color:var(--red);opacity:1;animation:aura 2.4s ease-in-out infinite!important}}
@keyframes aura{{0%,100%{{box-shadow:0 0 0 1px #d50a0a,0 0 14px #d50a0a77,0 8px 20px #00000088}}50%{{box-shadow:0 0 0 2px #ff2a2a,0 0 30px #d50a0acc,0 8px 20px #00000088}}}}
.tile.idle{{opacity:.35;filter:grayscale(.8);transition:opacity .3s}}.tile.idle:hover{{opacity:.8}}
@media(prefers-reduced-motion:reduce){{.tile.onfield{{animation:none!important;box-shadow:0 0 0 2px #d50a0a,0 0 22px #d50a0aaa}}}}.beacon{{animation:none}}.tro .stamp{{animation:none}}}}
.tile.onfield.zero .face{{filter:none}}.tile.onfield.zero .n{{opacity:.9}}
.lcs{{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;margin-top:10px}}
.lc{{display:grid;grid-template-columns:34px 1fr auto;grid-template-rows:auto auto;column-gap:10px;align-items:center;background:var(--panel);border:2px solid var(--red);border-radius:10px;padding:8px 12px 8px 8px;cursor:pointer;animation:aura 2.4s ease-in-out infinite}}
.lc .lf{{grid-row:1/3;width:34px;height:34px;border-radius:50%;background-size:cover;background-position:center;border:2px solid #fff}}
.lc .ln{{font-family:"Archivo",sans-serif;font-weight:800;font-size:14px;color:#fff;line-height:1.1}}.lc i{{grid-column:2;font-style:normal;font-size:10px;letter-spacing:.08em;text-transform:uppercase;color:var(--ink2)}}
.lc b{{grid-row:1/3;grid-column:3;font-family:"Archivo",sans-serif;font-weight:900;font-size:30px;color:#fff;line-height:1}}
.lrest{{display:flex;align-items:center;flex-wrap:wrap;gap:6px;margin-top:10px;font-size:10px;letter-spacing:.12em;text-transform:uppercase;color:var(--ink2)}}.lrest span{{margin-right:4px}}
.lrest .lo{{width:24px;height:24px;border-radius:50%;background-size:cover;background-position:center;opacity:.4;filter:grayscale(1);border:1px solid var(--line)}}
.bfold{{margin-top:6px}}.bfold summary{{list-style:none;cursor:pointer}}.bfold summary::-webkit-details-marker{{display:none}}.bfold summary h2{{position:relative;padding-right:30px}}.bfold summary h2:after{{content:"+";position:absolute;right:0;top:50%;transform:translateY(-50%);width:30px;height:30px;border-radius:50%;background:var(--red);color:#fff;font-size:22px;font-weight:900;line-height:30px;text-align:center;box-shadow:0 0 0 2px #F2C14E,0 0 12px #d50a0a99}}.bfold summary h2{{padding-right:40px}}.bfold summary:hover h2:after{{background:#ff2a2a}}.bfold[open] summary h2:after{{content:"\\2013"}}
@media(prefers-reduced-motion:reduce){{.lc{{animation:none;box-shadow:0 0 0 2px #d50a0a,0 0 18px #d50a0a99}}}}
@media(prefers-reduced-motion:reduce){{.crawl .cl-run{{animation:none}}.tile{{animation:none}}
</style>
{STORM_CSS}<div class="wrap">
<header class="top"><h1><span>THE</span>END ZONE</h1>
<div class="sub">Blood, Sweat &amp; Mini Beers &middot; Week {W} &middot; {now.strftime("%A %-I:%M %p")} &middot; every touchdown by a league starter</div><div class="bar"></div></header>
<div id="ez-status">{status if LIVE else f'<div class="off"><div class="big">{title_line}</div></div>' + next_block('Next kickoff')}</div>
<div id="ez-crawl">{crawl_html}</div>
{witch_banner()}<div id="ez-rz">{rz_html}</div>
<div id="ez-live">{live_html}</div>
<div id="ez-board">{fold('board', f'The board <small>{league_week} this week &middot; {league_season} this season</small>', f'<div class="board">{board_html}</div>')}</div>
<div class="details" id="ez-details">{details_html}</div>{DETAIL_JS}<script>document.addEventListener("click",function(e){{var c=e.target.closest(".lc[data-o]");if(!c)return;setTimeout(function(){{var d=document.getElementById("d-"+c.dataset.o);if(d)d.scrollIntoView({{behavior:"smooth",block:"nearest"}})}},60)}});</script>
<div id="ez-ticker">{fold('ticker', 'Scoring plays <small>latest first</small>', '<div class="ticker">' + ticker_html + '</div>') if ticker_html else ''}</div>
{'' if LIVE else fold('trophy', f'The trophy room <small>this week{sofar} &middot; six, every week, nothing carried over</small>', f'<div class="tros">{hw}</div>')
 + fold('case', f'The case <small>{season} count, lifetime underneath &middot; sorted by hardware</small>', f'<div style="overflow-x:auto"><table class="ledger case"><tr><th style="text-align:left">Owner</th>{CASE_HEAD}</tr>{case_rows}</table></div>'
 '<div class="dby" style="margin-top:8px">Top Gun is the most touchdowns by one starter that week; a non-quarterback wins any tie. Haul is the most by an owner, Low Man the fewest, Shutout none at all. Cooler is the most left on a bench. Kicked to Death is the matchup winner with the worst touchdown margin against the loser. The Vulture is the running back who scored on the fewest touches.</div>')}
{fold('ledger', 'The ledger <small>touchdowns this season, the points they were worth, by position, then lifetime</small>', f'<div style="overflow-x:auto"><table class="ledger"><tr><th></th><th style="text-align:left">Owner</th><th>{season}</th><th>Pts</th>{LPOS_TH}<th>Life</th></tr>{ledger_html}</table></div>')}
<div class="foot">Rushing, receiving, return and defensive touchdowns count for the starter who scored them. Passing touchdowns count for the quarterback.<br>Lifetime is {first_season} to now, regular season. The marks live in the Record Book. Straight from Sleeper, updates every 2 minutes during games.</div>
<p class="back"><a href="index.html">&larr; Back to the front page</a></p>
</div>{COUNT_JS}{FOLD_JS}{EZ_DATA}<script>{open(os.path.join(HERE, 'endzone_live.js')).read()}</script>"""

out = os.path.join(ROOT, 'issues', f'endzone-week{W}.html')
if '--out' in sys.argv: out = sys.argv[sys.argv.index('--out') + 1]
if '--week' not in sys.argv and not SIM:
    json.dump({'week': W, 'live': LIVE, 'in_play': IN_PLAY, 'week_tds': league_week, 'season_tds': league_season, 'leader': board[0] if board else None,
               'leader_tds': owners[board[0]]['tds'] if board else 0, 'season_leader': lead[0] if lead else None, 'season_leader_tds': season_tot[lead[0]]['total'] if lead else 0,
               'shutouts': shut_out, 'redzone': [(r[0], r[1], [o for o, _ in r[3]]) for r in RZ], 'built': now.strftime('%A %-I:%M %p')}, open(os.path.join(ROOT, 'data', 'endzone_status.json'), 'w'))
fp = hashlib.md5(html.replace(now.strftime("%A %-I:%M %p"), '').encode()).hexdigest()
if '--check' in sys.argv:
    changed = fp != st_.get('fingerprint'); st_['fingerprint'] = fp
else: changed = True
json.dump(st_, open(STATE, 'w'))
open(out, 'w').write(html)
print(f'THE END ZONE, Week {W}, {now.strftime("%A %-I:%M %p")}. {"LIVE" if LIVE else "off"}. {league_week} TDs this week, {len(log)} on the ticker.' + (f' RED ZONE: {[(r[0], r[1]) for r in RZ]}' if RZ else ''))
for o in board: print(f'  {o:8} {owners[o]["tds"]:2}  ' + ', '.join(f'{pname(p)}{" x" + str(k) if k > 1 else ""}' for p, k in owners[o]['scorers']))
print(f'\nwrote {out}'); print('CHANGED' if changed else 'UNCHANGED')
