"""The Rule Book: site/rules.html, a House Rules sign in the bar skin.

League settings (lineup, scoring, auction, waivers, trades, playoffs) are read from Sleeper so the page can't drift
from what the app enforces; the last good copy is kept in data/league.json for offline builds.
House rules Sleeper doesn't know about (the Ice, the jacket, the caddie) are written out in HOUSE below.
"""
import json, os, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAGUE = '1388943652427943936'
CACHE = os.path.join(ROOT, 'data', 'league.json')


def league():
    try:
        L = json.load(urllib.request.urlopen(f'https://api.sleeper.app/v1/league/{LEAGUE}', timeout=15))
        D = json.load(urllib.request.urlopen(f'https://api.sleeper.app/v1/draft/{L["draft_id"]}', timeout=15))
        L['_draft'] = D.get('settings', {})
        json.dump(L, open(CACHE, 'w'))
        return L
    except Exception:
        return json.load(open(CACHE))


L = league(); ST = L['settings']; SC = L['scoring_settings']; DR = L['_draft']
POS = L['roster_positions']


def n(v):
    v = float(v); return f'{v:g}'


def per(v):
    """0.04 a yard reads better as 1 point every 25 yards."""
    return f'1 point every {round(1 / float(v)):g} yards'


def rules(items): return '<ol class="rl">' + ''.join(f'<li>{x}</li>' for x in items) + '</ol>'
def table(rows): return '<table class="sc">' + ''.join(f'<tr><td>{a}</td><td>{b}</td></tr>' for a, b in rows) + '</table>'
def sec(num, title, body): return f'<section><h2><i>{num}</i>{title}</h2>{body}</section>'


count = {p: POS.count(p) for p in ('QB', 'RB', 'WR', 'TE', 'FLEX', 'K', 'DEF', 'BN')}
last_reg = ST['playoff_week_start'] - 1
byes = {6: 'The top two seeds get a bye in the first round.', 4: ''}.get(ST['playoff_teams'], '')

HOUSE = rules([
    'Any starter who finishes the week at zero or below earns his owner an Ice.',
    'Kickers and defenses count.',
    'The owner drinks a Smirnoff Ice and posts a photo or video as proof.',
    'He has one week from that player\'s kickoff to do it. After that he owes a penalty Ice on top of the first one, and the clock starts over.',
    'Miss that week and it doubles: four Ices, one more week.',
    'Miss that one and the league votes on whether he stays in it.',
    'Bench players can\'t Ice you.',
])
STAKES = rules([
    'The buy-in is $200.',
    'The weekly high score is worth $50, paid to whoever puts up the most points that week.',
    'The champion gets the jacket and picks next year\'s trip.',
    'Last place caddies at the golf outing in a personalized jumpsuit.',
    'Last place is decided by the regular-season standings. The losers bracket doesn\'t save anybody.',
])
LINEUP = rules([
    f'You start {count["QB"]} QB, {count["RB"]} RBs, {count["WR"]} WRs, {count["TE"]} TE, {count["FLEX"]} flex (RB, WR or TE), {count["K"]} kicker and {count["DEF"]} defense.',
    f'You get {count["BN"]} bench spots' + (' and no IR spot.' if not ST.get('reserve_slots') else f' and {ST["reserve_slots"]} IR.'),
    'A player locks when his game kicks off.',
])
SEASON = rules([
    f'The regular season is Weeks {ST["start_week"]} through {last_reg}.',
    ('You play two games a week: one against your opponent and one against the league median. Beat the median score and it counts as a win.' if ST.get('league_average_match') else 'You play one game a week.'),
    f'The top {ST["playoff_teams"]} make the playoffs, which start in Week {ST["playoff_week_start"]}. {byes}'.strip(),
    'Ties in the standings go to total points, then head to head.',
])
AUCTION = rules([
    f'It\'s an auction. Everybody gets ${DR["budget"]} to buy {DR["rounds"]} players.',
    f'You have {DR["nomination_timer"]} seconds to nominate a player, and the clock resets to {DR["pick_timer"]} seconds on every bid.',
])
WIRE = rules([
    f'Everybody gets ${ST["waiver_budget"]} in waiver money for the whole season. It doesn\'t reload.',
    f'Claims are blind bids. The high bid wins, and you can bid ${ST["waiver_bid_min"]}.',
    'Waivers run early Wednesday morning.',
    f'A dropped player sits on waivers for {ST["waiver_clear_days"]} day before he\'s a free agent.' if ST.get('waiver_clear_days') == 1 else f'A dropped player sits on waivers for {ST["waiver_clear_days"]} days before he\'s a free agent.',
    'Free agents cost nothing and can be added any time before their game kicks off.',
])
TRADES = rules([
    f'The trade deadline is Week {ST["trade_deadline"]}.',
    f'Trades sit for {ST["trade_review_days"]} day before they go through.' if ST.get('trade_review_days') else 'Trades go through right away.',
])

off = table([
    ('Passing yards', per(SC['pass_yd'])), ('Passing touchdown', n(SC['pass_td'])), ('Interception thrown', n(SC['pass_int'])),
    ('Rushing and receiving yards', per(SC['rush_yd'])), ('Rushing or receiving touchdown', n(SC['rush_td'])),
    ('Reception', n(SC['rec'])), ('Two-point conversion', n(SC['pass_2pt'])), ('Fumble lost', n(SC['fum_lost'])),
])
kick = table([
    ('Field goal under 40', n(SC['fgm_30_39'])), ('Field goal, 40 to 49', n(SC['fgm_40_49'])), ('Field goal, 50 or longer', n(SC['fgm_50p'])),
    ('Extra point', n(SC['xpm'])), ('Missed field goal or extra point', n(SC['fgmiss'])),
])
dfn = table([
    ('Touchdown', n(SC['def_td'])), ('Interception', n(SC['int'])), ('Fumble recovery', n(SC['fum_rec'])), ('Sack', n(SC['sack'])),
    ('Forced fumble', n(SC['ff'])), ('Safety', n(SC['safe'])), ('Blocked kick', n(SC['blk_kick'])),
    ('Shutout', n(SC['pts_allow_0'])), ('Allows 1 to 6', n(SC['pts_allow_1_6'])), ('Allows 7 to 13', n(SC['pts_allow_7_13'])),
    ('Allows 14 to 20', n(SC['pts_allow_14_20'])), ('Allows 21 to 27', n(SC.get('pts_allow_21_27', 0))),
    ('Allows 28 to 34', n(SC['pts_allow_28_34'])), ('Allows 35 or more', n(SC['pts_allow_35p'])),
])
SCORING = (f'<h3>Offense</h3>{off}<h3>Kickers</h3>{kick}<h3>Defense</h3>{dfn}')

CSS = """<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,900&family=Oswald:wght@500;600&family=Caveat:wght@600;700&family=Courier+Prime:wght@400;700&display=swap"><style>
:root{--wood:#3a2314;--wood2:#241308;--cream:#f3ead6;--ink:#1e1611;--brass:#c9a24a;--brass2:#8c6a2a;--hot:#C8102E;--dim:#6b5d4c;color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;color:var(--ink);font-family:Georgia,serif;font-size:16px;line-height:1.5;background-color:var(--wood2);
 background-image:repeating-linear-gradient(90deg,#00000022 0 2px,#0000 2px 11px),linear-gradient(90deg,#3a2314,#2a180c 35%,#3a2314 65%,#241308)}
.wrap{max-width:640px;margin:0 auto;padding-block:18px 90px;padding-inline:16px}
.top{font-family:"Oswald",sans-serif;font-size:12px;letter-spacing:.16em;text-transform:uppercase;margin-bottom:14px}.top a{color:#e8dcc0;text-decoration:none}
.sign{position:relative;background:var(--cream);border:6px solid var(--ink);outline:2px solid var(--brass);outline-offset:-12px;padding:34px 26px 30px;box-shadow:0 22px 40px #000b}
.sign:before,.sign:after{content:"";position:absolute;top:14px;width:10px;height:10px;border-radius:50%;background:radial-gradient(circle at 35% 35%,#f1d98f,var(--brass2))}
.sign:before{left:14px}.sign:after{right:14px}
.kick{text-align:center;font-family:"Oswald",sans-serif;font-size:12px;letter-spacing:.3em;text-transform:uppercase;color:var(--dim)}
h1{font-family:"Fraunces",Georgia,serif;font-weight:900;font-size:clamp(40px,12vw,64px);line-height:.95;margin:6px 0 4px;text-align:center;text-transform:uppercase;text-wrap:balance}
.sub{text-align:center;font-family:"Caveat",cursive;font-size:22px;color:var(--hot);margin-bottom:8px}
section{border-top:3px double var(--ink);margin-top:22px;padding-top:16px}
h2{font-family:"Oswald",sans-serif;font-weight:600;font-size:24px;letter-spacing:.06em;text-transform:uppercase;margin:0 0 8px;display:flex;align-items:baseline;gap:10px}
h2 i{font-style:normal;font-family:"Fraunces",serif;color:var(--hot);font-size:22px}
h3{font-family:"Oswald",sans-serif;font-weight:500;font-size:13px;letter-spacing:.2em;text-transform:uppercase;color:var(--dim);margin:16px 0 4px}
.rl{margin:0;padding-left:1.4em}.rl li{margin:6px 0;padding-left:4px}.rl li::marker{font-family:"Oswald",sans-serif;font-weight:600;color:var(--brass2)}
.sc{width:100%;border-collapse:collapse;font-family:"Courier Prime",monospace;font-size:15px}
.sc td{padding:5px 0;border-bottom:1px dotted #1e161155}.sc td:last-child{text-align:right;font-weight:700;white-space:nowrap;padding-left:12px;font-variant-numeric:tabular-nums}
.foot{margin-top:24px;text-align:center;font-family:"Courier Prime",monospace;font-size:12.5px;color:var(--dim)}
@media(max-width:420px){.sign{padding:30px 18px 24px}h2{font-size:21px}}
</style>"""

body = (sec('I', 'The Ice', HOUSE) + sec('II', 'The jacket and the jumpsuit', STAKES) + sec('III', 'The lineup', LINEUP)
        + sec('IV', 'The season', SEASON) + sec('V', 'The auction', AUCTION) + sec('VI', 'The wire', WIRE)
        + sec('VII', 'Trades', TRADES) + sec('VIII', 'Scoring', SCORING))
page = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        '<meta name="robots" content="noindex"><title>Rule Book &middot; Blood, Sweat &amp; Mini Beers</title>' + CSS + '</head><body><div class="wrap">'
        '<div class="top"><a href="index.html">&larr; Front page</a></div><div class="sign"><div class="kick">Blood, Sweat &amp; Mini Beers</div>'
        '<h1>House Rules</h1><div class="sub">No exceptions, and yes, kickers count.</div>' + body +
        f'<div class="foot">Lineup, scoring, auction, waiver and trade settings are read straight from Sleeper for the {L["season"]} season.</div></div></div></body></html>')
open(os.path.join(ROOT, 'site', 'rules.html'), 'w').write(page)
print('rule book: site/rules.html', len(page) // 1024, 'KB')
