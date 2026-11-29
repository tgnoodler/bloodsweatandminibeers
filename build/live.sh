#!/bin/sh
# The two-minute job: rebuild the Ice Radar, push only when it (or the weekend rebuild) changed.
# Since 2026-11-29 the cloud build owns the Scoreboard (scoreboard.html, scoreboard/), the weekly report (report.html, recap/) and the
# sunday.html and recap.html redirects, so hub.py and recap.py no longer run here. See scoreboard/README.md on main.
# endzone.py still runs every time: it keeps the touchdown log and the records that Sunday and the Record Book read. Its page is no longer published.
cd "$(dirname "$0")/.."
A=$(python3 build/iceradar.py --html --check 2>&1 | tail -1)
B=$(python3 build/endzone.py --html --check 2>&1 | tail -1)
C=$(python3 build/iceradar2.py --html --check --shadow 2>&1 | tail -1)   # radar2 was retired 2026-11-15 and its page is not published; this still runs for the event log Sunday reads
# Since 2026-11-29 the cloud build runs the radar and the weekend step (home page, Front Office, Record Book) from home/ on main.
# This job publishes nothing now. The radar still runs here for radarcheck.py; endzone.py and iceradar2.py still keep their logs here.
# Fallback if the cloud has not rebuilt the home page within 30 minutes of the week's last game: python3 build/weekend.py, then sh build/publish.sh "Weekend"
echo "built $(date '+%H:%M')"
python3 build/radarcheck.py >/dev/null 2>&1   # the Mac's radar against the cloud's, this week only (stops itself after Monday night); report on the radar-check branch
