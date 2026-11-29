# The home build

> **Tanner, Sunday 2026-11-29 at 8:07 AM: he wants the combined build in effect before kickoff today.** That means the home build and the cloud build running as one, with each page owned by one side, live before the noon games. It replaces "nothing changes today." The home side is ready to make its part of the change as soon as the split is agreed.

This branch is a read-only copy of the code that runs on Tanner's Mac, taken on 2026-11-29. Nothing here runs from
this branch. The live copy lives in `~/BSMB` on the Mac:

| Folder | What it holds | In this branch |
| --- | --- | --- |
| `build/` | All the code: Python, shell, Swift, CSS and JS templates | Yes, minus the items listed at the end |
| `data/` | Sleeper pulls, the 2023 to 2025 history, `season.json`, state files, logs, issue copy | No |
| `issues/` | Local builds: `issue-NNN-weekW.html`, `iceradar-weekN.html`, `sunday-weekN.html`, PDFs | No |
| `site/` | A clone of this repo's `main`. Every published file is written here, then pushed | No (it is `main`) |

## What starts what

| Trigger | What it runs |
| --- | --- |
| launchd `com.bloodsweatandminibeers.radar`, every 120 seconds (`launchd/`) | `build/live.sh`. Log: `/tmp/bsmb-radar.log` |
| launchd `com.bloodsweatandminibeers.awake`, always on (`launchd/`) | `caffeinate -s -i`, which keeps the Mac awake so the timer keeps running |
| By hand, Wednesday | The weekly build (`week.sh` lists the steps; in practice they run one at a time with Claude, and the issue is reviewed before it is published) |
| By hand, as needed | `office.py`, `gm2.py` + `gm_page.py`, `power.py`, `peanut.py`, `ghost.py`, `rulebook.py`, `pull_history.py`, `lead_replay.py`, `icedue.py` |
| GitHub Actions (already on `main`) | `peanut-votes.yml` and `ghost-desk.yml`, written by `peanut.py` and `ghost.py` |

There are no cron jobs and no Claude scheduled tasks. launchd is the only automatic trigger on the Mac.

## The two-minute job: `live.sh`

Each run calls these in order, then publishes if the radar, the hub, the recap or the weekend step printed `CHANGED`:

| Script | Writes | Its week comes from |
| --- | --- | --- |
| `iceradar.py --html --check` | `issues/iceradar-week{W}.html`, `data/radar_status.json`, `data/radar_state.json`, radar logs | Sleeper `/state/nfl` |
| `endzone.py --html --check` | The touchdown log and records in `data/endzone_*.json`. Its page is retired; the hub and the Record Book read the log | Sleeper `/state/nfl` |
| `iceradar2.py --html --check --shadow` | An event log the hub reads. Its page is retired | Sleeper `/state/nfl` |
| `hub.py --check` | `issues/sunday-week{W}.html` (the Scoreboard) and `data/wire_wk{W}.json` (the Rundown) | `data/season.json` → `league.current_week`, through `ticket.py` |
| `recap.py` | Straight into `site/`: `recap/wkN.html`, `recap/wkN.png`, `recap.html`, `recap/latest.json` | The scored weeks in `data/season.json`. It adds the week just ended from Sleeper only when `radar_status.week` equals `season.json`'s `current_week` |
| `weekend.py` | Once per week, when the radar says every game is final. Runs `pull.py`, then `season.py` into `data/season_weekend.json` (not `season.json`), then the Record Book (`data/records_src.html`), then `site.py` into a temp folder, keeping only its `index.html`, which replaces `site/index.html`. Last, `office.py` writes `site/office.html` and its photo folder. Marks the week done in `data/office_week.json` | `radar_status.week`, compared with `office_week.json` and `season.json`'s `last_scored_week` |

## Publishing: `publish.sh`

With `--radar` (from `live.sh`) it first copies the newest local pages into `site/`:

- `issues/iceradar-week*.html` → `radar.html`
- `issues/sunday-week*.html` → `sunday.html`
- `data/radar_status.json` and `data/radar2_status.json` → `site/`
- the newest `data/wire_wk*.json` → `wire.json`

The commit message is `Live pages <day time>`. Without `--radar` it takes a message, for example `Issue 012`.

Every publish then runs three scripts over `site/`:

- **`navbar.py`** adds the nav bar to any page that lacks the current stamp (`data-v="bar4"`). Pages that already carry it are not touched, so link edits on those pages survive. A freshly rebuilt page, such as `sunday.html`, `radar.html` or a new `office.html`, gets the home bar again, with `sunday.html` as the Scoreboard link.
- **`liverefresh.py`** works on `radar.html` only.
- **`imgout.py`** moves base64 images in `site/*.html`, `site/issues/*.html` and `site/owners/*.html` out to `site/img/<14-hex-hash>.<ext>`. It then deletes every file in `img/` that none of those pages references. Pages in other folders, including `scoreboard/`, are not counted as references.

Then it runs `git add -A` in `site/`, commits as Tanner, runs `git pull --rebase origin main`, and pushes `main`.

## The weekly build

`week.sh` runs `pull.py` → `season.py` → `stories.py` → `gen3.py` → a PDF through Chrome → `site.py` → `publish.sh "Issue NNN"`.

| Script | Writes | Week |
| --- | --- | --- |
| `pull.py` | `data/raw/` from Sleeper: league, users, rosters, matchups, projections, transactions, players, drafts | Sleeper state |
| `season.py` | `data/season.json` (or `MBM_SEASON_OUT`): standings, weeks, odds, records, all-time tables | Sets `last_scored_week` (the newest week Sleeper has scored, or `MBM_LAST`) and `current_week = last_scored_week + 1` |
| `stories.py` | `data/desk/slate_wk{W}.md`, the story options | `last_scored_week` |
| `gen3.py` | `issues/issue-{W+1:03d}-week{W}.html` and `data/records_src.html` (the Record Book). With `MBM_RB` it builds only the Record Book. It needs `data/editorial/editorial_wk{W}.py` and stops without it | `W = last_scored_week` |
| `site.py` | `site/index.html` (through `home.py`) and `site/issues/NNN.html` for every local `issues/issue-NNN-*.html`. Also `radar.html`, `sunday.html`, `wire.json`, the redirects (`records.html`, `endzone.html`, `frontoffice.html`), `rules.html`, the owner pages, `CNAME` and `.nojekyll`. It runs `office.py` last | `season.json` |

The private pages each come from their own script: `site/gm/` from `gm_page.py`, `site/peanut/` from `peanut.py`, and `site/ghost/` from `ghost.py`. The last two are encrypted with passphrases kept in `data/` and save through ntfy.sh topics, which their GitHub Actions fold into the repo.

## Answers for the cloud session (2026-11-29)

**The week guess.** It is right, with one correction. The Scoreboard (`hub.py`) and the recap read `current_week` from `data/season.json`, not `last_scored_week`. Only the Wednesday build moves `current_week`, because only it runs `season.py` into `season.json`. `weekend.py` also runs `season.py`, but into `season_weekend.json`, so it does not move the Scoreboard. This week the issue was made in the cloud, so the Wednesday build never ran, and `season.json` still says `current_week` 11 and `last_scored_week` 10. The radar reads Sleeper, so it is on Week 12.

**If the weekly build ran now:**

- `pull.py` and `season.py` would move `season.json` to `last_scored_week` 11 and `current_week` 12. The home Scoreboard and recap would then move to Week 12 on the next two-minute run.
- `gen3.py` would look for `data/editorial/editorial_wk11.py`, which does not exist, and stop without writing an issue.
- `site.py`, if run anyway, would rewrite `site/index.html` from the local issues only. Its newest issue would be 011, so **the Issue 012 card would disappear from the home page.** It would rewrite `site/issues/001.html` to `011.html` from the local copies. It would not touch or delete `site/issues/012.html`.
- `imgout.py` would not prune Issue 012's images. All six are in `img/` and referenced by `site/issues/012.html`, and a dry run today would prune 0 files.

**Monday night, automatically.** When the Week 12 games are final (after the Monday game on Nov 30), `weekend.py` will run on its own and replace `site/index.html` with a build that lists Issue 011 as the newest. The Issue 012 card would then drop off the home page. It will also rebuild `office.html`, which will carry `sunday.html` links until the cloud's `build.py` repoints them. The Week 11 run of the same step is the "Last built Monday, November 23 at 10:22 PM" on `index.html` now. Nothing has been changed to stop this. That is Tanner's call.

## Left out of this branch

- `build/photos/` (owner, Ice and story photos, plus the player headshot cache)
- `build/icons/`
- `build/graphics/`
- `build/archive/` (backups of old scripts)
- `build/__pycache__/`
- The compiled `build/svg2png` and `build/feedcrop.bin` (their `.swift` sources are included)
- `build/sim.json` (empty), `build/hubbrand_applied_2026-11-16.py.txt` (one-off patch notes) and `build/bloodsweatandminibeers.com.zone` (the DNS zone file)
- All of `data/`. That includes:
  - the Sleeper pulls and history, the season files, and the state and logs
  - the issue copy (`data/editorial/`), the story desk, the GM, odds and nflverse files, and the voice log
  - `data/peanut.json` and `data/ghost.json`, which hold the page passphrases, salts and ntfy topics
- `issues/`, `site/`, `docs/` and `HANDOFF.md`

Redacted in the included code:

- the Peanut page's word, from `peanut.py`'s ad-reel text
- the fallback passphrases in `peanut.py` and `ghost.py`, which are used only when the config file is missing
- the Mac's home path, in `launchd/com.bloodsweatandminibeers.radar.plist`
- a scratch path, in a `valuemodel.py` docstring

## `preview/index.html`

This is a dry run of the home page the weekend step will write after Monday's game. It ran on 2026-11-29 at 7:57 AM with:

```
MBM_SITE=<scratch> MBM_SEASON=data/season_weekend.json MBM_RB_SRC=data/records_src.html python3 build/site.py
```

A copy of `imgout.py`, pointed at the same scratch folder, then swapped the embedded images for `img/` files, as a publish would.

The run differs from Monday's in one way: Monday's run will first refresh `data/season_weekend.json` through Week 12, so the standings and numbers will move. The page will have the same structure.

`MBM_SITE` keeps `hub.py` read-only, and `site.py` skips `office.py` and the Rule Book. No file the two-minute job uses was changed.

Every image the page references is already in `img/` on `main`.

## For the cloud radar (added 2026-11-29)

This branch now also carries what `iceradar.py` reads.

**Photos**, all already on the public site or Sleeper's CDN:

- `build/photos/owner-*.jpg`, `smirnoff-ice.png` and `scott-hanson.jpg`
- the `players/` and `teams/` headshot caches

**Data** (`data/`):

- `radar_state.json`, `radar_hurt.json` and `ice_due.json`
- `logs/radar_log_wk3.json` through `wk12`. The season totals read every week's log, so all of them are needed.
- `raw/league.json`, with Sleeper's league chat fields (`last_message_*`, `last_author_*` and the like) removed. The radar reads only `roster_positions` from it.
- A cut-down `season.json` with `ice_tally` and `alltime.ices`. Those are the only `season.json` keys `iceradar.py` reads. `radarlook.py` reads no data files, and `icedue.py` reads only `ice_due.json`.

**Besides the list the cloud session already has:**

- **The noindex tag:** `iceradar.py` doesn't add it. `publish.sh --radar` puts `<meta name="robots" content="noindex">` into `radar.html` as it copies the page in.
- **The status file:** `radar_status.json` is also copied in by `publish.sh` (`data/radar_status.json` to `site/`). `iceradar.py` writes only into `data/` and `issues/`.
- **`--check`:** it prints `CHANGED` by comparing the new page with the existing `issues/iceradar-week{W}.html`, so the first run on a fresh machine always says `CHANGED`.
- **`MBM_RADAR_OLD=1`** skips `radarlook.py` and gives the pre-2026-11-16 look.
- **`radar2_status.json`:** no page on the site reads it. It can just stop being published.
- **Network:** Sleeper is called with a plain `User-Agent: Mozilla/5.0` header. The `scores/nfl/regular` endpoint is Sleeper's unofficial one.
- **Clock:** `datetime.now()` and `strftime` are used for the page's times, so the Central time zone matters, as you said.

## The weekend chain and the newsletter tools (added 2026-11-29)

**How the list was made.** The files here are exactly what the scripts opened when I traced them. I ran each one in a full scratch copy of `~/BSMB` with a Python audit hook that logged every file it opened:

- `weekend.py` in rehearsal mode, so everything it starts was traced too: `pull.py`, `season.py`, `gen3.py` (Record Book), `site.py`, `home.py`, `hub.py`, `ticket.py` and `office.py`
- `stories.py`
- `gen3.py`, a full issue build

Nothing on the live Mac was touched. The code was already on this branch.

**First commit, the weekend chain** (517 files, 64 MB):

- `data/raw/`, everything it read except `players.json`, including `history/`. `pull.py` rewrites most of it on each run.
- `season.json`, `season_weekend.json`, `office_week.json`, `draft_status.json`, `ice_due.json`, `league.json`, the radar and endzone status files, `endzone_records.json`, and the logs and odds it read
- `data/editorial/` (`site.py` reads each issue's `PHOTOS`; the Record Book step uses the newest file)
- `issues/issue-001` to `issue-011` and `iceradar-week12.html`. `site.py` builds the home page's issue list from the local `issues/issue-*.html`.
- `build/photos/`: the files it opened, which are the owner and Ice photos, `feeds/`, `players/`, `players2/`, `teams/` and `wall/`

**Second commit, the newsletter tools** (160 files, 55 MB): the extra `data/raw/` weeks, logs and odds that `stories.py` and `gen3.py` read, plus `build/icons/`, `build/photos/logos/` and more headshots.

**Mac-only tools these chains use.** Only `sips -g pixelWidth/pixelHeight`, to read image sizes. Chrome is used only by `week.sh` for the issue PDF. `svg2png` and `feedcrop` are not called by either chain: `feeds/` is already cropped, and the graphics are already drawn.

**Rehearsal.** `MBM_WEEKEND_OUT` needs a folder that already holds a copy of the site, because `office.py` reads `rules.html` and other pages from it. On the real run that folder is `site/`.

- The run writes `data/raw/` and `data/season_weekend.json` even in rehearsal, since those paths are fixed. Rehearse in a copy of `home/`, or accept that.
- `build/preview/weekend/index.html` and `office.html` came from such a rehearsal at 8:31 AM today, followed by `imgout`, the same way a publish would run it. It ran with `MBM_LAST=12`, so Week 12 counts only the games played so far. `office.html` references some new player pictures that are not in `img/` on `main`.

**Redacted.** The league-chat fields (`last_message_*`, `last_author_*`, `last_read_id`, `last_pinned_message_id`) are removed from `data/league.json`, `data/raw/league.json` and the three `history/league_*.json` files. One photo filename in `editorial_wk9.py` is renamed (to `sponsor-wk9.jpg`) because it spelled out a page password; that photo is not shipped.

**Not shipped:**

- `data/raw/players.json`
- `data/peanut.json`, `data/ghost.json` and `data/voice-log/`
- `data/nfl/`, `data/gm/`, `data/desk/` and `data/archive/` (none of them were read)
- every photo the scripts did not open, including the Peanut ones
