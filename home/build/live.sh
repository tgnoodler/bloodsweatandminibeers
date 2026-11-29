#!/bin/sh
# The two-minute job: rebuild the live pages (Radar, Sunday), push only when one of them changed.
# endzone.py still runs every time: it keeps the touchdown log and the records that Sunday and the Record Book read. Its page is no longer published.
cd "$(dirname "$0")/.."
A=$(python3 build/iceradar.py --html --check 2>&1 | tail -1)
B=$(python3 build/endzone.py --html --check 2>&1 | tail -1)
C=$(python3 build/iceradar2.py --html --check --shadow 2>&1 | tail -1)   # radar2 was retired 2026-11-15 and its page is not published; this still runs for the event log Sunday reads
D=$(python3 build/hub.py --check 2>&1 | tail -1)                          # Sunday, the live hub: changes with a new wire line or a lineup move
E=$(python3 build/recap.py 2>&1 | tail -1)                              # the weekly report picture: a new one when the week ends, or when an Ice photo comes in
F=$(python3 build/weekend.py 2>&1 | tail -1)                            # the Front Office, rebuilt once when the week ends and Sleeper has scored it
if [ "$A" = "CHANGED" ] || [ "$D" = "CHANGED" ] || [ "$E" = "CHANGED" ] || [ "$F" = "CHANGED" ]; then sh build/publish.sh --radar; else echo "unchanged $(date '+%H:%M')"; fi
