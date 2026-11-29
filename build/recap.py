"""The weekly report card (2026-11-16): the picture Ian posts in the chat each week, made by the site.

For every scored week it writes a card page (site/recap/wkN.html: the top three scorers on a podium, one line on who took the $50,
and the Ice report with a check for every Ice that has a photo on file) and renders it to a picture (site/recap/wkN.png) with
headless Chrome, when Chrome is installed. site/recap.html shows the latest picture with Save and Share buttons and the earlier weeks.

  python3 build/recap.py            writes into site/ (build/site.py runs this at the end)
  python3 build/recap.py --out DIR  writes into DIR instead (for a look before publishing)
"""
import json, os, sys, glob, html, subprocess, shutil

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.abspath(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else os.path.join(ROOT, 'site')
IMG = os.path.join(HERE, 'photos'); CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
S = json.load(open(os.path.join(ROOT, 'data', 'season.json'))); SEASON = S['league']['season']
e = html.escape
def slug(n): return n.lower().replace(' ', '-')
def paid(owner, wk): return bool(glob.glob(os.path.join(IMG, 'ice-%s-wk%d*' % (owner.lower().replace(' ', ''), wk))) or glob.glob(os.path.join(IMG, 'wall', '%s-wk%d-%s*' % (SEASON, wk, slug(owner)))))
def face(o):
    src = os.path.join(IMG, 'feeds', slug(o) + '.jpg')
    if os.path.exists(src): shutil.copy(src, os.path.join(OUT, 'recap', 'f-%s.jpg' % slug(o))); return 'f-%s.jpg' % slug(o)
    return ''
def lede(top):
    (a, pa), (b, pb) = top[0], top[1]; d = pa - pb
    how = 'by %.2f, the narrowest of margins' % d if d < 1 else 'by %.2f' % d if d < 10 else 'by %.1f, and it was never close' % d
    return '%s took the high score and the $50 over %s %s.' % (a, b, how)

CSS = '''*{box-sizing:border-box}html,body{margin:0;background:#1c1917}body{width:540px;font-family:Archivo,system-ui,sans-serif;color:#f5efe3}
.c{padding:26px 28px 24px}.hd{display:flex;justify-content:space-between;align-items:baseline;border-bottom:2px solid #f5efe3;padding-bottom:12px}
.hd b{font:400 19px "Archivo Black",sans-serif;text-transform:uppercase}.hd span{font:700 12px Archivo,sans-serif;letter-spacing:.18em;text-transform:uppercase;color:#ff6a5c}
h1{margin:18px 0 0;font:400 44px/.95 "Archivo Black",sans-serif;text-transform:uppercase;letter-spacing:-.01em}
.pod{display:grid;grid-template-columns:1fr 1.25fr 1fr;gap:12px;align-items:end;margin:26px 0 18px}
.p{text-align:center}.p .n{font:400 22px "Archivo Black",sans-serif;color:#a8a29e}.p.first .n{font-size:30px;color:#f5efe3}
.p .ph{position:relative;aspect-ratio:1;border-radius:50%;margin:8px auto 10px;background:#2a2623 center 20%/cover;box-shadow:0 0 0 3px #57534e;width:86%}
.p.first .ph{width:100%;box-shadow:0 0 0 4px #b3261e}.p.first .ph:after{content:"$50";position:absolute;right:-6px;bottom:2px;background:#b3261e;color:#fff;font:400 15px "Archivo Black",sans-serif;padding:5px 10px 4px;border-radius:99px}
.p b{display:block;font:400 21px "Archivo Black",sans-serif;text-transform:uppercase}.p.first b{font-size:26px}.p i{display:block;font:600 17px Archivo,sans-serif;font-style:normal;color:#d6d0c4;font-variant-numeric:tabular-nums}
.say{margin:0;font:500 18px/1.4 Archivo,sans-serif;color:#f5efe3}
.ice{margin-top:22px;border-top:1px solid #f5efe344;padding-top:16px}.ice h2{margin:0 0 10px;font:400 20px "Archivo Black",sans-serif;text-transform:uppercase;color:#4ab3ff}
.r{display:grid;grid-template-columns:44px 1fr auto;gap:12px;align-items:center;padding:8px 0}.r .ph{width:44px;height:44px;border-radius:50%;background:#2a2623 center 20%/cover;box-shadow:0 0 0 2px #2f9df0}
.r b{display:block;font:400 18px "Archivo Black",sans-serif;text-transform:uppercase}.r span{display:block;font:500 15px Archivo,sans-serif;color:#d6d0c4}
.tg{font:700 12px Archivo,sans-serif;letter-spacing:.1em;text-transform:uppercase;padding:6px 12px 5px;border-radius:99px;border:2px solid #2f9df0;color:#4ab3ff;white-space:nowrap}
.tg.ok{background:#2e9e68;border-color:#2e9e68;color:#fff}.tg.ok:before{content:"";display:inline-block;width:5px;height:10px;border:solid #fff;border-width:0 2.5px 2.5px 0;transform:rotate(45deg);margin:0 8px 1px 2px}
.none{font:500 17px Archivo,sans-serif;color:#d6d0c4}.ft{margin-top:20px;font:600 11px Archivo,sans-serif;letter-spacing:.16em;text-transform:uppercase;color:#78716c;display:flex;justify-content:space-between}'''
FONT = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo+Black&family=Archivo:wght@500;600;700&display=swap">'

def card(w):
    wk = w['week']; top = sorted(((o, t['pts']) for o, t in w['teams'].items()), key=lambda x: -x[1])[:3]
    def pod(i, cls=''):
        o, p = top[i]; f = face(o)
        return '<div class="p %s"><div class="n">%d</div><div class="ph"%s></div><b>%s</b><i>%.2f</i></div>' % (cls, i + 1, (' style="background-image:url(%s)"' % f) if f else '', e(o), p)
    ices = sorted(w.get('ices', []), key=lambda i: i.get('pts', 0)); rows = ''
    for i in ices:
        f = face(i['owner']); ok = paid(i['owner'], wk)
        rows += ('<div class="r"><div class="ph"%s></div><div><b>%s</b><span>%s, %.1f</span></div><span class="tg%s">%s</span></div>'
                 % ((' style="background-image:url(%s)"' % f) if f else '', e(i['owner']), e(i['player'] if str(i.get('id')) != '0' else 'Empty slot'), i.get('pts', 0) or 0, ' ok' if ok else '', 'Paid' if ok else 'Owes one'))
    body = ('<div class="c"><div class="hd"><b>BS&amp;MB</b><span>Week %d report &middot; %s</span></div><h1>Week %d</h1>' % (wk, SEASON, wk)
            + '<div class="pod">' + pod(1) + pod(0, 'first') + pod(2) + '</div><p class="say">%s</p>' % e(lede(top))
            + '<div class="ice"><h2>Ice report</h2>' + (rows or '<div class="none">Nobody was Iced this week.</div>') + '</div>'
            + '<div class="ft"><span>bloodsweatandminibeers.com</span><span>Bad moves get iced</span></div></div>')
    h = 556 + (52 if len(lede(top)) > 62 else 26) + (60 * len(ices) if ices else 42)      # the card's height in CSS pixels, for the picture
    return '<!doctype html><html><head><meta charset="utf-8"><meta name="robots" content="noindex">' + FONT + '<style>' + CSS + '</style></head><body>' + body + '</body></html>', h

os.makedirs(os.path.join(OUT, 'recap'), exist_ok=True)
weeks = [w for w in S['weeks'] if w.get('teams')]; made = 0
# The week that just ended is not in season.json until the weekly pull, so once the radar says the week is over (not live, no kickoff
# left) its scores come straight from Sleeper and its Ices from the Scoreboard's own list. Checked at most every 30 minutes.
import time, urllib.request
def load(p, d=None):
    try: return json.load(open(os.path.join(ROOT, p)))
    except Exception: return d
RS = load('data/radar_status.json', {}) or {}; CW = S['league']['current_week']; FINAL = False
OVER = bool(RS.get('over')) or (not RS.get('live') and not RS.get('next_ms')) or bool(os.environ.get('MBM_RECAP_FORCE'))      # MBM_RECAP_FORCE=1 rehearses the end of the week
if RS.get('week') == CW and OVER and CW > (weeks[-1]['week'] if weeks else 0):
    cache = os.path.join(OUT, 'recap', 'wk%d.json' % CW); m = load(os.path.relpath(cache, ROOT)) if os.path.exists(cache) else None
    if not m or time.time() - os.path.getmtime(cache) > 1800:
        try:
            lid = (load('data/raw/league.json') or {}).get('league_id')
            m = json.load(urllib.request.urlopen(urllib.request.Request('https://api.sleeper.app/v1/league/%s/matchups/%d' % (lid, CW), headers={'User-Agent': 'Mozilla/5.0'}), timeout=30))
            os.makedirs(os.path.dirname(cache), exist_ok=True); json.dump(m, open(cache, 'w'))
        except Exception as ex: print('recap: could not read week', CW, ex)
    if m:
        teams = {S['owners'][str(t['roster_id'])]: {'pts': t.get('points') or 0} for t in m if str(t.get('roster_id')) in S['owners']}
        iced = [{'owner': i['owner'], 'player': i.get('p') or 'Empty slot', 'id': i.get('id') or '0', 'pts': i.get('pts', 0)} for i in (load('data/wire_wk%d.json' % CW, {}) or {}).get('iced', [])]
        if len(teams) == len(S['owners']) and any(t['pts'] for t in teams.values()): weeks.append({'week': CW, 'teams': teams, 'ices': iced}); FINAL = True
for w in weeks:
    doc, h = card(w); p = os.path.join(OUT, 'recap', 'wk%d.html' % w['week']); png = p[:-5] + '.png'
    old = open(p).read() if os.path.exists(p) else ''
    if doc != old or not os.path.exists(png):
        open(p, 'w').write(doc)
        if os.path.exists(CHROME):       # the picture: the card page at twice its size, so it is sharp in the chat
            try:
                subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-sandbox', '--allow-file-access-from-files', '--force-device-scale-factor=2',
                                '--virtual-time-budget=6000', '--window-size=540,%d' % h, '--screenshot=' + png, 'file://' + p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60); made += 1
            except Exception as ex: print('recap: no picture for week', w['week'], ex)
last = weeks[-1]['week'] if weeks else 0
PAGE = '''*{box-sizing:border-box}body{margin:0;background:#1c1917;color:#f5efe3;font-family:Archivo,system-ui,sans-serif}.w{max-width:560px;margin:0 auto;padding:22px 16px 60px}
.k{font:700 11px Archivo,sans-serif;letter-spacing:.18em;text-transform:uppercase;color:#ff6a5c}h1{margin:8px 0 8px;font:400 38px/.95 "Archivo Black",sans-serif;text-transform:uppercase}
p{margin:0 0 16px;font:500 15.5px/1.45 Archivo,sans-serif;color:#d6d0c4}img.card{display:block;width:100%;border-radius:16px;box-shadow:0 0 0 1px #44403c}
.bt{display:flex;gap:10px;margin:14px 0 26px}.bt a,.bt button{flex:1;text-align:center;font:700 13px Archivo,sans-serif;letter-spacing:.06em;text-transform:uppercase;padding:13px 10px;border-radius:99px;border:0;background:#b3261e;color:#fff;text-decoration:none;cursor:pointer}
.bt a.g{background:none;border:1.5px solid #f5efe388}h2{margin:0 0 10px;font:400 18px "Archivo Black",sans-serif;text-transform:uppercase}
.wk{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}.wk a{display:block;text-align:center;padding:10px 0 9px;border-radius:12px;background:#2a2623;color:#f5efe3;text-decoration:none;font:700 13px Archivo,sans-serif}.wk a.on{background:#f5efe3;color:#1c1917}'''
JS = ('<script>(function(){var W=%d,i=document.getElementById("card"),s=document.getElementById("save"),b=document.getElementById("share"),t=document.getElementById("wt");'
      'function show(n){W=n;i.src="recap/wk"+n+".png";s.href=i.src;s.setAttribute("download","bsmb-week-"+n+".png");t.textContent="Week "+n;'
      '[].forEach.call(document.querySelectorAll(".wk a"),function(a){a.classList.toggle("on",+a.dataset.w===n)})}'
      'document.querySelector(".wk").addEventListener("click",function(e){var a=e.target.closest("a");if(!a)return;e.preventDefault();show(+a.dataset.w);window.scrollTo(0,0)});'
      'if(!(navigator.canShare&&window.File))b.style.display="none";'
      'b.addEventListener("click",function(){fetch(i.src).then(function(r){return r.blob()}).then(function(bl){var f=new File([bl],"bsmb-week-"+W+".png",{type:"image/png"});'
      'if(navigator.canShare({files:[f]}))return navigator.share({files:[f]})}).catch(function(){})});var m=location.hash.match(/wk(\\d+)/);if(m)show(+m[1])})();</script>') % last
page = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="robots" content="noindex"><title>Weekly Report</title>'
        + FONT + '<style>' + PAGE + '</style></head><body><div class="w"><span class="k">The weekly report</span><h1 id="wt">Week %d</h1><p>The picture for the group chat. Hold it to save it, or use the buttons.</p>' % last
        + '<img class="card" id="card" src="recap/wk%d.png" alt="Week %d report"><div class="bt"><button id="share">Share</button><a class="g" id="save" href="recap/wk%d.png" download="bsmb-week-%d.png">Save picture</a></div>' % (last, last, last, last)
        + '<h2>Earlier weeks</h2><div class="wk">' + ''.join('<a href="#wk%d" data-w="%d"%s>Week %d</a>' % (w['week'], w['week'], ' class="on"' if w['week'] == last else '', w['week']) for w in reversed(weeks)) + '</div></div>' + JS + '</body></html>')
open(os.path.join(OUT, 'recap.html'), 'w').write(page)
# the Scoreboard shows the picture at its foot once the week it is showing is over
lj = os.path.join(OUT, 'recap', 'latest.json'); new = {'week': last, 'final': FINAL}
old = load(os.path.relpath(lj, ROOT)) if os.path.exists(lj) else None
if not old or {k: old.get(k) for k in new} != new or made: json.dump(dict(new, stamp=int(time.time())), open(lj, 'w')); made = made or 1
print('recap: %d weeks, latest week %d%s -> %s' % (len(weeks), last, ' (final, read live)' if FINAL else '', os.path.join(OUT, 'recap.html')))
print('CHANGED' if made else 'UNCHANGED')
