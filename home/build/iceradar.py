#!/usr/bin/env python3
"""Ice Radar: who is at or below zero right now. Run it whenever you want during games.

    python3 build/iceradar.py            # this week, printed
    python3 build/iceradar.py --html     # also writes issues/iceradar-week{N}.html
    python3 build/iceradar.py --html --check   # scheduled runs: prints UNCHANGED when the page matches the last published build

The ladder for a starter at zero or below (the weather service's, top to bottom):
  ICE CONFIRMED   his game is over, or his team is on a bye. Locked in.
  ICE WARNING     fourth quarter or overtime.
  ICE WATCH       third quarter.
  ICE ADVISORY    second quarter, halftime included.
  ICE OUTLOOK     second half of the first quarter.
Not listed: game not started, or the first half of the first quarter.
Averted: reached a warning, then climbed above zero. Stays listed all week.
"""
import re, json, os, sys, datetime, urllib.request
import html as _he
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
LEAGUE = '1388943652427943936'
OWNERS = {1: 'Ian', 2: 'Tanner', 3: 'Brad', 4: 'Will', 5: 'Craig', 6: 'Ty', 7: 'Hayden', 8: 'PJ', 9: 'Ethan', 10: 'Sko', 11: 'John T', 12: 'Pelan'}
def get(u):
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30))

PLAYERS_FILE = os.path.join(ROOT, 'data', 'raw', 'players.json')
import time as _t
_wd = _t.localtime().tm_wday   # 0 Monday ... 3 Thursday ... 6 Sunday
# inactives are announced 90 minutes before each kickoff, so on game days the injury list is refreshed every two hours; once a day otherwise
if _t.time() - os.path.getmtime(PLAYERS_FILE) > (7200 if _wd in (0, 3, 6) else 86400):
    try:
        data = get('https://api.sleeper.app/v1/players/nfl'); json.dump(data, open(PLAYERS_FILE, 'w'))
    except Exception: pass
P = json.load(open(PLAYERS_FILE))
OUT = {'Out': 'OUT', 'IR': 'IR', 'Sus': 'SUS', 'PUP': 'PUP', 'NA': 'OUT'}
def pout(i, start=None):
    """Pregame flag only. If the status was stamped after kickoff, the man got hurt in the game and this is not it."""
    if start and (P.get(i, {}).get('news_updated') or 0) >= start: return ''
    return OUT.get(P.get(i, {}).get('injury_status') or '')
def pname(i): return P.get(i, {}).get('full_name') or (P.get(i, {}).get('team', '') + ' DEF')
def ppos(i): return P.get(i, {}).get('position', '?')
def pteam(i): return i if ppos(i) == 'DEF' else P.get(i, {}).get('team')

state = get('https://api.sleeper.app/v1/state/nfl'); W = state['week']; season = state['season']
games = get(f'https://api.sleeper.app/scores/nfl/regular/{season}/{W}')
# --sim 1 | --sim 2: a rehearsal on last week's games, frozen at two moments of a Sunday. Writes only to temp files.
SIM = '--sim' in sys.argv
if SIM:
    _a = sys.argv[sys.argv.index('--sim') + 1:]; STAGE = int(_a[0]) if _a and _a[0].isdigit() else 1
    W = W - 1 if W > 1 else W
    games = get(f'https://api.sleeper.app/scores/nfl/regular/{season}/{W}')
    for _gm in games:
        _md = _gm.setdefault('metadata', {}); _dt = datetime.datetime.fromtimestamp(int(_gm.get('start_time') or 0) / 1000)
        _w = 'early' if _dt.weekday() in (3,) or (_dt.weekday() == 6 and _dt.hour < 11) else 'noon' if _dt.weekday() == 6 and _dt.hour < 14 else 'late' if _dt.weekday() == 6 and _dt.hour < 18 else 'night'
        _plan = {1: {'early': 'F', 'noon': ('4', '6:12'), 'late': ('3', '9:30'), 'night': None}, 2: {'early': 'F', 'noon': 'F', 'late': 'F', 'night': ('1', '11:40')}}[STAGE][_w]
        if _plan == 'F': _gm['status'] = 'complete'; _md['is_over'] = True; _md['quarter'] = 'F'
        elif _plan is None: _gm['status'] = 'pre_game'; _md['is_over'] = False; _md['quarter'] = ''; _gm['start_time'] = int((_t.time() + 4 * 3600) * 1000)
        else: _gm['status'] = 'in_game'; _md['is_over'] = False; _md['quarter'], _md['time_remaining'] = _plan
gm_by_team = {}
for gm in games:
    md = gm.get('metadata') or {}
    raw = str(md.get('quarter') or '').upper()
    # Sleeper sends '1'..'4', 'HALF', 'OT', 'F' (final) or '' (not started)
    q = int(raw) if raw.isdigit() else 2.5 if raw == 'HALF' else 5 if raw.startswith('OT') else 0
    info = {'status': gm['status'], 'over': bool(md.get('is_over')) or gm['status'] == 'complete' or raw == 'F',
            'live': gm['status'] == 'in_game', 'quarter': q, 'clock': md.get('time_remaining') or '', 'raw': raw,
            'home': md.get('home_team'), 'away': md.get('away_team'), 'hs': md.get('home_score'), 'as': md.get('away_score'),
            'poss': md.get('possession') or '', 'dd': md.get('down_and_distance') or '', 'start': int(gm.get('start_time') or 0)}
    for team in (md.get('home_team'), md.get('away_team')):
        if team: gm_by_team[team] = info
# kickoff windows, by local time: Thursday night, Sunday early, Sunday late, Sunday night, Monday night
def window_of(gm):
    st_ = gm.get('start_time')
    try: dt = datetime.datetime.fromtimestamp(int(st_) / 1000)
    except Exception: return None
    wd, h = dt.weekday(), dt.hour
    if wd == 3: return 'on Thursday night'
    if wd == 0: return 'on Monday night'
    if wd == 6: return 'in the Europe game' if h < 11 else 'in the noon games' if h < 14 else "in the 3 o'clock games" if h < 18 else 'on Sunday night'
    return f'on {dt.strftime("%A")}'
WINDOWS = {}   # label -> {'teams': set, 'over': bool}
for gm in games:
    lab = window_of(gm)
    if not lab: continue
    md = gm.get('metadata') or {}
    w_ = WINDOWS.setdefault(lab, {'teams': set(), 'over': True, 'started': False, 'n': 0, 'q4': 0})
    w_['teams'].update(t for t in (md.get('home_team'), md.get('away_team')) if t)
    hg = gm_by_team.get(md.get('home_team'), {})
    w_['n'] += 1; w_['q4'] += int(bool(hg.get('live')) and not hg.get('over') and hg.get('quarter', 0) >= 4)
    w_['over'] = w_['over'] and hg.get('over', False)
    w_['started'] = w_['started'] or bool(hg.get('live') or hg.get('over'))
# Scott Hanson's witching hour: about half of a window's games into the fourth quarter at once
WITCHING = [lab for lab, w_ in WINDOWS.items() if w_['n'] and not w_['over'] and w_['q4'] * 2 >= w_['n']]
SHORT = {'in the Europe game': 'EUROPE', 'on Thursday night': 'THU NIGHT', 'in the noon games': 'SUN NOON', "in the 3 o'clock games": 'SUN 3PM', 'on Sunday night': 'SUN NIGHT', 'on Monday night': 'MON NIGHT'}
team_window = {t: SHORT.get(lab, re.sub(r'^(in the |on )', '', lab).upper()) for lab, w_ in WINDOWS.items() for t in w_['teams']}
m = get(f'https://api.sleeper.app/v1/league/{LEAGUE}/matchups/{W}')
# The playoffs (Weeks 15 to 17): only the owners with a game on the way to the title are on the radar, and only they can be Iced. The cloud's
# scoreboard/radar.py reads them off the bracket. After the title game nobody is.
ALL_TEAMS = m                # all twelve, for who is a free agent: a man on the bench of an owner who is out cannot be picked up
RACE = json.loads(os.environ.get('MBM_TITLE_RACE') or '{}')
if RACE:
    OWNERS = {k: v for k, v in OWNERS.items() if k in (RACE.get(str(W)) or [])}
    m = [t for t in m if t['roster_id'] in OWNERS]
STATS = get(f'https://api.sleeper.app/v1/stats/nfl/regular/{season}/{W}')

now = datetime.datetime.now()
done = sum(1 for g in games if g['status'] == 'complete'); ingame = sum(1 for g in games if g['status'] == 'in_game')
week_over = bool(gm_by_team) and all(g['over'] for g in gm_by_team.values())
# The radar is live from Sunday noon Central (1:00 Eastern) until the week's last game is final. Off otherwise.
IN_PLAY = any(g['live'] for g in gm_by_team.values())
week_started = any(g['live'] or g['over'] for g in gm_by_team.values())
# Live while a game is in play (Thursday night included), and through the Sunday-to-Monday stretch once the week has started. Off otherwise.
LIVE = not week_over and (IN_PLAY or (week_started and ((now.weekday() == 6 and now.hour >= 12) or now.weekday() in (0, 1))))

def _secs(clock):
    try: m, sec = clock.split(':'); return int(m) * 60 + int(sec)
    except Exception: return 900
confirmed, injury, warning, watch, adv, outlook, waiting, safe, inplay = [], [], [], [], [], [], [], [], []
SC = get(f'https://api.sleeper.app/v1/league/{LEAGUE}').get('scoring_settings', {})
def _bracket(pa):
    for lo, hi, k in ((0, 0, 'pts_allow_0'), (1, 6, 'pts_allow_1_6'), (7, 13, 'pts_allow_7_13'), (14, 20, 'pts_allow_14_20'), (21, 27, 'pts_allow_21_27'), (28, 34, 'pts_allow_28_34')):
        if lo <= pa <= hi: return SC.get(k, 0)
    return SC.get('pts_allow_35p', 0)
def one_play(r):
    if r['pos'] == 'K': return -min(SC.get('fgmiss', 0), SC.get('xpmiss', 0))
    if r['pos'] == 'DEF':
        pa = (STATS.get(r['id']) or {}).get('pts_allow', 0) or 0
        return _bracket(pa) - _bracket(pa + 7)   # what the next touchdown costs
    return -SC.get('fum_lost', 0)
# ---- hurt in the game: Sleeper tags injuries during games, and answers for one player at a time (about 1 KB) ----
# Only starters still at zero in a live game are asked about, so this is a handful of small requests per run.
HURT = {}
def _live_injury(pid):
    try: d = get(f'https://api.sleeper.app/players/nfl/{pid}')
    except Exception: return pid, None
    return pid, d
_HURTF = os.path.join(ROOT, 'data', 'radar_hurt.json')
try: _hs = json.load(open(_HURTF)); assert _hs.get('week') == W
except Exception: _hs = {'week': W, 'stats': {}, 'back': {}, 'hurt': {}}
_hs.setdefault('hurt', {})
def late_hurt(i, g):
    """Out or IR stamped after kickoff with nothing seen live: he got hurt in the game. Body part from the player record."""
    d = P.get(i, {})
    if d.get('injury_status') in ('Out', 'IR', 'Doubtful') and (d.get('news_updated') or 0) >= (g.get('start') or 0):
        return {'status': d['injury_status'], 'part': (d.get('injury_body_part') or '').lower(), 'headline': ''}
    return None
_ask = []
for t in m:
    for s in t['starters']:
        if not s or s == '0' or not str(s).isdigit(): continue
        g = gm_by_team.get(pteam(s))
        if g and g['live'] and not g['over'] and (t['players_points'].get(s, 0) or 0) <= 0 and (g['quarter'] > 1 or _secs(g['clock']) <= 450): _ask.append(s)
if _ask:
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(8) as ex:
        for pid, d in ex.map(_live_injury, sorted(set(_ask))):
            if not d: continue
            st_ = d.get('injury_status'); g = gm_by_team.get(pteam(pid)) or {}
            P.setdefault(pid, {})['injury_status'] = st_          # so a mid-game Out counts the same as a pregame one
            if st_ in ('Questionable', 'Doubtful', 'Out', 'IR') and (d.get('news_updated') or 0) >= (g.get('start') or 0):
                HURT[pid] = {'status': st_, 'part': (d.get('injury_body_part') or '').lower()}
    # the headlines usually beat the status field: read the news for anyone hurt, and take the newest word since kickoff
    _OUT = re.compile(r"ruled out|will not return|won't return|not return|out for the (rest|remainder)|done for the (day|game|night)|carted off", re.I)
    _BACK = re.compile(r"(?<!to )return(s|ed|ing)?\b[^.]{0,40}\b(game|action|field|contest|play|huddle|lineup)|back (in|into|on) the (game|field)|has returned|re-?enter|cleared to return|back in action", re.I)
    _BACK_TITLE = re.compile(r"-\s*returns?\b", re.I)   # 'Drake London - Returns Sunday' (Week 8: the body said 'returned to Sunday's contest', which the old pattern missed)
    # a man who puts a stat on the sheet after he was flagged is playing, whatever the status field says: London had a target while listed hurt.
    # First sighting snapshots his counting stats; any rise after that clears him, and he stays clear unless newer news rules him out.
    _COUNT = ('off_snp', 'def_snp', 'rec_tgt', 'rec', 'rush_att', 'pass_att', 'fga', 'xpa', 'pr', 'kr')
    def _plays(pid): return sum((STATS.get(pid) or {}).get(k, 0) or 0 for k in _COUNT)
    import time as _tt
    for pid in list(HURT):
        start = (gm_by_team.get(pteam(pid)) or {}).get('start') or 0
        try: news = get(f'https://api.sleeper.app/players/nfl/{pid}/news')
        except Exception: news = []
        fresh = sorted((x for x in news if (x.get('published') or 0) >= start), key=lambda x: -(x.get('published') or 0))
        top = fresh[0] if fresh else None; md = (top or {}).get('metadata') or {}; title = (md.get('title') or '').strip()
        text = title + ' ' + (md.get('description') or ''); pub = (top or {}).get('published') or 0
        if top: HURT[pid]['headline'] = title
        if top and _OUT.search(text): HURT[pid]['status'] = 'Out'; P.setdefault(pid, {})['injury_status'] = 'Out'; continue
        if top and re.search(r'doubtful', text, re.I) and HURT[pid]['status'] == 'Questionable': HURT[pid]['status'] = 'Doubtful'
        if top and (_BACK.search(text) or _BACK_TITLE.search(title)): del HURT[pid]; _hs['back'][pid] = pub; continue
        back = _hs['back'].get(pid, 0)
        if back >= start and pub <= back: del HURT[pid]; continue          # already proven back, and nothing newer says otherwise
        before = _hs['stats'].get(pid); plays_now = _plays(pid)
        if before is None: _hs['stats'][pid] = plays_now
        elif plays_now > before: del HURT[pid]; _hs['back'][pid] = int(_tt.time() * 1000)   # a new snap, target or carry since he was flagged
    for pid in HURT: _hs['hurt'][pid] = HURT[pid]
    for pid in list(_hs['hurt']):
        if _hs['back'].get(pid, 0) and pid not in HURT: _hs['hurt'].pop(pid, None)
    try: json.dump(_hs, open(_HURTF, 'w'))
    except Exception: pass
# lineup slots, so an empty one knows what could still fill it
try: _LEAGUE_POS = json.load(open(os.path.join(ROOT, 'data', 'raw', 'league.json')))['roster_positions']; SLOTS = [p_ for p_ in _LEAGUE_POS if p_ != 'BN']
except Exception: SLOTS = ['QB', 'RB', 'RB', 'WR', 'WR', 'TE', 'FLEX', 'FLEX', 'K', 'DEF']
FLEX_OK = {'FLEX': ('RB', 'WR', 'TE')}
def can_still_fill(t, idx):
    """Bench players who could still be moved into this slot: eligible at the position, not on a bye,
    not out, and their game has not kicked off. If any exist, the empty slot is the owner's to fix, not an Ice yet."""
    slot = SLOTS[idx] if idx < len(SLOTS) else 'FLEX'; ok = FLEX_OK.get(slot, (slot,))
    out = []
    for p_ in (t.get('players') or []):
        if p_ in t['starters'] or ppos(p_) not in ok: continue
        g_ = gm_by_team.get(pteam(p_))
        if not g_ or g_['over'] or g_['live'] or g_['start'] <= _t.time() * 1000: continue
        if pout(p_) or (HURT.get(p_) or {}).get('status') in ('Out', 'IR'): continue
        out.append(p_)
    return out
ROSTER_MAX = len(_LEAGUE_POS) if '_LEAGUE_POS' in dir() else 15
_ROSTERED = {p_ for t_ in ALL_TEAMS for p_ in (t_.get('players') or [])}
_FA = {}
def _unlocked(p_):
    """Not locked: his game has not kicked off, or his team is on a bye (Sleeper locks a player at his own kickoff)."""
    g_ = gm_by_team.get(pteam(p_))
    return (not g_) or (not g_['over'] and not g_['live'] and g_['start'] > _t.time() * 1000)
def _on_waivers():
    """Players dropped inside the waiver window (a day in this league) cannot be added straight away."""
    try:
        tx = get(f'https://api.sleeper.app/v1/league/{LEAGUE}/transactions/{W}')
        cut = _t.time() * 1000 - 86400 * 1000
        return {p_ for x in tx if x.get('status') == 'complete' and (x.get('status_updated') or 0) >= cut for p_ in (x.get('drops') or {})}
    except Exception: return set()
def free_agents(ok):
    """Unrostered NFL players at these positions who could still score this week: active, on a team that has not kicked off yet,
    not out, not on waivers."""
    key = tuple(ok)
    if key not in _FA:
        if 'wv' not in _FA: _FA['wv'] = _on_waivers()
        _FA[key] = [pid for pid, d in P.items() if d.get('position') in ok and d.get('team') and d.get('active') and d.get('status') == 'Active'
                    and pid not in _ROSTERED and pid not in _FA['wv'] and not pout(pid)
                    and (gm_by_team.get(d.get('team')) or {}).get('start', 0) > _t.time() * 1000 and not (gm_by_team.get(d.get('team')) or {}).get('live')]
    return _FA[key]
def can_add_drop(t, idx):
    """The owner could cut someone (or use an open roster spot) and pick up a free agent who fits the slot and has not played yet.
    Only a bench player who is not locked can be dropped."""
    slot = SLOTS[idx] if idx < len(SLOTS) else 'FLEX'; ok = FLEX_OK.get(slot, (slot,))
    room = len(t.get('players') or []) < ROSTER_MAX
    droppable = [p_ for p_ in (t.get('players') or []) if p_ not in t['starters'] and _unlocked(p_)]
    if not room and not droppable: return False
    return bool(free_agents(ok))
for t in m:
    o = OWNERS[t['roster_id']]
    for idx, s in enumerate(t['starters']):
        if not s or s == '0':
            # an empty slot scores zero and counts, but it only goes on the radar once the owner has nobody left who could fill it
            row = {'owner': o, 'id': f'empty-{o}-{idx}', 'player': 'Empty slot', 'pos': 'SLOT', 'team': None, 'pts': 0.0,
                   'bye': False, 'over': week_over, 'quarter': 0, 'clock': '', 'raw': '', 'empty': True, 'slot': SLOTS[idx] if idx < len(SLOTS) else 'FLEX'}
            # confirmed once nobody can fill it: no bench player at the position whose game is still to come, and no free agent either.
            # (Ian, Week 6: dropped CHI for CAR Sunday morning, left the slot empty, CAR kicked off at noon, and both Monday defenses were rostered.)
            # A dead games feed proves nothing, so an empty feed never confirms. Ian's Week 5 kicker, added Thursday evening, stays off the radar the same way: free-agent kickers had games left.
            if LIVE and gm_by_team and (week_over or not (can_still_fill(t, idx) or can_add_drop(t, idx))): confirmed.append(row)   # nobody in the slot, and no way to put anybody there
            continue
        pts = t['players_points'].get(s, 0) or 0
        g = gm_by_team.get(pteam(s))
        row = {'owner': o, 'id': s, 'player': pname(s), 'pos': ppos(s), 'team': pteam(s), 'pts': round(pts, 2),
               'bye': g is None, 'over': bool(g and g['over']), 'quarter': g['quarter'] if g else 0,
               'clock': g['clock'] if g else '', 'raw': g['raw'] if g else '', 'flag': (pout(s, g['start']) if g else pout(s)) if s not in _hs['hurt'] else '', 'hurt': HURT.get(s) or (_hs['hurt'].get(s) or late_hurt(s, g) if g and (g['live'] or g['over']) else None)}
        if pts <= 0:
            # a starter on a bye is never locked, so the owner can still swap him out: it is an Ice only once nobody is left to take the slot
            # (Pelan, Week 11: Blake Corum on the Rams' bye was called Iced on Thursday night with three days of games still to come)
            if g is None: (confirmed if LIVE and (week_over or not (can_still_fill(t, idx) or can_add_drop(t, idx))) else waiting).append(row)
            elif g['over']: confirmed.append(row)
            elif row['flag'] and (g['live'] or g['over']): confirmed.append(row)   # out or suspended and the game has started: done
            elif not g['live']: waiting.append(row)
            elif row['hurt']: injury.append(row)        # left the game hurt and still at zero: its own tier, whatever the quarter
            elif g['quarter'] >= 4: warning.append(row)
            elif g['quarter'] >= 3: watch.append(row)
            elif g['quarter'] >= 2: adv.append(row)                       # second quarter and halftime
            elif g['quarter'] == 1 and _secs(g['clock']) <= 450: outlook.append(row)   # second half of the first
            else: waiting.append(row)
        elif g and g['live'] and not g['over'] and (g['quarter'] > 1 or (g['quarter'] == 1 and _secs(g['clock']) <= 450)):
            # above zero, but one play from it. Lost fumble -2, INT -1, missed kick -1, DEF by points-allowed bracket.
            # Nobody is listed before the first quarter is half gone: at kickoff every defense is "bare" and it means nothing.
            d = one_play(row)
            st_ = STATS.get(s) or {}
            bare_def = row['pos'] == 'DEF' and not any(st_.get(k) for k in ('sack', 'int', 'fum_rec', 'def_td', 'safe', 'blk_kick', 'st_td', 'ff'))
            if (d and pts - d <= 0) or bare_def: row['drop'] = d; row['bare'] = bare_def; inplay.append(row)

def qtxt(r):
    if r.get('empty'): return 'EMPTY'
    if r['bye']: return 'BYE'
    if r.get('flag') and not r['over']: return r['flag']
    if r['over']: return 'FINAL &middot; ' + team_window.get(r['team'], '') if team_window.get(r['team']) else 'FINAL'
    if r['raw'] == 'HALF': return 'HALF'
    q = 'OT' if r['quarter'] >= 5 else f'Q{int(r["quarter"])}'
    return f'{q} {r["clock"]}'.strip()
# all clear is a live status: a window in progress with nobody from it on any tier. It goes away when the window ends or someone lands on the board.
ORDER_W = ['on Thursday night', 'in the Europe game', 'in the noon games', "in the 3 o'clock games", 'on Sunday night', 'on Monday night']
board_teams = {r['team'] for r in confirmed + injury + warning + watch + adv + outlook if r.get('team')}
all_clear = [lab for lab in ORDER_W if lab in WINDOWS and WINDOWS[lab]['started'] and not WINDOWS[lab]['over'] and not (WINDOWS[lab]['teams'] & board_teams)]

# memory between runs: who has reached a warning this week, so a player who climbs back above zero from the fourth quarter shows as averted instead of vanishing
STATE = os.path.join(ROOT, 'data', 'radar_state.json') if not SIM else '/tmp/radar_sim_state.json'
try: state = json.load(open(STATE))
except Exception: state = {}
if state.get('week') != W: state = {'week': W, 'seen': {}, 'fingerprint': ''}
for r in warning + injury:   # a fourth-quarter scare or an injury scare counts as a crisis to avert
    if not r.get('empty'):
        prev = state['seen'].get(r['id'], {})
        low = min(r['pts'], prev.get('low', r['pts']))
        low_at = qtxt(r) if ('low' not in prev or r['pts'] < prev['low']) else prev.get('low_at', '')   # the game clock at the low
        state['seen'][r['id']] = {'owner': r['owner'], 'low': low, 'low_at': low_at}   # no 'until': he is at zero again
live_ids = {r['id'] for r in confirmed + injury + warning + watch + adv + outlook}
# the week's event log, for the newsletter: every change of tier, with the time and score
LOG = os.path.join(ROOT, 'data', 'logs', f'radar_log_wk{W}.json') if not SIM else '/tmp/radar_sim_log.json'
try: log = json.load(open(LOG))
except Exception: log = []
tiers_now = {}
for kind, rows in (('confirmed', confirmed), ('injury', injury), ('warning', warning), ('watch', watch), ('adv', adv), ('outlook', outlook)):
    for r in rows: tiers_now[r['id']] = (kind, r)
prev_tiers = state.get('tiers', {})
def _ev(kind, r, extra=None):
    e = {'time': now.strftime('%Y-%m-%d %H:%M'), 'clock': now.strftime('%-I:%M %p'), 'kind': kind, 'owner': r['owner'], 'id': r['id'], 'player': r['player'], 'pos': r['pos'],
         'pts': r['pts'], 'win': SHORT.get(window_of(next((gm for gm in games if r.get('team') in ((gm.get('metadata') or {}).get('home_team'), (gm.get('metadata') or {}).get('away_team'))), {})) or '', ''), 'game': ('EMPTY' if r.get('empty') else 'BYE' if r.get('bye') else 'FINAL' if r.get('over') else ('OT' if r['quarter'] >= 5 else f"Q{int(r['quarter'])} {r['clock']}".strip())), 'empty': bool(r.get('empty'))}
    if extra: e.update(extra)
    log.append(e)
for pid, (kind, r) in tiers_now.items():
    if prev_tiers.get(pid) != kind: _ev(kind, r)
# anyone who left the ladder without scoring (a slot filled, a player swapped out, a rule change) gets a 'cleared' event,
# so the recap and the newsletter never count a stale 'confirmed' as an Ice
for pid, kind in prev_tiers.items():
    if pid in tiers_now: continue
    last_ = next((e for e in reversed(log) if e['id'] == pid), None)
    if last_ and last_['kind'] not in ('cleared', 'averted'):
        log.append({'time': now.strftime('%Y-%m-%d %H:%M'), 'clock': now.strftime('%-I:%M %p'), 'kind': 'cleared', 'owner': last_['owner'], 'id': pid, 'player': last_['player'], 'pos': last_['pos'], 'pts': last_.get('pts', 0), 'win': last_.get('win', ''), 'game': ''})
prev_tiers = {pid: kind for pid, (kind, r) in tiers_now.items()}
for t in m:
    o = OWNERS[t['roster_id']]
    for s in t['starters']:
        if s in state['seen'] and s not in live_ids:
            pts = t['players_points'].get(s, 0) or 0
            if pts > 0:
                g = gm_by_team.get(pteam(s))
                # "was at zero until": the game clock when the radar first saw him above zero. Set once, then kept,
                # so it does not drift on later runs. (It used to show the first moment he was seen AT zero, which read backwards.)
                seen_ = state['seen'][s]
                if 'until' not in seen_:
                    seen_['until'] = '' if not g else ('FINAL' if g['over'] else 'HALF' if g['raw'] == 'HALF' else ('OT' if g['quarter'] >= 5 else f"Q{int(g['quarter'])}") + (' ' + g['clock'] if g['clock'] else ''))
                safe.append({'owner': o, 'id': s, 'player': pname(s), 'pos': ppos(s), 'team': pteam(s), 'pts': round(pts, 2), 'low': seen_['low'], 'low_at': seen_['until'],
                             'bye': False, 'over': bool(g and g['over']), 'quarter': g['quarter'] if g else 0, 'clock': g['clock'] if g else '', 'raw': g['raw'] if g else ''})
                if state.get('tiers', {}).get(s) != 'averted': _ev('averted', safe[-1], {'low': seen_['low'], 'low_at': seen_['until']})
                prev_tiers[s] = 'averted'   # keep the marker every run, or the event logs again next time
state['tiers'] = prev_tiers
json.dump(log, open(LOG, 'w'), indent=0)
print(f'ICE RADAR, Week {W}, {now.strftime("%A %-I:%M %p")}. {done} of {len(games)} games final, {ingame} in progress.\n')
def show(title, rows, key):
    print(title)
    if not rows: print('  nobody')
    for r in sorted(rows, key=key): print(f'  {r["owner"]:8} {r["player"]:22} {r["pos"]:3} {r["pts"]:>6.2f}   {qtxt(r).replace("&middot;", "-")}')
    print()
show('ICE CONFIRMED (locked in)', confirmed, lambda r: (r['owner'], r['pts']))
show('INJURY WARNING (left the game at zero)', injury, lambda r: r['pts'])
show('ICE WARNING (fourth quarter)', warning, lambda r: r['pts'])
show('ICE WATCH (third quarter)', watch, lambda r: r['pts'])
show('ICE ADVISORY (second quarter)', adv, lambda r: r['pts'])
show('ICE OUTLOOK (late first quarter)', outlook, lambda r: r['pts'])
if all_clear: print('ALL CLEAR ' + ', '.join(all_clear) + '\n')
if WITCHING: print('WITCHING HOUR ' + ', '.join(WITCHING) + '\n')
show('CR-ICE-IS AVERTED (was on the board, now above zero)', safe, lambda r: r['low'])
print(('RADAR IS LIVE. ' if LIVE else 'RADAR IS OFF (live Sunday noon Central until the last game ends). ') + f'{len(waiting)} starters at zero are waiting or too early to call.')

if '--html' not in sys.argv:
    sys.exit()

# ---------------- the page ----------------
import base64, subprocess
IMG = os.path.join(HERE, 'photos'); PL = os.path.join(IMG, 'players'); TM = os.path.join(IMG, 'teams')
os.makedirs(PL, exist_ok=True); os.makedirs(TM, exist_ok=True)
def b64(path, mime): return f'data:{mime};base64,' + base64.b64encode(open(path, 'rb').read()).decode()
def fetch(url, out, size):
    if not os.path.exists(out):
        try: data = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20).read()
        except Exception: return None
        tmp = out + '.dl'; open(tmp, 'wb').write(data)
        subprocess.run(['sips', '-Z', str(size), '-s', 'formatOptions', '70', tmp, '--out', out], capture_output=True); os.remove(tmp)
    return out if os.path.exists(out) else None
def headshot(pid, pos):
    if pos == 'DEF':
        p = fetch(f'https://sleepercdn.com/images/team_logos/nfl/{pid.lower()}.png', os.path.join(TM, f'{pid}.png'), 56); return b64(p, 'image/png') if p else ''
    p = fetch(f'https://sleepercdn.com/content/nfl/players/thumb/{pid}.jpg', os.path.join(PL, f'{pid}.jpg'), 96); return b64(p, 'image/jpeg') if p else ''
def owner_img(n):
    f = os.path.join(IMG, f'owner-{n.lower().replace(" ", "-")}.jpg'); return b64(f, 'image/jpeg') if os.path.exists(f) else ''

LADDER = ['confirmed', 'injury', 'warning', 'watch', 'adv', 'outlook']
by = {k: defaultdict(list) for k in LADDER}
for k, rows in zip(LADDER, (confirmed, injury, warning, watch, adv, outlook)):
    for r in rows: by[k][r['owner']].append(r)
def owner_state(n): return next((k for k in LADDER if n in by[k]), 'clear')
LABEL = {'confirmed': 'ICED', 'injury': 'INJURY', 'warning': 'WARNING', 'watch': 'WATCH', 'adv': 'ADVISORY', 'outlook': 'OUTLOOK', 'clear': 'CLEAR'}

# confirmed is frost (it is iced), warning is red (it is urgent), watch is amber
TIER = {'confirmed': ('#1B4F72', 'Iced'), 'injury': ('#8E1B5E', 'Injury'), 'warning': ('#B3261E', 'Warning'), 'watch': ('#C9601E', 'Watch'), 'adv': ('#C9901E', 'Advisory'), 'outlook': ('#2C7A8C', 'Outlook')}
ICE = b64(os.path.join(IMG, 'smirnoff-ice.png'), 'image/png')
PLAY = {'K': 'a missed kick', 'DEF': 'a touchdown', 'QB': 'a lost fumble'}
def inplay_line(lab):
    rows = sorted([r for r in inplay if r['team'] in WINDOWS[lab]['teams']], key=lambda r: r['pts'])
    if not rows: return ''
    def mini(r):
        how = {'K': 'missed kick', 'DEF': 'touchdown allowed'}.get(r['pos'], 'lost fumble')
        note = 'only points allowed so far' if r.get('bare') and not (r['drop'] and r['pts'] - r['drop'] <= 0) else f'{how} &minus;{r["drop"]:g}'
        return (f'<div class="mini"><div class="mo">{r["owner"]}</div><div class="mp">{r["player"]} <i class="pos">{r["pos"]}</i></div>'
                f'<div class="mn">{r["pts"]:.2f}</div><div class="mh">{note}</div></div>')
    return '<div class="inplay"><div class="ih">PLAYERS WITH POTENTIAL</div><div class="minis">' + ''.join(mini(r) for r in rows) + '</div></div>'
def statline(r):
    s = STATS.get(r['id']) or {}
    n = lambda k: int(s.get(k) or 0)
    if r['bye']: return 'On a bye'
    if not s: return 'Did not play' if r.get('over') else 'No stats yet'
    pos = r['pos']; bits = []
    if pos == 'QB':
        bits.append(f'{n("pass_cmp")}/{n("pass_att")}, {n("pass_yd")} yds, {n("pass_td")} TD, {n("pass_int")} INT')
        if n('rush_yd'): bits.append(f'{n("rush_att")} car, {n("rush_yd")} yds')
    elif pos == 'RB':
        bits.append(f'{n("rush_att")} car, {n("rush_yd")} yds')
        if n('rec_tgt'): bits.append(f'{n("rec")}/{n("rec_tgt")} rec, {n("rec_yd")} yds')
    elif pos in ('WR', 'TE'):
        bits.append(f'{n("rec")}/{n("rec_tgt")} rec, {n("rec_yd")} yds')
        if n('rush_yd'): bits.append(f'{n("rush_att")} car, {n("rush_yd")} yds')
    elif pos == 'K':
        bits.append(f'{n("fgm")}/{n("fga")} FG, {n("xpm")}/{n("xpa")} XP')
    elif pos == 'DEF':
        bits.append(f'{n("pts_allow")} pts allowed, {n("sack")} sk, {n("int") + n("fum_rec")} TO' + (f', {n("def_td")} TD' if n('def_td') else ''))
    td = n('rush_td') + n('rec_td') if pos != 'QB' else 0
    if td: bits.append(f'{td} TD')
    if n('fum_lost'): bits.append(f'{n("fum_lost")} fumble{"" if n("fum_lost") == 1 else "s"} lost')
    return ' &middot; '.join(bits)
BTL = '<svg viewBox="0 0 9 16" class="btl"><path d="M3 0h3v3.2l1.6 2.2c.3.4.4.8.4 1.3V14.5A1.5 1.5 0 0 1 6.5 16h-4A1.5 1.5 0 0 1 1 14.5V6.7c0-.5.1-.9.4-1.3L3 3.2z"/></svg>'
# one icon per tier, the way a weather service would draw them
ICONS = {
    'injury':  '<path d="M9 3h6v6h6v6h-6v6H9v-6H3V9h6z" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/>',
    'warning': '<path d="M12 2.5 22.5 21h-21z" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/><path d="M12 9v5" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/><circle cx="12" cy="17.3" r="1.4" fill="currentColor"/>',
    'watch':   '<path d="M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12z" fill="none" stroke="currentColor" stroke-width="2.2"/><circle cx="12" cy="12" r="3.2" fill="currentColor"/>',
    'adv':     '<g stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 2v20M2 12h20M4.9 4.9l14.2 14.2M19.1 4.9 4.9 19.1"/><path d="M12 2l-2.2 2.2M12 2l2.2 2.2M12 22l-2.2-2.2M12 22l2.2-2.2M2 12l2.2-2.2M2 12l2.2 2.2M22 12l-2.2-2.2M22 12l-2.2 2.2"/></g>',
    'outlook': '<path d="M7 18.5h10.5a4.5 4.5 0 0 0 .6-8.96A6.5 6.5 0 0 0 5.6 9.7 4.75 4.75 0 0 0 7 18.5z" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/>',
    'safe':    '<path d="M12 2.5 20 5.5v6c0 5-3.4 8.6-8 10-4.6-1.4-8-5-8-10v-6z" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/><path d="m8.2 12.2 2.6 2.6 5.2-5.4" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>',
}
def tier_icon(kind, size=26):
    if kind == 'confirmed': return f'<img src="{ICE}" alt="" style="height:{size + 8}px">'
    return f'<svg viewBox="0 0 24 24" style="width:{size}px;height:{size}px;color:#fff">{ICONS.get(kind, "")}</svg>'

def active_state(n): return next((k for k in LADDER[1:] if n in by[k]), None)
def tile(n, i=0, ice=None, st=None, count=1):
    # a confirmed owner gets one tile per Ice with the player as the badge; an owner with starters
    # on the ladder gets one tile per tier, with an x2 when two of his are in the same tier
    st = 'confirmed' if ice else (st or 'clear'); img = owner_img(n)
    stamp = ''
    if ice:
        who = ('<span class="pl empty">&empty;</span>' if ice.get('empty') else f'<img src="{headshot(ice["id"], ice["pos"])}" alt="">')
        stamp = f'<div class="stamp who">{who}</div><div class="ribbon">ICED</div>'
    elif count > 1:
        stamp = f'<div class="stamp count" style="background:{TIER[st][0]}">&times;{count}</div>'
    key = f'ice:{ice["id"]}' if ice else f'{n}|{st}'
    col_ = TIER.get(st, ('#2C7A8C',))[0]
    return f'<div class="tile {st}" data-k="{key}" data-owner="{n}" data-tier="{st}" style="--i:{i};--tc:{col_}"><img class="face" src="{img}" alt=""><div class="tname">{n}</div>{stamp}</div>'

chip = qtxt
try: SEASON_ICES = json.load(open(os.path.join(ROOT, 'data', 'season.json')))['ice_tally']
except Exception: SEASON_ICES = {}
try: RLOG = json.load(open(os.path.join(ROOT, 'data', 'logs', f'radar_log_wk{W}.json')))
except Exception: RLOG = []
TIERWORD = {'confirmed': 'Ice confirmed', 'injury': 'Injury warning', 'warning': 'Warning', 'watch': 'Watch', 'adv': 'Advisory', 'outlook': 'Outlook', 'averted': 'Cr-ICE-is averted'}
try: LIFE_ICES = json.load(open(os.path.join(ROOT, 'data', 'season.json')))['alltime']['ices']
except Exception: LIFE_ICES = {}
def why(kind, r):
    """One line on how this happened, from the stats and the game state. Deadpan; the facts carry it."""
    st = STATS.get(r['id']) or {}; n = lambda k: int(st.get(k) or 0); pos = r['pos']; o = r['owner']
    pick = lambda opts: opts[sum(ord(c) for c in str(r['id'])) % len(opts)]   # one line per player, steady across rebuilds
    if r.get('empty'): return pick(['Nobody was in the slot, which is one way to lock in the number', 'The slot was open all day. The bottle is not.', f'Nobody played, nobody scored, {o} drinks'])
    if r['bye']: return pick(['Started a man who was at home on the couch', 'Started on a bye week, which Sleeper allows and the league does not forgive', f'His team had the week off. {o} did not get the memo.'])
    if r.get('hurt'):
        h_ = r['hurt']; back_ = ' and did not come back' if r['over'] or h_.get('status') == 'Out' else ''
        return h_.get('headline') or (f'Left the game with a {h_["part"]} injury{back_}' if h_.get('part') else f'Left the game hurt{back_}')
    if r.get('flag'): return {'OUT': 'Listed Out before kickoff, started anyway. The injury report was right.', 'IR': 'Started from injured reserve, where the points are hard to come by', 'SUS': 'Started while suspended by the NFL, which is the other league', 'PUP': 'Started from the PUP list, which is a list of men who are not playing'}.get(r['flag'], 'Started while inactive, which was on the injury report all week')
    if kind == 'safe':
        m_ = re.match(r'(Q\d|OT|HALF)\s*(\d+:\d+)?', r.get('low_at') or '')
        when = (f' until {m_.group(2)} left in {m_.group(1)}' if m_ and m_.group(2) else f' until {m_.group(1)}' if m_ else (f' until {r["low_at"]}' if r.get('low_at') else ''))
        return f'Was {r["low"]:.2f}{when}. ' + pick(['Close does not count.', 'The bottle goes back in the fridge.', 'A reprieve, not an acquittal.'])
    if not st: return 'No stats recorded, which is the whole problem'
    bits = []
    if pos == 'DEF':
        if n('pts_allow') >= 35: bits.append(f'gave up {n("pts_allow")} points, which is a lot of points')
        elif n('pts_allow') >= 28: bits.append(f'allowed {n("pts_allow")}, most of it by invitation')
        if not n('sack') and not n('int') and not n('fum_rec'): bits.append('no sacks, no takeaways, no pulse')
    elif pos == 'K':
        k_ = n('fgmiss') + n('xpmiss')
        if k_: bits.append(f'missed {k_} kick{"" if k_ == 1 else "s"}, which is the one job')
        if not n('fga') and not n('xpa'): bits.append('never attempted a kick, so technically perfect')
    elif pos == 'QB':
        if n('pass_int'): bits.append(f'{n("pass_int")} interception{"" if n("pass_int") == 1 else "s"}, thrown to the wrong team')
        if n('fum_lost'): bits.append(f'{n("fum_lost")} fumble{"" if n("fum_lost") == 1 else "s"} lost')
        if not n('pass_att'): bits.append('never threw a pass, on account of not playing')
    else:
        if n('fum_lost'): bits.append(f'{n("fum_lost")} fumble{"" if n("fum_lost") == 1 else "s"} lost, the only thing he gave the ball to')
        if pos in ('WR', 'TE') and n('rec_tgt') and not n('rec'): bits.append(f'{n("rec_tgt")} target{"" if n("rec_tgt") == 1 else "s"}, no catches, a clean sheet')
        elif pos in ('WR', 'TE') and not n('rec_tgt'): bits.append('never targeted, which was the quarterback\'s call')
        if pos == 'RB' and not n('rush_att') and not n('rec_tgt'): bits.append('never touched the ball, by design or otherwise')
    if not bits:
        if r['over']: bits.append(pick(['finished with nothing on the sheet, and the sheet confirms it', 'played a whole game and left no evidence', 'the box score has him listed as present']))
        else: bits.append(pick(['nothing on the sheet yet, and the sheet is watching', 'no entry on the sheet so far, which the fridge has noticed', 'still at zero, with the game going on without him']))
    out = ', '.join(bits); return out[0].upper() + out[1:]
def drawer(kind, r):
    this = sum(1 for c in confirmed if c['owner'] == r['owner'])
    season = (SEASON_ICES.get(r['owner']) or {}).get('total', 0) + this
    life = LIFE_ICES.get(r['owner'], 0) + this
    line = '' if r.get('empty') or r['bye'] else statline(r)
    tiles = (f'<div class="t how"><i>how it happened</i><b>{why(kind, r)}</b></div>'
             f'<div class="t"><i>{"final points" if r["over"] or r["bye"] else "points so far"}</i><b class="pts{" neg" if r["pts"] < 0 else ""}">{r["pts"]:.2f}</b></div>'
             f'<div class="t"><i>{r["owner"]} this season</i><b>{season}</b></div>'
             f'<div class="t"><i>{r["owner"]} lifetime</i><b>{life}</b></div>')
    return f'<div class="more"><div class="tiles">{tiles}</div></div>'
_future = [gm for gm in games if not (gm_by_team.get((gm.get('metadata') or {}).get('home_team'), {}).get('over')) and gm['status'] != 'in_game' and int(gm.get('start_time') or 0) > _t.time() * 1000]
NEXT_KICK = min(_future, key=lambda gm: int(gm['start_time'])) if _future else None
if NEXT_KICK is None:
    try:
        _nx = [gm for gm in get(f'https://api.sleeper.app/scores/nfl/regular/{season}/{W + 1}') if int(gm.get('start_time') or 0) > _t.time() * 1000]
        NEXT_KICK = min(_nx, key=lambda gm: int(gm['start_time'])) if _nx else None
    except Exception: NEXT_KICK = None
COUNT_JS = '<script>(function(){var cs=document.querySelectorAll(".count[data-on]");if(!cs.length)return;function t(){cs.forEach(function(c){var on=+c.dataset.on,b=c.querySelectorAll("b");var d=Math.max(0,on-Date.now());var s=Math.floor(d/1000);var v=[Math.floor(s/86400),Math.floor(s%86400/3600),Math.floor(s%3600/60),s%60];for(var i=0;i<4;i++)b[i].textContent=(v[i]<10&&i?"0":"")+v[i];});}t();setInterval(t,1000);})();</script>'
def count_tiles(ms): return f'<div class="count" data-on="{ms}"><span><b>--</b><i>days</i></span><span><b>--</b><i>hrs</i></span><span><b>--</b><i>min</i></span><span><b>--</b><i>sec</i></span></div>'
def next_window():
    if not LIVE or IN_PLAY or not NEXT_KICK: return ''
    ms = int(NEXT_KICK['start_time']); dt = datetime.datetime.fromtimestamp(ms / 1000)
    lab = window_of(NEXT_KICK) or ''
    return (f'<div class="nextw"><div class="nl">Next window</div><div class="nb">{re.sub(r"^(in the |on )", "", lab).upper()} &middot; {dt.strftime("%-I:%M %p").upper()} {_t.strftime("%Z")} KICKOFF</div>{count_tiles(ms)}</div>')
def next_on():
    d = now.replace(hour=12, minute=0, second=0, microsecond=0)
    days = (6 - now.weekday()) % 7
    d = d + datetime.timedelta(days=days)
    if d <= now: d = d + datetime.timedelta(days=7)
    return d
def off_screen():
    import glob as _g
    if NEXT_KICK:
        ms = int(NEXT_KICK['start_time']); dt = datetime.datetime.fromtimestamp(ms / 1000)
        lab = re.sub(r'^(in the |on )', '', window_of(NEXT_KICK) or '').upper()
        nxt = f'<div class="nl">Next kickoff</div><div class="nb">{lab} &middot; {dt.strftime("%-I:%M %p").upper()} {_t.strftime("%Z")}</div>'
    else:
        on = next_on(); ms = int(on.timestamp() * 1000)
        nxt = f'<div class="nl">Back on</div><div class="nb">{on.strftime("%A at %-I:%M %p").upper()} {_t.strftime("%Z")}</div>'
    logs = sorted(_g.glob(os.path.join(ROOT, 'data', 'logs', 'radar_log_wk*.json')), key=lambda f: int(re.findall(r'wk(\d+)', f)[0]))
    recap = ''
    if logs:
        lw = int(re.findall(r'wk(\d+)', logs[-1])[0]); L = json.load(open(logs[-1])); last = {}
        for e in L: last[e['id']] = e
        iced = sorted([e for e in last.values() if e['kind'] == 'confirmed'], key=lambda e: (e['owner'], e['pts']))
        saved = [e for e in last.values() if e['kind'] == 'averted']
        done = lw < W or week_over
        title = f'Week {lw} is in the books' if done else f'Week {lw} so far'
        tiles = ''.join(tile(e['owner'], i, {'id': e['id'], 'pos': e['pos'], 'empty': e.get('empty')}) for i, e in enumerate(iced))
        def row(e, col, word):
            pl = '<span class="pl empty">&empty;</span>' if e.get('empty') else f'<img class="pl" src="{headshot(e["id"], e["pos"])}" alt="">'
            return (f'<div class="rec" style="--tc:{col}"><img class="own" src="{owner_img(e["owner"])}" alt=""><b>{e["owner"]}</b>{pl}<span class="rp">{e["player"]}<i class="pos">{e["pos"]}</i></span>'
                    f'<span class="rw">{e.get("win", "")}</span><span class="rn">{e["pts"]:.2f}</span><span class="rk">{word}</span></div>')
        rows = ''.join(row(e, TIER['confirmed'][0], 'ICED') for e in iced) + ''.join(row(e, TIER['safe'][0], 'AVERTED') for e in saved)
        n = len(iced); tot = sum(v.get('total', 0) for v in SEASON_ICES.values()) + (n if lw >= W else 0)
        lead = max(SEASON_ICES.items(), key=lambda kv: kv[1].get('total', 0))[0] if SEASON_ICES else ''
        recap = (f'<div class="recap"><div class="rt">{title}</div><div class="rs">{n} Ice{"" if n == 1 else "s"}' + (f' &middot; {len(saved)} averted' if saved else '') +
                 (f' &middot; {tot} this season' if tot else '') + '</div>'
                 f'<div class="board" style="--cols:{min(max(n, 1), 4)}">{tiles}</div><div class="ledger">{rows}</div></div>')
    return (f'<div class="off"><div class="big">The radar is off.</div><div class="nextw" style="margin-top:14px">{nxt}{count_tiles(ms)}</div></div>' + recap)
CROSS = '<svg viewBox="0 0 16 16" width="14" height="14"><rect width="16" height="16" rx="3" fill="#fff"/><path d="M6.5 3h3v3.5H13v3H9.5V13h-3V9.5H3v-3h3.5z" fill="#8E1B5E"/></svg>'
def hurt_tag(r):
    h = r.get('hurt')
    if not h: return ''
    what = {'Questionable': 'questionable to return', 'Doubtful': 'doubtful to return', 'Out': 'ruled out', 'IR': 'ruled out'}.get(h['status'], h['status'].lower())
    return f'<em class="hurt">{CROSS}' + (h['part'].capitalize() + ' &middot; ' if h['part'] else '') + what + '</em>'
def card(kind, r, i=0):
    col, word = TIER[kind]; img = owner_img(r['owner']); hs = '' if r.get('empty') else headshot(r['id'], r['pos'])
    icon = tier_icon(kind)
    if r.get('empty'):
        who_pl = f'<div class="who"><span class="pl empty">&empty;</span><span>{r["player"]}<em class="stat">Nobody in the lineup here</em></span></div>'
    else:
        who_pl = f'<div class="who"><img class="pl" src="{hs}" alt=""><span>{r["player"]}<i class="pos">{r["pos"]}</i><em class="stat">{statline(r)}</em>{hurt_tag(r)}</span></div>'
    cert = share = ''
    if kind == 'confirmed':   # the Ice Alert is the only shareable card
        this_ = sum(1 for c in confirmed if c['owner'] == r['owner'])
        data_ = {'kind': kind, 'owner': r['owner'], 'player': r['player'], 'pos': '' if r.get('empty') else r['pos'],
                 'stat': '' if r.get('empty') or r.get('bye') else re.sub(r'<[^>]+>', '', statline(r)), 'how': re.sub(r'<[^>]+>', '', why(kind, r)), 'pts': r['pts'],
                 'week': W, 'win': team_window.get(r.get('team'), ''), 'state': 'FINAL' if r.get('over') else re.sub(r'&middot;.*', '', re.sub(r'<[^>]+>', '', qtxt(r))).strip(),
                 'season': (SEASON_ICES.get(r['owner']) or {}).get('total', 0) + this_ if kind == 'confirmed' else 0,
                 'life': LIFE_ICES.get(r['owner'], 0) + this_ if kind == 'confirmed' else 0}
        cert = f' data-cert="{_he.escape(json.dumps(data_))}"'
        share = '<span class="chip share"><svg viewBox="0 0 16 16" width="10" height="10"><path d="M8 1.5v8M5 4.5l3-3 3 3" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/><path d="M3.5 7.5v5.5h9V7.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg> Share</span>'
    return (f'<div class="card {kind}{" neg" if r["pts"] < 0 else ""}" id="c-{r["id"]}" data-k="{r["id"]}" data-kind="{kind}"{cert} style="--i:{i};--tc:{col}"><div class="tier" style="background:{col}">{icon}<span>{word}</span></div>'
            + f'<div class="who"><img class="own" src="{img}" alt=""><b>{r["owner"]}</b></div>' + who_pl
            + f'<div class="num" style="color:{col}"><span class="chip big">{chip(r)}</span><span class="chip tap">more &#9662;</span>{share}</div>' + drawer(kind, r) + '</div>')

n_c, n_w, n_wt = len(confirmed), len(warning), len(watch)
parts = []
if n_c: parts.append(f'{n_c} confirmed')
if injury: parts.append(f'{len(injury)} injury warning{"" if len(injury) == 1 else "s"}')
if n_w: parts.append(f'{n_w} warning{"" if n_w == 1 else "s"}')
if n_wt: parts.append(f'{n_wt} watch{"" if n_wt == 1 else "es"}')
status_line = ' &middot; '.join(parts) if parts else 'All clear for now'
groups = ''; ci = 0
TIER['safe'] = ('#2E7D4F', 'Averted')
for kind, rows, key, title in (('confirmed', confirmed, lambda r: (r['owner'], r['pts']), 'Ice confirmed'), ('injury', injury, lambda r: r['pts'], 'Injury warning, left the game at zero'), ('warning', warning, lambda r: r['pts'], 'Ice warning, fourth quarter'),
                               ('watch', watch, lambda r: r['pts'], 'Ice watch, third quarter'), ('adv', adv, lambda r: r['pts'], 'Ice advisory, second quarter'),
                               ('outlook', outlook, lambda r: r['pts'], 'Ice outlook, late first quarter'), ('safe', safe, lambda r: r['low'], 'Cr-ICE-is averted')):
    if rows: groups += f'<h2 style="color:{TIER[kind][0]}">{title}</h2>' + ''.join(card(kind, r, ci + j) for j, r in enumerate(sorted(rows, key=key))); ci += len(rows)
# only owners with something called out, confirmed first, then warnings, then watches; worst score first within a tier
rank = {k: i for i, k in enumerate(LADDER)}
def worst(n): return min((r['pts'] for k in by for r in by[k].get(n, [])), default=0)
on_board = sorted([n for n in OWNERS.values() if owner_state(n) != 'clear'], key=lambda n: (rank[owner_state(n)], worst(n), n))
tiles = []
for n in on_board:
    tiles += [(n, ice, 'confirmed', 1) for ice in sorted(by['confirmed'].get(n, []), key=lambda r: r['pts'])]
active = []
for k in LADDER[1:]:
    for n, rows in by[k].items():
        active.append((n, None, k, len(rows), min(r['pts'] for r in rows)))
active.sort(key=lambda t: (rank[t[2]], t[4], t[0]))
tiles += [(n, ice, k, c) for n, ice, k, c, _ in active]
board = ''.join(tile(n, i, ice, k, c) for i, (n, ice, k, c) in enumerate(tiles))
# the board is a fixed field: tiles size themselves to how many are on it
_n = len(tiles); COLS = _n if _n <= 4 else 4 if _n <= 8 else 6

# the radar disc: a blip per owner on the board, colored by tier, at a spot that stays put for that owner
import math
blips = ''
for k, n in enumerate(on_board):
    h = sum(ord(c) * (i + 7) for i, c in enumerate(n)); ang = (h * 37 % 360) * math.pi / 180; rad = 10 + (h * 11 % 22)
    cx, cy = 40 + rad * math.cos(ang), 40 + rad * math.sin(ang)
    blips += f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.2" fill="{TIER[owner_state(n)][0]}" stroke="#fff" stroke-width="1"/>'
radar = ('<span class="radar"><svg viewBox="0 0 80 80">'
         '<circle cx="40" cy="40" r="38" fill="#0B1F2E"/><circle cx="40" cy="40" r="38" fill="none" stroke="#5FA8D3" stroke-width="1.5"/>'
         '<circle cx="40" cy="40" r="26" fill="none" stroke="#5FA8D355" stroke-width="1"/><circle cx="40" cy="40" r="13" fill="none" stroke="#5FA8D355" stroke-width="1"/>'
         '<path d="M40 2v76M2 40h76" stroke="#5FA8D333" stroke-width="1"/>'
         f'{blips}</svg><i class="sweep"></i></span>')
RING = {'outlook': 35.5, 'adv': 28.5, 'watch': 21.5, 'warning': 14.5, 'injury': 11}
def scope_html():
    def at(deg, rad): return 50 + rad * math.sin(math.radians(deg)), 50 - rad * math.cos(math.radians(deg))
    rings = ''.join(f'<circle cx="50" cy="50" r="{rr_}" fill="none" stroke="{TIER[k][0]}" stroke-opacity=".9" stroke-width=".6"/>'
                    f'<text x="50" y="{50 - rr_ - .7:.1f}" font-size="2.3" font-weight="800" letter-spacing=".25" text-anchor="middle" fill="#ffffff" fill-opacity=".6" font-family="Open Sans,Helvetica,Arial,sans-serif">{LABEL[k]}</text>'
                    for k, rr_ in RING.items() if k != 'injury')
    rings += ('<circle cx="50" cy="50" r="8" fill="#EAF3F8" fill-opacity=".9"/><text x="50" y="50.9" font-size="2.3" font-weight="800" text-anchor="middle" fill="#1B4F72" font-family="Open Sans,Helvetica,Arial,sans-serif">ICED</text>'
              '<path d="M50 11v78M11 50h78" stroke="#5FA8D3" stroke-opacity=".18" stroke-width=".3"/>')
    faces = ''; dots = ''
    # Ices sit on the frost circle in the middle, spaced evenly in the order of their owners around the rim
    gap = 360 / max(1, len(OWNERS)); spot_ = {n: i * gap for i, n in enumerate(OWNERS.values())}   # twelve owners: every 30 degrees
    rid_ = {n: k for k, n in OWNERS.items()}
    iced = sorted(((rid_[n], r) for n, rows in by['confirmed'].items() for r in rows), key=lambda t: (t[0], t[1]['pts']))
    ice_at = {}
    if iced:
        rad_c = 7 if len(iced) <= 6 else 9; start = spot_[OWNERS[iced[0][0]]]
        for j, (k_, r) in enumerate(iced): ice_at[r['id']] = (start + j * 360 / len(iced), rad_c if len(iced) > 1 else 0)
    for k, n in OWNERS.items():
        deg = spot_[n]; x, y = at(deg, 43.5); st = owner_state(n)
        tc = TIER[st][0] if st != 'clear' else '#ffffff'
        faces += f'<img class="face{" on" if st != "clear" else ""}" src="{owner_img(n)}" alt="{n}" title="{n}" style="left:{x:.2f}%;top:{y:.2f}%;--tc:{tc}">'
        for kind in LADDER:
            rows = sorted(by[kind].get(n, []), key=lambda r: r['pts'])
            for j, r in enumerate(rows):
                if kind == 'confirmed': d_, rad = ice_at[r['id']]
                else: d_, rad = deg + (j - (len(rows) - 1) / 2) * math.degrees(7.5 / RING[kind]), RING[kind]
                bx, by_ = at(d_, rad); col = TIER[kind][0]; delay = ((d_ - 40) % 360) / 360 * 4
                face = '<span class="e">&empty;</span>' if r.get('empty') else f'<img src="{headshot(r["id"], r["pos"])}" alt="">'
                dots += (f'<a class="blip {kind}" href="#c-{r["id"]}" data-k="{r["id"]}" data-kind="{kind}" title="{n}: {r["player"]}" '
                         f'style="left:{bx:.2f}%;top:{by_:.2f}%;--tc:{col};--d:{delay:.2f}s">{face}{CROSS if kind == "injury" else ""}</a>')
    return (f'<div class="scope"><div class="disc"><i class="sw"></i></div><svg class="rings" viewBox="0 0 100 100">{rings}</svg>{faces}{dots}</div>')
# icicles under the header rule: each one a tapered glass shape with an inner highlight, in two layers
import random as _r
def _row(seed, xmax=600, wmin=8, wmax=20, hmin=8, hmax=46):
    _r.seed(seed); out = []; x = _r.uniform(0, 6)
    while x < xmax:
        w = _r.uniform(wmin, wmax); h = _r.uniform(hmin, hmax)
        if _r.random() < .18: h *= 1.5   # a few long ones
        out.append((x, w, min(h, 52))); x += w + _r.uniform(0, 4)
    return out
def _icicle(x, w, h):
    tip = x + w * _r.uniform(.42, .58)
    body = (f'M{x:.1f},0 C{x:.1f},{h * .45:.1f} {tip - w * .12:.1f},{h * .82:.1f} {tip:.1f},{h:.1f} '
            f'C{tip + w * .12:.1f},{h * .82:.1f} {x + w:.1f},{h * .45:.1f} {x + w:.1f},0 Z')
    hl = f'M{x + w * .28:.1f},2 Q{x + w * .3:.1f},{h * .45:.1f} {tip - w * .08:.1f},{h * .8:.1f}'
    return body, hl
_back = ''.join(f'<path d="{_icicle(x, w, h * .8)[0]}" fill="url(#iceg2)"/>' for x, w, h in _row(11, wmin=14, wmax=30))
_front = ''; _longest = (300, 40)
for x, w, h in _row(7):
    body, hl = _icicle(x, w, h)
    _front += f'<path d="{body}" fill="url(#iceg)" stroke="#8fc3e3" stroke-width=".5" stroke-opacity=".6"/><path d="{hl}" fill="none" stroke="#ffffff" stroke-width="1.1" stroke-opacity=".85" stroke-linecap="round"/>'
    if h > _longest[1]: _longest = (x + w / 2, h)
ICICLES = ('<svg class="icicles" viewBox="0 0 600 56" preserveAspectRatio="none"><defs>'
           '<linearGradient id="iceg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset=".45" stop-color="#e3f1f9"/><stop offset="1" stop-color="#7fb7dc"/></linearGradient>'
           '<linearGradient id="iceg2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".9"/><stop offset="1" stop-color="#b9d9ec" stop-opacity=".35"/></linearGradient>'
           '<linearGradient id="melt" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#cfe6f4" stop-opacity="0"/></linearGradient>'
           '<filter id="soft"><feGaussianBlur stdDeviation=".9"/></filter></defs>'
           f'<g filter="url(#soft)" opacity=".7">{_back}</g><rect x="0" y="0" width="600" height="6" fill="url(#melt)"/>{_front}</svg>'
           f'<i class="drop" style="left:{100 * _longest[0] / 600:.1f}%;top:{_longest[1] - 2:.0f}px"></i>')
NIGHT = now.hour >= 18 or now.hour < 6
STORM = bool(WITCHING) and LIVE
STORM_CSS = """
<style>
body{background-image:radial-gradient(circle at 30% 0,#2b3a46 0,#0000 45%),radial-gradient(circle at 80% 20%,#3a4a58aa 0,#0000 40%),linear-gradient(#4b5b68,#2e3c48)!important;--frost:#4b5b68;--frost2:#2e3c48;--ink:#EAF0F4;--ink2:#B9C6D1;--line:#5f7180;color-scheme:dark}
.frost{opacity:.12}
header.top{border-bottom-color:#8fa1b0}
header.top h1 .t{background:linear-gradient(180deg,#ffffff 0%,#d9e4ec 40%,#8fb3cc 100%);-webkit-background-clip:text;background-clip:text;filter:drop-shadow(0 0 14px #ffffff55)}
.tile{border-color:#2e3c48;background:#2e3c48;box-shadow:0 8px 22px #00000066}
.tile .ribbon{background:#2e3c48cc;color:#d9e4ec;border-color:#8fa1b066}
.card{background:#34434f;border-color:#5f7180;box-shadow:0 8px 22px #00000055}
.card.confirmed{background:linear-gradient(160deg,#3d4f5d,#34434f);border-color:#7d93a4}
.card.confirmed .num{color:#9fd0ea!important}.card.confirmed .num .chip{color:#B9C6D1}.card.confirmed:before{opacity:.25}.count span{background:#0F2A3B;border-color:#2b4d63}.count b{color:#9fd0ea}.ledger{background:#0F2A3B;border-color:#2b4d63}.rec{border-bottom-color:#2b4d63}.recap{border-top-color:#2b4d63}
.more{background:#0b1a24}.tiles .t{background:#14293a;border-color:#2b4d63}.tiles .t b{color:#eaf3f8}
.key,.foot,.who .stat,.names span,.num .chip{color:#B9C6D1}
.pos{background:#1f2a33;color:#d9e4ec}
.mini{background:#34434f;border-color:#2E7D4F88}
.sky{position:fixed;inset:0;pointer-events:none;z-index:0;overflow:hidden}
.cl{position:absolute;left:-20%;width:140%;height:46vh;top:-12vh;filter:blur(14px);opacity:.95;
  background:radial-gradient(ellipse 34% 60% at 12% 40%,#1a232b 0,#0000 70%),radial-gradient(ellipse 40% 70% at 42% 20%,#222e38 0,#0000 70%),radial-gradient(ellipse 36% 60% at 74% 38%,#171f26 0,#0000 70%),radial-gradient(ellipse 50% 70% at 95% 10%,#1d272f 0,#0000 70%);
  animation:drift 70s ease-in-out infinite alternate}
.cl.b{top:-22vh;height:40vh;opacity:.8;filter:blur(22px);animation-duration:110s;animation-direction:alternate-reverse;
  background:radial-gradient(ellipse 45% 70% at 25% 30%,#0f151a 0,#0000 70%),radial-gradient(ellipse 40% 65% at 65% 20%,#141c22 0,#0000 70%)}
.cl.c{top:4vh;height:30vh;opacity:.55;filter:blur(10px);animation-duration:50s;
  background:radial-gradient(ellipse 30% 70% at 20% 50%,#2b3844 0,#0000 70%),radial-gradient(ellipse 34% 70% at 58% 40%,#26323d 0,#0000 70%),radial-gradient(ellipse 30% 70% at 88% 55%,#2b3844 0,#0000 70%)}
@keyframes drift{from{transform:translateX(-3%)}to{transform:translateX(3%)}}
.flash{position:fixed;inset:0;pointer-events:none;z-index:2;background:radial-gradient(ellipse at 30% 0,#ffffff,#dfe9f0 30%,#ffffff00 70%);opacity:0;animation:flash 13s linear infinite;mix-blend-mode:screen}
@keyframes flash{0%,100%{opacity:0}2%{opacity:.6}3%{opacity:0}4%{opacity:.8}5.5%{opacity:0}53%{opacity:0}54%{opacity:.45}55%{opacity:0}56%{opacity:.7}58%{opacity:0}}
canvas.rain{position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:3}
.slate{z-index:6}
.flash{position:fixed;inset:0;pointer-events:none;z-index:2;background:#fff;opacity:0;animation:flash 11s linear infinite;mix-blend-mode:screen}
@keyframes flash{0%,100%{opacity:0}2%{opacity:.55}3%{opacity:0}4%{opacity:.75}5.5%{opacity:0}47%{opacity:0}48%{opacity:.4}49%{opacity:0}50%{opacity:.65}52%{opacity:0}}
.slate{position:fixed;left:0;right:0;top:calc(env(safe-area-inset-top,0px) + 28%);z-index:6;pointer-events:none;overflow:hidden;padding:10px 0}
.slate-in{display:flex;align-items:center;justify-content:center;gap:28px;margin:0 auto;max-width:720px;background:linear-gradient(100deg,#5a0a0a,#B3261E 45%,#7a1010);color:#fff;border-top:4px solid #ffd866;border-bottom:4px solid #ffd866;padding:34px 36px;
  font-size:clamp(22px,4.6vw,40px);font-weight:800;letter-spacing:.06em;text-transform:uppercase;text-shadow:0 2px 0 #4a0000,0 0 24px #ffd86688;box-shadow:0 20px 60px #000000aa,0 0 0 1px #ffffff22 inset;
  animation:slate 7s cubic-bezier(.2,.8,.2,1) both;animation-delay:1.2s;transform:translateX(-120%)}
.slate-in b{display:block;line-height:1.05;white-space:nowrap}.slate-in small{display:block;font-size:13px;letter-spacing:.22em;color:#ffd866;text-shadow:none;margin-top:10px;font-weight:700}
.slate-in svg{width:64px;height:64px;fill:#ffd866;filter:drop-shadow(0 0 12px #ffd866);flex:none}
.slate-in img.hanson{width:120px;height:120px;border-radius:50%;object-fit:cover;object-position:top;border:4px solid #ffd866;box-shadow:0 0 24px #ffd866aa;flex:none}
@keyframes slate{0%{transform:translateX(-120%)}12%{transform:translateX(0)}85%{transform:translateX(0)}100%{transform:translateX(120%)}}
@media(max-width:520px){.slate-in{font-size:22px;gap:14px;padding:20px 16px;letter-spacing:.06em}.slate-in svg{width:34px;height:34px}.slate-in img.hanson{width:64px;height:64px;border-width:3px}.slate-in small{font-size:9px;letter-spacing:.14em}}
@media(prefers-reduced-motion:reduce){.slate-in{animation:none;transform:none}.slate{position:static}}
.witch{display:flex;align-items:center;justify-content:center;gap:10px;background:#1f2a33;color:#fff;border:1px solid #8fa1b0;border-radius:10px;padding:10px 14px;margin:8px 0;font-weight:800;font-size:15px;letter-spacing:.06em;text-transform:uppercase;box-shadow:0 0 0 1px #ffffff22 inset,0 6px 18px #00000055;text-shadow:0 0 12px #ffffff88}
.witch svg{width:22px;height:22px;fill:#ffd866;filter:drop-shadow(0 0 6px #ffd866)}
.witch small{display:block;font-size:10px;letter-spacing:.14em;color:#B9C6D1;text-shadow:none;margin-top:2px}
@media(prefers-reduced-motion:reduce){.flash{display:none}.cl{animation:none}canvas.rain{display:none}}
</style>
<div class="sky"><div class="cl b"></div><div class="cl"></div><div class="cl c"></div></div><div class="flash"></div><canvas class="rain"></canvas>
<script>
(function(){var c=document.querySelector('canvas.rain');if(!c||matchMedia('(prefers-reduced-motion:reduce)').matches)return;var x=c.getContext('2d'),W,H,D=[],N;
function size(){W=c.width=innerWidth;H=c.height=innerHeight;N=Math.min(260,Math.round(W*H/4200));D=[];for(var i=0;i<N;i++)D.push(mk(true));}
function mk(any){var z=Math.random();return{x:Math.random()*(W+120)-60,y:any?Math.random()*H:-30-Math.random()*H*.3,l:10+z*22,v:9+z*11,w:.6+z*.9,a:.18+z*.35};}
var wind=2.2,on=true;function frame(){if(!on)return;x.clearRect(0,0,W,H);x.lineCap='round';for(var i=0;i<N;i++){var d=D[i];x.strokeStyle='rgba(225,236,244,'+d.a+')';x.lineWidth=d.w;x.beginPath();x.moveTo(d.x,d.y);x.lineTo(d.x-wind*d.l/12,d.y+d.l);x.stroke();d.x-=wind*d.v/12;d.y+=d.v;if(d.y>H+20||d.x<-80){D[i]=mk(false);}}requestAnimationFrame(frame);}
addEventListener('resize',size);document.addEventListener('visibilitychange',function(){on=!document.hidden;if(on)frame();});size();frame();})();
</script>""" if STORM else ''
BOLT = '<svg viewBox="0 0 24 24"><path d="M13 2 4 14h6l-1 8 9-12h-6z"/></svg>'
def witch_banner():
    if not STORM: return ''
    labs = ' &amp; '.join(SHORT.get(l, l).replace('SUN ', '') for l in WITCHING)
    hp = os.path.join(IMG, 'scott-hanson.jpg')
    hanson = f'<img class="hanson" src="{b64(hp, "image/jpeg")}" alt="">' if os.path.exists(hp) else BOLT
    return (f'<div class="slate"><div class="slate-in">{hanson}<div><b>IN THE<br>WITCHING HOUR</b><small>{labs} &middot; where wins become losses and losses become wins</small></div>{BOLT}</div></div>')
NIGHT_CSS = """
<style>
:root{--frost:#071A26;--frost2:#0B2536;--ink:#EAF3F8;--ink2:#9FB8C8;--line:#1F3A4C;color-scheme:dark}
body{background-image:radial-gradient(circle at 20% 0,#123a52aa 0,#0000 40%),radial-gradient(circle at 85% 100%,#0e3348aa 0,#0000 45%),linear-gradient(var(--frost),var(--frost2))}
.frost{opacity:.18}
header.top{border-bottom-color:#2b4d63}
header.top h1 .t{background:linear-gradient(180deg,#ffffff 0%,#cfe6f3 40%,#5FA8D3 100%);-webkit-background-clip:text;background-clip:text;filter:drop-shadow(0 0 14px #5FA8D366)}
.icicles path{stroke:#5FA8D3}
.tile{border-color:#0F2A3B;background:#0F2A3B;box-shadow:0 8px 22px #00000066}
.tile.confirmed{border-color:#2b4d63;box-shadow:0 0 0 1px #5FA8D366,0 8px 22px #00000066}
.tile .ribbon{background:#0F2A3Bcc;color:#9fd0ea;border-color:#5FA8D366}
.card{background:#0F2A3B;border-color:#23455A;box-shadow:0 8px 22px #00000055}
.card.confirmed{background:linear-gradient(160deg,#14374d,#0F2A3B);border-color:#2f5a73;box-shadow:0 0 0 1px #5FA8D333 inset,0 8px 22px #00000055}
.card.confirmed .num{color:#9fd0ea!important}.card.confirmed .num .chip{color:#B9C6D1}.card.confirmed:before{opacity:.25}.count span{background:#0F2A3B;border-color:#2b4d63}.count b{color:#9fd0ea}.ledger{background:#0F2A3B;border-color:#2b4d63}.rec{border-bottom-color:#2b4d63}.recap{border-top-color:#2b4d63}
.more{background:#0b1a24}.tiles .t{background:#14293a;border-color:#2b4d63}.tiles .t b{color:#eaf3f8}
.card.confirmed:before{background:radial-gradient(circle at 0 0,#5FA8D344 0,#0000 30%),radial-gradient(circle at 100% 100%,#5FA8D333 0,#0000 32%)}
.card.confirmed:after{background:linear-gradient(100deg,#ffffff00,#ffffff33,#ffffff00)}
.who .own{border-color:#0F2A3B;box-shadow:0 0 0 1px #2f5a73}.who .pl{background:#0F2A3B;box-shadow:0 0 0 1px #2f5a73}.who .pl.empty{border-color:#2f5a73}
.pos{background:#1F3A4C;color:#cfe6f3}
.radar{box-shadow:0 0 0 3px #0F2A3B,0 0 18px #5FA8D366}
.key i{background:#0F2A3B}
h2{opacity:.95}
</style>""" if NIGHT else ""
KEY = f'<div class="key"><span><i style="background:#1B4F72"><img src="{ICE}" alt=""></i>Iced</span><span><i style="background:#8E1B5E">{tier_icon("injury", 12)}</i>Injury</span><span><i style="background:#B3261E">{tier_icon("warning", 12)}</i>Warning, 4th</span><span><i style="background:#C9601E">{tier_icon("watch", 12)}</i>Watch, 3rd</span><span><i style="background:#C9901E">{tier_icon("adv", 12)}</i>Advisory, 2nd</span><span><i style="background:#2C7A8C">{tier_icon("outlook", 12)}</i>Outlook, late 1st</span></div>'
import time as _tm
def _ts(e):
    try: return int(_tm.mktime(datetime.datetime.strptime(e['time'], '%Y-%m-%d %H:%M').timetuple()) * 1000)
    except Exception: return 0
_lastkind = {}
for e in log: _lastkind[e['id']] = e['kind']
_recent = [e for e in log if e['kind'] in ('confirmed', 'warning', 'injury', 'averted') and _ts(e) > (_t.time() - 3600) * 1000
           and _lastkind.get(e['id']) != 'cleared'
           and not (e['kind'] == 'confirmed' and (str(e.get('game', '')).startswith(('BYE', 'EMPTY')) or str(e['id']).startswith('empty-')))]
_ev_out = [{'k': f"{e['id']}|{e['kind']}|{e['time']}", 'ts': _ts(e), 'kind': e['kind'], 'id': e['id'], 'owner': e['owner'], 'player': e['player'], 'pos': e.get('pos', ''),
            'pts': e.get('pts', 0), 'game': re.sub(r'&middot;', '\u00b7', str(e.get('game', ''))), 'low': e.get('low'), 'low_at': e.get('low_at')} for e in _recent]
RADAR = {'week': W, 'built': int(_t.time() * 1000), 'events': _ev_out,
         'owners': {e['owner']: owner_img(e['owner']) for e in _recent},
         'heads': {e['id']: headshot(e['id'], e.get('pos', '')) for e in _recent if not str(e['id']).startswith('empty-')},
         'colors': {'warning': TIER['warning'][0], 'injury': TIER['injury'][0], 'averted': '#2E7D4F', 'confirmed': TIER['confirmed'][0]},
         'icons': {k: ICONS[k] for k in ('warning', 'injury', 'safe')}}
FX_CSS = open(os.path.join(HERE, 'radar_fx.css')).read()
FX = ('<script>window.RADAR=' + json.dumps(RADAR, separators=(',', ':')).replace('</', '<\\/') + '</script><script>' + open(os.path.join(HERE, 'radar_fx.js')).read() + '</script>')
QUIET = f'<script>try{{if(sessionStorage.getItem("radar:snap:w{W}"))document.documentElement.classList.add("quiet")}}catch(e){{}}</script>'

# ---------------- Ices owed: proof due, from data/ice_due.json ----------------
def due_strip():
    try:
        import sys as _s; _s.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import icedue as _ice
        _d = _ice.escalate()   # the clock: a blown deadline becomes a penalty Ice right here, every tick
    except Exception: return ''
    now_ms = _t.time() * 1000
    rows = [d for d in _d if not d.get('done') and (int(d.get('stage', 0)) or int(d['due_ms']) > now_ms - 86400 * 1000)]   # upcoming, or a penalty clock still running
    if not rows: return ''
    rows.sort(key=lambda d: d['due_ms'])
    def _lab(d):
        st = int(d.get('stage', 0))
        if st >= 3: return 'VOTE TO REMOVE', True
        if int(d['due_ms']) <= now_ms: return 'OVERDUE', True
        return ('ICE DUE', 'OWES 2', 'OWES 4')[st], st > 0
    def _when(d):
        st = int(d.get('stage', 0))
        if st >= 3: return f'{d["owner"]} blew three clocks. The league votes.'
        return (f'penalty clock, {d["due"]}' if st else d['due'])
    items = ''.join((lambda lab, late: f'<span class="dueline{" late" if late else ""}" data-due="{int(d["due_ms"])}" data-stage="{int(d.get("stage", 0))}"><em>{lab}</em><b>{d["owner"]}</b><i>{_when(d)}</i><u>--</u></span>')(*_lab(d)) for d in rows)
    js = ('<script>(function(){var ds=document.querySelectorAll(".dueline[data-due]");if(!ds.length)return;function t(){var now=Date.now();ds.forEach(function(d){var left=+d.dataset.due-now,u=d.querySelector("u");'
          'if(d.dataset.stage>=3){u.textContent="";return}if(left<=0){u.textContent="PENALTY ICE";d.classList.add("late");d.querySelector("em").textContent="OVERDUE";return}var s=Math.floor(left/1000),h=Math.floor(s/3600),m=Math.floor(s%3600/60),sc=s%60;'
          'u.textContent=h>=24?Math.floor(h/24)+"d "+(h%24)+"h":h+"h "+("0"+m).slice(-2)+"m "+("0"+sc).slice(-2)+"s";});}t();setInterval(t,1000);})();</script>')
    return '<div class="dues">' + items + '</div>' + js
DUE_CSS = ('.dues{display:flex;flex-direction:column;gap:6px;margin:10px 0 4px}'
           '.dueline{display:flex;align-items:center;gap:8px;padding:7px 10px;border-radius:8px;background:#1B4F72;color:#fff;font-size:12px;box-shadow:0 4px 12px #0b1f2e33}'
           '.dueline em{font-style:normal;font-weight:800;font-size:9px;letter-spacing:.14em;background:#ffffff22;padding:2px 6px;border-radius:4px}'
           '.dueline b{font-weight:800}.dueline i{font-style:normal;color:#cfe3ef;flex:1}.dueline u{text-decoration:none;font-weight:800;font-variant-numeric:tabular-nums}'
           '.dueline.late{background:#B3261E}.dueline.late em{background:#ffffff33}')

html = f"""<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>Ice Radar, Week {W}</title>{QUIET}
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;600;800&display=swap">
<style>{DUE_CSS}
:root{{--frost:#EAF3F8;--frost2:#D7E8F0;--ink:#0B1F2E;--ink2:#4C6577;--line:#B9CFDB;color-scheme:light}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--frost);color:var(--ink);font-family:"Open Sans","Segoe UI",Helvetica,Arial,sans-serif;padding:0 16px 48px;
  background-image:radial-gradient(circle at 20% 10%,#ffffffcc 0,#ffffff00 40%),radial-gradient(circle at 80% 90%,#ffffffaa 0,#ffffff00 40%),linear-gradient(var(--frost),var(--frost2))}}
.wrap{{max-width:600px;margin:0 auto}}
header.top{{text-align:center;padding:34px 0 14px;border-bottom:3px double var(--ink)}}
header.top h1{{font-size:54px;font-weight:800;line-height:1;margin:0;letter-spacing:-.02em;position:relative}}
header.top h1 .t{{background:linear-gradient(180deg,#5FA8D3 0%,#1B4F72 45%,#0B1F2E 100%);-webkit-background-clip:text;background-clip:text;color:transparent;
  filter:drop-shadow(0 1px 0 #ffffff) drop-shadow(0 0 16px #9fd0eaaa)}}
header.top h1 img.bottle:first-child{{transform:rotate(-8deg)}}
.radar{{position:relative;display:inline-block;width:72px;height:72px;vertical-align:-18px;margin-left:16px;border-radius:50%;overflow:hidden;box-shadow:0 0 0 3px #ffffff,0 0 18px #5FA8D388}}
.radar svg{{width:100%;height:100%;display:block}}
.radar .sweep{{position:absolute;inset:0;border-radius:50%;background:conic-gradient(from 0deg,#5FA8D300 0deg,#5FA8D3cc 40deg,#5FA8D300 42deg);animation:sweep2 2.4s linear infinite}}
@keyframes sweep2{{to{{transform:rotate(360deg)}}}}
@media(prefers-reduced-motion:reduce){{.radar .sweep{{animation:none;opacity:.4}}}}
@media(max-width:520px){{.radar{{width:52px;height:52px;vertical-align:-12px;margin-left:10px}}}}
.frost{{position:fixed;inset:0;pointer-events:none;z-index:0;opacity:.55;
  background:radial-gradient(ellipse at 0 0,#ffffff 0,#ffffff00 38%),radial-gradient(ellipse at 100% 0,#ffffff 0,#ffffff00 38%),radial-gradient(ellipse at 50% 100%,#ffffffaa 0,#ffffff00 40%);filter:url(#frostgrain)}}
.wrap{{position:relative;z-index:1}}
.drips{{height:14px;margin-top:-2px;background:radial-gradient(circle at 10% 0,#0B1F2E 0 3px,#0000 4px),radial-gradient(circle at 37% 0,#0B1F2E 0 2px,#0000 3px),radial-gradient(circle at 63% 0,#0B1F2E 0 4px,#0000 5px),radial-gradient(circle at 88% 0,#0B1F2E 0 2px,#0000 3px);opacity:.85}}
.icewrap{{position:relative;height:56px;margin-top:-1px;overflow:visible}}
.icicles{{width:100%;height:56px;display:block;transform-origin:top;animation:grow 1.65s cubic-bezier(.2,.8,.2,1) both;animation-delay:150ms;filter:drop-shadow(0 2px 2px #0b1f2e22)}}
@keyframes grow{{from{{transform:scaleY(0)}}to{{transform:scaleY(1)}}}}
.drop{{position:absolute;width:5px;height:7px;border-radius:50% 50% 60% 60%;background:#8fc3e3;opacity:0;animation:fall 5s ease-in infinite;animation-delay:3s}}
@keyframes fall{{0%{{opacity:0;transform:translateY(0)}}8%{{opacity:.9}}30%{{opacity:.9;transform:translateY(58px)}}34%{{opacity:0;transform:translateY(62px)}}100%{{opacity:0}}}}
@media(prefers-reduced-motion:reduce){{.icicles{{animation:none}}.drop{{display:none}}}}
@keyframes rise{{from{{opacity:0;transform:translateY(18px)}}to{{opacity:1;transform:none}}}}
@keyframes slide{{from{{opacity:0;transform:translateX(-26px)}}to{{opacity:1;transform:none}}}}
@keyframes stamp{{0%{{transform:scale(1.8);opacity:0}}60%{{transform:scale(.94);opacity:1}}100%{{transform:scale(1)}}}}
@keyframes shake{{0%,100%{{transform:none}}20%{{transform:translateX(-4px)}}40%{{transform:translateX(4px)}}60%{{transform:translateX(-3px)}}80%{{transform:translateX(3px)}}}}
@keyframes throb{{0%,100%{{box-shadow:0 0 0 0 #B3261E66}}50%{{box-shadow:0 0 0 10px #B3261E00}}}}
@keyframes sweep{{from{{left:-60%}}to{{left:120%}}}}
.board .tile{{animation:rise 1s cubic-bezier(.2,.8,.2,1) both;animation-delay:calc(380ms + var(--i) * 315ms)}}
.card{{animation:slide .85s cubic-bezier(.2,.8,.2,1) both;animation-delay:calc(1800ms + var(--i) * 390ms);position:relative;overflow:hidden}}
.tile .ribbon{{animation:stamp .7s cubic-bezier(.2,.9,.3,1.3) both;animation-delay:calc(380ms + var(--i) * 315ms + 975ms)}}
.card.neg .num{{animation:shake .55s ease both;animation-delay:calc(1800ms + var(--i) * 390ms + 900ms)}}
.card.warning .tier{{animation:throb 1.6s ease-out infinite}}
.card.confirmed:after{{content:"";position:absolute;top:0;bottom:0;left:-60%;width:40%;background:linear-gradient(100deg,#ffffff00,#ffffffcc,#ffffff00);transform:skewX(-18deg);animation:sweep 1.35s ease-out both;animation-delay:calc(1800ms + var(--i) * 390ms + 750ms);pointer-events:none}}
@media(prefers-reduced-motion:reduce){{.board .tile,.card,.tile .ribbon,.card.neg .num,.card.warning .tier,.card.confirmed:after{{animation:none!important}}}}
header.top .sub{{font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--ink2);margin-top:10px;font-weight:600}}
.status{{text-align:center;font-size:22px;font-weight:800;margin:20px 0 14px;color:{'#B3261E' if n_w else '#1B4F72' if n_c else '#2C7A8C'}}}
.board{{display:flex;flex-wrap:wrap;justify-content:center;gap:12px;margin-top:22px;--cols:{COLS}}}
.board .tile{{flex:0 0 calc((100% - (var(--cols) - 1) * 12px) / var(--cols));max-width:200px}}
header.top h1 img.bottle{{height:72px;width:auto;vertical-align:-18px;margin:0 14px;filter:drop-shadow(0 3px 6px #0b1f2e33)}}
.tile{{position:relative;aspect-ratio:1;border-radius:12px;overflow:hidden;border:4px solid #ffffff;box-shadow:0 6px 18px #0b1f2e14;background:#fff}}
.tile img.face{{width:100%;height:100%;object-fit:cover;display:block}}
.tile .tname{{position:absolute;left:0;right:0;bottom:0;padding:22px 8px 6px;font-weight:800;font-size:14px;color:#fff;background:linear-gradient(#0000,#000c);text-shadow:0 1px 2px #000}}
.tile.injury{{border-color:#8E1B5E;box-shadow:0 0 0 3px #8E1B5E33,0 6px 18px #0b1f2e14}}.tile.outlook{{border-color:#2C7A8C}}.tile.adv{{border-color:#C9901E}}.tile.watch{{border-color:#C9601E}}.tile.warning{{border-color:#B3261E;box-shadow:0 0 0 3px #B3261E33,0 6px 18px #0b1f2e14}}
.tile.confirmed{{border-color:#cfe6f4;box-shadow:0 0 0 1px #9fc4dd,0 6px 18px #0b1f2e14}}.tile.confirmed img.face{{filter:saturate(.3) brightness(1.08) blur(.7px)}}
.tile.confirmed:after{{content:"";position:absolute;inset:0;z-index:1;pointer-events:none;
  background:radial-gradient(circle at 0 0,#ffffff 0,#ffffffd0 18%,#ffffff00 48%),radial-gradient(circle at 100% 0,#ffffff 0,#ffffffb0 14%,#ffffff00 42%),
  radial-gradient(circle at 100% 100%,#ffffff 0,#ffffffc8 16%,#ffffff00 46%),radial-gradient(circle at 0 100%,#ffffff 0,#ffffffa0 12%,#ffffff00 40%),
  linear-gradient(160deg,#eaf3f866,#9fc4dd55)}}
.tile.confirmed:before{{content:"";position:absolute;inset:0;z-index:1;pointer-events:none;opacity:.55;filter:url(#frostnoise);background:#fff;mix-blend-mode:screen}}
.tile .stamp{{position:absolute;top:6px;right:6px;z-index:2;display:flex;align-items:center;gap:5px;background:#1B4F72;color:#fff;border-radius:14px;padding:3px 9px 3px 6px;font-weight:800;font-size:14px}}
.tile .stamp img{{height:20px;width:auto}}
.tile .stamp.count{{font-size:15px;padding:3px 10px;border:2px solid #fff}}
.tile .stamp.who{{padding:2px;background:#fff;border:2px solid #1B4F72}}.tile .stamp.who img{{width:34px;height:34px;border-radius:50%;object-fit:cover;object-position:top}}
.tile .stamp.who .pl.empty{{width:34px;height:34px;border-radius:50%;font-size:18px}}
.tile .ribbon{{position:absolute;z-index:2;left:8px;top:8px;background:#ffffffcc;color:#1B4F72;font-weight:800;font-size:10px;letter-spacing:.22em;padding:4px 9px;border-radius:6px;border:1px solid #ffffff;box-shadow:0 2px 8px #0b1f2e22;backdrop-filter:blur(4px)}}
.key{{display:flex;justify-content:center;gap:16px;flex-wrap:wrap;font-size:11.5px;color:var(--ink2);margin:12px 0 22px;font-weight:600}}
.clear{{display:flex;align-items:center;justify-content:center;gap:10px;background:#2E7D4F;color:#fff;border-radius:10px;padding:10px 14px;margin:8px 0;font-weight:800;font-size:15px;letter-spacing:.02em;box-shadow:0 6px 18px #2e7d4f33}}
.clear svg{{width:22px;height:22px;color:#fff}}
.inplay{{margin:-2px 0 14px}}.inplay .ih{{text-align:center;font-size:10px;letter-spacing:.2em;font-weight:800;color:#2E7D4F;margin:6px 0 8px}}
.minis{{display:flex;flex-wrap:wrap;justify-content:center;gap:8px}}
.mini{{flex:0 1 150px;background:#fff;border:2px solid #2E7D4F55;border-radius:10px;padding:8px 10px;text-align:center;box-shadow:0 4px 12px #0b1f2e0c}}
.mini .mo{{font-size:10px;letter-spacing:.14em;text-transform:uppercase;font-weight:800;color:#2E7D4F}}
.mini .mp{{font-size:12.5px;font-weight:700;line-height:1.2;margin-top:2px}}
.mini .mn{{font-size:24px;font-weight:800;line-height:1.1;margin-top:4px;font-variant-numeric:tabular-nums}}
.mini .mh{{font-size:10px;color:var(--ink2);font-weight:600;margin-top:3px}}
@media(max-width:520px){{.mini{{flex-basis:calc(50% - 4px)}}}}
.key i{{display:inline-flex;align-items:center;justify-content:center;width:18px;height:18px;border-radius:4px;vertical-align:-4px;margin-right:5px}}.key i img{{height:14px}}
h2{{font-size:12px;letter-spacing:.14em;text-transform:uppercase;margin:22px 0 8px;font-weight:800}}
.card.confirmed{{background:linear-gradient(160deg,#fbfdfe,#e9f3f9);box-shadow:0 8px 24px #0b1f2e10}}
.card.confirmed:before{{content:"";position:absolute;inset:0;pointer-events:none;background:radial-gradient(circle at 0 0,#ffffff 0,#ffffff00 30%),radial-gradient(circle at 100% 100%,#ffffff88 0,#ffffff00 18%)}}
.card{{display:grid;grid-template-columns:60px 1fr 1fr auto;gap:12px;align-items:stretch;background:#fff;border:2px solid var(--tc,var(--line));border-radius:12px;padding:0 14px 0 0;margin:8px 0;box-shadow:0 6px 18px #0b1f2e10;overflow:hidden}}
.card>.who,.card>.num{{align-self:center;padding:10px 0}}
.who{{display:flex;align-items:center;gap:10px;min-width:0}}.who b{{font-size:17px;font-weight:800;line-height:1.1}}.who span{{font-size:13px;font-weight:600;line-height:1.2}}
.who .own{{width:52px;height:52px;border-radius:50%;object-fit:cover;border:2px solid #fff;box-shadow:0 0 0 1px var(--line);flex:none}}
.who .pl{{width:46px;height:46px;border-radius:50%;object-fit:cover;object-position:top;background:#fff;box-shadow:0 0 0 1px var(--line);flex:none}}
.who span{{display:flex;flex-direction:column;align-items:flex-start;gap:3px}}.who .pos{{margin:0}}
.who .stat{{font-style:normal;font-size:11px;font-weight:400;color:var(--ink2);line-height:1.3}}
.who .pl.empty{{display:inline-flex;align-items:center;justify-content:center;font-size:22px;color:var(--ink2);border:2px dashed var(--line)}}
.off{{text-align:center;padding:60px 20px 30px}}
.nextw{{text-align:center;margin:22px 0 6px}}.nextw .nl{{font-size:10px;letter-spacing:.2em;text-transform:uppercase;font-weight:800;color:var(--ink2)}}.nextw .nb{{font-size:16px;font-weight:800;letter-spacing:.06em;margin-top:4px}}.nextw .count{{margin-top:12px}}
.recap{{margin-top:34px;padding-top:22px;border-top:3px double var(--ink)}}
.recap .rt{{text-align:center;font-size:22px;font-weight:800;letter-spacing:-.01em}}.recap .rs{{text-align:center;font-size:11px;letter-spacing:.16em;text-transform:uppercase;font-weight:800;color:var(--ink2);margin-top:4px}}
.recap .board{{margin-top:18px}}.recap .board .tile{{max-width:150px}}
.ledger{{margin-top:18px;background:#fff;border:1px solid var(--line);border-radius:12px;overflow:hidden;box-shadow:0 6px 18px #0b1f2e10}}
.rec{{display:flex;align-items:center;gap:10px;padding:9px 12px;border-left:5px solid var(--tc);border-bottom:1px solid var(--line);font-size:13px}}.rec:last-child{{border-bottom:0}}
.rec .own{{width:30px;height:30px;border-radius:50%;object-fit:cover;flex:none}}.rec b{{flex:0 0 64px;font-weight:800}}
.rec .pl{{width:28px;height:28px;border-radius:50%;object-fit:cover;object-position:top;flex:none;background:#fff;box-shadow:0 0 0 1px var(--line)}}.rec .pl.empty{{display:inline-flex;align-items:center;justify-content:center;font-size:16px;color:var(--ink2);border:2px dashed var(--line)}}
.rec .rp{{flex:1;min-width:0;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.rec .rw{{font-size:9px;letter-spacing:.12em;font-weight:800;color:var(--ink2);flex:none}}.rec .rn{{font-weight:800;font-variant-numeric:tabular-nums;color:var(--tc);flex:0 0 52px;text-align:right}}
.rec .rk{{font-size:8.5px;letter-spacing:.14em;font-weight:800;color:#fff;background:var(--tc);padding:3px 6px;border-radius:4px;flex:none}}
@media(max-width:520px){{.rec{{gap:7px;padding:8px 8px;font-size:12px}}.rec b{{flex-basis:50px}}.rec .rw{{display:none}}.rec .rn{{flex-basis:44px}}}}
.count{{display:flex;justify-content:center;gap:10px;margin-top:26px}}.count span{{display:flex;flex-direction:column;align-items:center;min-width:72px;background:#fff;border:2px solid var(--line);border-radius:12px;padding:12px 8px 8px;box-shadow:0 6px 18px #0b1f2e10}}
.count b{{font-size:34px;font-weight:800;line-height:1;font-variant-numeric:tabular-nums;color:#1B4F72}}.count i{{font-style:normal;font-size:9.5px;letter-spacing:.16em;text-transform:uppercase;font-weight:800;color:var(--ink2);margin-top:6px}}
@media(max-width:520px){{.count span{{min-width:0;flex:1;padding:10px 4px 6px}}.count b{{font-size:26px}}}}.off .big{{font-size:34px;font-weight:800;line-height:1.1}}.off .when{{font-size:14px;color:var(--ink2);margin-top:12px;font-weight:600}}
.tier{{width:60px;align-self:stretch;border-radius:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;color:#fff;font-size:9px;font-weight:800;letter-spacing:.1em;text-transform:uppercase}}
.tier .btl{{width:14px;height:24px;fill:#fff}}
.people{{position:relative;width:74px;height:60px}}.people .own{{width:58px;height:58px;border-radius:50%;object-fit:cover;border:2px solid #fff;box-shadow:0 0 0 1px var(--line)}}
.people .pl{{position:absolute;right:0;bottom:-2px;width:32px;height:32px;border-radius:50%;object-fit:cover;object-position:top;border:2px solid #fff;background:#fff;box-shadow:0 0 0 1px var(--line)}}
.names b{{display:block;font-size:17px;font-weight:800;line-height:1.1}}.names span{{font-size:12.5px;color:var(--ink2)}}
.pos{{font-style:normal;font-size:9px;font-weight:800;letter-spacing:.08em;background:var(--frost2);padding:1px 5px;border-radius:3px;margin-left:3px}}
.num{{font-size:30px;font-weight:800;text-align:right;line-height:1;font-variant-numeric:tabular-nums;position:relative;z-index:1}}
.card{{cursor:pointer;overflow:hidden;overflow:clip}}.num .chip.tap{{color:var(--ink2);opacity:.7;font-size:9px;margin-top:5px}}.card.open .num .chip.tap{{opacity:1}}
.more{{display:none;grid-column:1/-1;border-top:2px solid var(--tc,var(--line));padding:12px 14px 14px;position:relative;z-index:1;background:#f4f9fc}}
.card.open .more{{display:block}}
.tiles{{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}}
.num .chip.big{{font-size:11px;font-weight:800;color:var(--tc,var(--ink2))}}
.tiles .t{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:10px 10px 8px;text-align:center;box-shadow:0 2px 8px #0b1f2e0a}}
.tiles .t b{{display:block;font-size:26px;font-weight:800;line-height:1;font-variant-numeric:tabular-nums;color:var(--tc,var(--ink))}}
.tiles .t.how b{{font-size:14px;line-height:1.3;color:var(--tc,var(--ink))}}
.tiles .t i{{display:block;font-style:normal;font-size:9.5px;letter-spacing:.12em;text-transform:uppercase;font-weight:800;color:var(--ink2);margin-bottom:7px}}
.ln{{margin-top:10px;font-size:14px;font-weight:700;line-height:1.35}}
.path{{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px;align-items:center}}
.path .st{{display:inline-flex;flex-direction:column;align-items:center;background:var(--sc);color:#fff;border-radius:8px;padding:5px 10px;font-size:11px;font-weight:800;letter-spacing:.04em;line-height:1.1}}
.path .st i{{font-style:normal;font-size:9px;font-weight:600;opacity:.85;margin-top:2px}}
.path .st+.st:before{{content:"";}}
.path .st:not(:first-child){{margin-left:12px;position:relative}}.path .st:not(:first-child):after{{content:"\25B8";position:absolute;left:-13px;top:50%;transform:translateY(-50%);color:var(--ink2);font-size:12px}}
@media(max-width:520px){{.tiles{{grid-template-columns:1fr 1fr;gap:6px}}.tiles .t{{padding:8px 4px 6px}}.tiles .t b{{font-size:20px}}.tiles .t.how b{{font-size:12px}}.tiles .t i{{font-size:8px;letter-spacing:.06em}}.ln{{font-size:12.5px}}}}
.num .chip{{display:block;font-size:10px;letter-spacing:.14em;color:var(--ink2);margin-top:4px}}.num .chip.was{{color:#2E7D4F;margin-top:2px}}
.hurt{{display:inline-flex;align-items:center;gap:6px;margin-top:4px;font-style:normal;font-size:11px;font-weight:700;letter-spacing:.02em;color:#fff;background:#8E1B5E;border-radius:5px;padding:3px 8px 3px 4px}}.hurt svg{{flex:none}}
.foot{{text-align:center;font-size:12px;color:var(--ink2);margin-top:34px;line-height:1.9}}.back{{text-align:center;margin:28px 0 0;font-size:12px;letter-spacing:.08em;text-transform:uppercase}}.back a{{color:inherit;opacity:.8;text-decoration:none;border-bottom:1px solid currentColor}}
@media(min-width:521px) and (max-width:900px){{.wrap{{max-width:640px}}}}
@media(max-width:520px){{header.top h1{{font-size:42px}}
.card{{grid-template-columns:40px minmax(0,1fr) minmax(0,1.25fr) auto;gap:8px;padding:0 10px 0 0;margin:6px 0}}
.card>.tier{{width:40px;font-size:6.5px;gap:2px;letter-spacing:.06em}}.card>.tier svg{{width:16px!important;height:16px!important}}.card>.tier img{{height:24px!important}}
.who{{flex-direction:column;align-items:flex-start;gap:4px}}.who .own{{width:30px;height:30px;border-width:1px}}.who .pl{{width:30px;height:30px}}
.who b{{font-size:13px;line-height:1.15}}.who span{{font-size:11.5px;line-height:1.2;flex-direction:column;align-items:flex-start;gap:2px}}.who .stat{{font-size:10px}}
.card>.num{{font-size:18px}}.num .chip{{font-size:8.5px;letter-spacing:.06em}}.num .chip.big{{font-size:9.5px;white-space:normal;max-width:78px;line-height:1.3}}.board{{gap:8px;--cols:{min(COLS, 3)}}}.board .tile{{flex-basis:calc((100% - (var(--cols) - 1) * 8px) / var(--cols))}}}}
</style>{NIGHT_CSS}{STORM_CSS}<style>{FX_CSS}</style>
<svg width="0" height="0" style="position:absolute"><filter id="frostnoise"><feTurbulence type="fractalNoise" baseFrequency="1.4" numOctaves="2" stitchTiles="stitch"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .9 0"/></filter><filter id="frostgrain"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="3" stitchTiles="stitch"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .6 0"/><feComposite in2="SourceGraphic" operator="in"/></filter></svg>
<div class="frost"></div>
<script>document.addEventListener('click',function(e){{if(e.target.closest('.chip.share'))return;var c=e.target.closest('.card');if(!c||!c.querySelector('.more'))return;c.classList.toggle('open');var t=c.querySelector('.chip.tap');if(t)t.innerHTML=c.classList.contains('open')?'less &#9652;':'more &#9662;';}});</script>
<div class="wrap">
<header class="top"><h1><img class="bottle" src="{ICE}" alt=""><span class="t">ICE RADAR</span>{radar}</h1><div class="sub">Blood, Sweat &amp; Mini Beers &middot; Week {W} &middot; {now.strftime("%A %-I:%M %p")} &middot; updates every 2 minutes during games{' &middot; WITCHING HOUR' if STORM else ''}</div></header>
{due_strip()}<div class="icewrap">{ICICLES}</div>{scope_html() if LIVE else ''}
{next_window()}
{'<div class="board">' + board + '</div>' if LIVE else ''}
{'' if not LIVE else KEY}
{witch_banner()}
{''.join(f'<div class="clear"><svg viewBox="0 0 24 24">{ICONS["safe"]}</svg>ALL CLEAR {lab.upper()}</div>' + inplay_line(lab) for lab in all_clear) if LIVE else ''}
{off_screen() if not LIVE else groups if groups else '<div class="card"><div class="tier" style="background:#2C7A8C">' + BTL + '<span>Clear</span></div><div class="names" style="grid-column:2/5"><b>Nobody yet</b><span>No starter has finished at zero or below.</span></div></div>'}
<p class="back"><a href="index.html">&larr; Back to the front page</a></p>
</div>{COUNT_JS}{FX}"""
if not SIM: json.dump({'week': W, 'over': week_over, 'live': LIVE, 'in_play': IN_PLAY, 'confirmed': len(confirmed), 'warnings': len(warning), 'averted': len(safe), 'witching': WITCHING, 'all_clear': all_clear,
           'next': (window_of(NEXT_KICK) if NEXT_KICK else None), 'next_ms': (int(NEXT_KICK['start_time']) if NEXT_KICK else None),
           'next_when': (datetime.datetime.fromtimestamp(int(NEXT_KICK['start_time']) / 1000).strftime('%A %-I:%M %p') if NEXT_KICK else None),
           'back_on_ms': (None if LIVE else int(next_on().timestamp() * 1000)), 'built': now.strftime('%A %-I:%M %p')},
          open(os.path.join(ROOT, 'data', 'radar_status.json'), 'w'))
# the look (2026-11-16): the page above is built exactly as before, then repainted by build/radarlook.py. Remove these lines to go back.
try:
    if os.environ.get('MBM_RADAR_OLD'): raise RuntimeError('old look asked for')
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import radarlook as _look
    html = _look.apply(html, W, list(OWNERS.values()), confirmed, injury, warning, watch, adv, outlook, IN_PLAY,
                       (datetime.datetime.fromtimestamp(int(NEXT_KICK['start_time']) / 1000).strftime('%A at %-I:%M %p') if NEXT_KICK else None), now.strftime("%A %-I:%M %p"), over=week_over)
except Exception as _e: print('radarlook skipped:', _e)
out = os.path.join(ROOT, 'issues', f'iceradar-week{W}.html') if not SIM else '/tmp/radar-sim/radar.html'
import hashlib
fp = hashlib.md5(re.sub(r'"built":\d+', '', re.sub(r'data-built="\d+"', '', html.replace(now.strftime("%A %-I:%M %p"), ''))).encode()).hexdigest()   # the clock and the build stamp change every run; neither is news
# --check is for the scheduled runs: compare against what was last published and remember this build as published.
# A manual build never touches the fingerprint, so it cannot make a scheduled run think its own changes are already live.
if '--check' in sys.argv:
    changed = fp != state.get('fingerprint')
    state['fingerprint'] = fp
else:
    changed = True
json.dump(state, open(STATE, 'w'))
open(out, 'w').write(html)
print(f'\nwrote {out}'); print('CHANGED' if changed else 'UNCHANGED')
