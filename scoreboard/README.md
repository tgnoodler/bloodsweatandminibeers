# The cloud Scoreboard

Everything in this folder runs on GitHub, with no home computer involved. It exists because the regular build's
Scoreboard (`sunday.html`) and Rundown (`wire.json`) did not move on to the new week, and the regular build rewrites
those two files on every run, so they cannot be fixed in place from here.

## What it makes

| File | What it is | Written by |
| --- | --- | --- |
| `/scoreboard.html` | The Scoreboard page for the current week | `build.py` |
| `/index.html` (parts of it) | Its scoreboard kept on the same week, in place; the week in its labels; and the newsletter card, when the newest issue was published from the cloud | `build.py` |
| `scoreboard/issues.json` | The issues of the newsletter that were published from the cloud, with what their home-page card says | by hand, when one is published |
| `scoreboard/week.json` | The week's matchups, lineups, projections, kickoffs | `build.py` |
| `scoreboard/wire.json` | The Rundown: touchdowns, zeros, Ices, lead changes | `live.py` |
| `scoreboard/status.json` | Ice count and warnings for the page's top bar | `live.py` |
| `scoreboard/state.json` | The engine's memory between runs | `live.py` |
| `scoreboard/latest.json` | Whether the weekly report picture is ready | `build.py` |
| `/report.html` | The Weekly Report page, on the newest card | `report.py` |
| `recap/wkN.html`, `.png` | The week's report card, if the home build has not drawn it five hours after the last kickoff | `report.py` |
| `/sw.js` | Sends `/sunday.html` visitors to `/scoreboard.html`, and `/recap.html` to `/report.html` | by hand |

## How it runs

- **Scoreboard week** (`.github/workflows/scoreboard-week.yml`, twice an hour, and straight after any push that
  changes `index.html` or `office.html`) runs `build.py`. It moves the page to the new week 12 hours before the
  first kickoff, refreshes it when rosters, kickoff times or projections change (a starter ruled out on Sunday
  morning), and keeps every Scoreboard link on the site pointed at `scoreboard.html`.
- **The home page has two writers.** The home computer rebuilds `index.html` and `office.html` from scratch when a
  week's last game ends. That copy has last week's scoreboard, links to `sunday.html`, and only the issues of the
  newsletter that were made on the home computer. `build.py` then puts its own pieces back: the scoreboard, the
  links, the week in the labels, and any issue listed in `issues.json`. It changes nothing else on the page, and
  running it twice changes nothing more.
- **Scoreboard live** (`.github/workflows/scoreboard-live.yml`) runs `live.py`. GitHub starts scheduled runs hours
  late (in this repo, about one run every six to ten hours whatever the schedule says), so the live watch does not
  depend on the schedule. A run that finds a kickoff within 16 hours stays up: it naps until game time, reads Sleeper
  every 20 seconds while games are on, commits the Rundown as things happen, and before GitHub's six-hour limit
  starts its own replacement and checks that it came up; if it did not, it keeps the watch and tries again every
  two minutes. It is started three ways: the schedule, the Scoreboard
  week job, and every push of a build from the home computer. Only the oldest run keeps the watch.

`color.py` gives the Rundown's big moments a livelier line written by Claude (lead changes, games ended, Ices called or dodged, tagged touchdowns). It needs the repository secret `ANTHROPIC_API_KEY` and does nothing without it. A rewrite is used only if it has the same names and exactly the same numbers as the engine's line; the engine's own line is kept on the event as `plain`. The workflow **Rundown color test** tries it on the newest lines without publishing.

`report.py` is called by `build.py`; it needs Chrome, which GitHub's runners have, to take the card's picture.

`engine.py` holds the rules and makes no network calls. `test_engine.py` replays a made-up game day through it:
`python3 scoreboard/test_engine.py`. `test_build.py` checks what `build.py` puts back on a rebuilt home page:
`python3 scoreboard/test_build.py`.

## The rules the engine applies

- **Touchdown:** a starter's touchdown count goes up in Sleeper's stats. Tags: 40+ yards, first touchdown of the game
  (Sleeper's own flag), first of the week, hat trick / grand slam / fistful (3 / 4 / 5 by one player), vulture (a
  back who is not his team's lead rusher in that game), off the schneid (an owner's first of the week, in the 4th
  quarter), garbage time (4th quarter, 22 or more apart).
- **Zeros:** a starter at zero or below goes on the radar late in the 1st quarter (7:30 left). Ice watch at the
  start of the 3rd, Warning at the start of the 4th, Off zero when he scores, Ice averted if that was after a warning.
- **Below zero:** a starter's score drops and lands under zero, at any point in his game. A card each time, with
  the mistake that did it when his stat line shows one from the last three minutes (a missed field goal or extra
  point, an interception, a lost fumble; for a defense, the points it has allowed). It puts him on the radar at
  once, and the Ice watch and Warning lines carry his number instead of "zero".
- **Iced:** zero or below 90 seconds after his game goes final. A starter on a bye counts from the week's first
  kickoff, an empty slot from the last. A lineup change withdraws it; a later stat correction overturns it.
- **Injury:** a starter at zero whom Sleeper lists as Out, Doubtful or on IR during his game.
- **Lead change:** the lead passes from one owner to the other. If the owner passed has nobody left, it is final.
- **Swing:** the 60 percent favorite changes without a lead change.

## Share cards

A tap on any card in the Rundown draws that line as a picture (1080 by 1350) and hands it to the phone's share sheet,
so it can be texted. The picture is drawn in the reader's browser by `drawCard()` in `template.html`, from the same
fields the card uses and the photos already on the page; a player's picture comes from Sleeper at its larger size
when it answers. Nothing is uploaded or stored, and the build does nothing for it. Where a browser cannot share a
file, the button saves the picture instead. A new kind of line needs an entry in `cardSpec()`, or its picture falls
back to the line's own sentence.

## Bib & Bubble Watch

`watch.html`, at the top of the site, is the playoff bracket as it would be seeded this minute, the owners who can
still take a seat, and the owner who is wearing the bib. It is one file, written by hand, and nothing in the build
makes it: it carries the site's bar, the service-worker tag and `loading=` on its pictures already, so `navbar.py`,
`repoint()` and `imgout.py` pass over it. The one thing the build does change is the bar itself, which `navbar.py`
restamps here as on every page when its `VER` is bumped (bar5 on 2026-12-06, when the page joined the bar across
the top, second after the Scoreboard). Readers reach it from that bar and from the Scoreboard. Its photos are
written `decoding="sync"`: the page writes new picture tags on every redraw, and Safari's engine can paint a loaded
photo as an empty box until it has decoded the file when the tag says `async` or says nothing. Chrome never shows
that, so a picture taken in Chrome is no proof for an iPhone.

**The bracket.** The six seeds are drawn as the bracket they would play: the two first-round games (4 v 5 and
3 v 6, Week 15), the semifinals, where the 1 seed meets the winner of 4 v 5 and the 2 seed the winner of 3 v 6
(Week 16), and the title game (Week 17), which is for the jacket. That is the shape of Sleeper's own bracket for
this league (its `winners_bracket` feed has the 1 seed waiting for the winner of the 4 v 5 game), and the weeks are
`REG + 1` to `REG + 3` because the league plays one week a round. A first-round line carries the owner's chance of
a seat where a score would go. The tree is laid out by hand: each slot is placed by a `top` in the styles
(`.t-a`, `.t-wa` and so on) and the lines are one drawing laid over them, so those tops and the numbers in the
drawing's path move together or not at all.

**The door.** The Scoreboard carries a slim bar under the median strip that opens the page. The bar is in
`template.html` hidden, and the Scoreboard shows it only once `watch.html` answers (it asks when it loads, then every
five minutes). So the bar goes away by itself if the page is taken down.

**Where the numbers come from.** Everything is worked out in the reader's browser, from `scoreboard/week.json` (the
week, the owners, each starter's team and projection) and three of Sleeper's public feeds: the rosters for the
records, the week's matchups for lineups and points, and the NFL game clocks. It never asks for the league file. It
looks again every 20 to 60 seconds, and stops while the tab is hidden.

- **Seeds.** Once a game has kicked off, each owner's score is projected by the Scoreboard's own rule (points so far,
  plus each starter's projection for the share of his game still to play), and the week is scored the league's way: a
  game against the opponent and a game against the median. The seeds are the standings that result, ties to total
  points. Before the first kickoff and after the last whistle they are the standings as they are.
- **Percentages.** The rest of the regular season is played out 20,000 times. The week in play is drawn around each
  owner's projection, tighter the less he has left to play; later weeks are drawn around his season average, pulled a
  little toward the league's. The random numbers come from a fixed seed, so every reader with the same scores sees
  the same percentages. The arrows compare them with the same run made from the week's opening projections.
- **Clinched, out, locked in.** Said only when it is arithmetic: no run of results could change it.
- **The sentences.** "Closest call" and the lines under each owner come from moving one owner's projection at a time,
  a tenth of a point a step, until the six or the bib changes hands. Each such flip also records which of his own
  two results changed on that very step (`at`), so a sentence about a line one owner holds for another can say what
  the points do: "If Ethan finds 51.1 to beat Craig, the bib moves to Craig."
- A week that is over but not yet in Sleeper's records is counted from its final scores, so the page does not go
  back a week on a Tuesday morning.

**Owner cards.** Every owner on the page is a link, and the row of faces under the title has all twelve in seed
order. The tile at the left of that row does not slide with the faces: on the bracket it reads "All 12", and on a
card it turns gold and reads "Back", so the way back to the bracket is on screen whichever card is open.
`watch.html#ty` (the first name in small letters, `john-t` for John T) opens his card: his seed, record and
points; his chance of a seat, a bye and the bib; a strip showing how often he finishes in each of the twelve places;
and then one block for each thing still open for him, which the reader taps to open.

- **The seat, the bye, the bib.** His chance by the record he finishes on, and what his own results settle whatever
  anyone else does ("Locks his seat with 2 more wins from his last 4 results"). A word where a percentage would be
  (In, Out, Safe) is arithmetic.
- **The week.** His game and the median cut as they stand, how often he wins each, and what each of his four possible
  weeks does to his chance. Once the week in play is final this looks ahead to the next one.
- **Who he needs.** The other results of that week that move his chance most: the games, and each owner against the
  median cut. His own opponent is left out, and so is any result that is all but decided.
- **The week after**, and **the $50** for an owner with a real chance at the week's high score.

For this the 20,000 plays also keep, for every owner, where he finished, who he met in the first round, his chance by
finishing win total, and his chance given each result of the first week not yet decided. `ref.py` keeps the same
counts and `check.js` compares every one of them. `ref.py` also stops if the arithmetic and the plays ever disagree:
a win total marked certain has to be certain in every play that reached it.

**Checking it.** The model is written twice: in the page, and in `watch/ref.py`. They must agree run for run.
`watch/freeze.py a` saves one moment of the feeds into `watch/fixtures/a` (ignored by git), `watch/variants.py`
makes the other moments of a week from it (before kickoff, final, records behind, season over), and `watch/ref.py`
writes `ref.json` for each. Serve the repo from its top folder, open
`watch.html#fx=scoreboard/watch/fixtures/a` (the page then reads that folder instead of the live feeds), load
`watch/check.js` and run `bbwCheck()`: it lists every number where the page and the Python copy differ, and the list
should be empty. `test_build.py` checks the rest: the bar, the photos (the Scoreboard's own, one per owner), and that
both copies carry the same constants. A change to the model goes in both copies.

**Not done yet.** From Week 15 the page shows the final seeds from Sleeper's records. If Sleeper adds playoff games
to those records, the seeds would move; check it when the playoffs start.

## Joining this up with the home build

The page reads three files from this folder (`wire.json`, `status.json`, `latest.json`). To hand the Scoreboard back
to the home build once its week rollover is fixed: stop both workflows, delete the fetch handler in `/sw.js` (leave
the file, so browsers pick up the change), and point the nav links back at `sunday.html`. To go the other way and
retire the home build's Scoreboard, have it stop writing `sunday.html` and `wire.json`.
