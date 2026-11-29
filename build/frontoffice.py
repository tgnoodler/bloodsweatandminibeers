"""The Front Office: the season's performance desk.

One board, rebuilt every Wednesday: the twelve teams in power order (build/power.py's strength, 1 to 12, no ties), each with
the model's range on a shared 1 to 12 lane and his movement since last Wednesday. Under it, the week's worst lineup calls, a
dossier per owner with the evidence behind the number (what he drafted, what he claimed, what he benched, whether his record
is earned), the receipts, the trade ledger, who has what, and how it all works.

Standalone: reads data/season.json, data/power/latest.json (+ the previous week's file), data/draft_status.json,
data/gm/gm_page_wk<N>.json for rosters, and the cached photos in build/photos. Writes one self-contained HTML file.

Usage: python3 build/frontoffice.py [--out PATH]      (default site/frontoffice.html)
"""
import json, os, sys, base64, statistics, html, datetime, re

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join(ROOT, 'site', 'frontoffice.html')
def load(p, d=None):
    try: return json.load(open(os.path.join(ROOT, p)))
    except Exception: return d

S = load('data/season.json'); W = S['league']['last_scored_week']; NXT = S['league']['current_week']
OWNERS = list(S['owners'].values()); ST = {r['owner']: r for r in S['standings']}
PW = load('data/power/latest.json'); PREV = load(f"data/power/wk{PW['week'] - 1}.json")
DS = load('data/draft_status.json')
GM = load(f"data/gm/gm_page_wk{PW['week']}.json") or load(f'data/gm/gm_page_wk{NXT}.json')
FAAB = S['league']['faab']

# ---------------- images ----------------
IMG = os.path.join(HERE, 'photos')
def b64(path, mime): return f'data:{mime};base64,' + base64.b64encode(open(path, 'rb').read()).decode()
def slug(n): return n.lower().replace(' ', '-')
_hs = {}
def headshot(pid, pos):
    if pid in _hs: return _hs[pid]
    f = os.path.join(IMG, 'teams', f'{pid}.png') if pos == 'DEF' or not str(pid).isdigit() else os.path.join(IMG, 'players', f'{pid}.jpg')
    _hs[pid] = b64(f, 'image/png' if f.endswith('.png') else 'image/jpeg') if os.path.exists(f) else None
    return _hs[pid]
def hs(pid, pos, s=30):
    src = headshot(pid, pos)
    return f'<img class="hs" src="{src}" alt="" style="width:{s}px;height:{s}px">' if src else f'<span class="hs ini" style="width:{s}px;height:{s}px">{pos}</span>'
OWNER_CSS = ''.join(f'.o-{slug(n)}{{background-image:url({b64(os.path.join(IMG, "owner-" + slug(n) + ".jpg"), "image/jpeg")})}}'
                    for n in OWNERS if os.path.exists(os.path.join(IMG, f'owner-{slug(n)}.jpg')))
def av(n, s=34): return f'<span class="av o-{slug(n)}" style="width:{s}px;height:{s}px"></span>'
def e(t): return html.escape(str(t), quote=False)
def ordn(n): return f'{n}{"th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")}'
WORD = {1: 'first', 2: 'second', 3: 'third', 4: 'fourth', 5: 'fifth', 6: 'sixth', 7: 'seventh', 8: 'eighth', 9: 'ninth', 10: 'tenth', 11: 'eleventh', 12: 'last'}
def pts(x): return f'{x:.1f}'
def money(v): return '$0' if abs(v) < 0.5 else f'{"+" if v > 0 else "-"}${abs(v):.0f}'
def pill(pos): return f'<span class="pill {pos}">{pos}</span>'
def short(name): return name.split(' ', 1)[1] if ' ' in name and not name.endswith('DEF') else name
ICONS = ('<svg width="0" height="0" style="position:absolute"><defs>'
         '<symbol id="btl" viewBox="0 0 9 16"><path d="M3 0h3v3.2l1.6 2.2c.3.4.4.8.4 1.3V14.5A1.5 1.5 0 0 1 6.5 16h-4A1.5 1.5 0 0 1 1 14.5V6.7c0-.5.1-.9.4-1.3L3 3.2z"/></symbol>'
         '<symbol id="jacket" viewBox="0 0 32 32"><path d="M11 3 3 7l-1 9 4 1-1 12h9V16l2 3 2-3v13h9L26 17l4-1-1-9-8-4-5 6z"/><path d="M13 12l3 4 3-4v-2l-3 3-3-3z" fill="#f4ecd8" opacity=".85"/><circle cx="16" cy="21" r="1.1" fill="#F2C14E"/><circle cx="16" cy="25" r="1.1" fill="#F2C14E"/></symbol>'
         '<symbol id="suit" viewBox="0 0 32 32"><path d="M9 2h3v6h8V2h3v10l2 3v15h-7l-2-9-2 9H7V15l2-3z"/><rect x="12" y="10" width="8" height="3" rx=".5" fill="#F1E9D2"/></symbol>'
         '</defs></svg>')
def ico(name, cls=''): return f'<svg class="ico {name} {cls}"><use href="#{name}"/></svg>'
def bottles(o): n = S['ice_tally'].get(o, {}).get('total', 0); return ''.join(ico('btl', 'b') for _ in range(n))

# ---------------- the board: rank 1 to 12 by strength ----------------
R = PW['ranking']
ORDER = sorted(OWNERS, key=lambda o: -R[o]['strength'])
POSN = {o: i + 1 for i, o in enumerate(ORDER)}
PPOS = {o: i + 1 for i, o in enumerate(sorted(OWNERS, key=lambda o: -PREV['ranking'][o]['strength']))} if PREV else {}
def move(o): return (PPOS[o] - POSN[o]) if o in PPOS else None
REC = {o: f"{ST[o]['w']}-{ST[o]['l']}" for o in OWNERS}
def flap(v, cls='', prev=None, style=''):
    return f'<span class="flap {cls}" data-v="{e(v)}"{(" data-p=" + chr(34) + e(prev) + chr(34)) if prev is not None else ""} style="{style}"><b>{v}</b></span>'
def mflap(o, cls=''):
    m = move(o)
    if m is None or abs(m) < 2: return f'<span class="flap mv {cls}"><i class="flat"></i></span>'
    return f'<span class="flap mv {cls} {"up" if m > 0 else "dn"}"><b>{"&#9650;" if m > 0 else "&#9660;"}{abs(m)}</b></span>'
def lane(o):
    p = POSN[o]; lo, hi = min(R[o]['lo'], p), max(R[o]['hi'], p)
    return '<span class="lane">' + ''.join(f'<i class="{"me" if c == p else "on" if lo <= c <= hi else ""}" style="--d:{c}"></i>' for c in range(1, 13)) + '</span>'
def board():
    rows = []
    for i, o in enumerate(ORDER):
        rows.append(f'<a class="row" href="#o-{slug(o)}" style="--r:{i}">{flap(POSN[o], "rk")}{av(o)}'
                    f'<span class="nm"><b>{e(o)}</b><small>{REC[o]}{bottles(o)}</small></span>{lane(o)}{mflap(o)}</a>')
    return '<div class="board">' + ''.join(rows) + '</div>'

# ---------------- the line under the board (facts only) ----------------
AP = {o: ST[o]['allplay'] for o in OWNERS}
APRANK = {o: i + 1 for i, o in enumerate(sorted(OWNERS, key=lambda o: -AP[o][0]))}
RECRANK = {o: ST[o]['rank'] for o in OWNERS}
def autoline():
    units = []
    if PPOS:
        ms = [(move(o), o) for o in OWNERS if move(o) is not None]
        up = max(ms); dn = min(ms)
        if up[0] >= 2: units.append(f'{up[1]} moved up {up[0]} places to {WORD[POSN[up[1]]]}.')
        if dn[0] <= -2: units.append(f'{dn[1]} fell {-dn[0]} places to {WORD[POSN[dn[1]]]}.')
        first = ORDER[0]; pfirst = min(PPOS, key=PPOS.get)
        if first != pfirst: units.append(f'{first} is first. {pfirst} was first last week.')
    best = max(ST[o]['w'] for o in OWNERS); top = sorted([o for o in OWNERS if ST[o]['w'] == best], key=POSN.get)
    if len(top) >= 2 and POSN[top[-1]] - POSN[top[0]] >= 2:
        a, b = top[0], top[-1]
        units.append(f'{a} and {b} are both {REC[a]}; {b} is {WORD[POSN[b]]}.')
    gaps = sorted(((APRANK[o] - RECRANK[o], o) for o in OWNERS), reverse=True)
    if gaps and gaps[0][0] >= 4:
        o = gaps[0][1]; units.append(f'{o} is {REC[o]} with the fewest points in the league.' if APRANK[o] == 12 and min(OWNERS, key=lambda x: ST[x]["pf"]) == o else f'{o} is {REC[o]} with the {"worst" if APRANK[o] == 12 else ordn(APRANK[o])} all-play record in the league.')
    over = [o for o in OWNERS if POSN[o] <= 4 and ST[o]['rank'] >= 8]
    if over:
        o = over[0]; units.append(f'{o} is {REC[o]} and {WORD[POSN[o]]}.')
    return ' '.join(units[:3])

# ---------------- the evidence ----------------
WEEKS = S['weeks']
def eff(o):
    p = sum(w['teams'][o]['pts'] for w in WEEKS); b = sum(w['teams'][o]['best_pts'] for w in WEEKS); return p / b, b - p
EFF = {o: eff(o) for o in OWNERS}
EFFRANK = {o: i + 1 for i, o in enumerate(sorted(OWNERS, key=lambda o: -EFF[o][0]))}
CALLS = {o: [] for o in OWNERS}
for w in WEEKS:
    for c in w['lineup_calls']: CALLS[c['owner']].append(dict(c, week=w['week']))
def flipnote(c):
    f = c.get('flipped') or []
    return 'Cost him both.' if 'h2h' in f and 'median' in f else 'Cost him the game.' if 'h2h' in f else 'Cost him the median win.' if 'median' in f else ''
def callrow(c, who=True):
    n = flipnote(c)
    return (f'<div class="call">{hs(c["started_id"], c["started_pos"], 30)}<span class="ov">over</span>{hs(c["benched_id"], c["benched_pos"], 30)}'
            f'<p>{(e(c["owner"]) + " started") if who else "Started"} {e(c["started"])} at {pts(c["started_pts"])} over {e(c["benched"])} at {pts(c["benched_pts"])}. '
            f'<b>{pts(c["gain"])} left.</b>{(" <em>" + n + "</em>") if n else ""}{"" if who else " <span class=dim>Week " + str(c["week"]) + ".</span>"}</p></div>')
def bench_section():
    calls = sorted(WEEKS[-1]['lineup_calls'], key=lambda c: -c['gain'])[:3]
    return (f'<section id="bench"><h2>Left on the bench <span>Week {W}</span></h2>' + ''.join(callrow(c) for c in calls) + '</section>')

# auction, from season.json rows rounded to whole dollars the way the old page did
ROWS = [dict(r) for r in S['auction']['rows']]
for r in ROWS: r['value'] = round(r['value']); r['surplus'] = r['value'] - r['price']
BYO = {o: sorted([r for r in ROWS if r['owner'] == o], key=lambda r: -r['surplus']) for o in OWNERS}
SUR = {o: sum(r['surplus'] for r in BYO[o]) for o in OWNERS}
DRANK = {o: i + 1 for i, o in enumerate(sorted(OWNERS, key=lambda o: -SUR[o]))}
_mu = statistics.mean(SUR.values()); _sd = statistics.pstdev(SUR.values()) or 1
def dgrade(o):
    z = (SUR[o] - _mu) / _sd; return 'A' if z >= 1 else 'B' if z >= .3 else 'C' if z >= -.3 else 'D' if z >= -1 else 'F'
GCOL = {'A': '#2E7D4F', 'B': '#2F7FB0', 'C': '#B07A12', 'D': '#C25A16', 'F': '#B3261E'}
def gflap(g, cls='mk'): return f'<span class="flap {cls}" style="color:{GCOL.get(g[0], "#121212")}"><b>{g}</b></span>'
def pickrow(r):
    c = 'pos' if r['surplus'] > 0 else 'neg' if r['surplus'] < 0 else ''
    tag = ' <span class="tag">under the line</span>' if r['value'] <= 1 and r['price'] >= 20 else ' <span class="tag">ceiling</span>' if r.get('capped') else ''
    return (f'<div class="pk">{hs(r["id"], r["pos"], 28)}<span class="pn">{e(r["player"])}{tag}</span>{pill(r["pos"])}'
            f'<span class="nu dim">${r["price"]}</span><span class="nu">${r["value"]}</span><span class="nu {c}"><b>{money(r["surplus"])}</b></span></div>')
PKHEAD = '<div class="pk hd"><span></span><span class="pn"></span><span></span><span class="nu">Paid</span><span class="nu">Worth</span><span class="nu">+/-</span></div>'

# the wire
def _losers(week, player, winner):
    rows = S['next_waivers'] if week == NXT else (S['weeks'][week - 1]['waivers'] if week - 1 < len(S['weeks']) else [])
    return sorted(((r['owner'], r['bid']) for r in rows if r['player'] == player and r['status'] != 'complete' and r['owner'] != winner), key=lambda x: -x[1])
WIRE = [dict(c, losers=_losers(c['week'], c['player'], c['owner'])) for c in S['wire']]; BYC = {o: [c for c in WIRE if c['owner'] == o] for o in OWNERS}
WG = DS['wire'] if DS else {}
def wletter(o):
    g = (WG.get('gpa') or {}).get(o)
    if g is None: return None
    return 'A' if g >= 3.5 else 'B' if g >= 2.5 else 'C' if g >= 1.5 else 'D' if g >= .5 else 'F'
LEFT = {o: FAAB - sum(c['bid'] for c in BYC[o]) for o in OWNERS}
def claimrow(c):
    gr = c['grade']; wk = 'week' if c['held'] == 1 else 'weeks'
    why = f'Never started in {c["held"]} {wk}.' if not c['started'] else f'Started {c["started"]} of {c["held"]} {wk} for {pts(c["pts_started"])}.'
    if c['started'] and c.get('free_started') is not None: why += f' The best free {c["pos"]} scored {pts(c["free_started"])} in those weeks.'
    if c.get('over'): why += f' Paid ${c["over"]} more than the next bid.' if c.get('next_bid') else ''
    if c.get('losers'): why += ' Outbid ' + ', '.join(f'{w} (${b})' for w, b in c['losers']) + '.'
    if c.get('dropped'): why += ' Since cut.'
    return (f'<div class="cl">{gflap(gr if gr != "I" else "I", "sm")}<span class="bid">${c["bid"]}</span>{hs(c["id"], c["pos"], 36)}'
            f'<div><b>{e(c["player"])}</b> {pill(c["pos"])} <span class="dim">Week {c["week"]}</span><p>{why}</p></div></div>')
def register(o):
    bal = FAAB; out = [f'<tr><td></td><td>Opening budget</td><td></td><td>${FAAB}</td></tr>']
    for c in sorted(BYC[o], key=lambda c: c['week']):
        bal -= c['bid']; cut = ' class="cut"' if c.get('dropped') else ''
        out.append(f'<tr{cut}><td>Wk {c["week"]}</td><td>{e(c["player"])}</td><td class="neg">-${c["bid"]}</td><td>${bal}</td></tr>')
    return '<table class="book">' + ''.join(out) + '</table>'

# earned: schedule swap
def h2h_on(o, x):
    """o's head-to-head wins if he had played x's schedule."""
    wins = 0
    for w in WEEKS:
        t = w['teams']; y = t[x]['opp']
        y = x if y == o else y
        wins += t[o]['pts'] > t[y]['pts']
    return wins
SWAP = {o: {x: h2h_on(o, x) for x in OWNERS} for o in OWNERS}

# ---------------- dossiers ----------------
def drow(label, mark, line, body):
    return f'<details class="ev"><summary><span class="lb">{label}</span>{mark}<span class="ln">{line}</span><i class="pl"></i></summary><div class="bd">{body}</div></details>'
def dossier(o):
    p = POSN[o]; r = R[o]
    glyph = ico('jacket', 'jk') if p == 1 else ico('suit', 'st') if p == 12 else ''
    head = (f'<div class="dh">{flap(p, "rk sm")}{av(o, 40)}<div class="dn"><b>{e(o)}{glyph}</b>'
            f'<small>Range {r["lo"]} to {r["hi"]} &middot; {REC[o]}</small></div>{mflap(o, "sm")}</div>')
    # drafted
    g = dgrade(o); picks = BYO[o]; best, worst = picks[0], picks[-1]
    dline = f'{money(SUR[o])} over cost at the auction, {ordn(DRANK[o])} of 12.'
    dbody = (f'<p class="bw">Best buy: <b>{e(best["player"])}</b>, ${best["price"]} for ${best["value"]}. Worst: <b>{e(worst["player"])}</b>, ${worst["price"]} for ${worst["value"]}.</p>'
             + PKHEAD + ''.join(pickrow(x) for x in picks))
    # claimed
    cs = BYC[o]; wl = wletter(o)
    if cs:
        started = sum(c['pts_started'] for c in cs); spent = sum(c['bid'] for c in cs)
        cline = f'{len(cs)} claim{"s" if len(cs) != 1 else ""}, ${spent} spent, {pts(started)} points started.'
        cbody = ''.join(claimrow(c) for c in sorted(cs, key=lambda c: c['week'])) + register(o)
    else:
        cline = f'No claims yet. ${FAAB} unspent.'; cbody = '<p class="dim">Has not won a claim.</p>'
    cmark = gflap(wl) if wl else '<span class="flap mk"><i class="flat"></i></span>'
    # benched
    ef, left = EFF[o]; worst_c = max(CALLS[o], key=lambda c: c['gain']) if CALLS[o] else None
    bline = f'{pts(left)} points left on his bench, {ordn(EFFRANK[o])} of 12.'
    chips = ''.join(f'<span class="chip"><b>Wk {w["week"]}</b>{w["teams"][o]["pts"] / w["teams"][o]["best_pts"] * 100:.0f}%<i>{pts(w["teams"][o]["best_pts"] - w["teams"][o]["pts"])} left</i></span>' for w in WEEKS)
    bbody = f'<div class="chips">{chips}</div>' + (('<p class="sub">Worst call</p>' + callrow(worst_c, who=False)) if worst_c else '')
    # earned
    s = ST[o]; lk = s['luck']
    eline = f'{REC[o]}, and {AP[o][0]}-{AP[o][1]} against the whole league, {ordn(APRANK[o])}.'
    sw = SWAP[o]; others = [x for x in OWNERS if x != o]; lo_, hi_ = min(sw[x] for x in others), max(sw[x] for x in others)
    swap = ''.join(f'<span class="sw{" me" if x == o else ""}">{av(x, 22)}<b>{sw[x]}</b></span>' for x in sorted(OWNERS, key=lambda x: (-sw[x], x)))
    ebody = (f'<p>{s["h2h_w"]} head-to-head wins, {s["med_w"]} median wins. {pts(s["pf"])} points for, {pts(s["pa"])} against.</p>'
             f'<p class="sub">His head-to-head wins on every schedule in the league</p><div class="swap">{swap}</div>'
             f'<p class="dim">His own schedule: {sw[o]}. The other eleven: {lo_} to {hi_}.</p>')
    emark = f'<span class="flap mk lk {"up" if lk > 0.4 else "dn" if lk < -0.4 else ""}"><b>{"+" if lk > 0 else ""}{lk:.1f}</b></span>'
    return (f'<article class="dos" id="o-{slug(o)}">{head}'
            + drow('Drafted', gflap(g), dline, dbody) + drow('Claimed', cmark, cline, cbody)
            + drow('Benched', f'<span class="flap mk"><b>{ef * 100:.0f}%</b></span>', bline, bbody)
            + drow('Earned', emark, eline, ebody) + '</article>')

# ---------------- earned it ----------------
def earned_table():
    rows = ''.join(f'<tr><td>{av(o, 22)} {e(o)}</td><td>{REC[o]}</td><td>{AP[o][0]}-{AP[o][1]}</td>'
                   f'<td><span class="flap tiny {"up" if ST[o]["luck"] > .4 else "dn" if ST[o]["luck"] < -.4 else ""}"><b>{"+" if ST[o]["luck"] > 0 else ""}{ST[o]["luck"]:.1f}</b></span></td></tr>'
                   for o in sorted(OWNERS, key=lambda o: -ST[o]['luck']))
    return (f'<section id="earned"><h2>Earned it</h2><p class="cap">Actual wins minus the wins his scores would have earned against the whole league each week.</p>'
            f'<table class="et"><tr><th>Owner</th><th>Record</th><th>All-play</th><th>Luck</th></tr>{rows}</table></section>')

# ---------------- receipts ----------------
def receipts():
    spent = sum(c['bid'] for c in WIRE); bank = FAAB * 12 - spent
    dead = [c for c in WIRE if c.get('dropped')]; deadm = sum(c['bid'] for c in dead)
    big = max(WIRE, key=lambda c: c['bid'])
    kpi = (f'<div class="kpi"><div>{flap("$" + str(spent), "big")}<small>spent</small></div><div>{flap("$" + str(bank), "big")}<small>in the bank</small></div>'
           f'<div>{flap("$" + str(deadm), "big")}<small>on {len(dead)} cut</small></div><div>{flap("$" + str(big["bid"]), "big")}<small>{e(short(big["player"]))}, {e(big["owner"])}</small></div></div>')
    over = sorted([c for c in WIRE if c.get('over') and c.get('next_bid')], key=lambda c: -c['over'])[:6]
    l1 = ''.join(f'<div class="rc">{hs(c["id"], c["pos"], 28)}<p><b>{e(c["owner"])}</b> paid ${c["bid"]} for {e(c["player"])}. The next bid was ${c["next_bid"]}.</p></div>' for c in over)
    frees = sorted([dict(p, week=w['week']) for w in WEEKS for p in w['free_pickups'] if p.get('started')], key=lambda p: -p['pts'])[:6]
    l2 = ''.join(f'<div class="rc">{hs(p["id"], p["pos"], 28)}<p><b>{e(p["owner"])}</b> picked up {e(p["player"])} for nothing in Week {p["week"]} and started him for {pts(p["pts"])}.</p></div>' for p in frees)
    allp = sorted(ROWS, key=lambda r: -r['surplus'])
    l3 = PKHEAD + ''.join(pickrow(dict(r, player=f'{r["player"]} ({r["owner"]})')) for r in allp[:6])
    l4 = PKHEAD + ''.join(pickrow(dict(r, player=f'{r["player"]} ({r["owner"]})')) for r in allp[-6:][::-1])
    rate = []
    for pos in ['QB', 'RB', 'WR', 'TE', 'K', 'DEF']:
        cs = [c for c in WIRE if c['pos'] == pos]
        if cs: rate.append(f'<tr><td>{pill(pos)}</td><td>{len(cs)}</td><td>${statistics.mean(c["bid"] for c in cs):.0f}</td><td>${max(c["bid"] for c in cs)}</td><td>{pts(sum(c["pts_started"] for c in cs))}</td></tr>')
    l5 = '<table class="et"><tr><th></th><th>Claims</th><th>Avg</th><th>High</th><th>Started pts</th></tr>' + ''.join(rate) + '</table>'
    wars = [c for c in WIRE if c.get('losers')]
    l6 = ''.join(f'<div class="war"><p><b>{e(c["player"])}</b> {pill(c["pos"])} <span class="dim">Week {c["week"]}</span></p>'
                 + ''.join(f'<div class="wb{" win" if who == c["owner"] else ""}"><span>{e(who)}</span><i style="width:{max(4, b * 2.4):.0f}px"></i><b>${b}</b></div>'
                           for who, b in sorted([(c['owner'], c['bid'])] + list(c['losers']), key=lambda t: -t[1]))
                 + '</div>' for c in wars)
    def det(t, b, open_=False): return f'<details class="rx"{" open" if open_ else ""}><summary>{t}<i class="pl"></i></summary><div class="bd">{b}</div></details>'
    return (f'<section id="receipts"><h2>The receipts</h2>{kpi}'
            + det('Money left on the table', l1) + det('Best free pickups', l2) + det('Best buys at the auction', l3) + det('Worst buys at the auction', l4)
            + det('The going rate', l5) + (det('Bid wars', l6) if wars else '') + '</section>')

# ---------------- trade ledger ----------------
TRADES = [
    ('Sep 2024', 'PJ', 'Malik Nabers', 'B', 'John T', 'David Montgomery, Najee Harris', 'A-'),
    ('Oct 2024', 'PJ', 'Jaylen Waddle', 'B-', 'Sko', 'Zack Moss', 'F'),
    ('Sep 2025', 'Tanner', 'Quinshon Judkins', 'B+', 'PJ', 'Ricky Pearsall', 'D'),
    ('Sep 2025', 'Brad', 'Xavier Worthy, Cam Skattebo, Chris Olave', 'A', 'Ty', 'Jonathan Taylor, Darnell Mooney', 'B-'),
]
def trades():
    this = [t for t in S.get('trades', [])]
    def side(o, got, g): return f'<div class="ts">{av(o, 30)}<div><b>{e(o)}</b><small>got {e(got)}</small></div>{gflap(g, "sm")}</div>'
    cards = ''.join(f'<div class="tc"><div class="td">{d}</div>{side(a, ag, agr)}{side(b, bg, bgr)}</div>' for d, a, ag, agr, b, bg, bgr in TRADES[::-1])
    yr = S['league']['season']
    return (f'<section id="trades"><h2>Every trade</h2><p class="cap">Every trade in league history, graded on what the players scored for their new team the rest of that season.</p>'
            f'<div class="tnone">{yr}: {"no trades" if not this else len(this)}. 2023: no trades.</div>{cards}</section>')

# ---------------- who has what ----------------
FLEXOK = ('RB', 'WR', 'TE')
def who_has_what():
    if not GM: return ''
    P = GM['players']; REP = GM['replacement']; out = []
    need = {'QB': 1, 'RB': 2, 'WR': 2, 'TE': 1}
    for o in sorted(OWNERS):
        ids = [i for i in GM['rosters'].get(o, []) if i in P and P[i]['pos'] in need]
        by = {pos: sorted([P[i] for i in ids if P[i]['pos'] == pos], key=lambda p: -p['ros']) for pos in need}
        starters = {pos: by[pos][:need[pos]] for pos in need}
        rest = sorted([p for pos in FLEXOK for p in by[pos][need[pos]:]], key=lambda p: -p['ros'])
        flex = rest[:2]; bench = rest[2:] + by['QB'][1:]
        could = [pos for pos in need if len(starters[pos]) < need[pos] or any(p['ros'] < REP[pos] for p in starters[pos])]
        if any(p['ros'] < max(REP['RB'], REP['WR']) * .9 for p in flex) and not could: could.append('FLEX')
        has = sorted({p['pos'] for p in bench if p['ros'] >= REP[p['pos']] and p['pos'] not in could})
        cu = ' '.join(f'<span class="tagp hole">{p}</span>' for p in could) or '<span class="dim">Nothing</span>'
        hv = ' '.join(f'<span class="tagp deep">{p}</span>' for p in has) or '<span class="dim">Nothing spare</span>'
        out.append(f'<tr><td>{av(o, 22)} {e(o)}</td><td>{cu}</td><td>{hv}</td></tr>')
    return (f'<section id="rosters"><h2>Who has what</h2><p class="cap">Could use: a starter projected below the best player on waivers. Has spare: a bench player who would start elsewhere. Rosters as of {e(GM.get("built", ""))}.</p>'
            f'<table class="et wh"><tr><th>Owner</th><th>Could use</th><th>Has spare</th></tr>{"".join(out)}</table></section>')

# ---------------- how this works ----------------
def how():
    P = [('Rank', 'The board ranks teams by the points they should score in a normal week from here. Three things go in. Record and points scored do not.'),
         ('Usage', 'What the roster has been earning, measured by targets, carries and pass attempts. Each play is valued at what that kind of play has averaged in this league since 2023, and deep targets are worth more than short ones. Recent weeks count more.'),
         ('Projections', 'What the roster should earn over the next four weeks. This counts about as much as three played weeks.'),
         ('Efficiency', 'The share of his best possible lineup he actually started, this season and the two before. A great roster with a bad lineup setter gets marked down.'),
         ('Lane', 'The lit cells are where he could really be, 10th to 90th percentile. After a few weeks a team could be off by about eight points either way. The bright cell is where he is.'),
         ('Tested', 'On 2023 through 2025 it predicted the next four weeks better than the standings, points scored or the last three weeks.'),
         ('Arrows', 'Moves of two or more places since last Wednesday.'),
         ('Drafted', 'Room Dollars. Each position&rsquo;s pot is what the room spent there at the auction. A pick earns a share by his points above the league&rsquo;s starter line while he is on the drafter&rsquo;s roster, capped at the most anybody paid at his position. Graded on a curve.'),
         ('Claimed', 'Each claim is graded on what he started against the best free player at his position those weeks and the man he cut. The letter is the average.'),
         ('Benched', 'Points left on the bench against his best possible lineup, this season.'),
         ('Earned', 'Luck is wins minus the wins his scores would have earned against the whole league. Every schedule is his head-to-head wins on each other owner&rsquo;s schedule.')]
    return ('<section id="how"><details class="rx"><summary>How this works<i class="pl"></i></summary><div class="bd prose">'
            + ''.join(f'<p><b>{k}.</b> {v}</p>' for k, v in P) + '</div></details></section>')

# ---------------- page ----------------
FROZEN = PW.get('frozen', '')
_fz = re.sub(r'^(\w{3})\w*day (\w{3})\w* (\d+),', lambda m: f'{m.group(1)} {m.group(2)} {m.group(3)},', FROZEN).upper()
CSS = """
:root{--deep:#061520;--felt:#0C2836;--edge:#16394A;--rail:#BFD9E5;--chalk:#F2F9FC;--dim:#8FB0BD;--hot:#E0413B;--cool:#5FC6DB;--ice:#CDEFFA;
--flap:#F1E9D2;--flapink:#121212;--amber:#E8B84A;color-scheme:dark}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:radial-gradient(120% 80% at 50% 0,var(--felt),var(--deep) 70%) fixed,var(--deep);color:var(--chalk);font:14px/1.45 Georgia,serif;-webkit-text-size-adjust:100%}
.wrap{max-width:680px;margin:0 auto;padding:0 16px 80px}
.av{display:inline-block;border-radius:50%;background:#16394A center/cover no-repeat;flex:none;box-shadow:0 0 0 1px var(--edge)}
.hs{border-radius:50%;background:#0f2f3f;object-fit:cover;flex:none;vertical-align:middle}.hs.ini{display:inline-flex;align-items:center;justify-content:center;font:9px Verdana,sans-serif;color:var(--dim)}
.ico{width:10px;height:16px;fill:currentColor;vertical-align:-2px}.ico.b{color:var(--cool);width:7px;height:12px;margin-left:3px}
.ico.jk{width:16px;height:16px;color:#2E7D4F;margin-left:6px;vertical-align:-1px}.ico.st{width:16px;height:16px;color:var(--hot);margin-left:6px;vertical-align:-1px}
.pill{font:9px Verdana,sans-serif;letter-spacing:.06em;border-radius:3px;padding:1px 4px;background:#16394A;color:var(--rail)}
.dim{color:var(--dim)}.pos{color:#7FD39B}.neg{color:#FF8A80}
/* masthead */
.mast{padding:18px 0 8px;border-bottom:1px solid var(--edge)}
.mast h1{margin:0;font:400 26px/1 Anton,Impact,sans-serif;letter-spacing:.01em}.mast h1 span{color:var(--amber);margin-left:8px}
.mast p{margin:6px 0 0;font:10px Verdana,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--rail)}
/* flaps */
.flap{position:relative;display:inline-flex;align-items:center;justify-content:center;flex:none;width:36px;height:36px;border-radius:3px;background:var(--flap);color:var(--flapink);
 box-shadow:inset 0 1px 0 rgba(255,255,255,.5),0 1px 0 rgba(0,0,0,.45);font:400 24px/1 Anton,Impact,sans-serif;transform-origin:50% 50%}
.flap:after{content:"";position:absolute;left:0;right:0;top:50%;height:1px;background:rgba(0,0,0,.22)}
.flap b{font-weight:400;position:relative;z-index:1}
.flap.sm{width:32px;height:32px;font-size:20px}.flap.mk{width:48px;height:32px;font-size:19px}.flap.tiny{width:40px;height:26px;font-size:15px}
.flap.big{width:auto;min-width:64px;height:40px;padding:0 8px;font-size:22px}
.flap.mv{font-size:14px}.flap.up{color:#1F7FA0}.flap.dn{color:#B3261E}.flap.lk.up{color:#2E7D4F}
.flap .flat{display:block;width:12px;height:2px;background:#9aa6ab;position:relative;z-index:1}
/* the board */
.board{margin:0 -16px;border-bottom:1px solid var(--edge)}
.row{display:flex;align-items:center;gap:8px;height:46px;padding:0 16px;border-top:1px solid var(--edge);background:rgba(12,40,54,.85);color:inherit;text-decoration:none}
.row .nm{flex:1;min-width:0;display:flex;flex-direction:column;line-height:1.1}.row .nm b{font-size:15px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.row .nm small{font-size:12px;color:var(--dim);margin-top:3px;white-space:nowrap}
.lane{display:flex;gap:2px;align-items:center;flex:none}
.lane i{display:block;width:8px;height:12px;border-radius:2px;background:rgba(205,239,250,.10)}
.lane i.on{background:rgba(232,184,74,.5)}.lane i.me{background:var(--amber);height:15px}
.auto{margin:10px 0 0;font-size:14px;line-height:1.4;color:var(--chalk)}
@media(max-width:359px){.row{height:auto;flex-wrap:wrap;padding:6px 16px}.lane{order:5;width:100%;margin-left:44px}}
/* motion */
@keyframes flipin{0%{transform:perspective(400px) rotateX(-90deg)}60%{transform:perspective(400px) rotateX(12deg)}100%{transform:none}}
@keyframes lit{from{opacity:0}to{opacity:1}}
.go .row .rk{animation:flipin .42s cubic-bezier(.3,.7,.4,1) both;animation-delay:calc(var(--r) * 45ms)}
.go .row .lane i{animation:lit .25s ease-out both;animation-delay:calc(var(--r) * 45ms + var(--d) * 22ms + 200ms)}
@media(prefers-reduced-motion:reduce){.go .row .rk,.go .row .lane i{animation:none}}
/* sections */
h2{margin:30px 0 8px;font:400 14px/1 Anton,Impact,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--rail);display:flex;justify-content:space-between;align-items:baseline}
h2 span{font:10px Verdana,sans-serif;letter-spacing:.12em;color:var(--dim)}
.cap{margin:-2px 0 10px;font-size:12.5px;color:var(--dim)}
.call{display:flex;align-items:center;gap:6px;padding:9px 0;border-top:1px solid var(--edge)}
.call .ov{font:9px Verdana,sans-serif;letter-spacing:.1em;text-transform:uppercase;color:var(--dim)}
.call p{margin:0 0 0 6px;font-size:13.5px;line-height:1.35}.call p b{color:var(--amber);font-weight:normal}.call p em{color:var(--hot);font-style:normal}
/* dossiers */
.dos{margin:12px 0;background:rgba(12,40,54,.9);border:1px solid var(--edge);border-radius:3px;scroll-margin-top:8px}
.dh{position:sticky;top:0;z-index:2;display:flex;align-items:center;gap:10px;padding:10px 12px;background:#0d2c3b;border-bottom:1px solid var(--edge)}
.dh .dn{flex:1;min-width:0;display:flex;flex-direction:column}.dh .dn b{font:400 20px/1 Anton,Impact,sans-serif;letter-spacing:.02em}.dh .dn small{font-size:12px;color:var(--dim);margin-top:4px}
.ev{border-top:1px solid var(--edge)}.ev:first-of-type{border-top:0}
summary{list-style:none;cursor:pointer}summary::-webkit-details-marker{display:none}
.ev summary{display:flex;align-items:center;gap:10px;min-height:50px;padding:8px 12px}
.ev .lb{width:58px;flex:none;font:10px Verdana,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--rail)}
.ev .ln{flex:1;font-size:13px;line-height:1.3}
.pl{flex:none;width:14px;height:14px;position:relative;margin-left:4px}.pl:before,.pl:after{content:"";position:absolute;left:0;right:0;top:6px;height:2px;background:var(--dim)}
.pl:after{transform:rotate(90deg);transition:transform .15s}details[open]>summary .pl:after{transform:rotate(0)}
.bd{padding:2px 12px 14px}.bd p{margin:6px 0;font-size:13px}.sub{font:10px Verdana,sans-serif!important;letter-spacing:.12em;text-transform:uppercase;color:var(--dim);margin-top:12px!important}
.bw{color:var(--chalk)}
.pk{display:grid;grid-template-columns:28px 1fr auto 40px 40px 46px;align-items:center;gap:6px;padding:5px 0;border-top:1px solid rgba(22,57,74,.7);font-size:12.5px}
.pk.hd{border:0;padding:6px 0 2px;font:9px Verdana,sans-serif;letter-spacing:.1em;text-transform:uppercase;color:var(--dim)}
.pk .pn{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.pk .nu{text-align:right;font:12px Menlo,monospace;font-variant-numeric:tabular-nums}
.tag{font:9px Verdana,sans-serif;letter-spacing:.06em;color:var(--amber);border:1px solid rgba(232,184,74,.5);border-radius:3px;padding:0 3px;margin-left:4px}
.cl{display:flex;align-items:flex-start;gap:8px;padding:9px 0;border-top:1px solid rgba(22,57,74,.7)}.cl .bid{font:14px Menlo,monospace;color:var(--amber);width:30px;flex:none;padding-top:7px}
.cl p{margin:3px 0 0;font-size:12.5px;color:var(--dim)}
.book{width:100%;border-collapse:collapse;margin-top:10px;font:12px Menlo,monospace}.book td{padding:4px 2px;border-top:1px solid rgba(22,57,74,.7)}.book td:last-child,.book td:nth-child(3){text-align:right}
.book tr.cut td:nth-child(2){text-decoration:line-through;color:var(--dim)}
.chips{display:grid;grid-template-columns:repeat(auto-fill,minmax(54px,1fr));gap:5px;margin-top:6px}.chip{display:flex;flex-direction:column;align-items:center;padding:5px 6px;border:1px solid var(--edge);border-radius:3px;font:12px Menlo,monospace}
.chip b{font:9px Verdana,sans-serif;letter-spacing:.1em;text-transform:uppercase;color:var(--dim);font-weight:normal}.chip i{font-style:normal;font-size:10px;color:var(--dim)}
.swap{display:flex;flex-wrap:wrap;gap:6px 4px}.sw{display:flex;flex-direction:column;align-items:center;width:40px;font:12px Menlo,monospace}.sw.me b{color:var(--amber)}.sw.me .av{box-shadow:0 0 0 2px var(--amber)}
/* tables */
.et{width:100%;border-collapse:collapse;font-size:13px}.et th{font:9px Verdana,sans-serif;letter-spacing:.1em;text-transform:uppercase;color:var(--dim);text-align:left;padding:4px 4px 6px;font-weight:normal}
.et td{padding:6px 4px;border-top:1px solid var(--edge);vertical-align:middle;font-variant-numeric:tabular-nums}.et td .av{vertical-align:middle;margin-right:4px}
.tagp{display:inline-block;font:10px Verdana,sans-serif;letter-spacing:.06em;border-radius:3px;padding:2px 5px;margin:1px 0}.tagp.hole{background:rgba(224,65,59,.18);color:#FF8A80}.tagp.deep{background:rgba(95,198,219,.15);color:var(--cool)}
/* receipts */
.kpi{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:6px 0 12px}.kpi div{display:flex;flex-direction:column;align-items:flex-start;gap:4px}.kpi small{font-size:12px;color:var(--dim)}
.rx{border-top:1px solid var(--edge)}.rx summary{display:flex;align-items:center;justify-content:space-between;min-height:48px;font:400 13px Anton,Impact,sans-serif;letter-spacing:.1em;text-transform:uppercase;color:var(--chalk)}
.rx .bd{padding:0 0 12px}
.rc{display:flex;align-items:center;gap:10px;padding:6px 0;border-top:1px solid rgba(22,57,74,.7)}.rc p{margin:0;font-size:13px}
.war{padding:8px 0;border-top:1px solid rgba(22,57,74,.7)}.war p{margin:0 0 4px}.wb{display:flex;align-items:center;gap:6px;font-size:12px;color:var(--dim)}.wb span{width:56px}.wb i{display:block;height:8px;background:rgba(205,239,250,.25);border-radius:2px}
.wb.win{color:var(--chalk)}.wb.win i{background:var(--amber)}.wb b{font:12px Menlo,monospace;font-weight:normal}
/* trades */
.tnone{font:10px Verdana,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--rail);margin:0 0 8px}
.tc{border-top:1px solid var(--edge);padding:10px 0}.tc .td{font:9px Verdana,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:var(--dim);margin-bottom:6px}
.ts{display:flex;align-items:center;gap:10px;padding:4px 0}.ts div{flex:1;min-width:0;display:flex;flex-direction:column}.ts small{font-size:12px;color:var(--dim)}
.prose p{font-size:13.5px;line-height:1.5;margin:8px 0}
footer{margin-top:28px;padding-top:12px;border-top:1px solid var(--edge);font:10px Verdana,sans-serif;letter-spacing:.12em;text-transform:uppercase;display:flex;flex-wrap:wrap;gap:14px}
footer a{color:var(--rail);text-decoration:none}
"""
JS = """
document.documentElement.classList.add('go');
var map={draft:'desk',wire:'desk',faab:'receipts'};var h=location.hash.slice(1);if(map[h]){var t=document.getElementById(map[h]);if(t)t.scrollIntoView();}
document.querySelectorAll('.row').forEach(function(a){a.addEventListener('click',function(){var d=document.querySelector(a.getAttribute('href'));if(d){var f=d.querySelector('details');if(f)f.open=true;}history.replaceState(null,'',a.getAttribute('href'));});});
"""
def page():
    body = (ICONS + '<div class="wrap">'
            f'<header class="mast"><h1>The Front Office<span>Wk {PW["week"]}</span></h1><p>Through Week {W} &middot; Set {e(_fz)}</p></header>'
            f'<section id="board">{board()}<p class="auto">{autoline()}</p></section>'
            + bench_section()
            + '<section id="desk"><h2>The files</h2>' + ''.join(dossier(o) for o in ORDER) + '</section>'
            + earned_table() + receipts() + trades() + who_has_what() + how()
            + '<footer><a href="index.html">Front page</a><a href="records.html">Record Book</a><a href="owners/">Owners</a></footer></div>')
    doc = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
           '<meta name="robots" content="noindex"><title>The Front Office</title>'
           '<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Anton&display=block" rel="stylesheet">'
           f'<style>{CSS}{OWNER_CSS}</style></head><body>{body}<script>{JS}</script></body></html>')
    return doc

if __name__ == '__main__':
    doc = page()
    assert '—' not in re.sub(r'<[^>]+>', '', doc), 'em dash in page text'
    os.makedirs(os.path.dirname(OUT), exist_ok=True); open(OUT, 'w').write(doc)
    print(f'frontoffice: {len(doc) // 1024} KB -> {OUT}  | board {", ".join(f"{POSN[o]} {o}" for o in ORDER)}')
    print('auto line:', autoline())
