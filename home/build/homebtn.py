"""Put a floating home button on every page in site/ except the front page. Safe to run repeatedly."""
import glob, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
MARK = 'id="homebtn"'
def button(href):
    return ('<a id="homebtn" href="' + href + '" aria-label="Back to the front page">'
            '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V21h5v-6h4v6h5V9.5"/></svg></a>'
            '<style>#homebtn{position:fixed;right:max(16px,env(safe-area-inset-right,0px));bottom:calc(16px + env(safe-area-inset-bottom,0px));z-index:9999;'
            'width:48px;height:48px;border-radius:50%;display:flex;align-items:center;justify-content:center;background:#111111e6;color:#fff;'
            'border:1px solid #ffffff4d;box-shadow:0 6px 18px #0008;text-decoration:none;opacity:0;transform:translateY(12px);pointer-events:none;transition:opacity .2s,transform .2s}'
            '#homebtn.on{opacity:1;transform:none;pointer-events:auto}#homebtn:hover{background:#000}'
            '@media print{#homebtn{display:none}}</style>'
            '<script>(function(){var b=document.getElementById("homebtn");function t(){b.classList.toggle("on",scrollY>400)}addEventListener("scroll",t,{passive:true});t()})();</script>')
def run():
    n = 0
    for f in glob.glob(os.path.join(SITE, '*.html')) + glob.glob(os.path.join(SITE, 'issues', '*.html')) + glob.glob(os.path.join(SITE, 'owners', '*.html')):
        base = os.path.basename(f)
        if base in ('index.html', 'draft.html'): continue
        h = open(f).read()
        if MARK in h: continue
        href = '../index.html' if (os.sep + 'issues' + os.sep in f or os.sep + 'owners' + os.sep in f) else 'index.html'
        b = button(href)
        h = h.replace('</body>', b + '</body>', 1) if '</body>' in h else h + b
        open(f, 'w').write(h); n += 1
    return n
if __name__ == '__main__': print(f'home button on {run()} pages')
