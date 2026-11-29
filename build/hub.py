"""Sunday: the live hub, cut like RedZone. Six fights as a wall of boxes: each owner's most recent Ice photo is his feed, with his name plate
and score on it like a score bug (tap a box for both lineups and the sentence that says what has to happen). The day's game
windows run across the top, and the wire (every touchdown, every starter climbing off zero or getting Iced, every lead change)
crawls along the bottom line (on the page it is called The Rundown; in this league "the wire" means the waiver wire), with the whole week filed
under its game windows below the wall, older windows folded shut. Rebuilt by the two-minute job; between builds the page polls Sleeper.

On top of that board the page runs seven RedZone bits, all client-side:
  red zone     a starter's team inside the twenty puts a RED ZONE bug on his fight, and the wire logs the trip once per drive
  octobox      four or more NFL games live: the fights become a 2 by 3 wall. One game live: the fights still in it go full width
  whip-around  the fight with the newest touchdown or red zone trip cuts to the top with a NOW IN bug for thirty seconds
  lower-thirds a new touchdown drops a red lower-third for six seconds; a confirmed Ice gets its own and stays until tapped
  witching     radar_status.json lists a witching window: the page tints and the top of the wire becomes a live Ice watch
  sign-off     every game final: six finals, the high score and the $50, the Ices, see you Thursday
  counter      hours of football, touchdowns, Ices, zero commercials, in the header

  python3 build/hub.py [--check]     writes issues/sunday-week{W}.html and data/wire_wk{W}.json; --check prints CHANGED/unchanged
  MBM_OUT=/path/x.html               preview path for the page (the wire json goes next to it)
  import hub; hub.render('home')     the strip and the fights alone, for the front page
  sunday.html#sim=octo               rehearsal states, faked in the browser, nothing saved: octo, redzone, td, ice, witching,
                                     solo, signoff, pre, pass (the lead-change bar), burst (three touchdowns at once). They combine with commas: #sim=octo,redzone,td
"""
import base64, datetime, glob, json, math, os, re, subprocess, sys, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import ticket as TK
W, SEASON, LEAGUE = TK.W, TK.SEASON, TK.LEAGUE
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
_hs = {}
def headshot(pid):
    if pid in _hs: return _hs[pid]
    if pid.isalpha(): p = fetch(f'https://sleepercdn.com/images/team_logos/nfl/{pid.lower()}.png', os.path.join(TM, f'{pid}.png'), 56); _hs[pid] = b64(p, 'image/png') if p else ''
    else: p = fetch(f'https://sleepercdn.com/content/nfl/players/thumb/{pid}.jpg', os.path.join(PL, f'{pid}.jpg'), 72); _hs[pid] = b64(p, 'image/jpeg') if p else ''
    return _hs[pid]

FEEDS = os.path.join(IMG, 'feeds'); os.makedirs(FEEDS, exist_ok=True)
def _ice_photos():
    """owner -> file of his most recent Ice photo, from the PHOTOS tables in the weekly editorial files (latest week wins)."""
    out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, 'data', 'editorial', 'editorial_wk*.py')), key=lambda f: int(re.findall(r'wk(\d+)', f)[0])):
        ns = {}
        try: exec(open(f).read(), ns)
        except Exception: continue
        for (owner, _key), fn in (ns.get('PHOTOS') or {}).items():
            if os.path.exists(os.path.join(IMG, fn)): out[owner] = fn
    return out
ICE_PHOTOS = _ice_photos()
CROP_SRC = os.path.join(HERE, 'feedcrop.swift'); CROP_BIN = os.path.join(HERE, 'feedcrop.bin')
def _crop(src, out):
    """Square the photo up around the face (build/feedcrop.swift, compiled once). If Swift is not there, a plain resize."""
    try:
        if not os.path.exists(CROP_BIN) or os.path.getmtime(CROP_BIN) < os.path.getmtime(CROP_SRC):
            subprocess.run(['swiftc', '-O', CROP_SRC, '-o', CROP_BIN], capture_output=True, timeout=300)
        if os.path.exists(CROP_BIN): subprocess.run([CROP_BIN, src, out, '560'], capture_output=True, timeout=120)
    except Exception: pass
    if not os.path.exists(out): subprocess.run(['sips', '-s', 'format', 'jpeg', '-s', 'formatOptions', '72', '-Z', '560', src, '--out', out], capture_output=True)
def feed_photo(owner):
    """The picture in an owner's box: his most recent Ice photo, or his profile photo if he has never posted one. Real photos only."""
    src = os.path.join(IMG, ICE_PHOTOS[owner]) if owner in ICE_PHOTOS else os.path.join(IMG, 'Profile Photos', owner + '.heic')
    if not os.path.exists(src): return TK.face(owner)
    stem = re.sub(r'[^a-z0-9]+', '-', os.path.splitext(os.path.basename(src))[0].lower()).strip('-')
    out = os.path.join(FEEDS, owner.lower().replace(' ', '-') + '--' + stem + '.jpg')
    if not os.path.exists(out):
        if src.endswith('.b64'):   # a few early photos are stored as data URIs
            raw = os.path.join(FEEDS, '_' + stem + '.img'); open(raw, 'wb').write(base64.b64decode(open(src).read().strip().split(',', 1)[-1])); src = raw
        _crop(src, out)
    return b64(out, 'image/jpeg') if os.path.exists(out) else TK.face(owner)

PL2 = os.path.join(IMG, 'players2'); os.makedirs(PL2, exist_ok=True)
def headshot_lg(pid):
    """A bigger cut of the same photo, for the Rundown's cards. Only fetched for players who made the Rundown."""
    if pid.isalpha(): p = fetch(f'https://sleepercdn.com/images/team_logos/nfl/{pid.lower()}.png', os.path.join(PL2, f'{pid}.png'), 120); return b64(p, 'image/png') if p else ''
    p = fetch(f'https://sleepercdn.com/content/nfl/players/thumb/{pid}.jpg', os.path.join(PL2, f'{pid}.jpg'), 180); return b64(p, 'image/jpeg') if p else ''

players = TK.players
POS = {pid: ('DEF' if pid.isalpha() else (players.get(pid) or {}).get('position') or '') for pid in TK.P}
by_owner = {TK.rid_owner.get(t['roster_id']): t for t in TK.matchups}

# ---- lead changes: logged here by the two-minute job, so every reader gets the same ones for the whole week ----
# Every flip of the points lead goes in the log. Three kinds get a line on the wire:
#   lead   the lead flips in a toss-up (either side between 35% and 65% to win, before or after), once a fifth of the fight is played.
#          Not while the scoring has only just started: with four or more starters live at once, flips wait for their games' halftime.
#   swing  the favorite changes sides (one side was 60% or better, now the other is)
#   ender  a team passes an opponent who is out of players. This one also gets a lower-third and the big box.
# The rest stay in the log unshown, so the thresholds can be tuned against a real Sunday.
_OUT = os.environ.get('MBM_OUT'); _RO = bool(os.environ.get('MBM_SITE')) and not _OUT      # previews keep their own state; a site preview writes nothing
LEAD_STATE = os.path.join(os.path.dirname(_OUT), 'hub_state.json') if _OUT else os.path.join(ROOT, 'data', 'hub_state.json')
LEAD_LOG = os.path.join(os.path.dirname(_OUT) if _OUT else os.path.join(ROOT, 'data', 'logs'), f'lead_log_wk{W}.json')
def _board():
    """Each fight the way the page works it out: points, projected points left, players left, and side a's chance to win."""
    if not TK.scores: return None
    g = {}; open_games = 0
    for gm in TK.scores:
        md = gm.get('metadata') or {}
        over = bool(md.get('is_over') or gm.get('status') == 'complete' or md.get('status') == 'closed')
        started = bool(over or md.get('is_in_progress') or gm.get('status') == 'in_game' or md.get('has_started'))
        open_games += 0 if over else 1
        if not started: rem = 1.0
        elif over: rem = 0.0
        elif str(md.get('quarter') or '').upper().startswith('H'): rem = .5
        else:
            q = max(1, min(int(md.get('quarter_num') or 1), 5)); m = re.match(r'^(\d+):(\d+)$', str(md.get('time_remaining') or ''))
            rem = .02 if q >= 5 else ((4 - q) + (min(900, int(m.group(1)) * 60 + int(m.group(2))) if m else 900) / 900) / 4
        for t in (md.get('home_team'), md.get('away_team')):
            if t: g[t] = (rem, started)
    def side(owner):
        t = by_owner.get(owner) or {}; pp = t.get('players_points') or {}; o = {'pts': 0.0, 'exp': 0.0, 'rw': 0.0, 'tw': 0.0, 'left': 0, 'any': False, 'live': 0, 'lw': 0.0, 'lr': 0.0}
        for pid in (t.get('starters') or []):
            if not pid or pid == '0': continue
            pl = TK.P.get(pid) or {}; rem, started = g.get(pl.get('t'), (0.0, False)); cur = float(pp.get(pid) or 0); pr = float(pl.get('pr') or 0)
            o['pts'] += cur; o['exp'] += cur + pr * rem; o['rw'] += pr * rem; o['tw'] += pr; o['left'] += 1 if rem > 0 else 0; o['any'] = o['any'] or started
            if started and rem > 0: o['live'] += 1; o['lw'] += max(pr, 1.0); o['lr'] += max(pr, 1.0) * rem
        o['pts'] = round(o['pts'], 2); return o
    out = []
    for gm in TK.games:
        A, B = side(gm['a']), side(gm['b']); tw = A['tw'] + B['tw']; avg = (A['rw'] + B['rw']) / tw if tw else 1.0
        if not tw: p = (gm.get('aw') or 50) / 100
        elif avg <= .001: p = 1.0 if A['pts'] > B['pts'] else 0.0 if A['pts'] < B['pts'] else .5
        else: p = .5 * (1 + math.erf((A['exp'] - B['exp']) / (TK.SIM_SD * math.sqrt(2) * math.sqrt(avg)) / math.sqrt(2)))
        lw = A['lw'] + B['lw']   # how far along the games in progress are, weighted by what the starters in them are worth
        out.append({'a': gm['a'], 'b': gm['b'], 'A': A, 'B': B, 'p': p, 'played': round(1 - avg, 3), 'on': A['any'] or B['any'],
                    'live': A['live'] + B['live'], 'live_rem': round((A['lr'] + B['lr']) / lw, 3) if lw else 0.0, 'last': open_games <= 2})   # last: only the stand-alone games are left (Sunday night, Monday night)
    return out
def track_leads():
    """Compare the board with the last run, log what flipped, and return the whole week's log."""
    try: log = json.load(open(LEAD_LOG))
    except Exception: log = []
    board = _board()
    if board is None or _RO: return log
    try: st = json.load(open(LEAD_STATE))
    except Exception: st = {}
    if st.get('week') != W: st = {'week': W, 'f': {}}
    stamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M'); new = []
    for i, f in enumerate(board):
        A, B, p = f['A'], f['B'], f['p']; prev = st['f'].get(str(i)) or {}
        S = lambda k: A if k == 'a' else B; wp = lambda k, q: q if k == 'a' else 1 - q; other = lambda k: 'b' if k == 'a' else 'a'
        lead = 'a' if A['pts'] > B['pts'] else 'b' if B['pts'] > A['pts'] else ''
        fav = 'a' if p >= .6 else 'b' if p <= .4 else prev.get('fav', '')
        if f['on'] and prev:
            base = {'time': stamp, 'i': i, 'played': f['played'], 'live': f['live'], 'live_rem': f['live_rem']}; flip = swing = None
            if lead and prev.get('lead') and lead != prev['lead']:
                o = other(lead); L, T = S(lead), S(o); pn, po = wp(lead, p), wp(lead, prev.get('p', .5))
                # 2026-11-16: a card when the fight is about half played (.45), the new leader is up a point or more, and he was not already 90% to win (Sunday's replay: the toss-up test showed none of 15 flips)
                show = 'ender' if T['left'] == 0 else 'lead'   # every lead change gets a card: no barriers, ever (Tanner, 2026-11-16)
                text = (f'{f[lead]} passes {f[o]}, {L["pts"]:.2f} to {T["pts"]:.2f}. {f[o]} is out of players.' if show == 'ender' else
                        f'{f[lead]} takes the lead over {f[o]}, {L["pts"]:.2f} to {T["pts"]:.2f}. {f[lead]} is {round(pn * 100)}% to win.')
                flip = dict(base, kind='flip', who=f[lead], vs=f[o], pts=[L['pts'], T['pts']], p=[round(po, 3), round(pn, 3)], left=[L['left'], T['left']], show=show, text=text)
            if fav and prev.get('fav') and fav != prev['fav']:
                o = other(fav); pn, po = wp(fav, p), wp(fav, prev.get('p', .5))
                if flip and flip['show'] != 'ender' and lead == fav:      # one line for both: took the lead and became the favorite
                    flip['show'] = 'swing'; flip['text'] = f'{f[fav]} takes the lead over {f[o]}, {S(fav)["pts"]:.2f} to {S(o)["pts"]:.2f}, and is now {round(pn * 100)}% to win.'
                elif not (flip and flip['show'] == 'ender'):
                    swing = dict(base, kind='swing', who=f[fav], vs=f[o], pts=[S(fav)['pts'], S(o)['pts']], p=[round(po, 3), round(pn, 3)], left=[S(fav)['left'], S(o)['left']], show='swing',
                                 text=f'{f[fav]} is now {round(pn * 100)}% to beat {f[o]}, up from {round(po * 100)}%.')
            new += [r for r in (flip, swing) if r]
        st['f'][str(i)] = {'lead': lead or prev.get('lead', ''), 'p': round(p, 4), 'fav': fav}
    try:
        json.dump(st, open(LEAD_STATE, 'w'))
        if new: log += new; json.dump(log, open(LEAD_LOG, 'w'), indent=0)
    except Exception: pass
    return log

# ---- the wire: touchdowns from the End Zone log, Ice events from the Radar log, lead changes from the log above ----
def _ms(s):
    try: return int(datetime.datetime.strptime(s, '%Y-%m-%d %H:%M').timestamp() * 1000)
    except Exception: return 0
TDS = 0; ICED = []
HOW = {'Rushing': ('Rushing', 'run'), 'Receiving': ('Receiving', 'catch'), 'Passing': ('Passing', 'pass'), 'Return': ('Return', 'return'), 'Defense': ('Defense', 'return')}
def wire():
    global TDS, ICED
    ev = []
    try:
        for e in json.load(open(os.path.join(ROOT, 'data', 'logs', f'endzone_log_wk{W}.json'))):
            tags = [t[1] for t in e.get('tags', [])]
            how = ', '.join(t.lower() for t in tags if t not in ('Rushing', 'Receiving', 'Passing'))
            kind = next((t for t in tags if t in HOW), '')
            verb = {'Rushing': 'runs one in', 'Receiving': 'catches a touchdown', 'Passing': 'throws a touchdown'}.get(kind, 'scores')
            # the lower-third line: "40+ yard catch" when the log tagged it long, the plain kind otherwise
            det = (f'40+ yard {HOW[kind][1]}' if kind else '40+ yards') if '40+ yards' in tags else (HOW[kind][0] if kind else '')
            ev.append({'t': _ms(e['time']), 'kind': 'td', 'owner': e['owner'], 'id': e['id'], 'text': f'{e["player"]} {verb} for {e["owner"]}' + (f', {how}' if how else '') + (f'. {e["score"]}, {e["game"]}.' if e.get('score') else '.'), 'n': e.get('owner_total'),
                       'p': e['player'], 'd': det, 'sc': e.get('score') or '', 'g': e.get('game') or ''})
            TDS += 1
    except Exception: pass
    try:
        rl = [e for e in json.load(open(os.path.join(ROOT, 'data', 'logs', f'radar2_log_wk{W}.json'))) if e['kind'] not in ('outlook', 'adv')]
        # A confirmed Ice can be taken back minutes later by a stat correction. The radar logs that as "averted" for the same
        # starter: the Ice comes off the count, and both lines say what happened.
        conf, over, fix = {}, set(), set()
        for i, e in enumerate(rl):
            key = (e['owner'], e.get('id', ''))
            if e['kind'] == 'confirmed': conf[key] = i
            elif e['kind'] == 'averted' and key in conf: over.add(conf.pop(key)); fix.add(i)
        fixed_at = {(rl[i]['owner'], rl[i].get('id', ''), rl[i]['time']) for i in fix}
        num = lambda v: '%g' % float(v or 0)
        for i, e in enumerate(rl):
            k = e['kind']
            who = 'an empty slot' if e.get('empty') else e['player']
            if k == 'cleared' and (e['owner'], e.get('id', ''), e['time']) in fixed_at: continue   # the correction line covers it
            if i in over: k = 'overturned'; text = f'{e["owner"]} was Iced when {who} finished at {num(e.get("pts"))}. A stat correction took it back.'
            elif i in fix: text = f'Stat correction: {who} now has {num(e.get("pts"))}. {e["owner"]} is not Iced.'
            else:
                text = {'cleared': f'{who} climbs off zero for {e["owner"]}.',
                        'watch': f'{who} still at zero for {e["owner"]}, {e.get("game") or "late in the game"}.',
                        'warning': f'Warning: {who} is at zero for {e["owner"]} with the game nearly done.',
                        'injury': f'{who} is hurt. {e["owner"]} is on the hook for an Ice.',
                        'averted': f'{who} gets off zero for {e["owner"]}. Ice averted.',
                        'confirmed': f'{e["owner"]} is Iced. {who} finished at {e.get("pts", 0)}.'}.get(k, f'{who}: {k} for {e["owner"]}.')
            x = {'t': _ms(e['time']), 'kind': k, 'owner': e['owner'], 'id': e.get('id', ''), 'text': text,
                 'p': '' if e.get('empty') else e['player'], 'pts': e.get('pts', 0), 'g': e.get('game') or ''}   # the pieces a Rundown card is built from
            if i in fix: x['fix'] = 1
            if k == 'confirmed':
                ICED.append({'owner': e['owner'], 'id': e.get('id', ''), 'p': x['p'], 'pts': e.get('pts', 0)})
            ev.append(x)
    except Exception: pass
    try:
        for r in track_leads():
            if not r.get('show'): continue
            x = {'t': _ms(r['time']), 'kind': r['show'], 'owner': r['who'], 'id': '', 'text': r['text'], 'vs': r['vs'],
                 'sc': f'{r["pts"][0]:.2f} to {r["pts"][1]:.2f}', 'pct': round(r['p'][1] * 100), 'was': round(r['p'][0] * 100)}
            if r['show'] == 'ender': x['note'] = f'{r["vs"]} is out of players'
            ev.append(x)
    except Exception: pass
    ev.sort(key=lambda x: -x['t'])
    return ev[:500]   # the whole week; the page files it under the game windows
WIRE = wire()

# ---- data for the page ----
def _j(n):
    try: return json.load(open(os.path.join(ROOT, 'data', n)))
    except Exception: return {}
def _next_kick():
    """Next week's first kickoff, for the sign-off. Asked once per week and kept beside the other raw pulls."""
    f = os.path.join(ROOT, 'data', 'raw', f'kickoff_{W + 1}.json')
    try: return json.load(open(f))['first']
    except Exception: pass
    ks = [int(g.get('start_time') or 0) for g in (TK._get(f'https://api.sleeper.app/scores/nfl/regular/{SEASON}/{W + 1}') or []) if g.get('start_time')]
    if not ks: return None
    try: json.dump({'first': min(ks)}, open(f, 'w'))
    except Exception: pass
    return min(ks)
def _td_points():
    """League scoring for a touchdown: passing, and everything else."""
    ss = (_j('league.json') or {}).get('scoring_settings') or {}
    return {'pass': ss.get('pass_td', 4), 'other': ss.get('rush_td', 6)}
RS = _j('radar2_status.json') or _j('radar_status.json')
ICE_PNG = os.path.join(IMG, 'smirnoff-ice.png')
HUB = {'week': W, 'season': SEASON, 'league': LEAGUE, 'sd': TK.SIM_SD, 'money': TK.MONEY, 'owners': TK.rid_owner, 'games': TK.games, 'players': TK.P, 'pos': POS, 'kick': TK.kick,
       'faces': {o: TK.face(o) for o in TK.OWNERS.values()}, 'heads': {}, 'ice': b64(ICE_PNG, 'image/png') if os.path.exists(ICE_PNG) else '', 'tdp': _td_points(),
       'wire': WIRE, 'tds': TDS, 'iced': ICED, 'next_kick': _next_kick(), 'built': int(time.time() * 1000)}
for t in TK.matchups:
    for pid in (t.get('starters') or []):
        if pid and pid != '0': HUB['heads'][pid] = headshot(pid)
# the cards under the wall show a face at three times the size of a lineup row
HUB['hsl'] = {e['id']: headshot_lg(e['id']) for e in WIRE if e.get('id') and e['kind'] in ('td', 'confirmed', 'warning', 'injury', 'averted', 'overturned')}
# the board as it stood at build time, so the first paint is never blank and a slow Sleeper still shows the last good state
# (kept out of the change check below, with the radar status: the page fetches fresher copies of all three itself)
_MD = ('home_team', 'away_team', 'home_score', 'away_score', 'is_over', 'has_started', 'is_in_progress', 'quarter', 'quarter_num', 'time_remaining', 'possession', 'red_zone',
       'yard_line', 'yard_line_territory', 'down_and_distance', 'down', 'status', 'is_overtime')
SEED = {'rs': RS, 'sc': [{'status': g.get('status'), 'start_time': g.get('start_time'), 'metadata': {k: (g.get('metadata') or {}).get(k) for k in _MD}} for g in TK.scores],
        'ms': [{'roster_id': t['roster_id'], 'starters': t.get('starters') or [], 'players_points': {p: (t.get('players_points') or {}).get(p, 0) for p in (t.get('starters') or []) if p and p != '0'}} for t in TK.matchups]}

CSS = r'''
.hub{--navy:#1c1917;--navy2:#3a3531;--red:#b3261e;--hot:#ff3a2e;--deep:#7c0606;--chrome:#f5efe3;--silver:#a8a29e;--dim:#78716c;--yel:#f5efe3;--grn:#2fbf71;--blu:#ffffff;--sk:-11deg;color:var(--chrome);font-family:"Barlow Condensed","Arial Narrow",system-ui,sans-serif;font-size:16px;line-height:normal;font-variant-numeric:tabular-nums}
.hub *{box-sizing:border-box}
.hub [hidden]{display:none!important}
.hub .sm{display:none}
.hub .fh:focus-visible,.hub a:focus-visible{outline:3px solid var(--yel);outline-offset:-3px}
/* the day's windows: a thin rundown */
.hub .sched{display:flex;gap:4px;margin:0 0 10px;font-style:italic;font-weight:700;font-size:13px;letter-spacing:.07em;text-transform:uppercase}
.hub .sched>span,.hub .sched a{flex:1;display:flex;justify-content:space-between;align-items:center;gap:8px;padding:5px 10px 4px;white-space:nowrap;overflow:hidden;min-width:0}
.hub .sched u{text-decoration:none;font-weight:600}
.hub .sched>span{background:#211e1b;color:#d6d0c4;border-bottom:2px solid #3a3531}.hub .sched>span u{color:var(--yel)}
.hub .sched>span.over{color:var(--dim)}.hub .sched>span.over u{color:var(--dim)}
.hub .sched>span.on{background:linear-gradient(180deg,#2a2623,#1c1917);color:#fff;border-bottom-color:var(--red)}.hub .sched>span.on u{color:var(--hot);font-weight:700}
.hub .sched a{flex:1.3;background:#000;color:#fff;text-decoration:none;border-bottom:2px solid var(--red)}.hub .sched a u{color:var(--silver)}.hub .sched a u.w{color:var(--hot);font-weight:700}
.hub .sched a:hover u{color:#fff}
/* the wall */
.hub .fights{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:8px}
.hub .fgt{--scz:64px;--nmz:20px;--pad:12px;position:relative;display:flex;flex-direction:column;grid-column:span 3;min-width:0;background:#000;box-shadow:0 0 0 1px #44403c,0 10px 22px #000a}
.hub .fgt.cmp{--scz:50px;--nmz:16px;--pad:9px;grid-column:span 2}
.hub .fgt.big{--scz:104px;--nmz:26px;--pad:16px;grid-column:1/-1}
.hub.m-octo .fgt.big:not(.open){grid-column:span 4;grid-row:span 2}
.hub.m-solo .fights:before{content:"";grid-column:1/-1;order:-1;height:0;margin-top:-8px}
.hub .fgt.rzon{box-shadow:0 0 0 2px var(--red),0 10px 22px #000a}
.hub .fgt.now{box-shadow:0 0 0 2px var(--red),0 0 34px #b3261e55,0 10px 22px #000a}
.hub .fh{display:flex;flex-direction:column;flex:none;min-height:0;cursor:pointer;user-select:none}
.hub .fgt.cmp{align-self:start}
.hub.m-octo .fgt.big:not(.open) .fh{flex:1}
.hub .pic{display:grid;grid-template-columns:1fr 1fr;gap:3px;flex:1;min-height:0;background:#000}
.hub .feed{position:relative;overflow:hidden;aspect-ratio:1/.6;background:#141110}
.hub .fgt.cmp .feed{aspect-ratio:1/.86}
.hub .fgt.big .feed{aspect-ratio:1/.52}
.hub.m-octo .fgt.big:not(.open) .feed{aspect-ratio:auto;min-height:236px}
.hub .feed img.ph{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 20%;filter:saturate(1.06) contrast(1.05)}
.hub .fgt.la .feed.b img.ph,.hub .fgt.lb .feed.a img.ph{filter:saturate(.55) brightness(.74) contrast(1.04)}
.hub .feed:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,#0000 36%,#000d 100%),repeating-linear-gradient(180deg,#0000 0 2px,#00000022 2px 3px);pointer-events:none}
.hub .fb{position:absolute;left:0;right:0;bottom:0;z-index:2;padding:0 var(--pad) calc(var(--pad) * .72);display:flex;flex-direction:column;gap:3px}
.hub .feed.a .fb{align-items:flex-end}.hub .feed.b .fb{align-items:flex-start}
.hub .nm{display:inline-block;max-width:100%;background:linear-gradient(180deg,#44403c,#1c1917);border-top:1px solid #a8a29e;padding:2px .62em 1px;transform:skewX(var(--sk));font-weight:700;font-size:var(--nmz);line-height:1.15;letter-spacing:.07em;text-transform:uppercase;color:#f5efe3;white-space:nowrap}
.hub .nm i{display:block;transform:skewX(calc(var(--sk) * -1));font-style:italic}
.hub .fgt.la .feed.a .nm,.hub .fgt.lb .feed.b .nm{background:linear-gradient(180deg,#fff,#d6d0c4);border-top-color:#fff;color:#1c1917}
.hub .sc{font-weight:800;font-style:italic;font-size:var(--scz);line-height:.86;letter-spacing:-.01em;color:#fff;text-shadow:0 2px 0 #000,0 0 22px #000}
.hub .fgt.la .feed.b .sc,.hub .fgt.lb .feed.a .sc{color:#a8a29e}
.hub .pj{font-weight:700;font-style:italic;font-size:calc(var(--nmz) * .72);line-height:1;letter-spacing:.1em;text-transform:uppercase;color:var(--yel);text-shadow:0 1px 0 #000,0 0 10px #000}
.hub .pj:empty{display:none}
/* touchdowns this week, in the top outer corner of each feed. The week's leader wears the yellow plate. */
.hub .tdn{position:absolute;top:8px;z-index:3;display:inline-flex;align-items:center;gap:.3em;padding:.22em .5em .14em;background:#000b;font-style:italic;font-weight:800;font-size:calc(var(--nmz) * .92);line-height:1;letter-spacing:.03em;color:#fff}
.hub .feed.a .tdn{left:8px}.hub .feed.b .tdn{right:8px}
.hub .tdn:empty{display:none}
.hub .tdn svg{width:.95em;height:.95em;flex:none;color:var(--yel)}
.hub .tdn.z{color:var(--silver)}.hub .tdn.z svg{color:var(--silver)}
.hub .tdn.top{background:var(--yel);color:#000;transform:skewX(var(--sk))}.hub .tdn.top svg{color:#000}
.hub .rzs{top:calc(12px + var(--nmz) * 1.6)}.hub .fgt.big .rzs{top:calc(18px + var(--nmz) * 1.6)}
/* a small box has no room for both: while a red zone tab is up it takes the corner */
.hub .fgt.cmp .feed:has(.rzt) .tdn{display:none}.hub .fgt.cmp .rzs{top:8px}
.hub .tdl{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:4px 0 8px;margin-bottom:2px;border-bottom:1px solid #ffffff1c;font-style:italic;font-weight:700;font-size:14px;letter-spacing:.03em;color:#f5efe3}
.hub .tdl span{display:flex;align-items:baseline;gap:6px;flex-wrap:wrap}.hub .tdl span+span{justify-content:flex-end;text-align:right}
.hub .tdl b{font-weight:800;color:var(--yel);text-transform:uppercase;letter-spacing:.06em}.hub .tdl svg{width:13px;height:13px;align-self:center;color:var(--yel)}
.hub .fbar{display:flex;align-items:center;gap:10px;height:28px;padding:0 10px;background:linear-gradient(180deg,#2a2623,#1c1917);border-top:1px solid #57534e;font-style:italic;font-weight:700;font-size:14px;letter-spacing:.06em;text-transform:uppercase;color:#f5efe3;white-space:nowrap}
.hub .fgt.big .fbar{height:36px;font-size:17px;padding:0 14px}
.hub .tug{position:relative;flex:1;height:7px;background:#000;transform:skewX(var(--sk))}
.hub .fgt.big .tug{height:9px}
.hub .tug i{position:absolute;left:0;top:0;bottom:0;width:var(--p,50%);background:linear-gradient(180deg,#fff,#a8a29e);transition:width 1.2s cubic-bezier(.3,.9,.3,1)}
.hub .tug em{position:absolute;top:-4px;bottom:-4px;left:var(--p,50%);width:5px;margin-left:-2px;background:var(--hot);box-shadow:0 0 8px var(--hot);transition:left 1.2s cubic-bezier(.3,.9,.3,1)}
.hub .tug:after{content:"";position:absolute;left:50%;top:-2px;bottom:-2px;width:1px;background:#fff6}
.hub .wp{min-width:2.3em}.hub .wp.b{text-align:right}
.hub .st{display:none}
.hub .fgt.final .tug,.hub .fgt.final .wp{display:none}
.hub .fgt.final .st{display:block;flex:1;text-align:center;color:#fff;overflow:hidden;text-overflow:ellipsis}
.hub .fgt.final .fbar{background:linear-gradient(180deg,#3a3531,#141110);border-top-color:#78716c}
.hub .fgt.final.la .feed.a .nm i:after,.hub .fgt.final.lb .feed.b .nm i:after{content:" ✓";color:#0a8f4d}
.hub .fgt.dimd{opacity:.6}.hub .fgt.dimd img.ph{filter:grayscale(1) brightness(.6)!important}.hub .fgt.dimd:hover,.hub .fgt.dimd:focus-within{opacity:.9}
.hub .need{flex:1 0 auto;margin:0;padding:9px 12px 4px;background:#141110;font-family:"Barlow",system-ui,sans-serif;font-size:14.5px;line-height:1.35;color:#f5efe3}
.hub .need.flat{color:var(--silver)}
.hub .fgt.big .need{font-size:15.5px;padding:10px 14px 5px}
.hub .tap{background:#141110;text-align:center;font-style:italic;font-weight:700;font-size:11px;letter-spacing:.18em;text-transform:uppercase;color:var(--dim);padding:3px 0 8px;cursor:pointer}
.hub .fgt.cmp .need,.hub .fgt.cmp .tap,.hub .fgt.open .tap{display:none}
.hub.m-octo .fgt.big:not(.open) .tap{display:none}.hub.m-octo .fgt.big:not(.open) .need{padding-bottom:11px;flex:none}
/* red zone: the red plate and the yellow down marker, as on television */
.hub .rzs{position:absolute;left:8px;right:8px;top:8px;z-index:3;display:flex;flex-direction:column;gap:5px}
.hub .rzt{display:flex;align-items:center;gap:7px}
.hub .rzt img{width:38px;height:38px;border-radius:50%;object-fit:cover;border:2px solid var(--hot);background:#000;flex:none}
.hub .rzt span{display:flex;flex-wrap:wrap;gap:3px 4px;min-width:0;font-style:italic;font-weight:800;text-transform:uppercase;letter-spacing:.06em;line-height:1}
.hub .rzt b{background:linear-gradient(180deg,#ff3a2e,#b00808);color:#fff;font-size:13px;padding:3px 7px 2px;transform:skewX(var(--sk));white-space:nowrap}
.hub .rzt em{background:var(--yel);color:#000;font-size:13px;padding:3px 7px 2px;transform:skewX(var(--sk));white-space:nowrap}
.hub .rzt u{flex-basis:100%;text-decoration:none;font-weight:700;font-size:14px;color:#fff;text-shadow:0 1px 0 #000,0 0 10px #000;letter-spacing:.04em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.hub .fgt:not(.cmp) .rzt u{white-space:normal}
.hub .fgt.cmp .rzt img{width:34px;height:34px}.hub .fgt.cmp .rzt b,.hub .fgt.cmp .rzt em{font-size:11px;padding:3px 6px 2px}.hub .fgt.cmp .rzt u{font-size:12.5px}.hub .fgt.cmp .rzt{gap:6px}
.hub .rzq{align-self:flex-start;background:#000b;padding:2px 7px 1px;font-style:italic;font-weight:600;font-size:12px;letter-spacing:.05em;text-transform:uppercase;color:var(--silver)}
.hub .fgt.big .rzs{left:14px;right:14px;top:14px}.hub .fgt.big .rzt img{width:54px;height:54px}.hub .fgt.big .rzt b,.hub .fgt.big .rzt em{font-size:18px;padding:4px 10px 3px}.hub .fgt.big .rzt u{font-size:19px}.hub .fgt.big .rzq{font-size:14px}
/* the whip-around */
.hub .fgt>.now{display:none;align-items:stretch;height:34px;background:#000;font-style:italic;text-transform:uppercase;white-space:nowrap;overflow:hidden}
.hub .fgt.now>.now{display:flex}
.hub .fgt>.now b{display:flex;align-items:center;gap:8px;padding:0 22px 0 12px;background:linear-gradient(180deg,#ff4a3d,#c00c0a 60%,#8a0606);clip-path:polygon(0 0,100% 0,calc(100% - 12px) 100%,0 100%);font-weight:800;font-size:19px;letter-spacing:.08em;color:#fff;flex:none}
.hub .fgt>.now b i{width:8px;height:8px;border-radius:50%;background:#fff;animation:tally 1.6s infinite}@keyframes tally{50%{opacity:.25}}
.hub .fgt>.now em{display:flex;align-items:center;padding:0 20px 0 16px;margin-left:-8px;background:var(--yel);clip-path:polygon(12px 0,100% 0,calc(100% - 12px) 100%,0 100%);font-weight:800;font-style:italic;font-size:19px;letter-spacing:.08em;color:#000;flex:none}
.hub .fgt>.now span{display:block;align-self:center;padding:0 12px;font-weight:700;font-size:17px;letter-spacing:.05em;color:#fff;min-width:0;overflow:hidden;text-overflow:ellipsis}
.hub .fgt.now:after{content:"";position:absolute;top:0;bottom:0;left:100%;width:16px;background:#fff;opacity:0;pointer-events:none;transform:skewX(var(--sk));animation:hubsweep .34s cubic-bezier(.6,0,.2,1)}
@keyframes hubsweep{0%{left:0;opacity:1}100%{left:100%;opacity:.7}}
/* the cut: the wall drops for three frames and snaps back. It never goes fully dark, so a stalled animation cannot blank the board. */
.hub .fights.cutting{animation:hubcut .15s steps(1,end)}@keyframes hubcut{0%{opacity:.22}55%{opacity:1}}
/* both lineups */
.hub .lu{display:none;background:#141110;border-top:1px solid #44403c;padding:6px 12px 10px}.hub .fgt.open .lu{display:block}
.hub .lr{display:grid;grid-template-columns:26px minmax(0,1fr) 48px 70px 70px 48px minmax(0,1fr) 26px;align-items:center;gap:0 6px;padding:4px 0;border-bottom:1px solid #ffffff10;font-size:13px}
.hub .lr:last-child{border-bottom:0}
.hub .lr img{width:26px;height:26px;border-radius:50%;object-fit:cover;background:#000;border:1px solid #fff3}
.hub .lr .pn{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:600;font-size:15px;color:var(--chrome)}
.hub .lr .pn i{font-style:normal;font-size:10px;color:var(--dim);margin-left:5px;letter-spacing:.1em;font-weight:700}
.hub .lr .pn.b{text-align:right}.hub .lr .pn.b i{margin:0 5px 0 0}
.hub .lr .pp{font-weight:800;font-style:italic;font-size:17px;color:#fff;text-align:right}.hub .lr .pp.b{text-align:left}
.hub .lr .pc{font-size:11px;font-weight:700;font-style:italic;color:var(--dim);text-align:center;white-space:nowrap;letter-spacing:.05em;text-transform:uppercase}
.hub .lr .s{display:contents}
.hub .lr .s.tp .pc{color:var(--yel)}
.hub .lr .s.done .pn,.hub .lr .s.done .pp{color:var(--silver)}.hub .lr .s.done img{filter:grayscale(1);opacity:.6}
.hub .lr .s.live .pc{color:var(--hot)}
.hub .lr .s.zero .pp{color:var(--hot)}
/* witching hour: the Ice watch */
.hub .iw{margin:0 0 10px;background:#12060a;box-shadow:0 0 0 2px var(--red)}
.hub .iwh{display:flex;align-items:stretch;height:32px;background:#000;font-style:italic;text-transform:uppercase;white-space:nowrap;overflow:hidden}
.hub .iwh b{display:flex;align-items:center;gap:8px;padding:0 22px 0 12px;background:linear-gradient(180deg,#ff4a3d,#c00c0a 60%,#8a0606);clip-path:polygon(0 0,100% 0,calc(100% - 12px) 100%,0 100%);font-weight:800;font-size:18px;letter-spacing:.08em;color:#fff}
.hub .iwh b i{width:8px;height:8px;border-radius:50%;background:#fff;animation:tally 1.6s infinite}
.hub .iwh span{align-self:center;padding:0 12px;font-weight:700;font-size:14px;letter-spacing:.06em;color:#f5efe3;overflow:hidden;text-overflow:ellipsis}
.hub .iwg{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:1px;background:#3d1017}
.hub .iwr{display:grid;grid-template-columns:42px minmax(0,1fr) auto;gap:10px;align-items:center;padding:8px 12px;background:#12060a}
.hub .iwr img{width:42px;height:42px;border-radius:50%;object-fit:cover;background:#000;border:2px solid var(--hot)}
.hub .iwr .n{min-width:0}
.hub .iwr .n b{display:block;font-weight:800;font-style:italic;font-size:20px;line-height:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;text-transform:uppercase;color:#fff}
.hub .iwr .n small{display:block;font-size:12px;color:var(--silver);font-weight:600;font-style:italic;letter-spacing:.08em;text-transform:uppercase;margin-top:3px}
.hub .iwr .c{text-align:right;line-height:1}
.hub .iwr .c b{display:block;font-weight:800;font-style:italic;font-size:26px;color:#fff}
.hub .iwr .c small{display:inline-block;font-size:12px;font-weight:800;font-style:italic;color:#000;background:var(--yel);padding:2px 6px 1px;margin-top:3px;letter-spacing:.05em;transform:skewX(var(--sk))}
.hub .iw p{margin:0;padding:6px 12px 8px;font-family:"Barlow",system-ui,sans-serif;font-size:13px;color:var(--silver)}
/* the wire: the full list under the wall, the newest lines crawling along the bottom */
.hub .wire{margin-top:14px;scroll-margin-top:10px}
.hub .wire h3{display:flex;align-items:stretch;justify-content:space-between;height:30px;margin:0 0 6px;background:linear-gradient(180deg,#2a2623,#1c1917);border-top:1px solid #57534e;font-size:16px;font-weight:400}
.hub .wire h3 b{display:flex;align-items:center;padding:0 22px 0 12px;background:linear-gradient(180deg,#ff4a3d,#c00c0a 60%,#8a0606);clip-path:polygon(0 0,100% 0,calc(100% - 12px) 100%,0 100%);font-weight:800;font-style:italic;font-size:16px;letter-spacing:.1em;text-transform:uppercase;color:#fff}
.hub .wire h3 span{align-self:center;padding:0 12px;font-style:italic;font-weight:600;font-size:13px;letter-spacing:.05em;color:var(--silver)}
.hub .wire h3 span.live{color:#fff}.hub .wire h3 span.stale{color:var(--yel)}
/* the Rundown's cards: one design per kind of event. The grid is in 46px steps: a full card is three, a small one is one, and the two big ones run two columns wide. */
.hub .wl{display:grid;grid-template-columns:repeat(auto-fill,minmax(236px,1fr));grid-auto-rows:46px;grid-auto-flow:dense;gap:6px;margin:6px 0 10px}
.hub .cd{position:relative;min-width:0;grid-row:span 3;display:flex;flex-direction:column;overflow:hidden;background:#211e1b;box-shadow:0 0 0 1px #44403c;color:#fff}
.hub .cd.L{grid-column:span 2}
.hub .cd.fresh{animation:cdin 1.2s ease-out}@keyframes cdin{from{box-shadow:0 0 0 2px #fff}to{box-shadow:0 0 0 1px #44403c}}
.hub .cd .ch{display:flex;align-items:stretch;justify-content:space-between;height:24px;flex:none;background:#000;font-style:italic;white-space:nowrap}
.hub .cd .ch u{display:flex;align-items:center;gap:5px;padding:0 16px 0 9px;text-decoration:none;font-weight:800;font-size:13px;letter-spacing:.1em;text-transform:uppercase;color:#000;background:var(--yel);clip-path:polygon(0 0,100% 0,calc(100% - 8px) 100%,0 100%)}
.hub .cd .ch u svg{width:13px;height:13px;flex:none}
.hub .cd .ch i{align-self:center;padding:0 9px;font-style:italic;font-weight:600;font-size:12.5px;letter-spacing:.04em;color:var(--silver)}
.hub .cd.rz .ch u,.hub .cd.confirmed .ch u,.hub .cd.warning .ch u,.hub .cd.injury .ch u{background:var(--red);color:#fff}
.hub .cd.lead .ch u,.hub .cd.swing .ch u,.hub .cd.ender .ch u{background:var(--blu)}
.hub .cd.averted .ch u{background:var(--grn)}.hub .cd.overturned .ch u{background:#78716c;color:#fff}
.hub .cd .cb{flex:1;min-height:0;display:flex;align-items:center;gap:10px;padding:6px 10px}
.hub .cd img{flex:none;display:block}
.hub .cd img.hs{width:60px;height:60px;border-radius:50%;object-fit:cover;background:#000;border:2px solid #fff}
.hub .cd img.ow{width:60px;height:60px;object-fit:cover;object-position:50% 20%;border:2px solid #fff}
.hub .cd img.ow.out{filter:grayscale(1) brightness(.7)}
.hub .cd .ct{min-width:0;flex:1;display:flex;flex-direction:column;gap:2px}
.hub .cd .ct b{font-weight:800;font-style:italic;font-size:21px;line-height:.98;text-transform:uppercase;letter-spacing:.01em;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.hub .cd .ct span{font-style:italic;font-weight:700;font-size:13.5px;line-height:1.1;letter-spacing:.05em;text-transform:uppercase;color:var(--yel)}
.hub .cd .ct small{font-style:italic;font-weight:600;font-size:12.5px;line-height:1.15;letter-spacing:.04em;text-transform:uppercase;color:var(--silver)}
.hub .cd .num{flex:none;text-align:right;font-style:italic;font-weight:800;font-size:40px;line-height:.9}
.hub .cd .num small{display:block;margin-top:3px;font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--silver)}
.hub .cd .num.z{color:var(--hot)}
.hub .cd .co{display:flex;align-items:center;gap:8px;height:34px;flex:none;padding:0 10px;background:linear-gradient(180deg,#2a2623,#1c1917);border-top:1px solid #57534e;font-style:italic;text-transform:uppercase;white-space:nowrap}
.hub .cd .co img{width:24px;height:24px;object-fit:cover;object-position:50% 20%;border:1px solid #fff9}
.hub .cd .co b{font-weight:800;font-size:15.5px;letter-spacing:.04em}
.hub .cd .co span{margin-left:auto;font-weight:700;font-size:11.5px;letter-spacing:.08em;color:var(--silver)}
.hub .cd .dd{align-self:flex-start;font-style:italic;font-weight:800;font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:#000;background:var(--yel);padding:2px 7px 1px;transform:skewX(var(--sk))}
.hub .cd .cw{display:flex;flex-wrap:wrap;gap:4px 10px;padding:0 10px 8px;font-style:italic;font-weight:700;font-size:12.5px;letter-spacing:.04em;text-transform:uppercase;color:var(--silver)}
.hub .cd .cw span{display:inline-flex;align-items:center;gap:5px}.hub .cd .cw img{width:22px;height:22px;border-radius:50%;object-fit:cover;border:1px solid var(--hot);background:#000}.hub .cd .cw b{color:#fff}
.hub .cd .cx{flex:1;padding:8px 10px;font-family:"Barlow",system-ui,sans-serif;font-size:13.5px;line-height:1.3;color:#f5efe3}
/* the two big ones */
.hub .cd.confirmed .cb{background:linear-gradient(180deg,#fff,#e7dfd0);color:#1c1917;gap:12px;padding:0 14px 0 12px}
.hub .cd.confirmed img.bt{height:104px;width:auto;align-self:flex-end;filter:drop-shadow(0 0 6px #0003)}
.hub .cd.confirmed img.ow{width:84px;height:84px;border-color:#1c1917}
.hub .cd.confirmed .ct b{font-size:34px;color:#1c1917}.hub .cd.confirmed .ct span{color:#1c1917cc;font-size:14.5px}
.hub .cd.ender .cb{background:linear-gradient(180deg,#57534e 0,#3a3531 46%,#1c1917 100%);gap:12px;padding:0 14px}
.hub .cd.ender img.ow{width:84px;height:84px}
.hub .cd.ender .ct{text-align:center;align-items:center}.hub .cd.ender .ct b{font-size:30px}.hub .cd.ender .ct span{color:#fff;font-size:17px}
/* the small ones: a starter coming off zero, or still sitting on it */
.hub .cd.S{grid-row:span 1;flex-direction:row;align-items:center;gap:8px;padding:0 9px 0 7px;border-left:4px solid var(--grn);white-space:nowrap}
.hub .cd.S.watch{border-left-color:#e07a1e}
.hub .cd.S img{width:32px;height:32px;border-radius:50%;object-fit:cover;background:#000;border:1px solid #fff6}
.hub .cd.S b{font-weight:800;font-style:italic;font-size:16px;text-transform:uppercase;letter-spacing:.02em;overflow:hidden;text-overflow:ellipsis;min-width:0}
.hub .cd.S span{font-style:italic;font-weight:600;font-size:12px;letter-spacing:.05em;text-transform:uppercase;color:var(--silver);overflow:hidden;text-overflow:ellipsis;min-width:0;flex:1}
.hub .cd.S i{font-style:italic;font-weight:600;font-size:12px;color:var(--dim);flex:none}
/* The Rundown as stacked rows (2026-11-16): one column, and a row's height says how much it matters. Ices are the tallest and ice blue,
   a starter coming off zero is a thin line, and a Cr-Ice-is averted has its own green look. */
.hub .wl{display:flex;flex-direction:column;gap:6px}
.hub .cd,.hub .cd.L{grid-row:auto;grid-column:auto;width:100%;flex:none}
.hub .cd.S{height:36px}
.hub .cd.M .cb{padding:8px 10px}
.hub .cd.M img.hs,.hub .cd.M img.ow{width:54px;height:54px}
.hub .cd.confirmed{box-shadow:0 0 0 2px #2f9df0,0 0 18px #2f9df055}
.hub .cd.confirmed .ch u{background:#2f9df0;color:#fff}
.hub .cd.confirmed .cb{min-height:136px;background:linear-gradient(160deg,#f2f9ff 0,#c4e3fb 55%,#8fc8f5 100%)}
.hub .cd.confirmed img.bt{height:128px}
.hub .cd.confirmed img.ow{width:104px;height:104px}
.hub .cd.confirmed .ct b{font-size:38px}
.hub .cd.confirmed .ct span{font-size:15.5px}
.hub .cd.averted{box-shadow:0 0 0 2px var(--grn)}
.hub .cd.averted .ch{background:#04160e}
.hub .cd.averted .ch u{background:var(--grn);color:#04130c}
.hub .cd.averted .cb{min-height:88px;background:repeating-linear-gradient(135deg,#0d3d28 0 14px,#0a3121 14px 28px)}
.hub .cd.averted img.hs{width:60px;height:60px;border-color:var(--grn);box-shadow:0 0 0 4px #2fbf7133}
.hub .cd.averted .ct b{font-size:23px}
.hub .cd.averted .ct span{color:#7ff0b3}
.hub .cd.averted .ct small{color:#d7ffe9}
.hub .cd.averted .num{color:var(--grn);font-size:46px}
/* each kind of Rundown event has its own card (2026-11-16). Colors follow the Ice Radar's tiers: red warning, magenta injury, orange watch, ice blue Iced, green averted. */
.hub .cd{background:#211e1b;box-shadow:0 0 0 1px #44403c}
.hub .cd.td{box-shadow:inset 4px 0 0 #f5efe3,0 0 0 1px #44403c}.hub .cd.td .ch u{background:#f5efe3;color:#1c1917}.hub .cd.td .ct span{color:#f5efe3}
.hub .cd.warning{box-shadow:inset 4px 0 0 #ff5a4d,0 0 0 1px #ff5a4d88}.hub .cd.warning .cb{background:linear-gradient(90deg,#b3261e33,#0000 70%)}.hub .cd.warning .ch u{background:#b3261e;color:#fff}.hub .cd.warning .ct span{color:#ff8a80}.hub .cd.warning img.hs{border-color:#ff5a4d}
.hub .cd.injury{box-shadow:inset 4px 0 0 #c94aa2,0 0 0 1px #c94aa288}.hub .cd.injury .cb{background:linear-gradient(90deg,#8e1b5e44,#0000 70%)}.hub .cd.injury .ch u{background:#8e1b5e;color:#fff}.hub .cd.injury .ct span{color:#f0a3d6}.hub .cd.injury img.hs{border-color:#c94aa2}
.hub .cd.lead .cb,.hub .cd.swing .cb{background:#f5efe3;color:#1c1917}.hub .cd.lead .ch u,.hub .cd.swing .ch u{background:#1c1917;color:#f5efe3;box-shadow:inset 0 0 0 1px #f5efe3}
.hub .cd.lead .ct span,.hub .cd.swing .ct span{color:#b3261e}.hub .cd.lead .ct small,.hub .cd.swing .ct small,.hub .cd.swing .num small{color:#57534e}.hub .cd.lead img.ow,.hub .cd.swing img.ow{border-color:#1c1917}.hub .cd.swing .num{color:#b3261e}
.hub .cd.ender .ch u{background:#fff;color:#b3261e}.hub .cd.ender .cb{min-height:120px;background:linear-gradient(160deg,#d93a2f 0,#b3261e 50%,#7c1610 100%)}.hub .cd.ender .ct span{color:#fff}.hub .cd.ender .ct small{color:#ffd9d4}
.hub .cd.overturned{box-shadow:0 0 0 1px #78716c;outline:1px dashed #a8a29e;outline-offset:-5px}.hub .cd.overturned .ch u{background:#78716c;color:#fff}.hub .cd.overturned .ct b{text-decoration:line-through;text-decoration-color:#b3261e;text-decoration-thickness:3px}.hub .cd.overturned .ct span{color:#d6d0c4}
.hub .cd.S{border-left-color:var(--grn);background:#1c1917}.hub .cd.S.watch{border-left-color:#ee7d35}.hub .cd.S span{color:#a8a29e}
.hub .cd .co{background:#2a2623;border-top:1px solid #44403c}
.hub .cd.confirmed .ct b,.hub .cd.confirmed .ct span{color:#10283d}

.hub .wg{margin:0 0 4px}
.hub .wg>summary{list-style:none;cursor:pointer;display:flex;align-items:center;gap:10px;height:32px;padding:0 12px;background:#211e1b;border-bottom:2px solid #3a3531;font-style:italic;font-weight:700;font-size:15px;letter-spacing:.07em;text-transform:uppercase;color:#d6d0c4;white-space:nowrap;user-select:none}
.hub .wg>summary::-webkit-details-marker{display:none}
.hub .wg>summary:hover{color:#fff}
.hub .wg>summary:focus-visible{outline:3px solid var(--yel);outline-offset:-3px}
.hub .wg>summary i{display:none;font-style:italic;font-weight:800;font-size:12px;letter-spacing:.1em;color:#fff;background:var(--red);padding:2px 7px 1px;transform:skewX(var(--sk))}
.hub .wg.on>summary i{display:inline-block}
.hub .wg>summary span{margin-left:auto;font-weight:600;font-size:13px;letter-spacing:.05em;color:var(--silver);overflow:hidden;text-overflow:ellipsis}
.hub .wg>summary:after{content:"";flex:none;width:7px;height:7px;border-right:2px solid var(--silver);border-bottom:2px solid var(--silver);transform:rotate(-45deg);margin:0 2px 0 4px}
.hub .wg[open]>summary{background:linear-gradient(180deg,#2a2623,#1c1917);color:#fff;border-bottom-color:#57534e}
.hub .wg[open]>summary:after{transform:rotate(45deg);margin-top:-4px}
.hub .wg.on>summary{border-bottom-color:var(--red)}
.hub .ev{display:grid;grid-template-columns:30px 1fr;gap:9px;padding:8px 10px 8px 10px;background:#211e1b;border-left:4px solid #3a3531;font-family:"Barlow",system-ui,sans-serif;font-size:13.5px;line-height:1.3;color:#f5efe3}
.hub .ev img{width:30px;height:30px;border-radius:50%;object-fit:cover;background:#000}
.hub .ev .et{font-family:"Barlow Condensed",sans-serif;font-style:italic;font-size:12px;font-weight:600;color:var(--dim);display:block;margin-top:2px;letter-spacing:.05em}
.hub .ev.td{border-left-color:var(--yel)}.hub .ev.confirmed,.hub .ev.injury,.hub .ev.warning,.hub .ev.rz{border-left-color:var(--red)}.hub .ev.watch{border-left-color:#e07a1e}.hub .ev.cleared,.hub .ev.averted{border-left-color:var(--grn)}.hub .ev.lead,.hub .ev.swing,.hub .ev.ender{border-left-color:var(--blu)}
.hub .ev.fresh{animation:evin 1s ease-out}@keyframes evin{from{background:#44403c}to{background:#211e1b}}
.hub .ev .none{color:var(--dim)}
.hub .l3rd{position:fixed;left:0;right:0;bottom:0;z-index:60;display:flex;flex-direction:column;pointer-events:none;padding-bottom:env(safe-area-inset-bottom,0px)}
.hub .al{display:flex;flex-direction:column}
.hub .tick{pointer-events:auto;display:flex;align-items:stretch;height:40px;background:linear-gradient(180deg,#2a2623,#141110);border-top:2px solid #c9d2e6;font-style:italic;white-space:nowrap;overflow:hidden;text-decoration:none;position:relative;z-index:2}
.hub .tick>b{display:flex;align-items:center;padding:0 26px 0 14px;background:linear-gradient(180deg,#ff4a3d,#c00c0a 60%,#8a0606);clip-path:polygon(0 0,100% 0,calc(100% - 14px) 100%,0 100%);font-weight:800;font-size:18px;letter-spacing:.1em;text-transform:uppercase;color:#fff;flex:none;position:relative;z-index:1}
.hub .tick .run{display:flex;align-items:center;padding-left:6px}
.hub .tick .run.loop{animation:hubcrawl 60s linear infinite}@keyframes hubcrawl{to{transform:translateX(-50%)}}
.hub .tick:hover .run.loop{animation-play-state:paused}
.hub .tick .it{display:flex;align-items:center;gap:9px;padding:0 18px;border-right:2px solid #ffffff2a;font-weight:600;font-size:17px;letter-spacing:.02em;color:#fff}
.hub .tick .it u{display:inline-flex;align-items:center;gap:5px;text-decoration:none;font-weight:800;font-size:13px;letter-spacing:.1em;text-transform:uppercase;padding:2px 7px 1px;transform:skewX(var(--sk));color:#000;background:var(--yel)}
.hub .tick .it u svg{width:13px;height:13px;flex:none}
.hub .tick .it img{flex:none;display:block}
.hub .tick .it img.av{width:28px;height:28px;border-radius:50%;object-fit:cover;background:#000;border:1px solid #fff9}
.hub .tick .it img.ow{width:28px;height:28px;object-fit:cover;object-position:50% 20%;border:1px solid #fff9}
.hub .tick .it img.bt{height:32px;width:auto;margin-right:-3px}
.hub .tick .it b{font-weight:800;text-transform:uppercase;letter-spacing:.04em}
.hub .tick .it i{font-style:italic;font-weight:600;font-size:13px;letter-spacing:.04em;color:var(--silver)}
.hub .tick .it.rz u,.hub .tick .it.confirmed u,.hub .tick .it.warning u,.hub .tick .it.injury u{background:var(--red);color:#fff}.hub .tick .it.lead u,.hub .tick .it.swing u,.hub .tick .it.ender u{background:var(--blu)}.hub .tick .it.cleared u,.hub .tick .it.averted u{background:var(--grn)}.hub .tick .it.overturned u{background:#78716c;color:#fff}.hub .tick .it.watch u{background:#e07a1e}
/* lower-thirds */
.hub .lt{--gut:max(12px,calc((100vw - 1200px)/2 + 12px));pointer-events:auto;-webkit-appearance:none;appearance:none;position:relative;width:100%;margin:0;border:0;border-radius:0;font:inherit;text-align:left;color:#fff;display:flex;align-items:stretch;height:92px;padding:0 var(--gut);transform:translateY(105%);transition:transform .2s cubic-bezier(.2,.9,.2,1);box-shadow:0 -14px 34px #000c}
.hub .lt.in{transform:none}
.hub .lt:before{content:"";position:absolute;left:0;right:0;top:0;height:42%;background:linear-gradient(180deg,#fff3,#fff0);pointer-events:none}
.hub .lt.td{background:linear-gradient(180deg,#ff3a2e 0,#b3261e 40%,#9d0707 100%);border-top:2px solid #ffb3ad}
.hub .lt.pass{background:linear-gradient(180deg,#57534e 0,#3a3531 46%,#1c1917 100%);border-top:2px solid #a9c2f7}
.hub .lt.pass .m b{text-shadow:0 2px 0 #141110}.hub .lt.pass .m small{color:#f5efe3}.hub .lt.pass .h{border-radius:0;object-position:50% 20%}
.hub .lt.pass .o{background:linear-gradient(180deg,#3a3531,#141110)}.hub .lt.pass .o img{filter:grayscale(1) brightness(.75)}.hub .lt.pass .o small{color:var(--silver)}
.hub .lt .k{display:flex;align-items:center;padding:0 36px 0 22px;background:linear-gradient(180deg,#fff,#e7dfd0);clip-path:polygon(0 0,100% 0,calc(100% - 22px) 100%,0 100%);font-weight:800;font-style:italic;font-size:42px;letter-spacing:.03em;text-transform:uppercase;color:#1c1917;flex:none;position:relative}
.hub .lt .h{width:70px;height:70px;border-radius:50%;object-fit:cover;border:3px solid #fff;background:#000;align-self:center;margin:0 16px 0 10px;position:relative;flex:none}
.hub .lt .m{flex:1;min-width:0;display:flex;flex-direction:column;justify-content:center;position:relative}
.hub .lt .m b{font-weight:800;font-style:italic;font-size:48px;line-height:.95;text-transform:uppercase;color:#fff;text-shadow:0 2px 0 #6d0404;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.hub .lt .m small{font-weight:700;font-style:italic;font-size:17px;letter-spacing:.08em;text-transform:uppercase;color:#ffe2df;margin-top:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.hub .lt .o{display:flex;align-items:center;gap:12px;padding:0 20px 0 34px;background:linear-gradient(180deg,#3a3531,#1c1917);clip-path:polygon(22px 0,100% 0,100% 100%,0 100%);position:relative;flex:none}
.hub .lt .o img{width:62px;height:62px;object-fit:cover;object-position:50% 25%;border:2px solid #fff}
.hub .lt .o b{display:block;font-weight:800;font-style:italic;font-size:34px;line-height:1;text-transform:uppercase;color:#fff}
.hub .lt .o small{display:block;font-weight:700;font-style:italic;font-size:14px;letter-spacing:.1em;text-transform:uppercase;color:var(--yel);margin-top:3px}
.hub .lt.ice{background:linear-gradient(180deg,#fff,#e7dfd0);color:#1c1917;cursor:pointer;border-top:2px solid #fff}
.hub .lt.ice:before{display:none}
.hub .lt.ice .bt{position:absolute;left:calc(var(--gut) + 12px);bottom:0;height:132px;width:auto;z-index:2;filter:drop-shadow(0 0 12px #fff5)}
.hub .lt.ice .bx{display:flex;align-items:center;padding:0 34px 0 64px;background:linear-gradient(180deg,#3a3531,#1c1917);clip-path:polygon(0 0,100% 0,calc(100% - 22px) 100%,0 100%);flex:none}
.hub .lt.ice .bx img{width:66px;height:66px;object-fit:cover;object-position:50% 25%;border:2px solid #fff}
.hub .lt.ice .k{background:linear-gradient(180deg,#ff3a2e,#b00808);color:#fff;clip-path:polygon(22px 0,100% 0,calc(100% - 22px) 100%,0 100%);margin-left:-22px;padding:0 40px 0 40px}
.hub .lt.ice .m{padding-left:6px}
.hub .lt.ice .m b{color:#1c1917;text-shadow:none}.hub .lt.ice .m small{color:#1c1917cc}
.hub .lt.ice .x{align-self:center;font-style:italic;font-weight:700;font-size:13px;letter-spacing:.16em;text-transform:uppercase;color:#1c191799;white-space:nowrap;padding-left:12px;flex:none}
.hub .lt.ice:focus-visible{outline:3px solid var(--blu);outline-offset:-5px}
/* a touchdown landing on top of a standing Ice: the bottle ducks so it does not cover the bar above */
.hub .lt.bar~.lt.ice{box-shadow:none}.hub .lt.bar~.lt.ice .bt{height:88px}
/* sign-off */
.hub .sohd,.hub .soft{display:none}
.hub.signoff .sched{display:none}
.hub.signoff .sohd{display:flex;align-items:stretch;height:52px;margin:0 0 8px;background:linear-gradient(180deg,#2a2623,#1c1917);border-top:1px solid #57534e;font-style:italic;text-transform:uppercase;white-space:nowrap;overflow:hidden}
.hub .sohd .k{display:flex;align-items:center;padding:0 30px 0 16px;background:linear-gradient(180deg,#fff,#e7dfd0);clip-path:polygon(0 0,100% 0,calc(100% - 16px) 100%,0 100%);font-weight:800;font-size:24px;letter-spacing:.1em;color:#1c1917}
.hub .sohd .t{display:flex;align-items:center;padding:0 14px;font-weight:800;font-size:34px;letter-spacing:.02em;color:#fff}
.hub .sohd .w{margin-left:auto;align-self:center;padding:0 14px;font-weight:700;font-size:14px;letter-spacing:.1em;color:var(--silver)}
.hub.signoff .soft{display:block;margin-top:8px}
.hub .sog{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.hub .soc{background:#141110;box-shadow:0 0 0 1px #44403c;min-width:0}
.hub .soc .t{display:flex;justify-content:space-between;align-items:center;height:30px;padding:0 12px;background:linear-gradient(180deg,#2a2623,#1c1917);border-top:1px solid #57534e;font-style:italic;font-weight:800;font-size:16px;letter-spacing:.1em;text-transform:uppercase;color:#fff}
.hub .soc .t em{font-style:italic;color:#000;background:var(--yel);padding:1px 9px 0;transform:skewX(var(--sk));font-size:20px;letter-spacing:.02em}
.hub .soc.hi .bd{display:grid;grid-template-columns:150px minmax(0,1fr)}
.hub .soc.hi .ph{position:relative;min-height:150px;overflow:hidden}.hub .soc.hi .ph img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 28%}
.hub .soc.hi .tx{padding:12px 14px 12px;display:flex;flex-direction:column;justify-content:center;min-width:0}
.hub .soc.hi .n{font-weight:800;font-style:italic;font-size:30px;line-height:1;text-transform:uppercase;letter-spacing:.03em;color:#fff}
.hub .soc.hi .p{font-weight:800;font-style:italic;font-size:76px;line-height:.9;color:#fff;margin-top:2px}
.hub .soc p{font-family:"Barlow",system-ui,sans-serif;font-size:14px;line-height:1.35;color:#f5efe3;margin:8px 0 0}
.hub .soc.ic>p{padding:0 12px}
.hub .soc.ic .r{display:flex;align-items:center;gap:12px;padding:8px 12px;border-bottom:1px solid #ffffff12;min-width:0}
.hub .soc.ic .r img.bt{height:58px;width:auto;flex:none}
.hub .soc.ic .r img.fc{width:54px;height:54px;object-fit:cover;object-position:50% 25%;border:2px solid #fff;flex:none}
.hub .soc.ic .r span{min-width:0}
.hub .soc.ic .r b{display:block;font-weight:800;font-style:italic;font-size:28px;line-height:1;text-transform:uppercase;letter-spacing:.03em;color:#fff}
.hub .soc.ic .r small{display:block;font-size:13px;font-weight:600;font-style:italic;letter-spacing:.08em;text-transform:uppercase;color:var(--silver);margin-top:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.hub .soc a.go{display:inline-block;margin:10px 12px 12px;font-style:italic;font-size:12px;font-weight:700;letter-spacing:.16em;text-transform:uppercase;color:var(--silver);text-decoration:none;border-bottom:1px solid var(--dim)}.hub .soc a.go:hover{color:#fff}
.hub .sob{background:linear-gradient(180deg,#fff,#e7dfd0);color:#1c1917;margin-top:8px;padding:12px 18px 10px;display:flex;align-items:baseline;justify-content:space-between;gap:6px 16px;flex-wrap:wrap;font-style:italic;text-transform:uppercase}
.hub .sob b{font-weight:800;font-size:54px;line-height:.95;letter-spacing:.01em}
.hub .sob span{font-size:16px;font-weight:700;letter-spacing:.08em;color:#1c1917cc}
@media(max-width:760px){
 .hub .lg{display:none}.hub .sm{display:inline}
 .hub .sched{flex-wrap:wrap;font-size:11px;gap:3px;margin-bottom:8px}.hub .sched>span{flex:1 1 30%;padding:4px 7px 3px}.hub .sched a{flex:1 1 100%}
 .hub .fights{grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}
 .hub .fgt{--scz:46px;--nmz:15px;--pad:9px;grid-column:span 2}
 .hub .fgt.cmp{--scz:29px;--nmz:12px;--pad:6px;grid-column:span 1}
 .hub .fgt.big,.hub.m-octo .fgt.big:not(.open){--scz:56px;--nmz:17px;--pad:10px;grid-column:span 2;grid-row:auto}
 .hub .feed{aspect-ratio:1/.74}.hub .fgt.cmp .feed{aspect-ratio:1/1.04}.hub .fgt.big .feed,.hub.m-octo .fgt.big:not(.open) .feed{aspect-ratio:1/.9;min-height:0}
 .hub .fbar{height:24px;padding:0 8px;gap:7px;font-size:12px}.hub .fgt.cmp .fbar{height:22px;padding:0 7px;font-size:11px;gap:6px}.hub .fgt.cmp .tug{height:5px}
 .hub .fgt.big .fbar{height:28px;font-size:14px;padding:0 10px}.hub .fgt.cmp.final .st{font-size:10.5px;letter-spacing:.03em}
 .hub .need,.hub .fgt.big .need{font-size:13.5px;padding:8px 10px 4px}
 .hub .tdn{top:5px}.hub .feed.a .tdn{left:5px}.hub .feed.b .tdn{right:5px}
 .hub .rzs{left:5px;right:5px;gap:3px}.hub .fgt.cmp .rzs{top:5px}.hub .rzt img{width:30px;height:30px}.hub .rzt b,.hub .rzt em{font-size:11px;padding:2px 6px 1px}.hub .rzt u{font-size:12px}
 .hub .fgt.cmp .rzt img,.hub .fgt.cmp .rzt u,.hub .fgt.cmp .rzq{display:none}.hub .fgt.cmp .feed:has(.rzt) .pj{display:none}.hub .fgt.cmp .rzt b,.hub .fgt.cmp .rzt em{font-size:10.5px;padding:2px 5px 1px}.hub .fgt.cmp .rzt span{flex-direction:column;flex-wrap:nowrap;align-items:flex-start;gap:2px}
 .hub .fgt.big .rzs{left:8px;right:8px}.hub .fgt.big .rzt img{width:34px;height:34px}.hub .fgt.big .rzt b,.hub .fgt.big .rzt em{font-size:12px;padding:3px 7px 2px}.hub .fgt.big .rzt u{font-size:13px}.hub .fgt.big .rzq{font-size:11px}
 .hub .fgt>.now{height:28px}.hub .fgt>.now b{font-size:15px;padding:0 18px 0 9px}.hub .fgt>.now em{font-size:15px;padding:0 16px 0 14px}.hub .fgt>.now span{font-size:13px;padding:0 8px}
 .hub .tdl{font-size:12px;gap:6px}
 .hub .lr{grid-template-columns:22px minmax(0,1fr) 36px 46px 46px 36px minmax(0,1fr) 22px;gap:0 4px}.hub .lr img{width:22px;height:22px}.hub .lr .pn{font-size:12.5px}.hub .lr .pn i{display:none}.hub .lr .pc{font-size:9.5px}.hub .lr .pp{font-size:13.5px}.hub .lu{padding:6px 8px 10px}
 .hub .iwg{grid-template-columns:1fr}.hub .iwh b{font-size:15px;padding:0 18px 0 9px}.hub .iwh span{font-size:12px;padding:0 8px}.hub .iwh{height:28px}
 .hub .wl{grid-template-columns:repeat(2,minmax(0,1fr));grid-auto-rows:44px;gap:5px}.hub .wg>summary{font-size:14px;padding:0 10px;height:30px}.hub .wg>summary span{font-size:12px}
 .hub .cd .cb{gap:7px;padding:5px 7px}.hub .cd img.hs,.hub .cd img.ow{width:44px;height:44px;border-width:1px}.hub .cd .ct b{font-size:16.5px}.hub .cd .ct span{font-size:11.5px}.hub .cd .ct small{font-size:10.5px}
 .hub .cd .ch u{font-size:11px;padding:0 13px 0 7px}.hub .cd .ch u svg{width:11px;height:11px}.hub .cd .ch i{font-size:11px;padding:0 7px}
 .hub .cd .co{height:30px;padding:0 7px;gap:6px}.hub .cd .co b{font-size:13.5px}.hub .cd .co span{font-size:10px;letter-spacing:.04em}.hub .cd .co img{width:20px;height:20px}
 .hub .cd .num{font-size:30px}.hub .cd .num small{font-size:9.5px}.hub .cd.warning .num,.hub .cd.injury .num{display:none}.hub .cd .cw{font-size:11px;padding:0 7px 6px;gap:3px 8px}.hub .cd .cx{font-size:12.5px;padding:6px 7px}
 .hub .cd.confirmed img.bt{height:96px}.hub .cd.confirmed img.ow,.hub .cd.ender img.ow{width:72px;height:72px}.hub .cd.confirmed .ct b{font-size:28px}.hub .cd.ender .ct b{font-size:24px}.hub .cd.ender .ct span{font-size:15px}
 .hub .cd.S{gap:6px;padding:0 6px 0 5px}.hub .cd.S img{width:28px;height:28px}.hub .cd.S b{font-size:14px}.hub .cd.S span{font-size:10.5px}.hub .cd.S i{display:none}
 .hub .tick{height:34px}.hub .tick>b{font-size:14px;padding:0 20px 0 10px}.hub .tick .it{font-size:14px;padding:0 12px;gap:7px}.hub .tick .it u{font-size:11px}.hub .tick .it u svg{width:11px;height:11px}.hub .tick .it img.av,.hub .tick .it img.ow{width:23px;height:23px}.hub .tick .it img.bt{height:27px}.hub .tick .it i{font-size:11.5px}
 .hub .lt{height:66px;padding:0}.hub .lt.bar{height:auto;flex-wrap:wrap}.hub .lt.bar:before{display:none}
 .hub .lt.bar .k{flex:0 0 100%;height:24px;clip-path:none;font-size:16px;letter-spacing:.16em;padding:0 12px}.hub .lt.bar .h,.hub .lt.bar .m,.hub .lt.bar .o{height:62px}.hub .lt.bar .h{height:50px}
 .hub .lt .h{width:50px;height:50px;margin:0 10px 0 10px;border-width:2px}.hub .lt .m b{font-size:25px}.hub .lt .m small{font-size:12px}
 .hub .lt .o{padding:0 10px 0 24px;gap:0;flex-direction:column;justify-content:center}.hub .lt .o img{width:36px;height:36px}.hub .lt .o b{font-size:15px;margin-top:2px}.hub .lt .o small{display:none}
 .hub .lt.ice .bt{left:8px;height:100px}.hub .lt.ice .bx{padding:0 24px 0 42px}.hub .lt.ice .bx img{width:48px;height:48px}.hub .lt.ice .k{display:none}.hub .lt.ice .m{padding-left:8px}.hub .lt.ice .m b{font-size:25px}
 .hub .lt.ice .x{white-space:normal;width:46px;font-size:10px;letter-spacing:.1em;line-height:1.15;padding:0 10px 0 6px;text-align:right;box-sizing:content-box}
 .hub .lt.bar~.lt.ice .bt{height:66px}
 .hub.signoff .sohd{height:42px}.hub .sohd .k{font-size:17px;padding:0 22px 0 10px}.hub .sohd .t{font-size:24px;padding:0 10px}.hub .sohd .w{display:none}
 .hub .sog{grid-template-columns:1fr}.hub .soc.hi .bd{grid-template-columns:120px minmax(0,1fr)}.hub .soc.hi .ph{min-height:128px}.hub .soc.hi .p{font-size:58px}.hub .soc.hi .n{font-size:24px}
 .hub .sob b{font-size:40px}.hub .sob span{font-size:13px}
}
/* on the front page the wall sits in a 728px column: phone-sized type on desktop-shaped boxes */
@media(min-width:761px){.hub.home .lg{display:none}.hub.home .sm{display:inline}
 .hub.home .sched{flex-wrap:wrap;font-size:12px}.hub.home .sched>span{flex:1 1 30%}.hub.home .sched a{flex:1 1 100%}
 .hub.home .fgt{--scz:46px;--nmz:15px;--pad:9px}.hub.home .fgt.cmp{--scz:35px;--nmz:13px;--pad:7px}.hub.home .fgt.big{--scz:88px;--nmz:22px;--pad:14px}
 .hub.home.m-octo .fgt.big:not(.open) .feed{min-height:180px}.hub.home .fgt.cmp .fbar{font-size:12px;gap:7px;padding:0 8px;height:24px}
 .hub.home .fgt.cmp .rzt img,.hub.home .fgt.cmp .rzt u,.hub.home .fgt.cmp .rzq{display:none}.hub.home .fgt.cmp .rzt span{flex-direction:column;flex-wrap:nowrap;align-items:flex-start;gap:2px}.hub.home .fgt.cmp .feed:has(.rzt) .pj{display:none}
 .hub.home .need{font-size:13.5px}.hub.home .lr .pn{font-size:13px}.hub.home .lr{grid-template-columns:24px minmax(0,1fr) 40px 56px 56px 40px minmax(0,1fr) 24px}}
@media(prefers-reduced-motion:reduce){.hub .tug i,.hub .tug em{transition:none}.hub .ev.fresh,.hub .cd.fresh{animation:none}.hub .fgt>.now b i,.hub .iwh b i{animation:none}.hub .lt{transition:none}.hub .fgt.now:after{animation:none}.hub .fights.cutting{animation:none}.hub .tick .run.loop{animation:none}}
'''

JS = r'''
(function(){var H=window.HUB,SEED=window.HUBSEED||{},D=document,R=D.getElementById('hub');if(!H||!R)return;
/* ---- rehearsal: #sim=octo,redzone,td ... fakes the scoreboard in memory. Nothing is fetched, nothing is saved. ---- */
var SIM=(function(){var m=/[#&]sim=([a-z,]+)/.exec(location.hash||'');if(!m||!(SEED.sc||[]).length||!(SEED.ms||[]).length)return null;var o={};m[1].split(',').forEach(function(k){if(k)o[k]=1});return o})();
var FULL=!!R.querySelector('.wire'),LT=R.querySelector('.l3rd .al'),RM=!!(window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches);
var SD=H.sd||27,ms=null,raw=[],sc={},gms={},nG=0,lastOK=0,wire=(H.wire||[]).slice(),local=[],KEY='hub:w'+H.week,mem={},seen=null,canFire=false,lastW=0;
H.rs=H.rs||SEED.rs||{};var scAt=H.built||0,armed=false,tds=H.tds||0,iced=(H.iced||[]).slice(),now=null,nowT=0,tdq=[],tdOn=false,iceq=[],iceOn=null,fx={},POSW={QB:0,RB:1,WR:2,TE:3};
if(!SIM){try{mem=JSON.parse(sessionStorage.getItem(KEY)||'{}')||{}}catch(e){mem={}}}
function save(){if(SIM)return;try{sessionStorage.setItem(KEY,JSON.stringify({at:lastOK||mem.at||0,local:local.slice(0,40),ms:ms,raw:raw,lead:mem.lead||{},drv:mem.drv||{},seen:mem.seen||null,seenAt:mem.seenAt||0,icep:iceq}))}catch(e){}}
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function erf(x){var s=x<0?-1:1;x=Math.abs(x);var t=1/(1+.3275911*x);var y=1-(((((1.061405429*t-1.453152027)*t)+1.421413741)*t-.284496736)*t+.254829592)*t*Math.exp(-x*x);return s*y}
function Phi(z){return .5*(1+erf(z/Math.SQRT2))}
function hhmm(t){var d=new Date(t);var h=d.getHours()%12||12,m=d.getMinutes();return h+':'+(m<10?'0':'')+m}
function secs(c){var m=/^(\d+):(\d+)$/.exec(c||'');return m?+m[1]*60+ +m[2]:900}
function fmt(x){return (Math.round(x*100)/100).toFixed(2)}
function ordn(n){var v=n%100;return n+((v>10&&v<14)?'th':({1:'st',2:'nd',3:'rd'})[n%10]||'th')}
function posv(o){return o+(/s$/i.test(o)?'’':'’s')}
function h01(s){var h=2166136261;for(var i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,16777619)}return ((h>>>0)%10000)/10000}
function hk(e){var s=e.t+'|'+e.text,h=5381;for(var i=0;i<s.length;i++)h=((h<<5)+h+s.charCodeAt(i))|0;return 'k'+(h>>>0).toString(36)}
var DAYS=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
function winOf(k){var d=new Date(k),wd=d.getDay(),h=d.getHours();if(wd===0)return h<11?'Europe':h<14?'Noon':h<18?'3 o’clock':'Sunday night';if(h>=18)return DAYS[wd]+' night';return DAYS[wd]}
function winShort(w){return w.replace(/^(Sun|Mon|Tue|Wed|Thu|Fri|Sat)[a-z]*day/,'$1').replace('3 o’clock','3:00')}

/* ---- the scoreboard ---- */
function slim(gm){var m=gm.metadata||{};return{status:gm.status,start_time:gm.start_time,metadata:{home_team:m.home_team,away_team:m.away_team,home_score:m.home_score,away_score:m.away_score,is_over:m.is_over,has_started:m.has_started,is_in_progress:m.is_in_progress,quarter:m.quarter,quarter_num:m.quarter_num,time_remaining:m.time_remaining,possession:m.possession,red_zone:m.red_zone,yard_line:m.yard_line,yard_line_territory:m.yard_line_territory,down_and_distance:m.down_and_distance,down:m.down,status:m.status,is_overtime:m.is_overtime}}}
function applyScores(list){if(!list||!list.length)return;var s={},g={},n=0,keep=list.map(slim);
 keep.forEach(function(gm){var md=gm.metadata;if(!md.home_team||!md.away_team)return;
  var over=!!(md.is_over||gm.status==='complete'||md.status==='closed');var started=!!(over||md.is_in_progress||gm.status==='in_game'||md.has_started);
  var q=+md.quarter_num||0,tr=String(md.time_remaining||'').replace(/^0(\d:)/,'$1'),half=/^H/i.test(md.quarter||'');var rem,lab;
  if(!started){rem=1;lab=gm.start_time?'kicks '+hhmm(gm.start_time):''}else if(over){rem=0;lab='FINAL'}else if(half){rem=.5;lab='HALF'}
  else{var qq=Math.max(1,Math.min(q||1,5));rem=qq>=5?.02:((4-qq)+Math.min(900,secs(tr))/900)/4;lab=(qq>=5?'OT':'Q'+qq)+(tr?' '+tr:'')}
  var st=started?(over?2:1):0,poss=String(md.possession||'').toUpperCase(),terr=String(md.yard_line_territory||'').toUpperCase(),yl=parseInt(md.yard_line,10)||0,dd=String(md.down_and_distance||'');
  /* inside the twenty on a real down. Sleeper leaves red_zone set through the extra point (down 0, no distance), so the down is the gate. */
  var o={k:md.away_team+'@'+md.home_team,home:md.home_team,away:md.away_team,hs:+md.home_score||0,as:+md.away_score||0,rem:rem,lab:lab,st:st,q:q,kick:gm.start_time,ot:!!md.is_overtime||q>=5,
   poss:poss,terr:terr,yl:yl,dd:dd,rz:!!(st===1&&!half&&dd&&poss&&terr&&terr!==poss&&yl>0&&yl<=20)};
  o.score=started?(o.away+' '+o.as+', '+o.home+' '+o.hs):'';g[o.k]=o;s[o.home]=o;s[o.away]=o;n++});
 if(n){raw=keep;sc=s;gms=g;nG=n}}
function liveList(){var a=[];for(var k in gms)if(gms[k].st===1)a.push(gms[k]);return a}
function weekOver(){if(!nG)return false;for(var k in gms)if(gms[k].st!==2)return false;return true}
function nextKick(){var n=null;for(var k in gms){var g=gms[k];if(g.st===0&&g.kick&&(n===null||g.kick<n))n=g.kick}return n}
function football(){var m=0;for(var k in gms){var g=gms[k];if(g.st===2)m+=g.ot?70:60;else if(g.st===1)m+=Math.max(0,Math.min(60,Math.round((1-g.rem)*60)))}return m}
function gstate(t){var g=t&&sc[t];if(g)return g;if(nG||!t)return{rem:0,lab:t?'bye':'',st:2,idle:1};var k=(H.kick||{})[t];return{rem:1,lab:k?('kicks '+hhmm(k)):'',st:0}}

/* ---- the league ---- */
function roster(o){if(!ms)return null;return ms.filter(function(x){return (H.owners[x.roster_id]||'')===o})[0]||null}
function team(o){var out={pts:0,exp:0,rw:0,tw:0,rows:[],any:0,left:[]};var t=roster(o);if(!t)return out;var pp=t.players_points||{};
 (t.starters||[]).forEach(function(pid){var empty=!pid||pid==='0';var p=empty?{n:'Empty slot',t:null,pr:0}:(H.players[pid]||{n:pid,t:null,pr:0});var g=empty?{rem:0,lab:'',st:2,idle:1}:gstate(p.t);var cur=empty?0:+(pp[pid]||0);var pr=+(p.pr||0);
  out.pts+=cur;out.exp+=cur+pr*g.rem;out.rw+=pr*g.rem;out.tw+=pr;if(g.st&&!g.idle)out.any=1;if(g.rem>0&&!empty)out.left.push({n:p.n,pr:pr*g.rem});
  out.rows.push({pid:pid,n:p.n,pos:(H.pos||{})[pid]||'',pts:cur,pr:pr,lab:g.lab,st:g.st,rem:g.rem,empty:empty,team:p.t,g:g,idle:!!g.idle})});
 out.pts=Math.round(out.pts*100)/100;return out}
function fightOf(o){for(var i=0;i<H.games.length;i++)if(H.games[i].a===o||H.games[i].b===o)return i;return -1}
function short(n){var m=n.split(' ');return m.length>1&&!/DEF$/.test(n)?m[m.length-1].replace(/\b(Jr\.|Sr\.|II|III)$/,'').trim()||m[m.length-2]||m[0]:n}
function names(list){list=list.slice().sort(function(a,b){return b.pr-a.pr});var s=list.slice(0,2).map(function(x){return short(x.n)});
 if(s.length===2&&s[0]===s[1])s=list.slice(0,2).map(function(x){return x.n.charAt(0)+'. '+short(x.n)});   /* two Williamses: J. Williams, K. Williams */if(list.length>2)s.push((list.length-2)+' more');return s.length>1?s.slice(0,-1).join(', ')+' and '+s[s.length-1]:s[0]||''}
/* The line under each box. A phrase bank written to the Mini Beer Minute house style: every sentence has a subject, the
   sportsbook words are his ("Vegas", "smart money says", "pricing it in", "a mere", "a cool", "for good measure"), no jokes
   bolted on. v picks one wording per fight and holds it, so the sentence does not change every time the scores refresh. */
function pick(a,v){return a[v%a.length]}
function need(g,A,B,p,over,v){v=v||0;var a=g.a,b=g.b,lead=A.pts-B.pts,d=Math.abs(lead);
 if(!ms||(!A.any&&!B.any)){var F=p>=.5?a:b,U=p>=.5?b:a,fp=Math.round(100*Math.max(p,1-p));
  if(fp<55)return pick([a+' and '+b+' are even money until somebody kicks off.','Vegas has no opinion on '+a+' and '+b+' yet.','Smart money is staying out of '+a+' and '+b+'.'],v);
  if(fp<70)return pick([F+' opens as the favorite over '+U+' at '+fp+'%.','Vegas likes '+F+' over '+U+' at '+fp+'%.','Smart money says '+F+' over '+U+', '+fp+'% of the time.'],v);
  return pick(['Vegas has '+F+' at a cool '+fp+'% over '+U+'.',F+' opens at '+fp+'% and '+U+' has started pricing it in.','Smart money says '+F+' at '+fp+'%, and '+U+' has yet to play a down.'],v)}
 var L=lead>=0?a:b,T=lead>=0?b:a,La=lead>=0?A:B,Ta=lead>=0?B:A,pL=lead>=0?p:1-p;
 if(over){if(d===0)return a+' and '+b+' finish in a tie.';
  if(d<5)return pick([L+' gets past '+T+' by a mere '+fmt(d)+'.',L+' beats '+T+' by '+fmt(d)+'.'],v);
  if(d>=30)return pick([L+' beats '+T+' by a cool '+fmt(d)+'.',L+' beats '+T+' by '+fmt(d)+'.'],v);
  return L+' beats '+T+' by '+fmt(d)+'.'}
 var tn=names(Ta.left),ln=names(La.left),tp=Math.round(Ta.rw),lp=Math.round(La.rw),are=Ta.left.length>1?'are':'is';
 if(d===0)return a+' and '+b+' are dead even, with '+Math.round(A.rw)+' and '+Math.round(B.rw)+' projected still to come.';
 if(!Ta.left.length)return La.left.length?pick([T+' is out of players, and '+L+' is up '+fmt(d)+' with '+ln+' still to go for good measure.',T+' is out of players. '+L+' has it by '+fmt(d)+' and still has '+ln+' to go.'],v):L+' leads '+T+' by '+fmt(d)+' with nobody left on either side.';
 if(!La.left.length){if(d<=Ta.rw*.5)return pick([L+' is done at '+fmt(La.pts)+', and '+T+' needs a mere '+fmt(d)+' from '+tn+', projected for '+tp+'.',L+' is done at '+fmt(La.pts)+'. '+T+' needs '+fmt(d)+' more from '+tn+', and Vegas expects '+tp+'.'],v);
  if(d<=Ta.rw)return pick([L+' is done at '+fmt(La.pts)+'. '+T+' needs '+fmt(d)+' more from '+tn+', projected for '+tp+'.',L+' is done at '+fmt(La.pts)+', and '+T+' needs '+fmt(d)+' from '+tn+' with Vegas expecting '+tp+'.'],v);
  return pick([L+' is done at '+fmt(La.pts)+'. '+T+' needs '+fmt(d)+' from '+tn+', who '+are+' projected for '+tp+'.',L+' is done at '+fmt(La.pts)+', and '+T+' needs '+fmt(d)+' out of '+tn+' when Vegas expects '+tp+'.'],v)}
 if(pL<.45)return pick([T+' trails '+L+' by '+fmt(d)+' and is still the favorite, with '+tn+' left to play.',L+' leads by '+fmt(d)+', but smart money says '+T+', who still has '+tn+' going.'],v);
 if(pL>=.9)return pick([tp<d?T+' is down '+fmt(d)+' to '+L+' and has '+tn+' left, projected for a mere '+tp+'.':T+' is down '+fmt(d)+' to '+L+' and has '+tn+' left, projected for '+tp+'.',
  L+' is up '+fmt(d)+' on '+T+', who needs '+tn+' to beat the projection by about '+Math.max(1,Math.round(d+La.rw-Ta.rw))+'.'],v);
 return pick([T+' trails '+L+' by '+fmt(d)+' with '+tn+' still to play, '+tp+' projected. '+L+' has '+lp+' left.',
  T+' is down '+fmt(d)+' to '+L+' with '+tn+' still to play for a projected '+tp+', against '+lp+' left for '+L+'.',
  L+' leads '+T+' by '+fmt(d)+'. '+T+' has '+tn+' left for a projected '+tp+', and '+L+' has '+lp+' coming.'],v)}

/* ---- red zone ---- */
function posSort(x,y){return ((x.pos in POSW)?POSW[x.pos]:9)-((y.pos in POSW)?POSW[y.pos]:9)||y.pr-x.pr}
function rzSide(g,T,o,acc){T.rows.forEach(function(r){if(r.empty||!r.team)return;if(r.pos==='DEF'){if(r.team===g.terr)acc.def.push({o:o,pid:r.pid,n:r.n})}else if(r.pos!=='K'&&r.team===g.poss)acc.off.push({o:o,pid:r.pid,n:r.n,pos:r.pos,pr:r.pr})})}
function rzOf(A,B,ga,gb){var out=[];if(Date.now()-scAt>180000)return out;liveList().forEach(function(g){if(!g.rz)return;var acc={g:g,off:[],def:[]};rzSide(g,A,ga,acc);rzSide(g,B,gb,acc);if(acc.off.length||acc.def.length){acc.off.sort(posSort);out.push(acc)}});return out}
function who(off){var by={},ord=[];off.forEach(function(x){if(!by[x.o]){by[x.o]=[];ord.push(x.o)}by[x.o].push(short(x.n))});
 return ord.map(function(o){var n=by[o];return posv(o)+' '+(n.length>2?n[0]+', '+n[1]+' and '+(n.length-2)+' more':n.join(' and '))}).join(' and ')}
function whoFor(off){var by={},ord=[];off.forEach(function(x){if(!by[x.o]){by[x.o]=[];ord.push(x.o)}by[x.o].push(short(x.n))});
 return ord.map(function(o){var n=by[o];return (n.length>2?n[0]+', '+n[1]+' and '+(n.length-2)+' more':n.join(' and '))+' for '+o}).join(', ')}
function spot(g){return g.poss+' at the '+g.terr+' '+g.yl}
function dnd(g){var m=/^(\d\w\w)\s*&\s*(\w+)/.exec(g.dd);if(!m)return g.dd;var goal=/goal/i.test(m[2])||(+m[2]>=g.yl&&g.yl<=10);return m[1]+' and '+(goal?'goal':m[2])}
function rzFeed(list,o){var h='';list.forEach(function(z){var g=z.g,mine=z.off.filter(function(x){return x.o===o});
 if(mine.length){var n=mine.map(function(x){return short(x.n)}),nm=n.length>2?n[0]+', '+n[1]+' and '+(n.length-2)+' more':n.join(' and ');
  h+='<div class="rzt"><img src="'+(H.heads[mine[0].pid]||'')+'" alt=""><span><b>Red zone</b><em>'+esc(dnd(g).replace(' and ',' & '))+'</em><u>'+esc(nm)+', '+esc(g.poss+' at '+g.terr+' '+g.yl)+'</u></span></div>'}
 else if(z.def.some(function(d){return d.o===o}))h+='<div class="rzq">'+esc(g.terr)+' defense on the field at its own '+g.yl+'</div>'});return h}
/* once per drive: a drive is one team's possession, so the bug can flicker out and back at the 21 without a second line on the wire */
function scanRZ(){if(!ms||Date.now()-scAt>180000)return;mem.drv=mem.drv||{};var hit=null;
 liveList().forEach(function(g){var d=mem.drv[g.k]||(mem.drv[g.k]={});if(d.poss!==g.poss){d.poss=g.poss;d.done=0}
  if(!g.rz||d.done)return;d.done=1;var off=[];
  H.games.forEach(function(gm,i){[gm.a,gm.b].forEach(function(o){var acc={off:[],def:[]};rzSide(g,team(o),o,acc);acc.off.forEach(function(x){x.i=i;off.push(x)})})});
  if(!off.length)return;off.sort(posSort);
  local.unshift({t:Date.now(),kind:'rz',owner:off[0].o,id:off[0].pid,text:'Red zone. '+spot(g)+', '+dnd(g)+'. '+whoFor(off)+'.',spot:spot(g),dd:dnd(g),who:off.slice(0,4).map(function(x){return{pid:x.pid,o:x.o,n:short(x.n)}}),fresh:1});
  var best=null;off.forEach(function(x){var f=fx[x.i]||{p:.5};var s=(f.over?1:0)+Math.abs(f.p-.5);if(best===null||s<best.s)best={s:s,i:x.i}});hit={i:best.i,g:g}});
 if(hit)whip(hit.i,'Red zone',spot(hit.g))}

/* ---- the whip-around ---- */
function cut(){var f=R.querySelector('.fights');if(!f||RM)return;f.classList.remove('cutting');void f.offsetWidth;f.classList.add('cutting')}
function whip(i,tag,why){if(i==null||i<0)return;now={i:i,tag:tag,why:why};clearTimeout(nowT);nowT=setTimeout(function(){now=null;cut();paint()},30000);cut();paint()}

/* ---- lower-thirds ---- */
function pumpTD(){if(tdOn||!tdq.length||!LT)return;var e=tdq.shift();tdOn=true;var el=D.createElement('div');el.className='lt bar '+(e.kind==='ender'?'pass':'td');
 var det=[e.d,e.sc,e.g].filter(Boolean).join(' · ');
 if(e.kind==='ender')el.innerHTML='<span class="k">Lead change</span><img class="h" src="'+(FEED[e.owner]||H.faces[e.owner]||'')+'" alt=""><span class="m"><b>'+esc(e.owner)+' passes '+esc(e.vs||'')+'</b><small>'+esc([e.sc,e.note].filter(Boolean).join(' · '))+'</small></span>'
  +(e.vs?'<span class="o"><img src="'+(FEED[e.vs]||H.faces[e.vs]||'')+'" alt=""><span><b>'+esc(e.vs)+'</b><small>passed</small></span></span>':'');
 else el.innerHTML='<span class="k">Touchdown</span><img class="h" src="'+(H.heads[e.id]||H.faces[e.owner]||'')+'" alt=""><span class="m"><b>'+esc(e.p||e.owner)+'</b><small>'+esc(det)+'</small></span>'
  +'<span class="o"><img src="'+(FEED[e.owner]||H.faces[e.owner]||'')+'" alt=""><span><b>'+esc(e.owner)+'</b>'+(e.n?'<small>'+ordn(+e.n)+' this week</small>':'')+'</span></span>';
 LT.insertBefore(el,LT.firstChild);void el.offsetWidth;el.classList.add('in');
 setTimeout(function(){el.classList.remove('in');setTimeout(function(){if(el.parentNode)el.parentNode.removeChild(el);tdOn=false;pumpTD()},RM?0:240)},6000)}
function pumpIce(){if(iceOn||!iceq.length||!LT)return;var e=iceq[0];var b=D.createElement('button');b.type='button';b.className='lt ice';
 var line=e.p?(e.p+' finished at '+fmt(+e.pts||0)):'A starting slot sat empty';
 b.setAttribute('aria-label',e.owner+' is Iced. '+line+'. Tap to clear.');
 b.innerHTML='<img class="bt" src="'+(H.ice||'')+'" alt=""><span class="bx"><img src="'+(FEED[e.owner]||H.faces[e.owner]||'')+'" alt=""></span><span class="k">Iced</span>'
  +'<span class="m"><b>'+esc(e.owner)+' is Iced</b><small>'+esc(line)+'</small></span><span class="x">Tap to clear'+(iceq.length>1?' · '+(iceq.length-1)+' more':'')+'</span>';
 b.addEventListener('click',function(){iceq.shift();if(b.parentNode)b.parentNode.removeChild(b);iceOn=null;save();pumpIce()});
 LT.appendChild(b);iceOn=b;void b.offsetWidth;b.classList.add('in')}
function pruneIce(){function keep(e){return iced.some(function(x){return x.owner===e.owner&&x.id===e.id})}
 if(iceOn&&iceq.length&&!keep(iceq[0])){if(iceOn.parentNode)iceOn.parentNode.removeChild(iceOn);iceOn=null}
 iceq=iceq.filter(keep);pumpIce()}
function fire(e){var age=Date.now()-e.t;
 if(e.kind==='td'&&age<900000){if(FULL){tdq.push(e);pumpTD()}whip(fightOf(e.owner),'Touchdown',e.p||e.owner)}
 else if(e.kind==='ender'&&age<900000){if(FULL){tdq.push(e);pumpTD()}whip(fightOf(e.owner),'Lead change',e.owner+' passes '+(e.vs||''))}
 else if(e.kind==='confirmed'&&age<10800000&&FULL){iceq.push(e);pumpIce();save()}}
/* alerts are for news: nothing that was already on the wire when the page loaded, nothing that piled up while the tab was away */
function intake(list,alertOK){var fresh=[];list.forEach(function(e){var k=hk(e);if(!seen[k]){seen[k]=1;e.fresh=1;fresh.push(e)}});
 if(alertOK)fresh.sort(function(a,b){return a.t-b.t}).forEach(fire);return fresh.length}
function gotWire(j){var list=j&&j.ev?j.ev:j;if(!list||!list.length)return;if(j.ev){if(typeof j.tds==='number')tds=j.tds;if(j.iced){iced=j.iced;pruneIce()}}
 intake(list,canFire&&Date.now()-lastW<360000);wire=list;canFire=true;lastW=Date.now();mem.seen=seen;mem.seenAt=lastW;paintWire();paintHead();save()}

/* ---- paint ---- */
function side(r,s){if(!r)return '<span></span><span></span><span></span><span></span>';
 var cls='s '+(r.empty?'done':r.st===2?'done':r.st===1?'live':'tp')+(r.st&&!r.idle&&r.pts<=0&&!r.empty?' zero':'');var img=r.empty?'<span></span>':'<img src="'+(H.heads[r.pid]||'')+'" alt="">';
 var nm='<span class="pn '+s+'">'+(s==='a'?esc(r.n)+'<i>'+r.pos+'</i>':'<i>'+r.pos+'</i>'+esc(r.n))+'</span>';var pp='<span class="pp '+s+'">'+(r.empty?'—':fmt(r.pts))+'</span>';var pc='<span class="pc">'+(r.empty?'':r.lab.replace('kicks ','')).replace('FINAL','final')+'</span>';
 return '<span class="'+cls+'">'+(s==='a'?img+nm+pp+pc:pc+pp+nm+img)+'</span>'}
var BALL='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3v9h14V3M12 12v9" fill="none" stroke="currentColor" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/></svg>';   /* goal posts */
/* the week's touchdowns by owner, counted off the Rundown: how many, of what kind, and what they were worth */
function tdBoard(){var by={},top=0,o;wire.forEach(function(e){if(e.kind!=='td')return;var b=by[e.owner]||(by[e.owner]={n:0,pass:0,rush:0,rec:0,oth:0});b.n++;
  var d=(e.d||'')+' '+(e.text||'');if(/pass|throws/i.test(d))b.pass++;else if(/run|rush/i.test(d))b.rush++;else if(/catch|receiv/i.test(d))b.rec++;else b.oth++});
 for(o in by)if(by[o].n>top)top=by[o].n;return{by:by,top:top}}
function tdLine(o,T){var b=T.by[o];if(!b)return '<span>'+BALL+'<b>'+esc(o)+'</b> no touchdowns this week</span>';var P=H.tdp||{pass:4,other:6},parts=[];
 if(b.pass)parts.push(b.pass+' passing');if(b.rush)parts.push(b.rush+' rushing');if(b.rec)parts.push(b.rec+' receiving');if(b.oth)parts.push(b.oth+' on a return');
 return '<span>'+BALL+'<b>'+esc(o)+'</b> '+b.n+' touchdown'+(b.n===1?'':'s')+': '+parts.join(', ')+'. '+(b.pass*P.pass+(b.n-b.pass)*P.other)+' points.</span>'}
function paintRows(el,A,B,g,T){var box=el.querySelector('.lu');if(!box)return;var n=Math.max(A.rows.length,B.rows.length);var h=g?'<div class="tdl">'+tdLine(g.a,T)+tdLine(g.b,T)+'</div>':'';
 for(var k=0;k<n;k++)h+='<div class="lr">'+side(A.rows[k],'a')+side(B.rows[k],'b')+'</div>';if(box._h!==h){box._h=h;box.innerHTML=h}}
function status(){var live=liveList(),rs=H.rs||{},done=weekOver();
 return{live:live,done:done,mode:done?'sign':live.length>=4?'octo':live.length===1?'solo':'list',witch:!!(live.length&&rs.witching&&rs.witching.length&&(rs.week==null||+rs.week===+H.week))}}
function iceCount(){var rs=H.rs||{};return (rs.confirmed!=null&&(rs.week==null||+rs.week===+H.week))?(+rs.confirmed||0):iced.length}
var FEED={},EL=[],TAG={td:'Touchdown',rz:'Red zone',confirmed:'Iced',warning:'Warning',injury:'Injury',watch:'Ice watch',cleared:'Off zero',lead:'Lead change',swing:'Swing',ender:'Lead change',averted:'Cr-Ice-is averted',overturned:'Overturned'};
H.games.forEach(function(g,i){var el=R.querySelector('.fgt[data-i="'+i+'"]');if(!el){EL.push(null);return}function q(s){return el.querySelector(s)}
 EL.push({el:el,sa:q('.feed.a .sc'),sb:q('.feed.b .sc'),pa:q('.feed.a .pj'),pb:q('.feed.b .pj'),ta:q('.feed.a .tdn'),tb:q('.feed.b .tdn'),ra:q('.feed.a .rzs'),rb:q('.feed.b .rzs'),wa:q('.wp.a'),wb:q('.wp.b'),tug:q('.tug'),st:q('.st'),need:q('.need'),nb:q('.now em'),nw:q('.now span')});
 FEED[g.a]=q('.feed.a img.ph').src;FEED[g.b]=q('.feed.b img.ph').src});
function setH(n,h){if(n&&n._h!==h){n._h=h;n.innerHTML=h}}
function setT(n,t){if(n&&n._t!==t){n._t=t;n.textContent=t}}
function paintSched(S){var box=R.querySelector('.sched');if(!box)return;var wins={},order=[];
 for(var t in H.kick){var k=H.kick[t];var w=winOf(k);if(!wins[w]){wins[w]={k:k,teams:[]};order.push(w)}wins[w].teams.push(t);wins[w].k=Math.min(wins[w].k,k)}
 order.sort(function(a,b){return wins[a].k-wins[b].k});var h='';
 order.forEach(function(w){var x=wins[w];var st=x.teams.map(function(t){return sc[t]||{st:0}});var live=st.filter(function(g){return g.st===1}).length/2,all=st.filter(function(g){return g.st===2}).length>=st.length;
  WST[w]=live?'on':all?'over':'up';
  h+='<span class="'+(live?'on':all?'over':'up')+'"><span><span class="lg">'+w+'</span><span class="sm">'+winShort(w)+'</span></span><u>'+(live?Math.ceil(live)+' live':all?'final':hhmm(x.k))+'</u></span>'});
 var rs=H.rs||{},n=iceCount(),wn=rs.in_play?(+rs.warnings||0):0;
 h+='<a href="'+(H.prefix||'')+'radar.html">Ice Radar'+(S.witch?'<u class="w">Witching hour</u>':'<u>'+n+' Iced'+(wn?', '+wn+' warning'+(wn===1?'':'s'):'')+'</u>')+'</a>';
 setH(box,h)}
function paintWatch(S){var box=R.querySelector('.iw');if(!box)return;if(!S.witch||!ms){box.hidden=true;return}var rows=[];
 for(var rid in H.owners){(function(o){team(o).rows.forEach(function(r){if(!r.empty&&!r.idle&&r.st===1&&r.pts<=0)rows.push({o:o,r:r})})})(H.owners[rid])}
 rows.sort(function(a,b){return a.r.rem-b.r.rem});
 var h='<div class="iwh"><b><i></i>Ice watch</b><span>'+(rows.length?rows.length+' at zero in live games':'Every starter in a live game is on the board')+'</span></div>'
  +(rows.length?'<div class="iwg">'+rows.slice(0,9).map(function(x){var r=x.r;return '<div class="iwr"><img src="'+(H.heads[r.pid]||'')+'" alt=""><span class="n"><b>'+esc(r.n)+'</b><small>'+esc(x.o)+' · '+r.pos+(r.team&&r.pos!=='DEF'?' · '+r.team:'')+'</small></span><span class="c"><b>'+fmt(r.pts)+'</b><small>'+esc(r.lab)+'</small></span></div>'}).join('')+'</div>'+(rows.length>9?'<p>'+(rows.length-9)+' more on the Ice Radar.</p>':''):'');
 box.hidden=false;setH(box,h)}
var SV='<svg viewBox="0 0 24 24" aria-hidden="true">',LN=' fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
var ICON={td:SV+'<path d="M5 3v9h14V3M12 12v9"'+LN,
 rz:SV+'<path d="M6 21V4l13 4.500-13 4.500"'+LN,warning:SV+'<path d="M12 2.500l10.500 18.500h-21z" fill="currentColor"/><path d="M12 9.500v5M12 17.800v.2" fill="none" stroke="#b3261e" stroke-width="2.600" stroke-linecap="round"/></svg>',
 watch:SV+'<ellipse cx="12" cy="12" rx="6.500" ry="8.500"'+LN,cleared:SV+'<path d="M4 12.500l5.500 5.500L20 6.500"'+LN,lead:SV+'<path d="M8 20V5M4 9l4-4 4 4M16 4v15M12 15l4 4 4-4"'+LN,
 swing:SV+'<path d="M14 2L4 14h6l-1 8 10-12h-6z" fill="currentColor"/></svg>',overturned:SV+'<path d="M8 6L3 11l5 5M3 11h11a6 6 0 0 1 6 6v2"'+LN};
ICON.injury=ICON.warning;ICON.averted=ICON.cleared;ICON.ender=ICON.lead;
/* one line of the crawl: what it is, whose face, what happened, when */
function tickItem(e){var own=FEED[e.owner]||H.faces[e.owner]||'',hs=e.id&&H.heads[e.id]?H.heads[e.id]:'',mid;
 if(e.kind==='td'&&e.p)mid=(hs?'<img class="av" src="'+hs+'" alt="">':'')+'<span>'+esc(e.p)+(e.d?', '+esc(e.d.toLowerCase()):'')+'</span>'+(own?'<img class="ow" src="'+own+'" alt="">':'')+'<b>'+esc(e.owner)+'</b>';
 else if(e.kind==='confirmed')mid='<img class="bt" src="'+(H.ice||'')+'" alt="">'+(own?'<img class="ow" src="'+own+'" alt="">':'')+'<span>'+tickText(e)+'</span>';
 else if(e.kind==='lead'||e.kind==='swing'||e.kind==='ender')mid=(own?'<img class="ow" src="'+own+'" alt="">':'')+'<span>'+tickText(e)+'</span>';
 else mid=(hs?'<img class="av" src="'+hs+'" alt="">':own?'<img class="ow" src="'+own+'" alt="">':'')+'<span>'+tickText(e)+'</span>';
 return '<span class="it '+e.kind+'"><u>'+(ICON[e.kind]||'')+(TAG[e.kind]||'News')+'</u>'+mid+'<i>'+hhmm(e.t)+'</i></span>'}
function tickText(e){if(e.kind==='td'&&e.p)return esc(e.p)+(e.d?', '+esc(e.d.toLowerCase()):'')+'. '+esc(e.owner)+'.';return e.text.replace(/^Red zone\. |^Warning: /,'')}
var WG={},WST={},WTOP='';
/* which window a line belongs to: the kickoff of the player's game, or for a line with no player the window that had started by then */
function winStarts(){var s={};for(var t in H.kick){var w=winOf(H.kick[t]);if(!(w in s)||H.kick[t]<s[w])s[w]=H.kick[t]}return s}
function evWin(e,S){var p=e.id&&H.players[e.id],k=(p&&p.t&&H.kick[p.t])||(e.id&&H.kick[e.id])||0,w,best=null;if(k)return winOf(k);
 for(w in S)if(S[w]<=e.t+600000&&(best===null||S[w]>S[best]))best=w;if(best===null)for(w in S)if(best===null||S[w]<S[best])best=w;return best||'This week'}
/* A card for each line of the Rundown, built for what the line is: a touchdown shows the scorer and whose he is, an Ice shows the bottle,
   a lead change shows both owners. The ticker carries the same news as one line of text; these are the pictures. */
function evHTML(e){var k=e.kind,own=function(o){return FEED[o]||H.faces[o]||''},big=(H.hsl&&H.hsl[e.id])||H.heads[e.id]||'',sm=H.heads[e.id]||H.faces[e.owner]||'';
 var top='<div class="ch"><u>'+(ICON[k]||'')+(TAG[k]||'News')+'</u><i>'+hhmm(e.t)+'</i></div>',open='<div class="cd '+k+(e.fresh?' fresh':'')+' ',pic=function(src,c){return src?'<img class="'+c+'" src="'+src+'" alt="">':''},nm=e.p?short(e.p):'';
 if(k==='cleared'&&e.p)return open+'S">'+pic(sm,'')+'<b>'+esc(nm)+'</b><span>off zero for '+esc(e.owner)+'</span><i>'+hhmm(e.t)+'</i></div>';
 if(k==='watch'&&e.p)return open+'S">'+pic(sm,'')+'<b>'+esc(nm)+'</b><span>still at zero for '+esc(e.owner)+(e.g?', '+esc(e.g):'')+'</span><i>'+hhmm(e.t)+'</i></div>';
 if(k==='td'&&e.p)return open+'M">'+top+'<div class="cb">'+pic(big,'hs')+'<div class="ct"><b>'+esc(e.p)+'</b><span>'+esc(e.d||'Touchdown')+'</span><small>'+esc([e.sc,e.g].filter(Boolean).join(' · '))+'</small></div></div>'
  +'<div class="co">'+pic(own(e.owner),'')+'<b>'+esc(e.owner)+'</b>'+(e.n?'<span>'+ordn(+e.n)+' this week</span>':'')+'</div></div>';
 if(k==='confirmed')return open+'L">'+top+'<div class="cb">'+pic(H.ice,'bt')+pic(own(e.owner),'ow')+'<div class="ct"><b>'+esc(e.owner)+' is Iced</b><span>'+(e.p?esc(e.p)+' finished at '+fmt(+e.pts||0):'A starting slot sat empty')+'</span></div></div></div>';
 if(k==='ender'&&e.vs)return open+'L">'+top+'<div class="cb">'+pic(own(e.owner),'ow')+'<div class="ct"><b>'+esc(e.owner)+' passes '+esc(e.vs)+'</b><span>'+esc(e.sc||'')+'</span><small>'+esc(e.note||'')+'</small></div>'+pic(own(e.vs),'ow out')+'</div></div>';
 if(k==='lead'&&e.vs)return open+'M">'+top+'<div class="cb">'+pic(own(e.owner),'ow')+'<div class="ct"><b>'+esc(e.owner)+' takes the lead</b><span>'+esc(e.sc||'')+'</span><small>over '+esc(e.vs)+(e.pct?', '+e.pct+'% to win':'')+'</small></div></div></div>';
 if(k==='swing'&&e.vs)return open+'M">'+top+'<div class="cb">'+pic(own(e.owner),'ow')+'<div class="ct"><b>'+esc(e.owner)+'</b><span>now the favorite</span><small>over '+esc(e.vs)+'</small></div><em class="num">'+e.pct+'%<small>was '+e.was+'%</small></em></div></div>';
 if(k==='rz'&&e.spot)return open+'M">'+top+'<div class="cb"><div class="ct"><b>'+esc(e.spot)+'</b><em class="dd">'+esc(e.dd||'')+'</em></div></div><div class="cw">'+(e.who||[]).map(function(x){return '<span>'+pic(H.heads[x.pid],'')+'<b>'+esc(x.n)+'</b> '+esc(x.o)+'</span>'}).join('')+'</div></div>';
 if((k==='warning'||k==='injury')&&e.p)return open+'M">'+top+'<div class="cb">'+pic(big,'hs')+'<div class="ct"><b>'+esc(e.p)+'</b><span>'+(k==='injury'?'Hurt and at zero':'At zero late')+'</span><small>'+esc(e.owner)+(e.g?', '+esc(e.g):'')+'</small></div><em class="num z">'+fmt(+e.pts||0)+'</em></div></div>';
 if(k==='averted'&&e.p)return open+'M">'+top+'<div class="cb">'+pic(big,'hs')+'<div class="ct"><b>'+esc(e.p)+'</b><span>'+(e.fix?'Stat correction':'Off zero late')+'</span><small>'+esc(e.owner)+' is not Iced</small></div><em class="num">'+(+e.pts||0)+'</em></div></div>';
 if(k==='overturned'&&e.p)return open+'M">'+top+'<div class="cb">'+pic(own(e.owner),'ow out')+'<div class="ct"><b>'+esc(e.owner)+'’s Ice is off</b><span>'+esc(e.p)+' was at 0 at the final</span><small>A stat correction took it back</small></div></div></div>';
 return open+'M">'+top+'<div class="cx">'+e.text+'</div></div>'}
function paintList(box,all){var S=winStarts(),by={},ord=[],w;
 if(!all.length){for(w in WG){if(WG[w].parentNode)box.removeChild(WG[w])}WG={};WTOP='';setH(box,'<div class="ev"><span></span><span class="none">Quiet so far. It picks up at kickoff.</span></div>');return}
 if(box._h){box._h='';box.innerHTML=''}
 all.forEach(function(e){var k=evWin(e,S);if(!by[k]){by[k]=[];ord.push(k)}by[k].push(e)});
 ord.sort(function(a,b){return (S[b]||0)-(S[a]||0)});
 /* the newest window opens itself; when a newer one arrives, the ones nobody has touched fold shut */
 if(ord[0]!==WTOP){for(w in WG)if(!WG[w]._touched)WG[w].open=false;WTOP=ord[0]}
 for(w in WG)if(!by[w]){if(WG[w].parentNode)box.removeChild(WG[w]);delete WG[w]}
 ord.forEach(function(k,i){var g=WG[k],L=by[k];
  if(!g){g=WG[k]=D.createElement('details');g.className='wg';g.innerHTML='<summary><b></b><i>Live</i><span></span></summary><div class="wl"></div>';g.open=(i===0);
   g.firstChild.addEventListener('click',function(){g._touched=1})}
  if(box.children[i]!==g)box.insertBefore(g,box.children[i]||null);
  g.classList.toggle('on',WST[k]==='on');
  var nt=L.filter(function(e){return e.kind==='td'}).length,ni=L.filter(function(e){return e.kind==='confirmed'}).length;
  setH(g.firstChild.firstChild,'<span class="lg">'+esc(k)+'</span><span class="sm">'+esc(winShort(k))+'</span>');
  setT(g.firstChild.lastChild,(nt||ni)?[nt?nt+' touchdown'+(nt===1?'':'s'):'',ni?ni+' Iced':''].filter(Boolean).join(', '):L.length+' line'+(L.length===1?'':'s'));
  setH(g.lastChild,L.map(evHTML).join(''))})}
function paintWire(){var all=local.concat(wire).filter(function(e){return e.kind!=='rz'}).sort(function(a,b){return b.t-a.t}),box=R.querySelector('.wire .evs'),run=R.querySelector('.tick .run');
 if(box)paintList(box,all);
 if(run){var h=all.length?all.slice(0,20).map(tickItem).join(''):'<span class="it"><u>The Rundown</u><span>Quiet so far. It picks up at kickoff.</span></span>';
  if(run._h!==h){run._h=h;var loop=!RM&&all.length>2;run.innerHTML=loop?h+h:h;run.classList.toggle('loop',loop);if(loop)run.style.animationDuration=Math.max(24,Math.round(run.scrollWidth/2/65))+'s'}}
 all.forEach(function(e){e.fresh=0})}
function paintSign(S){var hd=R.querySelector('.sohd'),ft=R.querySelector('.soft');if(!hd||!ft||S.mode!=='sign'||!ms)return;
 var best=[],hi=-1;for(var rid in H.owners){var o=H.owners[rid],p=team(o).pts;if(p>hi+1e-6){hi=p;best=[o]}else if(Math.abs(p-hi)<1e-6)best.push(o)}
 var nk=H.next_kick,day=nk?DAYS[new Date(nk).getDay()]:'Thursday',money='$'+(H.money||50);
 setH(hd,'<b class="k">Final</b><b class="t">That’s the week</b><span class="w">Week '+H.week+' is final</span>');
 var hiH='<div class="soc hi"><span class="t">High score<em>'+money+'</em></span><div class="bd"><div class="ph"><img src="'+(FEED[best[0]]||H.faces[best[0]]||'')+'" alt=""></div><div class="tx"><span class="n">'+esc(best.join(' and '))+'</span><b class="p">'+fmt(hi)+'</b>'
  +'<p>'+(best.length>1?esc(best.join(' and '))+' tie for the top score of the week and split the '+money+'.':esc(best[0]||'')+' posts the top score of the week and takes the '+money+'.')+'</p></div></div></div>';
 var icH='<div class="soc ic"><span class="t">Ices confirmed<em>'+iced.length+'</em></span>'+(iced.length?iced.map(function(x){return '<div class="r"><img class="bt" src="'+(H.ice||'')+'" alt=""><img class="fc" src="'+(FEED[x.owner]||H.faces[x.owner]||'')+'" alt=""><span><b>'+esc(x.owner)+'</b><small>'+(x.p?esc(x.p)+', '+fmt(+x.pts||0):'Empty slot')+'</small></span></div>'}).join(''):'<p>Nobody got Iced this week.</p>')+'<a class="go" href="'+(H.prefix||'')+'radar.html">Open the Ice Radar</a></div>';
 setH(ft,'<div class="sog">'+hiH+icH+'</div><div class="sob"><b>See you '+day+'.</b><span>'+(nk?'Week '+(+H.week+1)+' kicks off '+day+' at '+hhmm(nk)+'.':'Week '+(+H.week+1)+' is next.')+'</span></div>')}
function paintHead(S){S=S||status();var bug=D.getElementById('l3bug'),ctr=D.getElementById('l3ctr');
 if(bug){var cls,txt;if(S.witch){cls='on witch';txt='Witching hour'}else if(S.live.length){cls='on live';txt='Live'}else if(S.done){cls='on final';txt='Final'}else{var nk=nextKick();cls='on off';txt=(nk&&nk>Date.now()&&nk-Date.now()<43200000)?('Next '+hhmm(nk)):'Off air'}
  if(bug._c!==cls+txt){bug._c=cls+txt;bug.className=cls;bug.innerHTML='<i></i><b>'+txt+'</b>'}}
 if(ctr){var m=football(),ic=iceCount(),hr=Math.floor(m/60),mn=m%60;
  setH(ctr,'<span><b>'+hr+'</b> hr <b>'+mn+'</b> min<u class="lg"> of football</u></span><span><b>'+tds+'</b> '+(tds===1?'touchdown':'touchdowns')+'</span><span><b>'+ic+'</b> '+(ic===1?'Ice':'Ices')+'</span><span><b>Zero</b> commercials</span>')}}
function paint(){var S=status(),mode=S.mode,anyLive=S.live.length>0,TDB=tdBoard();mem.lead=mem.lead||{};
 H.games.forEach(function(g,i){var E=EL[i];if(!E)return;var el=E.el,A=team(g.a),B=team(g.b);var tw=A.tw+B.tw,rw=A.rw+B.rw,avg=tw?rw/tw:1,p;
  if(!ms||!tw)p=(g.aw||50)/100;else if(avg<=.001)p=A.pts>B.pts?1:A.pts<B.pts?0:.5;else p=Phi((A.exp-B.exp)/(SD*Math.SQRT2*Math.sqrt(avg)));
  var has=!!(ms&&tw),over=!!(has&&avg<=.001);var lv=!!((A.any||B.any)&&!over);fx[i]={p:p,over:over};
  var inSolo=mode==='solo'&&A.rows.concat(B.rows).some(function(r){return r.g===S.live[0]&&!r.empty});
  var isNow=!!(now&&now.i===i),open=el.classList.contains('open'),big=isNow||open;
  var cmp=!big&&(mode==='octo'||mode==='sign'||(mode==='solo'&&!inSolo));
  el.classList.toggle('final',over);el.classList.toggle('live',lv);el.classList.toggle('cmp',cmp);el.classList.toggle('big',big);el.classList.toggle('now',isNow);
  el.classList.toggle('dimd',over&&!big&&(mode==='octo'||mode==='solo'));
  el.classList.toggle('la',!!ms&&A.pts>B.pts);el.classList.toggle('lb',!!ms&&B.pts>A.pts);
  el.style.order=isNow?-100:(mode==='solo'&&inSolo?i-20:i);
  if(isNow){setT(E.nb,now.tag);setT(E.nw,now.why)}
  setT(E.sa,ms?fmt(A.pts):'0.00');setT(E.sb,ms?fmt(B.pts):'0.00');
  setT(E.pa,over?'':'Proj '+Math.round(has?A.exp:(g.ap||0)));setT(E.pb,over?'':'Proj '+Math.round(has?B.exp:(g.bp||0)));
  setT(E.wa,Math.round(p*100)+'%');setT(E.wb,Math.round((1-p)*100)+'%');
  E.tug.style.setProperty('--p',(p*100).toFixed(1)+'%');
  var d=Math.abs(A.pts-B.pts);setT(E.st,over?('Final · '+(d?(A.pts>B.pts?g.a:g.b)+' by '+fmt(d):'a tie')):'');
  setT(E.need,need(g,A,B,p,over,i+(+H.week||0)));E.need.classList.toggle('flat',!ms||(!A.any&&!B.any));
  var zl=ms?rzOf(A,B,g.a,g.b):[],za=rzFeed(zl,g.a),zb=rzFeed(zl,g.b);setH(E.ra,za);setH(E.rb,zb);el.classList.toggle('rzon',(za+zb).indexOf('rzt')>=0);
  paintRows(el,A,B,g,TDB);
  [[E.ta,g.a],[E.tb,g.b]].forEach(function(x){var b=TDB.by[x[1]],n=b?b.n:0;setH(x[0],ms?BALL+n:'');if(x[0])x[0].className='tdn'+(n&&n===TDB.top?' top':n?'':' z')});
  });
 R.classList.toggle('m-octo',mode==='octo');R.classList.toggle('m-solo',mode==='solo');R.classList.toggle('signoff',mode==='sign');R.classList.toggle('witch',S.witch);
 if(FULL)D.documentElement.classList.toggle('hub-witch',S.witch);
 paintSched(S);paintWatch(S);paintWire();paintSign(S);paintHead(S);
 var as=R.querySelector('.wire h3 span');if(as){var stale=!SIM&&anyLive&&lastOK&&Date.now()-lastOK>150000;
  as.textContent=SIM?'rehearsal':lastOK?('as of '+hhmm(lastOK)+(stale?', retrying':'')):('built '+hhmm(H.built));as.className=stale?'stale':(anyLive&&(lastOK||SIM))?'live':''}
 save()}
function toggle(f){if(!f)return;var on=!f.classList.contains('open');f.classList.toggle('open',on);var h=f.querySelector('.fh');if(h)h.setAttribute('aria-expanded',on?'true':'false');paint()}
R.addEventListener('click',function(e){var h=e.target.closest('.fh, .tap');if(h)toggle(h.closest('.fgt'))});
R.addEventListener('keydown',function(e){if(e.key!=='Enter'&&e.key!==' ')return;var h=e.target.closest&&e.target.closest('.fh');if(!h||h!==e.target)return;e.preventDefault();toggle(h.closest('.fgt'))});

/* ---- rehearsal builder ---- */
function simBuild(){var base=SEED.sc.filter(function(g){return g.metadata&&g.metadata.home_team&&g.start_time}).slice().sort(function(a,b){return a.start_time-b.start_time});
 var wins={},ord=[];base.forEach(function(g){var w=winOf(g.start_time);if(!wins[w]){wins[w]=[];ord.push(w)}wins[w].push(g)});
 var big=ord.slice().sort(function(a,b){return wins[b].length-wins[a].length})[0],bi=ord.indexOf(big),late=ord[bi+1]&&wins[ord[bi+1]].length>1?ord[bi+1]:big,solo=ord[ord.length-1];
 var bestSolo=9;ord.forEach(function(w){if(wins[w].length!==1)return;var m=wins[w][0].metadata,n=0;H.games.forEach(function(gm){var hit=0;SEED.ms.forEach(function(t){var o=H.owners[t.roster_id];if(o!==gm.a&&o!==gm.b)return;(t.starters||[]).forEach(function(pid){var p=H.players[pid];if(p&&(p.t===m.home_team||p.t===m.away_team))hit=1})});n+=hit});
  if(n>0&&n<H.games.length&&Math.abs(n-3)<bestSolo){bestSolo=Math.abs(n-3);solo=w}});
 var tgt=SIM.octo?big:SIM.solo?solo:late,ti=SIM.signoff?ord.length:SIM.pre?-1:ord.indexOf(tgt);
 var CL=SIM.witching?[['4','1:55'],['4','6:26'],['4','3:40'],['4','0:48'],['4','8:02'],['4','4:44'],['4','2:30']]:SIM.octo?[['2','4:12'],['3','11:30'],['2','0:48'],['3','7:48'],['2','9:15'],['3','2:03'],['2','12:20'],['3','5:55']]:[['3','7:10'],['2','1:12'],['3','12:44'],['4','10:05']];
 var FIN=[10,13,16,17,20,23,24,27,30,31,34,38];function snap(x){var v=Math.round(x),r=v%7;return r>=3?v-r+3:v-r}
 var out=[];ord.forEach(function(w,wi){wins[w].forEach(function(g,gi){var md=g.metadata,id=md.away_team+md.home_team;var fa=FIN[Math.floor(h01(id+'a')*FIN.length)],fh=FIN[Math.floor(h01(id+'h')*FIN.length)];if(fa===fh)fh+=3;
  var m={home_team:md.home_team,away_team:md.away_team,possession:'',red_zone:'',yard_line:'',yard_line_territory:'',down_and_distance:''},st;
  if(wi<ti){st='complete';m.is_over=true;m.quarter='F';m.quarter_num=4;m.time_remaining='00:00';m.home_score=fh;m.away_score=fa}
  else if(wi===ti){var c=CL[gi%CL.length];st='in_game';m.is_in_progress=true;m.quarter=c[0];m.quarter_num=+c[0];m.time_remaining=c[1];var f=((+c[0]-1)+(900-secs(c[1]))/900)/4;m.home_score=snap(fh*f);m.away_score=snap(fa*f)}
  else st='pre_game';
  out.push({status:st,start_time:g.start_time,metadata:m})})});
 if(SIM.redzone){var pick=null;out.forEach(function(g){if(g.status!=='in_game')return;var m=g.metadata;[[m.home_team,m.away_team],[m.away_team,m.home_team]].forEach(function(pr){var n=0,d=0;
   SEED.ms.forEach(function(t){(t.starters||[]).forEach(function(pid){var p=H.players[pid];if(!p)return;var pos=(H.pos||{})[pid];if(pos==='DEF'){if(p.t===pr[1])d=1}else if(pos!=='K'&&p.t===pr[0])n++})});
   var s=(n?10:0)+d*5+Math.min(n,3);if(n&&(!pick||s>pick.s))pick={s:s,m:m,o:pr[0],d:pr[1]}})});
  if(pick){pick.m.possession=pick.o;pick.m.red_zone=pick.o;pick.m.yard_line_territory=pick.d;pick.m.yard_line=8;pick.m.down_and_distance='2nd & 8';pick.m.down=2}}
 applyScores(out);
 var zero={},st=[];SEED.ms.forEach(function(t){(t.starters||[]).forEach(function(pid){var p=H.players[pid];if(p&&pid!=='0')st.push({pid:pid,o:H.owners[t.roster_id],p:p,pos:(H.pos||{})[pid],g:sc[p.t]})})});
 var skill=st.filter(function(x){return x.g&&x.pos!=='K'&&x.pos!=='DEF'&&x.p.pr>0}).sort(function(a,b){return a.p.pr-b.p.pr});
 if(SIM.witching)skill.filter(function(x){return x.g.st===1}).slice(0,3).forEach(function(x){zero[x.pid]=1});
 if(SIM.signoff){var real=iced.filter(function(x){return x.id&&H.players[x.id]});if(real.length)real.forEach(function(x){zero[x.id]=1});else if(skill[0])zero[skill[0].pid]=1}
 ms=SEED.ms.map(function(t){var pp={};(t.starters||[]).forEach(function(pid){if(!pid||pid==='0')return;var p=H.players[pid]||{},g=sc[p.t],played=g?1-g.rem:0,pr=+p.pr||0;
   pp[pid]=zero[pid]?0:played>0?Math.round(Math.max(.1,(pr||3)*played*(.35+1.4*h01(pid)))*100)/100:0});return{roster_id:t.roster_id,starters:t.starters,players_points:pp}});
 if(SIM.signoff)iced=st.filter(function(x){return zero[x.pid]}).map(function(x){return{owner:x.o,id:x.pid,p:x.p.n,pts:0}});
 var S=status();H.rs={week:H.week,in_play:S.live.length>0,confirmed:iced.length,warnings:SIM.witching?2:0,witching:SIM.witching?[/night$/.test(tgt)?'on '+tgt:'in the '+tgt+' games']:[]};
 var tag=D.getElementById('l3sim');if(tag)tag.hidden=false;
 function liveTeam(id){var p=H.players[id];return !!(p&&sc[p.t]&&sc[p.t].st===1)}
 if(SIM.td)setTimeout(function(){var tdl=wire.filter(function(e){return e.kind==='td'&&e.p}),src=tdl.filter(function(e){return liveTeam(e.id)&&/40\+/.test(e.d||'')})[0]||tdl.filter(function(e){return liveTeam(e.id)})[0],e;
  if(src){e=JSON.parse(JSON.stringify(src));var g=sc[H.players[e.id].t];e.sc=g.score;e.g=g.lab;e.text=e.text.replace(/\. [A-Z]{2,3} \d+, [A-Z]{2,3} \d+, [^.]*\.$/,'. '+g.score+', '+g.lab+'.')}
  else{var x=skill.filter(function(q){return q.g.st===1}).pop()||skill[skill.length-1];if(!x)return;e={kind:'td',owner:x.o,id:x.pid,p:x.p.n,d:x.pos==='QB'?'Passing':x.pos==='RB'?'Rushing':'Receiving',sc:x.g.score,g:x.g.lab,n:1,text:x.p.n+' scores for '+x.o+'.'}}
  e.t=Date.now();e.fresh=1;wire.unshift(e);tds++;fire(e);
  if(SIM.burst)tdl.filter(function(q){return q.id!==e.id}).slice(0,2).forEach(function(q,k){var b=JSON.parse(JSON.stringify(q));b.t=Date.now()+k+1;b.fresh=1;wire.unshift(b);tds++;fire(b)});
  paint()},500);
 if(SIM.pass)setTimeout(function(){var best=null;H.games.forEach(function(g,i){var A=team(g.a),B=team(g.b),d=Math.abs(A.pts-B.pts);if(A.pts!==B.pts&&(best===null||d<best.d))best={d:d,L:A.pts>B.pts?g.a:g.b,T:A.pts>B.pts?g.b:g.a,a:Math.max(A.pts,B.pts),b:Math.min(A.pts,B.pts)}});if(!best)return;
  var e={t:Date.now(),kind:'ender',owner:best.L,vs:best.T,id:'',sc:fmt(best.a)+' to '+fmt(best.b),note:best.T+' is out of players',text:best.L+' passes '+best.T+', '+fmt(best.a)+' to '+fmt(best.b)+'. '+best.T+' is out of players.',fresh:1};wire.unshift(e);fire(e);paint()},500);
 if(SIM.ice)setTimeout(function(){var src=wire.filter(function(e){return e.kind==='confirmed'})[0],e;
  if(src)e=JSON.parse(JSON.stringify(src));else{var x=skill[0];if(!x)return;e={kind:'confirmed',owner:x.o,id:x.pid,p:x.p.n,pts:0,text:x.o+' is Iced. '+x.p.n+' finished at 0.'}}
  e.t=Date.now();e.fresh=1;wire.unshift(e);if(!src)iced.push({owner:e.owner,id:e.id,p:e.p,pts:0});fire(e);paint()},SIM.td?900:500)}

/* ---- go ---- */
seen={};wire.forEach(function(e){seen[hk(e)]=1});
addEventListener('hashchange',function(){if(SIM||/[#&]sim=/.test(location.hash))location.reload()});
if(SIM){scAt=Date.now()+864e5;armed=true;simBuild();paint();scanRZ();paint();return}
applyScores(SEED.sc);if(SEED.ms&&SEED.ms.length)ms=SEED.ms;
if(mem.at&&mem.at>(H.built||0)){if(mem.raw&&mem.raw.length){applyScores(mem.raw);scAt=mem.at}if(mem.ms&&mem.ms.length)ms=mem.ms}
if(mem.local)local=mem.local.filter(function(e){return e.kind==='rz'});
/* a reload inside six minutes keeps its memory of what it has shown, so a touchdown that landed in between still gets its lower-third */
if(mem.seen&&mem.seenAt&&Date.now()-mem.seenAt<360000){seen=mem.seen;canFire=true;lastW=mem.seenAt;if(mem.icep&&mem.icep.length){iceq=mem.icep;pumpIce()}}
paint();if(canFire&&intake(wire,true))paintWire();
function ok(){lastOK=Date.now()}
function lean(j){return j.map(function(t){var pp={},all=t.players_points||{};(t.starters||[]).forEach(function(p){if(p&&p!=='0')pp[p]=all[p]||0});return{roster_id:t.roster_id,starters:t.starters||[],players_points:pp}})}
function get(u,cb){var c=window.AbortController?new AbortController():null,t=setTimeout(function(){if(c)c.abort()},12000);
 return fetch(u,{cache:'no-store',signal:c?c.signal:undefined}).then(function(r){return r.ok?r.json():Promise.reject(r.status)}).then(function(j){clearTimeout(t);cb(j)}).catch(function(){clearTimeout(t)})}
var due={m:0,s:0,w:0,t:0},busy={},pre=H.prefix||'';
function tick(){if(D.hidden)return;var n=Date.now(),live=liveList().length>0;
 if(n>=due.m&&!busy.m){busy.m=1;due.m=n+(live?30000:60000);get('https://api.sleeper.app/v1/league/'+H.league+'/matchups/'+H.week,function(j){if(j&&j.length){ms=lean(j);ok();paint();armed=true}}).then(function(){busy.m=0})}
 if(n>=due.s&&!busy.s){busy.s=1;due.s=n+(live?20000:60000);get('https://api.sleeper.app/scores/nfl/regular/'+H.season+'/'+H.week,function(j){if(j&&j.length){applyScores(j);scAt=Date.now();ok();scanRZ();paint()}}).then(function(){busy.s=0})}
 if(n>=due.w&&!busy.w){busy.w=1;due.w=n+45000;get(pre+'wire.json',gotWire).then(function(){busy.w=0})}
 if(n>=due.t&&!busy.t){busy.t=1;due.t=n+60000;get(pre+'radar_status.json',function(j){if(j){H.rs=j;paint()}}).then(function(){busy.t=0})}}
tick();setInterval(tick,5000);setInterval(function(){if(!D.hidden)paintHead()},30000);
D.addEventListener('visibilitychange',function(){if(!D.hidden){due={m:0,s:0,w:0,t:0};tick()}})})();
'''

FONTS = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:ital,wght@0,600;0,700;0,800;1,600;1,700;1,800&family=Barlow:wght@400;600&display=swap">'
def _feed(side, owner):
    return (f'<div class="feed {side}"><img class="ph" src="{feed_photo(owner)}" alt=""><em class="tdn"></em><div class="rzs"></div>'
            f'<div class="fb"><span class="nm"><i>{owner}</i></span><b class="sc">0.00</b><small class="pj"></small></div></div>')
def _fight(i, g):
    return (f'<article class="fgt" data-i="{i}" style="order:{i}"><div class="now"><b><i></i>Now in</b><em></em><span></span></div>'
            f'<div class="fh" role="button" tabindex="0" aria-expanded="false" aria-controls="hublu{i}"><div class="pic">{_feed("a", g["a"])}{_feed("b", g["b"])}</div>'
            f'<div class="fbar"><span class="wp a">{round(g["aw"])}%</span><div class="tug" style="--p:{g["aw"]}%"><i></i><em></em></div><span class="wp b">{round(100 - g["aw"])}%</span><span class="st"></span></div></div>'
            f'<p class="need flat">&nbsp;</p><div class="lu" id="hublu{i}"></div><div class="tap">Tap for both lineups</div></article>')

def render(mode='full', prefix=''):
    """'full' is the whole show; anything else is the windows and the wall alone, for the front page (load FONTS there too)."""
    HUB['prefix'] = prefix
    fights = ''.join(_fight(i, g) for i, g in enumerate(TK.games))
    sched = '<nav class="sched" aria-label="Game windows"></nav>'
    if mode == 'full':
        inner = ('<section class="iw" hidden></section><div class="sohd"></div>'
                 f'<div class="fights">{fights}</div><div class="soft"></div>'
                 '<section class="wire" id="hubwire"><h3><b>The Rundown</b><span>built</span></h3><div class="evs"></div></section>'
                 '<section class="wire wkrep" id="wkrep" hidden><h3><b>The weekly report</b><span id="wkrepw"></span></h3><a href="recap.html"><img id="wkrepi" alt="The weekly report" style="display:block;width:100%;max-width:540px;margin:10px auto 0;border-radius:14px"></a>'
                 '<p style="text-align:center;margin:12px 0 0"><a href="recap.html" style="color:#f5efe3;font-style:italic;font-weight:700;letter-spacing:.08em;text-transform:uppercase">Save or share the picture</a></p></section>'
                 '<div class="l3rd"><div class="al" aria-live="polite"></div><a class="tick" href="#hubwire" aria-hidden="true" tabindex="-1"><b>The Rundown</b><span class="run"></span></a></div>')
    else:
        inner = f'<div class="fights">{fights}</div>'
    body = f'<div class="hub{"" if mode == "full" else " home"}" id="hub">{sched}{inner}</div>'
    return (f'<style>{CSS}</style>{body}<script>window.HUB={json.dumps(HUB, separators=(",", ":"))};</script>'
            f'<script id="hubseed">window.HUBSEED={json.dumps(SEED, separators=(",", ":"))};</script><script>{JS}</script>')

PAGE = '''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Scoreboard, Week {W}</title><meta name="robots" content="noindex">
{FONTS}
<style>:root{box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);color-scheme:dark}
body{margin:0;min-height:100vh;background:#141110 radial-gradient(130% 60% at 50% -8%,#3a3531 0,#1c1917 46%,#0c0a09 100%) no-repeat;color:#f5efe3;font-family:"Barlow Condensed","Arial Narrow",system-ui,sans-serif}
html.hub-witch body{background:#060106 radial-gradient(130% 60% at 50% -8%,#7a0612 0,#2a0409 44%,#070103 100%) no-repeat}
.wrap{max-width:1200px;margin:0 auto;padding:12px 12px 160px}
.mast{display:flex;align-items:stretch;height:52px;margin:0 0 8px;filter:drop-shadow(0 6px 14px #0009)}.mast *{box-sizing:border-box}
.plate{position:relative;display:flex;align-items:center;gap:12px;padding:0 34px 0 14px;background:linear-gradient(180deg,#ff4a3d 0,#e01410 38%,#b00808 62%,#8a0606 100%);clip-path:polygon(0 0,100% 0,calc(100% - 20px) 100%,0 100%);margin-right:-12px;z-index:2;white-space:nowrap}
.plate:after{content:"";position:absolute;left:0;right:0;top:0;height:46%;background:linear-gradient(180deg,#fff5,#fff0);pointer-events:none}
.plate .on{display:flex;align-items:center;gap:6px;background:#000;color:#fff;font-weight:700;font-style:italic;font-size:13px;letter-spacing:.12em;text-transform:uppercase;padding:3px 8px 2px;transform:skewX(-11deg);position:relative;z-index:1}
.plate .on b{font-weight:700}
.plate .on i{width:7px;height:7px;border-radius:50%;background:#ff3a2e;box-shadow:0 0 8px #ff3a2e;animation:onair 1.6s infinite}@keyframes onair{50%{opacity:.3}}
.plate .on.off i,.plate .on.final i{display:none}.plate .on.off,.plate .on.final{color:#d6d0c4}
.plate .on.witch i{width:9px;height:14px;border-radius:0;background:#f5efe3;box-shadow:none;clip-path:polygon(62% 0,0 58%,44% 58%,30% 100%,100% 38%,58% 38%)}
.plate .ttl{font-weight:800;font-style:italic;font-size:40px;line-height:1;letter-spacing:.01em;text-transform:uppercase;color:#fff;text-shadow:0 2px 0 #6d0404,0 0 18px #0006;position:relative;z-index:1}
.plate em{font-style:italic;font-weight:700;font-size:15px;letter-spacing:.1em;text-transform:uppercase;color:#ffd9d6;position:relative;z-index:1;margin-top:8px}
.ctr{flex:1;min-width:0;display:flex;align-items:center;padding:0 16px 0 28px;background:linear-gradient(180deg,#3a3531 0,#2a2623 50%,#1c1917 100%);border-top:1px solid #a8a29e;clip-path:polygon(20px 0,100% 0,100% 100%,0 100%);font-style:italic;font-weight:600;font-size:15px;letter-spacing:.05em;text-transform:uppercase;color:#b9c6e4;white-space:nowrap;overflow:hidden}
html.hub-witch .ctr{background:linear-gradient(180deg,#8a1b26 0,#560f17 50%,#3d0a10 100%);border-top-color:#d65d6a;color:#e4b9be}
.ctr span+span{margin-left:14px;padding-left:14px;border-left:2px solid #ffffff2e}
.ctr b{font-weight:800;font-size:21px;color:#fff;margin-right:1px}.ctr u{text-decoration:none}
.sim{display:flex;align-items:center;padding:0 12px;background:#f5efe3;color:#000;font-weight:800;font-style:italic;font-size:13px;letter-spacing:.14em;text-transform:uppercase}.sim[hidden]{display:none}
.clk{display:flex;align-items:center;padding:0 16px;background:#000;border-top:1px solid #57534e;font-weight:800;font-style:italic;font-size:22px;color:#fff;font-variant-numeric:tabular-nums}
@media(max-width:760px){.wrap{padding:8px 8px 150px}
 .mast{height:auto;flex-wrap:wrap;margin-bottom:6px}
 .plate{height:44px;padding:0 26px 0 10px;gap:8px}.plate .ttl{font-size:30px}.plate em{font-size:12px;margin-top:6px}.plate .on{font-size:11px;padding:2px 6px 1px}
 .plate .on.witch~em{display:none}
 .clk{height:44px;margin-left:auto;font-size:17px;padding:0 10px;background:none;border:0}
 .sim{height:20px;align-self:center;margin-left:auto;font-size:0;padding:0 6px}.sim:before{content:"Sim";font-size:10px}.sim:not([hidden])+.clk{margin-left:0}
 .ctr{order:5;flex:0 0 100%;height:26px;clip-path:none;padding:0 10px;font-size:12px;justify-content:space-between;letter-spacing:.03em}.ctr b{font-size:15px}.ctr span+span{margin-left:8px;padding-left:8px;border-left-width:1px}.ctr .lg{display:none}}
@media(prefers-reduced-motion:reduce){.plate .on i{animation:none}}</style></head>
<body><div class="wrap"><header class="mast"><div class="plate"><span class="on off" id="l3bug"><i></i><b>Off air</b></span><b class="ttl">Scoreboard</b><em>Week {W}</em></div>
<div class="ctr" id="l3ctr"></div><span class="sim" id="l3sim" hidden>Rehearsal</span><div class="clk" id="l3clk"></div></header>{HUB}</div>
<script>(function(){var c=document.getElementById('l3clk');function t(){var d=new Date();var h=d.getHours()%12||12,m=d.getMinutes(),s=d.getSeconds();c.textContent=h+':'+(m<10?'0':'')+m+':'+(s<10?'0':'')+s}t();setInterval(t,1000)})();</script><script>(function(){function go(){fetch('recap/latest.json',{cache:'no-store'}).then(function(r){return r.json()}).then(function(j){var s=document.getElementById('wkrep');if(!s)return;if(!j||!j.final){s.hidden=true;return}var i=document.getElementById('wkrepi'),u='recap/wk'+j.week+'.png?v='+j.stamp;if(i.getAttribute('src')!==u)i.src=u;document.getElementById('wkrepw').textContent='Week '+j.week;s.hidden=false}).catch(function(){})}go();setInterval(go,120000)})();</script></body></html>'''

if __name__ == '__main__':
    check = '--check' in sys.argv
    html = PAGE.replace('{W}', str(W)).replace('{FONTS}', FONTS).replace('{HUB}', render('full'))
    out = os.environ.get('MBM_OUT') or os.path.join(ROOT, 'issues', f'sunday-week{W}.html')
    wire_out = os.path.join(os.path.dirname(out), f'wire_wk{W}.json') if os.environ.get('MBM_OUT') else os.path.join(ROOT, 'data', f'wire_wk{W}.json')
    # a new build stamp or a newer copy of the live board is not a change worth a publish: the page fetches those itself
    strip = lambda s: re.sub(r'<script id="hubseed">.*?</script>', '', re.sub(r'"built":\d+', '', s), flags=re.S)
    old = open(out).read() if os.path.exists(out) else ''
    changed = strip(old) != strip(html)
    if old and not TK.scores: changed = False   # Sleeper did not answer: keep the page already built rather than one with no game windows
    if changed: open(out, 'w').write(html)
    json.dump({'v': 2, 'ev': WIRE, 'tds': TDS, 'iced': ICED}, open(wire_out, 'w'), separators=(',', ':'))
    if check: print('CHANGED' if changed else 'unchanged')
    else: print(f'sunday: week {W}, {len(TK.games)} fights, {len(WIRE)} wire events, {len(HUB["heads"])} headshots, {len(html) // 1024} KB -> {out}')
