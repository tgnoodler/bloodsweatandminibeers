"""Peanut Night: a secret page for the once-a-month Sunday Night Football trip to the Peanut on Main.

Writes site/peanut/index.html (+ img/, topic.json, votes.json, persist.py) and the GitHub Actions workflow that keeps the
votes. The real page is encrypted with the passphrase in data/peanut.json (AES-256-CBC, key from PBKDF2); what sits on the
public site is the back corridor asking for the word, which decrypts in the browser and remembers it. Votes are messages on an ntfy.sh topic
(data/peanut.json holds the topic name): the page posts a vote there and reads the last 12 hours back, and the Action runs
peanut/persist.py every few hours to fold them into peanut/votes.json for keeps. The room is drawn by build/peanut_scene.py
and rendered to images once; pass --images to redraw them.   Rebuild: python3 build/peanut.py [--images]
"""
import json, os, base64, hashlib, secrets, subprocess, datetime, urllib.request, sys, random, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import peanut_scene

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
OUT_DIR = os.environ.get('PEANUT_OUT') or os.path.join(ROOT, 'site', 'peanut'); OUT = os.path.join(OUT_DIR, 'index.html'); IMG = os.path.join(OUT_DIR, 'img')
CONF = os.environ.get('PEANUT_CONF') or os.path.join(ROOT, 'data', 'peanut.json')
SEASON = 2026

conf = json.load(open(CONF)) if os.path.exists(CONF) else {}
conf = {'topic': conf.get('topic') or 'bsmb-peanut-' + secrets.token_hex(4), 'passphrase': conf.get('passphrase') or '<redacted>', 'salt': conf.get('salt') or secrets.token_hex(16)}
json.dump(conf, open(CONF, 'w'), indent=1)
TOPIC, PASSPHRASE, SALT = conf['topic'], conf['passphrase'], conf['salt']

PHOTOS = os.path.join(HERE, 'photos')
if '--images' in sys.argv or not os.path.exists(os.path.join(IMG, 'wall.jpg')):
    print('drawing the textures'); peanut_scene.build_tiles(IMG)
os.makedirs(IMG, exist_ok=True)
for src, dst in (('peanut-room.jpg', 'room.jpg'), ('peanut-hall.jpg', 'door.jpg'), ('peanut-floor.jpg', 'floor.jpg'), ('peanut-tv.jpg', 'tv.jpg'), ('peanut-wings.jpg', 'wings.jpg'), ('neon.png', 'neon.png')):
    shutil.copy(os.path.join(PHOTOS, src), os.path.join(IMG, dst))
# the room photo (build/photos/peanut-room.jpg, 850x1850, Tanner's ChatGPT render): the black TV under the neon is where the
# live screen goes, measured in image pixels. NEON is a sign patch for photos whose neon came out as gibberish; this one is clean.
def _dims(path):
    out = subprocess.run(['sips', '-g', 'pixelWidth', '-g', 'pixelHeight', path], capture_output=True, text=True).stdout
    return [int(l.split()[-1]) for l in out.splitlines() if 'pixel' in l]
HW, HH = _dims(os.path.join(PHOTOS, 'peanut-room.jpg'))
# four corners of each TV's lit panel in photo pixels (TL, TR, BR, BL), measured at 5x zoom; the bezel stays black around it
# Tanner's final render carries its own TV picture (the <the word> lawyer ad). With PEANUT_ADS=1 an ad reel is projected over it:
# the lawyer spot stays as the first channel (the reel goes clear) and the other spots cover the left of the screen, keeping his headshot.
ADS = bool(os.environ.get('PEANUT_ADS'))
TVQ = [[(159, 141), (468, 171), (468, 342), (162, 340)]] if ADS else []
NEON = None

def homography(src, dst):
    """3x3 projective map taking the four src points onto the four dst points (row-major h0..h7, h8 = 1)."""
    A, bvec = [], []
    for (x, y), (u, v) in zip(src, dst):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); bvec.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); bvec.append(v)
    n = 8; M = [row[:] + [bvec[i]] for i, row in enumerate(A)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(M[r][c])); M[c], M[piv] = M[piv], M[c]
        for r in range(n):
            if r != c and M[r][c]:
                f = M[r][c] / M[c][c]; M[r] = [M[r][k] - f * M[c][k] for k in range(n + 1)]
    return [M[i][n] / M[i][i] for i in range(n)]

def matrix3d(quad, w, h):
    hm = homography([(0, 0), (w, 0), (w, h), (0, h)], quad)
    h0, h1, h2, h3, h4, h5, h6, h7 = hm
    vals = [h0, h3, 0, h6, h1, h4, 0, h7, 0, 0, 1, 0, h2, h5, 0, 1]
    return 'matrix3d(' + ','.join(f'{v:.6f}' for v in vals) + ')'

TVS = []
for q in TVQ:
    w = round((q[1][0] - q[0][0] + q[2][0] - q[3][0]) / 2); h = round((q[3][1] - q[0][1] + q[2][1] - q[1][1]) / 2)
    TVS.append({'w': w, 'h': h, 'm': matrix3d(q, w, h)})

# ---------------- the Sunday night games left this season ----------------
def get(u): return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20))
NAMES = {'ARI': 'Cardinals', 'ATL': 'Falcons', 'BAL': 'Ravens', 'BUF': 'Bills', 'CAR': 'Panthers', 'CHI': 'Bears', 'CIN': 'Bengals', 'CLE': 'Browns', 'DAL': 'Cowboys', 'DEN': 'Broncos', 'DET': 'Lions', 'GB': 'Packers',
         'HOU': 'Texans', 'IND': 'Colts', 'JAX': 'Jaguars', 'KC': 'Chiefs', 'LV': 'Raiders', 'LAC': 'Chargers', 'LAR': 'Rams', 'MIA': 'Dolphins', 'MIN': 'Vikings', 'NE': 'Patriots', 'NO': 'Saints', 'NYG': 'Giants',
         'NYJ': 'Jets', 'PHI': 'Eagles', 'PIT': 'Steelers', 'SF': '49ers', 'SEA': 'Seahawks', 'TB': 'Buccaneers', 'TEN': 'Titans', 'WAS': 'Commanders'}
games = []
try:
    state = get('https://api.sleeper.app/v1/state/nfl'); W0 = max(1, int(state['week']))
    for w in range(W0, 19):
        for gm in get(f'https://api.sleeper.app/scores/nfl/regular/{SEASON}/{w}'):
            dt = datetime.datetime.fromtimestamp(int(gm.get('start_time') or 0) / 1000)
            if dt.weekday() == 6 and dt.hour >= 18 and dt > datetime.datetime.now():
                md = gm.get('metadata') or {}
                games.append({'id': f'w{w}', 'week': w, 'date': dt.strftime('%b %-d'), 'day': dt.strftime('%A, %B %-d'), 'time': dt.strftime('%-I:%M %p'),
                              'away': md.get('away_team'), 'home': md.get('home_team'), 'kc': 'KC' in (md.get('away_team'), md.get('home_team')), 'month': dt.strftime('%B'), 'ts': int(dt.timestamp() * 1000)})
except Exception as e:
    print('schedule pull failed:', e)
if not games: raise SystemExit('no games')
months = []
for g in games:
    if g['month'] not in months: months.append(g['month'])

# ---------------- pieces of the room ----------------
def box(g):
    if g['kc']:
        return (f'<label class="opt kc" title="No Peanut on a Chiefs night"><input type="checkbox" disabled><span class="d">{g["date"]}</span>'
                f'<span class="m">{g["away"]} at {g["home"]}</span><span class="tag">Chiefs night, no Peanut</span></label>')
    return f'<label class="opt"><input type="checkbox" name="g" value="{g["id"]}"><span class="d">{g["date"]}</span><span class="m">{g["away"]} at {g["home"]}</span></label>'
form_months = ''.join(f'<div class="mo"><h3>{m}</h3>{"".join(box(g) for g in games if g["month"] == m)}</div>' for m in months)

def months_panel():
    return ''.join(f'<div class="mo2"><b>{m[:3]}</b><span class="dec tbd">TBD</span></div>' for m in months)

def tv_overlay_games():
    r = random.Random(4)
    snow = ''.join(f'<rect x="{r.randint(0, 7)}" y="{r.randint(0, 7)}" width="1" height="1" fill="#fff" fill-opacity="{r.uniform(0.2, 0.9):.2f}"/>' for _ in range(22))
    if not TVS and not NEON: return ''
    o = [f'<div class="stage" id="stage" style="width:{HW}px;height:{HH}px">']
    if NEON: o.append(f'<img class="neonpatch" src="img/neon.png" style="left:{NEON[0]}px;top:{NEON[1]}px;width:{NEON[2]}px;height:{NEON[3]}px" alt="">')
    for i, t in enumerate(TVS):
        w, h = t['w'], t['h']; cx = w / 2
        dots = ''.join(f'<circle cx="{w*fx:.1f}" cy="{h*fy:.2f}" r="{rr}" fill="#fff3d6" fill-opacity="{op}" filter="url(#soft{i})"/>' for fx, fy, rr, op in ((0.12, 0.08, 2.2, 0.35), (0.3, 0.05, 1.8, 0.3), (0.52, 0.09, 2.4, 0.32), (0.74, 0.04, 1.9, 0.28), (0.9, 0.1, 2.1, 0.3), (0.2, 0.2, 1.4, 0.18), (0.62, 0.19, 1.5, 0.2)))
        o.append(f'<div class="tv" style="width:{w}px;height:{h}px;transform:{t["m"]}"><svg viewBox="0 0 {w} {h}" preserveAspectRatio="none" aria-hidden="true"><defs>'
                 f'<linearGradient id="bg{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0e2440"/><stop offset="0.55" stop-color="#0a1a2e"/><stop offset="1" stop-color="#050e19"/></linearGradient>'
                 f'<radialGradient id="spot{i}" cx="0.5" cy="0.4" r="0.7"><stop offset="0" stop-color="#2f6a9e" stop-opacity="0.5"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>'
                 f'<radialGradient id="vig{i}" cx="0.5" cy="0.5" r="0.72"><stop offset="0.6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.55"/></radialGradient>'
                 f'<linearGradient id="glare{i}" x1="0" y1="0" x2="1" y2="1"><stop offset="0.25" stop-color="#fff" stop-opacity="0"/><stop offset="0.48" stop-color="#fff" stop-opacity="0.07"/><stop offset="0.7" stop-color="#fff" stop-opacity="0"/></linearGradient>'
                 f'<pattern id="px{i}" width="2" height="2" patternUnits="userSpaceOnUse"><rect width="1" height="1" fill="#000" fill-opacity="0.1"/></pattern>'
                 f'<pattern id="snow{i}" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="#555"/>{snow}</pattern>'
                 f'<filter id="soft{i}" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="1.1"/></filter></defs>'
                 f'<rect width="{w}" height="{h}" fill="url(#bg{i})"/><image href="img/tv.jpg" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice" opacity="0.92"/>'
                 f'<rect width="{w}" height="{h}" fill="#061020" fill-opacity="0.18"/>'
                 f'<rect x="{w*0.03:.0f}" y="{h*0.6:.0f}" width="{w*0.94:.0f}" height="{h*0.34:.0f}" rx="3" fill="#050b16" fill-opacity="0.82"/><rect x="{w*0.03:.0f}" y="{h*0.6:.0f}" width="{w*0.94:.0f}" height="2" fill="#c8102e"/>'
                 f'<rect x="{w*0.03:.0f}" y="{h*0.05:.0f}" width="{w*0.22:.0f}" height="{h*0.1:.0f}" rx="2" fill="#c8102e" fill-opacity="0.9"/><text class="tvchip" x="{w*0.14:.0f}" y="{h*0.125:.0f}">SNF</text>'
                 f'<g id="tv{i}"><text class="tvt" x="{cx}" y="{h*0.79:.0f}"></text><text class="tvd" x="{cx}" y="{h*0.915:.0f}"></text><text class="tvn" x="{cx}" y="{h*0.915:.0f}" opacity="0"></text></g>'
                 f'<rect id="sn{i}" class="snow" width="{w}" height="{h}" fill="url(#snow{i})" opacity="0"/>'
                 f'<rect width="{w}" height="{h}" fill="url(#px{i})"/><rect width="{w}" height="{h}" fill="url(#vig{i})"/><rect width="{w}" height="{h}" fill="url(#glare{i})"/>{dots}</svg></div>')
    o.append('</div>')
    return ''.join(o)

# the ad reel: (panel colour, strip colour, headline, line under it, strip label, strip number, badge)
BRAD_ADS = [
    ('#14532d', '#0b2e19', '<the word>', 'Used Cars', 'No credit? No problem', '555-BRAD', '$0 DOWN'),
    ('#111111', '#f2c200', '<the word>', 'Bail Bonds', 'Open 24 hours', '555-BRAD', 'FAST'),
    ('#4a1d6e', '#2b0f43', '<the word>', 'Mattress Barn', 'Everything must go', '555-BRAD', '70% OFF'),
    ('#7a1010', '#12284f', '<the word>', 'For Commissioner', 'Paid for by Brad', 'VOTE BRAD', ''),
    ('#0f4c5c', '#b3261e', 'Got Iced?', 'Call Brad today', 'You may be owed a mini beer', '555-BRAD', 'NO FEE'),
]
def tv_overlay():
    if not ADS: return tv_overlay_games()
    t = TVS[0]; w, h = t['w'], t['h']
    o = [f'<div class="stage" id="stage" style="width:{HW}px;height:{HH}px"><div class="tv ads" id="ads" style="width:{w}px;height:{h}px;transform:{t["m"]}"><div class="ad on"></div>']
    for c, b, hd, sub_, lab, num, badge in BRAD_ADS:
        dark = ' dk' if b == '#f2c200' else ''
        o.append(f'<div class="ad brad{dark}" style="--c:{c};--b:{b}"><i class="p"></i><h4>{hd}</h4><span class="s">{sub_}</span>'
                 f'<div class="b"><small>{lab}</small><b>{num}</b></div>' + (f'<em class="bg">{badge}</em>' if badge else '') + '</div>')
    o.append('<div class="ad full" id="adsnf" style="background-image:url(img/tv.jpg)"><i class="sh"></i><em class="chip">SNF</em><span class="k">Sunday night at the Peanut</span><h4 id="adsnft"></h4><span class="s2" id="adsnfd"></span></div>')
    o.append('<div class="ad full wings" style="background-image:url(img/wings.jpg)"><i class="sh"></i><h4>Wings.</h4><span class="s2">The Peanut on Main</span><em class="bg">HOT</em></div>')
    o.append('<i class="static" id="tvst"></i><i class="scan"></i></div></div>')
    return ''.join(o)

PNUT = ('<svg width="0" height="0" style="position:absolute"><defs><radialGradient id="pg" cx="0.35" cy="0.3" r="0.8"><stop offset="0" stop-color="#f1cf98"/><stop offset="0.6" stop-color="#cf9a5b"/><stop offset="1" stop-color="#8f5e2a"/></radialGradient>'
        '<symbol id="pnut" viewBox="-9 -13 18 26"><ellipse cx="1.5" cy="2.5" rx="7" ry="3.5" fill="#000" fill-opacity="0.35"/>'
        '<path d="M0,-12 C6.5,-12 8,-6 5.5,-1.5 C8,3 7,12 0,12 C-7,12 -8,3 -5.5,-1.5 C-8,-6 -6.5,-12 0,-12Z" fill="url(#pg)" stroke="#6b4320" stroke-width="0.8"/>'
        '<path d="M-2,-10 C-3,-5 -3,5 -2,10 M2,-10 C3,-5 3,5 2,10 M0,-11 C0.5,-5 0.5,5 0,11" stroke="#9a6a35" stroke-width="0.7" fill="none" opacity="0.8"/>'
        '<ellipse cx="-2" cy="-6" rx="1.6" ry="2.6" fill="#fff" fill-opacity="0.35"/></symbol></defs></svg>')

BOX = "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M3.5,3 L21,3.6 L20.4,21 L3,20.5 Z' fill='none' stroke='%23e9e4d4' stroke-width='2' stroke-linejoin='round' opacity='.9'/%3E%3C/svg%3E\")"
BOXON = "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M3.5,3 L21,3.6 L20.4,21 L3,20.5 Z' fill='none' stroke='%23e9e4d4' stroke-width='2' stroke-linejoin='round' opacity='.9'/%3E%3Cpath d='M6,12 L10.5,17.5 L20,5' fill='none' stroke='%23ffd27a' stroke-width='3.2' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E\")"

CSS = '''
:root{--ink:#f3e9d6;--dim:#b7a893;--chalk:#eee9d8;--gold:#ffd27a;--vinyl:#8a1c1c;--vinyl2:#5c1010;--paper:#f6efd9;color-scheme:dark}
*{box-sizing:border-box}html{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}
body{margin:0;background:#1b120b url(img/wall.jpg) center top/256px repeat;color:var(--ink);font-family:Oswald,"Arial Narrow",sans-serif;line-height:1.45;padding:0 0 0}
body:before{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;background:radial-gradient(ellipse 60% 40% at 25% 0,#ffb34722,#0000 70%),radial-gradient(ellipse 60% 40% at 75% 0,#ffb34722,#0000 70%),linear-gradient(180deg,#0000 0,#00000066 60%,#000000bb 100%)}
.room{position:relative;z-index:1;max-width:640px;margin:0 auto}
.hero{position:relative;width:100%;aspect-ratio:__HW__/__HH__;background:#120b06 url(img/room.jpg) center/100% 100% no-repeat;box-shadow:0 24px 40px #000c}
.hero{overflow:hidden}.stage{position:absolute;left:0;top:0;transform-origin:0 0;pointer-events:none}
.months{position:absolute;right:3.5%;top:4%;width:36%;max-width:230px;padding:8px 10px 6px;background:rgba(12,8,8,0.72);border:1px solid rgba(255,210,122,0.55);border-radius:8px;box-shadow:0 10px 24px #000b,inset 0 1px 0 #ffffff22;backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px)}
.months:before{content:"Peanut nights";display:block;font:700 9px Oswald,sans-serif;letter-spacing:.22em;text-transform:uppercase;color:#ffd27a;margin-bottom:4px;padding-bottom:4px;border-bottom:1px solid rgba(255,210,122,0.35)}
.mo2{display:flex;flex-direction:column;padding:5px 0 6px;border-bottom:1px dashed rgba(255,255,255,0.12)}.mo2:last-child{border-bottom:0}
.mo2 b{font:700 10px Oswald,sans-serif;letter-spacing:.2em;text-transform:uppercase;color:#f3e9d6;opacity:.85}
.mo2 .dec{font:700 17px/1.1 Caveat,cursive;color:#fff;margin-top:1px}.mo2 .dec.tbd{color:#b7a893;font-size:15px;letter-spacing:.04em}
.mo2 small{font:500 9.5px Oswald,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:#9fe3b0}
.mo2.on .dec{text-shadow:0 0 8px #ffd27a66}
.mo2 em{font:500 9.5px/1.3 Oswald,sans-serif;font-style:normal;letter-spacing:.06em;color:#f3e9d6;opacity:.85;margin-top:2px}
@media(max-width:420px){.months{padding:6px 8px 4px}.mo2 .dec{font-size:15px}.mo2 b{font-size:9px}.mo2 em{font-size:8.5px}}
.neonpatch{position:absolute}
.tv{position:absolute;left:0;top:0;transform-origin:0 0;border-radius:2px;overflow:hidden;box-shadow:0 0 26px 6px rgba(80,140,210,0.22),inset 0 0 8px #000;filter:saturate(0.92) blur(0.2px)}
.tv svg{display:block;width:100%;height:100%}
.tvd{font:500 13px Oswald,sans-serif;letter-spacing:1.4px;fill:#bfe3f2;text-anchor:middle}
.tvt{font:700 34px Oswald,sans-serif;fill:#f6f9ff;text-anchor:middle;letter-spacing:.5px}.tvt .at{font-size:13px;font-weight:500;fill:#bfe3f2;letter-spacing:1px}
.tvt.no{fill:#ff6a5a;font-size:30px;letter-spacing:1px}.tvn{font:500 13px Oswald,sans-serif;fill:#cfe6f2;text-anchor:middle}
.tvchip{font:700 11px Oswald,sans-serif;letter-spacing:1.5px;fill:#fff;text-anchor:middle}
.snow{transition:opacity .18s}
.tv.ads{box-shadow:none;filter:none;border-radius:0;pointer-events:auto;cursor:pointer;-webkit-tap-highlight-color:transparent}
.ad{position:absolute;inset:0;visibility:hidden;font-family:Oswald,"Arial Narrow",sans-serif;color:#fff;overflow:hidden}.ad.on{visibility:visible}
.ad i,.ad em,.tv.ads>i{font-style:normal;display:block;position:absolute}
.ad .p{left:0;top:0;width:64%;height:100%;background:linear-gradient(90deg,var(--c) 0,var(--c) 92%,transparent 100%)}
.ad h4{position:absolute;left:5%;top:8%;margin:0;font:700 44px/1 Oswald,sans-serif;letter-spacing:-.6px;white-space:nowrap;text-shadow:0 1px 2px #0008}
.ad .s{position:absolute;left:5.5%;top:35.5%;white-space:nowrap;font:700 14px/1.15 Oswald,sans-serif;letter-spacing:.4px;text-transform:uppercase}
.ad .b{position:absolute;left:0;top:63%;width:63%;height:37%;background:var(--b);clip-path:polygon(0 0,100% 0,90% 100%,0 100%);padding:3% 0 0 5.5%}
.ad .b small{display:block;font:700 10.5px/1.2 Oswald,sans-serif;letter-spacing:.5px;text-transform:uppercase;white-space:nowrap}
.ad .b b{display:block;font:700 31px/1.05 Oswald,sans-serif;color:#ffd91a;white-space:nowrap}
.ad.dk .b small{color:#111}.ad.dk .b b{color:#111}
.ad .bg{left:5.5%;top:48.5%;padding:2px 7px;background:#ffd91a;color:#b3261e;font:700 11px/1.3 Oswald,sans-serif;letter-spacing:.5px;border-radius:2px;transform:rotate(-8deg);box-shadow:0 1px 3px #0009}
.ad.full{background:#000 center/cover no-repeat}.ad.full .sh{inset:0;background:linear-gradient(180deg,#0006 0,#0000 35%,#0000 45%,#000d 100%)}
.ad.full h4{top:auto;bottom:17%;left:5%;font-size:38px;width:max-content}.ad.full .s2{position:absolute;left:5.5%;bottom:6%;font:700 13px Oswald,sans-serif;letter-spacing:1.6px;text-transform:uppercase;color:#ffd91a}
.ad.full .k{position:absolute;left:21%;top:8.5%;font:700 10.5px Oswald,sans-serif;letter-spacing:1.4px;text-transform:uppercase}
.ad.full .chip{left:5%;top:7%;padding:1px 7px;background:#c8102e;font:700 11px/1.5 Oswald,sans-serif;letter-spacing:1.5px;border-radius:2px}
.ad.full .at{font-size:16px;font-weight:500;margin:0 6px;color:#ffd91a}
.ad.wings h4{font-size:50px}.ad.wings .bg{left:auto;right:6%;top:9%;font-size:14px;padding:3px 10px}
.tv.ads .static{inset:0;opacity:0;background:#777 url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/%3E%3CfeColorMatrix values='0 0 0 0 .5 0 0 0 0 .5 0 0 0 0 .5 0 0 0 9 -3.6'/%3E%3C/filter%3E%3Crect width='120' height='120' filter='url(%23n)'/%3E%3C/svg%3E")}
.tv.ads .static.on{opacity:1;animation:tvsnow .12s steps(3) infinite}
.tv.ads .scan{inset:0;pointer-events:none;background:repeating-linear-gradient(180deg,#0000 0 2px,#00000014 2px 3px),radial-gradient(ellipse at 50% 50%,#0000 60%,#0005 100%)}
.ad.on .b{animation:adstrip .4s cubic-bezier(.2,.9,.3,1) both}.ad.on .b b{animation:adblink 1.6s steps(1) .9s infinite}
.ad.on .bg{animation:adbadge .9s ease-in-out infinite alternate}.ad.on h4{animation:adhead .35s ease-out both}
.ad.full.on{animation:adzoom 7s linear both}
@keyframes tvsnow{0%{background-position:0 0}33%{background-position:-37px 51px}66%{background-position:44px -23px}100%{background-position:-12px -64px}}
@keyframes adstrip{from{transform:translateX(-102%)}to{transform:none}}
@keyframes adblink{0%{opacity:1}72%{opacity:.25}86%{opacity:1}}
@keyframes adbadge{from{transform:rotate(-8deg) scale(1)}to{transform:rotate(-5deg) scale(1.14)}}
@keyframes adhead{from{transform:translateY(-8px);opacity:0}to{transform:none;opacity:1}}
@keyframes adzoom{from{background-size:100% auto}to{background-size:112% auto}}
@media(prefers-reduced-motion:reduce){.ad.on .b,.ad.on .b b,.ad.on .bg,.ad.on h4,.ad.full.on,.tv.ads .static.on{animation:none}}
.plaque{position:relative;margin:18px auto 0;width:max-content;max-width:calc(100% - 32px);padding:7px 26px;background:linear-gradient(#f3dc8a,#c9a24a 42%,#8a6a20 58%,#d9b955);color:#3a2a08;font:700 10px/1.3 Oswald,sans-serif;letter-spacing:.2em;text-transform:uppercase;text-align:center;border-radius:3px;box-shadow:0 2px 0 #5a4210,0 8px 14px #000a;text-shadow:0 1px 0 #ffe9a8}
.plaque b{color:#7a0f0f;font-weight:700}
.plaque:before,.plaque:after{content:"";position:absolute;top:50%;width:6px;height:6px;margin-top:-3px;border-radius:50%;background:radial-gradient(circle at 35% 35%,#fff6c8,#8a6a20);box-shadow:inset 0 0 0 1px #5a4210}.plaque:before{left:8px}.plaque:after{right:8px}
.wallzone{padding:26px 12px 0}
/* the chalkboard */
.board{position:relative;margin:0;border:16px solid transparent;border-image:url(img/frame.png) 48 / 16px round;background:radial-gradient(ellipse at 30% 20%,#2b3b32,#1e2b24 55%,#151f1a);padding:16px 14px 14px;color:var(--chalk);box-shadow:0 18px 36px #000c}
.board:before{content:"";position:absolute;inset:0;background:url(img/chalk.png) 0 0/320px repeat;opacity:.5;pointer-events:none}
.board:after{content:"";position:absolute;inset:0;pointer-events:none;background:radial-gradient(ellipse 50% 30% at 70% 85%,#ffffff12,#0000 70%),radial-gradient(ellipse 40% 25% at 20% 15%,#ffffff0c,#0000 70%)}
.board>*{position:relative;z-index:1}
.board h2{font-family:"Fredericka the Great",cursive;font-weight:400;font-size:30px;line-height:1.05;margin:0 0 8px;color:#fff;text-shadow:0 0 1px #fff,0 0 6px #ffffff33}
.board .lead{font-family:"Permanent Marker",cursive;font-size:15px;color:#dfe8e0;margin:0 0 12px;line-height:1.35}
.board .lead u{text-decoration:none;color:#ff8a80;border-bottom:2px solid #ff8a80}
.who{display:flex;gap:8px;align-items:baseline;margin-bottom:10px}
.who label{font-family:"Permanent Marker",cursive;font-size:17px;flex:none}
.who input{flex:1;min-width:0;background:#0000;border:0;border-bottom:2px dashed #dfe8e088;color:#fff;font-family:"Permanent Marker",cursive;font-size:19px;padding:4px 6px;outline:none;border-radius:0}
.who input::placeholder{color:#dfe8e066}
.mo h3{font-family:"Fredericka the Great",cursive;font-weight:400;font-size:21px;margin:12px 0 2px;color:var(--gold);letter-spacing:.02em}
.opt{display:grid;grid-template-columns:24px 62px 1fr auto;gap:8px;align-items:center;padding:6px 2px;border-bottom:1px dashed #dfe8e022;cursor:pointer;font-family:"Permanent Marker",cursive;font-size:15px}
.opt input{appearance:none;-webkit-appearance:none;width:22px;height:22px;margin:0;background:__BOX__ center/contain no-repeat;cursor:pointer}
.opt input:checked{background-image:__BOXON__}
.opt .d{color:#fff}.opt .m{color:#dfe8e0;font-size:14px}
.opt.kc{opacity:.6;cursor:not-allowed}.opt.kc .m{text-decoration:line-through}
.opt .tag{font:700 9px Oswald,sans-serif;letter-spacing:.1em;text-transform:uppercase;background:var(--vinyl);color:#fff;padding:2px 6px;border-radius:3px;white-space:nowrap}
.note{width:100%;margin-top:12px;background:#0000;border:0;border-bottom:2px dashed #dfe8e088;color:#fff;font-family:"Permanent Marker",cursive;font-size:15px;padding:4px 6px;outline:none;border-radius:0}
.note::placeholder{color:#dfe8e066}
.btn{margin-top:16px;width:100%;background:linear-gradient(#a52a2a,#7a1515);color:#fff;border:0;border-radius:6px;padding:14px;font:700 15px Oswald,sans-serif;letter-spacing:.14em;text-transform:uppercase;cursor:pointer;box-shadow:0 6px 0 var(--vinyl2),0 10px 20px #000a,inset 0 1px 0 #ffffff33;transition:transform .1s}
.btn:active{transform:translateY(4px);box-shadow:0 2px 0 var(--vinyl2)}.btn[disabled]{opacity:.6;cursor:wait}
.msg{font-family:"Permanent Marker",cursive;font-size:14px;color:var(--gold);margin-top:10px;min-height:18px}
.off{display:inline-block;margin-top:4px;font-family:"Permanent Marker",cursive;font-size:12px;color:#dfe8e099;text-decoration:none;border-bottom:1px dashed #dfe8e066}
.tray{position:relative;height:16px;margin:-2px 10px 0;background:linear-gradient(#6a4529,#3b2414);border-radius:0 0 4px 4px;box-shadow:0 6px 10px #000a}
.tray i{position:absolute;top:3px;height:7px;border-radius:3px;background:linear-gradient(#fffdf5,#d9d2c0);box-shadow:0 1px 2px #0008}
.tray i.e{height:9px;top:2px;width:30px;background:linear-gradient(#2a2a2a,#111);border-radius:2px}
/* the sign-in sheet on the corkboard */
.cork{position:relative;margin:26px 0 0;padding:22px 14px 18px;background:#b8894e url(img/cork.jpg) 0 0/256px repeat;border:10px solid #3a2414;box-shadow:inset 0 0 36px #0009,0 18px 36px #000c}
.cork:before{content:"";position:absolute;inset:0;pointer-events:none;background:radial-gradient(ellipse 60% 50% at 50% 0,#ffffff14,#0000 70%),linear-gradient(180deg,#0000,#00000055)}
.sheet{position:relative;background:var(--paper);color:#2a1a0f;padding:16px 12px 14px;box-shadow:0 8px 18px #0008,0 1px 0 #fff inset;transform:rotate(-.7deg);
 background-image:repeating-linear-gradient(180deg,#0000 0 27px,#9db1d04d 27px 28px)}
.sheet:after{content:"";position:absolute;right:0;bottom:0;border-style:solid;border-width:0 0 22px 22px;border-color:#0000 #0000 #b8894e #e6dcc0;filter:drop-shadow(-2px -2px 2px #0004)}
.pin{position:absolute;width:18px;height:18px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#ff8a80,#c0392b 55%,#7a1010);box-shadow:0 2px 2px #0008,0 7px 8px #0007;z-index:2}
.pin:after{content:"";position:absolute;left:7px;top:14px;width:3px;height:9px;background:linear-gradient(#ddd,#777);border-radius:0 0 2px 2px;z-index:-1}
.pin.b{background:radial-gradient(circle at 35% 30%,#8fd0ff,#1d4e89 55%,#0c2a50)}.pin.y{background:radial-gradient(circle at 35% 30%,#fff2a8,#e3b818 55%,#8a6a08)}
.sheet h2{font:700 13px Oswald,sans-serif;letter-spacing:.24em;text-transform:uppercase;margin:0 0 2px;color:#8a1c1c}
.sheet .sub2{font:500 12px Oswald,sans-serif;color:#6b5a48;margin-bottom:8px;letter-spacing:.04em}
.sofar{font:600 16px/1.35 Caveat,cursive;color:#2a1a0f;margin:0 0 4px;padding-bottom:6px;border-bottom:2px solid #2a1a0f}.sofar b{color:#8a1c1c;font-weight:700}
.tm h3{font:700 11px Oswald,sans-serif;letter-spacing:.22em;text-transform:uppercase;color:#8a1c1c;margin:14px 0 2px;padding-bottom:3px;border-bottom:1px solid #2a1a0f}
.tr{padding:5px 4px 6px;border-bottom:1px dashed #2a1a0f33;position:relative;margin:0 -4px}
.tr.win{background:linear-gradient(90deg,#fff17acc,#fff17a44 70%,#0000);border-radius:4px}
.l1{display:flex;align-items:center;gap:7px;min-height:26px}
.dt{font:700 14px Oswald,sans-serif;color:#2a1a0f;width:46px;flex:none;letter-spacing:.02em}
.mu{font:500 11px Oswald,sans-serif;letter-spacing:.04em;color:#6b5a48;width:66px;flex:none;white-space:nowrap}
.tw{flex:1;min-width:0;display:flex;align-items:center}
svg.tally{display:block;max-width:100%}svg.tally path{stroke:#1d2f5a;stroke-width:2.3;stroke-linecap:round;fill:none;opacity:.9}
.ct{font:700 16px Oswald,sans-serif;color:#1d2f5a;flex:none;min-width:14px;text-align:right}
.stamp{flex:none;font:700 9px Oswald,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#b22222;border:2px solid #b22222;border-radius:4px;padding:2px 5px;transform:rotate(-6deg);font-style:normal;background:#f6efd9aa}
.l2{display:flex;flex-wrap:wrap;gap:4px 6px;padding:3px 0 0 2px}
.chip{font:600 15px/20px Caveat,cursive;color:#1d2f5a;background:#dfe6f3;border-radius:999px;padding:0 8px;white-space:nowrap}
.tr.win .chip{background:#fff}
.tr.kc{opacity:.6}.tr.kc .mu{text-decoration:line-through}
.kct{margin-left:auto;font:700 9px Oswald,sans-serif;letter-spacing:.1em;text-transform:uppercase;background:#8a1c1c;color:#fff;padding:2px 6px;border-radius:3px;white-space:nowrap}
.nobody{font:500 11px Oswald,sans-serif;color:#b9b0a0;letter-spacing:.06em}
.pick{margin-top:12px;padding:8px 10px;font-family:"Permanent Marker",cursive;font-size:14px;color:#1d2f5a;border-left:3px solid #8a1c1c}
.pick b{color:#8a1c1c}.pick.note2{font-family:Caveat,cursive;font-size:17px;font-weight:600;border-color:#c9a24a}.nh{font:700 10px Oswald,sans-serif;letter-spacing:.2em;text-transform:uppercase;color:#8a1c1c;margin-bottom:2px}
.empty{font-family:"Permanent Marker",cursive;color:#6b5a48;padding:10px 0}
.floor{width:100%;aspect-ratio:1024/320;margin-top:26px;background:url(img/floor.jpg) center/100% 100% no-repeat;box-shadow:0 -14px 24px #000a}
.foot{text-align:center;font:500 10px Oswald,sans-serif;letter-spacing:.16em;text-transform:uppercase;color:#6b5a48;padding:14px 0 24px}
.foot a{color:inherit}
'''.replace('__BOX__', BOX).replace('__BOXON__', BOXON).replace('__HW__', str(HW)).replace('__HH__', str(HH))

JS = r'''
(function(){
var TOPIC=__TOPIC__, NTFY='https://ntfy.sh/'+TOPIC, GAMES=__GAMES__, MONTHS=__MONTHS__, NAMES=__NAMES__, TVN=__TVN__;
var VALID={};GAMES.forEach(function(g){VALID[g.id]=1;});
var F=document.getElementById('f'), NM=document.getElementById('nm'), MSG=document.getElementById('msg'), GRID=document.getElementById('grid'), SUB=document.getElementById('sub2'), PICK=document.getElementById('pick');
var votes={}; var me=''; try{me=localStorage.getItem('peanut:name')||'';}catch(e){}
if(me) NM.value=me;
function keyOf(n){return String(n||'').trim().toLowerCase();}
function apply(v,t){
  var name=String(v.name||'').trim().slice(0,40);if(!name)return;
  var k=keyOf(name),cur=null;Object.keys(votes).forEach(function(n){if(keyOf(n)===k)cur=n;});
  if(cur&&(votes[cur].t||0)>=t)return;
  if(cur)delete votes[cur];
  if(v.remove)return;
  votes[name]={games:(v.games||[]).map(String).filter(function(g){return VALID[g];}),note:String(v.note||'').slice(0,140),t:t};
}
function parseFeed(txt){txt.split('\n').forEach(function(line){var m;try{m=JSON.parse(line);}catch(e){return;}if(!m||m.event!=='message')return;var v;try{v=JSON.parse(m.message);}catch(e){return;}if(v&&typeof v==='object')apply(v,m.time||0);});}
function esc(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;');}
/* the TVs over the bar */
function tvShow(i,g){
  var G=document.getElementById('tv'+i); if(!G) return; var d=G.querySelector('.tvd'),t=G.querySelector('.tvt'),n=G.querySelector('.tvn'),s=document.getElementById('sn'+i);
  d.textContent=g.day.slice(0,3).toUpperCase()+' '+g.date.toUpperCase()+' · '+g.time;
  if(g.kc){t.setAttribute('class','tvt no');t.textContent='NO PEANUT';n.textContent='CHIEFS NIGHT';s.setAttribute('opacity','0.45');}
  else{t.setAttribute('class','tvt');t.innerHTML=esc(g.away)+'<tspan class="at" dx="5" dy="-3">at</tspan><tspan dx="5" dy="3">'+esc(g.home)+'</tspan>';n.textContent=(NAMES[g.away]||g.away)+' at '+(NAMES[g.home]||g.home);s.setAttribute('opacity','0');}
}
function flick(i,g){var s=document.getElementById('sn'+i);s.setAttribute('opacity','0.95');setTimeout(function(){tvShow(i,g);},130);}
var ST=document.getElementById('stage');if(ST){var HR=ST.parentNode;var fit=function(){ST.style.transform='scale('+(HR.clientWidth/__HW__)+')';};fit();window.addEventListener('resize',fit);}
var ADS=document.getElementById('ads');
if(ADS){(function(){
  var sl=[].slice.call(ADS.querySelectorAll('.ad')),st=document.getElementById('tvst'),k=0,tm=0,calm=window.matchMedia&&matchMedia('(prefers-reduced-motion:reduce)').matches;
  var g=GAMES.filter(function(x){return !x.kc&&x.ts>Date.now();})[0],snf=document.getElementById('adsnf');
  if(g){document.getElementById('adsnft').innerHTML=esc(NAMES[g.away]||g.away)+'<span class="at">at</span>'+esc(NAMES[g.home]||g.home);document.getElementById('adsnfd').textContent=g.day+' · '+g.time;var H=document.getElementById('adsnft'),fitT=function(){var fs=38;H.style.fontSize=fs+'px';while(fs>18&&H.scrollWidth>ADS.offsetWidth*0.9){fs-=2;H.style.fontSize=fs+'px';}};fitT();if(document.fonts&&document.fonts.ready)document.fonts.ready.then(fitT);}
  else sl=sl.filter(function(x){return x!==snf;});
  function hold(){return k===0?8000:6000;}
  function go(){
    clearTimeout(tm);
    var swap=function(){sl[k].classList.remove('on');k=(k+1)%sl.length;sl[k].classList.add('on');};
    if(calm){swap();}else{st.classList.add('on');setTimeout(swap,150);setTimeout(function(){st.classList.remove('on');},330);}
    tm=setTimeout(go,hold()+(calm?4000:0));
  }
  tm=setTimeout(go,hold());
  ADS.addEventListener('click',go);
})();}
var tvk=0; for(var i=0;i<TVN;i++) tvShow(i,GAMES[i%GAMES.length]);
if(TVN&&GAMES.length>TVN) setInterval(function(){tvk=(tvk+TVN)%GAMES.length;for(var i=0;i<TVN;i++)(function(i){setTimeout(function(){flick(i,GAMES[(tvk+i)%GAMES.length]);},i*170);})(i);},5500);
/* the sheet */
function marks(n){
  if(!n)return '';var groups=Math.ceil(n/5),w=groups*27,h='<svg class="tally" viewBox="0 0 '+w+' 24" width="'+w+'" height="24" aria-label="'+n+'">';
  for(var i=0;i<n;i++){var g=Math.floor(i/5),k=i%5,x0=g*27+4;
    if(k<5&&k!==4){var x=x0+k*5.2,t=((i*7)%5-2)*0.7;h+='<path d="M'+(x+t).toFixed(1)+',3 L'+(x-t).toFixed(1)+',21"/>';}
    else{h+='<path d="M'+(x0-1)+',19 L'+(x0+18)+',4"/>';}}
  return h+'</svg>';
}
function ord(d){d=parseInt(d,10);var s=['th','st','nd','rd'],v=d%100;return d+(s[(v-20)%10]||s[v]||s[0]);}
function render(){
  var names=Object.keys(votes).sort(function(a,b){return a.localeCompare(b);});
  var who={},counts={};GAMES.forEach(function(g){who[g.id]=names.filter(function(n){return votes[n].games.indexOf(g.id)>=0;});counts[g.id]=g.kc?-1:who[g.id].length;});
  var best={};MONTHS.forEach(function(m){var gs=GAMES.filter(function(g){return g.month===m&&!g.kc;}),mx=0;gs.forEach(function(g){if(counts[g.id]>mx)mx=counts[g.id];});best[m]=mx>0?gs.filter(function(g){return counts[g.id]===mx;}):[];});
  function isWin(g){return best[g.month].some(function(x){return x.id===g.id;});}
  SUB.textContent=names.length?names.length+(names.length===1?' name':' names')+' in so far':'Nobody has signed in';
  var sofar=MONTHS.map(function(m){var gs=best[m];return '<b>'+esc(m.slice(0,3))+'</b> '+(!gs.length?'nobody yet':gs.length===1?'the '+ord(gs[0].date.split(' ')[1]):'tied '+gs.map(function(g){return ord(g.date.split(' ')[1]);}).join(' / '));}).join(' &middot; ');
  var h=names.length?'<div class="sofar">'+sofar+'</div>':'';
  MONTHS.forEach(function(m){
    h+='<div class="tm"><h3>'+esc(m)+'</h3>';
    GAMES.filter(function(g){return g.month===m;}).forEach(function(g){
      if(g.kc){h+='<div class="tr kc"><div class="l1"><b class="dt">'+esc(g.date)+'</b><span class="mu">'+esc(g.away+' at '+g.home)+'</span><span class="kct">Chiefs night, no Peanut</span></div></div>';return;}
      var n=counts[g.id],win=isWin(g);
      h+='<div class="tr'+(win?' win':'')+'"><div class="l1"><b class="dt">'+esc(g.date)+'</b><span class="mu">'+esc(g.away+' at '+g.home)+'</span><span class="tw">'+(n?marks(n):'<span class="nobody">nobody yet</span>')+'</span>'+(n?'<b class="ct">'+n+'</b>':'')+(win?'<i class="stamp">'+(best[m].length>1?'Tied':'The pick')+'</i>':'')+'</div>'
        +(n?'<div class="l2">'+who[g.id].map(function(x){return '<span class="chip">'+esc(x)+'</span>';}).join('')+'</div>':'')+'</div>';
    });
    h+='</div>';
  });
  GRID.innerHTML=h;
  var MP=document.getElementById('months');if(MP)MP.innerHTML=MONTHS.map(function(m){var gs=best[m];if(gs.length!==1)return '<div class="mo2"><b>'+esc(m.slice(0,3))+'</b><span class="dec tbd">TBD</span></div>';var g=gs[0];return '<div class="mo2 on"><b>'+esc(m.slice(0,3))+'</b><span class="dec">'+esc(g.day.split(',')[0].slice(0,3)+' '+g.date)+'</span><small>'+esc(g.away+' at '+g.home)+'</small><em>'+esc(who[g.id].join(', '))+'</em></div>';}).join('');
  var notes=names.filter(function(n){return votes[n].note;}).map(function(n){return '<div><b>'+esc(n)+':</b> '+esc(votes[n].note)+'</div>';}).join('');
  PICK.innerHTML=notes?'<div class="pick note2"><div class="nh">Notes on the tab</div>'+notes+'</div>':'';
}
function load(){
  var a=fetch('votes.json?t='+Date.now(),{cache:'no-store'}).then(function(r){return r.ok?r.json():{votes:{}};}).catch(function(){return {votes:{}};});
  var b=fetch(NTFY+'/json?poll=1&since=all',{cache:'no-store'}).then(function(r){return r.text();}).catch(function(){return null;});
  Promise.all([a,b]).then(function(res){
    votes={};var j=res[0]||{};Object.keys(j.votes||{}).forEach(function(n){var v=j.votes[n]||{};apply({name:n,games:v.games,note:v.note},v.t||0);});
    if(res[1]!==null)parseFeed(res[1]);
    render();if(res[1]===null)SUB.textContent='Could not reach the list. Showing what was saved.';
    var mine=null;Object.keys(votes).forEach(function(n){if(keyOf(n)===keyOf(NM.value))mine=votes[n];});
    if(mine){[].forEach.call(F.querySelectorAll('input[name=g]'),function(b){b.checked=mine.games.indexOf(b.value)>=0;});F.note.value=mine.note||'';}
  });
}
function send(payload,ok,fail){
  fetch(NTFY,{method:'POST',body:JSON.stringify(payload)}).then(function(r){if(!r.ok)throw new Error('post');return r.json();}).then(function(m){apply(payload,(m&&m.time)||Math.floor(Date.now()/1000));render();ok();}).catch(fail);
}
F.addEventListener('submit',function(e){
  e.preventDefault();var name=NM.value.trim();if(!name){NM.focus();return;}
  var games=[].map.call(F.querySelectorAll('input[name=g]:checked'),function(b){return b.value;});
  try{localStorage.setItem('peanut:name',name);}catch(err){}
  var btn=F.querySelector('.btn');btn.disabled=true;MSG.textContent='Writing it down';
  send({v:1,name:name,games:games,note:F.note.value.trim()},function(){MSG.textContent=games.length?'You\'re on the list.':'Marked you down for none of them. Cold.';btn.disabled=false;},function(){MSG.textContent='That did not go through. Try again.';btn.disabled=false;});
});
document.getElementById('off').addEventListener('click',function(e){
  e.preventDefault();var name=NM.value.trim();if(!name){NM.focus();return;}
  MSG.textContent='Crossing you off';
  send({v:1,name:name,remove:true},function(){MSG.textContent='Off the list.';[].forEach.call(F.querySelectorAll('input[name=g]'),function(b){b.checked=false;});F.note.value='';},function(){MSG.textContent='That did not go through. Try again.';});
});
load();
})();
'''.replace('__TOPIC__', json.dumps(TOPIC)).replace('__HW__', str(HW)).replace('__GAMES__', json.dumps(games)).replace('__MONTHS__', json.dumps(months)).replace('__NAMES__', json.dumps(NAMES)).replace('__TVN__', str(0 if ADS else len(TVS)))

inner = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex,nofollow"><title>Peanut Night</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fredericka+the+Great&family=Permanent+Marker&family=Caveat:wght@600;700&family=Oswald:wght@500;700&display=swap">
<style>{CSS}</style></head><body>{PNUT}
<div class="room">
<div class="hero">{tv_overlay()}<div class="months" id="months">{months_panel()}</div></div>
<div class="wallzone">
<form class="board" id="f" autocomplete="off">
<h2>Which nights can you make?</h2>
<p class="lead">Check every one you'd show up for. One night a month gets picked; the one with the most names wins. <u>Chiefs nights are off the menu.</u></p>
<div class="who"><label for="nm">Name on the tab:</label><input id="nm" name="name" maxlength="40" placeholder="first name" required></div>
{form_months}
<input class="note" name="note" maxlength="140" placeholder="anything else (a plus one, a night you'd be late, who's driving)">
<button class="btn" type="submit">Put me on the list</button>
<div class="msg" id="msg"></div>
<a href="#" id="off" class="off">Cross my name off the list</a>
</form>
<div class="tray"><i style="left:14px;width:26px;transform:rotate(-3deg)"></i><i style="left:46px;width:18px;transform:rotate(5deg)"></i><i class="e" style="right:16px"></i></div>
<div class="cork"><span class="pin" style="left:18px;top:12px"></span><span class="pin b" style="right:22px;top:16px"></span>
<div class="sheet"><h2>Who's in, and when</h2><div class="sub2" id="sub2">Loading the list</div><div class="grid" id="grid"></div><div id="pick"></div></div></div>
</div>
<div class="floor"></div>
<div class="foot">Your tab stays open &middot; <a href="../index.html">back to the bar</a></div>
</div>
<script>{JS}</script></body></html>"""

PERSIST = """\"\"\"Folds the Peanut Night votes posted to ntfy.sh into votes.json so they outlive ntfy's 12-hour cache.
Run by .github/workflows/peanut-votes.yml; safe to run by hand from the repo root: python3 peanut/persist.py\"\"\"
import json, os, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TOPIC = json.load(open(os.path.join(HERE, 'topic.json')))['topic']
PATH = os.path.join(HERE, 'votes.json')
data = json.load(open(PATH)) if os.path.exists(PATH) else {'updated': 0, 'votes': {}}
votes = data.setdefault('votes', {}); before = json.dumps(votes, sort_keys=True)

raw = urllib.request.urlopen(f'https://ntfy.sh/{TOPIC}/json?poll=1&since=all', timeout=30).read().decode('utf-8', 'replace')
msgs = []
for line in raw.splitlines():
    try: m = json.loads(line)
    except ValueError: continue
    if m.get('event') != 'message': continue
    try: v = json.loads(m.get('message', ''))
    except ValueError: continue
    if isinstance(v, dict): msgs.append((int(m.get('time', 0)), v))
for t, v in sorted(msgs, key=lambda x: x[0]):
    name = str(v.get('name', '')).strip()[:40]
    if not name: continue
    cur = next((n for n in votes if n.lower() == name.lower()), None)
    if cur and int(votes[cur].get('t', 0)) >= t: continue
    if cur: del votes[cur]
    if v.get('remove'): continue
    votes[name] = {'games': [str(g)[:12] for g in (v.get('games') or [])][:40], 'note': str(v.get('note', ''))[:140], 't': t}
if json.dumps(votes, sort_keys=True) != before:
    data['updated'] = int(time.time())
    json.dump(data, open(PATH, 'w'), indent=1, sort_keys=True)
    print(f'votes.json updated: {len(votes)} names')
else:
    print('no change')
"""

WORKFLOW = """# Keeps the Peanut Night votes. ntfy.sh only remembers messages for 12 hours, so every few hours this folds them into
# peanut/votes.json. Runs on its own; "Run workflow" on the Actions tab forces one.
name: Peanut votes
on:
  schedule:
    - cron: '23 */3 * * *'
  workflow_dispatch:
permissions:
  contents: write
jobs:
  persist:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python3 peanut/persist.py
      - run: |
          if ! git diff --quiet -- peanut/votes.json; then
            git config user.name "peanut-night"
            git config user.email "peanut-night@users.noreply.github.com"
            git add peanut/votes.json
            git commit -m "Peanut votes"
            git push
          fi
"""

# ---------------- lock the door ----------------
kb = hashlib.pbkdf2_hmac('sha256', ''.join(PASSPHRASE.lower().split()).encode(), bytes.fromhex(SALT), 200000, 48)
key, iv = kb[:32].hex(), kb[32:].hex()
enc = subprocess.run(['openssl', 'enc', '-aes-256-cbc', '-K', key, '-iv', iv, '-nosalt'], input=inner.encode(), capture_output=True, check=True).stdout
blob = base64.b64encode(enc).decode()
check = hashlib.sha256(kb).hexdigest()[:16]

DOOR_CSS = '''
:root{color-scheme:dark}*{box-sizing:border-box}
html,body{height:100%}
body{margin:0;min-height:100vh;background:#0c0804 url(img/door.jpg) center top/auto 100% no-repeat;color:#e9dcc3;font-family:Oswald,sans-serif;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;padding:24px 16px calc(7vh + env(safe-area-inset-bottom,0px))}
.hall{position:relative;width:100%;max-width:300px;text-align:center}
h1{font-family:"Permanent Marker",cursive;font-weight:400;font-size:28px;margin:0 0 10px;color:#fff;text-shadow:0 0 12px #ffb34788,0 2px 4px #000}
form{display:flex;gap:8px;justify-content:center}
input{flex:1;min-width:0;background:#1b120bdd;border:2px solid #6b4423;color:#fff;font-family:"Permanent Marker",cursive;font-size:20px;padding:10px 12px;border-radius:6px;outline:none;text-align:center;box-shadow:0 8px 20px #000a}
input:focus{border-color:#ffb347}
button{background:linear-gradient(#a52a2a,#7a1515);color:#fff;border:0;border-radius:6px;padding:10px 16px;font-family:Oswald,sans-serif;font-weight:700;letter-spacing:.12em;text-transform:uppercase;cursor:pointer;box-shadow:0 5px 0 #5c1010,0 8px 16px #000a}
.err{min-height:20px;margin-top:12px;font-family:"Permanent Marker",cursive;color:#ff8a80;font-size:15px;text-shadow:0 1px 3px #000}
.sm{margin-top:24px;font-size:10px;letter-spacing:.2em;color:#9a8a76;text-transform:uppercase;text-shadow:0 1px 3px #000}
'''
door = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex,nofollow"><title>Back door</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Permanent+Marker&family=Oswald:wght@500;700&display=swap">
<style>{DOOR_CSS}</style></head><body><div class="hall">
<h1>What's the word?</h1>
<form id="d"><input id="w" type="password" autocapitalize="none" autocomplete="off" placeholder="the word"><button type="submit">In</button></form>
<div class="err" id="e"></div>
<div class="sm">Peanut Night &middot; the smell of the fryer means you're close</div>
</div>
<script>
(function(){{
var SALT="{SALT}",CHECK="{check}",BLOB="{blob}";
var E=document.getElementById('e'),W=document.getElementById('w');
function hex(b){{return [].map.call(new Uint8Array(b),function(x){{return ('0'+x.toString(16)).slice(-2);}}).join('');}}
function h2b(h){{var a=new Uint8Array(h.length/2);for(var i=0;i<a.length;i++)a[i]=parseInt(h.substr(i*2,2),16);return a;}}
function b64(s){{var r=atob(s),a=new Uint8Array(r.length);for(var i=0;i<r.length;i++)a[i]=r.charCodeAt(i);return a;}}
function open(word,remember){{
  var enc=new TextEncoder();
  word=String(word||'').toLowerCase().replace(/\\s+/g,'');
  return crypto.subtle.importKey('raw',enc.encode(word),'PBKDF2',false,['deriveBits']).then(function(k){{
    return crypto.subtle.deriveBits({{name:'PBKDF2',hash:'SHA-256',salt:h2b(SALT),iterations:200000}},k,384);
  }}).then(function(bits){{
    return crypto.subtle.digest('SHA-256',bits).then(function(d){{
      if(hex(d).slice(0,16)!==CHECK)throw new Error('word');
      var kb=new Uint8Array(bits);
      return crypto.subtle.importKey('raw',kb.slice(0,32),{{name:'AES-CBC'}},false,['decrypt']).then(function(key){{return crypto.subtle.decrypt({{name:'AES-CBC',iv:kb.slice(32,48)}},key,b64(BLOB));}});
    }});
  }}).then(function(plain){{
    if(remember){{try{{localStorage.setItem('peanut:word',word);}}catch(e){{}}}}
    var html=new TextDecoder().decode(plain);document.open();document.write(html);document.close();
  }});
}}
document.getElementById('d').addEventListener('submit',function(ev){{ev.preventDefault();E.textContent='';open(W.value,true).catch(function(){{E.textContent='Not it.';W.select();}});}});
var saved='';try{{saved=localStorage.getItem('peanut:word')||'';}}catch(e){{}}
if(saved)open(saved,false).catch(function(){{W.focus();}});else W.focus();
}})();
</script></body></html>"""

# every image URL carries a hash of the file, so a phone that cached the old room never shows it again
import re as _re
def _stamp(html):
    def rep(m):
        f = os.path.join(IMG, m.group(1))
        return 'img/' + m.group(1) + ('?v=' + hashlib.md5(open(f, 'rb').read()).hexdigest()[:8] if os.path.exists(f) else '')
    return _re.sub(r'img/([A-Za-z0-9_-]+\.(?:jpg|png))', rep, html)
door = _stamp(door); inner = _stamp(inner)
# the room page is encrypted after stamping, so redo the blob
enc = subprocess.run(['openssl', 'enc', '-aes-256-cbc', '-K', key, '-iv', iv, '-nosalt'], input=inner.encode(), capture_output=True, check=True).stdout
door = door.replace(blob, base64.b64encode(enc).decode())
os.makedirs(OUT_DIR, exist_ok=True)
open(OUT, 'w').write(door)
json.dump({'topic': TOPIC}, open(os.path.join(OUT_DIR, 'topic.json'), 'w'))
if not os.path.exists(os.path.join(OUT_DIR, 'votes.json')):
    json.dump({'updated': 0, 'votes': {}}, open(os.path.join(OUT_DIR, 'votes.json'), 'w'))
open(os.path.join(OUT_DIR, 'persist.py'), 'w').write(PERSIST)
wf = os.path.join(OUT_DIR, '..', '.github', 'workflows'); os.makedirs(wf, exist_ok=True)
open(os.path.join(wf, 'peanut-votes.yml'), 'w').write(WORKFLOW)
print(f'peanut: {OUT} {len(door) // 1024} KB, {len(games)} games ({sum(1 for g in games if g["kc"])} Chiefs nights), topic {TOPIC}, word "{PASSPHRASE}"')
