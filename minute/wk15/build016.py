#!/usr/bin/env python3
"""Builds the two Week 15 pages from Issue 015's page: same masthead, styles and furniture, new stories.

  issues/016.html        Issue 016: the lead, Dateline and The Playoff Picture, with a door to the special edition.
  issues/016-special.html  The Christmas special edition, A BSMB Carol: a picture book whose pages turn.

The special is reached from Issue 016 and is not an issue of its own. Its name is deliberately not "016-extra": both
builds take the newest NNN.html or NNN-extra.html in issues/ to be the newest issue, and would send the menu's Minute
link, on every page, to the picture book in place of Issue 016.

Run from the repo root:  python3 minute/wk15/build016.py [folder holding the artwork]
The artwork is copied into img/ under names made from its contents, the way the home build names pictures, and what
each piece became is written down in minute/wk15/pictures.json. Without the artwork folder the pages are built from
that list and the pictures already in img/.
"""
import hashlib, html, io, json, os, re, sys

ART = sys.argv[1] if len(sys.argv) > 1 else 'minute/wk15/art'
SRC, OUT, OUT_X = 'issues/015.html', 'issues/016.html', 'issues/016-special.html'
TO_BOOK = '016-special.html#open'        # from the issue, the link goes straight into the open book
PICS = 'minute/wk15/pictures.json'       # artwork name -> [picture in img/, width, height]
made = json.load(open(PICS)) if os.path.exists(PICS) else {}
e = lambda t: html.escape(t, quote=False).replace("'", '&rsquo;').replace('&quot;', '"')


def q(t):
    """Typeset plain text: curly quotes and apostrophes, as the other issues have them."""
    t = html.escape(t, quote=False)
    t = re.sub(r'(^|[\s(\[>])"', r'\1&ldquo;', t).replace('"', '&rdquo;')
    t = re.sub(r"(^|[\s(\[>])'", r'\1&lsquo;', t).replace("'", '&rsquo;')
    return t


def picture(name, width, quality=84):
    """Resize a piece of artwork, save it under img/ by its fingerprint, and return its path from an issue page."""
    if not os.path.exists(os.path.join(ART, name)):         # no artwork here: the picture as it was last made
        fn, w, h = made[name]
        assert os.path.exists('img/' + fn), 'img/%s is missing and so is the artwork for %s' % (fn, name)
        return '../img/' + fn, w, h
    from PIL import Image
    im = Image.open(os.path.join(ART, name)).convert('RGB')
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, 'JPEG', quality=quality, optimize=True, progressive=True)
    data = buf.getvalue()
    fn = hashlib.sha1(data).hexdigest()[:14] + '.jpg'
    if not os.path.exists('img/' + fn):
        open('img/' + fn, 'wb').write(data)
    made[name] = [fn, im.width, im.height]
    return '../img/' + fn, im.width, im.height


def paras(text):
    return ''.join(x if x.startswith('<div') else '<p>%s</p>' % x for x in text)


s = open(SRC).read()

# ---------------- pictures ----------------
LEAD, _, _ = picture('lead.png', 1400, 86)
MID, _, _ = picture('dateline.png', 1600, 88)
PLATES = [picture('plate%d.png' % i, 1100, 84)[0] for i in range(1, 10)]
json.dump(made, open(PICS, 'w'), indent=1, sort_keys=True)
BANNER = '../img/97ef76ff58648e.jpg'            # The Playoff Picture, from Issue 015

# ---------------- masthead ----------------
a = s.index('<div class="rule"><span>&#129482;</span></div><div id="s-lead">')
head0 = s[:a]
head = head0
head = head.replace('<title>The Mini Beer Minute - Week 14</title>', '<title>The Mini Beer Minute - Week 15</title>')
head = head.replace('Blood, Sweat &amp; Mini Beers &middot; Week 14 Readout', 'Blood, Sweat &amp; Mini Beers &middot; Week 15 Readout')
SUB = ('ESPN Films looks at Brad&rsquo;s third first-round exit, Dateline returns to Hayden, four owners are left in '
       'The Playoff Picture, and the commissioner is visited by three spirits in a Christmas special edition.')
head = re.sub(r'<div class="sub">.*?</div>', '<div class="sub">%s</div>' % SUB, head, count=1, flags=re.S)
head = head.replace('<div class="badge">ISSUE 015</div>', '<div class="badge">ISSUE 016</div>')
head = re.sub(r'<div class="inside">.*?</div>',
              '<div class="inside"><span class="ins">Inside</span><a href="#s-mid">Dateline<span class="pg">A2</span></a>'
              '<a href="#s-carol">A BSMB Carol<span class="pg">Special</span></a>'
              '<a href="#s-closer">The Playoff Picture<span class="pg">A3</span></a></div>', head, count=1, flags=re.S)
BOOK_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 6c-2-1.6-5-2-8-1.5v13c3-.5 6-.1 8 1.5"/><path d="M12 6c2-1.6 5-2 8-1.5v13c-3-.5-6-.1-8 1.5"/><path d="M12 6v13"/></svg>'
FLIP_SVG = re.search(r'(<svg viewBox="0 0 24 24" fill="none".*?</svg>)Flip to The Back Pages', head, re.S).group(1)
TOPBTN = r'<button type="button" class="flipbtn lite top" data-flip="back">.*?</button>'
head = re.sub(TOPBTN, '<a class="flipbtn lite top" href="%s">' % TO_BOOK + BOOK_SVG + 'The Christmas Special Edition<span class="fb-s">A BSMB Carol &middot; a picture book</span></a>',
              head, count=1, flags=re.S)
head = head.replace('Wednesday, December 16, 2026', 'Friday, December 25, 2026')
assert 'Friday, December 25' in head and 'ISSUE 016' in head and 'Week 15 Readout' in head and 'The Christmas Special Edition' in head

GFX_CSS = ('<style>.gx{max-width:560px;margin:18px auto 20px;font-family:Verdana,sans-serif;font-style:normal;text-align:left;border:1px solid #1e1611;background:#fffdf7;color:#1e1611}'
           '.gx-t{background:#1e1611;color:#fffdf7;font-family:Georgia,serif;font-weight:bold;font-size:17px;line-height:1.2;padding:9px 12px}'
           '.gx-t small{display:block;font:normal 9.5px Verdana,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#F2C14E;margin-top:3px}'
           '.gx-r{display:grid;grid-template-columns:52px minmax(0,1fr) auto;align-items:center;gap:10px;padding:10px 12px;border-top:1px solid #1e161122}'
           '.gx-r:first-of-type{border-top:0}.gx-y{font-family:"Old Standard TT",Georgia,serif;font-weight:700;font-size:21px;line-height:1}'
           '.gx-o{display:flex;align-items:center;gap:8px;font-size:11px;line-height:1.35;color:#5c5a54;min-width:0}.gx-o b{display:block;font-family:Georgia,serif;font-size:14.5px;color:#111}'
           '.gx-s{text-align:right;font-family:"Old Standard TT",Georgia,serif;font-weight:700;font-size:23px;line-height:1;font-variant-numeric:tabular-nums}'
           '.gx-s small{display:block;font:normal 10px Verdana,sans-serif;color:#b3121b;margin-top:4px}.gx-s.z{color:#b3121b}'
           '.gx-f{display:flex;justify-content:space-between;align-items:baseline;gap:10px;padding:10px 12px;border-top:3px solid #b3121b;font-size:11px;color:#5c5a54}'
           '.gx-f b{font-family:"Old Standard TT",Georgia,serif;font-size:26px;line-height:1;color:#111}'
           '.gx-n{padding:8px 12px 10px;border-top:1px solid #1e161122;font-size:10.5px;line-height:1.5;color:#5c5a54}</style>')
_av = lambda o, n=34: '<span class="av o-%s" style="width:%dpx;height:%dpx;margin:0;flex:none"></span>' % (o, n, n)
_fr = lambda y, o, name, mine, theirs: ('<div class="gx-r"><div class="gx-y">%s</div><div class="gx-o">%s<span>Lost to<b>%s</b></span></div><div class="gx-s">%s<small>to %s</small></div></div>' % (y, _av(o), name, mine, theirs))
FILM = (GFX_CSS + '<div class="gx"><div class="gx-t">Brad In The Playoffs<small>The complete filmography</small></div>'
        + _fr('2023', 'ty', 'Ty', '135.92', '138.56') + _fr('2025', 'john-t', 'John T', '150.10', '188.30') + _fr('2026', 'pelan', 'Pelan', '156.94', '168.28')
        + '<div class="gx-f"><span><b>0-3</b> &nbsp;in playoff games</span><span>He scored more each time.</span></div></div>')
_br = lambda name, pos, pts, z=False: ('<div class="gx-r" style="grid-template-columns:minmax(0,1fr) auto"><div class="gx-o"><span><b>%s</b>%s</span></div><div class="gx-s%s">%s</div></div>' % (name, pos, ' z' if z else '', pts))
BENCH = ('<div class="gx"><div class="gx-t">Exhibit A: John T&rsquo;s Bench<small>He lost by 1.54</small></div>'
         + _br('Drake London', 'Wide receiver &middot; started', '0.0', True)
         + _br('Saints defense', 'On the bench &middot; picked up that week', '15.0') + _br('Rico Dowdle', 'On the bench', '6.8')
         + _br('Ted Hurst III', 'On the bench', '3.9') + _br('Caleb Douglas', 'On the bench', '3.6') + _br('Emmett Johnson', 'On the bench', '1.9')
         + '<div class="gx-n">The defense he started, Denver, scored 6.0.</div></div>')
RULE = '<div class="rule"><span>&#129482;</span></div>'
it = lambda t: '<p class="ed itq" style="border:0;padding-top:0;font-style:italic;text-align:center;margin:16px 0">%s</p>' % q(t)

# ---------------- the lead ----------------
lead = (RULE + '<div id="s-lead"><div class="eyebrow hot">The Headline</div>'
        '<h2 class="lhl" style="margin:2px 0 6px;font-size:26px;font-weight:normal">30 for 30: One And Done</h2>'
        '<div class="deck">Three Decembers. Three first rounds. A film about a man who kept getting better at it.</div>'
        '<div style="margin:14px 0 12px;text-align:center"><img src="%s" alt="Brad, 0-3 in playoff games" style="width:100%%;max-width:none;border-radius:4px;border:1px solid #11111144"></div>'
        '<div class="lede">' % LEAD
        + it('What if I told you a man could get better at something every single year, and it would never matter?')
        + paras([q("In the winter of 2023, nobody in this league was thinking about Brad. He had made the playoffs for the first time. He was happy to be there. He lost to Ty by less than three points, in what was then the closest playoff game the league had ever played, and people said what people say. He'll be back."),
                 q('He was. It took two years.'),
                 '<b>2025.</b> ' + q("He scored more than he had the first time. He ran into John T, who was having the kind of day you don't plan for, and it was never close. People said what people say. Wrong place, wrong week."),
                 '<b>2026.</b> ' + q('This was supposed to be the one. In November, Craig had traded him three starters, and Brad had won seven of ten since. He was the 3 seed. He had a quarterback. He had depth, real depth, the kind a man keeps on his bench and feels good about.'),
                 FILM,
                 q('And in the first round of the playoffs, Brad delivered the best game of his postseason life. Nobody in this league has ever scored more in a playoff game and lost.')])
        + it('What if I told you it was the wrong week to do it?')
        + paras([q('Across from him was Pelan. Pelan had got in last, with a losing record. Pelan had left his best quarterback on the bench. Pelan scored more, and that was that.'),
                 q("There's a piece of film from that Sunday that Brad has probably watched more than once. It's his own bench. Harrison Wallace III is on it, a six-dollar pickup that this newspaper had graded an F a week earlier. He outscored most of the men Brad started. One swap doesn't win the game. Two do."),
                 q("The trade worked. That's the part that stays with you. Every player Craig gave him showed up. Last week this paper said Craig had traded Brad his playoff spot. Brad looked after it for one game and gave it back."),
                 q("Three trips to the playoffs. Three Week 15s. He has never played a second playoff game, and he has scored more every time he's lost.")])
        + it("What if I told you the hardest thing in sports isn't losing?")
        + it("It's improving.")
        + '</div></div>')

# ---------------- the middle ----------------
MIDTEXT = [
    "When we first brought you this story, back in November, it didn't have an ending. A man whose fantasy team barely scored kept winning football games, and nobody could tell us how. We asked. Believe me, we asked.",
    "Tonight, there are new developments. You'll never guess. He won again.",
    "Here's the thing about Hayden. On paper, there's nothing to see. Only one owner in this league scored fewer points this year, and that owner finished last. Hayden spent six dollars on waivers all season. Six. And yet there he was in December, the 5 seed, in the playoffs, looking like a man who had no idea what all the fuss was about.",
    "Which brings us to John T.",
    "If you were casting the part of the guy who finally puts a stop to this, you'd cast John T. He's the only owner who has made the playoffs every year this league has existed. He's careful. He does the reading. And he comes with a curious little history: for three years running, whoever knocked John T out of the playoffs went on to win the whole thing. Around here, beating him is practically a qualifying round.",
    "He had some history with Hayden, too. Not the good kind. He'd lost to him three times in a row. The last one was in November, on a day when two of his starters scored nothing. Not a little. Nothing.",
    "So, Sunday. And for a while it's all going John T's way. His quarterback is having a monster day. The two guys who burned him in November are back in the lineup and minding their manners. And he's got Drake London, a receiver who'd been money for a month.",
    "You know where this is going.",
    "London barely played. He was thrown one pass. He finished with zero.",
    "Now, in fairness, a zero in the playoffs isn't exactly unheard of in this league. We went back through every playoff game they've ever played and found six of them. Embarrassing? Sure. Somebody drinks a warm Smirnoff Ice and everybody has a laugh. But here's what we noticed. Not one of those six ever changed who won.",
    "Until this one.",
    "Hayden won by a point and a half. Closest playoff game this league has ever seen.",
    "And then somebody looked at John T's bench. Always a mistake. Every player sitting on it had outscored the margin. Every single one. Including a defense he'd picked up that week and then, for reasons known only to John T, left right where it was.",
    "@@BENCH@@",
    "And Hayden? Hayden had a perfectly ordinary week. A little below average, by his own standards. It was the lowest score that has ever won a playoff game here. It was also the first playoff game he's ever won. He seemed fine with it.",
    "That's four in a row over John T. And one more thing. Three times this season a starter of John T's has finished at zero. All three times, the man on the other side was Hayden.",
    "Back in November we asked whether that was luck or a pattern. We don't ask anymore.",
    "Next up for Hayden is Ian, the top seed. We reached out to Hayden again for comment. We did not reach out to Ian.",
    "Somebody probably should.",
]
mid = (RULE + '<div id="s-mid"><div class="story"><div style="grid-column:1/-1;min-width:0">'
       '<h3 class="shl">Dateline: The Thing About Hayden</h3>'
       '<div class="deck">New developments in a case we first brought you in November.</div></div>'
       '<div style="grid-column:1/-1;text-align:center;margin:6px 0 10px"><img src="%s" alt="The case board" style="width:100%%;max-width:none;border-radius:4px;border:1px solid #11111144" loading="lazy" decoding="async"></div>'
       '<div style="grid-column:1/-1;min-width:0;max-width:100%%">%s</div></div></div>' % (MID, paras(BENCH if x == '@@BENCH@@' else q(x) for x in MIDTEXT)))

# ---------------- the Christmas special: its door in the issue ----------------
CAROL_HL = 'A BSMB Carol: Commissioner Visited By Three Spirits On The Eve Of The Semifinals'
door = (RULE + '<div id="s-carol"><div class="story"><div style="grid-column:1/-1;min-width:0">'
        '<div class="eyebrow hot">Christmas Special Edition</div>'
        '<h3 class="shl">%s</h3>'
        '<div class="deck">Being a ghost story of the 1&nbsp;seed, told as a picture book in a special edition of its own.</div></div>'
        '<div style="grid-column:1/-1;min-width:0"><a href="%s" class="bk-door" aria-label="Open the book">'
        '<span class="bk-cv"><img src="%s" alt="A BSMB Carol" width="1100" height="1100" loading="lazy" decoding="async"></span>'
        '<span class="bk-open">Open the book</span></a></div></div></div>' % (CAROL_HL, TO_BOOK, PLATES[0]))

# ---------------- the closer ----------------
c0 = s.index('<div id="s-closer">'); c1 = s.index('<div class="pg-back">')
old_closer = s[c0:c1]
styles = re.findall(r'(?s)<style>.*?</style>', old_closer)
BRK_CSS, PPG_CSS = styles[0], styles[1]
av = lambda o, n: '<span class="av o-%s" style="width:%dpx;height:%dpx;margin:0"></span>' % (o, n, n)
# A row of the bracket: seed, face, name, and under the name the score once the game is played. The score sits under the
# name, not beside it, so the three columns stay the same width as the headings above them on a phone.
row = lambda seed, o, name, pts=None, out=False: ('<div class="brk-r%s"><i>%s</i>%s<span class="brk-n"><b>%s</b>%s</span></div>'
                                                  % (' out' if out else '', seed, av(o, 24), name, '<em>%s</em>' % pts if pts else ''))
bracket = ('<div class="brk"><div class="brk-t">The Bracket</div><div class="brk-h"><div>Week 15<small>Final</small></div>'
           '<div>Week 16<small>Dec.&nbsp;24 to&nbsp;28</small></div><div>Week 17<small>Dec.&nbsp;31 to Jan.&nbsp;4</small></div></div>'
           '<div class="brk-g"><div class="brk-c"><div class="brk-b">' + row(4, 'john-t', 'John T', '109.84', True) + row(5, 'hayden', 'Hayden', '111.38')
           + '</div><div class="brk-b">' + row(3, 'brad', 'Brad', '156.94', True) + row(6, 'pelan', 'Pelan', '168.28')
           + '</div></div><div class="brk-l"><u></u><u></u></div><div class="brk-c"><div class="brk-b">' + row(1, 'ian', 'Ian') + row(5, 'hayden', 'Hayden')
           + '</div><div class="brk-b">' + row(2, 'tanner', 'Tanner') + row(6, 'pelan', 'Pelan')
           + '</div></div><div class="brk-e"></div><div class="brk-c"><div class="brk-b brk-f"><b>Title game</b><small>for the jacket</small></div></div></div></div>')
# The bracket on a phone. One set of columns for the headings and the games, so each heading sits over its column. The
# two rounds are the same width, wide enough for a seed, a face and the longest name in the fonts a phone may fall back
# to; what is left is the title game's. Narrower phones get smaller faces and type, and the narrowest lose the seeds.
BRK_FIX = ('.brk .brk-h,.brk .brk-g{grid-template-columns:minmax(0,1fr) 10px minmax(0,1fr) 14px minmax(0,.86fr)}'
           '.brk-n{display:flex;flex-direction:column;justify-content:center;min-width:0}.brk-n b{line-height:1.15}'
           '.brk-n em{font:normal 9.5px/1.3 Verdana,sans-serif;color:#1e1611}'
           '.brk-r.out b{color:#8c887e;font-weight:normal}.brk-r.out em{color:#8c887e}.brk-r.out .av{opacity:.5}'
           '.brk-f small{text-wrap:balance}'
           '@media(max-width:420px){.brk .brk-h,.brk .brk-g{grid-template-columns:minmax(0,1fr) 8px minmax(0,1fr) 12px minmax(0,.8fr)}'
           '.brk .brk-r{gap:4px}.brk .brk-r .av{width:22px!important;height:22px!important}.brk .brk-r b,.brk .brk-f b{font-size:12.5px}'
           '.brk .brk-f{padding-left:4px;padding-right:4px}}'
           '@media(max-width:345px){.brk .brk-h,.brk .brk-g{padding-left:6px;padding-right:6px}.brk .brk-r i{display:none}'
           '.brk .brk-r{padding-left:5px}.brk .brk-r b,.brk .brk-f b{font-size:12px}}')
ppg = lambda a, an, asd, b, bn, bsd: ('<div class="ppg">%s<span>%s <i>(%d)</i> vs. %s <i>(%d)</i></span>%s</div>' % (av(a, 44), an, asd, bn, bsd, av(b, 44)))
card = lambda o, name, rec, line, text: ('<div class="elm"><div class="elm-h">%s<div class="elm-n"><b>%s</b>%s</div></div><div class="elm-l">%s</div><div class="elm-x">%s</div></div>'
                                         % (av(o, 54), name, rec, q(line), q(text)))
closer = (RULE + '<div id="s-closer"><div class="story"><div style="grid-column:1/-1;min-width:0"><h3 class="shl">'
          '<img src="%s" alt="The Playoff Picture" style="display:block;width:100%%;max-width:640px;height:auto;margin:6px auto 12px;border:0;border-radius:0;mix-blend-mode:darken" loading="lazy" decoding="async"></h3>'
          '<div class="deck">Two games, four owners, and only one of them has ever worn the jacket.</div></div>'
          '<div style="grid-column:1/-1;text-align:center;margin:6px 0 10px">%s<style>%s</style>%s</div>'
          '<div style="grid-column:1/-1;min-width:0;max-width:100%%">%s' % (BANNER, BRK_CSS, BRK_FIX, bracket, PPG_CSS)
          + ppg('ian', 'Ian', 1, 'hayden', 'Hayden', 5)
          + '<p>%s</p>' % q("Ian went 21-7 and has beaten Hayden four times in five, the last of them by sixty-one in October. His last playoff game was last year's title game, and he scored seventy-four in it. Hayden has stopped losing to people who are better than he is, and nobody has been able to explain it.")
          + ppg('tanner', 'Tanner', 2, 'pelan', 'Pelan', 6)
          + '<p>%s</p>' % q("Tanner scored more points this season than anyone ever has in this league, and he has never won a playoff game. Last week he spent his entire waiver budget on one of Ian's backup running backs and picked up the other for nothing, a move aimed squarely at the title game. He has to get there first, and in the way is Pelan, who has not lost to him since 2023 and was across from him last month for his worst game of the year. Pelan had a losing record. He also has a title, which is one more than Tanner and Ian have between them.")
          + '<div class="elh">Eliminated</div>'
          + card('brad', 'Brad', '18-10', 'Has Never Seen A Semifinal', 'Three trips to the playoffs, three exits in the first round. This one came with the most points anyone has ever scored in a playoff loss here. The trade with Craig got him the 3 seed, and the 3 seed got him Pelan.')
          + card('john-t', 'John T', '17-11', 'Loses Only To Champions', 'Four years, four playoff trips, and until now every team that knocked him out went on to win the title. Then he lost by a point and a half to Hayden, with a zero in his lineup and a better defense on his bench. Either Hayden wins two more games, or John T has finally lost to somebody ordinary.')
          + '</div></div></div>'
          + '<a class="flipbtn" href="%s">' % TO_BOOK + BOOK_SVG + 'Open the Christmas Special</a></div>')

# ---------------- furniture both pages share ----------------
b0 = s.index('<div class="pg-back">')
back_style = re.search(r'(?s)<style>.*?</style>', s[b0:]).group(0)        # carries the headline, deck and button styles the front uses
tail = s[s.index("<script>(function(){var doc=document.getElementById('doc')"):]
DOOR_CSS = """<style>
#doc .lede p.itq::first-letter{float:none!important;font-size:inherit!important;padding:0!important;line-height:inherit!important;color:inherit!important;font-weight:inherit!important;font-family:inherit!important}
.bk-door{display:block;max-width:420px;margin:8px auto 4px;text-decoration:none;color:inherit;cursor:pointer}
.bk-door .bk-cv{display:block;border:1px solid #1e1611;box-shadow:6px 6px 0 #1e161122}
.bk-door img{display:block;width:100%;height:auto}
.bk-open{display:block;margin-top:12px;padding:12px;text-align:center;background:#111;color:#f2efe6;font-family:"Archivo Narrow",Verdana,sans-serif;font-size:13px;font-weight:bold;letter-spacing:.22em;text-transform:uppercase;border-radius:2px}
.bk-door:hover .bk-open{background:#b3121b}
#doc a.flipbtn{text-decoration:none;box-sizing:border-box;color:#f2efe6}
#doc a.flipbtn.lite{color:#111}
#doc a.flipbtn.lite:hover{color:#f2efe6}
</style>"""

# ---------------- Issue 016 ----------------
out = head + back_style + DOOR_CSS + lead + mid + door + closer + tail
out = out.replace('issues/015.html', 'issues/016.html')
assert 'data-book' not in out and 'data-flip="' not in out and out.count(TO_BOOK) == 3
open(OUT, 'w').write(out)
print('wrote', OUT, len(out) // 1024, 'KB')

# ---------------- the special edition: A BSMB Carol, a picture book whose pages turn ----------------
# The turning is done by StPageFlip 2.0.7 (MIT), kept beside this script and set into the page so the edition stays one file.
HERE = os.path.dirname(os.path.abspath(__file__))
PAGEFLIP = open(os.path.join(HERE, 'vendor/page-flip-2.0.7.js')).read()
assert '</script' not in PAGEFLIP
# Two changes to the library, both to how a finger is read. The page's own script (below) watches the finger and leaves
# what it sees in window.__carolTouch; the library looks there first.
#  1. A dragged page finishes turning once the finger has carried it a fifth of a page; let go sooner and it falls back.
#     As shipped it finishes only when the corner reaches the spine, which on a phone is the edge of the screen. (A mouse
#     leaves nothing to look at: there the corner must come half way across a single page, a fifth of the way across a spread.)
#  2. A drag turns the way the finger is moving: left for the next page, right for the one before. As shipped it goes by
#     where the finger came down, so an unhurried swipe to the right from the middle of the page did nothing.
_stop = 't.x<=0?this.animateFlippingTo(t,{x:-e.pageWidth,y:i},!0)'
assert PAGEFLIP.count(_stop) == 1
PAGEFLIP = PAGEFLIP.replace(_stop, '(window.__carolTouch&&null!=window.__carolTouch.commit?window.__carolTouch.commit:t.x<=e.pageWidth*("portrait"===this.render.getOrientation()?.5:.8))?this.animateFlippingTo(t,{x:-e.pageWidth,y:i},!0)')
_dir = 'getDirectionByPoint(t){const e=this.getBoundsRect();'
assert PAGEFLIP.count(_dir) == 1
PAGEFLIP = PAGEFLIP.replace(_dir, 'getDirectionByPoint(t){if(window.__carolTouch&&null!=window.__carolTouch.dir)return window.__carolTouch.dir;const e=this.getBoundsRect();')

# The words. One plate to a page, and the words under it have to fit a phone without scrolling: nine lines, about sixty-five words.
OPENING = ["The regular season was over: to begin with. There is no doubt whatever about that. It was as dead as a door-nail, and Ian had won it.",
           "Oh! but he was a tight-fisted hand at the waiver wire, Ian! A squeezing, grasping, covetous old commissioner. He was the 1 seed, the semifinals were upon him, and he was very nearly asleep on Christmas Eve when he heard a clanking on the stair."]
BOOK = [
    ["It was Ethan. The chain he dragged was hung with Smirnoff Ice bottles, every one of them empty.",
     "\"I wear the chain I forged this season,\" said the Ghost. \"I was the 1 seed once. Last year! Look upon me now.\"",
     "\"You will be haunted by Three Spirits,\" said Ethan, and went out clinking dreadfully."],
    ["The first Spirit turned out to be three, each in the same tan jacket. \"We are the Ghosts of Champions Past.\"",
     "Ty won the jacket the first year and missed these playoffs by twenty-nine points. Pelan won it the year after and got back in with a losing record. Will won it last December and finished tenth defending it. No one has ever kept it."],
    ["The Champions left by the front door, where a patient gentleman stood holding it open, as he had for each of them once before. It was John T.",
     "\"Every one of us had to get past him first,\" said Ty. \"He is very gracious about it.\"",
     "\"And last week,\" said Will, \"he held it open for Hayden.\""],
    ["\"Come in!\" cried the second Spirit, \"and know me better, man!\" It had laid a table for the four still playing.",
     "Tanner had just set the league scoring record and had never once been served in December. Pelan was eating everything. Hayden had a crust and was content.",
     "\"How does he do it?\" asked Ian. \"We do not know either,\" said the Spirit."],
    ["Outside, beneath the window, two men crouched in the snow over a small fire. One was Brad, who had come to this house three times and never been shown past the front hall. The other was Craig.",
     "It was the trade they were burning. It had got Brad as far as the front hall, and it had cost Craig his supper."],
    ["The last Spirit spoke not a word. It led him to a bare room with two hooks on the wall.",
     "From one hung the caddie's jumpsuit, with Sko's name across the back and nine empty bottles beneath it. From the other hung the jacket. Ian looked inside the collar for his own name. There was no name there. Not yet."],
    ["\"Spirit!\" cried Ian. \"Are these the shadows of things that Will be, or of things that May be, only? I reached the title game last year!\"",
     "The Phantom held up a card. It was his score from that game."],
    ["Ian awoke. He was still the 1 seed! He flung open the window and called down to a boy in the street. \"What's to-day?\"",
     "It was PJ. He had been standing there since Week 1, when his quarterback took a knee. \"It's the semifinals,\" said PJ. \"You've got Hayden.\"",
     "\"A remarkable boy,\" said Ian, and closed the window."],
]
assert len(BOOK) == len(PLATES) - 1
_all = ' '.join(OPENING + [x for t in BOOK for x in t])
_missing = [o for o in ('Ian', 'Tanner', 'Brad', 'John T', 'Hayden', 'Pelan', 'Ty', 'PJ', 'Ethan', 'Will', 'Craig', 'Sko') if not re.search(r'\b%s\b' % o, _all)]
assert not _missing, _missing                     # the front of the edition says all twelve owners appear

orn = '<div class="bk-orn">&#10087;</div>'
pg = lambda cls, body, hard=False, no='': ('<div class="bk-pg %s"%s><div class="bk-pgi">%s%s</div></div>'
                                           % (cls, ' data-density="hard"' if hard else '', body, '<div class="bk-no">%s</div>' % no if no else ''))
pages = pg('bk-cover', '<div class="bk-frame"><img src="%s" alt="A BSMB Carol" decoding="async"></div><div class="bk-imp">The Mini Beer Minute<small>Christmas, 2026</small></div>' % PLATES[0], True)
pages += pg('bk-title', '<div class="bk-tt">A BSMB Carol</div><div class="bk-ts">Being a ghost story of the 1&nbsp;seed</div>' + orn
            + '<div class="bk-in bk-open1">' + paras(q(x) for x in OPENING) + '</div>', no='1')
for i, (src, text) in enumerate(zip(PLATES[1:], BOOK)):
    pages += pg('bk-plate', '<div class="bk-pl"><img src="%s" alt="" decoding="async"></div><div class="bk-in">%s</div>' % (src, paras(q(x) for x in text)), no=str(i + 2))
pages += pg('bk-fin', '<div class="bk-end">The End</div>' + orn + '<div class="bk-ts">Ian plays Hayden in the semifinals.</div>'
            '<a class="bk-done" href="016.html">Read Issue 016</a>')
pages += pg('bk-cover bk-rear', '<div class="bk-rearin">' + orn + '<div class="bk-imp">Blood, Sweat &amp; Mini Beers<small>Bad moves get Iced.</small></div></div>', True)
NPAGES = pages.count('class="bk-pg ')
BOOK_CSS = """<style>
.bk-how{margin:10px 0 0;text-align:center;font-family:"Old Standard TT",Georgia,serif;font-style:italic;font-size:14px;color:#5c5a54}
.bk-issue{display:block;margin:26px auto 6px;max-width:420px;box-sizing:border-box;text-align:center;border:1px solid #1e1611;padding:11px 10px;font-family:"Archivo Narrow",Verdana,sans-serif;font-weight:bold;font-size:12px;letter-spacing:.2em;text-transform:uppercase;color:#1e1611;text-decoration:none;background:#fffdf7}
.bk-issue small{display:block;margin-top:4px;font-family:"Old Standard TT",Georgia,serif;font-style:italic;font-weight:400;font-size:14px;letter-spacing:0;text-transform:none;color:#5c5a54}
.bk-issue:hover{background:#111;color:#f2efe6}.bk-issue:hover small{color:#f2efe6}
#bk{position:fixed;inset:0;z-index:10050;display:none;flex-direction:column;background:#0e2418;background:radial-gradient(120% 90% at 50% 40%,#1b4a31 0%,#0e2418 60%,#07140d 100%);color:#f4ecd8;font-style:normal;-webkit-user-select:none;user-select:none;touch-action:none}
#bk.on{display:flex}
html.bk-lock,html.bk-lock body{overflow:hidden!important}
.bk-bar{flex:none;display:flex;align-items:center;justify-content:space-between;gap:10px;padding:calc(env(safe-area-inset-top,0px) + 6px) 12px 6px}
.bk-bar b{font-family:"UnifrakturCook",Georgia,serif;font-weight:700;font-size:20px;color:#f1d48a}
.bk-x{flex:none;border:1px solid #f4ecd855;background:transparent;color:#f4ecd8;font:bold 11px "Archivo Narrow",Verdana,sans-serif;letter-spacing:.18em;text-transform:uppercase;padding:8px 12px;border-radius:2px;cursor:pointer}
.bk-stage{flex:1;min-height:0;display:flex;align-items:center;justify-content:center;overflow:hidden;padding:2px 8px}
#bk-book{flex:none;filter:drop-shadow(0 10px 22px #000a);transition:transform .5s ease}
.bk-pg{background:#fbf5e6;color:#2a1c12;overflow:hidden}
.bk-pgi{position:absolute;inset:0;box-sizing:border-box}
.stf__item.--left .bk-pgi{box-shadow:inset calc(var(--u)*-7) 0 calc(var(--u)*7) calc(var(--u)*-6) #3a240f66}
.stf__item.--right .bk-pgi{box-shadow:inset calc(var(--u)*7) 0 calc(var(--u)*7) calc(var(--u)*-6) #3a240f66}
.bk-pl{margin:calc(var(--u)*3.9) auto 0;width:calc(var(--u)*82);height:calc(var(--u)*82);border:1px solid #6b4a1e;background:#2a1c12;box-shadow:0 calc(var(--u)*.6) calc(var(--u)*1.6) #3a240f55}
.bk-pl img,.bk-frame img{display:block;width:100%;height:100%;object-fit:cover;-webkit-user-drag:none;pointer-events:none}
.bk-in{margin:calc(var(--u)*3.3) calc(var(--u)*7) 0;font-family:"Old Standard TT",Georgia,serif;font-size:calc(var(--u)*4.1);line-height:1.35;text-align:left;hyphens:manual}
.bk-in p{margin:0;text-indent:1.3em}
.bk-in p:first-child{text-indent:0}
.bk-plate .bk-in p:first-child::first-letter,.bk-open1 p:first-child::first-letter{font-family:"UnifrakturCook","Old Standard TT",Georgia,serif;font-size:1.9em;line-height:.6;color:#9c1c16;padding-right:.04em}
.bk-no{position:absolute;left:0;right:0;bottom:calc(var(--u)*2.6);text-align:center;font-family:"Old Standard TT",Georgia,serif;font-style:italic;font-size:calc(var(--u)*2.9);line-height:1.2;color:#8a6f4c}
.bk-orn{text-align:center;color:#9c1c16;font-size:calc(var(--u)*7);line-height:1;margin:calc(var(--u)*4) 0}
.bk-title .bk-pgi{padding-top:calc(var(--u)*17)}
.bk-tt{text-align:center;font-family:"UnifrakturCook",Georgia,serif;font-size:calc(var(--u)*12.5);line-height:1;color:#9c1c16}
.bk-ts{text-align:center;font-family:"Old Standard TT",Georgia,serif;font-style:italic;font-size:calc(var(--u)*4.4);margin-top:calc(var(--u)*3)}
.bk-open1{font-size:calc(var(--u)*4.5);line-height:1.38;margin-top:calc(var(--u)*5)}
.bk-open1 p+p{margin-top:.7em;text-indent:0}
.bk-cover{background:#12331f;background:linear-gradient(135deg,#1a4a2e,#0f2b1b 60%,#0b2014);color:#f1d48a}
.bk-cover .bk-pgi{box-shadow:inset 0 0 0 calc(var(--u)*2.2) #12331f,inset 0 0 0 calc(var(--u)*2.7) #c9a24a,inset 0 0 0 calc(var(--u)*3.5) #12331f,inset 0 0 0 calc(var(--u)*3.8) #c9a24a88!important}
.bk-frame{margin:calc(var(--u)*17) auto 0;width:calc(var(--u)*84);height:calc(var(--u)*84);border:calc(var(--u)*.6) solid #c9a24a;box-shadow:0 calc(var(--u)*1) calc(var(--u)*3) #000a;background:#2a1c12}
.bk-imp{text-align:center;font-family:"Archivo Narrow",Verdana,sans-serif;font-weight:bold;font-size:calc(var(--u)*4);letter-spacing:.28em;text-transform:uppercase;margin-top:calc(var(--u)*12)}
.bk-imp small{display:block;font-family:"Old Standard TT",Georgia,serif;font-style:italic;font-weight:400;font-size:calc(var(--u)*4.2);letter-spacing:.02em;text-transform:none;margin-top:calc(var(--u)*2.5);opacity:.9}
.bk-rearin{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center}
.bk-rear .bk-orn{color:#c9a24a;font-size:calc(var(--u)*14)}.bk-rear .bk-imp{margin-top:calc(var(--u)*6)}
.bk-fin .bk-pgi{display:flex;flex-direction:column;align-items:center;justify-content:center;padding-bottom:calc(var(--u)*8)}
.bk-end{font-family:"UnifrakturCook",Georgia,serif;font-size:calc(var(--u)*15);line-height:1;color:#9c1c16}
.bk-done{display:inline-block;margin-top:calc(var(--u)*9);border:0;background:#1e3a29;color:#f4ecd8;font:bold calc(var(--u)*3.4) "Archivo Narrow",Verdana,sans-serif;letter-spacing:.2em;text-transform:uppercase;text-decoration:none;padding:calc(var(--u)*3.4) calc(var(--u)*5);border-radius:2px;cursor:pointer}
.bk-nav{flex:none;display:flex;align-items:center;justify-content:space-between;gap:10px;padding:6px 12px calc(env(safe-area-inset-bottom,0px) + 8px)}
.bk-nav button{flex:none;width:104px;padding:11px 0;border:1px solid #f1d48a;background:#f1d48a;color:#1b2a1f;font:bold 12px "Archivo Narrow",Verdana,sans-serif;letter-spacing:.18em;text-transform:uppercase;cursor:pointer;border-radius:2px}
.bk-nav button[disabled]{opacity:.25;cursor:default}
#bk-at{flex:1;min-width:0;min-height:36px;display:flex;flex-direction:column;justify-content:center;font-family:"Old Standard TT",Georgia,serif;font-style:italic;font-size:14px;line-height:1.2;color:#f4ecd8cc;text-align:center}
#bk-at small{display:block;font-size:11px;opacity:.7}
@media print{#bk{display:none!important}}
</style>"""
BOOK_HTML = ('<div id="bk" role="dialog" aria-modal="true" aria-label="A BSMB Carol"><div class="bk-bar"><b>A BSMB Carol</b>'
             '<button type="button" class="bk-x" data-book-close="1">Close &#10005;</button></div>'
             '<div class="bk-stage"><div id="bk-book">' + pages + '</div></div>'
             '<div class="bk-nav"><button type="button" id="bk-prev">&larr; Back</button><div id="bk-at"></div>'
             '<button type="button" id="bk-next">Next &rarr;</button></div></div>')
BOOK_JS = ('<script>/*! StPageFlip 2.0.7, github.com/Nodlik/StPageFlip, with the two changes described in minute/wk15/build016.py.\n\n'
           + open(os.path.join(HERE, 'vendor/page-flip-LICENSE')).read().strip().replace('*/', '* /') + '\n*/\n' + PAGEFLIP + '</script>') + """<script>(function(){var bk=document.getElementById('bk');if(!bk||!window.St)return;document.body.appendChild(bk);
var RATIO=2/3,MINW=280,book=document.getElementById('bk-book'),stage=bk.querySelector('.bk-stage'),
prev=document.getElementById('bk-prev'),next=document.getElementById('bk-next'),at=document.getElementById('bk-at'),pf=null,N=%d,
calm=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
function size(){var w=stage.clientWidth-16,h=stage.clientHeight-8,pw,wide=w>=760&&h*RATIO>=MINW&&w>h;
 if(wide){pw=Math.min(w/2,h*RATIO,640);pw=Math.max(pw,MINW)}else{pw=Math.min(w,h*RATIO,2*MINW-1)}
 pw=Math.floor(pw);book.style.width=(wide?2*pw:pw)+'px';book.style.height=Math.floor(pw/RATIO)+'px';book.style.setProperty('--u',(pw/100)+'px');return wide}
function label(){if(!pf)return;var i=pf.getCurrentPageIndex(),land=pf.getOrientation()==='landscape',flat=stage.clientWidth>stage.clientHeight&&stage.clientHeight<420;
 prev.disabled=i<=0;next.innerHTML=i>=N-1?'Close':'Next &rarr;';
 at.innerHTML=flat?'Turn your phone upright<small>for a bigger page</small>':i===0?'Tap or swipe to open<small>or drag the corner</small>':(i>=N-1?'':(land&&i+1<=N-2?'Pages '+i+' and '+(i+1):'Page '+Math.min(i,N-2))+' of '+(N-2));
 /* a closed book sits in the middle of the table; an open one is already centred */
 var shift=0;if(land){if(i===0)shift=-25;else if(i>=N-1)shift=25}book.style.transform=shift?'translateX('+shift+'%%)':''}
function init(){size();pf=new St.PageFlip(book,{width:400,height:600,size:'stretch',minWidth:MINW,maxWidth:1400,minHeight:100,maxHeight:2100,autoSize:false,showCover:true,usePortrait:true,
  mobileScrollSupport:false,flippingTime:calm?350:900,maxShadowOpacity:.55,drawShadow:true,swipeDistance:24,showPageCorners:true,clickEventForward:true,startZIndex:2});
 pf.loadFromHTML(book.querySelectorAll('.bk-pg'));pf.on('flip',label);pf.on('changeOrientation',function(){setTimeout(label,0)});pf.on('init',label);label()}
function isOpen(){return bk.classList.contains('on')}
function show(){if(isOpen())return;bk.classList.add('on');document.documentElement.classList.add('bk-lock');
 if(!pf)init();else{size();pf.update();if(pf.getCurrentPageIndex()>=N-2)pf.turnToPage(0);label()}}
function hide(){bk.classList.remove('on');document.documentElement.classList.remove('bk-lock')}
/* The open book is its own step in the browser's history (the address ends #open), so the phone's Back button shuts the book
   and does not leave the page. Arriving from the issue with #open already in the address adds no step: Back returns to the issue. */
function open(){if(location.hash!=='#open'){try{history.pushState({bk:1},'','#open')}catch(e){}}show()}
function close(){var mine=false;try{mine=!!(history.state&&history.state.bk)}catch(e){}hide();
 if(mine){try{history.back()}catch(e){}}else if(location.hash==='#open'){try{history.replaceState(null,'',location.pathname+location.search)}catch(e){}}}
function sync(){if(location.hash==='#open')show();else hide()}
window.addEventListener('popstate',sync);window.addEventListener('hashchange',sync);
prev.addEventListener('click',function(){pf&&pf.flipPrev('bottom')});next.addEventListener('click',function(){if(!pf)return;if(pf.getCurrentPageIndex()>=N-1)close();else pf.flipNext('bottom')});
document.addEventListener('click',function(e){var t=e.target.closest&&e.target.closest('[data-book],[data-book-close]');if(!t)return;e.preventDefault();
 if(t.hasAttribute('data-book-close'))close();else open()});
/* The finger. A quick tap turns the page here. Anything longer is the library's (a flick or a drag), and it is told which way
   the finger went (dir: 1 back, 0 forward) and whether a drag went far enough to count (commit). These run before the library's own. */
var tch=window.__carolTouch={dir:null,commit:null},t0=null,lock=null;function clear(){tch.dir=null;tch.commit=null}
book.addEventListener('touchstart',function(e){var c=e.changedTouches[0];t0=c?{x:c.clientX,y:c.clientY,t:Date.now(),el:e.target}:null;lock=null;clear()},{passive:true});
book.addEventListener('touchmove',function(e){var c=e.changedTouches[0];if(!t0||!c||lock!==null)return;var dx=c.clientX-t0.x;if(Math.abs(dx)>4){lock=dx>0?1:0;tch.dir=lock}},{passive:true});
book.addEventListener('touchend',function(e){var c=e.changedTouches[0];if(!t0||!c||!pf){clear();return}
 var dx=c.clientX-t0.x,d=Math.abs(dx)+Math.abs(c.clientY-t0.y),dt=Date.now()-t0.t,el=t0.el,r=book.getBoundingClientRect(),land=pf.getOrientation()==='landscape';t0=null;
 if(d<=12&&dt<=240){clear();if(el.closest&&el.closest('button,a'))return;
  if((c.clientX-r.left)/r.width>=(land?.5:.3))pf.flipNext('bottom');else pf.flipPrev('bottom');return}
 if(Math.abs(dx)>4)tch.dir=dx>0?1:0;
 tch.commit=lock===null?null:(lock===1?dx:-dx)>=(land?r.width/2:r.width)*.2;
 setTimeout(clear,0)},{passive:true});
book.addEventListener('touchcancel',function(){t0=null;lock=null;clear()},{passive:true});
document.addEventListener('keydown',function(e){if(!isOpen()||!pf)return;
 if(e.key==='ArrowRight'||e.key===' '){e.preventDefault();pf.flipNext('bottom')}else if(e.key==='ArrowLeft'){e.preventDefault();pf.flipPrev('bottom')}else if(e.key==='Escape')close()});
window.addEventListener('resize',function(){if(isOpen()&&pf){size();setTimeout(label,60)}});
window.bsmbBook={open:open,close:close,flip:function(){return pf}};
if(location.hash==='#open')show()})();</script>""" % NPAGES

# The edition's own front: the Minute's masthead, as the Week 14 Extra had it, then the book's cover as the way in.
headx = head0
headx = headx.replace('<title>The Mini Beer Minute - Week 14</title>', '<title>The Mini Beer Minute - Christmas Special: A BSMB Carol</title>')
headx = headx.replace('Blood, Sweat &amp; Mini Beers &middot; Week 14 Readout', 'Blood, Sweat &amp; Mini Beers &middot; Christmas 2026')
headx = re.sub(r'<div class="sub">.*?</div>', '<div class="sub">A special edition, because it is Christmas.</div>', headx, count=1, flags=re.S)
headx = headx.replace('<div class="badge">ISSUE 015</div>', '<div class="badge">SPECIAL EDITION</div>')
headx = re.sub(r'<div class="inside">.*?</div>', '', headx, count=1, flags=re.S)
headx = re.sub(TOPBTN, '', headx, count=1, flags=re.S)
headx = headx.replace('Wednesday, December 16, 2026', 'Friday, December 25, 2026')
assert 'Friday, December 25' in headx and 'SPECIAL EDITION' in headx and 'Christmas 2026' in headx and 'class="inside"' not in headx and 'flipbtn lite top' not in headx
front = ('<div id="s-lead"><div class="eyebrow hot">Christmas Special</div>'
         '<h2 class="lhl" style="margin:2px 0 6px;font-size:26px;font-weight:normal">%s</h2>'
         '<div class="deck">Being a ghost story of the 1&nbsp;seed, in which all twelve owners appear.</div>'
         '<a href="#open" data-book="1" class="bk-door" aria-label="Open the book"><span class="bk-cv"><img src="%s" alt="A BSMB Carol" width="1100" height="1100"></span>'
         '<span class="bk-open">Open the book</span></a>'
         '<p class="bk-how">Turn the pages by tapping, swiping or dragging a corner.</p></div>'
         '<a class="bk-issue" href="016.html">Read Issue 016<small>30 for 30: One And Done</small></a></div>' % (CAROL_HL, PLATES[0]))
outx = headx + back_style + DOOR_CSS + BOOK_CSS + front + BOOK_HTML + BOOK_JS + tail
outx = outx.replace('issues/015.html', 'issues/016.html')
assert 'data-flip="' not in outx
open(OUT_X, 'w').write(outx)
print('wrote', OUT_X, len(outx) // 1024, 'KB;', NPAGES, 'book pages; words per plate page:', [sum(len(x.split()) for x in t) for t in BOOK])
