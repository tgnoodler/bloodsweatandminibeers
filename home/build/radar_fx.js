/* Ice Radar effects. The builder ships window.RADAR (week, recent events, photos, tier colors and icons).
   1. Breaking alerts: a confirmed Ice gets the full-width slate; a warning, injury or averted gets a lower third.
   4. The Scope: blips slide between rings across reloads.
   7. The Ice Certificate: a Share chip on confirmed and averted cards draws a picture for the group chat.
   9. The sweep: after a reload only what changed moves; everything else holds still. */
(function () {
  var R = window.RADAR || {}, D = document, LS = null, SS = null, NOW = Date.now();
  try { LS = localStorage; } catch (e) {}
  try { SS = sessionStorage; } catch (e) {}
  var RM = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  function esc(s) { return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;'); }
  function get(store, k, d) { try { var v = store && store.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } }
  function put(store, k, v) { try { store && store.setItem(k, JSON.stringify(v)); } catch (e) {} }

  /* ---------- 9. the sweep: only what changed moves ---------- */
  var SNAP = 'radar:snap:w' + R.week, snap = get(SS, SNAP, null);
  var cur = { tiles: {}, owners: {}, cards: {}, blips: {}, open: [], newAt: {} };
  var oldNew = (snap && snap.newAt) || {};
  for (var nk in oldNew) if (NOW - oldNew[nk] < 600000) cur.newAt[nk] = oldNew[nk];
  var tiles = D.querySelectorAll('.board .tile[data-k]'), cards = D.querySelectorAll('.card[data-k]'), blips = D.querySelectorAll('.scope .blip[data-k]');
  [].forEach.call(tiles, function (t) {
    cur.tiles[t.dataset.k] = 1;
    if (t.dataset.tier !== 'confirmed') (cur.owners[t.dataset.owner] = cur.owners[t.dataset.owner] || []).push(t.dataset.tier);
  });
  [].forEach.call(cards, function (c) { cur.cards[c.dataset.k] = c.dataset.kind; });
  [].forEach.call(blips, function (b) { cur.blips[b.dataset.k] = { l: b.style.left, t: b.style.top, kind: b.dataset.kind }; });
  if (snap) {
    [].forEach.call(tiles, function (t) {
      var k = t.dataset.k;
      if (snap.tiles && snap.tiles[k]) return;
      var had = snap.owners && snap.owners[t.dataset.owner];
      t.classList.add(had && t.dataset.tier !== 'confirmed' ? 'moved' : 'fresh');
      cur.newAt[k] = NOW;
    });
    [].forEach.call(cards, function (c) {
      var was = snap.cards && snap.cards[c.dataset.k];
      if (was === c.dataset.kind) return;
      c.classList.add(was ? 'moved' : 'fresh');
    });
    [].forEach.call(blips, function (b) {
      var p = snap.blips && snap.blips[b.dataset.k];
      if (!p) { b.classList.add('fresh'); return; }
      if (b.dataset.kind === 'confirmed' && p.kind !== 'confirmed') b.classList.add('landed');
      if (p.l === b.style.left && p.t === b.style.top) return;
      var l = b.style.left, t = b.style.top;
      b.style.transition = 'none'; b.style.left = p.l; b.style.top = p.t;
      b.getBoundingClientRect();
      requestAnimationFrame(function () { b.style.transition = ''; b.style.left = l; b.style.top = t; });
    });
    (snap.open || []).forEach(function (k) {
      var c = D.querySelector('.card[data-k="' + k + '"]');
      if (!c) return;
      c.classList.add('open');
      var t = c.querySelector('.chip.tap'); if (t) t.innerHTML = 'less &#9652;';
    });
    if (!RM) {
      var band = D.createElement('div'); band.className = 'scanband'; D.body.appendChild(band);
      setTimeout(function () { band.parentNode && band.parentNode.removeChild(band); }, 1300);
    }
  }
  [].forEach.call(tiles, function (t) {
    var at = cur.newAt[t.dataset.k];
    if (!at) return;
    var tag = D.createElement('span'); tag.className = 'newtag'; tag.textContent = 'NEW'; t.appendChild(tag);
    setTimeout(function () { tag.classList.add('gone'); }, Math.max(0, 600000 - (NOW - at)));
  });
  function save() {
    cur.open = [].map.call(D.querySelectorAll('.card.open[data-k]'), function (c) { return c.dataset.k; });
    put(SS, SNAP, cur);
  }
  save();
  D.addEventListener('click', function () { setTimeout(save, 0); });
  addEventListener('pagehide', save);

  /* ---------- 1. breaking alerts ---------- */
  var seen = get(LS, 'radar:seen', {});
  for (var sk in seen) if (NOW - seen[sk] > 36 * 3600000) delete seen[sk];
  var fresh = (R.events || []).filter(function (e) { return NOW - e.ts < 1800000 && NOW - e.ts > -600000 && !seen[e.k]; });
  fresh.forEach(function (e) { seen[e.k] = NOW; });
  put(LS, 'radar:seen', seen);
  var queue = fresh.filter(function (e) { return e.kind === 'confirmed'; }).slice(-2)
    .concat(fresh.filter(function (e) { return e.kind !== 'confirmed'; }).slice(-2));
  var LABEL = { warning: 'ICE WARNING', injury: 'INJURY WARNING', averted: 'CR-ICE-IS AVERTED' };
  function last(e) { return e.pos === 'DEF' ? e.player : String(e.player).split(' ').slice(-1)[0]; }
  function pics(e, a, b) {
    var own = (R.owners || {})[e.owner], pl = (R.heads || {})[e.id];
    return (own ? '<img class="' + a + '" src="' + own + '" alt="">' : '') + (pl ? '<img class="' + b + '" src="' + pl + '" alt="">' : '');
  }
  function flurry(ms) {
    if (RM) return;
    var c = D.createElement('canvas'); c.className = 'flurry'; D.body.appendChild(c);
    var x = c.getContext('2d'), W = c.width = innerWidth, H = c.height = innerHeight, F = [], end = Date.now() + ms;
    for (var i = 0; i < Math.min(160, W * H / 5000); i++) F.push({ x: Math.random() * W, y: Math.random() * H - H, r: 1 + Math.random() * 2.6, v: .6 + Math.random() * 1.4, s: Math.random() * 6 });
    (function frame() {
      var left = end - Date.now();
      if (left <= 0) { c.parentNode && c.parentNode.removeChild(c); return; }
      x.clearRect(0, 0, W, H); x.globalAlpha = Math.min(1, left / 600);
      F.forEach(function (f) {
        f.y += f.v; f.s += .02; f.x += Math.sin(f.s) * .4;
        if (f.y > H + 5) { f.y = -5; f.x = Math.random() * W; }
        x.beginPath(); x.arc(f.x, f.y, f.r, 0, 6.283); x.fillStyle = 'rgba(255,255,255,.85)'; x.fill();
      });
      requestAnimationFrame(frame);
    })();
  }
  function slate(e, done) {
    var el = D.createElement('div'); el.className = 'bslate';
    el.innerHTML = '<div class="bs-in"><div class="bs-pics">' + pics(e, 'bs-own', 'bs-pl') + '</div><div class="bs-txt"><b>ICE<br>CONFIRMED</b><small>' +
      esc(e.owner.toUpperCase()) + ' &middot; ' + esc(last(e).toUpperCase()) + ' &middot; ' + Number(e.pts).toFixed(2) + ' &middot; ' + esc(e.game) + '</small></div></div>';
    D.body.appendChild(el); flurry(4500);
    var gone = false;
    function close() {
      if (gone) return; gone = true; el.parentNode && el.parentNode.removeChild(el);
      var t = D.querySelector('.board .tile[data-k="ice:' + e.id + '"] .ribbon');
      if (t) { t.classList.remove('restamp'); t.getBoundingClientRect(); t.classList.add('restamp'); }
      done();
    }
    el.addEventListener('click', close);
    setTimeout(close, RM ? 6000 : 4600);
  }
  function lower(e, done) {
    var col = (R.colors || {})[e.kind] || '#1B4F72', ic = (R.icons || {})[e.kind === 'averted' ? 'safe' : e.kind] || '';
    var right = e.kind === 'averted' ? 'off zero' + (e.low_at ? ' &middot; ' + esc(e.low_at) : '') : esc(e.game);
    var el = D.createElement('div'); el.className = 'lthird'; el.style.setProperty('--tc', col);
    el.innerHTML = '<div class="lt-top"><svg viewBox="0 0 24 24">' + ic + '</svg>' + LABEL[e.kind] + '</div><div class="lt-main"><span class="lt-pics">' + pics(e, 'lt-own', 'lt-pl') +
      '</span><span class="lt-name"><b>' + esc(e.owner) + '</b> &middot; ' + esc(e.player) + ' &middot; <em>' + Number(e.pts).toFixed(2) + '</em></span><span class="lt-clk">' + right + '</span></div>';
    D.body.appendChild(el);
    var gone = false;
    function close() { if (gone) return; gone = true; el.classList.add('out'); setTimeout(function () { el.parentNode && el.parentNode.removeChild(el); done(); }, RM ? 0 : 420); }
    el.addEventListener('click', close);
    setTimeout(close, 8400);
  }
  (function next() {
    var e = queue.shift();
    if (!e) return;
    setTimeout(function () { (e.kind === 'confirmed' ? slate : lower)(e, next); }, 900);
  })();

  /* ---------- 7. the Ice Certificate ---------- */
  function ordinal(n) { var s = ['th', 'st', 'nd', 'rd'], v = n % 100; return n + (s[(v - 20) % 10] || s[v] || s[0]); }
  function loadImg(src) { return new Promise(function (ok) { if (!src) return ok(null); var i = new Image(); i.onload = function () { ok(i); }; i.onerror = function () { ok(null); }; i.src = src; }); }
  function rr(x, X, Y, W, H, r) { x.beginPath(); x.moveTo(X + r, Y); x.arcTo(X + W, Y, X + W, Y + H, r); x.arcTo(X + W, Y + H, X, Y + H, r); x.arcTo(X, Y + H, X, Y, r); x.arcTo(X, Y, X + W, Y, r); x.closePath(); }
  function cover(x, img, X, Y, W, H) {
    var s = Math.max(W / img.width, H / img.height), w = img.width * s, h = img.height * s;
    x.drawImage(img, X + (W - w) / 2, Y, w, h);
  }
  function fit(x, text, font, size, max) { do { x.font = font.replace('#', size); size -= 2; } while (x.measureText(text).width > max && size > 20); }
  function wrap(x, text, cx, y, max, lh) {
    var words = String(text).split(' '), line = '', lines = [];
    words.forEach(function (w) { var t = line ? line + ' ' + w : w; if (x.measureText(t).width > max && line) { lines.push(line); line = w; } else line = t; });
    if (line) lines.push(line);
    lines.slice(0, 2).forEach(function (l, i) { x.fillText(l, cx, y + i * lh); });
  }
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
      var url = URL.createObjectURL(blob);
      m.querySelector('.cm-img').src = url;
      var save = m.querySelector('.cm-save'); save.href = url; save.download = name;
      var file = null;
      try { file = new File([blob], name, { type: 'image/png' }); } catch (e) {}
      var send = m.querySelector('.cm-send');
      if (file && navigator.canShare && navigator.canShare({ files: [file] })) {
        send.hidden = false;
        send.onclick = function () { navigator.share({ files: [file] }).catch(function () {}); };
      }
    }, 'image/png');
    m.addEventListener('click', function (e) { if (e.target === m || e.target.closest('.cm-x')) m.parentNode.removeChild(m); });
  }
  D.addEventListener('click', function (e) {
    var s = e.target.closest && e.target.closest('.chip.share');
    if (!s) return;
    e.stopPropagation(); e.preventDefault();
    var card = s.closest('.card'), d;
    try { d = JSON.parse(card.dataset.cert); } catch (err) { return; }
    var own = card.querySelector('img.own'), pl = card.querySelector('img.pl');
    var fonts = D.fonts && D.fonts.load ? Promise.all([D.fonts.load('800 100px "Open Sans"'), D.fonts.load('600 40px "Open Sans"'), D.fonts.load('400 32px "Open Sans"')]).catch(function () {}) : Promise.resolve();
    Promise.all([fonts, loadImg(own && own.src), loadImg(pl && pl.src)]).then(function (r) { modal(draw(d, r[1], r[2]), d); });
  }, true);
})();
