#!/usr/bin/python3
"""ref.py <fixture dir>: the Bib & Bubble Watch model (watch.html, at the top of the site), written a second time in
Python and run on a frozen set of inputs (freeze.py, variants.py). It writes ref.json next to them. The page's own
JavaScript must agree with this file: the same random-number recipe is used on purpose (mulberry32 and Box-Muller,
one fixed seed), so the counts match run for run and a difference is a bug in one of the two, not luck.
check.js does the comparison in a browser. A change to the model is made in both places.

ref.py <dir> --quick is the same model for the tape (scoreboard/tape.py, which the live watch runs through a game day):
only the play-out from the scores as they stand, with none of what the owner cards are drawn from, so it takes a
third of the time. It writes quick.json: each owner's count of playoff seats, of last places, and of finishes in each
playoff seed (the seeds the page prices one by one). The counts are the very ones the full run gives
(test_tape.py holds the two together)."""
import json, math, os, re, sys, time
REG, SEATS, BYES = 14, 6, 2
SLOTS = SEATS  # the seeds priced one by one, each on a card of its own: every playoff seed, the last of them the last playoff seat
SD, WEEK_SD, TAU, RUNS = 27.0, 25.0, 10.0, 20000
SEED = 13          # one seed for both runs: before kickoff they are then the same draws

d = sys.argv[1]
QUICK = '--quick' in sys.argv[2:]
J = lambda f: json.load(open(os.path.join(d, f)))
wk, ro, ms, scores = J('week.json'), J('rosters.json'), J('ms.json'), J('scores.json')
W = wk['week']
OWN = {int(k): v for k, v in wk['owners'].items()}
names = [OWN[r] for r in sorted(OWN)]

# ---- the random numbers: the same recipe as the page ----
def mulberry32(a):
    a &= 0xFFFFFFFF
    imul = lambda x, y: ((x & 0xFFFFFFFF) * (y & 0xFFFFFFFF)) & 0xFFFFFFFF
    def f():
        nonlocal a
        a = (a + 0x6D2B79F5) & 0xFFFFFFFF
        t = imul(a ^ (a >> 15), 1 | a)
        t = ((t + imul(t ^ (t >> 7), 61 | t)) & 0xFFFFFFFF) ^ t
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296
    return f

class Gauss:
    def __init__(self, seed): self.r = mulberry32(seed); self.spare = None
    def __call__(self, mu, sd):
        if self.spare is not None:
            z, self.spare = self.spare, None
        else:
            u = 1 - self.r(); v = self.r(); rr = math.sqrt(-2 * math.log(u))
            z = rr * math.cos(2 * math.pi * v); self.spare = rr * math.sin(2 * math.pi * v)
        return mu + sd * z

# ---- the NFL games, by the Scoreboard's own rules ----
def secs(c):
    m = re.match(r'^(\d+):(\d+)$', c or '')
    return int(m.group(1)) * 60 + int(m.group(2)) if m else 900
sc, nG, nU = {}, 0, 0
for g in scores:
    md = g.get('metadata') or {}
    if not md.get('home_team') or not md.get('away_team'): continue
    over = bool(md.get('is_over') or g.get('status') == 'complete' or md.get('status') == 'closed')
    started = bool(over or md.get('is_in_progress') or g.get('status') == 'in_game' or md.get('has_started'))
    q = int(md.get('quarter_num') or 0); tr = re.sub(r'^0(\d:)', r'\1', str(md.get('time_remaining') or '')); half = bool(re.match(r'^H', str(md.get('quarter') or ''), re.I))
    if not started: rem = 1.0
    elif over: rem = 0.0
    elif half: rem = .5
    else:
        qq = max(1, min(q or 1, 5)); rem = .02 if qq >= 5 else ((4 - qq) + min(900, secs(tr)) / 900) / 4
    o = {'rem': rem, 'st': (2 if over else 1) if started else 0}
    sc[md['home_team']] = o; sc[md['away_team']] = o; nG += 1
    if not started: nU += 1
def gstate(t):
    if t and t in sc: return sc[t]
    if nG or not t: return {'rem': 0.0, 'st': 2, 'idle': 1}
    return {'rem': 1.0, 'st': 0}

# ---- the league ----
base = {}
for r in ro:
    s = r['settings']; base[OWN[r['roster_id']]] = {'w': s['wins'], 'l': s['losses'], 't': s.get('ties', 0), 'pf': s['fpts'] + s.get('fpts_decimal', 0) / 100}
b0 = base[names[0]]; kweeks = (b0['w'] + b0['l'] + b0['t']) // 2

def median(vals):
    v = sorted(vals); h = len(v) // 2
    return v[h] if len(v) % 2 else (v[h - 1] + v[h]) / 2

# a week that is over but not yet in Sleeper's records is counted here from its final scores
pw = kweeks + 1
while pw < W and pw <= REG:
    fm = J('ms%d.json' % pw); fs, fo, pair = {}, {}, {}
    for t in fm:
        pp = t.get('players_points') or {}
        fs[OWN[t['roster_id']]] = round(sum(float(pp.get(pid) or 0) for pid in (t.get('starters') or []) if pid and pid != '0') * 100) / 100
        pair.setdefault(t['matchup_id'], []).append(OWN[t['roster_id']])
    for a, b in [v for k, v in sorted(pair.items()) if k and len(v) == 2]: fo[a] = b; fo[b] = a
    md = median(fs.values())
    for n in names:
        g, m = fs[n] > fs[fo[n]], fs[n] > md
        base[n] = {'w': base[n]['w'] + g + m, 'l': base[n]['l'] + (not g) + (not m), 't': base[n]['t'], 'pf': base[n]['pf'] + fs[n]}
    kweeks = pw; pw += 1
pending = kweeks == W - 1 and W <= REG
T, opp, games = {}, {}, []
if pending:
    for t in ms:
        pts = exp = rw = tw = 0.0; live = idle = 0; pp = t.get('players_points') or {}
        for pid in t.get('starters') or []:
            if not pid or pid == '0': idle += 1; continue
            p = wk['players'].get(pid) or {'n': pid, 't': None, 'pr': 0}; g = gstate(p.get('t'))
            cur = float(pp.get(pid) or 0); pr = float(p.get('pr') or 0)
            if g.get('idle'): idle += 1
            pts += cur; exp += cur + pr * g['rem']; rw += pr * g['rem']; tw += pr
            if g['rem'] > 0: live += 1
        T[OWN[t['roster_id']]] = {'pts': round(pts * 100) / 100, 'exp': exp, 'tw': tw, 'share': (rw / tw if tw else 0.0), 'live': live, 'done': live == 0,
                                 'fin': live == 0 and (idle == 0 or nU == 0)}      # fin: no slot is empty or idle while a game is still to kick off
    pair = {}
    for t in ms: pair.setdefault(t['matchup_id'], []).append(OWN[t['roster_id']])
    games = [v for k, v in sorted(pair.items()) if k and len(v) == 2]
    for a, b in games: opp[a] = b; opp[b] = a
future = []
for n in range((W + 1) if pending else (kweeks + 1), REG + 1):
    pair = {}
    for t in J('ms%d.json' % n): pair.setdefault(t['matchup_id'], []).append(OWN[t['roster_id']])
    future.append({'week': n, 'games': [v for k, v in sorted(pair.items()) if k and len(v) == 2]})
started = pending and any(g['st'] >= 1 for g in sc.values())
alldone = pending and all(T[n]['fin'] for n in names)
use_proj = pending and started
settled = not future and (not pending or alldone)

def standing(e):
    med = median(e.values()); rec = {}
    for n in names:
        g, m = e[n] > e[opp[n]], e[n] > med
        rec[n] = {'w': base[n]['w'] + g + m, 'l': base[n]['l'] + (not g) + (not m), 'pf': base[n]['pf'] + e[n]}
    return sorted(names, key=lambda n: (-rec[n]['w'], -rec[n]['pf'])), med, rec

E = {n: T[n]['exp'] for n in names} if pending else {}
if use_proj:
    order, med0, rec = standing(E)
else:
    rec = {n: {'w': base[n]['w'], 'l': base[n]['l'], 'pf': base[n]['pf']} for n in names}; med0 = median(E.values()) if E else None
    order = sorted(names, key=lambda n: (-rec[n]['w'], -rec[n]['pf']))

# ---- what is already certain ----
lo, hi = {}, {}
for n in names:
    w0 = base[n]['w']
    if pending:
        o = opp[n]; hf = T[n]['fin'] and T[o]['fin']; hw = T[n]['exp'] > T[o]['exp']
        mw = T[n]['fin'] and sum(1 for x in names if x != n and T[x]['fin'] and T[x]['pts'] < T[n]['pts']) >= 6
        ml = T[n]['fin'] and sum(1 for x in names if x != n and T[x]['fin'] and T[x]['pts'] > T[n]['pts']) >= 6
        lo[n] = w0 + (1 if hf and hw else 0) + (1 if mw else 0)
        hi[n] = w0 + ((1 if hw else 0) if hf else 1) + (0 if ml else 1) + 2 * len(future)
    else:
        lo[n] = w0; hi[n] = w0 + 2 * len(future)
flags = {}
for i, n in enumerate(order):
    oth = [x for x in names if x != n]
    if settled:
        flags[n] = {'clinched': i < SEATS, 'bye': i < BYES, 'out': i >= SEATS, 'bibsafe': i < len(names) - 1, 'biblock': i == len(names) - 1}
    else:
        can = sum(1 for x in oth if hi[x] >= lo[n])
        flags[n] = {'clinched': can < SEATS, 'bye': can < BYES, 'out': sum(1 for x in oth if lo[x] > hi[n]) >= SEATS,
                    'bibsafe': any(hi[x] < lo[n] for x in oth), 'biblock': all(lo[x] > hi[n] for x in oth)}

# ---- a place is settled once one owner is certain to finish in it: every other owner is certain to finish above
# him or certain to finish below him. sure[i] is the owner certain of place i (0 is the 1 seed), or None ----
if settled:
    sure = list(order)
else:
    sure = [None] * len(names)
    for n in names:
        oth = [x for x in names if x != n]
        up = sum(1 for x in oth if lo[x] > hi[n])
        if up + sum(1 for x in oth if hi[x] < lo[n]) == len(oth): sure[up] = n

# ---- the same arithmetic for every win total an owner can still finish on: 1 certain, -1 impossible, 0 open ----
# (for the bib, 1 is certain to wear it and -1 is certain to be clear of it). The list starts at lo and ends at hi.
cert = {}
for n in names:
    oth = [x for x in names if x != n]; c = {'po': [], 'bye': [], 'bib': []}
    for F in range(lo[n], hi[n] + 1):
        can = sum(1 for x in oth if hi[x] >= F); above = sum(1 for x in oth if lo[x] > F)
        c['po'].append(1 if can < SEATS else -1 if above >= SEATS else 0)
        c['bye'].append(1 if can < BYES else -1 if above >= BYES else 0)
        c['bib'].append(1 if above == len(oth) else -1 if any(hi[x] < F for x in oth) else 0)
    cert[n] = c

# ---- how far each line is from changing hands, one owner's score moving at a time ----
flips = {'po': [], 'bib': [], 'sd': [[] for _ in range(SLOTS)]}      # sd: one list for each seed priced on its own
if use_proj and not alldone and not QUICK:
    six0 = set(order[:SEATS]); bib0 = order[-1]
    for a in names:
        if T[a]['share'] <= .001: continue
        for sign in (1, -1):
            seen = set(); gp = E[a] > E[opp[a]]; mp = E[a] > med0
            for k in range(1, 1001):
                dd = sign * k * 0.1; e = dict(E); e[a] = E[a] + dd
                if e[a] < T[a]['pts']: break
                o2, med, _ = standing(e); why = []; at = []
                gn = e[a] > e[opp[a]]; mn = e[a] > med
                if gn != (E[a] > E[opp[a]]): why.append('game')
                if mn != (E[a] > med0): why.append('median')
                if gn != gp: at.append('game')          # at: which of his own two results changed on this very step
                if mn != mp: at.append('median')
                gp, mp = gn, mn
                if 'po' not in seen and set(o2[:SEATS]) != six0:
                    seen.add('po'); flips['po'].append({'who': a, 'd': round(dd, 1), 'why': why or ['points'], 'at': at, 'in': [x for x in o2[:SEATS] if x not in six0], 'out': [x for x in order[:SEATS] if x not in o2[:SEATS]]})
                if 'bib' not in seen and o2[-1] != bib0:
                    seen.add('bib'); flips['bib'].append({'who': a, 'd': round(dd, 1), 'why': why or ['points'], 'at': at, 'to': o2[-1], 'from': bib0})
                for j in range(SLOTS):              # and for each playoff seed: the first step that puts another owner in it
                    if j not in seen and o2[j] != order[j]:
                        seen.add(j); flips['sd'][j].append({'who': a, 'd': round(dd, 1), 'why': why or ['points'], 'at': at, 'to': o2[j], 'from': order[j]})
                if len(seen) == 2 + SLOTS: break
    for l in [flips['po'], flips['bib']] + flips['sd']: l.sort(key=lambda f: abs(f['d']))        # stable: ties keep the order found

# ---- the rest of the regular season, 20,000 times ----
lm = sum(base[n]['pf'] for n in names) / len(names) / kweeks if kweeks else 110.0
wgt = kweeks * TAU ** 2 / (kweeks * TAU ** 2 + WEEK_SD ** 2) if kweeks else 0.0
mu = {n: (wgt * base[n]['pf'] / kweeks + (1 - wgt) * lm) if kweeks else lm for n in names}

NI = len(names); IX = {n: i for i, n in enumerate(names)}
WEEKS = ([(games, True)] if pending else []) + [(f['games'], False) for f in future]
WG = [[(IX[a], IX[b]) for a, b in gs] for gs, _ in WEEKS]
EVW = 1 if pending and alldone and len(WEEKS) > 1 else 0      # the first week not yet decided: the week in play, or the one after it
K = 2 * len(WEEKS); G0 = len(WG[EVW]) if WEEKS else 0; EV = G0 + NI
XK = ('place', 'r1', 'lad', 'ladPo', 'ladBye', 'ladBib', 'gw', 'mw', 'oc', 'ocPo', 'ocBye', 'ocBib', 'evN', 'evPo', 'evBye', 'evBib', 'top')

def play(seed, first, full=False):
    """first(i, gauss) gives owner i's score for the week in play. With full, the run also keeps what each owner's card
    is drawn from: where he finished (place), who he met in the first round (r1), his chances by finishing win total
    (lad*), game and median wins by week (gw, mw), and, for the first week still to be decided (EVW), his chances by his own
    two results (oc*) and by every other result of that week (ev*: the games first, then each owner against the
    median), and who had the week's high score (top)."""
    G = Gauss(seed); po = [0] * NI; bye = [0] * NI; bib = [0] * NI; sd = [[0] * NI for _ in range(SLOTS)]
    X = None
    if full:
        size = {'place': NI * NI, 'r1': NI * NI, 'lad': NI * (K + 1), 'ladPo': NI * (K + 1), 'ladBye': NI * (K + 1), 'ladBib': NI * (K + 1),
                'gw': len(WEEKS) * NI, 'mw': len(WEEKS) * NI, 'oc': NI * 4, 'ocPo': NI * 4, 'ocBye': NI * 4, 'ocBib': NI * 4,
                'evN': EV * 2, 'evPo': EV * 2 * NI, 'evBye': EV * 2 * NI, 'evBib': EV * 2 * NI, 'top': NI}
        X = {k: [0] * size[k] for k in XK}
    bw = [base[n]['w'] for n in names]; bp = [base[n]['pf'] for n in names]; ml = [mu[n] for n in names]
    for _ in range(RUNS):
        wins = bw[:]; pf = bp[:]; g0 = [0] * NI; m0 = [0] * NI
        for w, (gs, isfirst) in enumerate(WEEKS):
            s = [first(i, G) if isfirst else G(ml[i], WEEK_SD) for i in range(NI)]
            md = median(s)
            for i in range(NI):
                pf[i] += s[i]
                if s[i] > md:
                    wins[i] += 1
                    if full:
                        X['mw'][w * NI + i] += 1
                        if w == EVW: m0[i] = 1
            for a, b in WG[w]:
                win = a if s[a] > s[b] else b; wins[win] += 1
                if full:
                    X['gw'][w * NI + win] += 1
                    if w == EVW: g0[win] = 1
            if full and w == 0:
                t = 0
                for i in range(1, NI):
                    if s[i] > s[t]: t = i
                X['top'][t] += 1
        o = sorted(range(NI), key=lambda i: (-wins[i], -pf[i]))
        for i in o[:SEATS]: po[i] += 1
        for i in o[:BYES]: bye[i] += 1
        bib[o[-1]] += 1
        for j in range(SLOTS): sd[j][o[j]] += 1
        if full:
            for pos, i in enumerate(o):
                X['place'][i * NI + pos] += 1
                c = i * (K + 1) + (wins[i] - bw[i]); X['lad'][c] += 1
                if pos < SEATS: X['ladPo'][c] += 1
                if pos < BYES: X['ladBye'][c] += 1
                if pos == NI - 1: X['ladBib'][c] += 1
                if WEEKS:
                    c = i * 4 + g0[i] * 2 + m0[i]; X['oc'][c] += 1
                    if pos < SEATS: X['ocPo'][c] += 1
                    if pos < BYES: X['ocBye'][c] += 1
                    if pos == NI - 1: X['ocBib'][c] += 1
            for a, b in ((BYES, SEATS - 1), (BYES + 1, SEATS - 2)):          # 3 against 6, 4 against 5
                X['r1'][o[a] * NI + o[b]] += 1; X['r1'][o[b] * NI + o[a]] += 1
            for e in range(EV):
                c = e * 2 + (g0[WG[EVW][e][0]] if e < G0 else m0[e - G0]); X['evN'][c] += 1
                for i in o[:SEATS]: X['evPo'][c * NI + i] += 1
                for i in o[:BYES]: X['evBye'][c * NI + i] += 1
                X['evBib'][c * NI + o[-1]] += 1
    byname = lambda v: {n: v[i] for i, n in enumerate(names)}
    return {'po': byname(po), 'bye': byname(bye), 'bib': byname(bib), 'sd': [byname(v) for v in sd], 'x': X}

first_now = lambda i, G: G(T[names[i]]['exp'], SD * math.sqrt(T[names[i]]['share'])) if T[names[i]]['share'] > .001 else T[names[i]]['exp']
if QUICK:
    q = play(SEED, first_now)
    json.dump({'week': W, 'runs': RUNS, 'pending': pending, 'started': started, 'settled': settled, 'po': q['po'], 'bib': q['bib'], 'sd': q['sd']}, open(os.path.join(d, 'quick.json'), 'w'))
    sys.exit(0)
now = play(SEED, first_now, True)
pre = play(SEED, lambda i, G: G(T[names[i]]['tw'] or mu[names[i]], SD)) if pending else None
X = now.pop('x')
if pre: pre.pop('x')

# the arithmetic and the plays must never disagree: a total marked certain is certain in every play that reached it
wrong = []
for i, n in enumerate(names):
    for F in range(lo[n], hi[n] + 1):
        c = i * (K + 1) + (F - base[n]['w'])
        for k, key in (('po', 'ladPo'), ('bye', 'ladBye'), ('bib', 'ladBib')):
            v = cert[n][k][F - lo[n]]
            if (v == 1 and X[key][c] != X['lad'][c]) or (v == -1 and X[key][c] != 0): wrong.append((n, F, k, v, X[key][c], X['lad'][c]))
    if sum(X['lad'][i * (K + 1) + j] for j in range(K + 1) if not lo[n] <= base[n]['w'] + j <= hi[n]): wrong.append((n, 'a total outside lo..hi was reached'))
if not settled:
    for i, n in enumerate(sure):        # and a place marked settled is that owner's in every play
        if n and X['place'][IX[n] * NI + i] != RUNS: wrong.append((n, 'marked settled in place %d and not there in every play' % (i + 1)))
assert not wrong, wrong

# ---- the odds boards: who is on each, in what order, and on what line (the page's line(), suit() and seat()) ----
def favorites(sure, order, chance, slots):
    """The favourite of each seed, the 1 seed first, where no man is the favourite for two. chance(j, n) is owner n's chance in
    percent of finishing in seed j + 1. Every open seed is paired with every man who can finish there (1 play in 200 or more) and
    the pairs are taken with the best chance first; a tie goes to the higher seed, then to the man higher in the standings. A pair
    is taken if its seed and its man are both free and every other open seed could still be given a man of its own (fits), so no
    seed is left with nobody. A settled seed is its man's. If the seeds cannot all be given a man (they always can) the look
    ahead is dropped and a seed may come back None. The page's favs()."""
    fav = [sure[j] for j in range(slots)]
    took = set(n for n in fav if n)
    left = [j for j in range(slots) if not fav[j]]
    pairs = sorted(((chance(j, n), j, i, n) for j in left for i, n in enumerate(order) if n not in took and chance(j, n) >= .5),
                   key=lambda p: (-p[0], p[1], p[2]))
    def fits(seeds, used):
        if not seeds: return True
        return any(fits(seeds[1:], used | {p[3]}) for p in pairs if p[1] == seeds[0] and p[3] not in used)
    strict = fits(left, took)
    for v, j, i, n in pairs:
        if fav[j] or n in took: continue
        if not strict or fits([k for k in left if k != j and not fav[k]], took | {n}):
            fav[j] = n; took.add(n)
    return fav

def line(p):
    """A chance in percent as a sportsbook line at the fair price, no juice: 75% is -300 and 25% is +300."""
    f = min(99.5, max(.5, p)) / 100
    fav = f >= .5
    v = 100 * f / (1 - f) if fav else 100 * (1 - f) / f
    st = 5 if v < 500 else 10 if v < 1000 else 50 if v < 2500 else 100
    v = int(math.floor(v / st + .5)) * st
    return 'EVEN' if v <= 100 else ('\u2212' if fav else '+') + str(v)

board = None
if not settled:
    pct = lambda src, k, n: 100.0 * src[k][n] / RUNS
    at = order.index
    def priced(k, n):
        lock = k == 'bib' and flags[n]['biblock']
        return [n, 'LOCK' if lock else line(pct(now, k, n)), line(pct(pre, k, n)) if started and pre and not lock else None]
    # the caddy suit: the man who is last, and every other man who can still finish there and is not under 1%, the likeliest first
    suit = sorted((n for n in order if n == order[-1] or (not flags[n]['bibsafe'] and pct(now, 'bib', n) >= .5)), key=lambda n: (-pct(now, 'bib', n), -at(n)))
    # under the last seed's graph (the page's seatNote()): who has clinched a seat, then every other man still in the hunt, the
    # likeliest first, with his chance of getting in written the way the page writes it (its pct())
    said = lambda x: 'more than 99%' if x >= 99.5 else 'less than 1%' if x < .5 else '%d%%' % int(math.floor(x + .5))
    clinched = [n for n in order if flags[n]['clinched']]
    hunt = sorted((n for n in order if not flags[n]['clinched'] and not flags[n]['out'] and pct(now, 'po', n) >= .5), key=lambda n: (-pct(now, 'po', n), at(n)))
    board = {'suit': [priced('bib', n) for n in suit], 'clinched': clinched, 'hunt': [[n, said(pct(now, 'po', n))] for n in hunt]}
    # the playoff seeds, each a race of its own (the page's seedCard()): every man who finishes there in at least 1 play in 200,
    # the likeliest first, six at most. A settled seed has nobody left to price
    sdp = lambda src, j, n: 100.0 * src['sd'][j][n] / RUNS
    def seed(j):
        if sure[j]: return []
        men = sorted((n for n in order if sdp(now, j, n) >= .5), key=lambda n: (-sdp(now, j, n), at(n)))[:6]
        return [[n, line(sdp(now, j, n)), line(sdp(pre, j, n)) if started and pre else None] for n in men]
    board['seeds'] = [seed(j) for j in range(SLOTS)]
    # the head of every card: the favourite and his line, or the man the card is settled on (sure[]: arithmetic, never the model's opinion).
    # No man is the favourite for two seeds (favorites(), the page's favs()). bump: for a seed whose favourite is not the man with
    # its shortest odds, the men above him on that card and the seed each of them is the favourite for; the page says so in the
    # card's first line
    fav = favorites(sure, order, lambda j, n: sdp(now, j, n), SLOTS)
    head, bump = {}, {}
    for j in range(SLOTS):
        k = 's%d' % (j + 1)
        if sure[j]:
            head[k] = ['Settled', sure[j], None]; continue
        rows = board['seeds'][j]; on = [r[0] for r in rows]
        f = fav[j] if fav[j] in on else on[0]
        head[k] = ['Favorite'] + rows[on.index(f)][:2]
        up = [[n, fav.index(n) + 1] for n in on[:on.index(f)] if n in fav]
        if up: bump[k] = up
    board['bump'] = bump
    head['bib'] = ['Settled', board['suit'][0][0], None] if board['suit'][0][1] == 'LOCK' else ['Favorite'] + board['suit'][0][:2]
    board['head'] = head
    # which graph the page shows. 'live': a game is on. 'week': the week replayed, once it has kicked off and no game day is part
    # way through. 'day': today's graph (a gap between Sunday's windows, or a week that has not started). The page's onAir(),
    # gameSets() and wkMode() are the first copy of this rule. A game day is kickoffs within ten hours of each other; a game
    # that never started stops counting as still to come six hours after its kickoff. The clock is the folder's own if its
    # tape has one (the page uses the same)
    def begun(g):
        md = g.get('metadata') or {}
        return bool(md.get('is_over') or g.get('status') == 'complete' or md.get('status') == 'closed' or md.get('is_in_progress') or g.get('status') == 'in_game' or md.get('has_started'))
    try: clock = json.load(open(os.path.join(d, 'tape.json'))).get('now') or time.time() * 1000
    except (OSError, ValueError): clock = time.time() * 1000
    kicks = sorted((g for g in scores if g.get('start_time')), key=lambda g: g['start_time']); sets = []
    for i, g in enumerate(kicks):
        if not i or g['start_time'] - kicks[i - 1]['start_time'] > 36e6: sets.append([])
        sets[-1].append(g)
    on_now = any(o['st'] == 1 for o in sc.values())
    on_air = on_now or any(any(begun(g) for g in s) and any(not begun(g) and g['start_time'] > clock - 216e5 for g in s) for s in sets)
    so_far = any(begun(g) and g['start_time'] <= clock for g in kicks)
    board['mode'] = 'live' if on_now else 'week' if started and not on_air and so_far else 'day'

out = {'week': W, 'kweeks': kweeks, 'pending': pending, 'started': started, 'alldone': alldone, 'useProj': use_proj, 'settled': settled,
       'names': names, 'order': order, 'med': med0, 'rec': rec, 'lo': lo, 'hi': hi, 'flags': flags, 'sure': sure, 'flips': flips,
       'T': T, 'mu': mu, 'future': future, 'games': games, 'now': now, 'pre': pre, 'runs': RUNS, 'K': K, 'G0': G0, 'evW': EVW, 'cert': cert, 'x': X,
       'base': {n: base[n]['w'] for n in names}, 'board': board}
json.dump(out, open(os.path.join(d, 'ref.json'), 'w'))
pc = lambda c, n: 100.0 * c[n] / RUNS
print('week', W, 'kweeks', kweeks, 'pending', pending, 'started', started, 'alldone', alldone, 'median', None if med0 is None else round(med0, 2))
for i, n in enumerate(order):
    t = T.get(n, {}); f = flags[n]
    print('%2d %-7s %2d-%2d pf %8.2f | now %6.2f proj %6.1f live %d | PO %5.1f (was %5.1f) BYE %5.1f BIB %5.1f (was %5.1f) | lo %d hi %d %s' % (
        i + 1, n, rec[n]['w'], rec[n]['l'], rec[n]['pf'], t.get('pts', 0), t.get('exp', 0), t.get('live', 0), pc(now['po'], n), pc(pre['po'], n) if pre else 0,
        pc(now['bye'], n), pc(now['bib'], n), pc(pre['bib'], n) if pre else 0, lo[n], hi[n], ' '.join(k for k, v in f.items() if v)))
print('flips po:', flips['po'][:4]); print('flips bib:', flips['bib'][:4])
