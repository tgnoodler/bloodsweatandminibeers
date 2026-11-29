#!/usr/bin/env python3
"""The Front Office at the end of the week. Run by build/live.sh every two minutes; does nothing until the Ice Radar says every game is
final. Then, without waiting for Sleeper to score the week (that can take until 2 AM; MBM_LAST adds the records itself), it pulls the week, builds its own copy of the season
file (data/season_weekend.json, so the Scoreboard and the newsletter keep reading the Wednesday one) and from it rebuilds the Record Book,
the home page and site/office.html.
Prints CHANGED when the page was rebuilt.  MBM_WEEKEND_OUT=/dir rehearses into that folder without waiting for Sleeper or marking the week done."""
import json, os, sys, time, subprocess, tempfile, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = os.path.join(ROOT, 'build')
MARK = os.path.join(ROOT, 'data', 'office_week.json'); SEASON = os.path.join(ROOT, 'data', 'season_weekend.json'); TEST = os.environ.get('MBM_WEEKEND_OUT')
def load(p, d=None):
    try: return json.load(open(p))
    except Exception: return d
RS = load(os.path.join(ROOT, 'data', 'radar_status.json'), {}) or {}; M = load(MARK, {}) or {}; W = int(RS.get('week') or 0)
cur = (load(os.path.join(ROOT, 'data', 'season.json'), {}) or {}).get('league', {}).get('last_scored_week', 0)
if not TEST and (not RS.get('over') or W <= max(M.get('week', 0), cur)): print('unchanged'); sys.exit()
if not TEST:
    if time.time() - M.get('asked', 0) < 600: print('unchanged'); sys.exit()        # a failed try waits ten minutes
    M['asked'] = int(time.time()); json.dump(M, open(MARK, 'w'))
env = dict(os.environ, MBM_SEASON_OUT=SEASON, MBM_SEASON=SEASON, MBM_LAST=str(W or ''))
def run(*a):
    r = subprocess.run([sys.executable] + list(a), cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    if r.returncode: print(r.stdout[-1500:]); print('weekend: %s failed' % a[0]); print('unchanged'); sys.exit()
    return r.stdout
run(os.path.join(B, 'pull.py')); run(os.path.join(B, 'season.py'))
if not TEST and (load(SEASON, {}) or {}).get('league', {}).get('last_scored_week', 0) < W: print('weekend: the season file does not have week', W); print('unchanged'); sys.exit()
dest = TEST or os.path.join(ROOT, 'site'); tmp = tempfile.mkdtemp(prefix='office-'); import glob
# the Record Book first (the Front Office carries it), built alone by gen3's MBM_RB switch; the newest editorial file stands in for the week's, which is not written until Wednesday
eds = sorted(glob.glob(os.path.join(ROOT, 'data', 'editorial', 'editorial_wk*.py')), key=lambda f: int(''.join(c for c in os.path.basename(f) if c.isdigit()) or 0))
env.update(MBM_RB=os.path.join(tmp, 'records.html'), MBM_EDITORIAL=eds[-1] if eds else '')
print(run(os.path.join(B, 'gen3.py')).strip().splitlines()[-1][:60]); del env['MBM_RB'], env['MBM_EDITORIAL']
if not os.path.exists(os.path.join(tmp, 'records.html')): print('weekend: no Record Book'); print('unchanged'); sys.exit()
RBSRC = os.path.join(TEST, 'records_src.html') if TEST else os.path.join(ROOT, 'data', 'records_src.html'); env['MBM_RB_SRC'] = RBSRC   # the ingredient office.py reads; site/records.html is a redirect
os.replace(os.path.join(tmp, 'records.html'), RBSRC)
# the home page (its Front Office line and numbers), from a private build of the site: only index.html is kept
hs = tempfile.mkdtemp(prefix='home-'); env['MBM_SITE'] = hs; run(os.path.join(B, 'site.py')); del env['MBM_SITE']
if os.path.exists(os.path.join(hs, 'index.html')): os.replace(os.path.join(hs, 'index.html'), os.path.join(dest, 'index.html'))
import shutil; shutil.rmtree(hs, ignore_errors=True)
env['MBM_OFFICE_SRC'] = dest
print(run(os.path.join(B, 'office.py'), '--out', tmp, '--src', dest).strip().splitlines()[-1])
for d, _, fs in os.walk(tmp):                                    # the page and its photo folder, file by file
    for f in fs:
        to = os.path.join(dest, os.path.relpath(os.path.join(d, f), tmp)); os.makedirs(os.path.dirname(to), exist_ok=True); os.replace(os.path.join(d, f), to)
if not TEST: M['week'] = W; json.dump(M, open(MARK, 'w'))
print('CHANGED')
