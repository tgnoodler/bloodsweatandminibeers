/* Ice Radar, the live layer. Between the timer's builds (every two minutes) the page asks Sleeper itself: the league's
   matchups every 30 s and the NFL scoreboard every 60 s. It only acts on what it can prove from those two answers:
   a starter climbing off zero, a game clock moving, a game going final. Nothing here invents a tier the builder
   would not also reach; the next build settles everything properly. No browser alerts, ever. */
(function () {
  var R = window.RADAR || {}, D = document, H = D.documentElement;
  if (!R.live_poll || !R.league || !R.week || R.week_over) return;
  var SIMLIVE = location.hash === '#simlive';
  if (!R.live && !SIMLIVE) return;
  var KEY = 'radar:live:w' + R.week, SS = null; try { SS = sessionStorage; } catch (e) {}
  var mem = {}; try { mem = JSON.parse(SS && SS.getItem(KEY) || '{}') || {}; } catch (e) { mem = {}; }
  var E = (R.geom || {}).E || 36, GREEN = '#2E7D4F', TIER = R.tier || {};
  var chip = D.querySelector('.bug .asof'), stamp = R.checked || R.built || Date.now();
  function hhmm(t) { var d = new Date(t); var h = d.getHours() % 12 || 12, m = d.getMinutes(); return h + ':' + (m < 10 ? '0' : '') + m; }
  function setChip(src, t) { if (!chip) return; chip.dataset.src = src; chip.textContent = hhmm(t) + ' · ' + (src === 'live' ? 'LIVE' : src === 'stale' ? 'STALE' : 'SITE'); }
  D.addEventListener('radar:checked', function (e) { var j = e.detail || {}; if (j.checked && j.checked > stamp && chip && chip.dataset.src !== 'live') { stamp = j.checked; setChip('site', stamp); } });
  function secsOf(clock) { var m = /^(\d+):(\d+)$/.exec(clock || ''); return m ? +m[1] * 60 + +m[2] : 900; }
  function radial(g) {
    if (!g || g.over) return E;
    var q = g.q, s = secsOf(g.clock);
    if (g.raw === 'HALF') return 120;
    if (q === 1) return 140 + 20 * s / 900;
    if (q === 2) return 120 + 20 * s / 900;
    if (q === 3) return 100 + 20 * s / 900;
    if (q === 4) return s > 120 ? (E + 20 + (80 - E) * (s - 120) / 780) : (E + 20 * s / 120);
    if (q >= 5) return E + 4;
    return 160;
  }
  function qtxt(g) { if (!g) return ''; if (g.over) return 'FINAL'; if (g.raw === 'HALF') return 'HALF'; return (g.q >= 5 ? 'OT' : 'Q' + g.q) + (g.clock ? ' ' + g.clock : ''); }
  function place(b, rad) {
    var ang = parseFloat(b.style.getPropertyValue('--ang')); if (isNaN(ang)) return;
    var a = ang * Math.PI / 180;
    b.style.setProperty('--x', (rad * Math.sin(a)).toFixed(1)); b.style.setProperty('--y', (-rad * Math.cos(a)).toFixed(1));
  }
  var games = R.games || {}, starters = R.starters || {}, pts = {};
  (R.rows || []).forEach(function (r) { pts[r.id] = r.pts; });
  if (mem.pts) for (var k in mem.pts) pts[k] = mem.pts[k];
  if (mem.games) for (var t in mem.games) games[t] = mem.games[t];
  var lastOK = mem.at || 0;
  function save() { try { SS && SS.setItem(KEY, JSON.stringify({ pts: livePts, games: games, at: lastOK })); } catch (e) {} }
  var livePts = mem.pts || {};

  /* a starter climbs off zero: the blip turns green where it stands, the card says so, the ticker is left to the builder */
  function climbed(id, p) {
    D.querySelectorAll('.blip[data-k="' + id + '"]').forEach(function (b) {
      if (b.dataset.kind === 'confirmed') return;
      b.classList.add('live-up'); b.style.setProperty('--tc', GREEN);
      var pill = b.querySelector('.clk'); if (pill) pill.textContent = p.toFixed(1);
    });
    D.querySelectorAll('.card[data-k="' + id + '"], .card[data-sheet-of="' + id + '"]').forEach(function (c) {
      var n = c.querySelector('.num'); if (n) { n.textContent = p.toFixed(2); n.classList.remove('neg'); }
      if (!c.querySelector('.livechip')) { var s = D.createElement('span'); s.className = 'chip livechip'; s.textContent = 'off zero · live'; (c.querySelector('.chips') || c).appendChild(s); }
      c.classList.add('live-up');
    });
    D.querySelectorAll('.tile[data-k="ice:' + id + '"]').forEach(function (t) { t.classList.add('live-up'); });
  }
  /* a clock moves: the blip slides inward, the warning pill reads the new clock, a third quarter becoming a fourth turns red */
  function clocked(team, g) {
    for (var id in starters) {
      if (starters[id].team !== team) continue;
      D.querySelectorAll('.ch-doppler .blip[data-k="' + id + '"]').forEach(function (b) {
        if (b.dataset.kind === 'confirmed' || b.classList.contains('live-up')) return;
        place(b, radial(g));
        var pill = b.querySelector('.clk'); if (pill) pill.textContent = qtxt(g);
        if (g.q >= 4 && b.dataset.kind === 'watch') { b.dataset.kind = 'warning'; b.classList.remove('watch'); b.classList.add('warning'); b.style.setProperty('--tc', TIER.warning || '#B3261E'); }
        if (g.over && (pts[id] || 0) <= 0) { b.classList.add('live-final'); place(b, E + 6); }
      });
      D.querySelectorAll('.card[data-k="' + id + '"] .clk, .card[data-sheet-of="' + id + '"] .clk').forEach(function (x) { x.textContent = qtxt(g); });
    }
  }
  function applyMatchups(ms) {
    var changed = false;
    ms.forEach(function (t) {
      var pp = t.players_points || {};
      (t.starters || []).forEach(function (id) {
        if (!id || id === '0') return;
        var p = +pp[id] || 0, was = pts[id];
        if (was != null && was <= 0 && p > 0) { climbed(id, p); changed = true; }
        pts[id] = p; livePts[id] = p;
      });
    });
    return changed;
  }
  function applyScores(list) {
    var changed = false;
    list.forEach(function (gm) {
      var md = gm.metadata || {}, raw = String(md.quarter || '').toUpperCase();
      var q = /^\d+$/.test(raw) ? +raw : raw === 'HALF' ? 2.5 : raw.indexOf('OT') === 0 ? 5 : 0;
      var g = { q: q, clock: md.time_remaining || '', raw: raw, over: !!md.is_over || gm.status === 'complete' || raw === 'F', live: gm.status === 'in_game', hs: md.home_score, as: md.away_score, home: md.home_team, away: md.away_team, poss: md.possession || '', dd: md.down_and_distance || '', start: +gm.start_time || 0 };
      [md.home_team, md.away_team].forEach(function (team) {
        if (!team) return;
        var old = games[team] || {};
        if (old.q !== g.q || old.clock !== g.clock || old.over !== g.over || old.raw !== g.raw) { games[team] = Object.assign({}, old, g); clocked(team, games[team]); changed = true; }
      });
    });
    return changed;
  }
  var failing = 0;
  function ok() { failing = 0; lastOK = Date.now(); setChip('live', lastOK); save(); }
  function bad() { if (++failing >= 3 && chip && chip.dataset.src === 'live') setChip('stale', lastOK || stamp); }
  function pollMatchups() {
    if (D.hidden) return;
    fetch('https://api.sleeper.app/v1/league/' + R.league + '/matchups/' + R.week, { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : Promise.reject(r.status); })
      .then(function (ms) { applyMatchups(ms || []); ok(); }).catch(bad);
  }
  function pollScores() {
    if (D.hidden) return;
    /* no conditional header: a custom header forces a CORS preflight that Sleeper's scores endpoint rejects */
    fetch('https://api.sleeper.app/scores/nfl/regular/' + R.season + '/' + R.week, { cache: 'no-store' }).then(function (r) {
      if (!r.ok) return Promise.reject(r.status);
      return r.json();
    }).then(function (list) { if (list) applyScores(list); ok(); }).catch(bad);
  }
  if (SIMLIVE) { /* a rehearsal: climb two flagged starters off zero and advance one window, without the network */
    setTimeout(function () { var bs = D.querySelectorAll('.ch-doppler .blip:not(.confirmed)'); if (bs[0]) climbed(bs[0].dataset.k, 2.3); var w = (R.windows || []).filter(function (w) { return w.live; })[0]; if (w) for (var t in games) if (games[t].win === w.short && !games[t].over) { games[t] = Object.assign({}, games[t], { q: 4, clock: '1:30' }); clocked(t, games[t]); } setChip('live', Date.now()); }, 1500);
    return;
  }
  setTimeout(pollMatchups, 4000); setTimeout(pollScores, 9000);
  setInterval(pollMatchups, 30000); setInterval(pollScores, 60000);
  D.addEventListener('visibilitychange', function () { if (!D.hidden) { pollMatchups(); pollScores(); } });
})();
