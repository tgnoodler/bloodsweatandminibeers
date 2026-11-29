#!/usr/bin/env python3
"""Assemble the league site: one folder, one link.

site/
  index.html      the front page: Sunday's wall of fights, the latest issue, the wall of shame, the back bar
  sunday.html     the live hub (build/hub.py), with wire.json beside it
  issues/NNN.html every issue, plus its PDF when one exists
  radar.html      the current Ice Radar (the scheduled task copies it here every 5 minutes)
  records.html    written by gen3.py from the newsletter's archive section

Run after gen3.py. Safe to run any time; it only copies and writes.
"""
import sys, json, os, re, shutil, glob, datetime, base64

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
SITE = os.environ.get('MBM_SITE') or os.path.join(ROOT, 'site'); ISS = os.path.join(ROOT, 'issues'); IMG = os.path.join(HERE, 'photos')
os.makedirs(os.path.join(SITE, 'issues'), exist_ok=True)
S = json.load(open(os.environ.get('MBM_SEASON') or os.path.join(ROOT, 'data', 'season.json')))   # MBM_SEASON: the week-end build's own copy
try: RS = json.load(open(os.path.join(ROOT, 'data', 'radar_status.json')))
except Exception: RS = {}
NOINDEX = '<meta name="robots" content="noindex">'
def noindex(html):
    html = re.sub(r'<button id="pdfbtn".*?</button>\s*(<div id="pdfstatus">.*?</div>)?', '', html, flags=re.S)
    html = re.sub(r'<script src="[^"]*html2pdf[^"]*"></script>', '', html)
    return html.replace('<head>', '<head>' + NOINDEX, 1) if '<head>' in html and NOINDEX not in html else html
def grab(html, pat, default=''):
    m = re.search(pat, html); return m.group(1).strip() if m else default

# ---- the draft special was filed from a casino; it wears the house's colors ----
CASINO_CSS = """<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Limelight&display=swap"><style>
:root{--deep:#07301a;--felt:#0d5a30;--rail:#d4af37;--chalk:#f7f1e1;--dim:#a9c4ad;--hot:#c8102e;--cool:#d4af37;--edge:#1c6e3c;--ice:#f7f1e1}
body{background:#07301a;background-image:radial-gradient(1200px 600px at 50% -100px,#12723c,#07301a 70%),repeating-linear-gradient(45deg,#ffffff06 0 2px,#0000 2px 14px),repeating-linear-gradient(-45deg,#ffffff06 0 2px,#0000 2px 14px)}
.wrap{padding-top:28px}
.label{background:#0a0a0a;border:3px double var(--rail);border-radius:14px;box-shadow:0 0 0 6px #0a0a0a,0 0 0 8px var(--rail),0 0 40px #d4af3766,0 20px 50px #000c;position:relative;padding:34px 18px 26px}
.label:before{content:"";position:absolute;inset:8px;border-radius:9px;background-image:radial-gradient(circle,#ffe9a3 0 2.2px,#0000 3px);background-size:22px 22px;background-position:0 0;-webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask-composite:exclude;padding:6px;pointer-events:none;animation:bulbs 1.2s steps(2) infinite}
@keyframes bulbs{0%{opacity:1}50%{opacity:.55}100%{opacity:1}}
.label h1{font-family:"Limelight","Fraunces",Georgia,serif;font-weight:normal;font-size:40px;color:var(--rail);text-shadow:0 0 18px #d4af3799,0 2px 0 #7a5a10;letter-spacing:.02em}
.label .crest{color:#ffe9a3;letter-spacing:.34em}.label .sub{color:#e6d7a8;font-style:italic}
.badge{background:var(--hot);color:#fff;border:2px dashed #ffe9a3;box-shadow:0 0 0 3px var(--hot)}
.eyebrow{color:var(--rail);border-bottom:1px solid #d4af3766;padding-bottom:3px}
.rule span{font-size:14px;color:var(--rail);opacity:1}.rule span:before{content:"\\2660 \\2665 \\2666 \\2663";color:var(--rail);letter-spacing:.3em}.rule span{font-size:0}.rule span:before{font-size:13px}
.cap-div span{background:radial-gradient(circle at 50% 20%,#c8102e,#7a0a1c);border:2px dashed var(--rail);box-shadow:0 0 0 3px #0a0a0a,0 0 0 5px var(--rail),0 6px 16px #000a;color:#fff}
.btn{background:var(--rail);color:#0a0a0a;border-color:var(--rail)}
.stake,.dossier,.callout,.trade,.vote{border-color:#d4af3755;background:#0a2c17aa}
.chip{background:var(--rail)!important;color:#0a0a0a!important;border:1px solid #ffe9a3}.chip[style*="#C8102E"]{background:var(--hot)!important;color:#fff!important;border-color:#ff8a8a}.chip[style*="#8FB0BD"]{background:#1c6e3c!important;color:#e6d7a8!important;border-color:#2f9a58}
.bar i,.bars i{background:var(--rail)}
.alert{border-color:var(--hot)}
table th{color:var(--rail)}td{border-bottom-color:#1c6e3c}
.mono{color:#ffe9a3}
</style>"""
MAP_PTS = [('Tanner', 12, 92, 0), ('Sko', 29, 88, 0), ('PJ', 28, 80, 0), ('Ian', 38, 85, 0), ('Hayden', 43, 93, 0), ('Craig', 45, 95, 0), ('John T', 40, 74, 0), ('Ethan', 48, 72, 0), ('Will', 52, 70, 0), ('Pelan', 47, 68, 0), ('Brad', 42, 60, 1), ('Ty', 44, 48, 1)]
def casino_map():
    W_, H_, L, R, T, B = 640, 400, 54, 16, 16, 44
    def X(v): return L + (v / 60) * (W_ - L - R)
    def Y(v): return T + (1 - (v - 40) / 60) * (H_ - T - B)
    g = ''.join(f'<line x1="{X(v):.0f}" y1="{T}" x2="{X(v):.0f}" y2="{H_ - B}" stroke="#d4af3722"/><text x="{X(v):.0f}" y="{H_ - B + 16}" fill="#d4af37" font-size="10" text-anchor="middle" font-family="Verdana">{v}</text>' for v in range(0, 61, 10))
    g += ''.join(f'<line x1="{L}" y1="{Y(v):.0f}" x2="{W_ - R}" y2="{Y(v):.0f}" stroke="#d4af3722"/><text x="{L - 8}" y="{Y(v) + 4:.0f}" fill="#d4af37" font-size="10" text-anchor="end" font-family="Verdana">{v}</text>' for v in range(40, 101, 10))
    q = f'<line x1="{X(40):.0f}" y1="{T}" x2="{X(40):.0f}" y2="{H_ - B}" stroke="#d4af37" stroke-width="1.5" stroke-dasharray="4 4"/><line x1="{L}" y1="{Y(70):.0f}" x2="{W_ - R}" y2="{Y(70):.0f}" stroke="#d4af37" stroke-width="1.5" stroke-dasharray="4 4"/>'
    q += f'<rect x="{X(40):.0f}" y="{Y(70):.0f}" width="{W_ - R - X(40):.0f}" height="{H_ - B - Y(70):.0f}" fill="#c8102e18"/>'
    pts = ''.join(f'<circle cx="{X(x):.0f}" cy="{Y(y):.0f}" r="7" fill="{"#c8102e" if bad else "#d4af37"}" stroke="#0a0a0a" stroke-width="2"/><text x="{X(x):.0f}" y="{Y(y) - 12:.0f}" fill="#f7f1e1" font-size="11.5" font-weight="bold" text-anchor="middle" font-family="Verdana">{n}</text>' for n, x, y, bad in MAP_PTS)
    ax = f'<text x="{(L + W_ - R) / 2:.0f}" y="{H_ - 8}" fill="#e6d7a8" font-size="10" text-anchor="middle" font-family="Verdana" letter-spacing="2">FLOOR (WORST CASE) &#8594;</text><text transform="translate(14 {(T + H_ - B) / 2:.0f}) rotate(-90)" fill="#e6d7a8" font-size="10" text-anchor="middle" font-family="Verdana" letter-spacing="2">CEILING (BEST CASE)</text>'
    return f'<svg class="wide" viewBox="0 0 {W_} {H_}" style="width:100%;height:auto;display:block;background:#0a2c17;border:2px solid #d4af37;border-radius:8px">{g}{q}{pts}{ax}</svg>'
def casino(html):
    if '<title>' not in html[:4000]: html = html.replace('<head>', '<head><title>The Mini Beer Minute - Post-Draft Special</title>', 1)
    html = re.sub(r'(The Map: Ceiling vs\. Floor</div>\s*<p class="tiny dim">[^<]*</p>\s*)<img class="wide" src="data:image/[^"]+"[^>]*>', lambda m: m.group(1) + casino_map(), html, flags=re.S)
    html = re.sub(r'<div class="rule"><span>[^<]*</span></div>\s*<div class="noexport">\s*<div style="display:flex;align-items:center;gap:10px">\s*<div class="eyebrow" style="margin:0">The Weekly Desk</div>.*?</div>\s*</div>\s*<div id="archive">.*?</div>', '', html, flags=re.S)
    html = re.sub(r'<div class="noexport">\s*<div style="display:flex;align-items:center;gap:10px">\s*<div class="eyebrow" style="margin:0">The Weekly Desk</div>.*?</div>\s*</div>', '', html, flags=re.S)
    html = re.sub(r'<div id="archive">.*?</div>', '', html, flags=re.S)
    return html.replace('</head>', CASINO_CSS + '</head>', 1)

# ---- issues: every issue-NNN-*.html that is a real issue (not a draft, rethink or preview) ----
issues = []
for f in sorted(glob.glob(os.path.join(ISS, 'issue-*.html'))):
    base = os.path.basename(f)
    if any(x in base for x in ('draft.html', 'rethink', 'scoreboard', 'preview')) and 'draft-special' not in base: continue
    n = base.split('-')[1]
    html = open(f).read()
    badge = re.sub(r'&middot;|·', '·', grab(html, r'class="badge">([^<]*)'))
    sub = grab(html, r'class="sub">([^<]*)')
    head_line = grab(html, r'class="headline">[^<]*</div>\s*<h2[^>]*>([^<]*)') or grab(html, r'<h2[^>]*>([^<]*)')
    wk = grab(html, r'<title>[^<]*Week (\d+)')
    label = f'Week {wk}' if wk else 'Post-Draft Special'
    out_html = noindex(html)
    if n == '001': out_html = casino(out_html)
    open(os.path.join(SITE, 'issues', f'{n}.html'), 'w').write(out_html)
    hl = grab(html, r'The Headline</div><h2[^>]*>([^<]*)</h2>') or grab(html, r'<h2[^>]*>([^<]*)</h2>') or label
    mm = re.search(r'The Headline</div><h2[^>]*>[^<]*</h2><div[^>]*>(?:<img src="(data:[^"]+)"|<span class="av (o-[a-z-]+)")', html)
    pic = ''
    if mm and mm.group(1): pic = mm.group(1)
    elif mm and mm.group(2): pic = 'OWNER:' + mm.group(2).replace('o-', '').replace('-', ' ').title()
    else:
        m2 = re.search(r'<img[^>]*src="(data:image/[^"]+)"', html); pic = m2.group(1) if m2 else ''
    issues.append({'n': n, 'label': label, 'sub': sub, 'headline': hl, 'badge': badge, 'week': int(wk) if wk else 0, 'pic': pic})
issues.sort(key=lambda i: i['n'])
latest = issues[-1] if issues else None

# ---- radar: the newest week's page ----
radars = sorted(glob.glob(os.path.join(ISS, 'iceradar-week*.html')), key=lambda f: int(re.findall(r'week(\d+)', f)[0]))
if radars: open(os.path.join(SITE, 'radar.html'), 'w').write(noindex(open(radars[-1]).read()))

# ---- the End Zone page is retired (2026-11-15). Touchdowns live on Sunday and the records are a Record Book chapter, so the old
# address just sends people on. build/endzone.py still runs every two minutes: Sunday and the Record Book read its logs.
open(os.path.join(SITE, 'endzone.html'), 'w').write(
    '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex"><meta name="viewport" content="width=device-width, initial-scale=1">'
    '<title>The End Zone has moved</title><meta http-equiv="refresh" content="0; url=scoreboard.html"><script>location.replace("scoreboard.html")</script>'
    '<style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#03050b;color:#f3f5f8;font:17px/1.5 system-ui,sans-serif;text-align:center;padding:24px}a{color:#ffd400}</style></head>'
    '<body><p>Touchdowns are on the <a href="scoreboard.html">Scoreboard</a> now. The touchdown records are in the <a href="office.html#chIII">Record Book</a>.</p></body></html>')
# ---- the old Front Office page is retired (2026-11-16): build/office.py writes office.html, which also holds the owners, the Record Book
# and the Rule Book. gen3.py still writes the old page on issue day, so this puts the redirect back each time the site is assembled.
open(os.path.join(SITE, 'records.html'), 'w').write(
    '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex"><meta name="viewport" content="width=device-width, initial-scale=1">'
    '<title>The Record Book has moved</title><meta http-equiv="refresh" content="0; url=office.html#records"><script>location.replace("office.html"+(location.hash||"#records"))</script>'
    '<style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#0b1d3f;color:#f3f5f8;font:17px/1.5 system-ui,sans-serif;text-align:center;padding:24px}a{color:#ffd400}</style></head>'
    '<body><p>The Record Book is in the <a href="office.html#records">Front Office</a> now.</p></body></html>')
open(os.path.join(SITE, 'frontoffice.html'), 'w').write(
    '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex"><meta name="viewport" content="width=device-width, initial-scale=1">'
    '<title>The Front Office has moved</title><meta http-equiv="refresh" content="0; url=office.html"><script>location.replace("office.html"+location.hash)</script>'
    '<style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#0b1d3f;color:#f3f5f8;font:17px/1.5 system-ui,sans-serif;text-align:center;padding:24px}a{color:#ffd400}</style></head>'
    '<body><p>The Front Office is <a href="office.html">here</a> now.</p></body></html>')
try: EZ = json.load(open(os.path.join(ROOT, 'data', 'endzone_status.json')))
except Exception: EZ = {}

# ---- Sunday: since 2026-11-29 the cloud build owns sunday.html (a redirect to scoreboard.html) and the Rundown, so nothing is written here ----
sun = [] and sorted(glob.glob(os.path.join(ISS, 'sunday-week*.html')), key=lambda f: int(re.findall(r'week(\d+)', f)[0]))
if sun:
    open(os.path.join(SITE, 'sunday.html'), 'w').write(noindex(open(sun[-1]).read()))
    _wire = os.path.join(ROOT, 'data', 'wire_wk' + re.findall(r'week(\d+)', sun[-1])[0] + '.json')
    if os.path.exists(_wire): shutil.copy(_wire, os.path.join(SITE, 'wire.json'))

# ---- the front page ----
W = S['league']['last_scored_week']; NXT = S['league']['current_week']; season = S['league']['season']
AT = S['alltime']; hist = sorted(S['history'], key=lambda h: h['season'])
champ = hist[-1] if hist else None
leader = S['standings'][0]
ices = S['ice_tally']; ice_lead = max(ices.items(), key=lambda kv: kv[1]['total']) if ices else None
life = sorted(AT['ices'].items(), key=lambda kv: -kv[1])
try: DS = json.load(open(os.path.join(ROOT, 'data', 'draft_status.json')))
except Exception: DS = {}
def owner_img(n):
    f = os.path.join(IMG, f'owner-{n.lower().replace(" ", "-")}.jpg')
    return 'data:image/jpeg;base64,' + base64.b64encode(open(f, 'rb').read()).decode() if os.path.exists(f) else ''
def face(n, s=28): return f'<img class="face" src="{owner_img(n)}" alt="" style="width:{s}px;height:{s}px">'
def b64f(name, mime):
    f = os.path.join(IMG, name); return f'data:{mime};base64,' + base64.b64encode(open(f, 'rb').read()).decode() if os.path.exists(f) else ''
BOTTLE = b64f('smirnoff-ice.png', 'image/png')

# the latest issue's headline and lead photo, lifted from the page itself
def _dims(uri):
    """Width and height of a data: image, so a tight headshot can be shown as a portrait instead of a strip across the eyes."""
    try:
        import base64
        data = base64.b64decode(uri.split(',', 1)[1])
        if data[:8] == b'\x89PNG\r\n\x1a\n': return int.from_bytes(data[16:20], 'big'), int.from_bytes(data[20:24], 'big')
        i = 2
        while i < len(data) and data[i] == 0xFF:
            mk = data[i + 1]
            if mk in (0xC0, 0xC1, 0xC2): return int.from_bytes(data[i + 7:i + 9], 'big'), int.from_bytes(data[i + 5:i + 7], 'big')
            i += 2 + int.from_bytes(data[i + 2:i + 4], 'big')
    except Exception: pass
    return None
def pic_tag(i, cls='lead', shelf=False):
    if not i['pic']: return ''
    if i['pic'].startswith('OWNER:'):
        src = owner_img(i['pic'][6:]); return f'<img class="{cls} round" src="{src}" alt="">' if src else ''
    d = _dims(i['pic'])
    if shelf and d and d[1] > d[0] * 1.1 and d[0] < 700:   # a tight headshot: fill the card and land the crop on the eyes
        return f'<img class="{cls} eyes" src="{i["pic"]}" alt="">'
    return f'<img class="{cls}" src="{i["pic"]}" alt="">'
headline = latest['headline']; lead_pic = pic_tag(latest)

# radar status line
if RS.get('live'):
    if RS.get('in_play'):
        bits = []
        if RS.get('witching'): bits.append('Witching hour')
        if RS.get('warnings'): bits.append(f'{RS["warnings"]} warning{"s" if RS["warnings"] != 1 else ""}')
        bits.append(f'{RS.get("confirmed", 0)} Ice{"s" if RS.get("confirmed", 0) != 1 else ""} confirmed')
        rline = ' &middot; '.join(bits); rtag = 'LIVE'
    else:
        nx = (RS.get('next') or '').replace('in the ', '').replace('on ', '')
        rline = f'{RS.get("confirmed", 0)} confirmed so far &middot; next window {nx}'; rtag = 'BETWEEN WINDOWS'
else:
    nx = (RS.get('next') or '').replace('in the ', '').replace('on ', '')
    rline = f'Next kickoff {nx}, {RS["next_when"]}' if RS.get('next_when') else 'Back on Sunday at 1:00 Eastern'; rtag = 'OFF'
if EZ.get('in_play'): ezline = f'{EZ.get("week_tds", 0)} so far this week &middot; {EZ.get("leader")} leads with {EZ.get("leader_tds")}'
elif EZ.get('season_leader'): ezline = f'{EZ.get("season_tds", 0)} this season &middot; {EZ["season_leader"]} leads with {EZ["season_leader_tds"]}'
else: ezline = 'Every touchdown by a league starter, as it happens.'
_wr = DS.get('wire') or {}
dline = ((f'Draft: {DS["top"]} holds the A, {DS["bottom"]} the F. ' if DS.get('top') else '') + (f'Wire: {_wr["top"]} tops the GPA.' if _wr.get('top') else '')) or 'The auction, the wire and the budget, graded.'
LIVE_ANY = RS.get('in_play') or EZ.get('in_play')
_lw = S['weeks'][-1]; hs_o = max(_lw['teams'], key=lambda o: _lw['teams'][o]['pts']); hs_pf = _lw['teams'][hs_o]['pts']; hs_wk = _lw['week']
CROWN = '<svg viewBox="0 0 40 40"><path d="M6 30h28l2-16-8 6-8-12-8 12-8-6z" fill="#F2C14E"/><path d="M6 30h28v4H6z" fill="#c9a24a"/><circle cx="12" cy="24" r="1.6" fill="#B3261E"/><circle cx="20" cy="22" r="1.6" fill="#B3261E"/><circle cx="28" cy="24" r="1.6" fill="#B3261E"/></svg>'
FLAME = '<svg viewBox="0 0 40 40"><path d="M20 4c2 8 10 10 10 20a10 10 0 0 1-20 0c0-5 3-7 4-11 2 3 3 5 3 7 3-3 3-10 3-16z" fill="#C8102E"/><path d="M20 20c1 4 5 5 5 9a5 5 0 0 1-10 0c0-3 2-4 3-7 1 1 2 2 2 3z" fill="#F2C14E"/></svg>'

spines = ''.join(
    f'<a class="btlc" href="issues/{i["n"]}.html"><span class="neck"></span><span class="tag">No. {i["n"]}</span><div class="sp">{pic_tag(i, "lead", shelf=True)}</div><div class="st"><span class="sn">{i["label"]}</span><span class="sw">{i["headline"]}</span></div></a>'
    for i in reversed(issues[:-1])) if len(issues) > 1 else ''

# ---- the wall of shame: every Ice of the season, as a polaroid behind the bar ----
def ice_photo(owner, player, pid, week):
    try:
        ns = {}; exec(open(os.path.join(ROOT, 'data', 'editorial', f'editorial_wk{week}.py')).read(), ns); PH = ns.get('PHOTOS', {})
    except Exception: PH = {}
    for (o, key), fn in PH.items():
        if o == owner and (key == pid or key.lower() in player.lower()):
            f = os.path.join(IMG, fn)
            if not os.path.exists(f): return ''
            if fn.endswith('.b64'): return open(f).read().strip()
            return b64f(fn, 'image/png' if fn.endswith('.png') else 'image/jpeg')
    return ''
_ices = [(wk['week'], i) for wk in S['weeks'] for i in wk['ices']]
_tilt = [-3, 2, -1.5, 3, -2, 1, -2.5, 2.5]
polaroids = ''
for k, (wk, i) in enumerate(_ices):
    src = ice_photo(i['owner'], i['player'], i['id'], wk)
    pic = f'<img src="{src}" alt="">' if src else f'<div class="pend"><img src="{BOTTLE}" alt=""><span>photo<br>pending</span></div>'
    polaroids += (f'<div class="pol" style="--t:{_tilt[k % len(_tilt)]}deg"><i class="pin"></i><div class="pp">{pic}</div>'
                  f'<div class="pc"><b>{i["owner"]}</b><span>{i["player"]} &middot; Wk {wk}</span></div></div>')
wall = f'<div class="sec">Wall of shame</div><div class="wall">{polaroids}</div><p class="chalkline"><a href="office.html#chII">Every Ice since 2023 is on the wall in the Record Book &rarr;</a></p>' if polaroids else ''

# ---- last call: the next kickoff, counting down in chalk ----
_live = bool(RS.get('live') or EZ.get('in_play'))
if _live: lastcall = '<div class="lastcall neon">Games on now &middot; the Radar and the End Zone are live</div>'
elif RS.get('next_ms'): lastcall = f'<div class="lastcall">Last call before kickoff {RS.get("next", "")} &middot; <b data-kick="{RS["next_ms"]}">--</b></div>'
else: lastcall = ''

# ---- Sunday on the front page: the game windows and the wall of fights, live. The full show is sunday.html ----
sys.path.insert(0, HERE)
import importlib; _hub = importlib.import_module('hub')
liveboard = _hub.render('home', '') + '<p class="chalkline tklinks"><a href="scoreboard.html">Open the Scoreboard</a><a href="radar.html">The Ice Radar</a></p>'
KICK_JS = '<script>(function(){var b=document.querySelector("[data-kick]");if(!b)return;function t(){var l=+b.dataset.kick-Date.now();if(l<=0){b.textContent="kickoff";return}var s=Math.floor(l/1000),d=Math.floor(s/86400),h=Math.floor(s%86400/3600),m=Math.floor(s%3600/60);b.textContent=(d?d+"d ":"")+h+"h "+m+"m"}t();setInterval(t,30000)})();</script>'

def chalk_icon(name):
    svg = open(os.path.join(HERE, 'icons', f'{name}.svg')).read()
    svg = svg[svg.index('<svg'):]
    svg = re.sub(r'\s(width|height|class)="[^"]*"', '', svg, count=3)
    return svg.replace('<svg', '<svg width="72" height="72" stroke="#ece7da" stroke-width="1.6"', 1)
RADAR_DISC = '<svg viewBox="0 0 80 80"><circle cx="40" cy="40" r="38" fill="#0B1F2E"/><circle cx="40" cy="40" r="38" fill="none" stroke="#5FA8D3" stroke-width="1.5"/><circle cx="40" cy="40" r="26" fill="none" stroke="#5FA8D355"/><circle cx="40" cy="40" r="13" fill="none" stroke="#5FA8D355"/><path d="M40 2v76M2 40h76" stroke="#5FA8D333"/><circle cx="31" cy="46" r="3.2" fill="#1B4F72" stroke="#fff"/><circle cx="52" cy="30" r="3.2" fill="#B3261E" stroke="#fff"/></svg>'
GOAL = '<svg viewBox="0 0 54 64"><path d="M27 64V30M10 4v26h34V4" fill="none" stroke="#F2C14E" stroke-width="5" stroke-linecap="round"/></svg>'
BOOK = ('<svg viewBox="0 0 80 80"><defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#6a3d22"/><stop offset=".5" stop-color="#4a2a18"/><stop offset="1" stop-color="#2e1a0f"/></linearGradient></defs>'
        '<path d="M14 10h44a6 6 0 0 1 6 6v50a4 4 0 0 1-4 4H14z" fill="url(#lg)"/><path d="M14 10h8v60h-8a4 4 0 0 1-4-4V14a4 4 0 0 1 4-4z" fill="#2e1a0f"/>'
        '<path d="M60 16v50" stroke="#e9dfc6" stroke-width="3"/><path d="M60 16v50" stroke="#c9b899" stroke-width="1" stroke-dasharray="2 2"/>'
        '<rect x="15" y="20" width="6" height="4" fill="#c9a24a"/><rect x="15" y="56" width="6" height="4" fill="#c9a24a"/><rect x="15" y="38" width="6" height="4" fill="#c9a24a"/>'
        '<rect x="28" y="24" width="26" height="16" rx="2" fill="none" stroke="#c9a24a" stroke-width="1.5"/><path d="M32 30h18M32 34h12" stroke="#c9a24a" stroke-width="1.5" stroke-linecap="round"/>'
        '<path d="M32 50h18M32 55h18M32 60h10" stroke="#c9a24a" stroke-width="1" opacity=".6"/></svg>')
GAVEL = '<svg viewBox="0 0 40 40"><path d="M22 6l12 12-5 5L17 11z" fill="#B3261E"/><path d="M14 14l12 12-4 4L10 18z" fill="#1b1b1b"/><path d="M8 36l14-14" stroke="#1b1b1b" stroke-width="5" stroke-linecap="round"/><path d="M4 36h20" stroke="#6b4a2c" stroke-width="4" stroke-linecap="round"/></svg>'

REGS = ''.join('<a class="reg" href="owners/' + n.lower().replace(' ', '-') + '.html">' + face(n, 46) + '<span>' + n + '</span></a>' for n in sorted(S['owners'].values()))
html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">{NOINDEX}
<title>Blood, Sweat &amp; Mini Beers</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,900&family=Oswald:wght@500;600&family=Caveat:wght@600;700&family=Old+Standard+TT:ital,wght@0,700;1,400&family=UnifrakturCook:wght@700&family=Courier+Prime:wght@400;700&display=swap">
{_hub.FONTS}
<style>
:root{{--wood:#3a2314;--wood2:#241308;--board:#1d2622;--board2:#141b18;--chalk:#ece7da;--chalk2:#b9b3a4;--brass:#c9a24a;--brass2:#8c6a2a;--cream:#f3ead6;--ink:#1e1611;--neon:#ff3b4a;--dim:#b9b3a4;--hot:#C8102E;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}}
*{{box-sizing:border-box}}
body{{margin:0;color:var(--chalk);font-family:Georgia,serif;font-size:14px;line-height:1.55;
  background-color:var(--wood);background-image:radial-gradient(1200px 500px at 50% -100px,#5a3a1f 0,#0000 70%),repeating-linear-gradient(90deg,#00000014 0 2px,#0000 2px 11px),repeating-linear-gradient(90deg,#0000 0 118px,#00000040 118px 121px),linear-gradient(90deg,#3f2716,#4a2e19 30%,#3b2314 55%,#45291a 80%,#33200f)}}
.wrap{{max-width:760px;margin:0 auto;padding:28px 16px 80px}}
.mono{{font-family:"Courier Prime",monospace;font-size:12px}}.dim{{color:var(--dim)}}
/* the sign over the bar */
.plate{{display:flex;align-items:center;justify-content:center;gap:18px;padding:22px 18px 18px;position:relative;background:linear-gradient(180deg,#1b1410,#0e0a07);border:3px solid var(--brass);outline:1px solid #000;box-shadow:0 0 0 6px #140d08,0 24px 50px #000c,inset 0 0 40px #000}}
.plate:before,.plate:after{{content:"";position:absolute;top:-30px;width:3px;height:30px;background:linear-gradient(#0000,var(--brass));left:14%}}.plate:after{{left:auto;right:14%}}
.plate h1{{font-family:"Fraunces",Georgia,serif;font-weight:900;font-size:clamp(30px,5.6vw,48px);line-height:.95;margin:0;letter-spacing:-.01em;color:#fff6e0;text-align:center;flex:0 1 auto;min-width:0;text-shadow:0 0 18px #ffb34766,0 2px 0 #000}}
.plate h1 .amp{{color:var(--neon);font-style:italic;font-weight:900;margin:0 8px;text-shadow:0 0 8px var(--neon),0 0 22px var(--neon),0 0 40px #ff3b4a88}}.plate h1 .nw{{white-space:nowrap}}
.plate .btl{{height:70px;flex:none;transform:rotate(-8deg);filter:drop-shadow(0 3px 6px #000a)}}.plate .btl.r{{transform:rotate(8deg)}}
.wk{{display:flex;align-items:center;justify-content:center;margin:14px 0 4px}}
.wk span{{font-family:"Oswald",sans-serif;font-size:13px;letter-spacing:.3em;text-transform:uppercase;font-weight:600;color:#2a1a08;background:linear-gradient(180deg,#e2c16c,#b58c35);padding:5px 16px 4px;border-radius:3px;white-space:nowrap;box-shadow:0 2px 0 #5a4015,0 4px 10px #0008;border:1px solid #f1d98f}}
/* the tab: a strip of receipt paper */
.tab{{max-width:420px;margin:22px auto 0;background:#f6f1e3;color:var(--ink);padding:12px 16px 10px;font-family:"Courier Prime",monospace;box-shadow:0 12px 26px #000a;transform:rotate(-1deg);position:relative;background-image:repeating-linear-gradient(180deg,#0000 0 26px,#00000008 26px 27px)}}
.tab:before,.tab:after{{content:"";position:absolute;left:0;right:0;height:7px;background:linear-gradient(135deg,#f6f1e3 50%,#0000 50%) 0 0/14px 7px repeat-x,linear-gradient(-135deg,#f6f1e3 50%,#0000 50%) 7px 0/14px 7px repeat-x}}.tab:before{{top:-7px}}.tab:after{{bottom:-7px;transform:scaleY(-1)}}
.tab-h{{display:flex;justify-content:space-between;font-size:11px;letter-spacing:.3em;text-transform:uppercase;font-weight:700;border-bottom:1px dashed #0004;padding-bottom:6px;margin-bottom:6px}}
.tr{{display:flex;align-items:center;gap:8px;padding:7px 0;font-size:13px}}.tr .ic{{width:22px;height:22px;flex:none;display:flex;align-items:center;justify-content:center}}.tr .ic svg{{width:22px;height:22px}}.tr .ic.ice img{{height:24px}}
.tr .lb{{font-size:11px;letter-spacing:.14em;text-transform:uppercase;white-space:nowrap}}.tr .ld{{flex:1;border-bottom:2px dotted #0005;margin:0 4px;height:0;transform:translateY(3px)}}
.tr .face{{margin:0;border:2px solid #fff;box-shadow:0 1px 3px #0006;flex:none}}.tr b{{font-family:"Oswald",sans-serif;font-size:16px;font-weight:600;letter-spacing:.02em;white-space:nowrap}}.tr .v{{font-weight:700;font-size:14px;min-width:44px;text-align:right}}
.tab-f{{text-align:center;font-family:"Caveat",cursive;font-size:17px;color:#8c6a2a;border-top:1px dashed #0004;margin-top:6px;padding-top:6px}}
/* chalk headings */
.sec{{font-family:"Caveat",cursive;font-size:30px;font-weight:700;color:var(--chalk);margin:38px 0 10px;display:flex;align-items:center;gap:14px;text-shadow:0 0 6px #fff3}}.sec:after{{content:"";flex:1;height:2px;background:repeating-linear-gradient(90deg,#ece7da88 0 10px,#0000 10px 16px);opacity:.6}}
/* tonight's special: the issue, framed */
.hero{{display:grid;grid-template-columns:1.25fr 1fr;background:var(--cream);color:var(--ink);border:10px solid #2a1a0c;outline:3px solid var(--brass);box-shadow:0 0 0 12px #1a0f06,0 24px 50px #000c;overflow:hidden;text-decoration:none}}
.hero .hl{{padding:26px 26px 22px}}.hero .crest{{font-family:"Oswald",sans-serif;font-size:10px;letter-spacing:.3em;text-transform:uppercase;color:var(--hot);font-weight:600}}
.hero h2{{font-family:"Old Standard TT",Georgia,serif;font-weight:700;font-size:30px;line-height:1.08;letter-spacing:-.01em;margin:8px 0 6px;color:var(--ink);text-wrap:balance}}
.hero .sub{{font-family:"Old Standard TT",Georgia,serif;font-style:italic;color:#5a4a30;font-size:14px}}.hero .badge{{display:inline-block;margin-top:14px;padding:5px 12px;border-radius:3px;background:var(--hot);color:#fff;font-family:"Oswald",sans-serif;font-size:10px;font-weight:600;letter-spacing:.25em}}
.hero .read{{display:inline-block;margin:16px 0 0 10px;font-family:"Oswald",sans-serif;font-size:13px;letter-spacing:.14em;text-transform:uppercase;color:var(--ink);font-weight:600;border-bottom:2px solid var(--ink)}}
.hero .hp{{position:relative;background:#1b1410;min-height:220px}}.hero .lead{{width:100%;height:100%;object-fit:cover;object-position:center 30%;display:block;position:absolute;inset:0}}.hero .lead.round{{width:160px;height:160px;border-radius:50%;position:absolute;inset:auto;left:50%;top:50%;transform:translate(-50%,-50%);border:4px solid var(--cream)}}
.hero .hp:after{{content:"";position:absolute;inset:0;background:linear-gradient(90deg,var(--cream) 0,#0000 18%)}}.hero .hl{{padding-top:18px}}
/* on tap: the chalkboard */
.covers{{display:grid;grid-template-columns:1fr 1fr;gap:0;background:radial-gradient(ellipse at 30% 20%,#2a3530 0,var(--board) 50%,var(--board2));border:12px solid #4a2e19;outline:2px solid #2a1a0c;box-shadow:inset 0 0 60px #000a,0 20px 50px #000c;padding:10px}}
.cv{{position:relative;display:block;min-height:190px;padding:22px 20px 20px;text-decoration:none;color:var(--chalk);overflow:hidden;border:1px dashed #ece7da33;margin:6px;transition:background .15s}}
.cv:hover{{background:#ffffff0a}}
.cv .k{{font-family:"Courier Prime",monospace;font-size:9.5px;letter-spacing:.3em;text-transform:uppercase;opacity:.85;min-height:0}}.cv .k:empty{{display:none}}
.cv h3{{font-family:"Oswald",sans-serif;font-weight:600;font-size:34px;line-height:.95;margin:8px 0 8px;letter-spacing:.04em;padding-right:96px;color:#fff;text-transform:uppercase;text-shadow:0 0 10px #fff3}}
.cv p{{margin:0;font-family:"Caveat",cursive;font-size:19px;line-height:1.2;max-width:72%;color:var(--chalk2)}}
.cv .go{{position:absolute;right:16px;bottom:14px;font-family:"Oswald",sans-serif;font-size:12px;letter-spacing:.2em;text-transform:uppercase;font-weight:600;padding:5px 10px;border:2px solid var(--chalk2);color:var(--chalk);border-radius:3px}}
.cv .art{{position:absolute;right:16px;top:16px;width:72px;height:72px;opacity:.9;filter:drop-shadow(0 0 6px #ece7da55)}}.cv .art svg{{width:72px;height:72px;display:block}}
.cv .pill{{display:inline-block;font-family:"Oswald",sans-serif;font-size:10px;letter-spacing:.2em;font-weight:600;padding:3px 9px;border-radius:3px;margin-left:8px;vertical-align:middle;background:none!important;color:var(--neon)!important;border:1px solid var(--neon);box-shadow:0 0 8px var(--neon),inset 0 0 6px #ff3b4a55;text-shadow:0 0 6px var(--neon);animation:buzz 3s infinite}}
@keyframes buzz{{0%,100%{{opacity:1}}92%{{opacity:1}}94%{{opacity:.6}}96%{{opacity:1}}}}
.cv.radar h3{{color:#cfeeff;text-shadow:0 0 12px #5FC6DB88}}.cv.ez h3 span{{background:#D50A0A;padding:0 8px;border-radius:3px;margin-right:6px;text-shadow:none}}
.cv.rb h3{{color:#f1d98f;text-shadow:0 0 12px #c9a24a66}}
.cv.dr .grades{{position:absolute;right:16px;top:16px;display:flex;gap:4px}}.cv.dr .grades span{{font-family:"Fraunces",serif;font-weight:900;font-size:22px;line-height:1;width:32px;height:32px;display:flex;align-items:center;justify-content:center;border-radius:4px;color:#fff;box-shadow:0 2px 6px #000a}}
.face{{border-radius:50%;object-fit:cover;vertical-align:middle;border:1px solid #ffffff55;margin-right:6px}}
/* dive bar extras */
.motto{{text-align:center;font-family:"Caveat",cursive;font-size:21px;color:var(--chalk2);margin:10px auto 0;max-width:520px;line-height:1.25;text-shadow:0 0 6px #fff2}}
.hero{{position:relative;transform:rotate(-.5deg);display:block}}.hero .nail{{position:absolute;left:50%;top:-16px;width:10px;height:10px;border-radius:50%;background:radial-gradient(circle at 35% 35%,#eee,#777 60%,#333);transform:translateX(-50%);box-shadow:0 1px 2px #000c;z-index:2}}
.hero .mast{{font-family:"UnifrakturCook","Old English Text MT",serif;font-weight:700;font-size:30px;line-height:1;color:var(--ink);text-align:center;padding:12px 16px 8px;border-bottom:3px double var(--ink);margin:0 14px;display:flex;align-items:baseline;justify-content:center;gap:14px;flex-wrap:wrap}}
.hero .mast small{{font-family:"Oswald",sans-serif;font-size:10px;letter-spacing:.3em;text-transform:uppercase;color:var(--hot)}}
.hero .body{{display:grid;grid-template-columns:1.25fr 1fr}}
.chalkline{{text-align:center;font-family:"Caveat",cursive;font-size:20px;margin:10px 0 0}}.chalkline a{{color:var(--chalk2);text-decoration:none;border-bottom:1px dashed var(--chalk2)}}
.regs{{display:grid;grid-template-columns:repeat(6,1fr);gap:12px 6px;padding:6px 2px}}.reg{{display:flex;flex-direction:column;align-items:center;gap:4px;text-decoration:none;color:var(--chalk)}}.reg .face{{margin:0;border:2px solid var(--brass);box-shadow:0 4px 10px #000a;transition:transform .15s}}.reg:hover .face{{transform:scale(1.1) rotate(-4deg)}}.reg span{{font-family:"Caveat",cursive;font-size:17px;line-height:1}}
@media(max-width:600px){{.regs{{grid-template-columns:repeat(4,1fr)}}}}
.tklinks a{{margin:0 10px}}#tkwrap{{padding:10px 0 2px}}.board{{background:radial-gradient(ellipse at 30% 20%,#2a3530 0,var(--board) 50%,var(--board2));border:12px solid #4a2e19;outline:2px solid #2a1a0c;box-shadow:inset 0 0 60px #000a,0 20px 50px #000c;padding:10px 14px 8px}}.brow{{display:grid;grid-template-columns:auto 1fr auto;grid-template-areas:"t n go" "t l go";align-items:center;gap:2px 14px;padding:12px 4px;border-bottom:1px dashed #ece7da33}}.brow:last-of-type{{border-bottom:0}}.brow .bt{{grid-area:t}}.brow .bk{{display:inline-block;font-family:"Oswald",sans-serif;font-size:10px;letter-spacing:.2em;font-weight:600;padding:4px 8px;border-radius:3px;border:1px solid var(--chalk2);color:var(--chalk2);min-width:34px;text-align:center}}.brow .bk.on{{color:var(--neon);border-color:var(--neon);box-shadow:0 0 10px #ff3b4a88;text-shadow:0 0 6px var(--neon)}}.brow .bn{{grid-area:n;font-family:"Oswald",sans-serif;font-weight:600;font-size:26px;line-height:1;letter-spacing:.04em;text-transform:uppercase;color:#fff;text-shadow:0 0 10px #fff3}}.brow .bl{{grid-area:l;font-family:"Caveat",cursive;font-size:19px;line-height:1.2;color:var(--chalk2)}}.brow .bgo{{grid-area:go;font-family:"Oswald",sans-serif;font-size:12px;letter-spacing:.2em;text-transform:uppercase;font-weight:600;padding:7px 12px;border:2px solid var(--chalk2);color:var(--chalk);border-radius:3px;text-decoration:none;white-space:nowrap}}.brow .bgo:hover{{border-color:#fff;color:#fff}}.bfoot{{text-align:center;font-family:"Caveat",cursive;font-size:22px;color:var(--chalk);padding:12px 0 6px;border-top:1px dashed #ece7da33;text-shadow:0 0 6px #fff3}}.bfoot b{{font-family:"Courier Prime",monospace;font-size:17px;color:#fff;background:#0004;padding:2px 10px;border-radius:3px}}.bfoot.neon{{color:var(--neon);text-shadow:0 0 10px var(--neon)}}@media(max-width:600px){{.brow{{grid-template-columns:auto 1fr;grid-template-areas:"t n" "l l" "go go";gap:6px 12px}}.brow .bgo{{justify-self:start}}.brow .bn{{font-size:22px}}}}#heroes section{{display:block}}
.lastcall{{text-align:center;font-family:"Caveat",cursive;font-size:24px;color:var(--chalk);margin:14px 0 0;text-shadow:0 0 6px #fff3}}.lastcall b{{font-family:"Courier Prime",monospace;font-size:18px;color:#fff;background:#0004;padding:2px 10px;border-radius:4px;letter-spacing:.06em}}
.neon{{color:var(--neon)!important;text-shadow:0 0 6px var(--neon),0 0 18px var(--neon),0 0 36px #ff3b4a88!important;animation:buzz 3s infinite}}
.wall{{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:18px 14px;padding:8px 6px 4px}}
.pol{{background:#fdfbf5;padding:8px 8px 10px;box-shadow:0 10px 22px #000a;transform:rotate(var(--t));position:relative;color:var(--ink);transition:transform .15s}}.pol:hover{{transform:rotate(0) scale(1.04);z-index:2}}
.pol .pin{{position:absolute;left:50%;top:-7px;width:14px;height:14px;border-radius:50%;background:radial-gradient(circle at 35% 35%,#ff8a8a,#c8102e 60%,#7a0a18);transform:translateX(-50%);box-shadow:0 2px 3px #0009}}
.pol .pp{{aspect-ratio:1;background:#1b1410;overflow:hidden}}.pol .pp img{{width:100%;height:100%;object-fit:cover;object-position:center 30%;display:block}}
.pol .pend{{width:100%;height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;background:radial-gradient(circle at 50% 40%,#2a3530,#141b18)}}.pol .pend img{{height:46px;opacity:.35;filter:grayscale(1)}}.pol .pend span{{font-family:"Caveat",cursive;font-size:15px;color:var(--chalk2);text-align:center;line-height:1}}
.pol .pc{{padding-top:7px;text-align:center;font-family:"Caveat",cursive;line-height:1.1}}.pol .pc b{{display:block;font-size:19px;font-weight:700}}.pol .pc span{{display:block;font-size:13px;color:#5a4a30}}
/* the back bar: bottles on the shelf */
.btlc{{display:block;position:relative;text-decoration:none;color:var(--ink);padding-top:22px}}
.btlc .neck{{display:block;width:34%;height:26px;margin:0 auto -4px;background:linear-gradient(90deg,#2a1a0c,#4a2e19 40%,#2a1a0c);border-radius:6px 6px 0 0;border-top:5px solid var(--brass)}}
.btlc .tag{{position:absolute;left:50%;top:0;transform:translateX(-50%) rotate(-2deg);font-family:"Oswald",sans-serif;font-size:10px;letter-spacing:.2em;color:#2a1a08;background:linear-gradient(180deg,#e2c16c,#b58c35);padding:2px 8px;border-radius:2px;box-shadow:0 2px 4px #0008;z-index:2}}
.btlc .sp{{position:relative;height:120px;background:#1b1410;overflow:hidden;border:4px solid #2a1a0c;border-bottom:0;border-radius:18px 18px 0 0}}.btlc .sp .lead{{width:100%;height:100%;object-fit:cover;object-position:center 30%;display:block}}.btlc .sp .lead.eyes{{object-position:center 42%}}.btlc .sp .lead.round{{width:90px;height:90px;border-radius:50%;object-fit:cover;position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);border:3px solid var(--cream)}}
.btlc .st{{background:var(--cream);border:4px solid #2a1a0c;border-top:0;padding:8px 10px 12px;min-height:96px}}.btlc .st:before{{content:"";display:block;height:5px;background:var(--hot);margin:-8px -10px 8px}}
.btlc .sn{{display:block;font-family:"Oswald",sans-serif;font-size:9px;letter-spacing:.24em;color:var(--hot);font-weight:600;text-transform:uppercase}}.btlc .sw{{display:block;font-family:"Old Standard TT",Georgia,serif;font-weight:700;font-size:14px;line-height:1.15;margin-top:3px;text-wrap:balance}}
/* the back bar: past issues on the shelf */
.shelf{{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;padding:0 10px 14px;position:relative;align-items:end}}
.shelf:after{{content:"";position:absolute;left:-6px;right:-6px;bottom:0;height:12px;background:linear-gradient(180deg,#6b4423,#3a2314);border-top:2px solid var(--brass);box-shadow:0 8px 16px #000a}}
.spine{{display:block;background:var(--cream);color:var(--ink);border:2px solid #2a1a0c;overflow:hidden;text-decoration:none;box-shadow:0 10px 24px #000a;position:relative}}
.spine:before{{content:"";position:absolute;left:0;right:0;top:0;height:6px;background:var(--hot)}}
.spine .sp{{position:relative;height:150px;background:#1b1410;margin-top:6px;overflow:hidden}}.spine .sp .lead{{width:100%;height:100%;object-fit:cover;object-position:center 30%;display:block}}.spine .sp .lead.round{{width:110px;height:110px;border-radius:50%;object-fit:cover;position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);border:3px solid var(--cream)}}
.spine .sp .lead.eyes{{object-position:center 42%}}
.spine .sp:after{{content:"";position:absolute;inset:0;background:linear-gradient(0deg,var(--cream) 0,#0000 30%)}}
.spine .st{{padding:8px 14px 14px}}.spine .sn{{display:block;font-family:"Oswald",sans-serif;font-size:10px;letter-spacing:.24em;color:var(--hot);font-weight:600;text-transform:uppercase}}.spine .sw{{display:block;font-family:"Old Standard TT",Georgia,serif;font-weight:700;font-size:19px;line-height:1.12;margin:4px 0 4px;text-wrap:balance}}.spine .ss{{display:block;font-family:"Old Standard TT",Georgia,serif;font-size:11.5px;font-style:italic;color:#5a4a30;line-height:1.35}}
.foot{{text-align:center;font-family:"Caveat",cursive;font-size:18px;color:var(--chalk2);margin-top:44px;line-height:1.5}}
@media(max-width:700px){{.plate .btl{{height:52px}}.tab{{max-width:none;margin-top:18px}}.tr .lb{{font-size:10px;letter-spacing:.1em}}}}
@media(max-width:600px){{.hero{{transform:none;border-width:6px;outline-width:2px;box-shadow:0 0 0 0 #0000,0 14px 30px #000c}}.hero .nail{{display:none}}.plate .btl{{display:none}}.plate{{padding:18px 12px 16px}}.plate h1{{font-size:30px;line-height:1.05}}.plate h1 .nw{{display:block}}.plate h1 .amp{{display:inline;margin:0 6px 0 0}}.plate h1 .nw:last-child{{display:inline}}.hero .body{{grid-template-columns:1fr}}.hero .hp{{min-height:200px;order:-1}}.hero .hp:after{{background:linear-gradient(0deg,var(--cream) 0,#0000 22%)}}.covers{{grid-template-columns:1fr;border-width:8px}}.cv{{min-height:150px}}.cv p{{max-width:75%}}.shelf{{grid-template-columns:none;grid-auto-flow:column;grid-auto-columns:46%;overflow-x:auto;scroll-snap-type:x mandatory;padding-bottom:22px}}.btlc{{scroll-snap-align:start}}.shelf:after{{display:none}}.hero .mast{{font-size:24px}}.wall{{grid-template-columns:repeat(3,1fr);gap:16px 10px}}}}
</style></head><body><div class="wrap">
<header class="plate"><img class="btl" src="{BOTTLE}" alt=""><h1><span class="nw">Blood, Sweat</span><span class="amp">&amp;</span><span class="nw">Mini Beers</span></h1><img class="btl r" src="{BOTTLE}" alt=""></header>
<div class="wk"><span>Through week {W}</span></div>
<p class="motto">A league where bad moves are punished with the sweet, sweet experience of chugging a Smirnoff Ice.</p>
<div class="tab"><div class="tab-h"><span>The tab</span><span>Week {W}</span></div>
<div class="tr"><span class="ic">{CROWN}</span><span class="lb">League leader</span><span class="ld"></span>{face(leader['owner'], 26)}<b>{leader['owner']}</b><span class="v">{leader['w']}-{leader['l']}</span></div>
<div class="tr"><span class="ic">{FLAME}</span><span class="lb">High scorer, $50</span><span class="ld"></span>{face(hs_o, 26)}<b>{hs_o}</b><span class="v">{hs_pf:.2f}</span></div>
<div class="tr"><span class="ic ice"><img src="{BOTTLE}" alt=""></span><span class="lb">Most Ices</span><span class="ld"></span>{face(ice_lead[0], 26) if ice_lead else ''}<b>{ice_lead[0] if ice_lead else 'Nobody'}</b><span class="v">{ice_lead[1]['total'] if ice_lead else 0}</span></div>
<div class="tab-f">Settle up Sunday</div></div>

<div id="heroes" data-live="{1 if _live else 0}">
<section class="h-live"><div class="sec{' neon' if _live else ''}">On now</div>
{liveboard}</section>
<section class="h-issue"><div class="sec">This week&rsquo;s special</div>
<a class="hero" href="issues/{latest['n']}.html"><i class="nail"></i><div class="mast">The Mini Beer Minute<small>No. {latest['n']} &middot; {latest['label']}</small></div><div class="body"><div class="hl"><h2>{headline}</h2><div class="sub">{latest['sub']}</div><div><span class="badge">{latest['badge'].upper() if latest['badge'] else 'READ'}</span><span class="read">Read &rarr;</span></div></div>
<div class="hp">{lead_pic}</div></div></a></section>
</div>
<script>(function(){{var h=document.getElementById("heroes");if(!h)return;var d=new Date().getDay();if(h.dataset.live==="1"||d===0||d===1||d>=4)h.insertBefore(h.querySelector(".h-live"),h.firstChild);else h.insertBefore(h.querySelector(".h-issue"),h.firstChild)}})();</script>
{wall}
{f'<div class="sec">The back bar</div><div class="shelf">{spines}</div>' if spines else ''}
<div class="foot">Every number on every page comes straight from Sleeper.<br>Last pour {datetime.datetime.now().strftime('%A, %B %-d at %-I:%M %p')}</div>
</div>{KICK_JS}</body></html>"""
# the front page is build/home.py now (2026-11-16). The template above is the old bar-room page: it is still assembled but no longer written.
import home as _home
_lead_src = ((owner_img(latest['pic'][6:]) if latest['pic'].startswith('OWNER:') else latest['pic']) if latest and latest.get('pic') else '')
html = _home.render(S, RS, latest, issues, _hub.render('home', ''), IMG, _lead_src, hs_o, hs_pf, ice_lead, NOINDEX, _hub.FONTS)
open(os.path.join(SITE, 'index.html'), 'w').write(html)
open(os.path.join(SITE, 'CNAME'), 'w').write('bloodsweatandminibeers.com\n')   # GitHub Pages custom domain; must live in the folder or the setting resets
open(os.path.join(SITE, '.nojekyll'), 'w').write('')                     # serve files as-is
print(f'site: {len(issues)} issues, radar {"yes" if radars else "no"}, records {"yes" if os.path.exists(os.path.join(ROOT, "data", "records_src.html")) else "no"}, index {len(html) // 1024} KB')

if not os.environ.get('MBM_SITE'): import runpy as _rp; _rp.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rulebook.py'))

# the Front Office (build/office.py) carries the Record Book, the Rule Book and every owner's office, so it is rebuilt last, after the pages it reads
if not os.environ.get('MBM_SITE'):
    import subprocess as _sp; _sp.run([sys.executable, os.path.join(HERE, 'office.py'), '--out', os.path.abspath(SITE)], check=False)
