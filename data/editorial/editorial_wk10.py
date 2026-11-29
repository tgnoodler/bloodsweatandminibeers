# Week 10 editorial, Issue 011. Four stories: lead, mid, closer and a special edition for the trade deadline.
# 'photo' is an owner's first name, a file in build/photos, player:<id>, chart:<owners>, graphic:<name>, or placeholder:<label>.
# Text is HTML; paragraphs break with </p><p>.
# Forms: the lead is a business-wire story about Smirnoff Ice Rewards (an article, not an email), the mid is ESPN's Bubble Watch (part two), the closer is a
# Dateline segment in Josh Mankiewicz's voice, the special is a local news story about a National Bib Service warning (an article, not a bulletin). No stat pills: every number is drawn.
import os as _os, re as _re

EDITORIAL = {
    'sub': 'Sko sets a record nobody wanted, three owners are told to take shelter before Thursday, the bubble gets a part two, and Dateline looks into Hayden.',
    'lead': {
        'title': 'Smirnoff Ice Rewards Names Sko Its First Platinum Member After A Record Seventh Redemption',
        'deck': "Five categories punched, one to go, and the company says the sixth one's free.",
        'short': 'Sko sets the Ice record',
        'photo': 'rewards-sko-wk10.jpg', 'fallback': 'placeholder:Rewards email banner, Sko',
        'text': ("Smirnoff Ice Rewards announced Sunday that Sko has become the first member in the program's history to reach seven redemptions in a single season, a mark he set "
                 "with four weeks still to play. The old record of six was shared by four members, Sko among them, and he had matched it by Week 8.</p><p>"
                 "\"We could not be prouder,\" a spokesperson said in a statement. \"Members like Sko are the reason this program exists.\"</p><p>"
                 "The record-setting redemption was credited to Omar Cooper Jr., who was hurt on his first snap and did not return, and who had already earned Sko one earlier this month. "
                 "The company said it is grateful to both men for their loyalty.</p><p>"
                 "Sko's card is also the first with five categories punched. He has redeemed at quarterback, running back, receiver, tight end and defense, and no member had filled more "
                 "than four in a season. Only kicker remains, and the company declined to say when that might come, noting that his kicker, Brandon Aubrey, scored eleven on Sunday.</p><p>"
                 "The announcement did not mention that Sko lost to Ethan the same afternoon, his fourth loss in a row, or that he now sits two games ahead of Craig with the fewest points "
                 "in the league. On lifetime redemptions he trails only Pelan, by one.</p><p>"
                 "Asked about the program's terms, which require the last-place finisher to caddie the annual outing in a personalized jumpsuit, the spokesperson confirmed that Sko met "
                 "that requirement last summer and that no member has met it twice."),
        'bottom': 'graphic:punchcard',
    },
    'mid': {
        'title': 'Bubble Watch: Four Teams At 10-10, One At 9-11, Three Spots',
        'deck': 'Sunday moved Ty and PJ more than twenty points apiece, in opposite directions.',
        'short': 'Bubble Watch, part two',
        'wide': True,
        'text': None,   # built below from the boards
    },
    'closer': {
        'title': 'Dateline: The Man Who Kept Winning',
        'deck': 'He had the eleventh-most points in the league and a three-game winning streak. Investigators wanted to know how.',
        'short': 'Dateline: Hayden',
        'wide': True,
        'text': ("On paper, there was nothing remarkable about Hayden. He had as many wins as losses. He kept to himself. In ten weeks he had not put in a single waiver claim, "
                 "which in this league is about as quiet as a man can live.</p><p>"
                 "But the people who looked at the numbers noticed something. Hayden had the eleventh-most points of the twelve owners, and he kept winning anyway. Four of his five "
                 "head-to-head wins had come against an opponent having one of the three worst weeks on the board. That's either very good luck or a pattern, and in this business "
                 "you learn to ask which.</p><p>"
                 "Then came Sunday. Hayden started a receiver who played twenty-one snaps and was never thrown the ball. He left Mark Andrews, and sixteen points, on the bench. "
                 "He scored 114.26, ninth in the league, short of the median. By any reasonable measure he should have lost.</p><p>"
                 "He didn't. And to understand why, you have to go back to Tuesday morning, and to a man named Ty.</p><p>"
                 "Ty had the Detroit defense on his roster. At 6:23 that morning he let it go, to make room for a running back he paid ten dollars for and never started. Five days "
                 "later Detroit scored twelve points for nobody. Pittsburgh, the defense Ty kept, gave up thirty-eight. It was Ty's first Ice of the year, and he lost by 4.88.</p><p>"
                 "Hayden has now won three in a row. The simulator watched all of it and lowered his playoff odds anyway, which tells you what the simulator thinks. Next up is Will, "
                 "a man Hayden has never beaten.</p><p>"
                 "We reached out to Hayden for comment. His phone, like his waiver budget, appears not to be in use."),
        'bottom': 'graphic:casefile',
    },
    'special': {
        'label': 'Special Edition',
        'title': 'National Bib Service Issues Warning For Craig, Sko And Will; Residents Told To Make A Trade Before Thursday',
        'deck': 'The league has made five trades in four years. Forecasters are asking for five by kickoff.',
        'short': 'Bib Warning: trade by Thursday',
        'wide': True,
        'text': None,   # built below: the bulletin
        'note': ("<b>Editor's Note:</b> The Mini Beer Minute went back to the tree. In their first week, the players Brad received started for 47.6 points, most of them from "
                 "Chuba Hubbard, and the players Craig received started for 18.0, with Jalen Coker targeted four times without a catch. Brad lost anyway, to PJ, with Drew Lock at "
                 "quarterback. Craig, who said the plan was to pass Ethan or Sko, lost by 34 while Ethan won."),
        'bottom': 'graphic:warnboard',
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
exec(_w8[_w8.index('BW_CSS = '):_w8.index('BANDS = ')])   # the Bubble Watch card and board styles from Issue 009, unchanged

# ---------------- LEAD: the rewards email ----------------
def lead_text():
    box = ('font-family:Verdana,sans-serif;font-style:normal;font-size:12px;line-height:1.5;text-align:left;max-width:520px;margin:0 auto 12px;border:1px solid #1e161133;'
           'border-radius:10px;overflow:hidden;background:#fffdf7;box-shadow:0 8px 18px #1e161122')
    hd = 'background:#f1ece0;border-bottom:1px solid #1e161122;padding:9px 14px;font-size:11px;color:#5c5a54'
    h = 'display:block;font-size:9px;letter-spacing:.2em;text-transform:uppercase;color:#b3121b;margin:14px 0 3px;font-weight:bold'
    return ('</p><div style="' + box + '"><div style="' + hd + '"><div><b style="color:#1e1611">From:</b> Smirnoff Ice Rewards</div>'
            '<div><b style="color:#1e1611">Subject:</b> You did it! A message about your record-setting season</div></div>'
            '<div style="padding:12px 16px 14px;color:#1e1611">'
            '<div>Dear Sko,</div>'
            '<div style="margin-top:8px">We\'re writing to congratulate you on your seventh redemption of the season, which you completed on Sunday and which is the most by any '
            'member in a single year since the program began. The previous high of six was shared by four members, including you, and you matched it in Week 8 with plenty of season left.</div>'
            '<span style="' + h + '">Your latest activity</span>'
            '<div>Sunday\'s redemption was credited to Omar Cooper Jr., who was hurt on his first snap and did not return. Our records show Mr. Cooper also earned you a redemption '
            'earlier this month, and we thank you both for your loyalty.</div>'
            '<span style="' + h + '">Your punch card</span>'
            '<div>You have now redeemed at quarterback, running back, receiver, tight end and defense. No member had ever filled more than four categories in a season. Only kicker '
            'remains, and your kicker, Brandon Aubrey, scored eleven on Sunday, so we can\'t say when that punch will come. The sixth one\'s free.</div>'
            '<span style="' + h + '">Your account summary</span>'
            '<div>You lost to Ethan on Sunday, your fourth loss in a row. You are two games ahead of Craig and have the fewest points in the league. On lifetime redemptions you '
            'trail only Pelan, by one.</div>'
            '<div style="margin-top:10px">Thank you for being a valued member.</div>'
            '<div style="margin-top:12px;padding-top:8px;border-top:1px solid #1e161122;font-size:9px;line-height:1.45;color:#5c5a54"><i style="font-style:italic">Terms and conditions: '
            'Members finishing in last place are required to caddie at the annual golf outing in a personalized jumpsuit. Our records show you fulfilled this requirement last summer. '
            'No member has fulfilled it twice.</i></div></div></div><p style="display:none">')

# ---------------- MID: Bubble Watch, part two ----------------
BANDS = {'lock': ['Tanner'], 'in': ['Ian', 'Brad'], 'work': ['Pelan', 'John T', 'PJ'], 'bubble': ['Ty', 'Hayden'], 'help': ['Ethan', 'Will'], 'long': ['Sko', 'Craig']}
SEED = {o: i + 1 for i, o in enumerate(sum(BANDS.values(), []))}
TAG = {'lock': ('Lock', '#145A3A'), 'in': ('Should be in', '#2f6f4e'), 'work': ('Work to do', '#b3121b'), 'bubble': ('Bubble', '#b3121b'), 'help': ('Needs help', '#7a6a50'), 'long': ('Long shot', '#9a8f7a')}
LASTWEEK = {'Tanner': 100, 'Ian': 98, 'Brad': 89, 'Pelan': 66, 'John T': 47, 'PJ': 31, 'Hayden': 37, 'Ty': 71, 'Ethan': 13, 'Will': 33, 'Sko': 9, 'Craig': 5}   # playoff odds after Week 9

def bw_card(o, key):
    import __main__ as M
    S = M.S; st = {r['owner']: r for r in S['standings']}; odds = S['sim']['odds']
    mx = max(r['pf'] for r in st.values()); mn = min(r['pf'] for r in st.values())
    r = st[o]; seed = SEED[o]; inside = seed <= 6; tag, col = TAG[key]
    w = 18 + 82 * (r['pf'] - mn) / (mx - mn)
    po = odds[o]['playoff']   # already a percentage
    return (f'<div class="bw-c{"" if inside else " dim"}" style="--c:{col}"><span class="tag">{tag}</span>{f"<span class=wm>{seed}</span>" if inside else ""}{M.av(o, 34)}<span class="nm">{o}</span>'
            f'<span class="rec">{r["w"]}-{r["l"]}</span><div class="ln"><span>Last week<b>{LASTWEEK[o]}%</b></span><span>Playoffs<b>{("&lt;1" if 0 < po < 1 else format(po, ".0f"))}%</b></span></div><div class="bar"><i style="width:{w:.0f}%"></i></div></div>')

def bw_band(key):
    out = '<div class="bw">'
    if key == 'bubble': out += '<div class="bw-cut"><span>the cut</span></div>'
    n = len(BANDS[key]); cols = f' style="grid-template-columns:repeat({n},minmax(0,1fr));max-width:{n * 190}px;margin:0 auto"' if n < 3 else ''
    return out + f'<div class="bw-cs"{cols}>' + ''.join(bw_card(o, key) for o in BANDS[key]) + '</div></div>'

def bw_games():
    import __main__ as M
    games = [('Tanner', 'Pelan', 'one win locks it'), ('Ian', 'PJ', 'a spot on the line'), ('Ethan', 'John T', 'a spot on the line'), ('Craig', 'Ty', 'Ty cannot lose this'), ('Will', 'Hayden', 'never beaten him')]
    return '<div class="bw"><div class="bw-cs">' + ''.join(
        f'<div class="bw-g"><span class="bw-gw">Sunday</span><div class="bw-gf">{M.av(a, 34)}<span class="bw-vs">VS</span>{M.av(b, 34)}</div><div class="bw-gn">{a} &middot; {b}</div><span class="bw-gs">{sub}</span></div>'
        for a, b, sub in games) + '</div></div>'

def mid_text():
    return (BW_CSS + '<b>Lock.</b> Tanner. One more win of either kind, a head-to-head or a median, makes it official, because Pelan still has to play both PJ and John T and the '
            'three of them can\'t all win out.</p>' + bw_band('lock') +
            '<p><b>Should be in.</b> Ian and Brad, both better than nine in ten.</p>' + bw_band('in') +
            '<p><b>Work to do.</b> Pelan, John T and PJ, who was 5-9 three weeks ago. All three are 10-10, and Pelan plays the other two before the season ends, after he plays '
            'Tanner on Sunday.</p>' + bw_band('work') +
            '<p><b>Bubble.</b> Ty, down more than twenty points after a loss covered elsewhere in this issue. He trails John T by less than half a point on the season, and points '
            'are the tiebreaker. Hayden has the same record as the three above him and would lose a tiebreaker to any of them.</p>' + bw_band('bubble') +
            '<p><b>Needs help.</b> Ethan, and Will, who was a one-in-three shot before his quarterback went down.</p>' + bw_band('help') +
            '<p><b>Long shot.</b> Sko and Craig, neither one eliminated and neither one thinking about the playoffs. Their race is the other one, and it has its own bulletin in this issue.</p>' + bw_band('long') +
            '<p><b>Games that matter Sunday.</b> Five of the six on the schedule have a playoff spot riding on them.</p>' + bw_games() +
            '<p class="cap" style="text-align:left">Six teams make the playoffs. Ties go to points, then head to head; the bar on each card is points scored. Odds from the season simulation.')
EDITORIAL['mid']['text'] = _Lazy(mid_text)

# ---------------- CLOSER: the title card runs the full column, above the story ----------------
_closer_body = EDITORIAL['closer']['text']
def closer_text():
    import __main__ as M
    return ('</p><figure style="margin:0 0 12px"><img src="' + M.photo('dateline-hayden-wk10.jpg') + '" style="width:100%;border-radius:6px;border:1px solid #BFD9E544;display:block"></figure><p>' + _closer_body)
EDITORIAL['closer']['text'] = _Lazy(closer_text)

# ---------------- SPECIAL: the weather bulletin ----------------
def special_text():
    import __main__ as M
    frame = ('<figure style="margin:0 0 12px"><img src="' + M.photo('warning-bib-wk10.jpg') + '" style="width:100%;border-radius:6px;border:1px solid #BFD9E544;display:block">'
             '<figcaption class="tiny dim" style="margin-top:4px">WBRK 5, live from the weather desk.</figcaption></figure>')
    return (frame +
            'The National Bib Service issued a Bib Warning Tuesday evening for Craig, Sko and Will, and said it will stay in effect until the trade window closes at kickoff Thursday '
            'night. Forecasters said conditions have worsened rapidly for Craig since Sunday and that one of the three is likely to spend a day next summer in a jumpsuit, carrying '
            'another man\'s clubs.</p><p>'
            'Residents in the warned area were told to make a trade now. The service identified five, each one player for one player, and noted that four of the seven owners involved '
            'have never made a trade.</p><p>'
            'Craig was advised to get Dak Prescott from Pelan for Jakobi Meyers. His quarterback is on a bye and has been the weakest starter in his lineup, and he is carrying six '
            'receivers. Pelan owns two quarterbacks in a league that starts one, has started the wrong one, and is down to Tank Dell as his third receiver. Forecasters put the swap at '
            'about ten points for Craig on Sunday alone.</p><p>'
            'Will was given two. The first is Bryce Young from Ethan for Braelon Allen, since Will\'s quarterback left Sunday\'s game after ten snaps and there isn\'t another one on his '
            'roster, while Young has sat all year behind Jayden Daniels on a team with exactly two running backs. The second is Rome Odunze from Ty for Tyler Warren. Will has been '
            'starting two tight ends because he owns three receivers, and Ty owns six receivers and one tight end, who is on a bye.</p><p>'
            'Sko was also given two. Tyler Shough, Joe Burrow\'s backup, would come from Hayden for Kenny Gainwell and replace the fourteen points a week Sko has been getting from '
            'Aaron Rodgers, and Hayden has one running back hurt and Derrick Henry\'s bye still to come. Juwan Johnson would come from Ethan for Khalil Shakir, because Sko\'s only '
            'tight end is on a bye and Ethan has three.</p><p>'
            'No action was recommended for Tanner. A forecaster said the service called around and nobody picked up.</p><p>'
            '"Do not wait until Thursday," the service said. "This is a dangerous situation."')
EDITORIAL['special']['text'] = _Lazy(special_text)

# ---------------- GRAPHICS ----------------
def punchcard(G):
    S = G['S']; av = G['av']
    got = {}
    for wk in S['weeks']:
        for i in wk['ices']:
            if i['owner'] == 'Sko': got.setdefault(i['pos'], []).append((i['player'].replace(' Jr.', '').replace(' Sr.', ''), wk['week']))
    cells = ''
    for pos in ('QB', 'RB', 'WR', 'TE', 'K', 'DEF'):
        hit = got.get(pos)
        if hit:
            who = '<br>'.join(f'{n.split(" ")[-1] if pos != "DEF" else n} W{w}' for n, w in hit)
            cells += f'<div class="pc-c on"><span class="pc-h"><i></i></span><b>{pos}</b><span class="pc-w">{who}</span></div>'
        else:
            cells += f'<div class="pc-c"><span class="pc-h"></span><b>{pos}</b><span class="pc-w">open</span></div>'
    n = sum(len(v) for v in got.values())
    return ('<style>.pc{max-width:460px;margin:14px auto 4px;font-family:Verdana,sans-serif;font-style:normal;border-radius:14px;background:linear-gradient(160deg,#fffdf7,#efe7d2);border:2px solid #1e1611;'
            'box-shadow:0 10px 22px #1e161133;padding:12px 14px 12px;color:#1e1611;transform:rotate(-1.2deg);position:relative}'
            '.pc-t{display:flex;justify-content:space-between;align-items:center;gap:10px;border-bottom:2px solid #1e1611;padding-bottom:8px}.pc-t b{font-family:Georgia,serif;font-size:19px;line-height:1.05}'
            '.pc-t small{display:block;font-size:8px;letter-spacing:.24em;text-transform:uppercase;color:#b3121b;margin-bottom:2px}.pc-t .av{border:3px solid #b3121b!important;flex:none}'
            '.pc-g{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:6px;margin:12px 0 8px}.pc-c{text-align:center;min-width:0}.pc-c b{display:block;font-size:11px;letter-spacing:.08em;margin-top:5px}'
            '.pc-h{display:block;width:100%;max-width:46px;aspect-ratio:1;margin:0 auto;border-radius:50%;border:2px dashed #1e161166;position:relative;background:#fff}'
            '.pc-c.on .pc-h{border:2px solid #1e1611;background:#1e1611}.pc-c.on .pc-h i{position:absolute;inset:22%;border-radius:50%;background:#f3efe4;box-shadow:inset 0 2px 4px #0006}'
            '.pc-w{display:block;font-size:7.5px;line-height:1.35;color:#5c5a54;margin-top:3px;letter-spacing:.02em}.pc-c:not(.on) .pc-w{color:#b3121b;font-weight:bold;letter-spacing:.14em;text-transform:uppercase}'
            '.pc-f{display:flex;justify-content:space-between;align-items:baseline;border-top:1px dashed #1e161155;padding-top:7px;font-size:9px;letter-spacing:.12em;text-transform:uppercase;color:#5c5a54}'
            '.pc-f b{font-family:Georgia,serif;font-size:15px;letter-spacing:0;text-transform:none;color:#b3121b;font-style:italic}'
            '@media(max-width:480px){.pc{padding:10px 9px}.pc-g{gap:3px}.pc-w{font-size:6.5px}.pc-t b{font-size:16px}}</style>'
            f'<div class="pc"><div class="pc-t"><div><small>Smirnoff Ice Rewards &middot; 2026 member card</small><b>Sko</b></div>{av("Sko", 46)}</div>'
            f'<div class="pc-g">{cells}</div><div class="pc-f"><span>{n} redemptions &middot; record</span><b>Sixth one\'s free</b></div></div>')

WARN = [('Craig', 'Dak Prescott', 'Pelan', 'Jakobi Meyers', 4.3, 'A', 'A'), ('Will', 'Bryce Young', 'Ethan', 'Braelon Allen', 3.1, 'A', 'B'), ('Will', 'Rome Odunze', 'Ty', 'Tyler Warren', 1.8, 'A', 'A'),
        ('Sko', 'Tyler Shough', 'Hayden', 'Kenny Gainwell', 2.7, 'A', 'B'), ('Sko', 'Juwan Johnson', 'Ethan', 'Khalil Shakir', 2.6, 'A', 'B')]
def warnboard(G):
    av = G['av']; odds = G['S']['sim']['odds']
    zone = ''.join(f'<div class="wb-z">{av(o, 40)}<b>{o}</b><span>{odds[o]["bib"]:.0f}%</span></div>' for o in ('Craig', 'Sko', 'Will'))
    rows = ''.join(f'<div class="wb-r"><span class="wb-a">{av(a, 22)}<span><b>{a}</b> gets {x}<i>{ga}</i></span></span><span class="wb-x">&#8644;</span>'
                   f'<span class="wb-a">{av(b, 22)}<span><b>{b}</b> gets {y}<i>{gb}</i></span></span><span class="wb-c">&minus;{cut:.1f}</span></div>' for a, x, b, y, cut, ga, gb in WARN)
    return ('<style>.wb{max-width:560px;margin:12px auto 4px;font-family:Verdana,sans-serif;font-style:normal;border:1px solid #1e161133;border-radius:10px;overflow:hidden;background:#fffdf7;box-shadow:0 8px 18px #1e161122;color:#1e1611;text-align:left}'
            '.wb-h{background:#b3121b;color:#fff;padding:7px 12px 6px;display:flex;justify-content:space-between;align-items:baseline;gap:8px}.wb-h b{font-family:Georgia,serif;font-size:17px}.wb-h span{font-size:8px;letter-spacing:.22em;text-transform:uppercase;opacity:.9}'
            '.wb-zs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;padding:12px;background:repeating-linear-gradient(135deg,#b3121b14 0 10px,#b3121b05 10px 20px);border-bottom:2px dashed #b3121b}'
            '.wb-z{text-align:center}.wb-z .av{border:3px solid #b3121b!important;box-shadow:0 0 0 2px #fffdf7}.wb-z b{display:block;font-family:Georgia,serif;font-size:14px;margin-top:4px}.wb-z span{display:block;font-size:18px;font-weight:bold;color:#b3121b;font-variant-numeric:tabular-nums}'
            '.wb-k{font-size:8px;letter-spacing:.2em;text-transform:uppercase;color:#5c5a54;padding:8px 12px 2px;display:flex;justify-content:space-between}'
            '.wb-r{display:grid;grid-template-columns:minmax(0,1fr) 16px minmax(0,1fr) 44px;gap:6px;align-items:center;padding:7px 12px;border-top:1px solid #1e161118;font-size:11px}'
            '.wb-a{display:flex;align-items:center;gap:6px;min-width:0}.wb-a>span{min-width:0;line-height:1.3}.wb-a b{font-family:Georgia,serif}.wb-a i{font-style:normal;font-weight:bold;color:#b3121b;border:1.5px solid #b3121b;border-radius:3px;font-size:9px;padding:0 3px;margin-left:5px;display:inline-block;transform:rotate(-6deg)}'
            '.wb-x{text-align:center;color:#5c5a54}.wb-c{text-align:right;font-weight:bold;color:#145A3A;font-variant-numeric:tabular-nums}'
            '.wb-f{font-size:9px;color:#5c5a54;padding:8px 12px 10px;border-top:1px solid #1e161118}'
            '@media(max-width:480px){.wb-r{grid-template-columns:minmax(0,1fr) 12px minmax(0,1fr) 36px;font-size:9.5px;padding:6px 8px;gap:4px}.wb-a .av{display:none}}</style>'
            '<div class="wb"><div class="wb-h"><b>Bib Warning</b><span>Until kickoff Thursday</span></div>'
            f'<div class="wb-zs">{zone}</div><div class="wb-k"><span>Recommended action</span><span>Bib odds</span></div>{rows}'
            '<div class="wb-f">The percentage under each owner is his chance of finishing last. The green number is how many points each trade takes off it for the owner named first, '
            'by the GM desk\'s simulation. Grades are the desk\'s, one for each side.</div></div>')

def casefile(G):
    S = G['S']; av = G['av']; rows = ''; n = 0
    for wk in S['weeks']:
        t = wk['teams']['Hayden']
        if t['h2h'] != 'W': continue
        n += 1; opp = t['opp']; rk = wk['teams'][opp]['rank']
        rows += (f'<div class="cf-r"><span class="cf-e">Exhibit {chr(64 + n)}<i>Week {wk["week"]}</i></span><span class="cf-n">{av(opp, 20)}<span>beat <b>{opp}</b></span></span>'
                 f'<span class="cf-s">{t["pts"]:.1f}&ndash;{t["opp_pts"]:.1f}</span><span class="cf-k{" hot" if rk >= 10 else ""}">{rk}{"th" if rk > 3 else ("st", "nd", "rd")[rk - 1]} of 12</span></div>')
    return ('<style>.cf{max-width:500px;margin:12px auto 4px;font-family:Verdana,sans-serif;font-style:normal;background:#e9d9ad;border:1px solid #1e161144;border-radius:4px 12px 4px 4px;box-shadow:0 8px 18px #1e161133;color:#1e1611;overflow:hidden;text-align:left}'
            '.cf-h{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:9px 12px 8px;border-bottom:2px solid #1e1611}.cf-h b{font-family:"Courier New",monospace;font-size:15px;letter-spacing:.06em;text-transform:uppercase}'
            '.cf-h small{display:block;font-family:"Courier New",monospace;font-size:9px;color:#5c5a54}.cf-st{font-family:Georgia,serif;font-weight:bold;font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:#b3121b;border:2px solid #b3121b;border-radius:3px;padding:3px 7px;transform:rotate(5deg);flex:none}'
            '.cf-k0{display:grid;grid-template-columns:86px minmax(0,1fr) 92px 72px;gap:6px;padding:6px 12px 2px;font-size:7.5px;letter-spacing:.18em;text-transform:uppercase;color:#5c5a54}.cf-k0 span:nth-child(n+3){text-align:right}'
            '.cf-r{display:grid;grid-template-columns:86px minmax(0,1fr) 92px 72px;gap:6px;align-items:center;padding:7px 12px;border-top:1px dashed #1e161144;font-size:11px;background:#f6ecd0}'
            '.cf-e{font-family:"Courier New",monospace;font-weight:bold;font-size:10px}.cf-e i{display:block;font-style:normal;font-weight:normal;color:#5c5a54}.cf-n{display:flex;align-items:center;gap:6px;font-family:Georgia,serif;min-width:0}'
            '.cf-s{text-align:right;font-variant-numeric:tabular-nums;color:#5c5a54}.cf-k{text-align:right;font-weight:bold;font-variant-numeric:tabular-nums}.cf-k.hot{color:#b3121b}'
            '.cf-f{font-size:9px;color:#5c5a54;padding:8px 12px 10px;border-top:1px solid #1e161133}'
            '@media(max-width:480px){.cf-r,.cf-k0{grid-template-columns:62px minmax(0,1fr) 74px 58px;font-size:9.5px;padding-left:8px;padding-right:8px;gap:4px}.cf-n .av{display:none}}</style>'
            f'<div class="cf"><div class="cf-h"><div><b>Case file: Hayden</b><small>Head-to-head wins, 2026 season</small></div><span class="cf-st">Unexplained</span></div>'
            '<div class="cf-k0"><span>Evidence</span><span>Result</span><span>Score</span><span>Opponent\'s week</span></div>' + rows +
            '<div class="cf-f">Opponent\'s week is where his score ranked among the twelve that week. Red is a bottom-three score.</div></div>')

GRAPHICS = {'punchcard': punchcard, 'warnboard': warnboard, 'casefile': casefile}

PHOTOS = {('Ty', 'PIT'): 'ice-ty-wk10.jpg'}   # real Ice photos from the chat go here: Ty (PIT DEF), Hayden (Robinson), Sko (Cooper). None posted means no photo.
