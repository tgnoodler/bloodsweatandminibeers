"""The GM desk page: site/gm/index.html, unlinked and noindex, built from data/gm/gm_page_wk<N>.json (written by gm2.py).
Tabs: This week, Odds, Waivers, Trades, Owners, Projections, Backtest, Ledger. Everything the page needs is embedded, so it is a static file."""
import json, os, glob, re, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
files = sorted(glob.glob(os.path.join(ROOT, 'data', 'gm', 'gm_page_wk*.json')), key=lambda f: int(re.findall(r'wk(\d+)', f)[0]))
D = json.load(open(files[-1]))
_pw = os.path.join(ROOT, 'data', 'power')
D['power'] = json.load(open(os.path.join(_pw, 'latest.json'))) if os.path.exists(os.path.join(_pw, 'latest.json')) else None
D['power_bt'] = json.load(open(os.path.join(_pw, 'backtest.json'))) if os.path.exists(os.path.join(_pw, 'backtest.json')) else None
D['power_rec'] = json.load(open(os.path.join(_pw, 'record.json'))) if os.path.exists(os.path.join(_pw, 'record.json')) else None
OUT = os.path.join(ROOT, 'site', 'gm'); os.makedirs(OUT, exist_ok=True)

CSS = """
:root{--paper:#f3efe4;--ink:#1e1611;--dim:#5c5a54;--line:#1e161122;--red:#b3121b;--green:#145A3A;--card:#fffdf7}
*{box-sizing:border-box}html,body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.45 Georgia,"Times New Roman",serif}
.wrap{max-width:860px;margin:0 auto;padding:18px 16px 60px}
h1{font-family:"UnifrakturCook","Old English Text MT",Georgia,serif;font-size:34px;margin:0;letter-spacing:.01em}
.kick{font-family:Verdana,sans-serif;font-size:9px;letter-spacing:.22em;text-transform:uppercase;color:var(--dim)}
.mast{border-bottom:3px double var(--ink);padding-bottom:10px;margin-bottom:12px}.mast .sub{font-style:italic;color:var(--dim);margin-top:4px}
.tabs{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 16px;position:sticky;top:0;background:var(--paper);padding:8px 0;z-index:5;border-bottom:1px solid var(--line)}
.tabs button{font-family:Verdana,sans-serif;font-size:10px;letter-spacing:.14em;text-transform:uppercase;padding:8px 10px;border:1px solid var(--ink);background:none;color:var(--ink);cursor:pointer;border-radius:3px}
.tabs button.on{background:var(--ink);color:var(--paper)}
.sec{display:none}.sec.on{display:block}
h2{font-family:Verdana,sans-serif;font-size:11px;letter-spacing:.2em;text-transform:uppercase;color:var(--red);border-bottom:2px solid var(--ink);padding-bottom:4px;margin:22px 0 10px}
table{width:100%;border-collapse:collapse;font-size:13px}th{font-family:Verdana,sans-serif;font-size:8px;letter-spacing:.14em;text-transform:uppercase;color:var(--dim);text-align:left;padding:6px 6px;border-bottom:1px solid var(--ink);cursor:pointer;white-space:nowrap}
td{padding:6px 6px;border-bottom:1px solid var(--line);vertical-align:top}td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;font-family:"Courier New",monospace}
.pos{font-family:Verdana,sans-serif;font-size:8px;letter-spacing:.1em;padding:2px 5px;border-radius:3px;background:#1e161111;color:var(--dim);margin-left:4px}
.up{color:var(--green);font-weight:bold}.dn{color:var(--red);font-weight:bold}.dim{color:var(--dim)}.small{font-size:12px}
.card{border:1px solid var(--line);border-radius:8px;background:var(--card);padding:12px 14px;margin:10px 0}
.card h3{margin:0 0 6px;font-size:16px}.card .why{font-size:13px;color:var(--dim)}
.badge{display:inline-block;font-family:Verdana,sans-serif;font-size:8px;letter-spacing:.12em;text-transform:uppercase;padding:3px 7px;border-radius:3px;margin-right:6px;border:1px solid var(--ink)}
.badge.warm{background:var(--green);color:#fff;border-color:var(--green)}.badge.cold{background:var(--red);color:#fff;border-color:var(--red)}.badge.pick{background:var(--ink);color:var(--paper)}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:12px}@media(max-width:600px){.grid2{grid-template-columns:1fr}}
.stat{display:flex;gap:16px;flex-wrap:wrap;margin:8px 0 14px}.stat div{flex:1 1 120px;border:1px solid var(--line);border-radius:6px;padding:8px 10px;background:var(--card)}
.stat b{display:block;font-size:22px;font-family:"Courier New",monospace}.stat small{font-family:Verdana,sans-serif;font-size:8px;letter-spacing:.14em;text-transform:uppercase;color:var(--dim)}
.cap{font-family:Verdana,sans-serif;font-size:9px;letter-spacing:.06em;color:var(--dim);line-height:1.5;margin:6px 0 0}
select,input{font:13px Georgia,serif;padding:6px 8px;border:1px solid var(--ink);border-radius:3px;background:#fff}
.bar{height:8px;background:#1e161111;border-radius:4px;overflow:hidden}.bar i{display:block;height:100%;background:var(--ink)}
.chg{background:#fff3cd}
"""

JS = r"""
const D = __DATA__;
const P = D.players; const fa = {}; Object.values(D.fa).flat().forEach(p => { fa[p.id] = p; });
function pl(id){ return P[id] || fa[id] || {name:id, pos:'', team:''}; }
function nm(id){ const p = pl(id); return p.name + (p.pos ? ' <span class="pos">' + p.pos + '</span>' : '') + (p.inj ? ' <span class="dim small">' + p.inj + '</span>' : ''); }
function pct(x){ return (x*100).toFixed(1) + '%'; }
function dpct(x){ const s = (x*100).toFixed(1); return (x > 0 ? '<span class="up">+' + s + '</span>' : x < 0 ? '<span class="dn">' + s + '</span>' : '<span class="dim">0.0</span>') + '<span class="dim">%</span>'; }
function show(id){ document.querySelectorAll('.sec').forEach(s => s.classList.toggle('on', s.id === id)); document.querySelectorAll('.tabs button').forEach(b => b.classList.toggle('on', b.dataset.t === id)); try{localStorage.setItem('gm:tab', id)}catch(e){} }
function sortable(t){ const hs = t.rows[0].cells; [].forEach.call(hs, (h, i) => h.addEventListener('click', () => {
  const up = h.classList.contains('on') && !h.classList.contains('up'); [].forEach.call(hs, x => x.classList.remove('on','up')); h.classList.add('on'); if (up) h.classList.add('up');
  const rows = [].slice.call(t.rows, 1); const key = r => { const v = (r.cells[i]||{}).textContent.trim(); const n = parseFloat(v.replace(/[^\d.\-]/g,'')); return isNaN(n) ? v.toLowerCase() : n; };
  rows.sort((a,b) => { const x = key(a), y = key(b); return (x < y ? -1 : x > y ? 1 : 0) * (up ? 1 : -1); }); rows.forEach(r => t.appendChild(r)); })); }

// This week
(function(){
  const me = D.odds[D.me];
  document.getElementById('stats').innerHTML = [['Record', D.record.w + '-' + D.record.l], ['Playoffs', pct(me.playoff)], ['Bye', pct(me.bye)], ['Title', pct(me.title)], ['FAAB left', '$' + D.faab]].map(x => '<div><b>' + x[1] + '</b><small>' + x[0] + '</small></div>').join('');
  let h = '<table><tr><th>Slot</th><th>Start</th><th class="n">Proj</th><th>Set now</th><th class="n">Proj</th></tr>';
  D.slots.forEach((s, i) => { const b = D.lineup.best[i], c = D.lineup.set[i]; const chg = b !== c;
    h += '<tr' + (chg ? ' class="chg"' : '') + '><td>' + s + '</td><td>' + (b ? nm(b) : '-') + '</td><td class="n">' + (b ? pl(b).weeks[D.week].toFixed(1) : '') + '</td><td>' + (c ? nm(c) : '<i>empty</i>') + '</td><td class="n">' + (c ? pl(c).weeks[D.week].toFixed(1) : '') + (chg ? ' <b>change</b>' : '') + '</td></tr>'; });
  h += '</table><p class="cap">Best lineup ' + D.lineup.best_pts + ' against ' + D.lineup.set_pts + ' as set. Highlighted rows differ.</p>';
  document.getElementById('lineup').innerHTML = h;
  const byes = {}; D.roster.forEach(p => p.bye.forEach(w => { (byes[w] = byes[w] || []).push(p.name); }));
  document.getElementById('byes').innerHTML = Object.keys(byes).sort((a,b)=>a-b).map(w => '<div><b>Week ' + w + '</b>: ' + byes[w].join(', ') + '</div>').join('') || '<span class="dim">None left.</span>';
})();

// Power
(function(){
  const W = D.power; if (!W) { document.getElementById('power').innerHTML = '<p class="dim">Not built yet.</p>'; return; }
  let h = '<p class="small dim">Week ' + W.week + ', frozen ' + W.frozen + '.</p><table id="pw_t"><tr><th class="n">#</th><th>Owner</th><th class="n">Move</th><th>Record</th><th class="n">Strength</th><th class="n">Range</th><th class="n">Usage, played</th><th class="n">Projected, ahead</th><th class="n">Lineup eff.</th></tr>';
  W.order.forEach((o, i) => { const r = W.ranking[o]; const mv = r.prev ? (r.prev - r.rank) : null; const arrow = mv == null ? '<span class="dim">new</span>' : mv > 0 ? '<span class="up">&#9650;' + mv + '</span>' : mv < 0 ? '<span class="dn">&#9660;' + (-mv) + '</span>' : '<span class="dim">&middot;</span>';
    h += '<tr' + (o === D.me ? ' class="chg"' : '') + '><td class="n">' + (i + 1) + '</td><td>' + o + '</td><td class="n">' + arrow + '</td><td>' + r.record + '</td><td class="n">' + r.strength.toFixed(1) + ' <span class="dim small">&plusmn;' + r.se.toFixed(0) + '</span></td><td class="n">' + r.lo + '&ndash;' + r.hi + '</td><td class="n">' + r.backward.toFixed(1) + '</td><td class="n">' + r.forward.toFixed(1) + '</td><td class="n">' + (100 * r.eff).toFixed(1) + '%</td></tr>'; });
  document.getElementById('power').innerHTML = h + '</table><p class="cap">' + W.recipe + ' Strength is the expected weekly score; range is where the rank lands in 80 percent of draws from the posterior.</p>';
  sortable(document.getElementById('pw_t'));
  document.getElementById('powerpicks').innerHTML = '<table><tr><th>Game</th><th>Pick</th><th class="n">Confidence</th></tr>' + W.predictions.map(p => '<tr><td>' + p.a + ' vs ' + p.b + '</td><td>' + p.pick + '</td><td class="n">' + Math.round(100 * Math.max(p.p_a, 1 - p.p_a)) + '%</td></tr>').join('') + '</table>';
  const B = D.power_bt; if (B) { const s = B.summary; const names = {model: 'This ranking', standings: 'The standings', points: 'Points for', last3: 'Last three weeks'};
    document.getElementById('powerbt').innerHTML = '<table><tr><th>Ranking</th><th class="n">Rank correlation, next four weeks</th><th class="n">Head-to-head picks</th></tr>' + Object.entries(s).map(([k, v]) => '<tr' + (k === 'model' ? ' class="chg"' : '') + '><td>' + names[k] + '</td><td class="n">' + (v.spearman >= 0 ? '+' : '') + v.spearman.toFixed(3) + '</td><td class="n">' + (100 * v.picks).toFixed(1) + '%</td></tr>').join('') + '</table><p class="cap">2023 to 2025, every week 4 through 13, each ranking built with only what was known then and scored against the next four weeks: ' + s.model.n_weeks + ' rankings, ' + s.model.n_games + ' games. Correlation is Spearman between rank and points scored; picks are straight head-to-head calls by rank.</p>'; }
  const R = D.power_rec; if (R && R.weeks.length) { document.getElementById('powerrec').innerHTML = '<div class="stat"><div><b>' + R.picks[0] + '/' + R.picks[1] + '</b><small>picks right</small></div><div><b>' + (R.spearman_avg == null ? '-' : (R.spearman_avg >= 0 ? '+' : '') + R.spearman_avg.toFixed(2)) + '</b><small>rank vs points, avg</small></div></div><table><tr><th>Week</th><th class="n">Picks</th><th class="n">Rank vs points</th><th>Top scorer (his rank)</th></tr>' + R.weeks.map(w => '<tr><td>' + w.week + '</td><td class="n">' + w.picks + '</td><td class="n">' + (w.spearman >= 0 ? '+' : '') + w.spearman.toFixed(2) + '</td><td>' + w.top + ' (' + w.top_rank + ')</td></tr>').join('') + '</table>'; }
  else document.getElementById('powerrec').innerHTML = '<p class="dim">Nothing settled yet. The first ranking is scored after its week is played.</p>';
})();
// Odds
(function(){
  const rows = Object.entries(D.odds).sort((a,b) => b[1].title - a[1].title);
  let h = '<table id="odds_t"><tr><th>Owner</th><th class="n">Wins</th><th class="n">Playoffs</th><th class="n">Bye</th><th class="n">Final</th><th class="n">Title</th></tr>';
  rows.forEach(([o, v]) => { h += '<tr' + (o === D.me ? ' class="chg"' : '') + '><td>' + o + '</td><td class="n">' + v.wins.toFixed(1) + '</td><td class="n">' + pct(v.playoff) + '</td><td class="n">' + pct(v.bye) + '</td><td class="n">' + pct(v.final) + '</td><td class="n">' + pct(v.title) + '</td></tr>'; });
  document.getElementById('odds').innerHTML = h + '</table>'; sortable(document.getElementById('odds_t'));
})();
// Waivers
(function(){
  let h = '<table id="wire_t"><tr><th>Pickup</th><th class="n">ROS</th><th>Drop</th><th class="n">Lineup gain</th><th class="n">Title</th><th class="n">Bid</th><th>Who else wants him</th></tr>';
  D.wire.forEach(x => { h += '<tr><td>' + x.name + ' <span class="pos">' + x.pos + '</span> <span class="dim small">' + (x.team||'') + '</span></td><td class="n">' + x.ros + '</td><td>' + x.drop + '</td><td class="n">+' + x.gain + '</td><td class="n">' + (x.d_title == null ? '<span class="dim">not simulated</span>' : dpct(x.d_title)) + '</td><td class="n"><b>$' + x.bid + '</b></td><td class="small">' + (x.rivals.length ? x.rivals.map(r => r[0] + ' ~$' + r[1]).join(', ') : '<span class="dim">nobody</span>') + '</td></tr>'; });
  document.getElementById('wire').innerHTML = h + '</table><p class="cap">Gain is the change in your best lineups over the rest of the season after the drop. The bid is one dollar over the strongest rival\'s likely bid, read from his need, how he has bid before and what he has left, floored at half the gain.</p>';
  sortable(document.getElementById('wire_t'));
})();
// Trades
(function(){
  const sel = document.getElementById('partner'); const owners = Array.from(new Set(D.trades.map(t => t.other))).sort();
  sel.innerHTML = '<option value="">All owners</option>' + owners.map(o => '<option>' + o + '</option>').join('');
  function render(){
    const who = sel.value; let h = '';
    D.trades.forEach((t, i) => { if (who && t.other !== who) return; const top = D.top5.indexOf(i);
      h += '<div class="card"><h3>' + (top >= 0 ? '<span class="badge pick">Pick ' + (top + 1) + '</span>' : '') + 'To ' + t.other + ': give ' + t.give.join(' and ') + ' for ' + t.got.join(' and ') + '</h3>'
        + '<div class="grid2"><div><div class="kick">You</div>Title ' + dpct(t.d_title) + ' &middot; Playoffs ' + dpct(t.d_playoff) + ' &middot; lineup points ' + (t.gm >= 0 ? '+' : '') + t.gm + '</div>'
        + '<div><div class="kick">' + t.other + '</div>Title ' + dpct(t.o_title) + ' &middot; Playoffs ' + dpct(t.o_playoff) + ' &middot; lineup points ' + (t.gt >= 0 ? '+' : '') + t.gt + '</div></div>'
        + '<div class="why" style="margin-top:8px"><span class="badge ' + t.accept + '">' + (t.accept === 'warm' ? 'has traded' : t.accept === 'cool' ? 'has traded once' : 'never traded') + '</span>' + (t.fits ? '<span class="badge">buys what you send</span>' : '') + ' ' + t.read + '</div></div>'; });
    document.getElementById('trades').innerHTML = h || '<p class="dim">No trade clears the bar with this owner.</p>';
  }
  sel.addEventListener('change', render); render();
})();
// Owners
(function(){
  let h = '<table id="own_t"><tr><th>Owner</th><th class="n">Trades</th><th class="n">Claims</th><th class="n">Avg bid</th><th class="n">Overpay</th><th>Buys</th><th>Drafted, held</th><th class="n">FAAB</th><th>Read</th></tr>';
  Object.entries(D.owners).forEach(([o, t]) => { h += '<tr><td>' + o + '</td><td class="n">' + t.trades + '</td><td class="n">' + t.claims + '</td><td class="n">$' + t.avg_bid + '</td><td class="n">' + (t.overpay == null ? '-' : '$' + t.overpay) + '</td><td class="small">' + Object.entries(t.buys).map(e => e[0] + ' ' + e[1]).join(', ') + '</td><td class="n">' + t.drafted_held + '</td><td class="n">$' + t.faab_left + '</td><td class="small">' + t.read + '</td></tr>'; });
  document.getElementById('owners').innerHTML = h + '</table><p class="cap">Every transaction and lineup since 2023. Overpay is the winning bid against the next-best bid on the same man.</p>'; sortable(document.getElementById('own_t'));
})();
// Projections
(function(){
  const weeks = Object.keys(D.roster[0].weeks).map(Number);
  function table(rows, id){ let h = '<table id="' + id + '"><tr><th>Player</th><th class="n">ROS</th>' + weeks.map(w => '<th class="n">' + w + '</th>').join('') + '<th>Usage</th></tr>';
    rows.forEach(p => { h += '<tr><td>' + p.name + ' <span class="pos">' + p.pos + '</span> <span class="dim small">' + (p.team||'') + (p.inj ? ' ' + p.inj : '') + '</span></td><td class="n"><b>' + p.ros + '</b></td>' + weeks.map(w => { const v = p.weeks[w], m = p.market[w]; const d = v - m; return '<td class="n' + (p.bye.indexOf(w) >= 0 ? ' dim' : '') + '" title="market ' + (m||0).toFixed(1) + '">' + (v ? v.toFixed(0) : '<span class="dim">-</span>') + (Math.abs(d) >= 2 ? '<small class="' + (d > 0 ? 'up' : 'dn') + '">' + (d > 0 ? '&#9650;' : '&#9660;') + '</small>' : '') + '</td>'; }).join('')
      + '<td class="small dim">' + (p.info.tgt != null ? (p.info.att ? p.info.att + ' att, ' : '') + (p.info.car ? p.info.car + ' car, ' : '') + (p.info.tgt ? p.info.tgt + ' tgt' : '') + (p.info.implied ? ', line ' + p.info.implied : '') : '') + '</td></tr>'; });
    return h + '</table>'; }
  document.getElementById('proj').innerHTML = table(D.roster, 'proj_t') + '<p class="cap">Weekly means that ship: 30 percent the usage model, 70 percent the market, injuries and byes applied. A triangle marks a week where the model and the market disagree by two or more; hover for the market number. Usage is recency-weighted opportunity per game and this week\'s implied team total.</p>';
  sortable(document.getElementById('proj_t'));
  let h = ''; Object.entries(D.fa).forEach(([pos, rows]) => { if (!rows.length) return; h += '<h2>Best on the wire, ' + pos + '</h2>' + table(rows.slice(0, 5), 'fa_' + pos); });
  document.getElementById('fa').innerHTML = h;
})();
// Backtest
(function(){
  let h = '<table><tr><th>Season</th><th class="n">Player-weeks</th><th class="n">Usage model</th><th class="n">Market (Sleeper)</th><th class="n">Blend, what ships</th><th class="n">Last four weeks</th></tr>';
  Object.entries(D.backtest).forEach(([s, r]) => { const f = x => x[0].toFixed(2) + ' / ' + x[1].toFixed(2) + ' / ' + (x[2] >= 0 ? '+' : '') + x[2].toFixed(2); h += '<tr><td>' + s + '</td><td class="n">' + r.n + '</td><td class="n">' + f(r.model) + '</td><td class="n">' + f(r.market) + '</td><td class="n"><b>' + f(r['blend' + D.blend]) + '</b></td><td class="n">' + f(r.naive) + '</td></tr>'; });
  document.getElementById('backtest').innerHTML = h + '</table><p class="cap">Mean absolute error / root mean square error / bias, in league points per player-week, on every player the usage model projected at six or more. Lower is better. The usage model alone trails the market by about a third of a point a week; the 30/70 blend ties the market, so the blend ships and the usage layer is kept for its reasoning and its disagreements. Residual spread by position feeds the simulation: ' + Object.entries(D.sd).map(e => e[0] + ' ' + e[1].toFixed(2)).join(', ') + '.</p>';
})();
// Ledger
(function(){
  const r = D.ledger_record; let h = '<div class="stat"><div><b>' + r.n + '</b><small>calls settled</small></div><div><b>' + (r.n ? Math.round(100 * r.hits / r.n) + '%' : '-') + '</b><small>right</small></div></div>';
  h += '<table><tr><th>Week</th><th>Call</th><th>Projected</th><th>Result</th></tr>';
  D.ledger.slice().reverse().forEach(e => { let call = '', proj = '', res = e.settled ? (e.hit ? '<span class="up">right</span>' : '<span class="dn">wrong</span>') : '<span class="dim">open</span>';
    if (e.kind === 'start') { call = 'Start ' + nm(e.start) + ' over ' + nm(e.sit); proj = e.proj_start.toFixed(1) + ' vs ' + e.proj_sit.toFixed(1); if (e.settled) res += ' <span class="dim small">' + e.actual_start.toFixed(1) + ' vs ' + e.actual_sit.toFixed(1) + '</span>'; }
    else if (e.kind === 'pickup') { call = 'Claim ' + nm(e.pid) + ' for ' + nm(e.drop) + ' at $' + e.bid; proj = '+' + e.gain + ' ROS'; if (e.settled) res += ' <span class="dim small">' + e.actual_pickup.toFixed(1) + ' vs ' + e.actual_drop.toFixed(1) + '</span>'; }
    else { call = 'Trade with ' + e.other + ': ' + e.give.map(nm).join(', ') + ' for ' + e.got.map(nm).join(', '); proj = 'title ' + dpct(e.d_title); res = '<span class="dim">scored at season end</span>'; }
    h += '<tr><td>' + e.week + '</td><td>' + call + '</td><td class="small">' + proj + '</td><td>' + res + '</td></tr>'; });
  document.getElementById('ledger').innerHTML = h + '</table>';
})();
document.querySelectorAll('.tabs button').forEach(b => b.addEventListener('click', () => show(b.dataset.t)));
let t0 = 'week'; try { t0 = localStorage.getItem('gm:tab') || 'week'; } catch(e) {} show(t0);
"""

data_js = JS.replace('__DATA__', json.dumps(D, separators=(',', ':')).replace('</', '<\\/'))
html_page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex,nofollow"><title>The GM Desk</title><style>{CSS}</style></head><body><div class="wrap">
<div class="mast"><div class="kick">Blood, Sweat &amp; Mini Beers &middot; private desk</div><h1>The GM Desk</h1><div class="sub">{html.escape(D['me'])}, Week {D['week']} &middot; built {html.escape(D['built'])}</div></div>
<div class="tabs"><button data-t="week">This week</button><button data-t="powerS">Power</button><button data-t="oddsS">Odds</button><button data-t="wireS">Waivers</button><button data-t="tradesS">Trades</button><button data-t="ownersS">Owners</button><button data-t="projS">Projections</button><button data-t="btS">Backtest</button><button data-t="ledS">Ledger</button></div>
<div class="sec" id="week"><div class="stat" id="stats"></div><h2>Lineup</h2><div id="lineup"></div><h2>Byes ahead</h2><div id="byes"></div></div>
<div class="sec" id="powerS"><h2>Power rankings</h2><div id="power"></div><h2>This week's picks</h2><div id="powerpicks"></div><h2>Does it predict</h2><div id="powerbt"></div><h2>The record</h2><div id="powerrec"></div></div>
<div class="sec" id="oddsS"><h2>Rest of season, simulated</h2><div id="odds"></div><p class="cap">Every remaining week, head to head and against the median, then the six-team bracket, thousands of times, with each team's best lineup and each player's spread from the backtest.</p></div>
<div class="sec" id="wireS"><h2>Waivers</h2><div id="wire"></div></div>
<div class="sec" id="tradesS"><h2>Trades</h2><p class="small">Every trade here makes both lineups better by projection. The five picks are the ones that move your title odds the most, one per owner, judged against how he actually deals. <select id="partner"></select></p><div id="trades"></div></div>
<div class="sec" id="ownersS"><h2>The other eleven</h2><div id="owners"></div></div>
<div class="sec" id="projS"><h2>Your roster, week by week</h2><div id="proj"></div><div id="fa"></div></div>
<div class="sec" id="btS"><h2>Does the projection hold up</h2><div id="backtest"></div></div>
<div class="sec" id="ledS"><h2>The record</h2><div id="ledger"></div></div>
</div><script>{data_js}</script></body></html>"""
open(os.path.join(OUT, 'index.html'), 'w').write(html_page)
print(f"gm page: {os.path.join(OUT, 'index.html')} {len(html_page) // 1024} KB")
