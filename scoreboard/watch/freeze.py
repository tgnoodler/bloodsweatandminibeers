#!/usr/bin/python3
"""freeze.py [name]: save one moment of everything the Bib & Bubble Watch reads, into fixtures/<name>/ beside this
file, so the page and its Python copy (ref.py) can be run on exactly the same inputs. Reads only public feeds: the
week's file from the site, and Sleeper's rosters, matchups and game clocks. It never asks for the league file.
The fixtures folder is ignored by git: the frozen feeds are for checking, not for the site."""
import json, os, sys, time, urllib.request
def get(u): return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'site-check'}), timeout=25))
name = sys.argv[1] if len(sys.argv) > 1 else time.strftime('%m%d-%H%M')
d = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', name); os.makedirs(d, exist_ok=True)
wk = get('https://bloodsweatandminibeers.com/scoreboard/week.json?c=%d' % time.time())
L, W, SEASON = wk['league'], wk['week'], wk['season']
A = 'https://api.sleeper.app'
out = {'week.json': wk, 'rosters.json': get('%s/v1/league/%s/rosters' % (A, L)), 'ms.json': get('%s/v1/league/%s/matchups/%d' % (A, L, W)),
       'scores.json': get('%s/scores/nfl/regular/%s/%d' % (A, SEASON, W))}
for n in range(W + 1, 15):
    out['ms%d.json' % n] = get('%s/v1/league/%s/matchups/%d' % (A, L, n))
# only what the page uses is kept: no owner ids, no rosters' player lists beyond the starters, nothing from the league file
out['rosters.json'] = [{'roster_id': r['roster_id'], 'settings': {k: r['settings'].get(k, 0) for k in ('wins', 'losses', 'ties', 'fpts', 'fpts_decimal')}} for r in out['rosters.json']]
lean = lambda ms: [{'roster_id': t['roster_id'], 'matchup_id': t['matchup_id'], 'starters': t.get('starters') or [],
                    'players_points': {p: (t.get('players_points') or {}).get(p, 0) for p in (t.get('starters') or [])}} for t in ms]
for k in list(out):
    if k.startswith('ms'): out[k] = lean(out[k])
for k, v in out.items(): json.dump(v, open(os.path.join(d, k), 'w'))
print(d, {k: len(v) for k, v in out.items()})
