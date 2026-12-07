#!/usr/bin/env python3
"""variants.py: from the frozen moment in fixtures/a, make the other moments of a week the page has to get right.

  b  Week 13 has not kicked off (no game started, no points)
  c  Week 13 is final, and Sleeper has not put it in the records yet
  d  Week 13 is in the records, and the week file still says 13
  e  Week 14 is final and not in the records yet: the regular season is over
  f  the week file says 14, and the records are still a week behind
  g  Week 15: the playoffs
  i  every game is over but one that has not kicked off, and one owner has an empty slot he could still fill
  j  games in progress at every kind of clock: each quarter, halftime, overtime, and a clock with no leading zero

They are rehearsal sets, not history: Week 14's scores in e are Week 13's, moved onto Week 14's pairings."""
import copy
import json
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, 'fixtures', 'a')
J = lambda f: json.load(open(os.path.join(A, f)))
wk, ro, ms, sc, ms14 = J('week.json'), J('rosters.json'), J('ms.json'), J('scores.json'), J('ms14.json')


def not_started(scores):
    out = copy.deepcopy(scores)
    for g in out:
        g['status'] = 'pre_game'
        m = g.setdefault('metadata', {})
        m.update(is_over=False, is_in_progress=False, has_started=False, status='scheduled', quarter='', quarter_num=0, time_remaining='')
    return out


def all_final(scores):
    out = copy.deepcopy(scores)
    for g in out:
        g['status'] = 'complete'
        m = g.setdefault('metadata', {})
        m.update(is_over=True, is_in_progress=False, has_started=True, status='closed', quarter='F', quarter_num=4, time_remaining='00:00')
    return out


def no_points(m):
    out = copy.deepcopy(m)
    for t in out:
        t['players_points'] = {p: 0 for p in t.get('players_points') or {}}
    return out


def total(t):
    pp = t.get('players_points') or {}
    return round(sum(float(pp.get(p) or 0) for p in t.get('starters') or [] if p and p != '0') * 100) / 100


def add_week(rosters, m):
    """The records after one more week, scored the league's way: a game against the opponent and one against the median."""
    pts = {t['roster_id']: total(t) for t in m}
    pair = {}
    for t in m:
        pair.setdefault(t['matchup_id'], []).append(t['roster_id'])
    opp = {}
    for a, b in pair.values():
        opp[a] = b
        opp[b] = a
    v = sorted(pts.values())
    med = (v[5] + v[6]) / 2
    out = copy.deepcopy(rosters)
    for r in out:
        s, rid = r['settings'], r['roster_id']
        g, md = pts[rid] > pts[opp[rid]], pts[rid] > med
        cents = round((s['fpts'] + s.get('fpts_decimal', 0) / 100 + pts[rid]) * 100)
        s.update(wins=s['wins'] + g + md, losses=s['losses'] + (not g) + (not md), fpts=cents // 100, fpts_decimal=cents % 100)
    return out


def on_pairs(points_from, pairs_from):
    """Week 13's lineups and points, moved onto another week's pairings."""
    by = {t['roster_id']: t for t in points_from}
    return [dict(copy.deepcopy(by[t['roster_id']]), matchup_id=t['matchup_id']) for t in pairs_from]


def put(name, files):
    d = os.path.join(HERE, 'fixtures', name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    for f, v in files.items():
        json.dump(v, open(os.path.join(d, f), 'w'))
    print(name, sorted(files))


wk14, wk15 = dict(wk, week=14), dict(wk, week=15)
ro13 = add_week(ro, ms)
w14 = on_pairs(ms, ms14)
ro14 = add_week(ro13, w14)

put('b', {'week.json': wk, 'rosters.json': ro, 'ms.json': no_points(ms), 'scores.json': not_started(sc), 'ms14.json': ms14})
put('c', {'week.json': wk, 'rosters.json': ro, 'ms.json': ms, 'scores.json': all_final(sc), 'ms14.json': ms14})
put('d', {'week.json': wk, 'rosters.json': ro13, 'ms.json': ms, 'scores.json': all_final(sc), 'ms14.json': ms14})
put('e', {'week.json': wk14, 'rosters.json': ro13, 'ms.json': w14, 'scores.json': all_final(sc)})
put('f', {'week.json': wk14, 'rosters.json': ro, 'ms.json': no_points(w14), 'scores.json': not_started(sc), 'ms13.json': ms})
put('g', {'week.json': wk15, 'rosters.json': ro14, 'ms.json': no_points(w14), 'scores.json': not_started(sc)})

# i: the last game on the slate is put back to "not started"; anyone starting a player in it has him to come, and the
# first owner with nobody in it gets an empty slot in place of his first starter
last = max(sc, key=lambda g: g.get('start_time') or 0)
teams = {last['metadata']['home_team'], last['metadata']['away_team']}
sc_i = all_final(sc)
for g in sc_i:
    if g.get('start_time') == last.get('start_time') and g['metadata'].get('home_team') in teams:
        g.update(not_started([g])[0])
ms_i = copy.deepcopy(ms)
for t in ms_i:
    if not any((wk['players'].get(p) or {}).get('t') in teams for p in t['starters']):
        gone = t['starters'][0]
        t['starters'][0] = '0'
        t['players_points'].pop(gone, None)
        break
put('i', {'week.json': wk, 'rosters.json': ro, 'ms.json': ms_i, 'scores.json': sc_i, 'ms14.json': ms14})

# j: the slate in kickoff order, each game put at a different point of a game in progress, the rest left as they were
CLOCKS = [('Q1', 1, '12:34'), ('Q2', 2, '07:32'), ('H', 2, ''), ('Q3', 3, '0:45'), ('Q4', 4, '02:00'), ('OT', 5, '08:00'), ('Q2', 2, '15:00'), ('Q4', 4, '00:00')]
sc_j = copy.deepcopy(sc)
for g, (q, qn, tr) in zip(sorted(sc_j, key=lambda g: g.get('start_time') or 0), CLOCKS):
    g['status'] = 'in_game'
    g['metadata'].update(is_over=False, is_in_progress=True, has_started=True, status='inprogress', quarter=q, quarter_num=qn, time_remaining=tr)
put('j', {'week.json': wk, 'rosters.json': ro, 'ms.json': ms, 'scores.json': sc_j, 'ms14.json': ms14})
