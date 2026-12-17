"""Replays a made-up game day through the engine and checks the Rundown it writes.  python3 scoreboard/test_engine.py"""
import copy, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine
from engine import Engine

engine.LATE_GAP = 10 ** 12     # the made-up day skips ahead in big steps; a real run ticks every 20 seconds

MIN = 60000
K = 1_000_000_000_000           # kickoff of the early game
W = {'owners': {'1': 'Ann', '2': 'Bob', '3': 'Cy', '4': 'Dee'},
     'players': {'q1': {'n': 'Quinn One', 't': 'AAA', 'pr': 18}, 'r1': {'n': 'Rex Lead', 't': 'AAA', 'pr': 12},
                 'r2': {'n': 'Ray Backup', 't': 'AAA', 'pr': 4}, 'w1': {'n': 'Wes Wide', 't': 'AAA', 'pr': 10},
                 'w2': {'n': 'Zed Zero', 't': 'BBB', 'pr': 8}, 'k1': {'n': 'Kit Kicker', 't': 'BBB', 'pr': 8},
                 'BBB': {'n': 'BBB DEF', 't': 'BBB', 'pr': 6}, 'x1': {'n': 'Late Guy', 't': 'CCC', 'pr': 15},
                 'x2': {'n': 'Other Late', 't': 'DDD', 'pr': 15}, 'x3': {'n': 'Sub Guy', 't': 'CCC', 'pr': 7}, 'bye1': {'n': 'Bye Guy', 't': 'ZZZ', 'pr': 9}},
     'pos': {'q1': 'QB', 'r1': 'RB', 'r2': 'RB', 'w1': 'WR', 'w2': 'WR', 'k1': 'K', 'BBB': 'DEF', 'x1': 'WR', 'x2': 'WR', 'x3': 'WR', 'bye1': 'RB'},
     'games': [{'a': 'Ann', 'b': 'Bob', 'aw': 55, 'ap': 40, 'bp': 30}, {'a': 'Cy', 'b': 'Dee', 'aw': 50, 'ap': 20, 'bp': 20}]}


def game(home, away, kick, q=0, clock='15:00', hs=0, as_=0, over=False, half=False):
    started = q > 0 or over
    return {'status': 'complete' if over else 'in_game' if started else 'pre_game', 'start_time': kick,
            'metadata': {'home_team': home, 'away_team': away, 'home_score': hs, 'away_score': as_, 'quarter_num': q,
                         'time_remaining': clock, 'is_over': over, 'has_started': started, 'is_in_progress': started and not over,
                         'quarter': 'H' if half else str(q)}}


def roster(rid, starters, pts):
    return {'roster_id': rid, 'starters': starters, 'players': starters, 'players_points': dict(pts)}


def stat(pid, team, pos, **st):
    return {'player_id': pid, 'team': team, 'stats': st, 'player': {'position': pos, 'first_name': pid, 'last_name': ''}}


E = Engine(12, W)
log = []


def tick(minute, sc, ms, stats, injury=None):
    new = E.tick(K + minute * MIN, sc, ms, stats, injury)
    for e in new:
        log.append(e)
        print('  +%3d  %-10s %s' % (minute, e['kind'], e['text']))
    return new


late_kick = K + 200 * MIN
def sched(early, late=None):
    return [early, late or game('DDD', 'CCC', late_kick)]

ann = ['q1', 'r2', 'w1']; bob = ['r1', 'w2', 'BBB']; cy = ['x1', 'bye1']; dee = ['x2', '0']
def lineups(a, b, c=None, d=None, cy_=None):
    return [roster(1, ann, a), roster(2, bob, b), roster(3, cy_ or cy, c or {}), roster(4, dee, d or {})]

print('before kickoff')
tick(-20, sched(game('BBB', 'AAA', K)), lineups({}, {}), [])
assert not log
print('kickoff: a starter whose team is off this week is an Ice straight away')
n = tick(1, sched(game('BBB', 'AAA', K, 1, '14:00')), lineups({}, {}), [])
assert [e['kind'] for e in n] == ['confirmed'] and n[0]['g'] == 'BYE' and n[0]['owner'] == 'Cy'
print('first touchdown: a 45-yard catch, thrown by a starter on the same team')
st = [stat('q1', 'AAA', 'QB', pass_td=1, pass_td_40p=1), stat('w1', 'AAA', 'WR', rec_td=1, rec_td_40p=1, first_td=1), stat('r1', 'AAA', 'RB', rush_att=6), stat('r2', 'AAA', 'RB', rush_att=1)]
n = tick(6, sched(game('BBB', 'AAA', K, 1, '9:30', 0, 6)), lineups({'q1': 5.8, 'w1': 11.5}, {'r1': 2.1}), st)
td = [e for e in n if e['kind'] == 'td']
assert len(td) == 2 and all(e['n'] == 2 for e in td)
catch = [e for e in td if e['id'] == 'w1'][0]; throw = [e for e in td if e['id'] == 'q1'][0]
assert catch['text'] == 'Wes Wide catches a touchdown for Ann, 40+ yards, first touchdown of the game, first of the week. AAA 6, BBB 0, Q1 9:30.', catch['text']
assert throw['text'] == 'Quinn One throws a touchdown for Ann, 40+ yards. AAA 6, BBB 0, Q1 9:30.', throw['text']
assert catch['d'] == '40+ yard catch' and catch['sc'] == 'AAA 6, BBB 0' and catch['g'] == 'Q1 9:30'
print('late first quarter: starters still at zero go on the radar quietly; the backup back vultures one')
st2 = [stat('q1', 'AAA', 'QB', pass_td=1, pass_td_40p=1), stat('w1', 'AAA', 'WR', rec_td=1, rec_td_40p=1, first_td=1), stat('r1', 'AAA', 'RB', rush_att=9), stat('r2', 'AAA', 'RB', rush_att=2, rush_td=1)]
n = tick(20, sched(game('BBB', 'AAA', K, 1, '4:00', 0, 13)), lineups({'q1': 6.5, 'w1': 11.5, 'r2': 6.3}, {'r1': 4.4}), st2)
assert [e['kind'] for e in n] == ['td'] and n[0]['text'] == 'Ray Backup runs one in for Ann, vulture. AAA 13, BBB 0, Q1 4:00.', n[0]['text']
assert set(E.s['flags']) == {'Bob|w2', 'Bob|BBB'}
print('second quarter: the defense gets on the board, which clears it')
n = tick(40, sched(game('BBB', 'AAA', K, 2, '8:00', 0, 13)), lineups({'q1': 8, 'w1': 11.5, 'r2': 6.3}, {'r1': 5, 'BBB': 1.0}), st2)
assert [(e['kind'], e['id']) for e in n] == [('cleared', 'BBB')] and n[0]['text'] == 'BBB DEF climbs off zero for Bob.'
print('halftime, then the third quarter: still at zero is an Ice watch')
tick(60, sched(game('BBB', 'AAA', K, 2, '0:00', 0, 13, half=True)), lineups({'q1': 9, 'w1': 11.5, 'r2': 6.3}, {'r1': 6, 'BBB': 1.0}), st2)
n = tick(75, sched(game('BBB', 'AAA', K, 3, '15:00', 0, 13)), lineups({'q1': 9, 'w1': 11.5, 'r2': 6.3}, {'r1': 6, 'BBB': 1.0}), st2)
assert [e['kind'] for e in n] == ['watch'] and n[0]['text'] == 'Zed Zero still at zero for Bob, Q3 15:00.'
print('fourth quarter: warning, a lead change, and the quarterback piles on in garbage time')
st3 = [stat('q1', 'AAA', 'QB', pass_td=3, pass_td_40p=1), stat('w1', 'AAA', 'WR', rec_td=1, rec_td_40p=1, first_td=1), stat('r1', 'AAA', 'RB', rush_att=20, rush_td=2), stat('r2', 'AAA', 'RB', rush_att=3, rush_td=1)]
n = tick(100, sched(game('BBB', 'AAA', K, 3, '2:00', 0, 34)), lineups({'q1': 17, 'w1': 11.5, 'r2': 6.3}, {'r1': 38, 'BBB': 1.0}), st3)
kinds = [e['kind'] for e in n]
assert kinds.count('td') == 4 and 'lead' in kinds, kinds
lead = [e for e in n if e['kind'] == 'lead'][0]
assert lead['text'].startswith('Bob takes the lead over Ann, 39.00 to 34.80. Bob is ') and lead['vs'] == 'Ann'
assert any('hat trick' in e['text'] for e in n if e['id'] == 'q1')
n = tick(110, sched(game('BBB', 'AAA', K, 4, '14:50', 0, 34)), lineups({'q1': 17, 'w1': 11.5, 'r2': 6.3}, {'r1': 38, 'BBB': 1.0}), st3)
assert [e['kind'] for e in n] == ['warning'] and n[0]['text'] == 'Warning: Zed Zero is at zero for Bob with the game nearly done.' and n[0]['g'] == 'Q4 14:50'
st4 = copy.deepcopy(st3); st4[0]['stats']['pass_td'] = 4
n = tick(120, sched(game('BBB', 'AAA', K, 4, '9:00', 0, 41)), lineups({'q1': 21, 'w1': 11.5, 'r2': 6.3}, {'r1': 38, 'BBB': 1.0}), st4)
assert n[0]['text'] == 'Quinn One throws a touchdown for Ann, grand slam, garbage time. AAA 41, BBB 0, Q4 9:00.', n[0]['text']
assert E.status['warnings'] == 1 and E.status['in_play'] and E.status['confirmed'] == 1
print('the final: nothing is called until the stats have had a minute to settle')
fin = sched(game('BBB', 'AAA', K, 4, '0:00', 0, 41, over=True))
n = tick(150, fin, lineups({'q1': 21, 'w1': 11.5, 'r2': 6.3}, {'r1': 38, 'BBB': 1.0}), st4)
assert not n
n = tick(152, fin, lineups({'q1': 21, 'w1': 11.5, 'r2': 6.3}, {'r1': 38, 'BBB': 1.0}), st4)
assert [e['kind'] for e in n] == ['confirmed'] and n[0]['text'] == 'Bob is Iced. Zed Zero finished at 0.' and n[0]['g'] == 'FINAL'
print('a stat correction gives him a catch: the Ice comes off')
n = tick(160, fin, lineups({'q1': 21, 'w1': 11.5, 'r2': 6.3}, {'r1': 38, 'BBB': 1.0, 'w2': 1.5}), st4)
assert [e['kind'] for e in n] == ['overturned', 'averted'], [e['kind'] for e in n]
assert n[0]['text'] == 'Bob was Iced when Zed Zero finished at 0. A stat correction took it back.'
assert n[1]['text'] == 'Stat correction: Zed Zero now has 1.5. Bob is not Iced.' and n[1].get('fix')
assert [x['owner'] for x in E.s['iced']] == ['Cy']
print('Ann gets a late stat correction and passes Bob, who has nobody left')
n = tick(170, fin, lineups({'q1': 21, 'w1': 14.5, 'r2': 6.3}, {'r1': 38, 'BBB': 1.0, 'w2': 1.5}), st4)
assert [e['kind'] for e in n] == ['ender'] and n[0]['text'] == 'Ann passes Bob, 41.80 to 40.50. Bob is out of players.', n[0]['text']
print('Cy swaps the bye-week starter out before the late game: that Ice is withdrawn')
n = tick(180, fin, lineups({'q1': 21, 'w1': 14.5, 'r2': 6.3}, {'r1': 38, 'BBB': 1.0, 'w2': 1.5}, cy_=['x1', 'x3']), st4)
assert not E.s['iced'] and not any(e['kind'] == 'confirmed' and e['owner'] == 'Cy' for e in E.ev)
print('the last game kicks off: the empty slot is an Ice; a hurt starter at zero is flagged')
lg = game('DDD', 'CCC', late_kick, 1, '5:00')
n = tick(215, sched(fin[0], lg), lineups({'q1': 21, 'w1': 14.5, 'r2': 6.3}, {'r1': 38, 'BBB': 1.0, 'w2': 1.5}, cy_=['x1', 'x3'], c={'x3': 3.0}), st4,
         injury=lambda pid: {'injury_status': 'Doubtful'} if pid == 'x1' else {})
kinds = sorted(e['kind'] for e in n)
assert {'confirmed', 'injury'} <= set(kinds), kinds
assert [e for e in n if e['kind'] == 'confirmed'][0]['text'] == 'Dee is Iced. an empty slot finished at 0.0.'
assert [e for e in n if e['kind'] == 'injury'][0]['text'] == 'Late Guy is hurt. Cy is on the hook for an Ice.'
print('a second engine picks up from the saved state and does not repeat anything')
E2 = Engine(12, W, copy.deepcopy(E.s), copy.deepcopy(E.feed()))
again = E2.tick(K + 216 * MIN, sched(fin[0], lg), lineups({'q1': 21, 'w1': 14.5, 'r2': 6.3}, {'r1': 38, 'BBB': 1.0, 'w2': 1.5}, cy_=['x1', 'x3'], c={'x3': 3.0}), st4)
assert not again, again
f = E.feed()
assert f['tds'] == sum(1 for e in f['ev'] if e['kind'] == 'td') == 8 and f['ev'][0]['t'] >= f['ev'][-1]['t']
print('\nall checks passed:', len(log), 'entries written,', f['tds'], 'touchdowns,', len(f['iced']), 'Iced')

# ---- a player picked up after the week's data was built ----
print('a starter the engine has never heard of is not treated as a bye-week player')
E3 = Engine(12, W)
quiet = sched(game('BBB', 'AAA', K, 1, '14:00'))
n = E3.tick(K + MIN, quiet, [roster(1, ['q1', 'new9'], {}), roster(2, bob, {}), roster(3, ['x1'], {}), roster(4, ['x2'], {})], [])
assert not n and not E3.s['iced'], n
print('an Ice called on a player whose game has not finished is withdrawn on the next pass')
E3.s['iced'].append({'owner': 'Cy', 'id': 'x1', 'p': 'x1', 'pts': 0})
E3.ev.insert(0, {'t': K, 'kind': 'confirmed', 'owner': 'Cy', 'id': 'x1', 'text': 'Cy is Iced. x1 finished at 0.', 'p': 'x1', 'pts': 0, 'g': 'BYE'})
E3.tick(K + 2 * MIN, quiet, [roster(1, ['q1', 'new9'], {}), roster(2, bob, {}), roster(3, ['x1'], {}), roster(4, ['x2'], {})], [])
assert not E3.s['iced'] and not any(e['kind'] == 'confirmed' for e in E3.ev)

# ---- a starter who is out ----
print('a starter listed out before kickoff is Iced once his game is under way, not at the final')
E5 = Engine(12, W)
def both(q, clock, over=False):
    return sched(game('BBB', 'AAA', K, q, clock, over=over), game('DDD', 'CCC', K, q, clock, over=over))
def four(cy=None):
    return [roster(1, ann, ahead5), roster(2, bob, {'r1': 9.0, 'BBB': 4.0, 'w2': 2.0}), roster(3, ['x1'], cy or {}), roster(4, ['x2'], {'x2': 5.0})]
ahead5 = {'q1': 30.0, 'r2': 10.0, 'w1': 20.0}
listed = lambda pid: {'injury_status': 'Out', 'news_updated': K - 90 * MIN} if pid == 'x1' else {}
E5.tick(K - 20 * MIN, sched(game('BBB', 'AAA', K), game('DDD', 'CCC', K)), four(), [])
n = E5.tick(K + 9 * MIN, both(1, '7:00'), four(), [], listed)
got = [e for e in n if e['kind'] == 'confirmed']
assert len(got) == 1 and got[0]['text'] == 'Cy is Iced. Late Guy was listed out and started anyway.' and got[0]['g'] == 'OUT', n
assert not any(e['kind'] == 'injury' for e in n), n
assert [(x['owner'], x['id'], x.get('out')) for x in E5.s['iced']] == [('Cy', 'x1', 1)] and E5.status['confirmed'] == 1
print('it stands while his game is still being played, and nothing more is said about him')
n = E5.tick(K + 40 * MIN, both(2, '9:00'), four(), [], listed)
assert [x['id'] for x in E5.s['iced']] == ['x1'] and not any(e['owner'] == 'Cy' and e['kind'] in ('confirmed', 'watch', 'warning', 'injury') for e in n), n
print('if he turns up with points after all, the Ice is taken back')
n = E5.tick(K + 60 * MIN, both(3, '12:00'), four({'x1': 2.0}), [], listed)
assert not E5.s['iced'] and sorted(e['kind'] for e in n if e['owner'] == 'Cy' and e['kind'] in ('overturned', 'averted')) == ['averted', 'overturned'], n
assert E5.status['confirmed'] == 0
print('a starter ruled out during the game at zero is Iced the same way, and the final does not call it twice')
E6 = Engine(12, W)
E6.tick(K - 20 * MIN, sched(game('BBB', 'AAA', K), game('DDD', 'CCC', K)), four(), [])
n = E6.tick(K + 100 * MIN, both(3, '5:00'), four(), [], lambda pid: {'injury_status': 'Out', 'news_updated': K + 50 * MIN} if pid == 'x1' else {})
assert [e['text'] for e in n if e['kind'] == 'confirmed'] == ['Cy is Iced. Late Guy is ruled out at 0.'], n
E6.tick(K + 190 * MIN, both(4, '0:00', over=True), four(), [])
n = E6.tick(K + 240 * MIN, both(4, '0:00', over=True), four(), [])
assert [x['id'] for x in E6.s['iced']] == ['x1'] and sum(1 for e in E6.ev if e['kind'] == 'confirmed' and e['owner'] == 'Cy') == 1, E6.s['iced']

# ---- starters below zero ----
print('a kicker misses early in the first quarter: a card at once, with the cause, the number and the clock')
bobk = ['r1', 'k1', 'BBB']
ahead = {'q1': 30.0, 'r2': 10.0, 'w1': 20.0}        # Ann stays far in front, so no lead change gets into these checks
def below(b, a=None):
    return [roster(1, ann, a or ahead), roster(2, bobk, b), roster(3, ['x1'], {}), roster(4, ['x2'], {})]
def day(q, clock, over=False, half=False):
    return sched(game('BBB', 'AAA', K, q, clock, over=over, half=half))
def kick_stats(**st):
    return [stat('k1', 'BBB', 'K', **st)]
up = {'r1': 1.2, 'BBB': 10.0}
E4 = Engine(12, W)
E4.tick(K - 20 * MIN, sched(game('BBB', 'AAA', K)), below({}), [])
n = E4.tick(K + 4 * MIN, day(1, '11:20'), below(dict(up, k1=-1.0)), kick_stats(fgmiss=1))
assert [e['kind'] for e in n] == ['negative'], n
assert n[0]['text'] == 'Kit Kicker misses a field goal and drops to -1.0 for Bob, Q1 11:20.', n[0]['text']
assert (n[0]['owner'], n[0]['id'], n[0]['p'], n[0]['pts'], n[0]['g'], n[0]['why']) == ('Bob', 'k1', 'Kit Kicker', -1.0, 'Q1 11:20', 'Missed field goal'), n[0]
print('he is on the radar from that moment, and the same number on the next pass is not news')
assert E4.s['flags']['Bob|k1']['lvl'] == 'outlook'
assert not E4.tick(K + 5 * MIN, day(1, '10:20'), below(dict(up, k1=-1.0)), kick_stats(fgmiss=1))
print('a second miss takes him lower: another card')
n = E4.tick(K + 9 * MIN, day(1, '6:00'), below(dict(up, k1=-2.0)), kick_stats(fgmiss=2))
assert [e['text'] for e in n] == ['Kit Kicker misses a field goal and drops to -2.0 for Bob, Q1 6:00.'], n
print('an extra point brings him up a point, which is not news; missing the next one is, and the card says which kick')
assert not E4.tick(K + 30 * MIN, day(2, '10:00'), below(dict(up, k1=-1.0)), kick_stats(fgmiss=2, xpm=1))
n = E4.tick(K + 35 * MIN, day(2, '5:00'), below(dict(up, k1=-2.0)), kick_stats(fgmiss=2, xpm=1, xpmiss=1))
assert [(e['kind'], e['text'], e['why']) for e in n] == [('negative', 'Kit Kicker misses an extra point and drops to -2.0 for Bob, Q2 5:00.', 'Missed extra point')], n
print('the third and fourth quarter lines carry his real number, not zero')
late2 = kick_stats(fgmiss=2, xpm=1, xpmiss=1)
n = E4.tick(K + 75 * MIN, day(3, '15:00'), below(dict(up, k1=-2.0)), late2)
assert [(e['kind'], e['text']) for e in n] == [('watch', 'Kit Kicker still at -2.0 for Bob, Q3 15:00.')], n
n = E4.tick(K + 110 * MIN, day(4, '14:50'), below(dict(up, k1=-2.0)), late2)
assert [(e['kind'], e['text']) for e in n] == [('warning', 'Warning: Kit Kicker is at -2.0 for Bob with the game nearly done.')], n
print('a second engine picking up the saved state does not say any of it again')
E5 = Engine(12, W, copy.deepcopy(E4.s), copy.deepcopy(E4.feed()))
assert not E5.tick(K + 111 * MIN, day(4, '13:50'), below(dict(up, k1=-2.0)), late2)
print('a field goal gets him off zero; two more misses put him back under, and that is news again')
n = E4.tick(K + 115 * MIN, day(4, '9:00'), below(dict(up, k1=1.0)), kick_stats(fgmiss=2, xpm=1, xpmiss=1, fgm=1))
assert [e['kind'] for e in n] == ['cleared', 'averted'], n
n = E4.tick(K + 125 * MIN, day(4, '3:00'), below(dict(up, k1=-1.0)), kick_stats(fgmiss=4, xpm=1, xpmiss=1, fgm=1))
assert [(e['kind'], e['text']) for e in n] == [('negative', 'Kit Kicker misses a field goal and drops to -1.0 for Bob, Q4 3:00.'),
                                               ('warning', 'Warning: Kit Kicker is at -1.0 for Bob with the game nearly done.')], n
print('after the final a lower number is the Ice call\'s business, not a card of its own')
over4 = kick_stats(fgmiss=5, xpm=1, xpmiss=1, fgm=1)
assert not E4.tick(K + 150 * MIN, day(4, '0:00', over=True), below(dict(up, k1=-2.0)), over4)
n = E4.tick(K + 152 * MIN, day(4, '0:00', over=True), below(dict(up, k1=-2.0)), over4)
assert [(e['kind'], e['text']) for e in n] == [('confirmed', 'Bob is Iced. Kit Kicker finished at -2.0.')], n

print('an interception, a lost fumble, and a back who just lost yards: each says what it knows')
E6 = Engine(12, W)
E6.tick(K - 20 * MIN, sched(game('BBB', 'AAA', K)), below({}), [])
slips = [stat('q1', 'AAA', 'QB', pass_int=1), stat('r1', 'AAA', 'RB', fum_lost=1), stat('r2', 'AAA', 'RB', rush_att=2, rush_yd=-3)]
def six(q1, r2, r1, d=10.0):
    return below({'r1': r1, 'k1': 3.0, 'BBB': d}, {'q1': q1, 'r2': r2, 'w1': 40.0})
n = E6.tick(K + 2 * MIN, day(1, '13:00'), six(-0.8, -0.3, -1.6), slips)
assert [(e['text'], e['why']) for e in n] == [('Quinn One throws an interception and drops to -0.8 for Ann, Q1 13:00.', 'Interception'),
                                              ('Ray Backup drops to -0.3 for Ann, Q1 13:00.', ''),
                                              ('Rex Lead loses a fumble and drops to -1.6 for Bob, Q1 13:00.', 'Fumble lost')], n
print('a dip that early still gets its off-zero line when he climbs out')
n = E6.tick(K + 4 * MIN, day(1, '11:00'), six(-0.8, 0.9, -1.6), slips)
assert [(e['kind'], e['text']) for e in n] == [('cleared', 'Ray Backup climbs off zero for Ann.')], n
print('a mistake from earlier in the game is not blamed for a later dip')
n = E6.tick(K + 30 * MIN, day(2, '10:00'), six(1.5, 0.9, 2.0), slips)
assert sorted(e['kind'] for e in n) == ['cleared', 'cleared'], n
n = E6.tick(K + 40 * MIN, day(2, '2:00'), six(1.5, 0.9, -0.4), slips)
assert [(e['text'], e['why']) for e in n] == [('Rex Lead drops to -0.4 for Bob, Q2 2:00.', '')], n
n = E6.tick(K + 60 * MIN, day(2, '0:00', half=True), six(1.5, 0.9, 2.0), slips)
assert [e['kind'] for e in n] == ['cleared'], n
print('a defense that drops under zero in the third quarter gets the card, not a "still at" line on top of it')
dstats = slips + [stat('BBB', 'BBB', 'DEF', pts_allow=35, sack=1)]
n = E6.tick(K + 90 * MIN, day(3, '4:00'), six(1.5, 0.9, 2.0, -3.0), dstats)
assert [(e['kind'], e['text'], e['why']) for e in n] == [('negative', 'BBB DEF has allowed 35 points and drops to -3.0 for Bob, Q3 4:00.', 'Points allowed')], n
assert 'watch' in E6.s['flags']['Bob|BBB']['said']
print('the fourth quarter warning still follows')
n = E6.tick(K + 110 * MIN, day(4, '14:00'), six(1.5, 0.9, 2.0, -3.0), dstats)
assert [(e['kind'], e['text']) for e in n] == [('warning', 'Warning: BBB DEF is at -3.0 for Bob with the game nearly done.')], n

print('after a long gap the card is written without a game clock, like everything else that was missed')
keep_gap = engine.LATE_GAP
engine.LATE_GAP = 10 * MIN
E7 = Engine(12, W)
E7.tick(K - 20 * MIN, sched(game('BBB', 'AAA', K)), below({}), [])
E7.tick(K + 1 * MIN, day(1, '14:00'), below(dict(up, k1=0)), [])
n = E7.tick(K + 40 * MIN, day(2, '6:00'), below(dict(up, k1=-1.0)), kick_stats(fgmiss=1))
engine.LATE_GAP = keep_gap
assert [(e['kind'], e['text'], e['g']) for e in n] == [('negative', 'Kit Kicker misses a field goal and drops to -1.0 for Bob.', '')], n
print('below-zero checks passed')

# ---- the live runner's decision to stay up or stop ----
import live
H, M = 3600000, 60000
g = lambda st, kick: {'st': st, 'kick': kick}
now = K
assert live.plan(now, [g(1, now - H)], [], 0)[:2] == (True, 20)                             # a game is on
assert live.plan(now, [g(2, now - 4 * H)], [], now - 5 * M)[:2] == (True, 20)               # one just ended: stay for the Ice calls
# Thanksgiving, 3:45 PM: one game over, the next is 15 minutes past its kickoff time and Sleeper still says not started
assert live.plan(now, [g(2, now - 4 * H), g(0, now - 15 * M)], [], now - 13 * M)[:2] == (True, 20)
assert live.plan(now, [g(0, now + 5 * M)], [], 0)[:2] == (True, 20)                         # about to kick off
assert live.plan(now, [g(0, now + 40 * M)], [], 0)[:2] == (True, 60)
assert live.plan(now, [g(0, now + 9 * H)], [], 0)[:2] == (True, 300)                        # hours out: nap, but keep the watch
assert live.plan(now, [g(2, now - 30 * H)], [now + 10 * H], 0)[:2] == (True, 300)           # last week is over, next week kicks off tonight
assert live.plan(now, [g(0, now + 40 * H)], [], 0)[0] is False                              # nothing within reach: stop
assert live.plan(now, [g(2, now - 30 * H)], [now + 60 * H], 0)[0] is False

# ---- the "still watching" stamp ----
# While a game is on, status.json's 'built' time is what tells the checker the watch is alive. It has to be refreshed
# every ten minutes whatever else is being pushed: on a night when the Ice Radar is republished every minute, a stamp
# tied to "time since the last push" never gets refreshed at all (Week 12, Monday night).
import shutil, tempfile
class Stub:
    status, s = {'week': 12, 'built': 0}, {'week': 12, 'last': 0}
tmp, keep_here = tempfile.mkdtemp(), live.HERE
live.HERE = tmp + '/'
stamp = lambda: live.read_json(live.HERE + 'status.json')['built']
live.write_json(live.HERE + 'status.json', {'week': 12, 'built': now - 11 * M})
try:
    assert live.beat(now, True, Stub) and stamp() == now                             # eleven minutes old with a game on: refreshed
    assert live.read_json(live.HERE + 'state.json') == Stub.s                         # and the engine's state is saved with it
    assert not live.beat(now + 9 * M, True, Stub) and stamp() == now                 # fresh enough: left alone
    assert live.beat(now + 10 * M, True, Stub) and stamp() == now + 10 * M
    assert not live.beat(now + 60 * M, False, Stub) and stamp() == now + 10 * M      # no game on: nothing to prove
finally:
    live.HERE = keep_here
    shutil.rmtree(tmp)

# ---- handing the watch to the next run ----
def handover(runs, post_fails=False, repo='o/r', token='t'):
    """Run live.hand_over() against a made-up GitHub. runs: what the list of active runs shows on each look."""
    calls, looks = [], iter(runs)
    def api(method, path, body=None):
        calls.append(method)
        if post_fails:
            raise OSError('GitHub is not answering')
        return {}
    keep = live.api, live.active_runs, live.time.sleep, live.REPO, live.TOKEN, os.environ.get('GITHUB_RUN_ID')
    live.api, live.active_runs, live.time.sleep = api, (lambda: next(looks, [])), (lambda s: None)
    live.REPO, live.TOKEN, os.environ['GITHUB_RUN_ID'] = repo, token, '100'
    try:
        return live.hand_over(), calls.count('POST')
    finally:
        live.api, live.active_runs, live.time.sleep, live.REPO, live.TOKEN = keep[:5]
        if keep[5] is None: os.environ.pop('GITHUB_RUN_ID', None)
        else: os.environ['GITHUB_RUN_ID'] = keep[5]

import time
def run(i, event='workflow_dispatch', status='in_progress', waited=0):
    """A run as GitHub lists it. waited: seconds since GitHub took it, which is what matters for one still in its queue."""
    return {'id': i, 'event': event, 'status': status,
            'created_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.time() - waited))}
me, new = run(100), run(101)
queued = run(101, status='queued')                                          # GitHub has taken it and not started it yet
stuck = run(101, status='queued', waited=live.QUEUE_S + 60)                 # ... and by now it is not going to
# The first look is before asking, the rest are after.
assert handover([[me], [me], [me, new]]) == (True, 1)                      # the new run is up on the second look
assert handover([[me], [me, queued], [me, new]]) == (True, 1)              # in the queue for a moment first, as usual
assert handover([], post_fails=True) == (False, 1)                         # GitHub refuses: say so, so the watch is kept
assert handover([[me]] * 9) == (False, 1)                                  # asked, but nothing ever started
# Monday of Week 13, 1:23 PM: GitHub took the new run and never started it. The old run saw it in the queue, called
# that a handover and left, and nothing watched Monday night. A run in the queue is no replacement until it runs.
assert handover([[me]] + [[me, queued]] * 8) == (False, 1)
assert handover([[me, run(99)]] * 9) == (False, 1)                         # an older run is not a replacement
assert handover([[me, run(101, 'schedule')]] * 9) == (False, 1)            # nor is a scheduled run, which steps aside
assert handover([[me, run(101, 'push')]] * 9) == (False, 1)
# Trying again after a handover that did not take:
assert handover([[me, new]]) == (True, 0)                                  # the one asked for last time came up since: no second ask
assert handover([[me, queued]] * 9) == (False, 0)                          # still fresh in the queue: wait for it, do not pile up another
assert handover([[me, queued], [me, queued], [me, new]]) == (True, 0)
assert handover([[me, stuck], [me, stuck], [me, stuck, run(102)]]) == (True, 1)   # it has sat too long: ask for another
assert handover([[me, stuck]] * 9) == (False, 1)
assert handover([], repo=None) == (True, 0)                                # run by hand: nothing to hand over to

# ---- which run keeps the watch ----
def older(runs, **kw):
    """Run live.older_copy_running() as run 100 against a made-up list of active runs."""
    keep = live.active_runs, live.REPO, live.TOKEN, os.environ.get('GITHUB_RUN_ID')
    live.active_runs, live.REPO, live.TOKEN, os.environ['GITHUB_RUN_ID'] = (lambda: runs), 'o/r', 't', '100'
    try:
        return live.older_copy_running(**kw)
    finally:
        live.active_runs, live.REPO, live.TOKEN = keep[:3]
        if keep[3] is None: os.environ.pop('GITHUB_RUN_ID', None)
        else: os.environ['GITHUB_RUN_ID'] = keep[3]

assert not older([me])                                                     # alone
assert older([me, run(99)])                                                # an older one is watching: step aside
assert not older([me, run(101)])                                           # a younger one steps aside for us
assert older([me, run(99, status='queued')])                               # an older one is about to start: let it have the watch
# The run stuck since 1:23 PM also locked out every run after it: each saw "an older run" and stepped aside for a run
# that was never going to do anything. One that GitHub has held this long is not counted.
assert not older([me, run(99, status='queued', waited=live.QUEUE_S + 60)])
assert not older([me, run(99, status='queued', waited=8 * 3600)])
assert not older([me, {'id': 99, 'event': 'workflow_dispatch', 'status': 'queued'}])    # no telling how long it has waited: not counted
# A run that already holds the watch gives it up only to an older run that has really started, never to one in the queue.
assert older([me, run(99)], started_only=True)
assert not older([me, run(99, status='queued')], started_only=True)
print('handover and keep-the-watch checks passed')

# ---- Rundown color: a rewrite is used only if it says exactly the same thing ----
import color
OWN = ['Ann', 'Bob', 'Cy', 'Dee', 'Ty']
lead = 'Bob takes the lead over Ann, 39.00 to 34.80. Bob is 55% to win.'
ok = lambda new, plain=lead, names=OWN: color.passes(plain, new, names)
assert ok('Bob edges past Ann, 39.00 to 34.80, and is now 55% to win.')
assert not ok('Bob edges past Ann, 39.00 to 34.80, and is now 56% to win.')          # a number changed
assert not ok('Bob edges past Ann, 39.00 to 34.80.')                                 # a number dropped
assert not ok('Bob edges past Ann, 39.00 to 34.80, his 3rd lead; 55% to win.')       # a number added
assert not ok('Bob edges past Ann for the third time, 39.00 to 34.80, 55% to win.')  # ... as a word
assert not ok('Bob edges past Cy, 39.00 to 34.80, and is now 55% to win.')           # wrong owner
assert not ok('Bob edges past his rival, 39.00 to 34.80, and is now 55% to win.')    # an owner dropped
assert not ok('Bob edges past Ann, 39.00 to 34.80, and is 55% to win!')
td = 'Tyreek Hill catches a touchdown for Ann, 40+ yards. AAA 6, BBB 0, Q1 9:30.'
head, tail = color.split(td)
assert (head, tail) == ('Tyreek Hill catches a touchdown for Ann, 40+ yards.', ' AAA 6, BBB 0, Q1 9:30.')
assert color.passes(head, 'Tyreek Hill goes 40+ yards for Ann and nobody is near him.', OWN + ['Tyreek Hill'])   # "Ty" is not in "Tyreek"
assert not color.passes(head, 'Hill goes 40+ yards for Ann.', OWN + ['Tyreek Hill'])                              # the player's name must stay whole
assert color.eligible({'kind': 'lead', 'text': lead}) and color.eligible({'kind': 'td', 'text': td})
assert not color.eligible({'kind': 'td', 'text': 'Rex Lead runs one in for Bob. AAA 34, BBB 0, Q3 2:00.'}) and not color.eligible({'kind': 'warning', 'text': 'x'})

class Fake:                                     # a stand-in for the API: says what it is told to
    def __init__(self, text, stop='end_turn', boom=False):
        self.text, self.stop, self.boom = text, stop, boom; self.beta = self; self.messages = self
    def create(self, **kw):
        if self.boom: raise TimeoutError('too slow')
        self.asked = kw['messages'][0]['content']
        return type('R', (), {'stop_reason': self.stop, 'content': [type('B', (), {'type': 'text', 'text': self.text})()]})()
os.environ['ANTHROPIC_API_KEY'] = 'test'
def colored(e, fake):
    color._client = fake; e = dict(e); n = color.apply([e], OWN); return n, e
n, e = colored({'kind': 'td', 'text': td, 'p': 'Tyreek Hill'}, Fake('Tyreek Hill goes 40+ yards for Ann and nobody is near him.'))
assert n == 1 and e['text'] == 'Tyreek Hill goes 40+ yards for Ann and nobody is near him. AAA 6, BBB 0, Q1 9:30.' and e['plain'] == td
assert color._client.asked == head                                                   # the score and clock are never sent or rewritten
assert colored({'kind': 'lead', 'text': lead}, Fake('Bob leads Ann by a mile, 99% to win.'))[1]['text'] == lead      # fails the check: plain stands
assert colored({'kind': 'lead', 'text': lead}, Fake('x', boom=True))[1]['text'] == lead                               # an error: plain stands
assert colored({'kind': 'lead', 'text': lead}, Fake('Bob edges past Ann, 39.00 to 34.80, and is now 55% to win.', stop='refusal'))[1]['text'] == lead
del os.environ['ANTHROPIC_API_KEY']
assert colored({'kind': 'lead', 'text': lead}, Fake('Bob edges past Ann, 39.00 to 34.80, and is now 55% to win.'))[0] == 0   # no key: does nothing
color._client = None
print('color checks passed')
import radar as _radar, os as _os
_ice = open(_os.path.join(_os.path.dirname(_os.path.abspath(_radar.__file__)), '../home/build/iceradar.py')).read()
# a playoff week: Ann and Bob have a game, Cy and Dee do not, so Cy's starter on a bye and Dee's empty slot are nobody's Ices
P = Engine(15, dict(W, po={'in': ['Ann', 'Bob']}))
_sc = [game('BBB', 'AAA', K, 4, '0:00', 0, 13, over=True), game('DDD', 'CCC', late_kick, 4, '0:00', over=True)]
_ms = lineups({'q1': 6.5, 'w1': 11.5}, {'r1': 4.4, 'w2': 5, 'BBB': 3}, {}, {'x2': 0})
_st = [stat('x1', 'CCC', 'WR', rec_td=1), stat('w1', 'AAA', 'WR', rec_td=1)]
for _m in (500, 510):
    P.tick(K + _m * MIN, _sc, _ms, _st)
assert {e['owner'] for e in P.ev} == {'Ann'} and [x['owner'] for x in P.s['iced']] == ['Ann'] and P.feed()['tds'] == 1, (P.ev, P.s['iced'])
R = Engine(15, W)
for _m in (500, 510):
    R.tick(K + _m * MIN, _sc, _ms, _st)
assert {'Cy', 'Dee'} <= {x['owner'] for x in R.s['iced']}, 'the same week with no bracket calls them all'
print('a playoff week: an owner with no game is not in the Rundown and cannot be Iced')
assert "MBM_TITLE_RACE" in _ice and "e['MBM_TITLE_RACE'] = json.dumps(title_race())" in open(_radar.__file__).read(), 'the radar no longer reads who is still playing'
assert _ice.index('ALL_TEAMS = m ') < _ice.index('m = [t for t in m if t[\'roster_id\'] in OWNERS]') and '_ROSTERED = {p_ for t_ in ALL_TEAMS for' in _ice, 'in a playoff week the radar takes the players of the owners who are out for free agents'
sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(_radar.__file__)), '../home/build'))
import radarlook as _look
_pg = lambda wk: _look.apply('<div class="wrap"><header class="top">x</header></div>', wk, ['Ann'], [], [], [], [], [], [], False, None, 'now')
assert 'class="spon"' not in _pg(14) and _pg(15).count('<figure class="spon">') == 1 and _pg(15).index('</header>') < _pg(15).index('<figure class="spon">'), 'the sponsor banner belongs under the radar headline from Week 15'
assert _os.path.exists(_os.path.join(_os.path.dirname(_os.path.abspath(_radar.__file__)), '..', re.search(r'<img src="([^"]+)"', _look.SPONSOR).group(1))), 'the sponsor picture is not on the site'

# A run that loses the race to main puts back its own files and nothing else. On 2026-12-17 the watch, started before a
# fix was pushed, laid its whole older copy of home/ and scoreboard/ over the fix.
import subprocess as _sp
_g = lambda d, *a: _sp.run(('git', '-C', d, '-c', 'user.name=t', '-c', 'user.email=t@t') + a, check=True, capture_output=True, text=True).stdout
_t = tempfile.mkdtemp(); _bare, _dev, _run = (_t + x for x in ('/main.git', '/dev', '/run')); _cwd, _settle = _os.getcwd(), live.SETTLE
def _put(d, **files):
    for k, v in files.items():
        f = d + '/scoreboard/' + k.replace('_dot_', '.'); _os.makedirs(_os.path.dirname(f), exist_ok=True); open(f, 'w').write(v)
_sp.run(['git', 'init', '-q', '--bare', '-b', 'main', _bare], check=True); _sp.run(['git', 'clone', '-q', _bare, _dev], check=True, capture_output=True)
_g(_dev, 'checkout', '-q', '-b', 'main')
_put(_dev, radar_dot_py='old code', week_dot_json='week 14', wire_dot_json='[]'); _g(_dev, 'add', '-A'); _g(_dev, 'commit', '-q', '-m', 'a'); _g(_dev, 'push', '-q', 'origin', 'main')
_sp.run(['git', 'clone', '-q', '--depth', '1', 'file://' + _bare, _run], check=True, capture_output=True)      # as GitHub checks it out
_g(_run, 'config', 'user.name', 'watch'); _g(_run, 'config', 'user.email', 'watch@t')
_put(_dev, radar_dot_py='the fix', week_dot_json='week 15, theirs', new_dot_json='new'); _g(_dev, 'add', '-A'); _g(_dev, 'commit', '-q', '-m', 'fix'); _g(_dev, 'push', '-q', 'origin', 'main')
try:
    _os.chdir(_run); live.SETTLE = 0
    _put(_run, week_dot_json='week 15, the watch'); assert live.publish(['.'], 'Scoreboard week roll')
finally:
    _os.chdir(_cwd); live.SETTLE = _settle
_main = lambda f: _g(_bare, 'show', 'main:scoreboard/' + f)
assert (_main('radar.py'), _main('week.json'), _main('new.json'), _main('wire.json')) == ('the fix', 'week 15, the watch', 'new', '[]'), [_main(f) for f in ('radar.py', 'week.json', 'new.json')]
shutil.rmtree(_t, ignore_errors=True)
print('runner checks passed')
