# Week 7 editorial, Issue 008. Three stories: lead, mid, closer. 'photo' is an owner's first name, a file in build/photos,
# player:<sleeper id>, chart:<owners>, or placeholder:<label>. 'stat' is one number and its label.
# Numbers in the text must not appear elsewhere in the issue. Text is HTML; paragraphs break with </p><p>.

EDITORIAL = {
    'sub': 'Craig inches toward the bib with nobody to trade with, Ian keeps winning the weeks he drinks, and Pelan drinks two in seven minutes',
    'lead': {
        'title': 'Shut Out Of The Trade Market, Craig Turns To The Wire To Stay Out Of The Bib',
        'deck': 'The busiest owner in the league is 3-11, and the trade market he needs does not exist.',
        'photo': 'wire-craig-wk7.jpg',
        'text': ('Craig lost to Tanner by 45 on Sunday. He is 3-11 after seven weeks, and nobody in the league has had more points scored against him. '
                 'He is two games behind Hayden and PJ, the next two up. Nobody is mathematically last yet. The sim gives him about a one in three chance of carrying the bags, the worst number anyone has.</p><p>'
                 'His answer has been to shop. He has been the most active owner on waivers for a month. This week he outbid Tanner for Xavier Worthy, signed Darnell Washington on Wednesday, cut him Sunday for Hunter Henry, '
                 'lost the Bengals defense to PJ by a dollar and bid on Omar Cooper, who went to Sko for more. Earlier this year he bought Chris Godwin, two defenses and Darius Cooper, who scored nothing and was released.</p><p>'
                 'The roster is not the problem. He has Ja\'Marr Chase, George Kittle and Chuba Hubbard, and any contender would start all of them. Nobody has called. '
                 'This league has not completed a trade all season and the deadline is Week 11. Caleb Williams outscored Jordan Love from his bench on Sunday. '
                 'He plays PJ this week and Hayden in Week 12, and those two games decide the bib. Last year it was Sko, who put his phone number on the golf balls.'),
    },
    'mid': {
        'title': 'Ian Is A Better Team When He Owes A Smirnoff',
        'deck': 'He replaced an empty slot with the Panthers, lost three points on the deal, and won by 61 anyway. He has four seasons of this.',
        'photo': 'graphic:scatter', 'wide': True,
        'text': ('Two weeks ago Ian left a lineup slot empty. An empty slot scores zero, which is an Ice, and he lost to Brad. He signed the Panthers defense so it would not happen again. '
                 'On Sunday the Panthers scored minus three. The empty slot would have beaten them. He owes the same Smirnoff either way, and this time he spent a roster spot on it.</p><p>'
                 'He also beat Hayden by 61. Ian with a Smirnoff Ice coming is a better fantasy team than Ian without one, and the record says so. Since 2023 he has been iced in 14 different weeks, third most in the league. '
                 'He is 11-3 in those weeks, 79 percent. Across every week he has played, three and a half seasons of them, he wins about 54 percent. The rest of the league together wins 40 percent of its iced weeks. '
                 'The only Ice that has ever cost him a game was the empty slot.</p><p>'
                 'He owes the bottle by noon Sunday. He plays Pelan at noon Sunday and is favored. Pelan owes one too.'),
    },
    'closer': {
        'title': 'Two Bottles In Seven Minutes: Pelan Beats One Clock And Starts Another',
        'deck': 'One bottle due at 3:25, a second coming together on the field, both drunk with minutes left.',
        'photo': 'graphic:diptych', 'wide': True,
        'text': ('Pelan started Sunday owing a bottle. DJ Moore had given him nothing the week before, and the deadline was 3:25 in the afternoon. That left plenty of time. '
                 'He also had the 49ers defense in his lineup, kicking off in Atlanta at noon. They sat on zero and stayed there.</p><p>'
                 'The chat watched two things at once. The 49ers did not move. The clock did. At 3:16 the first video arrived, nine minutes clear of the deadline and the closest anyone has come to a penalty this season. '
                 'At 3:23 the second one arrived. It was for the 49ers, whose game was still going and who were still at zero. He drank for an Ice that had not finished happening, seven minutes after the first video and still inside the first video\'s deadline. '
                 'The second one was better than the first.</p><p>'
                 'Then he beat Brad 141 to 76, with the 49ers at zero in his lineup and Dak Prescott and Blake Corum on the bench. The 49ers bottle is due by noon this Sunday. He plays Ian at noon this Sunday. Ian also owes a bottle by noon Sunday.'),
    },
}

# Ice proof photos for the blotter: (owner, a word from the player field) -> file in build/photos
PHOTOS = {('Ian', 'CAR'): 'ice-ian-wk7.jpg', ('Pelan', 'SF'): 'ice-pelan-wk7.jpg', ('Sko', 'PHI'): 'ice-sko-wk7.jpg'}


# head-to-head record in the weeks each owner got iced, 2023 to now, as a bar of winning percentage; Ian in red
def iced(g):
    import json, os
    from collections import defaultdict
    ROOT = g['ROOT']; av = g['av']
    rec = defaultdict(lambda: [0, 0])
    for r in json.load(open(os.path.join(ROOT, 'data', 'raw', 'history', 'allgames.json'))):
        if r['playoff']: continue
        if any((r['pp'].get(p) or 0) <= 0 for p in r['starters']): rec[r['owner']][0 if r['pts'] > r['opp_pts'] else 1] += 1
    for wk in g['S']['weeks']:
        for o, t in wk['teams'].items():
            if any(p['pts'] <= 0 for p in t['starters']): rec[o][0 if t['h2h'] == 'W' else 1] += 1
    order = sorted(rec, key=lambda o: (-rec[o][0] / sum(rec[o]), -sum(rec[o])))
    rest_w = sum(w for o, (w, l) in rec.items() if o != 'Ian'); rest_n = sum(w + l for o, (w, l) in rec.items() if o != 'Ian')
    rest = rest_w / rest_n
    rows = ''
    for o in order:
        w, l = rec[o]; pct = w / (w + l); ian = o == 'Ian'
        rows += (f'<div class="icr{" ian" if ian else ""}"><span class="icn">{av(o, 18)}<b>{o}</b></span>'
                 f'<span class="icb"><i style="width:{pct * 100:.0f}%"></i><em style="left:{rest * 100:.0f}%"></em></span>'
                 f'<span class="icv">{w}-{l}</span><span class="icp">{pct * 100:.0f}%</span></div>')
    return (f'<div class="icw"><div class="ich"><span>Record in the weeks he got iced, 2023 to now</span><span>head to head</span></div>{rows}'
            f'<p class="cap">Dotted line: the rest of the league together, {rest_w}-{rest_n - rest_w}, {rest * 100:.0f} percent. Regular season only.</p></div>'
            '<style>.icw{max-width:520px;margin:0 auto;text-align:left;border:1px solid #1e161133;border-radius:6px;padding:8px 10px 6px;background:#fffdf7}'
            '.ich{display:flex;justify-content:space-between;font-family:Verdana,sans-serif;font-size:8px;letter-spacing:.14em;text-transform:uppercase;color:#5c5a54;padding-bottom:6px;border-bottom:1px solid #1e161122;margin-bottom:4px}'
            '.icr{display:grid;grid-template-columns:92px 1fr 36px 36px;gap:6px;align-items:center;padding:3px 0;font-size:12px}.icn{display:flex;align-items:center;gap:5px;min-width:0}.icn b{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}'
            '.icb{position:relative;height:12px;background:#1e161111;border-radius:2px}.icb i{position:absolute;left:0;top:0;bottom:0;background:#8a857a;border-radius:2px}.icr.ian .icb i{background:#b3121b}.icr.ian b{color:#b3121b}'
            '.icb em{position:absolute;top:-2px;bottom:-2px;border-left:2px dotted #1e1611}.icv{font-family:Courier New,monospace;font-size:11px;color:#5c5a54;text-align:right}.icp{font-family:Georgia,serif;font-weight:bold;text-align:right}.icr.ian .icp{color:#b3121b}'
            '</style>')


# the Smirnoff effect: each owner's head-to-head win rate in all weeks (grey dot) against the weeks he got iced (bottle), 2023 to now;
# the line between them is what a pending Ice does to him. Sorted by lift, so Ian is on top and Ty on the bottom.
def effect(g):
    import json, os
    from collections import defaultdict
    ROOT = g['ROOT']
    allr = defaultdict(lambda: [0, 0]); ice = defaultdict(lambda: [0, 0])
    for r in json.load(open(os.path.join(ROOT, 'data', 'raw', 'history', 'allgames.json'))):
        if r['playoff']: continue
        k = 0 if r['pts'] > r['opp_pts'] else 1; allr[r['owner']][k] += 1
        if any((r['pp'].get(p) or 0) <= 0 for p in r['starters']): ice[r['owner']][k] += 1
    for wk in g['S']['weeks']:
        for o, t in wk['teams'].items():
            k = 0 if t['h2h'] == 'W' else 1; allr[o][k] += 1
            if any(p['pts'] <= 0 for p in t['starters']): ice[o][k] += 1
    pct = lambda r: r[0] / (r[0] + r[1])
    order = sorted(allr, key=lambda o: -(pct(ice[o]) - pct(allr[o])))
    W_, L_, R_, T_, RH = 560, 92, 118, 34, 26
    H_ = T_ + RH * len(order) + 30
    x = lambda v: L_ + v * (W_ - L_ - R_)
    F = 'font-family="Archivo Narrow,Verdana,sans-serif"'
    out = f'<svg viewBox="0 0 {W_} {H_}" style="width:100%;max-width:560px;display:block;margin:0 auto" role="img">'
    for v, lab in ((0.25, '25%'), (0.5, '50%'), (0.75, '75%'), (1.0, '100%')):
        out += f'<line x1="{x(v):.1f}" x2="{x(v):.1f}" y1="{T_ - 6}" y2="{H_ - 24}" stroke="#1e1611" stroke-opacity=".12"/><text x="{x(v):.1f}" y="{H_ - 10}" font-size="10" fill="#5c5a54" text-anchor="middle" {F}>{lab}</text>'
    out += f'<text x="{x(0.5):.1f}" y="{T_ - 14}" font-size="10" fill="#5c5a54" text-anchor="middle" letter-spacing="1.5" {F}>HEAD-TO-HEAD WIN RATE, 2023 TO NOW</text>'
    for i, o in enumerate(order):
        y = T_ + RH * i + RH / 2; a, b = pct(allr[o]), pct(ice[o]); ian = o == 'Ian'
        col = '#b3121b' if ian else ('#145A3A' if b > a else '#8a857a')
        out += f'<text x="{L_ - 10}" y="{y + 4:.1f}" font-size="13" text-anchor="end" font-weight="{"bold" if ian else "normal"}" fill="{"#b3121b" if ian else "#1e1611"}" font-family="Georgia,serif">{o}</text>'
        out += f'<line x1="{x(a):.1f}" x2="{x(b):.1f}" y1="{y:.1f}" y2="{y:.1f}" stroke="{col}" stroke-width="{3 if ian else 2}" stroke-opacity=".55"/>'
        out += f'<circle cx="{x(a):.1f}" cy="{y:.1f}" r="4.5" fill="#f6f2e8" stroke="#1e1611" stroke-width="1.5"/>'
        bx = x(b)   # a bottle: body, neck, cap
        out += (f'<g transform="translate({bx:.1f},{y:.1f})"><rect x="-4" y="-5" width="8" height="13" rx="2" fill="{col}"/><rect x="-2" y="-11" width="4" height="7" fill="{col}"/>'
                f'<rect x="-2.6" y="-13" width="5.2" height="2.6" fill="#1e1611"/></g>')
        out += f'<text x="{W_ - R_ + 10}" y="{y + 4:.1f}" font-size="11" fill="{col if ian else "#5c5a54"}" font-weight="{"bold" if ian else "normal"}" font-family="Courier New,monospace">{ice[o][0]}-{ice[o][1]} iced</text>'
    out += '</svg>'
    return (out + '<p class="cap">Dot: his win rate in every week he has played. Bottle: his win rate in the weeks he got iced. '
            'Green means the Ice helps. Grey means it does not. Three men get a nudge from the bottle. Ian gets 23 points of win rate.</p>')


# the same two rates as a scatter: overall win rate across, iced-week win rate up, each owner a photo; the diagonal is where the Ice changes nothing
def scatter(g):
    import json, os, math
    from collections import defaultdict
    ROOT = g['ROOT']; IMG_ = g['OWNER_IMG']; slug = g['slug']
    allr = defaultdict(lambda: [0, 0]); ice = defaultdict(lambda: [0, 0])
    for r in json.load(open(os.path.join(ROOT, 'data', 'raw', 'history', 'allgames.json'))):
        if r['playoff']: continue
        k = 0 if r['pts'] > r['opp_pts'] else 1; allr[r['owner']][k] += 1
        if any((r['pp'].get(p) or 0) <= 0 for p in r['starters']): ice[r['owner']][k] += 1
    for wk in g['S']['weeks']:
        for o, t in wk['teams'].items():
            k = 0 if t['h2h'] == 'W' else 1; allr[o][k] += 1
            if any(p['pts'] <= 0 for p in t['starters']): ice[o][k] += 1
    pct = lambda r: r[0] / (r[0] + r[1])
    W_, H_, L_, R_, T_, B_ = 560, 500, 54, 20, 30, 50
    X0, X1, Y0, Y1 = 0.3, 0.7, 0.1, 0.9
    x = lambda v: L_ + (v - X0) / (X1 - X0) * (W_ - L_ - R_)
    y = lambda v: H_ - B_ - (v - Y0) / (Y1 - Y0) * (H_ - T_ - B_)
    F = 'font-family="Archivo Narrow,Verdana,sans-serif"'
    RAD = {o: (22 if o == 'Ian' else 13) for o in allr}
    pos = {o: [x(pct(allr[o])), y(pct(ice[o]))] for o in allr}
    for _ in range(200):   # push overlapping photos apart a little; the dots stay within a few pixels of the truth
        for a_ in pos:
            for b_ in pos:
                if a_ >= b_: continue
                dx = pos[b_][0] - pos[a_][0]; dy = pos[b_][1] - pos[a_][1]; d = math.hypot(dx, dy) or 0.01; need = RAD[a_] + RAD[b_] + 3
                if d < need:
                    push = (need - d) / 2; ux, uy = dx / d, dy / d
                    pos[a_][0] -= ux * push; pos[a_][1] -= uy * push; pos[b_][0] += ux * push; pos[b_][1] += uy * push
    out = f'<svg viewBox="0 0 {W_} {H_}" style="width:100%;max-width:560px;display:block;margin:0 auto" role="img"><defs>'
    for o in allr: out += f'<clipPath id="cp-{slug(o)}"><circle cx="0" cy="0" r="{RAD[o]}"/></clipPath>'
    out += '</defs>'
    for v in (0.3, 0.4, 0.5, 0.6, 0.7):
        out += f'<line x1="{x(v):.1f}" x2="{x(v):.1f}" y1="{T_}" y2="{H_ - B_}" stroke="#1e1611" stroke-opacity=".1"/><text x="{x(v):.1f}" y="{H_ - B_ + 16}" font-size="10" fill="#5c5a54" text-anchor="middle" {F}>{v * 100:.0f}%</text>'
    for v in (0.2, 0.4, 0.6, 0.8):
        out += f'<line x1="{L_}" x2="{W_ - R_}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#1e1611" stroke-opacity=".1"/><text x="{L_ - 6}" y="{y(v) + 4:.1f}" font-size="10" fill="#5c5a54" text-anchor="end" {F}>{v * 100:.0f}%</text>'
    out += f'<line x1="{x(X0):.1f}" y1="{y(X0):.1f}" x2="{x(X1):.1f}" y2="{y(X1):.1f}" stroke="#1e1611" stroke-width="1.5" stroke-dasharray="5 4" stroke-opacity=".5"/>'
    ang = -math.degrees(math.atan2(y(X0) - y(X1), x(X1) - x(X0)))
    lx, ly = x(0.49), y(0.515)
    out += f'<text x="{lx:.1f}" y="{ly:.1f}" font-size="10" fill="#5c5a54" text-anchor="end" transform="rotate({ang:.1f} {lx:.1f} {ly:.1f})" {F}>THE ICE CHANGES NOTHING</text>'
    out += f'<text x="{x(0.31):.1f}" y="{y(0.86):.1f}" font-size="10.5" fill="#145A3A" letter-spacing="1" {F}>BETTER WHEN ICED</text>'
    out += f'<text x="{x(0.69):.1f}" y="{y(0.13):.1f}" font-size="10.5" fill="#b3121b" text-anchor="end" letter-spacing="1" {F}>WORSE WHEN ICED</text>'
    out += f'<text x="{(L_ + W_ - R_) / 2:.1f}" y="{H_ - 8}" font-size="10" fill="#5c5a54" text-anchor="middle" letter-spacing="1.5" {F}>WIN RATE, EVERY WEEK SINCE 2023</text>'
    out += f'<text x="12" y="{(T_ + H_ - B_) / 2:.1f}" font-size="10" fill="#5c5a54" text-anchor="middle" letter-spacing="1.5" transform="rotate(-90 12 {(T_ + H_ - B_) / 2:.1f})" {F}>WIN RATE IN THE WEEKS HE GOT ICED</text>'
    # label side: below by default; a few go above or beside so they clear their neighbours
    side = {'Craig': 'above', 'PJ': 'below', 'Sko': 'below', 'Brad': 'above', 'Ethan': 'above', 'Will': 'below', 'Pelan': 'right', 'Tanner': 'right', 'Hayden': 'left', 'Ty': 'below', 'John T': 'right', 'Ian': 'below'}
    for o in sorted(allr, key=lambda o: o == 'Ian'):
        cx, cy = pos[o]; r_ = RAD[o]; ian = o == 'Ian'; ring = '#b3121b' if ian else '#1e1611'
        if IMG_.get(o):
            out += f'<g transform="translate({cx:.1f},{cy:.1f})"><image href="{IMG_[o]}" x="-{r_}" y="-{r_}" width="{2 * r_}" height="{2 * r_}" preserveAspectRatio="xMidYMid slice" clip-path="url(#cp-{slug(o)})"/><circle r="{r_}" fill="none" stroke="{ring}" stroke-width="{3 if ian else 1.5}"/></g>'
        else:
            out += f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_}" fill="#f6f2e8" stroke="{ring}" stroke-width="{3 if ian else 1.5}"/>'
        sd = side.get(o, 'below')
        dx, dy, anchor = {'below': (0, r_ + 12, 'middle'), 'above': (0, -r_ - 5, 'middle'), 'left': (-r_ - 4, 4, 'end'), 'right': (r_ + 4, 4, 'start')}[sd]
        lab = f'{o} {ice[o][0]}-{ice[o][1]}' if ian else o
        out += f'<text x="{cx + dx:.1f}" y="{cy + dy:.1f}" font-size="{12.5 if ian else 10}" text-anchor="{anchor}" font-weight="{"bold" if ian else "normal"}" fill="{ring}" font-family="Georgia,serif">{lab}</text>'
    out += '</svg>'
    return out + '<p class="cap">Head to head, regular season, 2023 to now. On the dotted line an Ice makes no difference to a man. Ian is 11-3 when iced and about .550 the rest of the time.</p>'


# the same proof photo twice: as filed at 3:16, and seven minutes later, mirrored and a little blurrier
def diptych(g):
    src = g['photo']('clock-scott-wk7.jpg')
    return ('<div class="dip"><figure><img src="' + src + '"><figcaption><b>3:16</b> last week\'s Ice</figcaption></figure>'
            '<figure><img src="' + src + '" style="transform:scaleX(-1);filter:blur(1.2px) saturate(.85)"><figcaption><b>3:23</b> this week\'s Ice</figcaption></figure></div>'
            '<style>.dip{display:grid;grid-template-columns:1fr 1fr;gap:10px;max-width:560px;margin:0 auto}.dip figure{margin:0}.dip img{width:100%;display:block;border-radius:8px;border:1px solid #1e161133}'
            '.dip figcaption{font-family:Verdana,sans-serif;font-size:9px;letter-spacing:.14em;text-transform:uppercase;color:#5c5a54;margin-top:6px;text-align:center}.dip figcaption b{font-family:Georgia,serif;font-size:14px;letter-spacing:0;color:#1e1611;margin-right:6px}</style>')

GRAPHICS = {'iced': iced, 'effect': effect, 'scatter': scatter, 'diptych': diptych}
