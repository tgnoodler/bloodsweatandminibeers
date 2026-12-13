"""The tape: the prices of every race on the End of Season Odds Tracker, written down through a game day.

The Bib & Bubble Watch page (watch.html) draws today's line for the caddy suit, for the last playoff seat and for
each seed above it, and names the Rundown items that moved it. The page works the prices out itself from Sleeper's live feeds, but only for
the moment it is looking at: what they were an hour ago is written down nowhere else. This file is where.

The watch (live.py) calls note() once a pass. A reading is taken
  - when the Rundown reports something: one for the pass before and one for this pass, twenty seconds apart, so the
    move between the two can be laid at that item's door, and
  - every five minutes while a game is on.
A reading is the page's own model run on the feeds as they stood (watch/ref.py --quick: the model's Python copy,
which agrees with the page count for count), kept as each owner's count of last places and of
finishes in each playoff seed, out of the model's runs. The model takes a second or more, so it runs off to the side, one at a time, and the watch never
waits for it: a reading lands a pass or two after the moment it describes.

Nothing here can cost the Rundown a pass. live.py calls this inside its own try; a model run that fails or hangs is
dropped, and after three in a row the tape rests for a quarter of an hour.

scoreboard/tape.json:  {"v": 3, "week": 14, "n": 20000, "r": [{"t": ms, "bib": {owner: count},
"s1": {owner: count}, ... "s6": {owner: count}, "ev": [the "t" of each Rundown item first seen on this reading's
pass], "u": ms}, ...]}, oldest first. "s1" is the 1 seed: each owner's count of finishes there. The six seeds add up to his playoff seats, so those are not kept as well. An owner left out
of a reading has a count of 0. "u" is there when a later reading found nothing changed and was not kept: the
prices are known to have held through that moment, so the page can tell a fresh reading from a stale one when it lays
a move at a Rundown item's door. Only the feeds' public numbers go in: no lineups, no league file.
"""
import os, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sleeper import read_json, write_json

HERE = os.path.dirname(os.path.abspath(__file__))
EVERY_MS = 5 * 60 * 1000        # with nothing in the Rundown, still take a reading this often while a game is on
ROSTERS_MS = 10 * 60 * 1000     # how often the league's records are read again
REST_MS = 15 * 60 * 1000        # after three failed readings in a row, leave the tape alone this long
SLOW_S = 90                     # a model run that has taken this long is given up on
KEEP = 1500                     # readings kept in the file; a week of game days is well under that
QUEUE = 8                       # readings that may wait for the model at once
REG = 14                        # the regular season's last week, as in watch/ref.py
V = 3                           # the file's shape. 2 added the seeds; 3 added the last of them and dropped the count of playoff seats. An older shape is not carried on


def lean(ms):
    """Sleeper's matchups cut down to what the model reads: each side's starters and their points."""
    out = []
    for t in ms or []:
        pp, st = t.get('players_points') or {}, t.get('starters') or []
        out.append({'roster_id': t.get('roster_id'), 'matchup_id': t.get('matchup_id'), 'starters': list(st),
                    'players_points': {p: pp.get(p) or 0 for p in st if p and p != '0'}})
    return out


def clocks(sc):
    """The NFL games cut down to what the model reads: who is playing, and how much of each game is left."""
    keys = ('home_team', 'away_team', 'is_over', 'status', 'is_in_progress', 'has_started', 'quarter_num', 'quarter', 'time_remaining')
    return [{'status': g.get('status'), 'start_time': g.get('start_time'),
             'metadata': {k: (g.get('metadata') or {}).get(k) for k in keys}} for g in sc or []]


class Run:
    """One model run off to the side: ref.py --quick on a folder holding the feeds as they stood."""

    def __init__(self, files):
        self.d = tempfile.mkdtemp(prefix='bsmb-tape-')      # never inside the checkout: the watch commits whatever changes there
        for name, obj in files.items():
            write_json(os.path.join(self.d, name), obj)
        self.err = open(os.path.join(self.d, 'err.txt'), 'w')
        self.p = subprocess.Popen([sys.executable, os.path.join(HERE, 'watch', 'ref.py'), self.d, '--quick'],
                                  stdout=subprocess.DEVNULL, stderr=self.err)
        self.at = time.time()

    def poll(self):
        """None while the model runs; then its answer, or an Exception saying why there is none."""
        rc = self.p.poll()
        if rc is None:
            if time.time() - self.at < SLOW_S:
                return None
            self.stop()
            return RuntimeError('the model took more than %d seconds' % SLOW_S)
        self.err.close()
        if rc:
            why = (read_text(os.path.join(self.d, 'err.txt')) or '').strip()[-300:]
            out = RuntimeError('the model stopped: ' + why)
        else:
            out = read_json(os.path.join(self.d, 'quick.json')) or RuntimeError('the model wrote nothing')
        shutil.rmtree(self.d, ignore_errors=True)
        return out

    def stop(self):
        try:
            self.p.kill()
            self.p.wait(timeout=5)
        except Exception:
            pass
        try:
            self.err.close()
        except Exception:
            pass
        shutil.rmtree(self.d, ignore_errors=True)


def read_text(path):
    try:
        with open(path) as f:
            return f.read()
    except Exception:
        return None


class Tape:
    def __init__(self, path, week, get, start=Run):
        """path: scoreboard/tape.json. get: sleeper.get, for the league's records. start: what runs the model (tests pass their own)."""
        self.path, self.week, self.get, self.start = path, week, get, start
        saved = read_json(path) or {}
        ok = saved.get('v') == V and saved.get('week') == week and isinstance(saved.get('r'), list)
        self.r = [x for x in saved['r'] if isinstance(x, dict) and x.get('t')] if ok else []     # a new week starts a new tape
        self.n = saved.get('n') if ok else None
        self.q, self.job, self.prev = [], None, None
        self.done_t = self.r[-1]['t'] if self.r else 0      # the newest moment a reading has been taken for, kept or not
        self.bad, self.rest_until, self.now = 0, 0, 0
        self.ro, self.ro_at, self.fut = None, 0, {}

    def note(self, now, W, ms, sc, new, live):
        """One pass of the watch: the time, the week's data, Sleeper's matchups and game clocks as just read, the
        Rundown items this pass added, and whether a game is on. Returns True if tape.json was written."""
        self.now = now
        if not W or W.get('week') != self.week:
            return False
        wrote = self._collect()
        if now < self.rest_until:
            self.prev = None
            return wrote
        cur = {'t': now, 'W': W, 'ms': lean(ms), 'sc': clocks(sc), 'ev': []}
        asked = max([self.done_t] + [j['t'] for j in self.q] + ([self.job['t']] if self.job else []))
        ev = sorted(e['t'] for e in new or [] if isinstance(e, dict) and isinstance(e.get('t'), (int, float)))
        if ev:
            if self.prev and self.prev['t'] > asked:
                self._ask(self.prev)                # the moment before, so that the move is this item's and nothing else's
            cur['ev'] = ev
            self._ask(cur)
        elif live and now - asked >= EVERY_MS:
            self._ask(cur)
        self.prev = cur
        self._next()
        return wrote

    def close(self, wait=15):
        """The watch is leaving: give a run that is nearly done a moment, then let the rest go. True if tape.json was written."""
        end, wrote = time.time() + wait, False
        while self.job and time.time() < end:
            wrote = self._collect() or wrote
            if self.job:
                time.sleep(.25)
        if self.job:
            self.job['run'].stop()
            self.job = None
        self.q = []
        return wrote

    # ---- inside ----
    def _ask(self, snap):
        self.q.append(snap)
        while len(self.q) > QUEUE:
            # too far behind: let go of the oldest reading that no Rundown item hangs on. If every one has an item,
            # the oldest goes and the next one carries its items
            i = next((i for i, j in enumerate(self.q) if not j['ev']), 0)
            gone = self.q.pop(i)
            if gone['ev'] and self.q:
                self.q[0]['ev'] = sorted(gone['ev'] + self.q[0]['ev'])

    def _next(self):
        if self.job or not self.q:
            return
        j = self.q.pop(0)
        try:
            self.job = {'t': j['t'], 'ev': j['ev'], 'run': self.start(self._files(j))}
        except Exception as e:
            self._fail(e)

    def _files(self, j):
        W = j['W']
        if self.ro is None or self.now - self.ro_at >= ROSTERS_MS:
            ro = self.get('/v1/league/%s/rosters' % W['league'], tries=1)
            self.ro = [{'roster_id': r['roster_id'], 'settings': r.get('settings') or {}} for r in ro]
            self.ro_at = self.now
        files = {'week.json': W, 'rosters.json': self.ro, 'ms.json': j['ms'], 'scores.json': j['sc']}
        s = self.ro[0]['settings']
        played = (int(s.get('wins') or 0) + int(s.get('losses') or 0) + int(s.get('ties') or 0)) // 2
        for n in range(played + 1, REG + 1):        # a week that is over but not yet in the records, and every week still to come
            if n == W['week']:
                continue
            if n not in self.fut:
                self.fut[n] = lean(self.get('/v1/league/%s/matchups/%d' % (W['league'], n), tries=1))
            files['ms%d.json' % n] = self.fut[n]
        return files

    def _collect(self):
        if not self.job:
            return False
        out = self.job['run'].poll()
        if out is None:
            return False
        j, self.job = self.job, None
        if isinstance(out, Exception):
            self._fail(out)
            return False
        try:
            n = int(out['runs'])
            rd = {'t': j['t'], 'bib': {k: int(v) for k, v in out['bib'].items() if v}}
            for i, c in enumerate(out.get('sd') or []):
                rd['s%d' % (i + 1)] = {k: int(v) for k, v in c.items() if v}
        except Exception as e:
            self._fail(e)
            return False
        self.bad, self.done_t = 0, max(self.done_t, j['t'])
        if j['ev']:
            rd['ev'] = j['ev']
        last = self.r[-1] if self.r else None
        counts = lambda r: {k: v for k, v in r.items() if k not in ('t', 'ev', 'u')}
        if last and not j['ev'] and self.n == n and counts(last) == counts(rd):
            last['u'] = j['t']                      # nothing moved, and no Rundown item hangs on this reading: it is not
            return False                            # kept, but the last one is known to hold through ("u") this moment
        if self.n != n:
            self.r, self.n = [], n                  # counts out of a different number of runs cannot share a tape
        self.r = (self.r + [rd])[-KEEP:]
        write_json(self.path, {'v': V, 'week': self.week, 'n': self.n, 'r': self.r})
        return True

    def _fail(self, e):
        self.bad += 1
        print('tape: a reading was dropped:', repr(e)[:300])
        if self.bad >= 3:
            self.bad, self.q, self.rest_until = 0, [], self.now + REST_MS
            print('tape: three in a row; resting for %d minutes' % (REST_MS // 60000))
