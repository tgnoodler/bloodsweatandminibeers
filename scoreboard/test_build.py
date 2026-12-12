"""Checks what the cloud build puts back on pages the home computer rebuilds.  python3 scoreboard/test_build.py"""
import json, os, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build

CARD = ('<a class="sec" href="issues/%(n)s.html"><img class="ph" src="%(art)s" alt=""><span class="k">The Mini Beer Minute &middot; No. %(n)s &middot; %(label)s</span>'
        '<h2>%(headline)s</h2><p>%(deck)s</p><span class="lnk">Read the issue</span></a>')
ROW = '<a href="issues/%(n)s.html"><span>No. %(n)s</span><div>%(headline)s<small>%(label)s</small></div></a>'
issue = lambda n: {'n': '%03d' % n, 'label': 'Week %d' % (n - 1), 'art': 'img/a%d.jpg' % n,
                   'headline': 'Headline &ldquo;%d&rdquo;' % n, 'deck': 'What happened in issue %d.' % n}


def page(card, back):
    """A home page as the home computer builds it: the newest issue it knows as the card, the rest as back issues."""
    return ('<div class="wrap">' + CARD % issue(card) + '<a class="sec" href="office.html">The Front Office</a></div>'
            '<div class="wrap"><div class="back"><h3>Back issues</h3>' + ''.join(ROW % issue(n) for n in back) + '</div></div><footer>')


def site(cloud, files):
    """A made-up site folder: the issues published from the cloud, and the issue pages that exist."""
    os.makedirs('scoreboard', exist_ok=True); os.makedirs('issues', exist_ok=True)
    for f in os.listdir('issues'):
        os.remove('issues/' + f)
    json.dump([issue(n) for n in cloud], open('scoreboard/issues.json', 'w'))
    for n in files:
        open('issues/%03d.html' % n, 'w').write('x')


here = os.getcwd()
with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    try:
        # Monday night: the home computer rebuilds the page knowing issues 1 to 11; issue 12 was published from the cloud
        site([12], range(1, 13))
        fixed = build.issues(page(11, [10, 9]))
        assert fixed == page(12, [11, 10, 9]), fixed
        assert build.issues(fixed) == fixed                                     # and doing it twice changes nothing
        print('an issue published from the cloud goes back on the home page; the one it replaces joins the back issues')

        # later the home computer makes issue 13 itself, still not knowing 12: 12 belongs among the back issues
        assert build.issues(page(13, [11, 10])) == page(13, [12, 11, 10])
        assert build.issues(page(13, [12, 11, 10])) == page(13, [12, 11, 10])   # it has learned about 12: leave it be
        assert build.issues(page(12, [11, 10])) == page(12, [11, 10])
        assert build.issues(page(14, [13, 11, 9])) == page(14, [13, 12, 11, 9])
        assert build.issues(page(13, [])) == page(13, [12])
        print('an older cloud issue takes its place in the back issues, newest first')

        # an Extra: after issue 14 and before issue 15, marked "Extra" where the others have a number
        ex = {'n': '014-extra', 'label': 'Week 14', 'art': 'img/ax.jpg', 'headline': 'An Extra', 'deck': 'It could not wait.'}
        mark = lambda s: s.replace('No. 014-extra', 'Extra')
        def extra(card, back):
            it = lambda n: ex if n == 'x' else issue(n)
            return mark('<div class="wrap">' + CARD % it(card) + '<a class="sec" href="office.html">The Front Office</a></div>'
                        '<div class="wrap"><div class="back"><h3>Back issues</h3>' + ''.join(ROW % it(n) for n in back) + '</div></div><footer>')
        def press(cloud, files):
            site([], files)
            json.dump([ex if n == 'x' else issue(n) for n in cloud], open('scoreboard/issues.json', 'w'))
            open('issues/014-extra.html', 'w').write('x')
        press([12, 13, 14, 'x'], range(1, 15))
        up = build.issues(page(14, [13, 12, 11]))
        assert up == extra('x', [14, 13, 12, 11]) and '&middot; Extra &middot; Week 14</span>' in up and 'No. 014-extra' not in up, up
        assert build.issues(up) == up
        assert build.issues(page(11, [10])) == up.replace(ROW % issue(11), ROW % issue(11) + ROW % issue(10))   # rebuilt from scratch by the home build
        press([12, 13, 14, 'x', 15], range(1, 16))
        assert build.issues(up) == extra(15, ['x', 14, 13, 12, 11])                 # issue 15 from the cloud takes the card
        assert build.issues(build.issues(up)) == build.issues(up)
        assert build.issues(page(11, [10])) == extra(15, ['x', 14, 13, 12, 11, 10])
        press([12, 13, 14, 'x'], range(1, 16))
        assert build.issues(page(15, [14, 13])) == extra(15, ['x', 14, 13, 12])     # or the home build makes 15 and never heard of the Extra
        print('an Extra takes the card, gives it up to the next issue and lands between the two')
        site([12], range(1, 13))

        bare = lambda s: s.replace('<img class="ph" src="img/a11.jpg" alt="">', '')   # an issue with no picture on its card
        assert build.issues(bare(page(11, [10, 9]))) == page(12, [11, 10, 9])

        site([12, 13], range(1, 14))                                            # two in a row from the cloud
        assert build.issues(page(11, [10])) == page(13, [12, 11, 10])
        site([12], range(1, 12))                                                # the issue's own page is not there: say nothing
        assert build.issues(page(11, [10])) == page(11, [10])
        os.remove('scoreboard/issues.json')
        assert build.issues(page(11, [10])) == page(11, [10])
        site([12], range(1, 13))
        assert build.issues('<p>a page with no newsletter card</p>') == '<p>a page with no newsletter card</p>'
        print('nothing to put back: the page is left exactly as it was')

        # the week in the home page's labels never goes backwards
        js = '<span class="k" id="rk">Ice Radar &middot; Week %d</span><script>(function(){var W=%d,K=document.getElementById("hk"),H=1'
        assert build.home(js % (11, 11), 12) == js % (12, 12)
        assert build.home(js % (13, 13), 12) == js % (13, 13)
        print('the week in the home page labels is brought up to date')

        # links: the Scoreboard, the Weekly Report, the newsletter in the bar across the top, and the redirect
        nav = '<a class="n-live" href="%ssunday.html">Scoreboard</a><a class="n-min" href="%sissues/011.html">The Minute</a><a href="%srecap.html">Report</a></body>'
        os.makedirs('owners', exist_ok=True)
        open('index.html', 'w').write(nav % ('', '', ''))
        open('owners/ty.html', 'w').write(nav % ('../', '../', '../'))
        open('sunday.html', 'w').write(nav % ('', '', ''))                       # the home computer's own page is never touched
        build.repoint()
        want = '<a class="n-live" href="%sscoreboard.html">Scoreboard</a><a class="n-min" href="%sissues/012.html">The Minute</a><a href="%sreport.html">Report</a>' + build.SW_TAG + '</body>'
        assert open('index.html').read() == want % ('', '', ''), open('index.html').read()
        assert open('owners/ty.html').read() == want % ('../', '../', '../')
        assert open('sunday.html').read() == nav % ('', '', '')
        before = open('index.html').read(); build.repoint(); assert open('index.html').read() == before
        open('scoreboard.html', 'w').write(nav % ('', '', ''))                   # its template names an old issue
        open('issues/003.html', 'w').write((nav % ('../', '../', '../')).replace('"n-min"', '"n-min here"'))
        for add, to in (('014-extra', '014-extra'), ('015', '015')):
            open('issues/%s.html' % add, 'w').write('x'); build.repoint()
            for f in ('index.html', 'owners/ty.html', 'scoreboard.html', 'issues/003.html'):
                got = re.findall(r'issues/([^"]*)\.html', open(f).read())
                assert got == [to], (f, to, got)
        print('links point at the cloud pages and the newest issue, an Extra included, on every page')
    finally:
        os.chdir(here)

# The Front Office adds "The next four" under each career touchdown card the Record Book draws, and only when its own
# top number matches the card's. Both read the owner's lifetime counts in data/endzone_records.json, so a card and its
# next four have to come from the same count, or the four names belong to a different record.
import re
HOME_BUILD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'home', 'build')
book = open(os.path.join(HOME_BUILD, 'gen3.py')).read(); office = open(os.path.join(HOME_BUILD, 'office.py')).read()
card = {label: key for key, label in re.findall(r"top_of\('(\w+)', '([^']+)'", book)}
loop = re.search(r"for lab, key in \((\('Most touchdowns, all time'.*?)\):\n", office, re.S).group(1)
ladder = dict(re.findall(r"\('([^']+)', '(\w+)'\)", loop))
both = sorted(set(card) & set(ladder))
assert 'Most weeks with the most touchdowns' in both and len(both) >= 5, both
SAME_COUNT = {('shutouts', 'shut')}      # two names endzone.py keeps for one count; they agree once a week is final
for label in both:
    assert card[label] == ladder[label] or (card[label], ladder[label]) in SAME_COUNT, \
        '%s: the Record Book card counts "%s", the Front Office next four counts "%s"' % (label, card[label], ladder[label])
print('the Front Office next four come from the same counts as the Record Book cards')

# The Record Book's touchdown count (home/build/endzone.py). A team defense's touchdowns include its returns: Sleeper
# files a defense's kick, punt and blocked-kick return touchdowns under def_st_td and never puts st_td on a defense.
# endzone.py is one long script that reads Sleeper as it loads, so only the functions that hold the rule are run here.
import ast
want = ('ret_td', 'tds', 'tdpts', 'td_kinds', 'kinds_of')
rule = [n for n in ast.parse(open(os.path.join(HOME_BUILD, 'endzone.py')).read()).body if isinstance(n, ast.FunctionDef) and n.name in want]
assert sorted(n.name for n in rule) == sorted(want), [n.name for n in rule]
POS = {'MIN': 'DEF', 'qb': 'QB', 'wr': 'WR'}
ez = {'ppos': lambda pid: POS[pid], 'STATS': {},
      '_SCORE': {'def_td': 6.0, 'def_st_td': 6.0, 'st_td': 6.0, 'pass_td': 4.0, 'rush_td': 6.0, 'rec_td': 6.0}}
exec(compile(ast.Module(body=rule, type_ignores=[]), 'endzone.py', 'exec'), ez)
ret = {'def_st_td': 1.0, 'td': 4.0, 'pts_std': 19.0}             # Minnesota's defense, Week 12 of 2026, as Sleeper has it
assert ez['tds']('MIN', ret) == 1, ez['tds']('MIN', ret)
assert ez['tdpts']('MIN', ret) == 6, ez['tdpts']('MIN', ret)
assert ez['td_kinds']('MIN', ret) == ['1 return'], ez['td_kinds']('MIN', ret)
both_ways = {'def_td': 1.0, 'def_st_td': 2.0, 'kr_td': 1.0, 'pr_td': 1.0, 'rush_td': 2.0}     # the team's own lines are not counted twice
assert ez['tds']('MIN', both_ways) == 3 and ez['tdpts']('MIN', both_ways) == 18
assert ez['td_kinds']('MIN', both_ways) == ['1 defensive', '2 return']
ez['STATS']['MIN'] = both_ways
assert ez['kinds_of']('MIN') == {'def': 1, 'ret': 2, 'long': 0, 'first': 0}, ez['kinds_of']('MIN')
assert ez['tds']('MIN', {'def_td': 2.0}) == 2 and ez['tds']('MIN', {}) == 0
# everyone else is counted as before: a passing touchdown is the quarterback's alone, a player's own return is his
assert ez['tds']('qb', {'pass_td': 3.0, 'rush_td': 1.0}) == 4 and ez['tdpts']('qb', {'pass_td': 3.0, 'rush_td': 1.0}) == 18
assert ez['tds']('wr', {'pass_td': 1.0, 'rec_td': 2.0, 'kr_td': 1.0}) == 3
print('a defense is credited with its return touchdowns')

# A player's own return touchdown. Sleeper files it under st_td and leaves kr_td and pr_td empty (all 60 player
# weeks from 2023 through 2025), so the old count of kr_td + pr_td never saw one.
dike = {'st_td': 1.0, 'kr_yd': 117.0, 'pr_yd': 98.0, 'anytime_tds': 1.0}      # Chimere Dike, Week 9 of 2025, as Sleeper has it
assert ez['tds']('wr', dike) == 1 and ez['tdpts']('wr', dike) == 6, (ez['tds']('wr', dike), ez['tdpts']('wr', dike))
assert ez['td_kinds']('wr', dike) == ['1 return'], ez['td_kinds']('wr', dike)
ez['STATS']['wr'] = dike
assert ez['kinds_of']('wr')['ret'] == 1, ez['kinds_of']('wr')
filed_twice = {'st_td': 1.0, 'pr_td': 1.0, 'rec_td': 1.0}                     # if Sleeper ever fills in both, the score still counts once
assert ez['tds']('wr', filed_twice) == 2 and ez['td_kinds']('wr', filed_twice) == ['1 receiving', '1 return']
assert ez['tds']('MIN', {'def_st_td': 1.0, 'st_td': 1.0}) == 1                 # a defense is still counted by its own lines only
print('a player is credited with his own return touchdown')

# "Most touchdowns in a season": the card in the Record Book (gen3.py) and the next four the Front Office puts under
# it (office.py). The record is for finished seasons, so the season in play is left out of both. Every tied holder is
# on the card, oldest first, and the next four stay when this season's leader has already passed the record.
RECORDS = {'season': '2026', 'first_season': '2023', 'through_week': 12, 'week_owner': [], 'week_player': [], 'six_club': [],
           'season_by': {'2026': {'Tanner': 88, 'Ty': 70}, '2025': {'Ethan': 86, 'Will': 84, 'Ty': 71},
                         '2024': {'Ty': 86, 'Ian': 85, 'Craig': 84}, '2023': {'Pelan': 84, 'John T': 80}},
           'lifetime': {o: dict.fromkeys(('tds', 'shutouts', 'top', 'haul', 'low', 'shut', 'cooler', 'kicked', 'vulture', 'hat', 'slam', 'fist', 'six'), n)
                        for n, o in enumerate(('Tanner', 'Ty', 'Ethan', 'Will', 'Ian', 'Craig', 'Pelan', 'John T'), 1)}}
book_fn = [n for n in ast.parse(book).body if isinstance(n, ast.FunctionDef) and n.name in ('endzone_records', 'plist')]
assert len(book_fn) == 2, [n.name for n in book_fn]
cards = {}
def reccard(label, holders, when, mark, fresh, pic='', icon='medal', detail=''):
    cards[label] = (str(holders), str(when), str(mark), len(pic) if isinstance(pic, list) else 1); return ''
with tempfile.TemporaryDirectory() as root:
    os.makedirs(os.path.join(root, 'data'))
    with open(os.path.join(root, 'data', 'endzone_records.json'), 'w') as f:
        json.dump(RECORDS, f)
    g3 = {'os': os, 'json': json, 'ROOT': root, 'reccard': reccard, 'av': lambda o, *a: '<%s>' % o, 'hs': lambda *a: ''}
    exec(compile(ast.Module(body=book_fn, type_ignores=[]), 'gen3.py', 'exec'), g3)
    g3['endzone_records']()
assert cards['Most touchdowns in a season'] == ('Ty and Ethan', '2024; 2025', '86', 2), cards['Most touchdowns in a season']
fo_fn = [n for n in ast.parse(office).body if isinstance(n, ast.FunctionDef) and n.name == 'season_td_rows']
assert fo_fn, 'office.py still lists the season in play under "Most touchdowns in a season" (no season_td_rows)'
fo = {}
exec(compile(ast.Module(body=fo_fn, type_ignores=[]), 'office.py', 'exec'), fo)
assert "specs.append(('Most touchdowns in a season', season_td_rows(EZR)," in office      # and enrich_records() uses it
rows = fo['season_td_rows'](RECORDS)
assert rows and all(r['sn'] != '2026' for r in rows), rows
ordered = sorted(rows, key=lambda r: r['v'], reverse=True)                                # as enrich_records() orders them
assert '%d' % ordered[0]['v'] == cards['Most touchdowns in a season'][2]                   # top matches the card: the next four are drawn
nxt = [(r['who'], r['sn'], r['v']) for r in ordered if r['v'] != ordered[0]['v']][:4]
assert nxt == [('Ian', '2024', 85), ('Will', '2025', 84), ('Craig', '2024', 84), ('Pelan', '2023', 84)], nxt
print('the season touchdown record shows every tied holder, and its next four are finished seasons')

# The end-of-week step (home/build/weekend.py) has endzone.py write the touchdown records itself, from the pull it has
# just made, so the Record Book is through the week whether or not the home computer sent its copy to home-build.
# If that goes wrong in any way the copy that was there is put back and the build carries on with it.
weekend = open(os.path.join(HOME_BUILD, 'weekend.py')).read()
wk_fn = [n for n in ast.parse(weekend).body if isinstance(n, ast.FunctionDef) and n.name == 'touchdown_records']
assert wk_fn, 'weekend.py does not write the touchdown records (no touchdown_records)'
wk = {'json': json, 'os': os}
exec(compile(ast.Module(body=wk_fn, type_ignores=[]), 'weekend.py', 'exec'), wk)
td = wk['touchdown_records']
class Ran:                                       # what subprocess.run hands back
    def __init__(self, code, out=''): self.returncode, self.stdout = code, out
book_of = lambda week, n: {'through_week': week, 'season_tds': {'Ann': n, 'Bob': 1}, 'lifetime': {'Ann': {'tds': n}, 'Bob': {'tds': 1}}}
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, 'endzone_records.json')
    def put(x):
        with open(p, 'w') as f: f.write(x if isinstance(x, str) else json.dumps(x))
    def got():
        with open(p) as f: return json.load(f)
    def writes(x, code=0, out=''):               # an endzone.py that leaves x in the file and exits with code
        def go(): put(x); return Ran(code, out)
        return go
    stale = book_of(12, 798)
    put(stale); line = td(p, 13, writes(book_of(13, 850)))
    assert got() == book_of(13, 850) and 'through week 13' in line and '851' in line, line           # it worked: the new records stay
    put(stale); line = td(p, 13, writes('{"through_w', 1, 'Traceback\nKeyError: 7'))
    assert got() == stale and 'KeyError: 7' in line and 'home-build' in line, line                   # died after spoiling the file
    put(stale); line = td(p, 13, writes(book_of(12, 800)))
    assert got() == stale and 'week 12' in line and 'home-build' in line, line                       # clean exit, wrong week
    put(stale); line = td(p, 13, writes('{"through_week": 13'))
    assert got() == stale and 'home-build' in line, line                                             # clean exit, half a file
    put(stale); line = td(p, 13, writes({'through_week': 13, 'season_tds': {}, 'lifetime': {}}))
    assert got() == stale and 'home-build' in line, line                                             # clean exit, nothing in it
    def no_python(): raise OSError('no python here')
    put(stale); line = td(p, 13, no_python)
    assert got() == stale and 'no python here' in line, line                                         # could not be run at all
    os.remove(p); line = td(p, 13, writes('{"thr', 1, 'boom'))
    assert not os.path.exists(p) and 'boom' in line, line                                            # no copy to fall back on: nothing left behind
    line = td(p, 13, writes(book_of(13, 5)))
    assert got() == book_of(13, 5), line                                                             # and no copy is no bar to a good run
# it runs after the week's pull and season file and before the Record Book is built, in endzone.py's records-only mode
assert weekend.index("run(os.path.join(B, 'season.py'))") < weekend.index('print(touchdown_records(') < weekend.index("os.path.join(B, 'gen3.py')")
assert "MBM_EZ_RECORDS='1'" in weekend
# endzone.py in that mode: it stops as soon as the records are written (no pictures, no page, no status file), and its
# ticker memory and log go to scratch files, so nothing lands in home/data/logs for the watch to commit
ez_src = open(os.path.join(HOME_BUILD, 'endzone.py')).read(); ez_top = ast.parse(ez_src).body
seg = lambda n: ast.get_source_segment(ez_src, n)
dump = [i for i, n in enumerate(ez_top) if isinstance(n, ast.If) and 'endzone_records.json' in seg(n) and 'json.dump' in seg(n)]
assert len(dump) == 1, dump
after = ez_top[dump[0] + 1]
assert isinstance(after, ast.If) and seg(after.test) == 'RECORDS_ONLY' and 'sys.exit()' in seg(after), seg(after)
moved = [n for n in ez_top if isinstance(n, ast.If) and 'STATE = ' in seg(n) and 'LOG = ' in seg(n)]
assert len(moved) == 1 and 'RECORDS_ONLY' in seg(moved[0].test) and "'--week' in sys.argv" in seg(moved[0].test), [seg(n) for n in moved]
assert "RECORDS_ONLY = bool(os.environ.get('MBM_EZ_RECORDS'))" in ez_src
print('the end-of-week step writes the touchdown records itself and falls back to the home-build copy')

# endzone.py lists a past season's owners in a fixed order. It took them from a set, whose order changes from one run
# to the next, so owners level on a mark swapped places in the Front Office's lists from build to build.
past = [n for n in ast.walk(ast.parse(ez_src)) if isinstance(n, ast.Assign) and seg(n).startswith('names = ') and 'rid_owner' in seg(n)]
assert len(past) == 1, [seg(n) for n in past]
assert isinstance(past[0].value, ast.Call) and getattr(past[0].value.func, 'id', '') == 'sorted', 'past seasons\' owners come in no fixed order: ' + seg(past[0])
print('the touchdown records come out in the same order every run')

# The Front Office's "His roster" is the roster each owner carried into the last scored week: his starters, then his
# bench, as season.py writes them into the season file from Sleeper's matchups. office.py used to look first for a
# file only the GM desk's engine wrote (data/gm/gm_page_wk<N>.json). The cloud never had that file, so the season file
# is what every published page was drawn from; the GM desk is gone (2026-12-02) and the page must not lean on it again.
fo_fn = [n for n in ast.parse(office).body if isinstance(n, ast.FunctionDef) and n.name == 'roster_ids']
assert fo_fn, 'office.py does not take rosters from the season file (no roster_ids)'
fo = {}
exec(compile(ast.Module(body=fo_fn, type_ignores=[]), 'office.py', 'exec'), fo)
two_weeks = [{'teams': {'Ann': {'starters': [{'id': '11'}], 'bench': [{'id': '12'}]}, 'Bob': {'starters': [{'id': '21'}], 'bench': []}}},
             {'teams': {'Ann': {'starters': [{'id': '4046'}, {'id': 'MIN'}], 'bench': [{'id': 7564}, {'id': '9'}]},
                        'Bob': {'starters': [{'id': '21'}], 'bench': [{'id': '12'}]}}}]
assert fo['roster_ids'](two_weeks, 'Ann') == ['4046', 'MIN', '7564', '9'], fo['roster_ids'](two_weeks, 'Ann')   # the last week, starters first
assert fo['roster_ids'](two_weeks, 'Bob') == ['21', '12']                                # a player cut by one owner and claimed by another
assert 'ids = roster_ids(WEEKS, o)' in office                                            # and the roster on the page is drawn from it
for gone in ('data/gm', 'gm_page', 'gm2.py', 'power.py', 'data/power'):
    assert gone not in office, 'office.py still mentions %s, which went with the GM desk' % gone
# the season file the cloud keeps on main has what that needs: every owner, with players, in the last scored week
season_file = os.path.join(os.path.dirname(HOME_BUILD), 'data', 'season.json')
if os.path.exists(season_file):
    with open(season_file) as f: season = json.load(f)
    owners = list(season['owners'].values())
    assert len(owners) == 12, owners
    for o in owners:
        ids = [i for i in fo['roster_ids'](season['weeks'], o) if i != '0']              # '0' is an empty starting slot
        assert len(ids) >= 12 and len(set(ids)) == len(ids), '%s: %s' % (o, ids)         # a full roster, nobody on it twice
# nothing the build still runs calls a script that went with the Ghost Desk or the GM desk
for name in ('weekend.py', 'site.py', 'gen3.py', 'live.sh', 'week.sh', 'publish.sh'):
    src = open(os.path.join(HOME_BUILD, name)).read()
    for gone in ('ghost.py', 'gm2.py', 'gm_page.py', 'power.py'):
        assert gone not in src, '%s still calls %s' % (name, gone)
for gone in ('ghost.py', 'gm2.py', 'gm_page.py', 'power.py'):
    assert not os.path.exists(os.path.join(HOME_BUILD, gone)), 'home/build/%s is back' % gone
print('the Front Office rosters come from the season file, not from the GM desk')
# The Rundown's share cards: a tap on a card draws that line as a picture, in the reader's browser, for texting. A card
# drawn without its line's key (data-h) cannot be found again when it is tapped, and a kind of line with no entry in
# cardSpec() gets a picture of bare text, so both are checked here against the page the build draws from.
tpl = open(os.path.join(os.path.dirname(os.path.abspath(build.__file__)), 'template.html')).read()
ev = tpl[tpl.index('function evHTML(e){'):tpl.index('var CW=1080')]
import re
opens = re.findall(r"open\+'[SML]('\+at|\">')", ev)
assert len(opens) >= 12 and all(o == "'+at" for o in opens), 'a Rundown card is drawn without its key'
spec = tpl[tpl.index('function cardSpec(e){'):tpl.index('function cWrap(')]
for kind in ('td', 'confirmed', 'lead', 'swing', 'ender', 'negative', 'warning', 'injury', 'averted', 'overturned', 'cleared', 'watch'):
    assert "k==='%s'" % kind in ev, 'the Rundown no longer draws a %s card' % kind
    assert "k==='%s'" % kind in spec, 'no share card for a %s line' % kind
for need in ('function drawCard(e){', 'function shrOpen(e,from){', "closest('.cd[data-h]')", '<p class="shtip">', '.hub .shr{'):
    assert need in tpl, 'the share cards lost %r' % need
print('every Rundown card carries its key, and every kind of line has a share card')

# The bar across the top: its menu button is three bars inside a <button> laid out as a column. Safari gives every
# <button> align-items:flex-start, so bars with no width of their own came out 0 wide there: nothing drawn on any
# iPhone, though a tap on the empty corner still opened the menu. Chrome stretches them, so no Chrome check sees it.
# The Scoreboard's template carries its own copy of the bar, which navbar.py's pass over the site does not reach.
nav_src = open(os.path.join(HOME_BUILD, 'navbar.py')).read()
nav_ver = re.search(r"VER = '(data-v=\"bar\d+\")'", nav_src).group(1)
for where, text in (('home/build/navbar.py', nav_src), ('scoreboard/template.html', tpl)):
    rule = re.search(r'#sitenav \.snb\{([^}]*)\}', text)
    assert rule and 'align-items:stretch' in rule.group(1), 'the menu button in %s leaves align-items to the browser, and Safari then draws its three bars 0 wide' % where
assert nav_ver in tpl, 'the Scoreboard template carries an older bar than navbar.py writes (%s): restamp it in the same commit' % nav_ver
print('the menu button is drawn in Safari too, and the Scoreboard template carries the bar navbar.py writes')

# The page at watch.html is the End of Season Odds Tracker (Tanner, 2026-12-12: "on the menu change the name to end of season odds
# tracker. Get rid of the bib and bubble watch"). A reader meets the name in the menu on every page, on the Scoreboard's link to the
# page, and on the page itself; the old name is in none of them. The new name is eight letters longer, and three sizes were set so it
# fits a phone: the five links need about 830px of bar, so the button takes over at 880px; the list behind the button sizes its type
# to the screen (at 19px the name is 357px wide and a 390px phone has 354px for it); and the Scoreboard's link drops the line after
# the name under 430px instead of cutting it off with dots.
NAME = 'End of Season Odds Tracker'
assert "('n-bbw', 'watch.html', '%s', '')" % NAME in nav_src, 'the menu does not call watch.html the %s' % NAME
for where, text in (('home/build/navbar.py', nav_src), ('scoreboard/template.html', tpl), ('scoreboard/report_template.html', open(os.path.join(os.path.dirname(os.path.abspath(build.__file__)), 'report_template.html')).read())):
    assert 'Bib &amp; Bubble' not in text, '%s still shows a reader the old name' % where
    assert '@media(max-width:880px){#sitenav .snl{display:none}#sitenav .snb{display:flex}}' in text, 'in %s the five links are given less than the 830px they need before the menu button takes over' % where
    assert 'font-size:min(19px,4.6vw)' in text, 'in %s the phone menu is a fixed size, and the longest name runs off a 390px screen' % where
assert tpl.count('href="watch.html">%s</a>' % NAME) == 2, 'the Scoreboard template\'s bar does not carry the new name twice (the row and the phone list)'
assert '<a class="bbw" href="watch.html" hidden><b>%s</b>' % NAME in tpl, 'the Scoreboard\'s link to the page does not carry its name'
assert '@media(max-width:429px){.hub .bbw span{display:none}.hub .bbw i{margin-left:auto}}' in tpl, 'the Scoreboard\'s link cuts its second line off with dots on a phone'
print('the menu, the Scoreboard and its templates call the page the %s, sized to fit a phone' % NAME)

# The Weekly Report page is drawn from a template of its own, which that pass does not reach either. Left on an older
# bar (until 2026-12-11 it still had the four links of November and sent The Minute to issue 012), the cloud's two
# writers trade the page: the week job writes the old bar, the watch's pass over the site stamps the new one, and so
# on every half hour of a game, with readers getting whichever came last.
import report as weekly
rep = open(os.path.join(os.path.dirname(os.path.abspath(build.__file__)), 'report_template.html')).read()
assert nav_ver in rep, 'the Weekly Report template carries an older bar than navbar.py writes (%s): restamp it in the same commit' % nav_ver
with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    try:
        os.makedirs('issues')
        for n in (12, 13, 14):
            open('issues/%03d.html' % n, 'w').write('x')
        cur = int(re.search(r'\bW=(\d+),', rep).group(1))
        out = weekly.page(rep, cur + 2)
        assert out.count('class="n-min" href="issues/014.html"') == 2 and not re.search(r'issues/01[23]\.html', out), 'the Weekly Report page does not send The Minute to the newest issue'
        assert '>Week %d</h1>' % (cur + 2) in out and 'src="recap/wk%d.png" alt="Week %d report"' % (cur + 2, cur + 2) in out, 'the Weekly Report page did not move on to the newest card'
        assert weekly.page(out, cur + 2) == out, 'drawing the Weekly Report page twice changes it'
        open('issues/014-extra.html', 'w').write('x'); ext = weekly.page(out, cur + 2)
        assert ext.count('class="n-min" href="issues/014-extra.html"') == 2, 'the Weekly Report page does not send The Minute to an Extra'
        open('issues/015.html', 'w').write('x')
        assert weekly.page(ext, cur + 2).count('class="n-min" href="issues/015.html"') == 2, 'the Weekly Report page stays on an Extra after the next issue'
    finally:
        os.chdir(here)
print('the Weekly Report page carries the bar navbar.py writes, with The Minute on the newest issue')

# the door to the End of Season Odds Tracker: on the Scoreboard, hidden until watch.html answers
for need in ('<a class="bbw" href="watch.html" hidden>', '.hub .bbw{', "var a=R.querySelector('.bbw')", "+'watch.html',{method:'HEAD'"):
    assert need in tpl, 'the door to the End of Season Odds Tracker lost %r' % need
assert tpl.index('<div class="med"') < tpl.index('<a class="bbw"') < tpl.index('<section class="iw"'), 'the door belongs between the median strip and the Ice watch'
print('the Scoreboard carries the door to the End of Season Odds Tracker, shut until that page exists')

# The week on the page. The template still says Week 11, the last page the home computer built, and the build used to
# put the new week in only where it found one of the three weeks before it. That held through Week 14. A Week 15 page
# kept "Week 11" in its header and in the browser's title.
Ht = build.grab(tpl, 'window.HUB')[2]
twelve = lambda pair: [{'roster_id': r, 'matchup_id': pair(r), 'starters': [], 'players': [], 'players_points': {}} for r in range(1, 13)]
for wk in (Ht['week'] + 1, Ht['week'] + 4, Ht['week'] + 6):
    pg = build.render(tpl, Ht, wk, (twelve(lambda r: (r + 1) // 2), [], [], {}, {}), {})[0]
    said = (re.search(r'<title>([^<]*)</title>', pg).group(1), re.search(r'<b class="ttl">Scoreboard</b><em>([^<]*)</em>', pg).group(1))
    assert said == ('Scoreboard, Week %d' % wk, 'Week %d' % wk), 'a page built for Week %d says %s' % (wk, said)
print('the page says the week it was built for, however old the template is')

# The playoff weeks (15, 16 and 17). Sleeper pairs the week's games off two brackets, and in the first and last round
# it leaves four rosters with no game at all. Read plainly that is four games that look alike, with the two owners on
# a bye and two more missing from the page. The bracket rows below are the shape Sleeper returned on 2026-12-11, and
# the same shape as every season from 2023: games 1 and 2 are 4 v 5 and 6 v 3, the 1 and 2 seeds wait in games 3 and 4,
# and the losers bracket mirrors it from the bottom of the table (9 v 8, 7 v 10, with 12th and 11th waiting).
own = {'1': 'Ian', '2': 'Tanner', '3': 'Brad', '4': 'Will', '5': 'Craig', '6': 'Ty', '7': 'Hayden', '8': 'PJ', '9': 'Ethan', '10': 'Sko', '11': 'John T', '12': 'Pelan'}
table = [(1, 20, 6, 1826.80), (2, 18, 8, 1961.14), (3, 16, 10, 1754.92), (11, 15, 11, 1724.28), (7, 15, 11, 1584.62), (6, 13, 13, 1697.08),
         (12, 13, 13, 1678.26), (8, 12, 14, 1630.96), (9, 10, 16, 1588.84), (4, 10, 16, 1543.58), (5, 7, 19, 1583.18), (10, 7, 19, 1448.06)]
records = [{'roster_id': r, 'settings': {'wins': w, 'losses': l, 'ties': 0, 'fpts': int(f), 'fpts_decimal': int(round((f - int(f)) * 100))}} for r, w, l, f in table]
def bracket(a, b, c, d):
    """Sleeper's seven rows for six teams: a v b and c v d in round one, and two more who wait in games 3 and 4."""
    rows = [{'m': 1, 'r': 1, 't1': a, 't2': b, 'w': None, 'l': None}, {'m': 2, 'r': 1, 't1': c, 't2': d, 'w': None, 'l': None},
            {'m': 3, 'r': 2, 't1': None, 't2': None, 't2_from': {'w': 1}, 'w': None, 'l': None}, {'m': 4, 'r': 2, 't1': None, 't2': None, 't2_from': {'w': 2}, 'w': None, 'l': None},
            {'m': 5, 'r': 2, 'p': 5, 't1': None, 't2': None, 't1_from': {'l': 1}, 't2_from': {'l': 2}, 'w': None, 'l': None},
            {'m': 6, 'r': 3, 'p': 1, 't1': None, 't2': None, 't1_from': {'w': 3}, 't2_from': {'w': 4}, 'w': None, 'l': None},
            {'m': 7, 'r': 3, 'p': 3, 't1': None, 't2': None, 't1_from': {'l': 3}, 't2_from': {'l': 4}, 'w': None, 'l': None}]
    return rows, {r['m']: r for r in rows}
def filled(rows, by, done, sleeper_fills=True):
    """The results so far, as (game, winner, loser)."""
    for m, w, l in done:
        by[m]['w'], by[m]['l'] = w, l
        for r in rows:                                  # as Sleeper does once a game is final: the next games get their teams
            for k in ('t1', 't2'):
                f = r.get(k + '_from') or {}
                if sleeper_fills and f.get('w') == m: r[k] = w
                if sleeper_fills and f.get('l') == m: r[k] = l
    return rows
def brackets(done_w=(), done_l=(), sleeper_fills=True):
    wb, wby = bracket(11, 7, 6, 3); wby[3]['t1'], wby[4]['t1'] = 1, 2
    lb, lby = bracket(9, 8, 12, 4); lby[3]['t1'], lby[4]['t1'] = 10, 5
    return filled(wb, wby, done_w, sleeper_fills), filled(lb, lby, done_l, sleeper_fills)
def week(games):
    """The week's matchups as Sleeper returns them: a matchup_id for the rosters that play, none for the rest."""
    mid = {t: i + 1 for i, g in enumerate(games) for t in g}
    return [{'roster_id': r, 'matchup_id': mid.get(r), 'starters': [], 'players': [], 'players_points': {}} for r in range(1, 13)]

wb, lb = brackets()
w15 = week([(7, 11), (3, 6), (8, 9), (4, 12)])
po, order = build.playoffs(15, w15, own, wb, lb, records)
assert (po['r'], po['name'], po['wk']) == (1, 'First round', 15), po
assert order == [[11, 7], [3, 6], [8, 9], [4, 12]], order                         # playoff games first, the better seed on the left
assert po['seed'] == {'Ian': 1, 'Tanner': 2, 'Brad': 3, 'John T': 4, 'Hayden': 5, 'Ty': 6}, po['seed']
assert po['g'] == [{'k': 'po', 'x': 'Winner plays Ian', 'y': ' in the semifinals', 'w': '@ advances', 'z': ' to play Ian'},
                   {'k': 'po', 'x': 'Winner plays Tanner', 'y': ' in the semifinals', 'w': '@ advances', 'z': ' to play Tanner'}, {'k': 'lb'}, {'k': 'lb'}], po['g']
assert po['byes'] == [{'o': 'Ian', 'x': 'Plays John T or Hayden', 'g': 0}, {'o': 'Tanner', 'x': 'Plays Brad or Ty', 'g': 1}] and po['to'] == 'Semifinals', po
assert all(set(order[b['g']]) == set(t for t, o in ((int(k), v) for k, v in own.items()) if o in b['x']) for b in po['byes']), 'a bye points at the wrong game'
assert po['idle'] == ['Craig', 'Sko'], po['idle']                                 # 11th and 12th sit the week out in Sleeper's losers bracket
assert json.loads(json.dumps(po)) == po                                           # it is kept in the page and compared with the next build's
print('first round: the two playoff games lead, with seeds and who waits; the byes and the idle owners are named')

assert build.playoffs(14, w15, own, wb, lb, records) == (None, None)              # a regular week is left alone
assert build.playoffs(15, w15, own, [], [], records) == (None, None)              # no bracket to read
assert build.playoffs(15, week([(1, 2), (3, 4), (5, 6), (7, 8)]), own, wb, lb, records) == (None, None)   # games that are not the bracket's: the plain page
assert build.playoffs(18, week([]), own, wb, lb, records) == (None, None)         # past the last round
swapped = [dict(r, settings=dict(r['settings'], wins=14)) if r['roster_id'] == 11 else r for r in records]
po2, order2 = build.playoffs(15, w15, own, wb, lb, swapped)                       # the table and the bracket disagree on who is 4 and who is 5
assert po2['seed'] == {} and [g['k'] for g in po2['g']] == ['po', 'po', 'lb', 'lb'] and order2 == [[7, 11], [3, 6], [8, 9], [4, 12]], (po2, order2)
print('no seed is printed unless the bracket and the final table agree on all six')

r1w, r1l = [(1, 7, 11), (2, 3, 6)], [(1, 8, 9), (2, 4, 12)]
w16 = week([(1, 7), (2, 3), (6, 11), (8, 10), (4, 5), (9, 12)])
for fills in (True, False):                                                       # before and after Sleeper writes the winners into the next round
    wb, lb = brackets(r1w, r1l, fills)
    po, order = build.playoffs(16, w16, own, wb, lb, records)
    assert (po['r'], po['name']) == (2, 'Semifinals') and order == [[1, 7], [2, 3], [11, 6], [8, 10], [4, 5], [9, 12]], (fills, order)
    assert po['g'][:3] == [{'k': 'po', 'x': 'Winner plays for the jacket', 'w': '@ plays for the jacket'}] * 2 + [{'k': 'pl', 'x': 'Fifth place'}], po['g']
    assert [g['k'] for g in po['g'][3:]] == ['lb'] * 3 and po['byes'] == [] and po['idle'] == [], po
wb, lb = brackets()                                                               # Sleeper has no results in yet but has paired the week
po, order = build.playoffs(16, w16, own, wb, lb, records)
assert order[:2] == [[1, 7], [2, 3]] and [g['k'] for g in po['g']] == ['po', 'po', 'lb', 'lb', 'lb', 'lb'], (order, po['g'])
wb, lb = brackets(r1w + [(3, 1, 7), (4, 3, 2)], r1l + [(3, 10, 8), (4, 5, 4), (5, 9, 12)])
po, order = build.playoffs(17, week([(1, 3), (2, 7), (5, 10), (4, 8)]), own, wb, lb, records)
assert (po['r'], po['name']) == (3, 'Title game') and order == [[1, 3], [2, 7], [5, 10], [4, 8]], order
assert po['g'] == [{'k': 'po', 'x': 'For the jacket', 'w': '@ wins the jacket'}, {'k': 'pl', 'x': 'Third place'}, {'k': 'lb'}, {'k': 'lb'}], po['g']
assert po['byes'] == [] and po['idle'] == ['John T', 'Ty', 'Pelan', 'Ethan'], po['idle']      # the fifth-place pair of each bracket is done
print('semifinals and the title game: what the winner gets, the place games named, nobody on a bye')

# The page itself in a playoff week, as render() draws it from the template with what playoffs() read.
faces = {}
for art in re.findall(r'<article class="fgt" data-i="\d+".*?</article>', tpl, flags=re.S):
    for src, nm in re.findall(r'<img class="ph" src="([^"]+)"[^>]*>.*?<span class="nm"><i>([^<]+)</i>', art, flags=re.S):
        faces[nm] = src
Hp = dict(Ht, owners=own)
blank = lambda ms: (ms, [], [], {}, {})                                           # lineups and nothing else: no schedule, no projections
wb, lb = brackets()
po, order = build.playoffs(15, w15, own, wb, lb, records)
pg, H2 = build.render(tpl, Hp, 15, blank(w15), {}, po, order)
plain, Hplain = build.render(tpl, Hp, 15, blank(w15), {})                         # the same week with no bracket to read
assert '<title>Scoreboard, Week 15</title>' in pg and '<b class="ttl">Scoreboard</b><em class="po">Playoffs</em>' in pg, 'a playoff week does not say so in its header'
assert build.DOOR[1] in pg and build.DOOR[0] not in pg and build.DOOR[0] in plain, 'in a playoff week the gold door is the way to the bracket'
head = '<div class="pohd"><b>Playoffs</b><span>First round</span><i>Week 15</i></div><div class="fights">'
lower = '<div class="pohd low"><span>The other games</span></div><div class="fights low">'
idle = '<p class="idle"><span>No game this week</span><b>Craig</b><b>Sko</b></p>'
marks = [head, '<article class="fgt po" data-i="0"', '<article class="fgt po" data-i="1"', '<div class="bye">', lower,
         '<article class="fgt low" data-i="2"', '<article class="fgt low" data-i="3"', idle + '<div class="soft"></div><section class="wire" id="hubwire">']
assert all(pg.count(m) == 1 for m in marks), [m for m in marks if pg.count(m) != 1]
assert [pg.index(m) for m in marks] == sorted(pg.index(m) for m in marks), 'the playoff games, the byes, the other games and the idle owners are out of order'
assert re.findall(r'<article class="fgt[^"]*" data-i="(\d+)" style="order:(\d+)"', pg) == [(str(i), str(i)) for i in range(4)], 'a card lost its number'
card = lambda i: re.search(r'<article class="fgt[^"]*" data-i="%d".*?</article>' % i, pg, flags=re.S).group(0)
names = lambda h: re.findall(r'<span class="nm"(?: data-sd="(\d+)")?><i>([^<]+)</i>', h)
assert [names(card(i)) for i in range(4)] == [[('4', 'John T'), ('5', 'Hayden')], [('3', 'Brad'), ('6', 'Ty')], [('', 'PJ'), ('', 'Ethan')], [('', 'Will'), ('', 'Pelan')]]
for i, who in ((0, 'Ian'), (1, 'Tanner')):                                        # what the winner gets, across the top of the card
    assert '<div class="stk"><span>Winner plays %s<u> in the semifinals</u></span></div><div class="fh"' % who in card(i), card(i)[:400]
assert 'class="stk"' not in card(2) + card(3) and 'class="plc"' not in pg, 'a game off the road to the title was given a line'
for i, (a, b) in enumerate((('John T', 'Hayden'), ('Brad', 'Ty'), ('PJ', 'Ethan'), ('Will', 'Pelan'))):
    assert re.findall(r'<img class="ph" src="([^"]+)"', card(i)) == [faces[a], faces[b]], 'card %d shows the wrong faces' % i
bye = pg[pg.index('<div class="bye">'):pg.index(lower)]
seat = '<div class="feed %s"><img class="ph" src="%s" alt=""><div class="fb"><span class="nm" data-sd="%d"><i>%s</i></span><b class="sc">Bye</b><small class="pj">%s</small></div></div>'
assert bye == ('<div class="bye"><div class="stk"><span>On a bye<u>, straight to the semifinals</u></span></div><div class="pic">'
               + seat % ('a', faces['Ian'], 1, 'Ian', 'Plays John T or Hayden') + seat % ('b', faces['Tanner'], 2, 'Tanner', 'Plays Brad or Ty') + '</div></div></div>'), bye
body = pg[pg.index(head):pg.index('<div class="soft"></div>')]
assert sorted([o for _, o in names(body)] + re.findall(r'<b>([^<]+)</b>', idle)) == sorted(own.values()), 'an owner is missing from the page or on it twice'
quiet = pg[pg.index(lower):pg.index('<div class="soft"></div>')]                   # last place is settled by the regular season: the lower games say nothing else
assert not re.search(r'\bbib\b|last place|loser|consolation|toilet|playoff|seed', re.sub(r'<[^>]+>', ' ', quiet), flags=re.I), 'the lower games say what they are for'
assert pg.count('<div') - pg.count('</div>') == plain.count('<div') - plain.count('</div>') and pg.count('<span') - pg.count('</span>') == plain.count('<span') - plain.count('</span>'), 'the playoff page opens a box it does not close'
assert H2['po'] == po and build.grab(pg, 'window.HUB')[2]['po'] == po and [(g['a'], g['b']) for g in H2['games']] == [('John T', 'Hayden'), ('Brad', 'Ty'), ('PJ', 'Ethan'), ('Will', 'Pelan')]
print('the first-round page: Playoffs in the header, the two games with seeds and what the winner gets, the byes, the other games set apart, the idle owners named')

# a regular week, and a week whose bracket could not be read, carry none of it
for page_, H_ in ((plain, Hplain), build.render(tpl, dict(Hp, po=po), 14, blank(twelve(lambda r: (r + 1) // 2)), {})):
    body_ = page_[page_.index('<div class="hub" id="hub">'):page_.index('<section class="wire" id="hubwire">')]
    for mark in ('class="pohd', 'class="stk"', 'class="bye"', 'class="idle"', 'class="plc"', 'data-sd="', 'class="fgt po"', 'class="fgt low"', 'class="fights low"'):
        assert mark not in body_, 'a regular week carries %r' % mark
    assert 'po' not in H_ and '"po":' not in page_[:page_.index('</script>', page_.index('window.HUB'))] and '<em class="po">' not in page_ and build.DOOR[0] in page_
assert len(re.findall(r'<article class="fgt" data-i="\d+"', plain)) == 4 and len(Hplain['games']) == 4
# a page whose cards are not in the one box the playoff layout rebuilds keeps its plain run of cards
odd = build.cards(tpl.replace('<div class="fights">', '<div class="fights" data-x="1">'), H2['games'], None, po)
assert 'class="pohd' not in odd[odd.index('<div class="hub" id="hub">'):] and len(re.findall(r'<article class="fgt" data-i="\d+"', odd)) == 4
print('a regular week, and a week whose bracket cannot be read, are drawn the plain way')

# the home page keeps its own plain cards, cut down to the games still on the way to the title: its headline is written from them
hp, Hh = build.render(tpl, Hp, 15, blank(w15), {}, po, order, home=True)           # the template stands in for the home page: the same cards
assert re.findall(r'<article class="fgt" data-i="(\d+)"', hp) == ['0', '1'] and 'class="fgt po"' not in hp and 'class="pohd' not in hp[hp.index('<div class="hub" id="hub">'):]
assert [(g['a'], g['b']) for g in Hh['games']] == [('John T', 'Hayden'), ('Brad', 'Ty')] and Hh['po'] == po and '<em>Week 15</em>' in hp
again, Hh2 = build.render(hp, Hh, 15, blank(w15), {}, po, order, home=True)        # and it is rebuilt in place, build after build
assert re.findall(r'<article class="fgt" data-i="(\d+)"', again) == ['0', '1'] and [(g['a'], g['b']) for g in Hh2['games']] == [('John T', 'Hayden'), ('Brad', 'Ty')]
wide, Hw = build.render(again, Hh2, 16, blank(twelve(lambda r: (r + 1) // 2)), {}, None, None, home=True)   # a later week with no bracket read: every game back
assert len(re.findall(r'<article class="fgt" data-i="\d+"', wide)) == 6 and len(Hw['games']) == 6 and 'po' not in Hw
print('the home page in a playoff week: the playoff games only, in its own plain cards')

# the semifinals and the title game: no byes, a small tab on the place game, four names in the idle line
wb, lb = brackets(r1w, r1l)
po16, order16 = build.playoffs(16, w16, own, wb, lb, records)
p16 = build.render(tpl, Hp, 16, blank(w16), {}, po16, order16)[0]
assert '<div class="pohd"><b>Playoffs</b><span>Semifinals</span><i>Week 16</i></div>' in p16 and 'class="bye"' not in p16 and 'class="idle"' not in p16
assert re.findall(r'<article class="fgt( \w+)" data-i="(\d+)"', p16) == [(' po', '0'), (' po', '1'), (' low', '2'), (' low', '3'), (' low', '4'), (' low', '5')]
assert p16.count('<div class="stk"><span>Winner plays for the jacket<u></u></span></div><div class="fh"') == 2 and p16.count('<div class="plc">Fifth place</div><div class="fh"') == 1
assert '<div class="plc">Fifth place</div>' in re.search(r'<article class="fgt low" data-i="2".*?</article>', p16, flags=re.S).group(0)
wb, lb = brackets(r1w + [(3, 1, 7), (4, 3, 2)], r1l + [(3, 10, 8), (4, 5, 4), (5, 9, 12)])
w17 = week([(1, 3), (2, 7), (5, 10), (4, 8)])
po17, order17 = build.playoffs(17, w17, own, wb, lb, records)
p17 = build.render(tpl, Hp, 17, blank(w17), {}, po17, order17)[0]
assert '<div class="pohd"><b>Playoffs</b><span>Title game</span><i>Week 17</i></div>' in p17 and 'class="bye"' not in p17
assert p17.count('<div class="stk"><span>For the jacket<u></u></span></div><div class="fh"') == 1 and p17.count('<div class="plc">Third place</div><div class="fh"') == 1
assert '<p class="idle"><span>No game this week</span><b>John T</b><b>Ty</b><b>Pelan</b><b>Ethan</b></p>' in p17
assert names(re.search(r'<article class="fgt po" data-i="0".*?</article>', p17, flags=re.S).group(0)) == [('1', 'Ian'), ('3', 'Brad')]
print('the semifinal and title pages: the round in the heading, the place games tabbed, nobody on a bye')

# what the page's own script needs to draw a playoff week, and the rehearsal that holds a page on the scores it was built with
for need in ('var PO=H.po||null;', "if(PO){setH(box,'');return}", "stk:q('.stk span')", "low=!!(pg&&pg.k!=='po')", "pg.w.replace('@',won)",
             "var BYE=[].slice.call(R.querySelectorAll('.bye .pj'));", "setT(BYE[k],w?'Plays '+w:(b.x||''))", 'fx[i].won=won;',
             'if(SIM.seed){applyScores(SEED.sc);ms=SEED.ms;', '.hub .pohd{', '.hub .pohd.low{', '.hub .stk{', '.hub .plc{', '.hub .bye{', '.hub .idle{',
             '.hub .nm[data-sd]:before{content:attr(data-sd)', '.plate em.po{'):
    assert need in tpl, 'the Scoreboard template lost %r, which a playoff week needs' % need
assert tpl.count('<div class="fights">') == 1 and '</article></div><div class="soft"></div>' in tpl, 'the cards are no longer in the one box the playoff layout rebuilds'
print('the template carries the playoff layout, and #sim=seed holds a rehearsal page still')

# the End of Season Odds Tracker page itself (watch.html, the Bib & Bubble Watch until 2026-12-12): the site's bar, the Scoreboard's own photo of every owner, and one model in two places
import re
top = os.path.dirname(os.path.dirname(os.path.abspath(build.__file__)))
watch = open(os.path.join(top, 'watch.html')).read()
assert 'id="sitenav"' in watch and 'class="n-min" href="issues/' in watch, 'the watch page lost the bar across the top'
assert build.SW_TAG in watch, 'the watch page does not register the service worker, so the build would add it and rewrite the page'
assert '<meta name="robots" content="noindex">' in watch, 'the watch page should stay out of search results'
assert '<title>%s</title>' % NAME in watch and '<h1 class="ttl">%s</h1>' % NAME in watch and 'Bib &amp; Bubble' not in watch, 'the page does not carry its own name, or still shows the old one'
assert nav_ver in watch and watch.count('href="watch.html">%s</a>' % NAME) == 2, 'the page\'s own bar is an older one than navbar.py writes'
# The red plate that carried the name came off the top of the page (Tanner, 2026-12-13: "Remove the red banner on the EOSOT page"), and the
# Live badge and the clock that sat on it went with it. The page opens on the line that says the week and the next kickoff, which
# watch/check.js reads; the odds band has a Live badge of its own. The name is in the menu and on the tab, and a screen reader still meets it
for gone in ('class="plate"', '.bbw .plate', 'onair', 'bbwair', 'bbwclk', 'class="mast"', '.bbw .mast', '.bbw .clk'):
    assert gone not in watch, 'the red plate, its Live badge or its clock is back on the watch page: %r' % gone
assert '.bbw .ttl{position:absolute;width:1px;height:1px;' in watch and 'clip:rect(0 0 0 0)' in watch, 'the page\'s heading is drawn again: it is there for a screen reader only'
assert '<h1 class="ttl">%s</h1>\n<div class="ctr"><span id="bbwl"></span><span id="bbwr"></span></div>' % NAME in watch, 'the page no longer opens on the line that says the week and the next kickoff'
assert "D.getElementById('bbwr').textContent=r}\nfunction clock(){[].forEach.call(" in watch, 'head() or clock() still looks for the plate\'s Live badge or clock, and stops the page when it is not there'
for tag in re.findall(r'<img\b[^>]*>', watch):
    assert 'loading=' in tag, 'a picture on the watch page has no loading= and would be rewritten by imgout: %s' % tag[:80]
    assert 'decoding="sync"' in tag, 'a picture on the watch page is not decoding="sync", and Safari can paint it as an empty box: %s' % tag[:80]
feed = {}
for art in re.findall(r'<article class="fgt" data-i="\d+".*?</article>', tpl, flags=re.S):
    for src, nm in re.findall(r'<img class="ph" src="([^"]+)"[^>]*>.*?<span class="nm"><i>([^<]+)</i>', art, flags=re.S):
        feed[nm] = src
photos = json.loads(re.search(r'var PH=(\{[^}]*\});', watch).group(1))
owners = json.load(open(os.path.join(top, 'scoreboard', 'week.json')))['owners'].values()
for o in owners:
    assert photos.get(o) == feed.get(o), 'the watch page and the Scoreboard show different photos of %s' % o
    assert os.path.exists(os.path.join(top, photos[o])), 'the photo of %s is not on the site' % o
ref = open(os.path.join(top, 'scoreboard', 'watch', 'ref.py')).read()
js = re.search(r'var REG=(\d+),SEATS=(\d+),BYES=(\d+),SD=(\d+),WEEK_SD=(\d+),TAU=(\d+),RUNS=(\d+),SEED=(\d+);', watch).groups()
py = (re.search(r'^REG, SEATS, BYES = (\d+), (\d+), (\d+)$', ref, flags=re.M).groups()
      + re.search(r'^SD, WEEK_SD, TAU, RUNS = (\d+)\.0, (\d+)\.0, (\d+)\.0, (\d+)$', ref, flags=re.M).groups()
      + re.search(r'^SEED = (\d+)\b', ref, flags=re.M).groups())
assert js == py, 'the watch page and its Python copy (scoreboard/watch/ref.py) disagree on the model: %s against %s' % (js, py)
# the rehearsal hook takes a folder on this site only: words and hyphens between single slashes, so no leading slash
# (which would name another host), no dots and no scheme
for need in ('function mulberry32(a){', "(/[#&]fx=([\\w\\-]+(?:\\/[\\w\\-]+)*)/.exec(location.hash||'')", 'window.BBW=M', "'scoreboard/week.json'"):
    assert need in watch, 'the watch page lost %r' % need
# the owner cards: the page keeps every count its Python copy keeps, and still has the row of faces and the address that opens a card
for k in re.search(r"^XK = \(([^)]*)\)", ref, flags=re.M).group(1).replace("'", '').replace(' ', '').split(','):
    assert re.search(r'\b%s:I\(' % k, watch), 'the watch page does not keep the count %r that its Python copy keeps' % k
for need in ('id="bbwrail"', 'function person(n){', "window.addEventListener('hashchange'"):
    assert need in watch, 'the watch page lost its owner cards: %r' % need
# the bracket: the tree, and the 1 seed waiting for the winner of 4 v 5 (the shape of Sleeper's own bracket for this league)
for need in ('<div class="tree"><svg viewBox="0 0 100 352"', "tbd('wa','Winner','of 4 v 5')", "tbd('wb','Winner','of 3 v 6')"):
    assert need in watch, 'the watch page lost its bracket: %r' % need
assert '/league/\'+WK.league+\'/rosters' in watch and '/league/\'+WK.league+\'/matchups/' in watch, 'the watch page should read rosters and matchups'
assert not re.search(r"/v1/league/'\+WK\.league(?!\+'/(rosters|matchups/))", watch), 'the watch page must never ask Sleeper for the league file itself'
# the tapes: the bib and the playoff seeds, each man priced as a sportsbook line at the fair price. The
# arithmetic is written twice (line() in the page, line() in ref.py), so the two are held to the same answer for every
# chance from 0.0% to 100.0% here; watch/check.js then compares the two races as the page draws them with ref.py's
import math
# The top of the page (Tanner, 2026-12-12: "you can make the decision. I want the league members to be sending to their other friends
# like holy shit look how cool this is. whatever you think makes this page do that"). The band's own
# heading is gone and the odds open on two sentences, each beside the man's face, that say what is at stake. They read what tape() wrote
# for each card's head (HD), so a sentence and a head cannot name different men. The owner strip is one element: under the odds (.rs)
# while there are odds to show, back on top for an owner's card or a settled season
assert 'om-h' not in watch and '<b>%s</b>' % NAME not in watch and 'Odds Machine' not in watch, \
    'the odds band no longer has a heading of its own'
for need in ('function lede(){', "HD[k]={who:who,sure:o.sure||'',cl:cl,px:hm?hm.px:''};", "'to finish last and wear the bib.'", "'for the '+SEATS+' seed, the last playoff seat.'",
             "' is locked into last place and will wear the bib.'", "' has clinched the '+SEATS+' seed, the last playoff seat.'", "<div class=\"om\">'+lede()+'<div class=\"om-t\">'",
             'function railHome(x){', "<div class=\"rs\">'+tap+'</div>", "BODY.innerHTML=SEL?person(SEL):league();railHome(rx);", "h=M.settled?tap+'<div class=\"cols\">"):
    assert need in watch, 'the watch page lost the top of the odds or the owner strip\'s place under them: %r' % need
assert watch.index("<div class=\"om\">'+lede()") < watch.index("<div class=\"rs\">'+tap+'</div>"), 'the odds go first: the owner strip sits under them'
assert "querySelector('.om-t span')" in open(os.path.join(top, 'scoreboard', 'watch', 'check.js')).read(), 'watch/check.js reads the Live or replay badge where the page now keeps it'
# The last-place card is the bib (Tanner, 2026-12-13: "Convert caddy suit to Bib"). The owner cards and the note already said "the bib",
# so the card, the two sentences at the top, the share picture and the link preview say it too: one name for one thing on the page
assert 'caddy' not in watch.lower() and ".replace(/the bib/g,'the suit')" not in watch, 'the page says caddy suit or the suit somewhere: it is the bib everywhere'
assert '<meta property="og:description" content="Live odds on who wears the bib and who takes each playoff seed.">' in watch, 'the link preview does not say the bib'
# A picture of any card, to text: a share line under each graph, a sheet, and a 1080 by 1350 picture drawn in the reader's browser from
# what the card already holds (SH, and the card's own SVG string read back by DOMParser, so the picture cannot drift from the graph).
# The file goes to the phone's share sheet and nowhere else: the page has no way to post anything
for need in ("shb=who?'<button type=\"button\" class=\"tp-sh\" data-sh=\"'+k+'\">'", "f+'</div>'+shb+'<div class=\"tp-lg\">'", 'var QW=1080,QH=1350,', 'function qGraph(c,sp,ims,x0,y0,k){',
             "new DOMParser().parseFromString(", 'function drawOdds(k){', 'function shrOpen(k,from){', "cv.toBlob(done,'image/jpeg',.92)", 'navigator.share({files:[shrF]})',
             "go.textContent='Save the picture'", "if(b)shrOpen(b.getAttribute('data-sh'),b)", "'bloodsweatandminibeers.com/watch.html'", '.bbw .tp-sh{', '.bbw .shr{'):
    assert need in watch, 'the watch page lost its share pictures: %r' % need
for never in ('sendBeacon', 'FormData', 'XMLHttpRequest', "method:'POST'", 'method:"POST"'):
    assert never not in watch, 'the watch page uploads nothing, and now holds %r' % never
assert watch.count('fetch(') == 2, 'the watch page reads its feeds in two places and nowhere else; a share picture is never sent anywhere'
# The link preview: what a phone shows when someone texts the address. The picture sits at the top of the site, never under img/, which
# the watch lays back from its own snapshot when a push collides (OWN in live.py). It is 1200 by 630 and carries no odds
for need in ('<meta property="og:title" content="%s">' % NAME, '<meta property="og:image" content="https://bloodsweatandminibeers.com/odds-preview.jpg">',
             '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">', '<meta name="twitter:card" content="summary_large_image">',
             '<meta property="og:url" content="https://bloodsweatandminibeers.com/watch.html">'):
    assert need in watch, 'the watch page lost its link preview: %r' % need
def jpeg_size(p):
    b = open(p, 'rb').read()
    assert b[:2] == b'\xff\xd8', 'not a JPEG: %s' % p
    i = 2
    while i < len(b) - 9:
        assert b[i] == 0xFF, 'lost the JPEG markers in %s' % p
        m = b[i + 1]
        if m in (0xC0, 0xC1, 0xC2):
            return (b[i + 7] << 8 | b[i + 8], b[i + 5] << 8 | b[i + 6])
        i += 2 + (b[i + 2] << 8 | b[i + 3])
    raise AssertionError('no size in %s' % p)
assert jpeg_size(os.path.join(top, 'odds-preview.jpg')) == (1200, 630), 'the link preview picture is 1200 by 630, at the top of the site'
assert 'odds-preview.jpg' not in ''.join(open(os.path.join(top, 'scoreboard', f)).read() for f in ('live.py', 'build.py')), 'nothing in the build makes or moves the link preview picture'
for need in ('function suit(shown){', 'function seatNote(shown){', "return tape('suit','The bib','odds to wear it','bib',out,'',{open:true,sure:M.sure[N-1]})}",
             'function tape(cls,title,sub,k,rows,ft,o){', 'function moved(k,men,R){', 'function lull(k,men,now,all){', "BODY.querySelectorAll('[data-k]')"):
    assert need in watch, 'the watch page lost its tapes: %r' % need
# a card for every playoff seed (the last of them is the last playoff seat, and says so under its graph), a head on every card that says Favorite or Settled and names the man, and two buttons
# that open or shut them all. The page and its Python copy price the same number of seeds, and the recorder writes them under the
# keys the page reads (s1 is the 1 seed)
for need in ('function seedCard(j,shown,fv){', 'function favs(){', "who=o.sure||o.fav||(men[0]?men[0].n:''),", "' seed is the next man, '+fav+'.'", "t=['The '+SEATS+' seed is the last playoff seat.']", "'Chance of getting in: '", "{open:last,sure:sure,", 'function seedSay(j,rows){', 'function saySeed(f,j){', "return tape('sd','The '+(j+1)+' seed','odds to finish '+ord(j+1),k,",
             "'<em>'+(o.sure?'Settled':cl?'Called':'Favorite')+'</em>'", '<details class="tp \'+cls+\'" data-c="\'+key+\'"', "if(!M.settled){su=suit(shown);var FV=favs();for(var sj=0;sj<SLOTS;sj++){if(sj<Math.ceil(SLOTS/2))sda+=seedCard(sj,shown,FV);else sdb+=seedCard(sj,shown,FV)}}",
             '<button type="button" data-all="1">Expand all</button><button type="button" data-all="0">Collapse all</button>', "BODY.querySelectorAll('details.tp')",
             "all=readings().filter(function(r){return r[k]})", "p[n]['s'+(j+1)]=100*now.sd[j*N+i]/RUNS"):
    assert need in watch, 'the watch page lost its seed cards, their heads or the two buttons: %r' % need
assert 'var SLOTS=SEATS;' in watch and re.search(r'^SLOTS = SEATS  #', ref, flags=re.M), 'the page and its Python copy no longer price the same seeds'
# No man is the favorite for two seeds. The rule is written twice (favs() in the page, favorites() in ref.py; watch/check.js holds the
# two to the same heads on every rehearsal). Here the Python copy is held to the rule itself
fv_ns = {}
exec(re.search(r'^def favorites\(sure, order, chance, slots\):\n(?:    .*\n)+', ref, flags=re.M).group(0), fv_ns)
def favs_of(table, order, sure=None):
    slots = len(next(iter(table.values())))
    return fv_ns['favorites'](sure or [None] * slots, order, lambda j, n: table.get(n, [0] * slots)[j], slots)
# the night he asked: John T a hair ahead of Hayden for the 4 seed and for the 5. John T is the 4's, and the 5's is the next man
night = {'Ian': [90.8, 9.2, 0, 0, 0, 0], 'Tanner': [9.2, 90.8, 0, 0, 0, 0], 'Brad': [0, 0, 82.2, 13.9, 3.9, 0], 'Hayden': [0, 0, 8.4, 39.2, 34.7, 16.2],
         'John T': [0, 0, 9.4, 41.2, 37.6, 11.2], 'Pelan': [0, 0, 0, 4.6, 19.9, 42.7], 'Ty': [0, 0, 0, 1.0, 3.9, 20.6], 'PJ': [0, 0, 0, 0, 0, 9.3]}
got = favs_of(night, ['Ian', 'Tanner', 'Brad', 'Hayden', 'John T', 'Pelan', 'Ty', 'PJ'])
assert got == ['Ian', 'Tanner', 'Brad', 'John T', 'Hayden', 'Pelan'], got
# a man a hair ahead for one seed and well ahead for the next is named for the one where his odds are shorter
assert favs_of({'A': [36.0, 44.0], 'B': [35.9, 30.0], 'C': [28.1, 26.0]}, ['A', 'B', 'C']) == ['B', 'A']
# a settled seed is its man's, and he is nobody else's favorite
assert favs_of({'A': [100, 0, 0], 'B': [0, 55, 45], 'C': [0, 45, 55]}, ['A', 'B', 'C'], ['A', None, None]) == ['A', 'B', 'C']
# a dead tie goes to the higher seed, then to the man higher in the standings, and nobody under 1 play in 200 is called
assert favs_of({'A': [50, 50], 'B': [50, 50]}, ['A', 'B']) == ['A', 'B']
assert favs_of({'A': [99.8, 0.2], 'B': [0.2, 99.8]}, ['A', 'B']) == ['A', 'B']
# no seed is left with nobody. C finishes 1st or nowhere: A is 1st or 2nd, B is 2nd or 3rd. Shortest odds first with no look ahead
# gives the 1 seed to A and the 3 seed to B, and the 2 seed, whose only men are A and B, to no one. The look ahead gives the 3 to D
assert favs_of({'A': [50, 48, 0], 'B': [0, 48, 50], 'C': [50, 0, 0], 'D': [0, 0, 50]}, ['A', 'B', 'C', 'D']) == ['A', 'B', 'D']
# and if the seeds cannot all be given a man, a seed says so (None) instead of naming a man twice
assert favs_of({'A': [60, 40], 'B': [0.4, 0.3]}, ['A', 'B']) == ['A', None]
for table, order in ((night, ['Ian', 'Tanner', 'Brad', 'Hayden', 'John T', 'Pelan', 'Ty', 'PJ']), ({'A': [36.0, 44.0], 'B': [35.9, 30.0], 'C': [28.1, 26.0]}, ['A', 'B', 'C']),
                     ({'A': [50, 48, 0], 'B': [0, 48, 50], 'C': [50, 0, 0], 'D': [0, 0, 50]}, ['A', 'B', 'C', 'D'])):
    f = favs_of(table, order)
    assert None not in f and len(f) == len(set(f)), 'a man is the favorite for two seeds, or a seed has nobody: %r' % f
assert "fav = favorites(sure, order, lambda j, n: sdp(now, j, n), SLOTS)" in ref and "board['bump'] = bump" in ref, 'ref.py no longer names the favorites by the rule'
assert "bad.push('two cards name '" in open(os.path.join(top, 'scoreboard', 'watch', 'check.js')).read(), 'check.js no longer looks for a man on two cards'
assert 'No man is the favorite for two seeds: ' in watch, 'the note under the page no longer says how a favorite is named'
print('no man is the favorite for two seeds')
assert "'seat'" not in watch and "board['seat']" not in ref and "'hunt': [[n, said(pct(now, 'po', n))] for n in hunt]" in ref, 'the last playoff seat is the 6 seed: it has no card or board of its own'
# what the tapes read: the readings the cloud watch writes down (tape.py) and the Rundown, both files of this site,
# and nothing else. The page still asks for six things in all, through one fetch
assert "tape:function(){return (FX||'scoreboard')+'/tape.json'},wire:function(){return (FX||'scoreboard')+'/wire.json'}" in watch, 'the tapes no longer read scoreboard/tape.json and scoreboard/wire.json'
assert sorted(set(re.findall(r'\bU\.(\w+)\(', watch))) == ['ms', 'rosters', 'scores', 'tape', 'week', 'wire'], 'the watch page asks for something this test does not know'
own = max(re.findall(r'<script>(.*?)</script>', watch, flags=re.S), key=len)      # the page's own script; the bar across the top has one of its own
assert len(re.findall(r'\bfetch\(', own)) == 1 and 'XMLHttpRequest' not in watch, 'the watch page has a second way of asking for things'
# the page and the recorder agree on the shape of a reading: counts by owner out of "n" runs, and the stamps of the Rundown items
tape_py = open(os.path.join(top, 'scoreboard', 'tape.py')).read()
assert "write_json(self.path, {'v': V, 'week': self.week, 'n': self.n, 'r': self.r})" in tape_py and "rd = {'t': j['t'], 'bib': " in tape_py and "rd['ev'] = j['ev']" in tape_py, 'tape.py writes a reading this test does not know'
assert "rd['s%d' % (i + 1)] = {k: int(v) for k, v in c.items() if v}" in tape_py and "'sd': q['sd']}" in ref, 'the recorder no longer writes the seeds as s1, s2 and so on'
assert "'po'" not in tape_py and 'V = 3 ' in tape_py, 'a reading is last places and the six seeds, in the shape numbered 3'
for need in ("function rv(r,k,n){return 100*((r[k]||{})[n]||0)/TP.n}", "TP&&TP.week===M.week&&TP.n>0&&TP.r&&TP.r.length", "WR.ev.forEach(function(e){if(e&&e.t)by[e.t]=e})", "r.ev.map(function(t){return by[t]})",
             "tape('suit','The bib','odds to wear it','bib'", "tape('sd','The '+(j+1)+' seed','odds to finish '+ord(j+1),k,"):
    assert need in watch, 'the watch page no longer reads a reading the way tape.py writes it: %r' % need
live_py = open(os.path.join(top, 'scoreboard', 'live.py')).read()
assert "tape.Tape(HERE + 'tape.json', W['week'], get) if tape and W['week'] <= tape.REG else None" in live_py, 'the watch no longer keeps the tape, or keeps it into the playoffs'
# which Rundown items the page will lay a price move on: scores only, each a kind the engine really writes, and never
# an Ice item, which changes no score
moves = [x.split(':')[0] for x in re.search(r"var MOVES=\{([^}]*)\};", watch).group(1).split(',')]
written = set(re.findall(r"\badd\('(\w+)'", open(os.path.join(top, 'scoreboard', 'engine.py')).read()))
assert {'td', 'lead', 'swing'} <= set(moves) <= written, 'the tapes credit a kind of Rundown item the engine does not write: %r' % sorted(set(moves) - written)
assert not set(moves) & {'watch', 'warning', 'confirmed', 'averted', 'injury'}, 'an Ice item moves no price'
assert "if(!r.ev||r.t-(b.u||b.t)>12e4)continue" in watch and "last['u'] = j['t']" in tape_py, 'the tapes no longer tell a fresh reading from a stale one'
m = re.search(r"function line\(p\)\{var f=Math\.min\(([\d.]+),Math\.max\(([\d.]+),p\)\)/100,fav=f>=\.5,v=fav\?100\*f/\(1-f\):100\*\(1-f\)/f,"
              r"st=v<(\d+)\?(\d+):v<(\d+)\?(\d+):v<(\d+)\?(\d+):(\d+);v=Math\.round\(v/st\)\*st;return v<=100\?'EVEN':\(fav\?'\u2212':'\+'\)\+v\}", watch)
assert m, 'the watch page\'s line() is not the one this test knows: change it here and in scoreboard/watch/ref.py together'
top_, bot_, a1, s1, a2, s2, a3, s3, s4 = [float(x) for x in m.groups()]
def jsline(p):
    f = min(top_, max(bot_, p)) / 100; fav = f >= .5
    v = 100 * f / (1 - f) if fav else 100 * (1 - f) / f
    st = s1 if v < a1 else s2 if v < a2 else s3 if v < a3 else s4
    v = int(math.floor(v / st + .5) * st)
    return 'EVEN' if v <= 100 else ('\u2212' if fav else '+') + str(v)
ns = {'math': math}
exec(re.search(r'^def line\(p\):\n(?:    .*\n)+', ref, flags=re.M).group(0), ns)
for i in range(1001):
    assert jsline(i / 10.0) == ns['line'](i / 10.0), 'the page and ref.py price %.1f%% differently: %s against %s' % (i / 10.0, jsline(i / 10.0), ns['line'](i / 10.0))
assert [ns['line'](x) for x in (75, 25, 76.49, 50, 100, 0)] == ['\u2212300', '+300', '\u2212325', 'EVEN', '\u221219900', '+19900'], 'line() changed its answers'
assert '75% is \\u2212300 and 25% is +300' in watch, 'the example in the page\'s own note is not what line() gives'
assert "'board': board" in ref and "R.board" in open(os.path.join(top, 'scoreboard', 'watch', 'check.js')).read(), 'the boards are no longer compared with the Python copy'
# ---- the week, replayed when no game is on (Tanner, 2026-12-12: "when this page isn't live I want it to show the odds throughout the
# week as a slow animation"). Live tracking is today's graph, as it was; the replay is only what shows between game days
for need in ('function gameSets(){', 'function onAir(now){', 'function wkMode(now){', 'function gameDays(now,all){', 'function weekAxis(days,now,L,pw){',
             'function wkDraw(D,c,p){',
             'R=all.filter(function(r){return r.t<=now&&(wk||(sameDay(r.t,now)&&r.t>=kd-6e4))})',       # live tracking still draws today's readings only, and only from kickoff on
             '/* now is always under the pens.',                                          # and its own branch is still there
             "window.matchMedia('(prefers-reduced-motion: reduce)')",                    # no motion for a reader who asked for less
             "function wkMoves(){var f=rpf();return f==='play'||(RPOK&&!f&&!FX)}",       # a rehearsal folder stands still
             "if(!RPQ)RPT=Date.now()+4000"):                                             # the page opens on the odds as they stand
    assert need in watch, 'the week replay lost %r' % need
assert watch.count('requestAnimationFrame(wkLoop)') == 2, 'the replay has one loop: started in wkStart(), kept going in wkLoop()'
assert "board['mode'] =" in ref and "bad.push('mode: page '" in open(os.path.join(top, 'scoreboard', 'watch', 'check.js')).read(), 'the live-or-replay rule is no longer checked against its Python copy'
print('the week replay is on the page, and the rule for when it shows is in ref.py and check.js')
# ---- Thursday of Week 14, 2026: played before the recorder went live, worked out afterwards from the play-by-play and carried in the
# page in tape.json's shape. The page puts it in front of the recorder's readings for that week of that season and no other
m = re.search(r'\nvar PAST=(\{.*?\});\n', watch)
assert m, 'the watch page lost the readings for the Thursday the recorder missed'
PAST = json.loads(m.group(1))
assert (PAST['v'], PAST['season'], PAST['week'], PAST['n']) == (3, '2026', 14, 20000), 'the Thursday readings are not in the tape\'s shape'
KICK = 1796951700000                                                                 # Thursday 2026-12-10, 7:15 PM Central
assert PAST['r'][0]['t'] == KICK, 'the first Thursday reading is the kickoff: the week graph takes its opening odds from it'
assert all(a['t'] < b['t'] for a, b in zip(PAST['r'], PAST['r'][1:])) and PAST['r'][-1]['t'] < KICK + 4 * 3600 * 1000, 'the Thursday readings are out of order or run past the night'
for r in PAST['r']:
    for k in ('bib', 's1', 's2', 's3', 's4', 's5', 's6'):
        assert sum(r[k].values()) == PAST['n'], 'a Thursday reading does not add up to the model\'s runs: %s at %d' % (k, r['t'])
assert sum(1 for r in PAST['r'] if r.get('ev')) >= 5, 'the Thursday readings lost the Rundown items they hang on'
for need in ('function pastOn(){var r=PAST.r;return !!WK&&WK.season===PAST.season&&WK.week===PAST.week&&WK.built>r[r.length-1].t}', 'function past(j){var p=PAST;if(!pastOn())return j;',
             'if(j&&j.r)TP=past(j)', 'WK=j;if(!TP)TP=past(null);dirty=true',               # with the recorder\'s file, and before it exists
             'if(j.week===p.week&&j.n===p.n)',                                             # counts out of another number of runs do not share a tape
             "pastOn()?' Thursday night\\u2019s odds were worked out afterwards from the game\\u2019s play-by-play.'"):
    assert need in watch, 'the Thursday readings are not wired in: %r' % need
assert "(stir?' moved these odds, and they ended where they started.':' did not move these odds.')" in watch, 'a day that moved the odds and brought them back reads as a day that did not move them'
# A reading from before its own day's first kickoff is no part of that day's games. The recorder takes one whenever the Rundown reports
# something, and on Sunday 2026-12-13 that was 8:43 AM: the page then said "Today's games were the last thing to move the odds" three hours
# before kickoff, and live tracking would have drawn the afternoon from 8:43. Live tracking starts its paper at kickoff, and the quiet line
# measures such a reading from the last one of an earlier day and says what did move the odds
for need in ('function kick0(t){', 'kd=kick0(now),R=all.filter(', 'var k0=kd;',
             "var kf=lt?kick0(lt):0,pre=!!kf&&lt<kf-6e4,bf=pre?old.filter(function(r){return !sameDay(r.t,lt)}):[];if(bf.length)open=bf[bf.length-1];",
             "'Lineup and projection changes moved the odds before '", "'Nothing has moved these odds since '"):
    assert need in watch, 'a reading from before kickoff counts as part of the day\'s games again: %r' % need
# Live tracking leaves the readings from before kickoff off its paper, so the list under a graph had no row for what moved the odds
# before the games. On Sunday 2026-12-13 the bib went from -340 to -570 before kickoff and its card said nothing (Tanner, 12:25 PM: "The
# only card not saying anything about the 'why' is the bib"). A row under the kickoff row now says it, measured as the quiet line measures it
for need in ('function preRow(k,men,r0,all){var bf=all.filter(function(r){return r.t<r0.t&&!sameDay(r.t,r0.t)})',
             "(k0&&R[0].t>=k0-6e4&&R[0].t-k0<6e5?preRow(k,men,R[0],all):'')",
             "<p>Lineup and projection changes moved the odds before today\u2019s '+(cnt>1?'games':'game')+'.</p>"):
    assert need in watch, 'live tracking no longer says what moved the odds before kickoff: %r' % need
# A race is called at a fixed rate (Tanner, Sunday 2026-12-13: "Let's get a rate and stick to it"): 99.5%, where the odds stop, and the
# call holds until the man falls under 95%. Settled stays what it was, arithmetic
for need in ('var CALL=99.5,HOLD=95;', 'function called(k,n,v,all,now){return v>=CALL||(v>=HOLD&&all.some(function(r){return r.t<=now&&rv(r,k,n)>=CALL}))}',
             "(o.sure?'Settled':cl?'Called':'Favorite')", "' is called to finish last and wear the bib.'",
             'A race is called once one man\\u2019s odds reach 99.5%'):
    assert need in watch, 'a race is no longer called at the fixed rate: %r' % need
# ---- and what that night did to each race, a sentence a card (Tanner, 2026-12-12: "since we know what moved the Thursday odds in
# general can we state that in each card"). The sentences are in PAST.why. Their numbers were checked against the model's own runs
# when they were written (the README says how); what can be held here is their shape and that they name owners the readings know
RACERS = set(o for r in PAST['r'] for k in ('bib', 's1', 's2', 's3', 's4', 's5', 's6') for o in r[k])
WHY = PAST.get('why') or {}
assert sorted(WHY) == ['bib', 's1', 's2', 's3', 's4', 's5', 's6'], 'a card has no sentence for that Thursday, or there is one for no card'
for k, t in WHY.items():
    assert 60 < len(t) < 240 and t.endswith('.') and not re.search(r'[\u2014\u2013<>&]|undefined|NaN', t), 'the Thursday sentence for %s is not a plain sentence: %r' % (k, t)
    for m in re.finditer(r'scored ([\d.]+)(?: points)? for ([A-Z][A-Za-z ]*?), ([\d.]+) (under|over)', t):
        assert m.group(2) in RACERS, 'the Thursday sentence for %s names an owner the readings do not: %s' % (k, m.group(2))
for need in ('function pastIn(){var r=readings();return pastOn()&&!!PAST.why&&r.length>0&&r[0].t===PAST.r[0].t}',
             "else if(pastIn()&&pastDay(lt)&&PAST.why[k])say=PAST.why[k]+(nx?' The next kickoff is '",      # the quiet line, while that night is the last thing on the tape
             "h+=wk?pastRow(k,men,now,all)+'<div class=\"tp-mv k0\"><time>'",                              # a line of its own once a later game day is on it
             "if(!pastIn()||!PAST.why[k]||!lt||pastDay(lt)||(z.u||z.t)>now)return '';",                     # never both at once
             "pv=function(r,n){return 100*((r[k]||{})[n]||0)/PAST.n}"):                                      # that night's own odds, out of its own runs
    assert need in watch, 'the Thursday sentences are not wired in: %r' % need
print('each card says what that Thursday did to its race: %d sentences' % len(WHY))
print('Thursday of Week 14 is on the page: %d readings worked out afterwards, in front of the recorder\'s own' % len(PAST['r']))
print('the watch page carries the bar, the Scoreboard\'s photos, the owner cards, the tapes and the same model as its Python copy')
print('\nall build checks passed')
