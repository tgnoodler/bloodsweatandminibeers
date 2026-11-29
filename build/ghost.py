"""The Ghost Desk: a passphrase-locked page where the week's ghostwriter picks a storyline, shapes the headline and deck,
notes the picture, and writes the draft. Nothing is generated on the page; the storylines come from data/desk/desk_wk{W}.json,
written on Wednesday with the storyline review.

Lock and storage are the Peanut page's: the real page is AES-encrypted with the passphrase in data/ghost.json and only the
door is public; saves are JSON messages on an ntfy.sh topic, folded into ghost/desk.json by a GitHub Action so they outlive
ntfy's 12-hour cache.

    python3 build/ghost.py [--out DIR]      # default site/ghost
"""
import json, os, sys, secrets, hashlib, base64, subprocess, html, glob, re

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT_DIR = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join(ROOT, 'site', 'ghost')
CONF = os.path.join(ROOT, 'data', 'ghost.json')
conf = json.load(open(CONF)) if os.path.exists(CONF) else {}
conf = {'topic': conf.get('topic') or 'bsmb-ghost-' + secrets.token_hex(4), 'passphrase': conf.get('passphrase') or '<redacted>', 'salt': conf.get('salt') or secrets.token_hex(16)}
json.dump(conf, open(CONF, 'w'), indent=1)
TOPIC, PASSPHRASE, SALT = conf['topic'], conf['passphrase'], conf['salt']

# the week's storylines: the newest desk file
files = sorted(glob.glob(os.path.join(ROOT, 'data', 'desk', 'desk_wk*.json')), key=lambda f: int(re.search(r'wk(\d+)', f).group(1)))
if not files: raise SystemExit('no data/desk/desk_wk*.json')
D = json.load(open(files[-1])); W = D['week']; ISSUE = D.get('issue', W + 1)
STORIES = D['stories']
def e(t): return html.escape(str(t or ''), quote=True)

# ---------------- the desk (encrypted) ----------------
def story_card(i, s):
    opts = ''.join(f'<label class="opt"><input type="radio" name="pick-{s["id"]}" value="{k}"><span class="hl">{e(h["title"])}</span><em class="dk">{e(h["deck"])}</em></label>'
                   for k, h in enumerate(s['headlines']))
    facts = ''.join(f'<div class="fact"><b>{e(k)}</b><span>{e(v)}</span></div>' for k, v in s['facts'].items() if v)
    return (f'<article class="story" id="{s["id"]}" data-id="{s["id"]}"><div class="sh"><span class="no">{i + 1:02d}</span><h2>{e(s["slug"])}</h2><span class="slot">{e(s.get("slot", ""))}</span><span class="taken" hidden>Taking this</span></div>'
            f'<details class="facts"><summary>The facts<i class="pl"></i></summary><div class="fb">{facts}</div></details>'
            f'<div class="opts">{opts}</div>'
            f'<div class="edit"><label>Headline<input class="title" maxlength="140" placeholder="Pick one above, or write your own"></label>'
            f'<label>Deck<input class="deck" maxlength="220" placeholder="One sentence, the second beat"></label>'
            f'<label>Picture or graphic<textarea class="image" rows="2" maxlength="300" placeholder="Whose face, what photo, what chart"></textarea></label>'
            f'<label>Draft<textarea class="draft" rows="8" maxlength="3000" placeholder="Two or three short paragraphs. Facts first, the jab inside the sentence, no em dashes."></textarea><span class="cnt"></span></label>'
            f'<div class="row"><label class="chk"><input type="checkbox" class="take"> I am writing this one</label><button type="button" class="save">Save</button><span class="st"></span></div></div></article>')

INNER_CSS = '''
:root{--deep:#061520;--felt:#0C2836;--edge:#16394A;--rail:#BFD9E5;--chalk:#F2F9FC;--dim:#8FB0BD;--amber:#E8B84A;--hot:#E0413B;--flap:#F1E9D2;color-scheme:dark}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(120% 80% at 50% 0,var(--felt),var(--deep) 70%) fixed,var(--deep);color:var(--chalk);font:14px/1.45 Georgia,serif;-webkit-text-size-adjust:100%}
.wrap{max-width:680px;margin:0 auto;padding:0 16px 90px}
.mast{padding:18px 0 10px;border-bottom:1px solid var(--edge)}.mast h1{margin:0;font:400 26px/1 Anton,Impact,sans-serif}.mast h1 span{color:var(--amber);margin-left:8px}
.mast p{margin:6px 0 0;font:10px Verdana,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--rail)}
.lead{margin:14px 0 6px;font-size:14px;color:var(--chalk)}.lead b{color:var(--amber);font-weight:normal}
.who{display:flex;gap:8px;align-items:center;margin:10px 0 18px}.who label{font:10px Verdana,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--dim)}
.who input{flex:1;max-width:220px;background:#0d2c3b;border:1px solid var(--edge);color:var(--chalk);font:15px Georgia,serif;padding:8px 10px;border-radius:3px}
.filter{margin-left:auto;font:10px Verdana,sans-serif;letter-spacing:.1em;text-transform:uppercase;color:var(--rail);display:flex;align-items:center;gap:6px}
.story{margin:12px 0;background:rgba(12,40,54,.9);border:1px solid var(--edge);border-radius:3px;padding:0 12px 12px}
.story.mine{border-color:var(--amber)}
.sh{display:flex;align-items:center;gap:10px;padding:10px 0 6px}.sh .no{width:36px;height:36px;flex:none;display:inline-flex;align-items:center;justify-content:center;background:var(--flap);color:#121212;border-radius:3px;font:400 20px Anton,Impact,sans-serif;box-shadow:inset 0 1px 0 rgba(255,255,255,.5),0 1px 0 rgba(0,0,0,.45)}
.sh h2{flex:1;margin:0;font:400 17px/1.2 Anton,Impact,sans-serif;letter-spacing:.02em}.sh .slot{font:9px Verdana,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--dim)}
.sh .taken{font:9px Verdana,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:#121212;background:var(--amber);padding:3px 6px;border-radius:3px}.sh .taken[hidden]{display:none}
summary{list-style:none;cursor:pointer}summary::-webkit-details-marker{display:none}
.facts summary{display:flex;align-items:center;justify-content:space-between;font:10px Verdana,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--rail);padding:6px 0}
.pl{width:12px;height:12px;position:relative}.pl:before,.pl:after{content:"";position:absolute;left:0;right:0;top:5px;height:2px;background:var(--dim)}.pl:after{transform:rotate(90deg)}details[open]>summary .pl:after{transform:none}
.fb{padding:2px 0 8px}.fact{display:grid;grid-template-columns:72px 1fr;gap:8px;padding:4px 0;border-top:1px solid rgba(22,57,74,.7);font-size:13px}.fact b{font:9px Verdana,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--dim);padding-top:3px;font-weight:normal}
.opts{display:flex;flex-direction:column;gap:6px;margin:8px 0}
.opt{display:grid;grid-template-columns:18px 1fr;gap:8px 10px;padding:8px 10px;border:1px solid var(--edge);border-radius:3px;cursor:pointer;background:rgba(6,21,32,.5)}.opt:has(input:checked){border-color:var(--amber);background:rgba(232,184,74,.08)}
.opt input{margin:3px 0 0}.opt .hl{font:700 15px/1.25 Georgia,serif}.opt .dk{grid-column:2;font-size:13px;color:var(--dim);font-style:italic}
.edit{display:flex;flex-direction:column;gap:8px;margin-top:8px}.edit label{display:flex;flex-direction:column;gap:3px;font:9px Verdana,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--dim);position:relative}
.edit input,.edit textarea{width:100%;background:#0d2c3b;border:1px solid var(--edge);color:var(--chalk);font:14px/1.45 Georgia,serif;padding:8px 10px;border-radius:3px;letter-spacing:0;text-transform:none}
.edit textarea{resize:vertical}.edit .cnt{position:absolute;right:8px;bottom:6px;font:10px Verdana,sans-serif;color:var(--dim);letter-spacing:0}
.row{display:flex;align-items:center;gap:12px;margin-top:4px}.chk{display:flex;align-items:center;gap:6px;font:12px Georgia,serif;color:var(--chalk);letter-spacing:0;text-transform:none}
.save{margin-left:auto;background:var(--amber);color:#121212;border:0;border-radius:3px;padding:9px 16px;font:700 11px Verdana,sans-serif;letter-spacing:.12em;text-transform:uppercase;cursor:pointer}.save[disabled]{opacity:.5}
.st{font-size:12px;color:var(--dim);min-width:70px}
.bar{position:fixed;left:0;right:0;bottom:0;padding:10px 16px calc(10px + env(safe-area-inset-bottom,0px));background:#0d2c3bf2;border-top:1px solid var(--edge);font:10px Verdana,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--rail);display:flex;justify-content:space-between}
footer{margin-top:24px;font:10px Verdana,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--dim)}
'''

INNER_JS = r'''
(function(){
var TOPIC=__TOPIC__, NTFY='https://ntfy.sh/'+TOPIC, WEEK=__WEEK__;
var NM=document.getElementById('nm'), ONLY=document.getElementById('only'), BAR=document.getElementById('bar');
var state={}; var me=''; try{me=localStorage.getItem('ghost:name')||'';}catch(e){} if(me)NM.value=me;
function apply(v,t){ if(!v||String(v.week)!==String(WEEK)||!v.id)return; var cur=state[v.id]; if(cur&&(cur.t||0)>=t)return;
  state[v.id]={name:String(v.name||'').slice(0,40),pick:v.pick,title:String(v.title||'').slice(0,140),deck:String(v.deck||'').slice(0,220),image:String(v.image||'').slice(0,300),draft:String(v.draft||'').slice(0,3000),taken:!!v.taken,t:t}; }
function parseFeed(txt){txt.split('\n').forEach(function(line){var m;try{m=JSON.parse(line);}catch(e){return;}if(!m||m.event!=='message')return;var v;try{v=JSON.parse(m.message);}catch(e){return;}if(v&&typeof v==='object')apply(v,m.time||0);});}
function fill(){
  var n=0;
  document.querySelectorAll('.story').forEach(function(a){
    var id=a.dataset.id, s=state[id]; if(!s)return; n++;
    var r=a.querySelector('input[name="pick-'+id+'"][value="'+s.pick+'"]'); if(r)r.checked=true;
    a.querySelector('.title').value=s.title||''; a.querySelector('.deck').value=s.deck||''; a.querySelector('.image').value=s.image||''; a.querySelector('.draft').value=s.draft||'';
    a.querySelector('.take').checked=!!s.taken; a.querySelector('.taken').hidden=!s.taken; a.classList.toggle('mine',!!s.taken);
    if(s.taken&&s.name)a.querySelector('.taken').textContent=s.name+' is writing this';
    cnt(a);
  });
  BAR.firstElementChild.textContent=n?(n+' saved'):'Nothing saved yet';
  filter();
}
function filter(){var only=ONLY.checked;document.querySelectorAll('.story').forEach(function(a){a.style.display=(only&&!a.classList.contains('mine'))?'none':'';});}
function cnt(a){var d=a.querySelector('.draft');a.querySelector('.cnt').textContent=d.value.length?d.value.length+' / 3000':'';}
function load(){
  var a=fetch('desk.json?t='+Date.now(),{cache:'no-store'}).then(function(r){return r.ok?r.json():{};}).catch(function(){return {};});
  var b=fetch(NTFY+'/json?poll=1&since=all',{cache:'no-store'}).then(function(r){return r.text();}).catch(function(){return null;});
  Promise.all([a,b]).then(function(res){
    state={}; var wk=((res[0]||{}).weeks||{})[String(WEEK)]||{}; Object.keys(wk).forEach(function(id){apply(Object.assign({id:id,week:WEEK},wk[id]),wk[id].t||0);});
    if(res[1]!==null)parseFeed(res[1]);
    fill(); if(res[1]===null)BAR.lastElementChild.textContent='Could not reach the desk. Showing what was saved.';
  });
}
document.querySelectorAll('.story').forEach(function(a){
  var id=a.dataset.id;
  a.querySelectorAll('input[name="pick-'+id+'"]').forEach(function(r){r.addEventListener('change',function(){var o=r.closest('.opt');a.querySelector('.title').value=o.querySelector('.hl').textContent;a.querySelector('.deck').value=o.querySelector('.dk').textContent;});});
  a.querySelector('.draft').addEventListener('input',function(){cnt(a);});
  a.querySelector('.take').addEventListener('change',function(ev){a.classList.toggle('mine',ev.target.checked);});
  a.querySelector('.save').addEventListener('click',function(){
    var name=NM.value.trim(); if(!name){NM.focus();NM.scrollIntoView({block:'center'});return;}
    try{localStorage.setItem('ghost:name',name);}catch(e){}
    var r=a.querySelector('input[name="pick-'+id+'"]:checked');
    var payload={v:1,name:name,week:WEEK,id:id,pick:r?Number(r.value):null,title:a.querySelector('.title').value.trim(),deck:a.querySelector('.deck').value.trim(),image:a.querySelector('.image').value.trim(),draft:a.querySelector('.draft').value,taken:a.querySelector('.take').checked};
    var btn=a.querySelector('.save'),st=a.querySelector('.st'); btn.disabled=true; st.textContent='Saving';
    fetch(NTFY,{method:'POST',body:JSON.stringify(payload)}).then(function(r){if(!r.ok)throw new Error('post');return r.json();}).then(function(m){apply(payload,(m&&m.time)||Math.floor(Date.now()/1000));fill();st.textContent='Saved';btn.disabled=false;}).catch(function(){st.textContent='Did not go through. Try again.';btn.disabled=false;});
  });
});
ONLY.addEventListener('change',filter);
load();
})();
'''.replace('__TOPIC__', json.dumps(TOPIC)).replace('__WEEK__', json.dumps(W))

inner = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex,nofollow"><title>The Ghost Desk</title>'
         f'<link href="https://fonts.googleapis.com/css2?family=Anton&display=swap" rel="stylesheet"><style>{INNER_CSS}</style></head><body><div class="wrap">'
         f'<header class="mast"><h1>The Ghost Desk<span>Issue {ISSUE:03d}</span></h1><p>Week {W} on the books &middot; {len(STORIES)} storylines</p></header>'
         f'<p class="lead">Pick what you want to write. Each storyline comes with the facts behind it and three headlines to start from. <b>Change anything.</b> Note the picture you want, write the draft in the box, and save. The fact check and the edit happen after you.</p>'
         f'<div class="who"><label for="nm">Your name</label><input id="nm" maxlength="40" placeholder="First name"><label class="filter"><input type="checkbox" id="only"> Only mine</label></div>'
         + ''.join(story_card(i, s) for i, s in enumerate(STORIES))
         + f'<footer>The Mini Beer Minute &middot; Ghost Desk &middot; saves go to the desk, not to print</footer></div>'
         f'<div class="bar" id="bar"><span>Loading</span><span></span></div><script>{INNER_JS}</script></body></html>')

# ---------------- persistence: the Action folds ntfy messages into desk.json ----------------
PERSIST = '''"""Folds the Ghost Desk saves posted to ntfy.sh into desk.json so they outlive ntfy's 12-hour cache.
Run by .github/workflows/ghost-desk.yml; safe to run by hand from the repo root: python3 ghost/persist.py"""
import json, os, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TOPIC = json.load(open(os.path.join(HERE, 'topic.json')))['topic']
PATH = os.path.join(HERE, 'desk.json')
data = json.load(open(PATH)) if os.path.exists(PATH) else {'updated': 0, 'weeks': {}}
weeks = data.setdefault('weeks', {}); before = json.dumps(weeks, sort_keys=True)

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
    wk = str(v.get('week', ''))[:3]; sid = str(v.get('id', ''))[:12]
    if not wk.isdigit() or not sid: continue
    cur = weeks.setdefault(wk, {}).get(sid)
    if cur and int(cur.get('t', 0)) >= t: continue
    weeks[wk][sid] = {'name': str(v.get('name', ''))[:40], 'pick': v.get('pick') if isinstance(v.get('pick'), int) else None,
                      'title': str(v.get('title', ''))[:140], 'deck': str(v.get('deck', ''))[:220], 'image': str(v.get('image', ''))[:300],
                      'draft': str(v.get('draft', ''))[:3000], 'taken': bool(v.get('taken')), 't': t}
if json.dumps(weeks, sort_keys=True) != before:
    data['updated'] = int(time.time())
    json.dump(data, open(PATH, 'w'), indent=1, sort_keys=True)
    print('desk.json updated')
else:
    print('no change')
'''
WORKFLOW = '''# Keeps the Ghost Desk saves. ntfy.sh only remembers messages for 12 hours, so every few hours this folds them into
# ghost/desk.json. Runs on its own; "Run workflow" on the Actions tab forces one.
name: Ghost desk
on:
  schedule:
    - cron: '41 */3 * * *'
  workflow_dispatch:
permissions:
  contents: write
jobs:
  persist:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python3 ghost/persist.py
      - run: |
          if ! git diff --quiet -- ghost/desk.json; then
            git config user.name "ghost-desk"
            git config user.email "ghost-desk@users.noreply.github.com"
            git add ghost/desk.json
            git commit -m "Ghost desk saves"
            git push
          fi
'''

# ---------------- the door ----------------
kb = hashlib.pbkdf2_hmac('sha256', ''.join(PASSPHRASE.lower().split()).encode(), bytes.fromhex(SALT), 200000, 48)
key, iv = kb[:32].hex(), kb[32:].hex()
enc = subprocess.run(['openssl', 'enc', '-aes-256-cbc', '-K', key, '-iv', iv, '-nosalt'], input=inner.encode(), capture_output=True, check=True).stdout
blob = base64.b64encode(enc).decode(); check = hashlib.sha256(kb).hexdigest()[:16]
DOOR_CSS = '''
:root{color-scheme:dark}*{box-sizing:border-box}html,body{height:100%}
body{margin:0;min-height:100vh;background:radial-gradient(120% 80% at 50% 0,#0C2836,#061520 70%) fixed,#061520;color:#F2F9FC;font-family:Georgia,serif;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:24px 16px}
.hall{width:100%;max-width:320px;text-align:center}
h1{font:400 28px/1 Anton,Impact,sans-serif;margin:0 0 6px;letter-spacing:.02em}.sub{font:10px Verdana,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#8FB0BD;margin-bottom:18px}
form{display:flex;gap:8px}input{flex:1;min-width:0;background:#0d2c3b;border:1px solid #16394A;color:#fff;font:18px Georgia,serif;padding:10px 12px;border-radius:3px;outline:none;text-align:center}input:focus{border-color:#E8B84A}
button{background:#E8B84A;color:#121212;border:0;border-radius:3px;padding:10px 16px;font:700 11px Verdana,sans-serif;letter-spacing:.12em;text-transform:uppercase;cursor:pointer}
.err{min-height:20px;margin-top:12px;color:#FF8A80;font-size:14px}
'''
door = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex,nofollow"><title>The Ghost Desk</title>
<link href="https://fonts.googleapis.com/css2?family=Anton&display=swap" rel="stylesheet"><style>{DOOR_CSS}</style></head><body><div class="hall">
<h1>The Ghost Desk</h1><div class="sub">The Mini Beer Minute &middot; staff only</div>
<form id="d"><input id="w" type="password" autocapitalize="none" autocomplete="off" placeholder="the word"><button type="submit">In</button></form>
<div class="err" id="e"></div></div>
<script>
(function(){{
var SALT="{SALT}",CHECK="{check}",BLOB="{blob}";
var E=document.getElementById('e'),W=document.getElementById('w');
function hex(b){{return [].map.call(new Uint8Array(b),function(x){{return ('0'+x.toString(16)).slice(-2);}}).join('');}}
function h2b(h){{var a=new Uint8Array(h.length/2);for(var i=0;i<a.length;i++)a[i]=parseInt(h.substr(i*2,2),16);return a;}}
function b64(s){{var r=atob(s),a=new Uint8Array(r.length);for(var i=0;i<r.length;i++)a[i]=r.charCodeAt(i);return a;}}
function open(word,remember){{
  var enc=new TextEncoder(); word=String(word||'').toLowerCase().replace(/\\s+/g,'');
  return crypto.subtle.importKey('raw',enc.encode(word),'PBKDF2',false,['deriveBits']).then(function(k){{
    return crypto.subtle.deriveBits({{name:'PBKDF2',hash:'SHA-256',salt:h2b(SALT),iterations:200000}},k,384);
  }}).then(function(bits){{
    return crypto.subtle.digest('SHA-256',bits).then(function(d){{
      if(hex(d).slice(0,16)!==CHECK)throw new Error('word');
      var kb=new Uint8Array(bits);
      return crypto.subtle.importKey('raw',kb.slice(0,32),{{name:'AES-CBC'}},false,['decrypt']).then(function(key){{return crypto.subtle.decrypt({{name:'AES-CBC',iv:kb.slice(32,48)}},key,b64(BLOB));}});
    }});
  }}).then(function(plain){{
    if(remember){{try{{localStorage.setItem('ghost:word',word);}}catch(e){{}}}}
    var html=new TextDecoder().decode(plain);document.open();document.write(html);document.close();
  }});
}}
document.getElementById('d').addEventListener('submit',function(ev){{ev.preventDefault();E.textContent='';open(W.value,true).catch(function(){{E.textContent='Not it.';W.select();}});}});
var saved='';try{{saved=localStorage.getItem('ghost:word')||'';}}catch(e){{}}
if(saved)open(saved,false).catch(function(){{W.focus();}});else W.focus();
}})();
</script></body></html>"""

os.makedirs(OUT_DIR, exist_ok=True)
open(os.path.join(OUT_DIR, 'index.html'), 'w').write(door)
json.dump({'topic': TOPIC}, open(os.path.join(OUT_DIR, 'topic.json'), 'w'))
if not os.path.exists(os.path.join(OUT_DIR, 'desk.json')): json.dump({'updated': 0, 'weeks': {}}, open(os.path.join(OUT_DIR, 'desk.json'), 'w'))
open(os.path.join(OUT_DIR, 'persist.py'), 'w').write(PERSIST)
wf = os.path.join(OUT_DIR, '..', '.github', 'workflows'); os.makedirs(wf, exist_ok=True)
open(os.path.join(wf, 'ghost-desk.yml'), 'w').write(WORKFLOW)
assert '—' not in inner, 'em dash in the desk'
print(f'ghost: {OUT_DIR}/index.html {len(door) // 1024} KB, week {W}, {len(STORIES)} storylines, topic {TOPIC}, word "{PASSPHRASE}"')
