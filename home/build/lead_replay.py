"""Rebuild Week 10's lead changes from the public play-by-play: score every starter by the clock, then run each matchup through the
same rules as hub.track_leads on the job's two-minute grid. Prints a check against Sleeper's final points. Writes only to --out."""
import sys, os, gzip, csv, json, math, re, datetime, collections, bisect
ROOT = os.path.expanduser('~/BSMB'); sys.path.insert(0, os.path.join(ROOT, 'build'))
import ticket as TK
PBP = sys.argv[1]; OUT = sys.argv[2]; W = TK.W
CUT = datetime.datetime(2026, 11, 15, 19, 40).timestamp()          # the job has tracked leads itself since Sunday 7:40 PM
SC = json.load(open(os.path.join(ROOT, 'data/raw/league.json')))['scoring_settings']
PL = json.load(open(os.path.join(ROOT, 'data/raw/players.json')))
by_owner = {TK.rid_owner.get(t['roster_id']): t for t in TK.matchups}
norm = lambda s: re.sub(r'[^a-z]', '', re.sub(r'\b(jr|sr|ii|iii|iv)\b\.?', '', (s or '').lower()))
gs = collections.defaultdict(list)
for r in csv.DictReader(open(os.path.join(ROOT, 'data/nfl/players.csv'))):
    gs[norm(r['display_name'])].append(r)
starters = {}                                                      # sleeper id -> gsis id (or team code for a defense)
for o, t in by_owner.items():
    for pid in t.get('starters') or []:
        if not pid or pid == '0': continue
        if pid.isalpha(): starters[pid] = pid; continue
        p = PL.get(pid) or {}; c = gs.get(norm(p.get('full_name') or (p.get('first_name', '') + p.get('last_name', '')))) or []
        c = [x for x in c if x['last_season'] in ('2026', '2025', '')] or c
        if len(c) > 1: c = [x for x in c if x['position'] == p.get('position')] or c
        if len(c) > 1: c = [x for x in c if x['latest_team'] == p.get('team')] or c
        if c: starters[pid] = c[0]['gsis_id']
        else: print('NO MATCH', pid, p.get('full_name'))
g2s = {v: k for k, v in starters.items()}
TEAMFIX = {'LA': 'LAR'}; tm = lambda t: TEAMFIX.get(t, t)
F = lambda v: float(v) if v not in ('', 'NA', None) else 0.0
def tier(n): return 10 if n == 0 else 7 if n <= 6 else 4 if n <= 13 else 1 if n <= 20 else 0 if n <= 27 else -1 if n <= 34 else -4
ev = collections.defaultdict(list)                                 # sleeper id -> [(t, delta)]
clock = collections.defaultdict(list)                              # team -> [(t, fraction of game left)]
def add(key, t, d):
    k = g2s.get(key) if not (key or '').isalpha() else (tm(key) if tm(key) in starters else None)
    if k and d: ev[k].append((t, d))
rows = [r for r in csv.DictReader(gzip.open(PBP, 'rt')) if r['week'] == str(W)]
bygame = collections.defaultdict(list)
for r in rows: bygame[r['game_id']].append(r)
for gid, rs in bygame.items():
    last = None; home, away = tm(rs[0]['home_team']), tm(rs[0]['away_team']); pa = {home: 0, away: 0}
    for r in rs:
        s = r.get('time_of_day') or ''
        if s and s != 'NA':
            try: last = datetime.datetime.strptime(s[:19], '%Y-%m-%dT%H:%M:%S').replace(tzinfo=datetime.timezone.utc).timestamp()
            except Exception: pass
        if last is None: continue
        t = last
        if not pa.get('_on'):
            pa['_on'] = 1; add(home, t, 10); add(away, t, 10)
        rem = F(r['game_seconds_remaining']) / 3600 if r['game_seconds_remaining'] not in ('', 'NA') else None
        if rem is not None:
            for x in (home, away): clock[x].append((t, max(rem, .02) if r['qtr'] == '5' else rem))
        pos, dfn = tm(r['posteam']), tm(r['defteam']); td = r['td_player_id'] if r['td_player_id'] not in ('', 'NA') else ''
        two = r['two_point_conv_result'] == 'success'
        if r['play_type'] == 'pass' or r['two_point_attempt'] == '1' and r['passer_player_id'] not in ('', 'NA') and r['pass'] == '1':
            if r['two_point_attempt'] == '1':
                if two: add(r['passer_player_id'], t, SC['pass_2pt']); add(r['receiver_player_id'], t, SC['rec_2pt'])
            else:
                add(r['passer_player_id'], t, F(r['passing_yards']) * SC['pass_yd'] + (SC['pass_td'] if r['pass_touchdown'] == '1' else 0) + (SC['pass_int'] if r['interception'] == '1' else 0))
                if r['complete_pass'] == '1': add(r['receiver_player_id'], t, SC['rec'] + F(r['receiving_yards']) * SC['rec_yd'] + (SC['rec_td'] if r['pass_touchdown'] == '1' and td == r['receiver_player_id'] else 0))
                if r['pass_touchdown'] == '1' and td and td != r['receiver_player_id']: add(td, t, SC['rec_td'])     # a lateral
        elif r['play_type'] in ('run', 'qb_kneel') or r['two_point_attempt'] == '1':
            if r['two_point_attempt'] == '1':
                if two: add(r['rusher_player_id'], t, SC['rush_2pt'])
            else: add(r['rusher_player_id'], t, F(r['rushing_yards']) * SC['rush_yd'] + (SC['rush_td'] if r['rush_touchdown'] == '1' and td == r['rusher_player_id'] else 0))
        if r['fumble_lost'] == '1':
            add(r['fumbled_1_player_id'], t, SC['fum_lost'])
        k = r['kicker_player_id']
        if r['play_type'] == 'field_goal':
            d = F(r['kick_distance'])
            add(k, t, (SC['fgm_50p'] if d >= 50 else SC['fgm_40_49'] if d >= 40 else SC['fgm_30_39'] if d >= 30 else SC['fgm_20_29'] if d >= 20 else SC['fgm_0_19']) if r['field_goal_result'] == 'made' else SC['fgmiss'])
            if r['field_goal_result'] == 'blocked': add(dfn, t, SC['blk_kick'])
        if r['play_type'] == 'extra_point':
            add(k, t, SC['xpm'] if r['extra_point_result'] == 'good' else SC['xpmiss'])
            if r['extra_point_result'] == 'blocked': add(dfn, t, SC['blk_kick'])
        # the defense
        if r['play_type'] in ('pass', 'run', 'qb_kneel', 'qb_spike') and r['two_point_attempt'] != '1':
            d = (SC['sack'] if r['sack'] == '1' else 0) + (SC['int'] if r['interception'] == '1' else 0) + (SC['fum_rec'] if r['fumble_lost'] == '1' else 0) + (SC['safe'] if r['safety'] == '1' else 0)
            if r['fumble_forced'] == '1' and r['fumble_lost'] == '1': d += SC['ff']
            add(dfn, t, d)
        if r['play_type'] == 'punt' and r.get('punt_blocked') == '1': add(dfn, t, SC['blk_kick'])
        if r['touchdown'] == '1' and r['td_team'] not in ('', 'NA'):
            tt = tm(r['td_team'])
            if r['play_type'] in ('kickoff', 'punt', 'field_goal', 'extra_point') or (r['play_type'] in ('pass', 'run') and tt != pos): add(tt, t, SC['def_td'])
        # points allowed, from the score after the play
        hs, as_ = int(F(r['total_home_score'])), int(F(r['total_away_score']))
        for team, opp in ((home, as_), (away, hs)):
            if opp != pa[team]: add(team, t, tier(opp) - tier(pa[team])); pa[team] = opp
    if last is not None:
        for x in (home, away): clock[x].append((last + 1, 0.0))
# check against Sleeper, then fit each starter's line to his real total so the endings match the box score
tot = {k: sum(d for _, d in v) for k, v in ev.items()}; worst = []
for o, t in by_owner.items():
    for pid in t.get('starters') or []:
        if pid not in starters: continue
        real = float((t.get('players_points') or {}).get(pid) or 0); mine = tot.get(pid, 0.0); team = tm((TK.P.get(pid) or {}).get('t') or '')
        if not clock.get(team): continue                            # his game is not in the file (Monday night)
        if abs(real - mine) > .01:
            worst.append((abs(real - mine), o, (PL.get(pid) or {}).get('full_name') or pid, round(mine, 2), real))
            if ev.get(pid): ev[pid].append((max(x for x, _ in ev[pid]), real - mine))          # the difference lands on his last scoring play
            else: ev[pid] = [(clock[team][-1][0], real - mine)]
worst.sort(reverse=True)
print('starters off by more than a hundredth: %d; by more than 2 points: %d' % (len(worst), sum(1 for w in worst if w[0] > 2)))
for w in worst[:12]: print('  %-8s %-22s replay %6.2f  Sleeper %6.2f' % w[1:])
for k in ev: ev[k].sort()
cum = {k: ([x for x, _ in v], [sum(d for _, d in v[:i + 1]) for i in range(len(v))]) for k, v in ev.items()}
def pts(pid, t):
    c = cum.get(pid)
    if not c: return 0.0
    i = bisect.bisect_right(c[0], t); return c[1][i - 1] if i else 0.0
def remof(team, t):
    c = clock.get(team)
    if not c: return (1.0, False)
    i = bisect.bisect_right([x for x, _ in c], t)
    return (1.0, False) if not i else (c[i - 1][1], True)
def board(t):
    def side(owner):
        tt = by_owner.get(owner) or {}; o = {'pts': 0.0, 'exp': 0.0, 'rw': 0.0, 'tw': 0.0, 'left': 0, 'any': False, 'live': 0, 'lw': 0.0, 'lr': 0.0}
        for pid in (tt.get('starters') or []):
            if not pid or pid == '0': continue
            pl = TK.P.get(pid) or {}; rem, started = remof(tm(pl.get('t') or ''), t); cur = pts(pid, t); pr = float(pl.get('pr') or 0)
            o['pts'] += cur; o['exp'] += cur + pr * rem; o['rw'] += pr * rem; o['tw'] += pr; o['left'] += 1 if rem > 0 else 0; o['any'] = o['any'] or started
            if started and rem > 0: o['live'] += 1; o['lw'] += max(pr, 1.0); o['lr'] += max(pr, 1.0) * rem
        o['pts'] = round(o['pts'], 2); return o
    out = []
    for gm in TK.games:
        A, B = side(gm['a']), side(gm['b']); tw = A['tw'] + B['tw']; avg = (A['rw'] + B['rw']) / tw if tw else 1.0
        if not tw: p = .5
        elif avg <= .001: p = 1.0 if A['pts'] > B['pts'] else 0.0 if A['pts'] < B['pts'] else .5
        else: p = .5 * (1 + math.erf((A['exp'] - B['exp']) / (TK.SIM_SD * math.sqrt(2) * math.sqrt(avg)) / math.sqrt(2)))
        lw = A['lw'] + B['lw']
        out.append({'a': gm['a'], 'b': gm['b'], 'A': A, 'B': B, 'p': p, 'played': round(1 - avg, 3), 'on': A['any'] or B['any'],
                    'live': A['live'] + B['live'], 'live_rem': round((A['lr'] + B['lr']) / lw, 3) if lw else 0.0})
    return out
t0 = min(c[0][0] for c in clock.values()); st = {}; log = []; t = t0 - 120; raw = 0
while t <= CUT:
    stamp = datetime.datetime.fromtimestamp(t).strftime('%Y-%m-%d %H:%M')
    for i, f in enumerate(board(t)):                                # from here down this is hub.track_leads, unchanged
        A, B, p = f['A'], f['B'], f['p']; prev = st.get(str(i)) or {}
        S = lambda k: A if k == 'a' else B; wp = lambda k, q: q if k == 'a' else 1 - q; other = lambda k: 'b' if k == 'a' else 'a'
        lead = 'a' if A['pts'] > B['pts'] else 'b' if B['pts'] > A['pts'] else ''
        fav = 'a' if p >= .6 else 'b' if p <= .4 else prev.get('fav', '')
        if f['on'] and prev:
            base = {'time': stamp, 'i': i, 'played': f['played'], 'live': f['live'], 'live_rem': f['live_rem'], 'replay': 1}; flip = swing = None
            if lead and prev.get('lead') and lead != prev['lead']:
                raw += 1
                o = other(lead); L, T = S(lead), S(o); pn, po = wp(lead, p), wp(lead, prev.get('p', .5))
                # 2026-11-16: a card when the fight is about half played (.45), the new leader is up a point or more, and he was not already 90% to win (Sunday's replay: the toss-up test showed none of 15 flips)
                show = 'ender' if T['left'] == 0 else 'lead'   # every lead change gets a card: no barriers, ever (Tanner, 2026-11-16)
                text = (f'{f[lead]} passes {f[o]}, {L["pts"]:.2f} to {T["pts"]:.2f}. {f[o]} is out of players.' if show == 'ender' else
                        f'{f[lead]} takes the lead over {f[o]}, {L["pts"]:.2f} to {T["pts"]:.2f}. {f[lead]} is {round(pn * 100)}% to win.')
                flip = dict(base, kind='flip', who=f[lead], vs=f[o], pts=[L['pts'], T['pts']], p=[round(po, 3), round(pn, 3)], left=[L['left'], T['left']], show=show, text=text)
            if fav and prev.get('fav') and fav != prev['fav']:
                o = other(fav); pn, po = wp(fav, p), wp(fav, prev.get('p', .5))
                if flip and flip['show'] != 'ender' and lead == fav:
                    flip['show'] = 'swing'; flip['text'] = f'{f[fav]} takes the lead over {f[o]}, {S(fav)["pts"]:.2f} to {S(o)["pts"]:.2f}, and is now {round(pn * 100)}% to win.'
                elif not (flip and flip['show'] == 'ender'):
                    swing = dict(base, kind='swing', who=f[fav], vs=f[o], pts=[S(fav)['pts'], S(o)['pts']], p=[round(po, 3), round(pn, 3)], left=[S(fav)['left'], S(o)['left']], show='swing',
                                 text=f'{f[fav]} is now {round(pn * 100)}% to beat {f[o]}, up from {round(po * 100)}%.')
            log += [r for r in (flip, swing) if r]
        st[str(i)] = {'lead': lead or prev.get('lead', ''), 'p': round(p, 4), 'fav': fav}
    t += 120
json.dump(log, open(OUT, 'w'), indent=0)
shown = [r for r in log if r.get('show')]
print('lead flips of any size: %d; logged rows: %d; would show in the Rundown: %d' % (raw, len(log), len(shown)))
for r in shown: print(' ', r['time'], r['show'].ljust(6), r['text'])
print('state at the cut:', json.dumps(st))
fin = board(CUT)
for f in fin: print('  %-8s %7.2f  %-8s %7.2f  p=%.2f' % (f['a'], f['A']['pts'], f['b'], f['B']['pts'], f['p']))
