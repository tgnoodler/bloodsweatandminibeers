#!/bin/sh
# Push the site folder to GitHub Pages. Safe to run any time; does nothing when nothing changed.
# Usage: sh build/publish.sh "message"        (from the handoff folder)
#        sh build/publish.sh --radar          (scheduled runs: copies the current radar page and status files in first)
set -e
cd "$(dirname "$0")/.."
if [ "$1" = "--radar" ]; then
  python3 - <<'PY'
import glob, re
tag = '<meta name="robots" content="noindex">'
for pat, dest in ():   # radar.html (8:25 AM) and sunday.html (8:15 AM) belong to the cloud build since 2026-11-29; the Mac still builds the radar for weekend.py and the checker   # the End Zone page is retired; site/endzone.html is a redirect written by site.py
    fs = sorted(glob.glob(pat), key=lambda f: int(re.findall(r'week(\d+)', f)[0]))
    if not fs: continue
    h = open(fs[-1]).read()
    if '<head>' in h and tag not in h: h = h.replace('<head>', '<head>' + tag, 1)
    open(dest, 'w').write(h)
# the second radar (radar2) was retired 2026-11-15: its page is no longer published. iceradar2.py still runs for the logs Sunday reads.
import os, shutil
for src, dest in ():   # radar_status.json is the cloud's since 2026-11-29; radar2_status.json is read by no page
    if os.path.exists(src): shutil.copy(src, dest)
# wire.json is no longer published from here: the cloud build keeps the Rundown in scoreboard/wire.json (2026-11-29)
PY
  MSG="Live pages $(date '+%a %-I:%M %p')"
else
  MSG="${1:-Site update $(date '+%Y-%m-%d %H:%M')}"
fi
python3 build/navbar.py
python3 build/liverefresh.py
python3 build/imgout.py
cd site
if [ ! -d .git ]; then echo "site/ is not a git repo yet. Run the setup steps first."; exit 1; fi
git add -A
if ! git diff --cached --quiet; then
  git -c user.name="Tanner" -c user.email="tanner@users.noreply.github.com" commit -q -m "$MSG" -m "Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>"
fi
# the Peanut votes workflow commits to main from GitHub; take those first so the push is a fast-forward
# a conflict keeps this computer's side (its files here are whole new builds, e.g. the weekend index.html, which the cloud then re-wires);
# if the rebase still cannot finish, it is abandoned so the folder is never left mid-rebase, and the next run tries again
if ! git pull -q --rebase -X theirs origin main; then git rebase --abort 2>/dev/null; echo "publish: could not sync with GitHub, will retry"; exit 1; fi
if [ "$(git rev-parse HEAD)" = "$(git rev-parse origin/main 2>/dev/null)" ]; then echo "nothing to publish"; exit 0; fi
git push -q origin main
echo "published: $MSG"
