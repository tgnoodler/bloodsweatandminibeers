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

The Scoreboard carries a slim bar under the median strip that opens `watch.html`, the Bib & Bubble Watch. The bar is
in `template.html` hidden, and the page shows it only once `watch.html` answers (it asks when it loads, then every
five minutes). So the bar can ship before the page, and it goes away by itself if the page is taken down.

## Joining this up with the home build

The page reads three files from this folder (`wire.json`, `status.json`, `latest.json`). To hand the Scoreboard back
to the home build once its week rollover is fixed: stop both workflows, delete the fetch handler in `/sw.js` (leave
the file, so browsers pick up the change), and point the nav links back at `sunday.html`. To go the other way and
retire the home build's Scoreboard, have it stop writing `sunday.html` and `wire.json`.
