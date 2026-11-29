/* The End Zone, live in the browser. The page ships with the week's rosters and photos; from there the phone asks Sleeper
   directly every 30 seconds while games are on and redraws the board, the on-the-field strip, the red zone and the ticker.
   The scoring-play log is kept in this browser's storage for the week, merged with whatever the build shipped. */
(function(){
var D=window.EZ; if(!D) return;
var SIM=location.hash==='#sim', API='https://api.sleeper.app', KEY='ez:'+D.season+':'+D.week+(SIM?':sim':''), PL=D.players, TM=D.teams, OWN=D.owners, EVERY=SIM?8000:30000, IDLE=300000, simN=0, NEXT=null;
var ENT={pass:'&#127919;',rush:'&#127939;',rec:'&#128588;',ret:'&#128257;',def:'&#128737;&#65039;'};
var KIND={pass:[ENT.pass,'Passing'],rush:[ENT.rush,'Rushing'],rec:[ENT.rec,'Receiving'],ret:[ENT.ret,'Return'],def:[ENT.def,'Defense']};
var TIER={3:['&#127913;','Hat trick'],4:['&#9918;','Grand slam'],5:['&#9994;','Fistful'],6:['&#127866;','Six-pack']};
var WRANK={'Thursday night':0,'Friday':1,'Saturday':2,'the London game':2.5,'the noon games':3,"the 3 o'clock games":4,'Sunday night':5,'Monday night':6};
var POS_ORDER=['QB','RB','WR','TE','K','DEF'], KINDLABS={Passing:1,Rushing:1,Receiving:1,Return:1,Defense:1};
function P(id){return PL[id]||(PL[id]={n:String(id),pos:'?',team:null,img:''})}
function pname(id){return P(id).n} function ppos(id){return P(id).pos} function pteam(id){return ppos(id)==='DEF'?id:P(id).team}
function timg(t){return TM[t]||('https://sleepercdn.com/images/team_logos/nfl/'+String(t).toLowerCase()+'.png')}
function img(id){var p=P(id); if(p.img) return p.img; return ppos(id)==='DEF'?timg(id):'https://sleepercdn.com/content/nfl/players/thumb/'+id+'.jpg'}
function slug(n){return n.toLowerCase().replace(/ /g,'-')}
function esc(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;')}
function ord(n){return n+(n%100>=10&&n%100<=20?'th':{1:'st',2:'nd',3:'rd'}[n%10]||'th')}
function pill(p){return '<i class="pos">'+p+'</i>'}
function n_(st,k){return parseInt(st[k]||0)||0}
function tds(pid,st){var pos=ppos(pid); if(pos==='DEF')return n_(st,'def_td')+n_(st,'st_td'); return n_(st,'rush_td')+n_(st,'rec_td')+n_(st,'kr_td')+n_(st,'pr_td')+(pos==='QB'?n_(st,'pass_td'):0)}
function v_(k,d){return D.scoring&&D.scoring[k]!=null?D.scoring[k]:d}
function tdpts(pid,st){var pos=ppos(pid); if(pos==='DEF')return n_(st,'def_td')*v_('def_td',6)+n_(st,'st_td')*v_('st_td',6);
 return n_(st,'rush_td')*v_('rush_td',6)+n_(st,'rec_td')*v_('rec_td',6)+(n_(st,'kr_td')+n_(st,'pr_td'))*v_('st_td',6)+(pos==='QB'?n_(st,'pass_td')*v_('pass_td',4):0)}
function tdKinds(pid,st){var pos=ppos(pid),o=[];
 if(pos==='DEF'){if(n_(st,'def_td'))o.push(n_(st,'def_td')+' defensive');if(n_(st,'st_td'))o.push(n_(st,'st_td')+' return');return o}
 if(pos==='QB'&&n_(st,'pass_td'))o.push(n_(st,'pass_td')+' passing');if(n_(st,'rush_td'))o.push(n_(st,'rush_td')+' rushing');if(n_(st,'rec_td'))o.push(n_(st,'rec_td')+' receiving');
 if(n_(st,'kr_td')+n_(st,'pr_td'))o.push((n_(st,'kr_td')+n_(st,'pr_td'))+' return');return o}
function kindsOf(pid,st){var pos=ppos(pid); if(pos==='DEF')return {def:n_(st,'def_td'),ret:n_(st,'st_td'),long:0,first:0};
 return {pass:pos==='QB'?n_(st,'pass_td'):0,rush:n_(st,'rush_td'),rec:n_(st,'rec_td'),ret:n_(st,'kr_td')+n_(st,'pr_td'),long:n_(st,'pass_td_40p')+n_(st,'rec_td_40p')+(n_(st,'rush_td_lng')>=40?1:0),first:n_(st,'first_td')}}
/* league clocks are Central, like the build */
var FMT=new Intl.DateTimeFormat('en-US',{timeZone:'America/Chicago',weekday:'short',hour:'numeric',minute:'2-digit',hour12:false});
function ct(ms){var o={};FMT.formatToParts(new Date(ms)).forEach(function(x){o[x.type]=x.value});return {wd:{Mon:0,Tue:1,Wed:2,Thu:3,Fri:4,Sat:5,Sun:6}[o.weekday],h:parseInt(o.hour)%24}}
function windowOf(start){if(!start)return '';var c=ct(start);if(c.wd===3)return 'Thursday night';if(c.wd===0)return 'Monday night';
 if(c.wd===6)return c.h<11?'the London game':c.h<14?'the noon games':c.h<18?"the 3 o'clock games":'Sunday night';return ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'][c.wd]}
function clockNow(){return new Date().toLocaleTimeString('en-US',{hour:'numeric',minute:'2-digit'})}
function localKick(ms){return new Date(ms).toLocaleTimeString('en-US',{hour:'numeric',minute:'2-digit'}).toUpperCase()}
function get(u){return fetch(API+u,{cache:'no-store'}).then(function(r){if(!r.ok)throw new Error(u);return r.json()})}
function load(){try{return JSON.parse(localStorage.getItem(KEY)||'null')}catch(e){return null}}
function save(s){try{localStorage.setItem(KEY,JSON.stringify(s))}catch(e){}}
function mergeLog(a,b){var seen={},out=[];[].concat(a||[],b||[]).forEach(function(e){var k=e.id+':'+e.nth;if(seen[k])return;seen[k]=1;out.push(e)});
 out.sort(function(x,y){return (x.time||'')<(y.time||'')?-1:(x.time||'')>(y.time||'')?1:0});return out}
var state=load()||{counts:null,kinds:{},log:[]}; state.log=mergeLog(D.log,state.log);
if(!state.counts){state.counts={};state.log.forEach(function(e){if(e.nth>(state.counts[e.id]||0))state.counts[e.id]=e.nth})}
var open=null, timer=null, G, GM, M, ST, inPlay=false, live=false, weekOver=false, weekStarted=false;

function parseGames(games){GM={};games.forEach(function(gm){var md=gm.metadata||{},raw=String(md.quarter||'').toUpperCase();
 var q=/^\d+$/.test(raw)?parseInt(raw):raw==='HALF'?2.5:raw.indexOf('OT')===0?5:0;
 var info={over:!!md.is_over||gm.status==='complete'||raw==='F',live:gm.status==='in_game',quarter:q,clock:md.time_remaining||'',raw:raw,home:md.home_team,away:md.away_team,hs:md.home_score,as:md.away_score,start:parseInt(gm.start_time||0),
  poss:String(md.possession||'').toUpperCase(),terr:String(md.yard_line_territory||'').toUpperCase(),yl:parseInt(md.yard_line||0)||0,dd:md.down_and_distance||''};
 if(md.home_team)GM[md.home_team]=info;if(md.away_team)GM[md.away_team]=info});
 var gs=Object.keys(GM).map(function(t){return GM[t]});inPlay=gs.some(function(g){return g.live});weekStarted=gs.some(function(g){return g.live||g.over});weekOver=gs.length>0&&gs.every(function(g){return g.over});
 var c=ct(Date.now());live=!weekOver&&(inPlay||(weekStarted&&((c.wd===6&&c.h>=12)||c.wd===0||c.wd===1)))}
function gclock(pid){var g=GM[pteam(pid)];if(!g)return 'BYE';if(g.over)return 'FINAL';if(g.raw==='HALF')return 'HALF';if(!g.live)return 'PRE';return (g.quarter>=5?'OT ':'Q'+Math.floor(g.quarter)+' ')+g.clock}
function garbage(pid){var g=GM[pteam(pid)];if(!g||!g.live||g.quarter!==4)return false;var hs=parseInt(g.hs||0),as=parseInt(g.as||0);if(isNaN(hs)||isNaN(as))return false;
 var after=pteam(pid)===g.home?hs-as:as-hs,before=after>0?after-7:after+7;return Math.abs(before)>=17}
function gscore(pid){var g=GM[pteam(pid)];return g&&g.hs!=null?g.away+' '+g.as+', '+g.home+' '+g.hs:''}
function starters(t){return (t.starters||[]).filter(function(s){return s&&s!=='0'})}
function onField(t){return starters(t).filter(function(s){var g=GM[pteam(s)];return g&&g.live&&!g.over}).length}
function gamesLeft(t){var left={};starters(t).forEach(function(s){var g=GM[pteam(s)];if(g&&!g.over)left[g.away+g.home]=1});return Object.keys(left).length}

function compute(){var owners={},board=[];M.forEach(function(t){var o=OWN[t.roster_id];if(!o)return;var sc=[],left=0,done=0,tdp=0,byPos={};
 starters(t).forEach(function(s){var st=ST[s]||{},n=tds(s,st);if(n){sc.push([s,n]);tdp+=tdpts(s,st);byPos[ppos(s)]=(byPos[ppos(s)]||0)+n}var g=GM[pteam(s)];if(!g||g.over)done++;else left++});
 sc.sort(function(a,b){return b[1]-a[1]||(pname(a[0])<pname(b[0])?-1:1)});
 owners[o]={t:t,tds:sc.reduce(function(a,x){return a+x[1]},0),scorers:sc,left:left,done:done,tdpts:tdp,team_pts:t.points||0,byPos:byPos};board.push(o)});
 board.sort(function(a,b){return owners[b].tds-owners[a].tds||owners[b].tdpts-owners[a].tdpts||(a<b?-1:1)});
 /* new scoring plays since the last look */
 var now=new Date(),stamp=now.getFullYear()+'-'+('0'+(now.getMonth()+1)).slice(-2)+'-'+('0'+now.getDate()).slice(-2)+' '+('0'+now.getHours()).slice(-2)+':'+('0'+now.getMinutes()).slice(-2);
 var counts={},kinds={},fresh=state.seen?true:false;
 board.forEach(function(o){owners[o].scorers.forEach(function(x){var pid=x[0],n=x[1];counts[pid]=n;var kn=kindsOf(pid,ST[pid]||{});kinds[pid]=kn;var was=state.counts[pid]||0,kp=state.kinds[pid]||{};
  if(n>was){var delta={};for(var k in KIND)delta[k]=(kn[k]||0)-(kp[k]||0);var st=ST[pid]||{},touches=n_(st,'rush_att')+n_(st,'rec');
   for(var k2=was+1;k2<=n;k2++){var kind=null;['def','ret','pass','rec','rush'].forEach(function(x2){if(kind===null&&delta[x2]>0)kind=x2});
    if(kind===null)kind={QB:'pass',RB:'rush',DEF:'def'}[ppos(pid)]||'rec';else delta[kind]--;
    var tags=[KIND[kind]];if((kn.long||0)>(kp.long||0)&&(kind==='pass'||kind==='rec'||kind==='rush'))tags.push(['&#128163;','40+ yards']);
    if((kn.first||0)>(kp.first||0))tags.push(['&#129351;','First score of the game']);if(!state.log.length)tags.push(['&#128276;','First of the week']);
    if(TIER[k2])tags.push(TIER[k2]);if(ppos(pid)==='RB'&&kind==='rush'&&touches<=4)tags.push(['&#129413;','Vulture']);
    var ownTotal=owners[o].scorers.reduce(function(a,y){return a+(y[0]===pid?0:y[1])},0)+k2,g=GM[pteam(pid)]||{};
    if(ownTotal===1&&g.quarter===4)tags.push(['&#9889;','Off the schneid']);if(garbage(pid))tags.push(['&#128465;&#65039;','Garbage time']);
    state.log.push({time:stamp,clock:fresh?clockNow():'',game:gclock(pid),owner:o,id:pid,player:pname(pid),pos:ppos(pid),nth:k2,owner_total:ownTotal,win:windowOf(g.start),garbage:garbage(pid),score:gscore(pid),tags:tags})}}})});
 state.counts=counts;state.kinds=kinds;state.seen=true;save(state);
 var haul=board.length?owners[board[0]].tds:0,haulers=board.filter(function(o){return owners[o].tds===haul&&haul});
 var shutWatch=board.filter(function(o){return owners[o].tds===0&&gamesLeft(owners[o].t)===1}),shutOut=board.filter(function(o){return owners[o].tds===0&&owners[o].left===0});
 return {owners:owners,board:board,haulers:haulers,shutWatch:shutWatch,shutOut:shutOut,weekTds:board.reduce(function(a,o){return a+owners[o].tds},0)}}

/* ---- drawing, the same marks the build makes ---- */
function tile(R,o,i){var v=R.owners[o],n=v.tds,faces=v.scorers.slice(0,6).map(function(x){return '<span class="sc"><img src="'+img(x[0])+'" alt="">'+(x[1]>1?'<b>&times;'+x[1]+'</b>':'')+'</span>'}).join('');
 var cls=n===0?'zero':'';if(inPlay)cls+=onField(v.t)?' onfield':' idle';
 var rib=R.shutOut.indexOf(o)>=0?'<div class="rib out">SHUTOUT</div>':(R.shutWatch.indexOf(o)>=0&&weekStarted)?'<div class="rib watch">SHUTOUT WATCH</div>':'';
 if(R.haulers.length===1&&R.haulers[0]===o&&n)rib='<div class="rib top">BIGGEST HAUL</div>';
 return '<div class="tile '+cls+(open==='d-'+slug(o)?' on':'')+'" style="--i:'+i+'" data-o="'+slug(o)+'"><div class="face o-'+slug(o)+'"></div>'+rib+'<div class="n">'+n+'</div><div class="tdp">'+(+v.tdpts.toFixed(2))+' pts</div><div class="nm">'+esc(o)+'</div><div class="scs">'+faces+'</div></div>'}
function detail(R,o){var v=R.owners[o],rk=R.board.indexOf(o)+1,rows='';
 var worth=(+v.tdpts.toFixed(2))+' points off touchdowns'+(v.team_pts>0&&v.tdpts?', '+Math.round(100*v.tdpts/v.team_pts)+'% of his '+v.team_pts.toFixed(1):'');
 v.scorers.forEach(function(x){var pid=x[0];rows+='<div class="dr"><img src="'+img(pid)+'" alt=""><span class="dp"><b>'+esc(pname(pid))+'</b>'+pill(ppos(pid))+'<i>'+tdKinds(pid,ST[pid]||{}).join(', ')+'</i></span><span class="dg">'+gclock(pid)+'</span><span class="dn">'+x[1]+'</span></div>'});
 if(!rows)rows='<div class="dr none">No touchdowns'+(v.left?' yet':'')+'</div>';
 var prev=D.seasonPrev[o]||{},tot=(prev.total||0)+v.tds,by=POS_ORDER.map(function(p){var k=(prev[p]||0)+(v.byPos[p]||0);return k?p+' '+k:''}).filter(Boolean).join(' &middot; ')||'none';
 return '<div class="detail'+(open==='d-'+slug(o)?' on':'')+'" id="d-'+slug(o)+'"><div class="dh"><span class="face o-'+slug(o)+'"></span><div><b>'+esc(o)+'</b><i>'+ord(rk)+' on the board this week &middot; '+v.left+' starter'+(v.left===1?'':'s')+' still to play</i><i class="worth">'+worth+'</i></div><span class="dx" data-close="1">&times;</span></div><div class="drs">'+rows+'</div><div class="dby">'+tot+' this season: '+by+' &middot; <a href="owners/'+slug(o)+'.html" style="color:#fff">'+esc(o)+'&rsquo;s card &rarr;</a></div></div>'}
function liveStrip(R){if(!inPlay)return '';var on=R.board.filter(function(o){return onField(R.owners[o].t)}),off=R.board.filter(function(o){return !onField(R.owners[o].t)});
 var chips=on.map(function(o){return '<div class="lc" data-o="'+slug(o)+'"><span class="lf o-'+slug(o)+'"></span><span class="ln">'+esc(o)+'</span><b>'+R.owners[o].tds+'</b><i>'+onField(R.owners[o].t)+' playing</i></div>'}).join('');
 var rest=off.map(function(o){return '<span class="lo o-'+slug(o)+'" title="'+esc(o)+', '+R.owners[o].tds+'"></span>'}).join('');
 return fold('live','On the field <small>'+on.length+' owner'+(on.length===1?'':'s')+' with starters playing now</small>','<div class="lcs">'+chips+'</div>'+(rest?'<div class="lrest"><span>Sitting this one out</span>'+rest+'</div>':''),false)}
function dist(dd){var m=/&\s*(\d+)/.exec(dd||'');return m?parseInt(m[1]):null}
function bug(g,poss){var dot='<i class="pdot"></i>';return '<div class="sbug"><span class="tm'+(poss===g.away?' has':'')+'"><img src="'+timg(g.away)+'" alt="">'+g.away+'<b>'+(g.as==null?'':g.as)+'</b>'+(poss===g.away?dot:'')+'</span><span class="tm'+(poss===g.home?' has':'')+'"><img src="'+timg(g.home)+'" alt="">'+g.home+'<b>'+(g.hs==null?'':g.hs)+'</b>'+(poss===g.home?dot:'')+'</span><span class="clk">'+(g.quarter>=5?'OT':g.raw==='HALF'?'HALF':'Q'+Math.floor(g.quarter))+' '+esc(g.clock)+'</span></div>'}
function field(team,yl,dd,ours,first,g,defs){var x=function(y){return 40+(20-y)*26},opp=g?(team===g.home?g.away:g.home):'',togo=dist(dd),goal=/goal/i.test(dd||'')||togo===null||togo>=yl;
 var svg='';for(var b=0;b<4;b++)svg+='<rect x="'+(40+b*130)+'" y="0" width="130" height="160" fill="'+(b%2?'#1a5c27':'#1f6b2e')+'"/>';
 svg+='<rect x="0" y="0" width="40" height="160" fill="#19552a"/>';
 for(var y=20;y>0;y--){var X=x(y),big=y%5===0;svg+='<line x1="'+X+'" y1="0" x2="'+X+'" y2="160" stroke="#fff" stroke-opacity="'+(big?.8:.28)+'" stroke-width="'+(big?2.5:1)+'"/>';
  svg+='<line x1="'+(X-13)+'" y1="48" x2="'+(X-13)+'" y2="56" stroke="#fff" stroke-opacity=".6" stroke-width="1.5"/><line x1="'+(X-13)+'" y1="104" x2="'+(X-13)+'" y2="112" stroke="#fff" stroke-opacity=".6" stroke-width="1.5"/>';
  if(big&&y<20){svg+='<text x="'+(X+12)+'" y="150" font-size="22" font-weight="900" fill="#fff" fill-opacity=".85" text-anchor="middle" font-family="Archivo,Arial Narrow,sans-serif">'+y+'</text><path d="M'+(X+26)+' 141 l7 4 -7 4z" fill="#fff" fill-opacity=".85"/>';
   svg+='<text x="'+(X+12)+'" y="26" font-size="22" font-weight="900" fill="#fff" fill-opacity=".85" text-anchor="middle" font-family="Archivo,Arial Narrow,sans-serif" transform="rotate(180 '+(X+12)+' 18)">'+y+'</text>'}}
 svg+='<rect x="560" y="0" width="40" height="160" fill="#8a0a0a"/><rect x="560" y="0" width="40" height="160" fill="url(#ezst)"/>';
 svg+='<image href="'+timg(opp||team)+'" x="565" y="50" width="30" height="30" opacity=".9"/><text x="580" y="128" font-size="12" font-weight="900" fill="#fff" text-anchor="middle" transform="rotate(-90 580 128)" letter-spacing="3" font-family="Archivo,sans-serif">'+(opp||'END ZONE')+'</text>';
 svg+='<line x1="560" y1="0" x2="560" y2="160" stroke="#fff" stroke-width="4"/><rect x="556" y="1" width="8" height="12" rx="1" fill="#ff7a00"/><rect x="556" y="147" width="8" height="12" rx="1" fill="#ff7a00"/>';
 if(!goal&&togo!==null){var fx=x(yl-togo);svg+='<line x1="'+fx+'" y1="0" x2="'+fx+'" y2="160" stroke="#F2C14E" stroke-width="3"/>'}
 var bx=x(yl);svg+='<line x1="'+bx+'" y1="0" x2="'+bx+'" y2="160" stroke="#2f7bff" stroke-width="3"/>';
 svg+='<g class="pig" transform="translate('+(bx+12)+' 80) rotate(-25)"><ellipse rx="13" ry="8" fill="#7a3f14" stroke="#fff" stroke-width="1.2"/><line x1="-5" y1="0" x2="5" y2="0" stroke="#fff" stroke-width="1.6"/><line x1="-3" y1="-2.5" x2="-3" y2="2.5" stroke="#fff" stroke-width="1"/><line x1="0" y1="-2.5" x2="0" y2="2.5" stroke="#fff" stroke-width="1"/><line x1="3" y1="-2.5" x2="3" y2="2.5" stroke="#fff" stroke-width="1"/></g>';
 /* the league's starters line up behind the ball; when the ball sits near the 20 the rest spill to the front */
 var n=ours.length,rows=Math.min(3,Math.ceil(n/3)),per=Math.ceil(n/Math.max(1,rows)),nb=Math.max(0,Math.floor((bx-40-28)/78)+1),spots=[],ys=rows===1?[50]:rows===2?[33,73]:[22,50,78];
 for(var i=0;i<n;i++){var r=Math.floor(i/per),j=i%per,px=j<nb?bx-40-j*78:bx+50+(j-nb)*78;spots.push([Math.min(px,548),ys[Math.min(r,ys.length-1)]])}
 var faces=ours.map(function(op,i){var s=spots[i];return '<span class="fp" style="left:'+(100*s[0]/600).toFixed(1)+'%;top:'+s[1]+'%;--i:'+i+'" title="'+esc(pname(op[1]))+', '+esc(op[0])+'"><img src="'+img(op[1])+'" alt=""><i class="o-'+slug(op[0])+'"></i><b>'+esc(ppos(op[1])==='DEF'?op[1]:pname(op[1]).split(' ').pop())+'</b></span>'}).join('');
 var dfs=(defs||[]).map(function(op){return '<span class="fd" title="'+esc(op[0])+'&rsquo;s '+op[1]+' defense"><i class="o-'+slug(op[0])+'"></i>'+esc(op[0])+' has the D</span>'}).join('');
 var mini=ours.slice(0,6).map(function(op){return '<img src="'+img(op[1])+'" alt="" title="'+esc(pname(op[1]))+', '+esc(op[0])+'">'}).join('')+(ours.length>6?'<em>+'+(ours.length-6)+'</em>':'');
 var where=(goal?'Goal to go':esc(dd))+' at the '+(opp||'')+' '+yl;
 return '<details class="rzg'+(goal&&yl<=5?' hot':'')+'"'+(first?' open':'')+'><summary class="rzt"><img src="'+timg(team)+'" alt=""><span>'+team+' ball</span><span class="dd">'+(goal?'GOAL TO GO':esc(dd))+'</span><span class="mt"><i style="left:'+Math.round(100*(20-yl)/20)+'%"></i></span><span class="yl">'+yl+'</span><span class="mf">'+mini+'</span><span class="car"></span></summary>'+
  '<div class="drive">'+(g?bug(g,team):'')+'<div class="where"><b>'+team+'</b> '+where+(ours.length?' &middot; '+ours.length+' league starter'+(ours.length===1?'':'s')+' on the field':'')+'</div>'+
  '<div class="turf2"><svg viewBox="0 0 600 160" preserveAspectRatio="none"><defs><pattern id="ezst" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="4" height="8" fill="#ffffff14"/></pattern></defs>'+svg+'</svg>'+faces+(ours.length?'':'<span class="fnone">no league starters on the field</span>')+'</div>'+(dfs?'<div class="dfs">'+dfs+'</div>':'')+'</div></details>'}
function redzone(){if(!inPlay)return '';var out=[],seen={};Object.keys(GM).forEach(function(t){var g=GM[t];if(!g.live||seen[g.home])return;seen[g.home]=1;
 if(!g.poss||!g.yl||!g.terr||g.terr===g.poss||g.yl>20)return;var ours=[],defs=[];M.forEach(function(tm){var o=OWN[tm.roster_id];if(!o)return;starters(tm).forEach(function(s){if(pteam(s)===g.poss&&ppos(s)!=='DEF')ours.push([o,s]);else if(ppos(s)==='DEF'&&s===g.terr)defs.push([o,s])})});out.push([g.poss,g.yl,g.dd,ours,g,defs])});
 if(!out.length)return '';var keep={};document.querySelectorAll('#ez-rz .rzg').forEach(function(d){var t=d.querySelector('.rzt span');if(t)keep[t.textContent]=d.open});
 var rv=null;try{rv=localStorage.getItem('ez:fold:rz')}catch(e){}var cur=document.querySelector('details.rz'),ro=rv!==null?rv==='1':cur?cur.open:true;
 return '<details class="rz" data-k="rz"'+(ro?' open':'')+'><summary class="rzh"><span class="beacon"></span>RED ZONE<small>'+out.length+' drive'+(out.length===1?'':'s')+' inside the 20</small></summary>'+out.map(function(r,i){var k=r[0]+' ball';return field(r[0],r[1],r[2],r[3],k in keep?keep[k]:i===0,r[4],r[5])}).join('')+'</details>'}
function tickTags(e){var tags=e.tags&&e.tags.length?e.tags:[['',ord(e.nth)+' of the day']],out='';tags.forEach(function(t){if(KINDLABS[t[1]])return;var title=t[1]==='Garbage time'?(e.score||t[1]):t[1];out+='<i title="'+esc(title)+'">'+(t[0]?'<em>'+t[0]+'</em>':'')+esc(t[1])+'</i>'});return out?'<span class="tags">'+out+'</span>':''}
function kindEm(e){var k='';(e.tags||[]).forEach(function(t){if(!k&&KINDLABS[t[1]])k=t[0]});return k}
function tickRow(e){var team=pteam(e.id)||'';return '<div class="tk"><div class="td"><b>TD</b><em>'+kindEm(e)+'</em></div><img class="ph" src="'+img(e.id)+'" alt=""><div class="tp"><div class="nm">'+esc(e.player)+pill(e.pos)+'</div><div class="meta"><img src="'+timg(team)+'" alt="">'+team+' &middot; '+esc(e.game)+(e.clock?' &middot; '+esc(e.clock):'')+'</div>'+tickTags(e)+'</div><div class="bug"><span class="to o-'+slug(e.owner)+'"></span><span class="on">'+esc(e.owner.toUpperCase())+'</span><b>'+e.owner_total+'</b></div></div>'}
function ticker(){var log=state.log;if(!log.length)return '';var idx=log.map(function(e,i){return [i,e]});idx.sort(function(a,b){return (WRANK[b[1].win]!=null?WRANK[b[1].win]:9)-(WRANK[a[1].win]!=null?WRANK[a[1].win]:9)||b[0]-a[0]});
 var out='',cur=null;idx.slice(0,60).forEach(function(x){var e=x[1],w=(e.win||'').replace('the ','').toUpperCase();if(w!==cur){out+='<div class="tw">'+(w||'THIS WEEK')+'</div>';cur=w}out+=tickRow(e)});
 return fold('ticker','Scoring plays <small>latest first</small>','<div class="ticker">'+out+'</div>',false)}
function crawl(){var log=state.log;if(!log.length||!live)return '';var items=log.slice(-10).reverse().map(function(e){return '<span><em>'+(kindEm(e)||'&#127944;')+'</em><img src="'+img(e.id)+'" alt=""><b>'+esc((e.pos==='DEF'?e.player:e.player.split(' ').pop()).toUpperCase())+'</b> '+esc(e.owner)+' '+e.owner_total+'</span>'}).join('');
 return '<div class="crawl"><div class="cl-lab">TD</div><div class="cl-track"><div class="cl-run">'+items+items+'</div></div></div>'}
function nextBlock(label){var fut=[];Object.keys(GM).forEach(function(t){var g=GM[t];if(!g.over&&!g.live&&g.start>Date.now())fut.push(g.start)});if(!fut.length&&NEXT)fut.push(NEXT);if(!fut.length)return '';var ms=Math.min.apply(null,fut);
 return '<div class="nextw"><div class="nl">'+label+'</div><div class="nb">'+windowOf(ms).replace('the ','').toUpperCase()+' &middot; '+localKick(ms)+'</div><div class="count" data-on="'+ms+'"><span><b>--</b><i>days</i></span><span><b>--</b><i>hrs</i></span><span><b>--</b><i>min</i></span><span><b>--</b><i>sec</i></span></div></div>'}
function status(R){if(live&&inPlay){var gs={};Object.keys(GM).forEach(function(t){var g=GM[t];if(g.live)gs[g.away+g.home]=1});var k=Object.keys(gs).length;
  return '<div class="status live"><span class="beacon"></span>LIVE &middot; '+k+' game'+(k===1?'':'s')+' in progress &middot; '+R.weekTds+' touchdown'+(R.weekTds===1?'':'s')+' so far</div>'}
 if(live)return nextBlock('Next window');return '<div class="off"><div class="big">Week '+D.week+(weekOver?' is in the books':'')+'</div></div>'+nextBlock('Next kickoff')}
function fold(k,head,body,dflt){var v=null;try{v=localStorage.getItem('ez:fold:'+k)}catch(e){}var cur=document.querySelector('details[data-k="'+k+'"]');var open=v!==null?v==='1':cur?cur.open:dflt;
 return '<details class="bfold" data-k="'+k+'"'+(open?' open':'')+'><summary><h2>'+head+'</h2></summary>'+body+'</details>'}
function set(id,html){var el=document.getElementById(id);if(el&&el.innerHTML!==html)el.innerHTML=html}
function render(R){var cur=document.querySelector('.detail.on');open=cur?cur.id:open;
 set('ez-status',status(R));set('ez-crawl',crawl());set('ez-rz',redzone());set('ez-live',liveStrip(R));
 var seasonTot=D.seasonPrevTotal+R.weekTds,tiles=R.board.map(function(o,i){return tile(R,o,i)}).join('');
 set('ez-board',fold('board','The board <small>'+R.weekTds+' this week &middot; '+seasonTot+' this season</small>','<div class="board">'+tiles+'</div>',false));
 set('ez-details',R.board.map(function(o){return detail(R,o)}).join(''));set('ez-ticker',ticker());
 var sub=document.querySelector('header.top .sub');if(sub)sub.innerHTML='Blood, Sweat &amp; Mini Beers &middot; Week '+D.week+' &middot; '+new Date().toLocaleString('en-US',{weekday:'long',hour:'numeric',minute:'2-digit'}).replace(',','')+' &middot; live from Sleeper';
 document.body.classList.toggle('ez-live',live);document.body.classList.toggle('ez-inplay',inPlay)}
function tick(){document.querySelectorAll('.count[data-on]').forEach(function(c){var b=c.querySelectorAll('b'),d=Math.max(0,+c.dataset.on-Date.now()),s=Math.floor(d/1000),v=[Math.floor(s/86400),Math.floor(s%86400/3600),Math.floor(s%3600/60),s%60];for(var i=0;i<4;i++)b[i].textContent=(v[i]<10&&i?'0':'')+v[i]})}
function simulate(games,stats,matchups){simN++;games.forEach(function(gm,i){var md=gm.metadata=gm.metadata||{};
 if(i<6){gm.status='in_game';md.is_over=false;md.quarter=i<3?'4':'2';md.time_remaining=['4:12','7:48','1:03','11:30','0:45','9:10'][i];
  if(i===0){md.possession=md.away_team;md.yard_line_territory=md.home_team;md.yard_line=9;md.down_and_distance='2nd & 6'}
  if(i===1){md.possession=md.home_team;md.yard_line_territory=md.away_team;md.yard_line=1;md.down_and_distance='4th & Goal';md.home_score=41;md.away_score=13}}
 else{gm.status='pre_game';md.is_over=false;md.quarter='';gm.start_time=Date.now()+3*3600e3}});
 var lv={};games.forEach(function(g){if(g.status==='in_game'){lv[g.metadata.home_team]=1;lv[g.metadata.away_team]=1}});
 var c=[];matchups.forEach(function(t){starters(t).forEach(function(s){if(lv[pteam(s)])c.push(s)})});
 for(var k=0;k<simN&&c.length;k++){var s=c[(k*7)%c.length],st=stats[s]=stats[s]||{},key=ppos(s)==='QB'?'pass_td':ppos(s)==='DEF'?'def_td':ppos(s)==='RB'?'rush_td':'rec_td';st[key]=n_(st,key)+1;if(k===0)st.first_td=n_(st,'first_td')+1}}
function roll(wk){return get('/scores/nfl/regular/'+D.season+'/'+wk).then(function(gs){var started=gs.some(function(g){return g.status==='in_game'||g.status==='complete'||(g.metadata||{}).is_over});
 var fut=gs.map(function(g){return parseInt(g.start_time||0)}).filter(function(t){return t>Date.now()});NEXT=fut.length?Math.min.apply(null,fut):null;if(!started||SIM)return;
 /* the new week has kicked off: bank last week's touchdowns and start a fresh log */
 if(G&&M&&ST){parseGames(G);var R=compute();R.board.forEach(function(o){var v=R.owners[o],sp=D.seasonPrev[o]=D.seasonPrev[o]||{};POS_ORDER.forEach(function(p){sp[p]=(sp[p]||0)+(v.byPos[p]||0)});sp.total=(sp.total||0)+v.tds});D.seasonPrevTotal+=R.weekTds}
 D.week=wk;KEY='ez:'+D.season+':'+D.week;state={counts:{},kinds:{},log:[]};save(state)})}
function poll(){if(document.hidden){schedule();return}
 get('/v1/state/nfl').then(function(st){return st.week>D.week?roll(st.week):null}).catch(function(){}).then(function(){return Promise.all([get('/scores/nfl/regular/'+D.season+'/'+D.week),get('/v1/league/'+D.league+'/matchups/'+D.week),get('/v1/stats/nfl/regular/'+D.season+'/'+D.week)])}).then(function(r){G=r[0];M=r[1];ST=r[2];if(SIM)simulate(G,ST,M);parseGames(G);
  var need=[];M.forEach(function(t){starters(t).forEach(function(s){if(!PL[s])need.push(s)})});
  return Promise.all(need.map(function(s){return get('/players/nfl/'+s).then(function(p){PL[s]={n:(p.first_name||'')+' '+(p.last_name||''),pos:p.position||'?',team:p.team||null,img:''}}).catch(function(){})}))}).then(function(){render(compute())}).catch(function(e){if(window.console)console.warn('end zone live',e)}).then(schedule)}
function schedule(){clearTimeout(timer);timer=setTimeout(poll,(live||inPlay)&&!weekOver?EVERY:IDLE)}
document.addEventListener('visibilitychange',function(){if(!document.hidden){clearTimeout(timer);poll()}});
setInterval(tick,1000);poll();
})();
