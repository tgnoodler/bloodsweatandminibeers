#!/usr/bin/env python3
"""Ices owed, and what happens when the clock runs out. Reads and rewrites data/ice_due.json.

The rule: one week from the player's kickoff to post proof. Miss it and he owes a penalty Ice on top (two), with a
new one-week clock. Miss that and it doubles (four), one more week. Miss that and the league votes on whether he stays.

Each entry carries: stage (0 original, 1 penalty, 2 doubled, 3 vote), owed (1, 2, 4, 4), misses (the deadlines blown).
escalate() is safe to call every tick: it only writes when a deadline has passed. Run it by hand to see the list.
"""
import json, os, time, datetime
try: from zoneinfo import ZoneInfo; TZ = ZoneInfo('America/Chicago')
except Exception: TZ = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(ROOT, 'data', 'ice_due.json')
OWED = {0: 1, 1: 2, 2: 4, 3: 4}
LABEL = {0: 'ICE DUE', 1: 'OWES 2', 2: 'OWES 4', 3: 'VOTE TO REMOVE'}

def fmt(ms):
    d = datetime.datetime.fromtimestamp(ms / 1000, TZ)
    return d.strftime('%a %b %-d, %-I:%M %p')

def week_later(ms):
    """Seven days on, same wall-clock time. A flat 7*86400 drifts an hour across the DST change."""
    d = datetime.datetime.fromtimestamp(ms / 1000, TZ)
    n = (d + datetime.timedelta(days=7)).replace(tzinfo=None)
    n = n.replace(tzinfo=TZ) if TZ else n
    return int(n.timestamp() * 1000)

def escalate(now_ms=None):
    """Advance every unpaid entry whose deadline has passed. Returns the list; writes the file only on a change."""
    try: data = json.load(open(F))
    except Exception: return []
    now_ms = now_ms or time.time() * 1000
    changed = False
    for d in data['due']:
        d.setdefault('stage', 0); d.setdefault('owed', OWED[d['stage']]); d.setdefault('misses', [])
        while not d.get('done') and d['stage'] < 3 and int(d['due_ms']) <= now_ms:
            d['misses'].append(d['due']); d['stage'] += 1; d['owed'] = OWED[d['stage']]
            if d['stage'] < 3:
                d['due_ms'] = week_later(int(d['due_ms'])); d['due'] = fmt(d['due_ms'])
            changed = True
    if changed:
        tmp = F + '.tmp'; json.dump(data, open(tmp, 'w'), indent=1); open(tmp, 'a').write('\n'); os.replace(tmp, F)
    return data['due']

def penalties():
    """Penalty Ices owed beyond the original, by owner: {owner: n}. Paid or not, a blown deadline stays on the tally."""
    out = {}
    try: due = json.load(open(F))['due']
    except Exception: return out
    for d in due:
        n = OWED.get(int(d.get('stage', 0)), 1) - 1
        if n: out[d['owner']] = out.get(d['owner'], 0) + n
    return out

if __name__ == '__main__':
    for d in escalate():
        print(f"{d['owner']:7} wk{d['week']} {d['player']:22} {LABEL[d['stage']]:15} due {d['due']}{'  paid ' + d['paid'] if d.get('done') else ''}")
