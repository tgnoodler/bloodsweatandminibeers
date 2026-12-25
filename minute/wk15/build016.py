#!/usr/bin/env python3
"""Builds issues/016.html (Week 15) from Issue 015's page: same masthead, styles and flip, new stories.

The front is the lead, the middle and The Playoff Picture. The flip side, which in a regular-season issue holds the
back pages, holds the Christmas special instead: a nine-plate picture book that turns a page at a time.

Run from the repo root:  python3 minute/wk15/build016.py <folder holding the artwork>
The artwork is copied into img/ under names made from its contents, the way the home build names pictures.
"""
import hashlib, html, io, os, re, sys
from PIL import Image

ART = sys.argv[1] if len(sys.argv) > 1 else 'minute/wk15/art'
SRC, OUT = 'issues/015.html', 'issues/016.html'
e = lambda t: html.escape(t, quote=False).replace("'", '&rsquo;').replace('&quot;', '"')


def q(t):
    """Typeset plain text: curly quotes and apostrophes, as the other issues have them."""
    t = html.escape(t, quote=False)
    t = re.sub(r'(^|[\s(\[>])"', r'\1&ldquo;', t).replace('"', '&rdquo;')
    t = re.sub(r"(^|[\s(\[>])'", r'\1&lsquo;', t).replace("'", '&rsquo;')
    return t


def picture(name, width, quality=84):
    """Resize a piece of artwork, save it under img/ by its fingerprint, and return its path from an issue page."""
    im = Image.open(os.path.join(ART, name)).convert('RGB')
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, 'JPEG', quality=quality, optimize=True, progressive=True)
    data = buf.getvalue()
    fn = hashlib.sha1(data).hexdigest()[:14] + '.jpg'
    if not os.path.exists('img/' + fn):
        open('img/' + fn, 'wb').write(data)
    return '../img/' + fn, im.width, im.height


def paras(text):
    return ''.join(x if x.startswith('<div') else '<p>%s</p>' % x for x in text)


s = open(SRC).read()

# ---------------- pictures ----------------
LEAD, _, _ = picture('lead.png', 1400, 86)
MID, _, _ = picture('dateline.png', 1600, 88)
PLATES = [picture('plate%d.png' % i, 1100, 84)[0] for i in range(1, 10)]
BANNER = '../img/97ef76ff58648e.jpg'            # The Playoff Picture, from Issue 015

# ---------------- masthead ----------------
a = s.index('<div class="rule"><span>&#129482;</span></div><div id="s-lead">')
head = s[:a]
head = head.replace('<title>The Mini Beer Minute - Week 14</title>', '<title>The Mini Beer Minute - Week 15</title>')
head = head.replace('Blood, Sweat &amp; Mini Beers &middot; Week 14 Readout', 'Blood, Sweat &amp; Mini Beers &middot; Week 15 Readout')
SUB = ('ESPN Films looks at Brad&rsquo;s third first-round exit, Dateline returns to Hayden, the commissioner is visited by '
       'three spirits, and four owners are left in The Playoff Picture.')
head = re.sub(r'<div class="sub">.*?</div>', '<div class="sub">%s</div>' % SUB, head, count=1, flags=re.S)
head = head.replace('<div class="badge">ISSUE 015</div>', '<div class="badge">ISSUE 016</div>')
head = re.sub(r'<div class="inside">.*?</div>',
              '<div class="inside"><span class="ins">Inside</span><a href="#s-mid">Dateline<span class="pg">A2</span></a>'
              '<a href="#s-carol">A Christmas Carol<span class="pg">A3</span></a>'
              '<a href="#s-closer">The Playoff Picture<span class="pg">A4</span></a></div>', head, count=1, flags=re.S)
BOOK_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 6c-2-1.6-5-2-8-1.5v13c3-.5 6-.1 8 1.5"/><path d="M12 6c2-1.6 5-2 8-1.5v13c-3-.5-6-.1-8 1.5"/><path d="M12 6v13"/></svg>'
FLIP_SVG = re.search(r'(<svg viewBox="0 0 24 24" fill="none".*?</svg>)Flip to The Back Pages', head, re.S).group(1)
head = re.sub(r'(<button type="button" class="flipbtn lite top" data-flip="back">).*?</button>',
              '<button type="button" class="flipbtn lite top" data-book="1">' + BOOK_SVG + 'Open the Christmas Special<span class="fb-s">A Christmas Carol &middot; a picture book in nine plates</span></button>',
              head, count=1, flags=re.S)
head = head.replace('Wednesday, December 16, 2026', 'Friday, December 25, 2026')
assert 'Friday, December 25' in head and 'ISSUE 016' in head and 'Week 15 Readout' in head and 'Open the Christmas Special' in head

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

# ---------------- the Christmas special: its door on the front ----------------
door = (RULE + '<div id="s-carol"><div class="story"><div style="grid-column:1/-1;min-width:0">'
        '<div class="eyebrow hot">Christmas Special</div>'
        '<h3 class="shl">A Christmas Carol: Commissioner Visited By Three Spirits On The Eve Of The Semifinals</h3>'
        '<div class="deck">Being a ghost story of the 1&nbsp;seed, told in nine plates.</div></div>'
        '<div style="grid-column:1/-1;min-width:0"><a href="#s-carol" data-book="1" class="bk-door" aria-label="Open the book">'
        '<span class="bk-cv"><img src="%s" alt="" width="1100" height="1100"><span class="bk-ct">A Christmas Carol</span>'
        '<span class="bk-cb">A ghost story<br>of the 1&nbsp;seed</span></span>'
        '<span class="bk-open">Open the book</span></a></div></div></div>' % PLATES[0])

# ---------------- the closer ----------------
c0 = s.index('<div id="s-closer">'); c1 = s.index('<div class="pg-back">')
old_closer = s[c0:c1]
styles = re.findall(r'(?s)<style>.*?</style>', old_closer)
BRK_CSS, PPG_CSS = styles[0], styles[1]
av = lambda o, n: '<span class="av o-%s" style="width:%dpx;height:%dpx;margin:0"></span>' % (o, n, n)
row = lambda seed, o, name, pts=None, out=False: ('<div class="brk-r%s"><i>%s</i>%s<b>%s</b>%s</div>'
                                                  % (' out' if out else '', seed, av(o, 24), name, '<em>%s</em>' % pts if pts else ''))
bracket = ('<div class="brk"><div class="brk-t">The Bracket</div><div class="brk-h"><div>Week 15<small>Final</small></div>'
           '<div>Week 16<small>Dec. 24 to 28</small></div><div>Week 17<small>Dec. 31 to Jan. 4</small></div></div>'
           '<div class="brk-g"><div class="brk-c"><div class="brk-b">' + row(4, 'john-t', 'John T', '109.84', True) + row(5, 'hayden', 'Hayden', '111.38')
           + '</div><div class="brk-b">' + row(3, 'brad', 'Brad', '156.94', True) + row(6, 'pelan', 'Pelan', '168.28')
           + '</div></div><div class="brk-l"><u></u><u></u></div><div class="brk-c"><div class="brk-b">' + row(1, 'ian', 'Ian') + row(5, 'hayden', 'Hayden')
           + '</div><div class="brk-b">' + row(2, 'tanner', 'Tanner') + row(6, 'pelan', 'Pelan')
           + '</div></div><div class="brk-e"></div><div class="brk-c"><div class="brk-b brk-f"><b>Title game</b><small>for the jacket</small></div></div></div></div>')
ppg = lambda a, an, asd, b, bn, bsd: ('<div class="ppg">%s<span>%s <i>(%d)</i> vs. %s <i>(%d)</i></span>%s</div>' % (av(a, 44), an, asd, bn, bsd, av(b, 44)))
card = lambda o, name, rec, line, text: ('<div class="elm"><div class="elm-h">%s<div class="elm-n"><b>%s</b>%s</div></div><div class="elm-l">%s</div><div class="elm-x">%s</div></div>'
                                         % (av(o, 54), name, rec, q(line), q(text)))
closer = (RULE + '<div id="s-closer"><div class="story"><div style="grid-column:1/-1;min-width:0"><h3 class="shl">'
          '<img src="%s" alt="The Playoff Picture" style="display:block;width:100%%;max-width:640px;height:auto;margin:6px auto 12px;border:0;border-radius:0;mix-blend-mode:darken" loading="lazy" decoding="async"></h3>'
          '<div class="deck">Two games, four owners, and only one of them has ever worn the jacket.</div></div>'
          '<div style="grid-column:1/-1;text-align:center;margin:6px 0 10px">%s<style>.brk-r em{margin-left:auto;font:normal 10.5px Verdana,sans-serif;color:#5c5a54;font-style:normal}'
          '.brk .brk-g{grid-template-columns:minmax(0,1.5fr) 10px minmax(0,1fr) 12px minmax(0,.8fr)}.brk-r em{font-size:10px!important}.brk-r.out b{color:#8c887e;font-weight:normal}.brk-r.out .av{opacity:.5}</style>%s</div>'
          '<div style="grid-column:1/-1;min-width:0;max-width:100%%">%s' % (BANNER, BRK_CSS, bracket, PPG_CSS)
          + ppg('ian', 'Ian', 1, 'hayden', 'Hayden', 5)
          + '<p>%s</p>' % q("Ian went 21-7 and has beaten Hayden four times in five, the last of them by sixty-one in October. His last playoff game was last year's title game, and he scored seventy-four in it. Hayden has stopped losing to people who are better than he is, and nobody has been able to explain it.")
          + ppg('tanner', 'Tanner', 2, 'pelan', 'Pelan', 6)
          + '<p>%s</p>' % q("Tanner scored more points this season than anyone ever has in this league, and he has never won a playoff game. Last week he spent his entire waiver budget on one of Ian's backup running backs and picked up the other for nothing, a move aimed squarely at the title game. He has to get there first, and in the way is Pelan, who has not lost to him since 2023 and was across from him last month for his worst game of the year. Pelan had a losing record. He also has a title, which is one more than Tanner and Ian have between them.")
          + '<div class="elh">Eliminated</div>'
          + card('brad', 'Brad', '18-10', 'Has Never Seen A Semifinal', 'Three trips to the playoffs, three exits in the first round. This one came with the most points anyone has ever scored in a playoff loss here. The trade with Craig got him the 3 seed, and the 3 seed got him Pelan.')
          + card('john-t', 'John T', '17-11', 'Loses Only To Champions', 'Four years, four playoff trips, and until now every team that knocked him out went on to win the title. Then he lost by a point and a half to Hayden, with a zero in his lineup and a better defense on his bench. Either Hayden wins two more games, or John T has finally lost to somebody ordinary.')
          + '</div></div></div>'
          + '<button type="button" class="flipbtn" data-book="1">' + BOOK_SVG + 'Open the Christmas Special</button></div>')

# ---------------- the Christmas special: a full-screen picture book ----------------
b0 = s.index('<div class="pg-back">')
back_style = re.search(r'(?s)<style>.*?</style>', s[b0:]).group(0)        # carries the headline, deck and button styles the front uses
tail = s[s.index("<script>(function(){var doc=document.getElementById('doc')"):]
BOOK = [
    ("The regular season was over: to begin with. There is no doubt whatever about that. It was as dead as a door-nail, and Ian had won it.",),
    ("Oh! but he was a tight-fisted hand at the waiver wire, Ian! A squeezing, grasping, covetous old commissioner. He was the 1 seed, he had the week off, and he was very nearly asleep on Christmas Eve when he heard a clanking on the stair.",
     "It was Ethan. The chain he dragged was hung with Smirnoff Ice bottles, every one of them empty.",
     "\"I wear the chain I forged this season,\" said the Ghost. \"I was the 1 seed once. Last year! Look upon me now.\" Ian looked. It was a great many bottles. \"You will be haunted by Three Spirits,\" said Ethan, and went out the way he had come, clinking dreadfully."),
    ("The first Spirits came three together, each in the same tan jacket. \"We are the Ghosts of Champions Past,\" they said.",
     "There was Ty, who won it the first year and missed these playoffs by twenty-nine points. There was Pelan, who won it the year after and got back in this time with a losing record. And there was Will, who won it last December and finished tenth defending it."),
    ("At the front door stood a patient gentleman, holding it open for them, as he had for each of them once before. It was John T.",
     "\"Every one of us had to get past him first,\" said Ty. \"He is very gracious about it.\""),
    ("\"Come in!\" cried the second Spirit, \"and know me better, man!\" It had laid a table for four. Ian knew his own chair.",
     "Beside it sat Tanner, who had scored more points than any owner in the history of the league, before an empty plate, for he had never once been served in December. Across from him sat Pelan, eating everything. And at the foot sat Hayden, with a crust and a cup of water, entirely content.",
     "\"Spirit, how does he do it?\"", "\"We do not know either.\""),
    ("Outside, beneath the window, two men crouched in the snow over a small fire. One was Brad, who had come to this house three times and never been shown past the front hall. The other was Craig.",
     "It was the trade they were burning. It had got Brad as far as the door, and it had cost Craig his supper."),
    ("The last Spirit spoke not a word. It led him to a bare room with two hooks on the wall.",
     "From one hung the caddie suit, with Sko's name already stitched across the back and nine empty bottles on the floor beneath it. From the other hung the jacket. Ian looked inside the collar. There was no name there. Not yet."),
    ("\"Spirit! Are these the shadows of things that Will be, or of things that May be, only? I reached the title game last year!\"",
     "The Phantom held up a card."),
    ("Ian awoke. He was still the 1 seed! He flung open the window and called down to a boy in the street.",
     "\"What's to-day?\"",
     "It was PJ. He had been standing there since Week 1, when his quarterback took a knee, and had not much felt like going indoors.",
     "\"It's the semifinals,\" said PJ. \"You've got Hayden.\"",
     "\"A remarkable boy,\" said Ian, and closed the window."),
]
N = len(BOOK)
COVER_TYPE = '<span class="bk-ct">A Christmas Carol</span><span class="bk-cb">A ghost story<br>of the 1&nbsp;seed</span>'
pages = ''
for i, (src, text) in enumerate(zip(PLATES, BOOK)):
    pages += ('<section class="bk-p%s" aria-label="Page %d of %d"><div class="bk-sheet"><div class="bk-pl"><img src="%s" alt="" %sdecoding="async" width="1100" height="1100">%s</div>'
              '<div class="bk-tx"><div class="bk-in">%s%s</div><div class="bk-no">%d</div></div></div></section>'
              % (' bk-first' if i == 0 else '', i + 1, N, src, '' if i < 2 else 'loading="lazy" ', COVER_TYPE if i == 0 else '',
                 paras(q(x) for x in text),
                 '<p class="bk-end">The End</p><button type="button" class="bk-done" data-book-close="1">Back to the issue</button>' if i == N - 1 else '', i + 1))
BOOK_CSS = '''<style>
#doc .lede p.itq::first-letter{float:none!important;font-size:inherit!important;padding:0!important;line-height:inherit!important;color:inherit!important;font-weight:inherit!important;font-family:inherit!important}
.bk-ct,.bk-cb{position:absolute;left:0;right:0;text-align:center;color:#5a1a12;pointer-events:none}
.bk-ct{top:9.2%;font-family:"UnifrakturCook","Old Standard TT",Georgia,serif;font-size:28px;font-size:7.3cqw;line-height:1.02;white-space:nowrap}
.bk-cb{top:80.5%;font-family:"Old Standard TT",Georgia,serif;font-style:italic;font-weight:700;font-size:17px;font-size:4.3cqw;line-height:1.15}
.bk-door{display:block;max-width:420px;margin:8px auto 4px;text-decoration:none;color:inherit;cursor:pointer}
.bk-door .bk-cv{display:block;position:relative;container-type:inline-size;border:1px solid #1e1611;box-shadow:6px 6px 0 #1e161122}
.bk-door img{display:block;width:100%;height:auto}
.bk-open{display:block;margin-top:12px;padding:12px;text-align:center;background:#111;color:#f2efe6;font-family:"Archivo Narrow",Verdana,sans-serif;font-size:13px;font-weight:bold;letter-spacing:.22em;text-transform:uppercase;border-radius:2px}
.bk-door:hover .bk-open{background:#b3121b}
#bk{position:fixed;inset:0;z-index:10050;display:none;flex-direction:column;background:#0e2418;background:radial-gradient(120% 90% at 50% 40%,#1b4a31 0%,#0e2418 60%,#07140d 100%);color:#f4ecd8;font-style:normal}
#bk.on{display:flex}
html.bk-lock,html.bk-lock body{overflow:hidden!important}
.bk-bar{flex:none;display:flex;align-items:center;justify-content:space-between;gap:10px;padding:calc(env(safe-area-inset-top,0px) + 8px) 12px 8px}
.bk-bar b{font-family:"UnifrakturCook",Georgia,serif;font-weight:700;font-size:21px;letter-spacing:.01em;color:#f1d48a}
.bk-x{flex:none;border:1px solid #f4ecd855;background:transparent;color:#f4ecd8;font:bold 11px "Archivo Narrow",Verdana,sans-serif;letter-spacing:.18em;text-transform:uppercase;padding:9px 12px;border-radius:2px;cursor:pointer}
.bk-tr{flex:1;min-height:0;display:flex;overflow-x:auto;overflow-y:hidden;scroll-snap-type:x mandatory;-webkit-overflow-scrolling:touch;scrollbar-width:none;overscroll-behavior:contain}
.bk-tr::-webkit-scrollbar{display:none}
.bk-p{flex:0 0 100%;min-width:0;height:100%;scroll-snap-align:center;scroll-snap-stop:always;box-sizing:border-box;overflow-y:auto;-webkit-overflow-scrolling:touch;padding:2px 12px 10px;display:flex}
.bk-sheet{margin:auto;width:100%;max-width:520px;background:#fbf5e6;color:#2a1c12;border-radius:3px;box-shadow:0 10px 30px #000a,0 0 0 1px #c9a24a;padding:9px;box-sizing:border-box}
.bk-pl{position:relative;container-type:inline-size;border:1px solid #6b4a1e;background:#2a1c12}
.bk-pl img{display:block;width:100%;height:auto;aspect-ratio:1/1}
.bk-tx{display:flex;flex-direction:column;padding:14px 12px 4px}
.bk-in{font-family:"Old Standard TT",Georgia,serif;font-size:17.5px;line-height:1.5;text-align:left}
.bk-in p{margin:0 0 .72em}
.bk-in p:first-child::first-letter{float:left;font-family:"UnifrakturCook","Old Standard TT",Georgia,serif;font-size:3.1em;line-height:.82;padding:4px 7px 0 0;color:#9c1c16}
.bk-no{margin-top:6px;text-align:center;font-family:"Old Standard TT",Georgia,serif;font-style:italic;font-size:13px;color:#8a6f4c}
.bk-no:before{content:"\\2014\\00a0"}.bk-no:after{content:"\\00a0\\2014"}
.bk-end{text-align:center;font-family:"UnifrakturCook",Georgia,serif;font-size:30px!important;color:#9c1c16;margin:16px 0 10px!important}
.bk-done{display:block;margin:0 auto 6px;border:0;background:#1e3a29;color:#f4ecd8;font:bold 12px "Archivo Narrow",Verdana,sans-serif;letter-spacing:.2em;text-transform:uppercase;padding:12px 18px;border-radius:2px;cursor:pointer}
.bk-nav{flex:none;display:flex;align-items:center;justify-content:space-between;gap:10px;padding:8px 12px calc(env(safe-area-inset-bottom,0px) + 10px)}
.bk-nav button{flex:none;width:104px;padding:12px 0;border:1px solid #f1d48a;background:#f1d48a;color:#1b2a1f;font:bold 12px "Archivo Narrow",Verdana,sans-serif;letter-spacing:.18em;text-transform:uppercase;cursor:pointer;border-radius:2px}
.bk-nav button[disabled]{opacity:.25;cursor:default}
.bk-dots{display:flex;gap:6px;align-items:center}
.bk-dots i{width:6px;height:6px;border-radius:50%;background:#f4ecd844}.bk-dots i.on{background:#f1d48a;transform:scale(1.35)}
@media(min-width:900px) and (min-height:520px){
 .bk-p{padding:6px 28px 12px}
 .bk-sheet{max-width:min(1180px,calc((100vh - 170px)*2 + 60px));display:grid;grid-template-columns:1fr 1fr;padding:14px;background:linear-gradient(90deg,#fbf5e6 0,#fbf5e6 47%,#e9dfc6 49.6%,#cfc3a4 50%,#e9dfc6 50.4%,#fbf5e6 53%)}
 .bk-tx{padding:26px 34px 14px 44px;justify-content:center}
 .bk-in{font-size:21px;line-height:1.55}
 .bk-no{margin-top:18px}
}
@media print{#bk{display:none!important}}
</style>'''
BOOK_HTML = ('<div id="bk" role="dialog" aria-modal="true" aria-label="A Christmas Carol"><div class="bk-bar"><b>A Christmas Carol</b>'
             '<button type="button" class="bk-x" data-book-close="1">Close &#10005;</button></div>'
             '<div class="bk-tr" tabindex="0">' + pages + '</div>'
             '<div class="bk-nav"><button type="button" id="bk-prev">&larr; Back</button><div class="bk-dots">' + '<i></i>' * N
             + '</div><button type="button" id="bk-next">Next &rarr;</button></div></div>')
BOOK_JS = '''<script>(function(){var bk=document.getElementById('bk');if(!bk)return;document.body.appendChild(bk);
var tr=bk.querySelector('.bk-tr'),ps=tr.querySelectorAll('.bk-p'),n=ps.length,dots=bk.querySelectorAll('.bk-dots i'),
prev=document.getElementById('bk-prev'),next=document.getElementById('bk-next'),last=0;
function cur(){return Math.max(0,Math.min(n-1,Math.round(tr.scrollLeft/Math.max(1,tr.clientWidth))))}
function show(){var i=cur();prev.disabled=i===0;next.disabled=i===n-1;for(var k=0;k<n;k++)dots[k].className=k===i?'on':'';
 if(i!==last){ps[i].scrollTop=0;last=i}}
function go(i,fast){i=Math.max(0,Math.min(n-1,i));tr.scrollTo({left:i*tr.clientWidth,behavior:fast?'auto':'smooth'})}
function open(){bk.classList.add('on');document.documentElement.classList.add('bk-lock');tr.scrollLeft=0;last=0;ps[0].scrollTop=0;show();try{tr.focus({preventScroll:true})}catch(e){}}
function close(){bk.classList.remove('on');document.documentElement.classList.remove('bk-lock')}
prev.addEventListener('click',function(){go(cur()-1)});next.addEventListener('click',function(){go(cur()+1)});
tr.addEventListener('scroll',function(){window.requestAnimationFrame(show)},{passive:true});
tr.addEventListener('click',function(e){var pl=e.target.closest&&e.target.closest('.bk-pl');if(!pl)return;var r=pl.getBoundingClientRect(),x=(e.clientX-r.left)/r.width;
 if(x>.6)go(cur()+1);else if(x<.4)go(cur()-1)});
document.addEventListener('click',function(e){var t=e.target.closest&&e.target.closest('[data-book],[data-book-close]');if(!t)return;e.preventDefault();
 if(t.hasAttribute('data-book-close'))close();else open()});
document.addEventListener('keydown',function(e){if(!bk.classList.contains('on'))return;
 if(e.key==='ArrowRight'||e.key===' '){e.preventDefault();go(cur()+1)}else if(e.key==='ArrowLeft'){e.preventDefault();go(cur()-1)}else if(e.key==='Escape')close()});
window.addEventListener('resize',function(){go(last,true)});
if(location.hash==='#carol')open()})();</script>'''
front_end = ''                                   # the front is the whole issue; there is no flip side this week
out = (head + back_style + BOOK_CSS + lead + mid + door + closer + BOOK_HTML + BOOK_JS + tail)
out = out.replace('issues/015.html', 'issues/016.html')
open(OUT, 'w').write(out)
print('wrote', OUT, len(out) // 1024, 'KB;', 'pictures:', LEAD, MID, len(PLATES), 'plates')
