/* Ice Radar, both channels. The builder ships window.RADAR. This file owns: the sweep snapshot (only what changed moves),
   the channel pill and the static wipe, the bottom sheet, my radar, the warning pulse, the stepped ticker, the witching
   gate, breaking alerts, and the Ice Alert (tap an ICED tile, or long-press an iced face). */
(function () {
  var R = window.RADAR || {}, D = document, H = D.documentElement, LS = null, SS = null, NOW = Date.now();
  try { LS = localStorage; } catch (e) {}
  try { SS = sessionStorage; } catch (e) {}
  var RM = H.classList.contains('rm');
  function esc(s) { return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;'); }
  function get(store, k, d) { try { var v = store && store.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } }
  function put(store, k, v) { try { store && store.setItem(k, JSON.stringify(v)); } catch (e) {} }
  function del(store, k) { try { store && store.removeItem(k); } catch (e) {} }
  function $(s, r) { return (r || D).querySelector(s); }
  function $$(s, r) { return [].slice.call((r || D).querySelectorAll(s)); }
  /* the disc is drawn in a 374 box; --k scales every offset to the rendered width */
  (function () { var sc = $('.scope'); if (!sc) return; function k() { var w = sc.getBoundingClientRect().width || 374; sc.style.setProperty('--k', (w / 374).toFixed(4)); } k(); if (window.ResizeObserver) new ResizeObserver(k).observe(sc); else addEventListener('resize', k); })();
  D.addEventListener('visibilitychange', function () { H.classList.toggle('paused', D.hidden); });

  /* ---------- the channel pill ---------- */
  function setView(v, store) {
    H.setAttribute('data-view', v);
    if (store) { try { LS && LS.setItem('radar:view', v); } catch (e) {} }
  }
  addEventListener('hashchange', function () { if (location.hash === '#board' || location.hash === '#doppler') setView(location.hash.slice(1), false); });
  D.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('.pill button');
    if (!b) return;
    e.preventDefault();
    if (H.getAttribute('data-view') === b.dataset.v) return;
    setView(b.dataset.v, true);
    if (location.hash === '#board' || location.hash === '#doppler') history.replaceState(null, '', location.pathname);
  });
  if (location.hash && location.hash.indexOf('#c-') === 0) {
    setView('board', false);
    var card0 = D.getElementById(location.hash.slice(1)); if (card0) setTimeout(function () { card0.scrollIntoView({ block: 'center' }); card0.classList.add('open'); }, 50);
  }
  if (location.hash && location.hash.indexOf('#w-') === 0) setView('board', false);

  /* ---------- the static wipe: first entry, kickoff, the red scope ---------- */
  function wipe(ms) {
    if (RM) return;
    var c = D.createElement('canvas'); c.className = 'wipe'; D.body.appendChild(c);
    var x = c.getContext('2d'), s = .5, W = c.width = Math.floor(innerWidth * s), Hh = c.height = Math.floor(innerHeight * s), end = Date.now() + (ms || 320), band = 0;
    var img = x.createImageData(W, Hh), d = img.data;
    setTimeout(function () { c.parentNode && c.parentNode.removeChild(c); }, (ms || 320) + 400);
    (function frame() {
      var left = end - Date.now();
      if (left <= 0) { c.parentNode && c.parentNode.removeChild(c); return; }
      for (var i = 0; i < d.length; i += 4) { var v = (Math.random() * 255) | 0; d[i] = d[i + 1] = d[i + 2] = v; d[i + 3] = 90; }
      x.putImageData(img, 0, 0);
      x.fillStyle = 'rgba(255,255,255,.35)'; band = (band + 7) % Hh; x.fillRect(0, band, W, 2);
      c.style.opacity = Math.min(1, left / 120);
      requestAnimationFrame(frame);
    })();
  }
  var entered = get(SS, 'radar:entered:w' + R.week, false);
  if (!entered) { put(SS, 'radar:entered:w' + R.week, true); wipe(320); }

  /* ---------- the sweep: per section, only what changed moves ---------- */
  var SNAP = 'radar:snap:w' + R.week + ':v2:';
  var snapT = get(SS, SNAP + 'tiles', null), snapC = get(SS, SNAP + 'cards', null), snapB = get(SS, SNAP + 'blips', null);
  var cur = { tiles: {}, owners: {}, newAt: {} }, curC = { cards: {}, open: [] }, curB = { blips: {}, wins: {}, red: !!R.redscope };
  var oldNew = (snapT && snapT.newAt) || {};
  for (var nk in oldNew) if (NOW - oldNew[nk] < 600000) cur.newAt[nk] = oldNew[nk];
  var tiles = $$('.ch-board .board .tile[data-k], .ch-board .strip .tile[data-k]'), cards = $$('.ch-board .card[data-k]'), blips = $$('.ch-doppler .blip[data-k]');
  tiles.forEach(function (t) { cur.tiles[t.dataset.k] = 1; if (t.dataset.tier !== 'confirmed') (cur.owners[t.dataset.owner] = cur.owners[t.dataset.owner] || []).push(t.dataset.tier); });
  cards.forEach(function (c) { curC.cards[c.dataset.k] = c.dataset.kind; });
  blips.forEach(function (b) { curB.blips[b.dataset.k] = { x: b.style.getPropertyValue('--x'), y: b.style.getPropertyValue('--y'), kind: b.dataset.kind }; });
  (R.windows || []).forEach(function (w) { curB.wins[w.short] = w.started ? (w.over ? 2 : 1) : 0; });
  var moved = 0;
  if (snapT) tiles.forEach(function (t) {
    var k = t.dataset.k; if (snapT.tiles && snapT.tiles[k]) return;
    var had = snapT.owners && snapT.owners[t.dataset.owner];
    t.classList.add(had && t.dataset.tier !== 'confirmed' ? 'moved' : 'fresh'); cur.newAt[k] = NOW; moved++;
  });
  if (snapC) cards.forEach(function (c) { var was = snapC.cards && snapC.cards[c.dataset.k]; if (was === c.dataset.kind) return; c.classList.add(was ? 'moved' : 'fresh'); moved++; });
  if (snapB) blips.forEach(function (b) {
    var p = snapB.blips && snapB.blips[b.dataset.k];
    if (!p) { b.classList.add('fresh'); moved++; return; }
    if (b.dataset.kind === 'confirmed' && p.kind !== 'confirmed') b.classList.add('landed');
    if (p.x === b.style.getPropertyValue('--x') && p.y === b.style.getPropertyValue('--y')) return;
    var nx = b.style.getPropertyValue('--x'), ny = b.style.getPropertyValue('--y');
    b.style.transition = 'none'; b.style.setProperty('--x', p.x); b.style.setProperty('--y', p.y);
    b.getBoundingClientRect(); moved++;
    requestAnimationFrame(function () { b.style.transition = ''; b.style.setProperty('--x', nx); b.style.setProperty('--y', ny); });
  });
  if (snapC && snapC.open) snapC.open.forEach(function (k) { var c = $('.ch-board .card[data-k="' + k + '"]'); if (!c) return; c.classList.add('open'); var t = $('.chip.tap', c); if (t) t.innerHTML = 'less &#9652;'; });
  if (snapB && moved && !RM) { var sw = $('.sweep'); if (sw) { sw.classList.add('fast'); setTimeout(function () { sw.classList.remove('fast'); }, 2000); } }
  /* kickoff: a window went from pregame to live since the last load; the red scope: the whole instrument turned */
  if (snapB) {
    var kicked = false; for (var ws in curB.wins) if (snapB.wins && snapB.wins[ws] === 0 && curB.wins[ws] === 1) kicked = true;
    if (kicked || (curB.red && !snapB.red)) wipe(320);
  }
  if (R.redscope) H.classList.add('redscope');
  tiles.forEach(function (t) {
    var at = cur.newAt[t.dataset.k]; if (!at) return;
    var tag = D.createElement('span'); tag.className = 'newtag'; tag.textContent = 'NEW'; t.appendChild(tag);
    setTimeout(function () { tag.classList.add('gone'); }, Math.max(0, 600000 - (NOW - at)));
  });
  function save() { curC.open = $$('.ch-board .card.open[data-k]').map(function (c) { return c.dataset.k; }); put(SS, SNAP + 'tiles', cur); put(SS, SNAP + 'cards', curC); put(SS, SNAP + 'blips', curB); }
  save();
  D.addEventListener('click', function () { setTimeout(save, 0); });
  addEventListener('pagehide', save);

  /* ---------- the warning pulse, timed to the sweep ---------- */
  (function () {
    var sw = $('.sweep'); if (!sw || RM) return;
    var warns = $$('.ch-doppler .blip.warning'); if (!warns.length) return;
    var last = {};
    function angle() { var t = getComputedStyle(sw).transform; if (!t || t === 'none') return 0; var m = t.match(/matrix\(([^)]+)\)/); if (!m) return 0; var v = m[1].split(',').map(Number); return (Math.atan2(v[1], v[0]) * 180 / Math.PI + 360) % 360; }
    (function tick() {
      if (!D.hidden && H.getAttribute('data-view') === 'doppler') {
        var a = angle();
        warns.forEach(function (b) {
          var ba = (parseFloat(b.style.getPropertyValue('--ang')) || 0) % 360, d = (a - ba + 360) % 360;
          if (d < 12 && NOW + 0 && (!last[b.dataset.k] || Date.now() - last[b.dataset.k] > 1500)) { last[b.dataset.k] = Date.now(); b.classList.remove('ping'); b.getBoundingClientRect(); b.classList.add('ping'); }
        });
      }
      requestAnimationFrame(tick);
    })();
  })();

  /* ---------- the stepped ticker ---------- */
  (function () {
    var t = $('#ticker'); if (!t) return;
    var items = $$('span', t); if (!items.length) return;
    var i = 0; items[0].classList.add('on');
    if (items.length < 2) return;
    setInterval(function () {
      if (D.hidden) return;
      var a = items[i]; i = (i + 1) % items.length; var b = items[i];
      a.classList.remove('on'); a.classList.add('off'); b.classList.remove('off'); b.classList.add('on');
      setTimeout(function () { a.classList.remove('off'); }, 260);
    }, 4000);
  })();

  /* ---------- the witching gate: once per window per device ---------- */
  $$('.slate[data-win]').forEach(function (s) {
    var k = 'radar:witch:w' + R.week + ':' + s.dataset.win;
    if (get(LS, k, false)) { s.style.display = 'none'; return; }
    var inner = $('.slate-in', s);
    function done() { put(LS, k, NOW); s.style.display = 'none'; }
    if (inner) inner.addEventListener('animationend', done); else done();
    if (RM) setTimeout(done, 6000);
  });

  /* ---------- my radar ---------- */
  var ME = get(SS, 'radar:me', null);
  function applyMe() {
    $$('.blip.me, .rail .ro.me').forEach(function (x) { x.classList.remove('me'); });
    if (ME == null) { H.removeAttribute('data-me'); var pl0 = $('#pline'); if (pl0) pl0.hidden = true; return; }
    H.setAttribute('data-me', ME);
    $$('.blip[data-rid="' + ME + '"], .rail .ro[data-rid="' + ME + '"]').forEach(function (x) { x.classList.add('me'); });
    $$('.ch-board .card[data-rid="' + ME + '"]').forEach(function (c) { c.style.order = '-1'; });
    var o = (R.own || {})[ME], pl = $('#pline');
    if (o && pl) { pl.hidden = false; pl.textContent = o.n.toUpperCase() + ' · ' + (o.zeros ? o.zeros + ' AT ZERO · ' : '') + o.to_play + ' TO PLAY' + (o.opp ? ' · ' + o.pts.toFixed(1) + ' vs ' + o.opp.toUpperCase() + ' ' + (o.opp_pts == null ? '' : o.opp_pts.toFixed(1)) : ''); }
  }
  applyMe();

  /* ---------- the bottom sheet ---------- */
  var sheetEl = null, sheetMask = null;
  function closeSheet() {
    if (!sheetEl) return;
    var s = sheetEl, mk = sheetMask; sheetEl = sheetMask = null;
    s.classList.remove('on'); H.classList.remove('sheeton');
    $$('.blip.sel').forEach(function (b) { b.classList.remove('sel'); });
    setTimeout(function () { s.parentNode && s.parentNode.removeChild(s); mk && mk.parentNode && mk.parentNode.removeChild(mk); }, RM ? 0 : 240);
  }
  function windowRow(short) {
    var w = (R.windows || []).filter(function (x) { return x.short === short; })[0]; if (!w) return '';
    var games = {}, gl = [];
    for (var t in (R.games || {})) { var g = R.games[t]; if (g.win !== short) continue; var key = g.away + g.home; if (games[key]) continue; games[key] = 1;
      gl.push(g.hs == null || g.as == null || !(g.live || g.over) ? '<span class="gm">' + esc(g.away) + ' at ' + esc(g.home) + ' · KICK ' + new Date(g.start).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }) + '</span>'
        : '<span class="gm">' + esc(g.away) + ' ' + g.as + ' · ' + esc(g.home) + ' ' + g.hs + (g.over ? ' · FINAL' : g.raw === 'HALF' ? ' · HALF' : ' · ' + (g.q >= 5 ? 'OT' : 'Q' + g.q) + ' ' + esc(g.clock) + (g.poss ? ' · ' + esc(g.poss) + ' ball' : '') + (g.dd ? ' · ' + esc(g.dd) : '')) + '</span>'); }
    return '<div class="wr"><b>' + esc(w.short) + '</b><span>' + esc(w.state) + '</span>' + gl.join('') + '</div>';
  }
  function openSheet(rid, win) {
    closeSheet();
    var o = (R.own || {})[rid]; if (!o) return;
    var mk = D.createElement('div'); mk.className = 'sheetm'; mk.addEventListener('click', closeSheet);
    var s = D.createElement('div'); s.className = 'sheet';
    var line = (o.zeros ? o.zeros + ' at zero · ' : '') + o.to_play + ' to play' + (o.in_play ? ' · ' + o.in_play + ' in play' : '') + (o.opp ? ' · ' + o.pts.toFixed(1) + ' vs ' + o.opp + ' ' + (o.opp_pts == null ? '' : o.opp_pts.toFixed(1)) : '');
    var mine = $$('.ch-board .card[data-rid="' + rid + '"]');
    var first = mine.filter(function (c) { return !win || c.dataset.win === win; }), rest = mine.filter(function (c) { return first.indexOf(c) < 0; });
    var body = first.concat(rest).map(function (c) { var n = c.cloneNode(true); n.removeAttribute('id'); n.removeAttribute('data-k'); n.setAttribute('data-sheet-of', c.dataset.k); n.classList.remove('open', 'fresh', 'moved'); n.style.animation = 'none'; return n.outerHTML; }).join('');
    if (!body) body = '<div class="howl" style="padding:8px 0">Nothing at zero.</div>';
    var w0 = win || (first[0] && first[0].dataset.win) || '';
    s.innerHTML = '<div class="hd"></div><div class="oh">' + esc(o.n.toUpperCase()) + '<small>' + esc(line) + '</small><button type="button" class="mychip' + (ME == rid ? ' on' : '') + '">MY RADAR</button></div>' + windowRow(w0) + '<div class="bd">' + body + (first[0] ? '<button type="button" class="tob" data-k="' + esc(first[0].dataset.k) + '">OPEN IN BOARD</button>' : '') + '</div>';
    D.body.appendChild(mk); D.body.appendChild(s); sheetEl = s; sheetMask = mk; H.classList.add('sheeton');
    requestAnimationFrame(function () { s.classList.add('on'); });
    $('.mychip', s).addEventListener('click', function () { ME = (ME == rid) ? null : rid; put(SS, 'radar:me', ME); applyMe(); this.classList.toggle('on', ME == rid); });
    var tob = $('.tob', s); if (tob) tob.addEventListener('click', function () { var k = this.dataset.k; closeSheet(); setView('board', true); var c = $('.ch-board .card[data-k="' + k + '"]'); if (c) { c.classList.add('open'); setTimeout(function () { c.scrollIntoView({ block: 'center', behavior: 'smooth' }); }, 60); } });
    var hd = $('.hd', s), y0 = null;
    hd.addEventListener('pointerdown', function (e) { y0 = e.clientY; });
    hd.addEventListener('pointerup', function (e) { if (y0 != null && e.clientY - y0 > 30) closeSheet(); y0 = null; });
  }
  D.addEventListener('click', function (e) {
    var t = e.target;
    var b = t.closest && t.closest('.ch-doppler .blip, .rail .ro');
    if (!b) return;
    e.preventDefault();
    if (b.classList.contains('blip')) { $$('.blip.sel').forEach(function (x) { x.classList.remove('sel'); }); b.classList.add('sel'); }
    openSheet(b.dataset.rid, b.dataset.win || '');
  });

  /* ---------- breaking alerts ---------- */
  var seen = get(LS, 'radar:seen', {});
  for (var sk in seen) if (NOW - seen[sk] > 36 * 3600000) delete seen[sk];
  var fresh = (R.events || []).filter(function (e) { return NOW - e.ts < 1800000 && NOW - e.ts > -600000 && !seen[e.k]; });
  fresh.forEach(function (e) { seen[e.k] = NOW; });
  put(LS, 'radar:seen', seen);
  var queue = fresh.filter(function (e) { return e.kind === 'confirmed'; }).slice(-2).concat(fresh.filter(function (e) { return e.kind !== 'confirmed'; }).slice(-2));
  var LABEL = { warning: 'ICE WARNING', injury: 'INJURY WARNING', averted: 'CR-ICE-IS AVERTED' };
  function last(e) { return e.pos === 'DEF' ? e.player : String(e.player).split(' ').slice(-1)[0]; }
  function pics(e, a, b) { var own = (R.owners || {})[e.owner], pl = (R.heads || {})[e.id]; return (own ? '<img class="' + a + '" src="' + own + '" alt="">' : '') + (pl ? '<img class="' + b + '" src="' + pl + '" alt="">' : ''); }
  function flurry(ms) {
    if (RM) return;
    var c = D.createElement('canvas'); c.className = 'flurry'; D.body.appendChild(c);
    var dpr = Math.min(devicePixelRatio || 1, 2), x = c.getContext('2d'), W = c.width = innerWidth * dpr, Hh = c.height = innerHeight * dpr, F = [], end = Date.now() + ms;
    setTimeout(function () { c.parentNode && c.parentNode.removeChild(c); }, ms + 500);
    for (var i = 0; i < Math.min(160, W * Hh / (5000 * dpr * dpr)); i++) F.push({ x: Math.random() * W, y: Math.random() * Hh - Hh, r: (1 + Math.random() * 2.6) * dpr, v: (.6 + Math.random() * 1.4) * dpr, s: Math.random() * 6 });
    (function frame() {
      var left = end - Date.now();
      if (left <= 0) { c.parentNode && c.parentNode.removeChild(c); return; }
      x.clearRect(0, 0, W, Hh); x.globalAlpha = Math.min(1, left / 600);
      F.forEach(function (f) { f.y += f.v; f.s += .02; f.x += Math.sin(f.s) * .4 * dpr; if (f.y > Hh + 5) { f.y = -5; f.x = Math.random() * W; } x.beginPath(); x.arc(f.x, f.y, f.r, 0, 6.283); x.fillStyle = 'rgba(255,255,255,.85)'; x.fill(); });
      requestAnimationFrame(frame);
    })();
  }
  function restamp(id) {
    $$('.tile[data-k="ice:' + id + '"] .ribbon, .blip[data-k="' + id + '"][data-kind="confirmed"] > img').forEach(function (t) { t.classList.remove('restamp'); t.getBoundingClientRect(); t.classList.add('restamp'); });
  }
  function slate(e, done) {
    var el = D.createElement('div'); el.className = 'bslate';
    el.innerHTML = '<div class="bs-in"><div class="bs-pics">' + pics(e, 'bs-own', 'bs-pl') + '</div><div class="bs-txt"><b>ICE<br>CONFIRMED</b><small>' + esc(e.owner.toUpperCase()) + ' &middot; ' + esc(last(e).toUpperCase()) + ' &middot; ' + Number(e.pts).toFixed(2) + ' &middot; ' + esc(e.game) + '</small></div></div>';
    D.body.appendChild(el); flurry(4500);
    var gone = false;
    function close() { if (gone) return; gone = true; el.parentNode && el.parentNode.removeChild(el); restamp(e.id); done(); }
    el.addEventListener('click', close); setTimeout(close, RM ? 6000 : 4600);
  }
  function lower(e, done) {
    var col = (R.colors || {})[e.kind] || '#1B4F72', ic = (R.icons || {})[e.kind === 'averted' ? 'safe' : e.kind] || '';
    var right = e.kind === 'averted' ? 'off zero' + (e.low_at ? ' &middot; ' + esc(e.low_at) : '') : esc(e.game);
    var el = D.createElement('div'); el.className = 'lthird'; el.style.setProperty('--tc', col);
    el.innerHTML = '<div class="lt-top"><svg viewBox="0 0 24 24">' + ic + '</svg>' + LABEL[e.kind] + '</div><div class="lt-main"><span class="lt-pics">' + pics(e, 'lt-own', 'lt-pl') + '</span><span class="lt-name"><b>' + esc(e.owner) + '</b> &middot; ' + esc(e.player) + ' &middot; <em>' + Number(e.pts).toFixed(2) + '</em></span><span class="lt-clk">' + right + '</span></div>';
    D.body.appendChild(el);
    var gone = false;
    function close() { if (gone) return; gone = true; el.classList.add('out'); setTimeout(function () { el.parentNode && el.parentNode.removeChild(el); done(); }, RM ? 0 : 420); }
    el.addEventListener('click', close); setTimeout(close, 8400);
  }
  (function next() { var e = queue.shift(); if (!e) return; setTimeout(function () { (e.kind === 'confirmed' ? slate : lower)(e, next); }, 900); })();

  /* ---------- the ICE ALERT ---------- */
  function ordinal(n) { var s = ['th', 'st', 'nd', 'rd'], v = n % 100; return n + (s[(v - 20) % 10] || s[v] || s[0]); }
  function loadImg(src) { return new Promise(function (ok) { if (!src) return ok(null); var i = new Image(); i.onload = function () { ok(i); }; i.onerror = function () { ok(null); }; i.src = src; }); }
  function rr(x, X, Y, W, Hh, r) { x.beginPath(); x.moveTo(X + r, Y); x.arcTo(X + W, Y, X + W, Y + Hh, r); x.arcTo(X + W, Y + Hh, X, Y + Hh, r); x.arcTo(X, Y + Hh, X, Y, r); x.arcTo(X, Y, X + W, Y, r); x.closePath(); }
  function cover(x, img, X, Y, W, Hh) { var s = Math.max(W / img.width, Hh / img.height), w = img.width * s, h = img.height * s; x.drawImage(img, X + (W - w) / 2, Y, w, h); }
  function fit(x, text, font, size, max) { do { x.font = font.replace('#', size); size -= 2; } while (x.measureText(text).width > max && size > 20); }
  function wrapLines(x, text, max, maxLines) { var words = String(text).split(' '), line = '', lines = []; words.forEach(function (w) { var t = line ? line + ' ' + w : w; if (x.measureText(t).width > max && line) { lines.push(line); line = w; } else line = t; }); if (line) lines.push(line); return lines.slice(0, maxLines); }
  var FONT = '"Open Sans", "Segoe UI", Helvetica, Arial, sans-serif', RED = '#C8102E', INK = '#06111A';
  function stripes(x, Y, Hh) { x.save(); x.beginPath(); x.rect(0, Y, 1080, Hh); x.clip(); x.fillStyle = INK; x.fillRect(0, Y, 1080, Hh); x.fillStyle = RED; for (var sx = -60; sx < 1140; sx += 56) { x.beginPath(); x.moveTo(sx, Y + Hh); x.lineTo(sx + 28, Y + Hh); x.lineTo(sx + 28 + Hh, Y); x.lineTo(sx + Hh, Y); x.closePath(); x.fill(); } x.restore(); }
  function draw(d, own, pl) {
    var c = D.createElement('canvas'); c.width = 1080; c.height = 1350;
    var x = c.getContext('2d');
    x.fillStyle = INK; x.fillRect(0, 0, 1080, 1350);
    var glow = x.createRadialGradient(540, 420, 40, 540, 420, 720); glow.addColorStop(0, 'rgba(200,16,46,.55)'); glow.addColorStop(.45, 'rgba(200,16,46,.16)'); glow.addColorStop(1, 'rgba(200,16,46,0)'); x.fillStyle = glow; x.fillRect(0, 0, 1080, 1350);
    /* siren rings */
    for (var i = 1; i <= 5; i++) { x.beginPath(); x.arc(540, 420, 230 + i * 62, 0, 6.283); x.lineWidth = 3; x.strokeStyle = 'rgba(255,77,61,' + (.36 - i * .06) + ')'; x.stroke(); }
    /* header band */
    x.fillStyle = RED; x.fillRect(0, 0, 1080, 118);
    x.textAlign = 'center'; x.fillStyle = '#ffffff'; x.font = '800 40px ' + FONT; x.fillText('⚠  EMERGENCY ALERT', 540, 74);
    stripes(x, 118, 22);
    /* the photo */
    var PS = 400, PX = 540 - PS / 2, PY = 220;
    x.save(); x.shadowColor = 'rgba(200,16,46,.8)'; x.shadowBlur = 60; rr(x, PX, PY, PS, PS, 34); x.fillStyle = RED; x.fill(); x.restore();
    x.save(); rr(x, PX, PY, PS, PS, 34); x.clip(); if (own) cover(x, own, PX, PY, PS, PS); else { x.fillStyle = '#1B4F72'; x.fillRect(PX, PY, PS, PS); } x.restore();
    rr(x, PX, PY, PS, PS, 34); x.lineWidth = 12; x.strokeStyle = RED; x.stroke();
    var BX = PX + PS - 14, BY = PY + PS - 14, BR = 76;
    x.beginPath(); x.arc(BX, BY, BR + 9, 0, 6.283); x.fillStyle = RED; x.fill();
    x.save(); x.beginPath(); x.arc(BX, BY, BR, 0, 6.283); x.clip(); x.fillStyle = '#ffffff'; x.fillRect(BX - BR, BY - BR, BR * 2, BR * 2); if (pl) cover(x, pl, BX - BR, BY - BR, BR * 2, BR * 2); x.restore();
    /* ICE ALERT */
    x.textAlign = 'center'; x.save(); x.shadowColor = 'rgba(255,77,61,.9)'; x.shadowBlur = 40; x.fillStyle = '#ffffff'; x.font = '800 168px ' + FONT; x.fillText('ICE ALERT', 540, 822); x.restore();
    x.fillStyle = '#ffffff'; x.font = '800 66px ' + FONT; x.fillText(String(d.owner).toUpperCase(), 540, 902);
    x.fillStyle = '#FFD9D4'; x.font = '600 42px ' + FONT; x.fillText(d.player + (d.pos ? '  ·  ' + d.pos : ''), 540, 956);
    /* the number */
    x.save(); x.shadowColor = 'rgba(255,77,61,.7)'; x.shadowBlur = 30; x.fillStyle = '#FF4D3D'; x.font = '800 136px ' + FONT; x.fillText(Number(d.pts).toFixed(2), 540, 1084); x.restore();
    /* the message */
    var msg = ('THE ICE RADAR HAS CONFIRMED AN ICE FOR ' + d.owner + '. ' + (d.how ? d.how.replace(/\.?$/, '.') : '') + ' THIS IS NOT A TEST.').toUpperCase();
    x.fillStyle = '#FFD9D4'; x.font = '700 27px ' + FONT; var lines = wrapLines(x, msg, 940, 3); lines.forEach(function (l, i) { x.fillText(l, 540, 1140 + i * 38); });
    /* the strip */
    stripes(x, 1262, 14); x.fillStyle = RED; x.fillRect(0, 1276, 1080, 74);
    var strip = ['WEEK ' + d.week, d.win, d.state].filter(Boolean);
    if (d.season) strip.push(ordinal(d.season).toUpperCase() + ' THIS SEASON'); if (d.life) strip.push(ordinal(d.life).toUpperCase() + ' LIFETIME');
    var now = new Date(), hh = now.getHours() % 12 || 12, mm = ('0' + now.getMinutes()).slice(-2); strip.push('ISSUED ' + hh + ':' + mm + (now.getHours() < 12 ? ' AM' : ' PM'));
    x.fillStyle = '#ffffff'; fit(x, strip.join('  ·  '), '700 #px ' + FONT, 28, 1010); x.fillText(strip.join('  ·  '), 540, 1323);
    return c;
  }
  function modal(c, d) {
    var m = D.createElement('div'); m.className = 'certm';
    m.innerHTML = '<div class="cm-in"><img class="cm-img" alt=""><div class="cm-btns"><button class="cm-send" hidden>Send to the chat</button><a class="cm-save">Save image</a><button class="cm-x">Close</button></div></div>';
    D.body.appendChild(m);
    var name = 'ice-alert-' + String(d.owner).toLowerCase().replace(/\s+/g, '-') + '-wk' + d.week + '.png';
    c.toBlob(function (blob) {
      if (!blob) return;
      var url = URL.createObjectURL(blob); $('.cm-img', m).src = url; var save = $('.cm-save', m); save.href = url; save.download = name;
      var file = null; try { file = new File([blob], name, { type: 'image/png' }); } catch (e) {}
      var send = $('.cm-send', m);
      if (file && navigator.canShare && navigator.canShare({ files: [file] })) { send.hidden = false; send.onclick = function () { navigator.share({ files: [file] }).catch(function () {}); }; }
    }, 'image/png');
    m.addEventListener('click', function (e) { if (e.target === m || e.target.closest('.cm-x')) m.parentNode.removeChild(m); });
  }
  function certFor(id, own, pl) {
    var d = (R.cert || {})[id]; if (!d || d.kind !== 'confirmed') return;
    var fonts = D.fonts && D.fonts.load ? Promise.all([D.fonts.load('800 100px "Open Sans"'), D.fonts.load('700 30px "Open Sans"'), D.fonts.load('600 40px "Open Sans"')]).catch(function () {}) : Promise.resolve();
    Promise.all([fonts, loadImg(own), loadImg(pl)]).then(function (r) { modal(draw(d, r[1], r[2]), d); });
  }
  D.addEventListener('click', function (e) {
    var t = e.target.closest && e.target.closest('.tile.confirmed[data-k^="ice:"]'); if (!t) return;
    e.stopPropagation(); e.preventDefault();
    var own = $('img.face', t), pl = $('.stamp img', t);
    certFor(t.dataset.k.slice(4), own && own.src, pl && pl.src);
  }, true);
  /* long-press a face: the certificate for his worst starter */
  (function () {
    var t0 = null, x0 = 0, y0 = 0, tgt = null;
    function worst(rid) { var rows = (R.rows || []).filter(function (r) { return String(r.rid) === String(rid) && r.kind === 'confirmed'; }); rows.sort(function (a, b) { return a.pts - b.pts; }); return rows[0]; }
    D.addEventListener('pointerdown', function (e) { var b = e.target.closest && e.target.closest('.ch-doppler .blip, .rail .ro'); if (!b) return; tgt = b; x0 = e.clientX; y0 = e.clientY; clearTimeout(t0);
      t0 = setTimeout(function () { var id = b.classList.contains('blip') ? b.dataset.k : (worst(b.dataset.rid) || {}).id; if (!id) return; var own = (R.own || {})[b.dataset.rid]; certFor(id, own && own.img, (R.heads || {})[id] || ($('.bd img', b) || {}).src); tgt = null; }, 500); });
    D.addEventListener('pointermove', function (e) { if (tgt && (Math.abs(e.clientX - x0) > 10 || Math.abs(e.clientY - y0) > 10)) { clearTimeout(t0); tgt = null; } });
    D.addEventListener('pointerup', function () { clearTimeout(t0); tgt = null; });
    D.addEventListener('pointercancel', function () { clearTimeout(t0); tgt = null; });
    D.addEventListener('contextmenu', function (e) { if (e.target.closest && e.target.closest('.ch-doppler .blip, .rail .ro')) e.preventDefault(); });
  })();

  /* ---------- cards open on tap (both channels) ---------- */
  D.addEventListener('click', function (e) {
    if (e.target.closest('.tob') || e.target.closest('.mychip')) return;
    var c = e.target.closest('.card'); if (!c || !$('.more', c)) return;
    c.classList.toggle('open'); var t = $('.chip.tap', c); if (t) t.innerHTML = c.classList.contains('open') ? 'less &#9652;' : 'more &#9662;';
  });

  /* ---------- the eye countdown ---------- */
  (function () { var cd = $('.eye .cd'); if (!cd) return; function t() { var d = Math.max(0, +cd.dataset.on - Date.now()), s = Math.floor(d / 1000), h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), sc = s % 60; cd.textContent = (h ? h + ':' + (m < 10 ? '0' : '') + m : m + ':' + (sc < 10 ? '0' : '') + sc); } t(); setInterval(t, 1000); })();
})();
