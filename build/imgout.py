"""Pull every embedded photo out of the site's pages into real files, so browsers can cache and lazy-load them.

Runs at publish time, after every page is built. For each base64 image in site/*.html and site/issues/*.html:
  - the bytes are written once to site/img/<fingerprint>.<ext>, named after their content, so an unchanged photo
    keeps its name forever and the browser reuses it across pages and visits
  - anything larger than MAX_SIDE pixels is shrunk to MAX_SIDE (no photo on the site displays wider than ~360px,
    so 720 covers a sharp 2x screen)
  - the page points at the file instead of carrying the bytes
  - every <img> after the first few on a page gets loading="lazy", so photos below the fold wait until scrolled to
Files no page refers to any more are removed. Safe to run any number of times.
"""
import base64, glob, hashlib, os, re, subprocess, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
IMG = os.path.join(SITE, 'img')
MAX_SIDE = 720
EAGER = 6          # the first few images on a page are on screen at load; let them fetch immediately
DATA = re.compile(r'data:image/[a-z+.-]+;base64,([A-Za-z0-9+/=]+)')


def kind(raw):
    if raw[:8] == b'\x89PNG\r\n\x1a\n': return 'png'
    if raw[:3] == b'\xff\xd8\xff': return 'jpg'
    if raw[:4] == b'RIFF' and raw[8:12] == b'WEBP': return 'webp'
    if raw[:6] in (b'GIF87a', b'GIF89a'): return 'gif'
    head = raw[:300].lstrip()
    if head.startswith(b'<svg') or head.startswith(b'<?xml'): return 'svg'
    return 'bin'


def dims(path):
    try:
        out = subprocess.run(['sips', '-g', 'pixelWidth', '-g', 'pixelHeight', path], capture_output=True, text=True).stdout
        w = int(re.search(r'pixelWidth: (\d+)', out).group(1)); h = int(re.search(r'pixelHeight: (\d+)', out).group(1))
        return w, h
    except Exception:
        return None


def store(b64):
    """Write one embedded image to site/img and return its file name."""
    fp = hashlib.md5(b64.encode()).hexdigest()[:14]
    existing = glob.glob(os.path.join(IMG, fp + '.*'))
    if existing: return os.path.basename(existing[0])
    raw = base64.b64decode(b64)
    ext = kind(raw)
    name = f'{fp}.{ext}'; out = os.path.join(IMG, name)
    if ext in ('jpg', 'png'):
        with tempfile.NamedTemporaryFile(suffix='.' + ext, delete=False) as t: t.write(raw); tmp = t.name
        d = dims(tmp)
        if d and max(d) > MAX_SIDE:
            args = ['sips', '-Z', str(MAX_SIDE)] + (['-s', 'formatOptions', '72'] if ext == 'jpg' else []) + [tmp, '--out', out]
            subprocess.run(args, capture_output=True)
            if os.path.exists(out) and os.path.getsize(out) < len(raw):
                os.remove(tmp); return name
        os.replace(tmp, out); return name
    open(out, 'wb').write(raw)
    return name


EAGER_ZONES = ('<div class="bug', '<div class="ch ch-doppler', '<div class="rail')   # the radar's instrument panels: every face loads up front

def lazy(html):
    n = [0]
    # inside an eager zone (up to its closing <div class="ch ...> or the ticker) images keep loading="eager"
    zones = []
    for z in EAGER_ZONES:
        i = html.find(z)
        while i >= 0:
            j = html.find('<div class="ch ', i + 1); k = html.find('<div class="ticker', i + 1)
            end = min([x for x in (j, k) if x > 0] or [len(html)])
            zones.append((i, end)); i = html.find(z, i + 1)
    def tag(m):
        t = m.group(0); n[0] += 1
        if n[0] <= EAGER or 'loading=' in t: return t
        if 'data-eager' in t or any(a <= m.start() < b for a, b in zones): return t
        return t[:-1].rstrip('/') + ' loading="lazy" decoding="async">'
    return re.sub(r'<img\b[^>]*>', tag, html)


def run():
    os.makedirs(IMG, exist_ok=True)
    pages = [f for f in glob.glob(os.path.join(SITE, '*.html')) + glob.glob(os.path.join(SITE, 'issues', '*.html')) + glob.glob(os.path.join(SITE, 'owners', '*.html'))]
    moved = 0; saved = 0
    for f in pages:
        h = open(f).read()
        prefix = '../img/' if (os.sep + 'issues' + os.sep in f or os.sep + 'owners' + os.sep in f) else 'img/'
        if 'data:image' in h:
            before = len(h)
            def swap(m):
                nonlocal moved
                moved += 1
                return prefix + store(m.group(1))
            h = DATA.sub(swap, h)
            saved += before - len(h)
        h2 = lazy(h)
        if h2 != open(f).read(): open(f, 'w').write(h2)
    # prune files no page uses any more. Off unless MBM_PRUNE=1 since 2026-11-29: the cloud build's pages and data files also use
    # img/, and this computer's copy of them can be older than GitHub's, so a prune here could delete a picture the live site needs
    if os.environ.get('MBM_PRUNE') != '1': return moved, saved, 0
    used = set()
    for f in pages: used.update(re.findall(r'img/([0-9a-f]{14}\.[a-z]+)', open(f).read()))
    pruned = 0
    for f in glob.glob(os.path.join(IMG, '*')):
        if os.path.basename(f) not in used: os.remove(f); pruned += 1
    return moved, saved, pruned


if __name__ == '__main__':
    m, s, p = run()
    print(f'images: {m} moved out of pages ({s // 1024} KB lighter), {p} unused files pruned')
