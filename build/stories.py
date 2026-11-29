#!/usr/bin/env python3
"""The story slate: every angle the data can see this week, with its numbers.

Run after season.py. Prints the slate and writes data/desk/slate_wk{N}.md. Pick
three (lead, mid, closer), add the human part, and they go in gen3.py's
EDITORIAL block. Nothing here is prose for the issue; it is the menu.
"""
import json, os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
S = json.load(open(os.path.join(ROOT, 'data', 'season.json')))
W = S['league']['last_scored_week']; NXT = S['league']['current_week']
wk = S['weeks'][W - 1]; T = wk['teams']; ST = {r['owner']: r for r in S['standings']}
AT = S['alltime']; R = AT['records']; CUR = S['league']['season']; AU = S['auction']
out = [f'# Story slate, Week {W}', '']
def add(title, line): out.append(f'- **{title}**: {line}')

# records set this season
for key, label in (('closest', 'closest game ever'), ('high', 'highest score ever'), ('low', 'lowest score ever'), ('blowout', 'biggest win ever'),
                   ('loss_high', 'most points in a loss, ever'), ('win_low', 'fewest points in a win, ever'), ('bench', 'most bench points ever'), ('ices_week', 'most Ices in a week, ever')):
    r = R[key]
    if r['season'] == CUR:
        add('Record', f'{label}: {r["owner"]}' + (f' vs {r["opp"]}' if r.get('opp') else '') + f', Week {r["week"]}, ' + str(r.get('pts') or r.get('margin') or r.get('bench') or r.get('ices')))

# this week
top = max(T, key=lambda n: T[n]['pts']); bottom = min(T, key=lambda n: T[n]['pts'])
add('High score', f'{top} {T[top]["pts"]:.2f}, {T[top]["allplay"][0]}-{T[top]["allplay"][1]} against the field')
add('Low score', f'{bottom} {T[bottom]["pts"]:.2f}')
g = min(wk['games'], key=lambda g: g['margin']); add('Closest game', f'{g["a"]} over {g["b"]} by {g["margin"]:.2f}')
g = max(wk['games'], key=lambda g: g['margin']); add('Blowout', f'{g["a"]} over {g["b"]} by {g["margin"]:.2f}')
for c in wk['lineup_calls']:
    if c['flipped']: add('Lineup call that cost a result', f'{c["owner"]} started {c["started"]} ({c["started_pts"]}) over {c["benched"]} ({c["benched_pts"]}), flipped {", ".join(c["flipped"])}')
for i in wk['ices']: add('Ice', f'{i["owner"]}, {i["player"]} {i["pts"]}')
ic = defaultdict(int)
for i in wk['ices']: ic[i['owner']] += 1
for o, n in ic.items():
    if n >= 2: add('Multiple Ices', f'{o} took {n} this week')

# standings and luck
for r in S['standings']:
    if r['l'] == 0: add('Unbeaten', f'{r["owner"]} {r["w"]}-{r["l"]}')
    if r['w'] == 0: add('Winless', f'{r["owner"]} {r["w"]}-{r["l"]}, {r["pf"]} points')
lucky = max(S['standings'], key=lambda r: r['luck']); unlucky = min(S['standings'], key=lambda r: r['luck'])
add('Luckiest', f'{lucky["owner"]} {lucky["luck"]:+.1f}, all-play {lucky["allplay"][0]}-{lucky["allplay"][1]}, record {lucky["w"]}-{lucky["l"]}')
add('Unluckiest', f'{unlucky["owner"]} {unlucky["luck"]:+.1f}, all-play {unlucky["allplay"][0]}-{unlucky["allplay"][1]}, record {unlucky["w"]}-{unlucky["l"]}')
# streaks in progress
for n in T:
    seq = [w_['teams'][n]['h2h'] for w_ in S['weeks']]
    run = 0
    for x in reversed(seq):
        if x == seq[-1]: run += 1
        else: break
    if run >= 3: add('Streak', f'{n} has {"won" if seq[-1] == "W" else "lost"} {run} straight head to head')

# money
untouched = [r['owner'] for r in S['standings'] if r['faab_used'] == 0]
if untouched: add('FAAB untouched', ', '.join(untouched))
big = max(S['standings'], key=lambda r: r['faab_used']); add('Biggest spender', f'{big["owner"]} ${big["faab_used"]} used')
for c in wk['waivers']:
    if c['status'] == 'complete' and c.get('grade') in ('A', 'F', 'I'): add(f'Waiver grade {c["grade"]}', f'{c["owner"]} paid ${c["bid"]} for {c["player"]}, {c["pts"]}')
    if c['status'] == 'complete' and c.get('over', 0) >= 10: add('Overbid', f'{c["owner"]} left ${c["over"]} on the table for {c["player"]}')
sur = sorted(AU['surplus'].items(), key=lambda kv: kv[1])
add('Worst draft so far', f'{sur[0][0]} {sur[0][1]:+.1f} points against what his money should have bought')
add('Best draft so far', f'{sur[-1][0]} {sur[-1][1]:+.1f}')
rows = sorted(AU['rows'], key=lambda r: r['surplus'])
add('Worst buy', f'{rows[0]["owner"]} paid ${rows[0]["price"]} for {rows[0]["player"]}, {rows[0]["pts"]} points')
add('Best buy', f'{rows[-1]["owner"]} paid ${rows[-1]["price"]} for {rows[-1]["player"]}, {rows[-1]["pts"]} points')
if wk['free_pickups']:
    b = max(wk['free_pickups'], key=lambda c: c['pts']); add('Best free pickup', f'{b["owner"]}, {b["player"]} {b["pts"]}')
if wk['drops']:
    d = max(wk['drops'], key=lambda c: c['pts']); add('Worst drop', f'{d["owner"]} cut {d["player"]}, who scored {d["pts"]}')

# the radar's week, from its event log: who sat at zero and for how long, who climbed out
import glob as _g
_lp = os.path.join(ROOT, 'data', 'logs', f'radar_log_wk{W}.json')
if os.path.exists(_lp):
    L = json.load(open(_lp))
    first = {}
    for e in L: first.setdefault(e['id'], e)
    for e in [x for x in L if x['kind'] == 'averted']:
        f = first[e['id']]
        add('Cr-ICE-is averted', f'{e["owner"]}, {e["player"]}: on the board from {f["clock"]} ({f["game"]}), finished {e["pts"]}, low {e.get("low", 0)}')
    for e in [x for x in L if x['kind'] == 'confirmed']:
        f = first[e['id']]
        if f['kind'] in ('warning', 'watch') and f['id'] == e['id']:
            add('Ice that never climbed out', f'{e["owner"]}, {e["player"]}: on the board from {f["clock"]} ({f["game"]}) to the final')
    warns = defaultdict(int)
    for e in L:
        if e['kind'] == 'warning': warns[e['owner']] += 1
    for o, n in warns.items():
        if n >= 2: add('Busy afternoon', f'{o} had {n} starters reach a fourth-quarter warning')
    empties = [e for e in L if e.get('empty')]
    for e in empties[:1]: add('Empty slot', f'{e["owner"]} left a lineup slot empty')

# next week
if S['preview']:
    for g in S['preview']['games']:
        w_, l_ = g.get('h2h', [0, 0])
        if w_ + l_ >= 3 and min(w_, l_) == 0:
            add('Owned pairing next week', f'{g["a"]} vs {g["b"]}, series {w_}-{l_}')
    g = max(S['preview']['games'], key=lambda g: abs(g['a_win'] - 50)); add('Biggest favorite next week', f'{g["a"] if g["a_win"] > 50 else g["b"]} over {g["b"] if g["a_win"] > 50 else g["a"]}, {max(g["a_win"], g["b_win"]):.0f}%')
    g = min(S['preview']['games'], key=lambda g: abs(g['a_win'] - 50)); add('Closest line next week', f'{g["a"]} vs {g["b"]}, {g["a_win"]:.0f}/{g["b_win"]:.0f}')

# races
odds = S['sim']['odds']
fav = max(odds, key=lambda n: odds[n]['title']); bib = max(odds, key=lambda n: odds[n]['bib'])
add('Title favorite', f'{fav} {odds[fav]["title"]}%'); add('Bib favorite', f'{bib} {odds[bib]["bib"]}%')

text = '\n'.join(out)
path = os.path.join(ROOT, 'data', 'desk', f'slate_wk{W}.md')
open(path, 'w').write(text)
print(text); print(f'\nwrote {path}')
