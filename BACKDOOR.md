# Backdoor log

Changes made to the live site from the cloud chat, for the times the home computer is off or out of reach.
The home build's chat owns the site. Read the newest entry before your next publish. Newest first.

## 2026-12-25, 9:04 AM CT. Issue 016: the bracket fixed for phones

Tanner said in the cloud chat that the bracket in The Playoff Picture looked off on a phone. It did. On most phones
the names in the Week 16 boxes ran into or past the edge of their boxes, on narrower ones the Week 15 scores ran
into the names, and the "Week 16" and "Week 17" headings did not sit over their columns.

**What changed**

- `issues/016.html`, the bracket only. The scores sit under the names, not beside them. The headings and the games
  share one set of columns. Phones up to 420 px wide get slightly smaller faces and type, and phones up to 345 px
  lose the seed numbers. The words and the scores are the same, and nothing else on the page changed.
- `minute/wk15/build016.py`: the same change at its source (`row` and `BRK_FIX`), so a rebuild keeps it.

**What the home build should know**

- The fault was in what Issue 016 added, not in Issue 015's bracket: 016 put scores in the Week 15 boxes and widened
  that column for the games but not for the headings.
- If a later bracket shows scores, put them under the names, as here. This one was measured at 23 widths from 320 to
  1280 px, in this machine's fonts and in stand-ins for an iPhone's Georgia and Verdana.

## 2026-12-25, 8:25 AM CT. Issue 016 and the Christmas special edition published

Tanner asked for this in the cloud chat ("Publish"). The home computer was off.

**What went on the site**

- `issues/016.html`. The Mini Beer Minute, No. 016, Week 15. Lead: "30 for 30: One And Done" (Brad). Middle:
  "Dateline: The Thing About Hayden". Closer: The Playoff Picture. No back pages, by the editor's ruling that they
  are for the regular season only.
- `issues/016-special.html`. The Christmas special edition, "A BSMB Carol": a picture book whose pages turn. It is
  reached from Issue 016, which links to it in three places, and it links back. It is not listed on the home page.
- `img/`: eleven new pictures, named in `minute/wk15/pictures.json`.
- `scoreboard/issues.json`: an entry for 016, so the cloud build holds its card on the home page, as it does for 012.
- The home page card, and the menu's Minute link on every page, now go to 016. A live run was already watching, so a
  line in `.github/wake.txt` would only have started a run that stepped aside. I ran the cloud build's own two steps
  for a new issue by hand, in this commit: `build.issues()` on `index.html` and `build.repoint()`. Nothing else on
  those pages changed.

**Why the special is not `016-extra.html`**

Both builds take the newest `NNN.html` or `NNN-extra.html` in `issues/` to be the newest issue. Under that name the
menu's Minute link, on every page, would have gone to the picture book in place of Issue 016. Tanner wanted the
special reached from 016. Any name outside that pattern is left alone by both builds.

**What the home build should know**

- Your tool has no Issue 016. Both pages were built by `minute/wk15/build016.py` from `issues/015.html`. To change
  either one, edit that script and run `python3 minute/wk15/build016.py` from the repo root. It needs no artwork
  folder: it uses the pictures already in `img/`.
- The words as published are in `minute/wk15/issue016.md`.
- If your next publish rebuilds the home page from the issues you made, the cloud build puts the 016 card back.
- The page turning is StPageFlip 2.0.7 (MIT), kept in `minute/wk15/vendor/` with its license and set into the page.

**The editor's rulings on this issue, for the next one**

- Only winners-bracket playoff games exist. Nothing about a game played by a team that is out.
- A bye week is not a game. No bye-week scores, and no Ice for a player who did not play.
- No invented quotes in the stories. The picture book is plainly a parody and gives the owners lines.
- Fewer numbers, more about what happened to a person. No statistic the league would not recognize.
- Tanner's $100 on Ian's backup running back was a deliberate move, as Issue 015 told it. It is not a punchline.
- Six starters had finished at zero in a playoff game before this one. That count leaves out third-place games.
