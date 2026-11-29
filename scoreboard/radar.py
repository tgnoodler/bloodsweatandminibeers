#!/usr/bin/env python3
"""Runs the Ice Radar on GitHub.

The radar is the home build's own script, home/build/iceradar.py, run as it is: this only sets up what it expects to
find around it (the folders, a `sips` for resizing pictures, Central time), then publishes the page the way the home
computer's publish.sh did: radar.html, radar_status.json, the nav bar, the self-refresh script, pictures out to img/.
Its memory (home/data/radar_state.json, the week's log, ice_due.json) is committed with everything else.

Run from the repo root:  python3 scoreboard/radar.py
"""
import glob, json, os, re, shutil, subprocess, sys, urllib.request

HOME = 'home'
LEAGUE = '1388943652427943936'
TAG = '<meta name="robots" content="noindex">'


def fetch(url, path):
    req = urllib.request.Request(url, headers={'User-Agent': 'bsmb-scoreboard'})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    json.loads(data)
    open(path, 'wb').write(data)


def setup():
    for d in ('data/raw', 'data/logs', 'issues'):
        os.makedirs(os.path.join(HOME, d), exist_ok=True)
    for name, url in (('players.json', 'https://api.sleeper.app/v1/players/nfl'), ('league.json', 'https://api.sleeper.app/v1/league/' + LEAGUE)):
        path = os.path.join(HOME, 'data/raw', name)
        if not os.path.exists(path):
            fetch(url, path)


def env():
    e = dict(os.environ)
    e['TZ'] = 'America/Chicago'
    e['PATH'] = os.path.abspath(os.path.join(HOME, 'bin')) + os.pathsep + e.get('PATH', '')
    e['PYTHONDONTWRITEBYTECODE'] = '1'
    e.pop('MBM_SITE', None)
    return e


def run():
    """Build the radar and publish it if it changed. Returns True if the page was republished."""
    if not os.path.exists(os.path.join(HOME, 'build/iceradar.py')) or not os.path.exists(os.path.join(HOME, 'build/photos/smirnoff-ice.png')):
        return False                                             # not moved here yet
    setup()
    e = env()
    r = subprocess.run([sys.executable, os.path.join(HOME, 'build/iceradar.py'), '--html', '--check'], capture_output=True, text=True, env=e, timeout=240)
    last = (r.stdout.strip().splitlines() or [''])[-1]
    if r.returncode or last not in ('CHANGED', 'UNCHANGED'):
        print('radar failed:', (r.stderr or r.stdout).strip()[-400:]); return False
    pages = sorted(glob.glob(os.path.join(HOME, 'issues/iceradar-week*.html')), key=lambda f: int(re.findall(r'week(\d+)', f)[0]))
    status = os.path.join(HOME, 'data/radar_status.json')
    if os.path.exists(status) and (not os.path.exists('radar_status.json') or open(status).read() != open('radar_status.json').read()):
        shutil.copy(status, 'radar_status.json')
    if not pages or (last == 'UNCHANGED' and os.path.exists('radar.html')):
        return False
    h = open(pages[-1]).read()
    if '<head>' in h and TAG not in h:
        h = h.replace('<head>', '<head>' + TAG, 1)
    open('radar.html', 'w').write(h)
    link = os.path.join(HOME, 'site')                            # the home scripts publish into <root>/site
    try:
        if not os.path.lexists(link):
            os.symlink('..', link)
        for script in ('navbar.py', 'liverefresh.py', 'imgout.py'):
            p = subprocess.run([sys.executable, os.path.join(HOME, 'build', script)], capture_output=True, text=True, env=e, timeout=240)
            if p.returncode:
                print(script, 'failed:', p.stderr.strip()[-300:])
    finally:
        if os.path.islink(link):
            os.remove(link)                                      # never left behind: a folder that contains itself
    print('radar.html published')
    return True


if __name__ == '__main__':
    run()
