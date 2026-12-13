"""Checks the tape (tape.py): what the live watch writes down for the Bib & Bubble Watch page's two races.
python3 scoreboard/test_tape.py   (about ten seconds: it runs the real model a few times on a made-up league)"""
import ast, json, os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tape
from tape import Tape

MIN = 60000
K = 1_800_000_000_000           # kickoff of the made-up early game
NAMES = ['Ann', 'Bob', 'Cy', 'Dee', 'Eve', 'Fay', 'Gus', 'Hal', 'Ivy', 'Jo', 'Kit', 'Lou']
WINS = [20, 18, 16, 15, 15, 13, 13, 12, 10, 10, 7, 7]          # after 13 weeks of two results each
TEAMS = ['AAA', 'BBB', 'CCC', 'DDD', 'EEE', 'FFF']             # AAA plays BBB early, CCC plays DDD late, EEE played FFF on Thursday


def league(week=14, played=13):
    W = {'week': week, 'season': '2026', 'league': 'L1', 'owners': {str(i + 1): n for i, n in enumerate(NAMES)}, 'players': {}}
    for i in range(12):
        for j in range(3):
            W['players']['p%d%d' % (i + 1, j)] = {'n': 'Player %d%d' % (i + 1, j), 't': TEAMS[(i + 2 * j) % 6], 'pr': 9 + (i * 7 + j * 5) % 11}
    ro = [{'roster_id': i + 1, 'owner_id': 'u%d' % i, 'players': ['x'], 'metadata': {'record': 'WLW'},
           'settings': {'wins': WINS[i] * played // 13, 'losses': 2 * played - WINS[i] * played // 13, 'ties': 0, 'fpts': 1800 - 22 * i, 'fpts_decimal': 7 * i}} for i in range(12)]
    return W, ro


def matchups(pts):
    """Sleeper's matchups, with each starter's points from pts(owner index, slot)."""
    return [{'roster_id': i + 1, 'matchup_id': i // 2 + 1, 'starters': ['p%d%d' % (i + 1, j) for j in range(3)], 'players': ['p%d0' % (i + 1), 'bench'],
             'players_points': dict([('p%d%d' % (i + 1, j), pts(i, j)) for j in range(3)] + [('bench', 99.0)])} for i in range(12)]


def game(home, away, kick, q=0, clock='15:00', over=False):
    started = q > 0 or over
    return {'status': 'complete' if over else 'in_game' if started else 'pre_game', 'start_time': kick, 'game_id': 'g' + home,
            'metadata': {'home_team': home, 'away_team': away, 'home_score': 3, 'away_score': 0, 'quarter_num': q, 'time_remaining': clock,
                         'is_over': over, 'has_started': started, 'is_in_progress': started and not over, 'quarter': 'Q%d' % q}}


def moment(k):
    """Three moments of the made-up Sunday: before the early kickoff, the early game in its third quarter, everything final."""
    thu = game('EEE', 'FFF', K - 3 * 24 * 60 * MIN, over=True)
    done = lambda i, j: TEAMS[(i + 2 * j) % 6] in ('EEE', 'FFF')
    if k == 0:
        return matchups(lambda i, j: 8.0 + i if done(i, j) else 0.0), [thu, game('AAA', 'BBB', K), game('CCC', 'DDD', K + 200 * MIN)]
    if k == 1:
        early = lambda i, j: TEAMS[(i + 2 * j) % 6] in ('AAA', 'BBB')
        return (matchups(lambda i, j: 8.0 + i if done(i, j) else (4.5 + (i * 3 + j) % 9 if early(i, j) else 0.0)),
                [thu, game('AAA', 'BBB', K, 3, '7:30'), game('CCC', 'DDD', K + 200 * MIN)])
    return matchups(lambda i, j: 6.0 + (i * 5 + j * 3) % 17), [thu, game('AAA', 'BBB', K, over=True), game('CCC', 'DDD', K + 200 * MIN, over=True)]


def model(W, ro, ms, sc, quick):
    d = tempfile.mkdtemp(prefix='tape-test-')
    try:
        for name, obj in (('week.json', W), ('rosters.json', ro), ('ms.json', ms), ('scores.json', sc)):
            json.dump(obj, open(os.path.join(d, name), 'w'))
        r = subprocess.run([sys.executable, os.path.join(HERE, 'watch', 'ref.py'), d] + (['--quick'] if quick else []), capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-600:]
        return json.load(open(os.path.join(d, 'quick.json' if quick else 'ref.json')))
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ---- 1. the quick run the tape uses gives the very counts of the full run the page is checked against ----
W, RO = league()
QUICK = []
for k in range(3):
    ms, sc = moment(k)
    full, quick = model(W, RO, ms, sc, False), model(W, RO, ms, sc, True)
    assert quick['po'] == full['now']['po'] and quick['bib'] == full['now']['bib'] and quick['runs'] == full['runs'], 'moment %d: the quick run and the full run disagree' % k
    assert quick['sd'] == full['now']['sd'] and len(quick['sd']) == 6, 'moment %d: the quick run and the full run disagree on the seeds' % k
    assert all(sum(c.values()) == quick['runs'] for c in quick['sd']), 'moment %d: a seed is not filled in every play' % k
    assert all(sum(c[n] for c in quick['sd']) == quick['po'][n] for n in quick['po']), 'moment %d: an owner\'s finishes in the six seeds do not add up to his playoff seats' % k
    assert quick['settled'] == full['settled'] and quick['started'] == full['started']
    QUICK.append(quick)
assert QUICK[1]['started'] and not QUICK[0]['settled'] and not QUICK[1]['settled'] and QUICK[2]['settled'], 'the made-up moments are not the ones this test means'
assert any(0 < v < QUICK[1]['runs'] for v in QUICK[1]['bib'].values()) and any(0 < v < QUICK[1]['runs'] for v in QUICK[1]['po'].values()), 'the made-up league has no open race'
assert QUICK[0]['po'] != QUICK[1]['po'], 'the made-up third quarter moved nothing'
print('the quick model run gives the same counts as the full one, at three moments of a made-up week')


# ---- 2. the recorder, with a stand-in for the model ----
class Fake:
    """Stands in for the model. It answers on its wait-th poll: counts worked out from the points it was handed, or
    whatever the test put in Fake.fail."""
    made, wait, fail, top = [], 1, [], 0         # top: how often Bea takes the 1 seed from Ann, which a test can move by itself

    def __init__(self, files):
        self.files, self.polls, self.stopped = files, 0, False
        Fake.made.append(self)

    def poll(self):
        self.polls += 1
        if self.polls < Fake.wait:
            return None
        if Fake.fail:
            return Fake.fail.pop(0)
        tot = int(round(sum(sum(t['players_points'].values()) for t in self.files['ms.json'])))
        return {'runs': 1000, 'po': {'Ann': 1000, 'Fay': tot % 1000, 'Lou': 0}, 'bib': {'Lou': 1000 - tot % 500, 'Kit': tot % 500, 'Ann': 0},
                'sd': [{'Ann': 1000 - Fake.top, 'Bea': Fake.top, 'Lou': 0}, {'Bea': 1000 - Fake.top, 'Ann': Fake.top}]}

    def stop(self):
        self.stopped = True


CALLS = []


def get(path, tries=3):
    CALLS.append(path)
    if path.endswith('/rosters'):
        return RO_NOW[0]
    return matchups(lambda i, j: 0.0)


def fresh(week=14):
    d = tempfile.mkdtemp(prefix='tape-test-')
    Fake.made, Fake.wait, Fake.fail = [], 1, []
    del CALLS[:]
    return os.path.join(d, 'tape.json'), d


def ev(t, owner='Kit'):
    return {'t': t, 'kind': 'td', 'owner': owner, 'id': 'p1', 'text': 'made up'}


RO_NOW = [RO]
PTS = [0.0]
want = lambda pts: {'bib': {'Lou': 1000 - int(35 + pts) % 500, 'Kit': int(35 + pts) % 500},
                    's1': {'Ann': 1000}, 's2': {'Bea': 1000}}   # what Fake answers for these feeds: the counts that are not 0, a seed under its own name
feeds = lambda: (matchups(lambda i, j: PTS[0] if (i, j) == (10, 0) else 1.0), [game('AAA', 'BBB', K, 1, '9:00')])
path, tmp = fresh()
T = Tape(path, 14, get, start=Fake)
ms, sc = feeds()
assert T.note(K, W, ms, sc, [], True) is False and len(Fake.made) == 1, 'the first pass with a game on asks for a reading'
assert set(Fake.made[0].files) == {'week.json', 'rosters.json', 'ms.json', 'scores.json'}, 'in Week 14 the model is handed four files: %r' % sorted(Fake.made[0].files)
assert Fake.made[0].files['rosters.json'][0] == {'roster_id': 1, 'settings': RO[0]['settings']}, 'only the records are kept from the rosters'
assert all(set(t) == {'roster_id', 'matchup_id', 'starters', 'players_points'} and 'bench' not in t['players_points'] for t in Fake.made[0].files['ms.json']), 'only the starters and their points are kept'
assert not os.path.exists(path), 'nothing is written before a reading is back'
assert T.note(K + 20000, W, ms, sc, [], True) is True, 'the reading lands on the next pass'
saved = json.load(open(path))
assert saved['v'] == 3 and saved['week'] == 14 and saved['n'] == 1000 and len(saved['r']) == 1
assert saved['r'][0] == dict(want(0), t=K), 'a reading is its time and the counts that are not 0: %r' % saved['r'][0]
assert T.note(K + 40000, W, ms, sc, [], True) is False and len(Fake.made) == 1, 'inside five minutes, with nothing in the Rundown, no reading'
# a Rundown item: the pass before it and this pass are both read
PTS[0] = 6.0
ms2, sc2 = feeds()
assert T.note(K + 60000, W, ms2, sc2, [ev(K + 60001)], True) is False and len(Fake.made) == 2
assert sum(Fake.made[1].files['ms.json'][10]['players_points'].values()) == 2.0, 'the first of the two readings is of the pass before the item'
assert T.note(K + 80000, W, ms2, sc2, [], True) is False, 'the pass before the item read the same as the last reading, so it is not kept'
assert len(Fake.made) == 3 and sum(Fake.made[2].files['ms.json'][10]['players_points'].values()) == 8.0
PTS[0] = 9.0                                        # a few more yards, and nothing in the Rundown
ms2b, sc2b = feeds()
assert T.note(K + 100000, W, ms2b, sc2b, [], True) is True
r = json.load(open(path))['r']
assert len(r) == 2 and r[1] == dict(want(6), t=K + 60000, ev=[K + 60001]), 'the item is pinned to its reading: %r' % r[1]
assert r[0] == dict(want(0), t=K, u=K + 40000), 'the reading that was not kept leaves its moment on the one before, so the page knows that one was still good twenty seconds before the item: %r' % r[0]
# two items a pass apart: the second one's "before" is the first one's reading, which is already asked for
PTS[0] = 12.0
ms3, sc3 = feeds()
T.note(K + 120000, W, ms3, sc3, [ev(K + 120001), ev(K + 120002, 'Lou')], True)
PTS[0] = 18.0
ms4, sc4 = feeds()
T.note(K + 140000, W, ms4, sc4, [ev(K + 140001)], True)
for i in range(3):
    T.note(K + 160000 + 20000 * i, W, ms4, sc4, [], True)
r = json.load(open(path))['r']
assert [x.get('ev') for x in r] == [None, [K + 60001], None, [K + 120001, K + 120002], [K + 140001]], 'readings and their items: %r' % [x.get('ev') for x in r]
assert [x['t'] for x in r] == [K, K + 60000, K + 100000, K + 120000, K + 140000] and [x['t'] for x in r] == sorted(x['t'] for x in r), 'the readings are in the order of their moments: %r' % [x['t'] - K for x in r]
assert r[2] == dict(want(9), t=K + 100000), 'the pass before an item is kept when the prices had moved since the last reading: %r' % r[2]
made = len(Fake.made)
# five minutes on with a game still on: one more reading, kept only because something moved
PTS[0] = 19.0
ms5, sc5 = feeds()
T.note(K + 140000 + 5 * MIN - 1, W, ms5, sc5, [], True)
assert len(Fake.made) == made, 'not before the five minutes are up'
T.note(K + 140000 + 5 * MIN, W, ms5, sc5, [], True)
assert len(Fake.made) == made + 1
T.note(K + 140000 + 5 * MIN + 20000, W, ms5, sc5, [], True)
assert len(json.load(open(path))['r']) == 6
assert [p for p in CALLS if p.endswith('/rosters')] == ['/v1/league/L1/rosters'], 'the records are read once in the first ten minutes: %r' % CALLS
T.note(K + 140000 + 10 * MIN, W, ms5, sc5, [], True)
assert len([p for p in CALLS if p.endswith('/rosters')]) == 2, 'and again for the first reading after ten'
assert T.note(K + 140000 + 10 * MIN + 20000, W, ms5, sc5, [], True) is False and len(json.load(open(path))['r']) == 6, 'a reading that moved nothing is not kept'
made = len(Fake.made)
T.note(K + 140000 + 10 * MIN + 40000, W, ms5, sc5, [], True)
assert len(Fake.made) == made, 'and it is not asked for again on the next pass'
T.note(K + 30 * MIN, W, ms5, sc5, [], False)
assert len(Fake.made) == made, 'with no game on and nothing in the Rundown there is nothing to read'
T.note(K + 31 * MIN, W, ms5, sc5, [ev(K + 31 * MIN + 1)], False)
assert len(Fake.made) == made + 1, 'a Rundown item is read for whether a game is on or not'
assert len([p for p in CALLS if p.endswith('/rosters')]) == 3 and not [p for p in CALLS if 'matchups' in p], 'Week 14 needs no other week: %r' % CALLS
T.note(K + 31 * MIN + 20000, W, ms5, sc5, [], False)
T.note(K + 31 * MIN + 40000, W, ms5, sc5, [], False)
r = json.load(open(path))['r']
assert set().union(*[set(x) for x in r]) == {'t', 'bib', 's1', 's2', 'ev', 'u'}, 'a reading holds its time, its counts, its items and how long it held, nothing else'
assert r[-1]['ev'] == [K + 31 * MIN + 1] and r[-2].get('u') == K + 30 * MIN and r[-2]['u'] > r[-2]['t'], 'the last reading before a late item is marked as holding up to the pass before it: %r' % r[-2]
assert all(x['u'] > x['t'] for x in r if 'u' in x) and all(isinstance(x['u'], int) for x in r if 'u' in x)
shutil.rmtree(tmp, ignore_errors=True)
print('readings are taken on a Rundown item (with the pass before it) and every five minutes, kept only when they say something')

# a tape picked up by the next run of the watch goes on where the last one stopped; another week starts a new one
path, tmp = fresh()
json.dump({'v': 3, 'week': 14, 'n': 1000, 'r': [{'t': K - 5000, 'bib': {'Lou': 989, 'Kit': 11}, 's1': {'Ann': 1000}, 's2': {'Bea': 1000}}]}, open(path, 'w'))
T = Tape(path, 14, get, start=Fake)
PTS[0] = 0.0
ms, sc = feeds()
T.note(K, W, ms, sc, [], True)
assert not Fake.made, 'a run that takes over does not read again inside the five minutes'
T.note(K + 5 * MIN, W, ms, sc, [ev(K + 5 * MIN + 1)], True)
T.note(K + 5 * MIN + 20000, W, ms, sc, [], True)
T.note(K + 5 * MIN + 40000, W, ms, sc, [], True)
assert [x['t'] for x in json.load(open(path))['r']] == [K - 5000, K, K + 5 * MIN], 'the saved readings are kept and added to'
T15 = Tape(path, 13, get, start=Fake)
assert T15.r == [] and T15.done_t == 0, 'a tape from another week is not carried on'
W13 = dict(W, week=13)
assert T15.note(K, W, ms, sc, [], True) is False and len(Fake.made) == 2, 'and week data for another week than the tape\'s is left alone'
shutil.rmtree(tmp, ignore_errors=True)
# a tape in the older shape, from before the seeds were read, is not carried on either
path, tmp = fresh()
json.dump({'v': 1, 'week': 14, 'n': 1000, 'r': [{'t': K - 5000, 'bib': {'Lou': 989, 'Kit': 11}, 'po': {'Ann': 1000, 'Fay': 11}}]}, open(path, 'w'))
Told = Tape(path, 14, get, start=Fake)
assert Told.r == [] and Told.done_t == 0, 'a tape without the seeds is not carried on'
json.dump({'v': 2, 'week': 14, 'n': 1000, 'r': [{'t': K - 5000, 'bib': {'Lou': 989, 'Kit': 11}, 'po': {'Ann': 1000, 'Fay': 11}, 's1': {'Ann': 1000}, 's2': {'Bea': 1000}}]}, open(path, 'w'))
Told = Tape(path, 14, get, start=Fake)
assert Told.r == [] and Told.done_t == 0, 'a tape from before the last playoff seat became the 6 seed is not carried on'
shutil.rmtree(tmp, ignore_errors=True)
# a reading in which nothing moved but a seed is kept: the 1 seed is a race like the others
path, tmp = fresh()
T = Tape(path, 14, get, start=Fake)
PTS[0] = 0.0
ms, sc = feeds()
T.note(K, W, ms, sc, [], True)
T.note(K + 20000, W, ms, sc, [], True)
Fake.top = 250
T.note(K + 5 * MIN + 20000, W, ms, sc, [], True)
T.note(K + 5 * MIN + 40000, W, ms, sc, [], True)
r = json.load(open(path))['r']
assert len(r) == 2 and r[1]['s1'] == {'Ann': 750, 'Bea': 250} and r[1]['s2'] == {'Bea': 750, 'Ann': 250} and r[1]['bib'] == r[0]['bib'], 'a move in a seed alone is a reading worth keeping: %r' % r
Fake.top = 0
shutil.rmtree(tmp, ignore_errors=True)

# a week with others still to come: the model is handed their pairings, each read once
path, tmp = fresh()
W12, RO12 = league(12, 11)
RO_NOW[0] = RO12
T = Tape(path, 12, get, start=Fake)
T.note(K, W12, ms, sc, [], True)
assert sorted(Fake.made[0].files) == ['ms.json', 'ms13.json', 'ms14.json', 'rosters.json', 'scores.json', 'week.json'], sorted(Fake.made[0].files)
T.note(K + 20000, W12, ms, sc, [ev(K + 20001)], True)
T.note(K + 40000, W12, ms, sc, [], True)
assert sorted(p for p in CALLS if 'matchups' in p) == ['/v1/league/L1/matchups/13', '/v1/league/L1/matchups/14'], 'the weeks to come are read once: %r' % CALLS
RO_NOW[0] = RO
shutil.rmtree(tmp, ignore_errors=True)
print('a tape is carried from one run of the watch to the next, starts over with a new week, and hands the model the weeks to come')

# ---- 3. nothing here can hold the watch up ----
path, tmp = fresh()
T = Tape(path, 14, get, start=Fake)
Fake.wait = 10 ** 9                                 # a model that never answers
PTS[0] = 0.0
fired = []
for i in range(40):
    PTS[0] += 1
    ms, sc = feeds()
    e = [ev(K + 20000 * i + 1)]
    fired += [x['t'] for x in e]
    T.note(K + 20000 * i, W, ms, sc, e, True)
assert len(Fake.made) == 1 and len(T.q) == tape.QUEUE, 'one model at a time, and a short line behind it: %d made, %d waiting' % (len(Fake.made), len(T.q))
waiting = sorted(t for j in T.q for t in j['ev']) + T.job['ev']
assert sorted(waiting) == fired, 'no Rundown item is lost when the line is cut short'
assert T.close(wait=0) is False and Fake.made[0].stopped and T.job is None and T.q == [], 'leaving stops the model and drops the line'
shutil.rmtree(tmp, ignore_errors=True)

path, tmp = fresh()
T = Tape(path, 14, get, start=Fake)
Fake.fail = [RuntimeError('boom'), RuntimeError('boom'), {'runs': 'x'}]
PTS[0] = 0.0
ms, sc = feeds()
t = K
for i in range(8):                                  # three readings fail one after the other
    T.note(t, W, ms, sc, [ev(t + 1)], True)
    t += 20000
assert T.rest_until and not os.path.exists(path), 'three failures in a row and the tape rests'
made = len(Fake.made)
for i in range(5):
    assert T.note(t, W, ms, sc, [ev(t + 1)], True) is False
    t += 20000
assert len(Fake.made) == made, 'while it rests the model is not run'
t = T.rest_until
T.note(t, W, ms, sc, [ev(t + 1)], True)
T.note(t + 20000, W, ms, sc, [], True)
assert os.path.exists(path) and len(json.load(open(path))['r']) == 1, 'after the rest it reads again'


def broken(files):
    raise OSError('no room')


T = Tape(os.path.join(tmp, 'other.json'), 14, get, start=broken)
for i in range(4):
    assert T.note(K + 20000 * i, W, ms, sc, [ev(K + 20000 * i + 1)], True) is False, 'a model that cannot even start is one more dropped reading'
assert T.rest_until


def down(path, tries=3):
    raise OSError('Sleeper is down')


T = Tape(os.path.join(tmp, 'third.json'), 14, down, start=Fake)
assert T.note(K, W, ms, sc, [], True) is False and T.bad == 1, 'and so is a records feed that does not answer'
shutil.rmtree(tmp, ignore_errors=True)
print('a model that hangs, fails or cannot start costs a reading and nothing else; three in a row and the tape rests')

# ---- 4. the real thing end to end: the real model off to the side, on the made-up league ----
before = set(x for x in os.listdir(tempfile.gettempdir()) if x.startswith('bsmb-tape-'))
path, tmp = fresh()
T = Tape(path, 14, get)
ms0, sc0 = moment(0)
ms1, sc1 = moment(1)
assert T.note(K - 20000, W, ms0, sc0, [], False) is False and T.job is None, 'before kickoff, with nothing in the Rundown, nothing is read'
T.note(K + 90 * MIN, W, ms1, sc1, [ev(K + 90 * MIN + 1)], True)
assert T.job is not None and len(T.q) == 1, 'the pass before the item is being read, and the item\'s own pass waits its turn'
assert T.close(wait=60) is True, 'the model run came back'
r = json.load(open(path))
counts = lambda q: dict({k: {n: c for n, c in q[k].items() if c} for k in ('bib',)}, **{'s%d' % (i + 1): {n: c for n, c in d.items() if c} for i, d in enumerate(q['sd'])})
want0 = counts(QUICK[0])
assert r['n'] == QUICK[0]['runs'] and r['r'] == [dict(want0, t=K - 20000)], 'the reading is the model\'s own counts for the feeds as they stood'
T = Tape(path, 14, get)
T.note(K + 90 * MIN, W, ms1, sc1, [ev(K + 90 * MIN + 1)], True)
assert T.close(wait=60) is True
r = json.load(open(path))['r']
want1 = counts(QUICK[1])
assert set(want1) == {'bib', 's1', 's2', 's3', 's4', 's5', 's6'}, 'the real model reads the suit and six seeds: %r' % sorted(want1)
assert r[1] == dict(want1, t=K + 90 * MIN, ev=[K + 90 * MIN + 1]) and r[0]['t'] == K - 20000
after = set(x for x in os.listdir(tempfile.gettempdir()) if x.startswith('bsmb-tape-'))
assert after == before, 'the folders the model ran in are cleaned up: %r' % sorted(after - before)
tape.SLOW_S = 0
T = Tape(os.path.join(tmp, 'slow.json'), 14, get)
T.note(K + 90 * MIN, W, ms1, sc1, [], True)
run = T.job['run']
T.note(K + 91 * MIN, W, ms1, sc1, [], True)
assert T.bad == 1 and run.p.poll() is not None and not os.path.exists(run.d), 'a run past its time is stopped and counted as dropped'
T.close(wait=0)
tape.SLOW_S = 90
shutil.rmtree(tmp, ignore_errors=True)
assert set(x for x in os.listdir(tempfile.gettempdir()) if x.startswith('bsmb-tape-')) == before
print('end to end, the real model\'s counts land in tape.json and its working folders are cleaned up')

# ---- 5. the watch itself: every touch of the tape sits inside a try that catches whatever goes wrong ----
src = open(os.path.join(HERE, 'live.py')).read()
tree = ast.parse(src)
parent = {}
for node in ast.walk(tree):
    for child in ast.iter_child_nodes(node):
        parent[child] = node


def guarded(node):
    """True if node sits in the body of a try whose handlers catch Exception (or everything)."""
    while node in parent:
        up = parent[node]
        if isinstance(up, ast.Try) and node in up.body and any(h.type is None or (isinstance(h.type, ast.Name) and h.type.id in ('Exception', 'BaseException')) for h in up.handlers):
            return True
        node = up
    return False


touches = [n for n in ast.walk(tree) if (isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in ('tape', 'T') and isinstance(n.ctx, ast.Load))
           or (isinstance(n, ast.Import) and any(a.name == 'tape' for a in n.names))]
assert len(touches) >= 4, 'live.py no longer imports, opens, feeds and closes the tape: %d touches' % len(touches)
loose = [n.lineno for n in touches if not guarded(n)]
assert not loose, 'live.py touches the tape outside a try on line %s: a fault there would cost the Rundown a pass' % loose
assert "T.note(now, W, ms, sc, new, live)" in src and 'T.close()' in src and "tape.Tape(HERE + 'tape.json'" in src
print('live.py imports, opens, feeds and closes the tape inside a try every time')
print('ALL TAPE CHECKS PASSED')
