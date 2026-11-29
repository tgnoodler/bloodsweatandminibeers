#!/usr/bin/env python3
"""Radar check (2026-11-29): the Mac's Ice Radar against the cloud's, for the first day the cloud publishes it.

Run by build/live.sh after the Mac's own radar build (every two minutes). Reads:
  this computer   data/radar_status.json, data/radar_state.json, data/logs/radar_log_wk{W}.json, data/ice_due.json,
                  issues/iceradar-week{W}.html
  the cloud       radar_status.json, radar.html, home/data/radar_state.json, home/data/logs/radar_log_wk{W}.json,
                  home/data/ice_due.json, all from main on GitHub, through a mirror in data/radarcheck/mirror
                  (never the site/ folder)
Compares what each says: the status counts, every player's tier, the week's event log, the tiles on the page, Ices owed,
and how far apart the two builds are in time. The two run on different clocks, so a difference counts only once it has
been seen on two checks at least four minutes apart. Writes data/radarcheck/checks_wk{W}.jsonl (every check) and
data/radarcheck/report.md (what is wrong now, what was wrong and cleared), and pushes report.md to the branch radar-check
when it changes or every 30 minutes. Stops by itself after STOP_AT.

  python3 build/radarcheck.py            one check
  python3 build/radarcheck.py --nopush   one check, no push
"""
import datetime, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'radarcheck'); MIRROR = os.path.join(OUT, 'mirror'); REPORTREPO = os.path.join(OUT, 'report-repo')
REMOTE = 'git@github.com:tgnoodler/bloodsweatandminibeers.git'; BRANCH = 'radar-check'
STOP_AT = datetime.datetime(2026, 12, 1, 1, 30)          # after Monday night's game; the check is for this week only
PERSIST_S = 240                                           # a difference must outlast this to count
NOW = datetime.datetime.now()
if NOW > STOP_AT: sys.exit()
os.makedirs(OUT, exist_ok=True)

def sh(*a, cwd=None, timeout=60):
    return subprocess.run(a, cwd=cwd, capture_output=True, text=True, timeout=timeout)
def load(p, d=None):
    try: return json.load(open(p))
    except Exception: return d

# ---------------- the cloud's files, from GitHub ----------------
if not os.path.isdir(os.path.join(MIRROR, '.git')):
    sh('git', 'clone', '-q', '--depth', '1', '--filter=blob:none', '--no-checkout', '--branch', 'main', REMOTE, MIRROR, timeout=180)
f = sh('git', 'fetch', '-q', '--depth', '1', 'origin', 'main', cwd=MIRROR, timeout=90)
fetched = f.returncode == 0
def cloud(path, as_json=True):
    r = sh('git', 'show', 'FETCH_HEAD:' + path, cwd=MIRROR)
    if r.returncode: return None
    if not as_json: return r.stdout
    try: return json.loads(r.stdout)
    except Exception: return None
cloud_commit = sh('git', 'log', '-1', '--format=%h %ct %s', 'FETCH_HEAD', cwd=MIRROR).stdout.strip()

# ---------------- this computer's ----------------
M = {'status': load(os.path.join(ROOT, 'data', 'radar_status.json'), {}) or {}}
W = int(M['status'].get('week') or 0)
M['state'] = load(os.path.join(ROOT, 'data', 'radar_state.json'), {}) or {}
M['log'] = load(os.path.join(ROOT, 'data', 'logs', f'radar_log_wk{W}.json'), []) or []
M['due'] = load(os.path.join(ROOT, 'data', 'ice_due.json'), {}) or {}
try: M['page'] = open(os.path.join(ROOT, 'issues', f'iceradar-week{W}.html')).read()
except Exception: M['page'] = ''
C = {'status': cloud('radar_status.json') or {}, 'state': cloud('home/data/radar_state.json') or {},
     'log': cloud(f'home/data/logs/radar_log_wk{W}.json') or [], 'due': cloud('home/data/ice_due.json') or {},
     'page': cloud('radar.html', False) or ''}

# ---------------- compare ----------------
diffs = {}          # key -> one line saying what differs
def d(key, text): diffs[key] = text

def built_at(s):
    """'Sunday 8:25 AM' -> a datetime today (or the last such weekday)."""
    m = re.match(r'(\w+day) (\d+):(\d+) ([AP]M)', s.get('built') or '')
    if not m: return None
    h = int(m.group(2)) % 12 + (12 if m.group(4) == 'PM' else 0)
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    back = (NOW.weekday() - days.index(m.group(1))) % 7
    return (NOW - datetime.timedelta(days=back)).replace(hour=h, minute=int(m.group(3)), second=0, microsecond=0)

mb, cb = built_at(M['status']), built_at(C['status'])
lag_min = round((mb - cb).total_seconds() / 60) if mb and cb else None
in_games = bool(M['status'].get('live') or M['status'].get('in_play'))
if not fetched: d('fetch', 'could not read GitHub this check')
if C['status'].get('week') != M['status'].get('week'): d('week', f"week: Mac {M['status'].get('week')}, cloud {C['status'].get('week')}")
# no staleness test on the built times: the cloud republishes only when the page changes, the Mac rebuilds every two minutes
for k in ('over', 'live', 'in_play', 'confirmed', 'warnings', 'averted'):
    if M['status'].get(k) != C['status'].get(k): d('status.' + k, f"status {k}: Mac {M['status'].get(k)!r}, cloud {C['status'].get(k)!r}")
for k in ('witching', 'all_clear'):
    a, b = sorted(map(str, M['status'].get(k) or [])), sorted(map(str, C['status'].get(k) or []))
    if a != b: d('status.' + k, f"status {k}: Mac {a}, cloud {b}")

mt, ct = M['state'].get('tiers') or {}, C['state'].get('tiers') or {}
names = {}
for e in M['log'] + C['log']: names[str(e.get('id'))] = f"{e.get('player')} ({e.get('owner')})"
for pid in sorted(set(mt) | set(ct)):
    if mt.get(pid) != ct.get(pid):
        d('tier.' + pid, f"{names.get(pid, pid)}: Mac {mt.get(pid) or 'not on the radar'}, cloud {ct.get(pid) or 'not on the radar'}")

def ev(log): return {(e.get('kind'), str(e.get('id')), e.get('owner')): e for e in log}
me, ce = ev(M['log']), ev(C['log'])
lags = []
for k in sorted(set(me) | set(ce), key=str):
    if k not in ce: d('ev.' + '|'.join(map(str, k)), f"event the cloud does not have: {k[0]} for {names.get(k[1], k[1])} at {me[k].get('clock')}")
    elif k not in me: d('ev.' + '|'.join(map(str, k)), f"event the Mac does not have: {k[0]} for {names.get(k[1], k[1])} at {ce[k].get('clock')}")
    else:
        try: lags.append((datetime.datetime.strptime(ce[k]['time'], '%Y-%m-%d %H:%M') - datetime.datetime.strptime(me[k]['time'], '%Y-%m-%d %H:%M')).total_seconds() / 60)
        except Exception: pass

def tiles(h): return {m.group(1): (m.group(2), m.group(3)) for m in re.finditer(r'data-k="([^"]*)" data-owner="([^"]*)" data-tier="([^"]*)"', h)}
mp, cp = tiles(M['page']), tiles(C['page'])
for k in sorted(set(mp) | set(cp)):
    if mp.get(k) != cp.get(k): d('tile.' + k, f"page tile {k}: Mac {mp.get(k)}, cloud {cp.get(k)}")
if M['page'] and not C['page']: d('page', 'the cloud has no radar.html')

def dues(x):
    rows = x.get('due') if isinstance(x, dict) else x
    return {json.dumps(r, sort_keys=True) for r in (rows or [])} if isinstance(rows, list) else {json.dumps(x, sort_keys=True)}
if dues(M['due']) != dues(C['due']): d('due', 'Ices owed (ice_due.json) differ between the Mac and the cloud')

# ---------------- persistence: only differences that last ----------------
SP = os.path.join(OUT, 'state.json'); S = load(SP, {}) or {}
open_ = S.get('open', {}); cleared = S.get('cleared', [])
now_s = int(time.time())
for k, text in diffs.items():
    o = open_.setdefault(k, {'first': now_s, 'text': text, 'seen': 0}); o['last'] = now_s; o['text'] = text; o['seen'] += 1
for k in list(open_):
    if k not in diffs:
        o = open_.pop(k)
        if o['last'] - o['first'] >= PERSIST_S: cleared.append({'text': o['text'], 'from': o['first'], 'to': now_s})
real = {k: o for k, o in open_.items() if now_s - o['first'] >= PERSIST_S and o['seen'] >= 2}
S.update(open=open_, cleared=cleared[-200:], checks=S.get('checks', 0) + 1, lag_max=max([S.get('lag_max', 0)] + [abs(x) for x in lags] or [0]))
json.dump(S, open(SP, 'w'))
with open(os.path.join(OUT, f'checks_wk{W}.jsonl'), 'a') as fh:
    fh.write(json.dumps({'at': NOW.strftime('%Y-%m-%d %H:%M:%S'), 'cloud_commit': cloud_commit, 'lag_min': lag_min, 'in_games': in_games,
                         'diffs': diffs, 'event_lag_min': lags}) + '\n')

# ---------------- the report ----------------
def hm(t): return datetime.datetime.fromtimestamp(t).strftime('%-I:%M %p')
lines = [f"# Radar check, Week {W}", '',
         f"The Mac's Ice Radar (built on the Mac, not published) against the cloud's (published from GitHub). "
         f"A difference is listed once it has lasted {PERSIST_S // 60} minutes over two checks or more.", '',
         f"- Checks so far: {S['checks']}. Last check: {NOW.strftime('%A %-I:%M %p')}. Games on: {'yes' if in_games else 'no'}.",
         f"- Mac built {M['status'].get('built')}; cloud last published {C['status'].get('built')} (it republishes only when the page changes; commit {cloud_commit.split(' ')[0] if cloud_commit else '?'}).",
         f"- Ices confirmed: Mac {M['status'].get('confirmed')}, cloud {C['status'].get('confirmed')}. Events this week: Mac {len(me)}, cloud {len(ce)}.",
         f"- Event timing, cloud minus Mac: " + (f"average {sum(lags) / len(lags):+.1f} min, worst {max(lags, key=abs):+.0f} min over {len(lags)} matched events." if lags else 'no matched events yet.'),
         '', '## Wrong right now', '']
lines += [f"- {o['text']} (since {hm(o['first'])})" for o in sorted(real.values(), key=lambda o: o['first'])] or ['- Nothing. The two agree.']
lines += ['', '## Was wrong, has cleared', '']
lines += [f"- {c['text']} ({hm(c['from'])} to {hm(c['to'])})" for c in reversed(cleared[-40:])] or ['- Nothing yet.']
report = '\n'.join(lines) + '\n'
open(os.path.join(OUT, 'report.md'), 'w').write(report)

# ---------------- push the report when it says something new, or every 30 minutes ----------------
if '--nopush' in sys.argv: print(report); sys.exit()
body = report.split('## Wrong right now', 1)[1]
if body == S.get('pushed_body') and now_s - S.get('pushed_at', 0) < 1800: sys.exit()
if not os.path.isdir(os.path.join(REPORTREPO, '.git')):
    os.makedirs(REPORTREPO, exist_ok=True); sh('git', 'init', '-q', '-b', BRANCH, cwd=REPORTREPO); sh('git', 'remote', 'add', 'origin', REMOTE, cwd=REPORTREPO)
    if sh('git', 'fetch', '-q', 'origin', BRANCH, cwd=REPORTREPO).returncode == 0: sh('git', 'reset', '-q', '--hard', 'FETCH_HEAD', cwd=REPORTREPO)
open(os.path.join(REPORTREPO, 'radar-check.md'), 'w').write(report)
sh('git', 'add', '-A', cwd=REPORTREPO)
sh('git', '-c', 'user.name=Tanner', '-c', 'user.email=tanner@users.noreply.github.com', 'commit', '-q', '-m', f"Radar check {NOW.strftime('%-I:%M %p')}",
   '-m', 'Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>', cwd=REPORTREPO)
if sh('git', 'push', '-q', 'origin', 'HEAD:' + BRANCH, cwd=REPORTREPO, timeout=90).returncode == 0:
    S.update(pushed_body=body, pushed_at=now_s); json.dump(S, open(SP, 'w'))
