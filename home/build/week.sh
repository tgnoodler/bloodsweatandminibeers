#!/bin/sh
# The Wednesday routine. Pull, compute, print the story slate, build the draft.
# Usage: sh build/week.sh          (from the handoff folder)
set -e
cd "$(dirname "$0")/.."
python3 build/pull.py
python3 build/season.py
python3 build/stories.py
python3 build/gen3.py
# a PDF of the newest issue, for texting. Chrome renders it; the page carries its own print rules.
ISSUE=$(ls -t issues/issue-*-week*.html | grep -v -- '-draft\|-rethink\|-scoreboard' | head -1)
NUM=$(basename "$ISSUE" | sed -E 's/issue-([0-9]+)-.*/\1/')
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --no-pdf-header-footer \
  --print-to-pdf="issues/mini-beer-minute-$NUM.pdf" --virtual-time-budget=8000 "file://$PWD/$ISSUE" 2>/dev/null
echo "issues/mini-beer-minute-$NUM.pdf"
# the site folder: front page, every issue, the radar, the record book. Then push it live.
python3 build/site.py
sh build/publish.sh "Issue $NUM"
