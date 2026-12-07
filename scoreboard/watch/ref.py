#!/usr/bin/python3
"""ref.py <fixture dir>: the Bib & Bubble Watch model (watch.html, at the top of the site), written a second time in
Python and run on a frozen set of inputs (freeze.py, variants.py). It writes ref.json next to them. The page's own
JavaScript must agree with this file: the same random-number recipe is used on purpose (mulberry32 and Box-Muller,
one fixed seed), so the counts match run for run and a difference is a bug in one of the two, not luck.
check.js does the comparison in a browser. A change to the model is made in both places."""
import json, math, os, re, sys
REG, SEATS, BYES = 14, 6, 2
SD, WEEK_SD, TAU, RUNS = 27.0, 25.0, 10.0, 20000
SEED = 13          # one seed for both runs: before kickoff they are then the same draws

d = sys.argv[1]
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

# ---- how far each line is from changing hands, one owner's score moving at a time ----
flips = {'po': [], 'bib': []}
if use_proj and not alldone:
    six0 = set(order[:SEATS]); bib0 = order[-1]
    for a in names:
        if T[a]['share'] <= .001: continue
        for sign in (1, -1):
            seen = set()
            for k in range(1, 1001):
                dd = sign * k * 0.1; e = dict(E); e[a] = E[a] + dd
                if e[a] < T[a]['pts']: break
                o2, med, _ = standing(e); why = []
                if (e[a] > e[opp[a]]) != (E[a] > E[opp[a]]): why.append('game')
                if (e[a] > med) != (E[a] > med0): why.append('median')
                if 'po' not in seen and set(o2[:SEATS]) != six0:
                    seen.add('po'); flips['po'].append({'who': a, 'd': round(dd, 1), 'why': why or ['points'], 'in': [x for x in o2[:SEATS] if x not in six0], 'out': [x for x in order[:SEATS] if x not in o2[:SEATS]]})
                if 'bib' not in seen and o2[-1] != bib0:
                    seen.add('bib'); flips['bib'].append({'who': a, 'd': round(dd, 1), 'why': why or ['points'], 'to': o2[-1], 'from': bib0})
                if len(seen) == 2: break
    for k in flips: flips[k].sort(key=lambda f: abs(f['d']))        # stable: ties keep the order found

# ---- the rest of the regular season, 20,000 times ----
lm = sum(base[n]['pf'] for n in names) / len(names) / kweeks if kweeks else 110.0
wgt = kweeks * TAU ** 2 / (kweeks * TAU ** 2 + WEEK_SD ** 2) if kweeks else 0.0
mu = {n: (wgt * base[n]['pf'] / kweeks + (1 - wgt) * lm) if kweeks else lm for n in names}

def play(seed, first):
    """first(n, gauss) gives owner n's score for the week in play, or None when that week is already in the records."""
    G = Gauss(seed); po = dict.fromkeys(names, 0); bye = dict.fromkeys(names, 0); bib = dict.fromkeys(names, 0)
    for _ in range(RUNS):
        wins = {n: base[n]['w'] for n in names}; pf = {n: base[n]['pf'] for n in names}
        weeks = ([(games, None)] if pending else []) + [(f['games'], f) for f in future]
        for gs, fut in weeks:
            s = {n: (first(n, G) if fut is None else G(mu[n], WEEK_SD)) for n in names}
            md = median(s.values())
            for n in names:
                pf[n] += s[n]
                if s[n] > md: wins[n] += 1
            for a, b in gs: wins[a if s[a] > s[b] else b] += 1
        o = sorted(names, key=lambda n: (-wins[n], -pf[n]))
        for n in o[:SEATS]: po[n] += 1
        for n in o[:BYES]: bye[n] += 1
        bib[o[-1]] += 1
    return {'po': po, 'bye': bye, 'bib': bib}

now = play(SEED, lambda n, G: G(T[n]['exp'], SD * math.sqrt(T[n]['share'])) if T[n]['share'] > .001 else T[n]['exp'])
pre = play(SEED, lambda n, G: G(T[n]['tw'] or mu[n], SD)) if pending else None

out = {'week': W, 'kweeks': kweeks, 'pending': pending, 'started': started, 'alldone': alldone, 'useProj': use_proj, 'settled': settled,
       'names': names, 'order': order, 'med': med0, 'rec': rec, 'lo': lo, 'hi': hi, 'flags': flags, 'flips': flips,
       'T': T, 'mu': mu, 'future': future, 'games': games, 'now': now, 'pre': pre, 'runs': RUNS}
json.dump(out, open(os.path.join(d, 'ref.json'), 'w'), indent=1)
pc = lambda c, n: 100.0 * c[n] / RUNS
print('week', W, 'kweeks', kweeks, 'pending', pending, 'started', started, 'alldone', alldone, 'median', None if med0 is None else round(med0, 2))
for i, n in enumerate(order):
    t = T.get(n, {}); f = flags[n]
    print('%2d %-7s %2d-%2d pf %8.2f | now %6.2f proj %6.1f live %d | PO %5.1f (was %5.1f) BYE %5.1f BIB %5.1f (was %5.1f) | lo %d hi %d %s' % (
        i + 1, n, rec[n]['w'], rec[n]['l'], rec[n]['pf'], t.get('pts', 0), t.get('exp', 0), t.get('live', 0), pc(now['po'], n), pc(pre['po'], n) if pre else 0,
        pc(now['bye'], n), pc(now['bib'], n), pc(pre['bib'], n) if pre else 0, lo[n], hi[n], ' '.join(k for k, v in f.items() if v)))
print('flips po:', flips['po'][:4]); print('flips bib:', flips['bib'][:4])
