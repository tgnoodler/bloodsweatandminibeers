# ---------------- owner trading cards ----------------
# Runs inside gen3.py (exec'd at the end), so it shares its data and helpers: S, AT, OWNERS, OWNER_IMG, hs, american,
# all_ices, wall_photo, b64, slug. One real card per owner: a front and a back, tap to flip, sized to fit one phone screen.
# Under the card, only what exists nowhere else on the site: rivals and the Ice file. Everything else links out.
import ast as _ast

_DISPLAY = _ast.literal_eval(re.search(r'DISPLAY = (\{.*?\})', open(os.path.join(HERE, 'season.py')).read(), re.S).group(1))
_TEAM = {}
for _u in json.load(open(os.path.join(ROOT, 'data', 'raw', 'users.json'))):
    _TEAM[_DISPLAY.get(_u['display_name'], _u['display_name'])] = (_u.get('metadata') or {}).get('team_name') or ''
_NAMES = sorted(OWNERS)
# each owner wears their college team: card color, the text that sits on it, and a dark ink for type on the cream card back
_SCHOOL = {'Mizzou': ('#F1B82D', '#000000', '#000000'), 'Illinois': ('#E84A27', '#FFFFFF', '#13294B'), 'Nebraska': ('#E41C38', '#FFFFFF', '#C1001F'),
           'Indiana': ('#990000', '#FFFFFF', '#990000'), 'Iowa': ('#FFCD00', '#000000', '#000000'), 'Kansas': ('#0051BA', '#FFFFFF', '#0051BA'),
           'Penn State': ('#041E42', '#FFFFFF', '#041E42'), 'Oklahoma State': ('#FF7300', '#000000', '#000000')}
_FAV = {'Brad': 'Mizzou', 'Hayden': 'Illinois', 'John T': 'Mizzou', 'Pelan': 'Nebraska', 'Will': 'Indiana', 'Tanner': 'Iowa',
        'Ian': 'Iowa', 'PJ': 'Iowa', 'Craig': 'Kansas', 'Sko': 'Penn State', 'Ethan': 'Kansas', 'Ty': 'Oklahoma State'}
_LOGO_FILE = {'Mizzou': 'mizzou', 'Iowa': 'iowa', 'Kansas': 'kansas', 'Illinois': 'illinois', 'Nebraska': 'nebraska', 'Indiana': 'indiana', 'Penn State': 'pennstate', 'Oklahoma State': 'okstate'}
def _colors(o): return _SCHOOL.get(_FAV.get(o), ('#444444', '#FFFFFF', '#333333'))
def _logo(o):
    base = _LOGO_FILE.get(_FAV.get(o))
    for ext, mime in (('png', 'image/png'), ('svg', 'image/svg+xml'), ('webp', 'image/webp')):
        f = os.path.join(IMG, 'logos', f'{base}.{ext}') if base else ''
        if f and os.path.exists(f): return b64(f, mime)
    return ''
_EZ = json.load(open(os.path.join(ROOT, 'data', 'endzone_records.json')))
_EZ_SEASON = dict(_EZ.get('season_by', []))
_DS = json.load(open(os.path.join(ROOT, 'data', 'draft_status.json')))
_ICES = all_ices()
def _ord(n): return f'{n}{"th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")}'
def _pct(wl): return wl[0] / max(1, wl[0] + wl[1])


import statistics

# ================= career stats, one pass over every regular-season game since the league began =================
_SLOTS = S['league']['slots']
def _ppos(pid): return 'DEF' if not str(pid).isdigit() else (_PJ.get(pid, {}).get('position') or '?')
def _best(players):
    """Best possible lineup from (pid, pos, pts) rows under the league's slots. Greedy is optimal: FLEX is a superset."""
    pool = sorted(players, key=lambda x: -x[2]); used = set(); tot = 0.0
    for sl in _SLOTS:
        if sl in ('BN', 'FLEX'): continue
        pick = next((x for x in pool if x[1] == sl and x[0] not in used), None)
        if pick: used.add(pick[0]); tot += pick[2]
    for sl in _SLOTS:
        if sl != 'FLEX': continue
        pick = next((x for x in pool if x[1] in ('RB', 'WR', 'TE') and x[0] not in used), None)
        if pick: used.add(pick[0]); tot += pick[2]
    return tot
_GM = []   # one row per owner per week: season, week, owner, pts, opp, opp_pts, starters, bench
for _g in json.load(open(os.path.join(ROOT, 'data', 'raw', 'history', 'allgames.json'))):
    if _g.get('playoff'): continue
    _st = [(p, _ppos(p), _g['pp'].get(p, 0) or 0) for p in _g['starters'] if p and p != '0']
    _bn = [(p, _ppos(p), v or 0) for p, v in _g['pp'].items() if p not in _g['starters']]
    _GM.append({'sn': str(_g['season']), 'wk': _g['week'], 'o': _g['owner'], 'pts': _g['pts'], 'opp': _g['opp'], 'opp_pts': _g['opp_pts'], 'st': _st, 'bn': _bn})
for _wk in S['weeks']:
    for _o, _t in _wk['teams'].items():
        _GM.append({'sn': str(CUR), 'wk': _wk['week'], 'o': _o, 'pts': _t['pts'], 'opp': _t['opp'], 'opp_pts': _t['opp_pts'],
                    'st': [(x['id'], x['pos'], x['pts']) for x in _t['starters']], 'bn': [(x['id'], x['pos'], x['pts']) for x in _t['bench']]})
_BYWK = {}
for _r in _GM: _BYWK.setdefault((_r['sn'], _r['wk']), []).append(_r)
for _rows in _BYWK.values():
    _sc = sorted((r['pts'] for r in _rows), reverse=True)
    for r in _rows:
        r['rank'] = _sc.index(r['pts']) + 1; r['n'] = len(_rows)
        r['apw'] = sum(1 for x in _rows if x is not r and r['pts'] > x['pts']); r['apl'] = len(_rows) - 1 - r['apw']
        r['best'] = max(_best(r['st'] + r['bn']), r['pts']); r['win'] = r['pts'] > r['opp_pts']
_LG_AVG = statistics.mean(r['pts'] for r in _GM) if _GM else 0
def _sd(xs): return statistics.pstdev(xs) if len(xs) > 1 else 0
_POSS = ['QB', 'RB', 'WR', 'TE', 'K', 'DEF']

def _career(o):
    g = sorted((r for r in _GM if r['o'] == o), key=lambda r: (r['sn'], r['wk'])); n = len(g) or 1
    pts = [r['pts'] for r in g]; w = sum(r['win'] for r in g); apw = sum(r['apw'] for r in g); apl = sum(r['apl'] for r in g)
    exp_w = n * apw / max(1, apw + apl)
    close = [r for r in g if abs(r['pts'] - r['opp_pts']) <= 5]
    half = lambda r: r['wk'] <= 7
    by_pos = {p: sum(x[2] for r in g for x in r['st'] if x[1] == p) for p in _POSS}; tot_pos = sum(by_pos.values()) or 1
    starts = {}
    for r in g:
        for pid, pos, v in r['st']:
            s = starts.setdefault(pid, [0, 0.0, pos]); s[0] += 1; s[1] += v
    nfl = {}
    for pid, (k, v, pos) in starts.items():
        t = pid if pos == 'DEF' else (_PJ.get(pid, {}).get('team') or None)
        if t: nfl[t] = nfl.get(t, 0) + k
    self_inf = [r for r in g if not r['win'] and r['best'] > r['opp_pts']]
    worst_bench = max(g, key=lambda r: r['best'] - r['pts']) if g else None
    seasons = {}
    for r in g:
        s = seasons.setdefault(r['sn'], {'w': 0, 'n': 0, 'apw': 0, 'apl': 0}); s['w'] += r['win']; s['n'] += 1; s['apw'] += r['apw']; s['apl'] += r['apl']
    wins = [r for r in g if r['win']]; losses = [r for r in g if not r['win']]
    return {'g': g, 'n': n, 'avg': statistics.mean(pts) if pts else 0, 'sd': _sd(pts), 'hi': max(g, key=lambda r: r['pts']) if g else None, 'lo': min(g, key=lambda r: r['pts']) if g else None,
            'w': w, 'l': n - w, 'apw': apw, 'apl': apl, 'exp_w': exp_w, 'luck': w - exp_w,
            'boom': sum(1 for r in g if r['rank'] <= 3), 'bust': sum(1 for r in g if r['rank'] > r['n'] - 3), 'top': sum(1 for r in g if r['rank'] == 1), 'low': sum(1 for r in g if r['rank'] == r['n']),
            'eff': 100 * sum(pts) / max(1, sum(r['best'] for r in g)), 'left': sum(r['best'] - r['pts'] for r in g), 'self': self_inf, 'worst_bench': worst_bench,
            'close_w': sum(r['win'] for r in close), 'close_l': len(close) - sum(r['win'] for r in close),
            'bigwin': max(wins, key=lambda r: r['pts'] - r['opp_pts']) if wins else None, 'bigloss': min(losses, key=lambda r: r['pts'] - r['opp_pts']) if losses else None,
            'h1': (sum(r['win'] for r in g if half(r)), sum(1 for r in g if half(r))), 'h2': (sum(r['win'] for r in g if not half(r)), sum(1 for r in g if not half(r))),
            'pos_share': {p: 100 * by_pos[p] / tot_pos for p in _POSS}, 'starts': sorted(starts.items(), key=lambda kv: (-kv[1][0], -kv[1][1]))[:5],
            'nfl': sorted(nfl.items(), key=lambda kv: -kv[1])[:3], 'nfl_total': sum(nfl.values()) or 1, 'seasons': seasons}
_CAR = {o: _career(o) for o in OWNERS}
_LG_POS = {p: statistics.mean(_CAR[o]['pos_share'][p] for o in OWNERS) for p in _POSS}

# ---- this season's wire and wallet ----
def _wallet(o):
    claims = [c for c in S.get('wire', []) if c['owner'] == o]
    pend = [c for c in S.get('next_waivers', []) if c['owner'] == o and c['status'] == 'complete']
    free = [c for wk in S['weeks'] for c in wk['free_pickups'] if c['owner'] == o and c['status'] == 'complete']
    spent = sum(c['bid'] for c in claims + pend)
    wire_pts = sum(c['pts_started'] for c in claims) + sum(c['pts'] for c in free if c.get('started'))
    picks = [r for r in AU['rows'] if r['owner'] == o]
    by_pos = {}
    for r in picks: by_pos[r['pos']] = by_pos.get(r['pos'], 0) + r['price']
    skill = sorted(picks, key=lambda r: -r['surplus'])
    return {'moves': len(claims) + len(pend) + len(free), 'claims': len(claims) + len(pend), 'free': len(free), 'spent': spent, 'left': FAAB - spent, 'wire_pts': wire_pts,
            'draft_by_pos': by_pos, 'draft_total': sum(by_pos.values()) or 1, 'surplus': sum(r['surplus'] for r in skill), 'best': skill[0] if skill else None, 'worst': skill[-1] if skill else None,
            'top_pick': max(picks, key=lambda r: r['price']) if picks else None}
_WAL = {o: _wallet(o) for o in OWNERS}


# ---- the wire and the auction over the whole life of the league (past seasons pulled from Sleeper once and cached) ----
_HRAW = json.load(open(os.path.join(ROOT, 'data', 'raw', 'history.json')))
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location('valuemodel', os.path.join(ROOT, 'build', 'valuemodel.py')); _VM = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_VM)
_CW = {o: {'moves': 0, 'spent': 0, 'wire_pts': 0.0, 'surplus': 0.0, 'buys': [], 'by_season': {}} for o in OWNERS}
def _started_after(o, sn, pid, wk):
    return sum(v for r in _GM if r['o'] == o and r['sn'] == sn and r['wk'] >= wk for p_, pos_, v in r['st'] if p_ == pid)
def _rostered_pts(o, sn, pid):
    return sum(v for r in _GM if r['o'] == o and r['sn'] == sn for p_, pos_, v in r['st'] + r['bn'] if p_ == pid)
for _h in _HRAW:
    _sn = str(_h['season'])
    _u = {x['user_id']: _DISPLAY.get(x['display_name'], x['display_name']) for x in _h['users']}
    _rid = {r['roster_id']: _u.get(r['owner_id']) for r in _h['rosters']}
    _tf = os.path.join(ROOT, 'data', 'raw', 'history', f'tx_{_sn}.json'); _df = os.path.join(ROOT, 'data', 'raw', 'history', f'draft_{_sn}.json')
    if os.path.exists(_tf):
        _seen = set()
        for _t in sorted(json.load(open(_tf)), key=lambda x: x.get('created') or 0):
            if _t.get('status') != 'complete' or _t.get('type') not in ('waiver', 'free_agent') or not _t.get('adds'): continue
            for _pid, _r in _t['adds'].items():
                _o = _rid.get(_r)
                if _o not in _CW: continue
                _CW[_o]['moves'] += 1; _CW[_o]['spent'] += int((_t.get('settings') or {}).get('waiver_bid') or 0)
                if (_o, _pid) not in _seen:
                    _seen.add((_o, _pid)); _CW[_o]['wire_pts'] += _started_after(_o, _sn, _pid, int(_t.get('leg') or 1))
    if os.path.exists(_df):
        _picks = [(_u.get(x.get('picked_by')) or _rid.get(x.get('roster_id')), x['player_id'], int((x.get('metadata') or {}).get('amount') or 0)) for x in json.load(open(_df))['picks']]
        _rows = [{'id': pid_, 'price': amt_, 'player': (_PJ.get(pid_, {}).get('full_name') or pid_), 'pos': _ppos(pid_), 'owner': o_, 'pts': _rostered_pts(o_, _sn, pid_)} for o_, pid_, amt_ in _picks if o_ in _CW]
        # Room Dollars for that season: the same model as the Front Office, on that season's draft, starters, projections and stats
        _starts = {}; _wks = set()
        for r in _GM:
            if r['sn'] != _sn: continue
            _wks.add(r['wk'])
            for p_, pos_, v in r['st']: _starts[pos_] = _starts.get(pos_, 0) + 1
        _cnt = {pos_: max(1, round(n_ / max(1, len(_wks)))) for pos_, n_ in _starts.items() if pos_ in ('QB', 'RB', 'WR', 'TE', 'K', 'DEF')}
        _hd = os.path.join(ROOT, 'data', 'raw', 'history')
        _pf = os.path.join(_hd, f'proj_{_sn}_1.json'); _proj1 = json.load(open(_pf)) if os.path.exists(_pf) else {}
        _stats = [json.load(open(os.path.join(_hd, f'stats_{_sn}_{w_}.json'))) for w_ in sorted(_wks) if os.path.exists(os.path.join(_hd, f'stats_{_sn}_{w_}.json'))]
        if _rows and _stats:
            _mdl = _VM.fit(len(_stats), auction={'rows': _rows, 'counts': _cnt}, players=_PJ, proj1=_proj1, stats=_stats)
            for r in _mdl['rows']:
                _sur = r['now'] - r['price']
                _CW[r['owner']]['surplus'] += _sur; _CW[r['owner']]['buys'].append((_sur, r['id'], r['price'], _sn)); _CW[r['owner']]['by_season'][_sn] = _CW[r['owner']]['by_season'].get(_sn, 0) + _sur
# this season, the same way
for _wk in S['weeks']:
    for _c in [c for c in _wk['waivers'] if c['status'] == 'complete'] + [c for c in _wk['free_pickups'] if c['status'] == 'complete']:
        _o = _c['owner']
        if _o not in _CW: continue
        _CW[_o]['moves'] += 1; _CW[_o]['spent'] += int(_c.get('bid') or 0); _CW[_o]['wire_pts'] += _started_after(_o, str(CUR), _c['id'], _wk['week'])
for _c in S.get('next_waivers', []):
    if _c['status'] == 'complete' and _c['owner'] in _CW: _CW[_c['owner']]['moves'] += 1; _CW[_c['owner']]['spent'] += int(_c.get('bid') or 0)
for _r in AU['rows']:
    if _r['owner'] in _CW:
        _CW[_r['owner']]['surplus'] += _r['surplus']; _CW[_r['owner']]['buys'].append((_r['surplus'], _r['id'], _r['price'], str(CUR)))
        _CW[_r['owner']]['by_season'][str(CUR)] = _CW[_r['owner']]['by_season'].get(str(CUR), 0) + _r['surplus']
for _o in _CW:
    _b = sorted(_CW[_o]['buys'], key=lambda x: -x[0]); _CW[_o]['best'] = _b[0] if _b else None; _CW[_o]['worst'] = _b[-1] if _b else None
    _CW[_o]['dspent'] = sum(x[2] for x in _CW[_o]['buys'])
_SINCE = AT['seasons'][0]

# ---- the ratings, Madden style, by how far from the league average he actually is ----
# An average owner is an 80. Every standard deviation above or below is worth 7 points, capped at 60 and 99.
# Nobody gets a 99 for finishing first; he has to be far ahead of the field to earn it.
def _grades(vals, flip=False):
    xs = list(vals.values()); mu = statistics.mean(xs); sd = _sd(xs) or 1
    return {o: int(max(60, min(99, round(80 + 7 * ((mu - v) if flip else (v - mu)) / sd)))) for o, v in vals.items()}
_RAW = {'Scoring': {o: _CAR[o]['avg'] for o in OWNERS}, 'Consistency': {o: _CAR[o]['sd'] for o in OWNERS}, 'Lineup IQ': {o: _CAR[o]['eff'] for o in OWNERS},
        'Luck': {o: _CAR[o]['luck'] / _CAR[o]['n'] for o in OWNERS}, 'The wire': {o: _CW[o]['wire_pts'] for o in OWNERS}, 'The draft': {o: _CW[o]['surplus'] for o in OWNERS}}
_TOOLS = [(nm, _grades(v, flip=(nm == 'Consistency'))) for nm, v in _RAW.items()]
def _tools(o): return [(nm, g[o]) for nm, g in _TOOLS]
# overall is not a blend of the tools. It is one schedule-proof number: his career record against the whole league,
# every team every week, rated the same way as the tools. Luck, a hot three weeks and one good auction cannot move it much.
_WT = {'Scoring': 3, 'Consistency': 1, 'Lineup IQ': 2, 'Luck': 1, 'The wire': 1.5, 'The draft': 1.5}   # only used to break ties when naming roles
_OVR = _grades({o: _CAR[o]['apw'] / max(1, _CAR[o]['apw'] + _CAR[o]['apl']) for o in OWNERS})
def _ovr(o): return _OVR[o]
def _rank(vals, o, high=True):
    order = sorted(vals, key=lambda k: -vals[k] if high else vals[k]); return order.index(o) + 1
# ---- the role: about twenty fantasy-owner types everyone knows. Each owner gets the one the data fits best; no two share one. ----
def _z(vals):
    xs = list(vals.values()); mu = statistics.mean(xs); sd = _sd(xs) or 1
    return {o: (v - mu) / sd for o, v in vals.items()}
_HIST = sorted(S['history'], key=lambda h: h['season'])
_TITLES = {o: [h['season'] for h in _HIST if h['champ'] == o] for o in OWNERS}
_BIBS = {o: [h['season'] for h in _HIST if h['last'] == o] for o in OWNERS}
_NICE = {o: sum(1 for x in _ICES if x[2] == o) for o in OWNERS}
_AP = {o: _CAR[o]['apw'] / max(1, _CAR[o]['apw'] + _CAR[o]['apl']) for o in OWNERS}
def _split(o):
    h1, h2 = _CAR[o]['h1'], _CAR[o]['h2']; return h1[0] / max(1, h1[1]) - h2[0] / max(1, h2[1])
_zAP, _zAVG, _zSD, _zLUCK = _z(_AP), _z({o: _CAR[o]['avg'] for o in OWNERS}), _z({o: _CAR[o]['sd'] for o in OWNERS}), _z({o: _CAR[o]['luck'] for o in OWNERS})
_zEFF, _zWIRE, _zMOVES = _z({o: _CAR[o]['eff'] for o in OWNERS}), _z({o: _CW[o]['wire_pts'] for o in OWNERS}), _z({o: _CW[o]['moves'] for o in OWNERS})
_zSPENT, _zSUR, _zSPLIT = _z({o: _CW[o]['spent'] for o in OWNERS}), _z({o: _CW[o]['surplus'] for o in OWNERS}), _z({o: _split(o) for o in OWNERS})
_zICE, _zHOME = _z(_NICE), _z({o: (_CAR[o]['nfl'][0][1] / _CAR[o]['nfl_total'] if _CAR[o]['nfl'] else 0) for o in OWNERS})
_zCLOSE = _z({o: _CAR[o]['close_w'] + _CAR[o]['close_l'] for o in OWNERS})
def _pos_word(p): return 'Defenses' if p == 'DEF' else 'Kickers' if p == 'K' else p + 's'
def _ice_pos(o):
    bp = {}
    for x in _ICES:
        if x[2] == o: bp[x[5]] = bp.get(x[5], 0) + 1
    return _pos_word(max(bp, key=bp.get)) if bp else 'Nobody'
# ---- the role: the single most unusual true thing about each owner, across everything the league has on record ----
import runpy as _runpy
_OD = _runpy.run_path(os.path.join(HERE, 'ownerdata.py')); _B = _OD['M']; _BX = _OD['X']
def _bz(k, flip=False):
    v = _B[k]; xs = list(v.values()); mu = statistics.mean(xs); sd = _sd(xs) or 1
    return {o: ((mu - v[o]) if flip else (v[o] - mu)) / sd for o in v}
def _br(k, o, high=True): return _rank(_B[k], o, high)
def _most(k, o, high=True, word='the most in the league'): return word if _br(k, o, high) == 1 else _ord(_br(k, o, high)) + (' most' if high else ' fewest')
def _fy(o, best=True):
    f = _BX[o].get('fin', {}); 
    if not f: return ('', '')
    y = (min if best else max)(f, key=lambda k: (f[k], k)); return _ord(f[y]), y
_FINALS = {o: [] for o in OWNERS}; _BIG = {}
for _h in _HRAW:
    _sn = str(_h['season']); _u = {x['user_id']: _DISPLAY.get(x['display_name'], x['display_name']) for x in _h['users']}
    _rid = {r['roster_id']: _u.get(r['owner_id']) for r in _h['rosters']}
    for _m in (_h.get('winners_bracket') or []):
        if _m.get('p') == 1 and _rid.get(_m.get('w')) in _FINALS and _rid.get(_m.get('l')) in _FINALS:
            _FINALS[_rid[_m['w']]].append((_sn, _rid[_m['l']], True)); _FINALS[_rid[_m['l']]].append((_sn, _rid[_m['w']], False))
    _tf = os.path.join(ROOT, 'data', 'raw', 'history', f'tx_{_sn}.json')
    _T = json.load(open(_tf)) if os.path.exists(_tf) else []
    for _t in _T:
        if _t.get('type') == 'waiver' and _t.get('status') == 'complete' and _t.get('adds'):
            _o = _rid.get((_t.get('roster_ids') or [None])[0]); _b = int((_t.get('settings') or {}).get('waiver_bid') or 0); _pid = list(_t['adds'])[0]
            _oth = [int((x.get('settings') or {}).get('waiver_bid') or 0) for x in _T if x is not _t and x.get('type') == 'waiver' and x.get('leg') == _t.get('leg') and x.get('adds') and list(x['adds'])[0] == _pid]
            if _o and _b > _BIG.get(_o, (0,))[0]: _BIG[_o] = (_b, (_pid + ' DEF' if not str(_pid).isdigit() else _pn(_pid)), _sn, max(_oth) if _oth else None)
for _c in [c for wk in S['weeks'] for c in wk['waivers']] + list(S.get('next_waivers', [])):
    if _c['status'] == 'complete' and int(_c.get('bid') or 0) > _BIG.get(_c['owner'], (0,))[0]:
        _oth = [int(x.get('bid') or 0) for x in [c for wk in S['weeks'] for c in wk['waivers']] + list(S.get('next_waivers', [])) if x is not _c and x['player'] == _c['player'] and x['status'] != 'complete']
        _BIG[_c['owner']] = (int(_c['bid']), _c['player'], str(CUR), max(_oth) if _oth else None)
for _o in _FINALS: _FINALS[_o].sort()
def _ng(x): return ', who is not good,' if _AP.get(x, 1) < 0.49 else ''
def _nem(o):
    r = [(x, wl) for x, wl in AT['h2h'].get(o, {}).items() if wl[0] + wl[1] >= 3]
    return min(r, key=lambda z: (_pct(z[1]), -z[1][1])) if r else None
def _and(xs): xs = list(xs); return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]
def _cnt(n): n = int(n); return {1: 'once', 2: 'twice'}.get(n, f'{n} times')
_SCHOOLN = {'Missouri': 'Mizzou', 'Oklahoma State': 'Oklahoma State', 'Penn State': 'Penn State'}
def _seasons(o): return _BX[o]['seasons'] or 3
_TYPES = [   # name, fit (bigger means it describes him better than it describes anyone else), the line. Every number is career.
    ('Always the Bridesmaid', lambda o: _bz('finals_lost')[o] if _B['finals_lost'][o] else -9,
     lambda o: f'{o} has been ' + ('the best team in the league' if _br('allplay', o) == 1 else 'one of the best teams in the league') + f' since {_SINCE} and has {"two championship losses" if _B["finals_lost"][o] == 2 else "a championship loss" if _B["finals_lost"][o] == 1 else str(int(_B["finals_lost"][o])) + " championship losses"} to show for it, falling to ' + _and(f'{x}{_ng(x)} in {y}'.replace(', in', ' in') for y, x, w_ in _FINALS[o] if not w_) + '.'),
    ('The Sure Thing', lambda o: (_bz('avg')[o] + _bz('sub100', True)[o] + _bz('low_wk', True)[o]) / 1.7,
     lambda o: f'{o} has scored under 100 just {_cnt(_B["sub100"][o])} in four years and still has exactly zero jackets' + (next((f', having lost the {y} title game to {x}{_ng(x)}'.rstrip(',') + '.' for y, x, w_ in _FINALS[o] if not w_), '.') if not _TITLES[o] else '.')),
    ('September Champion', lambda o: _zSPLIT[o],
     lambda o: f'{o} is {_CAR[o]["h1"][0]}-{_CAR[o]["h1"][1] - _CAR[o]["h1"][0]} in the first half of seasons and {_CAR[o]["h2"][0]}-{_CAR[o]["h2"][1] - _CAR[o]["h2"][0]} in the second, a collapse so reliable that Vegas has started pricing it in.'),
    ('The Closer', lambda o: -_zSPLIT[o],
     lambda o: f'{o} is {_CAR[o]["h1"][0]}-{_CAR[o]["h1"][1] - _CAR[o]["h1"][0]} in the first half of seasons and {_CAR[o]["h2"][0]}-{_CAR[o]["h2"][1] - _CAR[o]["h2"][0]} in the second, having apparently decided the first seven weeks are optional.'),
    ('The Roller Coaster', lambda o: _bz('finish_range')[o] * 0.9,
     lambda o: f'{o} finished {_fy(o)[0]} in {_fy(o)[1]} and {_fy(o, False)[0]} in {_fy(o, False)[1]}, and Vegas has declined to take a position since.'),
    ('Groundhog Day', lambda o: _bz('finish_range', True)[o] * 0.9 + (0.6 if _B['best_finish'][o] >= 7 else -0.6),
     lambda o: f'{o} has finished between {_fy(o)[0]} and {_fy(o, False)[0]} every single year' + (' and has yet to see the playoffs, a streak nobody in the league is worried about ending.' if not _B['playoff_apps'][o] else ', and smart money has stopped expecting anything else.')),
    ('Boom or Bust', lambda o: (_bz('g150')[o] + _bz('top_wk')[o] + _bz('sd')[o]) / 1.8,
     lambda o: f'{o} has hung 150 on somebody {_B["g150"][o]:.0f} times, ' + ('the most in the league, ' if _br('g150', o) == 1 else '') + f'and has also managed to be the lowest score of the week {_cnt(_B["low_wk"][o])}.'),
    ('The High Roller', lambda o: _bz('overpay')[o] if _B['contested_wins'][o] >= 4 else -9,
     lambda o: f'{o} overpays by a cool ${_B["overpay"][o]:.0f} every time he wins a contested claim' + ((f', most recently dropping ${_BIG[o][0]} on {_BIG[o][1]}' + (f' when ${_BIG[o][3] + 1} would have done it.' if _BIG[o][3] is not None else ' with nobody else bidding.')) if o in _BIG and _BIG[o][2] == str(CUR) else (f', and once dropped ${_BIG[o][0]} on {_BIG[o][1]}.' if o in _BIG else '.'))),
    ('The Tightwad', lambda o: _bz('unspent')[o],
     lambda o: f'{o} has spent a mere ${_B["faab_spent"][o]:.0f} on waivers in {_seasons(o)} years, clearly saving the other ${_B["unspent"][o]:.0f} for a rainy day that smart money says is not coming.'),
    ('The Mad Scientist', lambda o: (_bz('distinct_starters')[o] + _bz('gut_calls')[o]) / 1.5,
     lambda o: f'{o} has started {_B["distinct_starters"][o]:.0f} different players, {_B["distinct_TE"][o]:.0f} of them tight ends, and shows no sign of settling on one.'),
    ('The Quarterback Carousel', lambda o: _bz('distinct_QB')[o],
     lambda o: f'{o} has started {_B["distinct_QB"][o]:.0f} different quarterbacks and lost {_B["bids_lost"][o]:.0f} of his {_B["bids"][o]:.0f} waiver bids' + (f', and carried the bag after {_and(_BIBS[o])} for his trouble.' if _BIBS[o] else ', none of which has slowed him down.')),
    ('The Loyalist', lambda o: _bz('max_starts')[o],
     lambda o: (f'{o} has started {_nm(_CAR[o]["starts"][0][0])} {_B["max_starts"][o]:.0f} times' + (', more than anyone has started anybody,' if _br('max_starts', o) == 1 else ',') + (' and is still waiting on his first trip to the playoffs.' if not _B['playoff_apps'][o] else ' and clearly isn\'t shopping around.')) if _CAR[o]['starts'] else ''),
    ('The Cursed', lambda o: _bz('luck', True)[o],
     lambda o: f'{o} has scored enough for {_CAR[o]["exp_w"]:.0f} wins and been handed {_CAR[o]["w"]}' + (f', including {_B["lost_as_top3"][o]:.0f} losses as a top-three score' if _B['lost_as_top3'][o] >= 2 else '') + (f', and is {_nem(o)[1][0]}-{_nem(o)[1][1]} against {_nem(o)[0]} for good measure.' if _nem(o) and _nem(o)[1][0] == 0 else '. He has yet to see the playoffs.' if not _B['playoff_apps'][o] else '.')),
    ('The Schedule Merchant', lambda o: _bz('luck')[o],
     lambda o: f'{o} has {_CAR[o]["w"]} wins on teams that earned about {_CAR[o]["exp_w"]:.0f}, a gap Vegas attributes entirely to who he happened to be playing that week.'),
    ('The Glass Jaw', lambda o: (_bz('mov_loss')[o] + _bz('blowout_l')[o]) / 1.6,
     lambda o: (f'{o} owns the longest win streak in league history at {_B["win_streak"][o]:.0f} games' + f' and still loses by an average of {_B["mov_loss"][o]:.0f} when it goes south' + (f', including the time {_CAR[o]["bigloss"]["opp"]} beat him by {_CAR[o]["bigloss"]["opp_pts"] - _CAR[o]["bigloss"]["pts"]:.0f}.' if _CAR[o]['bigloss'] else '.')) if _br('win_streak', o) == 1 else f'{o} loses by an average of {_B["mov_loss"][o]:.0f}, the worst in the league, and has managed to get beaten by 40 or more {_cnt(_B["blowout_l"][o])}.'),
    ('The Paper Champion', lambda o: (1.4 - _zAP[o]) if _TITLES[o] else -9,
     lambda o: f'{o} has the jacket from {_and(_TITLES[o])} despite beating a mere {100 * _AP[o]:.0f}% of the league in his career.'),
    ('The Caddie', lambda o: (0.3 + 0.5 * len(_BIBS[o]) - 0.8 * _zAP[o]) if _BIBS[o] else -9,
     lambda o: f'{o} carried the bag after {_and(_BIBS[o])} and loses to {100 - 100 * _AP[o]:.0f}% of the league every week, so smart money says he keeps the jumpsuit pressed.'),
    ('The Ice Magnet', lambda o: _bz('ices')[o],
     lambda o: f'{o} has been Iced {_B["ices"][o]:.0f} times, ' + ('the most in the league, ' if _br('ices', o) == 1 else '') + f'mostly by {_ice_pos(o)} he continues to start anyway.'),
    ('Never Been to the Dance', lambda o: (1.5 - 0.4 * _zAP[o]) if not _B['playoff_apps'][o] else -9,
     lambda o: f'{o} has yet to make the playoffs in {_seasons(o)} tries and has been beaten by 40 or more {_cnt(_B["blowout_l"][o])} along the way.'),
    ('The Homer', lambda o: _bz('fav_college_starts')[o] * 0.85,
     lambda o: f'{o} has started {_SCHOOLN.get(_BX[o]["school"], _BX[o]["school"])} players {_B["fav_college_starts"][o]:.0f} times, ' + ('more than any owner has ridden with his own school, ' if _br('fav_college_starts', o) == 1 else '') + 'to mixed results.'),
    ('The Projection Killer', lambda o: _bz('vs_proj')[o],
     lambda o: f'{o} beats his projection by {_B["vs_proj"][o]:.0f} points a week, ' + ('the best in the league, ' if _br('vs_proj', o) == 1 else '') + 'and the experts keep lowballing him anyway.'),
    ('The Letdown', lambda o: _bz('vs_proj', True)[o] * 0.9,
     lambda o: f'{o} comes in {abs(_B["vs_proj"][o]):.0f} points under his projection every week, ' + ('the worst in the league, ' if _br('vs_proj', o, high=False) == 1 else '') + 'and the experts keep believing in him anyway.'),
    ('The Defense Guy', lambda o: _bz('share_DEF')[o] * 0.9,
     lambda o: f'{o} gets {_B["def_avg"][o]:.0f} a week from his defense, the most in the league, and clearly needs every one of them.'),
    ('The Revolving Door', lambda o: (_bz('fa_adds')[o] + _bz('moves')[o]) / 1.6,
     lambda o: f'{o} has made {_B["moves"][o]:.0f} roster moves since {_SINCE}, ' + ('the most in the league, ' if _br('moves', o) == 1 else '') + 'and is clearly not done.'),
    ('The Trader', lambda o: _bz('trades')[o] * 0.8 if _B['trades'][o] >= 2 else -9,
     lambda o: f'{o} has been in {_B["trades"][o]:.0f} of the league\'s trades, mostly because nobody else here will pick up the phone.'),
    ('The Punching Bag', lambda o: _bz('pa_avg')[o] * 0.9,
     lambda o: f'Opponents hang {_B["pa_avg"][o]:.0f} a week on {o}, ' + ('the most in the league, ' if _br('pa_avg', o) == 1 else '') + 'through no particular fault of his own.'),
    ('The Juggernaut', lambda o: _zAP[o] * 0.95,
     lambda o: f'{o} beats {100 * _AP[o]:.0f}% of the league every week and wins by an average of {_B["mov_win"][o]:.0f} for good measure.'),
]
# the strongest owner-and-type match in the whole league is assigned first, then the next, until everyone has one
_ROLE = {}
_pairs = sorted(((f(o), o, i) for o in OWNERS for i, (nm, f, ln) in enumerate(_TYPES)), reverse=True)
for _fit, _o, _i in _pairs:
    if _o in _ROLE or _i in _ROLE.values(): continue
    _ROLE[_o] = _i
# each role has its own emblem, drawn as a round felt patch in the owner's school color
_EMBLEM = {'Always the Bridesmaid': 'flower-2', 'The Sure Thing': 'anchor', 'September Champion': 'calendar', 'The Closer': 'timer', 'The Roller Coaster': 'roller-coaster',
           'Groundhog Day': 'repeat', 'Boom or Bust': 'bomb', 'The High Roller': 'dices', 'The Tightwad': 'piggy-bank', 'The Mad Scientist': 'flask-conical',
           'The Quarterback Carousel': 'ferris-wheel', 'The Loyalist': 'gem', 'The Cursed': 'cat', 'The Schedule Merchant': 'clover', 'The Glass Jaw': 'bandage',
           'The Paper Champion': 'scroll', 'The Caddie': 'flag', 'The Ice Magnet': 'magnet', 'Never Been to the Dance': 'ticket-x', 'The Homer': 'graduation-cap',
           'The Projection Killer': 'trending-up', 'The Letdown': 'trending-down', 'The Defense Guy': 'shield', 'The Revolving Door': 'door-open', 'The Trader': 'handshake',
           'The Punching Bag': 'target', 'The Juggernaut': 'rocket'}
def _patch(name): return f'<span class="patch">{licon(_EMBLEM.get(name, "award"))}</span>'
def _book(o):
    nm, f, ln = _TYPES[_ROLE[o]]; return nm, ln(o), None, None
def _tier(v): return 'Hall of Famer' if v >= 95 else 'All-Pro' if v >= 90 else 'Pro Bowler' if v >= 85 else 'Starter' if v >= 80 else 'Backup' if v >= 75 else 'Practice squad' if v >= 70 else 'Free agent'


_PENNANT = {'Mizzou': 'MIZZOU', 'Illinois': 'ILLINOIS', 'Nebraska': 'NEBRASKA', 'Indiana': 'INDIANA', 'Iowa': 'IOWA', 'Kansas': 'KANSAS', 'Penn State': 'PENN STATE', 'Oklahoma State': 'OKLA. STATE'}
def front(o, mini=False):
    """The face of the card, in the manner of a 1960s wax-pack card. The binder uses the same face, smaller."""
    color, on, ink = _colors(o); num = _NAMES.index(o) + 1
    hist = sorted(S['history'], key=lambda h: h['season'])
    stars = ''.join(f'<span class="star"><b>CHAMP</b><i>&rsquo;{h["season"][2:]}</i></span>' for h in hist if h['champ'] == o)
    bibs = ''.join(f'<span class="ribbon">CADDIE &rsquo;{h["season"][2:]}</span>' for h in hist if h['last'] == o)
    logo = _logo(o); school = _PENNANT.get(_FAV.get(o), '')
    return (f'<div class="face front" style="--c:{color};--on:{on};--k:{ink}">'
            f'<div class="photo"><div class="pic" style="background-image:url({OWNER_IMG.get(o) or ""})"></div><div class="dots"></div>'
            f'<div class="pennant"><span>{school}</span></div><div class="cno">{num}</div><div class="honors">{stars}{bibs}</div>'
            f'<div class="sig">{_TEAM.get(o) or ""}</div></div>'
            f'<div class="bar"><div class="nm">{o}</div><div class="pos">OWNER &middot; {CUR}</div></div>'
            + (f'<div class="disc"><img src="{logo}" alt="{_FAV.get(o, "")}"></div>' if logo else '') + '</div>')


def _chips(items): return '<div class="chips">' + ''.join(f'<span><b>{v}</b><i>{l}</i></span>' for v, l in items) + '</div>'
def _sec(title, verdict, body): return f'<section class="sx"><h3>{title}</h3><p class="verdict">{verdict}</p>{body}</section>'
def _rk(n): return 'the best in the league' if n == 1 else 'last in the league' if n == len(OWNERS) else f'{_ord(n)} in the league'
def _gm(r): return f'Wk {r["wk"]}, {r["sn"]}'
def _nm(pid): return pid + ' DEF' if not str(pid).isdigit() else _pn(pid)

def back(o):
    color, on, ink = _colors(o); num = _NAMES.index(o) + 1
    st = next(r for r in S['standings'] if r['owner'] == o)
    hist = sorted(S['history'], key=lambda h: h['season'])
    titles = [h['season'] for h in hist if h['champ'] == o]
    mine = [x for x in _ICES if x[2] == o]
    rows = ''; tot_i = tot_t = 0; tot_pf = 0.0
    for h in hist:
        sn = str(h['season']); i = next((k for k, r in enumerate(h['standings']) if r['owner'] == o), None)
        if i is None: continue
        r = h['standings'][i]; ices = sum(1 for x in mine if x[0] == sn); tds = _EZ_SEASON.get(sn, {}).get(o, 0)
        fin = 'Champ' if h['champ'] == o else 'Last' if h['last'] == o else _ord(i + 1)
        rows += f'<tr><td>{sn}</td><td>{r["w"]}-{r["l"]}</td><td>{r["pf"]:,.0f}</td><td>{fin}</td><td>{ices}</td><td>{tds}</td></tr>'
        tot_pf += r['pf']; tot_i += ices; tot_t += tds
    ices_now = sum(1 for x in mine if x[0] == str(CUR)); tds_now = _EZ_SEASON.get(str(CUR), {}).get(o, 0)
    rows += f'<tr class="now"><td>{CUR}</td><td>{st["w"]}-{st["l"]}*</td><td>{st["pf"]:,.0f}</td><td>{_ord(st["rank"])}</td><td>{ices_now}</td><td>{tds_now}</td></tr>'
    at = next((r for r in AT['standings'] if r['owner'] == o), None)
    if at: rows += f'<tr class="tot"><td>Career</td><td>{at["w"]}-{at["l"]}</td><td>{tot_pf + st["pf"]:,.0f}</td><td>{len(titles)} title{"" if len(titles) == 1 else "s"}</td><td>{tot_i + ices_now}</td><td>{tot_t + tds_now}</td></tr>'
    tools = ''.join(f'<div class="tool"><span>{nm}</span><div class="tb"><i style="width:{(g - 50) / 49 * 100:.0f}%"></i></div><b>{g}</b><em>{_tier(g)}</em></div>' for nm, g in _tools(o))
    arch, line, best, worst = _book(o)
    return (f'<div class="face back" style="--c:{color};--on:{on};--k:{ink}"><div class="bh"><span class="bno">{num}</span><span class="bnm">{o}</span><span class="btm">{_TEAM.get(o) or _FAV.get(o, "")}</span>'
            f'<span class="ovr"><b>{_ovr(o)}</b><i>OVR</i></span></div>'
            f'<table class="career"><tr><th>Year</th><th>W-L</th><th>PF</th><th>Fin</th><th>Ice</th><th>TD</th></tr>{rows}</table>'
            f'<p class="fine">* {CUR} through Week {W}, counting the median game. OVR is his record against the whole league, {_CAR[o]["apw"]}-{_CAR[o]["apl"]}.</p>'
            f'<div class="lbl"><span>Ratings &middot; 80 is league average</span><b>{_tier(_ovr(o))}</b></div><div class="tools">{tools}</div>'
            f'<div class="dyk">{_patch(arch)}<div><b>{arch}</b>{line}</div></div>'
            f'<div class="foot">Blood, Sweat &amp; Mini Beers &middot; {CUR} series</div></div>')


def below(o):
    c = _CAR[o]; w = _WAL[o]; n12 = len(OWNERS)
    # ---- how he scores ----
    strip = ''; x = 0; prev = None
    for r in c['g']:
        if prev and r['sn'] != prev: x += 6
        prev = r['sn']; h = max(4, min(60, (r['pts'] - 50) / 150 * 60))
        strip += f'<rect x="{x}" y="{62 - h:.1f}" width="4" height="{h:.1f}" fill="{"#2a6b2f" if r["win"] else "#b3161c"}"><title>{_gm(r)}: {r["pts"]:.1f}</title></rect>'; x += 5
    avg_y = 62 - (_LG_AVG - 50) / 150 * 60
    yrs = ''; x2 = 0
    for sn in sorted(c['seasons']):
        k = c['seasons'][sn]['n']; yrs += f'<text x="{x2 + k * 2.5:.0f}" y="74" font-size="8" text-anchor="middle" fill="#6b6052">{sn}</text>'; x2 += k * 5 + 6
    strip_svg = (f'<svg class="strip" viewBox="0 0 {max(x, 10)} 78" preserveAspectRatio="none">{strip}<line x1="0" x2="{x}" y1="{avg_y:.1f}" y2="{avg_y:.1f}" stroke="#2a2622" stroke-dasharray="3 2" stroke-width="1"/>{yrs}</svg>'
                 '<p class="cap">This is every regular-season week of his career. Green is a win, red is a loss, and the dashed line is the league average.</p>')
    pos_rows = ''
    for p in _POSS:
        mine_, lg = c['pos_share'][p], _LG_POS[p]; d = mine_ - lg
        pos_rows += (f'<div class="pr"><span>{p}</span><div class="pb"><i style="width:{min(100, mine_ * 2.2):.0f}%"></i><u style="left:{min(100, lg * 2.2):.0f}%"></u></div>'
                     f'<b>{mine_:.0f}%</b><em class="{"up" if d >= 1 else "dn" if d <= -1 else ""}">{d:+.0f}</em></div>')
    lean = max(_POSS, key=lambda p: c['pos_share'][p] - _LG_POS[p])
    avg_rk = _rank({x_: _CAR[x_]['avg'] for x_ in OWNERS}, o); sd_rk = _rank({x_: _CAR[x_]['sd'] for x_ in OWNERS}, o, high=False)
    s1 = _sec('How he scores', f'He scores {c["avg"]:.1f} a week, {_rk(avg_rk)}. ' + ('Nobody is steadier week to week.' if sd_rk == 1 else 'Nobody is more up and down week to week.' if sd_rk == n12 else 'He\'s one of the steadier teams week to week.' if sd_rk <= 4 else 'He\'s one of the more up-and-down teams week to week.' if sd_rk >= 9 else 'Week to week he\'s in the middle of the pack.'),
              strip_svg + _chips([(f'{c["hi"]["pts"]:.1f}', f'career high, {_gm(c["hi"])}'), (f'{c["lo"]["pts"]:.1f}', f'career low, {_gm(c["lo"])}'), (c['boom'], 'top-three weeks'), (c['bust'], 'bottom-three weeks')])
              + f'<h4>What carries him <small>share of his points by position; the tick is the league</small></h4>{pos_rows}' + (f'<p class="cap">He gets {c["pos_share"][lean] - _LG_POS[lean]:.0f} points more of every hundred from his {"defense" if lean == "DEF" else "kicker" if lean == "K" else lean + "s"} than the league does.</p>' if c["pos_share"][lean] - _LG_POS[lean] >= 2 else ''))
    # ---- how he manages ----
    eff_rk = _rank({x_: _CAR[x_]['eff'] for x_ in OWNERS}, o); left_rk = _rank({x_: _CAR[x_]['left'] for x_ in OWNERS}, o)
    wb = c['worst_bench']; si = c['self']
    si_list = ''.join(f'<li>{_gm(r)}: lost to {r["opp"]} {r["pts"]:.1f} to {r["opp_pts"]:.1f}. His best lineup scored {r["best"]:.1f}.</li>' for r in sorted(si, key=lambda r: (r['sn'], r['wk']), reverse=True)[:4])
    s2 = _sec('How he manages', f'He gets {c["eff"]:.1f}% of the points his best lineup would have scored, {_rk(eff_rk)}.',
              _chips([(f'{c["left"]:,.0f}', 'points left on the bench, ' + ('the most' if left_rk == 1 else 'the fewest' if left_rk == n12 else _ord(left_rk) + ' most')), (len(si), 'losses his best lineup wins'), (f'{wb["best"] - wb["pts"]:.1f}', f'worst benching, {_gm(wb)}')])
              + (f'<h4>Self-inflicted <small>the most recent</small></h4><ul class="li">{si_list}</ul>' if si_list else ''))
    # ---- how lucky he is ----
    luck_rk = _rank({x_: _CAR[x_]['luck'] for x_ in OWNERS}, o)
    srows = ''.join(f'<tr><td>{sn}</td><td>{v["w"]}-{v["n"] - v["w"]}</td><td>{v["n"] * v["apw"] / max(1, v["apw"] + v["apl"]):.1f}-{v["n"] - v["n"] * v["apw"] / max(1, v["apw"] + v["apl"]):.1f}</td>'
                    f'<td class="{"up" if v["w"] - v["n"] * v["apw"] / max(1, v["apw"] + v["apl"]) > 0.5 else "dn" if v["w"] - v["n"] * v["apw"] / max(1, v["apw"] + v["apl"]) < -0.5 else ""}">{v["w"] - v["n"] * v["apw"] / max(1, v["apw"] + v["apl"]):+.1f}</td></tr>' for sn, v in sorted(c['seasons'].items()))
    bw, bl = c['bigwin'], c['bigloss']
    h1, h2 = c['h1'], c['h2']
    s3 = _sec('How lucky he is', f'He\'s {c["w"]}-{c["l"]}. Based on his scoring he should have about {c["exp_w"]:.0f} wins, so ' + (f'the schedule has given him {c["luck"]:.1f}' if c['luck'] > 0.5 else f'the schedule has cost him {abs(c["luck"]):.1f}' if c['luck'] < -0.5 else 'his record is about what he\'s earned') + ('. Nobody has been luckier.' if luck_rk == 1 else '. Nobody has been unluckier.' if luck_rk == n12 else '.'),
              f'<table class="mini"><tr><th>Year</th><th>Record</th><th>Deserved</th><th>Luck</th></tr>{srows}</table>'
              + _chips([(f'{c["close_w"]}-{c["close_l"]}', 'games decided by 5 or less'), (f'{h1[0]}-{h1[1] - h1[0]}', 'weeks 1 to 7'), (f'{h2[0]}-{h2[1] - h2[0]}', 'weeks 8 to 14')])
              + '<ul class="li">' + (f'<li><b>Biggest win.</b> Beat {bw["opp"]} by {bw["pts"] - bw["opp_pts"]:.1f}, {_gm(bw)}.</li>' if bw else '') + (f'<li><b>Worst loss.</b> Lost to {bl["opp"]} by {bl["opp_pts"] - bl["pts"]:.1f}, {_gm(bl)}.</li>' if bl else '') + '</ul>')
    # ---- his guys ----
    guys = ''.join(f'<div class="guy">{hs(pid, pos, 44)}<span><b>{_nm(pid)}</b><i>{k} starts &middot; {v:.0f} points &middot; {v / k:.1f} a week</i></span></div>' for pid, (k, v, pos) in c['starts'])
    nfl = ''.join(f'<span>{hs(t, "DEF", 28)}<b>{t}</b><i>{100 * k / c["nfl_total"]:.0f}%</i></span>' for t, k in c['nfl'])
    top = c['starts'][0] if c['starts'] else None
    s4 = _sec('His guys', (f'His guy is {_nm(top[0])}, who he\'s started {top[1][0]} times.' if top else 'No starts on record.'),
              f'<div class="guys">{guys}</div><h4>NFL teams he trusts <small>share of his career starts, by the player&rsquo;s team today</small></h4><div class="nfl">{nfl}</div>')
    # ---- the wire and the wallet ----
    moves_rk = _rank({x_: _WAL[x_]['moves'] for x_ in OWNERS}, o)
    dp = ''.join(f'<div class="pr"><span>{p}</span><div class="pb"><i style="width:{100 * w["draft_by_pos"].get(p, 0) / w["draft_total"]:.0f}%"></i></div><b>${w["draft_by_pos"].get(p, 0)}</b><em></em></div>' for p in _POSS if w['draft_by_pos'].get(p))
    tp = w['top_pick']
    cw = _CW[o]; cm_rk = _rank({x_: _CW[x_]['moves'] for x_ in OWNERS}, o); cs_rk = _rank({x_: (_CW[x_]['dspent'] + _CW[x_]['surplus']) / max(1, _CW[x_]['dspent']) for x_ in OWNERS}, o)
    s5 = _sec('The wire and the wallet', f'He\'s made {cw["moves"]} roster moves since {_SINCE}, ' + ('the most in the league' if cm_rk == 1 else 'the fewest in the league' if cm_rk == n12 else f'{_ord(cm_rk)} most in the league') + f'. His auction picks have been worth ${cw["dspent"] + cw["surplus"]:,.0f} on ${cw["dspent"]:,} spent since {_SINCE}, {_rk(cs_rk)}.',
              '<h4>Career</h4>' + _chips([(cw['moves'], 'roster moves'), (f'${cw["spent"]}', 'in waiver bids'), (f'{cw["wire_pts"]:,.0f}', 'points started off the wire'), (f'{100 * (cw["dspent"] + cw["surplus"]) / max(1, cw["dspent"]):.0f}&cent;', 'of value per auction dollar')])
              + '<ul class="li">' + (f'<li><b>Best buy ever.</b> {_nm(cw["best"][1])} for ${cw["best"][2]} in {cw["best"][3]}, worth ${cw["best"][2] + cw["best"][0]:.0f}{" today" if cw["best"][3] == str(CUR) else ""}.</li>' if cw['best'] else '') + (f'<li><b>Worst buy ever.</b> {_nm(cw["worst"][1])} at ${cw["worst"][2]} in {cw["worst"][3]}, worth ${cw["worst"][2] + cw["worst"][0]:.0f}{" today" if cw["worst"][3] == str(CUR) else ""}.</li>' if cw['worst'] else '') + '</ul>'
              + f'<h4>This season <small>{w["moves"]} move{"" if w["moves"] == 1 else "s"}, ${w["left"]} of his ${FAAB} left</small></h4>' +
              _chips([(w['claims'], 'waiver claim' + ('' if w['claims'] == 1 else 's')), (w['free'], 'free pickup' + ('' if w['free'] == 1 else 's')), (f'${w["spent"]}', 'spent'), (f'{w["wire_pts"]:.0f}', 'points started off the wire')])
              + f'<h4>Where the auction money went</h4>{dp}'
              + '<ul class="li">' + (f'<li><b>Biggest splurge.</b> {tp["player"]}, ${tp["price"]}.</li>' if tp else '')
              + (f'<li><b>Best buy.</b> {w["best"]["player"]} at ${w["best"]["price"]}, worth ${w["best"]["value"]:.0f} today.</li>' if w['best'] else '')
              + (f'<li><b>Worst buy.</b> {w["worst"]["player"]} at ${w["worst"]["price"]}, worth ${w["worst"]["value"]:.0f} today.</li>' if w['worst'] else '') + '</ul>')
    # ---- rivals ----
    h2h = AT['h2h'].get(o, {}); rivals = [(x_, wl) for x_, wl in h2h.items() if wl[0] + wl[1] >= 3]
    nem = min(rivals, key=lambda r: (_pct(r[1]), -r[1][1])) if rivals else None
    vic = max(rivals, key=lambda r: (_pct(r[1]), r[1][0])) if rivals else None
    call = ''
    if nem: call += f'<a class="call red" href="{PREFIX}{slug(nem[0])}.html"><i>Nemesis</i><span class="rf o-{slug(nem[0])}"></span><b>{nem[0]}</b><em>{nem[1][0]}-{nem[1][1]}</em></a>'
    if vic: call += f'<a class="call grn" href="{PREFIX}{slug(vic[0])}.html"><i>Favorite victim</i><span class="rf o-{slug(vic[0])}"></span><b>{vic[0]}</b><em>{vic[1][0]}-{vic[1][1]}</em></a>'
    rv = ''.join(f'<a class="rv" href="{PREFIX}{slug(x_)}.html"><span class="rf o-{slug(x_)}"></span><span class="rn">{x_}</span><span class="bar"><i style="width:{100 * _pct(wl):.0f}%"></i></span><b>{wl[0]}-{wl[1]}</b></a>'
                 for x_, wl in sorted(h2h.items(), key=lambda kv: (-_pct(kv[1]), -kv[1][0])))
    s6 = _sec('Rivals', (f'He owns {vic[0]}. {nem[0]} owns him.' if nem and vic and nem[0] != vic[0] else 'Head to head since ' + AT['seasons'][0] + '.'), f'<div class="calls">{call}</div><div class="rvs">{rv}</div>')
    # ---- the ice file ----
    mine = [x_ for x_ in _ICES if x_[2] == o]
    def pol(sn, wk_, o_, pid, player, pos, pts, k):
        src = wall_photo(sn, wk_, o_, player, pid)
        pic = f'<img src="{src}" alt="">' if src else '<div class="pend">photo<br>pending</div>'
        return (f'<div class="pol" style="--t:{[-3, 2, -1.5, 3, -2, 1][k % 6]}deg"><i class="pin"></i><div class="pp">{pic}</div><div class="pc"><b>{player}</b><span>{pts:.1f} &middot; Wk {wk_}, {sn}</span></div></div>')
    pols = ''.join(pol(*x_, k=i) for i, x_ in enumerate(mine))
    ice_rk = _rank({x_: sum(1 for i_ in _ICES if i_[2] == x_) for x_ in OWNERS}, o)
    bp = {}
    for x_ in mine: bp[x_[5]] = bp.get(x_[5], 0) + 1
    in_w = sum(1 for x_ in mine if any(r['sn'] == x_[0] and r['wk'] == x_[1] and r['win'] for r in c['g']))
    ice_chips = _chips([(k, ('defense' if p == 'DEF' else 'kicker' if p == 'K' else p) + (' Ice' if k == 1 else ' Ices')) for p, k in sorted(bp.items(), key=lambda kv: -kv[1])[:3]] + [(f'{in_w}', 'came in a win')]) if mine else ''
    s7 = _sec('The Ice file', ((f'He\'s been Iced {len(mine)} times, ' + ('more than anyone in the league.' if ice_rk == 1 else 'the fewest in the league.' if ice_rk == n12 else f'{_ord(ice_rk)} most in the league.')) if mine else 'He\'s never been Iced.'), ice_chips + (f'<div class="wall">{pols}</div>' if pols else ''))
    links = f'<div class="links"><a href="{SITE_UP}office.html">Front Office</a><a href="{SITE_UP}office.html#records">Record Book</a></div>'
    return s1 + s2 + s3 + s4 + s5 + s6 + s7 + links



CARD_CSS = """<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Graduate&family=Yellowtail&family=Archivo+Narrow:wght@400;600;700&display=swap"><style>
:root{--table:#5b3d26;--stock:#efe6cf;--card:#cdbd9d;--ink:#2a2622;--dim:#6b6052;color-scheme:dark;
 --grain:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2'/%3E%3CfeColorMatrix values='0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .22 0'/%3E%3C/filter%3E%3Crect width='160' height='160' filter='url(%23n)'/%3E%3C/svg%3E")}
*{box-sizing:border-box}
body{margin:0;color:#f3ead6;font-family:"Archivo Narrow",Arial Narrow,sans-serif;background-color:var(--table);
 background-image:var(--grain),repeating-linear-gradient(90deg,#00000014 0 2px,#0000 2px 9px),linear-gradient(90deg,#6a482d,#573a23 40%,#63432a 70%,#4e3420)}
.wrap{max-width:460px;margin:0 auto;padding:18px 16px 80px}
.top{display:flex;justify-content:space-between;font-size:12px;letter-spacing:.14em;text-transform:uppercase;margin-bottom:12px}.top a{color:#e8dcc0;text-decoration:none}
/* the card: two faces, one flip */
.flip{perspective:1400px;width:min(100%,calc((100dvh - 150px) * 5 / 7));margin:0 auto;cursor:pointer;-webkit-tap-highlight-color:transparent}
.inner{position:relative;aspect-ratio:5/7;will-change:transform}
/* the flip: turn edge-on, swap faces while the card is too thin to see, turn back. No 3D back-face tricks, which phones get wrong. */
.flip .face.back{display:none}.flip.flipped .face.back{display:flex}.flip.flipped .face.front{display:none}
.face{position:absolute;inset:0;border-radius:10px;box-shadow:0 2px 0 #0003,0 18px 30px #0009;overflow:hidden}
/* front: cream cardboard, a printed photo, a flat color bar */
.face.front{background-color:var(--stock);background-image:var(--grain);padding:4.5%;display:flex;flex-direction:column;container-type:inline-size}
.photo{position:relative;flex:1;border:2px solid var(--ink);overflow:hidden;background:#333}
.pic{position:absolute;inset:0;background-size:cover;background-position:center 25%;filter:sepia(.28) saturate(.82) contrast(1.08) brightness(1.03)}
.dots{position:absolute;inset:0;background-image:radial-gradient(#0000002e 0.7px,#0000 1px);background-size:3px 3px;mix-blend-mode:multiply}
.photo:after{content:"";position:absolute;inset:0;background:var(--grain);opacity:.7;mix-blend-mode:multiply}
.pennant{position:absolute;left:0;top:5%;z-index:2;background:var(--c);color:var(--on);font-family:"Graduate",serif;font-size:5cqw;letter-spacing:.06em;padding:1.6cqw 9cqw 1.6cqw 3cqw;clip-path:polygon(0 0,100% 0,84% 50%,100% 100%,0 100%);box-shadow:0 2px 0 #0005}
.pennant:before{content:"";position:absolute;left:0;top:0;bottom:0;width:1.6cqw;background:#ffffff66}
.cno{position:absolute;right:3%;top:3.5%;z-index:2;width:11cqw;height:11cqw;border-radius:50%;background:var(--stock);border:2px solid var(--ink);color:var(--ink);font-family:"Graduate",serif;font-size:5cqw;display:flex;align-items:center;justify-content:center}
.honors{position:absolute;right:3%;top:19%;z-index:2;display:flex;flex-direction:column;align-items:flex-end;gap:2cqw}
.star{width:19cqw;height:19cqw;background:#e9b93a;color:#3a2a00;display:flex;flex-direction:column;align-items:center;justify-content:center;font-family:"Graduate",serif;line-height:1;transform:rotate(8deg);filter:drop-shadow(0 2px 0 #0006);
 clip-path:polygon(50% 0,61% 16%,79% 9%,79% 28%,97% 33%,86% 50%,97% 67%,79% 72%,79% 91%,61% 84%,50% 100%,39% 84%,21% 91%,21% 72%,3% 67%,14% 50%,3% 33%,21% 28%,21% 9%,39% 16%)}
.star b{font-size:3.1cqw;font-weight:400}.star i{font-style:normal;font-size:4.6cqw}
.ribbon{background:#fff;color:#b3161c;border:2px solid #b3161c;font-family:"Graduate",serif;font-size:3.2cqw;padding:.8cqw 2cqw;transform:rotate(-4deg);box-shadow:0 2px 0 #0005}
.sig{position:absolute;left:5%;bottom:5%;right:30%;z-index:2;font-family:"Yellowtail",cursive;font-size:8cqw;line-height:1;color:#fff;transform:rotate(-5deg);transform-origin:left bottom;text-shadow:0 1px 0 #0009,0 0 8px #0008}
.bar{margin-top:3.5%;background:var(--c);color:var(--on);border:2px solid var(--ink);padding:2.4cqw 30cqw 2.4cqw 3.5cqw;position:relative}
.bar .nm{font-family:"Graduate",serif;font-size:11cqw;line-height:1;text-transform:uppercase;letter-spacing:.01em;white-space:nowrap}
.bar .pos{font-size:3.3cqw;font-weight:700;letter-spacing:.22em;margin-top:1cqw;opacity:.85}
.disc{position:absolute;right:6%;bottom:5.5%;z-index:3;width:28cqw;height:28cqw;border-radius:50%;background:#fff;border:2px solid var(--ink);box-shadow:0 0 0 1.2cqw var(--stock),0 0 0 calc(1.2cqw + 2px) var(--ink);display:flex;align-items:center;justify-content:center;overflow:hidden}
.disc img{width:84%;height:84%;object-fit:contain}
/* back: one ink on gray cardboard */
.face.back{background-color:var(--card);background-image:var(--grain);color:var(--ink);padding:5%;display:flex;flex-direction:column;container-type:inline-size}
.face.back:before{content:"";position:absolute;inset:2.5%;border:2px solid var(--k);border-radius:6px;pointer-events:none}
.bh{display:grid;grid-template-columns:auto 1fr;column-gap:3cqw;align-items:center;padding:2cqw 2cqw 2.5cqw;border-bottom:3px double var(--k);margin-bottom:2cqw}
.bno{grid-row:1/3;width:13cqw;height:9cqw;border-radius:50%;background:var(--k);color:var(--card);font-family:"Graduate",serif;display:flex;align-items:center;justify-content:center;font-size:5.4cqw}
.bnm{font-family:"Graduate",serif;font-size:7cqw;line-height:1;text-transform:uppercase;color:var(--k)}.btm{font-size:3.2cqw;letter-spacing:.14em;text-transform:uppercase}
table.career{width:calc(100% - 4cqw);margin:0 2cqw;border-collapse:collapse;font-size:3.7cqw;font-variant-numeric:tabular-nums}
table.career th{font-size:2.8cqw;letter-spacing:.1em;text-transform:uppercase;text-align:right;padding:.8cqw;background:var(--k);color:var(--card);font-weight:700}
table.career td{text-align:right;padding:1.1cqw .8cqw;border-bottom:1px solid #00000026}table.career th:first-child,table.career td:first-child{text-align:left}
table.career tr.now td{font-weight:700}table.career tr.tot td{font-weight:700;border-top:2px solid var(--k);border-bottom:0;color:var(--k)}td.gold,td.red{font-weight:700;color:var(--k)}
.fine{font-size:2.7cqw;color:var(--dim);margin:1cqw 2cqw 0}
.dyk{margin:1.8cqw 2cqw 0;border:2px solid var(--k);border-radius:2cqw;padding:1.5cqw 2.4cqw;font-size:3.5cqw;line-height:1.25;background:#ffffff40;position:relative}
.dyk{display:grid;grid-template-columns:auto 1fr;gap:2.4cqw;align-items:center}
.patch{width:15cqw;height:15cqw;border-radius:50%;background:var(--k);color:var(--card);display:flex;align-items:center;justify-content:center;transform:rotate(-8deg);box-shadow:0 0 0 .7cqw var(--card),0 0 0 1cqw var(--k);background-image:radial-gradient(#ffffff22 1px,#0000 1.2px);background-size:1.2cqw 1.2cqw;flex:none}.patch svg{width:8.4cqw;height:8.4cqw;stroke-width:1.9}
.dyk .comp{display:block;font-style:normal;font-weight:700;font-size:3.1cqw;letter-spacing:.08em;text-transform:uppercase;color:var(--k);margin-bottom:.8cqw}
.dyk b{display:block;font-family:"Yellowtail",cursive;font-weight:400;font-size:5.6cqw;line-height:1;color:var(--k);margin-bottom:.6cqw}
.lbl{font-size:2.8cqw;letter-spacing:.14em;text-transform:uppercase;color:var(--k);font-weight:700;margin:1.8cqw 2cqw 1cqw;display:flex;justify-content:space-between;align-items:baseline}.lbl b{font-family:"Graduate",serif;font-weight:400;font-size:3.6cqw;letter-spacing:.06em}
.top3{display:grid;grid-template-columns:repeat(3,1fr);gap:1.4cqw;margin:0 2cqw}.top3 span{display:flex;flex-direction:column;align-items:center;border:1px solid #00000033;border-radius:1.6cqw;padding:1.2cqw .5cqw}
.top3 img{border-radius:50%;background:#fff;object-fit:cover;filter:grayscale(1) contrast(1.1);width:8cqw!important;height:8cqw!important}.top3 b{font-size:3.2cqw;margin-top:.6cqw;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%}.top3 i{font-style:normal;font-family:"Graduate",serif;font-size:3.8cqw;color:var(--k)}
.nums{display:grid;grid-template-columns:repeat(4,1fr);gap:1.4cqw;margin:2.5cqw 2cqw 0}.nums span{border:1px solid #00000033;border-radius:1.6cqw;padding:1.4cqw .5cqw;text-align:center}.nums b{display:block;font-family:"Graduate",serif;font-size:4.2cqw;color:var(--k)}.nums i{display:block;font-style:normal;font-size:2.5cqw;letter-spacing:.1em;text-transform:uppercase}
.face.back .foot{margin-top:auto;padding:1.5cqw 0 1cqw;text-align:center;font-size:2.5cqw;letter-spacing:.2em;text-transform:uppercase;color:var(--dim)}
.hint{text-align:center;font-size:11px;letter-spacing:.2em;text-transform:uppercase;color:#d9caa8;opacity:.7;margin:14px 0 0}
/* under the card */
h3{font-family:"Graduate",serif;font-weight:400;font-size:20px;text-transform:uppercase;margin:30px 0 10px;display:flex;align-items:baseline;gap:10px;color:#f3ead6}h3 small{font-family:"Archivo Narrow",sans-serif;font-size:11px;letter-spacing:.14em;color:#d9caa8;opacity:.8}
.calls{display:grid;grid-template-columns:1fr 1fr;gap:8px}.call{display:grid;grid-template-columns:36px 1fr;column-gap:8px;align-items:center;padding:8px;color:var(--ink);text-decoration:none;background-color:var(--stock);background-image:var(--grain);border:2px solid var(--ink);box-shadow:0 4px 0 #0004}
.call i{grid-column:1/3;font-style:normal;font-size:10px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;margin-bottom:4px}.call.red i{color:#b3161c}.call.grn i{color:#2a6b2f}.call .rf{grid-row:2/4;width:36px;height:36px}.call b{font-family:"Graduate",serif;font-size:16px}.call em{font-style:normal;font-size:13px}
.rf{width:28px;height:28px;border-radius:50%;background-size:cover;background-position:center;border:2px solid var(--stock);flex:none;filter:sepia(.25) saturate(.85)}
.rvs{margin-top:12px;background-color:var(--stock);background-image:var(--grain);border:2px solid var(--ink);padding:4px 10px;box-shadow:0 4px 0 #0004}
.rv{display:flex;align-items:center;gap:10px;padding:6px 0;border-bottom:1px solid #00000022;color:var(--ink);text-decoration:none}.rv:last-child{border:0}.rv .rn{width:62px;font-weight:700;font-size:14px}.rv .bar{flex:1;height:8px;margin:0;padding:0;border:1px solid var(--ink);background:#b3161c;overflow:hidden}.rv .bar i{display:block;height:100%;background:#2a6b2f}.rv b{font-family:"Graduate",serif;font-size:14px;width:38px;text-align:right}
.wall{display:grid;grid-template-columns:repeat(3,1fr);gap:16px 10px;padding:8px 2px}
.pol{background:#fdfbf5;padding:6px 6px 8px;box-shadow:0 6px 14px #0008;transform:rotate(var(--t));position:relative;color:#2b2a26}.pol .pin{position:absolute;left:50%;top:-6px;width:11px;height:11px;border-radius:50%;background:radial-gradient(circle at 35% 35%,#ff8a8a,#c8102e 60%,#7a0a18);transform:translateX(-50%)}
.pol .pp{aspect-ratio:1;background:#2a2620;overflow:hidden}.pol .pp img{width:100%;height:100%;object-fit:cover;object-position:center 30%;display:block}.pol .pend{width:100%;height:100%;display:flex;align-items:center;justify-content:center;color:#bbb;font-size:10px;text-transform:uppercase;letter-spacing:.1em;text-align:center}
.pol .pc{text-align:center;padding-top:5px;line-height:1.1}.pol .pc b{display:block;font-size:12px}.pol .pc span{display:block;font-size:10px;color:#6d675a}
.none{color:#d9caa8;font-size:13px}
.links{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:30px}.links a{text-align:center;padding:10px 4px;border:2px solid #e8dcc0;color:#f3ead6;text-decoration:none;font-weight:700;font-size:12px;letter-spacing:.1em;text-transform:uppercase}
/* the scouting file under the card */
.sx{margin-top:26px;background-color:var(--stock);background-image:var(--grain);color:var(--ink);border:2px solid var(--ink);box-shadow:0 5px 0 #0004;padding:14px 14px 16px}
.sx h3{margin:0 0 4px;color:var(--ink);font-size:19px;display:block;border-bottom:3px double var(--ink);padding-bottom:6px}
.sx .verdict{margin:8px 0 12px;font-size:16px;line-height:1.35;font-weight:600}
.sx h4{margin:16px 0 8px;font-family:"Graduate",serif;font-weight:400;font-size:13px;text-transform:uppercase}.sx h4 small{display:block;font-family:"Archivo Narrow",sans-serif;font-size:11px;text-transform:none;color:var(--dim);margin-top:2px}
.chips{display:grid;grid-template-columns:repeat(auto-fit,minmax(92px,1fr));gap:6px}.chips span{border:1.5px solid var(--ink);padding:7px 6px;text-align:center;background:#ffffff55}
.chips:has(span:nth-child(4):last-child){grid-template-columns:repeat(2,1fr)}
.chips b{display:block;font-family:"Graduate",serif;font-size:19px;line-height:1.1}.chips i{display:block;font-style:normal;font-size:10.5px;line-height:1.25;color:var(--dim);margin-top:3px}
.strip{display:block;width:100%;height:92px;margin-bottom:2px}.cap{font-size:11.5px;color:var(--dim);margin:4px 0 12px;line-height:1.35}
.pr{display:grid;grid-template-columns:34px 1fr 40px 30px;gap:8px;align-items:center;padding:3px 0;font-size:13px}.pr span{font-weight:700}
.pb{position:relative;height:12px;background:#00000014;border:1px solid var(--ink)}.pb i{display:block;height:100%;background:var(--ink)}.pb u{position:absolute;top:-4px;bottom:-4px;width:2px;background:#b3161c}
.pr b{text-align:right;font-family:"Graduate",serif;font-size:13px}.pr em{font-style:normal;font-size:11px;text-align:right;color:var(--dim)}em.up,td.up{color:#2a6b2f;font-weight:700}em.dn,td.dn{color:#b3161c;font-weight:700}
ul.li{margin:10px 0 0;padding-left:18px;font-size:13.5px;line-height:1.45}ul.li li{margin-bottom:4px}
table.mini{width:100%;border-collapse:collapse;font-size:13.5px;margin-bottom:12px;font-variant-numeric:tabular-nums}table.mini th{font-size:10px;letter-spacing:.1em;text-transform:uppercase;text-align:right;padding:4px;border-bottom:2px solid var(--ink)}table.mini td{text-align:right;padding:5px 4px;border-bottom:1px solid #00000022}table.mini th:first-child,table.mini td:first-child{text-align:left}
.guys{display:flex;flex-direction:column;gap:2px}.guy{display:flex;align-items:center;gap:10px;padding:5px 0;border-bottom:1px solid #00000022}.guy img{border-radius:50%;background:#fff;object-fit:cover;filter:sepia(.2);flex:none}.guy b{display:block;font-size:15px}.guy i{display:block;font-style:normal;font-size:12px;color:var(--dim)}
.nfl{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}.nfl span{display:flex;align-items:center;gap:6px;border:1.5px solid var(--ink);padding:6px;background:#ffffff55}.nfl b{font-family:"Graduate",serif;font-size:14px}.nfl i{font-style:normal;margin-left:auto;font-size:13px;color:var(--dim)}
.sx .calls{margin-bottom:10px}.sx .call{box-shadow:none;background:#ffffff55}.sx .rvs{border:0;box-shadow:none;background:none;padding:0;margin:0}.sx .rf{border-color:var(--ink)}
.sx .wall{margin-top:14px}
/* scouting grades on the card back */
.ovr{grid-column:3;grid-row:1/3;display:flex;flex-direction:column;align-items:center;justify-content:center;width:13cqw;height:13cqw;border:2px solid var(--k);border-radius:50%;color:var(--k)}.ovr b{font-family:"Graduate",serif;font-size:5.4cqw;line-height:1}.ovr i{font-style:normal;font-size:2.2cqw;letter-spacing:.14em}
.bh{grid-template-columns:auto 1fr auto!important}
.tools{margin:0 2cqw;display:flex;flex-direction:column;gap:.7cqw}.tier{text-align:right;margin:-1.5cqw 2cqw 1.5cqw;font-family:"Graduate",serif;font-size:3.2cqw;text-transform:uppercase;letter-spacing:.08em;color:var(--k)}.tool em{font-style:normal;font-size:2.6cqw;text-transform:uppercase;letter-spacing:.04em;color:var(--dim);white-space:nowrap}
.tool{display:grid;grid-template-columns:20cqw 1fr 6cqw 19cqw;gap:2cqw;align-items:center;font-size:3.3cqw}.tool span{font-weight:700;text-transform:uppercase;letter-spacing:.06em;font-size:2.9cqw}
.tb{height:2.6cqw;border:1px solid var(--k);background:repeating-linear-gradient(90deg,#0000 0,#0000 calc(16.66% - 1px),#00000033 calc(16.66% - 1px),#00000033 16.66%)}.tb i{display:block;height:100%;background:var(--k)}.tool b{font-family:"Graduate",serif;font-size:4cqw;text-align:right;color:var(--k)}
/* the binder: nine-pocket pages */
.binder{max-width:760px}.binder h1{font-family:"Graduate",serif;font-weight:400;font-size:34px;text-transform:uppercase;margin:6px 0 2px;text-align:center}.binder .sub{text-align:center;color:#d9caa8;font-size:12px;letter-spacing:.16em;text-transform:uppercase;margin-bottom:18px}
.sleeve{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;background:#1b1512;border-radius:10px;padding:12px;box-shadow:inset 0 0 0 1px #ffffff14,0 16px 40px #0009}
.slot{position:relative;display:block;aspect-ratio:5/7;text-decoration:none;transition:transform .15s}.slot:hover{transform:translateY(-4px) rotate(-1deg)}
.slot .face{box-shadow:0 4px 10px #0009;border-radius:5px}
.slot:after{content:"";position:absolute;inset:-3px;border-radius:6px;border:1px solid #ffffff22;background:linear-gradient(135deg,#ffffff2e 0,#fff0 30%,#fff0 72%,#ffffff14);pointer-events:none}

</style>"""
CARD_JS = ('<script>(function(){var busy=false,slow=matchMedia("(prefers-reduced-motion:reduce)").matches;document.addEventListener("click",function(e){var f=e.target.closest(".flip");if(!f||busy)return;'
           'var i=f.querySelector(".inner");if(slow){f.classList.toggle("flipped");return}busy=true;i.style.transition="transform .22s ease-in";i.style.transform="rotateY(90deg)";'
           'setTimeout(function(){f.classList.toggle("flipped");i.style.transition="none";i.style.transform="rotateY(-90deg)";void i.offsetWidth;i.style.transition="transform .26s ease-out";i.style.transform="rotateY(0deg)";'
           'setTimeout(function(){i.style.transition="";i.style.transform="";busy=false},280)},230)})})();</script>')
_OCSS = '<style>' + ''.join(f'.o-{slug(n)}{{background-image:url({OWNER_IMG.get(n) or ""})}}' for n in OWNERS) + '</style>'
_HEAD = '<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex">'


def owner_page(o):
    return (f'{_HEAD}<title>{o} &middot; Blood, Sweat &amp; Mini Beers</title>{CARD_CSS}{_OCSS}</head><body><div class="wrap">'
            f'<div class="top"><a href="{BINDER}">&larr; The Owners</a><a href="{SITE_UP}index.html">Front page</a></div>'
            f'<div class="flip"><div class="inner">{front(o)}{back(o)}</div></div><p class="hint">Tap the card to flip it</p>{below(o)}</div>{CARD_JS}</body></html>')
def binder_page():
    slots = ''.join(f'<a class="slot" href="{PREFIX}{slug(o)}.html">{front(o)}</a>' for o in _NAMES)
    return (f'{_HEAD}<title>The Owners &middot; Blood, Sweat &amp; Mini Beers</title>{CARD_CSS}</head><body><div class="wrap binder">'
            f'<div class="top"><a href="{SITE_UP}index.html">&larr; Front page</a><span>{CUR} series</span></div>'
            f'<h1>The Owners</h1><div class="sub">Twelve cards. Tap one.</div><div class="sleeve">{slots}</div></div></body></html>')


# the real thing: site/owners/index.html is the binder, site/owners/<name>.html is each card
PREFIX = ''; BINDER = 'index.html'; SITE_UP = '../'
os.makedirs(os.path.join(ROOT, 'site', 'owners'), exist_ok=True)
for _o in _NAMES: open(os.path.join(ROOT, 'site', 'owners', f'{slug(_o)}.html'), 'w').write(owner_page(_o))
open(os.path.join(ROOT, 'site', 'owners', BINDER), 'w').write(binder_page())
