"""The bar across the top of every public page: one charcoal line, "BS&MB | Bad moves get iced.", then Scoreboard, End of Season Odds Tracker,
Ice Radar, The Minute, Front Office (behind a menu button on a phone or a narrow tablet). Changed 2026-11-16; watch.html joined 2026-12-06 as the
Bib & Bubble Watch and took the name End of Season Odds Tracker on 2026-12-12 (Tanner: "on the menu change the name to end of season odds tracker").
Scoreboard is the cloud build's scoreboard.html since 2026-11-29 (sunday.html is a redirect to it). The Front Office (office.html, build/office.py) holds the owners, the Record Book
and the Rule Book; the old pages for those still exist and sit under it. Safe to run repeatedly."""
import glob, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.environ.get('MBM_SITE') or os.path.join(ROOT, 'site')
MARK = 'id="sitenav"'
VER = 'data-v="bar7"'   # stamped on the bar. Bump it when the bar changes: a page carrying an older bar gets it replaced
OLD = re.compile(r'(?:<link rel="stylesheet" href="https://fonts\.googleapis\.com/css2\?family=(?:Oswald:wght@500;600|Caveat:wght@600;700|Archivo\+Black&family=Archivo:wght@500;600;700)&display=swap">)?'
                 r'<style>#sitenav\{.*?</style><nav id="sitenav".*?</nav><script>\(function\(\)\{var n=document\.getElementById\("sitenav"\).*?</script>', re.S)
BOTTLE = os.path.join(ROOT, 'build', 'photos', 'smirnoff-ice.png')

def _issue_n():
    fs = [os.path.basename(f)[:-5] for f in glob.glob(os.path.join(SITE, 'issues', '[0-9][0-9][0-9].html')) + glob.glob(os.path.join(SITE, 'issues', '[0-9][0-9][0-9]-extra.html'))]
    return max(fs) if fs else '001'

CSS = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo+Black&family=Archivo:wght@500;600;700&display=swap">'
       '<style>#sitenav{position:relative;z-index:9998;background:#1c1917;color:#fff;font-family:Archivo,system-ui,sans-serif;font-style:normal;padding-top:env(safe-area-inset-top,0px);line-height:1.2;text-align:left}'
       '#sitenav .in{max-width:1100px;margin:0 auto;display:flex;align-items:center;gap:10px;height:52px;padding:0 18px}'
       '#sitenav a{color:#fff;text-decoration:none;white-space:nowrap;display:inline-block}'
       '#sitenav a.home{font:400 16px "Archivo Black",sans-serif;text-transform:uppercase;letter-spacing:0}'
       '#sitenav .sns{font:400 13.5px "Archivo Black",sans-serif;text-transform:uppercase;letter-spacing:.03em;padding-left:10px;border-left:2px solid #ffffff66;line-height:1;white-space:nowrap;color:#fff}'
       '#sitenav .snl{margin-left:auto;display:flex;gap:18px;font:600 13px Archivo,sans-serif;letter-spacing:0;text-transform:none}'
       '#sitenav .snl a{opacity:.86;padding:4px 0 3px;border-bottom:2px solid transparent}#sitenav .snl a:hover{opacity:1}#sitenav .snl a.here{opacity:1;border-bottom-color:#ff5a4d}'
       '#sitenav i.dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:#57534e;margin-left:6px;vertical-align:1px;transition:background .3s,box-shadow .3s}'
       '#sitenav.live i.dot{background:#ff3b4a;box-shadow:0 0 6px #ff3b4a,0 0 14px #ff3b4a;animation:navglow 2.2s ease-in-out infinite}'
       '@keyframes navglow{50%{box-shadow:0 0 3px #ff3b4a,0 0 8px #ff3b4a}}'
       # align-items:stretch is not decoration: Safari gives every <button> align-items:flex-start, and the three bars have no width of their
       # own, so without it they are 0 wide on every iPhone (the button still works, with nothing drawn on it). Chrome never shows that.
       '#sitenav .snb{display:none;margin-left:auto;width:42px;height:44px;margin-right:-10px;padding:0 10px;flex-direction:column;align-items:stretch;justify-content:center;gap:5px;cursor:pointer;background:none;border:0;-webkit-tap-highlight-color:transparent}'
       '#sitenav .snb u{display:block;height:2.5px;background:#fff;border-radius:2px;text-decoration:none}'
       '#sitenav .snd{display:none;position:absolute;left:0;right:0;top:100%;background:#1c1917f7;padding:0 18px 8px;border-bottom:1px solid #f5efe322;box-shadow:0 14px 24px #0008}#sitenav.open .snd{display:block}'
       '#sitenav .snd a{display:flex;justify-content:space-between;align-items:center;padding:14px 0 12px;border-top:1px solid #ffffff22;font:400 19px "Archivo Black",sans-serif;font-size:min(19px,4.6vw);text-transform:uppercase;letter-spacing:.02em}#sitenav .snd a.here{color:#ff6a5c}'
       '@media(max-width:880px){#sitenav .snl{display:none}#sitenav .snb{display:flex}}@media(max-width:350px){#sitenav .sns{font-size:11.5px}#sitenav .in{padding:0 12px}}'
       '@media(prefers-reduced-motion:reduce){#sitenav.live i.dot{animation:none}}'
       '@media print{#sitenav{display:none}}</style>')

JS = ('<script>(function(){var n=document.getElementById("sitenav");if(!n)return;var p=n.dataset.p;'
      'var b=n.querySelector(".snb");if(b)b.addEventListener("click",function(){n.classList.toggle("open")});'
      'function go(){fetch(p+"radar_status.json",{cache:"no-store"}).then(function(r){return r.json()}).then(function(s){n.classList.toggle("live",!!s.in_play)}).catch(function(){})}'
      'go();setInterval(go,60000)})();</script>')

def bar(prefix, here, bottle_src, issue_n, row2=''):
    links = (('n-live', 'scoreboard.html', 'Scoreboard', '<i class="dot"></i>'), ('n-bbw', 'watch.html', 'End of Season Odds Tracker', ''), ('n-rdr', 'radar.html', 'Ice Radar', ''), ('n-min', f'issues/{issue_n}.html', 'The Minute', ''), ('n-fo', 'office.html', 'Front Office', ''))
    def a(cls, href, label, extra=''):
        return f'<a class="{cls}{" here" if here == cls else ""}" href="{prefix}{href}">{label}{extra}</a>'
    row = ''.join(a(*x) for x in links)
    return (CSS + f'<nav id="sitenav" {VER} data-p="{prefix}"><div class="in">'
            f'<a class="home" href="{prefix}index.html">BS&amp;MB</a><span class="sns">Bad moves get iced.</span>'
            f'<div class="snl">{row}</div><button class="snb" aria-label="Menu"><u></u><u></u><u></u></button></div><div class="snd">{row}</div></nav>' + JS)

def run():
    import base64
    bottle = 'data:image/png;base64,' + base64.b64encode(open(BOTTLE, 'rb').read()).decode() if os.path.exists(BOTTLE) else ''
    n = 0; issue_n = _issue_n()
    pages = glob.glob(os.path.join(SITE, '*.html')) + glob.glob(os.path.join(SITE, 'issues', '*.html')) + glob.glob(os.path.join(SITE, 'owners', '*.html'))
    for f in pages:
        base = os.path.basename(f)
        if base == 'draft.html': continue
        h = open(f).read()
        if VER in h: continue
        if MARK in h:                      # an older bar: lift it out, then put the current one in
            h = OLD.sub('', h, count=1)
            if MARK in h: continue         # not a shape this script wrote; leave the page alone
        sub = (os.sep + 'issues' + os.sep in f) or (os.sep + 'owners' + os.sep in f)
        prefix = '../' if sub else ''
        here = ('home' if base == 'index.html' and not sub else 'n-live' if base in ('sunday.html', 'scoreboard.html') else 'n-bbw' if base == 'watch.html' else 'n-rdr' if base in ('radar.html', 'radar2.html') else 'n-min' if os.sep + 'issues' + os.sep in f
                else 'n-fo' if os.sep + 'owners' + os.sep in f or base in ('office.html', 'records.html', 'frontoffice.html', 'rules.html') else '')
        row2 = ''
        # strip the old floating home button
        h = re.sub(r'<a id="homebtn".*?</script>', '', h, count=1, flags=re.S)
        b = bar(prefix, here, bottle, issue_n, row2)
        m = re.search(r'<body[^>]*>', h)
        h = h[:m.end()] + b + h[m.end():] if m else b + h
        open(f, 'w').write(h); n += 1
    return n
if __name__ == '__main__': print(f'nav bar on {run()} pages')
