"""Pull everything Sleeper keeps about this league's past seasons, once, and cache it under data/raw/history/.

Run by hand (python3 build/pull_history.py). Safe to re-run: files that exist are skipped unless --force is given.
What it fetches for each past season: league settings (scoring, roster slots), users, rosters, both playoff brackets,
every week's matchups, every transaction (winning and losing waiver bids, free agents, trades), the auction and its picks,
and each week's league-wide player stats and projections.
"""
import json, os, sys, time, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST = os.path.join(ROOT, 'data', 'raw', 'history'); os.makedirs(HIST, exist_ok=True)
FORCE = '--force' in sys.argv
def get(u):
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=40))
def cache(name, url, pause=0.12):
    f = os.path.join(HIST, name)
    if os.path.exists(f) and not FORCE: return json.load(open(f)), False
    try: d = get(url)
    except Exception as e: print('  failed', name, e); return None, False
    json.dump(d, open(f, 'w')); time.sleep(pause); return d, True
new = 0
for h in json.load(open(os.path.join(ROOT, 'data', 'raw', 'history.json'))):
    sn, lid = h['season'], h['league_id']; n0 = new
    for name, url in ((f'league_{sn}.json', f'https://api.sleeper.app/v1/league/{lid}'), (f'users_{sn}.json', f'https://api.sleeper.app/v1/league/{lid}/users'),
                      (f'rosters_{sn}.json', f'https://api.sleeper.app/v1/league/{lid}/rosters'), (f'winners_{sn}.json', f'https://api.sleeper.app/v1/league/{lid}/winners_bracket'),
                      (f'losers_{sn}.json', f'https://api.sleeper.app/v1/league/{lid}/losers_bracket'), (f'traded_picks_{sn}.json', f'https://api.sleeper.app/v1/league/{lid}/traded_picks')):
        d, got = cache(name, url); new += got
    for w in range(1, 19):
        for name, url in ((f'{sn}_m{w}.json', f'https://api.sleeper.app/v1/league/{lid}/matchups/{w}'), (f'stats_{sn}_{w}.json', f'https://api.sleeper.app/v1/stats/nfl/regular/{sn}/{w}'),
                          (f'proj_{sn}_{w}.json', f'https://api.sleeper.app/v1/projections/nfl/regular/{sn}/{w}')):
            d, got = cache(name, url); new += got
    if not os.path.exists(os.path.join(HIST, f'tx_{sn}.json')) or FORCE:
        allt = []
        for w in range(1, 19):
            try: allt += get(f'https://api.sleeper.app/v1/league/{lid}/transactions/{w}')
            except Exception: pass
            time.sleep(0.12)
        json.dump(allt, open(os.path.join(HIST, f'tx_{sn}.json'), 'w')); new += 1
    if not os.path.exists(os.path.join(HIST, f'draft_{sn}.json')) or FORCE:
        ds = get(f'https://api.sleeper.app/v1/league/{lid}/drafts')
        json.dump({'draft': ds[0] if ds else None, 'type': ds[0].get('type') if ds else None, 'picks': get(f'https://api.sleeper.app/v1/draft/{ds[0]["draft_id"]}/picks') if ds else []}, open(os.path.join(HIST, f'draft_{sn}.json'), 'w')); new += 1
    print(sn, 'fetched', new - n0, 'new files')
print('done.', len(os.listdir(HIST)), 'files in data/raw/history')
