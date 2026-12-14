/* Compares the Bib & Bubble Watch page's model (window.BBW), and every race it prices, with ref.json in the rehearsal folder named in the address.
   Serve the repo from its top folder (python3 -m http.server), open watch.html#fx=scoreboard/watch/fixtures/a, load this
   file on that page, and run bbwCheck(): "bad" comes back empty when the page and ref.py agree on every count. */
window.bbwCheck=async function(){var fx=(/[#&]fx=([\w\-\/]+)/.exec(location.hash)||[])[1],R=await fetch(fx+'/ref.json',{cache:'no-store'}).then(function(r){return r.json()}),M=window.BBW,bad=[];
if(!M)return{bad:['no model on the page'],text:document.getElementById('bbwbody').innerText.slice(0,200)};
function near(a,b){return a===b||(a!=null&&b!=null&&Math.abs(a-b)<1e-9)}
['week','kweeks','pending','started','alldone','useProj','settled'].forEach(function(k){if(R[k]!==M[k])bad.push(k+': '+R[k]+' v '+M[k])});
if(JSON.stringify(R.names)!==JSON.stringify(M.names))bad.push('names');
if(JSON.stringify(R.order)!==JSON.stringify(M.order))bad.push('order '+M.order.join(','));
if(!near(R.med,M.med))bad.push('med '+R.med+' v '+M.med);
if(JSON.stringify(R.sure)!==JSON.stringify(M.sure))bad.push('sure '+JSON.stringify(M.sure));
var NN=M.names.length;if(!R.now.sd||!M.now.sd||R.now.sd.length*NN!==M.now.sd.length)bad.push('the counts by seed are missing');
M.names.forEach(function(n,i){
 ['w','l'].forEach(function(k){if(R.rec[n][k]!==M.rec[n][k])bad.push('rec '+n+' '+k+' '+R.rec[n][k]+' v '+M.rec[n][k])});
 if(!near(R.rec[n].pf,M.rec[n].pf))bad.push('pf '+n+' '+R.rec[n].pf+' v '+M.rec[n].pf);
 if(R.lo[n]!==M.lo[n])bad.push('lo '+n);if(R.hi[n]!==M.hi[n])bad.push('hi '+n);
 ['clinched','bye','out','bibsafe','biblock'].forEach(function(k){if(R.flags[n][k]!==M.flags[n][k])bad.push('flag '+n+' '+k)});
 if(R.T[n]){['pts','exp','tw','share'].forEach(function(k){if(!near(R.T[n][k],M.T[n][k]))bad.push('T '+n+' '+k+' '+R.T[n][k]+' v '+M.T[n][k])});
  if(R.T[n].live!==M.T[n].live||R.T[n].done!==M.T[n].done||R.T[n].fin!==M.T[n].fin)bad.push('T live/done/fin '+n)}else if(M.T[n])bad.push('T extra '+n);
 if(!near(R.mu[n],M.mu[i]))bad.push('mu '+n+' '+R.mu[n]+' v '+M.mu[i]);
 ['po','bye','bib'].forEach(function(k){if(R.now[k][n]!==M.now[k][i])bad.push('now '+k+' '+n+' '+R.now[k][n]+' v '+M.now[k][i]);
  if(R.pre){if(!M.pre||R.pre[k][n]!==M.pre[k][i])bad.push('pre '+k+' '+n)}else if(M.pre)bad.push('pre extra')});
 (R.now.sd||[]).forEach(function(c,j){if(!M.now.sd||c[n]!==M.now.sd[j*NN+i])bad.push('now seed '+(j+1)+' '+n+' '+c[n]+' v '+(M.now.sd&&M.now.sd[j*NN+i]));
  if(R.pre&&(!M.pre||!M.pre.sd||R.pre.sd[j][n]!==M.pre.sd[j*NN+i]))bad.push('pre seed '+(j+1)+' '+n)})});
if(R.K!==M.K||R.G0!==M.G0||R.evW!==M.evW)bad.push('K, G0 or evW '+M.K+' '+M.G0+' '+M.evW);
/* what each owner's card is drawn from: every count, and the arithmetic by finishing win total */
Object.keys(R.x||{}).forEach(function(k){var a=R.x[k],b=M.x&&M.x[k];if(!b||a.length!==b.length){bad.push('x '+k+' length');return}for(var i=0;i<a.length;i++)if(a[i]!==b[i]){bad.push('x '+k+'['+i+'] '+a[i]+' v '+b[i]);return}});
M.names.forEach(function(n){['po','bye','bib'].forEach(function(k){if(JSON.stringify(R.cert[n][k])!==JSON.stringify(M.cert[n][k]))bad.push('cert '+n+' '+k+' '+JSON.stringify(M.cert[n][k]))})});
if(JSON.stringify(R.games)!==JSON.stringify(M.games))bad.push('games');
if(JSON.stringify(R.future)!==JSON.stringify(M.future))bad.push('future '+JSON.stringify(M.future));
if(JSON.stringify(R.flips)!==JSON.stringify(M.flips))bad.push('flips '+JSON.stringify(M.flips).slice(0,600));
/* the races as they are drawn, each on its tape (not on an owner's card): the same men in the same order as the Python copy, each pen on the
   same line and carrying the same opening line, the sentence under the last seed that says who has a seat and who can still get one, and the playoff seeds
   (the same men on the same lines), the head of every card (Favorite, Called or Settled, who, and his line), and the cards in their order.
   After the season is settled there are no tapes */
var B=R.board,drawn=function(k){return [].map.call(document.querySelectorAll('.tp.'+k+' .tp-s a'),function(a){var n=a.getAttribute('data-o'),t=document.querySelector('.tp.'+k+' text.px[data-n="'+n+'"]');
 return [n,t?t.textContent:'',t&&t.getAttribute('data-op')?t.getAttribute('data-op'):null]})};
if(!document.querySelector('.who')){
 if(B){['suit'].forEach(function(k){var a=JSON.stringify(drawn(k)),b=JSON.stringify(B[k]);if(a!==b)bad.push('board '+k+': page '+a+' v '+b)});
  var nsd=(B.seeds||[]).length,ft=(document.querySelector('details.tp[data-c="card:s'+nsd+'"] .tp-ft')||{}).textContent||'',al=function(a){return a.length>1?a.slice(0,-1).join(', ')+' and '+a[a.length-1]:a[0]||''},
   note=['The '+nsd+' seed is the last playoff seat.'];
  if(B.clinched.length)note.push(al(B.clinched)+(B.clinched.length>1?' have':' has')+' clinched a seat.');
  if((B.hunt||[]).length)note.push('Chance of getting in: '+B.hunt.map(function(x){return x[0]+' '+x[1]}).join(', ')+'.');
  note=note.join(' ');if(!B.hunt||ft.slice(-note.length)!==note)bad.push('under the last seed: page '+JSON.stringify(ft)+' v '+JSON.stringify(note));
  var card=function(k){return document.querySelector('details.tp[data-c="card:'+k+'"]')},
   pens=function(k){var c=card(k);return c?[].map.call(c.querySelectorAll('text.px'),function(t){return [t.getAttribute('data-n'),t.textContent,t.getAttribute('data-op')||null]}).sort():null},
   headOf=function(k){var c=card(k),s=c&&c.querySelector('summary .tp-st em'),w=c&&c.querySelector('summary .tp-who b'),p=c&&c.querySelector('summary .tp-who i');return s&&w?[s.textContent,w.textContent,p?p.textContent:null]:null};
  (B.seeds||[]).forEach(function(want,j){var k='s'+(j+1),a=JSON.stringify(pens(k)),b=JSON.stringify(want.slice().sort());if(a!==b)bad.push('board '+k+': page '+a+' v '+b)});
  /* Called is a rate, made where the card is drawn (CALL and HOLD in watch.html), and the Python copy does not know it: where the copy says Favorite the page must say
     Called at 99.5% or more and Favorite under 95%; between the two it depends on the week's readings and either word is right */
  Object.keys(B.head||{}).forEach(function(k){var h=headOf(k),w=B.head[k].slice(),v=w[0]==='Favorite'&&M.p[w[1]]?M.p[w[1]][k]:null;
   if(v!=null&&(v>=99.5||(v>=95&&h&&h[0]==='Called')))w[0]='Called';
   var a=JSON.stringify(h),b=JSON.stringify(w);if(a!==b)bad.push('head '+k+': page '+a+' v '+b)});
  /* no man heads two cards, and a card whose favourite is not the man with its shortest odds says why in its first line */
  var hs=Object.keys(B.head||{}).map(function(k){return (headOf(k)||[])[1]}),dup=hs.filter(function(n,i){return n&&hs.indexOf(n)!==i});if(dup.length)bad.push('two cards name '+dup.join(', '));
  if(!B.bump)bad.push('ref.json has no bump');
  /* live tracking, the week replayed, or today's graph: the band's badge says which, and ref.py works it out a second time. A week
     graph has its clip (.wcr); a rehearsal folder stands on the replay's last frame, so no graph is left part of the way along (svg.rp) */
  var badge=document.querySelector('.om-t span'),mode=!badge?'day':/(^| )wk( |$)/.test(badge.className)?'week':'live',
   graphs=document.querySelectorAll('.tp-ch svg').length,clips=document.querySelectorAll('.tp-ch .wcr').length;
  if(!B.mode)bad.push('ref.json has no mode');else if(mode!==B.mode)bad.push('mode: page '+mode+' v '+B.mode);
  if(B.mode==='week'?clips!==graphs:clips)bad.push('week graphs: '+clips+' of '+graphs+' in '+B.mode);
  if(!/[#&]rp=/.test(location.hash)&&document.querySelector('.tp-ch svg.rp'))bad.push('a graph is stopped part of the way through its week');
  (B.seeds||[]).forEach(function(x,j){var k='s'+(j+1),c=card(k),li=c&&c.querySelector('.tp-s li'),first=li?li.textContent:'',bu=(B.bump||{})[k],
   want=bu?al(bu.map(function(b){return b[0]+' is the favorite for the '+b[1]+' seed'}))+', so the favorite for the '+(j+1)+' seed is the next man, '+B.head[k][1]+'.':null;
   if(want?first!==want:/is the next man, /.test(c?c.textContent:''))bad.push('bump '+k+': page '+JSON.stringify(first)+' v '+JSON.stringify(want))});
  var cards=[].map.call(document.querySelectorAll('details.tp'),function(d){return d.getAttribute('data-c')}).join(' '),want=['card:bib'].concat((B.seeds||[]).map(function(x,j){return 'card:s'+(j+1)})).join(' ');
  if(!B.seeds||!B.head||cards!==want)bad.push('cards: '+cards);
  var omt=(document.querySelector('.om')||{}).textContent||'',odd=/.{0,40}(undefined|NaN|null|Infinity).{0,40}/.exec(omt);if(odd)bad.push('odds tracker text: '+odd[0])}
 else if(document.querySelector('.tp'))bad.push('tapes drawn after the season is settled')}
return{fx:fx,bad:bad,state:[M.week,M.kweeks,M.pending,M.started,M.alldone,M.settled].join(' '),left:document.getElementById('bbwl').textContent,right:document.getElementById('bbwr').textContent}};
