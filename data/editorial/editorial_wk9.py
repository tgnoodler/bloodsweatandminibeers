# Week 9 editorial, Issue 010. Four stories: lead, mid, closer and a special edition on the first trade of the year, plus the
# sponsor card the reader closes before the issue opens. 'photo' is an owner's first name, a file in build/photos, player:<id>,
# chart:<owners>, graphic:<name>, or placeholder:<label>. Text is HTML; paragraphs break with </p><p>.
# Forms: the lead is a New York Post back page, the mid is ESPN's Bubble Watch turned upside down, the closer is an HBO fight-week
# tale of the tape, the special is a local TV news report (the Mobile leprechaun piece). No stat pills: every number is drawn.
import os as _os, re as _re

SPONSOR = {'photo': 'sponsor-wk9.jpg', 'kicker': "This week's sponsor"}

EDITORIAL = {
    'sub': 'Brad beats the man in first and makes the poster himself, the race to the bottom gets a second and third name, and the first trade of the year comes through the front window.',
    'lead': {
        'title': 'Tangslayer: Brad Takes Down Tanner, Then Makes The Movie Poster Himself',
        'deck': 'Lowest score in the league two weeks running. Then this.',
        'photo': 'kingslayer-brad.jpg',
        'text': ("Tanner had sat in first place since Week 3 and had not lost a head-to-head game since John T caught him in Week 5, beating Sko, Ty, Craig and Ethan along the way "
                 "by an average of forty-four points. Brad walked in with the fewest points in the league two Sundays running and walked out with the second-highest score of Week 9, "
                 "his best since Week 4.</p><p>"
                 "The only thing Brad did not win on Sunday was the weekly high score, which Ian took from him by a hair. It is three straight over Tanner for Brad, counting last "
                 "December's playoff game, and nobody else in the league can say he owns the man in first.</p><p>"
                 "By Monday night Brad had the poster made: chain mail, a bloody sword, his own face pasted over the knight's, TANGSLAYER across the top in gold, coming to HBO this winter. "
                 "Tanner's score still cleared the cut, so the damage was one game in the standings and a movie poster, and Ian, who had the week's high, sits two back with the two of them "
                 "scheduled for Sunday."),
        'note': ("<b>Editor's Note:</b> The Mini Beer Minute notes that Ty has described the kicker as the least important player on a roster. Brad cut Spencer Shrader for Tyler Bass on "
                 "November 4. Shrader outkicked Bass by three on Sunday as a free agent, and Brad finished fifty-four hundredths of a point behind Ian for the weekly high score. "
                 "The least important player on the roster cost him fifty dollars. Tanner claimed Shrader on Tuesday morning, for nothing, over Ian's bid of the same."),
        'bottom': 'graphic:ledger',
    },
    'mid': {
        'title': 'Bib Watch: Craig Still The Favorite, But Sko And Ethan Are Closing And One Of Them Has Worn It Before',
        'deck': 'The favorite won, the field lost, and the committee has a new column.',
        'short': 'Bib Watch: three names now',
        'wide': True,
        'text': None,   # built below from the boards
    },
    'closer': {
        'title': 'Tale Of The Tape: First Has Fought Second Three Times, And The Winner Has Never Taken The Belt',
        'deck': 'Twice the loser got him back in the playoffs. Tanner was in the ring all three times.',
        'short': 'Tale of the Tape: Tanner and Ian',
        'wide': True,
        'text': ("Sunday, the undisputed number one, Tanner, against the number two contender, Ian. The schedule comes out in August and does not care who is good, so in four seasons "
                 "the team in first has met the team in second in the regular season only three times, and Tanner has fought all three.</p><p>"
                 "Week 7, 2023. Tanner beat Ty. He kept the one seed, went four and three the rest of the way, and scored eighty-eight in his first playoff game, against Ty, who had "
                 "slipped to the fourth seed after the loss and went on to win the title.</p><p>"
                 "Week 13, 2023. Will beat Tanner by more than forty. Tanner kept the one seed anyway. Will dropped to the third seed for his trouble and lost his first playoff game to John T.</p><p>"
                 "Week 5, 2025. Tanner, then second, beat Ian, then first. Tanner went three and six from there and fell to the fifth seed. Ian finished fourth, drew Tanner in the opening "
                 "round, beat him, and fought Will for the belt.</p><p>"
                 "Three fights. The winner has never gone on to win the title, and twice the man he beat was the one who ended his season. Tanner is a seventy-percent favorite and has "
                 "won two of the three regular-season meetings with Ian, which on this card is the record you do not want."),
        'bottom': 'graphic:tape',
    },
    'special': {
        'label': 'Special Edition',
        'title': 'Who All See The Trade Say Yeah',
        'deck': 'Residents say it showed up Tuesday, sat in a tree for two days, and nobody can agree what it is.',
        'short': 'Who All See The Trade',
        'wide': True,
        'text': None,   # built below: the news frame, the report, the amateur sketch
        'bottom': 'graphic:tradecard',
    },
}

# ---------------- shared pieces ----------------
class _Lazy(str):
    """Looks like a string to gen3; builds the column when it is first used, so it can use gen3's helpers."""
    def __new__(cls, fn): o = str.__new__(cls, ''); o.fn = fn; return o
    def __str__(self): return self.fn()
    def __add__(self, other): return str(self) + other
    def __radd__(self, other): return other + str(self)
    def __format__(self, spec): return format(str(self), spec)

_w8 = open(_os.path.join(_os.path.dirname(__file__) if '__file__' in globals() else 'data/editorial', 'editorial_wk8.py')).read()
exec(_w8[_w8.index('BW_CSS = '):_w8.index('BANDS = ')])   # last week's card and board styles, unchanged

# ---------------- MID: Bib Watch ----------------
BANDS = {'fitting': ['Craig'], 'tape': ['Sko', 'Ethan'], 'alive': ['Will', 'PJ', 'Hayden'], 'safe': ['John T', 'Pelan', 'Ty', 'Brad', 'Ian', 'Tanner']}
TAG = {'fitting': ('Fitting for the jumpsuit', '#1e1611'), 'tape': ('Measuring tape is out', '#b3121b'), 'alive': ('Not out of it', '#7a6a50'), 'safe': ('Safe', '#2f6f4e')}

def bib_card(o, key):
    import __main__ as M
    S = M.S; st = {r['owner']: r for r in S['standings']}; odds = S['sim']['odds']
    mx = max(r['pf'] for r in st.values()); mn = min(r['pf'] for r in st.values())
    r = st[o]; tag, col = TAG[key]; live = key != 'safe'
    w = 18 + 82 * (r['pf'] - mn) / (mx - mn)
    bib = odds[o]['bib']
    return (f'<div class="bw-c{"" if live else " dim"}" style="--c:{col}"><span class="tag">{tag}</span>{M.av(o, 34)}<span class="nm">{o}</span>'
            f'<span class="rec">{r["w"]}-{r["l"]}</span><div class="ln"><span>Points<b>{r["pf"]:,.0f}</b></span><span>Bib<b>{bib:.0f}%</b></span></div><div class="bar"><i style="width:{w:.0f}%"></i></div></div>')

def bib_band(key):
    return '<div class="bw"><div class="bw-cs">' + ''.join(bib_card(o, key) for o in BANDS[key]) + '</div></div>'

def bib_games():
    import __main__ as M
    games = [('Week 10', 'Sko', 'Ethan', 'Sunday, the loser leads this column'), ('Week 13', 'Craig', 'Ethan', 'the relegation playoff')]
    return '<div class="bw"><div class="bw-cs" style="grid-template-columns:repeat(2,minmax(0,1fr))">' + ''.join(
        f'<div class="bw-g"><span class="bw-gw">{wk}</span><div class="bw-gf">{M.av(a, 34)}<span class="bw-vs">VS</span>{M.av(b, 34)}</div><div class="bw-gn">{a} &middot; {b}</div><span class="bw-gs">{sub}</span></div>'
        for wk, a, b, sub in games) + '</div></div>'

def bib_whatif():
    import json as _j, __main__ as M
    W = _j.load(open(_os.path.join(M.ROOT, 'data', 'odds', 'bib_whatif_wk9.json')))
    base = W['base']; three = ['Craig', 'Sko', 'Ethan']
    def row(o, after):
        b = base[o]; lo, hi = min(b, after), max(b, after); cls = 'up' if after > b else 'dn'
        return (f'<div class="wi-r {cls}"><span class="n">{o}</span><span class="a">{b}%</span><span class="ar">&rarr;</span><span class="b">{after}%</span>'
                f'<span class="bar"><i style="left:0;width:{lo}%"></i><b style="left:{lo}%;width:{hi - lo}%"></b></span></div>')
    out = '<div class="bw"><div class="wi" style="grid-template-columns:repeat(2,minmax(0,1fr))">'
    for wk, a, b, ka, kb in (('Week 10', 'Sko', 'Ethan', 'w10_Sko', 'w10_Ethan'), ('Week 13', 'Craig', 'Ethan', 'w13_Craig', 'w13_Ethan')):
        out += f'<div class="wi-c"><span class="wi-h">{wk} &middot; {a} vs {b}</span>'
        for wn, kk in ((a, ka), (b, kb)):
            out += f'<div class="wi-o"><div class="if">{M.av(wn, 16)}<span>If {wn} wins</span></div>' + ''.join(row(o, W[kk][o]) for o in three) + '</div>'
        out += '</div>'
    out += '<div class="wi-c wi-w"><span class="wi-h">The two clean outcomes</span>'
    for lab, kk in (('If Ethan wins both', 'Ethan_both'), ('If Ethan loses both', 'Ethan_neither')):
        out += f'<div class="wi-o" style="grid-template-columns:repeat(3,minmax(0,1fr))"><div class="if"><span>{lab}</span></div>' + ''.join(row(o, W[kk][o]) for o in three) + '</div>'
    return out + '</div></div></div>'

def mid_text():
    return (BW_CSS + 'Last week the committee ran Bubble Watch. This week it runs Bib Watch, because the race to the bottom is the one that moved.</p>'
            '<p><b>Fitting for the jumpsuit.</b> Craig, 5-13. Still the favorite, but the number fell from fifty-four percent to forty in one afternoon, which is what happens when you beat '
            'Sko with Jordan Love on your bench. The schedule closes with John T, Ty, Hayden, Ethan and Brad, and the committee has circled the fourth one.</p>' + bib_band('fitting') +
            '<p><b>Measuring tape is out.</b> Sko, 7-11, with the fewest points in the league by more than fifty. Ties go to points, so any finish level with Craig or Ethan is his, and he '
            'has made this climb before, sitting tenth at the midpoint last year and wearing it by December. Nobody has worn it twice. Ethan, 6-12, whose number has nearly doubled in two '
            'weeks. He was the top seed in this league eleven months ago. The last owner to go from the one seed to the jumpsuit inside a year was Tanner, in 2024.</p>' + bib_band('tape') +
            '<p><b>Not out of it.</b> Will, PJ and Hayden, each within two games of Ethan and each carrying about a one-in-twenty chance. Hayden\'s points total is the second-lowest in the '
            'league, and the committee notes that he still has not spent a dollar on waivers.</p>' + bib_band('alive') +
            '<p><b>Safe.</b> Everyone from John T up. Pelan and Ty would need to lose out, and even then the points carry them.</p>' + bib_band('safe') +
            '<p><b>Bib games.</b> Sko and Ethan play Sunday, and the loser goes to the top of this column. Craig gets Ethan in Week 13. Nobody scheduled a relegation playoff, but the three '
            'of them are going to hold one anyway.</p>' + bib_games() +
            '<p><b>What happens if.</b> The committee ran the rest of the season forty thousand times with each result forced. Bib odds today, and after each result.</p>' + bib_whatif() +
            '<p class="cap" style="text-align:left">Last place is the regular-season standings. Ties go to points, then head to head, so the bar on each card is the resume. Odds from the season simulation.')
EDITORIAL['mid']['text'] = _Lazy(mid_text)

# ---------------- SPECIAL: the news report ----------------
def special_text():
    import __main__ as M
    frame = lambda f, cap: f'<figure style="margin:0 0 12px"><img src="{M.photo(f)}" style="width:100%;border-radius:6px;border:1px solid #BFD9E544;display:block"><figcaption class="tiny dim" style="margin-top:4px">{cap}</figcaption></figure>'
    return (frame('news-brad-wk9.jpg', 'WBRK 5, live from the standings, 10:16 PM.') +
            'Good evening. We are live tonight in the standings, where for two days a crowd has gathered under one tree after residents reported seeing a trade, the first of its kind in '
            'the league this year. It was first spotted Tuesday at 11:07 in the morning and was confirmed early Thursday at 1:27, when it came down with Caleb Williams, George Kittle and '
            'Chuba Hubbard on Brad\'s side and Bijan Robinson, Jalen Coker and Dallas Goedert on Craig\'s.</p><p>'
            'Everybody out here has a theory. Ty was first on the scene with a hand-drawn comic reading "it\'s a bird, it\'s a plane." Craig, asked what he saw, said only, "We had to." '
            'Brad told this station he would like to see the AI generated weekly article call them pussies now, a word we have never aired and do not plan to start airing on his account. '
            'Ian, who has lived in second place for most of the year, produced a photo of a man in a yellow jacket peeking around the tree and said that is Brad whenever he sees the '
            'last-place team wants to make a trade.</p><p>'
            'Here is what we can confirm. On Sunday, Craig started Williams over Jordan Love, left more points on his bench than any owner in league history, and won anyway. Two days '
            'later he sent Williams up the tree to Brad for a running back Brad paid sixty-eight dollars for in August and a tight end Pelan paid one for. Bijan is on a bye next week. '
            'Goedert is on a bye this week. Craig, who is in last place, told the crowd the plan is to swap spots with Ethan or Sko before the end of the year. The simulation does not '
            'see it and put his playoff odds at four percent, down from six.</p><p>'
            'Brad\'s side looked fine until investigators got to the quarterback. Williams is on his bye this week, and on Wednesday morning, with the trade still up in the tree, Brad '
            'released Matthew Stafford, so he will face PJ on Sunday with Drew Lock. One resident, who did not want to be named, said it could be a man who got hold of the wrong stuff. '
            'On talent, the model says Brad got the better of it, his season up a few points and Craig\'s down fifteen, though it took half a point off Brad\'s title odds for the Sunday '
            'with Lock. Tanner, who was nowhere near the tree, came out with better title odds than he went in with.</p><p>'
            'The league has released an amateur sketch of the trade, which we will show you now.</p>' + frame('sketch-trade-wk9.jpg', 'The amateur sketch, as released.') +
            '<p>Brad, a B. Craig, a C minus. Reporting live from the standings, back to you.')
EDITORIAL['special']['text'] = _Lazy(special_text)

# ---------------- GRAPHICS ----------------
MEETINGS = [('2023', 9, 'Brad', 186.4, 110.02, False), ('2024', 2, 'Brad', 121.44, 78.74, False), ('2024', 13, 'Tanner', 141.44, 128.8, False), ('2024', 17, 'Brad', 163.56, 158.6, True),
            ('2025', 3, 'Tanner', 155.36, 122.92, False), ('2025', 14, 'Brad', 101.46, 80.1, False), ('2025', 16, 'Brad', 125.2, 118.3, True), ('2026', 9, 'Brad', None, None, False)]

def ledger(G):
    av = G['av']
    rows = ''
    for yr, wk, win, a, b, po in MEETINGS:
        lose = 'Tanner' if win == 'Brad' else 'Brad'
        score = 'this week' if a is None else f'{a:g}&ndash;{b:g}'
        rows += (f'<div class="lg-r"><span class="lg-w">{yr} &middot; Wk {wk}{" &middot; <i>playoff</i>" if po else ""}</span>'
                 f'<span class="lg-n">{av(win, 18)}<b>{win}</b> over {lose}</span><span class="lg-s">{score}</span></div>')
    return ('<style>.lg{max-width:460px;margin:12px auto 4px;font-family:Verdana,sans-serif;font-style:normal;border:1px solid #1e161133;border-radius:10px;overflow:hidden;background:linear-gradient(180deg,#fffdf7,#f6f1e4);box-shadow:0 8px 18px #1e161122}'
            '.lg-h{display:flex;justify-content:space-between;align-items:baseline;background:#1e1611;color:#fff;padding:7px 12px 6px}.lg-h b{font-family:Georgia,serif;font-size:20px}.lg-h span{font-size:8px;letter-spacing:.24em;text-transform:uppercase;color:#c9c4b6}'
            '.lg-r{display:grid;grid-template-columns:118px minmax(0,1fr) 78px;align-items:center;gap:6px;padding:6px 12px;border-top:1px solid #1e161118;font-size:11px}.lg-r:first-of-type{border-top:0}'
            '.lg-w{font-size:9px;letter-spacing:.08em;text-transform:uppercase;color:#5c5a54}.lg-w i{color:#b3121b;font-style:normal}.lg-n{display:flex;align-items:center;gap:6px;font-family:Georgia,serif;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.lg-n b{color:#b3121b}'
            '.lg-s{text-align:right;font-variant-numeric:tabular-nums;color:#5c5a54}.lg-r:last-of-type{background:#b3121b0f}'
            '@media(max-width:480px){.lg-r{grid-template-columns:96px minmax(0,1fr) 64px;padding:6px 8px;font-size:10px}.lg-w{font-size:8px}}</style>'
            '<div class="lg"><div class="lg-h"><b>Brad 6, Tanner 2</b><span>Every meeting since 2023</span></div>' + rows + '</div>')

def tape(G):
    av = G['av']; S = G['S']; st = {r['owner']: r for r in S['standings']}; pv = S['preview']['games'][0]
    def side(o, right=False):
        r = st[o]
        return (f'<div class="tp-s{" r" if right else ""}">{av(o, 56)}<b>{o}</b><span>{r["w"]}-{r["l"]}</span><span>{r["pf"]:,.0f} pts</span><span>{r["avg"]:.1f} avg</span></div>')
    line_t, line_i = round(pv['b_win']), round(pv['a_win'])
    bouts = [('Wk 7, 2023', 'Tanner beat Ty', 'kept the 1 seed, lost his first playoff game', 'fell to the 4 seed, won the title', 'Ty'),
             ('Wk 13, 2023', 'Will beat Tanner', 'fell to the 3 seed, out in round one', 'kept the 1 seed, lost his first playoff game', 'Ty'),
             ('Wk 5, 2025', 'Tanner beat Ian', 'went 3-6, fell to the 5 seed, out in round one', 'finished 4th, beat Tanner, lost the final', 'Will')]
    rows = ''.join(f'<div class="tp-b"><span class="tp-w">{wk}</span><b>{fight}</b><span class="tp-l"><i>Winner</i>{wn}</span><span class="tp-l"><i>Loser</i>{ls}</span><span class="tp-t"><i>Title</i>No, {ch}</span></div>' for wk, fight, wn, ls, ch in bouts)
    return ('<style>.tp{max-width:520px;margin:12px auto 4px;font-family:Verdana,sans-serif;font-style:normal;border:1px solid #1e161133;border-radius:10px;overflow:hidden;background:#1e1611;color:#f2efe6;box-shadow:0 8px 18px #1e161144}'
            '.tp-h{text-align:center;font-size:8px;letter-spacing:.3em;text-transform:uppercase;color:#c9c4b6;padding:8px 0 4px}.tp-c{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;padding:4px 14px 12px;gap:8px}'
            '.tp-s{display:flex;flex-direction:column;align-items:flex-start;gap:2px;font-size:10px;color:#c9c4b6}.tp-s.r{align-items:flex-end;text-align:right}.tp-s b{font-family:Georgia,serif;font-size:18px;color:#fff;margin-top:4px}.tp-s .av{border:3px solid #b3121b!important}'
            '.tp-m{text-align:center}.tp-m b{display:block;font-family:Georgia,serif;font-size:30px;line-height:1}.tp-m span{display:block;font-size:8px;letter-spacing:.2em;text-transform:uppercase;color:#c9c4b6;margin-top:3px}'
            '.tp-b{display:grid;grid-template-columns:78px minmax(0,1fr) minmax(0,1.3fr) minmax(0,1.3fr) 70px;gap:8px;align-items:center;padding:7px 14px;border-top:1px solid #ffffff22;font-size:10px;background:#f6f1e4;color:#1e1611}'
            '.tp-b b{font-family:Georgia,serif;font-size:12px}.tp-w{font-size:8px;letter-spacing:.1em;text-transform:uppercase;color:#5c5a54}.tp-l i,.tp-t i{display:block;font-size:7px;letter-spacing:.2em;text-transform:uppercase;color:#5c5a54;font-style:normal}.tp-t{color:#b3121b;font-weight:bold}'
            '@media(max-width:480px){.tp-b{grid-template-columns:1fr 1fr;font-size:10px}.tp-b b{grid-column:2}.tp-w{grid-column:1}}</style>'
            f'<div class="tp"><div class="tp-h">Tale of the tape &middot; Sunday</div><div class="tp-c">{side("Tanner")}<div class="tp-m"><b>{line_t}&ndash;{line_i}</b><span>the line</span><b style="font-size:16px;margin-top:8px">2&ndash;1</b><span>Tanner leads, regular season</span></div>{side("Ian", True)}</div>' + rows + '</div>')

TRADE = {'Brad': [('Caleb Williams', 'QB', 6, 12.8, 133.5), ('George Kittle', 'TE', 7, 12.7, 123.2), ('Chuba Hubbard', 'RB', 10, 16.3, 141.0)],
         'Craig': [('Bijan Robinson', 'RB', 68, 20.0, 145.0), ('Jalen Coker', 'WR', 1, 9.6, 117.5), ('Dallas Goedert', 'TE', 1, 8.2, 76.3)]}
GRADE = {'Brad': 'B', 'Craig': 'C-'}
def tradecard(G):
    def col(o, tilt):
        ps = TRADE[o]; tot = (sum(p[2] for p in ps), sum(p[3] for p in ps), sum(p[4] for p in ps))
        rows = ''.join(f'<div class="tc-r"><span>{n} <i>{pos}</i></span><span>${d}</span><span>{a:.1f}</span><span>{r:.0f}</span></div>' for n, pos, d, a, r in ps)
        return (f'<div class="tc-c" style="transform:rotate({tilt}deg)"><div class="tc-h">{o} gets</div><div class="tc-r tc-k"><span></span><span>paid</span><span>avg</span><span>rest</span></div>{rows}'
                f'<div class="tc-r tc-t"><span>total</span><span>${tot[0]}</span><span>{tot[1]:.1f}</span><span>{tot[2]:.0f}</span></div><div class="tc-g">{GRADE[o]}</div></div>')
    return ('<style>.tc{max-width:520px;margin:10px auto 4px;padding:14px 12px 10px;background:#fffdf5 repeating-linear-gradient(180deg,transparent 0 23px,#9fc3e233 23px 24px);border:1px solid #1e161133;box-shadow:0 8px 18px #1e161122;font-family:"Comic Sans MS","Chalkboard SE",cursive;font-style:normal;color:#1e1611;position:relative}'
            '.tc:before{content:"";position:absolute;left:34px;top:0;bottom:0;border-left:2px solid #e8a0a066}.tc-t0{text-align:center;font-size:17px;letter-spacing:.08em;text-transform:uppercase;margin:0 0 8px;transform:rotate(-1deg)}'
            '.tc-w{display:grid;grid-template-columns:1fr 1fr;gap:14px;padding-left:28px}@media(max-width:560px){.tc-w{grid-template-columns:1fr}}.tc-c{font-size:11px}.tc-h{font-size:14px;text-decoration:underline;margin-bottom:4px}'
            '.tc-r{display:grid;grid-template-columns:minmax(0,1fr) 30px 32px 30px;gap:3px;line-height:24px;white-space:nowrap;font-size:10px}.tc-r span{overflow:hidden;text-overflow:ellipsis}.tc-r i{font-style:normal;font-size:8px;color:#5c5a54}.tc-r span+span{text-align:right}'
            '.tc-k{font-size:8px;text-transform:uppercase;color:#5c5a54}.tc-t{border-top:2px solid #1e1611;font-weight:bold}.tc-g{font-size:44px;line-height:1;color:#b3121b;text-align:right;margin-top:4px;transform:rotate(-6deg)}'
            '.tc-f{font-size:9px;color:#5c5a54;margin-top:8px;padding-left:28px}@media(max-width:480px){.tc-w{grid-template-columns:1fr;gap:10px}}</style>'
            '<div class="tc"><div class="tc-t0">Amateur sketch of the trade</div><div class="tc-w">' + col('Brad', -0.8) + col('Craig', 0.6) + '</div>'
            '<div class="tc-f">Paid is the August auction price. Avg is points per game this year. Rest is the projection for Weeks 10 to 17. Grades by the GM desk.</div></div>')

GRAPHICS = {'ledger': ledger, 'tape': tape, 'tradecard': tradecard}

PHOTOS = {('Pelan', 'Loop'): 'ice-pelan-wk9.jpg', ('PJ', 'Washington'): 'ice-pj-wk9.jpg', ('Ethan', 'McConkey'): 'ice-ethan-wk9.jpg'}   # real photos from the chat
