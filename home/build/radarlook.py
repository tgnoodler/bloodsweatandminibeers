"""The Ice Radar's look since 2026-11-16 ("Night scope"): one dark charcoal page, a headline and lede written from the radar's own state,
a bigger dial, Iced in ice blue. build/iceradar.py builds its page exactly as before and passes it through apply() as the last step,
so every part and behaviour of the radar is unchanged: the dial and its rings, the blips, the countdown, the tiles, the cards with
their "more" panels, Share and the certificate. To go back to the old look, remove the one call in iceradar.py."""
import re, html as H

ICE = '#2f9df0'      # Iced: ice blue, so it never reads as the red Warning tier
NUM = ['No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve', 'Thirteen', 'Fourteen', 'Fifteen', 'Sixteen']
def _n(k): return NUM[k] if k < len(NUM) else str(k)
def _and(xs):
    xs = list(xs); return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]
def _owners(rows):
    seen = []
    for r in rows:
        if r['owner'] not in seen: seen.append(r['owner'])
    return seen

def words(owners, confirmed, injury, warning, watch, adv, outlook, in_play, next_when, over=False, week=0):
    """The headline and the sentence under it, from what is on the radar right now."""
    iced = _owners(confirmed); live = injury + warning + watch + adv + outlook
    if over:                                                      # every game is final: say so, and count the week in the past tense
        h1 = 'Week %s is over.' % week if week else 'The week is over.'
        lede = ('%s Ice%s: %s.' % (_n(len(confirmed)), '' if len(confirmed) == 1 else 's', _and(iced))) if confirmed else 'Nobody was Iced.'
        if next_when: lede += ' Next kickoff is %s.' % next_when
        return h1, lede
    if warning:
        w = _owners(warning); h1 = '%s %s on Warning.' % (_and(w), 'is' if len(w) == 1 else 'are')
        lede = '%s %s nothing in the 4th quarter.' % (_and(r['player'] for r in warning), 'has' if len(warning) == 1 else 'have')
    elif live:
        on = set(_owners(live)) | set(iced); clear = [o for o in owners if o not in on]
        h1 = 'Only %s is safe.' % clear[0] if len(clear) == 1 else 'Nobody is safe.' if not clear else '%s starter%s at zero.' % (_n(len(live)), ' is' if len(live) == 1 else 's are')
        lede = ('%s starter%s nothing yet.' % (_n(len(live)), ' has' if len(live) == 1 else 's have')) if len(clear) <= 1 else ''
        if injury: lede += ' %s %s hurt.' % (_and(r['player'] for r in injury), 'is' if len(injury) == 1 else 'are')
    elif confirmed:
        h1 = '%s Ice%s so far.' % (_n(len(confirmed)), '' if len(confirmed) == 1 else 's'); lede = ''
    else:
        h1 = 'No Ices yet.'; lede = 'No starter has finished at zero or below this week.'
    if iced: lede = ('%s %s drinking. ' % (_and(iced), 'is' if len(iced) == 1 else 'are')) + lede
    if not in_play and next_when: lede = (lede + ' The next window is %s.' % next_when).strip()
    return h1, ' '.join(lede.split())

CSS = '''
:root{--frost:#1c1917;--frost2:#1c1917;--ink:#f5efe3;--ink2:#a8a29e;--line:#44403c;color-scheme:dark}
body{background:#1c1917!important;background-image:none!important;color:#f5efe3!important;font-family:Archivo,system-ui,sans-serif!important}
.frost,.icewrap,.drips{display:none!important}
header.top{text-align:left!important;padding:26px 2px 6px!important;border-bottom:0!important}
header.top .k{display:block;font:700 11px Archivo,sans-serif;letter-spacing:.18em;text-transform:uppercase;color:#ff6a5c}
header.top .k .dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:#ff4136;box-shadow:0 0 8px #ff4136;margin-right:7px;vertical-align:1px}
header.top h1{margin:8px 0 10px!important;font:400 42px/.95 "Archivo Black",sans-serif!important;text-transform:uppercase;letter-spacing:-.01em!important;color:#f5efe3}
header.top .lede{margin:0;font:500 15.5px/1.45 Archivo,sans-serif;color:#d6d0c4}
header.top .sub{margin-top:10px!important;font:600 10.5px Archivo,sans-serif!important;letter-spacing:.1em!important;color:#78716c!important}
.scope{margin-top:22px!important;width:min(360px,100%)!important}.scope .blip{width:25px!important;height:25px!important;margin:-12.5px 0 0 -12.5px!important}.scope .blip img,.scope .blip .e{width:25px!important;height:25px!important}
.scope .disc{background:radial-gradient(circle,#37322e 0,#141110 72%)!important;box-shadow:0 0 0 1px #f5efe333!important}
.scope .disc .sw{opacity:.7}
.scope .face{border-color:#57534e!important;background:#2a2623!important;filter:grayscale(1) brightness(.6)}
.scope .face.on{filter:none;border-color:var(--tc)!important;box-shadow:0 0 0 2px #1c1917,0 0 14px var(--tc)!important}
.nextw .nl{font:700 11px Archivo,sans-serif!important;letter-spacing:.18em!important;color:#a8a29e!important}
.nextw .nb,.status,h2{font-family:"Archivo Black",sans-serif!important;font-weight:400!important}
.nextw .nb{font-size:19px!important}.status{color:#f5efe3!important;text-transform:uppercase}
h2{font-size:22px!important;letter-spacing:0!important;margin:28px 0 12px!important}
.count span{background:#2a2623!important;border:0!important;border-radius:14px!important;box-shadow:none!important}.count b{color:#f5efe3!important;font-family:"Archivo Black",sans-serif!important;font-weight:400!important}
.board{gap:8px!important}.board .tile{flex:0 0 calc((100% - (var(--cols) - 1) * 8px) / var(--cols))!important}
.tile{border:0!important;border-radius:12px!important;background:#2a2623!important;box-shadow:0 0 0 2px var(--tc,#57534e)!important}
.tile .ribbon{background:var(--tc,#2a2623)!important;border:0!important;color:#fff!important;border-radius:99px!important;box-shadow:none!important;font-family:"Archivo Black",sans-serif!important;font-weight:400!important;letter-spacing:.06em!important;padding:3px 8px 2px!important}
.tile .tname{font-family:"Archivo Black",sans-serif!important;font-weight:400!important;text-transform:uppercase;font-size:15px!important}
.tile.confirmed:after,.tile.confirmed:before,.card.confirmed:before,.card.confirmed:after{display:none!important}.tile.confirmed img.face{filter:none!important}
.card,.ledger,.mini,.tiles .t{background:#2a2623!important;border-radius:14px!important;box-shadow:none!important;color:#f5efe3}
.card{border-width:0!important;box-shadow:inset 0 0 0 1.5px var(--tc,#44403c)!important}.card.confirmed{background:#2a2623!important}
.who b,.names b{font-family:"Archivo Black",sans-serif!important;font-weight:400!important;text-transform:uppercase}
.more{background:#211e1b!important}.pos{background:#3a3531!important;color:#f5efe3}.key{color:#a8a29e!important}
.who .pl,.rec .pl,.people .pl,.tile .stamp.who,.scope .blip img{background:#fff!important}
.chip.share{color:#fff!important}.back a{color:#a8a29e}.foot{color:#78716c!important}
.clear{border-radius:14px!important;box-shadow:none!important}
.spon{margin:16px 0 0}
.spon figcaption{margin:0 0 6px;font:700 11px Archivo,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:#d6d0c4}
.spon .ad{border-radius:8px;overflow:hidden;background:#b5121b}
.spon .ad img{display:block;width:100%;height:auto;aspect-ratio:1000/352;object-fit:cover;object-position:50% 1%}
.spon .call{display:flex;align-items:center;justify-content:center;gap:.5em;padding:5px 10px 4px;font:700 14px Archivo,sans-serif;text-transform:uppercase;color:#fff}
.spon .call b{font:400 21px/1 "Archivo Black",sans-serif;color:#ffef00}
'''

# The playoff sponsor (Tanner, 2026-12-15: "Playoffs Ice Radar brought to you by", with the lawyer ad that ran as Issue 010's sponsor card).
# The picture is the one already on the site for that issue; its lower third is set again here so the banner stays short above the dial.
SPONSOR_FROM = 15
SPONSOR = ('<figure class="spon"><figcaption>Playoffs Ice Radar brought to you by</figcaption><div class="ad"><img src="img/2566d643ce703b.jpg" alt="A lawyer ad: call Brad today" '
           'width="720" height="404" loading="eager" decoding="sync"><div class="call">Free consultation <b>555-BRAD</b></div></div></figure>')

def apply(page, week, owners, confirmed, injury, warning, watch, adv, outlook, in_play, next_when, stamp, over=False):
    h1, lede = words(owners, confirmed, injury, warning, watch, adv, outlook, in_play, next_when, over, week)
    # the middle circle: ice blue glass in place of white frost, its label in white
    page = page.replace('<circle cx="50" cy="50" r="8" fill="#EAF3F8" fill-opacity=".9"/>', '<circle cx="50" cy="50" r="8" fill="%s" fill-opacity=".3" stroke="%s" stroke-width=".5"/>' % (ICE, ICE))
    page = page.replace('text-anchor="middle" fill="#1B4F72" font-family', 'text-anchor="middle" fill="#ffffff" font-family')
    page = page.replace('#1B4F72', ICE).replace('#1b4f72', ICE)
    kicker = ('<i class="dot"></i>Live &middot; ' if in_play else '') + 'Ice Radar &middot; Week %s' % week
    head = ('<header class="top"><span class="k">%s</span><h1>%s</h1>%s<div class="sub">Updated %s &middot; every 2 minutes during games</div></header>'
            % (kicker, H.escape(h1), ('<p class="lede">%s</p>' % H.escape(lede)) if lede else '', stamp))
    if int(week or 0) >= SPONSOR_FROM: head += SPONSOR
    page, n = re.subn(r'<header class="top">.*?</header>', lambda m: head, page, count=1, flags=re.S)
    style = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo+Black&family=Archivo:wght@500;600;700&display=swap"><style>' + CSS + '</style>'
    return page.replace('<div class="wrap">', style + '<div class="wrap">', 1) if '<div class="wrap">' in page else page + style
