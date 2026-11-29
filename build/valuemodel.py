"""Room Dollars, frozen curve: one auction-dollar value per drafted player.

    python3 room_dollars.py [weeks_played]      (run from anywhere; data dir is absolute)

Python 3.9, stdlib only, read-only on data/.  Uses only data/season.json,
data/raw/players.json, data/raw/projections_1.json and data/raw/stats_{1..W}.json.
Saved from a scratch copy of room_dollars.py

The model in one breath: each position gets the pot this room spent on it
(minus the $1 minimum per pick).  The pot is split among every NFL player above
the position's starter line, drafted or not, in proportion to (points above the
line) ** p.  The bend p is fitted ONCE, on draft night, so that the model's
draft-night price ladder matches the room's actual price ladder (rank for rank),
then frozen for the season.  A drafted player is credited only with the points he
scored on his drafter's roster; production nobody drafted (or that a drafter cut)
takes its share of the pot and leaves.  Nothing can exceed the most the room paid
at the position this year; the uncapped number is kept as a tiebreak.
"""
import json
import collections
import sys

import os
DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data') + os.sep
P_LO, P_HI, P_STEP = 0.5, 2.0, 0.01          # bend grid: between square root and squared


def _load(name):
    with open(DATA + name) as f:
        return json.load(f)


def fit(last_week, held='roster', auction=None, players=None, proj1=None, stats=None):
    """Build the whole model for the first `last_week` weeks. Returns a dict of everything.

    auction: {'rows': [...], 'counts': {...}} with each row carrying id, price, player, pos, owner and pts
    (the league points scored while on the drafter's roster). Defaults to data/season.json's auction.
    players, proj1, stats: the player map, the week-1 projections and the list of weekly stat files;
    default to this season's files under data/raw.
    held='roster' (the real thing) credits a pick with its 'pts'; held='season' credits the player's full
    pts_ppr instead (ignores cuts), only for backtesting earlier weeks.
    """
    W = int(last_week)
    auction = auction or _load('season.json')['auction']
    rows = [dict(r) for r in auction['rows']]
    counts = auction['counts']                                   # starters per week by position
    players = players or _load('raw/players.json')
    proj1 = proj1 if proj1 is not None else _load('raw/projections_1.json')
    stats = stats if stats is not None else [_load('raw/stats_%d.json' % w) for w in range(1, W + 1)]

    # ---- positions: Sleeper position if the league starts it, else the first fantasy position it starts
    def pos_of(pid):
        p = players.get(pid, {})
        if p.get('position') in counts:
            return p['position']
        for q in (p.get('fantasy_positions') or []):
            if q in counts:
                return q
        return None

    by_pos = collections.defaultdict(list)                      # every NFL player at each position
    for pid in players:
        q = pos_of(pid)
        if q:
            by_pos[q].append(pid)
    for r in rows:
        r['rpos'] = pos_of(r['id']) or r['pos']                 # Travis Hunter: DB -> WR

    # ---- two snapshots of the whole NFL on the same W-week horizon
    pool_now = collections.defaultdict(float)                   # pts_ppr summed over weeks 1..W
    for st in stats:
        for pid, d in st.items():
            pool_now[pid] += d.get('pts_ppr') or 0.0
    pool_draft = {pid: (d.get('pts_ppr') or 0.0) * W for pid, d in proj1.items()}   # week-1 projection x W
    for r in rows:
        r['held_now'] = float(r['pts']) if held == 'roster' else pool_now.get(r['id'], 0.0)
        r['held_draft'] = pool_draft.get(r['id'], 0.0)          # == season.json 'proj' when W == 4
        r['has_proj'] = r['held_draft'] > 0.0

    def line(pool, pos):                                         # the last starter: counts[pos]-th best league-wide
        return sorted((pool.get(pid, 0.0) for pid in by_pos[pos]), reverse=True)[counts[pos] - 1]

    line_now = {pos: line(pool_now, pos) for pos in counts}
    line_draft = {pos: line(pool_draft, pos) for pos in counts}

    # ---- the market: this room's pot and ceiling at each position
    pot = collections.Counter()                                  # dollars above the $1 minimum, all picks
    pot_draft = collections.Counter()                            # same, picks that have a projection
    cap = {}
    for r in rows:
        pot[r['rpos']] += r['price'] - 1
        if r['has_proj']:
            pot_draft[r['rpos']] += r['price'] - 1
        cap[r['rpos']] = max(cap.get(r['rpos'], 0), r['price'])

    def shares(pos, pool, held_key, pot_d, lines, p):
        """pot share of each drafted player at pos: pot * PAR_held^p / sum over ALL NFL players of PAR^p."""
        b = lines[pos]
        denom = sum(max(0.0, pool.get(pid, 0.0) - b) ** p for pid in by_pos[pos])
        out = {}
        for r in rows:
            if r['rpos'] == pos:
                par = max(0.0, r[held_key] - b)
                out[r['id']] = pot_d[pos] * (par ** p) / denom if denom > 0 else 0.0
        return out, denom

    # ---- the bend, fitted once on draft night: rank-matched least squares against the room's prices
    def calibrate(pos):
        fit_rows = [r for r in rows if r['rpos'] == pos and r['has_proj']]
        if len(fit_rows) < 3: return (1.0, 0.0)                  # nothing to fit against: a straight line, flagged by sse 0
        prices = sorted((float(r['price']) for r in fit_rows), reverse=True)
        best = None
        for i in range(int(round((P_HI - P_LO) / P_STEP)) + 1):
            p = P_LO + i * P_STEP
            s, _ = shares(pos, pool_draft, 'held_draft', pot_draft, line_draft, p)
            model = sorted((1.0 + s[r['id']] for r in fit_rows), reverse=True)
            sse = sum((m - q) ** 2 for m, q in zip(model, prices))
            if best is None or sse < best[1]:
                best = (p, sse)
        return best

    bend, fit_sse = {}, {}
    for pos in counts:
        bend[pos], fit_sse[pos] = calibrate(pos)

    # ---- values
    info = {}
    for pos in counts:
        s_now, den_now = shares(pos, pool_now, 'held_now', pot, line_now, bend[pos])
        s_dn, den_dn = shares(pos, pool_draft, 'held_draft', pot_draft, line_draft, bend[pos])
        for r in rows:
            if r['rpos'] != pos:
                continue
            r['par_now'] = max(0.0, r['held_now'] - line_now[pos])
            r['par_draft'] = max(0.0, r['held_draft'] - line_draft[pos]) if r['has_proj'] else None
            r['now_uncapped'] = 1.0 + s_now[r['id']]
            r['now'] = min(cap[pos], r['now_uncapped'])
            if r['has_proj']:
                r['draft_night_uncapped'] = 1.0 + s_dn[r['id']]
                r['draft_night'] = min(cap[pos], r['draft_night_uncapped'])
                r['draft_night_source'] = 'model'
            else:                                                # no week-1 projection: the market is the only evidence
                r['draft_night_uncapped'] = float(r['price'])
                r['draft_night'] = float(r['price'])
                r['draft_night_source'] = 'market (no projection)'
        pos_rows = [r for r in rows if r['rpos'] == pos]
        info[pos] = {
            'bend_p': round(bend[pos], 2), 'fit_sse': round(fit_sse[pos], 1),
            'pot': pot[pos], 'pot_draft': pot_draft[pos], 'cap': cap[pos],
            'line_now': round(line_now[pos], 1), 'line_draft': round(line_draft[pos], 1),
            'leak_now': round(pot[pos] - sum(s_now.values()), 1),            # pot taken by undrafted / cut production
            'leak_draft': round(pot_draft[pos] - sum(s_dn.values()), 1),
            'cap_excess_now': round(sum(r['now_uncapped'] - r['now'] for r in pos_rows), 1),
            'denom_now': den_now,
            'worth_10_above': round(min(cap[pos], 1.0 + pot[pos] * (10.0 ** bend[pos]) / den_now), 1) if den_now else 1.0,
            'worth_25_above': round(min(cap[pos], 1.0 + pot[pos] * (25.0 ** bend[pos]) / den_now), 1) if den_now else 1.0,
        }
    return {'rows': rows, 'info': info, 'W': W, 'counts': counts, 'cap': cap, 'pot': dict(pot)}


def value_model(last_week, held='roster', **data):
    """Per-pick rows: player, pos, owner, paid, draft_night, now (+ uncapped numbers, PAR, flags)."""
    m = fit(last_week, held, **data)
    out = []
    for r in m['rows']:
        out.append({
            'id': r['id'], 'player': r['player'], 'pos': r['rpos'], 'owner': r['owner'],
            'paid': r['price'],
            'draft_night': round(r['draft_night'], 1),
            'now': round(r['now'], 1),
            'draft_night_uncapped': round(r['draft_night_uncapped'], 1),
            'now_uncapped': round(r['now_uncapped'], 1),
            'draft_night_source': r['draft_night_source'],
            'held_pts': r['held_now'],
            'par_now': round(r['par_now'], 1),
            'par_draft': None if r['par_draft'] is None else round(r['par_draft'], 1),
            'capped_now': r['now_uncapped'] > r['now'] + 1e-9,
            'surplus': round(r['now'] - r['price'], 1),
        })
    return out


def owner_table(picks):
    own = collections.defaultdict(lambda: {'paid': 0, 'draft_night': 0.0, 'now': 0.0})
    for x in picks:
        o = own[x['owner']]
        o['paid'] += x['paid']; o['draft_night'] += x['draft_night']; o['now'] += x['now']
    return [dict(owner=k, paid=v['paid'], draft_night=round(v['draft_night'], 1), now=round(v['now'], 1))
            for k, v in sorted(own.items(), key=lambda kv: -kv[1]['now'])]


if __name__ == '__main__':
    W = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    m = fit(W)
    picks = value_model(W)
    print('weeks played', W)
    for pos in m['counts']:
        print('%-3s %s' % (pos, m['info'][pos]))
    tests = ['Jaxon Smith-Njigba', 'Jahmyr Gibbs', 'Matthew Golden', 'Tetairoa McMillan', 'Puka Nacua',
             "Ja'Marr Chase", 'Christian McCaffrey', 'Josh Allen', 'Josh Jacobs', 'MIN DEF', 'Jake Bates']
    print('\n%-22s %-3s %4s %6s %6s %6s %7s %7s  %s' % ('player', 'pos', 'paid', 'held', 'parN', 'draft', 'now', 'nowRaw', 'draft source'))
    for t in tests:
        x = next(x for x in picks if x['player'] == t)
        print('%-22s %-3s %4d %6.1f %6.1f %6.1f %7.1f %7.1f  %s' % (t, x['pos'], x['paid'], x['held_pts'], x['par_now'],
              x['draft_night'], x['now'], x['now_uncapped'], x['draft_night_source']))
    print('\n%-8s %5s %7s %7s %8s' % ('owner', 'paid', 'draft', 'now', 'now-paid'))
    for o in owner_table(picks):
        print('%-8s %5d %7.1f %7.1f %+8.1f' % (o['owner'], o['paid'], o['draft_night'], o['now'], o['now'] - o['paid']))
    print('totals: paid %d  draft-night %.1f  now %.1f' % (sum(x['paid'] for x in picks), sum(x['draft_night'] for x in picks), sum(x['now'] for x in picks)))
    print('owners above what they paid:', sum(1 for o in owner_table(picks) if o['now'] > o['paid']))
    print('\ntop 20 now:')
    for x in sorted(picks, key=lambda x: -x['now_uncapped'])[:20]:
        print('  %-22s %-3s paid %3d  draft %5.1f  now %5.1f  (uncapped %5.1f)%s' % (x['player'], x['pos'], x['paid'], x['draft_night'], x['now'], x['now_uncapped'], '  CAP' if x['capped_now'] else ''))
    print('\nno-projection picks (draft-night = price, flagged):', [(x['player'], x['paid']) for x in picks if x['draft_night_source'] != 'model'])
    for pos in ('QB', 'TE', 'K', 'DEF'):
        print('%s now ladder:' % pos, [(x['player'], x['paid'], x['now']) for x in sorted(picks, key=lambda x: -x['now']) if x['pos'] == pos][:8])
    print('\nworth of a player 10 / 25 points above the line right now:',
          {pos: (m['info'][pos]['worth_10_above'], m['info'][pos]['worth_25_above']) for pos in m['counts']})
