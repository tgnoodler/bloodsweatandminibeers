#!/bin/sh
# The two-minute job: rebuild the Ice Radar, push only when it (or the weekend rebuild) changed.
# Since 2026-11-29 the cloud build owns the Scoreboard (scoreboard.html, scoreboard/), the weekly report (report.html, recap/) and the
# sunday.html and recap.html redirects, so hub.py and recap.py no longer run here. See scoreboard/README.md on main.
# endzone.py still runs every time: it keeps the touchdown log and the records that Sunday and the Record Book read. Its page is no longer published.
cd "$(dirname "$0")/.."
A=$(python3 build/iceradar.py --html --check 2>&1 | tail -1)
B=$(python3 build/endzone.py --html --check 2>&1 | tail -1)
C=$(python3 build/iceradar2.py --html --check --shadow 2>&1 | tail -1)   # radar2 was retired 2026-11-15 and its page is not published; this still runs for the event log Sunday reads
F=$(python3 build/weekend.py 2>&1 | tail -1)                            # the Front Office, rebuilt once when the week ends and Sleeper has scored it
# the radar (A) is the cloud's to publish since 2026-11-29; the Mac keeps building it for weekend.py and the checker
if [ "$F" = "CHANGED" ]; then sh build/publish.sh --radar; else echo "unchanged $(date '+%H:%M')"; fi
python3 build/radarcheck.py >/dev/null 2>&1   # the Mac's radar against the cloud's, this week only (stops itself after Monday night); report on the radar-check branch
