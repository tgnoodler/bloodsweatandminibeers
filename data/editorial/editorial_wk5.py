# Week 5 editorial. Three stories: lead, mid, closer. 'photo' is an owner's first name, a file in build/photos, player:<sleeper id>,
# graphic:<name> (a function in GRAPHICS below, called with gen3's globals), or placeholder:<label>. 'stat' is one number and its label.
# Numbers in the text must not appear elsewhere in the issue. Text is HTML; paragraphs break with </p><p>.
# 'bottom' may also name a graphic; it renders under the story's note.

EDITORIAL = {
    'sub': 'A sober Sunday, a cursed man and a blessed one, and the trade desk nobody will touch',
    'lead': {
        'title': 'Smirnoff Shares Tumble On Reports Of A Sober Sunday In Kansas City',
        'deck': 'Analysts trace the collapse to a fantasy league in Kansas City that Smirnoff lists in its annual report as a key customer.',
        'photo': 'headline-smirnoff-wk5.jpg',
        'text': ("Markets for flavored malt beverages opened in hysteria on Monday after reports that the Blood, Sweat &amp; Mini Beers league had managed to play fantasy football for once. "
                 "Every lineup in the league went through Thursday, Sunday and Monday night without a starter at zero, which had not happened since the Sunday before Halloween in 2024.</p><p>"
                 "It was not for lack of trying. Craig had an Ice on the board until Carnell Tate finally caught one with three minutes and nine seconds left in the fourth, "
                 "and PJ carried Harold Fannin at zero into the final minute before Fannin got on the sheet with fifty-six seconds to play. Five owners started a defense that barely scored, "
                 "and twelve starters in all finished with two points or less, the most near misses in any week since league inception.</p><p>"
                 "Some speculators believe market manipulation is at play. The first time this league went a week without an Ice, there were ten Ices in the following two weeks. Smirnoff declined to comment."),
        'stat': ('30', 'Straight weeks with an Ice, until this one.'),
    },
    'mid': {
        'title': 'John T Is Good And Cursed; Sko Is Bad And Blessed',
        'deck': 'One of them deserves better, and the other keeps catching his opponent on their worst week.',
        'text': ("John T has scored more per week than anyone who has ever played in this league and has never won it, because the man across from him keeps having his best day. "
                 "Ty did it to him in the 2023 final, Pelan in the 2024 final, Will in last year's semifinal, and this year the whole league is taking turns. "
                 "He has had 764 points scored against him this season, the most of any owner.</p><p>"
                 "Sko has scored fewer points than anyone in the league and is .500, because four of the five men he has played had their worst week of the year against him, "
                 "Will's being the lowest score anyone has posted this season. On Monday night he trailed PJ by fifteen with nothing left to play, and Davante Adams got him there. "
                 "He said in August, in the jumpsuit, that it was the last time, and nobody has been able to prove him wrong."),
        'note': ("Editor's Note: The Mini Beer Minute swapped their schedules below, each man's own score against the opponent the other one actually drew. "
                 "John T with Sko's schedule wins every head-to-head game and sits at 7-3. Sko with John T's wins one and sits at 3-7."),
        'bottom': 'graphic:swap',
    },
    'closer': {
        'title': 'Twelve Owners Would Rather Lose The League Than Lose A Trade',
        'photo': 'do-something-wk5.png', 'wide': True,
        'text': ("Nobody in this league trades. There were no trades in 2023, two in 2024 and two in 2025, PJ was in three of them, and that makes him the most active dealer in the league by a margin of two. "
                 "This year there have been a hundred and three roster moves and not one of them involved a second owner. The excuse is always the same, which is that nobody wants to be the guy "
                 "who lost the trade in the chat, and the reality is that of the four trades this league has ever made, only two were meaningfully bad for anybody.</p>"
                 "__CARDS__<p>"
                 "It is not for lack of holes. Will needs a receiver and has two starting running backs sitting on his bench. PJ needs a running back and has three quarterbacks. "
                 "Ethan needs a tight end and has receivers he cannot start. Sko needs a running back and has receivers he cannot start. Ian and Brad both need a quarterback. "
                 "Pelan needs a running back and has two tight ends. Every one of those is a trade somebody else made this week, and what this league has instead is twelve sallies "
                 "waiting for somebody else to make the first move."),
        'note': "Editor's Note: The Mini Beer Minute encourages the league to make the first move, and reminds it that under no circumstances should anyone get fleeced by Ty's overhype on Maserati Marv.",
        'note_photo': 'player:11628',
        'bottom': 'graphic:market',
    },
}
PHOTOS = {}

# ---------------- graphics ----------------

def swap(g):
    """John T and Sko with each other's schedule: every week, his own score against the man the other one actually played."""
    S = g['S']; av = lambda o, sz=22: f'<span class="av o-{g["slug"](o)}" title="{o}" style="width:{sz}px;height:{sz}px"></span>'
    def panel(me, other):
        rows = ''; real = swp = med = 0
        for w in S['weeks']:
            t = w['teams'][me]; o = w['teams'][other]
            ro, rp = t['opp'], t['opp_pts']; so, sp = o['opp'], o['opp_pts']
            if so == me: so, sp = other, o['pts']
            rw = t['pts'] > rp; sw = t['pts'] > sp; real += rw; swp += sw; med += t['median'] == 'W'
            rows += (f'<div class="swr"><span class="swk">Wk {w["week"]}</span><span class="swp">{t["pts"]:.0f}</span>'
                     f'<span class="swo">{av(ro)}<i>{rp:.0f}</i><b class="{"w" if rw else "l"}">{"W" if rw else "L"}</b></span>'
                     f'<span class="swo">{av(so)}<i>{sp:.0f}</i><b class="{"w" if sw else "l"}">{"W" if sw else "L"}</b></span></div>')
        head = f'<div class="swh">{av(me, 34)}<b>{me}</b><small>with {other}&rsquo;s schedule</small></div>'
        cols = f'<div class="swr swc"><span></span><span>His score</span><span>Who he played</span><span>Who {other} played</span></div>'
        foot = (f'<div class="swf"><span></span><span></span><span><b>{real + med}-{10 - real - med}</b><small>real record</small></span>'
                f'<span><b class="{"w" if swp > real else "l"}">{swp + med}-{10 - swp - med}</b><small>with the swap</small></span></div>')
        return f'<div class="swb">{head}{cols}{rows}{foot}</div>'
    return ('<div class="swap">' + panel('John T', 'Sko') + panel('Sko', 'John T') + '</div>'
            '<p class="cap">Head to head only; the median game is the same either way.</p>'
            '<style>.swap{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:10px}.swb{border:1px solid #1e161133;border-radius:6px;overflow:hidden;background:#fffdf7}'
            '.swh{display:flex;align-items:center;gap:8px;padding:8px 10px;background:#1e1611;color:#f6f2e8}.swh b{font-family:Georgia,serif;font-size:15px}.swh small{color:#c9c2b2;font-size:11px;margin-left:auto;text-align:right}'
            '.swr{display:grid;grid-template-columns:36px 40px 1fr 1fr;gap:4px;align-items:center;padding:5px 8px;border-top:1px solid #1e161122;font-size:12px}.swr.swc{font-family:Verdana,sans-serif;font-size:7px;letter-spacing:.1em;text-transform:uppercase;color:#5c5a54;border-top:0;padding-top:7px}'
            '.swk{color:#5c5a54;font-size:10.5px}.swp{font-family:Courier New,monospace;font-weight:bold}.swo{display:flex;align-items:center;gap:5px}.swo i{font-style:normal;font-family:Courier New,monospace;font-size:11px;color:#5c5a54}'
            '.swo b,.swf b{font-family:Georgia,serif;font-weight:bold}.swo b{margin-left:auto;width:18px;height:18px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-size:11px;color:#fff}.swo b.w{background:#145A3A}.swo b.l{background:#b3121b}'
            '.swf{display:grid;grid-template-columns:36px 40px 1fr 1fr;gap:4px;padding:8px;border-top:2px solid #1e1611;align-items:end}.swf span{display:flex;flex-direction:column}.swf b{font-size:20px;line-height:1}.swf b.w{color:#145A3A}.swf b.l{color:#b3121b}.swf small{font-family:Verdana,sans-serif;font-size:7px;letter-spacing:.1em;text-transform:uppercase;color:#5c5a54;margin-top:3px}'
            '@media(max-width:600px){.swap{grid-template-columns:1fr}}</style>')

# most traded players across Yahoo leagues (the Buzz Index, trades column, last day), top three at each position, with headshots
def traded(g):
    import json, os, re
    data = json.load(open(os.path.join(g['ROOT'], 'data', 'yahoo_trades_wk6_bypos.json')))
    P = json.load(open(os.path.join(g['ROOT'], 'data', 'players.json')))
    norm = lambda n: re.sub(r'\s+(Jr\.|Sr\.|II|III)$', '', n).strip().lower()
    byname = {}
    for pid, pl in P.items():
        if pl.get('full_name') and pl.get('position') in ('QB', 'RB', 'WR', 'TE'): byname.setdefault(norm(pl['full_name']), pid)
    boxes = ''
    for pos in ('QB', 'RB', 'WR', 'TE'):
        rows = ''
        for r in data.get(pos, [])[:3]:
            pid = byname.get(norm(r['player']))
            face = g['hs'](pid, pos, 44) if pid else ''
            rows += f'<div class="mtr">{face}<b>{r["player"]}</b></div>'
        boxes += f'<div class="mtb"><div class="mtp">{pos}</div>{rows}</div>'
    return '<div class="mt"><div class="mth"><span>Most traded in other leagues this week</span></div><div class="mtg">' + boxes + '</div></div>'

def market(g):
    return ('<div class="xch"><div class="xh"><span>Blood, Sweat &amp; Mini Beers Commodities Exchange</span><span class="xd">Week 6 session</span></div>' + traded(g) + '</div>'
            '<style>.xch{margin-top:10px;max-width:100%;min-width:0;border:2px solid #1e1611;border-radius:6px;overflow:hidden;background:#f6f2e8}.xh{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:7px 10px;background:#1e1611;color:#f6f2e8;font-family:Verdana,sans-serif;font-size:9px;letter-spacing:.18em;text-transform:uppercase}.xh .xd{color:#c9c2b2;letter-spacing:.1em}'
            '.mt{background:#f6f2e8}.mth{display:flex;justify-content:space-between;padding:7px 10px 4px;font-family:Verdana,sans-serif;font-size:8px;letter-spacing:.16em;text-transform:uppercase;color:#5c5a54}'
            '.mtg{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;padding:0 10px 10px}.mtb{border:1px solid #1e161133;border-radius:6px;background:#fffdf7;overflow:hidden}.mtp{font-family:Georgia,serif;font-weight:bold;font-size:15px;text-align:center;padding:5px 0;background:#1e1611;color:#f6f2e8}'
            '.mtr{display:flex;align-items:center;gap:8px;padding:6px 8px;border-top:1px solid #1e161122;font-size:12.5px;line-height:1.2}.mtr .hs{flex:none;border-radius:50%;object-fit:cover;object-position:top;background:#fff;border:1px solid #1e161133}.mtr b{font-weight:bold}'
            '@media(max-width:600px){.mtg{grid-template-columns:1fr 1fr}}</style>')

TRADES = [
    ('Sep 2024', 'PJ', 'Malik Nabers', 'B', 'John T', 'David Montgomery, Najee Harris', 'A-'),
    ('Oct 2024', 'PJ', 'Jaylen Waddle', 'B-', 'Sko', 'Zack Moss', 'F'),
    ('Sep 2025', 'Tanner', 'Quinshon Judkins', 'B+', 'PJ', 'Ricky Pearsall', 'D'),
    ('Sep 2025', 'Brad', 'Xavier Worthy, Cam Skattebo, Chris Olave', 'A', 'Ty', 'Jonathan Taylor, Darnell Mooney', 'B-'),
]
def _side(o, got, grade):
    cls = 'good' if grade[0] in 'AB' else 'bad'
    return (f'<div class="side"><span class="av o-{o.lower().replace(" ", "-")}" style="width:52px;height:52px"></span><b>{o}</b><i>got {got}</i>'
            f'<span class="tgrade {cls}">{grade}</span></div>')
CARDS = ('<div class="tcards">' + ''.join(f'<div class="tcard"><div class="td">{d}</div>{_side(a, ag, agr)}<span class="vs">&harr;</span>{_side(b, bg, bgr)}</div>'
         for d, a, ag, agr, b, bg, bgr in TRADES) + '</div>'
         '<p class="cap">Every trade in league history. Grades on what the players scored for their new owner the rest of that season. 2023: none. 2026: none.</p>'
         '<style>.tcards{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:12px 0 2px}.tcard{position:relative;border:1px solid #1e161133;border-radius:8px;padding:22px 8px 14px;display:flex;align-items:flex-start;justify-content:space-between;gap:4px;background:#ffffff55;overflow:visible}'
         '.tcard .td{position:absolute;top:5px;left:0;right:0;text-align:center;font-family:Verdana,sans-serif;font-size:8px;letter-spacing:.16em;text-transform:uppercase;color:#5c5a54}'
         '.tcard .side{flex:1;display:flex;flex-direction:column;align-items:center;text-align:center;gap:3px;min-width:0}.tcard .side b{font-size:13px}.tcard .side i{font-size:11px;color:#5c5a54;font-style:normal;line-height:1.3}'
         '.tcard .vs{align-self:center;color:#5c5a54;font-size:16px}.tcard .tgrade{display:inline-block;font-family:Georgia,serif;font-style:normal;font-weight:bold;font-size:20px;line-height:1.1;margin-top:6px;border:2px solid currentColor;border-radius:4px;padding:3px 9px 2px}'
         '.tcard .tgrade.good{color:#145A3A}.tcard .tgrade.bad{color:#b3121b}@media(max-width:520px){.tcards{grid-template-columns:1fr}}</style>')
EDITORIAL['closer']['text'] = EDITORIAL['closer']['text'].replace('__CARDS__', CARDS)

GRAPHICS = {'swap': swap, 'market': market}
