# Week 8 editorial, Issue 009. Three stories: lead, mid, closer. 'photo' is an owner's first name, a file in build/photos,
# player:<sleeper id>, chart:<owners>, graphic:<name>, or placeholder:<label>. 'fallback' stands in until the photo is dropped in.
# Numbers in the text must not appear elsewhere in the issue. Text is HTML; paragraphs break with </p><p>.
# Each story is written against a form: the lead is a Wall Street Journal markets report, the mid is ESPN's Bubble Watch,
# the closer is a Reader's Digest human-interest piece.

EDITORIAL = {
    'sub': 'Smirnoff closes at a record after the biggest Ice session in league history, four teams at 8-8 start a play-in tournament, and one man has his buy-in back by Halloween',
    'lead': {
        'title': 'Smirnoff Shares Close At Record High After Eight-Ice Session In Kansas City',
        'deck': 'Short sellers who piled in after the Week 5 collapse are squeezed as volume hits an all-time high; a quarterback is iced for only the second time in league history.',
        'photo': 'headline-smirnoff-wk8.jpg', 'fallback': 'headline-smirnoff-wk5.jpg',
        'text': ('Shares of flavored malt beverages closed at a record on Monday, capping a three-week rally that has erased the losses of the Week 5 collapse '
                 'and left the sell-side scrambling to revise price targets it had cut only a month ago.</p><p>'
                 'The rout began when the Blood, Sweat &amp; Mini Beers league, which Smirnoff identifies in its annual report as a key customer, went an entire weekend without a starter at zero '
                 'for the first time in thirty weeks. Institutional money fled the sector on the theory that twelve men had finally learned to set a lineup, and short interest reached levels not seen '
                 'since the league\'s founding. Retail investors held.</p><p>'
                 'The first bid came the following Sunday, when four Ices cleared in a single session and Ian, in his capacity as commissioner, put in a voluntary order by leaving a defensive slot empty. '
                 'Desks read the purchase as a floor. Week 7 traded thin, three Ices and all of them defenses, and one analyst told CNBC the move was a dead-cat bounce, reiterating an underweight rating '
                 'and advising clients to rotate into light beer.</p><p>'
                 'Then came Sunday. The market gapped up at the noon open and never looked back, with eight starters finishing at zero or worse before the late window, the highest single-session volume '
                 'in league history and one above the previous record, which had been matched three times between 2023 and 2024. Wide receivers led the advance with four Ices, running backs and kickers '
                 'contributed three more between them, and one kicker printed a negative, the only position in the session to finish below zero. Demand ran so hot that a quarterback was iced, only the '
                 'second such print since the league began, in an asset class the market had long treated as essentially risk-free. The shorts, who had pressed their positions after the Week 5 report, '
                 'were seen on the floor with their heads in their hands.</p><p>'
                 'Fifteen Ices in three sessions has the season running ahead of the 2023 pace, and the full-season record of thirty-eight set that year is now priced in for the Thanksgiving window. '
                 'One fund manager, reached at the bar, said he had never doubted the league and declined to say how he was positioned in Week 5. Smirnoff again declined to comment, though a spokesman '
                 'was seen ordering a second round.'),
    },
    'mid': {
        'title': 'Bubble Watch: Four Teams At 8-8, Three Games Between Them, And Will Starts Seventy-Four Points Behind',
        'deck': 'Six spots, two of them gone, and a play-in tournament nobody put on the schedule.',
        'short': 'Bubble Watch: four teams at 8-8',
        'wide': True,
        'text': None,   # filled in below: the board is cut into pieces and set between the paragraphs
    },
    'closer': {
        'title': 'The Man Who Got His Money Back By Halloween',
        'short': 'The man who got his money back',
        'deck': 'Every fantasy league has a rule nobody thinks about until somebody uses it. This fall, one owner in Kansas City did.',
        'photo': 'check-tanner-wk8.jpg', 'fallback': 'Tanner', 'wide': True,
        'text': ('Ask anyone in the Blood, Sweat &amp; Mini Beers league what the fifty-dollar rule is and you\'ll get the same shrug. The weekly high scorer gets paid, has since 2023, and most years '
                 'the money drifts around the room without anyone keeping count. Ty cashed a few checks in 2024. Ethan cashed a few last year. The buy-in is two hundred dollars, which means four of those '
                 'checks would pay a man back in full, and in three seasons nobody had managed it before the week before Thanksgiving.</p><p>'
                 'Then came this autumn. Tanner, a league member since the beginning, put up the top score in Week 2, did it again in Week 3, took a breather, and came back for Week 6. On the first Sunday '
                 'of November, with his fourth high score of the year, he quietly closed the books on his entry fee with six weeks of football still to play. "I didn\'t set out to do it," he might have said, '
                 'if anyone had asked him. The league\'s own forecasting model, which has rated his roster as overachieving for a month, has been wrong about him for four straight weeks and shows no sign of adjusting.</p><p>'
                 'There\'s a lesson in the ledger, if you want one. Tanner now ranks second in high-score earnings in the league\'s history, fifty dollars behind Ty, and first among owners who have never won '
                 'the championship, a group that includes Ian and John T, two men who have spent four years getting paid on Sundays and sent home in December. And at the bottom of the page are Hayden and PJ, '
                 'who have each collected a single check since 2023. That comes out to less than a dollar a week. The rule, it turns out, was never the problem. It was waiting for somebody to score.'),
        'bottom': 'graphic:checks',
    },
}

# Ice proof photos for the blotter: (owner, a word from the player field) -> file in build/photos. None posted yet for Week 8.
PHOTOS = {('Sko', 'Lamar'): 'ice-sko-wk8-a.jpg', ('Sko', 'Cooper'): 'ice-sko-wk8-b.jpg', ('Craig', 'Godwin'): 'ice-craig-wk8.jpg', ('Will', 'Tucker'): 'ice-will-wk8.jpg', ('Ian', 'Folk'): 'ice-ian-wk8.jpg', ('PJ', 'Reichard'): 'ice-pj-wk8.jpg', ('John T', 'Flowers'): 'ice-johnt-wk8-a.jpg', ('John T', 'Hall'): 'ice-johnt-wk8-b.jpg'}


# the Bubble Watch board, cut into pieces that sit between the column's paragraphs: each band of the field as a row of owner
# cards after the paragraph that talks about it, the three bubble games at the end. Rendered lazily, when gen3 has its helpers ready.
BW_CSS = ('<style>.bw{max-width:560px;margin:10px auto 16px;font-family:Verdana,sans-serif;text-align:left;font-style:normal}.bw *{font-style:normal}'
          '.bw-cs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}.bw-cs>*{min-width:0}'
          '.bw-c{--c:#5c5a54;position:relative;overflow:hidden;border-radius:10px;background:linear-gradient(180deg,#fffdf7 0%,#f6f1e4 100%);border:1px solid #1e161133;box-shadow:0 8px 18px #1e161122,inset 0 0 0 1px #ffffffaa;padding:0 0 10px;text-align:center;color:#1e1611}'
          '.bw-c .tag{display:block;font-size:8px;letter-spacing:.24em;text-transform:uppercase;color:#fff;background:var(--c);padding:5px 0 4px}'
          '.bw-c .wm{position:absolute;right:-4px;top:16px;font-family:Georgia,serif;font-weight:bold;font-size:72px;line-height:1;color:var(--c);opacity:.1;pointer-events:none}'
          '.bw-c .av{display:inline-block;margin-top:12px;border:3px solid var(--c)!important;box-shadow:0 0 0 2px #fffdf7,0 4px 10px #1e161133}'
          '.bw-c .nm{display:block;font-family:Georgia,serif;font-weight:bold;font-size:15px;margin-top:7px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;padding:0 6px}'
          '.bw-c .rec{display:block;font-size:22px;font-weight:bold;letter-spacing:-.02em;color:var(--c);line-height:1.1;margin-top:2px;font-variant-numeric:tabular-nums}'
          '.bw-c .ln{display:grid;grid-template-columns:1fr 1fr;margin:8px 8px 0;border-top:1px solid #1e161122;padding-top:6px}.bw-c .ln span{display:block;font-size:7px;letter-spacing:.2em;text-transform:uppercase;color:#5c5a54}.bw-c .ln b{display:block;font-size:13px;font-variant-numeric:tabular-nums;color:#1e1611}'
          '.bw-c .ln>span+span{border-left:1px solid #1e161122}'
          '.bw-c .bar{height:4px;background:#1e161112;margin:7px 8px 0;border-radius:2px;overflow:hidden}.bw-c .bar i{display:block;height:100%;background:var(--c)}'
          '.bw-c.dim{color:#5c5a54}.bw-c.dim .nm,.bw-c.dim .ln b{color:#5c5a54}.bw-c.dim .av{filter:grayscale(.6)}'
          '.bw-cut{position:relative;height:0;border-top:2px dashed #b3121b;margin:14px 0}.bw-cut span{position:absolute;right:0;top:-8px;background:#f3efe4;padding:0 4px;font-size:9px;letter-spacing:.2em;text-transform:uppercase;color:#b3121b}'
          '.bw-g{position:relative;overflow:hidden;border-radius:10px;background:linear-gradient(180deg,#fffdf7,#f6f1e4);border:1px solid #1e161133;box-shadow:0 8px 18px #1e161122;padding:0 0 10px;text-align:center}'
          '.bw-gw{display:block;font-size:8px;letter-spacing:.24em;text-transform:uppercase;color:#fff;background:#b3121b;padding:5px 0 4px}.bw-gf{display:flex;justify-content:center;align-items:center;gap:6px;margin:12px 0 6px}'
          '.bw-gf .av{border:3px solid #b3121b!important;box-shadow:0 0 0 2px #fffdf7,0 4px 10px #1e161133}.bw-vs{width:20px;height:20px;border-radius:50%;background:#1e1611;color:#fff;font-size:8px;font-weight:bold;display:flex;align-items:center;justify-content:center;letter-spacing:.05em}'
          '.bw-gn{font-family:Georgia,serif;font-weight:bold;font-size:12px}.bw-gs{display:block;font-size:7px;letter-spacing:.2em;text-transform:uppercase;color:#5c5a54;margin-top:3px}'
          '.wi{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}.wi>*{min-width:0}.wi-c{border:1px solid #1e161133;border-radius:10px;background:linear-gradient(180deg,#fffdf7,#f6f1e4);box-shadow:0 8px 18px #1e161122;overflow:hidden}'
          '.wi-h{display:block;font-size:8px;letter-spacing:.24em;text-transform:uppercase;color:#fff;background:#1e1611;padding:5px 0 4px;text-align:center}'
          '.wi-o{padding:8px 8px 6px;border-top:1px solid #1e161118}.wi-o:first-of-type{border-top:0}.wi-o .if{display:flex;align-items:center;gap:6px;font-size:8px;letter-spacing:.18em;text-transform:uppercase;color:#b3121b;margin-bottom:5px}.wi-o .if .av{width:22px!important;height:22px!important;border:2px solid #b3121b!important}'
          '.wi-r{display:grid;grid-template-columns:minmax(0,1fr) 30px 14px 30px;align-items:center;gap:3px;font-size:11px;padding:2px 0}.wi-r .n{font-family:Georgia,serif;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.wi-r .a{text-align:right;color:#5c5a54;font-variant-numeric:tabular-nums}.wi-r .b{text-align:right;font-weight:bold;font-variant-numeric:tabular-nums}.wi-r .ar{text-align:center;color:#5c5a54}'
          '.wi-r.up .b{color:#145A3A}.wi-r.dn .b{color:#b3121b}.wi-r .bar{grid-column:1/-1;height:4px;background:#1e161112;border-radius:2px;position:relative;overflow:hidden}.wi-r .bar i{position:absolute;top:0;bottom:0;background:#1e161133}.wi-r .bar b{position:absolute;top:0;bottom:0;background:#145A3A;opacity:.85}.wi-r.dn .bar b{background:#b3121b}'
          '.wi-w{grid-column:1/-1}.wi-w .wi-o{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}.wi-w .wi-o .if{grid-column:1/-1}.wi-w .wi-r{grid-template-columns:minmax(0,1fr) 28px 12px 28px}'
          '@media(max-width:480px){.wi{grid-template-columns:1fr;gap:8px}.wi-w .wi-o{grid-template-columns:repeat(2,minmax(0,1fr))}}'
          '@media(max-width:480px){.bw-cs{gap:7px}.bw-c .av,.bw-gf .av{width:38px!important;height:38px!important}.bw-c .nm{font-size:12px}.bw-c .rec{font-size:18px}.bw-c .wm{font-size:56px}.bw-c .ln{margin:6px 5px 0}.bw-c .ln b{font-size:11px}.bw-gn{font-size:11px}.bw-gf{gap:4px}}</style>')
BANDS = {'locks': ['Tanner', 'Ian'], 'in': ['Brad'], 'work': ['Ty', 'Pelan', 'John T'], 'bubble': ['Will'], 'out': ['PJ', 'Ethan'], 'long': ['Hayden', 'Sko'], 'gone': ['Craig']}
SEED = {o: i + 1 for i, o in enumerate(sum(BANDS.values(), []))}

TAG = {'locks': ('Lock', '#145A3A'), 'in': ('Should be in', '#2f6f4e'), 'work': ('On the bubble', '#b3121b'), 'bubble': ('Below the cut', '#b3121b'), 'out': ('First out', '#7a6a50'), 'long': ('Long shot', '#9a8f7a'), 'gone': ('Eliminated', '#1e1611')}
def bw_card(o, key):
    import __main__ as M
    S = M.S; st = {r['owner']: r for r in S['standings']}; odds = S['sim']['odds']
    mx = max(r['pf'] for r in st.values()); mn = min(r['pf'] for r in st.values())
    r = st[o]; seed = SEED[o]; inside = seed <= 6; tag, col = TAG[key]
    w = 18 + 82 * (r['pf'] - mn) / (mx - mn)
    po = odds[o]['playoff']; po = po * 100 if po <= 1 else po
    return (f'<div class="bw-c{"" if inside else " dim"}" style="--c:{col}"><span class="tag">{tag}</span>{f"<span class=wm>{seed}</span>" if inside else ""}{M.av(o, 34)}<span class="nm">{o}</span>'
            f'<span class="rec">{r["w"]}-{r["l"]}</span><div class="ln"><span>Points<b>{r["pf"]:,.0f}</b></span><span>Playoffs<b>{po:.0f}%</b></span></div><div class="bar"><i style="width:{w:.0f}%"></i></div></div>')

def bw_band(key):
    out = '<div class="bw">'
    if key == 'bubble': out += '<div class="bw-cut"><span>the cut</span></div>'
    return out + '<div class="bw-cs">' + ''.join(bw_card(o, key) for o in BANDS[key]) + '</div></div>'

def bw_games():
    import __main__ as M
    games = [('Week 9', 'Ty', 'John T'), ('Week 10', 'Pelan', 'Will'), ('Week 14', 'John T', 'Pelan')]
    sub = {'Week 9': 'Sunday, noon', 'Week 10': 'the champion\'s season', 'Week 14': 'the sixth seed, probably'}
    return '<div class="bw"><div class="bw-cs">' + ''.join(f'<div class="bw-g"><span class="bw-gw">{wk}</span><div class="bw-gf">{M.av(a, 34)}<span class="bw-vs">VS</span>{M.av(b, 34)}</div><div class="bw-gn">{a} &middot; {b}</div><span class="bw-gs">{sub[wk]}</span></div>' for wk, a, b in games) + '</div></div>'

def bw_whatif():
    import __main__ as M
    base = {'Ty': 68, 'Pelan': 64, 'John T': 61, 'Will': 49}
    games = [('Week 9', 'Ty', 'John T', {'Ty': {'Ty': 80, 'John T': 48}, 'John T': {'John T': 75, 'Ty': 54}}),
             ('Week 10', 'Pelan', 'Will', {'Pelan': {'Pelan': 77, 'Will': 34}, 'Will': {'Will': 66, 'Pelan': 47}}),
             ('Week 14', 'John T', 'Pelan', {'John T': {'John T': 78, 'Pelan': 47}, 'Pelan': {'Pelan': 80, 'John T': 45}})]
    def row(o, after):
        b = base[o]; lo, hi = min(b, after), max(b, after); cls = 'up' if after > b else 'dn'
        return (f'<div class="wi-r {cls}"><span class="n">{o}</span><span class="a">{b}%</span><span class="ar">&rarr;</span><span class="b">{after}%</span>'
                f'<span class="bar"><i style="left:0;width:{lo}%"></i><b style="left:{lo}%;width:{hi - lo}%"></b></span></div>')
    out = '<div class="bw"><div class="wi">'
    for wk, a, b, res in games:
        out += f'<div class="wi-c"><span class="wi-h">{wk} &middot; {a} vs {b}</span>'
        for wn in (a, b):
            out += f'<div class="wi-o"><div class="if">{M.av(wn, 16)}<span>If {wn} wins</span></div>' + ''.join(row(o, v) for o, v in res[wn].items()) + '</div>'
        out += '</div>'
    both = [('If John T and Will both lose their bubble game', {'Ty': 80, 'Pelan': 77, 'John T': 48, 'Will': 34}), ('If John T and Will both win', {'Ty': 54, 'Pelan': 48, 'John T': 75, 'Will': 66})]
    out += '<div class="wi-c wi-w"><span class="wi-h">The two clean outcomes</span>'
    for lab, res in both:
        out += f'<div class="wi-o"><div class="if"><span>{lab}</span></div>' + ''.join(row(o, v) for o, v in res.items()) + '</div>'
    return out + '</div></div></div>'

class _Lazy(str):
    """Looks like a string to gen3; builds the column with the board pieces when it is first used."""
    def __new__(cls, fn): o = str.__new__(cls, ''); o.fn = fn; return o
    def __str__(self): return self.fn()
    def __add__(self, other): return str(self) + other
    def __radd__(self, other): return other + str(self)
    def __format__(self, spec): return format(str(self), spec)

def mid_text():
    return (BW_CSS + '<b>Locks.</b> Tanner, 14-2. Ian, 11-5. The committee stopped looking at these two in October.</p>' + bw_band('locks') +
            '<p><b>Should be in.</b> Brad, 9-7. A game clear of the pack with the fourth-best points total, and a schedule that ends with Craig. He\'s not safe, but he\'d have to lose the tiebreak '
            'to someone who catches him, and nobody below him scores like he does.</p>' + bw_band('in') +
            '<p><b>Work to do.</b> This is the whole column. Ty, Pelan, John T and Will are 8-8 with identical lines, four wins against their opponent and four against the median, and ties in this '
            'league go to points. That is where the four separate. Ty has 1,085, Pelan 1,072, John T 1,062 and Will 1,011, which means the defending champion is 74 points behind the man he\'s tied with '
            'and needs to win one more game than Ty to finish ahead of him. The simulation reads it the same way: Ty is a 68 percent playoff team, Will is 49.</p>' + bw_band('work') + bw_band('bubble') +
            '<p><b>First two out.</b> PJ, 7-9, with the best points total of anyone below the line and a closing stretch of Pelan, Will and Tanner. Ethan, 6-10, who the power model rates as the second-best roster '
            'in the league and the standings rate as eleventh.</p>' + bw_band('out') +
            '<p><b>Long shots.</b> Hayden, 7-9, who has not spent a dollar on waivers all year. Sko, 7-9, with the worst points total of anyone still mathematically alive, which the committee notes is still mathematically alive.</p>' + bw_band('long') +
            '<p><b>Eliminated.</b> Craig, 3-13. The jumpsuit odds are above fifty percent.</p>' + bw_band('gone') +
            '<p><b>Bubble games.</b> The committee has circled three. Ty and John T play this Sunday, the first of them. Pelan and Will meet in Week 10. '
            'John T and Pelan close the regular season against each other in Week 14, which has every chance of being the game that fills the sixth seed. Nobody scheduled a play-in tournament, '
            'but the four of them are going to hold one anyway.</p>' + bw_games() +
            '<p><b>What happens if.</b> The committee ran the rest of the season forty thousand times with each result forced and watched where the four landed. Playoff odds today, and after each result.</p>' + bw_whatif() +
            '<p class="cap" style="text-align:left">Six make the playoffs. Ties go to points, so the bar on each card is the resume. Odds from the season simulation, forty thousand runs per scenario.')

EDITORIAL['mid']['text'] = _Lazy(mid_text)


# lifetime earnings on the fifty-dollar rule: one check per weekly high score, 2023 to now, each stamped with its season
def checks(g):
    import json, os
    from collections import defaultdict
    av = g['av']; S = g['S']
    weeks = defaultdict(list)
    for r in json.load(open(os.path.join(g['ROOT'], 'data', 'raw', 'history', 'allgames.json'))):
        if not r['playoff']: weeks[(str(r['season']), r['week'])].append((r['owner'], r['pts']))
    for wk in S['weeks']: weeks[(str(S['league'].get('season', '2026')), wk['week'])] = [(o, t['pts']) for o, t in wk['teams'].items()]
    won = defaultdict(list)
    for (season, w) in sorted(weeks, key=lambda k: (k[0], k[1])):
        rows = weeks[(season, w)]; won[max(rows, key=lambda x: x[1])[0]].append(season)
    owners = sorted(set(won) | set(S['sim']['odds']), key=lambda o: (-len(won[o]), -sum(1 for x in won[o] if x == max(weeks)[0]), o))
    mx = max(len(won[o]) for o in owners)
    rows = ''
    for o in owners:
        stubs = ''.join(f'<i class="ck y{y[-2:]}">&rsquo;{y[-2:]}</i>' for y in won[o])
        rows += f'<div class="ck-r">{av(o, 20)}<span class="ck-n">{o}</span><span class="ck-s">{stubs}</span><b class="ck-t">${len(won[o]) * 50}</b></div>'
    css = ('<style>.cks{max-width:560px;margin:0 auto;font-family:Verdana,sans-serif;text-align:left;font-style:normal}.cks *{font-style:normal}'
           '.cks .ck-h{display:flex;justify-content:space-between;align-items:baseline;gap:10px;font-size:10px;letter-spacing:.2em;text-transform:uppercase;color:#b3121b;border-bottom:2px solid #1e1611;padding-bottom:5px;margin-bottom:6px}.cks .ck-h small{color:#5c5a54;letter-spacing:.1em;font-size:9px;text-transform:none;text-align:right}'
           '.ck-r{display:grid;grid-template-columns:30px 70px minmax(0,1fr) 48px;align-items:center;gap:8px;padding:4px 2px;border-bottom:1px solid #1e161118}.ck-r>*{min-width:0}'
           '.ck-n{font-family:Georgia,serif;font-size:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.ck-t{font-size:12px;text-align:right;font-variant-numeric:tabular-nums}'
           '.ck-s{display:flex;gap:3px;height:22px;align-items:center}'
           f'.ck{{display:flex;align-items:center;justify-content:center;height:18px;width:calc(100% / {mx} - 3px);max-width:36px;border-radius:2px;font-size:9px;font-style:normal;font-weight:bold;letter-spacing:.02em;border:1px solid #1e161166;box-shadow:inset 0 0 0 1px #ffffff88,inset 0 -5px 0 #1e16111a}}'
           '.ck.y23{background:#e8e2d2;color:#5c5a54}.ck.y24{background:#cfd9d2;color:#1e3a2b}.ck.y25{background:#d9c9a8;color:#4a3410}.ck.y26{background:#b3121b;color:#fff;border-color:#8a0d14;box-shadow:inset 0 0 0 1px #ffffff55,inset 0 -5px 0 #0000001a}'
           '@media(max-width:480px){.ck-r{grid-template-columns:26px 58px minmax(0,1fr) 40px;gap:5px}.ck-n{font-size:12px}.ck{font-size:8px}}</style>')
    return (css + '<div class="cks"><div class="ck-h"><span>Lifetime earnings, the fifty-dollar rule</span><small>one check per weekly high score, stamped with its season</small></div>' + rows + '</div>'
            + '<p class="cap">Fifty dollars a check. Four checks is the two-hundred-dollar buy-in, which nobody had reached before Week 12 until this year.</p>')


GRAPHICS = {'checks': checks}
