"""The Front Office, rebuilt from the jobs it has to do (2026-11-15). One page, four views, every view linkable.

  This week   who is good right now and who moved; what happened on waivers; the worst lineup calls
  Season      the league boards: draft, wire, checkbook, bench, schedule, trades
  The Twelve  an office per owner (the four reasons, his weeks, his picks, his claims) and a two-owner comparison
  Players     any player: who drafted him, for what, who claimed him and when

Standalone. Reads data/season.json; each owner's roster is the one he carried into the last scored week, from that file.
Writes office.html and an fo/ folder of photos into the directory given by --out. It never writes into site/ by default:

  python3 build/office.py --out /some/scratch/site
"""
import json, os, re, sys, shutil, statistics, html, collections, datetime

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
if '--out' not in sys.argv: sys.exit('usage: python3 build/office.py --out DIR   (a scratch copy of site/, never site/ itself until approved)')
OUT = os.path.abspath(sys.argv[sys.argv.index('--out') + 1])
# the Record Book, the owner pages and the Rule Book are read from here (never written) and carried in whole, each in its own frame
SRC = os.path.abspath(sys.argv[sys.argv.index('--src') + 1]) if '--src' in sys.argv else os.path.join(ROOT, 'site')
def load(p, d=None):
    try: return json.load(open(os.path.join(ROOT, p)))
    except Exception: return d

S = load(os.environ.get('MBM_SEASON') or 'data/season.json'); W = S['league']['last_scored_week']; NXT = S['league']['current_week']; FAAB = S['league'].get('faab', 100)
OWNERS = list(S['owners'].values()); ST = {r['owner']: r for r in S['standings']}; WEEKS = S['weeks']; AT = S['alltime']
def roster_ids(weeks, o):
    """The players on an owner's roster: his starters, then his bench, in the last scored week of the season file."""
    t = weeks[-1]['teams'][o]
    return [str(x['id']) for x in t['starters'] + t['bench']]

def slug(n): return n.lower().replace(' ', '-')
def e(t): return html.escape(str(t), quote=False)
def ordn(n): return '%d%s' % (n, 'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th'))
def money(v): return '$0' if abs(v) < .5 else '%s$%d' % ('+' if v > 0 else '-', abs(round(v)))
def plist(xs):
    xs = list(xs); return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]

# ---------------- photos: copied beside the page ----------------
os.makedirs(os.path.join(OUT, 'fo', 'p'), exist_ok=True)
for o in OWNERS:
    src = os.path.join(HERE, 'photos', 'feeds', slug(o) + '.jpg')
    if os.path.exists(src): shutil.copy(src, os.path.join(OUT, 'fo', slug(o) + '.jpg'))
_have = {}
def pimg(pid):
    pid = str(pid)
    if pid not in _have:
        _have[pid] = ''
        for src, ext in ((os.path.join(HERE, 'photos', 'players', pid + '.jpg'), 'jpg'), (os.path.join(HERE, 'photos', 'teams', pid + '.png'), 'png')):
            if os.path.exists(src):
                shutil.copy(src, os.path.join(OUT, 'fo', 'p', pid + '.' + ext)); _have[pid] = 'fo/p/%s.%s' % (pid, ext); break
    return _have[pid]
def hs(pid, s=30):
    src = pimg(pid)
    return ('<img class="hs" src="%s" alt="" style="width:%dpx;height:%dpx">' % (src, s, s)) if src else '<span class="hs" style="width:%dpx;height:%dpx"></span>' % (s, s)
# each owner wears his college's color, the same one as on his trading card (build/owners.py)
_SCHOOL = {'Mizzou': ('#F1B82D', '#000'), 'Illinois': ('#E84A27', '#fff'), 'Nebraska': ('#E41C38', '#fff'), 'Indiana': ('#990000', '#fff'), 'Iowa': ('#FFCD00', '#000'), 'Kansas': ('#0051BA', '#fff'), 'Penn State': ('#041E42', '#fff'), 'Oklahoma State': ('#FF7300', '#000')}
_FAV = {'Brad': 'Mizzou', 'Hayden': 'Illinois', 'John T': 'Mizzou', 'Pelan': 'Nebraska', 'Will': 'Indiana', 'Tanner': 'Iowa', 'Ian': 'Iowa', 'PJ': 'Iowa', 'Craig': 'Kansas', 'Sko': 'Penn State', 'Ethan': 'Kansas', 'Ty': 'Oklahoma State'}
def oc(o): c = _SCHOOL.get(_FAV.get(o), ('#444', '#fff')); return '--oc:%s;--on:%s' % c
def face(o, s=30): return '<span class="fc" style="%s;width:%dpx;height:%dpx;background-image:url(fo/%s.jpg)"></span>' % (oc(o), s, s, slug(o))
def olink(o): return '<a href="#o-%s">%s</a>' % (slug(o), e(o))
def plink(pid, name): return e(name)   # player lookup removed 2026-11-16; names are plain text
def gr(g): return '<span class="gr g%s"><b>%s</b></span>' % (g or 'N', g or '&ndash;')

# ---------------- the ranking: all-play ----------------
# Every week each team is scored against the other eleven. The rank is that record for the season, points for as the tiebreak.
# (A usage model was tried and dropped: it ranked a 6-12 team second on what his players should have scored.)
REC = {o: '%d-%d' % (ST[o]['w'], ST[o]['l']) for o in OWNERS}; SRANK = {o: ST[o]['rank'] for o in OWNERS}
AP = {o: ST[o]['allplay'] for o in OWNERS}; LUCK = {o: ST[o]['luck'] for o in OWNERS}
def ap_order(weeks):
    w_ = {o: sum(w['teams'][o]['allplay'][0] for w in weeks) for o in OWNERS}; pf = {o: sum(w['teams'][o]['pts'] for w in weeks) for o in OWNERS}
    return sorted(OWNERS, key=lambda o: (-w_[o], -pf[o]))
ORDER = ap_order(WEEKS); POSN = {o: i + 1 for i, o in enumerate(ORDER)}
PPOS = {o: i + 1 for i, o in enumerate(ap_order(WEEKS[:-1]))} if len(WEEKS) > 1 else {}
MOVE = {o: (PPOS[o] - POSN[o]) if PPOS else 0 for o in OWNERS}
L4 = {o: sum(w['teams'][o]['pts'] for w in WEEKS[-4:]) / len(WEEKS[-4:]) for o in OWNERS}
def lane(o): return '<span class="apr">%d-%d</span>' % (AP[o][0], AP[o][1])
def mv(o):
    m = MOVE[o]
    return '<span class="mv fl0">&ndash;</span>' if not m else '<span class="mv %s">%s%d</span>' % ('up' if m > 0 else 'dn', '&#9650;' if m > 0 else '&#9660;', abs(m))

# ---------------- the auction ----------------
ROWS = [dict(r) for r in S['auction']['rows']]
for r in ROWS: r['value'] = round(r['value']); r['surplus'] = r['value'] - r['price']
BYO = {o: sorted([r for r in ROWS if r['owner'] == o], key=lambda r: -r['surplus']) for o in OWNERS}
SUR = {o: sum(r['surplus'] for r in BYO[o]) for o in OWNERS}; DRANK = {o: i + 1 for i, o in enumerate(sorted(OWNERS, key=lambda o: -SUR[o]))}
def curve(vals, flip=1):
    mu = statistics.mean(vals.values()); sd = statistics.pstdev(vals.values()) or 1; out = {}
    for o, v in vals.items():
        z = flip * (v - mu) / sd; out[o] = 'A' if z >= 1 else 'B' if z >= .3 else 'C' if z >= -.3 else 'D' if z >= -1 else 'F'
    return out
DG = curve(SUR)

# ---------------- the wire ----------------
def bids_for(week):
    return S['next_waivers'] if week == NXT else (WEEKS[week - 1]['waivers'] if 0 < week <= len(WEEKS) else [])
def losers(week, player, winner):
    return sorted(((r['owner'], r['bid']) for r in bids_for(week) if r['player'] == player and r['status'] != 'complete' and r['owner'] != winner), key=lambda x: -x[1])
WIRE = [dict(c, losers=losers(c['week'], c['player'], c['owner'])) for c in S.get('wire', [])]
PEND = [dict(c, week=NXT, losers=losers(NXT, c['player'], c['owner'])) for c in S.get('next_waivers', []) if c['status'] == 'complete']
BYC = {o: [c for c in WIRE if c['owner'] == o] for o in OWNERS}; BYP = {o: [c for c in PEND if c['owner'] == o] for o in OWNERS}
GP = {'A': 4, 'B': 3, 'C': 2, 'D': 1, 'F': 0, 'I': 0}
GPA = {o: (sum(GP[c['grade']] for c in BYC[o]) / len(BYC[o]) if BYC[o] else None) for o in OWNERS}
def letter(g): return None if g is None else 'A' if g >= 3.5 else 'B' if g >= 2.5 else 'C' if g >= 1.5 else 'D' if g >= .75 else 'F'
WL = {o: letter(GPA[o]) for o in OWNERS}
SPENT = {o: sum(c['bid'] for c in BYC[o] + BYP[o]) for o in OWNERS}; WPTS = {o: sum(c['pts_started'] for c in BYC[o]) for o in OWNERS}
BANK = {o: FAAB - SPENT[o] for o in OWNERS}
FREES = [dict(c, week=w['week']) for w in WEEKS for c in w['free_pickups'] if c['status'] == 'complete']

# ---------------- lineups ----------------
BLEFT = {o: sum(w['teams'][o]['best_pts'] - w['teams'][o]['pts'] for w in WEEKS) for o in OWNERS}
BRANK = {o: i + 1 for i, o in enumerate(sorted(OWNERS, key=lambda o: BLEFT[o]))}; LG = curve(BLEFT, -1)
ICES = {o: S['ice_tally'].get(o, {}).get('total', 0) for o in OWNERS}

# ---------------- sentences ----------------
def s_draft(o):
    b, w = BYO[o][0], BYO[o][-1]
    return "His auction is %s on what he paid, %s. %s for $%d was the buy and %s for $%d was not." % (
        ('up $%d' % SUR[o]) if SUR[o] > 0 else ('down $%d' % -SUR[o]) if SUR[o] < 0 else 'dead even', 'the best in the league' if DRANK[o] == 1 else 'the worst in the league' if DRANK[o] == 12 else ordn(DRANK[o]) + ' of 12', plink(b['id'], b['player']), b['price'], plink(w['id'], w['player']), w['price'])
def s_wire(o):
    n = len(BYC[o])
    if not n: return "He hasn't won a graded claim and has $%d of his $%d left." % (BANK[o], FAAB)
    return "He's won %d claim%s for %s and started %.1f points off %s." % (n, '' if n == 1 else 's', ('$%d' % sum(c['bid'] for c in BYC[o])) if sum(c['bid'] for c in BYC[o]) else 'nothing', WPTS[o], 'it' if n == 1 else 'them')
def s_bench(o): return "He's left %.1f points on his bench, the %s in the league." % (BLEFT[o], 'fewest' if BRANK[o] == 1 else 'most' if BRANK[o] == 12 else ordn(BRANK[o]) + ' fewest')
def s_luck(o):
    l = LUCK[o]
    t = 'about what his scores have earned' if abs(l) < .5 else ('%.1f wins more than his scores have earned' % l) if l > 0 else ('%.1f wins fewer than his scores have earned' % -l)
    return "He's %s and %d-%d against the whole league, which is %s." % (REC[o], AP[o][0], AP[o][1], t)
def luckchip(o):
    l = LUCK[o]; return '<span class="gr lk" style="background:%s"><b>%s%.1f</b></span>' % ('#1f8a4c' if l > .4 else '#d2342a' if l < -.4 else '#9aa3b5', '+' if l > 0 else '', l)
def s_claim(c):
    if c.get('grade') is None: t = "The grade comes next Wednesday." if W < 14 else "Claimed after the regular season, so there's no grade."
    else:
        wk = 'week' if c['held'] == 1 else 'weeks'
        if c['grade'] == 'I': t = "He started him and got nothing, which is an Ice."
        elif not c['started']: t = "He never started him." if c.get('dropped') else "He hasn't started him yet." if c['held'] == 1 else "He hasn't started him in %d weeks." % c['held']
        elif c['held'] == 1: t = "He started him for %.1f the week the best free %s scored %.1f." % (c['pts_started'], c['pos'], c['free_started'])
        else: t = "He started him %d of %d weeks for %.1f, and the best free %s scored %.1f in those weeks." % (c['started'], c['held'], c['pts_started'], c['pos'], c['free_started'])
    if c.get('losers'): t += ' %s also bid %s.' % (plist(x[0] for x in c['losers']), plist('$%d' % x[1] for x in c['losers']))
    if c.get('dropped'): t += ' He cut him in Week %d.' % c['dropped']
    if c['pos'] == 'DEF': t = t.replace(' him', ' it')
    return t
def s_call(c, who=True):
    f = c.get('flipped') or []
    n = ' It cost him both games.' if 'h2h' in f and 'median' in f else ' It cost him the game.' if 'h2h' in f else ' It cost him the median win.' if 'median' in f else ''
    return '%s left <b>%.1f points</b> on his bench by starting %s (%.1f) over %s (%.1f).%s' % (olink(c['owner']) if who else 'He', c['gain'], plink(c['started_id'], c['started']), c['started_pts'], plink(c['benched_id'], c['benched']), c['benched_pts'], n)

# ---------------- pieces ----------------
def bar(t, sub='', link=''):
    return ('<h2 class="bar"%s><b>%s</b><span>%s</span>%s</h2>' % ((' id="%s"' % link) if link[:2] in ('we', 'se', 'ru') else '', t, sub, ('<button class="lk" data-l="%s">Copy link</button>' % link) if link else ''))
def bars(vals, fmt, order, mx, div=True, color=None):
    out = ''
    for o in order:
        v = vals[o]; w = abs(v) / mx * (50 if div else 100)
        st = ('left:50%%;width:%.1f%%' % w if v >= 0 else 'right:50%%;width:%.1f%%' % w) if div else 'left:0;width:%.1f%%' % w
        c = color or ('#1f8a4c' if v >= 0 else '#d2342a')
        out += '<a class="br%s" href="#o-%s"><span class="nm">%s%s</span><span class="tk"><i style="%s;background:%s"></i></span><em class="%s">%s</em></a>' % ('' if div else ' one', slug(o), face(o, 26), e(o), st, c, '' if color else ('up' if v > 0 else 'dn' if v < 0 else ''), fmt(v))
    return out
def pickrow(r, who=False, note=''):
    return ('<div class="pk">%s<span class="pn">%s<small>%s%s</small></span><span class="d">$%d</span><span>$%d</span><span class="%s">%s</span></div>'
            % (hs(r['id'], 30), plink(r['id'], r['player']), (e(r['owner']) + ', ' + note) if note else r['pos'] + ((', ' + e(r['owner'])) if who else ''), '', r['price'], r['value'], 'up' if r['surplus'] > 0 else 'dn' if r['surplus'] < 0 else '', money(r['surplus'])))
PKHD = '<div class="pk hd"><span></span><span class="pn">Player</span><span>Paid</span><span>Worth</span><span>+/-</span></div>'
def claimrow(c, who=False):
    g = c.get('grade')
    return ('<div class="cl">%s<span class="bid">$%d</span><div><b>%s<small>%s, Week %d%s</small></b><p>%s</p></div></div>'
            % (gr('F' if g == 'I' else g), c['bid'], plink(c['id'], c['player']), c['pos'], c['week'], (', ' + e(c['owner'])) if who else '', s_claim(c)))
def line(html_): return '<div class="ln">%s</div>' % html_

# ---------------- view: this week ----------------
def v_week():
    rows = '<div class="row hd"><span></span><span></span><span>Owner</span><span style="text-align:center">Vs. everyone</span><span>Move</span><span></span></div>'
    for o in ORDER:
        rows += '<a class="row" style="%s" href="#o-%s"><span class="n">%d</span>%s<span class="nm">%s<small>%s, %s in standings</small></span>%s%s<span class="go">&rsaquo;</span></a>' % (oc(o), slug(o), POSN[o], face(o, 34), e(o), REC[o], ordn(SRANK[o]), lane(o), mv(o))
    so = sorted(OWNERS, key=lambda o: SRANK[o])
    # the chart: a route diagram. Each owner is one smooth line from his place in the standings (left) to his power ranking (right);
    # flat lines are thin and gray, moved lines are in his color with a white casing so crossings read cleanly, and the right side says by how much.
    def dchip(o):
        d = SRANK[o] - POSN[o]
        return '<i class="dl %s">%s</i>' % ('up' if d > 0 else 'dn', ('+%d' % d) if d > 0 else ('&minus;%d' % -d)) if d else '<i class="dl"></i>'
    rowsl = ''.join('<div class="slr"><a href="#o-%s"><b>%d</b>%s<span>%s</span></a><span></span><a href="#o-%s">%s<span>%s</span><b>%d</b></a></div>'
                    % (slug(so[i]), i + 1, face(so[i], 26), e(so[i]), slug(ORDER[i]), dchip(ORDER[i]), e(ORDER[i]), i + 1) for i in range(12))
    def route(o):
        y1 = (SRANK[o] - .5) * 100 / 12; y2 = (POSN[o] - .5) * 100 / 12; d = 'M0 %.2f C50 %.2f 50 %.2f 100 %.2f' % (y1, y1, y2, y2)
        if SRANK[o] == POSN[o]: return '<path d="%s" fill="none" stroke="#dcdce2" stroke-width="2" vector-effect="non-scaling-stroke"/>' % d
        c = _SCHOOL.get(_FAV.get(o), ('#888',))[0]
        return ('<path d="%s" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" vector-effect="non-scaling-stroke"/>' % d
                + '<path d="%s" fill="none" stroke="%s" stroke-width="5" stroke-linecap="round" vector-effect="non-scaling-stroke"/>' % (d, c))
    lines = ''.join(route(o) for o in sorted(OWNERS, key=lambda x: abs(SRANK[x] - POSN[x])))
    up = max(OWNERS, key=lambda o: SRANK[o] - POSN[o]); dn = min(OWNERS, key=lambda o: SRANK[o] - POSN[o])
    say = "%s has the %s best scores in the league and he's %s in the standings at %s. %s has the %s best and he's %s at %s." % (olink(up), ordn(POSN[up]), ordn(SRANK[up]), REC[up], olink(dn), ordn(POSN[dn]), ordn(SRANK[dn]), REC[dn])
    say = say.replace('the 1st best', 'the best')
    # the latest waiver run, grouped by player
    run = S.get('next_waivers', []); byp = {}
    for r in run: byp.setdefault(r['player'], []).append(r)
    wv = ''
    for name, rs in sorted(byp.items(), key=lambda kv: -max(r['bid'] for r in kv[1])):
        win = [r for r in rs if r['status'] == 'complete']; lose = sorted([r for r in rs if r['status'] != 'complete'], key=lambda r: -r['bid']); pid = rs[0]['id']
        if win:
            w_ = win[0]; cut = (w_.get('cut') or [{}])[0].get('player') if w_.get('cut') else None
            price = ('$%d' % w_['bid']) if w_['bid'] else 'nothing'
            if w_.get('over'): price += (' when $%d would have done it' % (w_['bid'] - w_['over'])) if w_['bid'] - w_['over'] > 0 else ' when he could have had him for nothing'
            t = '%s got %s for %s%s.' % (olink(w_['owner']), plink(pid, name), price, ((', and cut ' if w_.get('over') else ' and cut ') + e(cut).rstrip('.')) if cut else '')
            if rs[0]['pos'] == 'DEF': t = t.replace('had him for nothing', 'had it for nothing')
            ls = [r for r in lose if r['owner'] != w_['owner']]
            if ls: t += ' %s bid %s.' % (plist(olink(r['owner']) for r in ls), plist('$%d' % r['bid'] for r in ls))
        else:
            t = '%s bid %s on %s and didn\'t get %s.' % (plist(olink(r['owner']) for r in lose), plist('$%d' % r['bid'] for r in lose), plink(pid, name.rstrip('.')), 'it' if rs[0]['pos'] == 'DEF' else 'him')
        wv += '<div class="cl nog">%s<div><p class="big">%s</p></div></div>' % (hs(pid, 36), t)
    last = sorted([dict(c, week=W, losers=losers(W, c['player'], c['owner'])) for c in WEEKS[-1]['waivers'] if c['status'] == 'complete'], key=lambda c: -c['bid'])
    lastw = {(c['owner'], c['player']): c for c in WIRE if c['week'] == W}
    graded = ''.join(claimrow(lastw.get((c['owner'], c['player']), c), who=True) for c in last)
    calls = ''.join('<div class="cl nog">%s<div><p class="big">%s</p></div></div>' % (face(c['owner'], 36), s_call(c)) for c in sorted(WEEKS[-1]['lineup_calls'], key=lambda c: -c['gain'])[:4])
    return ('<section class="view" id="v-week">'
            + bar('Power rankings', 'Through Week %d' % W, 'week-rank') + '<p class="say">The twelve teams ranked by their record if everybody played everybody every week, which takes the schedule out of it.</p>' + rows
            + bar('Standings vs. power rankings', 'Whose record is lying', 'week-gap') + '<p class="say">%s</p><div class="pan"><div class="slh"><span>Standings</span><span>Power ranking</span></div><div class="sl">%s<div class="slg"><svg viewBox="0 0 100 100" preserveAspectRatio="none">%s</svg></div></div><p class="key">Each owner has one line, from his place in the standings on the left to his power ranking on the right. A flat gray line means the two agree. A line that climbs means he is better than his record, and one that drops means his record flatters him. The number on the right is how many places.</p></div>' % (say, rowsl, lines)
            + bar('Waivers', 'Week %d run' % NXT, 'week-waivers') + (wv or '<p class="say">Nobody put in a claim.</p>')
            + bar('Last week\'s claims, graded', 'Week %d' % W, 'week-graded') + (graded or '<p class="say">Nobody won a claim.</p>')
            + bar('Left on the bench', 'Week %d' % W, 'week-bench') + calls + '</section>')

# ---------------- view: season ----------------
TRADES = [('Sep 2025', 'Brad', 'Xavier Worthy, Cam Skattebo, Chris Olave', 'A', 'Ty', 'Jonathan Taylor, Darnell Mooney', 'B-'),
          ('Sep 2025', 'Tanner', 'Quinshon Judkins', 'B+', 'PJ', 'Ricky Pearsall', 'D'),
          ('Oct 2024', 'PJ', 'Jaylen Waddle', 'B-', 'Sko', 'Zack Moss', 'F'),
          ('Sep 2024', 'PJ', 'Malik Nabers', 'B', 'John T', 'David Montgomery, Najee Harris', 'A-')]
_PL = load('data/raw/players.json', {})
# This season's trades come from Sleeper's own record, newest first, ahead of the hand-graded ones. A trade is too new to grade until the season is over.
def _season_trades():
    out = []
    for w in range(1, 19):
        for t in load('data/raw/transactions_%d.json' % w, []) or []:
            if t.get('type') != 'trade' or t.get('status') != 'complete': continue
            got = collections.defaultdict(list)
            _pr = {r['id']: r['price'] for r in ROWS}
            for pid, rid in sorted((t.get('adds') or {}).items(), key=lambda kv: -_pr.get(kv[0], 0)): got[rid].append((_PL.get(pid) or {}).get('full_name') or pid)
            for x in t.get('waiver_budget') or []: got[x['receiver']].append('$%d' % x['amount'])
            for x in t.get('draft_picks') or []: got[x['owner_id']].append('a %s round %s pick' % (x.get('season'), x.get('round')))
            rids = [r for r in t.get('roster_ids') or [] if got.get(r)]
            if len(rids) != 2: continue
            a, b = (_ROWNER.get(r) for r in rids)
            if a and b: out.append((t.get('status_updated') or 0, (datetime.datetime.fromtimestamp((t.get('status_updated') or 0) / 1000).strftime('%b %Y'), a, ', '.join(got[rids[0]]), 'New', b, ', '.join(got[rids[1]]), 'New')))
    return [x for _, x in sorted(out, reverse=True)]
_ROWNER = {r['roster_id']: r['owner'] for r in S['standings']}
_NUM = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten'}; _NSEAS = 0
try: _st = _season_trades(); _NSEAS = len(_st); TRADES = _st + TRADES
except Exception as _e: print('office: season trades skipped:', _e)
# Lost to IR: a drafted player who has missed three or more of his team's games, or is on IR or out now and has missed any. They are
# kept out of Worst buys, which is for players who were on the field and did not earn the price.
def _missed():
    played = collections.defaultdict(set); teams = collections.defaultdict(set)
    for w in range(1, W + 1):
        for pid, x in (load('data/raw/stats_%d.json' % w) or {}).items():
            if x.get('gp'):
                played[pid].add(w); t = (_PL.get(pid) or {}).get('team')
                if t: teams[t].add(w)
    for r in ROWS:
        p = _PL.get(r['id']) or {}; tg = teams.get(p.get('team') or r['id'], set()); r['missed'] = len(tg - played.get(r['id'], set())); r['tgames'] = len(tg)
        r['ir'] = r['missed'] >= 3 or (r['missed'] >= 1 and (p.get('injury_status') in ('IR', 'Out', 'PUP', 'Sus', 'NA', 'DNR', 'COV') or p.get('status') in ('Inactive', 'Injured Reserve')))
try: _missed()
except Exception as _e: print('office: games missed skipped:', _e)
def v_season():
    allp = sorted(ROWS, key=lambda r: -r['surplus']); do = sorted(OWNERS, key=lambda o: -SUR[o])
    wo = sorted(OWNERS, key=lambda o: -WPTS[o]); bo = sorted(OWNERS, key=lambda o: BLEFT[o]); lo = sorted(OWNERS, key=lambda o: -LUCK[o]); fo = sorted(OWNERS, key=lambda o: -BANK[o])
    over = sorted((c for c in WIRE + PEND if c.get('over') and c.get('next_bid') is not None), key=lambda c: -c['over'])[:6]
    overs = ''.join('<div class="cl nog">%s<div><p class="big">%s paid $%d for %s in Week %d when $%d would have done it.</p></div></div>' % (hs(c['id'], 36), olink(c['owner']), c['bid'], plink(c['id'], c['player']), c['week'], c['next_bid'] + 1) for c in over)
    bestf = sorted((c for c in FREES if c['started']), key=lambda c: -c['pts'])[:6]
    frees = ''.join('<div class="cl nog">%s<div><p class="big">%s picked up %s for nothing in Week %d and started him for %.1f.</p></div></div>' % (hs(c['id'], 36), olink(c['owner']), plink(c['id'], c['player']), c['week'], c['pts']) for c in bestf)
    dead = [c for c in WIRE if c.get('dropped')]; tot = sum(SPENT.values())
    def side(o, got, g): return '<div class="ts">%s<div><b>%s</b><small>got %s</small></div>%s</div>' % (face(o, 30), olink(o), e(got), '<span class="gr wide g%s"><b>%s</b></span>' % (g[0], g))
    trades = ''.join('<div class="tc"><div class="td">%s</div>%s%s</div>' % (d, side(a, ag, agr), side(b, bg, bgr)) for d, a, ag, agr, b, bg, bgr in TRADES)
    chips = '<div class="chips">' + ''.join('<a href="#season-%s">%s</a>' % x for x in [('draft', 'Draft'), ('wire', 'Wire'), ('checkbook', 'Checkbook'), ('bench', 'Bench'), ('schedule', 'Schedule'), ('trades', 'Trades')]) + '</div>'
    return ('<section class="view" id="v-season">' + chips
            + bar('The draft', 'What $200 is worth today', 'season-draft') + '<p class="say">%s has turned $200 into $%d of players. %s has turned his into $%d.</p>' % (olink(do[0]), 200 + SUR[do[0]], olink(do[-1]), 200 + SUR[do[-1]]) + bars(SUR, money, do, max(abs(v) for v in SUR.values()) or 1)
            + '<h3 class="sub">Best buys</h3>' + PKHD + ''.join(pickrow(r, True) for r in [x for x in allp if not (x.get('ir') and x['surplus'] < 0)][:6]) + '<h3 class="sub">Worst buys</h3>' + PKHD + ''.join(pickrow(r, True) for r in [x for x in allp if not x.get('ir')][-6:][::-1])
            + '<h3 class="sub">Lost to IR</h3>' + PKHD + ''.join(pickrow(r, True, 'out %d' % r['missed']) for r in [x for x in allp if x.get('ir')][-6:][::-1])
            + '<details class="how"><summary>How a pick is valued</summary><p>Each position gets the pot the room spent on it at the auction. A player earns a share of that pot by his points above the league\'s starter line while he is on the roster that drafted him, capped at the most anybody paid at his position.</p></details>'
            + bar('The wire', 'Points started off claims', 'season-wire') + '<p class="say">%s has started %.1f points off waiver claims for $%d. %s</p>' % (olink(wo[0]), WPTS[wo[0]], sum(c['bid'] for c in BYC[wo[0]]), ('%s has started %.1f.' % (olink(wo[-1]), WPTS[wo[-1]])) if BYC[wo[-1]] else ("%s hasn't won one." % olink(wo[-1]))) + bars(WPTS, lambda v: '%.0f' % v, wo, max(WPTS.values()) or 1, div=False, color='#17377a')
            + '<h3 class="sub">Paid more than he had to</h3>' + overs + '<h3 class="sub">Best free pickups</h3>' + frees
            + bar('The checkbook', 'Left of $%d' % FAAB, 'season-checkbook') + '<p class="say">The league has spent $%d on waivers, and $%d of it went to %d players who have since been cut.</p>' % (tot, sum(c['bid'] for c in dead), len(dead)) + bars(BANK, lambda v: '$%d' % v, fo, FAAB, div=False, color='#1f8a4c')
            + bar('The bench', 'Points left sitting there', 'season-bench') + '<p class="say">%s has left %.1f points on his bench this season. %s has left %.1f.</p>' % (olink(bo[-1]), BLEFT[bo[-1]], olink(bo[0]), BLEFT[bo[0]]) + since_bench() + bars(BLEFT, lambda v: '%.0f' % v, bo, max(BLEFT.values()), div=False, color='#17377a')
            + bar('The schedule', 'Wins he did not earn', 'season-schedule') + '<p class="say">%s has %.1f more wins than his scores have earned. %s has %.1f fewer.</p>' % (olink(lo[0]), LUCK[lo[0]], olink(lo[-1]), -LUCK[lo[-1]]) + since_luck() + bars(LUCK, lambda v: '%+.1f' % v, lo, max(abs(v) for v in LUCK.values()) or 1)
            + bar('Every trade', 'Graded on the rest of that season', 'season-trades') + '<p class="say">There have been %s trades in the history of the league and %s in %s.</p>' % (_NUM.get(len(TRADES), len(TRADES)), _NUM.get(_NSEAS, _NSEAS) if _NSEAS else 'none', S['league']['season']) + trades + '</section>')

# ---------------- career: every regular-season week since 2023 (data/raw/history/allgames.json plus this season) ----------------
PJ = load('data/raw/players.json', {})
def pname(i):
    i = str(i); return (PJ.get(i) or {}).get('full_name') or (i + ' DEF' if i.isalpha() else i)
CUR = str(S['league']['season'])
CG = []
for g in load('data/raw/history/allgames.json', []):
    if g.get('playoff'): continue
    CG.append({'sn': str(g['season']), 'wk': g['week'], 'o': g['owner'], 'pts': g['pts'], 'opp': g['opp'], 'opp_pts': g['opp_pts'], 'st': [(q, g['pp'].get(q, 0) or 0) for q in g['starters'] if q and q != '0']})
for w in WEEKS:
    for o, t in w['teams'].items():
        CG.append({'sn': CUR, 'wk': w['week'], 'o': o, 'pts': t['pts'], 'opp': t['opp'], 'opp_pts': t['opp_pts'], 'st': [(x['id'], x['pts']) for x in t['starters']]})
_bw = {}
for r in CG: _bw.setdefault((r['sn'], r['wk']), []).append(r)
for rows in _bw.values():
    for r in rows:
        r['apw'] = sum(1 for x in rows if x is not r and r['pts'] > x['pts']); r['apl'] = len(rows) - 1 - r['apw']; r['win'] = r['pts'] > r['opp_pts']
LGAVG = statistics.mean(r['pts'] for r in CG)
FIN = {str(h['season']): {'place': {r['owner']: i + 1 for i, r in enumerate(h['standings'])}, 'champ': h.get('champ'), 'last': h.get('last')} for h in S['history']}
CAR = {}
for o in OWNERS:
    g = sorted((r for r in CG if r['o'] == o), key=lambda r: (int(r['sn']), r['wk']))
    c = {'g': g, 'w': sum(r['win'] for r in g), 'apw': sum(r['apw'] for r in g), 'apl': sum(r['apl'] for r in g)}
    c['l'] = len(g) - c['w']; c['app'] = c['apw'] / max(1, c['apw'] + c['apl']); c['luck'] = c['w'] - len(g) * c['app']
    c['avg'] = statistics.mean(r['pts'] for r in g)
    c['top'] = sum(1 for r in g if r['apl'] == 0); c['low'] = sum(1 for r in g if r['apw'] == 0)
    st = {}
    for r in g:
        for pid, v in r['st']:
            x = st.setdefault(str(pid), [0, 0.0]); x[0] += 1; x[1] += v
    c['guys'] = sorted(st.items(), key=lambda kv: (-kv[1][0], -kv[1][1]))[:5]
    CAR[o] = c
# career bench: best legal lineup from everyone he had that week, minus what he started (history weeks; this season's weeks carry best_pts)
_SLOTS = [x for x in (load('data/raw/league.json') or {}).get('roster_positions', []) if x != 'BN']
def _ppos(q): q = str(q); return 'DEF' if q.isalpha() else (PJ.get(q) or {}).get('position') or '?'
def _bestpts(pp):
    pool = sorted(((q, _ppos(q), v or 0) for q, v in pp.items()), key=lambda x: -x[2]); used = set(); tot = 0.0
    for flex in (False, True):
        for sl in _SLOTS:
            if (sl == 'FLEX') != flex: continue
            ok = ('RB', 'WR', 'TE') if flex else (sl,)
            pick = next((x for x in pool if x[1] in ok and x[0] not in used), None)
            if pick: used.add(pick[0]); tot += pick[2]
    return tot
_cl = {o: [0.0, 0] for o in OWNERS}
for g in load('data/raw/history/allgames.json', []):
    if g.get('playoff') or g['owner'] not in _cl: continue
    _cl[g['owner']][0] += max(0.0, _bestpts(g['pp']) - g['pts']); _cl[g['owner']][1] += 1
for w in WEEKS:
    for o, t in w['teams'].items(): _cl[o][0] += max(0.0, t['best_pts'] - t['pts']); _cl[o][1] += 1
for o in OWNERS: CAR[o]['bench'] = _cl[o][0] / max(1, _cl[o][1])
_FIRST = min(r['sn'] for r in CG)
def since_bench():
    od = sorted(OWNERS, key=lambda o: -CAR[o]['bench'])
    return '<p class="say since"><b>Since %s</b> %s has left %.1f points a week on his bench, the most in the league. %s has left the fewest at %.1f.</p>' % (_FIRST, olink(od[0]), CAR[od[0]]['bench'], olink(od[-1]), CAR[od[-1]]['bench'])
def since_luck():
    od = sorted(OWNERS, key=lambda o: -CAR[o]['luck'])
    return '<p class="say since"><b>Since %s</b> The schedule has given %s %.1f wins he did not earn and cost %s %.1f.</p>' % (_FIRST, olink(od[0]), CAR[od[0]]['luck'], olink(od[-1]), -CAR[od[-1]]['luck'])
def crank(key, o, high=True):
    return 1 + sum(1 for x in OWNERS if (CAR[x][key] > CAR[o][key] if high else CAR[x][key] < CAR[o][key]))
def gm(r): return 'Week %d, %s' % (r['wk'], r['sn'])
def career(o):
    c = CAR[o]; g = c['g']; s = slug(o); first = g[0]['sn']
    luck = c['luck']
    say = ("He's %d-%d in games since %s and %d-%d against the whole league, which is %s of 12. " % (c['w'], c['l'], first, c['apw'], c['apl'], ordn(crank('app', o)))
           + ('The schedule has given him %.1f wins.' % luck if luck > .5 else 'The schedule has cost him %.1f wins.' % -luck if luck < -.5 else 'His record is about what his scores have earned.'))
    yrs = ''
    for sn in sorted(set(r['sn'] for r in g), reverse=True):
        rows = [r for r in g if r['sn'] == sn]; w = sum(r['win'] for r in rows); aw = sum(r['apw'] for r in rows); al = sum(r['apl'] for r in rows)
        if sn == CUR: fin = ordn(ST[o]['rank']) + ' <small>so far</small>'
        else:
            f = FIN.get(sn, {}); pl = f.get('place', {}).get(o)
            fin = (ordn(pl) if pl else '') + ('<b class="tg">Champ</b>' if f.get('champ') == o else '') + ('<b class="tg ls">Last</b>' if f.get('last') == o else '')
        yrs += '<div class="yr"><span class="w">%s</span><span>%d-%d</span><span>%d-%d</span><span>%s</span></div>' % (sn, w, len(rows) - w, aw, al, fin)
    # every week as a bar: height is the score, green is a win, the dashed line is the league average
    x = 0; prev = None; rects = ''; labs = ''; x0 = 0
    def y(v): return max(4, min(60, (v - 50) / 150.0 * 60))
    for i, r in enumerate(g):
        if prev and r['sn'] != prev:
            labs += '<text x="%.0f" y="74" font-size="8" text-anchor="middle" fill="#4a5673">%s</text>' % ((x0 + x) / 2.0, prev); x += 6; x0 = x
        prev = r['sn']; h = y(r['pts'])
        rects += '<rect x="%d" y="%.1f" width="4" height="%.1f" fill="%s"/>' % (x, 62 - h, h, '#1f8a4c' if r['win'] else '#d2342a'); x += 5
    labs += '<text x="%.0f" y="74" font-size="8" text-anchor="middle" fill="#4a5673">%s</text>' % ((x0 + x) / 2.0, prev)
    ay = 62 - y(LGAVG)
    strip = '<svg class="strip" viewBox="0 0 %d 78" preserveAspectRatio="none">%s<line x1="0" x2="%d" y1="%.1f" y2="%.1f" stroke="#0b1d3f" stroke-dasharray="3 2" stroke-width="1"/>%s</svg>' % (max(x, 10), rects, x, ay, ay, labs)
    hi = max(g, key=lambda r: r['pts']); lo = min(g, key=lambda r: r['pts'])
    wins = [r for r in g if r['win']]; losses = [r for r in g if not r['win']]
    bw = max(wins, key=lambda r: r['pts'] - r['opp_pts']) if wins else None; bl = max(losses, key=lambda r: r['opp_pts'] - r['pts']) if losses else None
    ices = AT.get('ices', {}); ic = ices.get(o, 0); more = sum(1 for x in OWNERS if ices.get(x, 0) > ic); tie = sum(1 for x in OWNERS if ices.get(x, 0) == ic) > 1
    icew = ('tied for the most in the league' if tie else 'the most in the league') if more == 0 else ordn(more + 1) + ' most in the league'
    facts = [('Best week', 'He scored %.1f against %s in %s.' % (hi['pts'], olink(hi['opp']), gm(hi))),
             ('Worst week', 'He scored %.1f against %s in %s.' % (lo['pts'], olink(lo['opp']), gm(lo)))]
    if bw: facts.append(('Biggest win', 'He beat %s by %.1f in %s.' % (olink(bw['opp']), bw['pts'] - bw['opp_pts'], gm(bw))))
    if bl: facts.append(('Worst loss', 'He lost to %s by %.1f in %s.' % (olink(bl['opp']), bl['opp_pts'] - bl['pts'], gm(bl))))
    facts.append(('Top and bottom', "He's had the league's high score %s and its low score %s." % (times(c['top']), times(c['low']))))
    facts.append(('Ices', ("He's been Iced %s, %s." % (times(ic), icew)) if ic else "He's never been Iced."))
    h2h = AT['h2h'].get(o, {}); pct = lambda wl: wl[0] / float(max(1, wl[0] + wl[1]))
    riv = [(x, wl) for x, wl in h2h.items() if wl[0] + wl[1] >= 3]
    vic = max(riv, key=lambda r: (pct(r[1]), r[1][0])) if riv else None; nem = min(riv, key=lambda r: (pct(r[1]), -r[1][1])) if riv else None
    rsay = ('He owns %s at %d-%d. %s owns him at %d-%d.' % (olink(vic[0]), vic[1][0], vic[1][1], olink(nem[0]), nem[1][0], nem[1][1])) if vic and nem and vic[0] != nem[0] else 'These are his records against each owner.'
    rv = ''.join('<a class="rv" href="#vs-%s-vs-%s">%s<span>%s</span><span class="tk"><i style="width:%.0f%%"></i></span><em>%d-%d</em></a>' % (s, slug(x), face(x, 24), e(x), 100 * pct(wl), wl[0], wl[1])
                 for x, wl in sorted(h2h.items(), key=lambda kv: (-pct(kv[1]), -kv[1][0])))
    guys = ''.join('<div class="plr">%s<span>%s<small>%d starts</small></span><em>%.1f a week</em></div>' % (hs(pid, 26), e(pname(pid)), k, v / k) for pid, (k, v) in c['guys'])
    top = c['guys'][0]
    return (bar('His record', 'Regular season, since %s' % first) + '<p class="say">%s</p>' % say
            + '<div class="yr hd"><span>Year</span><span>Games</span><span>Vs. everyone</span><span>Finish</span></div>' + yrs
            + bar('Every week', '%.1f a week, %s of 12' % (c['avg'], ordn(crank('avg', o)))) + strip
            + '<p class="key">Each bar is one week and its height is his score. Green is a win, red is a loss, and the dashed line is the league average.</p>'
            + bar('Highs and lows', 'Since %s' % first) + '<div class="file">' + ''.join('<div class="fl two"><span class="lb">%s</span><p>%s</p></div>' % f for f in facts) + '</div>'
            + bar('Who he owns', 'Head to head, tap for the comparison') + '<p class="say">%s</p>' % rsay + rv
            + bar('His guys', 'Most starts since %s' % first) + "<p class=\"say\">He's started %s %d times, more than any other player.</p>" % (e(pname(top[0])), top[1][0]) + guys)
def times(n): return {0: 'zero times', 1: 'once', 2: 'twice'}.get(n, '%d times' % n)

# ---------------- view: the twelve ----------------
# season points for every NFL player, from the weekly stat files scored with this league's settings (checked: it reproduces every rostered player's points).
# Average is per game he played; rank is by that average at his position among players with 3 or more games.
_SC = (load('data/raw/league.json') or {}).get('scoring_settings', {})
PSEA = {}
for _w in WEEKS:
    for pid, x in (load('data/raw/stats_%d.json' % _w['week']) or {}).items():
        if not isinstance(x, dict) or not x.get('gp'): continue
        pos = 'DEF' if pid.isalpha() else (PJ.get(pid) or {}).get('position')
        if pos not in ('QB', 'RB', 'WR', 'TE', 'K', 'DEF'): continue
        d = PSEA.setdefault(pid, {'name': pname(pid), 'pos': pos, 'g': {}})
        d['g'][_w['week']] = sum(_SC.get(k, 0) * v for k, v in x.items() if isinstance(v, (int, float)))
for d in PSEA.values(): d['n'] = len(d['g']); d['avg'] = sum(d['g'].values()) / d['n'] if d['n'] else None
PRANK = {}
for _pos in set(d['pos'] for d in PSEA.values()):
    for i, (pid, d) in enumerate(sorted(((k, v) for k, v in PSEA.items() if v['pos'] == _pos and v['n'] >= 3), key=lambda kv: -kv[1]['avg'])): PRANK[pid] = i + 1
_PORD = {'QB': 0, 'RB': 1, 'WR': 2, 'TE': 3, 'K': 4, 'DEF': 5}
_PWORD = {'QB': 'QB', 'RB': 'RB', 'WR': 'WR', 'TE': 'TE', 'K': 'K', 'DEF': 'DEF'}
POSPTS = {o: {k: 0.0 for k in _PWORD} for o in OWNERS}
for _w in WEEKS:
    for _o, _t in _w['teams'].items():
        for _x in _t['starters']:
            if _x['pos'] in _PWORD: POSPTS[_o][_x['pos']] += _x['pts']
import math
def posrank(o, pos): return 1 + sum(1 for x in OWNERS if POSPTS[x][pos] > POSPTS[o][pos])
def radar(o):
    P6 = ('QB', 'RB', 'WR', 'TE', 'K', 'DEF'); cx, cy, R = 160, 132, 92
    def pt(i, r): a = -math.pi / 2 + i * math.pi / 3; return cx + r * math.cos(a), cy + r * math.sin(a)
    def poly(rs): return ' '.join('%.1f,%.1f' % pt(i, r) for i, r in enumerate(rs))
    rings = ''.join('<polygon points="%s" fill="%s" stroke="#0b1d3f" stroke-opacity=".28" stroke-width="1"/>' % (poly([R * (13 - k) / 12.0] * 6), 'none') for k in (1, 4, 8, 12))
    spokes = ''.join('<line x1="%d" y1="%d" x2="%.1f" y2="%.1f" stroke="#0b1d3f" stroke-opacity=".28"/>' % ((cx, cy) + pt(i, R)) for i in range(6))
    rk = [posrank(o, q) for q in P6]
    shape = '<polygon points="%s" fill="var(--oc)" fill-opacity=".55" stroke="#0b1d3f" stroke-width="2.5" stroke-linejoin="round"/>' % poly([R * (13 - r) / 12.0 for r in rk])
    dots = ''.join('<circle cx="%.1f" cy="%.1f" r="4" fill="#0b1d3f"/>' % pt(i, R * (13 - r) / 12.0) for i, r in enumerate(rk))
    labs = ''
    for i, q in enumerate(P6):
        x, y = pt(i, R + 26)
        labs += ('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="17" font-weight="800" font-style="italic" fill="#0b1d3f">%s</text><text x="%.1f" y="%.1f" text-anchor="middle" font-size="13" font-weight="700" font-style="italic" fill="%s">%s</text>'
                 % (x, y, q, x, y + 15, '#1f8a4c' if rk[i] <= 3 else '#d2342a' if rk[i] >= 10 else '#4a5673', ordn(rk[i]).upper()))
    best = min(range(6), key=lambda i: rk[i]); worst = max(range(6), key=lambda i: rk[i]); W_ = {'QB': 'quarterbacks', 'RB': 'running backs', 'WR': 'receivers', 'TE': 'tight ends', 'K': 'kickers', 'DEF': 'defenses'}
    say = '<p class="say">His %s rank %s in the league and his %s rank %s.</p>' % (W_[P6[best]], ordn(rk[best]), W_[P6[worst]], ordn(rk[worst]))
    return say + '<svg class="radar" viewBox="0 0 320 272" role="img" aria-label="Position strength">%s%s%s%s%s</svg><p class="key">The shape reaches the outer ring where his starters at a position have outscored every other team&rsquo;s, and sits at the center where they rank last.</p>' % (rings, spokes, shape, dots, labs)
def roster(o):
    ids = roster_ids(WEEKS, o)
    rows = []
    for pid in ids:
        d = PSEA.get(pid) or {'name': pname(pid), 'pos': 'DEF' if pid.isalpha() else (PJ.get(pid) or {}).get('position') or '', 'avg': None, 'n': 0}
        rows.append((_PORD.get(d['pos'], 9), -(d['avg'] or -99), pid, d))
    out = radar(o)
    for pos in ('QB', 'RB', 'WR', 'TE', 'K', 'DEF'):
        grp = [r for r in sorted(rows, key=lambda r: r[:2]) if r[3]['pos'] == pos]
        if not grp: continue
        rk = 1 + sum(1 for x in OWNERS if POSPTS[x][pos] > POSPTS[o][pos])
        out += '<div class="plr ro hd"><span class="gp">%s</span><span class="gk">%s of 12 <i>%.0f points</i></span><em>Avg</em><b>Rank</b></div>' % (_PWORD[pos], ordn(rk), POSPTS[o][pos])
        for _, _, pid, d in grp:
            out += '<div class="plr ro">%s<span>%s</span><em>%s</em><b>%s</b></div>' % (hs(pid, 26), e(d['name']), ('%.1f' % d['avg']) if d['avg'] is not None else '&ndash;', ('%s%d' % (d['pos'], PRANK[pid])) if pid in PRANK else '&ndash;')
    return out + '<p class="key">Each group is ranked against the other eleven teams by the points its starters have scored this season. A player&rsquo;s average is his points per NFL game played in our scoring, and his rank is by that average among everyone at his position with three or more games.</p>'
def _office(o):
    s = slug(o); nxt = ORDER[POSN[o] % 12]; prv = ORDER[POSN[o] - 2]
    opts = ''.join('<option value="%s">%s</option>' % (slug(x), e(x)) for x in sorted(OWNERS) if x != o)
    weeks = ''
    for w in WEEKS:
        t = w['teams'][o]
        weeks += ('<div class="wkr"><span class="w">Wk %d</span><a class="op" href="#vs-%s-vs-%s">%s%s</a><span class="sc">%.1f<i>%.1f</i></span><span class="res %s">%s</span><span class="res %s">%s</span></div>'
                  % (w['week'], s, slug(t['opp']), face(t['opp'], 22), e(t['opp']), t['pts'], t['opp_pts'], t['h2h'], t['h2h'], t['median'], t['median']))
    t = WEEKS[-1]['teams'][o]
    lineup = ''.join('<div class="plr">%s<span>%s<small>%s</small></span><em>%.1f</em></div>' % (hs(p['id'], 26), plink(p['id'], p['name']), p['pos'], p['pts']) for p in t['starters'])
    benchl = ''.join('<div class="plr bn">%s<span>%s<small>%s</small></span><em>%.1f</em></div>' % (hs(p['id'], 26), plink(p['id'], p['name']), p['pos'], p['pts']) for p in t['bench'])
    cs = sorted(BYP[o] + BYC[o], key=lambda c: (-c['week'], -c['bid']))
    return ('<article class="office" style="' + oc(o) + '" id="o-%s"><div class="crumb"><a href="#o-%s">&lsaquo; %s</a><a href="#twelve">All twelve</a><a href="#o-%s">%s &rsaquo;</a></div>' % (s, slug(prv), e(prv), slug(nxt), e(nxt))
            + '<div class="hero"><div class="pic" style="background-image:url(fo/%s.jpg)"></div><div class="st"><span class="plate">%s</span><div class="rk"><u>%d</u><span>of 12 by scores<br>%s, %s in standings</span></div><p class="hl">He\'s %d-%d against the whole league and has averaged %.1f over the last four weeks.</p>' % (s, e(o), POSN[o], REC[o], ordn(SRANK[o]), AP[o][0], AP[o][1], L4[o])
            + '<div class="acts"><label>Compare with <select data-a="%s"><option value="">pick one</option>%s</select></label><a href="#career-%s">Career &rsaquo;</a></div></div></div>' % (s, opts, s)
            + '<nav class="tabs osw"><a class="s26" href="#o-%s">%s</a><a class="scar" href="#career-%s">Career</a></nav><div class="p26">' % (s, S['league']['season'], s)
            + bar('The four reasons', 'Why he ranks %s' % ordn(POSN[o]), 'o-' + s)
            + '<div class="file">' + ''.join('<div class="fl"><span class="lb">%s</span>%s<p>%s</p></div>' % x for x in [('Drafted', gr(DG[o]), s_draft(o)), ('Claimed', gr(WL[o]), s_wire(o)), ('Benched', gr(LG[o]), s_bench(o)), ('Earned', luckchip(o), s_luck(o))]) + '</div>'
            + bar('His weeks', 'Game, then the median') + '<div class="wkr hd"><span></span><span>Opponent</span><span>Score</span><span>Game</span><span>Median</span></div>' + weeks
            + bar('His roster', 'By position, with the group&rsquo;s league rank') + roster(o)
            + bar('His auction', '$200 is worth $%d today' % (200 + SUR[o])) + PKHD + ''.join(pickrow(r) for r in BYO[o])
            + bar('His claims', '$%d left of $%d' % (BANK[o], FAAB)) + (''.join(claimrow(c) for c in cs) or '<p class="say">He hasn\'t won a claim.</p>') + '</div><div class="pcar">' + career(o) + '</div></article>')
def office(o):
    c = CAR[o]; first = c['g'][0]['sn']
    won = [sn for sn in sorted(FIN) if FIN[sn]['champ'] == o]; last = [sn for sn in sorted(FIN) if FIN[sn]['last'] == o]
    extra = (' He won the title in %s.' % plist(won) if won else '') + (' He finished last in %s.' % plist(last) if last else '')
    car = ('<div class="rk hcar"><u>%d</u><span>of 12 since %s<br>%d-%d in games</span></div>' % (crank('app', o), first, c['w'], c['l'])
           + '<p class="hl hcar">He\'s %d-%d against the whole league and has averaged %.1f a week.%s</p>' % (c['apw'], c['apl'], c['avg'], extra))
    h = _office(o)
    assert h.count('<div class="rk">') == 1 and h.count('<p class="hl">') == 1 and h.count('<div class="acts">') == 1
    h = h.replace('<div class="rk">', '<div class="rk h26">').replace('<p class="hl">', '<p class="hl h26">').replace('<div class="acts">', car + '<div class="acts">')
    return h.replace('<a href="#career-%s">Career &rsaquo;</a>' % slug(o), '')
def v_twelve():
    grid = '<div class="grid" id="grid">' + ''.join('<a class="tile" href="#o-%s" style="%s;background-image:url(fo/%s.jpg)"><u>%d</u><span class="plate">%s</span></a>' % (slug(o), oc(o), slug(o), POSN[o], e(o)) for o in ORDER) + '</div>'
    opts = ''.join('<option value="%s">%s</option>' % (slug(x), e(x)) for x in sorted(OWNERS))
    pick = '<div class="vsp" id="vsp"><label>Compare <select id="va"><option value="">pick one</option>%s</select></label><label>with <select id="vb"><option value="">pick one</option>%s</select></label></div>' % (opts, opts)
    return '<section class="view" id="v-twelve">' + pick + grid + ''.join(office(o) for o in ORDER) + '<div id="vs"></div></section>'

# ---------------- view: players ----------------
def v_players():
    P = {}
    def add(pid, name, pos, when, text):
        d = P.setdefault(str(pid), {'name': name, 'pos': pos, 'ev': []}); d['ev'].append((when, text))
    for r in ROWS:
        add(r['id'], r['player'], r['pos'], 0, '%s drafted him for $%d and he\'s worth $%d today, with %.1f points on that roster.' % (olink(r['owner']), r['price'], r['value'], r['pts']))
    for w in WEEKS:
        k = w['week']
        for c in w['waivers']:
            if c['status'] == 'complete':
                ls = losers(k, c['player'], c['owner'])
                add(c['id'], c['player'], c['pos'], k + .1, '%s claimed him in Week %d for $%d%s.' % (olink(c['owner']), k, c['bid'], (', outbidding ' + plist('%s ($%d)' % x for x in ls)) if ls else ''))
        for c in w['free_pickups']:
            if c['status'] == 'complete': add(c['id'], c['player'], c['pos'], k + .2, '%s picked him up for nothing in Week %d.' % (olink(c['owner']), k))
        for c in w['drops']: add(c['id'], c['player'], c['pos'], k + .3, '%s cut him in Week %d.' % (olink(c['owner']), k))
    byp = {}
    for c in S.get('next_waivers', []): byp.setdefault(c['id'], []).append(c)
    for pid, rs in byp.items():
        win = [r for r in rs if r['status'] == 'complete']; lose = sorted([r for r in rs if r['status'] != 'complete'], key=lambda r: -r['bid'])
        if win: add(pid, rs[0]['player'], rs[0]['pos'], NXT + .1, '%s claimed him in Week %d for $%d%s.' % (olink(win[0]['owner']), NXT, win[0]['bid'], (', outbidding ' + plist('%s ($%d)' % (r['owner'], r['bid']) for r in lose if r['owner'] != win[0]['owner'])) if [r for r in lose if r['owner'] != win[0]['owner']] else ''))
        else: add(pid, rs[0]['player'], rs[0]['pos'], NXT + .1, '%s bid %s on him in Week %d and didn\'t get him.' % (plist(olink(r['owner']) for r in lose), plist('$%d' % r['bid'] for r in lose), NXT))
    held = {pid: o for o in OWNERS for pid in roster_ids(WEEKS, o)}
    out = ''
    for pid, d in sorted(P.items(), key=lambda kv: kv[1]['name']):
        ev = ' '.join(t for _, t in sorted(d['ev'], key=lambda x: x[0]))
        now = ('He\'s on %s\'s roster.' % olink(held[pid])) if pid in held else 'Nobody has him.'
        out += '<div class="cl nog pp" id="p-%s" data-n="%s">%s<div><b>%s<small>%s</small></b><p>%s %s</p></div></div>' % (pid, e(d['name'].lower()), hs(pid, 40), e(d['name']), d['pos'], ev, now)
    return ('<section class="view" id="v-players">' + bar('Any player', '%d drafted, claimed or cut this season' % len(P))
            + '<a id="qall" href="#players" hidden>Look up another player</a><div id="plist">%s</div><p class="say" id="qhint">Type any part of a name in the box above to see who drafted him, who claimed him and who cut him.</p><p class="say" id="qnone" hidden>Nobody by that name has been drafted, claimed or cut this season.</p></section>' % out)

# ---------------- frames: whole existing pages carried in, each styled only by its own stylesheet ----------------
HOME = 'https://bloodsweatandminibeers.com/'
FIX = {'records': '.rn{padding:2px 12px 9px;font:500 12.5px/1.38 Barlow,system-ui,sans-serif;color:#4a5673}.recs{align-items:start}.rec .ph{align-self:stretch}.ld{margin-bottom:10px}.ld .dh{margin-top:0}.ld .lr{display:grid;grid-template-columns:16px 1fr auto;gap:8px;padding:4px 0;border-bottom:1px solid #8a94ad44}.ld .lr b{opacity:.6}.ld .lr i{font-style:normal;font-size:12px;opacity:.65;margin-left:4px}.ld .lr em{font-style:normal;font-weight:700}.rd .bxs{gap:14px}.rd .bx{flex:1;min-width:130px}.rd .bx>b{margin-bottom:4px}.bx .pl{display:flex;align-items:center;gap:6px;padding:2px 0;font-size:12.5px}.bx .pl .hs{width:20px;height:20px;border-radius:50%;object-fit:cover;background:#c9d3dd;flex:none}.bx .pl span{min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.bx .pl em{margin-left:auto;font-style:normal;font-weight:600}.fbody{background:none!important;min-height:0!important}.pg{margin:0 auto!important;padding-top:14px!important;box-shadow:none!important}.mast,.back{display:none!important}.tabs{position:static!important}',
       'owner': '.fbody{min-height:0!important;padding-top:14px}',
       'rules': '.fbody{min-height:0!important;padding-top:14px}section{scroll-margin-top:64px}h2{display:flex;align-items:center;gap:.4em}h2 .lk{margin-left:auto;flex:none;white-space:nowrap;padding:3px 8px 2px;border:1px solid currentColor;background:none;color:inherit;font:700 11px Verdana,sans-serif;letter-spacing:.06em;text-transform:uppercase;cursor:pointer;opacity:.75}h2 .lk.ok{opacity:1;background:#ffd400;color:#000;border-color:#ffd400}'}
RBSRC = os.environ.get('MBM_RB_SRC') or os.path.join(ROOT, 'data', 'records_src.html')   # the Record Book as gen3.py writes it; not a page on the site any more
def frame(path, key, kind):
    h = open(RBSRC if path == 'records.html' else os.path.join(SRC, path)).read()
    css = ''.join(m for m in re.findall(r'<style[^>]*>(.*?)</style>', h, flags=re.S) if '#sitenav' not in m)
    body = h[h.index('<body'):]; cls = re.search(r'<body[^>]*class="([^"]*)"', body); cls = cls.group(1) if cls else ''
    body = re.sub(r'<body[^>]*>|</body>|</html>', '', body)
    body = re.sub(r'<nav id="sitenav".*?</nav>', '', body, flags=re.S); body = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', body, flags=re.S); body = re.sub(r'<link[^>]*>', '', body)
    body = re.sub(r'<div class="(top|links)">.*?</div>', '', body, flags=re.S)
    css = re.sub(r':root\b', ':host', css); css = re.sub(r'(?<![\w.#-])html(?=[\s{,.:\[])', ':host', css); css = re.sub(r'(?<![\w.#-])body(?=[\s{,.:\[])', '.fbody', css)
    css = css.replace('../img/', 'img/'); body = body.replace('../img/', 'img/')
    def href(m):
        u = m.group(1)
        if u.startswith(('http', '#')): return m.group(0)
        u = u.replace('../', '')
        if kind == 'owner' and '/' not in u and u != 'index.html': return 'href="#o-%s"' % u[:-5]
        if u.startswith('owners/') and u != 'owners/index.html': return 'href="#o-%s"' % u[7:-5]
        return 'href="%s"' % {'records.html': '#records', 'rules.html': '#rules', 'frontoffice.html': '#week', 'owners/index.html': '#twelve'}.get(u, ('#twelve' if kind == 'owner' and u == 'index.html' else HOME + ('' if u == 'index.html' else u)))
    body = re.sub(r'href="([^"]*)"', href, body)
    if kind == 'rules':
        n = [0]
        def sec(m): n[0] += 1; return '<section id="r%d">' % n[0]
        body = re.sub(r'<section>', sec, body)
        n[0] = 0
        def h2(m): n[0] += 1; return '<button class="lk" data-l="rules-r%d">Copy link</button></h2>' % n[0]
        body = re.sub(r'</h2>', h2, body)
    return '<template id="f-%s" data-kind="%s"><style>%s%s</style><div class="fbody %s">%s</div></template>' % (key, kind, css, FIX[kind], cls, body)
ENRICHED = []; TRIED = []
def _divend(h, i):
    """Index just past the </div> that closes the <div> opening at i."""
    depth = 0
    for m in re.finditer(r'<div\b|</div>', h[i:]):
        depth += 1 if m.group(0) != '</div>' else -1
        if depth == 0: return i + m.end()
    return len(h)
def season_td_rows(EZR):
    """Each owner's touchdowns in each finished season. The Record Book's "Most touchdowns in a season" card leaves the
    season in play out, so the next four under it do too; otherwise they vanish once this season's leader passes the mark."""
    cur = str(EZR.get('season'))
    return [{'v': v, 'who': o, 'sn': str(sn), 'wk': 0} for sn, d in EZR.get('season_by', {}).items() if str(sn) != cur for o, v in d.items()]
def enrich_records(h):
    raw = {(str(g['season']), g['week'], g['owner']): g for g in load('data/raw/history/allgames.json', []) if not g.get('playoff')}
    G = []
    for r in CG:
        x = dict(r); g = raw.get((r['sn'], r['wk'], r['o']))
        if g: x['bn'] = sum((v or 0) for q, v in g['pp'].items() if q not in g['starters'])
        else: x['bn'] = sum(b['pts'] for b in WEEKS[[w['week'] for w in WEEKS].index(r['wk'])]['teams'][r['o']]['bench'])
        G.append(x)
    G.sort(key=lambda r: (int(r['sn']), r['wk']))
    BY = {(r['sn'], r['wk'], r['o']): r for r in G}
    def wk(r): return 'Week %d, %s' % (r['wk'], r['sn']) if r.get('wk') else r['sn']
    def one(r, v, who=None): return {'v': v, 'who': who or r['o'], 'sn': r['sn'], 'wk': r['wk']}
    won = [r for r in G if r['win']]; lost = [r for r in G if r['pts'] < r['opp_pts']]
    over = lambda r: '%s over %s' % (r['o'], r['opp']); both = lambda r: '%s and %s' % (r['o'], r['opp'])
    f2 = lambda v: '%.2f' % v
    specs = [('Highest score', [one(r, r['pts']) for r in G], True, f2), ('Lowest score', [one(r, r['pts']) for r in G], False, f2),
             ('Biggest win', [one(r, r['pts'] - r['opp_pts'], over(r)) for r in won], True, f2), ('Closest game', [one(r, r['pts'] - r['opp_pts'], over(r)) for r in won], False, f2),
             ('Most points in a loss', [one(r, r['pts']) for r in lost], True, f2), ('Fewest points in a win', [one(r, r['pts']) for r in won], False, f2),
             ('Most points on the bench', [one(r, r['bn']) for r in G], True, f2),
             ('Highest combined score', [one(r, r['pts'] + r['opp_pts'], both(r)) for r in won], True, f2), ('Lowest combined score', [one(r, r['pts'] + r['opp_pts'], both(r)) for r in won], False, f2)]
    seas = {}
    for r in G:
        a = seas.setdefault((r['o'], r['sn']), {'pts': 0.0, 'pa': 0.0, 'n': 0, 'w': 0}); a['pts'] += r['pts']; a['pa'] += r['opp_pts']; a['n'] += 1; a['w'] += r['win']
    done = [(k, a) for k, a in sorted(seas.items(), key=lambda kv: kv[0][1]) if k[1] != CUR]
    def sone(k, a, v): return {'v': v, 'who': k[0], 'sn': k[1], 'wk': 0}
    rec = lambda v: '%d-%d' % (round(v[0] * v[2]), v[2] - round(v[0] * v[2]))
    specs += [('Most points in a season', [sone(k, a, a['pts']) for k, a in done], True, f2), ('Highest average in a season', [sone(k, a, a['pts'] / a['n']) for k, a in sorted(seas.items(), key=lambda kv: kv[0][1])], True, f2),
              ('Most points against in a season', [sone(k, a, a['pa']) for k, a in done], True, f2),
              ('Best regular season', [sone(k, a, (a['w'] / float(a['n']), a['pts'], a['n'])) for k, a in done], True, rec), ('Worst regular season', [sone(k, a, (a['w'] / float(a['n']), a['pts'], a['n'])) for k, a in done], False, rec)]
    cnt = {'Most weeks as the top scorer': {}, 'Most weeks as the low scorer': {}, 'Most 150-point games': {}}
    for r in G:
        if r['apl'] == 0: cnt['Most weeks as the top scorer'][r['o']] = cnt['Most weeks as the top scorer'].get(r['o'], 0) + 1
        if r['apw'] == 0: cnt['Most weeks as the low scorer'][r['o']] = cnt['Most weeks as the low scorer'].get(r['o'], 0) + 1
        if r['pts'] >= 150: cnt['Most 150-point games'][r['o']] = cnt['Most 150-point games'].get(r['o'], 0) + 1
    for lab, d in cnt.items(): specs.append((lab, [{'v': v, 'who': o, 'sn': '', 'wk': 0} for o, v in d.items()], True, lambda v: '%d' % v))
    # ---- the Ice Book: every Ice on record (a starter at zero or below, or an empty slot), then the same ladders ----
    ICE = []
    for (sn, wkn, o), g in sorted(raw.items(), key=lambda kv: (int(kv[0][0]), kv[0][1])):
        for q in g['starters']:
            v = 0 if (not q or q == '0') else (g['pp'].get(q, 0) or 0)
            if v <= 0: ICE.append({'sn': sn, 'wk': wkn, 'o': o, 'pid': str(q or '0'), 'pts': v, 'win': g['pts'] > g['opp_pts']})
    for w in WEEKS:
        for i in w.get('ices', []):
            t = w['teams'][i['owner']]; ICE.append({'sn': CUR, 'wk': w['week'], 'o': i['owner'], 'pid': str(i.get('id') or '0'), 'pts': i.get('pts', 0) or 0, 'win': t['pts'] > t['opp_pts']})
    def ipos(q): return 'DEF' if q.isalpha() else (PJ.get(q) or {}).get('position') or ''
    def iname(q): return 'Empty slot' if q == '0' else pname(q)
    def tally(keyf, items=None):
        d = {}
        for x in (ICE if items is None else items):
            k = keyf(x)
            if k is not None: d[k] = d.get(k, 0) + 1
        return d
    ival = lambda v: '%d' % v
    def owners_rows(d): return [{'v': v, 'who': o, 'sn': '', 'wk': 0} for o, v in d.items()]
    seas_i = tally(lambda x: (x['o'], x['sn'])); week_i = tally(lambda x: (x['o'], x['sn'], x['wk']))
    specs.append(('Most Ices in a season', [{'v': v, 'who': k[0], 'sn': k[1], 'wk': 0} for k, v in seas_i.items()], True, ival, 1))
    specs.append(('Most Ices in one week', [{'v': v, 'who': k[0], 'sn': k[1], 'wk': k[2]} for k, v in week_i.items()], True, ival, 1))
    specs.append(('Lowest Ice ever', [{'v': x['pts'], 'who': '%s for %s' % (iname(x['pid']), x['o']), 'sn': x['sn'], 'wk': x['wk']} for x in ICE], False, f2, 1))      # several Ices share the low mark, so no since-when line
    specs.append(('Most Ices by one player', [{'v': v, 'who': iname(k), 'sn': '', 'wk': 0} for k, v in tally(lambda x: x['pid'] if x['pid'] != '0' else None).items()], True, ival, 1))
    specs.append(('Most Ices in games they still won', owners_rows(tally(lambda x: x['o'] if x['win'] else None)), True, ival, 1))
    specs.append(('Most weeks with two or more Ices', owners_rows(tally(lambda k: k[0] if week_i[k] >= 2 else None, list(week_i))), True, ival, 1))
    specs.append(('Most kicker Ices', owners_rows(tally(lambda x: x['o'] if ipos(x['pid']) == 'K' else None)), True, ival, 1))
    specs.append(('Most defense Ices', owners_rows(tally(lambda x: x['o'] if ipos(x['pid']) == 'DEF' else None)), True, ival, 1))
    iced_wk = set((x['o'], x['sn'], x['wk']) for x in ICE); runs_hit = []; runs_dry = []
    for o in OWNERS:
        tl = [r for r in G if r['o'] == o]; hit = dry = 0; bh = bd = (0, None)
        for r in tl:
            if (o, r['sn'], r['wk']) in iced_wk: hit += 1; dry = 0
            else: dry += 1; hit = 0
            if hit > bh[0]: bh = (hit, r)
            if dry > bd[0]: bd = (dry, r)
        if bh[1]: runs_hit.append({'v': bh[0], 'who': o, 'sn': bh[1]['sn'], 'wk': bh[1]['wk']})
        if bd[1]: runs_dry.append({'v': bd[0], 'who': o, 'sn': bd[1]['sn'], 'wk': bd[1]['wk']})
    specs.append(('Longest Ice streak', runs_hit, True, ival, 1)); specs.append(('Longest Ice drought', runs_dry, True, ival, 1))
    # win and losing streaks: each owner's longest run inside one season, dated by its last week
    for lab, want in (('Longest win streak', True), ('Longest losing streak', False)):
        rows_ = []
        for o in OWNERS:
            best_ = (0, None); run_ = 0; psn = None
            for r in [x for x in G if x['o'] == o]:
                if r['sn'] != psn: run_ = 0; psn = r['sn']
                ok = r['win'] if want else (r['pts'] < r['opp_pts'])
                run_ = run_ + 1 if ok else 0
                if run_ > best_[0]: best_ = (run_, r)
            if best_[1]: rows_.append({'v': best_[0], 'who': o, 'sn': best_[1]['sn'], 'wk': best_[1]['wk']})
        specs.append((lab, rows_, True, ival, 1))
    # ---- the End Zone: touchdown records, from the lists build/endzone.py keeps ----
    EZR = load('data/endzone_records.json', {}) or {}
    if EZR:
        specs.append(('Most touchdowns in a week', [{'v': x['n'], 'who': x['owner'], 'sn': str(x['season']), 'wk': x['week']} for x in EZR.get('week_owner', [])], True, ival, 1))
        specs.append(('Most by one starter in a week', [{'v': x['n'], 'who': '%s for %s' % (x['player'], x['owner']), 'sn': str(x['season']), 'wk': x['week']} for x in EZR.get('week_player', [])], True, ival, 1))
        specs.append(('Most touchdowns in a season', season_td_rows(EZR), True, ival, 1))
        life = EZR.get('lifetime', {})
        specs.append(('Most 3-touchdown games by a starter', [{'v': sum(d.get(k, 0) for k in ('hat', 'slam', 'fist', 'six')), 'who': o, 'sn': '', 'wk': 0} for o, d in life.items()], True, ival, 1))   # three, four, five and six
        for lab, key in (('Most touchdowns, all time', 'tds'), ('Most weeks with the most touchdowns', 'haul'), ('Most weeks with the most touchdowns left on the bench', 'cooler'),
                         ('Most times kicked to death', 'kicked'), ('Most weeks with the fewest touchdowns', 'low'), ('Most weeks without a touchdown', 'shut')):
            specs.append((lab, [{'v': d.get(key, 0), 'who': o, 'sn': '', 'wk': 0} for o, d in life.items()], True, ival, 1))
    def lineup(r):
        return ''.join('<div class="pl">%s<span>%s</span><em>%.1f</em></div>' % (hs(q, 20), e(pname(q)), v) for q, v in sorted(r['st'], key=lambda x: -x[1]))
    for spec in specs:
        lab, rows, high, fmt = spec[:4]; nonote = len(spec) > 4; TRIED.append(lab)      # a fifth item means: ladder only, the list is not in date order
        tag = '<div class="rl">%s</div>' % lab
        if tag not in h or not rows: continue
        i = h.rfind('<div class="rec', 0, h.index(tag)); j = _divend(h, i)      # the whole card, from its opening tag to its matching close
        card = h[i:j]; m = re.search(r'<div class="rm"><b>(.*?)</b>', card)
        ordered = sorted(rows, key=lambda x: x['v'], reverse=high); top = ordered[0]
        if not m or m.group(1) != fmt(top['v']): continue
        rest = [x for x in ordered if x['v'] != top['v']][:4]
        ladder = '<div class="ld"><div class="dh">The next four</div>' + ''.join('<div class="lr"><b>%d</b><span>%s%s</span><em>%s</em></div>' % (n + 2, e(x['who']), (' <i>%s</i>' % wk(x)) if x['sn'] else '', fmt(x['v'])) for n, x in enumerate(rest)) + '</div>'
        note = ''
        if top['sn'] and not nonote:
            best = None; prev = None; holder = None   # walk the games in order to see who held it before
            for x in rows:
                if best is None or (x['v'] > best if high else x['v'] < best): prev = holder; holder = x; best = x['v']
            note = 'Has stood since %s.' % wk(holder)
            if prev and (prev['sn'] != holder['sn'] if not holder['wk'] else not (prev['sn'] == _FIRST and prev['wk'] <= 2)): note += ' %s took it from %s, who had %s.' % (e(holder['who'].split(' over ')[0].split(' and ')[0]), e(prev['who'].split(' over ')[0].split(' and ')[0]), fmt(prev['v']))
            if top['wk']:
                cur = sorted((x for x in rows if x['sn'] == CUR), key=lambda x: x['v'], reverse=high)
                if holder['sn'] == CUR: note = note.replace('Has stood since', 'Set this season, in').replace(', %s.' % CUR, '.', 1)
                elif cur: note += ' Closest in %s: %s with %s in Week %d, %.2f off.' % (CUR, e(cur[0]['who']), fmt(cur[0]['v']), cur[0]['wk'], abs(cur[0]['v'] - top['v']))
            elif lab == 'Highest average in a season':
                cur = sorted(((k, a) for k, a in seas.items() if k[1] == CUR), key=lambda kv: -kv[1]['pts'] / kv[1]['n'])
                if holder['sn'] == CUR: note = note.replace('Has stood since %s.' % CUR, 'The season is still going.')
                if cur and holder['sn'] != CUR: note += ' Best in %s so far: %s at %.2f.' % (CUR, e(cur[0][0][0]), cur[0][1]['pts'] / cur[0][1]['n'])
        def bx(mm):
            r = BY.get((dh[0], dh[1], mm.group(1)))
            return '<div class="bx"><b>%s %s</b>%s</div>' % (mm.group(1), mm.group(2), lineup(r)) if r else mm.group(0)
        out = ''; dh = (None, None)
        for part in re.split(r'(<div class="dh">\d{4}, wk \d+.*?</div>)', card):
            d = re.match(r'<div class="dh">(\d{4}), wk (\d+)', part)
            if d: dh = (d.group(1), int(d.group(2))); out += part
            else: out += re.sub(r'<div class="bx"><b>(.*?) ([\d.]+)</b><span>.*?</span></div>', bx, part) if dh[0] else part
        card = out
        k = card.index('</div></div></div>', card.index('<div class="rm">')) + 12
        if note: card = card[:k] + '<div class="rn">%s</div>' % note + card[k:]
        if rest:
            if '<div class="rd">' in card: card = card.replace('<div class="rd">', '<div class="rd">' + ladder, 1)
            else:          # a card with nothing to open yet gets its drawer here
                e_ = card.rindex('</div>'); card = card[:e_] + '<div class="rd">' + ladder + '</div>' + card[e_:]
                card = re.sub(r'<div class="rec( fresh)?"', lambda m: '<div class="rec%s has"' % (m.group(1) or ''), card, count=1)
        h = h[:i] + card + h[j:]; ENRICHED.append(lab)
    return h
def wall_fill(h):
    """An Ice the Record Book shows as owed gets its photo if one sits in build/photos/wall/<season>-wk<week>-<owner>.jpg."""
    a = h.find('The Wall, %s' % CUR); b = h.find('Earlier Seasons', a)
    if a < 0 or b < 0: return h
    def fix(m):
        src = os.path.join(HERE, 'photos', 'wall', '%s-wk%s-%s.jpg' % (CUR, m.group(4), slug(m.group(2))))
        if not os.path.exists(src): return m.group(0)
        name = 'wall-%s-wk%s-%s.jpg' % (CUR, m.group(4), slug(m.group(2))); shutil.copy(src, os.path.join(OUT, 'fo', name))
        return '<div class="stk" style="--t:1deg"><div class="pp"><img src="fo/%s" alt=""><i class="no">%s</i></div><b>%s</b><span>%sWeek %s</span></div>' % (name, m.group(1), m.group(2), m.group(3), m.group(4))
    return h[:a] + re.sub(r'<div class="stk mt"><div class="pp"><u>(\d+)</u>owed</div><b>(.*?)</b><span>(.*?)Week (\d+)</span></div>', fix, h[a:b]) + h[b:]
def v_rules():
    """The house rules in the Front Office's own type and boards, read from the Rule Book page (build/rulebook.py writes it from the league's settings)."""
    h = open(os.path.join(SRC, 'rules.html')).read()
    sub = re.search(r'<div class="sub">(.*?)</div>', h); foot = re.search(r'<div class="foot">(.*?)</div>', h)
    secs = re.findall(r'<section>\s*<h2><i>(.*?)</i>(.*?)</h2>(.*?)</section>', h, flags=re.S)
    chips = '<div class="chips">' + ''.join('<a href="#rules-r%d">%s</a>' % (n + 1, t) for n, (_, t, _) in enumerate(secs)) + '</div>'
    out = ''
    for n, (rom, title, body) in enumerate(secs):
        rules = re.findall(r'<li>(.*?)</li>', body, flags=re.S)
        blk = ''.join('<div class="ru"><b>%d</b><p>%s</p></div>' % (k + 1, r) for k, r in enumerate(rules))
        tables = re.findall(r'<h3>(.*?)</h3>\s*<table class="sc">(.*?)</table>', body, flags=re.S)
        if tables:
            cards = ''
            for name, t in tables:
                rows = ''
                for lab, val in re.findall(r'<tr><td>(.*?)</td><td>(.*?)</td></tr>', t, flags=re.S):
                    v = val.strip(); rows += '<div class="sr"><span>%s</span><em class="%s">%s</em></div>' % (lab, 'dn' if v.startswith('-') else '', v)
                cards += '<div class="scg"><h3 class="sub">%s</h3>%s</div>' % (name, rows)
            blk += '<div class="scs">' + cards + '</div>'
        extra = re.sub(r'<ol class="rl">.*?</ol>|<h3>.*?</h3>\s*<table class="sc">.*?</table>', '', body, flags=re.S).strip()
        if extra: blk += '<div class="say">' + extra + '</div>'
        out += bar('%s. %s' % (rom, title), '', 'rules-r%d' % (n + 1)) + blk
    return ('<section class="view" id="v-rules"><p class="say rlede"><b>House rules.</b> %s</p>' % (sub.group(1) if sub else '') + chips + out
            + ('<p class="key">%s</p>' % foot.group(1) if foot else '') + '</section>')
def frames():
    out = wall_fill(enrich_records(frame('records.html', 'records', 'records')))
    return out
H2H_JS = (re.search(r'<script>(window\.H2H=.*?)</script>', open(RBSRC).read(), re.S) or [None, 'window.H2H=null'])[1].rstrip(';') + ';'

# ---------------- data for the comparison ----------------
def champs(o): return sum(1 for h in S.get('history', []) if h.get('champ') == o)
DATA = {'o': {slug(o): {'n': o, 'rank': POSN[o], 'rec': REC[o], 'w': ST[o]['w'], 'sr': SRANK[o], 'pf': round(ST[o]['pf'], 1), 'ap': '%d-%d' % tuple(AP[o]), 'apw': AP[o][0], 'sur': SUR[o], 'dg': DG[o],
                           'wp': round(WPTS[o], 1), 'wl': WL[o] or '', 'left': round(BLEFT[o], 1), 'luck': LUCK[o], 'bank': BANK[o], 'ice': ICES[o], 'ati': AT['ices'].get(o, 0), 'ch': champs(o),
                           'car': next(('%d-%d' % (r['w'], r['l']) for r in AT['standings'] if r['owner'] == o), '')} for o in OWNERS},
        'h2h': {slug(a): {slug(b): v for b, v in d.items()} for a, d in AT['h2h'].items()}, 'meet': {}, 'next': {}}
for k, ms in AT['meetings'].items():
    a, b = k.split('|'); DATA['meet'][slug(a) + '|' + slug(b)] = [[m['season'], m['week'], 1 if m['won'] else 0] for m in ms]
for wk, games in S['schedule'].items():
    if int(wk) >= NXT:
        for a, b in games:
            key = '|'.join(sorted([slug(a), slug(b)]))
            if key not in DATA['next']: DATA['next'][key] = int(wk)

# the Clean look (Tanner's pick, 2026-11-16) is a sheet of overrides on top of office.css; the Record Book frame has its own. Delete these two lines to go back to navy.
CSS = open(os.path.join(HERE, 'office.css')).read() + open(os.path.join(HERE, 'office_clean.css')).read()
FIX['records'] += open(os.path.join(HERE, 'office_clean_records.css')).read()
JS = open(os.path.join(HERE, 'office.js')).read()
FONTS = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:ital,wght@0,600;0,700;0,800;1,600;1,700;1,800&family=Barlow:wght@400;500;600&family=Caveat:wght@600;700&family=Graduate&family=Yellowtail&family=Archivo+Narrow:wght@400;600;700&family=Fraunces:opsz,wght@9..144,900&family=Oswald:wght@500;600&family=Courier+Prime:wght@400;700&display=swap">'
def page():
    body = ('<div class="pg"><header class="mast"><span class="pl">Blood, Sweat &amp; Mini Beers</span><h1>Front Office</h1><span class="wk">Week %d, %s</span></header>' % (NXT, S['league']['season'])
            + '<nav class="tabs" id="tabs"><a href="#week" data-v="week">This Week</a><a href="#season" data-v="season">Season</a><a href="#twelve" data-v="twelve">The Twelve</a><a href="#records" data-v="records">Records</a><a href="#rules" data-v="rules">Rules</a></nav>'
            + v_week() + v_season() + v_twelve() + '<section class="view" id="v-records"><div class="frame" data-f="records"></div></section>' + v_rules()
            + '</div>' + frames())
    doc = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>The Front Office</title>'
           + FONTS + '<style>' + CSS + '</style></head><body>' + body + '<script>' + H2H_JS + 'var DATA=' + json.dumps(DATA, separators=(',', ':')) + ';' + JS + '</script></body></html>')
    return doc

if __name__ == '__main__':
    doc = page()
    assert '—' not in re.sub(r'<[^>]+>', '', doc), 'em dash in page text'
    tmp = os.path.join(OUT, 'office.html.tmp'); open(tmp, 'w').write(doc); os.replace(tmp, os.path.join(OUT, 'office.html'))
    print('record cards extended: %d of %d tried; not matched: %s' % (len(ENRICHED), len(TRIED), ', '.join(x for x in TRIED if x not in ENRICHED) or 'none'))
    print('office: %d KB -> %s | %d player photos | order %s' % (len(doc) // 1024, os.path.join(OUT, 'office.html'), len([v for v in _have.values() if v]), ', '.join(ORDER)))
