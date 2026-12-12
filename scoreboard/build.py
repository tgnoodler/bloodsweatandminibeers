#!/usr/bin/env python3
"""Builds the cloud Scoreboard for the week.

The Scoreboard is owned here. scoreboard/template.html is the page as the home computer last built it (it no longer
builds one); this makes scoreboard.html from it: the same page, with

  - this week's matchups, lineups, projections and kickoff times, rebuilt from Sleeper
  - the Rundown read from scoreboard/wire.json and the Ice count from scoreboard/status.json, both written by
    the live engine (scoreboard/live.py), not from the home computer's wire.json and radar_status.json

The page moves to the new week 12 hours before its first kickoff. Until then it stays on last week's final.
The home page's scoreboard is kept in step the same way, in place. Every Scoreboard link on the site except the ones
on sunday.html and radar.html, which the regular build keeps rewriting, points at scoreboard.html, and sw.js sends
anyone who lands on the old address there.

The home computer still rebuilds the home page (index.html) and the Front Office from scratch when a week ends.
Every run here puts its own pieces back on whatever it finds: the scoreboard, the links, the week in the labels, and
any issue of the newsletter that was published from the cloud (scoreboard/issues.json), which the home computer
does not know about. The Scoreboard week job runs straight after any push that changes those two pages.

Run from the repo root:  python3 scoreboard/build.py [--force]
"""
import glob, html, json, math, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sleeper import get, now_ms, phi, read_json, write_json, SD
import report as weekly
import radar

LEAD_MS = 12 * 3600 * 1000      # move to the new week this long before its first kickoff
BUILD = 11                      # bump to make the job rebuild pages it built earlier
PO_START = 15                   # the league's first playoff week. Its own setting, kept here because the league file is never read
PO_NAMES = ('Title game', 'Semifinals', 'First round')      # the rounds, counted back from the last
HERE = 'scoreboard/'
PROJ = '/projections/nfl/%s/%d?season_type=regular&position[]=QB&position[]=RB&position[]=WR&position[]=TE&position[]=K&position[]=DEF'
SW_TAG = "<script>if('serviceWorker' in navigator){navigator.serviceWorker.register('/sw.js').catch(function(){})}</script>"
POLL_OLD = ("if(n>=due.w&&!busy.w){busy.w=1;due.w=n+45000;get(pre+'wire.json',gotWire).then(function(){busy.w=0})}",
            "if(n>=due.w&&!busy.w){busy.w=1;due.w=n+(live?60000:300000);tdFeed().then(function(){busy.w=0})}")
POLL_NEW = "if(n>=due.w&&!busy.w){busy.w=1;due.w=n+(live?20000:60000);get(pre+'scoreboard/wire.json',gotWire).then(function(){busy.w=0})}"


def grab(s, name):
    """Find `name={...}` in the page and return (start, end, parsed object)."""
    i = s.find(name + '=')
    if i < 0:
        return None
    j = s.find('{', i)
    depth, ins, esc = 0, False, False
    for k in range(j, len(s)):
        c = s[k]
        if ins:
            if esc: esc = False
            elif c == '\\': esc = True
            elif c == '"': ins = False
        elif c == '"': ins = True
        elif c == '{': depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                return j, k + 1, json.loads(s[j:k + 1])
    return None


def read(path):
    try:
        return open(path).read()
    except FileNotFoundError:
        return ''


def pairs(ms):
    out = {}
    for t in ms:
        if t.get('matchup_id') is not None:
            out.setdefault(t['matchup_id'], []).append(t['roster_id'])
    return [sorted(p) for p in out.values() if len(p) == 2]


def standing(rosters):
    """Every roster's place in the final table: record first, then points. Sleeper keeps a roster's record to the
    regular season (the 2023, 2024 and 2025 leagues still read 14 games each), so this holds through the bracket."""
    def key(r):
        s = r.get('settings') or {}
        w, l, t = s.get('wins') or 0, s.get('losses') or 0, s.get('ties') or 0
        return (-(w + .5 * t) / max(1, w + l + t), -((s.get('fpts') or 0) + (s.get('fpts_decimal') or 0) / 100.0), r.get('roster_id'))
    return {r['roster_id']: i + 1 for i, r in enumerate(sorted(rosters or [], key=key))}


def bracket_seeds(wb):
    """The six seeds as Sleeper lays this league's bracket out: games 1 and 2 are 4 v 5 and 6 v 3, and the 1 and 2
    seeds wait in games 3 and 4 for the winners. The same every season from 2023. {} for any other shape."""
    by = {r.get('m'): r for r in wb}
    fixed = lambda r: [r[k] for k in ('t1', 't2') if r.get(k) and not r.get(k + '_from')]
    feeds = lambda r: [f for f in (r.get('t1_from'), r.get('t2_from')) if f]
    try:
        a, b, c, d = by[1], by[2], by[3], by[4]
        if (a['r'], b['r'], c['r'], d['r']) != (1, 1, 2, 2) or feeds(a) or feeds(b) or feeds(c) != [{'w': 1}] or feeds(d) != [{'w': 2}]:
            return {}
        if len(fixed(c)) != 1 or len(fixed(d)) != 1 or not all((a.get('t1'), a.get('t2'), b.get('t1'), b.get('t2'))):
            return {}
        out = {fixed(c)[0]: 1, fixed(d)[0]: 2, b['t2']: 3, a['t1']: 4, a['t2']: 5, b['t1']: 6}
        return out if len(out) == 6 else {}
    except (KeyError, TypeError):
        return {}


def playoffs(week, ms, own, wb, lb, rosters):
    """A playoff week, read off Sleeper's two brackets (never the league file).

    Returns (po, order). `order` is the week's pairs as the page draws them: the games still on the way to the title
    first, then the place games of the winners bracket, then the rest, with the better seed on the left where both
    sides have one. `po` is what the page says about them: the round, the six seeds, a line for each game in that
    order, the owners on a bye with who they wait for (and which game on the page decides it), and the owners with
    no game at all.

    (None, None) in a regular week, and whenever the week's games are not the ones the bracket calls for: the page is
    then drawn the plain way, which says less but nothing wrong."""
    if week < PO_START or not wb:
        return None, None
    rnd, last = week - PO_START + 1, max(r['r'] for r in wb)
    if rnd > last:
        return None, None
    rname = lambda r: PO_NAMES[last - r] if last - r < len(PO_NAMES) else 'Round %d' % r

    def teams(rows):
        """Each game's two rosters: named in its row, or the winner or loser of the game that feeds the slot."""
        by, out = {r['m']: r for r in rows}, {}
        for r in rows:
            two = []
            for k in ('t1', 't2'):
                t, f = r.get(k), r.get(k + '_from') or {}
                for res in ('w', 'l'):
                    t = t or (by.get(f.get(res)) or {}).get(res)
                two.append(t)
            out[r['m']] = two
        return out

    week_pairs = sorted(pairs(ms))
    found = {}                                          # a pair of the week -> (which bracket, its row there)
    for which, rows in (('w', wb), ('l', lb or [])):
        tm, now = teams(rows), [r for r in rows if r['r'] == rnd]
        for full in (True, False):                      # both rosters named; then, where Sleeper has not written the
            for r in now:                               # other one in yet, the one it has
                if any(v[1] is r for v in found.values()):
                    continue
                known = [t for t in tm[r['m']] if t]
                for p in week_pairs:
                    if tuple(p) not in found and (set(known) == set(p) if full else len(known) == 1 and known[0] in p):
                        found[tuple(p)] = (which, r)
                        break
    wt = teams(wb)
    on_the_way = lambda r: r.get('p') in (None, 1) and not any('l' in f for f in (r.get('t1_from') or {}, r.get('t2_from') or {}))
    live = [(p, r) for p, (which, r) in found.items() if which == 'w' and on_the_way(r)]
    if len(live) != len([r for r in wb if r['r'] == rnd and on_the_way(r)]):
        return None, None                               # a playoff game the week does not have, or the other way round

    place = standing(rosters)
    seed = bracket_seeds(wb)
    if not seed or any(place.get(t) != n for t, n in seed.items()):
        seed = {}                                       # the bracket and the final table have to agree before a seed is printed
    name = lambda t: own[str(t)]
    side = lambda p: sorted(p, key=lambda t: seed[t]) if all(t in seed for t in p) else sorted(p)

    order, g, slot = [], [], {}
    for p, r in sorted(live, key=lambda x: x[1]['m']):
        slot[r['m']] = len(order)                       # where this game sits on the page
        nxt = next((n for n in wb if {'w': r['m']} in (n.get('t1_from'), n.get('t2_from'))), None)
        if r.get('p') == 1:
            line = {'k': 'po', 'x': 'For the jacket', 'w': '@ wins the jacket'}
        elif nxt and nxt.get('p') == 1:
            line = {'k': 'po', 'x': 'Winner plays for the jacket', 'w': '@ plays for the jacket'}
        elif nxt:
            ahead, to = [t for t in wt[nxt['m']] if t and t not in p], rname(nxt['r']).lower()
            line = ({'k': 'po', 'x': 'Winner plays %s' % name(ahead[0]), 'y': ' in the %s' % to, 'w': '@ advances', 'z': ' to play %s' % name(ahead[0])}
                    if len(ahead) == 1 else {'k': 'po', 'x': 'Winner goes to the %s' % to, 'w': '@ advances', 'z': ' to the %s' % to})
        else:
            line = {'k': 'po'}
        order.append(side(p)); g.append(line)
    spot = {3: 'Third place', 5: 'Fifth place', 7: 'Seventh place'}
    rest = [(p, found.get(tuple(p))) for p in week_pairs if tuple(p) not in {q for q, _ in live}]
    rank = lambda x: (0, x[1][1]['m']) if x[1] and x[1][0] == 'w' else (1, x[1][1]['m']) if x[1] else (2, 0)
    for p, hit in sorted(rest, key=rank):               # sorted() keeps the pairs nobody claimed in their own order
        order.append(side(p))
        g.append({'k': 'pl', 'x': spot[hit[1]['p']]} if hit and hit[0] == 'w' and hit[1].get('p') in spot else {'k': 'lb'})

    playing = {t for p in week_pairs for t in p}
    byes, to = [], ''
    for r in sorted(wb, key=lambda r: r['m']):
        if r['r'] <= rnd or not on_the_way(r):
            continue
        for k, k2 in (('t1', 't2'), ('t2', 't1')):
            t = r.get(k)
            if t and not r.get(k + '_from') and t not in playing:
                feeder = (r.get(k2 + '_from') or {}).get('w')
                two = side([x for x in (wt.get(feeder) or []) if x])
                bye = {'o': name(t), 'x': ('Plays %s or %s' % (name(two[0]), name(two[1]))) if len(two) == 2 else ''}
                if feeder in slot:
                    bye['g'] = slot[feeder]             # once that game is final the page names its winner instead
                byes.append((seed.get(t, 99), r['m'], bye))
                to = to or rname(r['r'])
    waiting = {b[2]['o'] for b in byes}
    idle = sorted((t['roster_id'] for t in ms if t['roster_id'] not in playing and name(t['roster_id']) not in waiting), key=lambda t: place.get(t, 99))
    po = {'r': rnd, 'wk': week, 'name': rname(rnd), 'seed': {name(t): n for t, n in seed.items()}, 'g': g,
          'byes': [b[2] for b in sorted(byes, key=lambda b: b[:2])], 'to': to, 'idle': [name(t) for t in idle]}
    return json.loads(json.dumps(po)), [list(p) for p in order]


def week_data(H, week, ms, sc, sc_next, players_db, proj, po=None, order=None, only_po=False):
    """The week's data in the shape the Scoreboard page carries it. In a playoff week `po` and `order` are what
    playoffs() made of it; `only_po` keeps just the games still on the way to the title (the home page's headline)."""
    own, sd = H['owners'], H.get('sd', SD)
    players, pos = {}, {}
    for t in ms:
        for pid in t.get('players') or []:
            q = players_db.get(pid, {})
            if q.get('position') == 'DEF' or not pid.isdigit():
                players[pid] = {'n': pid + ' DEF', 't': pid, 'pr': round(proj.get(pid, 0), 1)}
                pos[pid] = 'DEF'
            else:
                name = q.get('full_name') or (q.get('first_name', '') + ' ' + q.get('last_name', '')).strip() or pid
                players[pid] = {'n': name, 't': q.get('team'), 'pr': round(proj.get(pid, 0), 1)}
                pos[pid] = q.get('position') or ''
    byid = {t['roster_id']: t for t in ms}
    exp = lambda t: sum(players[p]['pr'] for p in t.get('starters') or [] if p in players)
    games = []
    for x, y in (order if po else sorted(pairs(ms))):
        ap, bp = round(exp(byid[x]), 2), round(exp(byid[y]), 2)
        games.append({'a': own[str(x)], 'b': own[str(y)],
                      'aw': round(phi((ap - bp) / (sd * math.sqrt(2))) * 100, 2), 'ap': ap, 'bp': bp})
    if po and only_po:
        games = games[:sum(1 for g in po['g'] if g['k'] == 'po')]
    kick = {}
    for g in sc:
        m = g.get('metadata') or {}
        for tm in (m.get('home_team'), m.get('away_team')):
            if tm:
                kick[tm] = g['start_time']
    old = {k: v for k, v in list((H.get('hsl') or {}).items()) + list((H.get('heads') or {}).items()) if v and (v.startswith('http') or os.path.exists(v))}
    heads = {}
    for pid in players:
        if (H.get('heads') or {}).get(pid) and (H['heads'][pid].startswith('http') or os.path.exists(H['heads'][pid])):   # a picture pruned from img/ is no use
            heads[pid] = H['heads'][pid]
        elif pos[pid] == 'DEF':
            heads[pid] = old.get(pid) or 'https://sleepercdn.com/images/team_logos/nfl/%s.png' % pid.lower()
        else:
            heads[pid] = 'https://sleepercdn.com/content/nfl/players/thumb/%s.jpg' % pid
    H2 = dict(H)
    H2.update(week=week, games=games, players=players, pos=pos, kick=kick, heads=heads,
              hsl={k: v for k, v in (H.get('hsl') or {}).items() if k in players and v and (v.startswith('http') or os.path.exists(v))},
              wire=[], tds=0, iced=[], built=now_ms(), cloud=True, cloudv=BUILD)
    H2.pop('po', None)                                  # a regular week says nothing about a bracket
    if po:
        H2['po'] = po
    starts = [g['start_time'] for g in sc_next if g.get('start_time')]
    if starts:
        H2['next_kick'] = min(starts)
    lean = [{'roster_id': t['roster_id'], 'starters': t.get('starters') or [],
             'players_points': {p: ((t.get('players_points') or {}).get(p) or 0)
                                for p in t.get('starters') or [] if p and p != '0'}} for t in ms]
    seed_sc = [{'status': g.get('status'), 'start_time': g.get('start_time'), 'metadata': g.get('metadata')} for g in sc]
    return H2, lean, seed_sc


def cards(s, games, faces=None, po=None):
    """Rewrite the matchup cards in the page for this week's pairings, however many there are.

    In a playoff week (`po`, from playoffs()) the games still on the way to the title come first under a heading of
    their own, each with its seeds and a line across the top saying what the winner gets. The owners on a bye are
    drawn after them as a game with nobody to play. The other games follow under a plain heading, drawn small, and
    the owners with no game at all are named in one line. Nothing here says what the other games are for. Sleeper
    runs its losers bracket upside down for this league (the lower score moves on, towards a last-place game), but
    last place here is settled by the regular season, and the page must not hint otherwise."""
    arts = re.findall(r'<article class="fgt" data-i="\d+".*?</article>', s, flags=re.S)
    if not arts:
        return s
    feed = dict(faces or {})
    for art in arts:
        for src, nm in re.findall(r'<img class="ph" src="([^"]+)"[^>]*>.*?<span class="nm"><i>([^<]+)</i>', art, flags=re.S):
            feed[nm] = src
    out = []
    for i, g in enumerate(games):
        art = arts[min(i, len(arts) - 1)]           # a playoff week can have more or fewer games than last week's page
        srcs = re.findall(r'<img class="ph" src="([^"]+)"', art)
        nms = re.findall(r'<span class="nm"><i>([^<]+)</i>', art)
        new = art.replace('src="%s"' % srcs[0], 'src="@@A@@"', 1).replace('src="%s"' % srcs[1], 'src="@@B@@"', 1)
        new = new.replace('<span class="nm"><i>%s</i>' % nms[0], '<span class="nm"><i>@@NA@@</i>', 1)
        new = new.replace('<span class="nm"><i>%s</i>' % nms[1], '<span class="nm"><i>@@NB@@</i>', 1)
        new = (new.replace('@@A@@', feed.get(g['a'], '')).replace('@@B@@', feed.get(g['b'], ''))
                  .replace('@@NA@@', g['a']).replace('@@NB@@', g['b']))
        aw = round(g['aw'])
        new = re.sub(r'<span class="wp a">\d+%</span>', '<span class="wp a">%d%%</span>' % aw, new)
        new = re.sub(r'<span class="wp b">\d+%</span>', '<span class="wp b">%d%%</span>' % (100 - aw), new)
        new = re.sub(r'style="--p:[\d.]+%"', 'style="--p:%s%%"' % g['aw'], new)
        new = re.sub(r'data-i="\d+" style="order:\d+"', 'data-i="%d" style="order:%d"' % (i, i), new, count=1)
        new = re.sub(r'aria-controls="hublu\d+"', 'aria-controls="hublu%d"' % i, new)
        new = re.sub(r'id="hublu\d+"', 'id="hublu%d"' % i, new)
        out.append(new)
    a, b = s.index(arts[0]), s.index(arts[-1]) + len(arts[-1])
    box, shut = '<div class="fights">', '</div>'
    if not po or not s[:a].endswith(box) or not s[b:].startswith(shut):
        return s[:a] + ''.join(out) + s[b:]
    esc, seed = html.escape, po.get('seed') or {}
    tag = lambda o: '<span class="nm"%s><i>%s</i>' % ((' data-sd="%d"' % seed[o]) if o in seed else '', o)
    strap = lambda x, y='': '<div class="stk"><span>%s<u>%s</u></span></div>' % (esc(x), esc(y))
    top, low = [], []
    for i, art in enumerate(out):
        line = po['g'][i] if i < len(po['g']) else {'k': 'lb'}
        on = line['k'] == 'po'
        art = art.replace('<article class="fgt"', '<article class="fgt %s"' % ('po' if on else 'low'), 1)
        if on:
            for o in (games[i]['a'], games[i]['b']):
                art = art.replace('<span class="nm"><i>%s</i>' % o, tag(o), 1)
        if line.get('x'):                               # what the winner gets, across the top; a place game wears a small tab instead
            art = art.replace('<div class="fh"', (strap(line['x'], line.get('y', '')) if on else '<div class="plc">%s</div>' % esc(line['x'])) + '<div class="fh"', 1)
        (top if on else low).append(art)
    bye = ''
    if po.get('byes'):
        seat = '<div class="feed %s"><img class="ph" src="%s" alt=""><div class="fb">%s</span><b class="sc">Bye</b><small class="pj">%s</small></div></div>'
        bye = ('<div class="bye">' + strap('On a bye', (', straight to the %s' % po['to'].lower()) if po.get('to') else '') + '<div class="pic">'
               + ''.join(seat % ('ab'[n % 2], feed.get(x['o'], ''), tag(x['o']), esc(x.get('x', ''))) for n, x in enumerate(po['byes'])) + '</div></div>')
    head = '<div class="pohd"><b>Playoffs</b><span>%s</span><i>Week %d</i></div>' % (esc(po['name']), po['wk'])
    rest = ('<div class="pohd low"><span>The other games</span></div><div class="fights low">' + ''.join(low) + shut) if low else ''
    idle = ('<p class="idle"><span>No game this week</span>%s</p>' % ''.join('<b>%s</b>' % esc(o) for o in po['idle'])) if po.get('idle') else ''
    return s[:a - len(box)] + head + box + ''.join(top) + bye + shut + rest + idle + s[b + len(shut):]


def wire_up(s):
    """Point the page at the cloud engine's Rundown and Ice status, and register the redirect for the old address."""
    s = re.sub(r"/\*bsmb-td\*/.*?(?=var due=\{m:0,s:0,w:0,t:0\})", '', s, flags=re.S)    # an earlier browser-side feed
    for old in POLL_OLD:
        s = s.replace(old, POLL_NEW)
    s = s.replace("get(pre+'radar_status.json',function(j){if(j){H.rs=j;paint()}})",
                  "get(pre+'scoreboard/status.json',function(j){if(j){H.rs=j;paint()}})")
    s = s.replace("fetch('recap/latest.json'", "fetch('scoreboard/latest.json'")
    s = s.replace('href="recap.html"', 'href="report.html"')
    if '/sw.js' not in s and '</body>' in s:
        s = s.replace('</body>', SW_TAG + '</body>', 1)
    return s


DOOR = ('<b>End of Season Odds Tracker</b><span>Who&rsquo;s in, who wears it</span>', '<b>The bracket</b><span>Who plays who for the jacket</span>')


def render(s, H, week, data, status, po=None, order=None, home=False):
    """Return the page `s` with its week data rebuilt for `week`. `po` and `order` are a playoff week as playoffs()
    read it. The home page (`home`) keeps its plain run of cards, cut down to the games still on the way to the
    title, because its headline is written from them."""
    ms, sc, sc_next, players_db, proj = data
    H2, lean, seed_sc = week_data(H, week, ms, sc, sc_next, players_db, proj, po, order, only_po=home)
    a, b, _ = grab(s, 'window.HUB')
    s = s[:a] + json.dumps(H2, separators=(',', ':'), ensure_ascii=False) + s[b:]
    seed = grab(s, 'window.HUBSEED')
    if seed:
        a2, b2, _ = seed
        s = s[:a2] + json.dumps({'rs': status, 'sc': seed_sc, 'ms': lean}, separators=(',', ':'), ensure_ascii=False) + s[b2:]
    s = cards(s, H2['games'], H2.get('faces'), None if home else po)
    # whatever week the page it starts from says: the template has said Week 11 since the home computer stopped building it
    s = re.sub(r'Scoreboard, Week \d+', 'Scoreboard, Week %d' % week, s)
    s = re.sub(r'(<b class="ttl">Scoreboard</b><em>)Week \d+(</em>)', r'\g<1>Week %d\g<2>' % week, s)
    if po and not home:                                 # the header says so, and the gold door is the way to the bracket
        s = re.sub(r'<b class="ttl">Scoreboard</b><em>Week \d+</em>', '<b class="ttl">Scoreboard</b><em class="po">Playoffs</em>', s)
        s = s.replace(DOOR[0], DOOR[1])
    return wire_up(s), H2


# An issue is three digits; an Extra is the number of the issue it follows plus "-extra" (issues/014-extra.html). Sorted
# as text that puts it where it belongs, after 014 and before 015. Readers see "Extra" where a number would be.
ISSUE = r'\d{3}(?:-extra)?'
called = lambda n: 'Extra' if n.endswith('-extra') else 'No. ' + n
CARD = re.compile(r'<a class="sec" href="issues/(' + ISSUE + r')\.html">(?:<img class="ph" src="([^"]*)" alt="">)?<span class="k">The Mini Beer Minute &middot; '
                  r'(?:No\. \d{3}|Extra) &middot; ([^<]*)</span><h2>(.*?)</h2><p>(.*?)</p><span class="lnk">Read the issue</span></a>', re.S)
BACK = '<div class="back"><h3>Back issues</h3>'
ROW = re.compile(r'<a href="issues/(' + ISSUE + r')\.html"><span>(?:No\. \d{3}|Extra)</span><div>.*?<small>[^<]*</small></div></a>', re.S)


def back_issue(s, n, headline, label):
    """Add issue `n` to the home page's list of back issues, newest first, unless it is already there."""
    a = s.find(BACK)
    if a < 0:
        return s
    pos = a + len(BACK)
    at = None
    while True:
        m = ROW.match(s, pos)
        if not m:
            break
        if m.group(1) == n:
            return s
        if at is None and m.group(1) < n:
            at = m.start()
        pos = m.end()
    at = pos if at is None else at
    return s[:at] + '<a href="issues/%s.html"><span>%s</span><div>%s<small>%s</small></div></a>' % (n, called(n), headline, label) + s[at:]


def issues(s):
    """Put back any issue of the newsletter that was published from the cloud (scoreboard/issues.json).
    The home computer rebuilds the home page from the issues it made itself, so one made elsewhere drops off:
    the newest becomes the card again, and the rest take their place among the back issues."""
    mine = [i for i in (read_json(HERE + 'issues.json') or []) if os.path.exists('issues/%s.html' % i['n'])]
    m = CARD.search(s)
    if not mine or not m:
        return s
    shown = m.group(1)
    top = max(mine, key=lambda i: i['n'])
    if top['n'] > shown:
        art = ('<img class="ph" src="%s" alt="">' % top['art']) if top.get('art') else ''     # the card's picture is optional
        card = ('<a class="sec" href="issues/%s.html">%s<span class="k">The Mini Beer Minute &middot; %s &middot; %s</span>'
                '<h2>%s</h2><p>%s</p><span class="lnk">Read the issue</span></a>') % (top['n'], art, called(top['n']), top['label'], top['headline'], top['deck'])
        s = s[:m.start()] + card + s[m.end():]
        s = back_issue(s, shown, m.group(4), m.group(3))        # the one it replaced joins the back issues
        shown = top['n']
    for i in mine:
        if i['n'] < shown:
            s = back_issue(s, i['n'], i['headline'], i['label'])
    return s


def home(s, week):
    """The parts of the home page the regular build fills in from what it knows, set right: the week in its
    labels (it can be a week behind), and the newsletter card."""
    up = lambda m: m.group(1) + str(max(int(m.group(2)), week)) + m.group(3)
    s = re.sub(r'(\(function\(\)\{var W=)(\d+)(,K=document\.getElementById\("hk"\))', up, s, count=1)
    s = re.sub(r'(<span class="k" id="rk">Ice Radar &middot; Week )(\d+)(</span>)', up, s, count=1)
    return issues(s)


def newest_issue():
    """The newest issue of the newsletter there is a page for, an Extra included."""
    return max((m.group(1) for m in (re.fullmatch('issues/(' + ISSUE + r')\.html', f) for f in glob.glob('issues/*.html')) if m), default=None)


def minute(s, newest):
    """The Minute, in the bar across the top: sent to the newest issue there is, on the issues' own pages too."""
    if not newest:
        return s
    return re.sub(r'(class="n-min(?: here)?" href="(?:\.\./)?issues/)' + ISSUE + r'(\.html")', lambda m: m.group(1) + newest + m.group(2), s)


def repoint():
    """Send Scoreboard links to scoreboard.html and register the redirect, on every page the regular build leaves alone."""
    skip = {'sunday.html', 'scoreboard.html', 'recap.html', 'report.html'}
    newest = newest_issue()
    n = 0
    for f in glob.glob('**/*.html', recursive=True):
        if f in skip or f.startswith(('recap/wk', HERE, 'home/')):      # the report cards are pictures' sources, not pages
            continue
        t = read(f)
        u = t.replace('href="sunday.html"', 'href="scoreboard.html"').replace('href="../sunday.html"', 'href="../scoreboard.html"')
        u = u.replace('url=sunday.html"', 'url=scoreboard.html"').replace('location.replace("sunday.html")', 'location.replace("scoreboard.html")')
        u = u.replace('href="recap.html"', 'href="report.html"').replace('href="../recap.html"', 'href="../report.html"')
        u = minute(u, newest)
        if '/sw.js' not in u and '</body>' in u:
            u = u.replace('</body>', SW_TAG + '</body>', 1)
        if u != t:
            open(f, 'w').write(u); n += 1
    t = read('scoreboard.html')                         # drawn from its template, which names the issue that was newest when it was made
    if t and minute(t, newest) != t:
        open('scoreboard.html', 'w').write(minute(t, newest)); n += 1
    if n:
        print('links and redirect updated on', n, 'pages')


def main(force=False):
    try:
        radar.run()                                 # the Ice Radar, between the live engine's own runs of it
        radar.weekend()                             # and, once the week is over, the home page and Front Office rebuilt
    except Exception as e:                          # before this puts its own pieces on them below
        print('radar skipped:', repr(e))
    state = get('/v1/state/nfl')
    if state.get('season_type') != 'regular':
        print('not the regular season, nothing to do'); return
    week, season = int(state['week']), state['season']
    sun, idx, cur = read(HERE + 'template.html') or read('sunday.html'), read('index.html'), read('scoreboard.html')
    gs, gi, gc = grab(sun, 'window.HUB'), grab(idx, 'window.HUB'), grab(cur, 'window.HUB')
    if not gs or gs[2].get('season') != season:
        print('the Scoreboard template has no data for this season'); return
    Hs, Hc, Hi = gs[2], (gc[2] if gc else None), (gi[2] if gi else None)
    sc = get('/scores/nfl/regular/%s/%d' % (season, week))
    starts = [g['start_time'] for g in sc if g.get('start_time')]
    if not starts:
        print('no schedule for week', week); return
    due = now_ms() >= min(starts) - LEAD_MS
    target = week if due else week - 1
    wk = read_json(HERE + 'week.json') or {}
    if not due:
        # between weeks: last week's final stays up, and is put right again if the home computer rebuilds a page
        sc = get('/scores/nfl/regular/%s/%d' % (season, target))
    ms = get('/v1/league/%s/matchups/%d' % (Hs['league'], target))
    ids = {p for t in ms for p in (t.get('players') or [])}
    kick = {tm: g['start_time'] for g in sc for tm in ((g.get('metadata') or {}).get('home_team'), (g.get('metadata') or {}).get('away_team')) if tm}
    proj = {x['player_id']: ((x.get('stats') or {}).get('pts_ppr') or 0) for x in get(PROJ % (season, target))}
    # a projection that has moved a point or more since the page was built: mostly a starter ruled out before kickoff
    moved = lambda players: any(abs(round(proj.get(p, 0), 1) - ((players.get(p) or {}).get('pr') or 0)) >= 1 for p in ids)
    po = order = None
    if target >= PO_START:                              # the playoffs: two brackets and the final table, never the league file
        lg = '/v1/league/%s/' % Hs['league']
        po, order = playoffs(target, ms, Hs['owners'], get(lg + 'winners_bracket'), get(lg + 'losers_bracket'), get(lg + 'rosters'))
        print('playoff week:', (po['name'], po['seed'], po['byes'], po['idle']) if po else 'the bracket and the week\'s games do not line up, so the page is drawn the plain way')
    same = lambda H: (ids == set(H.get('players') or {}) and kick == (H.get('kick') or {}) and not moved(H.get('players') or {})
                      and H.get('po') == po)
    fresh = lambda H: bool(H) and H.get('week') == target and H.get('cloudv') == BUILD and same(H)
    want_board = force or not fresh(Hc)
    want_home = bool(Hi) and Hi.get('week', 0) <= target and (force or not fresh(Hi))
    want_week = force or not (wk.get('week') == target and same(wk))
    print('week', week, '| page week', target, '| board', 'rebuild' if want_board else 'keep', '| home', 'rebuild' if want_home else 'keep')

    # a new week starts with an empty Rundown
    feed = read_json(HERE + 'wire.json') or {}
    status = read_json(HERE + 'status.json') or {}
    if feed.get('week') != target:
        write_json(HERE + 'wire.json', {'v': 2, 'week': target, 'ev': [], 'tds': 0, 'iced': []})
        status = {'week': target, 'confirmed': 0, 'warnings': 0, 'in_play': False, 'live': False, 'witching': [], 'built': now_ms()}
        write_json(HERE + 'status.json', status)
        write_json(HERE + 'state.json', {'week': target, 'td': {}, 'own_td': {}, 'tdw': 0, 'flags': {}, 'iced': [], 'lead': {}, 'fav': {}, 'last': 0})
        print('Rundown reset for week', target)

    if want_board or want_home or want_week:
        try:
            sc_next = get('/scores/nfl/regular/%s/%d' % (season, target + 1))
        except Exception:
            sc_next = []
        players_db = get('/v1/players/nfl')
        data = (ms, sc, sc_next, players_db, proj)
        H2 = None
        if want_board:
            page, H2 = render(sun, Hs, target, data, status, po, order)
            page = page.replace('href="sunday.html"', 'href="scoreboard.html"')
            open('scoreboard.html', 'w').write(page)
            print('scoreboard.html -> week', target, [(g['a'], g['b']) for g in H2['games']])
        if want_home:
            out, Hh = render(idx, Hi, target, data, status, po, order, home=True)
            open('index.html', 'w').write(out)
            print('index.html -> week', target)
            H2 = H2 or (Hh if not po else None)         # in a playoff week the home page carries only some of the games
        if H2 is None:
            H2 = week_data(Hs, target, *data, po, order)[0]
        write_json(HERE + 'week.json', {k: H2[k] for k in ('week', 'season', 'league', 'owners', 'players', 'pos', 'kick', 'games', 'built', 'po') if k in H2})
    # the home page, whoever built it last: wired to the cloud files, on the right week, with every issue on it
    idx2 = read('index.html')
    if gi and home(wire_up(idx2), target) != idx2:
        open('index.html', 'w').write(home(wire_up(idx2), target))
        print('index.html set right')
    try:
        weekly.main()                               # the Weekly Report card and page
    except Exception as e:
        print('weekly report skipped:', repr(e))
    report(target, season, sc)
    repoint()


def report(week, season, sc=None):
    """Tell the page whether the weekly report picture for its week exists yet."""
    try:
        sc = sc if sc is not None else get('/scores/nfl/regular/%s/%d' % (season, week))
        over = bool(sc) and all((g.get('status') == 'complete' or (g.get('metadata') or {}).get('is_over')) for g in sc)
        png = 'recap/wk%d.png' % week
        new = {'week': week, 'final': bool(over and os.path.exists(png)), 'stamp': int(os.path.getmtime(png)) if os.path.exists(png) else 0}
        if read_json(HERE + 'latest.json') != new:
            write_json(HERE + 'latest.json', new)
    except Exception as e:
        print('weekly report check skipped:', repr(e))


if __name__ == '__main__':
    try:
        main('--force' in sys.argv)
    except Exception as e:      # never fail the job over a Sleeper hiccup
        print('skipped:', repr(e))
