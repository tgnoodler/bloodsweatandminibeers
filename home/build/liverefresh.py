"""Make the live pages (Radar, End Zone) refresh themselves on an open phone or laptop.

Every minute, while the page is on screen, it asks the site for the page's Last-Modified time with a tiny HEAD request.
When the timer has published a newer version, the page reloads in place and puts the reader back where they were:
same scroll position, same owner panel open, same folds open or closed. Runs at publish time; safe to run repeatedly.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
PAGES = ('radar.html',)
MARK = 'id="liverefresh"'

JS = r'''<script id="liverefresh">(function(){
var KEY="lr:"+location.pathname, EVERY=60000, base=null;
function stamp(){return fetch(location.pathname+"?lr="+Date.now(),{method:"HEAD",cache:"no-store"}).then(function(r){return r.ok?(r.headers.get("last-modified")||r.headers.get("etag")):null}).catch(function(){return null})}
function save(){try{var s={y:scrollY,d:[].map.call(document.querySelectorAll("details"),function(x){return x.open}),p:(document.querySelector(".detail.on")||{}).id||null};sessionStorage.setItem(KEY,JSON.stringify(s))}catch(e){}}
function restore(){var s;try{s=JSON.parse(sessionStorage.getItem(KEY)||"null");sessionStorage.removeItem(KEY)}catch(e){}if(!s)return;
 [].forEach.call(document.querySelectorAll("details"),function(x,i){if(i<s.d.length)x.open=s.d[i]});
 if(s.p){var d=document.getElementById(s.p);if(d){d.classList.add("on");var t=document.querySelector('.tile[data-o="'+s.p.slice(2)+'"]');if(t)t.classList.add("on")}}
 scrollTo(0,s.y);addEventListener("load",function(){scrollTo(0,s.y)})}
var mine=Date.parse(document.lastModified);
function check(){if(document.hidden)return;stamp().then(function(v){if(!v)return;var t=Date.parse(v);
 if(!isNaN(t)&&!isNaN(mine)){if(t>mine+2000){save();location.reload()}return}
 if(base===null){base=v;return}if(v!==base){save();location.reload()}})}
/* the new radar carries a build fingerprint (window.RADAR.rev) and the timer publishes it in a status file next to the page.
   GitHub Pages gives every file the same Last-Modified, so this branch keys on the fingerprint instead: a reload only when the page itself changed. */
function status(){return fetch(location.pathname.replace(/\.html$/,"")+"_status.json?lr="+Date.now(),{cache:"no-store"}).then(function(r){return r.ok?r.json():null}).catch(function(){return null})}
function check2(){if(document.hidden)return;status().then(function(j){if(!j||!j.rev)return;
 if(j.checked){try{document.dispatchEvent(new CustomEvent("radar:checked",{detail:j}))}catch(e){}}
 if(j.rev!==window.RADAR.rev){try{sessionStorage.setItem(KEY+":hash",location.hash||"")}catch(e){}save();location.reload()}})}
try{var hh=sessionStorage.getItem(KEY+":hash");if(hh!==null){sessionStorage.removeItem(KEY+":hash");if(hh&&hh!==location.hash)history.replaceState(null,"",location.pathname+hh)}}catch(e){}
restore();
if(window.RADAR&&window.RADAR.rev){setTimeout(check2,15000);setInterval(check2,EVERY);document.addEventListener("visibilitychange",function(){if(!document.hidden)check2()})}
else{check();setInterval(check,EVERY);document.addEventListener("visibilitychange",function(){if(!document.hidden)check()})}
})();</script>'''


def run():
    n = 0
    for name in PAGES:
        f = os.path.join(SITE, name)
        if not os.path.exists(f): continue
        h = open(f).read()
        if MARK in h: continue
        h = h.replace('</body>', JS + '</body>', 1) if '</body>' in h else h + JS
        open(f, 'w').write(h); n += 1
    return n


if __name__ == '__main__':
    print(f'auto refresh on {run()} live pages')
