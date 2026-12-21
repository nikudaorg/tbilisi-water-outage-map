/* Tbilisi water outage map — last 365 days, Telegram/GWP source */
(function () {
  'use strict';
  const $ = (s) => document.querySelector(s);
  const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  const dark = () => matchMedia('(prefers-color-scheme: dark)').matches;
  const state = { type: 'all', layer: 'hex', sel: null };
  let districts, streets, places, hexes, incidents, meta;
  let dLayer, sLayer, pLayer, hLayer, labelLayer;

  const map = L.map('map', { preferCanvas: true }).setView([41.72, 44.80], 12);
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors', maxZoom: 19, className: 'basemap' }).addTo(map);
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => location.reload());

  // ---------- tooltip ----------
  const tip = $('#tip');
  function showTip(e, rows) {
    tip.textContent = '';
    rows.forEach(([label, value, strong]) => {
      const d = document.createElement('div');
      if (strong) { const b = document.createElement('b'); b.textContent = value; d.appendChild(b); d.appendChild(document.createTextNode(' ')); const l = document.createElement('span'); l.className = 'l'; l.textContent = label; d.appendChild(l); }
      else { const l = document.createElement('span'); l.className = 'l'; l.textContent = label ? label + ' ' : ''; d.appendChild(l); d.appendChild(document.createTextNode(value)); }
      tip.appendChild(d);
    });
    tip.hidden = false; moveTip(e);
  }
  function moveTip(e) { const x = e.originalEvent ? e.originalEvent.clientX : e.clientX, y = e.originalEvent ? e.originalEvent.clientY : e.clientY; tip.style.left = Math.min(x + 14, innerWidth - 280) + 'px'; tip.style.top = (y + 14) + 'px'; }
  function hideTip() { tip.hidden = true; }

  // ---------- helpers ----------
  const cnt = (p) => state.type === 'all' ? p.u + p.p : p[state.type];
  const monthly = (p) => meta.months.map((m) => { const v = (p.m && p.m[m]) || [0, 0]; return state.type === 'all' ? v[0] + v[1] : state.type === 'u' ? v[0] : v[1]; });
  const fmt = (n) => n.toLocaleString('en-US');
  const ramp = () => ['--s1', '--s2', '--s3', '--s4', '--s5', '--s6'].map(css);
  function breaks(max) { const nice = (v) => { if (v <= 0) return 1; const p = Math.pow(10, Math.floor(Math.log10(v))); const f = v / p; const n = f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10; return n * p; }; const top = nice(max); return [0, 1, 2, 3, 4, 5, 6].map((i) => Math.round(top * i / 6)); }
  function classOf(v, br) { if (v <= 0) return -1; for (let i = 1; i < br.length; i++) if (v <= br[i]) return i - 1; return br.length - 2; }
  function hexMix(a, b, t) { const p = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)); const A = p(a), B = p(b); return '#' + A.map((x, i) => Math.round(x + (B[i] - x) * t).toString(16).padStart(2, '0')).join(''); }
  const typeLabel = () => state.type === 'all' ? 'outages' : state.type === 'u' ? 'emergency outages' : 'planned outages';
  const isSel = (type, key) => state.sel && state.sel.type === type && state.sel.key === key;

  // ---------- layers ----------
  function districtStyle(f) {
    const on = state.layer === 'districts'; const br = districts._breaks; const c = classOf(cnt(f.properties), br);
    return { color: dark() ? '#c3c2b7' : '#52514e', weight: isSel('district', f.properties.key) ? 2.5 : 1, opacity: on ? 0.8 : 0.45, fillColor: c < 0 ? css('--plane') : ramp()[c], fillOpacity: on ? 0.6 : 0, dashArray: on ? null : '3 4' };
  }
  function buildDistricts() {
    districts._breaks = breaks(Math.max(...districts.features.map((f) => cnt(f.properties))));
    if (dLayer) dLayer.remove();
    dLayer = L.geoJSON(districts, { style: districtStyle, interactive: state.layer === 'districts', onEachFeature: (f, l) => {
      l.on('mousemove', (e) => { showTip(e, [[typeLabel(), fmt(cnt(f.properties)), true], ['', f.properties.name_en + ' · ' + f.properties.name]]); l.setStyle({ weight: 2.5 }); });
      l.on('mouseout', () => { hideTip(); dLayer.resetStyle(l); });
      l.on('click', () => select({ type: 'district', key: f.properties.key, f }));
    } }).addTo(map);
    buildLabels();
  }
  function buildLabels() {
    if (labelLayer) labelLayer.remove();
    labelLayer = L.layerGroup().addTo(map);
    if (state.layer !== 'districts') return;
    districts.features.forEach((f) => {
      const c = L.geoJSON(f).getBounds().getCenter();
      const el = document.createElement('div'); el.textContent = f.properties.name_en.replace(' District', '');
      const s = document.createElement('small'); s.textContent = fmt(cnt(f.properties)); el.appendChild(s);
      L.marker(c, { icon: L.divIcon({ className: 'dlabel', html: el, iconSize: [120, 30], iconAnchor: [60, 15] }), interactive: false }).addTo(labelLayer);
    });
  }
  function hexStyle(f) {
    const br = hexes._breaks; const c = classOf(cnt(f.properties), br);
    return { color: isSel('hex', f.properties.id) ? (dark() ? '#fff' : '#0b0b0b') : (dark() ? '#1a1a19' : '#fcfcfb'), weight: isSel('hex', f.properties.id) ? 2.5 : 0.6, opacity: 0.9, fillColor: ramp()[Math.max(0, c)], fillOpacity: c < 0 ? 0 : 0.72 };
  }
  function buildHexes() {
    if (hLayer) hLayer.remove();
    if (state.layer !== 'hex') { hLayer = null; return; }
    const vis = hexes.features.filter((f) => cnt(f.properties) > 0);
    const vals = vis.map((f) => cnt(f.properties)).sort((a, b) => a - b);
    const qb = [0]; for (let i = 1; i <= 6; i++) qb.push(vals.length ? vals[Math.min(vals.length - 1, Math.floor(vals.length * i / 6) - (i === 6 ? 0 : 1))] : i);
    for (let i = 1; i < qb.length; i++) if (qb[i] <= qb[i - 1]) qb[i] = qb[i - 1] + 1;
    hexes._breaks = qb;
    hLayer = L.geoJSON({ type: 'FeatureCollection', features: vis }, { style: hexStyle, onEachFeature: (f, l) => {
      l.on('mousemove', (e) => { const top = f.properties.top.slice(0, 3).map((id) => id.split('|')[1]).join(', '); showTip(e, [[typeLabel(), fmt(cnt(f.properties)), true], ['', top || 'neighbourhood-level notice']]); l.setStyle({ weight: 2 }); });
      l.on('mouseout', () => { hideTip(); hLayer.resetStyle(l); });
      l.on('click', () => select({ type: 'hex', key: f.properties.id, f }));
    } }).addTo(map);
    hLayer.bringToBack();
  }
  function streetStyle(f) {
    const v = cnt(f.properties); const max = streets._max || 1; const t = Math.min(1, Math.log1p(v) / Math.log1p(max));
    const sel = isSel('street', f.properties.id);
    return { color: sel ? (dark() ? '#ffffff' : '#0b0b0b') : hexMix(css('--street-lo'), css('--street-hi'), t), weight: sel ? 7 : 2 + 5 * t, opacity: v ? 0.9 : 0, lineCap: 'round' };
  }
  function buildStreets() {
    if (sLayer) sLayer.remove();
    const vis = streets.features.filter((f) => cnt(f.properties) > 0);
    streets._max = Math.max(1, ...vis.map((f) => cnt(f.properties)));
    if (state.layer !== 'streets') { sLayer = null; buildPlaces(); return; }
    sLayer = L.geoJSON({ type: 'FeatureCollection', features: vis }, { style: streetStyle, onEachFeature: (f, l) => {
      l.on('mousemove', (e) => { showTip(e, [[typeLabel(), fmt(cnt(f.properties)), true], ['', f.properties.name + (f.properties.name_en ? ' · ' + f.properties.name_en : '')], ['district', f.properties.district]]); l.setStyle({ weight: 9, opacity: 1 }); });
      l.on('mouseout', () => { hideTip(); sLayer.resetStyle(l); });
      l.on('click', () => select({ type: 'street', key: f.properties.id, f }));
    } }).addTo(map);
    buildPlaces();
  }
  function buildPlaces() {
    if (pLayer) pLayer.remove();
    if (state.layer !== 'streets') { pLayer = null; return; }
    const vis = places.features.filter((f) => cnt(f.properties) > 0);
    const max = Math.max(1, ...vis.map((f) => cnt(f.properties)));
    pLayer = L.geoJSON({ type: 'FeatureCollection', features: vis }, {
      pointToLayer: (f, ll) => L.circleMarker(ll, { radius: 6 + 18 * Math.sqrt(cnt(f.properties) / max), color: dark() ? '#9ec5f4' : '#1c5cab', weight: 1.5, fillColor: css('--s4'), fillOpacity: 0.35 }),
      onEachFeature: (f, l) => {
        l.on('mousemove', (e) => { showTip(e, [[typeLabel(), fmt(cnt(f.properties)), true], ['', f.properties.name + (f.properties.name_en ? ' · ' + f.properties.name_en : '')], ['', 'neighbourhood / settlement']]); l.setStyle({ fillOpacity: 0.6 }); });
        l.on('mouseout', () => { hideTip(); pLayer.resetStyle(l); });
        l.on('click', () => select({ type: 'place', key: f.properties.id, f }));
      }
    }).addTo(map);
  }

  // ---------- legend ----------
  function renderLegend() {
    const el = $('#legend'); el.textContent = '';
    const mk = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
    if (state.layer === 'hex' || state.layer === 'districts') {
      const br = state.layer === 'hex' ? hexes._breaks : districts._breaks;
      el.appendChild(mk('p', null, (state.layer === 'hex' ? 'Outage notices touching each ' + meta.hex_m + ' m hex cell' : 'Outage notices per district') + ', ' + typeLabel()));
      const r = mk('div', 'ramp'); ramp().forEach((c) => { const s = mk('span'); s.style.background = c; r.appendChild(s); }); el.appendChild(r);
      const t = mk('div', 'ticks'); (state.layer === 'hex' ? [1, br[2], br[4], br[6]] : [br[0], br[3], br[6]]).forEach((v) => t.appendChild(mk('span', null, fmt(v)))); el.appendChild(t);
      if (state.layer === 'hex') el.appendChild(mk('p', 'muted', 'Colour classes are sextiles: each shade covers one sixth of the cells with at least one notice.'));
    } else {
      const p = mk('p'); p.appendChild(mk('span', 'line')); p.appendChild(document.createTextNode('Street: thicker and darker = more ' + typeLabel() + ' (max ' + fmt(streets._max) + ')')); el.appendChild(p);
      const q = mk('p'); q.appendChild(mk('span', 'dot')); q.appendChild(document.createTextNode('Neighbourhood or settlement named as a whole; circle area = notices')); el.appendChild(q);
    }
  }

  // ---------- detail panel ----------
  function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function barChart(vals) {
    const ms = meta.months; const max = Math.max(1, ...vals);
    const W = 320, H = 110, padL = 4, padB = 18, padT = 14; const bw = (W - padL * 2) / ms.length; const ih = H - padB - padT;
    const ns = 'http://www.w3.org/2000/svg'; const svg = document.createElementNS(ns, 'svg'); svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H); svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', 'Outage notices per month');
    const axis = document.createElementNS(ns, 'line'); axis.setAttribute('class', 'axis'); axis.setAttribute('x1', padL); axis.setAttribute('x2', W - padL); axis.setAttribute('y1', H - padB); axis.setAttribute('y2', H - padB); svg.appendChild(axis);
    const maxI = vals.indexOf(max);
    ms.forEach((m, i) => {
      const h = Math.round(ih * vals[i] / max); const x = padL + i * bw + 1; const yy = H - padB - h;
      const r = document.createElementNS(ns, 'rect'); r.setAttribute('class', 'bar'); r.setAttribute('x', x); r.setAttribute('y', yy); r.setAttribute('width', Math.max(1, bw - 2)); r.setAttribute('height', h); r.setAttribute('rx', 2); r.setAttribute('tabindex', '0');
      const title = document.createElementNS(ns, 'title'); title.textContent = m + ': ' + fmt(vals[i]); r.appendChild(title);
      r.addEventListener('mousemove', (e) => showTip(e, [[typeLabel(), fmt(vals[i]), true], ['', m]])); r.addEventListener('mouseleave', hideTip);
      svg.appendChild(r);
      const lab = document.createElementNS(ns, 'text'); lab.setAttribute('x', x + bw / 2 - 1); lab.setAttribute('y', H - 5); lab.setAttribute('text-anchor', 'middle'); lab.textContent = ['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D'][+m.slice(5) - 1]; svg.appendChild(lab);
      if (i === maxI && max > 0) { const t = document.createElementNS(ns, 'text'); t.setAttribute('class', 'val'); t.setAttribute('x', x + bw / 2 - 1); t.setAttribute('y', yy - 3); t.setAttribute('text-anchor', 'middle'); t.textContent = fmt(max); svg.appendChild(t); }
    });
    return svg;
  }
  function listOf(items, onClick) {
    const ul = el('ul', 'list');
    items.forEach(([name, en, c, ref]) => { const li = el('li'); const a = el('span'); a.textContent = name; if (en) a.appendChild(el('span', 'en', en)); li.appendChild(a); li.appendChild(el('span', 'cnt', fmt(c))); li.addEventListener('click', () => onClick(ref)); ul.appendChild(li); });
    return ul;
  }
  const streetById = {}; const placeById = {};
  function topStreets(filter, n) { return streets.features.filter(filter).map((f) => [f.properties.name, f.properties.name_en, cnt(f.properties), f]).filter((x) => x[2] > 0).sort((a, b) => b[2] - a[2]).slice(0, n); }
  function datesBlock(body, list) {
    body.appendChild(el('h3', null, 'Notices (' + fmt(list.length) + ')'));
    const dd = el('div', 'dates'); list.slice(0, 60).forEach((i) => { const s = el('span', null, i.d + (i.t === 'p' ? ' (planned)' : '')); s.title = i.x; dd.appendChild(s); });
    if (list.length > 60) dd.appendChild(el('span', null, '… and ' + fmt(list.length - 60) + ' more')); body.appendChild(dd);
  }
  const typeOk = (i) => state.type === 'all' || i.t === state.type;
  function renderDetail() {
    const body = $('#detailBody'); body.textContent = ''; const chart = $('#chart'); chart.textContent = '';
    const s = state.sel;
    const back = () => { const b = el('button', 'btnlink', '← All of Tbilisi'); b.addEventListener('click', () => select(null)); return b; };
    const hero = (n, what) => { const h = el('p', 'hero', fmt(n)); h.appendChild(el('small', null, what)); return h; };
    if (!s) {
      $('#detailTitle').textContent = 'All of Tbilisi'; $('#detailSub').textContent = typeLabel().replace(/^./, (c) => c.toUpperCase()) + ' announced ' + meta.from + ' to ' + meta.to;
      const total = incidents.filter(typeOk).length;
      body.appendChild(hero(total, 'notices in 365 days'));
      chart.appendChild(barChart(meta.months.map((m) => { const v = meta.by_month[m] || [0, 0]; return state.type === 'all' ? v[0] + v[1] : state.type === 'u' ? v[0] : v[1]; })));
      body.appendChild(el('h3', null, 'Districts'));
      body.appendChild(listOf(districts.features.map((f) => [f.properties.name_en.replace(' District', ''), f.properties.name, cnt(f.properties), f]).sort((a, b) => b[2] - a[2]), (f) => select({ type: 'district', key: f.properties.key, f })));
      body.appendChild(el('h3', null, 'Most affected streets'));
      body.appendChild(listOf(topStreets(() => true, 15), (f) => select({ type: 'street', key: f.properties.id, f })));
      return;
    }
    const p = s.f.properties;
    if (s.type === 'district') {
      $('#detailTitle').textContent = p.name_en; $('#detailSub').textContent = p.name;
      body.appendChild(hero(cnt(p), typeLabel())); chart.appendChild(barChart(monthly(p)));
      body.appendChild(el('h3', null, 'Most affected streets'));
      body.appendChild(listOf(topStreets((f) => f.properties.district === p.key, 20), (f) => select({ type: 'street', key: f.properties.id, f })));
      const pl = {}; incidents.filter((i) => typeOk(i) && i.k.includes(p.key)).forEach((i) => i.p.forEach((x) => pl[x] = (pl[x] || 0) + 1));
      const pf = Object.entries(pl).map(([id, c]) => placeById[id] ? [placeById[id].properties.name, placeById[id].properties.name_en, c, placeById[id]] : null).filter(Boolean).sort((a, b) => b[2] - a[2]).slice(0, 10);
      if (pf.length) { body.appendChild(el('h3', null, 'Neighbourhoods named as a whole')); body.appendChild(listOf(pf, (f) => select({ type: 'place', key: f.properties.id, f }))); }
      body.appendChild(back()); return;
    }
    if (s.type === 'hex') {
      $('#detailTitle').textContent = 'Hex cell'; $('#detailSub').textContent = meta.hex_m + ' m cell · ' + (p.top[0] ? p.top[0].split('|')[1] : '');
      body.appendChild(hero(cnt(p), typeLabel() + ' touching this cell')); chart.appendChild(barChart(monthly(p)));
      const ts = p.top.map((id) => streetById[id]).filter(Boolean).map((f) => [f.properties.name, f.properties.name_en, cnt(f.properties), f]).filter((x) => x[2] > 0);
      if (ts.length) { body.appendChild(el('h3', null, 'Streets through this cell')); body.appendChild(listOf(ts, (f) => select({ type: 'street', key: f.properties.id, f }))); }
      datesBlock(body, incidents.filter((i) => typeOk(i) && i.h.includes(p.id)).sort((a, b) => b.d.localeCompare(a.d)));
      body.appendChild(back()); return;
    }
    $('#detailTitle').textContent = p.name; $('#detailSub').textContent = (p.name_en ? p.name_en + ' · ' : '') + (p.district || 'neighbourhood');
    body.appendChild(hero(cnt(p), typeLabel())); chart.appendChild(barChart(monthly(p)));
    datesBlock(body, incidents.filter((i) => typeOk(i) && (s.type === 'street' ? i.s.includes(p.id) : i.p.includes(p.id))).sort((a, b) => b.d.localeCompare(a.d)));
    body.appendChild(back());
  }

  function setLayer(l) { state.layer = l; document.querySelectorAll('[data-layer]').forEach((b) => b.classList.toggle('is-on', b.dataset.layer === l)); }
  function select(sel) {
    state.sel = sel;
    if (sel && (sel.type === 'street' || sel.type === 'place') && state.layer !== 'streets') { setLayer('streets'); rebuild(); }
    else if (sel && sel.type === 'district' && state.layer !== 'districts') { setLayer('districts'); rebuild(); }
    else { if (dLayer) dLayer.setStyle(districtStyle); if (sLayer) sLayer.setStyle(streetStyle); if (hLayer) hLayer.setStyle(hexStyle); }
    if (sel) { const b = L.geoJSON(sel.f).getBounds(); if (sel.type === 'place') map.flyTo(b.getCenter(), Math.max(map.getZoom(), 14)); else if (sel.type === 'hex') map.flyTo(b.getCenter(), Math.max(map.getZoom(), 15)); else map.flyToBounds(b.pad(0.3), { maxZoom: sel.type === 'district' ? 13 : 16 }); }
    renderDetail();
  }
  function rebuild() { buildDistricts(); buildHexes(); buildStreets(); renderLegend(); renderDetail(); }

  // ---------- search ----------
  const sr = $('#searchResults');
  $('#search').addEventListener('input', (e) => {
    const q = e.target.value.trim().toLowerCase(); sr.textContent = ''; if (q.length < 2) { sr.hidden = true; return; }
    const hits = [];
    streets.features.forEach((f) => { const n = (f.properties.name + ' ' + (f.properties.name_en || '')).toLowerCase(); if (n.includes(q)) hits.push([f.properties.name + ' (' + f.properties.district + ')', cnt(f.properties), { type: 'street', key: f.properties.id, f }]); });
    places.features.forEach((f) => { const n = (f.properties.name + ' ' + (f.properties.name_en || '')).toLowerCase(); if (n.includes(q)) hits.push([f.properties.name + ' · neighbourhood', cnt(f.properties), { type: 'place', key: f.properties.id, f }]); });
    hits.sort((a, b) => b[1] - a[1]).slice(0, 10).forEach(([label, c, sel]) => { const li = el('li'); li.tabIndex = 0; li.appendChild(el('span', null, label)); li.appendChild(el('span', 'cnt', fmt(c))); const go = () => { select(sel); sr.hidden = true; }; li.addEventListener('click', go); li.addEventListener('keydown', (k) => { if (k.key === 'Enter') go(); }); sr.appendChild(li); });
    if (!hits.length) sr.appendChild(el('li', 'cnt', 'No match'));
    sr.hidden = false;
  });

  // ---------- controls ----------
  document.querySelectorAll('[data-layer]').forEach((b) => b.addEventListener('click', () => { setLayer(b.dataset.layer); rebuild(); }));
  document.querySelectorAll('[data-type]').forEach((b) => b.addEventListener('click', () => { document.querySelectorAll('[data-type]').forEach((x) => x.classList.toggle('is-on', x === b)); state.type = b.dataset.type; rebuild(); }));

  function renderAbout() {
    const a = $('#aboutBody'); a.textContent = '';
    a.appendChild(el('p', null, fmt(meta.incidents) + ' distinct GWP notices between ' + meta.from + ' and ' + meta.to + ' (' + fmt(meta.unplanned) + ' emergency, ' + fmt(meta.planned) + ' planned). ' + fmt(meta.located) + ' were matched to at least one of ' + fmt(meta.streets) + ' streets or ' + fmt(meta.places) + ' neighbourhoods; the rest only name a building or an area the matcher does not know, and count toward district totals only. Hex cells are ' + meta.hex_m + ' m across. Built ' + meta.built + '.'));
  }

  Promise.all(['data/districts.geojson', 'data/streets.geojson', 'data/places.geojson', 'data/hexes.geojson', 'data/incidents.json'].map((u) => fetch(u).then((r) => r.json()))).then(([d, s, p, h, i]) => {
    districts = d; streets = s; places = p; hexes = h; incidents = i.incidents; meta = i.meta;
    streets.features.forEach((f) => streetById[f.properties.id] = f); places.features.forEach((f) => placeById[f.properties.id] = f);
    $('#windowText').textContent = 'Water-supply interruptions announced by Georgian Water and Power from ' + meta.from + ' to ' + meta.to + ', by hex cell, street, neighbourhood and district.';
    renderAbout(); rebuild();
    map.fitBounds(L.geoJSON(districts).getBounds());
  }).catch((e) => { $('#detailTitle').textContent = 'Could not load data'; $('#detailSub').textContent = String(e); });
})();
