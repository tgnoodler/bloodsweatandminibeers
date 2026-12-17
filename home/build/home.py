"""The front page (2026-11-16): a real web page in the brand look. A hero on the latest Ice photo with a lede that follows the games,
then one preview each for The Mini Beer Minute and the Front Office, the league's three numbers, and the back issues.

build/site.py gathers the content and calls render(). The live scores are not shown here any more: the Scoreboard's own board
(hub.render('home')) is still placed in the page, hidden, and a small script lifts its live sentences into the hero, so the lede
uses exactly the wording and timing the Scoreboard does. The label above it comes from radar_status.json (live, next kickoff, final)."""
import os, re, glob, base64, html, datetime

def _uri(f):
    return 'data:image/%s;base64,%s' % ('png' if f.lower().endswith('.png') else 'jpeg', base64.b64encode(open(f, 'rb').read()).decode())
def _slug(n): return n.lower().replace(' ', '-')
def _short(h):
    """A long two-part headline keeps its first part on the front page."""
    for sep in (';', ', '):
        i = h.find(sep)
        if 20 <= i <= len(h) - 12: return h[:i]
    return h
def _ord(n): return {1: 'first', 2: 'second', 3: 'third'}.get(n, str(n))

def latest_ice_photo(S, IMG):
    """The most recent week with an Ice photo on file; within it, the Ice with the lowest score. Returns (data uri, owner) or ('', '')."""
    for wk in reversed(S['weeks']):
        best = None
        for i in sorted(wk.get('ices', []), key=lambda i: i.get('pts', 0)):
            fs = sorted(glob.glob(os.path.join(IMG, 'ice-%s-wk%d*.jpg' % (i['owner'].lower().replace(' ', ''), wk['week']))))
            if fs: best = (fs[0], i['owner']); break
        if best: return _uri(best[0]), best[1]
    return '', ''

CSS = '''*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}body{margin:0;background:#f5efe3;color:#1c1917;font-family:Archivo,system-ui,sans-serif}a{color:inherit;text-decoration:none}
.hero{position:relative;min-height:540px;color:#fff;overflow:hidden;display:flex;align-items:flex-end;background:#1c1917}.hero .im{position:absolute;inset:0;background-size:cover;background-position:center 12%}
.hero:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,#0003 0,#0000 30%,#000d 100%)}.hero .vs{position:absolute;left:0;right:0;top:0;height:64%;display:none}.hero .vs i{position:absolute;top:0;bottom:0;width:50%;background:#1c1917 center 20%/cover no-repeat}.hero .vs i.a{left:0}.hero .vs i.b{right:0;border-left:2px solid #1c1917}.hero .vs:after{content:"";position:absolute;left:0;right:0;bottom:0;height:42%;background:linear-gradient(180deg,#1c191700,#1c1917)}.hero .vs b{position:absolute;z-index:2;left:14px;bottom:30%;font:700 11px Archivo,sans-serif;letter-spacing:.18em;text-transform:uppercase;color:#fff;text-shadow:0 1px 6px #000c}.hero.two .im{display:none}.hero.two .vs{display:block}@media(min-width:700px){.hero .vs{height:100%}.hero .vs:after{display:none}.hero .vs b{left:22px;top:66px;bottom:auto}}
.hero .t{position:relative;z-index:2;width:100%;max-width:760px;margin:0 auto;padding:26px 18px}
.kk{font:700 11px Archivo,sans-serif;letter-spacing:.18em;text-transform:uppercase}.kk .dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:7px;vertical-align:1px;background:#ffb020}.kk .dot.live{background:#ff4136;box-shadow:0 0 8px #ff4136}.kk .dot.off{display:none}
.hero h1{margin:8px 0 10px;font:400 clamp(30px,9.6vw,42px)/1 "Archivo Black",sans-serif;letter-spacing:-.01em}.hero p{margin:0 0 16px;font:500 15.5px/1.4 Archivo,sans-serif;color:#f1ece4;min-height:1px}
.btns{display:flex;flex-wrap:wrap;gap:10px;align-items:center}.btn{display:inline-block;background:#b3261e;color:#fff;font:700 13px Archivo,sans-serif;letter-spacing:.06em;text-transform:uppercase;padding:13px 20px;border-radius:99px}
.btn.ghost{background:#1c1917b8;border:1.5px solid #ffffff99;padding:11.5px 18px}
.wrap{max-width:760px;margin:0 auto}.sec{display:block;padding:34px 18px 8px}.sec .k{font:700 11px Archivo,sans-serif;letter-spacing:.18em;text-transform:uppercase;color:#b3261e}
.sec h2{margin:8px 0 10px;font:400 30px/1.02 "Archivo Black",sans-serif;text-transform:uppercase;letter-spacing:-.01em}.sec p{margin:0 0 14px;font:500 15.5px/1.5 Archivo,sans-serif;color:#44403c}
.sec .ph{display:block;width:100%;height:230px;object-fit:cover;object-position:center 25%;border-radius:14px;margin-bottom:18px;background:#ddd4c3}.sec .ph.round{object-position:center 20%}
.lnk{font:700 13px Archivo,sans-serif;letter-spacing:.06em;text-transform:uppercase;color:#b3261e;border-bottom:2px solid #b3261e;padding-bottom:2px}
.tw{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin-bottom:18px}.tw i{position:relative;display:block;aspect-ratio:1;border-radius:10px;background:#ddd4c3 center 20%/cover}
.tw u{position:absolute;left:0;top:0;min-width:22px;text-align:center;text-decoration:none;font:400 13px "Archivo Black",sans-serif;font-style:normal;background:#b3261e;color:#fff;padding:3px 5px 2px;border-radius:10px 0 8px 0}
.band{margin-top:36px;background:#b3261e;color:#fff}.band div.in{max-width:760px;margin:0 auto;display:grid;grid-template-columns:repeat(3,1fr);text-align:center;padding:26px 6px}
.band b{display:block;font:400 25px "Archivo Black",sans-serif}.band i{display:block;font:700 13px Archivo,sans-serif;font-style:normal;margin:3px 0}.band span{font:600 10px Archivo,sans-serif;letter-spacing:.14em;text-transform:uppercase;opacity:.88}
.back{padding:30px 18px 6px}.back h3{margin:0 0 6px;font:400 20px "Archivo Black",sans-serif;text-transform:uppercase}.back a{display:grid;grid-template-columns:64px 1fr;gap:12px;padding:12px 0;border-top:1px solid #1c191722;font:600 14.5px/1.35 Archivo,sans-serif}
.back a span{font:700 11px Archivo,sans-serif;letter-spacing:.1em;text-transform:uppercase;color:#b3261e;padding-top:2px}.back a small{display:block;font:500 12px Archivo,sans-serif;color:#78716c}
footer{margin-top:30px;background:#1c1917;color:#a8a29e;font:500 12px/1.7 Archivo,sans-serif}footer div{max-width:760px;margin:0 auto;padding:26px 18px}footer b{display:block;color:#fff;font:400 15px "Archivo Black",sans-serif;text-transform:uppercase;margin-bottom:6px}footer a{color:#e7e2d9;border-bottom:1px solid #78716c}
.rad{display:block;background:#1c1917;color:#f5efe3}.rad .in{max-width:760px;margin:0 auto;padding:30px 18px 30px}.rad .k{font:700 11px Archivo,sans-serif;letter-spacing:.18em;text-transform:uppercase;color:#ff6a5c}
.rad .k .dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:#ff4136;box-shadow:0 0 8px #ff4136;margin-right:7px;vertical-align:1px}
.rad h2{margin:8px 0 10px;font:400 30px/1.02 "Archivo Black",sans-serif;text-transform:uppercase;letter-spacing:-.01em}.rad p:empty{display:none}.rad p{margin:0 0 16px;font:500 15.5px/1.5 Archivo,sans-serif;color:#d6d0c4}
.rt{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:18px}.rt:empty{display:none}.rt i{position:relative;display:block;aspect-ratio:1/1.1;border-radius:12px;overflow:hidden;background:#2a2623 center 20%/cover;box-shadow:0 0 0 2px var(--tc,#57534e)}
.rt i:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,#0000 45%,#000d)}.rt u{position:absolute;z-index:2;left:6px;top:6px;text-decoration:none;font:400 9.5px "Archivo Black",sans-serif;font-style:normal;text-transform:uppercase;letter-spacing:.06em;color:#fff;background:var(--tc,#57534e);padding:3px 6px 2px;border-radius:99px}
.rt b{position:absolute;z-index:2;left:8px;bottom:7px;font:400 14px "Archivo Black",sans-serif;font-style:normal;text-transform:uppercase;color:#fff}.rad .lnk{color:#ff6a5c;border-bottom-color:#ff6a5c}
#livesrc{display:none!important}
@media(min-width:700px){.hero{min-height:600px}.hero h1{font-size:54px}.sec .ph{height:360px}.tw{grid-template-columns:repeat(6,1fr)}}'''

# The hero follows the hidden Scoreboard board: the closest game still open leads, the next one follows; when every game is final it says so.
JS = '''<script>(function(){var W=__W__,K=document.getElementById("hk"),H=document.getElementById("hh"),P=document.getElementById("hp"),R=document.getElementById("hr"),open=0,rs=null;
function tx(e){return e?e.textContent.replace(/\\s+/g," ").trim():""}
function radar(){fetch("radar.html",{cache:"no-store"}).then(function(r){return r.text()}).then(function(t){var d=new DOMParser().parseFromString(t,"text/html"),h=d.querySelector("header.top h1"),l=d.querySelector("header.top .lede"),k=d.querySelector("header.top .k");if(h)document.getElementById("rl").textContent=tx(h);document.getElementById("rp").textContent=l?tx(l):"";if(k)document.getElementById("rk").innerHTML=(/live/i.test(tx(k))?'<i class="dot"></i>Live &middot; ':"")+"Ice Radar &middot; Week "+W;var o="";[].slice.call(d.querySelectorAll(".board .tile")).slice(0,9).forEach(function(x){var f=x.querySelector("img.face"),tc=(x.getAttribute("style")||"").match(/--tc:([^;]+)/),rb=x.querySelector(".ribbon");o+='<i style="'+(tc?"--tc:"+tc[1]+";":"")+(f?"background-image:url("+f.getAttribute("src")+")":"")+'"><u>'+(rb?tx(rb):x.getAttribute("data-tier")||"")+"</u><b>"+(x.getAttribute("data-owner")||"")+"</b></i>"});document.getElementById("rt").innerHTML=o}).catch(function(){})}
function label(){if(!K)return;var d="off",t="Week "+W;if(rs&&rs.in_play){d="live";t="Live &middot; Week "+W}else if(rs&&rs.next_when&&(open||(rs.week==W&&!rs.over))){d="";t="Next &middot; "+rs.next_when}else if(!open&&rs&&(rs.week!=W||rs.over)){t="Final &middot; Week "+W}
K.innerHTML='<i class="dot '+d+'"></i>'+t}
function rd(x){return x>=1?String(Math.round(x)):x.toFixed(1)}
function line(a){var nm=[].slice.call(a.querySelectorAll(".nm i")).map(tx),sc=[].slice.call(a.querySelectorAll(".sc")).map(function(e){return parseFloat(tx(e))||0}),n=tx(a.querySelector(".need")),fin=/final/i.test(tx(a.querySelector(".st")));
if(nm.length<2)return null;var L=sc[0]>=sc[1]?0:1,T=1-L,d=Math.abs(sc[0]-sc[1]),s,m;
if(fin)s=nm[L]+" beat "+nm[T]+" by "+rd(d)+".";
else if((m=n.match(/([A-Z][A-Za-z ]*?) needs (?:a mere )?([\d.]+)(?: more)? from ([A-Z][A-Za-z.'\- ]+?)[,.]/)))s=m[1]+" needs "+rd(+m[2])+" from "+m[3]+".";
else if((m=n.match(/([A-Z][A-Za-z ]*?) is down ([\d.]+) to [A-Z][A-Za-z ]*? and has ([A-Z][A-Za-z.'\- ]+?) left/)))s=m[1]+" needs "+rd(+m[2])+" from "+m[3]+".";
else if(d<.05)s=nm[0]+" and "+nm[1]+" are tied.";else s=nm[L]+" leads "+nm[T]+" by "+rd(d)+".";
var t=a.querySelector(".tug"),p=t?parseFloat(t.style.getPropertyValue("--p")):50;return {s:s,fin:fin,p:isNaN(p)?50:p,d:d,o:+a.style.order||0,a:a,nm:nm}}
function faces(g){var X=document.querySelector(".hero"),V=X&&X.querySelector(".vs"),im=g.a?g.a.querySelectorAll(".feed img.ph"):[];if(!V)return;if(im.length<2){X.classList.remove("two");return}[0,1].forEach(function(i){var e=V.children[i],u=im[i].getAttribute("src");if(e.getAttribute("data-s")!==u){e.setAttribute("data-s",u);e.style.backgroundImage="url("+u+")"}if(e.firstChild.textContent!==g.nm[i])e.firstChild.textContent=g.nm[i]});X.classList.add("two")}
function paint(){var f=[].slice.call(document.querySelectorAll("#livesrc .fgt")).map(line).filter(function(x){return x&&(x.d>0||x.fin)});if(!f.length)return;
var op=f.filter(function(x){return !x.fin}).sort(function(a,b){return Math.abs(a.p-50)-Math.abs(b.p-50)});open=op.length;
var lead=op[0]||f.slice().sort(function(a,b){return a.d-b.d})[0];if(H.textContent!==lead.s)H.textContent=lead.s;
var rest=(op.length?op.slice(1,3):f.filter(function(x){return x!==lead}).sort(function(a,b){return b.d-a.d}).slice(0,1)).map(function(x){return x.s}).join(" ");if(P.textContent!==rest)P.textContent=rest;faces(lead);label()}
function st(){fetch("radar_status.json",{cache:"no-store"}).then(function(r){return r.json()}).then(function(j){rs=j;label()}).catch(function(){})}
paint();st();radar();setInterval(paint,4000);setInterval(st,60000);setInterval(radar,60000)})();</script>'''

def render(S, RS, latest, issues, liveboard, IMG, lead_src, hs_o, hs_pf, ice_lead, noindex='', hub_fonts=''):
    e = html.escape
    W = S['league']['current_week']; lw = S['league']['last_scored_week']
    photo, who = latest_ice_photo(S, IMG)
    order = sorted(S['standings'], key=lambda r: (-r['allplay'][0] / float(max(1, sum(r['allplay']))), -r['pf']))
    top = order[0]; grid = ''.join('<i style="background-image:url(fo/%s.jpg)" title="%s"><u>%d</u></i>' % (_slug(r['owner']), e(r['owner']), n + 1) for n, r in enumerate(order))
    leader = S['standings'][0]
    LW = int(RS.get('week') or W)      # the labels follow the week the radar is on: the season file can be a week ahead once the week-end build has run
    kick = ('<i class="dot live"></i>Live &middot; Week %d' % LW) if RS.get('in_play') else ('<i class="dot"></i>Next &middot; %s' % e(RS['next_when'])) if RS.get('next_when') else ('<i class="dot off"></i>Week %d' % LW)
    hero = ('<div class="hero">%s<div class="vs"><i class="a"><b></b></i><i class="b"><b></b></i></div><div class="t"><span class="kk" id="hk">%s</span><h1 id="hh">%s leads the league at %d-%d.</h1><p id="hp">%s had the high score in Week %d with %.2f.</p>'
            '<div class="btns"><a class="btn" href="scoreboard.html">Open the Scoreboard</a></div></div></div>'
            % (('<div class="im" style="background-image:url(%s)"></div>' % photo) if photo else '', kick, e(leader['owner']), leader['w'], leader['l'], e(hs_o), lw, hs_pf))
    minute = ''
    if latest:
        minute = ('<a class="sec" href="issues/%s.html">%s<span class="k">The Mini Beer Minute &middot; No. %s &middot; %s</span><h2>%s</h2><p>%s</p><span class="lnk">Read the issue</span></a>'
                  % (latest['n'], ('<img class="ph" src="%s" alt="">' % lead_src) if lead_src else '', latest['n'], e(latest['label']), e(_short(html.unescape(latest['headline']))), latest.get('sub') or ''))
    # the Front Office line rotates: five kinds of fact the standings do not show, each scored for how extreme it is this week; the
    # strongest one runs, with a nudge that moves from kind to kind each week so the same kind does not win every time.
    def _th(n): return '%d%s' % (n, 'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th'))
    def _ap(weeks):
        t = {}
        for w in weeks:
            ps = {o: x['pts'] for o, x in w['teams'].items()}
            for o, v in ps.items():
                r = t.setdefault(o, [0, 0, 0.0]); r[0] += sum(1 for q, u in ps.items() if q != o and v > u); r[1] += sum(1 for q, u in ps.items() if q != o and v < u); r[2] += v
        od = sorted(t, key=lambda o: (-t[o][0] / float(max(1, t[o][0] + t[o][1])), -t[o][2])); return {o: n + 1 for n, o in enumerate(od)}
    WK = S['weeks']; aprank = _ap(WK); strank = {r['owner']: n + 1 for n, r in enumerate(S['standings'])}; ST = {r['owner']: r for r in S['standings']}
    cands = []
    odd = max(strank, key=lambda o: (abs(strank[o] - aprank[o]), -strank[o])); gap = strank[odd] - aprank[odd]
    if abs(gap) >= 2: cands.append((abs(gap) / 5.0, '%s is %s in the standings and %s on scores' % (e(odd), _th(strank[odd]), _th(aprank[odd])), 'His record is %s than his team.' % ('better' if gap < 0 else 'worse')))
    lk = max(ST, key=lambda o: abs(ST[o].get('luck') or 0)); lv = ST[lk].get('luck') or 0
    if abs(lv) >= 1: cands.append((abs(lv) / 3.0, 'The schedule has %s %s %.1f wins' % ('given' if lv > 0 else 'cost', e(lk), abs(lv)), 'He&rsquo;s %d-%d, and his scores have earned about %d wins.' % (ST[lk]['w'], ST[lk]['l'], round(ST[lk]['w'] - lv))))
    if len(WK) > 1:
        prev = _ap(WK[:-1]); mv = max(aprank, key=lambda o: (abs(prev[o] - aprank[o]), -aprank[o])); d = prev[mv] - aprank[mv]
        if abs(d) >= 2: cands.append((abs(d) / 4.0, '%s is %s %d spots to %s on scores' % (e(mv), 'up' if d > 0 else 'down', abs(d), _th(aprank[mv])), 'That&rsquo;s the biggest move in the league after Week %d.' % WK[-1]['week']))
    lt = WK[-1]['teams']; bo = max(lt, key=lambda o: lt[o].get('best_pts', lt[o]['pts']) - lt[o]['pts']); left = lt[bo].get('best_pts', lt[bo]['pts']) - lt[bo]['pts']
    cost = lt[bo]['pts'] < lt[bo]['opp_pts'] < lt[bo].get('best_pts', 0)
    if left >= 15: cands.append((left / 45.0 + (.3 if cost else 0), '%s left %d points on his bench in Week %d' % (e(bo), round(left), WK[-1]['week']),
                                 ('His best lineup beats %s. He lost by %.1f.' % (e(lt[bo]['opp']), lt[bo]['opp_pts'] - lt[bo]['pts'])) if cost else 'That was the most in the league that week.'))
    pp = {}
    for w in WK:
        for o, x in w['teams'].items():
            for q in x['starters']: pp.setdefault(q['pos'], {}).setdefault(o, 0.0); pp[q['pos']][o] += q['pts']
    PW = {'QB': 'quarterbacks', 'RB': 'running backs', 'WR': 'receivers', 'TE': 'tight ends', 'K': 'kickers', 'DEF': 'defenses'}
    hole = None
    for o in [r['owner'] for r in S['standings'][:4]]:
        for pos, d_ in pp.items():
            if pos in ('QB', 'RB', 'WR', 'TE') and o in d_:        # kickers and defenses are too noisy to call a hole
                rk = 1 + sum(1 for v in d_.values() if v > d_[o])
                if rk - strank[o] >= 5 and (hole is None or rk - strank[o] > hole[0]): hole = (rk - strank[o], o, pos, rk)
    if hole: cands.append((hole[0] / 9.0, '%s is %s with the %s-best %s' % (e(hole[1]), _th(strank[hole[1]]), _th(hole[3]), PW[hole[2]]), 'His starters there have been outscored by %d other teams&rsquo;.' % (hole[3] - 1)))
    if cands:
        k = WK[-1]['week'] % len(cands); fh, fp = max(((sc * (1.2 if n == k else 1.0), h_, p_) for n, (sc, h_, p_) in enumerate(cands)))[1:]
    else:
        fh, fp = 'The standings match the scores', 'Nobody is more than a spot from where his scoring puts him.'
    fp += ' %s is first on scores at %d-%d against everybody.' % (e(top['owner']), top['allplay'][0], top['allplay'][1]) if top['owner'] not in fh else ''
    render.candidates = cands       # kept for a look at what else was in the running
    office = ('<a class="sec" href="office.html"><div class="tw">%s</div><span class="k">The Front Office</span><h2>%s</h2>'
              '<p>%s Every owner&rsquo;s season and career, the Record Book and the rules are inside.</p><span class="lnk">Walk in</span></a>' % (grid, fh, fp))
    radar = ('<a class="rad" href="radar.html"><div class="in"><span class="k" id="rk">Ice Radar &middot; Week %d</span><h2 id="rl">%s</h2><p id="rp"></p><div class="rt" id="rt"></div><span class="lnk">Open the radar</span></div></a>'
             % (LW, ('%d Ice%s so far.' % (RS.get('confirmed', 0), '' if RS.get('confirmed') == 1 else 's')) if RS.get('confirmed') else 'No Ices yet.'))
    band = ('<div class="band"><div class="in"><div><b>%d-%d</b><i>%s</i><span>League leader</span></div><div><b>%.2f</b><i>%s</i><span>High score, $50</span></div><div><b>%s</b><i>%s</i><span>Most Ices</span></div></div></div>'
            % (leader['w'], leader['l'], e(leader['owner']), hs_pf, e(hs_o), ice_lead[1]['total'] if ice_lead else 0, e(ice_lead[0]) if ice_lead else ''))
    older = ''.join('<a href="issues/%s.html"><span>No. %s</span><div>%s<small>%s</small></div></a>' % (i['n'], i['n'], e(html.unescape(i['headline'])), e(i['label'])) for i in reversed(issues[:-1]))
    back = ('<div class="back"><h3>Back issues</h3>%s</div>' % older) if older else ''
    foot = ('<footer><div><b>Blood, Sweat &amp; Mini Beers</b>Twelve owners since %s. Every number on every page comes straight from Sleeper.<br>'
            '<a href="office.html#rules">Rules</a> &nbsp; <a href="office.html#records">Record Book</a> &nbsp; <a href="office.html#twelve">The Twelve</a><br>Last built %s</div></footer>'
            % (S['alltime']['seasons'][0], datetime.datetime.now().strftime('%A, %B %-d at %-I:%M %p')))
    return ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">' + noindex
            + '<title>Blood, Sweat &amp; Mini Beers</title><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo+Black&family=Archivo:wght@500;600;700&display=swap">' + hub_fonts
            + '<style>' + CSS + '</style></head><body>' + hero + radar + '<div class="wrap">' + minute + office + '</div>' + band + '<div class="wrap">' + back + '</div>' + foot
            + '<div id="livesrc" aria-hidden="true">' + liveboard + '</div>' + JS.replace('__W__', str(LW)) + '</body></html>')
