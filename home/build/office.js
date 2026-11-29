(function(){
/* Routes are plain names (letters, digits, hyphens) so they survive anywhere a link is pasted:
   week, week-<board>, season, season-<board>, twelve, o-<owner>, career-<owner>, vs-<owner>-vs-<owner>,
   records, records-<chapter>, rules, rules-<section>, players, p-<player id> */
var $=function(s,r){return (r||document).querySelector(s)},$$=function(s,r){return [].slice.call((r||document).querySelectorAll(s))};
var VIEWS=['week','season','twelve','records','rules'];
function fill(r){var M=window.IMGS;if(M)$$('img[data-i]',r).forEach(function(i){i.src=M[i.dataset.i]})}
fill(document);

/* ---- frames: the Record Book, each owner's career page and the rules live in their own shadow root, styled only by their own sheet ---- */
function mount(key){
  var host=$('.frame[data-f="'+key+'"]'),tpl=document.getElementById('f-'+key);if(!host||!tpl)return null;
  if(host.shadowRoot)return host.shadowRoot;
  var r=host.attachShadow({mode:'open'});r.appendChild(tpl.content.cloneNode(true));fill(r);
  var kind=tpl.dataset.kind;
  if(kind=='owner'){var busy=false;r.addEventListener('click',function(e){var f=e.target.closest('.flip');if(!f||busy)return;var i=f.querySelector('.inner');busy=true;
    i.style.transition='transform .22s ease-in';i.style.transform='rotateY(90deg)';setTimeout(function(){f.classList.toggle('flipped');i.style.transition='none';i.style.transform='rotateY(-90deg)';void i.offsetWidth;
    i.style.transition='transform .26s ease-out';i.style.transform='rotateY(0deg)';setTimeout(function(){i.style.transition='';i.style.transform='';busy=false},280)},230)})}
  if(kind=='records'){
    r.addEventListener('click',function(e){var a=e.target.closest('.tabs a');if(a){e.preventDefault();location.hash='records-'+a.dataset.t;return}var c=e.target.closest('.rec.has');if(c)c.classList.toggle('open')});
    var H=window.H2H,pick=$('.h2p .faces',r),out=$('.h2p .rows',r);
    if(H&&pick&&out){var draw=function(o){[].forEach.call(pick.children,function(b){b.classList.toggle('on',b.dataset.o===o)});
      var rows=H.order.filter(function(x){return x!==o}).map(function(x){var q=(H.h[o]||{})[x]||[0,0];return {x:x,w:q[0],l:q[1]}}).sort(function(a,b){return (b.w-b.l)-(a.w-a.l)||b.w-a.w});
      out.innerHTML=rows.map(function(q){var n=q.w+q.l||1,c=q.w>q.l?'up':q.w<q.l?'dn':'ev';return '<div class="h2r '+c+'"><span class="av o-'+H.slug[q.x]+'"></span><b>'+q.x+'</b><span class="bar"><i style="width:'+(100*q.w/n)+'%"></i></span><em>'+q.w+'-'+q.l+'</em></div>'}).join('');
      var tw=rows.reduce(function(s,q){return s+q.w},0),tl=rows.reduce(function(s,q){return s+q.l},0);var who=$('.h2p .who',r);if(who)who.textContent=o+' against the league, '+tw+'-'+tl};
      [].forEach.call(pick.children,function(b){b.addEventListener('click',function(){draw(b.dataset.o)})});draw(H.order[0])}
  }
  return r;
}
function chapter(r,id){var ch=$$('.ch',r);if(!ch.length)return;if(!ch.some(function(c){return c.id===id}))id=ch[0].id;
  ch.forEach(function(c){c.hidden=c.id!==id});$$('.tabs a',r).forEach(function(a){a.classList.toggle('on',a.dataset.t===id)})}

function tape(a,b){
  var A=DATA.o[a],B=DATA.o[b];if(!A||!B||a==b)return '';
  var h=(DATA.h2h[a]||{})[b]||[0,0],m=DATA.meet[a+'|'+b],flip=false;if(!m){m=DATA.meet[b+'|'+a]||[];flip=true}
  var same=function(v){return v};
  var rows=[['Rank on scores','rank',function(v){return v+' of 12'},-1],['Record','rec',same,1,'w'],['Standings','sr',function(v){return v+' of 12'},-1],['Points for','pf',same,1],['Against the whole league','ap',same,1,'apw'],
    ['Draft, against cost','sur',function(v){return (v>0?'+$':v<0?'-$':'$')+Math.abs(v)},1],['Points started off claims','wp',same,1],['Points left on bench','left',same,-1],['Wins the schedule gave him','luck',function(v){return (v>0?'+':'')+v.toFixed(1)},0],
    ['Waiver money left','bank',function(v){return '$'+v},0],['Ices this season','ice',same,-1],['Ices, career','ati',same,-1],['Career record','car',same,0],['Titles','ch',same,1]];
  var t='';rows.forEach(function(r){var x=A[r[1]],y=B[r[1]],kx=r[4]?A[r[4]]:x,ky=r[4]?B[r[4]]:y,d=r[3];
    var wa=d&&kx!=ky&&((kx>ky)==(d>0)),wb=d&&kx!=ky&&!wa;
    t+='<div class="tp"><em'+(wa?' class="w"':'')+'>'+r[2](x)+'</em><span>'+r[0]+'</span><em'+(wb?' class="w"':'')+'>'+r[2](y)+'</em></div>'});
  var lead=h[0]>h[1]?A.n+' leads the series '+h[0]+'-'+h[1]+'.':h[1]>h[0]?B.n+' leads the series '+h[1]+'-'+h[0]+'.':(h[0]?'The series is tied '+h[0]+'-'+h[1]+'.':'They have never played.');
  var nx=DATA.next[[a,b].sort().join('|')];if(nx)lead+=' They play next in Week '+nx+'.';
  var ms=m.map(function(g){var won=flip?!g[2]:!!g[2];return '<span>'+g[0]+' Wk '+g[1]+' <b>'+(won?A.n:B.n)+'</b></span>'}).join('');
  return '<div class="crumb"><a href="#o-'+a+'">&lsaquo; '+A.n+'</a><a href="#twelve">All twelve</a><a href="#o-'+b+'">'+B.n+' &rsaquo;</a></div>'
   +'<div class="vh"><a href="#o-'+a+'" style="background-image:url(fo/'+a+'.jpg)"><span class="plate">'+A.n+'</span></a><b>'+h[0]+'-'+h[1]+'</b><a href="#o-'+b+'" style="background-image:url(fo/'+b+'.jpg)"><span class="plate">'+B.n+'</span></a></div>'
   +'<p class="say">'+lead+'</p>'+t+(ms?'<h3 class="sub">Every meeting</h3><div class="mt">'+ms+'</div>':'')
   +'<p class="say" style="margin-top:14px"><button class="lk solo" data-l="vs-'+a+'-vs-'+b+'">Copy link to this comparison</button></p>';
}
function filter(q,only){
  var n=0;$$('#plist .pp').forEach(function(p){var ok=only?p.id=='p-'+only:(q.length>1&&p.dataset.n.indexOf(q)>=0);p.style.display=ok?'':'none';if(ok)n++});
  var idle=!only&&q.length<2;$('#qhint').hidden=!idle;$('#qnone').hidden=idle||n>0;$('#qall').hidden=!only;
}
function parse(h){
  var m,pre=['career-','o-','p-'],i;
  if(/^ch(I|II|III)$/.test(h))return {k:'records',a:h};   // the Record Book's old chapter addresses
  if(h.indexOf('vs-')==0){m=h.slice(3).split('-vs-');return {k:'vs',a:m[0],b:m[1]||''}}
  for(i=0;i<pre.length;i++)if(h.indexOf(pre[i])==0)return {k:pre[i].slice(0,-1),a:h.slice(pre[i].length)};
  i=h.indexOf('-');return {k:i>0?h.slice(0,i):h,a:i>0?h.slice(i+1):''};
}
function route(){
  var raw=(location.hash||'#week').slice(1),r=parse(raw),k=r.k,v=k=='o'||k=='vs'||k=='career'?'twelve':VIEWS.indexOf(k)>=0?k:'week';
  $$('.view').forEach(function(s){s.classList.toggle('on',s.id=='v-'+v)});
  $$('#tabs a').forEach(function(a){a.classList.toggle('on',a.dataset.v==v)});
  var top=true,t;
  if(v=='twelve'){
    var off=(k=='o'||k=='career')&&document.getElementById('o-'+r.a),vs=k=='vs'&&DATA.o[r.a]&&DATA.o[r.b]&&r.a!=r.b;
    $$('.office').forEach(function(o){o.classList.toggle('on',o===off)});
    if(off){off.classList.toggle('car',k=='career');if(k=='career')mount('o-'+r.a)}
    $('#grid').style.display=$('#vsp').style.display=(off||vs)?'none':'';
    var box=$('#vs');box.classList.toggle('on',!!vs);box.innerHTML=vs?tape(r.a,r.b):'';
    $$('select').forEach(function(s){s.value=''});
  }
  if(v=='records'){var rr=mount('records');if(rr)chapter(rr,r.a)}
  if((v=='season'||v=='week'||v=='rules')&&r.a){t=document.getElementById(raw);if(t){t.scrollIntoView();top=false}}
  if(top&&location.hash)window.scrollTo(0,Math.min(window.scrollY,$('#tabs').offsetTop));
}
window.addEventListener('hashchange',route);route();
document.addEventListener('click',function(e){var x=e.composedPath?e.composedPath()[0]:e.target;var b=x&&x.closest?x.closest('.lk[data-l]'):null;if(!b)return;
  var u=(window.FO_BASE||(location.origin+location.pathname))+'#'+b.dataset.l,t=b.textContent;
  function ok(){b.classList.add('ok');b.textContent='Copied';setTimeout(function(){b.classList.remove('ok');b.textContent=t},1400)}
  if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(u).then(ok,function(){location.hash=b.dataset.l});else location.hash=b.dataset.l});
document.addEventListener('change',function(e){var s=e.target;if(s.dataset&&s.dataset.a&&s.value){location.hash='vs-'+s.dataset.a+'-vs-'+s.value;return}
  if(s.id=='va'||s.id=='vb'){var a=$('#va').value,b=$('#vb').value;if(a&&b&&a!=b)location.hash='vs-'+a+'-vs-'+b}});
})();
