// Locate: type a latitude/longitude or an address; see the spot on the map with its
// position (in the chosen format) and its address.
'use strict';

const VERSION = '1.2';
const $ = (id) => document.getElementById(id);

// ---------------------------------------------------------------- settings
const prefs = {
  fmt: localStorage.getItem('locate.fmt') || 'ddm',
  prec: localStorage.getItem('locate.prec') || 'normal',
  layer: localStorage.getItem('locate.layer') || 'Street',
};
function savePrefs() {
  try {
    localStorage.setItem('locate.fmt', prefs.fmt);
    localStorage.setItem('locate.prec', prefs.prec);
    localStorage.setItem('locate.layer', prefs.layer);
  } catch (e) { /* private mode: settings last this visit only */ }
}

// ---------------------------------------------------------------- map
const ESRI = 'https://server.arcgisonline.com/ArcGIS/rest/services/';
const esri = (name, opts) => L.tileLayer(`${ESRI}${name}/MapServer/tile/{z}/{y}/{x}`, Object.assign({ maxZoom: 19 }, opts));
const layers = {
  Street: esri('World_Street_Map', { attribution: 'Tiles &copy; Esri &mdash; Esri, HERE, Garmin, USGS, NGA, EPA, USDA, NPS' }),
  Satellite: L.layerGroup([
    esri('World_Imagery', { attribution: 'Tiles &copy; Esri &mdash; Esri, Maxar, Earthstar Geographics' }),
    esri('Reference/World_Boundaries_and_Places', {}),
  ]),
};
const map = L.map('map', { zoomControl: true, worldCopyJump: true }).setView([30, -40], 3);
(layers[prefs.layer] || layers.Street).addTo(map);
L.control.layers(layers, null, { position: 'topright' }).addTo(map);
L.control.scale({ imperial: true, metric: true, position: 'bottomright' }).addTo(map);
map.on('baselayerchange', (e) => { prefs.layer = e.name; savePrefs(); });

let marker = null;
let here = null;          // { lat, lon, lines: [..] | null, addrState: 'ok'|'none'|'busy'|'err' }
let ticket = 0;           // newest lookup; older answers are ignored

function placeMarker(lat, lon) {
  if (!marker) {
    marker = L.marker([lat, lon], { draggable: true, autoPan: true, keyboard: true, title: 'Drag to move' }).addTo(map);
    marker.on('dragend', () => { const p = marker.getLatLng(); locatePoint(p.lat, wrapLon(p.lng), false); });
  } else marker.setLatLng([lat, lon]);
}

// Centre the map on a point in the part of the map the result card does not cover.
function centreOn(lat, lon, zoom) {
  map.setView([lat, lon], zoom, { animate: false });
  const card = $('card');
  if (card.hidden || window.innerWidth >= 800) return;
  map.panBy([0, Math.round(card.offsetHeight / 2)], { animate: false });
}

function wrapLon(lon) { return ((((lon + 180) % 360) + 360) % 360) - 180; }

// ---------------------------------------------------------------- showing the result
function status(text, isErr) {
  $('status').textContent = text || '';
  $('status').classList.toggle('err', !!isErr);
}

function render() {
  const f = prefs.fmt;
  $('fmtSeg').querySelectorAll('button').forEach((b) => {
    b.setAttribute('aria-checked', String(b.dataset.v === f));
    const ex = Coords.format(27.50417, -80.3, b.dataset.v, prefs.prec);
    b.querySelector('small').textContent = `${ex.lat}  ${ex.lon}`;
  });
  $('precSeg').querySelectorAll('button').forEach((b) => b.setAttribute('aria-checked', String(b.dataset.v === prefs.prec)));
  $('hint').textContent = `Address, or position e.g. ${Coords.example(f)}`;
  $('fmtChip').textContent = Coords.FORMATS[f].name;
  if (!here) return;
  const p = Coords.format(here.lat, here.lon, f, prefs.prec);
  $('latOut').textContent = p.lat;
  $('lonOut').textContent = p.lon;
  $('otherOut').innerHTML = '';
  for (const k of Object.keys(Coords.FORMATS)) {
    if (k === f) continue;
    const o = Coords.format(here.lat, here.lon, k, prefs.prec);
    const d = document.createElement('div');
    d.textContent = `${Coords.FORMATS[k].short}: ${o.lat}  ${o.lon}`;
    $('otherOut').appendChild(d);
  }
  const d = document.createElement('div');
  d.textContent = `Signed decimal: ${Coords.plain(here.lat, here.lon)}`;
  $('otherOut').appendChild(d);

  const addr = $('addrOut');
  addr.classList.toggle('none', here.addrState !== 'ok');
  if (here.addrState === 'ok') addr.innerHTML = here.lines.map(esc).join('<br>');
  else if (here.addrState === 'busy') addr.textContent = 'Looking up the address…';
  else if (here.addrState === 'none') addr.textContent = 'No street address found here (open water or remote area).';
  else addr.textContent = 'Address not available.';
  $('copyAddr').disabled = here.addrState !== 'ok';
  // Open the same point in Google's own apps (no key needed: these are plain links).
  const ll = `${here.lat.toFixed(6)},${here.lon.toFixed(6)}`;
  $('gmapsLink').href = `https://www.google.com/maps/search/?api=1&query=${ll}`;
  $('gearthLink').href = `https://earth.google.com/web/search/${ll}`;
  $('card').hidden = false;
  $('showCard').hidden = true;
}

function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

function remember() {
  try { localStorage.setItem('locate.last', JSON.stringify({ lat: here.lat, lon: here.lon, lines: here.lines, z: map.getZoom() })); } catch (e) { /* none */ }
}

// ---------------------------------------------------------------- finding
// A point (typed, tapped, dragged or from GPS): show it, then look up its address.
async function locatePoint(lat, lon, fly, zoom) {
  const mine = ++ticket;
  here = { lat, lon, lines: null, addrState: 'busy' };
  placeMarker(lat, lon);
  status('');
  render();
  if (fly) centreOn(lat, lon, zoom || Math.max(map.getZoom(), 16));
  try {
    const r = await Geocode.reverse(lat, lon);
    if (mine !== ticket) return;
    if (r && r.lines.length) { here.lines = r.lines; here.addrState = 'ok'; }
    else here.addrState = 'none';
  } catch (e) {
    if (mine !== ticket) return;
    here.addrState = 'err';
    status(e.message, true);
  }
  render();
  remember();
}

// An address: look it up; one match goes straight to the map, several give a list to pick from.
async function locateAddress(text) {
  const mine = ++ticket;
  status('');
  $('places').hidden = true;
  toast('Searching…');
  let rows;
  try { rows = await Geocode.search(text); } catch (e) { if (mine === ticket) toast(e.message, 4000); return; }
  if (mine !== ticket) return;
  hideToast();
  if (!rows.length) { toast('No place found for that address. Try adding the city and state.', 4000); return; }
  if (rows.length === 1) { showPlace(rows[0]); return; }
  const box = $('places');
  box.innerHTML = '';
  rows.forEach((r) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.innerHTML = `${esc(r.lines[0])}<small>${esc(r.lines.slice(1).join(', '))}</small>`;
    b.addEventListener('click', () => { box.hidden = true; showPlace(r); });
    box.appendChild(b);
  });
  box.hidden = false;
}

function showPlace(r) {
  ++ticket;
  here = { lat: r.lat, lon: r.lon, lines: r.lines, addrState: 'ok' };
  placeMarker(r.lat, r.lon);
  status(`Matched by ${r.source}.`);
  render();
  centreOn(r.lat, r.lon, 17);
  remember();
}

$('searchForm').addEventListener('submit', (e) => {
  e.preventDefault();
  const text = $('q').value.trim();
  if (!text) return;
  $('q').blur();
  if (Coords.looksLikeCoords(text)) {
    try {
      const p = Coords.parse(text);
      $('places').hidden = true;
      locatePoint(p.lat, p.lon, true, 16);
    } catch (err) { toast(err.message, 5000); }
  } else locateAddress(text);
});
$('q').addEventListener('input', () => { $('places').hidden = true; });

// Tap or click the map to locate that spot (a drag or pinch does not count as a tap).
map.on('click', (e) => { $('places').hidden = true; locatePoint(e.latlng.lat, wrapLon(e.latlng.lng), false); });

$('gpsBtn').addEventListener('click', () => {
  if (!navigator.geolocation) { toast('This browser cannot give your location.', 4000); return; }
  toast('Finding your location…');
  navigator.geolocation.getCurrentPosition(
    (p) => { hideToast(); locatePoint(p.coords.latitude, p.coords.longitude, true, 17); },
    (err) => toast(err.code === 1 ? 'Location permission was refused.' : 'Could not get your location.', 4000),
    { enableHighAccuracy: true, timeout: 20000, maximumAge: 10000 }
  );
});

// ---------------------------------------------------------------- copy / share
function posText() {
  const p = Coords.format(here.lat, here.lon, prefs.fmt, prefs.prec);
  return `${p.lat}, ${p.lon}`;
}
async function copy(text, what) {
  try { await navigator.clipboard.writeText(text); toast(`${what} copied`); }
  catch (e) {
    const t = document.createElement('textarea');
    t.value = text; document.body.appendChild(t); t.select();
    try { document.execCommand('copy'); toast(`${what} copied`); } catch (e2) { toast('Copy is not allowed here.'); }
    t.remove();
  }
}
$('copyPos').addEventListener('click', () => here && copy(posText(), 'Position'));
$('copyAddr').addEventListener('click', () => here && here.lines && copy(here.lines.join(', '), 'Address'));
if (navigator.share) {
  $('shareBtn').hidden = false;
  $('shareBtn').addEventListener('click', () => {
    if (!here) return;
    const text = [posText(), here.lines ? here.lines.join(', ') : ''].filter(Boolean).join('\n');
    navigator.share({ title: 'Location', text }).catch(() => {});
  });
}
$('closeCard').addEventListener('click', () => { $('card').hidden = true; $('showCard').hidden = false; });
$('showCard').addEventListener('click', () => { $('card').hidden = false; $('showCard').hidden = true; });

let toastTimer = 0;
function toast(text, ms) {
  $('toast').textContent = text;
  $('toast').hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(hideToast, ms || 1800);
}
function hideToast() { $('toast').hidden = true; }

// ---------------------------------------------------------------- settings sheet
$('setBtn').addEventListener('click', () => { $('settings').hidden = false; });
$('setClose').addEventListener('click', () => { $('settings').hidden = true; });
$('settings').addEventListener('click', (e) => { if (e.target === $('settings')) $('settings').hidden = true; });
document.addEventListener('keydown', (e) => { if (e.key === 'Escape') { $('settings').hidden = true; $('places').hidden = true; } });
$('fmtSeg').addEventListener('click', (e) => {
  const b = e.target.closest('button'); if (!b) return;
  prefs.fmt = b.dataset.v; savePrefs(); render();
});
$('precSeg').addEventListener('click', (e) => {
  const b = e.target.closest('button'); if (!b) return;
  prefs.prec = b.dataset.v; savePrefs(); render();
});
$('disclaimerBtn').addEventListener('click', () => window.showDisclaimer && window.showDisclaimer());
$('version').textContent = `Version ${VERSION}. Copyright © 2026 N. Tesla, Inc. All rights reserved.`;

// ---------------------------------------------------------------- start
render();
try {
  const last = JSON.parse(localStorage.getItem('locate.last') || 'null');
  if (last) {
    here = { lat: last.lat, lon: last.lon, lines: last.lines, addrState: last.lines ? 'ok' : 'none' };
    placeMarker(last.lat, last.lon);
    render();
    centreOn(last.lat, last.lon, last.z || 15);
  }
} catch (e) { /* first use */ }

if ('serviceWorker' in navigator) {
  // An update's new service worker takes over at once (sw.js skips waiting);
  // reload then so the new version shows now, not on the next start.
  const hadOne = !!navigator.serviceWorker.controller;
  let reloaded = false;
  navigator.serviceWorker.addEventListener('controllerchange', () => {
    if (hadOne && !reloaded) { reloaded = true; location.reload(); }
  });
  navigator.serviceWorker.register('sw.js').then((r) => r.update()).catch(() => {});
}

window.locate = { map, prefs, locatePoint, showPlace, get here() { return here; } };   // for testing
