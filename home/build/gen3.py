#!/usr/bin/env python3
"""Build an issue of The Mini Beer Minute from data/season.json.

Every number on the page comes from season.json. The only hand written parts
are in EDITORIAL below: the three stories (lead, mid, closer) and the subtitle.
Player headshots and team logos come from Sleeper's CDN, cached in
build/photos/ and inlined as base64. Owner photos are build/photos/owner-*.jpg.
Run season.py first (or build/week.sh). Output goes to issues/.
"""
import subprocess, re, json, os, datetime, base64, subprocess, urllib.request
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
S = json.load(open(os.environ.get('MBM_SEASON') or os.path.join(ROOT, 'data', 'season.json')))   # MBM_SEASON: the week-end build's own copy
import sys as _sys
W = S['league']['last_scored_week']; NXT = S['league']['current_week']
PAST = '--week' in _sys.argv
RB_ONLY = os.environ.get('MBM_RB')   # MBM_RB=/some/records.html: build only the Record Book, to that path. Nothing else is written.
if PAST:
    W = int(_sys.argv[_sys.argv.index('--week') + 1]); NXT = W + 1
    # standings as they stood after that week
    rows_ = []
    for o in S['owners'].values():
        ws = S['weeks'][:W]; hw = sum(1 for x in ws if x['teams'][o]['h2h'] == 'W'); mw = sum(1 for x in ws if x['teams'][o]['median'] == 'W')
        pf = sum(x['teams'][o]['pts'] for x in ws); pa = sum(x['teams'][o]['opp_pts'] for x in ws)
        ap = [sum(x['teams'][o]['allplay'][0] for x in ws), sum(x['teams'][o]['allplay'][1] for x in ws)]
        faab = sum(c['bid'] for x in ws for c in x['waivers'] if c['owner'] == o and c['status'] == 'complete')
        rows_.append({'owner': o, 'w': hw + mw, 'l': 2 * W - hw - mw, 't': 0, 'pf': round(pf, 2), 'pa': round(pa, 2), 'allplay': ap, 'luck': 0.0, 'faab_used': faab, 'h2h_w': hw, 'med_w': mw, 'avg': round(pf / W, 2)})
    rows_.sort(key=lambda r: (-r['w'], -r['pf']))
    for i, r in enumerate(rows_): r['rank'] = i + 1
    S['standings'] = rows_
    # the next week's slate, with the series from history and a plain projection-based line
    try: PJ_ = json.load(open(os.path.join(ROOT, 'data', 'raw', f'projections_{W + 1}.json')))
    except Exception: PJ_ = {}
    def _proj(o):
        t = S['weeks'][W]['teams'][o] if len(S['weeks']) > W else None
        return round(sum((PJ_.get(x['id'], {}) or {}).get('pts_ppr', 0) or 0 for x in t['starters']), 2) if t else 0.0
    games_ = []
    if len(S['weeks']) > W:
        for g in S['weeks'][W]['games']:
            a, b = g['a'], g['b']; pa_, pb_ = _proj(a), _proj(b); gap = pa_ - pb_
            aw = round(100 / (1 + 10 ** (-gap / 25)), 2)
            rec = S['alltime']['h2h'].get(a, {}).get(b, [0, 0])
            games_.append({'a': a, 'a_proj': pa_, 'b': b, 'b_proj': pb_, 'a_win': aw, 'b_win': round(100 - aw, 2), 'h2h': rec, 'series': []})
    S['preview'] = {'week': W + 1, 'games': games_, 'projected_median': 0, 'teams': {}} if games_ else None
    S['next_waivers'] = [dict(c, next_bid=None, over=None) for c in (S['weeks'][W]['waivers'] if len(S['weeks']) > W else [])]
    try:
        od_ = json.load(open(os.path.join(ROOT, 'data', 'odds', f'odds_wk{W}.json')))
        # older odds files carried only the title line; fill the rest from it so the races still draw
        for o, v in od_.items():
            v.setdefault('playoff', min(99.0, round(v['title'] * 3.2, 2))); v.setdefault('bib', round(max(0.2, 100 / (1 + v['title'] * 4)), 2)); v.setdefault('sim_mean', 0)
        S['sim']['odds'] = od_
    except Exception: pass
    S['ice_tally'] = {}; S['ice_total'] = 0
    for x in S['weeks'][:W]:
        for i_ in x['ices']:
            t_ = S['ice_tally'].setdefault(i_['owner'], {'total': 0}); t_[i_['pos']] = t_.get(i_['pos'], 0) + 1; t_['total'] += 1; S['ice_total'] += 1
    try:   # penalty Ices from blown proof deadlines (build/icedue.py)
        import sys as _s; _s.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import icedue as _ice
        for _o, _n in _ice.penalties().items():
            t_ = S['ice_tally'].setdefault(_o, {'total': 0}); t_['Penalty'] = t_.get('Penalty', 0) + _n; t_['total'] += _n; S['ice_total'] += _n
    except Exception: pass
ISSUE = f'{W + 1:03d}'
wk = S['weeks'][W - 1]; prev = S['weeks'][W - 2] if W > 1 else None
T = wk['teams']; ST = {r['owner']: r for r in S['standings']}
AT = S['alltime']; R = AT['records']; CUR = S['league']['season']; FAAB = S['league']['faab']
MONTH = datetime.date.today().strftime('%B %Y').upper()
OWNERS = list(S['owners'].values()); POS = ['QB', 'RB', 'WR', 'TE', 'K', 'DEF']

# ---------------- EDITORIAL (the only hand written text) ----------------
# Three stories a week. 'photo' is an owner's first name (their headshot) or a file in build/photos.
# 'stat' is one number and its label, in the hero style. Numbers in the text must not appear elsewhere in the issue.
_ed = {}
exec(open(os.environ.get('MBM_EDITORIAL') or os.path.join(ROOT, 'data', 'editorial', f'editorial_wk{W}.py')).read(), _ed)   # MBM_EDITORIAL: a preview's editorial file
_ed.setdefault('BACK_PAGES', True)   # stories on the front, stat sheets on a flip-over back (since Issue 013); BACK_PAGES = False in the week's file gives the old single page
EDITORIAL = _ed['EDITORIAL']; PHOTOS = _ed.get('PHOTOS', {})

# ---------------- images ----------------
IMG = os.path.join(HERE, 'photos'); PL = os.path.join(IMG, 'players'); TM = os.path.join(IMG, 'teams')
os.makedirs(PL, exist_ok=True); os.makedirs(TM, exist_ok=True)
def b64(path, mime): return f'data:{mime};base64,' + base64.b64encode(open(path, 'rb').read()).decode()
def fetch(url, out, size):
    if not os.path.exists(out):
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20).read()
        except Exception:
            return None
        tmp = out + '.dl'; open(tmp, 'wb').write(data)
        subprocess.run(['sips', '-Z', str(size), '-s', 'formatOptions', '70', tmp, '--out', out], capture_output=True); os.remove(tmp)
    return out if os.path.exists(out) else None
_hs = {}
def headshot(pid, pos):
    if pid in _hs: return _hs[pid]
    if pos == 'DEF':
        p = fetch(f'https://sleepercdn.com/images/team_logos/nfl/{pid.lower()}.png', os.path.join(TM, f'{pid}.png'), 56); _hs[pid] = b64(p, 'image/png') if p else None
    else:
        p = fetch(f'https://sleepercdn.com/content/nfl/players/thumb/{pid}.jpg', os.path.join(PL, f'{pid}.jpg'), 72); _hs[pid] = b64(p, 'image/jpeg') if p else None
    return _hs[pid]
def slug(n): return n.lower().replace(' ', '-')
OWNER_IMG = {n: (lambda f: b64(f, 'image/jpeg') if os.path.exists(f) else None)(os.path.join(IMG, f'owner-{slug(n)}.jpg')) for n in OWNERS}
OWNER_CSS = ''.join(f'.o-{slug(n)}{{background-image:url({src})}}' for n, src in OWNER_IMG.items() if src)
def photo(name):
    f = os.path.join(IMG, name)
    if name.endswith('.b64'): return open(f).read()
    return b64(f, 'image/svg+xml' if name.endswith('.svg') else 'image/png' if name.endswith('.png') else 'image/jpeg')

# ---------------- html helpers ----------------
def av(n, s=22, cls=''):
    s = round(s * 1.35)   # owner photos run a third bigger than the layout sizes below say
    if OWNER_IMG.get(n): return f'<span class="av o-{slug(n)} {cls}" style="width:{s}px;height:{s}px"></span>'
    return f'<span class="av ini {cls}" style="width:{s}px;height:{s}px;font-size:{s * .42:.0f}px">{n[:2]}</span>'
def hs(pid, pos, s=30):
    src = headshot(pid, pos)
    return f'<img class="hs" src="{src}" alt="" style="width:{s}px;height:{s}px">' if src else f'<span class="hs ini" style="width:{s}px;height:{s}px">{pos}</span>'
def ico(name, cls=''): return f'<svg class="ico {name} {cls}"><use href="#{name}"/></svg>'
def pill(pos): return f'<span class="pill {pos}">{pos}</span>'
def grade(g): return f'<span class="grade g{g}">{g}</span>'
def usd(n): return f'<span class="usd">${n}</span>'
def bottles(n): return '<span class="btls">' + ''.join('<span class="bg">' + '<i class="ib"></i>' * min(5, n - k) + '</span>' for k in range(0, n, 5)) + '</span>'
def shelf(n, slots=12): return '<span class="btls">' + ''.join(f'<i class="ib{"" if i < n else " off"}"></i>' for i in range(slots)) + '</span>'
def dots(results): return '<span class="form">' + ''.join(f'<i class="d {"w" if r == "W" else "l"}"></i>' for r in results) + '</span>'
def cap(t): return f'<div class="cap-div"><span>{t}</span></div>'
def eb(t, cls=''): return f'<div class="eyebrow{(" " + cls) if cls else ""}">{t}</div>'
def note(t, style=''): return f'<p class="tiny dim" style="{style}">{t}</p>'
RULE = '<div class="rule"><span>&#129482;</span></div>'
def rcol(w, l): return '#5FC6DB' if l == 0 else ('#C8102E' if w == 0 else '#F2F9FC')
def plist(names):
    names = list(names)
    if not names: return ''
    return names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]
def words(n):
    w = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve']
    return w[n] if 0 <= n < len(w) else str(n)
def ordinal(n):
    w = ['', 'first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth', 'eleventh', 'twelfth']
    return w[n] if 0 < n < len(w) else f'{n}th'
def lastname(n): return n if n.endswith(' DEF') else n.split()[-1]
def when(ms):
    d = datetime.datetime.fromtimestamp(ms / 1000); return f'{d.strftime("%A")} at {d.strftime("%-I %p")}'
def american(p):
    if p <= 0.05 or p >= 99.95: return 'off the board'
    o = (100 - p) / p * 100 if p < 50 else p / (100 - p) * 100
    step = 25 if o < 500 else 50 if o < 1000 else 100 if o < 5000 else 500
    o = int(round(o / step) * step)
    return 'off the board' if o > 20000 else (f'+{o}' if p < 50 else f'-{o}')
def _landscape(name):
    try:
        out = subprocess.run(['sips', '-g', 'pixelWidth', '-g', 'pixelHeight', os.path.join(IMG, name)], capture_output=True, text=True).stdout
        w_, h_ = int(re.search(r'pixelWidth: (\d+)', out).group(1)), int(re.search(r'pixelHeight: (\d+)', out).group(1)); return w_ > h_ * 1.15
    except Exception: return False
def score_chart(names):
    """Weekly scores for a few owners against the cut, drawn as a broadsheet line chart (ink on paper)."""
    wks = S['weeks']
    series = {o: [dict(w['teams'])[o]['pts'] for w in wks] for o in names}; cut = [w['median'] for w in wks]
    lo = (min(min(v) for v in series.values()) - 12) // 25 * 25; hi = (max(max(v) for v in series.values()) + 12) // 25 * 25 + 25
    W_, H_, L_, R_, T_, B_ = 600, 300, 44, 104, 20, 38
    x = lambda i: L_ + i * (W_ - L_ - R_) / max(1, len(wks) - 1); y = lambda v: T_ + (hi - v) * (H_ - T_ - B_) / (hi - lo)
    F = 'font-family="Archivo Narrow,Arial Narrow,sans-serif"'
    g = ''
    for v in range(int(lo), int(hi) + 1, 25):
        g += f'<line x1="{L_}" x2="{W_ - R_}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#1e1611" stroke-opacity="{.3 if v == lo else .1}"/><text x="{L_ - 8}" y="{y(v) + 4:.1f}" font-size="12" text-anchor="end" fill="#5c5a54" {F}>{v}</text>'
    for i, w in enumerate(wks):
        g += f'<text x="{x(i):.1f}" y="{H_ - 12}" font-size="12" text-anchor="middle" fill="#5c5a54" {F} letter-spacing=".08em">WK {w["week"]}</text>'
    g += '<polyline points="' + ' '.join(f'{x(i):.1f},{y(v):.1f}' for i, v in enumerate(cut)) + '" fill="none" stroke="#5c5a54" stroke-width="1.5" stroke-dasharray="3 5" stroke-linecap="round"/>'
    lab = {o: y(v[-1]) for o, v in series.items()}; lab['cut'] = y(cut[-1])
    order = sorted(lab, key=lambda o: lab[o])
    for i in range(1, len(order)):
        if lab[order[i]] - lab[order[i - 1]] < 18: lab[order[i]] = lab[order[i - 1]] + 18
    g += f'<text x="{W_ - R_ + 12}" y="{lab["cut"] + 5:.1f}" font-size="11" fill="#5c5a54" {F} letter-spacing=".08em">THE CUT</text>'
    dash = ['', '10 5', '2 5']
    for k, (o, v) in enumerate(series.items()):
        pts = ' '.join(f'{x(i):.1f},{y(p_):.1f}' for i, p_ in enumerate(v))
        g += f'<polyline points="{pts}" fill="none" stroke="#1e1611" stroke-width="2.25" stroke-dasharray="{dash[k % 3]}" stroke-linejoin="round" stroke-linecap="round"/>'
        for i, p_ in enumerate(v):
            last = i == len(v) - 1
            g += f'<circle cx="{x(i):.1f}" cy="{y(p_):.1f}" r="{5 if last else 3}" fill="{"#b3121b" if last else "#1e1611"}"/>'
        g += f'<text x="{W_ - R_ + 12}" y="{lab[o] + 5:.1f}" font-size="13" font-weight="700" fill="#1e1611" {F}>{o} <tspan fill="#5c5a54" font-weight="400">{v[-1]:.0f}</tspan></text>'
    return f'<svg viewBox="0 0 {W_} {H_}" style="width:100%;display:block;margin:0 auto" role="img" aria-label="Weekly scores">{g}</svg>'
def range_chart(rows, note='', xmax=None, marks=()):
    """Broadsheet range bars: one row per position, a bar from the last starter's points a week to the top man's,
    the gap printed at the end. rows: [(label, lo, hi, lo_label, hi_label)]. marks: [(x, text)] vertical reference lines."""
    W_, H_, L_, R_, T_, B_ = 600, 40 + 34 * len(rows) + (22 if marks else 0), 58, 70, 14, 24
    xmax = xmax or max(r[2] for r in rows) * 1.08
    x = lambda v: L_ + v * (W_ - L_ - R_) / xmax
    F = 'font-family="Archivo Narrow,Arial Narrow,sans-serif"'
    g = ''
    for v in range(0, int(xmax) + 1, 5):
        g += f'<line x1="{x(v):.1f}" x2="{x(v):.1f}" y1="{T_}" y2="{H_ - B_}" stroke="#1e1611" stroke-opacity=".12"/><text x="{x(v):.1f}" y="{H_ - 8}" font-size="11" text-anchor="middle" fill="#5c5a54" {F}>{v}</text>'
    for i, (lab, lo, hi, ll, hl) in enumerate(rows):
        y = T_ + 20 + i * 34
        g += f'<text x="{L_ - 10}" y="{y + 5}" font-size="14" font-weight="700" text-anchor="end" fill="#1e1611" {F}>{lab}</text>'
        g += f'<line x1="{x(0):.1f}" x2="{x(lo):.1f}" y1="{y}" y2="{y}" stroke="#1e1611" stroke-opacity=".18" stroke-width="2" stroke-dasharray="2 4"/>'
        g += f'<rect x="{x(lo):.1f}" y="{y - 7}" width="{max(2, x(hi) - x(lo)):.1f}" height="14" fill="#1e1611" rx="2"/>'
        g += f'<text x="{x(lo) - 6:.1f}" y="{y + 4}" font-size="11" text-anchor="end" fill="#5c5a54" {F}>{ll}</text>'
        g += f'<text x="{x(hi) + 8:.1f}" y="{y + 4}" font-size="13" font-weight="700" fill="#b3121b" {F}>{hl}</text>'
    for mx, mt in marks:
        g += f'<line x1="{x(mx):.1f}" x2="{x(mx):.1f}" y1="{T_ - 4}" y2="{H_ - B_}" stroke="#b3121b" stroke-width="1.5" stroke-dasharray="4 3"/><text x="{x(mx) + 4:.1f}" y="{T_ + 6}" font-size="11" fill="#b3121b" {F}>{mt}</text>'
    return (f'<svg viewBox="0 0 {W_} {H_}" style="width:100%;display:block;margin:0 auto" role="img">{g}</svg>'
            + (f'<p class="cap">{note}</p>' if note else ''))
def story(st, big=False):
    return _story1(st, big) + ''.join('<div class="under">' + _story1(u) + '</div>' for u in st.get('under', []))
def _story1(st, big=False):
    ph = st.get('photo')
    if ph and ph not in OWNER_IMG and ':' not in ph and not os.path.exists(os.path.join(IMG, ph)): ph = st.get('fallback')   # photo not dropped in yet
    if ph in OWNER_IMG and OWNER_IMG[ph]:
        img = f'<span class="av o-{slug(ph)}" style="width:{"120" if big else "84"}px;height:{"120" if big else "84"}px;border-width:2px"></span>'
    elif ph and (ph.endswith('.svg') or ph.startswith('logo-') or ph in ('wisconsin.png',)):   # a badge or logo: avatar sized
        img = f'<img src="{photo(ph)}" style="width:{"120" if big else "84"}px;height:{"120" if big else "84"}px;border-radius:14px">'
    elif ph and ph.startswith('player:'):   # a player's headshot, avatar sized
        pid = ph.split(':', 1)[1]; img = hs(pid, 'K', 120 if big else 84)
    elif ph and ph.startswith('graphic:'):   # a named graphic defined in the editorial file
        img = _ed.get('GRAPHICS', {})[ph.split(':', 1)[1]](globals())
    elif ph and ph.startswith('chart:'):   # a score chart for a few owners
        img = score_chart([n.strip() for n in ph.split(':', 1)[1].split(',')])
    elif ph and ph.startswith('placeholder:'):   # a photo still to be chosen
        img = f'<div class="phold" style="width:{"100%" if big else "84px"};max-width:300px;min-height:{"150px" if big else "84px"}">{ph.split(":", 1)[1]}</div>'
    elif ph:
        img = f'<img src="{photo(ph)}" style="width:100%;max-width:300px;border-radius:10px;border:1px solid #BFD9E544">'
    else:
        img = ''
    n, l = st.get('stat') or ('', '')
    deck = f'<div class="deck">{st["deck"]}</div>' if st.get('deck') else ''
    _shl = (lambda x: f'<h3 class="shl">{x}</h3>') if _ed.get('BACK_PAGES') else (lambda x: f'<div class="eyebrow hot">{x}</div>')   # inside stories carry a real headline, not a label
    if st.get('byline'): deck += f'<div class="byline">By {st["byline"]}</div>'   # a ghostwritten story carries its writer's name
    npic = st.get('note_photo', '')
    if npic.startswith('placeholder:'): npic = f'<div class="phold" style="width:84px;min-height:84px;flex:none">{npic.split(":", 1)[1]}</div>'
    elif npic.startswith('player:'): npic = f'<span style="flex:none">{hs(npic.split(":", 1)[1], "WR", 84)}</span>'
    elif npic: npic = f'<img src="{photo(npic)}" style="width:84px;height:84px;object-fit:cover;border-radius:8px;flex:none">'
    note = f'<div class="ednote">{npic}<div class="nt">{st["note"]}</div></div>' if st.get('note') else ''
    facts = ''
    if st.get('facts'):
        facts = (f'<div class="facts"><div class="fh"><span>{st.get("facts_head", ("He says", "The record says"))[0]}</span><span>{st.get("facts_head", ("He says", "The record says"))[1]}</span></div>'
                 + ''.join(f'<div class="fr"><span class="say">&ldquo;{a}&rdquo;</span><span class="fact">{b}</span></div>' for a, b in st['facts']) + '</div>')
    bt = st.get('bottom') or ''
    if bt.startswith('graphic:'): bt = _ed.get('GRAPHICS', {})[bt.split(':', 1)[1]](globals())   # a named graphic under the story
    bottom = f'<div class="bottomline">{bt}</div>' if bt else ''
    if big and img.startswith('<img') and 'max-width:300px' in img and _landscape(ph): img = img.replace('max-width:300px', 'max-width:none').replace('border-radius:10px', 'border-radius:4px')   # a wide headline photo runs the full column; a portrait stays at 300
    if big:
        return (f'<div class="eyebrow hot">The Headline</div><h2 class="lhl" style="margin:2px 0 6px;font-size:26px;font-weight:normal">{st["title"]}</h2>{deck}'
                f'<div style="margin:14px 0 12px;text-align:center">{img}</div>'
                + (f'<div class="hero" style="margin-bottom:14px"><div class="n">{n}</div><div class="l">{l}</div></div>' if n else '') + f'<div class="lede"><p>{st["text"]}</p>{note}{facts}{bottom}</div>')
    if st.get('wide') and img:
        img = f'<div style="grid-column:1/-1;text-align:center;margin:6px 0 10px">{img.replace("max-width:300px", "max-width:340px")}</div>'
        # a wide story runs its title and deck above the picture, like the headline does
        return (f'<div class="story"><div style="grid-column:1/-1;min-width:0">{_shl(st["title"])}{deck}</div>{img}<div style="grid-column:1/-1;min-width:0;max-width:100%"><p>{st["text"]}</p>{note}{facts}{bottom}</div>'
                + (f'<div class="stat pill"><span class="n">{n}</span><span class="l">{l}</span></div>' if n else '') + '</div>')
    return (f'<div class="story">{img}<div{" style=grid-column:1/-1" if st.get("wide") else ""}>{_shl(st["title"])}{deck}<p>{st["text"]}</p>{note}{facts}{bottom}</div>'
            + (f'<div class="stat pill"><span class="n">{n}</span><span class="l">{l}</span></div>' if n else '') + '</div>')

# ---------------- shell ----------------
shell = open(os.path.join(HERE, 'shell.html')).read().replace('Week 1', f'Week {W}').replace('week-1.pdf', f'week-{W}.pdf')
shell = shell.replace('The Mini Beer Minute - Week 2', f'The Mini Beer Minute - Week {W}').replace('mini-beer-minute-week-2.pdf', f'mini-beer-minute-week-{W}.pdf')
head, tail = shell.split('<!--BODY-->')
extra_css = """
.cards{display:flex!important;flex-wrap:wrap;justify-content:center;gap:10px}.cards .card{flex:0 0 calc((100% - 20px) / 3);max-width:236px}
.ph.unperformed{aspect-ratio:3/4;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;background:#0000000c}.ph.unperformed .q{font-size:44px;color:#C8102E;line-height:1}
.due{text-align:center}.due i{display:block;font-style:normal;font-family:Verdana,sans-serif;font-size:8px;letter-spacing:.16em;text-transform:uppercase;color:#8FB0BD}.due b{display:block;font-family:monospace;font-size:15px;color:#C8102E;margin-top:2px}.due.late b{background:#C8102E;color:#fff;padding:2px 8px;border-radius:3px;font-size:12px;letter-spacing:.12em}
.replay summary{cursor:pointer;list-style:none;display:flex;align-items:center;gap:8px}.replay summary::-webkit-details-marker{display:none}.replay summary:after{content:"+";font-family:monospace;font-size:14px;color:#8FB0BD;margin-left:auto}.replay[open] summary:after{content:"\\2013"}
.rp{display:flex;align-items:center;gap:10px;padding:6px 0;border-bottom:1px solid #16394A99}
@media(max-width:520px){.cards .card{flex-basis:calc(50% - 5px)}.rp span[style*="flex:0 0 120px"]{flex-basis:84px!important}}
.xlink{display:flex;justify-content:space-between;align-items:center;gap:12px;border:1px dashed #BFD9E566;border-radius:8px;padding:10px 14px;margin:6px 0 4px;font-size:12.5px;color:#8FB0BD}.xlink a{color:#F2F9FC;font-family:Verdana,sans-serif;font-size:10px;letter-spacing:.2em;text-transform:uppercase;font-weight:bold;text-decoration:none;white-space:nowrap}.xlink a{padding:12px 4px;margin:-12px -4px}.tscroll{overflow-x:auto;-webkit-overflow-scrolling:touch}
.rw{display:grid;grid-template-columns:110px 1fr auto;gap:10px;align-items:center;padding:6px 0;border-bottom:1px solid #16394A99;font-size:13px}.rw .rl{color:#BFD9E5}
.btls .bg{display:inline-flex;gap:1px;margin-right:7px}.btls .bg:last-child{margin-right:0}
.ib{display:inline-block;width:13px;height:34px;filter:drop-shadow(0 1px 1px #0004);background:url(data:image/png;base64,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) center/contain no-repeat;vertical-align:middle}.ib.off{opacity:.16;filter:grayscale(1)}
.av{display:inline-block;border-radius:50%;vertical-align:middle;border:1px solid #BFD9E555;background:#16394A center/cover no-repeat;flex:none}
.av.ini{display:inline-flex;align-items:center;justify-content:center;font-family:Georgia,serif;font-weight:bold;color:#CDEFFA}
.hs{border-radius:50%;object-fit:cover;object-position:top;vertical-align:middle;background:#0C2836;border:1px solid #BFD9E533;flex:none}
.hs.ini{display:inline-flex;align-items:center;justify-content:center;font-size:9px;color:#8FB0BD}
.nm{display:inline-flex;align-items:center;gap:8px;white-space:nowrap}
table td{padding-top:7px;padding-bottom:7px}
.srow{grid-template-columns:150px 1fr 52px}.srow .sm{display:block;font-size:10px;color:#8FB0BD;line-height:1.2}
.ledg{padding:5px 0}.lrow{padding:4px 0}
.ico{width:12px;height:12px;vertical-align:middle;fill:#8FB0BD}.ico.btl{width:9px;height:16px;fill:#C8102E}.ico.btl.off{fill:#16394A}.ico.jacket{fill:#5FC6DB;width:15px;height:15px}.ico.suit{fill:#C8102E;width:15px;height:15px}
.ico.scissors,.ico.gavel{width:11px;height:11px;margin-right:3px}
.pill{display:inline-block;font-size:8.5px;font-family:monospace;letter-spacing:.08em;padding:1px 5px;border-radius:3px;vertical-align:middle;color:#061520;font-weight:bold}
.pill.QB{background:#F2C94C}.pill.RB{background:#5FC6DB}.pill.WR{background:#8FD694}.pill.TE{background:#E7A0F0}.pill.K{background:#BFD9E5}.pill.DEF{background:#F08A7A}
.grade{display:inline-flex;align-items:center;justify-content:center;width:24px;height:24px;border-radius:5px;font-family:Georgia,serif;font-weight:bold;font-size:14px;color:#061520}
.gA{background:#5FC6DB}.gB{background:#8FD694}.gC{background:#F2C94C}.gD{background:#F0A070}.gF{background:#C8102E;color:#F2F9FC}.gI{background:#1B4F72;color:#fff}.gI .ib{width:22px;height:46px}
.usd{font-family:monospace;font-size:11px;background:#16394A;border:1px solid #BFD9E533;border-radius:10px;padding:1px 7px;color:#CDEFFA;white-space:nowrap}
.btls{display:inline-flex;gap:2px;flex-wrap:wrap;vertical-align:middle}
.form{display:inline-flex;gap:2px;vertical-align:middle}.form i{display:inline-block;width:7px;height:7px;border-radius:50%;border:1.5px solid #5FC6DB}.form i.w{background:#5FC6DB}.form i.l{border-color:#C8102E88}.form i:nth-child(2n){margin-right:3px}
.luck{display:inline-block;position:relative;width:44px;height:8px;background:#16394A66;border-radius:2px;vertical-align:middle}.luck i{position:absolute;top:0;height:8px;border-radius:2px}
.story{display:grid;grid-template-columns:auto 1fr;gap:14px;align-items:start;border:1px solid #BFD9E533;border-radius:12px;padding:14px;background:linear-gradient(160deg,#0C2836,#08202c)}
.story p{font-size:14px;line-height:1.55;margin:4px 0 8px}.story .stat{display:flex;align-items:baseline;gap:10px}.story .stat.pill{grid-column:1/-1;justify-content:center;align-items:center;gap:14px;border:1px solid #BFD9E555;border-radius:999px;padding:8px 18px;margin-top:4px;background:#ffffff08}.story .stat .n{font-family:monospace;font-size:26px;color:#C8102E;font-weight:bold}.story .stat .l{font-size:11px;color:#8FB0BD;letter-spacing:.06em;text-transform:uppercase}
.mcard{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:10px}
.mc{border:1px solid #BFD9E533;border-radius:10px;padding:10px;background:#0C283655}
.mc .row{display:grid;grid-template-columns:1fr auto 1fr;gap:6px;align-items:center}.mc .row .r{text-align:right}
.mc .who{font-weight:bold;font-size:13px}.mc .pts{font-family:monospace;font-size:15px;display:block}.mc .sub{font-size:10px;color:#8FB0BD;display:block;font-family:monospace}
.mc .tug{height:6px;border-radius:3px;background:#C8102E77;position:relative;margin:7px 0 4px;overflow:hidden}.mc .tug i{position:absolute;left:0;top:0;bottom:0;background:#5FC6DB;border-radius:3px}
.mc .foot{font-size:10.5px;color:#8FB0BD;text-align:center}
.lad{margin-top:10px}.lrow{display:grid;grid-template-columns:118px 1fr 58px;gap:8px;align-items:center;padding:3px 0;font-size:12px}
.lrow .bar{height:16px;border-radius:3px;position:relative;background:#16394A66}.lrow .bar i{display:block;height:16px;border-radius:3px}.lrow .bar span{position:absolute;left:8px;top:0;line-height:16px;font-size:10px;color:#F2F9FC;white-space:nowrap}
.lrow .sc{font-family:monospace;font-size:12px;text-align:right}
.lmed{display:grid;grid-template-columns:118px 1fr 58px;gap:8px;align-items:center;margin:4px 0}.lmed div{border-top:1px dashed #C8102E99}.lmed span{font-size:9.5px;color:#C8102E;letter-spacing:.08em;text-transform:uppercase;text-align:right;white-space:nowrap}
.diff{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:9px}.diff.three{grid-template-columns:1fr 1fr 1fr}.dcol{border:1px solid var(--edge);border-radius:9px;padding:10px 11px}.dcol.hot{border-color:#C8102E55;background:#C8102E0a}.dcol.cool{border-color:#5FC6DB55;background:#5FC6DB0a}
.drow{padding:7px 0;border-bottom:1px solid #16394A99;font-size:11.5px;line-height:1.45}.drow:last-child{border:0}.drow b{font-size:12.5px}
.faces{display:flex;align-items:center;gap:8px;margin:4px 0 3px}.faces .f{text-align:center;font-size:10px;color:#8FB0BD;line-height:1.2}.faces .f .mono{display:block;color:#F2F9FC;font-size:11px}.faces .vs{color:#8FB0BD;font-size:10px}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:12px}.card{border:1px solid #CDEFFA44;border-radius:10px;overflow:hidden;background:#0C283655;position:relative}
.card img.ph{width:100%;aspect-ratio:3/4;object-fit:cover;display:block}.card .meta{padding:9px 8px 11px;text-align:center}.card .who{font-size:19px;font-weight:bold;line-height:1.1}
.card .sc{font-family:monospace;font-size:25px;color:#C8102E;font-weight:bold;line-height:1.1;margin:3px 0 2px}.card .pl{font-size:12px;color:#8FB0BD;line-height:1.3}
.card .chip{position:absolute;left:6px;bottom:96px;border:2px solid #C8102E;border-radius:50%;background:#061520}
.claim{display:grid;grid-template-columns:44px 1fr minmax(0,50%);gap:10px;padding:12px 0;border-bottom:1px solid #16394A99;align-items:center}.claim:last-child{border:0}
.claim.graded{grid-template-columns:54px 62px 44px 1fr minmax(0,44%)}.bigusd{display:flex;align-items:center;font-family:Georgia,serif;font-weight:bold;font-size:26px;letter-spacing:-.5px;color:#F2F9FC}.glegend{display:flex;flex-wrap:wrap;gap:6px 14px;margin:8px 0 4px;font-size:11px;color:#8FB0BD}.glegend span{display:inline-flex;align-items:center;gap:6px}.glegend .biggrade{width:22px;height:22px;font-size:14px;border-radius:4px;flex:none}.glegend .ib{width:9px;height:19px}
.biggrade{width:54px;height:54px;border-radius:8px;display:flex;align-items:center;justify-content:center;font-family:Georgia,serif;font-weight:bold;font-size:34px;color:#061520}
.claim .top{display:flex;align-items:center;gap:7px;flex-wrap:wrap;font-size:13px}.claim .top b{font-size:14px}.claim .why{font-size:12.5px;line-height:1.45;color:#CDEFFA;justify-self:end;width:100%}.claim .why .bid{display:block;font-size:11px;color:#8FB0BD;margin-top:3px}.claim .why:empty{display:none}@media(max-width:520px){.claim{grid-template-columns:44px 1fr}.claim.graded{grid-template-columns:54px 62px 44px 1fr}.claim .why{grid-column:1/-1}}
.ladder{display:flex;flex-direction:column;gap:2px;margin-top:5px}.ladder div{display:grid;grid-template-columns:56px 1fr;gap:6px;align-items:center;font-size:10px;color:#8FB0BD}
.ladder i{display:block;height:7px;border-radius:2px;background:#5FC6DB66}.ladder .win i{background:#5FC6DB}
.sc-wrap{margin-top:8px}.sc-wrap svg{width:100%;height:auto;display:block}
.sur{margin-top:8px}.srow{display:grid;grid-template-columns:150px 1fr 52px;gap:8px;align-items:center;padding:3px 0;font-size:12px}
.srow .trk{position:relative;height:12px}.srow .trk i{position:absolute;top:0;height:12px;border-radius:2px}.srow .trk:before{content:"";position:absolute;left:50%;top:-2px;bottom:-2px;border-left:1px solid #BFD9E555}.srow .v{font-family:monospace;font-size:11px;text-align:right}
.rr{display:grid;grid-template-columns:120px 62px 1fr 62px;gap:8px;align-items:center;padding:4px 0;font-size:11.5px}
.rr .stk{display:flex;height:16px;border-radius:3px;overflow:hidden;background:#16394A44}.rr .stk i{display:block;height:16px}
.rr .stk .t{background:#5FC6DB}.rr .stk .p{background:#5FC6DB66}.rr .stk .m{background:transparent}.rr .stk .b{background:#C8102E}
.rr .ln{font-family:monospace;font-size:10.5px;color:#CDEFFA;text-align:right}.rr .ln.r{text-align:left;color:#E8a0a8}.rr .sub{display:block;font-family:monospace;font-size:9.5px;color:#8FB0BD}
.series{display:inline-flex;gap:3px;align-items:center;margin-top:4px}.series i{display:inline-block;width:8px;height:8px;border-radius:50%;border:1.5px solid #5FC6DB}.series i.w{background:#5FC6DB}.series i.l{border-color:#C8102E88}
.heat{border-collapse:collapse;margin-top:8px;width:auto}.heat td,.heat th{padding:1px;text-align:center}.heat td.lbl{width:1%;white-space:nowrap}
.trophies{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:10px;align-items:start}
.cab{border-radius:6px;padding:10px 12px 14px;position:relative}
.cab .plate{font-family:Georgia,serif;font-size:11px;letter-spacing:.18em;text-transform:uppercase;text-align:center;padding:4px 8px;border-radius:3px;margin:0 auto 10px;width:max-content}
.cab .shelf{display:grid;grid-template-columns:44px 1fr;gap:8px;align-items:center;padding:12px 8px 8px;position:relative}
.cab .yr{font-family:monospace;font-size:11px;text-align:center;padding:2px 0;border-radius:2px}
.cab .win{display:flex;align-items:center;gap:8px}.cab .win .ico{width:40px;height:40px;flex:none}
.cab .win b{display:block;font-size:14px;line-height:1.1}.cab .win .sub{display:block;font-size:9.5px;font-family:monospace;letter-spacing:.06em;text-transform:uppercase;margin-top:2px}
/* the good cabinet: oiled wood, brass, a glass sheen */
.cab.good{background:repeating-linear-gradient(90deg,#5a3a1e 0 3px,#4e321a 3px 5px,#63421f 5px 9px),#5a3a1e;border:6px solid #3a2410;box-shadow:inset 0 0 30px #00000088,0 4px 14px #0008}
.cab.good:before{content:"";position:absolute;inset:0;background:linear-gradient(105deg,#ffffff18 0%,#ffffff00 35%,#ffffff00 70%,#ffffff10 100%);pointer-events:none;border-radius:2px}
.cab.good .plate{background:linear-gradient(#e6c65a,#b8901f);color:#2a1a05;border:1px solid #f5dd88;box-shadow:0 1px 2px #0006}
.cab.good .shelf{border-bottom:5px solid #2b1a0b;box-shadow:0 5px 0 #7a5530}
.cab.good .yr{background:linear-gradient(#e6c65a,#b8901f);color:#2a1a05;border:1px solid #f5dd88}
.cab.good .ico.jacket{fill:#3FA36A;filter:drop-shadow(0 0 5px #6fdc9aaa)}
.cab.good .win b{color:#F7EEDB}.cab.good .win .sub{color:#d9b866}
/* the bad cabinet: grey wood, warped shelves, a broken board, plates hanging by one nail */
.cab.bad{background:repeating-linear-gradient(90deg,#4a4740 0 2px,#3d3b35 2px 6px,#524e46 6px 9px),#4a4740;border:6px solid #2c2a26;border-top-width:8px;box-shadow:inset 0 0 30px #000a;transform:rotate(.6deg)}
.cab.bad .plate{background:#6d6a62;color:#d8d3c4;border:1px solid #8a867c;transform:rotate(-3deg)}
.cab.bad .shelf{border-bottom:5px solid #26241f;box-shadow:0 4px 0 #5e5a50}
.cab.bad .shelf:nth-child(2){transform:rotate(-2.2deg)}.cab.bad .shelf:nth-child(3){transform:rotate(1.6deg);border-bottom-style:dashed}.cab.bad .shelf:nth-child(4){transform:rotate(-3.4deg)}
.cab.bad .shelf:after{content:"";position:absolute;right:6px;top:8px;width:4px;height:4px;border-radius:50%;background:#1a1916;box-shadow:0 0 0 1px #777}
.cab.bad .yr{background:#7a7568;color:#2a2822;border:1px solid #9a9488;transform:rotate(-7deg);box-shadow:1px 2px 0 #0006}
.cab.bad .ico.suit{fill:#cfc9bb;opacity:.9}.cab.bad .win .av{filter:grayscale(.35) contrast(.9)}
.cab.bad .win b{color:#e6e1d3}.cab.bad .win .sub{color:#b5b0a3}
@media(max-width:520px){.trophies{grid-template-columns:1fr}}.heat td.c{width:26px;height:26px;border-radius:3px;font-family:monospace;font-size:8.5px;color:#F2F9FC}.heat th{font-size:10px;color:#8FB0BD;font-weight:normal}.heat td.lbl{text-align:right;padding-right:5px}
.trophy{display:grid;grid-template-columns:52px 1fr 1fr;gap:8px 12px;align-items:center;margin-top:8px;font-size:12px}.trophy .yr{font-family:monospace;color:#8FB0BD}.trophy .sub{display:block;font-size:10px;color:#8FB0BD;font-family:monospace}
.ledg{display:grid;grid-template-columns:110px 1fr 28px;gap:8px;align-items:center;padding:3px 0;font-size:12px}.ledg .mono{text-align:right}
.gwrap{overflow-x:auto}
@media(max-width:520px){.diff,.diff.three,.mcard{grid-template-columns:1fr}.card .who{font-size:15px}.card .sc{font-size:20px}.card .pl{font-size:10.5px}.card .chip{bottom:82px}.lrow,.lmed{grid-template-columns:96px 1fr 52px}.srow{grid-template-columns:84px 1fr 46px}.rr{grid-template-columns:92px 52px 1fr 52px}.heat td.c{width:20px;height:20px;font-size:7px}.story{grid-template-columns:1fr}}
"""
head = head.replace('</style>', extra_css + OWNER_CSS + '</style>', 1)
ICONS = ('<svg width="0" height="0" style="position:absolute"><defs>'
         '<symbol id="btl" viewBox="0 0 9 16"><path d="M3 0h3v3.2l1.6 2.2c.3.4.4.8.4 1.3V14.5A1.5 1.5 0 0 1 6.5 16h-4A1.5 1.5 0 0 1 1 14.5V6.7c0-.5.1-.9.4-1.3L3 3.2z"/></symbol>'
         # a blazer: shoulders, lapels folding in to the button, two front panels
         '<symbol id="jacket" viewBox="0 0 32 32"><path d="M11 3 3 7l-1 9 4 1-1 12h9V16l2 3 2-3v13h9L26 17l4-1-1-9-8-4-5 6z"/><path d="M11 3l5 6 5-6-2 9-3 4-3-4z" fill="#0b3f1e" opacity=".55"/><path d="M13 12l3 4 3-4v-2l-3 3-3-3z" fill="#f4ecd8" opacity=".85"/><circle cx="16" cy="21" r="1.1" fill="#F2C14E"/><circle cx="16" cy="25" r="1.1" fill="#F2C14E"/><path d="M6 22h2M24 22h2" stroke="#0b3f1e" stroke-width="1.2" opacity=".6"/>'
         '<path d="M16 8l-3 9 3 4 3-4z" fill="#061520" fill-opacity=".35"/><circle cx="16" cy="18.5" r="1" fill="#061520"/></symbol>'
         # coveralls: bib top with straps, legs, a nameplate on the chest
         '<symbol id="suit" viewBox="0 0 32 32"><path d="M9 2h3v6h8V2h3v10l2 3v15h-7l-2-9-2 9H7V15l2-3z"/>'
         '<rect x="12" y="10" width="8" height="3" rx=".5" fill="#C8102E"/></symbol>'
         '<symbol id="scissors" viewBox="0 0 16 16"><circle cx="4" cy="4" r="2.4"/><circle cx="4" cy="12" r="2.4"/><path d="M6 5.5 15 12l-1.2 1.2L6 8.2zM6 10.5 15 4l-1.2-1.2L6 7.8z"/></symbol>'
         '<symbol id="gavel" viewBox="0 0 16 16"><path d="M9 1l6 6-2 2-6-6zM7 5l4 4-7 7-4-4z"/></symbol>'
         '</defs></svg>')

# ---------------- IN THIS ISSUE: the three stories in a line each, with jumps ----------------
def _plain(t): return re.sub(r'<[^>]+>', '', str(t or '')).strip()
_ARROW = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 0 1 15.5-6.2L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-15.5 6.2L3 16"/><path d="M3 21v-5h5"/></svg>'
def index_block():
    """The Inside strip: one line in the ear under the dateline, the two inside stories by short title and page, then the parts."""
    items = ''
    for key, page in ((('special', 'Extra'), ('mid', 'A2'), ('mid2', 'A3'), ('closer', 'A4')) if EDITORIAL.get('mid2') else (('special', 'Extra'), ('mid', 'A2'), ('closer', 'A3'))):
        if key not in EDITORIAL: continue
        st = EDITORIAL[key]; t = _plain(st.get('short') or st.get('brief') or st['title'])
        items += f'<a href="#s-{key}">{t}<span class="pg">{page}</span></a>'
    if _ed.get('BACK_PAGES'):
        return f'<div class="inside"><span class="ins">Inside</span>{items}</div><button type="button" class="flipbtn lite top" data-flip="back">{_ARROW}Flip to The Back Pages<span class="fb-s">Blotter &middot; Box Scores &middot; Markets &middot; Forecast</span></button>'
    else: items += ''.join(f'<a href="#{a}">{t}</a>' for a, t in (('p-blotter', 'Blotter'), ('p-scores', 'Box Scores'), ('p-forecast', 'Forecast')))
    return f'<div class="inside"><span class="ins">Inside</span>{items}</div>'

# ---------------- MASTHEAD + LEAD ----------------
body = ICONS + f"""
<div class="label"><div id="bubs"></div>
<div class="crest">Blood, Sweat &amp; Mini Beers &middot; Week {W} Readout</div>
<h1>The Mini Beer Minute</h1>
<div class="sub">{EDITORIAL['sub']}</div>
<div class="badge">{("ISSUE " + str(ISSUE)) if _ed.get("BACK_PAGES") else f"ISSUE {ISSUE} &middot; WEEK {W} &middot; {MONTH}"}</div>{index_block()}</div>
""" + RULE + '<div id="s-lead">' + story(EDITORIAL['lead'], big=True) + '</div>'

# tap a column head to sort: records like 8-2 sort by wins then losses, numbers as numbers, everything else as text
SORT_JS = ('<style>table.sortable th{cursor:pointer;user-select:none;white-space:nowrap}table.sortable th.on:after{content:" \\25BE";font-size:10px}table.sortable th.on.up:after{content:" \\25B4"}</style>'
           '<script>(function(){document.querySelectorAll("table.sortable").forEach(function(t){var hs=t.rows[0].cells;[].forEach.call(hs,function(h,i){h.addEventListener("click",function(){'
           'var up=h.classList.contains("on")&&!h.classList.contains("up");[].forEach.call(hs,function(x){x.classList.remove("on","up")});h.classList.add("on");if(up)h.classList.add("up");'
           'var rows=[].slice.call(t.rows,1);function key(r){var v=(r.cells[i]||{}).textContent.trim();var m=v.match(/^(-?\\d+)-(\\d+)$/);if(m)return[+m[1],-m[2]];var n=parseFloat(v.replace(/[^\\d.\\-]/g,""));return isNaN(n)?[v.toLowerCase()]:[n];}'
           'rows.sort(function(a,b){var ka=key(a),kb=key(b);for(var j=0;j<Math.max(ka.length,kb.length);j++){var x=ka[j],y=kb[j];if(x===y)continue;if(x===undefined)return 1;if(y===undefined)return -1;return (x<y?-1:1)*(up?1:-1)}return 0});'
           'rows.forEach(function(r){t.appendChild(r)});rows.forEach(function(r,k){var c=r.cells[0];if(c&&c.classList.contains("mono")&&/^\\d+$/.test(c.textContent.trim()))c.textContent=k+1});'
           '})})})})();</script>')

# ---------------- PART I: STANDINGS ----------------
lmax = max(abs(r['luck']) for r in S['standings']) or 1
rows = ''
for r in S['standings']:
    hw, mw = r['h2h_w'], r['med_w']; hl, ml = W - hw, W - mw
    rows += (f'<tr><td class="mono dim">{r["rank"]}</td><td><span class="nm">{av(r["owner"])}<b>{r["owner"]}</b></span></td>'
             f'<td class="mono" style="color:{rcol(r["w"], r["l"])}">{r["w"]}-{r["l"]}</td><td class="mono dim">{hw}-{hl}</td><td class="mono dim">{mw}-{ml}</td>'
             f'<td class="mono" style="color:{"#5FC6DB" if r["pf"] - r["pa"] >= 0 else "#C8102E"}">{r["pf"] - r["pa"]:+.2f}</td><td class="mono">{r["allplay"][0]}-{r["allplay"][1]}</td><td>{usd(FAAB - r["faab_used"])}</td></tr>')
unlucky = min(S['standings'], key=lambda r: r['luck'])
star = defaultdict(float); star_id = {}
for w_ in S['weeks']:
    for p in w_['teams'][unlucky['owner']]['starters']:
        star[p['name']] += p['pts']; star_id[p['name']] = (p['id'], p['pos'])
sname, spts = max(star.items(), key=lambda x: x[1])
body += '<!--S:standings-->' + RULE + eb('Standings') + \
    f'<div class="tscroll"><table class="sortable"><tr><th>#</th><th>Owner</th><th>Rec</th><th>H2H</th><th>Median</th><th>+/-</th><th>All-Play</th><th>FAAB</th></tr>{rows}</table></div>' + SORT_JS

# ---------------- PART II: ICE DESK ----------------
# kickoff times for the week: an Ice must be performed within seven days of the kickoff of the game it happened in
_sc_path = os.path.join(ROOT, 'data', 'raw', f'scores_{W}.json')
try:
    if not os.path.exists(_sc_path):
        json.dump(json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.sleeper.app/scores/nfl/regular/{CUR}/{W}', headers={'User-Agent': 'Mozilla/5.0'}), timeout=30)), open(_sc_path, 'w'))
    _kick = {}
    for gm in json.load(open(_sc_path)):
        md = gm.get('metadata') or {}
        for t in (md.get('home_team'), md.get('away_team')):
            if t: _kick[t] = int(gm.get('start_time') or 0)
except Exception: _kick = {}
_PJ2 = json.load(open(os.path.join(ROOT, 'data', 'raw', 'players.json')))
try: _DUE = {(d['owner'], int(d['week']), d['player']): d for d in json.load(open(os.path.join(ROOT, 'data', 'ice_due.json')))['due']}
except Exception: _DUE = {}
def ice_due(ice):
    o = _DUE.get((ice['owner'], W, ice['player']))   # a deadline the league set by hand (Ian's empty slot, Week 6: Thursday kickoff)
    if o: return None if o.get('done') else int(o['due_ms'])
    team = ice['id'] if ice['pos'] == 'DEF' else (_PJ2.get(ice['id'], {}) or {}).get('team')
    ms = _kick.get(team)
    return ms + 7 * 86400 * 1000 if ms else None
cards = ''
for ice in wk['ices']:
    f = next((v for (o, k), v in PHOTOS.items() if o == ice['owner'] and k in ice['player']), None)
    due = ice_due(ice)
    if f: pic = f'<img class="ph" src="{photo(f)}">'
    else:
        timer = (f'<div class="due" data-due="{due}"><i>Countdown to the penalty Ice</i><b>--</b></div>' if due else '')
        pic = f'<div class="ph unperformed"><span class="q">?</span>{timer}</div>'
    cards += (f'<div class="card">{pic}<div class="chip">{hs(ice["id"], ice["pos"], 34)}</div><div class="meta"><div class="who">{ice["owner"]}</div>'
              f'<div class="sc">{ice["pts"]:.2f}</div><div class="pl">{ice["player"]} {pill(ice["pos"])}</div></div></div>')

def dry_sign():
    """The workplace safety sign for a week with no Ice: days since the last one, counted from the Monday night of the last week that had one."""
    import datetime as _dt
    last_w = max((w_['week'] for w_ in S['weeks'] if w_['ices']), default=None)
    sundays = [ms for ms in _kick.values() if ms and _dt.datetime.fromtimestamp(ms / 1000).weekday() == 6]
    if last_w is None or not sundays: days = 7
    else:
        sunday = _dt.datetime.fromtimestamp(min(sundays) / 1000).date()
        monday_last = sunday - _dt.timedelta(days=7 * (W - last_w) - 1)
        days = max(1, (_dt.date.today() - monday_last).days)
    digits = ''.join(f'<g transform="translate({i * 58} 0)"><rect width="50" height="64" rx="5" fill="#111"/><rect y="31" width="50" height="2" fill="#000" opacity=".8"/>'
                     f'<text x="25" y="50" text-anchor="middle" font-family="Courier New,monospace" font-weight="700" font-size="48" fill="#f3f0e6">{c}</text></g>' for i, c in enumerate(f'{days:02d}'))
    dw = 58 * len(f'{days:02d}') - 8
    btl = photo('smirnoff-ice.png')
    img_tag = f'<image href="{btl}" x="530" y="60" width="36" height="72" preserveAspectRatio="xMidYMid meet"/>' if btl else ''
    return (f'<div class="drysign"><svg viewBox="0 0 600 330" role="img" aria-label="This league has gone {days} days without an Ice">'
            '<defs><pattern id="hz" width="28" height="28" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="14" height="28" fill="#111"/><rect x="14" width="14" height="28" fill="#f2b600"/></pattern></defs>'
            '<rect x="2" y="2" width="596" height="326" rx="10" fill="#f2b600" stroke="#111" stroke-width="4"/>'
            '<rect x="2" y="2" width="596" height="18" fill="url(#hz)"/><rect x="2" y="310" width="596" height="18" fill="url(#hz)"/>'
            '<circle cx="26" cy="40" r="6" fill="#555" stroke="#222"/><circle cx="574" cy="40" r="6" fill="#555" stroke="#222"/><circle cx="26" cy="290" r="6" fill="#555" stroke="#222"/><circle cx="574" cy="290" r="6" fill="#555" stroke="#222"/>'
            '<text x="300" y="72" text-anchor="middle" font-family="Arial Black,Arial,sans-serif" font-weight="900" font-size="30" fill="#111" letter-spacing="2">THIS LEAGUE HAS GONE</text>'
            f'<g transform="translate({300 - dw / 2} 96)">{digits}</g>'
            '<text x="300" y="206" text-anchor="middle" font-family="Arial Black,Arial,sans-serif" font-weight="900" font-size="30" fill="#111" letter-spacing="2">DAYS WITHOUT AN ICE</text>'
            '<text x="300" y="248" text-anchor="middle" font-family="Arial,sans-serif" font-size="13" fill="#111" letter-spacing="3">REPORT ALL ZEROS TO THE COMMISSIONER</text>'
            + img_tag +
            '<text x="300" y="292" text-anchor="middle" font-family="Arial,sans-serif" font-weight="700" font-size="12" fill="#111" letter-spacing="4">BLOOD, SWEAT &amp; MINI BEERS &middot; EST. 2022</text>'
            '</svg></div><style>.drysign{margin:10px auto 4px;max-width:520px}.drysign svg{width:100%;display:block;filter:drop-shadow(0 6px 14px #0006)}</style>')
DUE_JS = '<script>(function(){var ds=document.querySelectorAll(".due[data-due]");if(!ds.length)return;function t(){var now=Date.now();ds.forEach(function(d){var left=+d.dataset.due-now,b=d.querySelector("b");if(left<=0){b.textContent="PENALTY ICE";d.classList.add("late");return}var s=Math.floor(left/1000),dd=Math.floor(s/86400),h=Math.floor(s%86400/3600),m=Math.floor(s%3600/60),sc=s%60;b.textContent=(dd?dd+"d ":"")+h+"h "+m+"m "+(sc<10?"0":"")+sc+"s"})}t();setInterval(t,1000)})();</script>'
# radar replay: one row per starter the radar flagged, at the highest level he reached, with how it ended
averted_html = ''
_lp = os.path.join(ROOT, 'data', 'logs', f'radar_log_wk{W}.json')
if os.path.exists(_lp):
    _L = json.load(open(_lp))
    _TC = {'confirmed': ('#1B4F72', 'Ice confirmed', 5), 'injury': ('#8E1B5E', 'Injury warning', 4.5), 'warning': ('#B3261E', 'Warning', 4), 'watch': ('#C9601E', 'Watch', 3), 'adv': ('#C9901E', 'Advisory', 2), 'outlook': ('#2C7A8C', 'Outlook', 1)}
    _top = {}; _end = {}
    for e in _L:
        if e['kind'] in _TC and (e['id'] not in _top or _TC[e['kind']][2] > _TC[_top[e['id']]['kind']][2]): _top[e['id']] = e
        if e['kind'] in ('averted', 'confirmed'): _end[e['id']] = e
    for pid, e in _end.items():   # an averted player reached a warning by definition, even if the radar missed logging it
        if e['kind'] == 'averted' and pid not in _top: _top[pid] = dict(e, kind='warning')
    _rows_l = sorted(_top.values(), key=lambda e: (-_TC[e['kind']][2], e['clock']))
    if _rows_l:
        _final = {x['id']: x['pts'] for o_ in S['weeks'][W - 1]['teams'].values() for x in o_['starters']}   # how each flagged starter actually finished
        def _outcome(e):
            fin = _end.get(e['id'])
            if fin and fin['kind'] == 'averted': return f'<span style="color:#2E7D4F;font-weight:700">Averted</span> <span class="dim">{("at " + fin["low_at"] + ", ") if fin.get("low_at") else ""}finished {fin["pts"]:.2f}</span>'
            if e['kind'] == 'confirmed' or (fin and fin['kind'] == 'confirmed'): return '<span style="color:#1B4F72;font-weight:700">Iced</span>'
            return f'<span class="dim">finished {_final.get(e["id"], e["pts"]):.2f}</span>'
        _rows = ''.join(f'<div class="rp"><span class="mono dim" style="flex:0 0 66px;font-size:11px">{e["clock"]}</span>'
                        f'{hs(e["id"], e["pos"], 26) if not e.get("empty") else ""}<span style="flex:1;min-width:0"><b>{e["player"]}</b> {pill(e["pos"])} <span class="nm">{av(e["owner"], 18)}{e["owner"]}</span></span>'
                        f'<span style="flex:0 0 auto;font-size:11px;font-weight:700;color:{_TC[e["kind"]][0]}">{_TC[e["kind"]][1]}</span>'
                        f'<span style="flex:0 0 120px;text-align:right;font-size:11px">{_outcome(e)}</span></div>' for e in _rows_l)
        averted_html = RULE + f'<details class="replay"><summary><span class="eyebrow" style="margin:0;display:inline-block">Radar Replay</span><span class="dim tiny"> &middot; {len(_rows_l)} starters flagged, the highest level each reached</span></summary><div style="font-size:12.5px;margin-top:8px">{_rows}</div></details>'
tally = S['ice_tally']
order = sorted(OWNERS, key=lambda n: (-tally.get(n, {}).get('total', 0), n))
trows = ''
for n in order:
    t = tally.get(n, {}); tot = t.get('total', 0)
    cells = ''.join(f'<td style="text-align:center">{bottles(t[p]) if t.get(p) else "<span style=color:#33586b>&middot;</span>"}</td>' for p in POS)
    trows += f'<tr><td><span class="nm">{av(n, 20)}<b>{n}</b></span></td>{cells}<td style="white-space:nowrap">{shelf(tot)} <span class="mono" style="color:{"#F2F9FC" if tot else "#8FB0BD"}">{tot}</span></td></tr>'
lg = ''.join(f'<td class="mono" style="text-align:center;color:#BFD9E5">{sum(tally.get(n, {}).get(p, 0) for n in order) or "&middot;"}</td>' for p in POS)
tally_html = (f'<table style="font-size:12px"><tr><th>Owner</th>{"".join(f"<th style=text-align:center>{p}</th>" for p in POS)}<th>Shelf</th></tr>{trows}'
              f'<tr style="border-top:1px solid #BFD9E555"><td class="dim tiny">League</td>{lg}<td class="mono" style="color:#BFD9E5">{S["ice_total"]}</td></tr></table>')
body += '<!--S:ices--><span id="p-blotter" class="anc"></span>' + cap('PART I &middot; BLOTTER') + note('Zero or below in your lineup and you drink. Kickers and defenses count.', 'margin:0') + \
    (f'<div class="cards">{cards}</div>' + DUE_JS if cards else dry_sign()) + averted_html + '<div style="margin-top:14px"></div>' + eb('Season Tally by Position') + tally_html
if wk['near_misses']:
    nm = ''.join(f'<tr><td><span class="nm">{av(x["owner"], 20)}<b>{x["owner"]}</b></span></td><td><span class="nm">{hs(x["id"], x["pos"], 24)}{x["player"]} {pill(x["pos"])}</span></td><td class="mono rail">{x["pts"]:.2f}</td></tr>' for x in wk['near_misses'])
    body += RULE + eb('Near Misses') + note('Two points or under. Close does not count.', 'margin-top:0') + f'<table><tr><th>Owner</th><th>Starter</th><th>Points</th></tr>{nm}</table>'

# ---------------- PART III: THE GAUNTLET ----------------
def mcard(a, b, a_pts, b_pts, foot, a_sub='', b_sub='', share=None, dec=2):
    share = share if share is not None else a_pts / (a_pts + b_pts)
    return (f'<div class="mc"><div class="row"><div><span class="nm">{av(a, 26)}<span class="who">{a}</span></span><span class="pts">{a_pts:.{dec}f}</span>{f"<span class=sub>{a_sub}</span>" if a_sub else ""}</div>'
            f'<span class="dim" style="font-size:10px">vs</span><div class="r"><span class="nm"><span class="who">{b}</span>{av(b, 26)}</span><span class="pts">{b_pts:.{dec}f}</span>{f"<span class=sub>{b_sub}</span>" if b_sub else ""}</div></div>'
            f'<div class="tug"><i style="width:{100 * share:.1f}%"></i></div><div class="foot">{foot}</div></div>')
sb = ''.join(mcard(g['a'], g['b'], g['a_pts'], g['b_pts'], f'{g["a"]} by {g["margin"]:.2f}') for g in wk['games'])
g_order = sorted(T, key=lambda n: -T[n]['pts']); mx = T[g_order[0]]['pts']
lad = ''
for i, n in enumerate(g_order):
    t = T[n]; above = t['pts'] > wk['median']; col = '#5FC6DB' if above else '#C8102E'
    if i == 6: lad += f'<div class="lmed"><span>the cut {wk["median"]:.2f}</span><div></div><span></span></div>'
    lad += (f'<div class="lrow"><span class="nm">{av(n, 22)}<b>{n}</b></span><div class="bar"><i style="width:{100 * t["pts"] / mx:.1f}%;background:{col}{"" if above else "99"}"></i>'
            f'<span>{t["allplay"][0]}-{t["allplay"][1]} against the field</span></div><div class="sc" style="color:{col}">{t["pts"]:.2f}</div></div>')
body += '<!--S:scores--><span id="p-scores" class="anc"></span>' + cap('PART II &middot; BOX SCORES') + eb('Scoreboard') + f'<div class="mcard">{sb}</div>' + RULE + eb('The Line') + \
    f'<div class="lad">{lad}</div>' + (note(f'The line was {prev["median"]:.2f} last week.', 'margin-top:6px') if prev else '')

calls = wk['lineup_calls']
def margins(n):
    t = T[n]; m = []
    if t['h2h'] == 'W': m.append(t['pts'] - t['opp_pts'])
    if t['median'] == 'W': m.append(t['pts'] - wk['median'])
    return m
cost = [c for c in calls if c['flipped']]
away = sorted([c for c in calls if not c['flipped'] and any(c['gain'] > m for m in margins(c['owner']))], key=lambda c: -c['gain'])[:3]
# blunders: anything that flipped a result first, then the biggest benches that are not already lucky breaks
blunders = cost + [c for c in sorted(calls, key=lambda c: -c['gain']) if c not in cost and c not in away]
blunders = blunders[:3]
called = sorted(wk.get('right_calls', []), key=lambda r: -r['margin'])[:3]
def chalk(c):
    # playing the projection is the default, so only going against it and losing gets a word
    return 'He went against the projection.' if c.get('chalk') is False else ''
def what(c):
    f = c['flipped']; pre = chalk(c) + (' ' if chalk(c) else '')
    if not f: return pre
    if 'h2h' in f and 'median' in f: return pre + '<span class="hot">Cost him both games.</span>'
    if 'h2h' in f: return pre + f'<span class="hot">Cost him the match. {T[c["owner"]]["opp"]} won by {T[c["owner"]]["opp_pts"] - T[c["owner"]]["pts"]:.2f}.</span>'
    return pre + f'<span class="hot">Cost him the cut, by {wk["median"] - T[c["owner"]]["pts"]:.2f}.</span>'
def called_tail(c): return f'Projected {c["started_proj"]:.1f} against {c["benched_proj"]:.1f}.'
def why(c):
    ms = margins(c['owner']); return f'Won anyway, by {min(ms):.2f}.' if ms else ''
def drows(items, fn, over='over'):
    out = ''
    for c in items:
        out += (f'<div class="drow"><b>{c["owner"]}</b> &middot; {lastname(c["started"])} {over} {lastname(c["benched"])}'
                f'<div class="faces"><div class="f">{hs(c["started_id"], c["started_pos"], 36)}<span class="mono">{c["started_pts"]:.2f}</span>started</div>'
                f'<span class="vs">{over}</span><div class="f">{hs(c["benched_id"], c["benched_pos"], 36)}<span class="mono">{c["benched_pts"]:.2f}</span>benched</div></div><span class="dim">{fn(c)}</span></div>')
    return out or '<div class="drow dim">Nobody this week.</div>'
hopeless = [c['owner'] for c in calls if not c['best_lineup_flips'] and T[c['owner']]['h2h'] == 'L' and T[c['owner']]['median'] == 'L']
closest = min(calls, key=lambda c: c['gain'])
tail_note = ''
if hopeless: tail_note += f'{plist(hopeless)} could have set their best possible lineups and still lost both games. '
if closest['gain'] < 1: tail_note += f'{closest["owner"]} went with {lastname(closest["started"])} over {lastname(closest["benched"])} and was wrong by {closest["gain"]:.2f}.'
body += '<!--S:lineup-->' + RULE + eb('The Lineup Card') + \
    f'<div class="diff three"><div class="dcol cool"><div class="eyebrow" style="color:#5FC6DB;margin-bottom:3px">Called It</div>{drows(called, called_tail)}</div>' + \
    f'<div class="dcol"><div class="eyebrow" style="color:#F2C94C;margin-bottom:3px">Got Away With It</div>{drows(away, why)}</div>' + \
    f'<div class="dcol hot"><div class="eyebrow" style="color:#C8102E;margin-bottom:3px">Left On The Bench</div>{drows(blunders, what)}</div></div>' + \
    ''
fresh = []
if R['closest']['season'] == CUR: fresh.append(f"{R['closest']['owner']}'s Week {R['closest']['week']} win over {R['closest']['opp']} is the closest game in {words(len(AT['seasons']))} seasons of records.")
if R['high']['season'] == CUR: fresh.append(f"{R['high']['owner']}'s Week {R['high']['week']} is the highest score in league history.")
if R['low']['season'] == CUR: fresh.append(f"{R['low']['owner']}'s Week {R['low']['week']} is the lowest score in league history.")
if R['blowout']['season'] == CUR: fresh.append(f"{R['blowout']['owner']} over {R['blowout']['opp']} in Week {R['blowout']['week']} is the biggest win in league history.")

# ---------------- PART IV: THE WIRE ----------------
body += '<!--S:mid-->' + RULE + '<div id="s-mid">' + story(EDITORIAL['mid']) + '</div>'
AU = S['auction']
SKILL = ['RB', 'WR', 'TE']   # the auction grade is skill positions only; quarterbacks, kickers and defenses are not where the money goes
rows_a = list(AU['rows'])
all_rate = sum(r['pts'] for r in rows_a) / max(sum(r['price'] for r in rows_a), 1)
PC = {'QB': '#F2C94C', 'RB': '#5FC6DB', 'WR': '#8FD694', 'TE': '#E7A0F0', 'K': '#BFD9E5', 'DEF': '#F08A7A'}
maxp = max(r['price'] for r in rows_a); maxy = max(r['pts'] for r in rows_a) * 1.08
VW, VH, L, B, TOP, RT = 600, 330, 34, 26, 12, 12
def X(p): return L + (VW - L - RT) * p / maxp
def Y(v): return VH - B - (VH - B - TOP) * v / maxy
by_sur = sorted(rows_a, key=lambda r: r['surplus']); outl = by_sur[:3] + by_sur[-3:]
svg = f'<svg viewBox="0 0 {VW} {VH}" xmlns="http://www.w3.org/2000/svg" font-family="Georgia,serif">'
for tick in range(0, int(maxp) + 1, 10):
    svg += f'<line x1="{X(tick):.1f}" y1="{TOP}" x2="{X(tick):.1f}" y2="{VH - B}" stroke="#16394A"/><text x="{X(tick):.1f}" y="{VH - 8}" fill="#8FB0BD" font-size="9" text-anchor="middle">${tick}</text>'
for tick in range(0, int(maxy) + 1, 10):
    svg += f'<line x1="{L}" y1="{Y(tick):.1f}" x2="{VW - RT}" y2="{Y(tick):.1f}" stroke="#16394A"/><text x="{L - 6}" y="{Y(tick) + 3:.1f}" fill="#8FB0BD" font-size="9" text-anchor="end">{tick}</text>'
svg += f'<line x1="{X(0):.1f}" y1="{Y(0):.1f}" x2="{X(maxp):.1f}" y2="{Y(min(maxy, maxp * all_rate)):.1f}" stroke="#BFD9E5" stroke-width="1.2" stroke-dasharray="4 3"/>'
for r in rows_a:
    if r not in outl: svg += f'<circle cx="{X(r["price"]):.1f}" cy="{Y(r["pts"]):.1f}" r="3.2" fill="{PC.get(r["pos"], "#fff")}" fill-opacity=".8"/>'
placed = []
for r in sorted(outl, key=lambda r: -r['pts']):
    src_ = headshot(r['id'], r['pos']); x, y = X(r['price']), Y(r['pts'])
    if src_: svg += f'<clipPath id="c{r["id"]}"><circle cx="{x:.1f}" cy="{y:.1f}" r="13"/></clipPath><image href="{src_}" x="{x - 13:.1f}" y="{y - 13:.1f}" width="26" height="26" preserveAspectRatio="xMidYMin slice" clip-path="url(#c{r["id"]})"/>'
    svg += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="13" fill="none" stroke="{PC.get(r["pos"], "#fff")}" stroke-width="1.5"/>'
    anchor = 'end' if x > VW * .75 else 'start'; dx = -16 if anchor == 'end' else 16; ly = y + 3
    while any(abs(ly - py) < 12 and abs(x - px) < 60 for px, py in placed): ly += 12
    placed.append((x, ly))
    if abs(ly - (y + 3)) > 1: svg += f'<line x1="{x + dx * .8:.1f}" y1="{y:.1f}" x2="{x + dx:.1f}" y2="{ly - 3:.1f}" stroke="#8FB0BD" stroke-width=".8"/>'
    svg += f'<text x="{x + dx:.1f}" y="{ly:.1f}" fill="#F2F9FC" font-size="10" text-anchor="{anchor}">{lastname(r["player"])} <tspan fill="#8FB0BD" font-family="monospace">{r["pts"]:.1f}</tspan></text>'
svg += '</svg>'
legend = ' '.join(f'<span class="pill {p}">{p}</span>' for p in SKILL)
# best and worst value picks on one diverging chart: points above or below what the price should have bought
vals = sorted(rows_a, key=lambda r: -r['surplus']); picks = vals[:5] + vals[-5:]
smax = max(abs(r['surplus']) for r in picks) or 1
srows = ''.join(f'<div class="srow"><span class="nm">{hs(r["id"], r["pos"], 28)}<span><b>{lastname(r["player"])}</b><span class="sm">{r["owner"]}, ${r["price"]}</span></span></span>'
                f'<div class="trk"><i style="{"left:50%" if r["surplus"] >= 0 else "right:50%"};width:{50 * abs(r["surplus"]) / smax:.1f}%;background:{"#5FC6DB" if r["surplus"] >= 0 else "#C8102E"}"></i></div>'
                f'<span class="v" style="color:{"#5FC6DB" if r["surplus"] >= 0 else "#C8102E"}">{r["surplus"]:+.1f}</span></div>' for r in picks)
if EDITORIAL.get('mid2'): body += '<!--S:mid2-->' + RULE + '<div id="s-mid2">' + story(EDITORIAL['mid2']) + '</div>'
body += '<!--S:markets--><span id="p-markets" class="anc"></span>' + cap('PART III &middot; MARKETS') + \
    f'<div class="xlink"><span>The auction and every waiver claim, graded through Week {W}, live in the Front Office.</span><a href="../frontoffice.html">The Front Office &rarr;</a></div>'

def claim_card(c, graded):
    top = f'<b>{c["player"]}</b> {pill(c["pos"])} <span class="nm">{av(c["owner"], 20)}{c["owner"]}</span>' + ('' if graded and c.get('grade') else f' {usd(c["bid"])}')
    cut = (c.get('cut') or [None])[0]; rp = c.get('repl'); g = c.get('grade')
    if graded and g:
        pts = f'{c["pts"]:.1f}'
        if g == 'A': why = f'Scored {pts} in the lineup, more than {rp["player"]}, the best free {c["pos"]}.'
        elif g == 'B': why = (f'Scored {pts} in the lineup and beat {cut["player"]}, the guy he cut.' if cut else f'Scored {pts} in the lineup from an open roster spot.') + (f' {rp["player"]} was free and scored {rp["pts"]:.1f}.' if rp else '')
        elif g == 'C':
            ls = c.get('low_starter')
            why = f'Scored {pts} on the bench. His {ls["pos"]} {ls["player"]} started and scored {ls["pts"]:.1f}.' if ls else f'Scored {pts} on the bench, more than one of his starters.'
        elif g == 'D': why = (f'Scored {pts} in the lineup. {cut["player"]}, cut to make room, scored {cut["pts"]:.1f}.' if c['started'] and cut and 'pts' in cut
                              else f'Scored {pts} on the bench and beat none of his starters.')
        elif g == 'F': why = 'Scored nothing from the bench.'
        else: why = f'Scored {pts} in the lineup. An Ice.'
        if c.get('losers'):
            why += f'<span class="bid">Outbid {plist(l["owner"] + " ($" + str(l["bid"]) + ")" for l in c["losers"])}.' + (f' Left ${c["over"]} on the table.' if c.get('over') and c.get('next_bid') is not None else '') + '</span>'
    else:
        why = (f'Cut {plist(x["player"] for x in c["cut"])}.' if c.get('cut') else '') + (f'<span class="bid">Outbid {plist(l["owner"] + " ($" + str(l["bid"]) + ")" for l in c["losers"])}.</span>' if c.get('losers') else '')
    big = (f'<div class="biggrade g{g}">{"<i class=ib></i>" if g == "I" else g}</div><div class="bigusd">${c["bid"]}</div>') if graded and g else ''
    return f'<div class="claim{" graded" if big else ""}">{big}{hs(c["id"], c["pos"], 44)}<div><div class="top">{top}</div></div><div class="why">{why}</div></div>'
def board(claims, graded):
    by = defaultdict(lambda: {'won': None, 'lost': []})
    for c in claims: (by[c['player']].__setitem__('won', c) if c['status'] == 'complete' else by[c['player']]['lost'].append(c))
    out = ''; nowin = []
    for p, d in sorted(by.items(), key=lambda x: -(x[1]['won']['bid'] if x[1]['won'] else max(l['bid'] for l in x[1]['lost']))):
        w_ = d['won']; lost = sorted(d['lost'], key=lambda l: -l['bid'])
        if not w_:
            nowin.append(f'{p} ({", ".join(l["owner"] + " $" + str(l["bid"]) for l in lost)}' + (f', scored {lost[0]["pts"]:.1f})' if graded else ')')); continue
        w_ = dict(w_); w_['losers'] = lost; out += claim_card(w_, graded)
    return out + (note(f'No winner: {"; ".join(nowin)}.', 'margin-top:5px') if nowin else '')
repl = wk.get('replacement', {})
bar_txt = plist(f'{p} {repl[p]["player"]} at {repl[p]["pts"]:.1f}' for p in POS if p in repl and any(c['pos'] == p for c in wk['waivers']))
if wk['waivers']:
    body += RULE + eb(f'Week {W} Claims, Graded') + \
        note(f'Every claim is measured against the best player at his position that anyone could have had for $0 this week: {bar_txt}.', 'margin:2px 0 0') + \
        '<div class="glegend">' + ''.join(f'<span><i class="biggrade g{g}">{"<b class=ib></b>" if g == "I" else g}</i>{t}</span>' for g, t in
            [('A', 'Started, outscored the best free option'), ('B', 'Started, beat the guy you cut'), ('C', 'Benched, would have beaten a starter'),
             ('D', 'Scored, but not enough'), ('F', 'Benched, scored nothing'), ('I', 'Started, scored nothing. An Ice')]) + '</div>' + board(wk['waivers'], True)
else:
    body += RULE + eb(f'Week {W} Claims, Graded') + note('No waiver claims settled this week.', 'margin:2px 0 0')
body += '<!--S:cleared-->' + RULE + eb(f'Cleared For Week {NXT}') + note('Grades next week.', 'margin:2px 0 0') + board(S.get('next_waivers', []), False)

best_free = max(wk['free_pickups'], key=lambda c: c['pts']) if wk['free_pickups'] else None
second_free = sorted((c['pts'] for c in wk['free_pickups']), reverse=True)[1:2]
worst_drop = max(wk['drops'], key=lambda c: c['pts']) if wk['drops'] else None
def feature(label, c, line, good):
    bord = '#5FC6DB66' if good else '#C8102E66'; col = '#5FC6DB' if good else '#C8102E'
    return (f'<div style="border:1px solid {bord};border-radius:12px;padding:13px;background:linear-gradient(160deg,#0C2836,#08202c)"><div class="eyebrow" style="color:{col};margin-bottom:6px">{label}</div>'
            f'<div style="display:flex;align-items:center;gap:10px">{hs(c["id"], c["pos"], 44)}<div><div style="font-size:19px;font-weight:bold;line-height:1.1"><span class="nm">{av(c["owner"], 22)}{c["owner"]}</span></div>'
            f'<div class="mono" style="font-size:13px;color:#CDEFFA;margin-top:3px">{c["player"]} {pill(c["pos"])} &middot; {c["pts"]:.1f}</div></div></div><div class="tiny dim" style="margin-top:8px">{line}</div></div>')
features = ''
if best_free:
    features += feature('Best Free Pickup', best_free, f'Picked him up {when(best_free["created"])} and {"started him" if best_free["started"] else "left him on the bench"}.' + (f' Nobody else found more than {second_free[0]:.1f} for free.' if second_free else ''), True)
if worst_drop:
    adder = next((c for c in wk['free_pickups'] + wk['waivers'] if any(x['player'] == worst_drop['player'] for x in c['cut']) and c['owner'] == worst_drop['owner']), None)
    features += feature('Worst Drop', worst_drop, f'Cut him {when(worst_drop["created"])}' + (f' to pick up {adder["player"]}. {lastname(adder["player"])} scored {adder["pts"]:.1f}{"" if adder["started"] else " on the bench"}.' if adder else '.'), False)
same = best_free and worst_drop and best_free['owner'] == worst_drop['owner']
body += '<!--S:features-->' + RULE + f'<div class="diff">{features}</div>'

# ---------------- PART V: THE RACES ----------------
odds = S['sim']['odds']
if not RB_ONLY: json.dump(odds, open(os.path.join(ROOT, 'data', 'odds', f'odds_wk{W}.json'), 'w'))
last = {}
lp = os.path.join(ROOT, 'data', 'odds', f'odds_wk{W - 1}.json')
if os.path.exists(lp): last = {n: v['title'] for n, v in json.load(open(lp)).items()}
def arrow(n):
    if n not in last: return ''
    now, old = odds[n]['title'], last[n]
    return '<span class="ok">&#9650;</span>' if now > old * 1.15 else '<span class="miss">&#9660;</span>' if now < old * 0.85 else '<span class="dim">&#9644;</span>'
jorder = sorted(odds, key=lambda n: -odds[n]['title'])
rr = ''
for n in jorder:
    v = odds[n]; t_, p_, b_ = v['title'], max(v['playoff'] - v['title'], 0), v['bib']; m_ = max(100 - t_ - p_ - b_, 0)
    short = lambda s: 'off' if s == 'off the board' else s
    rr += (f'<div class="rr"><span class="nm">{av(n, 22)}<b>{n}</b> {arrow(n)}</span><span class="ln">{ico("jacket")} {short(american(v["title"]))}<span class="sub">playoffs {short(american(v["playoff"]))}</span></span>'
           f'<div class="stk"><i class="t" style="width:{t_:.1f}%"></i><i class="p" style="width:{p_:.1f}%"></i><i class="m" style="width:{m_:.1f}%"></i><i class="b" style="width:{b_:.1f}%"></i></div>'
           f'<span class="ln r">{short(american(v["bib"]))} {ico("suit")}</span></div>')
fav = jorder[0]; fav_in = round(100 / odds[fav]['title'])
body += '<!--S:races-->' + RULE + eb('The Races') + \
    rr

# ---------------- WEEK N+1 ----------------
pv = S['preview']
if pv:
    in_book = {frozenset((o['a'], o['b'])) for o in AT['owned']}
    def h2h_line(g):
        w_, l_ = g.get('h2h', [0, 0]); a, b = g['a'], g['b']
        if w_ + l_ == 0: return 'First meeting.'
        if frozenset((a, b)) in in_book:
            if l_ == 0: return f'{a} has never lost to {b}.'
            if w_ == 0: return f'{a} has never beaten {b}.'
            return f'{a if w_ > l_ else b} owns this one.'
        if l_ == 0: return f'{a} has never lost to {b}, {w_}-0.'
        if w_ == 0: return f'{a} has never beaten {b}, 0-{l_}.'
        if w_ == l_: return f'Even at {w_}-{l_} all time.'
        return f'{a} leads {w_}-{l_} all time.' if w_ > l_ else f'{b} leads {l_}-{w_} all time.'
    games = ''
    for g in pv['games']:
        pick = abs(g['a_win'] - 50) < 1
        la = 'pick' if pick else (american(g['a_win']) if g['a_win'] >= g['b_win'] else '')
        lb = 'pick' if pick else (american(g['b_win']) if g['b_win'] > g['a_win'] else '')
        series = '<span class="series">' + ''.join(f'<i class="{"w" if m["won"] else "l"}" title="{m["season"]} wk {m["week"]}"></i>' for m in g.get('series', [])) + '</span>' if g.get('series') else ''
        games += mcard(g['a'], g['b'], g['a_proj'], g['b_proj'], f'{h2h_line(g)} {series}', la, lb, share=g['a_win'] / 100, dec=1)
    body += '<!--S:preview--><span id="p-forecast" class="anc"></span>' + cap('PART IV &middot; FORECAST') + eb(f'Week {NXT}') + f'<div class="mcard">{games}</div>'

# ---------------- CLOSER ----------------
if EDITORIAL.get('special'):
    body += ('<!--S:special-->' + RULE + '<div id="s-special"><div class="spx"><span>' + EDITORIAL['special'].get('label', 'Special Edition') + '</span></div>'
             + story(EDITORIAL['special']) + '</div>')
body += '<!--S:closer-->' + RULE + '<div id="s-closer">' + story(EDITORIAL['closer']) + '</div>'

# ---------------- PART VI: THE BOOK ----------------
srows_b = ''.join(f'<tr><td class="mono dim">{i + 1}</td><td><span class="nm">{av(r["owner"], 20)}<b>{r["owner"]}</b></span></td><td class="mono">{r["w"]}-{r["l"]}</td><td class="mono dim">{r["avg"]:.1f}</td></tr>' for i, r in enumerate(AT['standings']))
top_avg = max(AT['standings'], key=lambda r: r['avg']); top_rank = AT['standings'].index(top_avg) + 1
book_note = f'{top_avg["owner"]} averages more points than anyone here and is {ordinal(top_rank)} in wins.' if top_rank > 1 else f'{top_avg["owner"]} scores the most and wins the most.'
hist = [h for h in sorted(S['history'], key=lambda h: -int(h['season'])) if h.get('champ')]
good = '<div class="cab good"><div class="plate">The Jacket</div>' + ''.join(
    f'<div class="shelf"><span class="yr">{h["season"]}</span><span class="win">{ico("jacket")}{av(h["champ"], 44)}<span><b>{h["champ"]}</b><span class="sub">Champion</span></span></span></div>' for h in hist) + '</div>'
bad = '<div class="cab bad"><div class="plate">The Jumpsuit</div>' + ''.join(
    f'<div class="shelf"><span class="yr">{h["season"]}</span><span class="win">{ico("suit")}{av(h["last"], 44)}<span><b>{h["last"]}</b><span class="sub">{h["last_record"]}, caddied</span></span></span></div>' for h in hist) + '</div>'
troph = good + bad
H = AT['h2h']; horder = [r['owner'] for r in AT['standings']]
def cell(a, b):
    if a == b: return '<td class="c" style="background:#16394A55"></td>'
    w_, l_ = H.get(a, {}).get(b, [0, 0])
    if w_ + l_ == 0: return '<td class="c" style="background:#0C283655;color:#33586b">&middot;</td>'
    share = w_ / (w_ + l_); alpha = 0.25 + 0.65 * abs(share - 0.5) * 2
    col = f'rgba(95,198,219,{alpha:.2f})' if share > 0.5 else f'rgba(200,16,46,{alpha:.2f})' if share < 0.5 else '#16394A'
    return f'<td class="c" style="background:{col}">{w_}-{l_}</td>'
heat = '<div class="gwrap"><table class="heat"><tr><th></th>' + ''.join(f'<th>{av(b, 20)}</th>' for b in horder) + '</tr>' + \
    ''.join(f'<tr><td class="lbl"><span class="nm">{av(a, 18)}<span style="font-size:11px">{a}</span></span></td>' + ''.join(cell(a, b) for b in horder) + '</tr>' for a in horder) + '</table></div>'
def recrow(label, r, val, who=None):
    holders = [r] + r.get('also', []); fresh_ = any(h['season'] == CUR for h in holders)
    def when_(h): return f'{h["season"]}, wk {h["week"]}' if h.get('week') else h['season']
    who = who or plist(h['owner'] for h in holders)
    return f'<tr><td class="dim">{label}</td><td class="b">{who}</td><td class="mono dim">{"; ".join(when_(h) for h in holders)}</td><td class="mono" style="text-align:right;color:{"#C8102E" if fresh_ else "#F2F9FC"}">{val}</td></tr>'
def vs(r, word): return f'{r["owner"]} {word} {r["opp"]}'
recs = recrow('Highest score', R['high'], f'{R["high"]["pts"]:.2f}') + recrow('Lowest score', R['low'], f'{R["low"]["pts"]:.2f}') + \
       recrow('Biggest win', R['blowout'], f'by {R["blowout"]["margin"]:.2f}', vs(R['blowout'], 'over')) + recrow('Closest game', R['closest'], f'by {R["closest"]["margin"]:.2f}', vs(R['closest'], 'over')) + \
       recrow('Most points in a loss', R['loss_high'], f'{R["loss_high"]["pts"]:.2f}', vs(R['loss_high'], 'lost to')) + recrow('Fewest points in a win', R['win_low'], f'{R["win_low"]["pts"]:.2f}', vs(R['win_low'], 'beat')) + \
       recrow('Longest win streak', R['win_streak'], f'{R["win_streak"]["n"]} games') + recrow('Longest losing streak', R['lose_streak'], f'{R["lose_streak"]["n"]} games') + recrow('Most points on the bench', R['bench'], f'{R["bench"]["bench"]:.2f}')
if 'season_pts' in R:
    recs += recrow('Most points in a season', R['season_pts'], f'{R["season_pts"]["pts"]:.2f}') + recrow('Best regular season', R['season_best'], f'{R["season_best"]["w"]}-{R["season_best"]["l"]}') + \
            recrow('Worst regular season', R['season_worst'], f'{R["season_worst"]["w"]}-{R["season_worst"]["l"]}')
recs_ice = (recrow('Most Ices in a season', R['ices_season'], f'{R["ices_season"]["ices"]}') if 'ices_season' in R else '') + \
        recrow('Most Ices in one week', R['ices_week'], f'{R["ices_week"]["ices"]}') + \
        recrow('Longest Ice streak', R['ice_streak'], f'{R["ice_streak"]["n"]} weeks') + \
        recrow('Longest Ice drought', R['ice_drought'], f'{R["ice_drought"]["n"]} weeks')
recs_all = recs + recs_ice
lo = sorted(OWNERS, key=lambda n: (-AT['ices'].get(n, 0), n))
ledger = ''.join(f'<div class="ledg"><span class="nm">{av(n, 20)}<b>{n}</b></span>{bottles(AT["ices"].get(n, 0))}<span class="mono">{AT["ices"].get(n, 0)}</span></div>' for n in lo) + \
    f'<div class="ledg" style="border-top:1px solid #BFD9E555;margin-top:4px;padding-top:8px"><span class="dim tiny">League</span><span></span><span class="mono" style="color:#BFD9E5">{sum(AT["ices"].values())}</span></div>'
REC_LABEL = {'high': 'Highest score ever', 'low': 'Lowest score ever', 'blowout': 'Biggest win ever', 'closest': 'Closest game ever', 'loss_high': 'Most points in a loss, ever', 'win_low': 'Fewest points in a win, ever',
             'bench': 'Most points on a bench, ever', 'win_streak': 'Longest win streak ever', 'lose_streak': 'Longest losing streak ever', 'ices_week': 'Most Ices in one week, ever', 'ice_streak': 'Longest Ice streak ever', 'ice_drought': 'Longest Ice drought ever', 'ices_season': 'Most Ices in a season, ever'}
def rec_mark(key, r):
    if key in ('high', 'low', 'loss_high', 'win_low'): return f'{r["pts"]:.2f}'
    if key in ('blowout', 'closest'): return f'by {r["margin"]:.2f}'
    if key == 'bench': return f'{r["bench"]:.2f}'
    if key in ('win_streak', 'lose_streak'): return f'{r["n"]} games'
    if key in ('ice_streak', 'ice_drought'): return f'{r["n"]} weeks'
    if key == 'ices_week': return str(r['ices'])
    if key == 'ices_season': return str(r['ices'])
    return ''
watch = ''
for key, label in REC_LABEL.items():
    r = R.get(key)
    if not r: continue
    for h in [r] + r.get('also', []):
        if h.get('season') == CUR and h.get('week') == W:
            watch += f'<div class="rw"><span class="nm">{av(h["owner"], 22)}<b>{h["owner"]}</b></span><span class="rl">{label}{" (tied)" if h is not r else ""}</span><span class="mono">{rec_mark(key, h)}</span></div>'
# the combined-score marks live in the Record Book's own cards, not the season file; check them here too
def _combo_watch():
    out = ''; games = {}
    for g in json.load(open(os.path.join(ROOT, 'data', 'raw', 'history', 'allgames.json'))):
        if not g.get('playoff'): games[(str(g['season']), g['week'], tuple(sorted((g['owner'], g['opp']))))] = (g['pts'] + g['opp_pts'], g['owner'], g['opp'])
    for wk_ in S['weeks']:
        for o, t in wk_['teams'].items(): games[(str(CUR), wk_['week'], tuple(sorted((o, t['opp']))))] = (t['pts'] + t['opp_pts'], o, t['opp'])
    for label, pick in (('Highest combined score, ever', max), ('Lowest combined score, ever', min)):
        k, v = pick(games.items(), key=lambda kv: kv[1][0])
        if k[0] == str(CUR) and k[1] == W:
            out += f'<div class="rw" style="grid-template-columns:auto 1fr auto"><span class="nm" style="white-space:nowrap">{av(v[1], 22)}{av(v[2], 22)}<b>{v[1]} &amp; {v[2]}</b></span><span class="rl">{label}</span><span class="mono">{v[0]:.2f}</span></div>'
    return out
watch += _combo_watch()
body += '<!--S:archives-->' + (('<span id="p-records" class="anc"></span>' + RULE + eb('Record Watch') + note('Set or tied this week. The whole book is on the site.', 'margin:2px 0 6px') + f'<div>{watch}</div>' + '<div class="xlink"><span></span><a href="../office.html#records">The Record Book &rarr;</a></div>') if watch else '')
_unused_archives = cap('PART V &middot; ARCHIVES') + note(f'Regular season only, {AT["seasons"][0]} to now.', 'margin:0 0 4px') + \
    eb('Trophy Case') + f'<div class="trophies">{troph}</div>' + \
    RULE + eb('All Time') + f'<table><tr><th>#</th><th>Owner</th><th>Rec</th><th>Avg</th></tr>{srows_b}</table>' + \
    RULE + eb('Who Owns Whom') + note('All time, row against column. Teal means the row owner leads the series, red means the column owner does, and hatched is dead even.', 'margin:2px 0 0') + heat + \
    RULE + eb('The Record Book') + f'<table><tr><th>Record</th><th>Who</th><th>When</th><th style="text-align:right">Mark</th></tr>{recs_all}</table>' + note('Red is this season.', 'margin-top:6px') + \
    RULE + eb('The All-Time Ice Ledger') + ledger + \
    RULE + eb('By Position') + ''.join(f'<div class="ledg"><span class="nm">{pill(p)}</span>{bottles(AT["ices_by_pos"].get(p, 0))}<span class="mono">{AT["ices_by_pos"].get(p, 0)}</span></div>'
                                       for p in sorted(POS, key=lambda p: -AT['ices_by_pos'].get(p, 0)) if AT['ices_by_pos'].get(p)) + \
    RULE + eb('By NFL Team') + ''.join(f'<div class="ledg"><span class="nm">{hs(t, "DEF", 24)}<b>{t}</b></span>{bottles(n)}<span class="mono">{n}</span></div>'
                                       for t, n in sorted(AT['ices_by_team'].items(), key=lambda kv: (-kv[1], kv[0])) if t not in ('FA', 'None'))

body += '<!--S:notes-->' + RULE + (_ed.get('CORRECTIONS') or '') + note("<b>Notes.</b> League numbers are from Sleeper, and the odds are the Minute's own simulation. The cut is the average of the sixth and seventh highest scores. The Ice rule is applied as written: zero or below, kickers and defenses included.")

# ---------------- assembly ----------------
# Sections are built above in whatever order is convenient and tagged with <!--S:name-->.
# The page order is this list. Change the issue's structure here, not up there.
ORDER = ['ices', 'scores', 'standings', 'lineup', 'mid', 'markets', 'features', 'preview', 'cleared', 'races', 'closer', 'archives', 'notes']
if EDITORIAL.get('mid2'): ORDER.insert(ORDER.index('preview'), 'mid2')
if EDITORIAL.get('special'): ORDER.insert(0, 'special')   # the special edition runs right after the headline
import re as _re
if _ed.get('BACK_PAGES'):
    # stories first, then every stat sheet together under one heading
    ORDER = [k for k in ('special', 'mid', 'mid2', 'closer') if EDITORIAL.get(k)] + ['backhead', 'ices', 'scores', 'standings', 'lineup', 'markets', 'features', 'preview', 'cleared', 'races', 'archives', 'notes']
    _tiles = [('p-blotter', 'Blotter', 'The week&rsquo;s Ices'), ('p-scores', 'Box Scores', 'Scores, standings, lineups'), ('p-markets', 'Markets', 'The wire and the odds'), ('p-forecast', 'Forecast', f'Week {NXT}'), ('p-records', 'Record Watch', 'Set or tied this week')]
    _tiles = [x for x in _tiles if f'id="{x[0]}"' in body]
    body += ('<!--S:backhead--><span id="p-back" class="anc"></span><style>.bp{margin:6px 0 6px;border-top:4px double #111;padding-top:14px;text-align:center}.bp-np{font-family:"UnifrakturCook",Georgia,serif;font-size:26px;line-height:1;margin-bottom:8px}.flipbtn{display:flex;align-items:center;justify-content:center;gap:10px;width:100%;margin:26px 0 4px;padding:14px 12px;border:2px solid #111;background:#111;color:#f2efe6;font-family:"Archivo Narrow",Verdana,sans-serif;font-size:13px;font-weight:bold;letter-spacing:.22em;text-transform:uppercase;cursor:pointer;border-radius:2px}.flipbtn:hover{background:#b3121b;border-color:#b3121b}.flipbtn svg{width:18px;height:18px;flex:none}.flipbtn.lite{background:transparent;color:#111;margin:14px 0 8px;padding:9px 12px;border-width:1px;font-size:11px}.flipbtn.lite:hover{background:#111;color:#f2efe6}.flipbtn.top{margin:10px 0 0;flex-wrap:wrap;row-gap:3px}.flipbtn .fb-s{flex-basis:100%;font-weight:500;font-size:9.5px;letter-spacing:.16em;opacity:.65}#doc .shl{font-family:"Old Standard TT",Georgia,serif;font-weight:bold;font-size:27px;line-height:1.12;letter-spacing:-.005em;color:#111;margin:4px 0 6px;padding-top:10px;border-top:3px solid #b3121b;text-wrap:balance}#doc h2.lhl{font-size:34px!important;line-height:1.08;margin:4px 0 8px!important;text-wrap:balance}#doc .deck{font-size:16.5px}@media(max-width:560px){#doc .shl{font-size:24px}#doc h2.lhl{font-size:29px!important}}#doc .story>div>img[style*="max-width:340px"]{max-width:600px!important;border-radius:4px!important}#doc .ednote>img{width:170px!important;height:170px!important;border-radius:10px!important;box-shadow:0 1px 6px #0003}@media(max-width:480px){#doc .ednote{flex-wrap:wrap}#doc .ednote>img{width:150px!important;height:150px!important;margin:0 auto}}#doc .deck{text-align:left!important;max-width:none!important;margin-left:0!important}#doc:not(.is-back) .pg-back{display:none}#doc.is-back .pg-front{display:none}#doc.flipping{transition:transform .34s cubic-bezier(.5,0,.9,.6),box-shadow .34s;will-change:transform}#doc.flipping.in{transition-timing-function:cubic-bezier(.1,.4,.5,1)}@media print{#doc .pg-back,#doc .pg-front{display:block!important}.flipbtn{display:none}}.bp-k{font-family:"Archivo Narrow",Verdana,sans-serif;font-size:10px;letter-spacing:.3em;text-transform:uppercase;color:#b3121b;font-weight:bold}'
             '.bp-t{font-family:"Old Standard TT",Georgia,serif;font-weight:bold;font-size:34px;line-height:1.05;margin:4px 0 4px}.bp-s{font-style:italic;font-size:14px;color:#5c5a54}'
             '.bp-g{display:grid;grid-template-columns:repeat(' + str(len(_tiles)) + ',minmax(0,1fr));gap:8px;margin:14px 0 4px}.bp-g a{display:block;border:1px solid #111;background:#fffdf7;padding:9px 6px 8px;text-decoration:none;color:#111;border-radius:2px}'
             '.bp-g a b{display:block;font-family:"Archivo Narrow",Verdana,sans-serif;font-size:12px;letter-spacing:.14em;text-transform:uppercase}.bp-g a i{display:block;font-size:10.5px;color:#5c5a54;margin-top:3px;line-height:1.25}'
             '.bp-g a:hover{background:#111;color:#fffdf7}.bp-g a:hover i{color:#fffdf7cc}@media(max-width:560px){.bp-g{grid-template-columns:repeat(2,minmax(0,1fr))}' + ('.bp-g a:last-child{grid-column:1/-1}' if len(_tiles) % 2 else '') + '.bp-t{font-size:28px}}</style>'
             '<div class="bp"><div class="bp-np">The Mini Beer Minute</div><div class="bp-k">The flip side &middot; Week ' + str(W) + '</div><div class="bp-t">The Back Pages</div><div class="bp-s">The week&rsquo;s stat sheets, all of them open.</div>'
             '<div class="bp-g">' + ''.join(f'<a href="#{a}" data-open="{a}"><b>{n}</b><i>{s}</i></a>' for a, n, s in _tiles) + '</div></div>'
             '<script>document.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest("a[data-open]");if(!a)return;var el=document.getElementById(a.dataset.open);if(!el)return;var d=el.closest("details")||(el.nextElementSibling&&el.nextElementSibling.matches&&el.nextElementSibling.matches("details")?el.nextElementSibling:null);'
             'if(!d){var n=el;while(n&&!(n.matches&&n.matches("details")))n=n.nextElementSibling;d=n}if(d)d.open=true;e.preventDefault();(d||el).scrollIntoView({behavior:"smooth",block:"start"})});</script>')
    body = body.replace('<!--S:archives--><span id="p-records" class="anc"></span>', '<!--S:archives--><span id="p-records" class="anc"></span>' + cap('PART V &middot; RECORD WATCH'), 1)
chunks = _re.split(r'<!--S:(\w+)-->', body)
front, sections = chunks[0], dict(zip(chunks[1::2], chunks[2::2]))
if not pv: sections.setdefault('preview', '')      # after Week 14 the regular season has no next week to preview
missing = [k for k in ORDER if k not in sections]
if missing: raise SystemExit(f'sections not built: {missing}')
# the parts fold at their caps so the issue reads short on a phone; the reader's choice is remembered (FOLD_JS)
FOLDS = [('ices', ['ices'], False), ('scores', ['scores', 'standings', 'lineup'], False), ('markets', ['markets', 'features'], False), ('preview', ['preview', 'cleared', 'races'], False)]
if _ed.get('BACK_PAGES'): FOLDS = []   # on the back side every sheet is open; the flip replaced the folds
def _fold(key, keys, open_):
    html = ''.join(sections[k] for k in keys)
    m_ = _re.search(r'<div class="cap-div"><span>(.*?)</span></div>', html)
    if not m_: return html
    head, rest = m_.group(1), html[:m_.start()] + html[m_.end():]
    return f'<details class="pfold" data-k="{key}"{" open" if open_ else ""}><summary><div class="cap-div"><span>{head}</span><i class="fb"></i></div></summary>{rest}</details>'
_done = set()
_out = front
_FLIP = bool(_ed.get('BACK_PAGES'))
if _FLIP: _out = '<div class="pg-front">' + front
for k in ORDER:
    if _FLIP and k == 'backhead':
        _out += f'<button type="button" class="flipbtn" data-flip="back">{_ARROW}Flip to The Back Pages</button></div><div class="pg-back">'
    if _FLIP and k == 'notes':
        _out += f'<button type="button" class="flipbtn" data-flip="front">{_ARROW}Flip back to the stories</button>'
    if k in _done: continue
    f_ = next((f for f in FOLDS if k in f[1]), None)
    if f_: _out += _fold(*f_); _done.update(f_[1])
    else: _out += sections[k]; _done.add(k)
if _FLIP:
    _out = _out.replace('<div class="bp-g">', f'<button type="button" class="flipbtn lite" data-flip="front">{_ARROW}Flip back to the stories</button><div class="bp-g">', 1) + '</div>'
    _out += """<script>(function(){var doc=document.getElementById('doc');if(!doc)return;var busy=false,rm=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
function top(){var y=doc.getBoundingClientRect().top+window.pageYOffset-8;window.scrollTo(0,Math.max(0,y))}
function set(side){doc.classList.toggle('is-back',side==='back');try{history.replaceState(null,'',side==='back'?'#back':location.pathname+location.search)}catch(e){}}
function flip(side,then){if(busy)return;if((side==='back')===doc.classList.contains('is-back')){then&&then();return}
 if(rm||!doc.animate&&!('ontransitionend' in doc)){set(side);top();then&&then();return}
 busy=true;var dir=side==='back'?-1:1;var cy=window.innerHeight/2-doc.getBoundingClientRect().top;
 doc.style.transformOrigin='50% '+cy+'px';doc.classList.add('flipping');doc.classList.remove('in');
 doc.style.transform='perspective(1600px) rotateY(0deg)';void doc.offsetWidth;(function(){doc.style.transform='perspective(1600px) rotateY('+(dir*90)+'deg)';
  setTimeout(function(){doc.classList.remove('flipping');set(side);top();
   doc.style.transformOrigin='50% '+(window.innerHeight/2-doc.getBoundingClientRect().top)+'px';doc.style.transform='perspective(1600px) rotateY('+(-dir*90)+'deg)';
   void doc.offsetWidth;doc.classList.add('flipping','in');doc.style.transform='perspective(1600px) rotateY(0deg)';
   setTimeout(function(){doc.classList.remove('flipping','in');doc.style.transform='';doc.style.transformOrigin='';busy=false;then&&then()},360)},350)})()}
window.mbmFlip=flip;
document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-flip]');if(b){e.preventDefault();flip(b.dataset.flip);return}
 var a=e.target.closest&&e.target.closest('a[href="#p-back"]');if(a){e.preventDefault();flip('back')}});
var h=location.hash;if(h==='#back'||/^#p-/.test(h)){doc.classList.add('is-back');if(h!=='#back'){var el=document.getElementById(h.slice(1));el&&el.scrollIntoView()}}
})();</script>"""
body = _out + '<script>(function(){function k(d){return "mbm:fold:"+d.dataset.k}document.querySelectorAll("details[data-k]").forEach(function(d){try{var v=localStorage.getItem(k(d));if(v!==null)d.open=v==="1"}catch(e){}});document.addEventListener("toggle",function(e){var d=e.target;if(d.dataset&&d.dataset.k){try{localStorage.setItem(k(d),d.open?"1":"0")}catch(e2){}}},true)})();</script>'

# ---------------- the broadsheet: the weekly issue's own skin ----------------
# the issue is dated the Wednesday after the week's last game
try:
    _last = max(g['start_time'] for g in json.load(open(os.path.join(ROOT, 'data', 'raw', f'scores_{W}.json'))) if g.get('start_time'))
    _dl = datetime.datetime.fromtimestamp(_last / 1000).date()
    _dl += datetime.timedelta(days=(2 - _dl.weekday()) % 7 or 7)
except Exception: _dl = datetime.date.today()
DATELINE = f'Vol. {len(AT["seasons"]) + (0 if str(CUR) in AT["seasons"] else 1)} · No. {int(ISSUE)} · {_dl.strftime("%A, %B %-d, %Y")}'
if _ed.get('BACK_PAGES'): DATELINE = _dl.strftime("%A, %B %-d, %Y")   # one line: issue number and date; the week is in the line above the nameplate
PROGRAM_CSS = """<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=UnifrakturCook:wght@700&family=Old+Standard+TT:ital,wght@0,400;0,700;1,400&family=Archivo+Narrow:wght@500;700&display=swap"><style>
:root{--deep:#f2efe6;--felt:#ebe7dc;--rail:#111;--chalk:#111;--dim:#5c5a54;--hot:#b3121b;--cool:#111;--edge:#b8b4a8;--ice:#111;--ink:#111;--red:#b3121b;--news:#f2efe6}
body{background:#d8d4c8;color:var(--ink);font-family:Georgia,"Times New Roman",serif}
.wrap{max-width:760px;padding:0 0 60px}
#doc{position:relative;background:var(--news);padding:18px 34px 44px;margin:22px auto;box-shadow:0 1px 0 #fff inset,0 20px 50px #0004;border-radius:2px}
#doc:before{content:"";position:absolute;inset:0;pointer-events:none;opacity:.28;filter:url(#grain);background:#8a8478;mix-blend-mode:multiply}
#doc>*{position:relative}
/* the nameplate */
.label{background:none;border:0;border-radius:0;box-shadow:none;color:var(--ink);padding:6px 0 10px;margin:0 0 6px;border-top:4px solid var(--ink);border-bottom:1px solid var(--ink);position:relative;overflow:visible}
.label:before{content:"";position:absolute;left:0;right:0;top:3px;height:1px;background:var(--ink)}
.label:after{content:"";position:absolute;left:0;right:0;bottom:-5px;height:3px;background:var(--ink)}
.label h1{font-family:"UnifrakturCook","Old English Text MT",serif;font-weight:700;font-size:58px;line-height:1;color:var(--ink);text-shadow:none;letter-spacing:0;margin:8px 0 2px}
.label .crest{font-family:"Archivo Narrow",sans-serif;font-size:11px;letter-spacing:.28em;color:var(--ink);font-weight:700;border-bottom:1px solid var(--ink);display:inline-block;padding-bottom:3px}
.label .sub{font-family:"Old Standard TT",Georgia,serif;font-style:italic;font-size:14px;color:var(--ink);letter-spacing:0;text-transform:none;margin-top:6px}
.badge{background:none;color:var(--ink);font-family:"Archivo Narrow",sans-serif;font-size:11px;letter-spacing:.2em;padding:6px 0 0;margin-top:8px;border-top:1px solid var(--ink);display:block;width:100%}
.badge:after{content:"   ·   """ + DATELINE + """"}
#bubs{display:none}
/* structure */
.cap-div{margin:36px 0 14px;gap:0}.cap-div span{background:var(--ink);color:var(--news);border:0;box-shadow:none;border-radius:0;font-family:"Archivo Narrow",sans-serif;font-size:12px;letter-spacing:.34em;padding:6px 16px}
.cap-div:before,.cap-div:after{background:var(--ink)!important;height:1px!important;opacity:1}
.pfold>summary{list-style:none;cursor:pointer}.pfold>summary::-webkit-details-marker{display:none}.pfold>summary .cap-div{margin-bottom:0}.pfold[open]>summary .cap-div{margin-bottom:14px}
.cap-div .fb{position:relative;flex:none;width:26px;height:26px;border-radius:50%;background:var(--red);margin-left:10px;box-shadow:0 0 0 2px var(--news),0 0 0 3.5px var(--ink)}
.cap-div .fb:before,.cap-div .fb:after{content:"";position:absolute;left:50%;top:50%;background:#fff;transform:translate(-50%,-50%)}.cap-div .fb:before{width:12px;height:2px}.cap-div .fb:after{width:2px;height:12px}.pfold[open] .cap-div .fb:after{display:none}
html{scroll-behavior:smooth}.anc{display:block;position:relative;top:-8px}#s-lead,#s-mid,#s-mid2,#s-closer{scroll-margin-top:10px}.under{margin-top:14px}.inside{display:flex;flex-wrap:wrap;justify-content:center;align-items:baseline;gap:2px 0;margin:6px auto 0;padding-top:6px;border-top:1px solid var(--ink);font-family:"Archivo Narrow",sans-serif;font-size:10.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--ink)}.inside .ins{font-weight:700;color:var(--hot);letter-spacing:.3em;margin-right:10px}.inside a{color:var(--ink);text-decoration:none;white-space:nowrap}.inside a+a:before{content:"\\00b7";margin:0 7px;color:var(--hot)}.inside .pg{font-weight:700;margin-left:5px;color:var(--hot)}@media(max-width:480px){.inside{font-size:9.5px;letter-spacing:.1em}.inside .ins{width:100%;text-align:center;margin:0 0 2px}}.eyebrow{font-family:"Archivo Narrow",sans-serif;color:var(--ink);font-size:12px;letter-spacing:.26em;font-weight:700;border-top:3px solid var(--ink);border-bottom:1px solid var(--ink);padding:4px 0 3px;margin:0 0 10px}
.eyebrow.hot{color:var(--red);border-color:var(--red)}
.rule{margin:26px 0}.rule span{color:var(--ink);font-size:0}.rule span:before{content:"\\2756";font-size:12px}.rule:before,.rule:after{background:var(--ink)!important;opacity:.35}
.tiny.dim,.dim{color:var(--dim)}.mono{font-family:"Archivo Narrow",sans-serif;font-weight:700;letter-spacing:.02em;font-size:12.5px}
.rail{color:var(--ink)}.hot{color:var(--red)}.ok{color:var(--ink)}.miss{color:var(--red)}.win{color:var(--ink)}
h2{font-family:"Old Standard TT",Georgia,serif!important;font-weight:700!important;color:var(--ink);line-height:1.08;letter-spacing:-.01em}
.lede{font-size:15.5px;line-height:1.6}.lede > p:first-of-type::first-letter{color:var(--ink);font-family:"Old Standard TT",serif;font-weight:700}
.hero{border:0;border-top:3px solid var(--ink);border-bottom:1px solid var(--ink);background:none;border-radius:0;padding:12px 8px}.hero .n{font-family:"Old Standard TT",serif;font-weight:700;color:var(--red);text-shadow:none}.hero .l{color:var(--dim);font-family:"Archivo Narrow",sans-serif;letter-spacing:.14em}
.story{background:none;border:0;border-top:3px solid var(--ink);border-bottom:1px solid var(--ink);border-radius:0;padding:14px 4px}
.cap{font-family:"Archivo Narrow",sans-serif;font-size:11.5px;letter-spacing:.04em;color:#5c5a54;margin:6px 0 0;line-height:1.4}
.deck{font-family:"Old Standard TT",serif;font-style:italic;font-size:15px;line-height:1.35;color:var(--ink);margin:0 0 10px;text-wrap:balance}.byline{font:10px Verdana,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:var(--dim);margin:4px 0 8px}.lede .deck,h2+.deck{text-align:center;font-size:16px;margin-bottom:4px}
.ednote{display:flex;gap:12px;align-items:center;border-top:1px dotted var(--ink);padding-top:10px;margin-top:10px}.ednote .nt{font-style:italic;font-size:13px;color:#3a3630;margin:0}
.phold{display:flex;align-items:center;justify-content:center;text-align:center;border:2px dashed var(--ink);background:repeating-linear-gradient(45deg,#0000 0 8px,#1e161111 8px 16px);font-family:"Archivo Narrow",sans-serif;font-size:10px;letter-spacing:.12em;text-transform:uppercase;color:#3a3630;padding:8px;border-radius:6px;margin:0 auto}
.facts{margin-top:14px;border:2px solid var(--ink);border-radius:0;font-size:13px}.facts .fh{display:grid;grid-template-columns:1fr 1.6fr;background:var(--ink);color:#f3ead6;font-family:"Archivo Narrow",sans-serif;font-size:10px;letter-spacing:.18em;text-transform:uppercase}.facts .fh span{padding:6px 10px}
.facts .fr{display:grid;grid-template-columns:1fr 1.6fr;border-top:1px solid var(--ink)}.facts .fr span{padding:8px 10px}.facts .say{font-family:"Old Standard TT",serif;font-style:italic;background:#1e16110a;border-right:1px solid var(--ink)}.facts .fact{line-height:1.4}
@media(max-width:520px){.facts .fh,.facts .fr{grid-template-columns:1fr 1.4fr}.facts .fr span{padding:7px 8px;font-size:12px}}
.bottomline{font-family:"Old Standard TT",serif;font-style:italic;font-weight:700;font-size:15px;text-align:center;border-top:1px solid var(--ink);margin-top:12px;padding-top:10px}.story .stat.pill{border:1.5px solid var(--ink);background:none;border-radius:999px}
.card{background:#fff;border:1px solid var(--ink);border-radius:0;box-shadow:3px 3px 0 var(--ink)}
.card .who{font-family:"Old Standard TT",serif;font-weight:700;color:var(--ink)}.card .sc{font-family:"Archivo Narrow",sans-serif;font-weight:700;color:var(--red)}
table{border-collapse:collapse}th{color:var(--ink);font-family:"Archivo Narrow",sans-serif;letter-spacing:.16em;border-bottom:2px solid var(--ink);font-size:10px}
td{border-bottom:1px solid #c9c4b6}
.pill{font-family:"Archivo Narrow",sans-serif;letter-spacing:.06em;color:#fff!important;background:var(--ink)!important;border-radius:0}
.usd{color:var(--ink)}
.mcard>div,.diff>div,.claim,.srow,.lrow{border-color:var(--edge)}
.biggrade{font-family:"Old Standard TT",serif;font-weight:700}
.xlink{border:1px solid var(--ink);border-radius:0;color:var(--dim)}.xlink a{color:var(--red)}
.rw .rl{color:var(--ink)}
a{color:var(--red)}
/* contrast on newsprint */
:root{--edge:#a8a295}
.dcol{border:1px solid #a8a295;background:#fff8;padding:10px 12px;border-radius:0}
.dcol .eyebrow{border-top:0;border-bottom:2px solid currentColor}
.dcol .eyebrow[style*="F2C94C"]{color:#8a5a00!important}.dcol .eyebrow[style*="111111"]{color:#111!important}.dcol .eyebrow[style*="b3121b"]{color:#b3121b!important}
.lrow .bar{background:#dedad0}.lrow .bar i:not([style*="#111111"]){background:#b3121b!important}.lrow .bar span{color:#fff;font-weight:700}
.mcard .tug{background:#b3121b!important}.mcard .tug i{background:#111!important}.mcard .foot{color:#4e4c46}
.claim .trk i,.srow .trk i{opacity:1}
.tiny.dim{color:#4e4c46}
td{border-bottom:1px solid #b9b4a6}
@media(max-width:600px){#doc{padding:12px 14px 36px;margin:8px auto}.label h1{font-size:40px}}
@media print{body{background:#fff!important}#doc{box-shadow:none}}
</style><svg width="0" height="0" style="position:absolute"><filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="3" stitchTiles="stitch"/><feColorMatrix values="0 0 0 0 .5 0 0 0 0 .48 0 0 0 0 .42 0 0 0 .5 0"/><feComposite in2="SourceGraphic" operator="in"/></filter></svg>"""
INK_MAP = (('#F2F9FC', '#111111'), ('#CDEFFA', '#111111'), ('#BFD9E5', '#111111'), ('#8FB0BD', '#5c5a54'), ('#33586b', '#c9c4b6'), ('#33586B', '#c9c4b6'), ('#16394A99', '#c9c4b6'), ('#16394A55', '#c9c4b6'),
           ('#16394A', '#e3dfd3'), ('#061520', '#f2efe6'), ('#0C2836', '#ebe7dc'), ('#08202c', '#ebe7dc'), ('#5FC6DB', '#111111'), ('#C8102E', '#b3121b'), ('#3d5f6e', '#5c5a54'), ('#dbe9ef', '#f2efe6'))
def program(h):
    for a, b in INK_MAP: h = h.replace(a, b)
    return h.replace('</head>', PROGRAM_CSS + '</head>', 1)
SPONSOR = _ed.get('SPONSOR')
if SPONSOR:
    body += (f'<div id="spon" role="dialog" aria-modal="true" aria-label="Sponsor message"><div class="spc"><button id="sponx" aria-label="Close">&#10005;</button>'
             f'<img src="{photo(SPONSOR["photo"])}" alt="">'
             f'<div class="spt"><div class="spk">{SPONSOR.get("kicker") or "This week&rsquo;s sponsor"}</div>'
             + (f'<div class="spn">{SPONSOR["name"]}</div>' if SPONSOR.get('name') else '') + (f'<div class="spl">{SPONSOR["line"]}</div>' if SPONSOR.get('line') else '') + '</div></div></div>'
             '<script>(function(){var s=document.getElementById("spon"),d=document.documentElement;d.classList.add("sponlock");'
             'function c(){s.remove();d.classList.remove("sponlock")}document.getElementById("sponx").addEventListener("click",c)})();</script>')
html = program(head + body + tail)
if SPONSOR or EDITORIAL.get('special'):
    html = html.replace('</head>', """<style>
.spx{text-align:center;margin:2px 0 10px}.spx span{display:inline-block;border:2px solid #b3121b;color:#b3121b;font:700 11px/1 Georgia,serif;letter-spacing:.22em;text-transform:uppercase;padding:6px 12px 5px;transform:rotate(-1.5deg)}
#s-special{scroll-margin-top:10px}
html.sponlock,html.sponlock body{overflow:hidden}
#spon{position:fixed;inset:0;z-index:9999;background:rgba(10,9,7,.93);display:flex;align-items:center;justify-content:center;padding:16px}
#spon .spc{position:relative;width:100%;max-width:400px;max-height:100%;overflow:auto;background:#f6f2e7;border:1px solid #111;box-shadow:0 12px 50px rgba(0,0,0,.6)}
#spon img{display:block;width:100%;height:auto}
#spon .spt{padding:12px 16px 14px;text-align:center;color:#111;font-family:Georgia,'Times New Roman',serif}
#spon .spk{font-size:11px;letter-spacing:.2em;text-transform:uppercase;color:#5a5750}
#spon .spn{font-size:38px;line-height:1.05;margin:6px 0 4px;font-weight:700}
#spon .spl{font-size:14px;font-style:italic;color:#3a3833}
#sponx{position:absolute;top:8px;right:8px;width:40px;height:40px;border-radius:50%;border:2px solid #fff;background:rgba(17,17,17,.85);color:#fff;font-size:18px;line-height:1;cursor:pointer}
@media print{#spon{display:none}}
</style></head>""", 1)
out = os.environ.get('MBM_OUT') or os.path.join(ROOT, 'issues', f'issue-{ISSUE}-week{W}.html')
if not RB_ONLY: open(out, 'w').write(html)
if os.environ.get('MBM_OUT') and not RB_ONLY: print('preview written:', out); raise SystemExit   # a preview stops here: nothing else is written, nothing touches site/
_PJ = json.load(open(os.path.join(ROOT, 'data', 'raw', 'players.json')))
def _pn(i): return _PJ.get(i, {}).get('full_name') or (i + ' DEF' if i.isalpha() else i)
def _pp(i): return 'DEF' if i.isalpha() else _PJ.get(i, {}).get('position', '?')
def all_games():
    """(season, week, owner, pts, opp, opp_pts, [(pid, pos, pts)]) for every regular-season game, history plus this season."""
    rows = []
    for g in json.load(open(os.path.join(ROOT, 'data', 'raw', 'history', 'allgames.json'))):
        if g.get('playoff'): continue
        rows.append((str(g['season']), g['week'], g['owner'], g['pts'], g['opp'], g['opp_pts'], [(pid, _pp(pid), g['pp'].get(pid, 0) or 0) for pid in g['starters'] if pid and pid != '0']))
    for wk_ in S['weeks']:
        for o, t in wk_['teams'].items():
            rows.append((str(CUR), wk_['week'], o, t['pts'], t['opp'], t['opp_pts'], [(x['id'], x['pos'], x['pts']) for x in t['starters']]))
    return rows
_ICO = {}
def licon(name):
    if name not in _ICO:
        f = os.path.join(HERE, 'icons', f'{name}.svg')
        svg = open(f).read() if os.path.exists(f) else '<svg viewBox="0 0 24 24"></svg>'
        svg = re.sub(r'<!--.*?-->', '', svg, flags=re.S); svg = re.sub(r'\s+(width|height|class)="[^"]*"', '', svg); svg = re.sub(r'\s+', ' ', svg).strip()
        _ICO[name] = svg
    return _ICO[name]
REC_ICON = {'high': 'rocket', 'low': 'anchor', 'blowout': 'hammer', 'closest': 'ruler', 'loss_high': 'heart-crack', 'win_low': 'clover', 'win_streak': 'flame', 'lose_streak': 'skull',
            'bench': 'armchair', 'season_pts': 'trending-up', 'season_best': 'crown', 'season_worst': 'toilet', 'ices_season': 'beer', 'ices_week': 'wine', 'ice_streak': 'link', 'ice_drought': 'sun'}
SEAL_ICON = {'league': '<svg viewBox="0 0 40 40"><path d="M11 8h18v7a9 9 0 0 1-18 0z"/><path d="M9 10H5v3a5 5 0 0 0 5 5M31 10h4v3a5 5 0 0 1-5 5" fill="none" stroke="currentColor" stroke-width="2.6"/><path d="M17 24h6v4h-6zM13 30h14v3H13z"/></svg>',
             'ice': '<svg viewBox="0 0 40 40"><path d="M16 4h8v6l3 4v20a3 3 0 0 1-3 3h-8a3 3 0 0 1-3-3V14l3-4z"/></svg>',
             'td': '<svg viewBox="0 0 40 40"><ellipse cx="20" cy="20" rx="17" ry="10" transform="rotate(-30 20 20)"/><path d="M13 23l14-8M15 20l2 3M18.5 18l2 3M22 16l2 3" fill="none" stroke="#5a0b0b" stroke-width="1.8" stroke-linecap="round"/></svg>'}
_KIND = ['league']
def faces(pics):
    pics = [x for x in (pics if isinstance(pics, list) else [pics]) if x]
    if not pics: return ''
    if len(pics) == 1: return pics[0]
    return '<span class="fstack">' + ''.join(f'<span style="z-index:{9 - j}">{x}</span>' for j, x in enumerate(pics[:4])) + (f'<em>+{len(pics) - 4}</em>' if len(pics) > 4 else '') + '</span>'
REC_LOG = []   # every record card drawn, so the owner pages can list what each owner holds
REC_HTML = {}   # label -> card, so the page can group the cards
def _when(w):
    m = re.match(r'(\d{4}), wk (\d+)', w or '')
    return f'Week {m.group(2)}, {m.group(1)}' if m else (w or '')
def reccard(label, holders, when, mark, fresh, pic='', icon='medal', detail=''):
    """One record: the holders' photos, a plate and a date for each holder, the mark. Red means set this season."""
    hold = re.sub(r'<[^>]+>', '', str(holders)); wtxt = re.sub(r'<[^>]+>', '', str(when)); mtxt = re.sub(r'<[^>]+>', '', str(mark))
    REC_LOG.append((label, hold, wtxt, mtxt, icon))
    names = re.split(r', | and ', hold); whens = [w.strip() for w in wtxt.split(';')]; span = f'{AT["seasons"][0]} to now'
    faces = []
    for x in [x for x in (pic if isinstance(pic, list) else [pic]) if x]:
        o = re.search(r'class="av o-([a-z-]+)', x); im = re.search(r'<img class="hs" src="([^"]+)"', x)
        f = f'<span class="bp bp-{o.group(1)}"></span>' if o else ('<span><img class="' + ('logo' if im.group(1).startswith('data:image/png') else 'hsh') + f'" src="{im.group(1)}" alt=""></span>') if im else ''
        if f and f not in faces: faces.append(f)
    paired = len(whens) == len(names); lines = ''
    for n_, name in enumerate(names):
        w = whens[n_] if paired else ''
        if w == span: w = ''
        hot = ' fresh' if fresh and len(names) > 1 and w.startswith(str(CUR)) else ''
        lines += f'<div class="ln{hot}"><span class="plate"><i>{name}</i></span>' + (f'<i>{_when(w)}</i>' if w else '') + '</div>'
    shared = '' if paired or wtxt == span else f'<div class="sh">{_when(wtxt)}</div>'
    m = re.match(r'^(-?\d[\d.\-]*)\s*(.*)$', mtxt); num, unit = (m.group(1), m.group(2)) if m else (mtxt, '')
    h = (f'<div class="rec{" fresh" if fresh else ""}{" has" if detail else ""}"><div class="ph n{len(faces)}">{"".join(faces)}</div><div class="bd"><div class="rl">{label}</div>'
         f'<div class="rx"><div class="rh">{lines}{shared}</div><div class="rm"><b>{num}</b>' + (f'<i>{unit}</i>' if unit else '') + '</div></div></div>' + (f'<div class="rd">{detail}</div>' if detail else '') + '</div>')
    REC_HTML[label] = h
    return h
RC_JS = ''   # the Record Book's script is RB_JS now
# ---- evidence behind a record ----
_G = None
def GAMES():
    global _G
    if _G is None: _G = all_games()
    return _G
def game_of(sn, w, o): return next((g for g in GAMES() if g[0] == str(sn) and g[1] == w and g[2] == o), None)
def _top3(st): return ', '.join(f'{_pn(pid)} {pts:.1f}' for pid, pos, pts in sorted(st, key=lambda x: -x[2])[:3])
def box(sn, w, o):
    g = game_of(sn, w, o)
    if not g: return ''
    h = game_of(sn, w, g[4])
    me = f'<div class="bx"><b>{o} {g[3]:.2f}</b><span>{_top3(g[6])}</span></div>'
    them = f'<div class="bx"><b>{g[4]} {g[5]:.2f}</b><span>{_top3(h[6]) if h else ""}</span></div>' if g[4] else ''
    return f'<div class="bxs">{me}{them}</div>'
def season_line(sn, o):
    gs = [g for g in GAMES() if g[0] == str(sn) and g[2] == o]
    if not gs: return ''
    w_ = sum(1 for g in gs if g[3] > g[5]); l_ = len(gs) - w_; pf = sum(g[3] for g in gs); pa = sum(g[5] for g in gs)
    hi = max(gs, key=lambda g: g[3]); lo = min(gs, key=lambda g: g[3])
    return f'{w_}-{l_} &middot; {pf:.2f} for, {pa:.2f} against &middot; {pf / len(gs):.2f} a week &middot; high {hi[3]:.2f} (wk {hi[1]}), low {lo[3]:.2f} (wk {lo[1]})'
def run_of(sn, w, o, n, won):
    gs = sorted([g for g in GAMES() if g[0] == str(sn) and g[2] == o and g[1] <= w], key=lambda g: g[1])[-n:]
    return ' &middot; '.join(f'wk {g[1]} {"W" if g[3] > g[5] else "L"} {g[3]:.2f}-{g[5]:.2f} {g[4]}' for g in gs)
def ice_rows(rows): return '<div class="il">' + ''.join(f'<span>{_pn(x[1])} <i>{x[2]}</i> {x[0]:.2f} &middot; {x[3]}, {x[4]} wk {x[5]}</span>' for x in sorted(rows, key=lambda x: (x[4], x[5]))) + '</div>'
def ices_of(pred):
    return [(pts, pid, pos, o, sn, w) for sn, w, o, p, opp, op, st in GAMES() for pid, pos, pts in st if pts <= 0 and pred(sn, w, o)]
def rec_detail(key, r):
    sn, w, o = r.get('season'), r.get('week'), r.get('owner')
    if key in ('high', 'low', 'blowout', 'closest', 'loss_high', 'win_low'): return box(sn, w, o)
    if key == 'win_streak': return run_of(sn, w, o, r['n'], True)
    if key == 'lose_streak': return run_of(sn, w, o, r['n'], False)
    if key == 'bench':
        g = game_of(sn, w, o)
        if not g: return ''
        raw = next((x for x in json.load(open(os.path.join(ROOT, 'data', 'raw', 'history', 'allgames.json'))) if str(x['season']) == str(sn) and x['week'] == w and x['owner'] == o), None)
        if raw: bench_ = sorted(((_pn(pid), pts) for pid, pts in raw['pp'].items() if pid not in raw['starters']), key=lambda x: -x[1])[:5]; return 'On the bench: ' + ', '.join(f'{n_} {p_:.1f}' for n_, p_ in bench_)
        return ''
    if key in ('season_pts', 'season_best', 'season_worst'): return season_line(sn, o)
    if key == 'ices_season': return ice_rows(ices_of(lambda s_, w_, o_: s_ == str(sn) and o_ == o))
    if key == 'ices_week': return ice_rows(ices_of(lambda s_, w_, o_: s_ == str(sn) and w_ == w and o_ == o))
    if key in ('ice_streak', 'ice_drought'): return ice_rows(ices_of(lambda s_, w_, o_: s_ == str(sn) and o_ == o))
    return ''
def rec_from(label, key, val, who=None):
    r = R[key]; holders = [r] + r.get('also', []); fresh_ = any(h['season'] == CUR for h in holders)
    def when_(h): return f'{h["season"]}, wk {h["week"]}' if h.get('week') else str(h['season'])
    pics = [av(h['owner'], 30) for h in holders]
    detail = ''.join(f'<div class="dh">{when_(h)}{" &middot; " + h["owner"] if len(holders) > 1 else ""}</div>{rec_detail(key, h)}' for h in holders if rec_detail(key, h))
    return reccard(label, who or plist(h['owner'] for h in holders), '; '.join(when_(h) for h in holders), val, fresh_, pics, REC_ICON.get(key, 'medal'), detail)
def wk_(sn, w): return f'{sn}, wk {w}'
def more_records():
    """Records the season file does not carry: computed straight from the game list."""
    G = all_games(); out = {'league': '', 'ice': ''}
    by_wk = defaultdict(list)
    for r in G: by_wk[(r[0], r[1])].append(r)
    # shootout and rock fight: combined score in one game
    games = {}
    for sn, w, o, p, opp, op, _ in G: games[(sn, w, tuple(sorted((o, opp))))] = (p + op, o, p, opp, op)
    hi = max(games.items(), key=lambda kv: kv[1][0]); lo = min(games.items(), key=lambda kv: kv[1][0])
    out['league'] += reccard('Highest combined score', f'{hi[1][1]} {hi[1][2]:.2f}, {hi[1][3]} {hi[1][4]:.2f}', wk_(hi[0][0], hi[0][1]), f'{hi[1][0]:.2f}', hi[0][0] == str(CUR), [av(hi[1][1], 30), av(hi[1][3], 30)], 'bomb', box(hi[0][0], hi[0][1], hi[1][1]))
    out['league'] += reccard('Lowest combined score', f'{lo[1][1]} {lo[1][2]:.2f}, {lo[1][3]} {lo[1][4]:.2f}', wk_(lo[0][0], lo[0][1]), f'{lo[1][0]:.2f}', lo[0][0] == str(CUR), [av(lo[1][1], 30), av(lo[1][3], 30)], 'mountain', box(lo[0][0], lo[0][1], lo[1][1]))
    # weeks as the league's top and low scorer
    tops = defaultdict(int); lows = defaultdict(int); c150 = defaultdict(int)
    for k, rows in by_wk.items():
        tops[max(rows, key=lambda r: r[3])[2]] += 1; lows[min(rows, key=lambda r: r[3])[2]] += 1
    for sn, w, o, p, *_ in G:
        if p >= 150: c150[o] += 1
    def top_of(d, label, unit, icon='medal', detail=None):
        m = max(d.values()); who = sorted(o for o in d if d[o] == m)
        return reccard(label, plist(who), f'{AT["seasons"][0]} to now', f'{m} {unit}', False, [av(o, 30) for o in who], icon, ''.join(f'<div class="dh">{o}</div>{detail(o)}' for o in who) if detail else '')
    def weeks_where(o, f): return ' &middot; '.join(f'{sn} wk {w} {p:.2f}' for sn, w, o_, p, opp, op, _ in sorted(G, key=lambda g: (g[0], g[1])) if o_ == o and f(sn, w, p))
    topw = {(k[0], k[1]) for k, rows in by_wk.items() for _ in [0] if True}
    top_owner = {k: max(rows, key=lambda r: r[3])[2] for k, rows in by_wk.items()}; low_owner = {k: min(rows, key=lambda r: r[3])[2] for k, rows in by_wk.items()}
    for d, label, unit, ic, f in ((tops, 'Most weeks as the top scorer', 'weeks', 'trophy', lambda o: weeks_where(o, lambda sn, w, p: top_owner.get((sn, w)) == o)), (lows, 'Most weeks as the low scorer', 'weeks', 'arrow-down-to-line', lambda o: weeks_where(o, lambda sn, w, p: low_owner.get((sn, w)) == o)), (c150, 'Most 150-point games', 'games', 'zap', lambda o: weeks_where(o, lambda sn, w, p: p >= 150))):
        if d and sum(1 for v in d.values() if v == max(d.values())) <= 3: out['league'] += top_of(d, label, unit, ic, f)
    # season averages and points against
    seas = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0]))
    for sn, w, o, p, opp, op, _ in G:
        a = seas[sn][o]; a[0] += p; a[1] += op; a[2] += 1
    full = [(sn, o, v) for sn in seas for o, v in seas[sn].items() if v[2] >= 10]
    ba = max(full, key=lambda x: x[2][0] / x[2][2]); pa = max(full, key=lambda x: x[2][1])
    out['league'] += reccard('Highest average in a season', ba[1], ba[0], f'{ba[2][0] / ba[2][2]:.2f}', ba[0] == str(CUR), av(ba[1], 30), 'scale', season_line(ba[0], ba[1]))
    out['league'] += reccard('Most points against in a season', pa[1], pa[0], f'{pa[2][1]:.2f}', pa[0] == str(CUR), av(pa[1], 30), 'target', season_line(pa[0], pa[1]))
    _KIND[0] = 'ice'
    # Ice: the lowest Ice ever, most Ices by one player, Ices in wins, double-Ice weeks, by position per owner
    ices = [(pts, pid, pos, o, sn, w, p > op) for sn, w, o, p, opp, op, st in G for pid, pos, pts in st if pts <= 0]
    lowest = min(ices, key=lambda x: x[0])
    out['ice'] += reccard('Lowest Ice ever', f'{_pn(lowest[1])} for {lowest[3]}', wk_(lowest[4], lowest[5]), f'{lowest[0]:.2f}', lowest[4] == str(CUR), hs(lowest[1], lowest[2], 30), 'thermometer-snowflake', box(lowest[4], lowest[5], lowest[3]))
    byp = defaultdict(int)
    for x in ices: byp[x[1]] += 1
    mp = max(byp.values()); who = [pid for pid in byp if byp[pid] == mp]
    out['ice'] += reccard('Most Ices by one player', plist(_pn(pid) for pid in who), f'{AT["seasons"][0]} to now', f'{mp}', False, [hs(pid, _pp(pid), 30) for pid in who], 'user-round', ice_rows([x for x in ices if x[1] in who]))
    inwin = defaultdict(int); dbl = defaultdict(int); kick = defaultdict(int); dfn = defaultdict(int)
    for x in ices:
        if x[6]: inwin[x[3]] += 1
        if x[2] == 'K': kick[x[3]] += 1
        if x[2] == 'DEF': dfn[x[3]] += 1
    per = defaultdict(int)
    for x in ices: per[(x[4], x[5], x[3])] += 1
    for (sn, w, o), n in per.items():
        if n >= 2: dbl[o] += 1
    for d, label, unit, ic, f in ((inwin, 'Most Ices in games they still won', 'Ices', 'party-popper', lambda o: ice_rows([x for x in ices if x[3] == o and x[6]])), (dbl, 'Most weeks with two or more Ices', 'weeks', 'beer', lambda o: ice_rows([x for x in ices if x[3] == o and per[(x[4], x[5], o)] >= 2])), (kick, 'Most kicker Ices', 'Ices', 'goal', lambda o: ice_rows([x for x in ices if x[3] == o and x[2] == 'K'])), (dfn, 'Most defense Ices', 'Ices', 'shield', lambda o: ice_rows([x for x in ices if x[3] == o and x[2] == 'DEF']))):
        if d and max(d.values()) >= 2 and sum(1 for v in d.values() if v == max(d.values())) <= 3: out['ice'] += top_of(d, label, unit, ic, f)
    _KIND[0] = 'league'
    return out
def chapter(num, title, sub):
    return f'<div class="chap" id="ch{num}"><span class="cn">Chapter {num}</span><h2>{title}</h2><p>{sub}</p></div>'

# ---------------- the wall of shame: every Ice since 2023, as a polaroid ----------------
WALL_DIR = os.path.join(IMG, 'wall')
def _slug(n): return n.lower().replace(' ', '-')
def wall_photo(season, week, owner, player, pid):
    """A photo for one Ice: build/photos/wall/{season}-wk{week}-{owner}[-{lastname}].jpg, else this season's editorial file."""
    last = (player.split()[-1] if not player.endswith(' DEF') else player.split()[0]).lower()
    for base in (f'{season}-wk{week}-{_slug(owner)}-{last}', f'{season}-wk{week}-{_slug(owner)}'):
        for ext in ('jpg', 'jpeg', 'png'):
            f = os.path.join(WALL_DIR, f'{base}.{ext}')
            if os.path.exists(f): return b64(f, 'image/png' if ext == 'png' else 'image/jpeg')
    if str(season) == str(CUR):
        try:
            ns = {}; exec(open(os.path.join(ROOT, 'data', 'editorial', f'editorial_wk{week}.py')).read(), ns); PH = ns.get('PHOTOS', {})
            for (o, key), fn in PH.items():
                if o == owner and (key == pid or key.lower() in player.lower()): return photo(fn)
        except Exception: pass
    return ''
def all_ices():
    """(season, week, owner, pid, player, pos, pts) for every Ice on record, newest first, this season included."""
    seen = set(); out = []
    for pts, pid, pos, o, sn, w in ices_of(lambda *a: True):
        k = (str(sn), w, o, pid)
        if k in seen: continue
        seen.add(k); out.append((str(sn), w, o, pid, _pn(pid), pos, pts))
    out.sort(key=lambda x: (-int(x[0]), -x[1], x[2])); return out
def polaroid(sn, w, o, pid, player, pos, pts, k=0):
    src = wall_photo(sn, w, o, player, pid)
    pic = f'<img src="{src}" alt="">' if src else '<div class="pend"><i class="btl"></i><span>photo<br>pending</span></div>'
    tilt = [-3, 2, -1.5, 3, -2, 1, -2.5, 2.5][k % 8]
    return (f'<div class="pol" style="--t:{tilt}deg"><i class="pin"></i><div class="pp">{pic}</div>'
            f'<div class="pc"><b>{o}</b><span>{player} {pts:.1f} &middot; Wk {w}</span></div></div>')
def wall_section():
    ices = all_ices()
    if not ices: return ''
    out = ''
    for sn in sorted({x[0] for x in ices}, reverse=True):
        rows = [x for x in ices if x[0] == sn]; have = sum(1 for x in rows if wall_photo(x[0], x[1], x[2], x[4], x[3]))
        owed = len(rows) - have; owed_txt = (' &middot; ' + str(owed) + ' photo' + ('' if owed == 1 else 's') + ' still owed') if owed else ''
        out += (f'<div class="wall-yr"><b>{sn}</b><span>{len(rows)} Ices{owed_txt}</span></div>'
                f'<div class="wall">{"".join(polaroid(*x, k=i) for i, x in enumerate(rows))}</div>')
    return (f'<style>.pol .pend .btl{{width:30px;height:44px;background:url({photo("smirnoff-ice.png")}) center/contain no-repeat;opacity:.35;filter:grayscale(1)}}</style>'
            + RULE + eb('The Wall') + note('Every Ice since the league began. A missing picture is a picture somebody still owes.', 'margin:2px 0 8px') + out)

# the End Zone's marks, from build/endzone.py
def endzone_records():
    fp = os.path.join(ROOT, 'data', 'endzone_records.json')
    if not os.path.exists(fp): return ''
    E = json.load(open(fp)); L = E['lifetime']; CUR_ = str(E['season'])
    def row(label, who, when, mark, fresh, pic='', icon='medal', detail=''): return reccard(label, who, when, mark, fresh, pic, icon, detail)
    rows = ''
    wo = E['week_owner']
    if wo:
        top = [r for r in wo if r['n'] == wo[0]['n']]
        rows += row('Most touchdowns in a week', plist(r['owner'] for r in top), '; '.join(f'{r["season"]}, wk {r["week"]}' for r in top), wo[0]['n'], any(str(r['season']) == CUR_ for r in top), [av(r['owner'], 30) for r in top], 'flag', ''.join(f'<div class="dh">{r["owner"]}, {r["season"]} wk {r["week"]}</div>' + ', '.join(f'{n_} {k_}' if k_ > 1 else n_ for n_, k_ in r.get('scorers', [])) for r in top))
    wp = E['week_player']
    if wp:
        top = [r for r in wp if r['n'] == wp[0]['n']]
        who = (f'{top[0]["player"]} for ' + plist(r['owner'] for r in top)) if len({r['player'] for r in top}) == 1 else plist(f'{r["player"]} for {r["owner"]}' for r in top)
        rows += reccard('Most by one starter in a week', who, '; '.join(f'{r["season"]}, wk {r["week"]}' for r in top), wp[0]['n'], any(str(r['season']) == CUR_ for r in top), [hs(r['id'], r['pos'], 30) for r in top], 'star')
    lo = sorted(L, key=lambda o: -L[o]['tds']); span = f'{E["first_season"]} to now'
    rows += row('Most touchdowns, all time', lo[0], span, L[lo[0]]['tds'], False, av(lo[0], 30), 'infinity')
    sb = E.get('season_by', {}); done = [(sn, o, n) for sn in sb for o, n in sb[sn].items() if sn != CUR_]      # finished seasons: the one in play is not a season yet
    if done:
        mark = max(n for _, _, n in done); best = sorted(x for x in done if x[2] == mark)      # everyone level on the mark, oldest season first
        rows += row('Most touchdowns in a season', plist(o for _, o, _ in best), '; '.join(sn for sn, _, _ in best), mark, False, [av(o, 30) for _, o, _ in best], 'gem')
    def top_of(key, label, icon='medal'):
        m = max(L[o][key] for o in L); who = sorted(o for o in L if L[o][key] == m)
        return row(label, plist(who), span, f'{m}', False, [av(o, 30) for o in who], icon)
    hat = {o: L[o]['hat'] + L[o]['slam'] + L[o]['fist'] + L[o]['six'] for o in L}; mh = max(hat.values()); wh = sorted(o for o in hat if hat[o] == mh)
    rows += row('Most 3-touchdown games by a starter', plist(wh), span, mh, False, [av(o, 30) for o in wh], 'award')
    rows += top_of('shutouts', 'Most weeks without a touchdown', 'egg') + top_of('haul', 'Most weeks with the most touchdowns', 'shopping-bag') + top_of('low', 'Most weeks with the fewest touchdowns', 'arrow-down') + top_of('kicked', 'Most times kicked to death', 'bone') + top_of('cooler', 'Most weeks with the most touchdowns left on the bench', 'snowflake')
    mx = max(L[o]['tds'] for o in lo) or 1
    ledger = ''.join(f'<div class="tdr" style="grid-template-columns:118px 1fr 44px"><span class="nm">{av(o, 22, "fc")}{o}</span><span class="sg"><i style="width:{100 * L[o]["tds"] / mx:.1f}%;background:#1f8a4c"></i></span><em>{L[o]["tds"]}</em></div>' for o in lo)
    # this season's ledger, moved here when the End Zone page was retired: one bar per owner, split by where the touchdowns came from
    sl = E.get('season_ledger') or {}; season_block = ''
    if sl:
        POSC = (('QB', '#ff3a2e', 'Quarterback'), ('RB', '#ffd400', 'Running back'), ('WR', '#4ab3ff', 'Receiver'), ('TE', '#2fbf71', 'Tight end'), ('K', '#9a948a', 'Kicker'), ('DEF', '#0b1d3f', 'Defense'))
        used = [c for c in POSC if any(sl[o].get(c[0]) for o in sl)]
        so = sorted(sl, key=lambda o: (-sl[o]['total'], -sl[o]['pts'], o)); smx = max(sl[o]['total'] for o in so) or 1
        skey = ''.join(f'<span><i style="background:{c}"></i>{lab}</span>' for _, c, lab in used)
        def srow(o):
            segs = ''.join(f'<i title="{lab} {sl[o].get(k, 0)}" style="width:{100 * sl[o].get(k, 0) / smx:.1f}%;background:{c}"></i>' for k, c, lab in used if sl[o].get(k))
            return f'<div class="tdr"><span class="nm">{av(o, 22, "fc")}{o}</span><span class="sg">{segs}</span><em>{sl[o]["total"]}</em><em class="p">{sl[o]["pts"]:g}</em></div>'
        season_block = f'<div class="tdk">{skey}</div><div class="tdr hd"><span></span><span></span><em>TDs</em><em>Pts</em></div>' + ''.join(srow(o) for o in so)
    return {'first': E['first_season'], 'season': CUR_, 'season_block': season_block, 'ledger': ledger}

# ---------------- the draft page: every auction dollar graded to date, for the site ----------------
def draft_page():
    import statistics
    rows = list(AU['rows'])
    by_o = {o: [r for r in rows if r['owner'] == o] for o in OWNERS}
    sur = {o: sum(r['surplus'] for r in by_o[o]) for o in OWNERS}
    spent = {o: sum(r['price'] for r in by_o[o]) for o in OWNERS}
    owns = {o: sum(r['value'] for r in by_o[o]) for o in OWNERS}
    pdn = {o: sum(r['pvalue'] for r in by_o[o]) for o in OWNERS}
    def usd(v): return '$0' if abs(v) < 0.5 else f'{"+" if v >= 0 else "-"}${abs(v):.0f}'
    for r in rows: r['value'] = round(r['value']); r['pvalue'] = round(r['pvalue']); r['surplus'] = r['value'] - r['price']   # whole dollars on the page, so rows add up to cards
    sur = {o: sum(r['surplus'] for r in by_o[o]) for o in OWNERS}
    vals = list(sur.values()); mu = statistics.mean(vals); sd = statistics.pstdev(vals) or 1
    def grade(o):
        z = (sur[o] - mu) / sd
        return 'A' if z >= 1 else 'B' if z >= .3 else 'C' if z >= -.3 else 'D' if z >= -1 else 'F'
    GCOL = {'A': '#2E7D4F', 'B': '#5FA8D3', 'C': '#C9901E', 'D': '#C9601E', 'F': '#B3261E'}
    order = sorted(OWNERS, key=lambda o: -sur[o])
    def pick_row(r):
        c = '#2E7D4F' if r['surplus'] >= 0 else '#B3261E'
        return (f'<div class="pk"><span>{hs(r["id"], r["pos"], 30)}</span><span class="pn"><b>{r["player"]}</b>{pill(r["pos"])}</span>'
                f'<span class="pv"><i>paid</i>${r["price"]}</span><span class="pv"><i>worth now</i>${r["value"]:.0f}</span><span class="pv"><i>points</i>{r["pts"]:.1f}</span><span class="ps" style="color:{c}">{usd(r["surplus"])}</span></div>')
    cards = ''
    for i, o in enumerate(order):
        picks = sorted(by_o[o], key=lambda r: -r['surplus']); g = grade(o)
        best = picks[0] if picks else None; worst = picks[-1] if picks else None
        cards += (f'<div class="dc" style="--g:{GCOL[g]}"><div class="dr"><div class="gl">{g}</div>{av(o, 40)}<div class="dn"><b>{o}</b><span>{ordinal_(i + 1)} of 12 &middot; paid ${spent[o]}, worth ${owns[o]:.0f} today</span></div>'
                  f'<div class="ds"><b style="color:{"#2E7D4F" if sur[o] >= 0 else "#B3261E"}">{usd(sur[o])}</b><i>value vs. price</i></div><span class="tog">+</span></div>'
                  f'<div class="dd"><div class="bw"><span><i>Best buy</i>{hs(best["id"], best["pos"], 26) if best else ""} {lastname(best["player"]) if best else ""} {usd(best["surplus"]) if best else ""}</span><span><i>Worst buy</i>{hs(worst["id"], worst["pos"], 26) if worst else ""} {lastname(worst["player"]) if worst else ""} {usd(worst["surplus"]) if worst else ""}</span></div>'
                  f'<div class="pks">{"".join(pick_row(r) for r in picks)}</div></div></div>')
    allp = sorted(rows, key=lambda r: -r['surplus'])
    best5 = ''.join(pick_row(r) for r in allp[:6]); worst5 = ''.join(pick_row(r) for r in allp[-6:][::-1])
    rates = ' &middot; '.join(f'{p} ${AU["info"][p]["pot"]:,} (top ${AU["info"][p]["cap"]})' for p in ['QB', 'RB', 'WR', 'TE', 'K', 'DEF'] if p in AU['info'])
    lines_ = ' &middot; '.join(f'{p}{AU["counts"].get(p, 12)}' for p in ['QB', 'RB', 'WR', 'TE', 'K', 'DEF'] if p in AU['info'])
    ptlines = ', '.join(f'{AU["info"][p]["line_now"]:.0f} at {p}' for p in ['QB', 'RB', 'WR', 'TE', 'K', 'DEF'] if p in AU['info'])

    # ---------------- the wire: every claim of the season, graded ----------------
    GP = {'A': 4, 'B': 3, 'C': 2, 'D': 1, 'F': 0, 'I': 0}
    # the losing bids live with each week's waiver rows; join them onto the winners here
    def _losers(week, player, winner):
        rows = S['next_waivers'] if week == NXT else (S['weeks'][week - 1]['waivers'] if week - 1 < len(S['weeks']) else [])
        return sorted(({'owner': r['owner'], 'bid': r['bid']} for r in rows if r['player'] == player and r['status'] != 'complete' and r['owner'] != winner), key=lambda x: -x['bid'])
    claims = [dict(c, losers=_losers(c['week'], c['player'], c['owner'])) for c in S.get('wire', [])]
    for c in claims:
        if c['losers'] and c.get('next_bid') is None: c['next_bid'] = c['losers'][0]['bid']; c['over'] = c['bid'] - c['next_bid'] - 1
    pending = [dict(c, week=NXT, grade=None, held=0, started=0, pts=0.0, pts_started=0.0, free_started=0.0, cut_started=0.0, bench_beat=0, bottles=0, dropped=None, log=[],
                    cut=((c.get('cut') or [{}])[0] or {}).get('player')) for c in S.get('next_waivers', []) if c['status'] == 'complete']
    for c in pending:
        c['losers'] = _losers(NXT, c['player'], c['owner'])
        if c['losers']: c['next_bid'] = c['losers'][0]['bid']; c['over'] = c['bid'] - c['next_bid'] - 1
    frees = [dict(c, week=wk['week']) for wk in S['weeks'] for c in wk['free_pickups'] if c['status'] == 'complete']
    by_c = {o: [c for c in claims if c['owner'] == o] for o in OWNERS}
    by_p = {o: [c for c in pending if c['owner'] == o] for o in OWNERS}
    def gpa(o): return sum(GP[c['grade']] for c in by_c[o]) / len(by_c[o]) if by_c[o] else None
    wspent = {o: sum(c['bid'] for c in by_c[o] + by_p[o]) for o in OWNERS}
    wpts = {o: sum(c['pts_started'] for c in by_c[o]) for o in OWNERS}
    bottles = {o: sum(c['bottles'] for c in by_c[o]) for o in OWNERS}
    def letter(g):
        if g is None: return '&ndash;'
        return 'A' if g >= 3.5 else 'B' if g >= 2.5 else 'C' if g >= 1.5 else 'D' if g >= .75 else 'F'
    def wire_card(r):
        g = r['grade']; n = r['held']; wk = 'week' if n == 1 else 'weeks'
        if g is None:
            bid = (f'<span class="bid">Outbid {plist(l["owner"] + " ($" + str(l["bid"]) + ")" for l in r["losers"])}.</span>') if r.get('losers') else ''
            return (f'<div class="claim graded"><div class="biggrade gP">?</div><div class="bigusd">${r["bid"]}</div>{hs(r["id"], r["pos"], 44)}'
                    f'<div><div class="top"><b>{r["player"]}</b> {pill(r["pos"])} <span class="wof">cleared for Wk {r["week"]}</span></div></div><div class="why">{("Cut " + r["cut"] + ". ") if r["cut"] else ""}Graded next Wednesday.{bid}</div></div>')
        if g == 'I': why = f'Started and scored nothing. {"An Ice." if r["bottles"] == 1 else str(r["bottles"]) + " Ices."}'
        elif g == 'A': why = f'Started {r["started"]} of {n} {wk} for {r["pts_started"]:.1f}. The best free {r["pos"]} would have given {r["free_started"]:.1f}.'
        elif g == 'B': why = f'Started {r["started"]} of {n} {wk} for {r["pts_started"]:.1f}. Beat {r["cut"]}, the guy he cut, at {r["cut_started"]:.1f}, but the best free {r["pos"]} would have given {r["free_started"]:.1f}.' if r['cut'] else f'Started {r["started"]} of {n} {wk} for {r["pts_started"]:.1f}. The best free {r["pos"]} would have given {r["free_started"]:.1f}.'
        elif g == 'C': why = f'Never started. Outscored one of his starters in {r["bench_beat"]} of {n} {wk} from the bench.'
        elif g == 'D': why = (f'Started {r["started"]} of {n} {wk} for {r["pts_started"]:.1f}. {r["cut"]}, cut to make room, has {r["cut_started"]:.1f} in those weeks.' if r['started'] and r['cut'] else f'{r["pts"]:.1f} in {n} {wk}, none of it in the lineup.')
        else: why = f'Nothing in {n} {wk}.'
        if r['dropped']: why += f' Cut in Week {r["dropped"]}.'
        strip = ''.join(f'<span class="{"st" if x["started"] else "bn"}"><i>Wk {x["week"]}</i>{x["pts"]:.1f}</span>' for x in r['log'])
        bid = (f'<span class="bid">Outbid {plist(l["owner"] + " ($" + str(l["bid"]) + ")" for l in r["losers"])}.' + (f' Left ${r["over"]} on the table.' if r.get('over') and r.get('next_bid') is not None else '') + '</span>') if r.get('losers') else ''
        top = f'<b>{r["player"]}</b> {pill(r["pos"])} <span class="wof">claimed Wk {r["week"]}{(" as a " + r["week_grade"]) if r["week_grade"] != g and r["week_grade"] != "I" else ""}</span>'
        return (f'<div class="claim graded"><div class="biggrade g{g}">{"<i class=ib></i>" if g == "I" else g}</div><div class="bigusd">${r["bid"]}</div>{hs(r["id"], r["pos"], 44)}'
                f'<div><div class="top">{top}</div><div class="strip">{strip}</div></div><div class="why">{why}{bid}</div></div>')
    worder = sorted(OWNERS, key=lambda o: (-(gpa(o) if gpa(o) is not None else -1), -wpts[o]))
    wcards = ''
    for i, o in enumerate(worder):
        g = gpa(o); L = letter(g); col = GCOL.get(L, '#6f6a60')
        rows_ = ''.join(wire_card(c) for c in sorted(by_p[o] + by_c[o], key=lambda c: (-c['week'], -c['bid'])))
        wcards += (f'<div class="dc" style="--g:{col}"><div class="dr"><div class="gl">{L}</div>{av(o, 40)}<div class="dn"><b>{o}</b><span>{len(by_c[o])} claim{"" if len(by_c[o]) == 1 else "s"}{f" &middot; {len(by_p[o])} pending" if by_p[o] else ""} &middot; ${wspent[o]} spent &middot; {wpts[o]:.1f} points started{f" &middot; {bottles[o]} bottle" + ("" if bottles[o] == 1 else "s") if bottles[o] else ""}</span></div>'
                   f'<div class="ds"><b>{f"{g:.2f}" if g is not None else "&ndash;"}</b><i>GPA</i></div><span class="tog">+</span></div>'
                   f'<div class="dd">{f"<div class=claims>{rows_}</div>" if rows_ else note("No winning claims yet.")}</div></div>')
    over = sorted((c for c in claims + pending if c.get('over') and c.get('next_bid') is not None), key=lambda c: -c['over'])[:6]
    over_html = ''.join(f'<div class="pk"><span>{hs(c["id"], c["pos"], 30)}</span><span class="pn"><b>{c["player"]}</b>{pill(c["pos"])} <span class="nm">{av(c["owner"], 18)}{c["owner"]}</span></span>'
                        f'<span class="pv"><i>bid</i>${c["bid"]}</span><span class="pv"><i>next</i>${c["next_bid"]}</span><span class="ps" style="color:#B3261E">${c["over"]}</span></div>' for c in over) or note('Every contested claim so far was won by a dollar.')
    bestf = sorted((c for c in frees if c['started']), key=lambda c: -c['pts'])[:6]
    free_html = ''.join(f'<div class="pk"><span>{hs(c["id"], c["pos"], 30)}</span><span class="pn"><b>{c["player"]}</b>{pill(c["pos"])} <span class="nm">{av(c["owner"], 18)}{c["owner"]}</span></span>'
                        f'<span class="pv"><i>week</i>{c["week"]}</span><span class="ps" style="color:#2E7D4F">{c["pts"]:.1f}</span></div>' for c in bestf) or note('Nobody has started a free pickup yet.')
    # ---------------- faab: the checkbook ----------------
    BUD = S['league'].get('faab', 100)
    left = {o: BUD - wspent[o] for o in OWNERS}
    forder = sorted(OWNERS, key=lambda o: (-left[o], o))
    def book(o):
        bal = BUD; rows = ''
        for c in sorted(by_c[o] + by_p[o], key=lambda c: (c['week'], -c['bid'])):
            bal -= c['bid']
            dead = c['dropped'] is not None
            rows += (f'<tr class="{"dead" if dead else ""}"><td class="w">Wk {c["week"]}</td><td class="p">{hs(c["id"], c["pos"], 22)} {c["player"]}{" <s>cut</s>" if dead else ""}</td>'
                     f'<td class="d">&ndash;{c["bid"]}</td><td class="b">{bal}</td></tr>')
        return rows
    faab_cards = ''
    for o in forder:
        dead = sum(c['bid'] for c in by_c[o] if c['dropped'] is not None)
        cpp = (sum(c['bid'] for c in by_c[o]) / wpts[o]) if wpts[o] > 0 else None
        faab_cards += (f'<div class="dc" style="--g:#1d3f8f"><div class="dr">{av(o, 40)}<div class="dn"><b>{o}</b><span>{len(by_c[o]) + len(by_p[o])} claim{"" if len(by_c[o]) + len(by_p[o]) == 1 else "s"} &middot; ${wspent[o]} out{f" &middot; ${dead} dead" if dead else ""}{f" &middot; ${cpp:.2f} a started point" if cpp else ""}</span></div>'
                       f'<div class="bal"><div class="trk"><i style="width:{100 * left[o] / BUD:.0f}%"></i></div><b>${left[o]}</b><i>balance</i></div><span class="tog">+</span></div>'
                       f'<div class="dd">{f"<table class=book><tr><th></th><th>Payee</th><th>Debit</th><th>Balance</th></tr><tr><td></td><td class=p>Opening budget</td><td></td><td class=b>{BUD}</td></tr>{book(o)}</table>" if by_c[o] or by_p[o] else note("Not a dollar spent.")}</div></div>')
    tot = sum(wspent.values()); deadall = [c for c in claims if c['dropped'] is not None]
    big = max(claims + pending, key=lambda c: c['bid']) if claims or pending else None
    strip = (f'<div class="kpi"><span><b>${tot}</b><i>spent league-wide</i></span><span><b>${BUD * len(OWNERS) - tot}</b><i>still in the bank</i></span>'
             f'<span><b>${sum(c["bid"] for c in deadall)}</b><i>dead money, {len(deadall)} player{"" if len(deadall) == 1 else "s"} cut</i></span>'
             + (f'<span><b>${big["bid"]}</b><i>biggest bid, {lastname(big["player"])} by {big["owner"]}</i></span>' if big else '') + '</div>')
    rate_rows = ''
    for p in POS:
        cs = [c for c in claims + pending if c['pos'] == p]
        if not cs: continue
        rate_rows += f'<div class="pk"><span class="pn">{pill(p)} <b>{len(cs)} claim{"" if len(cs) == 1 else "s"}</b></span><span class="pv"><i>avg bid</i>${sum(c["bid"] for c in cs) / len(cs):.0f}</span><span class="pv"><i>high</i>${max(c["bid"] for c in cs)}</span><span class="ps">{sum(c["pts_started"] for c in cs):.1f}<i>started pts</i></span></div>'
    wars = sorted((c for c in pending + claims if c.get('losers')), key=lambda c: (-c['week'], -len(c['losers']), -c['bid']))
    war_html = ''.join(f'<div class="war"><div class="wh">{hs(c["id"], c["pos"], 30)}<b>{c["player"]}</b>{pill(c["pos"])}<span class="wof">Wk {c["week"]}</span></div><div class="ladder">'
                       + f'<div class="win"><span>{c["owner"]} ${c["bid"]}</span><i style="width:{min(100, c["bid"]):.0f}%"></i></div>'
                       + ''.join(f'<div><span>{l["owner"]} ${l["bid"]}</span><i style="width:{min(100, l["bid"]):.0f}%"></i></div>' for l in c['losers']) + '</div></div>' for c in wars) or note('No bid wars yet. Every claim so far had one bidder.')
    json.dump({'week': W, 'order': order, 'grades': {o: grade(o) for o in OWNERS}, 'surplus': sur, 'top': order[0], 'bottom': order[-1],
               'wire': {'order': worder, 'gpa': {o: gpa(o) for o in OWNERS}, 'letter': {o: letter(gpa(o)) for o in OWNERS}, 'spent': wspent, 'top': worder[0], 'bottom': worder[-1]}},
              open(os.path.join(ROOT, 'data', 'draft_status.json'), 'w'))
    css = """<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Anton&family=Special+Elite&family=Courier+Prime:wght@400;700&display=swap"><style>
:root{--steel:#4d5359;--folder:#e9c98b;--folder2:#dcb875;--paper:#f6f1e4;--ink:#1e1e1e;--dim:#6a6154;--red:#b3261e;--blue:#1d3f8f;--edge:#c9a96a;--cool:#2E7D4F;--hot:#b3261e;--chalk:#1e1e1e;--rail:#8a6a2a}
body{background:var(--steel);background-image:repeating-linear-gradient(90deg,#0000 0 3px,#ffffff06 3px 4px),linear-gradient(180deg,#5a6167,#43484d);color:var(--ink);font-family:"Courier Prime",monospace}
.wrap{max-width:740px;padding:0 0 60px}
#doc{background:var(--folder);background-image:linear-gradient(180deg,#f0d49a,#e2bf7c);padding:26px 34px 50px;margin:70px auto 34px;border-radius:0 0 8px 8px;box-shadow:0 30px 60px #0009,inset 0 0 0 1px #0002;position:relative}
#doc:before{content:"";position:absolute;left:0;right:0;top:-14px;height:14px;background:var(--folder2);border-radius:6px 6px 0 0;box-shadow:inset 0 -2px 0 #0001}
.label{background:var(--paper);border:1px solid #0002;box-shadow:0 2px 0 #0002,0 8px 18px #0003;color:var(--ink);border-radius:2px;transform:rotate(-.6deg);margin:6px 8px 18px;position:relative}
.label:after{content:"CONFIDENTIAL";position:absolute;right:14px;top:10px;font-family:"Anton",Impact,sans-serif;font-size:15px;letter-spacing:.14em;color:var(--red);border:3px double var(--red);padding:2px 8px;transform:rotate(7deg);opacity:.75;mix-blend-mode:multiply}
.label h1{font-family:"Anton",Impact,sans-serif;font-weight:400;letter-spacing:.04em;font-size:44px;color:var(--ink);text-shadow:none}.label .crest{color:var(--dim);font-family:"Special Elite",monospace}.label .sub{color:var(--dim);font-family:"Special Elite",monospace}.badge{background:var(--ink);font-family:"Special Elite",monospace}
.eyebrow{color:var(--ink);font-family:"Anton",Impact,sans-serif;letter-spacing:.14em;font-size:14px;border-bottom:2px solid var(--ink);padding-bottom:3px;margin:0 0 10px;font-weight:400}
.mono{font-family:"Courier Prime",monospace;font-weight:700;color:var(--ink)}.dim,.tiny{color:var(--dim)}.tiny{font-family:"Special Elite",monospace;font-size:11.5px}.rule span{color:var(--rail)}.rule:before,.rule:after{background:#0002!important}
.ftabs{display:flex;gap:4px;margin:0;padding:0 20px;position:absolute;left:0;right:0;top:-44px;height:44px;align-items:flex-end}
.ftabs a{flex:0 1 200px;padding:9px 14px 8px;font-family:"Anton",Impact,sans-serif;letter-spacing:.08em;font-size:15px;color:#3d3123;text-decoration:none;background:var(--folder2);border-radius:8px 8px 0 0;box-shadow:inset 0 -3px 0 #0001;text-align:center}
.ftabs a small{display:block;font-family:"Special Elite",monospace;font-size:9px;letter-spacing:.2em;color:#7a6242}.ftabs a.on{background:var(--folder);background-image:linear-gradient(180deg,#f0d49a,#eccb8e);box-shadow:none;padding-bottom:12px;color:var(--ink)}
.fpane{display:none}.fpane.on{display:block}
.dcs{display:flex;flex-direction:column;gap:10px;margin-top:10px}
.dc{background:var(--paper);border:1px solid #0002;border-radius:2px;box-shadow:0 2px 0 #0001,0 6px 14px #0002}
.dr{display:flex;align-items:center;gap:12px;padding:12px 14px;cursor:pointer}
.gl{font-family:"Anton",Impact,sans-serif;font-size:30px;line-height:1;color:var(--g);width:52px;height:52px;display:flex;align-items:center;justify-content:center;border:3px double var(--g);border-radius:4px;transform:rotate(-7deg);opacity:.85;mix-blend-mode:multiply;flex:none;letter-spacing:.02em}
.dn{flex:1;min-width:0}.dn b{display:block;font-size:17px;font-family:"Anton",Impact,sans-serif;font-weight:400;letter-spacing:.04em}.dn span{display:block;font-family:"Special Elite",monospace;font-size:10.5px;color:var(--dim);margin-top:2px}
.ds{text-align:right;flex:none}.ds b{display:block;font-family:"Courier Prime",monospace;font-size:20px}.ds i{display:block;font-style:normal;font-family:"Special Elite",monospace;font-size:9px;letter-spacing:.16em;text-transform:uppercase;color:var(--dim)}
.tog{font-family:"Courier Prime",monospace;font-size:18px;color:var(--rail);width:16px;text-align:center}.dc.open .tog:before{content:"\\2013"}.dc.open .tog{font-size:0}.dc.open .tog:before{font-size:18px}
.dd{display:none;border-top:1px dashed #0003;padding:10px 14px 12px}.dc.open .dd{display:block}
.bw{display:flex;gap:18px;flex-wrap:wrap;font-size:12.5px;margin-bottom:8px}.bw span{display:flex;align-items:center;gap:6px}.bw i{font-style:normal;font-family:"Special Elite",monospace;font-size:9px;letter-spacing:.16em;text-transform:uppercase;color:var(--dim);margin-right:2px}
.pks{border-top:1px solid #0002}.pk{display:flex;align-items:center;gap:10px;padding:6px 0;border-bottom:1px solid #0000000c;font-size:12.5px}.pk .pn{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.pk .pn b{font-weight:bold}
.pk .pv{font-family:"Courier Prime",monospace;font-size:12px;width:62px;text-align:right}.pk .pv i,.pk .ps i{display:block;font-style:normal;font-size:8px;letter-spacing:.14em;text-transform:uppercase;color:var(--dim);font-weight:400}.pk .ps{font-family:"Courier Prime",monospace;font-weight:700;font-size:14px;width:72px;text-align:right}
.pill{font-family:"Courier Prime",monospace}
.claims .claim{border-bottom:1px solid #0002;position:relative}.claims .claim:last-child{border:0}.claims .claim .why{color:var(--ink);font-family:"Courier Prime",monospace;font-size:12px}.claims .claim .why .bid{color:var(--dim)}
.claims .biggrade{font-family:"Anton",Impact,sans-serif;font-weight:400;background:none!important;border:3px double currentColor;transform:rotate(-7deg);mix-blend-mode:multiply;opacity:.85;font-size:30px;width:50px;height:50px}
.claims .gP{color:#7a6242;border-style:dashed;border-width:2px;transform:none;opacity:.7}.claims .gA{color:#2E7D4F}.claims .gB{color:#1d3f8f}.claims .gC{color:#a06a12}.claims .gD{color:#b34a12}.claims .gF{color:#b3261e}.claims .gI{color:#1d3f8f;border-style:solid;border-width:2px;transform:none;opacity:1}
.claims .bigusd{font-family:"Anton",Impact,sans-serif;font-weight:400;color:var(--ink);font-size:26px}.claims .wof{font-family:"Special Elite",monospace;font-size:10px;color:var(--dim)}
.claims .strip{display:flex;flex-wrap:wrap;gap:4px;margin-top:5px}.claims .strip span{font-family:"Courier Prime",monospace;font-size:11px;padding:2px 6px;border-radius:2px;background:#0000000a;color:var(--dim)}.claims .strip span.st{background:#1d3f8f1a;color:var(--ink)}.claims .strip i{font-style:normal;font-size:8px;letter-spacing:.1em;text-transform:uppercase;margin-right:4px}
.glegend{font-family:"Special Elite",monospace;color:var(--dim)}.glegend .biggrade{font-family:"Anton",Impact,sans-serif;font-weight:400}
.kpi{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:8px 0 14px}.kpi span{background:var(--paper);border:1px solid #0002;padding:10px 10px 8px;box-shadow:0 2px 0 #0001}.kpi b{display:block;font-family:"Anton",Impact,sans-serif;font-weight:400;font-size:26px;line-height:1}.kpi i{display:block;font-style:normal;font-family:"Special Elite",monospace;font-size:9.5px;color:var(--dim);margin-top:4px;line-height:1.3}
.bal{text-align:right;flex:none;width:120px}.bal .trk{height:8px;background:#0000001a;border-radius:2px;overflow:hidden;margin-bottom:4px}.bal .trk i{display:block;height:100%;background:var(--blue)}.bal b{display:block;font-family:"Courier Prime",monospace;font-size:20px;line-height:1}.bal i{display:block;font-style:normal;font-family:"Special Elite",monospace;font-size:9px;letter-spacing:.16em;text-transform:uppercase;color:var(--dim)}
.book{width:100%;border-collapse:collapse;font-family:"Courier Prime",monospace;font-size:12.5px}.book th{font-family:"Special Elite",monospace;font-weight:400;font-size:9px;letter-spacing:.16em;text-transform:uppercase;color:var(--dim);text-align:right;padding:2px 6px;border-bottom:1px solid var(--ink)}.book th:nth-child(2){text-align:left}
.book td{padding:5px 6px;border-bottom:1px solid #0000001a;text-align:right;white-space:nowrap}.book td.w{color:var(--dim);font-size:10.5px;text-align:left}.book td.p{text-align:left;white-space:normal}.book td.p img{vertical-align:middle;margin-right:4px}.book td.d{color:var(--red)}.book td.b{font-weight:700}.book tr.dead td.p{color:var(--dim)}.book s{font-family:"Special Elite",monospace;font-size:10px;color:var(--red);text-decoration:none;border:1px solid var(--red);padding:0 4px;margin-left:4px}
.war{margin:8px 0 12px}.war .wh{display:flex;align-items:center;gap:8px;font-size:13px;margin-bottom:4px}.war .wh b{font-weight:700}.ladder div{grid-template-columns:90px 1fr;color:var(--dim)}.ladder i{background:#0000002a}.ladder .win i{background:var(--blue)}
@media(max-width:600px){.pk .pn{white-space:normal;overflow:visible;line-height:1.2}.pk .pn .pill{margin-left:4px}.pk .pv{width:46px}.pk .ps{width:52px}.ds i{display:none}.ds b{font-size:17px}.dn span{font-size:10px}.label:after{position:static;display:inline-block;margin:10px 0 0;transform:rotate(-4deg)}#doc{padding:22px 14px 40px;margin:60px auto 16px}.ftabs{padding:0 8px}.ftabs a{font-size:12px;padding:8px 6px 7px}.gl{font-size:24px;width:44px;height:44px}.kpi{grid-template-columns:repeat(2,1fr)}.bal{width:92px}}
</style>"""
    js = ('<script>document.addEventListener("click",function(e){var c=e.target.closest(".dc .dr");if(c){c.parentNode.classList.toggle("open");return}var t=e.target.closest(".ftabs a");if(!t)return;e.preventDefault();'
          'document.querySelectorAll(".ftabs a,.fpane").forEach(function(x){x.classList.remove("on")});t.classList.add("on");document.getElementById(t.getAttribute("href").slice(1)).classList.add("on");history.replaceState(null,"",t.getAttribute("href"))});'
          '(function(){var h=location.hash.slice(1);if(h&&document.getElementById(h)){document.querySelectorAll(".ftabs a,.fpane").forEach(function(x){x.classList.remove("on")});document.getElementById(h).classList.add("on");document.querySelector(".ftabs a[href=\\"#"+h+"\\"]").classList.add("on")}})();</script>')
    h = head.replace(f'The Mini Beer Minute - Week {W}', 'The Front Office').replace('<head>', '<head><meta name="robots" content="noindex">', 1).replace('</head>', css + '</head>', 1)
    tabs = ('<div class="ftabs"><a href="#draft" class="on"><small>I</small>The Draft</a><a href="#wire"><small>II</small>The Wire</a><a href="#faab"><small>III</small>FAAB</a></div>')
    draft_pane = ('<div class="fpane on" id="draft">' + eb('The Auction, Graded') + note(f'Room Dollars. Each position gets the pot this room actually spent on it at the auction, above the $1 minimums: {rates}. That pot is split among every NFL player above the position\'s starter line ({lines_}, from what the league actually starts; today that line sits at {ptlines}), drafted or not, with bigger shares the farther above the line he sits, on a curve fitted once to this room\'s own price ladder. A pick is credited only with points scored while on the drafter\'s roster, so production nobody drafted, or that somebody cut, takes its share and walks. Nobody can be worth more than the most the room paid at his position. Grades are on the curve against the room. Tap a card for every pick.', 'margin:2px 0 8px')
                  + f'<div class="dcs">{cards}</div>' + RULE + eb('Best Buys, League-Wide') + f'<div class="pks">{best5}</div>' + RULE + eb('Worst Buys, League-Wide') + f'<div class="pks">{worst5}</div>'
                  + RULE + note(f'Prices are the auction. Points count only while the player is on the roster that drafted him; once he is cut, his points belong to the Wire tab. Every position counts, and a defense or a kicker can only ever win a share of the few dollars the room put on defenses and kickers. Two honest reads worth knowing: a position leader can show a small loss when part of his position\'s pot has walked to players nobody drafted (this week ${AU["info"]["QB"]["leak_now"]:.0f} of the ${AU["info"]["QB"]["pot"]} quarterback pot went to quarterbacks nobody drafted), and a pick reads as $1 until his points clear the starter line, however much he cost.') + '</div>')
    wire_pane = ('<div class="fpane" id="wire">' + eb('The Wire, Graded') + note('Every winning waiver claim of the season, regraded every week the owner holds him. The three yardsticks are the same as the issue: the best free option at his position, the guy he cut, and his own starters, added up over every week he was started. A is 4 points, F and the bottle are 0. The GPA is the average. Tap an owner for every claim.', 'margin:2px 0 8px')
                 + '<div class="glegend">' + ''.join(f'<span><i class="biggrade g{g}">{"<b class=ib></b>" if g == "I" else g}</i>{t}</span>' for g, t in
                    [('A', 'Started, outscored the best free option'), ('B', 'Started, beat the guy you cut'), ('C', 'Benched, would have beaten a starter'), ('D', 'Scored, but not enough'), ('F', 'Benched, scored nothing'), ('I', 'Started, scored nothing. An Ice')]) + '</div>'
                 + f'<div class="dcs">{wcards}</div>' + RULE + eb('Money Left On The Table') + note('The gap between the winning bid and one dollar more than the next bid.', 'margin:2px 0 6px') + f'<div class="pks">{over_html}</div>'
                 + RULE + eb('Best Free Pickups') + note('Players added for nothing and started. Points the week they were started.', 'margin:2px 0 6px') + f'<div class="pks">{free_html}</div></div>')
    faab_pane = ('<div class="fpane" id="faab">' + eb('The Checkbook') + note(f'Every owner opened the season with ${BUD}. Tap an owner for the register: every debit and the running balance. Dead money is dollars spent on a player since cut.', 'margin:2px 0 8px')
                 + strip + f'<div class="dcs">{faab_cards}</div>' + RULE + eb('The Going Rate') + note('What a claim has cost by position, and what those claims have produced in a lineup.', 'margin:2px 0 6px') + f'<div class="pks">{rate_rows}</div>'
                 + RULE + eb('Bid Wars') + note('Every claim more than one owner bid on.', 'margin:2px 0 6px') + war_html + '</div>')
    body_ = (ICONS + tabs + f'<div class="label"><div class="crest">Blood, Sweat &amp; Mini Beers &middot; {CUR}</div><h1>The Front Office</h1>'
             f'<div class="sub">Personnel file. The auction, the wire and the checkbook.</div><div class="badge">THROUGH WEEK {W} &middot; UPDATES EVERY WEDNESDAY</div></div>'
             '<p class="tiny dim" style="text-align:center;margin:14px 0 0"><a href="index.html" style="color:#3d3123">&larr; Back to the front page</a></p>'
             + draft_pane + wire_pane + faab_pane + js)
    open(os.path.join(ROOT, 'site', 'frontoffice.html'), 'w').write(h + body_ + tail)
def ordinal_(n): return f'{n}{"th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")}'
if not PAST and not RB_ONLY: draft_page()

# ---------------- the Record Book, on its own page for the site ----------------
# Broadcast type and photo feeds on a light page. Three chapters behind real tabs, one on screen at a time.
# Try it without touching anything else:  MBM_RB=/some/scratch/records.html python3 build/gen3.py
os.makedirs(os.path.join(ROOT, 'site'), exist_ok=True)
RB_FONTS = 'https://fonts.googleapis.com/css2?family=Barlow+Condensed:ital,wght@0,600;0,700;0,800;1,600;1,700;1,800&family=Barlow:wght@400;600&display=swap'
def _bigsrc(n):
    f = os.path.join(IMG, 'feeds', f'{slug(n)}.jpg')      # the owner's full photo, cached there by build/hub.py
    return b64(f, 'image/jpeg') if os.path.exists(f) else OWNER_IMG.get(n)
RB_CSS = (open(os.path.join(HERE, 'recordbook.css')).read().replace('BOTTLE', photo('smirnoff-ice.png')) + OWNER_CSS
          + ''.join(f'.bp-{slug(n)}{{background-image:url({_bigsrc(n)}),url(fo/{slug(n)}.jpg)}}' for n in OWNERS if _bigsrc(n)))
RB_GROUPS = {
    'league': (('Single game', ('Highest score', 'Lowest score', 'Biggest win', 'Closest game', 'Most points in a loss', 'Fewest points in a win', 'Most points on the bench', 'Highest combined score', 'Lowest combined score')),
               ('Streaks', ('Longest win streak', 'Longest losing streak')),
               ('Seasons', ('Most points in a season', 'Highest average in a season', 'Best regular season', 'Worst regular season', 'Most points against in a season')),
               ('Careers', ('Most weeks as the top scorer', 'Most weeks as the low scorer', 'Most 150-point games'))),
    'ice': (('Marks', ('Most Ices in a season', 'Most Ices in one week', 'Longest Ice streak', 'Longest Ice drought', 'Lowest Ice ever')),
            ('Careers', ('Most Ices by one player', 'Most Ices in games they still won', 'Most weeks with two or more Ices', 'Most kicker Ices', 'Most defense Ices'))),
    'td': (('Weeks and seasons', ('Most touchdowns in a week', 'Most by one starter in a week', 'Most touchdowns in a season')),
           ('Careers', ('Most touchdowns, all time', 'Most 3-touchdown games by a starter', 'Most weeks with the most touchdowns', 'Most weeks with the most touchdowns left on the bench', 'Most times kicked to death', 'Most weeks with the fewest touchdowns', 'Most weeks without a touchdown'))),
}
def rb_bar(t, s=''): return f'<h2 class="bar"><b>{t}</b>' + (f'<span>{s}</span>' if s else '') + '</h2>'
def rb_plate(t, cls=''): return f'<span class="plate {cls}"><i>{t}</i></span>'
def rb_groups(kind, drawn):
    """The cards drawn for one chapter, under their group headings. A card no group names still shows, under More."""
    out = ''; left = [l for l in drawn]
    for title, labels in RB_GROUPS[kind]:
        got = [l for l in labels if l in left]
        if got: out += f'<h3 class="sub">{title}</h3><div class="recs">' + ''.join(REC_HTML[l] for l in got) + '</div>'
        left = [l for l in left if l not in got]
    if left: out += '<h3 class="sub">More</h3><div class="recs">' + ''.join(REC_HTML[l] for l in left) + '</div>'
    return out
# every card is drawn here, in chapter order, so we know which chapter each belongs to
_n0 = len(REC_LOG)
MR = more_records()
cards_league = (rec_from('Highest score', 'high', f'{R["high"]["pts"]:.2f}') + rec_from('Lowest score', 'low', f'{R["low"]["pts"]:.2f}') +
    rec_from('Biggest win', 'blowout', f'{R["blowout"]["margin"]:.2f}', vs(R['blowout'], 'over')) + rec_from('Closest game', 'closest', f'{R["closest"]["margin"]:.2f}', vs(R['closest'], 'over')) +
    rec_from('Most points in a loss', 'loss_high', f'{R["loss_high"]["pts"]:.2f}', vs(R['loss_high'], 'lost to')) + rec_from('Fewest points in a win', 'win_low', f'{R["win_low"]["pts"]:.2f}', vs(R['win_low'], 'beat')) +
    rec_from('Longest win streak', 'win_streak', f'{R["win_streak"]["n"]} games') + rec_from('Longest losing streak', 'lose_streak', f'{R["lose_streak"]["n"]} games') + rec_from('Most points on the bench', 'bench', f'{R["bench"]["bench"]:.2f}') +
    (rec_from('Most points in a season', 'season_pts', f'{R["season_pts"]["pts"]:.2f}') + rec_from('Best regular season', 'season_best', f'{R["season_best"]["w"]}-{R["season_best"]["l"]}') + rec_from('Worst regular season', 'season_worst', f'{R["season_worst"]["w"]}-{R["season_worst"]["l"]}') if 'season_pts' in R else ''))
_ice_labels = ('Lowest Ice ever', 'Most Ices by one player', 'Most Ices in games they still won', 'Most weeks with two or more Ices', 'Most kicker Ices', 'Most defense Ices')
_KIND[0] = 'ice'
cards_ice = ((rec_from('Most Ices in a season', 'ices_season', f'{R["ices_season"]["ices"]}') if 'ices_season' in R else '') + rec_from('Most Ices in one week', 'ices_week', f'{R["ices_week"]["ices"]}') +
    rec_from('Longest Ice streak', 'ice_streak', f'{R["ice_streak"]["n"]} weeks') + rec_from('Longest Ice drought', 'ice_drought', f'{R["ice_drought"]["n"]} weeks'))
_KIND[0] = 'td'
_n1 = len(REC_LOG)
EZ = endzone_records()
_all = [r[0] for r in REC_LOG[_n0:]]; _td = [r[0] for r in REC_LOG[_n1:]]
_icel = [l for l in _all if l not in _td and (l in _ice_labels or l in RB_GROUPS['ice'][0][1])]
_lg = [l for l in _all if l not in _td and l not in _icel]
n_new = sum(1 for l in _all if ' fresh' in REC_HTML[l][:40])

# chapter I
rb_jacket = '<div class="feeds">' + ''.join(f'<div class="feed"><span class="bp bp-{slug(h["champ"])}"></span><em class="tag">Champion</em><div class="fb">{rb_plate(h["champ"])}<b class="sc">{h["season"]}</b></div></div>' for h in hist) + '</div>'
rb_suit = '<div class="feeds lost">' + ''.join(f'<div class="feed"><span class="bp bp-{slug(h["last"])}"></span><em class="tag">{h["season"]}</em><div class="fb">{rb_plate(h["last"], "nv")}<b class="sc">{h["last_record"]}</b></div></div>' for h in hist) + '</div>'
rb_stand = ('<div class="st hd"><span></span><span>Owner</span><span>Record</span><span>Avg</span></div>' +
            ''.join(f'<div class="st"><span class="n">{i + 1}</span><span class="nm">{av(r["owner"], 22, "fc")}{r["owner"]}</span><span>{r["w"]}-{r["l"]}</span><span class="dimd">{r["avg"]:.1f}</span></div>' for i, r in enumerate(AT['standings'])))
def rb_cell(a, b):
    if a == b: return '<td class="x"></td>'
    w_, l_ = H.get(a, {}).get(b, [0, 0])
    return f'<td class="{"up" if w_ > l_ else "dn" if w_ < l_ else "ev"}{" s" if abs(w_ - l_) >= 3 else ""}">{w_}-{l_}</td>'
rb_h2h = ('<div class="pan"><div class="h2p"><div class="faces">' + ''.join(f'<button data-o="{o}" title="{o}" aria-label="{o}"><span class="av o-{slug(o)}"></span></button>' for o in horder) + '</div><div class="who"></div><div class="rows"></div></div>'
          '<table class="h2g"><tr><th></th>' + ''.join(f'<th title="{b}">{av(b, 22)}</th>' for b in horder) + '</tr>' +
          ''.join(f'<tr><th class="r">{av(a, 18)}{a}</th>' + ''.join(rb_cell(a, b) for b in horder) + '</tr>' for a in horder) + '</table>'
          '<p class="key"><i style="background:#f5c21b"></i>Wins<i style="background:#0b1d3f"></i>Losses</p></div>'
          '<script>window.H2H=' + json.dumps({'order': horder, 'h': {a: {b: H.get(a, {}).get(b, [0, 0]) for b in horder if b != a} for a in horder}, 'slug': {o: slug(o) for o in horder}}) + '</script>')
_AP = AT.get('allplay', []); _MD = AT.get('median', []); _was = {r['owner']: n for n, r in enumerate(AT['standings'])}
_ties = [r['owner'] for r in _AP if r['t']]
def _pct(v): return f'{v:.3f}'.lstrip('0')
rb_allplay = ('<p class="rn apn">Every week, every score against the other eleven. Luck is how many more games an owner has won than that rate says he should have.</p>'
              '<div class="st ap hd"><span></span><span>Owner</span><span>W</span><span>L</span><span>Pct</span><span>Luck</span></div>' +
              ''.join(f'<div class="st ap"><span class="n">{i + 1}</span><span class="nm">{av(r["owner"], 22, "fc")}{r["owner"]}</span><span>{r["w"]}</span><span>{r["l"]}</span><span class="dimd">{_pct(r["pct"])}</span><span class="dimd">{r["luck"]:+.1f}</span></div>' for i, r in enumerate(_AP)) +
              (f'<p class="rn apn ft">{", ".join(_ties[:-1]) + " and " + _ties[-1] if len(_ties) > 1 else _ties[0]} each have one tie, which counts as half a win.</p>' if _ties else ''))
def _mv(o, i):
    d = _was[o] - i
    return '<span class="dimd">&ndash;</span>' if d == 0 else f'<span>{"&#9650;" if d > 0 else "&#9660;"}{abs(d)}</span>'
rb_median = ('<p class="rn apn">Sleeper can add a second game every week against the league median: the top six scores win it, the bottom six lose it. This is every career record with that game played since 2023. Move is the change from the All Time standings above.</p>'
             '<div class="st md hd"><span></span><span>Owner</span><span>Median</span><span>Record</span><span>Move</span></div>' +
             ''.join(f'<div class="st md"><span class="n">{i + 1}</span><span class="nm">{av(r["owner"], 22, "fc")}{r["owner"]}</span><span class="dimd">{r["mw"]}-{r["ml"]}</span><span>{r["w"]}-{r["l"]}</span>{_mv(r["owner"], i)}</div>' for i, r in enumerate(_MD)))
ch1 = (rb_bar('The Jacket', 'League champions') + rb_jacket + rb_bar('The Jumpsuit', 'Last place caddies') + rb_suit + rb_bar('All Time', f'Regular season, {AT["seasons"][0]} to now') + rb_stand +
       (rb_bar('All-Play', 'If everybody played everybody') + rb_allplay if _AP else '') + (rb_bar('With A Median', 'Two games a week') + rb_median if _MD else '') +
       rb_bar('Who Owns Whom', 'Tap a face') + rb_h2h + rb_bar('Scoring Records', 'Tap one for the box score') + rb_groups('league', _lg))

# chapter II: every Ice gets a number, the league's first is No. 1. A photo fills its slot; no photo leaves the slot open.
_ices = all_ices(); _chron = sorted(_ices, key=lambda x: (int(x[0]), x[1], x[2])); _no = {x: i + 1 for i, x in enumerate(_chron)}
_TILT = [-2, 1.5, -1, 2, -1.5, 1, -2, 1.5]
def rb_slot(x, k):
    sn, w, o, pid, player, pos, pts = x; src = wall_photo(sn, w, o, player, pid)
    capt = f'<b>{o}</b><span>{"Empty slot" if player == "0" else player}, {pts:.1f}<br>Week {w}</span>'
    if src: return f'<div class="stk" style="--t:{_TILT[k % 8]}deg"><div class="pp"><img src="{src}" alt=""><i class="no">{_no[x]}</i></div>{capt}</div>'
    return f'<div class="stk mt"><div class="pp"><u>{_no[x]}</u>owed</div>{capt}</div>'
def rb_wall():
    out = ''
    for sn in sorted({x[0] for x in _ices}, reverse=True):
        rows = [x for x in _ices if x[0] == sn]; have = sum(1 for x in rows if wall_photo(x[0], x[1], x[2], x[4], x[3])); owed = len(rows) - have
        grid = '<div class="wall">' + ''.join(rb_slot(x, i) for i, x in enumerate(rows)) + '</div>'
        if sn == str(CUR): out += rb_bar(f'The Wall, {sn}', f'{len(rows)} Ices, {have} with proof') + grid
        else: out += f'<details class="owed"><summary>{sn} <i>{len(rows)} Ices, {"no photos" if have == 0 else str(have) + " of the photos"} on file</i></summary>{grid}</details>'
        if sn == str(CUR) and len({x[0] for x in _ices}) > 1: out += rb_bar('Earlier Seasons', 'Nobody has sent these photos in yet')
    return out
_POSN = {'QB': 'Quarterbacks', 'RB': 'Running backs', 'WR': 'Receivers', 'TE': 'Tight ends', 'K': 'Kickers', 'DEF': 'Defenses'}
rb_ledger = (''.join(f'<div class="lg3"><span class="nm">{av(n, 22, "fc")}{n}</span>{bottles(AT["ices"].get(n, 0))}<em>{AT["ices"].get(n, 0)}</em></div>' for n in lo) +
             f'<div class="lg3 tot"><span class="nm">League</span><span></span><em>{sum(AT["ices"].values())}</em></div>')
rb_bypos = ''.join(f'<div class="lg3"><span class="nm">{_POSN[p]}</span>{bottles(AT["ices_by_pos"].get(p, 0))}<em>{AT["ices_by_pos"].get(p, 0)}</em></div>' for p in sorted(POS, key=lambda p: -AT['ices_by_pos'].get(p, 0)) if AT['ices_by_pos'].get(p))
rb_teams = '<div class="teams">' + ''.join(f'<div class="tm">{hs(t, "DEF", 36)}{n}<i>{t}</i></div>' for t, n in sorted(AT['ices_by_team'].items(), key=lambda kv: (-kv[1], kv[0])) if t not in ('FA', 'None')) + '</div>'
ch2 = (rb_bar('Ice Records', 'Zero or below and you drink') + rb_groups('ice', _icel) + rb_wall() + rb_bar('The All-Time Ledger') + rb_ledger + rb_bar('By Position') + rb_bypos + rb_bar('By NFL Team') + rb_teams)

# chapter III
ch3 = ''
if EZ:
    ch3 = (rb_bar('Touchdown Records', f'Every touchdown by a starter since {EZ["first"]}') + rb_groups('td', _td) +
           ((rb_bar('This Season', 'Where the touchdowns came from') + EZ['season_block']) if EZ['season_block'] else '') + rb_bar('All-Time Touchdowns') + EZ['ledger'])
RB_JS = """<script>(function(){
var tabs=[].slice.call(document.querySelectorAll('.tabs a')),ch=[].slice.call(document.querySelectorAll('.ch'));
function show(id){ch.forEach(function(c){c.hidden=c.id!==id});tabs.forEach(function(a){a.classList.toggle('on',a.dataset.t===id)})}
function want(){var h=(location.search.match(/t=(\\w+)/)||[])[1]||location.hash.slice(1);return ch.some(function(c){return c.id===h})?h:ch[0].id}
show(want());window.addEventListener('hashchange',function(){show(want())});
tabs.forEach(function(a){a.addEventListener('click',function(e){e.preventDefault();show(a.dataset.t);history.replaceState(null,'','#'+a.dataset.t);var t=document.querySelector('.tabs');if(t.getBoundingClientRect().top<=0)window.scrollTo(0,t.offsetTop)})});
document.addEventListener('click',function(e){var r=e.target.closest('.rec.has');if(r)r.classList.toggle('open')});
var H=window.H2H;if(H){var pick=document.querySelector('.h2p .faces'),out=document.querySelector('.h2p .rows');
function draw(o){[].forEach.call(pick.children,function(b){b.classList.toggle('on',b.dataset.o===o)});
var rows=H.order.filter(function(x){return x!==o}).map(function(x){var r=(H.h[o]||{})[x]||[0,0];return {x:x,w:r[0],l:r[1]}}).sort(function(a,b){return (b.w-b.l)-(a.w-a.l)||b.w-a.w});
out.innerHTML=rows.map(function(r){var n=r.w+r.l||1,c=r.w>r.l?'up':r.w<r.l?'dn':'ev';return '<div class="h2r '+c+'"><span class="av o-'+H.slug[r.x]+'"></span><b>'+r.x+'</b><span class="bar"><i style="width:'+(100*r.w/n)+'%"></i></span><em>'+r.w+'-'+r.l+'</em></div>'}).join('');
var tw=rows.reduce(function(s,r){return s+r.w},0),tl=rows.reduce(function(s,r){return s+r.l},0);document.querySelector('.h2p .who').textContent=o+' against the league, '+tw+'-'+tl}
[].forEach.call(pick.children,function(b){b.addEventListener('click',function(){draw(b.dataset.o)})});draw(H.order[0])}
})();</script>"""
_tabs = [('chI', 'The League', ch1), ('chII', 'The Ice Book', ch2)] + ([('chIII', 'The End Zone', ch3)] if ch3 else [])
rb_page = ('<!DOCTYPE html><html><head><meta name="robots" content="noindex"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><title>The Record Book</title>'
           f'<link rel="stylesheet" href="{RB_FONTS}"><style>*{{box-sizing:border-box}}html{{-webkit-text-size-adjust:100%}}[hidden]{{display:none!important}}{RB_CSS}</style></head><body class="C D"><div class="pg">'
           f'<header class="mast"><span class="pl">Blood, Sweat &amp; Mini Beers</span><h1>Record Book</h1><span class="wk">Thru Week {W}, {CUR}</span></header>'
           f'<div class="strip"><span><b>{len(AT["seasons"])}</b>Seasons</span><span><b>{len(_all)}</b>Records</span><span><b>{n_new}</b>New in {CUR}</span><span><b>{sum(AT["ices"].values())}</b>Ices</span></div>'
           '<nav class="tabs">' + ''.join(f'<a data-t="{i}" href="#{i}">{t}</a>' for i, t, _ in _tabs) + '</nav>' +
           ''.join(f'<section class="ch" id="{i}"{"" if n == 0 else " hidden"}>{b_}</section>' for n, (i, t, b_) in enumerate(_tabs)) +
           '<a class="back" href="index.html">Back to the front page</a>'
           '<p class="foot">Every score, record and lineup here comes straight from Sleeper. Any starter who finishes at zero or below is an Ice, kickers and defenses included. Passing touchdowns count for the quarterback.</p></div>' + RB_JS + '</body></html>')
if RB_ONLY: open(RB_ONLY, 'w').write(rb_page); print('record book written:', RB_ONLY, len(rb_page) // 1024, 'KB', '|', len(_lg), len(_icel), len(_td), 'records |', n_new, 'new | em dashes', rb_page.count(chr(0x2014))); raise SystemExit
if not PAST: open(os.environ.get('MBM_RB_SRC') or os.path.join(ROOT, 'data', 'records_src.html'), 'w').write(rb_page)   # read by build/office.py for the Records tab; site/records.html is only a redirect (site.py)
if not PAST: exec(open(os.path.join(HERE, 'owners.py')).read())   # the owner trading cards
print(f'{out}: {len(html) // 1024} KB | div balance {html.count("<div") - html.count("</div>")} | em dashes {body.count(chr(0x2014))} | headshots {sum(1 for v in _hs.values() if v)}/{len(_hs)}')
