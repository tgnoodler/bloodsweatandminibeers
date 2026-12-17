#!/usr/bin/env python3
"""Runs the Rundown engine live.

Started by .github/workflows/scoreboard-live.yml: on a schedule, by the Scoreboard week job, and whenever the home
computer pushes a build. GitHub starts scheduled runs hours late, so a run that finds a kickoff within 16 hours
stays up and carries the watch itself: it naps until game time, then every 20 seconds reads the NFL scores, the
league's lineups and Sleeper's player stats, hands them to the engine, and commits the Rundown
(scoreboard/wire.json), the Ice status (scoreboard/status.json) and its own memory (scoreboard/state.json) whenever
they change. As it goes it also writes down the Bib & Bubble Watch page's two prices (scoreboard/tape.json, see
tape.py). Near GitHub's six-hour limit it starts its own replacement, checks that it is really running, and steps
aside; if the replacement does not come up it keeps the watch and keeps trying.
Only the oldest run keeps the watch; any other steps aside. A run that GitHub has taken and then left sitting in its
queue is not counted as one. With nothing within 16 hours it makes one pass and stops.

Run from the repo root:  python3 scoreboard/live.py [--once] [--no-push]
"""
import calendar, copy, json, os, subprocess, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, color, radar
from engine import Engine
from sleeper import game_states, get, now_ms, read_json, write_json
try:
    import tape
except Exception as e:                  # the tape is an extra for the Bib & Bubble Watch page: the watch runs without it
    tape = None
    print('tape unavailable:', repr(e))

HERE = 'scoreboard/'
FILES = [HERE + 'wire.json', HERE + 'status.json', HERE + 'state.json']
MAX_RUN = int(os.environ.get('LIVE_MAX_SECONDS') or 5 * 3600 + 15 * 60)
ALIVE_MS = 16 * 3600 * 1000     # stay up if a game kicks off within this long. GitHub starts scheduled runs hours late,
                                # so a run that is up has to carry the watch itself rather than count on the next one
OVERDUE_MS = 6 * 3600 * 1000    # and while a game is past its kickoff time but Sleeper has not marked it started
BUILD_EVERY_MS = 30 * 60 * 1000 # how often to check the page and the week's data while up
COOL_MS = 12 * 60 * 1000        # and this long after the last one ends, for the Ice calls
SETTLE = 40                     # seconds a push is given to finish building on the site before the next one
PUSH_EVERY_MS = 60 * 1000       # and the least time between our own pushes
RADAR_EVERY_MS = 60 * 1000      # how often the Ice Radar is rebuilt while this is up
BEAT_MS = 10 * 60 * 1000        # with nothing new in it, still refresh the status file this often while games are on
HARD_RUN = MAX_RUN + 29 * 60    # GitHub ends the job at 5 hours 50 minutes whatever it is doing
RETRY_S = 120                   # after a handover that did not take, keep the watch and try again this much later
QUEUE_S = 3 * 60                # a run GitHub has held in its queue this long is not counted on: it may never start
STATS = '/stats/nfl/%s/%d?season_type=regular&position[]=QB&position[]=RB&position[]=WR&position[]=TE&position[]=K&position[]=DEF'
REPO, TOKEN = os.environ.get('GITHUB_REPOSITORY'), os.environ.get('GITHUB_TOKEN')
WORKFLOW = 'scoreboard-live.yml'


def sh(*cmd, check=False):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(' '.join(cmd) + ': ' + r.stderr.strip()[-300:])
    return r


def api(method, path, body=None):
    req = urllib.request.Request('https://api.github.com' + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={'Authorization': 'Bearer ' + TOKEN, 'Accept': 'application/vnd.github+json',
                                          'User-Agent': 'bsmb-scoreboard'})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
        return json.loads(raw) if raw else {}


def active_runs():
    """Every run of this workflow that is running, or that GitHub has taken and not started yet."""
    runs = []
    for st in ('in_progress', 'queued'):
        runs += api('GET', '/repos/%s/actions/workflows/%s/runs?status=%s&per_page=50' % (REPO, WORKFLOW, st)).get('workflow_runs') or []
    return runs


def started(r):
    return r.get('status') == 'in_progress'


def waiting(r):
    """Taken by GitHub a moment ago and not started yet, which is how every run begins. One that has sat in the queue
    for minutes is another matter (on Monday of Week 13 one sat there all night) and is not counted on."""
    if r.get('status') != 'queued':
        return False
    try:
        return time.time() - calendar.timegm(time.strptime(r['created_at'], '%Y-%m-%dT%H:%M:%SZ')) < QUEUE_S
    except Exception:
        return False                                # no telling how long it has waited


def older_copy_running(started_only=False):
    """True if a run that began before this one has the watch. The oldest one keeps it.
    At the start, an older run that GitHub has only just taken counts as well: it is about to run. With started_only,
    for a run that already holds the watch, it does not: the watch is given up only to a run that is really going.
    An older run stuck in GitHub's queue never counts, or every later run would step aside for it for as long as it
    sat there, which is what kept the watch down through Monday night of Week 13."""
    if not (REPO and TOKEN and os.environ.get('GITHUB_RUN_ID')):
        return False
    try:
        me = int(os.environ['GITHUB_RUN_ID'])
        older = [r for r in active_runs() if int(r.get('id') or 0) < me]
        if not started_only:
            for r in older:
                if not started(r) and not waiting(r):
                    print("run %s has sat in GitHub's queue since %s; not waiting for it" % (r.get('id'), r.get('created_at')))
        return any(started(r) or (waiting(r) and not started_only) for r in older)
    except Exception as e:
        print('could not check for another copy:', repr(e))
        return False


def hand_over():
    """Start the next copy and make sure it really started. True once a newer copy is running. GitHub's own schedule
    cannot be trusted to start one in time, so on False the caller keeps the watch and tries again.
    A copy GitHub has taken but not started is not a handover. It can sit in the queue for hours: on Monday of
    Week 13 the old run left on seeing one there, and nothing watched that night.
    Coming back after a try that did not take, this looks before it asks. The copy asked for last time may be up by
    now, and one still fresh in the queue is waited for rather than joined by another. Once that one has sat too long
    another is asked for, which is harmless: of two copies started this way, the younger steps aside."""
    if not (REPO and TOKEN):
        return True                                 # run by hand: there is nothing to hand over to
    me = int(os.environ.get('GITHUB_RUN_ID') or 0)
    newer = lambda: [r for r in active_runs() if int(r.get('id') or 0) > me and r.get('event') == 'workflow_dispatch']
    try:
        seen = newer()
        if not any(started(r) or waiting(r) for r in seen):
            api('POST', '/repos/%s/actions/workflows/%s/dispatches' % (REPO, WORKFLOW), {'ref': 'main', 'inputs': {'takeover': '1'}})
        for _ in range(8):
            if any(started(r) for r in seen):
                break
            time.sleep(6)
            seen = newer()
        if any(started(r) for r in seen):
            print('handed over to a new run'); return True
        if seen:
            print("the new run is still in GitHub's queue")
    except Exception as e:
        print('handover failed:', repr(e))
    return False


def plan(now, games, ahead, last_live):
    """Should this run stay up, and how long until the next look? Returns (stay, seconds, why)."""
    if any(g['st'] == 1 for g in games):
        return True, 20, 'a game is on'
    if last_live and now - last_live <= COOL_MS:
        return True, 20, 'a game just ended'
    kicks = [g['kick'] for g in games if g['st'] == 0] + list(ahead or [])
    if any(0 <= now - k <= OVERDUE_MS for k in kicks):
        return True, 20, 'kickoff time has passed and the game has not shown as started yet'
    ahead_ms = [k - now for k in kicks if k > now]
    if not ahead_ms or min(ahead_ms) > ALIVE_MS:
        return False, 0, 'no kickoff within %d hours' % (ALIVE_MS // 3600000)
    nxt = min(ahead_ms)
    return True, (20 if nxt <= 10 * 60000 else 60 if nxt <= 75 * 60000 else 300), 'next kickoff in %d minutes' % (nxt // 60000)


OWN = ['scoreboard', 'scoreboard.html', 'report.html', 'sw.js', 'home', 'radar.html', 'radar_status.json', 'img']     # written by the cloud build


def publish(paths, msg, push=True):
    """Commit the given paths if they changed and push, riding over the home computer's own pushes."""
    if not push or not sh('git', 'status', '--porcelain', '--', *paths).stdout.strip():
        return False
    sh('git', 'add', '--', *paths)
    sh('git', 'commit', '-q', '-m', msg)
    for i in range(5):
        if sh('git', 'pull', '--rebase', '-q', 'origin', 'main').returncode:
            # Someone else changed one of the same files. Ours are whole snapshots, so take theirs for everything
            # and lay back on top only the files this run has itself changed since it last matched main. Everything
            # else stays as it is upstream: on 2026-12-17 laying back every file in OWN undid a fix pushed ten
            # minutes earlier, because the copy this run started from was older than the fix.
            sh('git', 'rebase', '--abort')
            mine = {}
            base = sh('git', 'merge-base', 'HEAD', 'origin/main').stdout.strip() or 'HEAD~1'
            for f in sh('git', 'diff', '--name-only', base, 'HEAD', '--', *[x for x in OWN if os.path.exists(x)]).stdout.split('\n'):
                if not f:
                    continue
                try:
                    mine[f] = open(f, 'rb').read()
                except Exception:
                    pass
            sh('git', 'fetch', '-q', 'origin', 'main')
            sh('git', 'reset', '-q', '--hard', 'origin/main')
            for f, data in mine.items():
                os.makedirs(os.path.dirname(f) or '.', exist_ok=True)
                open(f, 'wb').write(data)
            sh('git', 'add', '--', *[x for x in OWN if os.path.exists(x)])
            sh('git', 'commit', '-q', '-m', msg)
        # Each push starts a site build, and a newer push cancels one still running. Give the last push, ours or the
        # home computer's, time to finish building before sending the next, or the site could stop updating.
        try:
            age = time.time() - int(sh('git', 'log', '-1', '--format=%ct', 'origin/main').stdout.strip() or 0)
            if 0 <= age < SETTLE:
                time.sleep(SETTLE - age)
                continue                        # look again before pushing: something may have landed while we waited
        except Exception:
            pass
        if sh('git', 'push', '-q', 'origin', 'HEAD:main').returncode == 0:
            return True
        time.sleep(2 + 2 * i)
    print('push failed; will try again with the next change')
    return False


def open_tape(W, old=None):
    """The tape of the Bib & Bubble Watch page's two races for this week (tape.py), or None: there are no races to
    price after the regular season, and a tape that cannot be opened is done without."""
    try:
        if old is not None:
            old.close(0)
        return tape.Tape(HERE + 'tape.json', W['week'], get) if tape and W['week'] <= tape.REG else None
    except Exception as e:
        print('tape skipped:', repr(e))
        return None


def strip(d, *keys):
    return {k: v for k, v in (d or {}).items() if k not in keys}


def beat(now, live, E):
    """While a game is on, keep the 'built' time in status.json no more than BEAT_MS old, whatever else is or is not
    being pushed: the checker reads it to tell that the watch is alive. It goes by the file's own stamp, not by the
    time of the last push, which on a night when the Ice Radar is republished every minute is never ten minutes ago.
    Returns True if it refreshed the stamp."""
    if not live or now - int((read_json(HERE + 'status.json') or {}).get('built') or 0) < BEAT_MS:
        return False
    E.status['built'] = now
    write_json(HERE + 'status.json', E.status)
    write_json(HERE + 'state.json', E.s)
    return True


def main():
    once, push = '--once' in sys.argv, '--no-push' not in sys.argv
    started = time.time()
    takeover = os.environ.get('TAKEOVER') == '1'
    if push:
        sh('git', 'config', 'user.name', 'scoreboard')
        sh('git', 'config', 'user.email', 'scoreboard@users.noreply.github.com')
    if not takeover and older_copy_running():
        print('an older run is already watching; nothing to do'); return
    injury = lambda pid: get('/v1/players/nfl/' + pid, tries=1)
    E, W, season, ahead, T = None, {}, None, [], None
    last_live = last_build = last_guard = last_push = last_radar = 0     # so whatever the first pass finds is published straight away
    passes, handover_at, why = 0, MAX_RUN, 'starting'
    while True:
        now = now_ms()
        stay, nap = True, 60
        try:
            if now - last_build >= BUILD_EVERY_MS:      # the page, the week's data, and which week we are watching
                last_build = now
                build.main()
                W2 = read_json(HERE + 'week.json') or {}
                if W2.get('week') and (E is None or W2['week'] != E.week):
                    W, season = W2, W2['season']
                    E = Engine(W['week'], W, read_json(HERE + 'state.json'), read_json(HERE + 'wire.json'))
                    print('watching week', E.week)
                    T = open_tape(W, T)
                elif E is not None and W2.get('week') == E.week:
                    W = W2
                    E.W = W
                ahead = []
                cur = get('/v1/state/nfl')
                if E is not None and cur.get('season_type') == 'regular' and int(cur['week']) != E.week:
                    ahead = [g['start_time'] for g in get('/scores/nfl/regular/%s/%d' % (cur['season'], int(cur['week']))) if g.get('start_time')]
                publish(['.'], 'Scoreboard week roll', push)
            if now - last_radar >= RADAR_EVERY_MS:       # the Ice Radar page, the home build's own script
                last_radar = now
                try:
                    radar.run()
                    if radar.weekend():
                        last_build = 0              # the home page was rebuilt: put the cloud's pieces back on it now
                except Exception as e:
                    print('radar skipped:', repr(e))
            if E is None:
                print('no week data yet'); break
            week = E.week
            sc = get('/scores/nfl/regular/%s/%d' % (season, week))
            G = game_states(sc)
            games = list({g['k']: g for g in G.values()}.values())
            live = any(g['st'] == 1 for g in games)
            if live:
                last_live = now
            if games and now >= min(g['kick'] for g in games):
                ms = get('/v1/league/%s/matchups/%d' % (W['league'], week))
                known = set(W.get('players') or {})
                if any(p not in known for t in ms for p in (t.get('players') or [])) and now - last_build > 10 * 60 * 1000:
                    last_build = 0                  # someone was picked up: refresh names, teams and projections next pass
                stats = get(STATS % (season, week))
                keep = copy.deepcopy((E.s, E.ev))
                try:
                    new = E.tick(now, sc, ms, stats, injury)
                except Exception:
                    E.s, E.ev = keep                 # a pass that fails half way must not leave half its work behind
                    raise
                if new:                             # a livelier line for the big ones, if a key is set; never more than three a pass
                    color.apply(new, list((W.get('owners') or {}).values()))
                for e in new:
                    print(time.strftime('%H:%M:%S'), e['kind'], '|', e['text'])
                if E.feed() != read_json(HERE + 'wire.json'):
                    write_json(HERE + 'wire.json', E.feed())
                if strip(E.status, 'built') != strip(read_json(HERE + 'status.json'), 'built'):
                    write_json(HERE + 'status.json', E.status)
                if strip(E.s, 'last') != strip(read_json(HERE + 'state.json'), 'last'):
                    write_json(HERE + 'state.json', E.s)
                if T is not None:
                    try:                            # the prices as they stand, for the watch page's tape
                        T.note(now, W, ms, sc, new, live)
                    except Exception as e:          # an extra: it never costs the Rundown a pass
                        print('tape skipped:', repr(e))
                passes += 1
                if beat(now, live, E):                      # nothing new to report: prove we are still watching
                    print(time.strftime('%H:%M:%S'), 'still watching:', sum(1 for g in games if g['st'] == 1), 'live,', len(E.ev), 'entries')
                if now - last_push >= PUSH_EVERY_MS and publish(['.'], 'Rundown', push):
                    last_push = now_ms()
            stay, nap, now_why = plan(now, games, ahead, last_live)
            if now_why != why:
                why = now_why
                print(time.strftime('%H:%M:%S'), why)
        except Exception as e:                      # one bad pass must not end the watch
            print('pass skipped:', repr(e))
        if once or not stay:
            break
        ran = time.time() - started
        if ran > handover_at:
            if E is not None:                       # everything saved first, so the next copy starts from it
                write_json(HERE + 'state.json', E.s)
                publish(['.'], 'Rundown', push)
            if hand_over():
                break
            if ran > HARD_RUN:
                print('could not hand over before the time limit; the next scheduled or push-triggered run will pick the watch up')
                break
            print(time.strftime('%H:%M:%S'), 'could not hand over; keeping the watch and trying again shortly')
            handover_at = ran + RETRY_S
        if now - last_guard >= 5 * 60 * 1000 and (not takeover or time.time() - started > 180):
            last_guard = now
            if older_copy_running(started_only=True):
                print('an older run is watching; stepping aside'); break
        time.sleep(nap)
    if T is not None:
        try:
            T.close()                               # a reading that is nearly back is waited for; the rest is let go
        except Exception as e:
            print('tape skipped:', repr(e))
    if E is not None:
        write_json(HERE + 'state.json', E.s)        # leave the clock where the next copy can pick it up
        if not stay:                                # the games are over: one last look at the pages and the report card
            try:
                build.main()
            except Exception as e:
                print('last build skipped:', repr(e))
        publish(['.'], 'Rundown', push)
    print('done after', passes, 'passes:', why)


if __name__ == '__main__':
    main()
