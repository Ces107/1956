/* The same place from the air in 1956-57 and today, with one bar between the two photographs.
   Both photographs, the streets and their numbers come from the Instituto Geográfico Nacional, asked for by the page itself (CC BY 4.0 scne.es). The names of the towns: ../pueblos/data.js.
   The place goes in the part of the address after #, which no server receives: #lat,lon,zoom,Name_of_the_street
   ?nosotros=1: this browser is not counted · ?de=wa: the link came from a message */
(() => {
  'use strict';
  const $ = i => document.getElementById(i), P0 = JSON.parse(document.body.dataset.p), ROOT = document.body.dataset.root, V = $('view'), M = $('map'), g = M.getContext('2d'), B = $('bar'), Q = new URLSearchParams(location.search);
  const el = (t, o = {}, ...k) => { const e = Object.assign(document.createElement(t), o); e.append(...k.filter(Boolean)); return e; }, lim = (v, a, b) => Math.max(a, Math.min(b, v)), CALM = matchMedia('(prefers-reduced-motion:reduce)').matches;
  const HOME = 'https://cesio.es/1956/', NONE = ['35', '38', '51', '52'];   // Canary Islands, Ceuta and Melilla: that flight did not go there

  // ---------- counting: only what was done and in which province, never the place
  const OURS = (() => { try { const q = Q.get('nosotros'), k = 'adivina:nosotros'; if (q !== null) { localStorage.setItem(k, q === '0' ? '0' : '1'); } return location.hostname !== 'cesio.es' || localStorage.getItem(k) === '1'; } catch (e) { return location.hostname !== 'cesio.es'; } })();
  const src = (() => {
    const w = Q.get('de'); if (['wa', 'fb', 'tt', 'ig', 'yt', 'g', 'press', 'link'].includes(w)) { return w; } let h = ''; try { h = new URL(document.referrer).hostname; } catch (e) { return 'direct'; }
    return (Object.entries({ fb: /(^|\.)(facebook\.com|fb\.me)$/, wa: /(^|\.)(whatsapp\.com|wa\.me)$/, tt: /(^|\.)tiktok\.com$/, ig: /(^|\.)instagram\.com$/, yt: /(^|\.)(youtube\.com|youtu\.be)$/, g: /(^|\.)google\.[a-z.]+$/ }).find(e => e[1].test(h)) || ['link'])[0];
  })();
  const once = new Set(), tell = (ev, how) => { if (ev !== 'share' && once.has(ev)) { return; } once.add(ev); if (!OURS) { try { navigator.sendBeacon('https://gamekit-api.onrender.com/v1/city/web', new Blob([JSON.stringify({ ev, city: '1956', block: town[0] ? +town[0].slice(0, 2) : 0, src, how })], { type: 'text/plain' })); } catch (e) { /* nothing is lost */ } } };

  // ---------- where: x and y from 0 to 1 over the whole world, z as in any map (256 points at 0)
  const X = lon => (lon + 180) / 360, Y = lat => .5 - Math.log(Math.tan((90 + lat) * Math.PI / 360)) / 2 / Math.PI, LON = x => x * 360 - 180, LAT = y => Math.atan(Math.sinh(Math.PI * (1 - 2 * y))) * 180 / Math.PI;
  const H1 = document.querySelector('h1').textContent, LINE = $('told').textContent, told = s => { $('told').textContent = s; };
  let town = P0, cx = X(P0[2]), cy = Y(P0[3]), z = 16, bar = 0, vw = 1, vh = 1, dpr = 1, ring = null, title = P0[1], where = P0[5], moved = false, anim = 0, opened = false, gone = false;
  const metre = lat => 256 / 40075016.7 / Math.cos(lat * Math.PI / 180), across = (m, lat) => Math.log2(Math.max(Math.min(vw, vh * 1.35), 260) / m / metre(lat)), ZMIN = 12.5, ZMAX = 19.5;

  // ---------- the two photographs. The old one in squares of 512, that of today in squares of 256
  const WMS = 'https://www.ign.es/wms/pnoa-historico?service=WMS&request=GetMap&version=1.3.0&layers=AMS_1956-1957&styles=&crs=EPSG:3857&format=image/jpeg&width=512&height=512&bbox=', H = 20037508.342789244;
  const LAYERS = [
    { s: 512, top: 18, url: (l, x, y) => { const n = 2 * H / (256 * 2 ** l) * 512; return WMS + [x * n - H, H - (y + 1) * n, (x + 1) * n - H, H - y * n].map(v => v.toFixed(3)).join(); } },
    { s: 256, top: 19, url: (l, x, y) => `https://www.ign.es/wmts/pnoa-ma?layer=OI.OrthoimageCoverage&style=default&tilematrixset=GoogleMapsCompatible&Service=WMTS&Request=GetTile&Version=1.0.0&Format=image/jpeg&TileMatrix=${l}&TileCol=${x}&TileRow=${y}` }
  ];
  const T = new Map(); let turn = 0; const probe = el('canvas', { width: 8, height: 8 }).getContext('2d', { willReadFrequently: true });
  const blank = im => { probe.drawImage(im, 0, 0, 8, 8); const d = probe.getImageData(0, 0, 8, 8).data; for (let i = 0; i < 256; i += 4) { if (d[i] < 253) { return false; } } return true; };
  function load(k, t) {
    const im = new Image(), end = ok => { clearTimeout(clock); im.onload = im.onerror = null; if (T.get(k) !== t) { im.src = ''; return; } if (ok) { t.im = im; t.none = t.a === 0 && blank(im); t.state = 2; } else { im.src = ''; t.fails++; t.state = 3; if (t.fails < 3) { setTimeout(() => { if (T.get(k) === t && t.state === 3) { load(k, t); } }, 1500 * 2 ** t.fails + Math.random() * 800); } } draw(); };
    const clock = setTimeout(() => end(false), 15000); t.stop = () => end(false); t.state = 1; t.since = t.since || performance.now(); im.crossOrigin = 'anonymous'; im.onload = () => end(true); im.onerror = () => end(false); im.src = LAYERS[t.a].url(t.l, t.x, t.y);
  }
  // paints one photograph; ask = also asks for what is missing. Answers how much of what is seen is there: { all, got, none, bad }
  function paint(c, a, w, h, vx, vy, vz, scale, ask) {
    const L = LAYERS[a], l = lim(Math.round(vz + Math.log2(scale) - .15), 10, L.top), k = 256 * 2 ** vz, n = 256 * 2 ** l / L.s, side = k / n, x0 = vx * k - w / 2, y0 = vy * k - h / 2, out = { all: 0, got: 0, none: 0, bad: 0, since: 0, soft: 0 };
    const want = (l, x, y) => { const key = `${a}/${l}/${x}/${y}`; let t = T.get(key); if (!t && ask) { t = { a, l, x, y, state: 0, fails: 0 }; T.set(key, t); load(key, t); } if (t) { t.used = turn; } return t; };
    for (let y = Math.floor(y0 / side); y * side < y0 + h; y++) {
      for (let x = Math.floor(x0 / side); x * side < x0 + w; x++) {
        if (l > 13) { want(l - 3, x >> 3, y >> 3); } const t = want(l, x, y); out.all++;   // the coarse one covers sixty-four: moving fast shows it, never a hole
        const px = Math.round(x * side - x0), py = Math.round(y * side - y0), pw = Math.round((x + 1) * side - x0) - px, ph = Math.round((y + 1) * side - y0) - py;
        if (t && t.state === 2) { out.got++; if (t.none) { out.none++; } else { c.drawImage(t.im, px, py, pw, ph); } continue; }
        if (t && t.state === 3 && t.fails > 2) { out.bad++; } if (t && t.since) { out.since = Math.max(out.since, performance.now() - t.since); }
        for (let u = 1; u < 6; u++) { const f = 2 ** u, q = T.get(`${a}/${l - u}/${Math.floor(x / f)}/${Math.floor(y / f)}`); if (q && q.state === 2 && !q.none) { q.used = turn; const s = L.s / f; c.drawImage(q.im, (x - Math.floor(x / f) * f) * s, (y - Math.floor(y / f) * f) * s, s, s, px, py, pw, ph); out.soft++; break; } }   // meanwhile, a coarser one
      }
    }
    return out;
  }
  function pencil(c, x, y, r) {   // the turn of a grease pencil round a place, not quite closed
    c.save(); c.translate(x, y); c.lineCap = 'round'; for (const [w, s] of [[r * .3, '#0007'], [r * .17, '#ff5a3c']]) { c.beginPath(); for (let i = 0; i <= 60; i++) { const t = -2.3 + i / 60 * 7.1, q = r * (1 + .05 * Math.sin(t * 2.3) + i / 60 * .13); c[i ? 'lineTo' : 'moveTo'](Math.cos(t) * q * 1.08, Math.sin(t) * q); } c.lineWidth = w; c.strokeStyle = s; c.stroke(); } c.restore();
  }
  let due = 0; const draw = () => { if (!due) { due = requestAnimationFrame(() => { due = 0; frame(); }); } };
  const spot = (w, h, vx, vy, vz) => { const k = 256 * 2 ** vz; return [(ring[0] - vx) * k + w / 2, (ring[1] - vy) * k + h / 2]; };
  function frame() {
    turn++; g.setTransform(dpr, 0, 0, dpr, 0, 0); g.fillStyle = '#1d1b18'; g.fillRect(0, 0, vw, vh); const at = Math.round(bar * vw);
    g.save(); g.beginPath(); g.rect(at, 0, vw - at, vh); g.clip(); const b = paint(g, 1, vw, vh, cx, cy, z, dpr, true); g.restore();
    g.save(); g.beginPath(); g.rect(0, 0, at, vh); g.clip(); const a = paint(g, 0, vw, vh, cx, cy, z, dpr, true); g.restore();
    if (ring) { const [x, y] = spot(vw, vh, cx, cy, z); if (x > -60 && y > -60 && x < vw + 60 && y < vh + 60) { pencil(g, x, y, 23); } }
    B.style.transform = `translateX(${at}px)`; B.setAttribute('aria-valuenow', Math.round(bar * 100)); $('then').style.opacity = at > $('then').offsetWidth + 6 ? 1 : 0; $('now').style.opacity = vw - at > $('now').offsetWidth + 6 ? 1 : 0;
    tellState(a, b); for (const [k, t] of T) { if (t.state === 1 && t.used < turn - 12) { T.delete(k); t.stop(); } }   // what was only passed by is no longer asked for
    if (T.size > 420) { for (const [k, t] of [...T].sort((p, q) => (p[1].used || 0) - (q[1].used || 0)).slice(0, 140)) { if (t.used !== turn && t.state !== 1) { T.delete(k); } } }
  }

  // ---------- one honest sentence when a photograph is late, is not there or does not exist
  let said = '', late = 0; const S = $('say');
  function tellState(a, b) {
    const none = a.got > 0 && a.none === a.got && a.got === a.all, seen = a.got > a.none, enough = a.got >= a.all * .7 && seen; let s = '';
    if (none) { s = 'De este sitio no hay foto de 1956-57. La que ves es de hoy.'; }
    else if (!seen && a.bad) { s = b.got ? 'La foto de 1956-57 no llega: el Instituto Geográfico no responde. La que ves es de hoy.' : 'El Instituto Geográfico no responde, y las dos fotos son suyas. Prueba dentro de un rato.'; }
    else if (!b.got && b.bad) { s = 'La foto de hoy no llega: el Instituto Geográfico no responde.'; }
    else if (!enough && a.since > (a.got + a.soft >= a.all ? 9000 : 2500)) { s = 'La foto de 1956-57 está tardando en llegar.'; } else if (b.got < b.all * .5 && b.since > (b.got + b.soft >= b.all ? 9000 : 2500)) { s = 'La foto de hoy está tardando en llegar.'; }
    if (s !== said) { said = s; S.hidden = !s; S.firstChild.textContent = s; $('retry').hidden = !/responde/.test(s); }
    clearTimeout(late); if (!s && (!enough || b.got < b.all * .5)) { late = setTimeout(draw, 2600); } gone = none; $('send').disabled = !enough || !b.got; B.hidden = none || !opened;
    if (none && bar && !moved) { bar = 0; draw(); } if (!opened && enough) { opened = true; B.hidden = false; slide(); }
  }
  $('retry').onclick = () => { for (const [k, t] of T) { if (t.state === 3) { T.delete(k); } } said = ''; S.hidden = true; draw(); };
  function slide() { if (moved) { return; } const goal = .5, t0 = performance.now(); if (CALM) { bar = goal; draw(); return; } const step = t => { if (moved || gone) { return; } const k = Math.min(1, Math.max(0, t - t0) / 1300); bar = goal * (1 - (1 - k) ** 3); draw(); if (k < 1) { requestAnimationFrame(step); } }; requestAnimationFrame(step); }

  // ---------- the fingers: near the bar it moves the bar, elsewhere the photographs; two fingers come closer
  function setBar(v) { bar = lim(v, 0, 1); if (!moved) { moved = true; tell('play'); setTimeout(book, 12000); } draw(); }
  const F = new Map(); let mode = '', gap = 0, off = 0, tap = 0, still = 0, speed = [0, 0];
  const pt = e => { const r = V.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; }, near = p => !B.hidden && Math.abs(p[0] - bar * vw) < 30;
  function zoom(d, p) { const n = lim(z + d, ZMIN, ZMAX), k = 256 * 2 ** z, m = 256 * 2 ** n, dx = p[0] - vw / 2, dy = p[1] - vh / 2; cx += dx / k - dx / m; cy += dy / k - dy / m; z = n; draw(); settle(); }
  const pan = (dx, dy) => { const k = 256 * 2 ** z; cx = lim(cx - dx / k, X(-18.4), X(4.6)); cy = lim(cy - dy / k, Y(44.1), Y(27.4)); draw(); };
  V.addEventListener('pointerdown', e => { if (e.button || e.target.closest('a,button')) { return; } const p = pt(e); cancelAnimationFrame(anim); anim = 0; F.set(e.pointerId, p); V.setPointerCapture(e.pointerId); if (document.activeElement === $('q')) { $('q').blur(); } if (F.size > 1) { mode = 'two'; gap = 0; } else { mode = near(p) ? 'bar' : 'pan'; off = p[0] - bar * vw; still = e.timeStamp; speed = [0, 0]; } V.classList.toggle('drag', mode === 'pan'); });
  V.addEventListener('pointermove', e => { const p = pt(e), o = F.get(e.pointerId); if (!o) { V.classList.toggle('edge', near(p)); return; } F.set(e.pointerId, p);
    if (mode === 'bar') { if (Math.abs(p[0] - o[0]) > 0) { setBar((p[0] - off) / vw); } } else if (mode === 'pan') { pan(p[0] - o[0], p[1] - o[1]); speed = [speed[0] * .6 + (p[0] - o[0]) * .4, speed[1] * .6 + (p[1] - o[1]) * .4]; if (Math.hypot(p[0] - o[0], p[1] - o[1]) > 3) { still = 0; } }
    else if (F.size === 2) { const [a, b] = [...F.values()], n = Math.hypot(a[0] - b[0], a[1] - b[1]); if (gap) { zoom(Math.log2(n / gap), [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]); } gap = n; } });
  const up = e => { if (!F.delete(e.pointerId)) { return; } gap = 0; V.classList.remove('drag');
    if (mode === 'pan' && e.type === 'pointerup') { if (still && e.timeStamp - still < 260) { const p = pt(e); if (tap && e.timeStamp - tap < 330) { tap = 0; glide(z + 1, p); } else { tap = e.timeStamp; } } else if (!CALM && Math.hypot(...speed) > 4) { let [a, b] = speed; const run = () => { a *= .92; b *= .92; pan(a, b); if (Math.hypot(a, b) > .4) { anim = requestAnimationFrame(run); } else { settle(); } }; anim = requestAnimationFrame(run); } }
    mode = F.size ? 'pan' : ''; settle(); };
  V.addEventListener('pointerup', up); V.addEventListener('pointercancel', up); V.addEventListener('wheel', e => { e.preventDefault(); zoom(-lim(e.deltaY, -120, 120) / 260, pt(e)); }, { passive: false });
  function glide(to, p) { to = lim(to, ZMIN, ZMAX); const from = z, t0 = performance.now(); if (CALM) { zoom(to - from, p); return; } const step = t => { const k = Math.min(1, Math.max(0, t - t0) / 260); zoom(from + (to - from) * (1 - (1 - k) ** 2) - z, p); if (k < 1) { anim = requestAnimationFrame(step); } }; anim = requestAnimationFrame(step); }
  $('in').onclick = () => glide(z + 1, [vw / 2, vh / 2]); $('out').onclick = () => glide(z - 1, [vw / 2, vh / 2]);
  B.addEventListener('keydown', e => { const d = { ArrowLeft: -.03, ArrowRight: .03, PageDown: -.2, PageUp: .2, Home: -1, End: 1 }[e.key]; if (d) { e.preventDefault(); setBar(bar + d); } });

  // ---------- the address of this very place, and its name: when somebody has gone away from the place that was asked for, its name no longer says where this is
  const clean = s => String(s || '').replace(/[^\p{L}\p{N} .,'ºª()/-]/gu, '').replace(/\s+/g, ' ').trim().slice(0, 60);
  const mark = () => `#${LAT(cy).toFixed(5)},${LON(cx).toFixed(5)},${z.toFixed(1)}${ring ? ',' + clean(title).replace(/ /g, '_') : ''}`; let calm = 0, home = null;
  const far = () => home && Math.hypot(cx - home[0], cy - home[1]) * 256 / metre(LAT(cy)) > home[2];
  function settle() { clearTimeout(calm); calm = setTimeout(() => { history.replaceState(null, '', ROOT + (town[0] ? town[4] + '/' : '') + mark()); naming(); }, 500); }
  async function naming() {   // the street nearest to the middle, asked only after going far from the place that was chosen
    if (!far()) { return; } const lat = LAT(cy), lon = LON(cx), me = home = [cx, cy, 350]; ring = null; title = 'Este lugar'; where = ''; label();
    try { const a = await ask('reverseGeocode', { lon: lon.toFixed(6), lat: lat.toFixed(6) }), t = a && a.muniCode && (await names()).find(x => x.id === a.muniCode); if (me !== home || !t || Math.hypot((a.lng - lon) * Math.cos(lat * Math.PI / 180), a.lat - lat) * 111320 > 1500) { return; } if (t.id !== town[0]) { town = row(t); hint(); head(); } title = town[1]; where = 'Cerca de ' + street(a, town); label(); history.replaceState(null, '', ROOT + town[4] + '/' + mark()); } catch (e) { /* it stays without a name */ }
  }
  const head = () => { document.querySelector('h1').textContent = town[0] === P0[0] ? H1 : 'Tu calle hace 70 años'; for (const i of ['own', 'what']) { if ($(i)) { $(i).hidden = town[0] !== P0[0]; } } };
  const label = () => { $('name').replaceChildren(el('b', { textContent: title }), where && el('span', { textContent: where })); };
  function go(n, lat, lon, zz, sub, isRing, push) {
    cancelAnimationFrame(anim); const x = X(lon), y = Y(lat), dist = Math.hypot(x - cx, y - cy) * 256 * 2 ** z; if (push) { told(LINE); head(); } title = n; where = sub; ring = isRing ? [x, y] : null; label(); home = [x, y, isRing ? 350 : 2500]; zz = lim(zz, ZMIN, ZMAX);
    const end = () => { if (push) { history.pushState(null, '', ROOT + (town[0] ? town[4] + '/' : '') + mark()); } document.title = `${n}, en 1956-57 y hoy`; };
    if (!push || CALM || dist > 3000) { cx = x; cy = y; z = zz; draw(); end(); return; } const a = [cx, cy, z], t0 = performance.now(), step = t => { const k = Math.min(1, Math.max(0, t - t0) / 700), e = 1 - (1 - k) ** 3; cx = a[0] + (x - a[0]) * e; cy = a[1] + (y - a[1]) * e; z = a[2] + (zz - a[2]) * e; draw(); if (k < 1) { anim = requestAnimationFrame(step); } else { end(); } }; anim = requestAnimationFrame(step);
  }

  // ---------- looking for a town, a village or a street
  const GEO = 'https://www.cartociudad.es/geocoder/api/geocoder/', IN = $('q'), HITS = $('hits');
  async function ask(what, p) { const c = new AbortController(), k = setTimeout(() => c.abort(), 8000); try { const r = await fetch(GEO + what + '?' + new URLSearchParams(p), { signal: c.signal }); if (!r.ok) { throw new Error(what + ' ' + r.status); } const t = await r.text(); return t ? JSON.parse(t) : null; } finally { clearTimeout(k); } }
  let list = null; const lib = () => window.TownData ? Promise.resolve() : new Promise((ok, no) => { const s = el('script', { src: ROOT.replace(/1956\/$/, '') + 'pueblos/data.js' }); s.onload = ok; s.onerror = () => { s.remove(); no(new Error('data.js')); }; document.head.append(s); });
  const names = () => { if (!list) { list = lib().then(() => TownData.list()); list.catch(() => { list = null; }); } return list; };
  const wide = n => lim(Math.sqrt(n || 400) * 21, 440, 1500), row = t => [t.id, t.name.split('|')[0], t.lon, t.lat, t.slug, t.prov, Math.round(wide(t.n))];
  const flat = s => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim(), SMALL = /^(de|del|la|las|el|los|y|e|i|a|da|do|das|dos|d|l|les|els|dels|en|al)$/;
  const caps = s => s.toLowerCase().split(' ').map((w, i) => i && SMALL.test(w) ? w : w.replace(/(^|[-'’(/])(\p{L})/gu, (a, b, c) => b + c.toUpperCase())).join(' ');
  const street = (x, t) => { const head = x.address.replace(/\s*,.*/, '').replace(/\s*\(.*?\)/, ''), full = x.tip_via && !flat(head).startsWith(flat(x.tip_via)) ? x.tip_via + ' ' + head : head; return clean(caps(full) + (x.portalNumber && !/\d$/.test(full) ? ' ' + x.portalNumber : '') + (x.poblacion && !flat(t[1]).includes(flat(x.poblacion)) && flat(x.poblacion) !== flat(x.muni) ? ', ' + x.poblacion : '')); };
  const hint = () => { IN.placeholder = town[0] ? 'Tu calle, u otro pueblo' : 'Escribe tu pueblo'; };
  let n = 0, wait = 0, cur = -1, rows = []; const open = y => { HITS.hidden = !y; IN.setAttribute('aria-expanded', String(y)); };
  const line = (a, b, f) => { const e = el('button', { type: 'button', onclick: f }, el('b', { textContent: a }), b && el('small', { textContent: b })); e.setAttribute('role', 'option'); e.tabIndex = -1; return e; }, note = s => el('p', { textContent: s });
  function show(L) { rows = L.filter(e => e.tagName === 'BUTTON'); cur = -1; HITS.replaceChildren(...L.map(e => el('li', {}, e))); HITS.scrollTop = 0; open(L.length > 0); }
  const done = () => { IN.value = ''; IN.blur(); open(false); n++; };
  function pick(t) { done(); const council = t.of ? byId.get(t.of) : t; if (!council) { return; } town = row(council); hint(); go(t.name.split('|')[0], t.lat, t.lon, across(t.of ? lim(wide(t.n), 420, 900) : town[6], t.lat), t.of ? `${council.name}, ${council.prov}` : t.prov, false, true); if (t.of) { ring = null; } }
  async function pickStreet(x, t) {
    let at = x; done(); if (!x.lat) { try { at = await ask('find', { q: x.address, id: x.id, type: x.type }); at = Array.isArray(at) ? at[0] : at; } catch (e) { at = null; } if (!at || !at.lat) { show([note('No llega el sitio de esa calle. Prueba otra vez.')]); return; } }
    town = t; hint(); const s = street(x, t); go(s, at.lat, at.lng, across(x.portalNumber ? 380 : 460, at.lat), t[1], true, true);
  }
  let byId = new Map();
  async function look() {
    const q = IN.value.trim(), me = ++n; clearTimeout(wait); if (q.length < 2) { show([]); return; } let all, L = [];
    try { all = await names(); if (!byId.size) { byId = new Map(all.map(t => [t.id, t])); } L = await TownData.find(q); } catch (e) { if (me === n) { show([note('No llega la lista de pueblos. Comprueba la conexión y vuelve a escribir.')]); } return; } if (me !== n) { return; }
    const via = /^(c|cl|calle|av|avda|avenida|pza|plaza|plza|paseo|po|camino|cami|carrer|carretera|ctra|rua|kalea|travesia|ronda|callejon|barrio|urbanizacion|placa|passeig|praza)\b/.test(flat(q)) || /\d/.test(q), exact = L.some(t => !t.near), towns = (via ? L.filter(t => !t.near && flat(t.name).startsWith(flat(q))) : L).slice(0, town[0] ? 3 : 6);
    const tl = towns.map(t => { const c = t.of ? t.of.slice(0, 2) : t.id.slice(0, 2), sub = t.of ? `${t.ofName}, ${t.prov}` : t.prov; return NONE.includes(c) ? line(t.name, `${sub}. No hay foto de 1956-57`, () => { }) : line(t.name, sub, () => pick(t)); }); if (tl.length || !(via || town[0])) { show(tl.length ? tl : [note('No encontramos ese pueblo.')]); }
    const [st, inTown] = q.split(/,(.*)/); if (!(town[0] || via || !exact) || q.replace(/[^\p{L}]/gu, '').length < 3) { return; } if (!tl.length) { show([note('Buscando la calle…')]); }
    wait = setTimeout(async () => {
      let R = [], dead = false, T1 = town; if (inTown && inTown.trim().length > 2) { const f = (await TownData.find(inTown.trim()))[0]; const c = f && byId.get(f.of || f.id); if (c) { T1 = row(c); } }
      try { R = await ask('candidates', T1[0] ? { q: st, limit: 12, municipio_filter: T1[1].split('/')[0] } : { q, limit: 12 }) || []; if (!R.length && T1[0]) { R = await ask('candidates', { q: `${st}, ${T1[1].split('/')[0]}`, limit: 12 }) || []; } } catch (e) { dead = true; } if (me !== n) { return; }
      const seen = new Set(), sl = []; for (const x of R) { const t = byId.get(x.muniCode); if (!/^(callejero|portal)$/.test(x.type) || !t || NONE.includes(t.id.slice(0, 2)) || (T1[0] && t.id !== T1[0])) { continue; } const r = row(t), s = street(x, r), k = flat(s) + t.id; if (seen.has(k)) { continue; } seen.add(k); const num = (/\d+/.exec(st.replace(/^\s*\d+ de /, '')) || [])[0]; sl.push([(num && String(x.portalNumber) !== num ? 2 : 0) + (/, /.test(s) ? 1 : 0), line(s, r[1], () => pickStreet(x, r))]); }
      sl.sort((a, b) => a[0] - b[0]).forEach((e, i) => { sl[i] = e[1]; });   // the very number first, and the town itself before its villages
      const out = (via || (town[0] && !exact) ? [...sl.slice(0, 6), ...tl] : [...tl.slice(0, 3), ...sl.slice(0, 5)]); show(out.length ? out : [note(dead ? 'Ahora no se puede buscar por la calle. Escribe el pueblo y busca tu casa en la foto.' : T1[0] ? `No encontramos esa calle en ${T1[1]}. Escribe solo el nombre, sin número.` : 'No la encontramos. Escribe antes el pueblo, y después la calle.')]);
    }, 350);
  }
  IN.oninput = look; IN.onfocus = () => { names().catch(() => 0); if (IN.value) { look(); } }; IN.onblur = () => setTimeout(() => { if (document.activeElement !== IN && !HITS.contains(document.activeElement)) { open(false); } }, 200);
  IN.onkeydown = e => { if (e.key === 'Escape') { done(); } else if (e.key === 'Enter') { e.preventDefault(); const b = rows[Math.max(0, cur)]; if (b && !HITS.hidden) { b.click(); } } else if (/^Arrow(Up|Down)$/.test(e.key) && rows.length) { e.preventDefault(); cur = (cur + (e.key === 'ArrowDown' ? 1 : cur < 0 ? 0 : -1) + rows.length) % rows.length; rows.forEach((b, i) => b.setAttribute('aria-selected', String(i === cur))); rows[cur].scrollIntoView({ block: 'nearest' }); } };
  HITS.addEventListener('pointerdown', e => { if (e.pointerType === 'mouse') { e.preventDefault(); } });

  // ---------- one press: a picture with the two photographs, and the sheet of the phone. The link opens at this very place
  const link = () => HOME + (town[0] ? town[4] + '/' : '') + '?de=wa' + mark();
  function picture() {
    const c = el('canvas', { width: 1080, height: 1350 }), k = c.getContext('2d'), h = 562, fit = Math.min(vw, vh * 1080 / h), s = 1080 / fit, vz = z, hh = h / s; let x = cx, y = cy;
    if (ring) { const [a, b] = spot(vw, vh, cx, cy, z), w = 256 * 2 ** z, m = 34; if (a > 0 && b > 0 && a < vw && b < vh) { const dx = a - vw / 2, dy = b - vh / 2; x += (dx - lim(dx, m - fit / 2, fit / 2 - m)) / w; y += (dy - lim(dy, m - hh / 2, hh / 2 - m)) / w; } }
    k.fillStyle = '#12110f'; k.fillRect(0, 0, 1080, 1350); const F1 = 'Archivo,"Arial Narrow",Arial,sans-serif'; if ('fontStretch' in k) { k.fontStretch = 'extra-condensed'; }
    for (const [i, top, txt] of [[0, 0, '1956-57'], [1, h + 8, 'Hoy']]) {
      k.save(); k.beginPath(); k.rect(0, top, 1080, h); k.clip(); k.fillStyle = '#1d1b18'; k.fillRect(0, top, 1080, h); k.translate(0, top); k.scale(s, s); paint(k, i, fit, hh, x, y, vz, dpr, false); k.setTransform(1, 0, 0, 1, 0, top); if (ring) { const w = 256 * 2 ** vz * s; pencil(k, (ring[0] - x) * w + 540, (ring[1] - y) * w + h / 2, 52); } k.restore();
      k.font = `800 58px ${F1}`; const w = k.measureText(txt).width + 44; k.fillStyle = '#12110f'; k.fillRect(0, top, w, 78); k.fillStyle = '#efe9dc'; k.textBaseline = 'middle'; k.fillText(txt, 22, top + 42);
    }
    k.fillStyle = '#efe9dc'; k.fillRect(0, h, 1080, 8); const name = ring || where.startsWith('Cerca') || !where ? (ring ? `${title}, ${where}` : title) : title; let size = 66; do { k.font = `800 ${size}px ${F1}`; size -= 3; } while (k.measureText(name).width > 1016 && size > 30); k.fillText(name, 32, 1194, 1016);
    k.fillStyle = '#ff5a3c'; k.font = `700 44px ${F1}`; k.fillText('cesio.es/1956', 32, 1262); k.fillStyle = '#b9b1a1'; k.font = `400 24px ${F1}`; k.fillText('Obra derivada de AMS 1956-1957 y PNOA, CC BY 4.0 scne.es', 32, 1318); return c;
  }
  const file = () => new Promise(ok => { try { picture().toBlob(b => ok(b && new File([b], '1956-57-y-hoy.jpg', { type: 'image/jpeg' })), 'image/jpeg', .86); } catch (e) { ok(null); } });
  $('send').onclick = async () => {
    const f = await file(), name = ring ? `${title}, ${where}` : title === 'Este lugar' ? 'Mira este sitio' : title, text = `${name}: en 1956-57 y hoy, desde el aire.\n${link()}`, iphone = /iPhone|iPad|iPod/.test(navigator.userAgent), both = f && navigator.canShare && navigator.canShare({ files: [f] });
    if (navigator.share && (iphone || matchMedia('(pointer:coarse)').matches)) { try { await navigator.share(both ? { files: [f], text } : { text }); tell('share'); told('Enviado.'); } catch (e) { if (e.name !== 'AbortError') { away(f, text); } } } else { away(f, text); }
  };
  async function away(f, text) { if (f) { const a = el('a', { download: f.name, href: URL.createObjectURL(f) }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 9000); } let ok = true; try { await navigator.clipboard.writeText(text); } catch (e) { ok = false; } tell('share'); told(f && ok ? 'La foto está en tus descargas y el enlace, copiado: pégalo donde quieras.' : f ? 'La foto está en tus descargas.' : ok ? 'Enlace copiado: pégalo donde quieras.' : 'No se ha podido preparar la foto. Copia la dirección de esta página.'); }

  // ---------- the book, small, for who moved the bar and stayed. The first whose day has come and that has a number
  const BOOKS = [{ from: '2027-01-03', id: '', name: 'La casa de los abuelos', what: 'Libro para escribir cómo era', how: 'abuelos' }, { from: '2026-12-28', id: 'B0HXZ972R8', name: 'Atlas de los pueblos sumergidos', what: 'Libro', how: 'agua' }];
  function book() { const b = BOOKS.find(b => b.id && Date.now() >= Date.parse(b.from + 'T00:00+01:00')); if (!b || gone || !$('book').hidden) { return; } $('book').append(el('a', { href: `https://www.amazon.es/dp/${b.id}`, target: '_blank', rel: 'noopener', textContent: `${b.what}: ${b.name}`, onclick: () => tell('book', b.how) })); $('book').hidden = false; new IntersectionObserver((e, o) => { if (e[0].isIntersecting) { o.disconnect(); tell('shelf'); } }, { threshold: .5 }).observe($('book')); }

  if ($('own')) { const calmly = matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth'; $('what').onclick = () => $('own').scrollIntoView({ behavior: calmly }); $('own').onclick = e => { if (e.target.closest('#places a')) { scrollTo({ top: 0, behavior: calmly }); } }; }
  $('from').onclick = () => $('facts').showModal(); $('facts').onclick = e => { if (e.target === $('facts') || e.target.tagName === 'BUTTON') { $('facts').close(); } };
  function size() { vw = V.clientWidth; vh = V.clientHeight; dpr = Math.min(2, devicePixelRatio || 1); M.width = vw * dpr; M.height = vh * dpr; draw(); }
  function fromAddress() {   // the place in the address, or the town of the page
    const m = /^#(-?\d+\.?\d*),(-?\d+\.?\d*),(\d+\.?\d*)(?:,(.*))?$/.exec(location.hash); let t = ''; try { t = m && m[4] ? clean(decodeURIComponent(m[4]).replace(/_/g, ' ')) : ''; } catch (e) { t = ''; }
    if (m && +m[1] > 27 && +m[1] < 44.2 && +m[2] > -18.5 && +m[2] < 4.7) { go(t || town[1], +m[1], +m[2], +m[3], t ? town[1] : town[5], !!t, false); if (!t) { const d = Math.hypot((+m[2] - town[2]) * Math.cos(+m[1] * Math.PI / 180), +m[1] - town[3]) * 111320; home = d > 2500 ? [2, 2, 1] : [X(town[2]), Y(town[3]), 2500]; if (d > 2500) { naming(); } } } else { go(town[1], town[3], town[2], across(town[6], town[3]), town[5], false, false); }
  }
  addEventListener('resize', size); addEventListener('popstate', async () => { const s = decodeURIComponent(location.pathname.slice(ROOT.length)).replace(/\/$/, ''); if (s !== town[4]) { if (s === P0[4] || !s) { town = P0; } else { try { const t = (await names()).find(t => t.slug === s); if (t) { town = row(t); } } catch (e) { /* the one that was */ } } hint(); head(); } fromAddress(); });
  size(); hint(); fromAddress(); if (location.search) { history.replaceState(null, '', location.pathname + location.hash); } tell('open'); if (document.fonts) { document.fonts.load('800 20px Archivo'); }
  window.page = { get state() { return { cx, cy, z, bar, lat: LAT(cy), lon: LON(cx), town, title, where, ring: ring && [LON(ring[0]), LAT(ring[1])], said, opened, sent: [...once] }; }, picture, link, go, tiles: T };
})();
