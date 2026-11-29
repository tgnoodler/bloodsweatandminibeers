#!/usr/bin/env python3
"""Rundown color: a livelier line for the big moments, written by Claude.

The engine decides what happened and writes the plain line. For the events worth it (a lead change, a game ended, an
Ice called or dodged, a touchdown with a tag on it) this asks Claude for one deadpan sentence saying the same thing,
and uses it only if it passes a strict check: the same owners, the same player, exactly the same numbers, one
sentence, no longer than a Rundown card holds. Anything else, or any delay or error, and the plain line stands.

It does nothing without ANTHROPIC_API_KEY (a repository secret, passed in by scoreboard-live.yml) and the anthropic
package. It is called once per new event, before the event is first published, because the page keys each card on
its text.

  python3 scoreboard/color.py --try     rewrite the newest eligible lines in scoreboard/wire.json and print both
"""
import json, os, re, sys, time

MODEL = 'claude-opus-5-5'
TIMEOUT = 6.0                   # seconds; the engine looks again every 20, so a slow answer is dropped
PER_PASS = 3                    # most lines rewritten in one pass of the engine
LIMIT = 170                     # characters, with the score and clock a touchdown line carries
TAGS = ('defense', '40+ yards', 'first of the week', 'hat trick', 'grand slam', 'fistful', 'six-pack', 'vulture', 'garbage time', 'off the schneid')
SCORE = re.compile(r'\. ([A-Z]{2,3} \d+, [A-Z]{2,3} \d+, [^.]*\.)$')       # ". DEN 5, PIT 23, Q2 1:15." on touchdown lines

SYSTEM = """You write single lines for the live ticker of a 12-team fantasy football league's website, in the voice of a deadpan newspaper wire. The league's rule: a starter who finishes at zero or below costs his owner a Smirnoff Ice ("Iced"). Owners are named by first name.

You are given one plain line the scoring engine wrote. Rewrite it as ONE sentence that says exactly the same thing with more life. Rules, all of them hard:
- Keep every name exactly as written: every owner, the player.
- Keep every number exactly as written and add no other number, digit or spelled out.
- Add no fact: nothing about the player's season, team, opponent, past games, injuries or weather that the line does not state.
- Dry and specific, not hype. No exclamation marks, no emoji, no quotation marks, no hashtags.
- At most 120 characters.
Reply with the sentence only."""

_client = None


def enabled():
    return bool(os.environ.get('ANTHROPIC_API_KEY'))


def client():
    global _client
    if _client is None:
        import anthropic
        _client = anthropic.Anthropic(timeout=TIMEOUT, max_retries=0)
    return _client


def eligible(e):
    k = e.get('kind')
    if k in ('lead', 'ender', 'confirmed', 'averted'):
        return True
    return k == 'td' and any(t in (e.get('text') or '') for t in TAGS)


def split(text):
    """A touchdown line ends with the game's score and clock, which the page keeps current: leave that part alone."""
    m = SCORE.search(text)
    return (text[:m.start()] + '.', ' ' + m.group(1)) if m else (text, '')


NUM = re.compile(r'\d+(?:\.\d+)?')


def passes(plain, new, names):
    """The rewrite must carry the same names and exactly the same numbers, in one short sentence."""
    if not new or '\n' in new or len(new) > LIMIT or any(c in new for c in '!"“”#'):
        return False
    if sorted(NUM.findall(plain)) != sorted(NUM.findall(new)):
        return False
    has = lambda n, s: re.search(r'(?<![A-Za-z])' + re.escape(n) + r'(?![A-Za-z])', s) is not None
    if any(has(n, plain) != has(n, new) for n in names):
        return False
    if re.search(r'\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|first|second|third|fourth|twice|thrice|double|triple)\b', new, re.I) and \
            not re.search(r'\b(first|second|third|fourth)\b', plain, re.I):
        return False                                # a number or an ordinal smuggled in as a word
    return True


def rewrite(e, owners):
    """The colored line for event `e`, or None to keep the plain one. Never raises."""
    try:
        if not enabled() or not eligible(e):
            return None
        plain = e['text']
        head, tail = split(plain)
        names = list(owners) + ([e['p']] if e.get('p') else [])
        r = client().beta.messages.create(
            model=MODEL, max_tokens=2000,
            output_config={'effort': 'low'},
            betas=['server-side-fallback-2026-07-01'], fallbacks='default',
            system=SYSTEM,
            messages=[{'role': 'user', 'content': head}])
        if r.stop_reason != 'end_turn':
            return None
        new = ''.join(b.text for b in r.content if b.type == 'text').strip()
        if not passes(head, new, names):
            return None
        if not new.endswith(('.', '?')):
            new += '.'
        out = new + tail
        return out if len(out) <= LIMIT + len(tail) and out != plain else None
    except Exception as ex:
        print('color skipped:', repr(ex)[:160])
        return None


def apply(events, owners):
    """Rewrite the lines of up to PER_PASS new events in place, keeping the engine's own line as 'plain'."""
    done, started = 0, time.time()
    for e in events:
        if done >= PER_PASS or time.time() - started > 2.5 * TIMEOUT:
            break
        new = rewrite(e, owners)
        if new:
            e['plain'], e['text'] = e['text'], new
            done += 1
    return done


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    W = json.load(open('scoreboard/week.json')); feed = json.load(open('scoreboard/wire.json'))
    owners = list(W['owners'].values())
    if not enabled():
        print('No ANTHROPIC_API_KEY here: the Rundown keeps its plain lines.'); sys.exit(0)
    picks = [e for e in feed['ev'] if eligible(e)][:6]
    for e in picks:
        new = rewrite(dict(e, text=e.get('plain') or e['text']), owners)
        print('PLAIN:', e.get('plain') or e['text']); print('COLOR:', new or '(kept plain)'); print()
