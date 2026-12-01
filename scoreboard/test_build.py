"""Checks what the cloud build puts back on pages the home computer rebuilds.  python3 scoreboard/test_build.py"""
import json, os, sys, tempfile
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
        print('links point at the cloud pages and the newest issue')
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
want = ('tds', 'tdpts', 'td_kinds', 'kinds_of')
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
print('\nall build checks passed')
