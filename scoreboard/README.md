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
| `scoreboard/tape.json` | The prices of the bib, the last playoff seat and the 1 seed to the 5 seed through a game day, for the tapes on the Bib & Bubble Watch page (regular season only) | `live.py`, through `tape.py` |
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
  An Extra is a page named for the issue it follows (`issues/014-extra.html`, `"n": "014-extra"` in `issues.json`).
  It takes the card and The Minute in the menu until the next numbered issue, then sits between the two in Back
  issues, marked "Extra" where the others have a number.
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
`python3 scoreboard/test_build.py`. `test_tape.py` checks the price recorder, `tape.py`: `python3 scoreboard/test_tape.py`.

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

## End of Season Odds Tracker (`watch.html`)

**The name** (2026-12-12; his words: "on the menu change the name to end of season odds tracker. Get rid of the bib and bubble
watch"). The page was the Bib & Bubble Watch from 2026-12-06 until then, and its file, its `bbw` class names and the `n-bbw` link
class keep that history. A reader now meets one name: in the menu (`home/build/navbar.py`, stamp `bar7`), on the Scoreboard's link
to the page (`template.html`), and in the page's own title (and, until 2026-12-13, on its red plate). The name is eight letters longer than the old one, so three
sizes changed with it, all measured in WebKit: the five links need about 830px of bar, so the menu button takes over at 880px
(was 800); the list behind the button sizes its type to the screen, `min(19px, 4.6vw)`, because at 19px the name is 357px wide
and a 390px phone has 354px for it; the plate's name is `min(27px, 8.9vw - 14.5px)`, which leaves room for the Live badge and a
five-figure clock at every width from 320px; and under 430px the Scoreboard's link shows the name alone, since the line after
it would be cut off with dots. `test_build.py` holds all of it.

**The bib** (2026-12-13; his words: "Convert caddy suit to Bib"). The last-place card was "The caddy suit" for one day, from
his first words for the tracker. The owner cards and the note under the page had always said "the bib", so a reader met two
names for one thing. It is now the bib everywhere a reader looks: the card, the two sentences at the top, the share
picture's foot ("Last place wears the bib."), Thursday's sentence and the link preview (`odds-preview.jpg` was drawn again).
In the code the card's key is still `bib` and its class still `suit`.

**The plate came off** (2026-12-13; his words: "Remove the red banner on the EOSOT page"). The red plate at the top carried the
page's name, a Live badge and a clock. All three are gone, and so is the size rule the rename gave the plate. The page now
opens on the line that says the week and the next kickoff (`.ctr`, which `watch/check.js` reads), then the two sentences.
The name is in the menu and on the tab; the `h1` is still in the page for a screen reader and is drawn nowhere. Nothing a
reader needs went with the plate: the odds band has its own Live or replay badge, and that line says how many NFL games are on.

**Readings from before kickoff** (2026-12-13). The recorder takes a reading whenever the Rundown reports something, and on a
game day that can be hours before the first kickoff: on Sunday of Week 14 the first two were at 8:43 and 8:48 AM. The page had
taken every reading on a game day for part of its games. At 9 AM the week view said "Today's games were the last thing to
move the odds", and live tracking would have started the afternoon's paper at 8:43. `kick0()` now gives a day's first
kickoff. Live tracking leaves earlier readings off (`R` in `tape()`), so its paper starts at kickoff. `lull()` measures such a
reading from the last reading of an earlier day and says "Lineup and projection changes moved the odds before today's
games. The first kickoff is 12:00.", or "Nothing has moved these odds since Thursday." `tape.py` did not change.

**What moved the odds before kickoff, said during the games** (2026-12-13, 12:45 PM). Twenty minutes into the noon games the
bib card had one row, the kickoff row, while the six seed cards had four to eight. Two causes. The bib had made its big move
before kickoff (Sko -340 to -570: a starter listed out stayed in his lineup), and live tracking leaves those readings off. And
`moved()` gives a row only to a Rundown item about a man in the race or his opponent that moves a price a full point; in a
two-man race at long odds most items move it less. `preRow()` adds one row under the kickoff row during live tracking: "Lineup
and projection changes moved the odds before today's games.", with each man whose price changed, from the last reading of an
earlier day to the kickoff reading. `moved()` and `tape.py` did not change.

**The top of the page, and a picture to text** (2026-12-12, late; his words: "you can make the decision. I want the league
members to be sending to their other friends like holy shit look how cool this is. whatever you think makes this page do
that"). Four things came of it. None is his wording; all four were decided here and shown to him as pictures.

- *The odds go first.* The owner strip (`#bbwrail`) used to sit between the plate and the odds. It is one element, and
  `railHome()` moves it into `.rs` under the odds whenever there are odds to show, and back above `#bbwbody` for an
  owner's card or a settled season. `paint()` keeps its sideways scroll across the move.
- *The name shows once.* The band's own heading (`.om-h`) is gone. In its place `lede()` writes two sentences, each
  beside the man's face in his own ink: the favorite to finish last and wear the bib, and the favorite for the
  6 seed, the last playoff seat. A reader who has never heard of the league learns there what is at stake. The
  sentences read `HD`, which `tape()` fills as it draws each card's head, so a sentence and a head cannot name different
  men. A settled race reads "is locked into last place and will wear the bib" or "has clinched the 6 seed, the
  last playoff seat". The Live or replay badge moved to the row with the two buttons (`.om-t span`, where
  `watch/check.js` now reads it).
- *A picture of any card.* Under each graph is a share line (`.tp-sh`). `shrOpen()` shows a sheet with a 1080 by 1350
  JPEG that `drawOdds()` draws on a canvas in the reader's browser: the page's name and the time, the card's head at
  poster size, the card's own graph, and one line that says what the race is for. `qGraph()` does not draw the graph
  a second way. It reads the SVG string the card already holds with `DOMParser` and paints each mark in the page's
  order and colours, so the picture cannot drift from the graph. Share hands the file to the phone's share sheet
  (`navigator.share({files})`); where a browser cannot, the button saves the picture. Nothing is uploaded or stored.
  The steps are the Scoreboard's (see *Share cards* above), written again here because this page is one file. A seed
  that is clinched has no graph, so its picture is the man's face, his name and the card's sentence.
- *A link preview.* The page carries Open Graph tags and `odds-preview.jpg` (1200 by 630). The picture is at the top
  of the site and never under `img/`, which the watch lays back from its own snapshot when a push collides. It has no
  odds in it, so it does not go stale during the week. It does say "Live odds", so it comes down with `PAST` when the
  season is over.

Checked in Safari's engine by a probe that presses every share line and saves what the sheet shows: seven pictures
drew on live feeds, on a live rehearsal (`rh`), on a Sunday-night rehearsal with the suit locked (`sunnight`), and on
a test copy with two seeds forced to clinched. Not checked: a real phone, and the iPhone's own share sheet.

`watch.html`, at the top of the site, is seven tapes (who wears the bib, who gets the last playoff seat, who finishes in each seed from 1 to 5)
over the playoff bracket as it would be seeded this minute. It is one file, written by hand, and nothing in the build
makes it: it carries the site's bar, the service-worker tag and `loading=` on its pictures already, so `navbar.py`,
`repoint()` and `imgout.py` pass over it. The one thing the build does change is the bar itself, which `navbar.py`
restamps here as on every page when its `VER` is bumped (bar5 on 2026-12-06, when the page joined the bar across
the top, second after the Scoreboard). Readers reach it from that bar and from the Scoreboard. Its photos are
written `decoding="sync"`: the page writes new picture tags on every redraw, and Safari's engine can paint a loaded
photo as an empty box until it has decoded the file when the tag says `async` or says nothing. Chrome never shows
that, so a picture taken in Chrome is no proof for an iPhone.

**The tapes** (since 2026-12-12; for one day before that the two races were sportsbook boards). Until the regular
season is settled the page opens on two odds graphs, one a race. The code calls each one a tape, because the first
drawing was a chart recorder with paper and pens. That look was dropped the same day. The two graphs
now sit in one band of their own, *End of Season Odds Tracker* (his name for it, 2026-12-12: "let's change the name
to End of Season Odds Tracker"; it was first headed *The Odds Machine*), drawn like a betting app: black, dark cards, bold white type and
every price green in a cell of its own. No sportsbook's name, logo or mark is used, because the site is public. The
graph itself did not change. On the page the number is always called odds, never a price or a line; the code and
these notes still say price and line. *The bib* prices the man who is last and
every other man who can still finish there and is not under 1%, the likeliest first. *The 6 seed* is the last playoff seat. Until the evening of
2026-12-12 that was a race of its own, priced on getting in at all; now it is priced like every other seed (see
*A card for every seed* below). A price
is the page's own percentage written as a sportsbook line with no juice (`line()`: 75% is -300, 25% is +300, rounded
to 5 under 500, then 10, 50 and 100, and never past 19900). A man locked into last reads LOCK.

A tape is today and nothing older. It runs from the day's first reading, or from two hours back if that is
longer, to now, which is always under the pens at the right edge. Each man has a line in his own ink, drawn in steps
because a price holds until a reading changes it, and at its end a dot, his face, his name and his price in a cell. Under the chart,
*What moved the odds* lists the Rundown items that moved the race, newest first, each with the old price struck through
beside the new one. The five newest show; the rest wait behind a line that opens (a `<details>` whose open state is
kept in `OPENED`, the owner cards' own memory, so it stays open through a redraw). The list ends on where the odds
stood at kickoff. On a day with no reading the lines lie flat and the list says what moved the race
last and when the odds move next. Under the rows is the sentence for what each man needs. A man's ink is set by
where he stood when the week began, so it does not change hands with the lead.

The page can only price the moment it is looking at, so the cloud watch writes the prices down as the day goes.
`tape.py`, called by `live.py` once a pass inside a `try` of its own so that it can never cost the Rundown a pass,
takes a reading whenever the Rundown reports something (one for the pass before and one for that pass, so the move
between the two is that item's) and every five minutes while a game is on. A reading is `watch/ref.py --quick`, the
model's Python copy giving the same counts as the page, run off to the side on the feeds as they stood. It is kept
in `scoreboard/tape.json` as each owner's count of last places and of finishes in each playoff seed, with the `t` of every Rundown item first
seen on that pass. The page reads `tape.json` and `wire.json` twice a minute while a game is on, joins them by those
stamps, and ends every line on its own live figure. An item is credited with a move only if it is a score (a
touchdown, a lead change, a swing and the like, never an Ice warning), only if it is about a man still in that race or
the man he is playing, only if a price moved by a point or more, and only if the reading before it is fresh: two
minutes old at most, counting from `u`, the last moment a reading is known to have held. A row carries one Rundown
line, the likeliest cause of that man's move. 

**A card for every seed** (since 2026-12-12). Under the bib is a card for each playoff seed, the 1 seed to
the 6 seed (`SLOTS` in both copies of the model, the same as `SEATS`). A seed card prices every man on his chance of
finishing in exactly that seed (`sd` in the counts, `s1` to `s6` on the page and in a reading), shows the men at 0.5%
or better, six at most, and prints one line under its graph: the nearest score swing that changes who sits there
(`flips.sd`), or that no one owner's score does. One man can be the favorite on two cards. The 6 seed is the last
playoff seat. For a few hours it had a card of its own, *The last playoff seat*, priced on getting in at all;
Tanner's word on seeing it was "the last playoff seat should be the 6 seed right?", so it is a seed card like the
others. A man who is playing well can therefore see his odds on this card get longer, because he is climbing out of
6th. Under its graph `seatNote()` says the 6 seed is the last playoff seat, names who has clinched a seat and gives
every other man's chance of getting in, which is where the page still answers who makes the playoffs. Every card is
a `<details>` whose head names the **Favorite** (the likeliest man on it, with his odds) or reads **Settled** with
the man it is settled on. Settled is arithmetic and never the model's opinion: `sure[i]` is the man who finishes in
place `i` whatever is left to play (every other man is certain to finish above him or certain to finish below him);
the suit is settled on `sure[11]` and a seed on its own place. The suit and the 6 seed start open and the other
seeds start shut; what the reader opens or shuts is kept in `OPENED` under `card:<key>`, and the two buttons over
the cards, *Expand all* and *Collapse all*, set every card at once. The cards sit in two halves (the suit and seeds
1 to 3, then seeds 4 to 6): one under the other on a phone, side by side on a wide screen. `ref.py` writes the same
boards and heads (`board.seeds`, `board.head`, and `board.clinched` and `board.hunt` for the sentences under the
6 seed) and `check.js` compares them, with the order of the cards. `tape.json` is version 3: a reading is last
places and the six seeds, which add up to an owner's playoff seats, and a tape in an older shape is not carried on.

Once the season is settled the
tapes give way to the final seeds and a card naming the man in the suit. The tapes add nothing to the model: they
are drawn from the same percentages as the rest of the page.

**No man is the favorite for two seeds** (2026-12-12, twenty minutes after the tracker went live; his words: "John T is the
favorite for both the 4 and the 5 seed? it seems like these seedings aren't dynamic with each other?"). The odds were already
tied together: every play of the season puts each man in one seed, so a man's chances across the seeds come out of one pot.
What read as a fault was the head of each card, which named the man with the shortest odds on that card: John T was a hair
ahead of Hayden for the 4 seed (41.2% to 39.2%) and for the 5 seed (37.6% to 34.7%), so two cards named him. The heads now
come from one rule, `favs()` in the page and `favorites()` in `ref.py`. Every open seed is paired with every man who can finish
there, and the pairs are taken with the shortest odds first; a tie goes to the higher seed, then to the man higher in the
standings. A pair is taken if its seed and its man are both free and every other open seed could still be given a man of its
own, so no seed is left with nobody. A settled seed is its man's. The odds on the cards are unchanged. A card whose favorite
is not the man with its shortest odds says why in its first line ("John T is the favorite for the 4 seed, so the favorite for
the 5 seed is the next man, Hayden."), and `check.js` holds the page to `ref.json`'s `head` and `bump` for it. Two simpler rules
were not used. Calling the seeds from the 1 seed down names a man for the 4 seed when he is a hair ahead there and well ahead
for the 5. Shortest odds first with no look ahead can leave a seed with nobody (`test_build.py` has the case). The bracket and
the row of faces still show the standings as projected right now, which is a different question, so they can show two men the
other way round from the cards.

**The week, replayed when no game is on** (2026-12-12; his words: "when this page isn't live I want it to show the odds
throughout the week as a slow animation ... Then Sunday when it goes live goes to the live tracking. Then after SNF when it
stops it goes back to the progressive animation. Then during MNF it goes back to the live tracking."). Live tracking is the
graph as it was: today's readings, and it shows while a game is on and through the gaps of a game day (`onAir()`: a game day is
kickoffs within ten hours of each other, so Sunday's windows are one and a reader in another time zone gets the same answer).
At any other time once the week has kicked off (`wkMode()`), each graph is the week so far on one axis: the Tuesday it opened,
each game day shaded and given most of the width, and NOW at the right edge. `wkDraw()` replays it from the left on a loop: the
lines draw, a playhead carries the day and time, each man's odds and place in the list follow what they were at that moment, and
it rests 12 seconds on the odds as they stand (the page also opens on them, four seconds before the first pass; odds shown part of
the way along are grey, not green). One pass takes 10 seconds, 6 more for each game day the recorder has and 2 for
one it does not. The readings are the tape's own (`tape.py` keeps the whole week); the opening odds are the page's own play-out
with no score counted. A game day with no reading shows as one move at its
end, because the page only draws odds it has readings for. Under the graph the list covers the week, with the day on each line.
The band's badge reads Live or "Week 14 replay". No motion for a reader who has asked for less of it (the week is drawn
whole), and a rehearsal folder stands on the last frame unless the address adds `&rp=play`, or `&rp=0.4` to stop it part of
the way along. `ref.py` works out which graph shows a second time (`board.mode`) and `check.js` holds the page to it.
`odds-machine/week_gif.sh` on the Mac records the replay as a moving picture in Safari's engine.

**Thursday of Week 14, 2026, worked out afterwards** (2026-12-12; his words: "any odds that were changing live through that TNF
game to where they landed at the end of TNF"). The recorder went live two days after that game, so the page carries that
night's readings itself, in `PAST`, in `tape.json`'s shape. They were made on the Mac, not by the watch: every starter in MIN at
NE scored play by play from the NFL's public play-by-play (the nflverse file) by the league's scoring rules, which came out on
Sleeper's box score to the hundredth for all seven; then `watch/ref.py --quick` run on the feeds as they stood at each moment
`tape.py` would have taken a reading (the pass before and the pass of each of the Rundown's seven items that night, which are
still in `wire.json`, and every five minutes), with the feed taken to run 96 seconds behind the field, the middle of what the
Rundown's own times show. The lineups, and the projections of everyone who had not played, are Saturday night's, so the night
ends on the odds the page showed that Saturday. `past()` puts them in front of the recorder's readings when the week file says
Week 14 of 2026, was built after that night, and the two count the same number of runs; before `tape.json` exists they are the
whole tape, set the moment the week file arrives. The note under
the cards says the night was worked out afterwards. `test_build.py` checks their shape. Take `PAST` out once the season is over.
With readings through a game, a card can list a move from it while the odds finish where they began, so the line for a day off
now has three answers, not two: the game did not move these odds, the game moved them and they ended where they started (`stir`:
some reading that day stood a point or more from the day's first, at different odds), or the game was the last thing to move them.

**What that Thursday did to each race** (2026-12-12; his words: "since we know what moved the Thursday odds in general can we
state that in each card / seed ... as part of the historical review"). `PAST.why` holds one sentence a card. They were worked
out on the Mac, not by the page: the model run on the feeds at the final whistle with each of the seven starters put back at his
projection in turn (and, the other way round, with only him at what he scored), which says whose night moved whose odds; the two
ways agree to a few tenths of a point. The sentences were then written by hand and name only results both ways put first. The
projections in them are the week file's own from 6:36 PM that Thursday. Rhamondre Stevenson's 7.5 for John T against 15.3 was the
biggest mover on four cards. While that night is the last thing on the tape the sentence is the card's quiet line, in place of
"Thursday's game was the last thing to move the odds", followed by the next kickoff. Once a later game day is on the tape
(`pastRow()`), it is a line of its own above "Where the odds stood when the week began", with that night's own odds beside it:
kickoff struck through, the final whistle next to it. Live tracking shows today only, so it shows neither. `test_build.py`
holds the wiring and the sentences' shape. It goes when `PAST` goes.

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
- **The sentences.** The lines under each tape and on a man's card come from moving one owner's projection at a time,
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
should be empty. It compares the two races and the five seed cards as well: the men on each tape, their order, their lines and their opening
lines, which `ref.py` works out for itself (`board` in `ref.json`). `test_build.py` checks the rest: the bar, the photos (the Scoreboard's own, one per owner), and that
both copies carry the same constants. A change to the model goes in both copies. `test_tape.py` checks the recorder:
that `--quick` gives the same counts as the full run, which passes get a reading, and that a model run that hangs or
fails cannot stop the watch. A folder that also holds a `tape.json` (with `"now"`, the moment to draw it at) and a
`wire.json` rehearses a game day on the tapes.

**Not done yet.** From Week 15 the page shows the final seeds from Sleeper's records. If Sleeper adds playoff games
to those records, the seeds would move; check it when the playoffs start.

## Joining this up with the home build

The page reads three files from this folder (`wire.json`, `status.json`, `latest.json`). To hand the Scoreboard back
to the home build once its week rollover is fixed: stop both workflows, delete the fetch handler in `/sw.js` (leave
the file, so browsers pick up the change), and point the nav links back at `sunday.html`. To go the other way and
retire the home build's Scoreboard, have it stop writing `sunday.html` and `wire.json`.

### The rate a race is called at

A card on the End of Season Odds Tracker reads Favorite, then Called, then Settled. Called is a rate and Settled is arithmetic. A race is called for a man once his chance reaches 99.5% (`CALL` in `watch.html`), which is where the odds stop at −19900, and the call is taken back only if his chance falls under 95% (`HOLD`), judged against the week's readings, so a man sitting on the line does not flip between the two words. Settled is unchanged: nothing left to play can change who finishes there. The model and its Python copy are not touched; the call is made where the card is drawn.

## The playoff weeks (15 to 17)

The site follows the owners still playing for the jacket and nobody else (Tanner, 2026-12-15). There is no $50 for high
score in these weeks, and an owner who is out, or on a bye, cannot be Iced.

`build.playoffs()` reads Sleeper's winners bracket: the games on the way to the title, the seeds, the byes, and `in`, the
owners with a game this week. The losers bracket and the third and fifth place games are never shown. The games come off
the bracket because Sleeper's own list for Week 15 still had six ordinary games two days before kickoff.

- The Scoreboard draws those games and a card for the byes. The high score has no money on it.
- The Rundown (`engine.py`) follows only the owners in `po.in`, which `build.py` writes to `week.json`.
- The Ice Radar gets the same owners from `radar.title_race()` in `MBM_TITLE_RACE` and spaces their faces evenly round the
  dial. It still reads all twelve rosters to know who is a free agent.
- The weekly report card lists only those owners.

Rehearse a round with `python3 scoreboard/playoff_preview.py 1 out.html` (2 for the semifinals, 3 for the title game).

**The Front Office stops at Week 14.** The end-of-week step builds it for the last finished regular-season week. If that build fails and the radar moves on to the next week, the step still owes the missed week and builds it on its next try (`week_owed()` in `radar.py`). To start the week job by hand, add a line to `.github/wake-week.txt` and push.
