#!/usr/bin/env python3
"""Pull everything the newsletter needs from the Sleeper API into data/raw/.

Run after Monday night. No arguments needed: it reads the current week from
the league itself. Re-running overwrites, so old weeks get refreshed too.
"""
import json, os, sys, time, urllib.request

BASE = 'https://api.sleeper.app/v1/'
LEAGUE = '1388943652427943936'
SEASON = '2026'
REG_WEEKS = 14
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '..', 'data', 'raw')
# Sleeper display names -> first names, for past seasons
DISPLAY = {'ihoby': 'Ian', 'tannermgage': 'Tanner', 'BSedlak': 'Brad', 'wdisinger': 'Will',
           'craigmccubbin1': 'Craig', 'tybaker3': 'Ty', 'Hquandt14': 'Hayden', 'pjwill2': 'PJ',
           'egal': 'Ethan', 'skojec02': 'Sko', 'johntra21': 'John T', 'ScottPelan': 'Pelan'}


def get(path, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(BASE + path, timeout=60) as r:
                return json.load(r)
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(2)


def save(name, obj):
    os.makedirs(RAW, exist_ok=True)
    with open(os.path.join(RAW, name), 'w') as f:
        json.dump(obj, f)
    print(f'  {name}')


def main():
    league = get(f'league/{LEAGUE}')
    last = league['settings']['last_scored_leg']
    nxt = league['settings']['leg']
    if int(os.environ.get('MBM_LAST') or 0) > last: last = int(os.environ['MBM_LAST']); nxt = last + 1      # the week-end build: every game is final but Sleeper has not scored the week
    print(f'{league["name"]}: last scored week {last}, current week {nxt}')

    print('season files')
    save('league.json', league)
    save('users.json', get(f'league/{LEAGUE}/users'))
    save('rosters.json', get(f'league/{LEAGUE}/rosters'))
    drafts = get(f'league/{LEAGUE}/drafts')
    save('drafts.json', drafts)
    if drafts:
        save('picks.json', get(f'draft/{drafts[0]["draft_id"]}/picks'))

    print('schedule (all regular season weeks)')
    for w in range(1, REG_WEEKS + 1):
        save(f'matchups_{w}.json', get(f'league/{LEAGUE}/matchups/{w}'))

    print('weekly transactions and stats')
    for w in range(1, last + 2):
        save(f'transactions_{w}.json', get(f'league/{LEAGUE}/transactions/{w}'))
    for w in range(1, last + 1):
        save(f'stats_{w}.json', get(f'stats/nfl/regular/{SEASON}/{w}'))

    print('projections, every played week and the coming one')
    for w in range(1, nxt + 1):
        f = os.path.join(RAW, f'projections_{w}.json')
        if w < nxt and os.path.exists(f):
            continue   # a finished week's projections do not change
        save(f'projections_{w}.json', get(f'projections/nfl/regular/{SEASON}/{w}'))

    print('league history')
    hist = []
    prev = league.get('previous_league_id')
    while prev:
        lg = get(f'league/{prev}')
        hist.append({
            'season': lg['season'],
            'league_id': prev,
            'users': get(f'league/{prev}/users'),
            'rosters': get(f'league/{prev}/rosters'),
            'winners_bracket': get(f'league/{prev}/winners_bracket'),
            'playoff_week_start': lg['settings']['playoff_week_start'],
        })
        prev = lg.get('previous_league_id')
    save('history.json', hist)

    # every past game, once. Past seasons never change, so only missing weeks are fetched.
    hdir = os.path.join(RAW, 'history'); os.makedirs(hdir, exist_ok=True)
    allgames = []
    for h in hist:
        u = {x['user_id']: x['display_name'] for x in h['users']}
        r = {x['roster_id']: u.get(x['owner_id']) for x in h['rosters']}
        for w in range(1, 18):
            f = os.path.join(hdir, f'{h["season"]}_m{w}.json')
            if os.path.exists(f):
                m = json.load(open(f))
            else:
                m = get(f'league/{h["league_id"]}/matchups/{w}')
                json.dump(m, open(f, 'w'))
            if not m or all(t['points'] == 0 for t in m):
                continue
            for t in m:
                if t.get('matchup_id') is None:
                    continue
                o = next((x for x in m if x['matchup_id'] == t['matchup_id'] and x['roster_id'] != t['roster_id']), None)
                allgames.append({'season': h['season'], 'week': w, 'owner': DISPLAY.get(r[t['roster_id']], r[t['roster_id']]),
                                 'pts': t['points'], 'opp': DISPLAY.get(r[o['roster_id']], r[o['roster_id']]) if o else None,
                                 'opp_pts': o['points'] if o else None, 'starters': t['starters'], 'pp': t.get('players_points') or {},
                                 'playoff': w >= h['playoff_week_start']})
    json.dump(allgames, open(os.path.join(hdir, 'allgames.json'), 'w'))
    print(f'  history/allgames.json ({len(allgames)} games)')

    players = os.path.join(RAW, 'players.json')
    age = (time.time() - os.path.getmtime(players)) / 86400 if os.path.exists(players) else 999
    if age > 30 or '--players' in sys.argv:
        print('players map (11 MB)')
        save('players.json', get('players/nfl'))
    else:
        print(f'players map is {age:.0f} days old, skipping (pass --players to force)')


if __name__ == '__main__':
    main()
