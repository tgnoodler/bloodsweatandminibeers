"""The Sunday Ticket: one live receipt for the week. Six matchup lines with a tug-of-war bar that moves as the games go,
the $50 high score, the Ice watch and the bib odds. Static page + a JS layer that asks Sleeper for the matchups every 30 s
and the NFL scoreboard every 60 s, the way the radar does.
  python3 build/ticket.py            writes issues/ticket-week{W}.html
  MBM_OUT=/path/x.html               writes there instead (previews)
  import ticket; ticket.render()     the receipt block alone, for the front page
"""
import base64, datetime, json, math, os, re, sys, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
RAW = os.path.join(ROOT, 'data', 'raw'); IMG = os.path.join(HERE, 'photos')
LEAGUE = '1388943652427943936'; SIM_SD = 27.0; MONEY = 50
OWNERS = {1: 'Ian', 2: 'Tanner', 3: 'Brad', 4: 'Will', 5: 'Craig', 6: 'Ty', 7: 'Hayden', 8: 'PJ', 9: 'Ethan', 10: 'Sko', 11: 'John T', 12: 'Pelan'}

def _get(u, fallback=None):
    try:
        with urllib.request.urlopen(u, timeout=20) as r: return json.load(r)
    except Exception: return fallback
def _load(n):
    with open(os.path.join(RAW, n)) as f: return json.load(f)
def _b64(path, mime='image/jpeg'):
    return f'data:{mime};base64,' + base64.b64encode(open(path, 'rb').read()).decode() if os.path.exists(path) else ''
def face(n): return _b64(os.path.join(IMG, f'owner-{n.lower().replace(" ", "-")}.jpg'))

S = json.load(open(os.path.join(ROOT, 'data', 'season.json')))
W = int(S['league']['current_week']); SEASON = S['league']['season']
sched = S['schedule'].get(str(W)) or S['schedule'][str(W)]
pv = S.get('preview') or {}
pvg = {frozenset((g['a'], g['b'])): g for g in pv.get('games', [])} if pv.get('week') == W else {}
matchups = _get(f'https://api.sleeper.app/v1/league/{LEAGUE}/matchups/{W}') or _load(f'matchups_{W}.json')
scores = _get(f'https://api.sleeper.app/scores/nfl/regular/{SEASON}/{W}') or []
players = _load('players.json')
try: projections = _load(f'projections_{W}.json')
except Exception: projections = {}
rid_owner = {int(r): o for r, o in OWNERS.items()}

# every rostered player this week: name, team, position, projection
P = {}
for t in matchups:
    for pid in (t.get('players') or []):
        if not pid or pid == '0': continue
        p = players.get(pid) or {}
        P[pid] = {'n': p.get('full_name') or (p.get('last_name') or pid) if not pid.isalpha() else pid + ' DEF',
                  't': pid if pid.isalpha() else p.get('team'), 'pr': round((projections.get(pid) or {}).get('pts_ppr') or 0, 1)}
# kickoffs by team
kick = {}
for g in scores:
    md = g.get('metadata') or {}
    for tm in (md.get('home_team'), md.get('away_team')):
        if tm: kick[tm] = g.get('start_time')
# the bib odds from the newest odds file
bib = []
for wk in range(W, 0, -1):
    f = os.path.join(ROOT, 'data', 'odds', f'odds_wk{wk}.json')
    if os.path.exists(f):
        od = json.load(open(f)); bib = sorted(((o, v.get('bib', 0)) for o, v in od.items()), key=lambda x: -x[1])[:3]; bib_wk = wk; break
games = []
for a, b in sched:
    g = pvg.get(frozenset((a, b))) or {}
    aw = g.get('a_win') if g.get('a') == a else g.get('b_win')
    games.append({'a': a, 'b': b, 'aw': aw if aw is not None else 50, 'ap': pv.get('teams', {}).get(a, {}).get('best'), 'bp': pv.get('teams', {}).get(b, {}).get('best')})
T = {'week': W, 'season': SEASON, 'league': LEAGUE, 'sd': SIM_SD, 'money': MONEY, 'owners': rid_owner, 'games': games, 'players': P, 'kick': kick,
     'bib': bib, 'bib_wk': locals().get('bib_wk'), 'built': int(time.time() * 1000)}

CSS = '''
.tk{max-width:480px;margin:0 auto;background:#f6f1e3;color:#1e1611;font-family:"Courier Prime","Courier New",monospace;font-size:13px;line-height:1.35;padding:18px 18px 22px;position:relative;box-shadow:0 14px 30px #000a;background-image:repeating-linear-gradient(180deg,#0000 0 26px,#00000007 26px 27px)}
.tk:before,.tk:after{content:"";position:absolute;left:0;right:0;height:8px;background:linear-gradient(135deg,#f6f1e3 50%,#0000 50%) 0 0/16px 8px repeat-x,linear-gradient(-135deg,#f6f1e3 50%,#0000 50%) 8px 0/16px 8px repeat-x}
.tk:before{top:-8px}.tk:after{bottom:-8px;transform:scaleY(-1)}
.tk .hd{display:flex;justify-content:space-between;align-items:baseline;font-weight:700;letter-spacing:.22em;text-transform:uppercase;font-size:12px;border-bottom:1px dashed #0005;padding-bottom:7px}
.tk .hd2{display:flex;justify-content:space-between;font-size:11px;color:#5a4a30;padding:6px 0 2px}
.tk .hd2 .as{color:#8c6a2a}.tk .hd2 .as.live{color:#C8102E;font-weight:700}
.tk .sh{font-size:11px;letter-spacing:.22em;text-transform:uppercase;font-weight:700;border-top:1px dashed #0005;margin-top:12px;padding-top:10px;display:flex;justify-content:space-between}
.tk .sh small{font-weight:400;letter-spacing:.06em;text-transform:none;color:#5a4a30}
.tk .gm{padding:11px 0 6px;border-bottom:1px dotted #0003}.tk .gm:last-of-type{border-bottom:0}
.tk .gl{display:grid;grid-template-columns:24px auto 1fr auto 24px;grid-template-rows:auto auto;column-gap:7px;align-items:center}
.tk .gl .fa{width:24px;height:24px;border-radius:50%;object-fit:cover;border:1px solid #0004;grid-row:1/3}
.tk .gl .fa.b{grid-column:5}
.tk .gl .nm{font-weight:700;font-size:14px;white-space:nowrap}.tk .gl .nm.b{text-align:right;grid-column:4}
.tk .gl .ln{grid-column:2;grid-row:2;font-size:12px;color:#5a4a30;white-space:nowrap}.tk .gl .ln.b{grid-column:4;text-align:right}
.tk .gl .pt{font-weight:700;color:#1e1611}.tk .gl .wp{margin-left:6px}.tk .gl .ln.b .wp{margin:0 6px 0 0}
.tk .gl .mid{grid-column:3;grid-row:1/3;text-align:center;font-size:10px;letter-spacing:.1em;text-transform:uppercase;color:#8c6a2a;white-space:nowrap;padding:0 4px}
.tk .gl .mid b{display:block;font-size:11px;color:#1e1611;letter-spacing:.04em}
.tk .tug{position:relative;height:9px;margin:8px 31px 2px;background:#e4dcc6;border:1px solid #0004;overflow:hidden}
.tk .tug i{position:absolute;left:0;top:0;bottom:0;width:var(--p,50%);background:repeating-linear-gradient(90deg,#1e1611 0 3px,#0000 3px 5px);transition:width 1.2s cubic-bezier(.3,.9,.3,1)}
.tk .tug:after{content:"";position:absolute;left:50%;top:-2px;bottom:-2px;width:1px;background:#C8102E}
.tk .tug em{position:absolute;top:-3px;bottom:-3px;left:var(--p,50%);width:3px;margin-left:-1px;background:#C8102E;transition:left 1.2s cubic-bezier(.3,.9,.3,1)}
.tk .gm.final .tug i{background:#1e1611}.tk .gm.final .nm.won:after{content:" ✓";color:#2E7D4F}
.tk .rw{display:flex;align-items:baseline;gap:8px;padding:6px 0;font-size:13px;flex-wrap:wrap}.tk .rw .k{white-space:nowrap}.tk .rw .ld{flex:1;border-bottom:2px dotted #0005;transform:translateY(-4px)}
.tk .rw .v{font-weight:700;white-space:nowrap;text-align:right;margin-left:auto}.tk .rw .v small{font-weight:400;color:#5a4a30;margin-left:6px}
.tk .ice{display:grid;grid-template-columns:auto 1fr auto auto;gap:4px 10px;font-size:12.5px;padding:7px 0}
.tk .ice .o{font-weight:700}.tk .ice .p{color:#1e1611;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.tk .ice .z{font-weight:700;color:#C8102E;text-align:right}.tk .ice .c{color:#5a4a30;text-align:right;white-space:nowrap}
.tk .ice .iced .z,.tk .ice .iced .c{color:#1B4F72}.tk .ice .iced .c:after{content:" · iced"}
.tk .none{color:#5a4a30;font-style:italic;padding:7px 0}
.tk .ft{text-align:center;font-family:"Caveat",cursive;font-size:19px;color:#8c6a2a;border-top:1px dashed #0005;margin-top:12px;padding-top:9px}
.tk .ft b{font-family:"Courier Prime",monospace;font-size:13px;color:#1e1611;background:#0000000d;padding:1px 8px;border-radius:2px}
.tk .ft.on{color:#C8102E}
.tk a.more{color:#8c6a2a;text-decoration:none;border-bottom:1px dashed #8c6a2a;font-size:12px}
@media(max-width:400px){.tk{padding:16px 12px 20px;font-size:12px}.tk .gl .nm{font-size:13px}.tk .gl .mid{font-size:9px}.tk .tug{margin:8px 0 2px}}
@media(prefers-reduced-motion:reduce){.tk .tug i,.tk .tug em{transition:none}}
'''

JS = r'''
(function(){var T=window.TICKET,D=document,R=D.getElementById('ticket');if(!T||!R)return;
var SD=T.sd||27,ms=null,sc={},lastOK=0,fail=0;
function erf(x){var s=x<0?-1:1;x=Math.abs(x);var t=1/(1+.3275911*x);var y=1-(((((1.061405429*t-1.453152027)*t)+1.421413741)*t-.284496736)*t+.254829592)*t*Math.exp(-x*x);return s*y}
function Phi(z){return .5*(1+erf(z/Math.SQRT2))}
function hhmm(t){var d=new Date(t);var h=d.getHours()%12||12,m=d.getMinutes();return h+':'+(m<10?'0':'')+m}
function secs(c){var m=/^(\d+):(\d+)$/.exec(c||'');return m?+m[1]*60+ +m[2]:900}
function gstate(team){var g=sc[team];var k=(T.kick||{})[team];
 if(!g){if(k&&k>Date.now())return{rem:1,lab:'kicks '+hhmm(k),st:0};if(k)return{rem:1,lab:'',st:0};return{rem:1,lab:'',st:0}}
 return g}
function applyScores(list){list.forEach(function(gm){var md=gm.metadata||{};var over=!!(md.is_over||gm.status==='complete'||md.status==='closed');var started=!!(md.has_started||md.is_in_progress||over);
 var q=+md.quarter_num||0,tr=md.time_remaining||'',half=md.quarter==='HALF'||md.quarter==='H';var rem,lab;
 if(!started){rem=1;lab=gm.start_time?'kicks '+hhmm(gm.start_time):''}
 else if(over){rem=0;lab='FINAL'}
 else if(half){rem=.5;lab='HALF'}
 else{var qq=Math.max(1,Math.min(q||1,5));rem=qq>=5?.02:((4-qq)+secs(tr)/900)/4;lab=(qq>=5?'OT':'Q'+qq)+(tr?' '+tr:'')}
 [md.home_team,md.away_team].forEach(function(t){if(t)sc[t]={rem:rem,lab:lab,st:started?(over?2:1):0}})})}
function team(o){var out={pts:0,exp:0,rw:0,tw:0,ice:[],any:0};if(!ms)return out;
 var t=ms.filter(function(x){return (T.owners[x.roster_id]||'')===o})[0];if(!t)return out;
 var pp=t.players_points||{};(t.starters||[]).forEach(function(pid){if(!pid||pid==='0')return;var p=T.players[pid]||{n:pid,t:null,pr:0};var g=gstate(p.t);var cur=+(pp[pid]||0);var pr=+(p.pr||0);
  out.pts+=cur;out.exp+=cur+pr*g.rem;out.rw+=pr*g.rem;out.tw+=pr;if(g.st)out.any=1;
  if(g.st&&cur<=0&&(g.st===2||(sc[p.t]&&/^Q[234]|OT|HALF/.test(sc[p.t].lab))))out.ice.push({o:o,n:p.n,pts:cur,lab:g.lab,st:g.st,rem:g.rem})});
 out.pts=Math.round(out.pts*100)/100;return out}
function fmt(x){return (Math.round(x*100)/100).toFixed(2)}
function paint(){var any=0,allover=1,hs=null,ices=[];
 T.games.forEach(function(g,i){var el=R.querySelector('.gm[data-i="'+i+'"]');var A=team(g.a),B=team(g.b);
  var p;var tw=A.tw+B.tw,rw=A.rw+B.rw;var avg=tw?rw/tw:1;
  if(!ms||!tw){p=(g.aw||50)/100}else if(avg<=.001){p=A.pts>B.pts?1:A.pts<B.pts?0:.5}else{p=Phi((A.exp-B.exp)/(SD*Math.SQRT2*Math.sqrt(avg)))}
  var over=ms&&tw&&avg<=.001;if(!over)allover=0;if(A.any||B.any)any=1;
  el.classList.toggle('final',!!over);
  el.querySelector('.pt.a').textContent=ms?fmt(A.pts):'0.00';el.querySelector('.pt.b').textContent=ms?fmt(B.pts):'0.00';
  el.querySelector('.wp.a').textContent=Math.round(p*100)+'%';el.querySelector('.wp.b').textContent=Math.round((1-p)*100)+'%';
  el.querySelector('.tug').style.setProperty('--p',(p*100).toFixed(1)+'%');
  var na=el.querySelector('.nm.a'),nb=el.querySelector('.nm.b');na.classList.toggle('won',!!over&&A.pts>B.pts);nb.classList.toggle('won',!!over&&B.pts>A.pts);
  var m=el.querySelector('.mid b');if(ms&&tw){m.textContent=over?'final':('to come '+Math.round(A.rw)+' · '+Math.round(B.rw))}else{m.textContent='proj '+Math.round(g.ap||0)+' · '+Math.round(g.bp||0)}
  [A,B].forEach(function(X,k){var o=k?g.b:g.a;if(ms&&(hs===null||X.pts>hs.pts))hs={o:o,pts:X.pts};ices=ices.concat(X.ice)})});
 var h=R.querySelector('.hs .v');if(hs&&hs.pts>0){h.innerHTML=hs.o+' '+fmt(hs.pts)+'<small>'+(allover?'wins it':'leads')+'</small>'}else{h.innerHTML='nobody yet<small>$'+T.money+' to the top score</small>'}
 var box=R.querySelector('.icebox');ices.sort(function(a,b){return (b.st-a.st)||(a.rem-b.rem)});
 if(!ices.length){box.innerHTML='<div class="none">'+(any?'Every starter who has kicked off is on the board.':'Nobody is on the hook until the games start.')+'</div>'}
 else{var rows=ices.slice(0,8).map(function(r){return '<div class="'+(r.st===2?'iced':'')+'" style="display:contents"><span class="o">'+r.o+'</span><span class="p">'+r.n+'</span><span class="z">'+fmt(r.pts)+'</span><span class="c">'+r.lab+'</span></div>'}).join('');
  box.innerHTML='<div class="ice">'+rows+'</div>'+(ices.length>8?'<a class="more" href="'+(T.prefix||'')+'radar.html">'+(ices.length-8)+' more on the Radar</a>':'')}
 var f=R.querySelector('.ft');var nk=null;for(var t in T.kick){var k=T.kick[t];if(k>Date.now()&&(nk===null||k<nk))nk=k}
 if(any&&!allover){f.className='ft on';f.textContent='Games on now · settle up at the final whistle'}
 else if(allover&&ms){f.className='ft';f.textContent='Final · settle up'}
 else if(nk){f.className='ft';f.innerHTML='Last call before kickoff · <b data-kick="'+nk+'">--</b>';tick()}
 else{f.className='ft';f.textContent='Settle up at the final whistle'}
 var as=R.querySelector('.as');if(as){as.textContent=lastOK?('as of '+hhmm(lastOK)):('built '+hhmm(T.built));as.classList.toggle('live',!!(any&&lastOK&&!allover))}}
function tick(){var b=R.querySelector('[data-kick]');if(!b)return;var l=+b.dataset.kick-Date.now();if(l<=0){b.textContent='kickoff';return}var s=Math.floor(l/1000),d=Math.floor(s/86400),h=Math.floor(s%86400/3600),m=Math.floor(s%3600/60);b.textContent=d?d+'d '+h+'h':h?h+'h '+(m<10?'0':'')+m+'m':m+'m '+(s%60<10?'0':'')+s%60+'s'}
setInterval(tick,1000);
function ok(){fail=0;lastOK=Date.now()}
function pollM(){if(D.hidden)return;fetch('https://api.sleeper.app/v1/league/'+T.league+'/matchups/'+T.week,{cache:'no-store'}).then(function(r){return r.ok?r.json():Promise.reject(r.status)}).then(function(j){ms=j||ms;ok();paint()}).catch(function(){fail++})}
function pollS(){if(D.hidden)return;fetch('https://api.sleeper.app/scores/nfl/regular/'+T.season+'/'+T.week,{cache:'no-store'}).then(function(r){return r.ok?r.json():Promise.reject(r.status)}).then(function(j){if(j)applyScores(j);ok();paint()}).catch(function(){fail++})}
paint();pollS();pollM();setInterval(pollM,30000);setInterval(pollS,60000);
D.addEventListener('visibilitychange',function(){if(!D.hidden){pollM();pollS()}})})();
'''

def render(prefix=''):
    T['prefix'] = prefix
    rows = ''
    for i, g in enumerate(games):
        rows += (f'<div class="gm" data-i="{i}"><div class="gl"><img class="fa a" src="{face(g["a"])}" alt=""><span class="nm a">{g["a"]}</span>'
                 f'<span class="ln a"><span class="pt a">0.00</span><span class="wp a">{round(g["aw"])}%</span></span>'
                 f'<span class="mid"><b>proj {round(g["ap"] or 0)} · {round(g["bp"] or 0)}</b></span>'
                 f'<span class="nm b">{g["b"]}</span><span class="ln b"><span class="wp b">{round(100 - g["aw"])}%</span><span class="pt b">0.00</span></span><img class="fa b" src="{face(g["b"])}" alt=""></div>'
                 f'<div class="tug" style="--p:{g["aw"]}%"><i></i><em></em></div></div>')
    bibrows = ' &nbsp; '.join(f'{o} {round(v)}' for o, v in bib) if bib else 'odds pending'
    return (f'<style>{CSS}</style><div class="tk" id="ticket"><div class="hd"><span>The Sunday Ticket</span><span>Week {W}</span></div>'
            f'<div class="hd2"><span>Blood, Sweat &amp; Mini Beers</span><span class="as">built</span></div>'
            f'{rows}'
            f'<div class="sh"><span>High score</span><small>${MONEY} to the top</small></div><div class="rw hs"><span class="k">This week</span><span class="ld"></span><span class="v">nobody yet</span></div>'
            f'<div class="sh"><span>Ice watch</span><small>starters still at zero</small></div><div class="icebox"><div class="none">Nobody is on the hook until the games start.</div></div>'
            f'<div class="sh"><span>Bib watch</span><small>last place, as of week {T.get("bib_wk") or W - 1}</small></div><div class="rw"><span class="k">Carry the bag</span><span class="ld"></span><span class="v">{bibrows}</span></div>'
            f'<div class="ft">Settle up at the final whistle</div></div>'
            f'<script>window.TICKET={json.dumps(T, separators=(",", ":"))};</script><script>{JS}</script>')

PAGE = '''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>The Sunday Ticket, Week {W}</title><meta name="robots" content="noindex">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Courier+Prime:wght@400;700&family=Caveat:wght@600;700&display=swap">
<style>:root{box-sizing:border-box;padding-top:env(safe-area-inset-top,0px)}body{margin:0;background:#3a2314 url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='300' height='300'%3E%3Cfilter id='n'%3E%3CfeTurbulence baseFrequency='.9 .02' numOctaves='3'/%3E%3CfeColorMatrix values='0 0 0 0 .15 0 0 0 0 .08 0 0 0 0 .03 0 0 0 .5 0'/%3E%3C/filter%3E%3Crect width='300' height='300' filter='url(%23n)'/%3E%3C/svg%3E");color:#ece7da;font-family:Georgia,serif}
.wrap{max-width:760px;margin:0 auto;padding:34px 16px 80px}.links{text-align:center;font-family:"Caveat",cursive;font-size:21px;margin-top:26px}.links a{color:#b9b3a4;text-decoration:none;border-bottom:1px dashed #b9b3a4;margin:0 10px}</style></head>
<body><div class="wrap">{TICKET}<p class="links"><a href="radar.html">The Ice Radar</a><a href="endzone.html">The End Zone</a></p></div></body></html>'''

if __name__ == '__main__':
    html = PAGE.replace('{W}', str(W)).replace('{TICKET}', render(''))
    out = os.environ.get('MBM_OUT') or os.path.join(ROOT, 'issues', f'ticket-week{W}.html')
    open(out, 'w').write(html)
    print(f'ticket: week {W}, {len(games)} games, {len(P)} players, {len(kick)} teams with kickoffs, {len(html) // 1024} KB -> {out}')
