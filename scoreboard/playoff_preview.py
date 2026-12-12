#!/usr/bin/env python3
"""Draws the Scoreboard as a playoff week would look, for a rehearsal before the real one.

    python3 scoreboard/playoff_preview.py ROUND OUT.html [the twelve owners, best to worst]

ROUND is 1 (first round, Week 15), 2 (semifinals) or 3 (the title game). The page is built by the same code that
builds the real one (build.playoffs and build.render), from:

  - the week Sleeper is on now: every owner's lineup, points so far, projections and kickoff times, as they are
  - a bracket in the shape Sleeper gives this league, laid over the twelve owners in the order given. With no
    order given it is the table as Sleeper has it now, which is not final until the regular season ends.
  - for rounds 2 and 3, earlier rounds that are made up, and only those: the better seed won every game in the
    winners bracket, and in the losers bracket, which Sleeper runs upside down for this league (the lower score
    moves on), the worse-placed owner moved on.

It writes OUT.html and nothing else: no page of the site, no file under scoreboard/. The page it writes holds
itself in rehearsal (#sim=seed, which shows the scores it was built with and fetches nothing), so it cannot start
reading a week that has not been played. Any other #sim= flag works on it too.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build
from sleeper import get, now_ms, read_json

HOLD = "<script>if(!/[#&]sim=/.test(location.hash))history.replaceState(null,'',location.pathname+location.search+'#sim=seed')</script>"


def rows(s):
    """Sleeper's seven rows for six teams, `s` best first: 4 v 5 and 6 v 3 in round one, 1 and 2 waiting."""
    return [{'m': 1, 'r': 1, 't1': s[3], 't2': s[4], 'w': None, 'l': None}, {'m': 2, 'r': 1, 't1': s[5], 't2': s[2], 'w': None, 'l': None},
            {'m': 3, 'r': 2, 't1': s[0], 't2': None, 't2_from': {'w': 1}, 'w': None, 'l': None},
            {'m': 4, 'r': 2, 't1': s[1], 't2': None, 't2_from': {'w': 2}, 'w': None, 'l': None},
            {'m': 5, 'r': 2, 'p': 5, 't1': None, 't2': None, 't1_from': {'l': 1}, 't2_from': {'l': 2}, 'w': None, 'l': None},
            {'m': 6, 'r': 3, 'p': 1, 't1': None, 't2': None, 't1_from': {'w': 3}, 't2_from': {'w': 4}, 'w': None, 'l': None},
            {'m': 7, 'r': 3, 'p': 3, 't1': None, 't2': None, 't1_from': {'l': 3}, 't2_from': {'l': 4}, 'w': None, 'l': None}]


def play(br, rank, upto):
    """Finish every game before round `upto`, the roster ranked first in `rank` moving on, and seat the next games as Sleeper does."""
    by = {r['m']: r for r in br}
    for r in sorted(br, key=lambda r: (r['r'], r['m'])):
        for k in ('t1', 't2'):
            f = r.get(k + '_from') or {}
            for res in ('w', 'l'):
                if not r.get(k) and f.get(res) and by[f[res]].get(res):
                    r[k] = by[f[res]][res]
        if r['r'] < upto and r.get('t1') and r.get('t2'):
            r['w'], r['l'] = sorted((r['t1'], r['t2']), key=lambda t: rank[t])
    return br


def rehearse(rnd, names=()):
    """Everything build.render needs to draw round `rnd` over the week Sleeper is on now, and the Rundown to put back."""
    state = get('/v1/state/nfl')
    week, season = int(state['week']), state['season']
    tpl = build.read(build.HERE + 'template.html')
    H = build.grab(tpl, 'window.HUB')[2]
    own = H['owners']
    lg = '/v1/league/%s/' % H['league']
    if names:
        ids = {v: int(k) for k, v in own.items()}
        assert sorted(names) == sorted(ids), 'name all twelve owners, each once: %s' % ', '.join(sorted(ids))
        table = [ids[n] for n in names]
    else:
        place = build.standing(get(lg + 'rosters'))
        table = sorted(place, key=place.get)
    rank = {t: i + 1 for i, t in enumerate(table)}
    records = [{'roster_id': t, 'settings': {'wins': 12 - i, 'losses': i, 'ties': 0, 'fpts': 0}} for i, t in enumerate(table)]
    wb, lb = play(rows(table[:6]), rank, rnd), play(rows(table[:5:-1]), {t: -n for t, n in rank.items()}, rnd)

    ms = get(lg + 'matchups/%d' % week)
    games = [(r['t1'], r['t2']) for br in (wb, lb) for r in br if r['r'] == rnd]
    mid = {t: i + 1 for i, g in enumerate(games) for t in g}
    ms = [dict(t, matchup_id=mid.get(t['roster_id'])) for t in ms]              # this week's lineups, paired the bracket's way
    po, order = build.playoffs(build.PO_START + rnd - 1, ms, own, wb, lb, records)
    assert po, 'the made-up bracket did not read as a playoff week'

    sc = get('/scores/nfl/regular/%s/%d' % (season, week))
    proj = {x['player_id']: ((x.get('stats') or {}).get('pts_ppr') or 0) for x in get(build.PROJ % (season, week))}
    try:
        after = get('/scores/nfl/regular/%s/%d' % (season, po['wk'] + 1))       # for "See you Thursday" at the sign-off
    except Exception:
        after = []
    feed = read_json(build.HERE + 'wire.json') or {}
    feed = feed if feed.get('week') == week else {}
    status = {'week': po['wk'], 'confirmed': len(feed.get('iced') or []), 'warnings': 0, 'in_play': False, 'live': False, 'witching': [], 'built': now_ms()}
    return {'tpl': tpl, 'H': H, 'po': po, 'order': order, 'data': (ms, sc, after, get('/v1/players/nfl'), proj), 'status': status,
            'feed': feed, 'week': week, 'table': [own[str(t)] for t in table]}


def main(rnd, out, names):
    R = rehearse(rnd, names)
    po, feed = R['po'], R['feed']
    page, H2 = build.render(R['tpl'], R['H'], po['wk'], R['data'], R['status'], po, R['order'])
    a, b, _ = build.grab(page, 'window.HUB')
    # the Rundown as it stands, less the lines about this week's real pairings (leads and swings), which the bracket has redrawn
    H2.update(wire=[e for e in feed.get('ev') or [] if e.get('kind') not in ('lead', 'swing', 'ender')], tds=feed.get('tds') or 0, iced=feed.get('iced') or [])
    page = page[:a] + json.dumps(H2, separators=(',', ':'), ensure_ascii=False) + page[b:]
    page = page.replace('<body>', '<body>' + HOLD, 1).replace('href="sunday.html"', 'href="scoreboard.html"')
    open(out, 'w').write(page)
    print('%s: %s, Week %d, drawn from Week %d as it stands' % (out, po['name'], po['wk'], R['week']))
    print('  the table used:', ', '.join(R['table']))
    for g, line in zip(H2['games'], po['g']):
        print('  %-7s %s v %s  %s' % (line['k'], g['a'], g['b'], line.get('x', '')))
    print('  byes:', po['byes'], '| no game:', po['idle'])


if __name__ == '__main__':
    if len(sys.argv) < 3 or sys.argv[1] not in ('1', '2', '3'):
        sys.exit(__doc__)
    main(int(sys.argv[1]), sys.argv[2], sys.argv[3:])
