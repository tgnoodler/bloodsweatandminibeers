#!/usr/bin/env python3
"""An independent look at what the site is showing, against Sleeper.

It does not use the engine's rules or its memory. It reads the week straight from Sleeper, works out for itself who
should be Iced and how many touchdowns each starter has, and compares that with the published Rundown
(scoreboard/wire.json), the Ice Radar's count (radar_status.json) and the week each page is on. It prints what it
finds in plain words and exits 1 if anything is off. The checker and watchdog agents run this and then look into
whatever it flags; it changes nothing.

Run from the repo root, on a fresh copy of main:  python3 scoreboard/check.py
"""
import json, os, re, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sleeper import game_states, get, now_ms, read_json

HERE = 'scoreboard/'
MIN = 60000
STATS = '/stats/nfl/%s/%d?season_type=regular&position[]=QB&position[]=RB&position[]=WR&position[]=TE&position[]=K&position[]=DEF'


def hub_week(path):
    try:
        m = re.search(r'window\.HUB\s*=\s*\{.*?"week":\s*(\d+)', open(path).read(), re.S)
        return int(m.group(1)) if m else None
    except Exception:
        return None


def last_commit_age(*paths):
    try:
        t = subprocess.run(['git', 'log', '-1', '--format=%ct', '--'] + list(paths), capture_output=True, text=True).stdout.strip()
        return (time.time() - int(t)) / 60 if t else None
    except Exception:
        return None


def main():
    bad, note = [], []
    now = now_ms()
    state = get('/v1/state/nfl')
    if state.get('season_type') != 'regular':
        print('Not the regular season; nothing to check.'); return 0
    cur = int(state['week']); season = state['season']
    W = read_json(HERE + 'week.json') or {}
    week = int(W.get('week') or 0)
    sc_cur = get('/scores/nfl/regular/%s/%d' % (season, cur))
    starts = [g['start_time'] for g in sc_cur if g.get('start_time')]
    want = cur if starts and now >= min(starts) - 12 * 60 * MIN else cur - 1

    # ---- every page on the right week ----
    if week != want:
        bad.append('The Scoreboard data is on Week %s; it should be on Week %d.' % (week or '?', want))
    for page in ('scoreboard.html', 'index.html'):
        hw = hub_week(page)
        if hw != want:
            bad.append('%s is showing Week %s; it should be Week %d.' % (page, hw, want))
    feed = read_json(HERE + 'wire.json') or {}
    if feed.get('week') != want:
        bad.append('The Rundown is for Week %s; it should be Week %d.' % (feed.get('week'), want))
    rs = read_json('radar_status.json') or {}
    if rs.get('week') != cur:
        bad.append('The Ice Radar says Week %s; Sleeper says Week %d.' % (rs.get('week'), cur))
    for stub, to in (('sunday.html', 'scoreboard.html'), ('recap.html', 'report.html')):
        try:
            if to not in open(stub).read()[:1200] or os.path.getsize(stub) > 5000:
                bad.append('%s is no longer a redirect to %s: something is building the old page again.' % (stub, to))
        except Exception:
            bad.append('%s is missing.' % stub)
    if week != want or not week:
        return report(bad, note)

    # ---- the week, straight from Sleeper ----
    sc = sc_cur if week == cur else get('/scores/nfl/regular/%s/%d' % (season, week))
    ms = get('/v1/league/%s/matchups/%d' % (W['league'], week))
    stats = {x['player_id']: (x.get('stats') or {}) for x in get(STATS % (season, week))}
    G = game_states(sc)
    games = list({g['k']: g for g in G.values()}.values())
    live = [g for g in games if g['st'] == 1]
    kicks = [g['kick'] for g in games]
    owners, players, pos = W['owners'], W.get('players') or {}, W.get('pos') or {}
    name = lambda pid: (players.get(pid) or {}).get('n') or pid

    # ---- who should be Iced ----
    should, pending = {}, {}
    for t in ms:
        o = owners.get(str(t['roster_id']))
        pp = t.get('players_points') or {}
        for i, pid in enumerate(t.get('starters') or []):
            if not pid or pid == '0':
                if kicks and now >= max(kicks):
                    should[(o, 'empty')] = ('an empty slot', 0.0)
                continue
            pts = float(pp.get(pid) or 0)
            if pts > 0:
                continue
            team = (players.get(pid) or {}).get('t')
            if pid not in players:
                note.append('%s starts player %s, who is not in the week\'s data yet.' % (o, pid)); continue
            g = G.get(team)
            if g is None:
                if kicks and now >= min(kicks):
                    should[(o, pid)] = (name(pid) + ' (no game this week)', pts)
            elif g['st'] == 2:
                should[(o, pid)] = (name(pid), pts)
            elif g['st'] == 1 and g['q'] >= 4:
                pending[(o, pid)] = (name(pid), pts, g['lab'])
    shown = {(x['owner'], 'empty' if str(x.get('id', '')).startswith('empty') else str(x.get('id'))): x for x in (feed.get('iced') or [])}
    for k, (n, pts) in should.items():
        if k not in shown:
            bad.append('%s should be Iced (%s finished at %s) but the Rundown does not show it. If his game ended in the last three minutes, it may just not be called yet.' % (k[0], n, ('%.2f' % pts).rstrip('0').rstrip('.')))
    for k, x in shown.items():
        if k not in should:
            bad.append('The Rundown shows %s Iced for %s, but Sleeper does not support it: he is above zero, his game is not final, or he is not starting.' % (k[0], x.get('p') or k[1]))
    if not rs.get('in_play') and not live and rs.get('week') == week and rs.get('confirmed') != len(should):
        bad.append('The Ice Radar counts %s Iced; Sleeper supports %d.' % (rs.get('confirmed'), len(should)))
    for k, (n, pts, lab) in pending.items():
        note.append('%s is on the hook: %s is at %s, %s.' % (k[0], n, ('%.2f' % pts).rstrip('0').rstrip('.'), lab))

    # ---- touchdowns ----
    told = {}
    for e in feed.get('ev') or []:
        if e.get('kind') == 'td':
            told[(e.get('owner'), str(e.get('id')))] = told.get((e.get('owner'), str(e.get('id'))), 0) + 1
    real, total = {}, 0
    for t in ms:
        o = owners.get(str(t['roster_id']))
        for pid in t.get('starters') or []:
            if not pid or pid == '0':
                continue
            st = stats.get(pid) or {}
            if pos.get(pid) == 'DEF' or not pid.isdigit():
                n = int((st.get('def_td') or 0) + (st.get('def_st_td') or 0))
            else:
                n = int((st.get('rush_td') or 0) + (st.get('rec_td') or 0) + (st.get('st_td') or 0) + (st.get('pass_td') or 0))
            if n:
                real[(o, pid)] = n; total += n
    for k in sorted(set(real) | set(told)):
        a, b = real.get(k, 0), told.get(k, 0)
        if a != b:
            g = G.get((players.get(k[1]) or {}).get('t'))
            fresh = ' His game is live, so the newest one may be seconds old.' if g and g['st'] == 1 and a == b + 1 else ''
            bad.append('%s for %s: Sleeper has %d touchdown%s, the Rundown has %d.%s' % (name(k[1]), k[0], a, '' if a == 1 else 's', b, fresh))
    if feed.get('tds') != sum(told.values()):
        bad.append('The Rundown\'s touchdown count says %s but it lists %d.' % (feed.get('tds'), sum(told.values())))

    # ---- is anyone watching ----
    status = read_json(HERE + 'status.json') or {}
    if live:
        age = (now - int(status.get('built') or 0)) / MIN
        if age > 15:
            bad.append('%d game%s live, but the engine last checked in %d minutes ago. It may have stopped.' % (len(live), ' is' if len(live) == 1 else 's are', age))
        c = last_commit_age('scoreboard/wire.json', 'scoreboard/status.json', 'scoreboard/state.json')
        if c is not None and c > 20:
            bad.append('Games are live, but nothing has been published to the Rundown for %d minutes.' % c)
    over = bool(games) and all(g['st'] == 2 for g in games)
    if over and now - max(kicks) > 5 * 60 * MIN and not os.path.exists('recap/wk%d.png' % week):
        bad.append('Week %d ended more than an hour ago and its report card has not been drawn.' % week)
    note.append('Week %d: %d of %d games final, %d live. %d touchdowns by starters, %d Iced.' % (week, sum(1 for g in games if g['st'] == 2), len(games), len(live), total, len(should)))
    return report(bad, note)


def report(bad, note):
    for n in note:
        print(n)
    if not bad:
        print('Everything checks out against Sleeper.'); return 0
    print('\n%d thing%s to look at:' % (len(bad), '' if len(bad) == 1 else 's'))
    for b in bad:
        print(' -', b)
    return 1


if __name__ == '__main__':
    sys.exit(main())
