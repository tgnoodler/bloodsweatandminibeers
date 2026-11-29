"""Textures and props for the Peanut page, drawn as SVG and rasterized through WebKit at build time.
Since 2026-10-10 the room and the back hallway are generated photos (build/photos/peanut-*.jpg); room() and corridor()
below are the earlier drawn versions, kept in case the photos are ever dropped. Used by build/peanut.py. Wood grain and grime are feTurbulence, light is blur; nothing is traced from a photo."""
import math, os, random, shutil, subprocess, tempfile

W, H = 640, 720           # the room
DW, DH = 640, 960         # the back corridor (door page)

def rnd(seed): return random.Random(seed)

def _n(slope, icept):
    return ''.join(f'<feFunc{c} type="linear" slope="{slope}" intercept="{icept}"/>' for c in 'RGB') + '<feFuncA type="linear" slope="0" intercept="1"/>'

def wood_filter(fid, freq, seed, stitch=False):
    st = ' stitchTiles="stitch"' if stitch else ''
    return (f'<filter id="{fid}" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">'
            f'<feTurbulence type="fractalNoise" baseFrequency="{freq}" numOctaves="4" seed="{seed}"{st} result="t"/>'
            f'<feColorMatrix in="t" type="saturate" values="0" result="g"/><feComponentTransfer in="g" result="n">{_n(0.9, 0.45)}</feComponentTransfer>'
            f'<feTurbulence type="fractalNoise" baseFrequency="0.025 0.025" numOctaves="2" seed="{seed + 7}"{st} result="t2"/>'
            f'<feColorMatrix in="t2" type="saturate" values="0" result="g2"/><feComponentTransfer in="g2" result="n2">{_n(0.6, 0.6)}</feComponentTransfer>'
            f'<feBlend in="n" in2="n2" mode="multiply" result="nn"/><feBlend in="SourceGraphic" in2="nn" mode="multiply" result="b"/>'
            f'<feComposite in="b" in2="SourceGraphic" operator="in"/></filter>')

def grad(fid, stops, kind='linear', **kw):
    attrs = ' '.join(f'{k.replace("_", "-")}="{v}"' for k, v in kw.items())
    body = ''.join(f'<stop offset="{o}" stop-color="{c}"' + (f' stop-opacity="{a}"' if a is not None else '') + '/>' for o, c, a in [(s + (None,))[:3] for s in stops])
    return f'<{kind}Gradient id="{fid}" {attrs}>{body}</{kind}Gradient>'

def bottle_grad(fid, dark, mid, hi):
    return grad(fid, [(0, dark), (0.33, mid), (0.45, hi), (0.68, mid), (1, dark)], x1=0, y1=0, x2=1, y2=0)

DEFS = '<defs>' + ''.join([
    wood_filter('wood', '0.6 0.012', 5), wood_filter('woodh', '0.012 0.6', 3), wood_filter('woodt', '0.6 0.012', 5, stitch=True), wood_filter('woodht', '0.012 0.6', 3, stitch=True),
    '<filter id="g3" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3"/></filter>',
    '<filter id="g6" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>',
    '<filter id="g12" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="12"/></filter>',
    '<filter id="g24" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="24"/></filter>',
    '<filter id="ds" x="-20%" y="-20%" width="140%" height="160%"><feDropShadow dx="1.5" dy="3" stdDeviation="2.5" flood-color="#000" flood-opacity="0.65"/></filter>',
    '<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves="2" seed="3"/><feColorMatrix type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0.5 0 0 0 -0.15"/></filter>',
    '<filter id="dust" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.02" numOctaves="4" seed="8" stitchTiles="stitch"/><feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0.9 0 0 0 -0.32"/></filter>',
    '<filter id="corkf" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency="0.09" numOctaves="3" seed="4" stitchTiles="stitch" result="t"/><feColorMatrix in="t" type="saturate" values="0" result="g"/><feComponentTransfer in="g" result="n">' + _n(1.1, 0.35) + '</feComponentTransfer><feBlend in="SourceGraphic" in2="n" mode="multiply"/></filter>',
    grad('vig', [(0, '#000', 0), (0.55, '#000', 0.12), (1, '#000', 0.8)], 'radial', cx='50%', cy='42%', r='68%'),
    grad('pool', [(0, '#ffc777', 0.55), (0.5, '#ffb347', 0.18), (1, '#ffb347', 0)], 'radial'),
    grad('cone', [(0, '#ffd27a', 0.55), (1, '#ffd27a', 0)], x1=0, y1=0, x2=0, y2=1),
    grad('chrome', [(0, '#fdfdfd'), (0.3, '#9c9c9c'), (0.5, '#ededed'), (0.72, '#5f5f5f'), (1, '#cfcfcf')], x1=0, y1=0, x2=0, y2=1),
    grad('chromeh', [(0, '#fdfdfd'), (0.3, '#9c9c9c'), (0.5, '#ededed'), (0.72, '#5f5f5f'), (1, '#cfcfcf')], x1=0, y1=0, x2=1, y2=0),
    grad('steel', [(0, '#6a6a6a'), (0.25, '#d9d9d9'), (0.4, '#f4f4f4'), (0.6, '#9a9a9a'), (0.85, '#5a5a5a'), (1, '#8c8c8c')], x1=0, y1=0, x2=1, y2=0),
    grad('brass', [(0, '#fff2b0'), (0.35, '#c9a24a'), (0.6, '#8a6a20'), (1, '#e2c56a')], x1=0, y1=0, x2=0, y2=1),
    grad('vinyl', [(0, '#e05a5a'), (0.5, '#a32020'), (1, '#4e0b0b')], 'radial', cx='0.38', cy='0.3', r='0.75'),
    grad('beer', [(0, '#f7c955'), (0.6, '#dd8f1c'), (1, '#9e5a0c')], x1=0, y1=0, x2=0, y2=1),
    grad('mirror', [(0, '#3b3835'), (0.35, '#55504b'), (0.55, '#2d2a27'), (1, '#3f3b37')], x1=0, y1=0, x2=1, y2=1),
    grad('tvb', [(0, '#3a3a3a'), (1, '#121212')], x1=0, y1=0, x2=0, y2=1),
    grad('shelfglow', [(0, '#ffb347', 0), (1, '#ffb347', 0.8)], x1=0, y1=0, x2=0, y2=1),
    grad('shade', [(0, '#6fae7e'), (0.7, '#245a35'), (1, '#102e1a')], 'radial', cx='0.4', cy='0.35', r='0.8'),
    grad('sepia', [(0, '#d9c39a'), (1, '#8d6e49')], x1=0, y1=0, x2=0, y2=1),
    grad('bw', [(0, '#e6e6e6'), (0.5, '#8d8d8d'), (1, '#3d3d3d')], x1=0, y1=0, x2=1, y2=1),
    grad('ceil', [(0, '#000', 0.78), (1, '#000', 0.1)], x1=0, y1=0, x2=0, y2=1),
    grad('pnut', [(0, '#f1cf98'), (0.6, '#cf9a5b'), (1, '#8f5e2a')], 'radial', cx='0.35', cy='0.3', r='0.8'),
    grad('wing', [(0, '#e8a04a'), (0.6, '#b85a18'), (1, '#6e2d08')], 'radial', cx='0.35', cy='0.3', r='0.8'),
    grad('glass', [(0, '#fff', 0.25), (0.2, '#fff', 0.02), (0.8, '#fff', 0.05), (1, '#fff', 0.3)], x1=0, y1=0, x2=1, y2=0),
    grad('leak', [(0, '#ffd27a', 0.9), (1, '#ffb347', 0)], 'radial'),
    grad('redceil', [(0, '#7a1616'), (0.5, '#5a0d0d'), (1, '#3a0707')], x1=0, y1=0, x2=0, y2=1),
    grad('redwall', [(0, '#6a1313'), (1, '#4a0c0c')], x1=0, y1=0, x2=0, y2=1),
    grad('drum', [(0, '#b8975a'), (0.3, '#fff0c0'), (0.6, '#e2c47a'), (1, '#7a5a2a')], x1=0, y1=0, x2=1, y2=0),
    grad('ledglow', [(0, '#fff', 0.5), (1, '#fff', 0)], x1=0, y1=0, x2=0, y2=1),
    grad('redamb', [(0, '#a01e1e', 0.22), (1, '#a01e1e', 0)], x1=0, y1=0, x2=0, y2=1),
    grad('tvlight', [(0, '#9fd0ea', 0.22), (1, '#9fd0ea', 0)], 'radial'),
    bottle_grad('ba', '#4a2404', '#c87a1a', '#f0b35a'), bottle_grad('bg', '#0b2213', '#2f7a3e', '#7cc48a'), bottle_grad('bc', '#546e7a', '#b0bec5', '#ffffff'),
    bottle_grad('bd', '#0d0603', '#4a2a12', '#7a4a28'), bottle_grad('br', '#2d0606', '#b22222', '#e86060'), bottle_grad('bb', '#08142a', '#1d4e89', '#5a9ae0'),
    '<pattern id="tin" width="32" height="32" patternUnits="userSpaceOnUse"><rect width="32" height="32" fill="#2a1e14"/><rect x="4" y="4" width="24" height="24" fill="none" stroke="#3d2d1f" stroke-width="2"/><rect x="9" y="9" width="14" height="14" fill="none" stroke="#1a120c" stroke-width="2"/><circle cx="16" cy="16" r="3" fill="#43311f"/></pattern>',
    '<pattern id="lattice" width="7" height="7" patternUnits="userSpaceOnUse"><path d="M0,3.5 H7 M3.5,0 V7" stroke="#7a1a12" stroke-width="1.4"/></pattern>',
]) + '</defs>'

# ---------------- props ----------------
def bottle(x, yb, h, kind, seed, wf=1.0, spout=False):
    r = rnd(seed); w = h * 0.33 * wf; g = {'amber': 'ba', 'green': 'bg', 'clear': 'bc', 'dark': 'bd', 'red': 'br', 'blue': 'bb'}[kind]
    nw = w * 0.38; nh = h * 0.22; sh = h * 0.14; x0 = x - w / 2; top = yb - h
    body = (f'M{x0:.1f},{yb:.1f} L{x0:.1f},{top+nh+sh:.1f} Q{x0:.1f},{top+nh:.1f} {x-nw/2:.1f},{top+nh-2:.1f} L{x-nw/2:.1f},{top+3:.1f} L{x+nw/2:.1f},{top+3:.1f} '
            f'L{x+nw/2:.1f},{top+nh-2:.1f} Q{x+w/2:.1f},{top+nh:.1f} {x+w/2:.1f},{top+nh+sh:.1f} L{x+w/2:.1f},{yb:.1f} Z')
    ly = top + h * 0.5; lh = h * 0.26
    labc = r.choice(['#f3e9d2', '#e8d9b0', '#fff', '#1b1b1b', '#c9a24a']); band = r.choice(['#8a1c1c', '#1d4e89', '#2f6a3a', '#c9a24a', '#222'])
    out = (f'<path d="{body}" fill="url(#{g})"/>'
           f'<rect x="{x0+1:.1f}" y="{ly:.1f}" width="{w-2:.1f}" height="{lh:.1f}" fill="{labc}"/>'
           f'<rect x="{x0+1:.1f}" y="{ly+lh*0.35:.1f}" width="{w-2:.1f}" height="{lh*0.3:.1f}" fill="{band}"/>'
           f'<rect x="{x-nw/2-0.5:.1f}" y="{top:.1f}" width="{nw+1:.1f}" height="4" fill="#1a1a1a"/>'
           f'<path d="M{x0+2:.1f},{top+nh+sh+2:.1f} L{x0+2:.1f},{yb-3:.1f}" stroke="#fff" stroke-opacity="0.35" stroke-width="1.2" stroke-linecap="round"/>')
    if spout: out += f'<rect x="{x-1.6:.1f}" y="{top-7:.1f}" width="3.2" height="8" fill="url(#chrome)"/><rect x="{x-1:.1f}" y="{top-11:.1f}" width="5" height="4" fill="#9a9a9a" transform="rotate(-30 {x:.1f} {top-7:.1f})"/>'
    return out

def shell(x, y, s, rot, shadow=True):
    sh = f'<ellipse cx="{x+1.5*s:.1f}" cy="{y+2.5*s:.1f}" rx="{7*s:.1f}" ry="{3.5*s:.1f}" fill="#000" fill-opacity="0.45" transform="rotate({rot} {x:.1f} {y:.1f})"/>' if shadow else ''
    return (sh + f'<g transform="translate({x:.1f} {y:.1f}) rotate({rot}) scale({s})">'
            '<path d="M0,-12 C6.5,-12 8,-6 5.5,-1.5 C8,3 7,12 0,12 C-7,12 -8,3 -5.5,-1.5 C-8,-6 -6.5,-12 0,-12Z" fill="url(#pnut)" stroke="#6b4320" stroke-width="0.8"/>'
            '<path d="M-2,-10 C-3,-5 -3,5 -2,10 M2,-10 C3,-5 3,5 2,10 M0,-11 C0.5,-5 0.5,5 0,11" stroke="#9a6a35" stroke-width="0.7" fill="none" opacity="0.8"/>'
            '<ellipse cx="-2" cy="-6" rx="1.6" ry="2.6" fill="#fff" fill-opacity="0.35"/></g>')

TV_W, TV_H = 168, 104
def tv(cx, cy, rot):
    w, h = TV_W, TV_H; x = cx - w / 2; y = cy - h / 2; b = 6
    sx, sy, sw, sh = x + b, y + b, w - 2 * b, h - 2 * b
    m = (f'<g transform="rotate({rot} {cx} {cy})"><rect x="{cx-16}" y="{y-8}" width="32" height="12" fill="#0a0a0a"/>'
         f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="#0c0c0c" stroke="#2e2e2e" stroke-width="1.2" filter="url(#ds)"/>'
         f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="1.5" fill="#0b0f0c"/><circle cx="{cx}" cy="{y+h-3}" r="1.2" fill="#3a3a3a"/></g>')
    return m, (sx, sy, sw, sh)

def photo(x, y, w, h, kind, seed, frame=None):
    r = rnd(seed); frame = frame or r.choice(['#3b2414', '#1a1a1a', '#c9a24a', '#5a3a1e', '#2b2b2b'])
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{frame}" filter="url(#ds)"/>', f'<rect x="{x+1.5}" y="{y+1.5}" width="{w-3}" height="{h-3}" fill="none" stroke="#fff" stroke-opacity="0.18"/>']
    m = 4 if min(w, h) > 30 else 3; ix, iy, iw, ih = x + m, y + m, w - 2 * m, h - 2 * m
    if kind in ('team', 'portrait') and min(w, h) > 34:
        out.append(f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" fill="#e8dcc0"/>'); ix, iy, iw, ih = ix + 3, iy + 3, iw - 6, ih - 6
    if kind == 'polaroid':
        out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f4f1ea" filter="url(#ds)"/>']; ix, iy, iw, ih = x + 3, y + 3, w - 6, h - 12; kind = r.choice(['team', 'land'])
    if kind == 'team':
        out.append(f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" fill="url(#sepia)"/>'); per = max(3, int(iw / 7))
        for rr in range(2):
            for i in range(per):
                hx = ix + 4 + i * (iw - 8) / (per - 1) + rr * 2; hy = iy + ih * (0.40 + rr * 0.26)
                out.append(f'<rect x="{hx-3:.1f}" y="{hy+2:.1f}" width="6" height="{ih*0.2:.1f}" fill="#5e4631"/><ellipse cx="{hx:.1f}" cy="{hy:.1f}" rx="2.1" ry="2.6" fill="#4a3522"/>')
    elif kind == 'portrait':
        out.append(f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" fill="url(#bw)"/><ellipse cx="{ix+iw/2:.1f}" cy="{iy+ih*0.42:.1f}" rx="{iw*0.2:.1f}" ry="{ih*0.24:.1f}" fill="#333"/>'
                   f'<path d="M{ix+iw*0.12:.1f},{iy+ih:.1f} Q{ix+iw/2:.1f},{iy+ih*0.52:.1f} {ix+iw*0.88:.1f},{iy+ih:.1f}Z" fill="#222"/>')
    elif kind == 'land':
        out.append(f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" fill="#7a9bb5"/><rect x="{ix}" y="{iy+ih*0.55:.1f}" width="{iw}" height="{ih*0.45:.1f}" fill="#4d6b3a"/>')
        for i in range(4):
            bx = ix + iw * (0.1 + i * 0.22); bw_ = iw * 0.14; bh = ih * (0.2 + r.random() * 0.3)
            out.append(f'<rect x="{bx:.1f}" y="{iy+ih*0.55-bh:.1f}" width="{bw_:.1f}" height="{bh:.1f}" fill="#3b3b3b"/>')
    elif kind == 'news':
        out.append(f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" fill="#e9dfbf"/><rect x="{ix+2}" y="{iy+2}" width="{iw-4}" height="{ih*0.14:.1f}" fill="#2a2a2a"/>'); yy = iy + ih * 0.2
        while yy < iy + ih - 3:
            out.append(f'<rect x="{ix+2}" y="{yy:.1f}" width="{(iw-4)*(0.7+r.random()*0.3):.1f}" height="1" fill="#555"/>'); yy += 3
    elif kind == 'jersey':
        out.append(f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" fill="#1b1b1b"/>'); c = r.choice(['#c8102e', '#1d4e89', '#2f6a3a', '#c9a24a']); cx_ = ix + iw / 2
        out.append(f'<path d="M{cx_-iw*0.38:.1f},{iy+ih*0.12:.1f} L{cx_-iw*0.15:.1f},{iy+ih*0.08:.1f} Q{cx_:.1f},{iy+ih*0.18:.1f} {cx_+iw*0.15:.1f},{iy+ih*0.08:.1f} L{cx_+iw*0.38:.1f},{iy+ih*0.12:.1f} L{cx_+iw*0.46:.1f},{iy+ih*0.35:.1f} L{cx_+iw*0.32:.1f},{iy+ih*0.4:.1f} L{cx_+iw*0.32:.1f},{iy+ih*0.9:.1f} L{cx_-iw*0.32:.1f},{iy+ih*0.9:.1f} L{cx_-iw*0.32:.1f},{iy+ih*0.4:.1f} L{cx_-iw*0.46:.1f},{iy+ih*0.35:.1f}Z" fill="{c}"/>')
        out.append(f'<text x="{cx_:.1f}" y="{iy+ih*0.7:.1f}" font-family="Impact" font-size="{ih*0.34:.1f}" fill="#fff" text-anchor="middle">{r.choice(["33", "7", "12", "88"])}</text>')
    if kind == 'polaroid' or len(out) and out[0].find('#f4f1ea') > 0:
        out.append(f'<rect x="{x+w/2-10}" y="{y-4}" width="20" height="8" fill="#d9c38a" fill-opacity="0.8" transform="rotate(-3 {x+w/2} {y})"/>')
    return ''.join(out)

def pennant(x, y, w, h, color, text, flip=False):
    if not flip: pts = f'{x},{y} {x+w},{y+h/2} {x},{y+h}'; bx = x; tx = x + 9; anchor = 'start'
    else: pts = f'{x+w},{y} {x},{y+h/2} {x+w},{y+h}'; bx = x + w - 6; tx = x + w - 9; anchor = 'end'
    return (f'<polygon points="{pts}" fill="{color}" filter="url(#ds)"/><rect x="{bx}" y="{y}" width="6" height="{h}" fill="#f3e9d2"/>'
            f'<text x="{tx}" y="{y+h/2+3.2:.1f}" font-family="Impact" font-size="{h*0.46:.1f}" fill="#f3e9d2" text-anchor="{anchor}" letter-spacing="0.6">{text}</text>')

def plate(x, y, text, color='#1d4e89'):
    return (f'<rect x="{x}" y="{y}" width="46" height="23" rx="3" fill="#ece9dc" stroke="#9a9a9a" filter="url(#ds)"/><rect x="{x+2}" y="{y+2}" width="42" height="19" rx="2" fill="none" stroke="{color}" stroke-width="0.8"/>'
            f'<text x="{x+23}" y="{y+17}" font-family="Impact" font-size="11" fill="{color}" text-anchor="middle" letter-spacing="0.5">{text}</text>'
            f'<text x="{x+23}" y="{y+6.6}" font-family="Helvetica" font-size="3.4" fill="{color}" text-anchor="middle" letter-spacing="0.5">SHOW-ME STATE</text>')

def sign(x, y, w, h, text, bg='#8a1c1c', fg='#f3e9d2', size=None, font='Impact'):
    size = size or h * 0.5
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" fill="{bg}" filter="url(#ds)"/><rect x="{x+3}" y="{y+3}" width="{w-6}" height="{h-6}" fill="none" stroke="{fg}" stroke-opacity="0.7"/>'
            f'<text x="{x+w/2}" y="{y+h/2+size*0.36:.1f}" font-family="{font}" font-size="{size:.1f}" fill="{fg}" text-anchor="middle" letter-spacing="1">{text}</text>')

def clock(cx, cy, r):
    ticks = ''.join(f'<line x1="{cx+(r-2)*math.cos(a):.1f}" y1="{cy+(r-2)*math.sin(a):.1f}" x2="{cx+(r-4.5)*math.cos(a):.1f}" y2="{cy+(r-4.5)*math.sin(a):.1f}" stroke="#333" stroke-width="1.2"/>' for a in [i * math.pi / 6 for i in range(12)])
    return (f'<circle cx="{cx}" cy="{cy}" r="{r+3}" fill="#111" filter="url(#ds)"/><circle cx="{cx}" cy="{cy}" r="{r}" fill="#f3e9d2"/>{ticks}'
            f'<line x1="{cx}" y1="{cy}" x2="{cx+r*0.5*math.cos(-1.2):.1f}" y2="{cy+r*0.5*math.sin(-1.2):.1f}" stroke="#222" stroke-width="2"/><line x1="{cx}" y1="{cy}" x2="{cx+r*0.75*math.cos(0.4):.1f}" y2="{cy+r*0.75*math.sin(0.4):.1f}" stroke="#222" stroke-width="1.5"/>'
            f'<circle cx="{cx}" cy="{cy}" r="1.5" fill="#8a1c1c"/><circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#glass)"/>')

def football(cx, cy, rot=-18):
    laces = ''.join(f'<line x1="{cx-5+i*3.3:.1f}" y1="{cy-4.5}" x2="{cx-5+i*3.3:.1f}" y2="{cy+0.5}" stroke="#fff" stroke-width="1.1"/>' for i in range(4))
    return (f'<g transform="rotate({rot} {cx} {cy})"><ellipse cx="{cx}" cy="{cy+7}" rx="17" ry="4" fill="#000" fill-opacity="0.5" filter="url(#g3)"/>'
            f'<ellipse cx="{cx}" cy="{cy}" rx="19" ry="10" fill="#6d3b1a" stroke="#3b1c08"/><path d="M{cx-14},{cy} Q{cx},{cy-9} {cx+14},{cy}" stroke="#2e1206" stroke-width="0.8" fill="none"/>'
            f'<path d="M{cx-7},{cy-2} L{cx+7},{cy-2}" stroke="#fff" stroke-width="1.6"/>{laces}'
            f'<path d="M{cx-15},{cy-3} Q{cx-13},{cy} {cx-15},{cy+3} M{cx+15},{cy-3} Q{cx+13},{cy} {cx+15},{cy+3}" stroke="#fff" stroke-width="1.5" fill="none"/>'
            f'<ellipse cx="{cx-6}" cy="{cy-4}" rx="7" ry="2.5" fill="#fff" fill-opacity="0.18"/></g>')

def neon(text, x, y, size, color, core='#fff5f0', anchor='middle', font='Impact'):
    base = f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" text-anchor="{anchor}" letter-spacing="2" fill="none" stroke-linejoin="round" stroke-linecap="round"'
    return (f'{base} stroke="{color}" stroke-width="14" opacity="0.45" filter="url(#g24)">{text}</text>'
            f'{base} stroke="{color}" stroke-width="7" opacity="0.85" filter="url(#g6)">{text}</text>'
            f'{base} stroke="{color}" stroke-width="3.2">{text}</text>'
            f'{base} stroke="{core}" stroke-width="1.3">{text}</text>')

def lamp(x, y):
    return (f'<polygon points="{x-34},{y+16} {x+34},{y+16} {x+210},{y+430} {x-210},{y+430}" fill="url(#cone)" opacity="0.4" filter="url(#g12)"/>'
            f'<line x1="{x}" y1="0" x2="{x}" y2="{y-14}" stroke="#111" stroke-width="2"/>'
            f'<ellipse cx="{x}" cy="{y+26}" rx="32" ry="16" fill="#ffd27a" fill-opacity="0.85" filter="url(#g12)"/>'
            f'<path d="M{x-36},{y+16} Q{x-34},{y-16} {x},{y-18} Q{x+34},{y-16} {x+36},{y+16}Z" fill="url(#shade)" stroke="#0c1f12"/>'
            f'<path d="M{x-36},{y+16} L{x+36},{y+16}" stroke="#f3e9d2" stroke-opacity="0.5" stroke-width="2"/><ellipse cx="{x}" cy="{y+19}" rx="9" ry="6" fill="#fff6d0"/>')

def strand(x0, x1, y0, sag, n, seed, y1=None):
    y1 = y0 if y1 is None else y1; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + 2 * sag
    cols = ['#ff5a4a', '#ffd24a', '#7ad96a', '#5aa8ff', '#ff7ad9', '#ffa040']
    wire = f'<path d="M{x0},{y0} Q{cx:.1f},{cy:.1f} {x1},{y1}" stroke="#0a0806" stroke-width="2" fill="none"/>'
    glows, bulbs = [], []
    for i in range(n):
        t = (i + 0.5) / n; px = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1; py = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1
        c = cols[(i + seed) % len(cols)]; by = py + 7
        glows.append(f'<ellipse cx="{px:.1f}" cy="{by:.1f}" rx="10" ry="13" fill="{c}" fill-opacity="0.7" filter="url(#g6)"/>')
        bulbs.append(f'<rect x="{px-2:.1f}" y="{py:.1f}" width="4" height="4" fill="#2a2a2a"/><ellipse cx="{px:.1f}" cy="{by:.1f}" rx="3.6" ry="5.5" fill="{c}"/><ellipse cx="{px-1.2:.1f}" cy="{by-2:.1f}" rx="1" ry="1.8" fill="#fff" fill-opacity="0.8"/>')
    return ''.join(glows) + wire + ''.join(bulbs)

def stool(cx, yt):
    dots = ''.join(f'<circle cx="{cx+dx}" cy="{yt+dy}" r="1.6" fill="#3a0808"/>' for dx, dy in ((-16, -2), (16, -2), (0, 5), (0, -8)))
    return (f'<ellipse cx="{cx}" cy="{yt+142}" rx="44" ry="9" fill="#000" fill-opacity="0.55" filter="url(#g6)"/>'
            f'<ellipse cx="{cx}" cy="{yt+136}" rx="30" ry="7" fill="none" stroke="url(#chrome)" stroke-width="5"/>'
            f'<rect x="{cx-5}" y="{yt+14}" width="10" height="122" fill="url(#chromeh)"/>'
            f'<ellipse cx="{cx}" cy="{yt+92}" rx="24" ry="5.5" fill="none" stroke="url(#chrome)" stroke-width="3.5"/>'
            f'<rect x="{cx-9}" y="{yt+10}" width="18" height="8" rx="2" fill="url(#chromeh)"/>'
            f'<ellipse cx="{cx}" cy="{yt+9}" rx="43" ry="15" fill="#4e0b0b"/><rect x="{cx-43}" y="{yt}" width="86" height="9" fill="#5c1010"/>'
            f'<ellipse cx="{cx}" cy="{yt}" rx="43" ry="15" fill="url(#vinyl)"/>'
            f'<path d="M{cx-43},{yt+9} A43,15 0 0,0 {cx+43},{yt+9}" fill="none" stroke="url(#chrome)" stroke-width="3"/>'
            f'<path d="M{cx-28},{yt-5} Q{cx-10},{yt-13} {cx+14},{yt-9}" stroke="#fff" stroke-opacity="0.35" stroke-width="3" fill="none" stroke-linecap="round"/>{dots}')

def cigmachine(x, y):
    w, h = 80, 290
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#2a2a2a" stroke="#0a0a0a" stroke-width="1.5" filter="url(#ds)"/>',
           f'<rect x="{x+3}" y="{y+3}" width="{w-6}" height="{h-6}" fill="none" stroke="url(#chrome)" stroke-width="3"/>',
           f'<rect x="{x+9}" y="{y+10}" width="{w-18}" height="34" fill="#f7e9b0" filter="url(#g6)" opacity="0.9"/><rect x="{x+9}" y="{y+10}" width="{w-18}" height="34" fill="#f7e9b0"/>',
           f'<text x="{x+w/2}" y="{y+25}" font-family="Impact" font-size="11.5" fill="#8a1c1c" text-anchor="middle" letter-spacing="1">CIGARETTES</text>',
           f'<text x="{x+w/2}" y="{y+37}" font-family="Helvetica" font-size="5.5" fill="#333" text-anchor="middle" letter-spacing="1">EXACT CHANGE ONLY</text>',
           f'<rect x="{x+9}" y="{y+52}" width="{w-18}" height="130" fill="#101010"/>']
    cols = ['#c8102e', '#f3f3f3', '#1d6b3a', '#c9a24a', '#1d4e89', '#f3f3f3', '#8a1c1c', '#eee', '#3a7a3a', '#2a2a2a', '#d9b24a', '#c8102e']; k = 0
    for row in range(4):
        for col in range(3):
            px = x + 14 + col * 19; py = y + 58 + row * 31; c = cols[k % len(cols)]; k += 1
            out.append(f'<rect x="{px}" y="{py}" width="15" height="24" rx="1" fill="{c}"/><rect x="{px}" y="{py+6}" width="15" height="5" fill="#000" fill-opacity="0.25"/><rect x="{px+1}" y="{py+1}" width="4" height="22" fill="#fff" fill-opacity="0.18"/>')
    out.append(f'<polygon points="{x+9},{y+52} {x+34},{y+52} {x+9},{y+120}" fill="#fff" fill-opacity="0.06"/><rect x="{x+7}" y="{y+190}" width="{w-14}" height="30" fill="#1c1c1c" stroke="#444"/>')
    for i in range(4):
        kx = x + 16 + i * 16; out.append(f'<rect x="{kx-2}" y="{y+196}" width="4" height="18" fill="#555"/><circle cx="{kx}" cy="{y+214}" r="5.5" fill="url(#chrome)"/>')
    out.append(f'<rect x="{x+22}" y="{y+232}" width="36" height="22" rx="2" fill="url(#chrome)"/><rect x="{x+36}" y="{y+237}" width="8" height="2" fill="#000"/><rect x="{x+26}" y="{y+244}" width="28" height="5" fill="#111"/><rect x="{x}" y="{y+h-22}" width="{w}" height="22" fill="#111"/>')
    return ''.join(out)

def keg(cx, yb, h):
    w = h * 0.62; x0 = cx - w / 2; top = yb - h
    return (f'<ellipse cx="{cx:.1f}" cy="{yb:.1f}" rx="{w*0.6:.1f}" ry="{w*0.12:.1f}" fill="#000" fill-opacity="0.55" filter="url(#g3)"/>'
            f'<rect x="{x0:.1f}" y="{top:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{w*0.14:.1f}" fill="url(#steel)" stroke="#2a2a2a" stroke-width="0.8"/>'
            f'<rect x="{x0:.1f}" y="{top+h*0.09:.1f}" width="{w:.1f}" height="{h*0.055:.1f}" fill="url(#steel)" stroke="#333" stroke-width="0.6"/>'
            f'<rect x="{x0:.1f}" y="{top+h*0.86:.1f}" width="{w:.1f}" height="{h*0.055:.1f}" fill="url(#steel)" stroke="#333" stroke-width="0.6"/>'
            f'<ellipse cx="{cx:.1f}" cy="{top:.1f}" rx="{w/2:.1f}" ry="{w*0.1:.1f}" fill="#8a8a8a" stroke="#444" stroke-width="0.8"/>'
            f'<ellipse cx="{cx:.1f}" cy="{top-1:.1f}" rx="{w*0.36:.1f}" ry="{w*0.07:.1f}" fill="none" stroke="#d0d0d0" stroke-width="{max(1, w*0.05):.1f}"/>'
            f'<rect x="{cx-w*0.28:.1f}" y="{top+h*0.4:.1f}" width="{w*0.56:.1f}" height="{h*0.2:.1f}" fill="#f3e9d2"/><rect x="{cx-w*0.28:.1f}" y="{top+h*0.47:.1f}" width="{w*0.56:.1f}" height="{h*0.06:.1f}" fill="#8a1c1c"/>')

def case(cx, yb, h):
    w = h * 1.5; x0 = cx - w / 2; top = yb - h
    return (f'<rect x="{x0:.1f}" y="{top:.1f}" width="{w:.1f}" height="{h:.1f}" fill="#a67c52" stroke="#5a3d20" stroke-width="0.8"/>'
            f'<rect x="{x0:.1f}" y="{top:.1f}" width="{w:.1f}" height="{h*0.18:.1f}" fill="#8f6a44"/><line x1="{cx:.1f}" y1="{top:.1f}" x2="{cx:.1f}" y2="{top+h*0.18:.1f}" stroke="#5a3d20"/>'
            f'<rect x="{x0+w*0.15:.1f}" y="{top+h*0.4:.1f}" width="{w*0.7:.1f}" height="{h*0.32:.1f}" fill="#8a1c1c"/>'
            f'<text x="{cx:.1f}" y="{top+h*0.64:.1f}" font-family="Impact" font-size="{h*0.22:.1f}" fill="#f3e9d2" text-anchor="middle">24 BTLS</text>')


def minilights(x0, x1, y0, sag, n, y1=None):
    y1 = y0 if y1 is None else y1; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + 2 * sag
    wire = f'<path d="M{x0},{y0} Q{cx:.1f},{cy:.1f} {x1},{y1}" stroke="#0a0806" stroke-width="1.2" fill="none"/>'
    g, b = [], []
    for i in range(n):
        t = (i + 0.5) / n; px = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1; py = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1 + 3
        g.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5.5" fill="#ffe9b0" fill-opacity="0.6" filter="url(#g3)"/>')
        b.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="1.8" fill="#fff8e0"/>')
    return ''.join(g) + wire + ''.join(b)

def fan(cx, cy):
    blades = ''.join(f'<ellipse cx="{38*math.cos(a):.1f}" cy="{38*math.sin(a):.1f}" rx="36" ry="9" fill="#3b2a1a" stroke="#120a05" transform="rotate({math.degrees(a):.0f} {38*math.cos(a):.1f} {38*math.sin(a):.1f})"/>' for a in [i * 2 * math.pi / 5 + 0.3 for i in range(5)])
    return (f'<line x1="{cx}" y1="0" x2="{cx}" y2="{cy-8}" stroke="#111" stroke-width="4"/><g transform="translate({cx} {cy}) scale(1 0.42)">{blades}</g>'
            f'<ellipse cx="{cx}" cy="{cy}" rx="15" ry="10" fill="#1a1a1a"/><ellipse cx="{cx}" cy="{cy-3}" rx="12" ry="5" fill="#333"/><ellipse cx="{cx}" cy="{cy+9}" rx="7" ry="5" fill="#2a2a2a"/>'
            f'<line x1="{cx}" y1="{cy+12}" x2="{cx}" y2="{cy+24}" stroke="#444"/><circle cx="{cx}" cy="{cy+26}" r="2" fill="#777"/>')

def drumlamp(cx, cy):
    return (f'<line x1="{cx}" y1="0" x2="{cx}" y2="{cy}" stroke="#111" stroke-width="2"/><ellipse cx="{cx}" cy="{cy+62}" rx="70" ry="18" fill="#ffd27a" fill-opacity="0.6" filter="url(#g12)"/>'
            f'<rect x="{cx-42}" y="{cy}" width="84" height="46" rx="5" fill="url(#drum)"/><rect x="{cx-42}" y="{cy+14}" width="84" height="16" fill="#b22222"/><rect x="{cx-42}" y="{cy+14}" width="84" height="16" fill="url(#glass)"/>'
            f'<text x="{cx}" y="{cy+26}" font-family="Impact" font-size="11" fill="#fff" text-anchor="middle" letter-spacing="2">PEANUT</text>'
            f'<ellipse cx="{cx}" cy="{cy}" rx="42" ry="7" fill="#2a2a2a"/><ellipse cx="{cx}" cy="{cy+46}" rx="42" ry="7" fill="#fff2c8" fill-opacity="0.9"/>')

def roundsign(cx, cy, r):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r+2}" fill="#2a2a2a" filter="url(#ds)"/><circle cx="{cx}" cy="{cy}" r="{r}" fill="#c8102e"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r*0.78:.1f}" fill="none" stroke="#fff" stroke-width="{r*0.08:.1f}"/><circle cx="{cx}" cy="{cy}" r="{r*0.6:.1f}" fill="#c9a24a"/>'
            f'<text x="{cx}" y="{cy-r*0.04:.1f}" font-family="Impact" font-size="{r*0.3:.1f}" fill="#fff" text-anchor="middle" letter-spacing="1">ICE COLD</text>'
            f'<text x="{cx}" y="{cy+r*0.34:.1f}" font-family="Impact" font-size="{r*0.38:.1f}" fill="#1a1a1a" text-anchor="middle" letter-spacing="1">BEER</text><circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#glass)"/>')

def neonbox(x, y, w, h, text, color):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="none" stroke="{color}" stroke-width="7" opacity="0.5" filter="url(#g6)"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="none" stroke="{color}" stroke-width="2.2"/><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="none" stroke="#fff" stroke-width="0.8" opacity="0.8"/>'
            + neon(text, x + w / 2, y + h * 0.74, h * 0.58, color))

def boxsign(x, y, w, h, text, fg='#c8102e'):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" fill="#fff7dc" filter="url(#g3)" opacity="0.8"/><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" fill="#fff7dc" stroke="#222" stroke-width="1.5"/>'
            f'<text x="{x+w/2}" y="{y+h*0.74:.1f}" font-family="Impact" font-size="{h*0.62:.1f}" fill="{fg}" text-anchor="middle" letter-spacing="1.5">{text}</text>')

def pos(x, y):
    return (f'<rect x="{x}" y="{y}" width="46" height="34" rx="3" fill="#0a0a0a" stroke="#333"/><rect x="{x+4}" y="{y+4}" width="38" height="24" fill="#cfe9ff" filter="url(#g3)" opacity="0.8"/><rect x="{x+4}" y="{y+4}" width="38" height="24" fill="#dff1ff"/>'
            + ''.join(f'<rect x="{x+7+i*9}" y="{y+8}" width="7" height="6" fill="#3a7bd5"/>' for i in range(4)) + ''.join(f'<rect x="{x+7+i*9}" y="{y+17}" width="7" height="6" fill="#6aa84f"/>' for i in range(4))
            + f'<rect x="{x+16}" y="{y+34}" width="14" height="8" fill="#222"/><rect x="{x+8}" y="{y+42}" width="30" height="3" fill="#333"/>')

def stool2(cx, yt):
    legs = ''.join(f'<line x1="{cx+dx}" y1="{yt+10}" x2="{cx+dx2}" y2="{yt+140}" stroke="#0b0b0b" stroke-width="4" stroke-linecap="round"/>' for dx, dx2 in ((-30, -36), (30, 36), (-20, -22), (20, 22)))
    return (f'<ellipse cx="{cx}" cy="{yt+142}" rx="42" ry="8" fill="#000" fill-opacity="0.5" filter="url(#g6)"/>{legs}'
            f'<path d="M{cx-33},{yt+95} L{cx+33},{yt+95}" stroke="#151515" stroke-width="3"/><path d="M{cx-23},{yt+98} L{cx+23},{yt+98}" stroke="#151515" stroke-width="2"/>'
            f'<path d="M{cx-34},{yt+6} L{cx-30},{yt-48} Q{cx-30},{yt-58} {cx-20},{yt-58} L{cx+20},{yt-58} Q{cx+30},{yt-58} {cx+30},{yt-48} L{cx+34},{yt+6}" fill="none" stroke="#111" stroke-width="5" stroke-linejoin="round"/>'
            f'<rect x="{cx-29}" y="{yt-44}" width="58" height="8" rx="3" fill="#1b1b1b"/><rect x="{cx-30}" y="{yt-28}" width="60" height="8" rx="3" fill="#1b1b1b"/><rect x="{cx-31}" y="{yt-12}" width="62" height="8" rx="3" fill="#1b1b1b"/>'
            f'<ellipse cx="{cx}" cy="{yt+8}" rx="41" ry="13" fill="#0e0e0e"/><ellipse cx="{cx}" cy="{yt+2}" rx="41" ry="13" fill="#1e1e1e"/><path d="M{cx-26},{yt-3} Q{cx-8},{yt-11} {cx+14},{yt-7}" stroke="#fff" stroke-opacity="0.12" stroke-width="3" fill="none" stroke-linecap="round"/>')

# ---------------- the room ----------------
def room():
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS]
    # black painted wall, red ceiling
    o.append('<g filter="url(#wood)">' + ''.join(f'<rect x="{x}" y="100" width="48" height="{H-100}" fill="{["#1b1412", "#17110f", "#1d1614", "#15100e", "#1a1311"][i % 5]}"/>' for i, x in enumerate(range(0, W, 48))) + '</g>')
    o.append(''.join(f'<line x1="{x}" y1="100" x2="{x}" y2="{H}" stroke="#0a0706" stroke-width="1.4"/>' for x in range(48, W, 48)))
    o.append(f'<rect x="0" y="0" width="{W}" height="108" fill="url(#redceil)"/>' + ''.join(f'<line x1="{x}" y1="0" x2="{x}" y2="108" stroke="#3a0808" stroke-width="3"/>' for x in (130, 330, 530))
             + '<rect x="0" y="52" width="640" height="7" fill="#4a0a0a"/><rect x="0" y="52" width="640" height="1.5" fill="#8a2a2a"/>'
             f'<rect x="0" y="104" width="{W}" height="8" fill="#140707"/><rect x="0" y="104" width="{W}" height="1.5" fill="#7a2a2a"/><rect x="0" y="112" width="{W}" height="54" fill="url(#redamb)"/>')
    # light on the wall from the hanging lamp and the screens
    o.append('<ellipse cx="470" cy="330" rx="260" ry="250" fill="url(#pool)" opacity="0.5"/><ellipse cx="150" cy="330" rx="220" ry="230" fill="url(#pool)" opacity="0.3"/>'
             + ''.join(f'<ellipse cx="{cx}" cy="300" rx="150" ry="120" fill="url(#tvlight)"/>' for cx in (112, 320, 528)))
    # the back bar: red backing, wood posts, white LED strip, glass shelves, bottles
    o.append('<rect x="56" y="292" width="492" height="164" fill="#1a0a0a" filter="url(#ds)"/><rect x="68" y="304" width="468" height="142" fill="url(#redwall)"/>'
             '<g filter="url(#wood)"><rect x="56" y="292" width="12" height="164" fill="#3a2414"/><rect x="536" y="292" width="12" height="164" fill="#3a2414"/><rect x="56" y="292" width="492" height="12" fill="#3a2414"/></g>'
             '<rect x="56" y="292" width="492" height="2" fill="#8a6a40" fill-opacity="0.6"/>'
             '<rect x="72" y="306" width="464" height="70" fill="url(#ledglow)"/><rect x="72" y="305" width="464" height="6" fill="#fff" filter="url(#g6)"/><rect x="72" y="305" width="464" height="3" fill="#fff"/>')
    r = rnd(2); kinds = ['amber', 'green', 'clear', 'dark', 'red', 'blue', 'amber', 'clear', 'dark']
    for sy, n, hmin, hmax in ((358, 16, 36, 44), (410, 14, 40, 48)):
        o.append(f'<rect x="72" y="{sy-50}" width="464" height="50" fill="url(#shelfglow)" opacity="0.35"/>')
        xs = [86 + i * (436 / (n - 1)) for i in range(n)]
        for i, x in enumerate(xs):
            o.append(bottle(x + r.uniform(-3, 3), sy, r.uniform(hmin, hmax), kinds[(i * 4 + sy) % len(kinds)], seed=sy * 100 + i, wf=r.choice([1, 1, 1, 1.35])))
        o.append(f'<rect x="70" y="{sy}" width="468" height="4" fill="#dfe6ea" fill-opacity="0.75"/><rect x="70" y="{sy+4}" width="468" height="16" fill="url(#ledglow)" opacity="0.5"/><rect x="70" y="{sy+4}" width="468" height="2" fill="#000" fill-opacity="0.35"/>')
    # the back counter: pour bottles, baskets, tip jar, the POS screen
    o.append('<rect x="68" y="442" width="468" height="12" fill="#2a1a0c"/><rect x="68" y="442" width="468" height="2" fill="#6b4a2a"/>')
    for i in range(7):
        o.append(bottle(150 + i * 21, 444, 42 + (i % 3) * 3, kinds[(i * 2) % len(kinds)], seed=900 + i, spout=True))
    o.append(''.join(f'<rect x="{404-i*2}" y="{432-i*5}" width="46" height="12" rx="2" fill="#c0392b" stroke="#8e1e14"/><rect x="{404-i*2}" y="{432-i*5}" width="46" height="12" fill="url(#lattice)"/>' for i in range(3)))
    o.append('<rect x="458" y="418" width="18" height="26" rx="3" fill="#fff" fill-opacity="0.22" stroke="#ddd" stroke-opacity="0.6" stroke-width="0.6"/>' + ''.join(f'<ellipse cx="{463+i*3}" cy="{441-(i%2)*2}" rx="2.4" ry="1" fill="#c9a24a"/>' for i in range(4)) + '<text x="467" y="428" font-family="Helvetica" font-size="4.5" fill="#fff" text-anchor="middle">TIPS</text>')
    o.append(pos(486, 400))
    # the walls, crowded
    o.append(roundsign(58, 148, 36) + photo(100, 116, 34, 30, 'land', 13) + photo(100, 150, 34, 32, 'news', 14))
    o.append(neonbox(518, 122, 104, 40, 'ON TAP', '#4fa8ff') + boxsign(526, 168, 90, 18, "BLT'S &amp; WINGS"))
    o.append(plate(194, 196, 'KC 1933') + photo(198, 226, 36, 44, 'team', 17) + photo(402, 196, 40, 48, 'portrait', 18) + '<rect x="400" y="270" width="44" height="4" fill="#3a2414"/>' + football(422, 260))
    o.append(photo(4, 196, 22, 30, 'news', 16) + photo(4, 232, 22, 44, 'jersey', 15) + photo(614, 196, 22, 36, 'land', 19) + photo(614, 238, 22, 44, 'news', 20))
    o.append(photo(84, 312, 34, 40, 'polaroid', 21) + photo(492, 314, 34, 40, 'polaroid', 22) + pennant(230, 468 - 300 + 136, 0, 0, '#0000', '') if False else '')
    # neon over the bar
    o.append(neon('PEANUT', 310, 164, 52, '#ffb347', anchor='end') + neon('NIGHT', 330, 164, 52, '#ff3b3b', anchor='start'))
    # the TVs
    tvs = []
    for cx, rot in ((112, -3), (320, 0), (528, 3)):
        m, scr = tv(cx, 240, rot); o.append(m); tvs.append({'cx': cx, 'cy': 240, 'rot': rot, 'sx': scr[0], 'sy': scr[1], 'sw': scr[2], 'sh': scr[3]})
    # the counter
    o.append('<polygon points="-30,456 562,456 578,502 -40,502" fill="#4a2d16" filter="url(#woodh)"/><polygon points="-30,456 562,456 565,463 -31,463" fill="#fff" fill-opacity="0.1"/>'
             '<polygon points="562,456 574,460 574,600 562,600" fill="#2a1810" filter="url(#wood)"/>'
             '<rect x="-40" y="502" width="602" height="100" fill="#1a110c" filter="url(#wood)"/><rect x="-40" y="502" width="602" height="3" fill="#6b4a2a" fill-opacity="0.8"/>'
             + ''.join(f'<rect x="{x}" y="508" width="2" height="90" fill="#0a0604"/>' for x in range(20, 560, 64))
             + '<rect x="-40" y="584" width="602" height="8" rx="4" fill="#2f2f2f"/><rect x="-40" y="584" width="602" height="2" rx="1" fill="#777"/>' + ''.join(f'<rect x="{x}" y="580" width="8" height="24" rx="2" fill="#222"/>' for x in (40, 200, 360, 520)))
    # taps
    o.append('<rect x="228" y="458" width="54" height="7" rx="2" fill="url(#chrome)"/><rect x="236" y="414" width="36" height="48" rx="7" fill="url(#chromeh)" stroke="#555" stroke-width="0.6"/>'
             + ''.join(f'<line x1="{x}" y1="416" x2="{x}" y2="404" stroke="url(#chrome)" stroke-width="2.5"/><rect x="{x-3.5}" y="386" width="7" height="20" rx="2.5" fill="{c}" stroke="#222" stroke-width="0.5"/>' for x, c in ((242, '#111'), (251, '#8a1c1c'), (260, '#5a3a1e'), (269, '#f3e9d2')))
             + ''.join(f'<rect x="{x-2}" y="446" width="4" height="9" rx="1" fill="url(#chrome)"/>' for x in (242, 251, 260, 269)))
    # things on the bar
    o.append('<rect x="58" y="470" width="26" height="24" rx="2" fill="url(#chromeh)" stroke="#555" stroke-width="0.5"/><rect x="60" y="463" width="22" height="8" fill="#f6f6f6"/>')
    o.append('<ellipse cx="200" cy="493" rx="48" ry="10" fill="#f3f3f3" stroke="#cfcfcf"/><ellipse cx="200" cy="492" rx="40" ry="7" fill="none" stroke="#ddd"/>')
    for hx, rot in ((164, 0), (214, -6)):
        o.append(f'<g transform="rotate({rot} {hx+25} 475)"><rect x="{hx}" y="457" width="48" height="9" rx="2.5" fill="#d9a45b" stroke="#a86a2a" stroke-width="0.8"/>'
                 f'<path d="M{hx},468 q6,-5 12,0 t12,0 t12,0 t12,0" stroke="#5aa73a" stroke-width="4" fill="none"/><rect x="{hx+1}" y="470" width="46" height="4" fill="#d13b2e"/>'
                 f'<path d="M{hx+1},477 q6,-3 12,0 t12,0 t12,0 t11,0" stroke="#8a2b1a" stroke-width="3" fill="none"/><rect x="{hx}" y="479" width="48" height="9" rx="2.5" fill="#d9a45b" stroke="#a86a2a" stroke-width="0.8"/>'
                 f'<line x1="{hx+24}" y1="448" x2="{hx+25}" y2="472" stroke="#c9a24a" stroke-width="1.3"/><circle cx="{hx+24}" cy="448" r="2.2" fill="#2f6a3a"/></g>')
    o.append('<polygon points="289,441 323,441 319,495 293,495" fill="url(#beer)"/><polygon points="292,448 297,448 296,491 293,491" fill="#fff" fill-opacity="0.35"/>'
             '<rect x="288" y="434" width="36" height="12" rx="5" fill="#fff8e6"/>' + ''.join(f'<circle cx="{292+i*8}" cy="{433+(i%2)*2}" r="4.5" fill="#fff8e6"/>' for i in range(5))
             + '<polygon points="289,441 323,441 319,495 293,495" fill="url(#glass)"/>' + ''.join(f'<circle cx="{300+(i*7)%20}" cy="{455+(i*11)%35}" r="0.9" fill="#fff" fill-opacity="0.5"/>' for i in range(7)))
    o.append('<polygon points="380,471 460,471 456,462 432,466 402,460 386,465" fill="#f1e8d2"/>' + ''.join(f'<ellipse cx="{x}" cy="{y}" rx="9.5" ry="6.5" fill="url(#wing)" stroke="#5a2306" stroke-width="0.5" transform="rotate({rt} {x} {y})"/><ellipse cx="{x-3}" cy="{y-2.5}" rx="2.5" ry="1.4" fill="#fff" fill-opacity="0.35" transform="rotate({rt} {x} {y})"/>' for x, y, rt in ((396, 464, -15), (414, 459, 20), (432, 463, -8), (448, 460, 25), (420, 468, 5)))
             + ''.join(f'<rect x="{x}" y="454" width="3" height="14" rx="1" fill="#5aa73a" transform="rotate({rt} {x} 461)"/>' for x, rt in ((458, 10), (462, -14)))
             + '<rect x="378" y="470" width="84" height="26" rx="3" fill="#c0392b" stroke="#8e1e14"/><rect x="378" y="470" width="84" height="26" rx="3" fill="url(#lattice)"/>'
             '<circle cx="472" cy="470" r="7.5" fill="#f6f6f6" stroke="#ccc"/><circle cx="472" cy="470" r="5" fill="#eef1e0"/>')
    o.append('<ellipse cx="520" cy="482" rx="22" ry="5" fill="#111"/><path d="M498,482 Q520,502 542,482Z" fill="#2b2b2b"/>' + ''.join(shell(520 + dx, 478 + dy, 0.55, rt, shadow=False) for dx, dy, rt in ((-10, 0, 20), (-3, -3, -40), (5, -2, 70), (11, 1, 15), (0, 2, -10), (-7, -5, 60), (7, -6, -70)))
             + '<ellipse cx="520" cy="482" rx="22" ry="5" fill="none" stroke="#3a3a3a" stroke-width="1.5"/>')
    rs = rnd(5); o.append(''.join(shell(rs.uniform(100, 540), rs.uniform(478, 496), 0.6, rs.uniform(0, 360)) for _ in range(6)))
    # cigarette machine at the end of the bar
    o.append(cigmachine(556, 330))
    # floor and stools
    ys = [602, 614, 628, 645, 665, 690, 720]
    o.append('<g filter="url(#woodh)">' + ''.join(f'<rect x="0" y="{ys[i]}" width="{W}" height="{ys[i+1]-ys[i]}" fill="{["#2a180c", "#2e1b0e", "#27160b"][i % 3]}"/>' for i in range(len(ys) - 1)) + '</g>'
             + ''.join(f'<rect x="0" y="{y}" width="{W}" height="1.5" fill="#120a05"/>' for y in ys[1:-1]) + '<rect x="0" y="602" width="640" height="14" fill="#000" fill-opacity="0.45"/>'
             '<ellipse cx="170" cy="668" rx="170" ry="42" fill="url(#pool)" opacity="0.4"/><ellipse cx="470" cy="668" rx="170" ry="42" fill="url(#pool)" opacity="0.55"/>')
    rf = rnd(9); o.append(''.join(shell(rf.uniform(0, W), rf.uniform(612, 716), rf.uniform(0.85, 1.2), rf.uniform(0, 360)) for _ in range(26)))
    o.append('<path d="M560,706 q8,-9 16,0 q6,8 -4,10 q-10,2 -12,-10z" fill="#f1e8d2" stroke="#bbb" stroke-width="0.6"/><circle cx="90" cy="700" r="4" fill="#c9a24a" stroke="#6a5010"/><circle cx="90" cy="700" r="2.2" fill="#8a1c1c"/>')
    o.append(stool2(150, 580) + stool2(320, 580) + stool2(490, 580))
    # the ceiling: fan, hanging lamp, strands of little white lights
    o.append(fan(205, 46) + drumlamp(470, 36))
    o.append(minilights(-10, 260, 22, 9, 24) + minilights(260, 650, 18, 14, 34) + minilights(-10, 650, 66, 20, 48) + minilights(380, 650, 92, 8, 24))
    o.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="url(#vig)"/><rect x="0" y="0" width="{W}" height="{H}" fill="#000" filter="url(#grain)" opacity="0.6"/></svg>')
    return ''.join(o), tvs

# ---------------- the back corridor (door) ----------------
def corridor():
    VX, VY = 320, 410; FX0, FY0, FX1, FY1 = 240, 300, 400, 520
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{DW}" height="{DH}" viewBox="0 0 {DW} {DH}">', DEFS]
    # left and right walls as receding planks
    def wall(side):
        g = ['<g filter="url(#woodh)">']; nx = 0 if side < 0 else DW; fx = FX0 if side < 0 else FX1
        steps = list(range(0, 851, 85)); cols = ['#3d2a17', '#382614', '#3f2c19', '#352313']
        for i in range(len(steps) - 1):
            yn0, yn1 = steps[i], steps[i + 1]; yf0 = FY0 + yn0 / 850 * (FY1 - FY0); yf1 = FY0 + yn1 / 850 * (FY1 - FY0)
            g.append(f'<polygon points="{nx},{yn0} {fx},{yf0:.1f} {fx},{yf1:.1f} {nx},{yn1}" fill="{cols[i % 4]}"/>')
        g.append('</g>')
        for yn in steps[1:-1]:
            yf = FY0 + yn / 850 * (FY1 - FY0); g.append(f'<line x1="{nx}" y1="{yn}" x2="{fx}" y2="{yf:.1f}" stroke="#120a05" stroke-width="1.5"/>')
        return ''.join(g)
    o.append(wall(-1) + wall(1))
    # ceiling
    o.append(f'<polygon points="22,0 618,0 {FX1},{FY0} {FX0},{FY0}" fill="#1c140d"/><polygon points="22,0 618,0 {FX1},{FY0} {FX0},{FY0}" fill="url(#ceil)"/>'
             + ''.join(f'<line x1="{320+dx}" y1="0" x2="{320+dx*0.26:.1f}" y2="{FY0}" stroke="#0e0905" stroke-width="2"/>' for dx in (-180, -60, 60, 180)))
    # floor boards running to the door
    o.append('<g filter="url(#woodh)">' + ''.join(f'<polygon points="{xn},960 {xn+80},960 {240+(xn+160)/800*160:.1f},520 {240+(xn+80)/800*160:.1f},520" fill="{["#22150b", "#261809", "#1f130a"][i % 3]}"/>' for i, xn in enumerate(range(-80, 720, 80))) + '</g>'
             + ''.join(f'<line x1="{xn}" y1="960" x2="{240+(xn+80)/800*160:.1f}" y2="520" stroke="#0e0905" stroke-width="1.5"/>' for xn in range(0, 720, 80))
             + f'<polygon points="{FX0},{FY1} {FX1},{FY1} 720,960 -80,960" fill="url(#vig)" opacity="0.6"/>')
    # far wall and the door
    o.append(f'<rect x="{FX0}" y="{FY0}" width="160" height="220" fill="#2a1c10"/><rect x="{FX0}" y="{FY0}" width="160" height="220" fill="#000" fill-opacity="0.35"/>')
    o.append('<rect x="262" y="328" width="116" height="200" fill="url(#leak)" filter="url(#g12)"/><rect x="270" y="334" width="100" height="186" fill="#1a1208" stroke="#0a0603" stroke-width="2"/>'
             '<rect x="266" y="330" width="108" height="192" fill="none" stroke="#3a2414" stroke-width="6"/><rect x="268" y="332" width="104" height="188" fill="none" stroke="#6b4a2a" stroke-opacity="0.6"/>'
             '<rect x="296" y="356" width="48" height="42" rx="2" fill="#ffcc7a" filter="url(#g3)" opacity="0.9"/><rect x="296" y="356" width="48" height="42" rx="2" fill="#f7c76a"/>'
             + ''.join(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#2a1a0c" fill-opacity="0.75"/>' for x, y, w, h in ((302, 374, 5, 14), (309, 370, 4, 18), (330, 372, 6, 16), (316, 380, 20, 4)))
             + '<rect x="296" y="356" width="48" height="42" rx="2" fill="none" stroke="#111" stroke-width="2"/><line x1="320" y1="356" x2="320" y2="398" stroke="#111" stroke-width="1.5"/>'
             '<rect x="280" y="436" width="80" height="8" rx="3" fill="url(#chrome)"/><rect x="276" y="498" width="88" height="18" fill="url(#chromeh)" opacity="0.85"/>'
             '<rect x="270" y="520" width="100" height="4" fill="#ffb347" fill-opacity="0.8" filter="url(#g3)"/>')
    o.append(sign(276, 306, 88, 20, 'STAFF &amp; REGULARS', '#141414', '#f3e9d2', 8.5))
    # kegs on the left, cases on the right
    for i, t in enumerate((0.1, 0.34, 0.58, 0.8)):
        px = 240 * t; py = 850 - 330 * t; h = 190 * (1 - 0.74 * t); cx = px + h * 0.26; yb = py - h * 0.03
        o.append(keg(cx, yb, h) + keg(cx + h * 0.02, yb - h * 0.99, h * 0.98))
        qx = 640 - 240 * t; cx2 = qx - h * 0.4; o.append(case(cx2, yb + h * 0.02, h * 0.42) + case(cx2 + h * 0.02, yb - h * 0.4, h * 0.42) + (case(cx2 - h * 0.01, yb - h * 0.82, h * 0.42) if i < 3 else ''))
    # painted on the left wall, a bucket on the right
    o.append('<g transform="translate(30 316) skewY(14) scale(0.9 1)"><text font-family="Impact" font-size="24" fill="#e8dcc0" fill-opacity="0.75" letter-spacing="2">RESTROOMS</text><text x="150" y="2" font-family="Helvetica" font-size="26" fill="#e8dcc0" fill-opacity="0.75">&#8594;</text></g>')
    o.append('<g transform="translate(560 880)"><ellipse cx="0" cy="8" rx="34" ry="8" fill="#000" fill-opacity="0.5" filter="url(#g6)"/><path d="M-26,-40 L26,-40 L22,8 L-22,8Z" fill="#e3b818" stroke="#8a6a08"/><ellipse cx="0" cy="-40" rx="26" ry="7" fill="#f1cf3a" stroke="#8a6a08"/><ellipse cx="0" cy="-40" rx="20" ry="4.5" fill="#7a5a08"/>'
             '<line x1="8" y1="-44" x2="34" y2="-230" stroke="#8a6a40" stroke-width="5"/><path d="M-4,-36 q10,-14 24,-4 q6,8 -2,14 q-14,6 -22,-10z" fill="#d9d2c0"/></g>')
    # the bulb
    o.append('<ellipse cx="320" cy="210" rx="330" ry="300" fill="url(#pool)" opacity="0.9"/><circle cx="320" cy="160" r="90" fill="#ffd27a" fill-opacity="0.35" filter="url(#g24)"/><circle cx="320" cy="160" r="40" fill="#ffe5a8" fill-opacity="0.55" filter="url(#g12)"/>'
             '<line x1="320" y1="0" x2="320" y2="138" stroke="#111" stroke-width="2.5"/><rect x="313" y="136" width="14" height="12" rx="2" fill="#2a2a2a"/><ellipse cx="320" cy="160" rx="11" ry="15" fill="#fff6d0"/><ellipse cx="320" cy="162" rx="6" ry="9" fill="#fff"/>')
    rf = rnd(21); o.append(''.join(shell(rf.uniform(60, 580), rf.uniform(700, 940), rf.uniform(0.9, 1.3), rf.uniform(0, 360)) for _ in range(14)))
    o.append(f'<rect x="0" y="0" width="{DW}" height="{DH}" fill="url(#vig)"/><rect x="0" y="0" width="{DW}" height="{DH}" fill="#000" filter="url(#grain)" opacity="0.6"/></svg>')
    return ''.join(o)

# ---------------- tiles and strips ----------------
def wall_tile():
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">', DEFS, '<g filter="url(#woodt)">']
    o.append(''.join(f'<rect x="{x}" y="0" width="64" height="256" fill="{["#1b1412", "#17110f", "#1d1614", "#15100e"][i]}"/>' for i, x in enumerate(range(0, 256, 64))))
    o.append('</g>' + ''.join(f'<rect x="{x-1}" y="0" width="2" height="256" fill="#0a0706"/>' for x in range(64, 256, 64)))
    o.append('<rect x="0" y="0" width="256" height="256" fill="#000" filter="url(#grain)" opacity="0.5"/></svg>')
    return ''.join(o)

def cork_tile():
    r = rnd(30)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">{DEFS}<rect width="256" height="256" fill="#b8894e" filter="url(#corkf)"/>'
            + ''.join(f'<ellipse cx="{r.uniform(10, 246):.1f}" cy="{r.uniform(10, 246):.1f}" rx="{r.uniform(1.5, 4):.1f}" ry="{r.uniform(1, 2.5):.1f}" fill="#5a3a1a" fill-opacity="{r.uniform(0.25, 0.55):.2f}" transform="rotate({r.uniform(0, 180):.0f} 128 128)"/>' for _ in range(90))
            + '</svg>')

def chalk_tile():
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">{DEFS}<rect width="256" height="256" fill="#fff" filter="url(#dust)"/></svg>'

def frame_tile():
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="120" height="120" viewBox="0 0 120 120">{DEFS}'
            '<g filter="url(#wood)"><polygon points="0,0 24,24 24,96 0,120" fill="#5a3a1e"/><polygon points="120,0 120,120 96,96 96,24" fill="#3f2814"/></g>'
            '<g filter="url(#woodh)"><polygon points="0,0 120,0 96,24 24,24" fill="#6a4529"/><polygon points="0,120 24,96 96,96 120,120" fill="#33200f"/></g>'
            '<rect x="24" y="24" width="72" height="72" fill="none" stroke="#120a05" stroke-width="3"/><rect x="21" y="21" width="78" height="78" fill="none" stroke="#c9a24a" stroke-opacity="0.35"/>'
            '<rect x="1" y="1" width="118" height="118" fill="none" stroke="#8a6a40" stroke-opacity="0.6" stroke-width="2"/></svg>')

def floor_strip():
    ys = [0, 10, 24, 42, 64, 92, 124, 160]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="640" height="160" viewBox="0 0 640 160">', DEFS, '<g filter="url(#woodht)">']
    o.append(''.join(f'<rect x="0" y="{ys[i]}" width="640" height="{ys[i+1]-ys[i]}" fill="{["#2a180c", "#2e1b0e", "#27160b"][i % 3]}"/>' for i in range(len(ys) - 1)) + '</g>')
    o.append(''.join(f'<rect x="0" y="{y}" width="640" height="1.5" fill="#120a05"/>' for y in ys[1:-1]) + '<rect x="0" y="0" width="640" height="10" fill="#1d1109"/><rect x="0" y="10" width="640" height="18" fill="#000" fill-opacity="0.5"/>'
             '<ellipse cx="170" cy="90" rx="190" ry="60" fill="url(#pool)" opacity="0.5"/><ellipse cx="470" cy="90" rx="190" ry="60" fill="url(#pool)" opacity="0.5"/>')
    rf = rnd(12); o.append(''.join(shell(rf.uniform(0, 640), rf.uniform(30, 150), rf.uniform(0.9, 1.3), rf.uniform(0, 360)) for _ in range(34)))
    o.append('<circle cx="420" cy="120" r="4.5" fill="#c9a24a" stroke="#6a5010"/><circle cx="420" cy="120" r="2.4" fill="#1d4e89"/><path d="M60,130 q8,-9 16,0 q6,8 -4,10 q-10,2 -12,-10z" fill="#f1e8d2" stroke="#bbb" stroke-width="0.6"/>'
             '<rect x="0" y="0" width="640" height="160" fill="url(#vig)" opacity="0.7"/><rect x="0" y="0" width="640" height="160" fill="#000" filter="url(#grain)" opacity="0.6"/></svg>')
    return ''.join(o)

# ---------------- rasterize ----------------
HERE = os.path.dirname(os.path.abspath(__file__)); BIN = os.path.join(HERE, 'svg2png')

def _bin():
    src = BIN + '.swift'
    if not os.path.exists(BIN) or os.path.getmtime(BIN) < os.path.getmtime(src):
        subprocess.run(['swiftc', '-O', src, '-o', BIN], check=True, capture_output=True)
    return BIN

def render(svg, name, w, h, outdir, fmt='jpg', q=82, scale=2):
    """WebKit renders the SVG at scale x its size (build/svg2png.swift); sips pins the exact pixel size."""
    tmp = tempfile.mkdtemp(); p = os.path.join(tmp, name + '.svg'); png = os.path.join(tmp, name + '.png')
    open(p, 'w').write(svg.replace(f'width="{w}" height="{h}"', f'width="{w*scale}" height="{h*scale}"', 1))
    r = subprocess.run([_bin(), p, png, str(w * scale), str(h * scale)], capture_output=True, text=True)
    if not os.path.exists(png): raise RuntimeError(f'render failed for {name}: {r.stdout} {r.stderr}')
    subprocess.run(['sips', '-z', str(h * scale), str(w * scale), png, '--out', png], capture_output=True, check=True)
    os.makedirs(outdir, exist_ok=True); dest = os.path.join(outdir, name + '.' + fmt)
    if fmt == 'jpg': subprocess.run(['sips', '-s', 'format', 'jpeg', '-s', 'formatOptions', str(q), png, '--out', dest], capture_output=True, check=True)
    else: shutil.copy(png, dest)
    shutil.rmtree(tmp, ignore_errors=True)
    return dest

def build_tiles(outdir):
    """The textures the page still draws itself (the room and the hallway are photos in build/photos)."""
    render(wall_tile(), 'wall', 256, 256, outdir, q=80)
    render(cork_tile(), 'cork', 256, 256, outdir, q=80, scale=1)
    render(chalk_tile(), 'chalk', 256, 256, outdir, fmt='png', scale=1)
    render(frame_tile(), 'frame', 120, 120, outdir, fmt='png')
    render(floor_strip(), 'floor', 640, 160, outdir, q=80)

def build(outdir):
    """Renders every image the page needs into outdir; returns the TV screen geometry for the overlay."""
    svg, tvs = room()
    render(svg, 'room', W, H, outdir)
    render(corridor(), 'door', DW, DH, outdir, q=78)
    render(wall_tile(), 'wall', 256, 256, outdir, q=80)
    render(cork_tile(), 'cork', 256, 256, outdir, q=80, scale=1)
    render(chalk_tile(), 'chalk', 256, 256, outdir, fmt='png', scale=1)
    render(frame_tile(), 'frame', 120, 120, outdir, fmt='png')
    render(floor_strip(), 'floor', 640, 160, outdir, q=80)
    return tvs

if __name__ == '__main__':
    import sys, json
    out = sys.argv[1] if len(sys.argv) > 1 else '/tmp/peanut-img'
    print(json.dumps(build(out)))
    for f in sorted(os.listdir(out)): print(f, os.path.getsize(os.path.join(out, f)) // 1024, 'KB')
