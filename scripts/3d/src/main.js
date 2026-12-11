// App shell: camera, controls, story tour, labels, UI, performance governor.
import { Scene, BASE, HMAX } from './scene.js';
import { m4, project } from './gl.js';
import { decodeScene, fetchBytes, CLASS_COLORS, CAND_COLOR, fmt } from './data.js';
import { renderFlat, renderTables, tractTip, candTip } from './flat.js';

const $ = (s) => document.querySelector(s);
const params = new URLSearchParams(location.search);
// ?perf=1: on-screen meter (time to first paint, to first 3D frame, then a scripted 10 s orbit). Starts in explore mode.
const PERF = params.has('perf');
if (PERF && !params.has('explore')) params.set('explore', '1');
let fcp = 0;
if (PERF && window.PerformanceObserver) {
  try { new PerformanceObserver((l) => { for (const e of l.getEntries()) if (e.name === 'first-contentful-paint') fcp = e.startTime; }).observe({ type: 'paint', buffered: true }); } catch (e) {}
}
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches || params.has('still');
const coarse = matchMedia('(pointer: coarse)').matches;
const small = innerWidth < 720;
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const lerp = (a, b, t) => a + (b - a) * t;
const pause = () => new Promise((r) => (window.scheduler && scheduler.yield ? scheduler.yield().then(r) : setTimeout(r, 0)));

// ------------------------------------------------------------- camera
class Camera {
  constructor() { this.t = [0, 0.02, 0.03]; this.d = 2.7; this.yaw = 0.3; this.pitch = 0.9; this.fov = 34 * Math.PI / 180; this.goal = null; this.vel = { yaw: 0, pitch: 0 }; }
  get() { return { t: [...this.t], d: this.d, yaw: this.yaw, pitch: this.pitch }; }
  set(v) { Object.assign(this, { t: [...v.t], d: v.d, yaw: v.yaw, pitch: v.pitch }); }
  update(aspect) {
    const cp = Math.cos(this.pitch), e = [
      this.t[0] - Math.sin(this.yaw) * cp * this.d, this.t[1] - Math.cos(this.yaw) * cp * this.d, this.t[2] + Math.sin(this.pitch) * this.d];
    const up = this.pitch > 1.5 ? [Math.sin(this.yaw), Math.cos(this.yaw), 0] : [0, 0, 1];
    const view = m4.look(e, this.t, up);
    const near = Math.max(0.004, this.d * 0.05), far = this.d * 4 + 6;
    this.proj = m4.persp(this.fov, aspect, near, far);
    this.vp = m4.mul(this.proj, view); this.eye = e;
    return this;
  }
}

// Fly between two views: eased, with a "lift" in the middle for long hops.
function flight(from, to, dur) {
  let dy = to.yaw - from.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy));
  const hop = Math.hypot(to.t[0] - from.t[0], to.t[1] - from.t[1]);
  const lift = Math.max(0, hop * 0.9 - Math.abs(to.d - from.d) * 0.5);
  return (k) => {
    const e = ease(k);
    return {
      t: from.t.map((v, i) => lerp(v, to.t[i], e)),
      d: lerp(from.d, to.d, e) + Math.sin(Math.PI * e) * lift,
      yaw: from.yaw + dy * e, pitch: lerp(from.pitch, to.pitch, e),
    };
  };
}

// --------------------------------------------------------------- boot
export async function start(bootDoc) {
  const shell = $('#app');
  let doc;
  try {
    const bytes = await fetchBytes('data/scene.bin.gz');
    performance.mark('t:fetched');
    await pause();
    doc = bootDoc || decodeScene(bytes);
    performance.mark('t:decoded');
  } catch (e) { $('#status').textContent = 'Could not load the map data.'; throw e; }
  window.__doc = doc;
  if (params.has('debug')) window.__params = params;
  if (doc.meta.placeholder) $('#placeholder').hidden = false;

  const weak = (navigator.deviceMemory && navigator.deviceMemory <= 2) || (navigator.hardwareConcurrency && navigator.hardwareConcurrency <= 2);
  const want2d = params.has('2d') || (weak && !params.has('3d'));
  let scene = null;
  if (!want2d) {
    // While the 3D model builds, show the 2D map (already decoded, cheap SVG) if that takes a while.
    setTimeout(() => {
      if (window.__frame1 || document.body.classList.contains('is-flat')) return;
      const host = $('#flat');
      host.classList.add('pre'); host.setAttribute('aria-hidden', 'true'); host.hidden = false;
      renderFlat(host, doc, {});
      $('#status').textContent = 'Building the 3D model…';
    }, 700);
    try {
      const tier = params.get('tier') || (coarse || small ? 'mid' : 'high');
      await pause();
      scene = new Scene($('#gl'), doc, { tier, force: params.has('3d') });   // context creation: its own task
      performance.mark('t:context');
      await pause();
      scene.build();
      performance.mark('t:scene');
    } catch (e) { console.warn('3D unavailable:', e.message); }
  }
  setupTables(doc, scene);
  setupLegend(doc);
  performance.mark('t:ui');
  if (!scene) return flatMode(doc, want2d ? (weak ? 'weak' : 'chosen') : 'nogl');
  return run3d(doc, scene);
}

function flatMode(doc, why) {
  document.body.classList.add('is-flat');
  const host = $('#flat');
  host.classList.remove('pre'); host.removeAttribute('aria-hidden'); host.replaceChildren();   // drop the loading backdrop, if shown
  host.hidden = false;
  renderFlat(host, doc, {});
  const msg = { nogl: 'Your browser or device can’t show the 3D view, so this is the 2D map.', weak: 'Showing the 2D map to keep things fast on this device.', chosen: 'You’re viewing the 2D map.' }[why];
  $('#status').textContent = msg;
  $('#story').hidden = true;
  $('#loader').classList.add('done');
  $('#poster') && $('#poster').remove();
  $('#title').classList.add('show', 'small');
  $('#tools').hidden = false;
  for (const id of ['#mode2d', '#extrude', '#metric', '#menu']) $(id).hidden = true;
  document.body.classList.add('menu-off');
  const b = $('#to3d');
  if (why !== 'nogl') { b.hidden = false; $('#tools').prepend(b); b.style.cssText = ''; b.onclick = () => { location.search = '?3d'; }; }
}

// ----------------------------------------------------------------- 3D
async function run3d(doc, scene) {
  const canvas = $('#gl');
  const cam = new Camera();
  window.__scene = scene; window.__cam = cam;
  const S = scene.state;
  const dprCap = scene.tier === 'high' ? 2 : 1.5;
  scene.pixelRatio = Math.min(devicePixelRatio || 1, dprCap);

  // Start-up is split into short steps so no single task blocks input.
  const yieldFrame = () => new Promise((r) => requestAnimationFrame(() => setTimeout(r, 0)));
  const distP = scene.buildDistField();                 // worker
  await scene.loadDem('data/dem512.webp', 512);         // worker
  performance.mark('t:dem');
  await scene.ready();                                  // parallel shader compile
  performance.mark('t:ready');
  scene.buildIdMap();
  performance.mark('t:idmap');
  await yieldFrame();
  distP.then(() => { performance.mark('t:dist'); kick(); });   // only step 2's isolines need it
  const cands = doc.candidates.slice(0, 10);
  const tracts = doc.tracts;
  const byId = new Map(tracts.map((t) => [t.id, t]));
  scene.setArcs(cands.flatMap((c, i) => (c.served || []).map((id) => ({ cand: i, x0: c.x, y0: c.y, x1: byId.get(id).cx, y1: byId.get(id).cy }))));
  const worst = [...tracts].sort((a, b) => (b.metric || 0) - (a.metric || 0))[0];
  scene.setStagger(worst.cx, worst.cy);

  // ---------------- views (pulled back on tall, narrow screens so the model fits)
  const fit = () => Math.max(1, Math.pow(1.15 / (innerWidth / innerHeight), 0.85));
  const F = fit();
  const V = {
    hero: { t: [0.02, F > 1 ? -0.12 : -0.06, 0.0], d: 3.05 * F, yaw: F > 1 ? 0.12 : 0.42, pitch: F > 1 ? 0.95 : 0.78 },
    intro0: { t: [0.25, -0.55, 0.03], d: 0.42, yaw: -0.9, pitch: 0.16 },
    dist: { t: [0.0, F > 1 ? -0.1 : 0.05, 0.0], d: 2.55 * F, yaw: 0.12, pitch: 1.12 },
    need: { t: [worst.cx * 0.6, worst.cy * 0.6, 0.06], d: 1.75 * Math.sqrt(F), yaw: -0.5, pitch: 0.62 },
    flat: { t: [0, F > 1 ? -0.1 : 0, 0], d: 2.6 * F, yaw: 0, pitch: 1.535 },
  };
  const cx = cands.reduce((a, c) => a + c.x, 0) / Math.max(1, cands.length), cy = cands.reduce((a, c) => a + c.y, 0) / Math.max(1, cands.length);
  const spread = cands.reduce((a, c) => Math.max(a, Math.hypot(c.x - cx, c.y - cy)), 0.15);
  V.cands = { t: [cx, cy, 0.06], d: clamp(spread * 3.4, 0.9, 2.4) * Math.sqrt(F), yaw: 0.25, pitch: 0.78 };
  const candView = (c, i) => ({ t: [c.x, c.y, 0.09], d: 1.15 * Math.sqrt(F), yaw: 0.5 - i * 0.55, pitch: 0.62 });   // pin head in the upper-middle of the frame

  // ---------------- tweens
  const tweens = new Map();
  const tween = (key, to, dur = 1.2) => {
    if (reduced || dur <= 0) { setKey(key, to); tweens.delete(key); return; }
    tweens.set(key, { from: getKey(key), to, t0: now, dur: Math.min(dur, 1.2) });
  };
  const getKey = (k) => (k.startsWith('cand') ? S.cand[+k.slice(4)] : S[k]);
  const setKey = (k, v) => {
    if (k.startsWith('cand')) S.cand[+k.slice(4)] = v; else S[k] = v;
    if (k === 'rise' || k === 'exag' || k === 'sunAz' || k === 'sunAlt' || k === 'focus') scene.shadowDirty = true;
  };
  let camAnim = null;
  const flyTo = (v, dur = 2.2) => {
    cam.goal = null;
    if (reduced || dur <= 0) { cam.set(v); camAnim = null; return; }
    dur = Math.min(dur, 1.2);
    camAnim = { f: flight(cam.get(), v, dur), t0: now, dur };
  };

  // ---------------- story
  const counts = [0, 0, 0, 0, 0, 0]; tracts.forEach((t) => counts[t.cls]++);
  const M = doc.meta;
  const H = M.headline || {};
  const pct = (v) => (v * 100).toFixed(1) + '%';
  const br = (M.breaks || []).join(', ');
  const top = [...cands].sort((a, b) => a.rank - b.rank);
  const steps = [
    {
      title: 'Two counties, one model',
      body: `Benton and Washington counties in Northwest Arkansas: ${tracts.length} census tracts${H.pop ? ' and ' + fmt.int(H.pop) + ' people' : ''}, laid on the real terrain of the Ozarks (relief exaggerated 4×). Bentonville, Rogers, Springdale and Fayetteville line up along I-49.`,
      enter() { flyTo(V.hero, 2.4); tween('drape', 0); tween('sonar', 0); tween('rise', 0); tween('stores', 0); tween('roads', 1); setCands(0); tween('arcs', 0); },
      dur: 8,
    },
    {
      title: 'How far is the nearest grocery store?',
      body: `Each tract is colored by the straight-line distance from where its people live (the population-weighted center) to the nearest full grocery store${H.full_grocery_stores ? ' (' + H.full_grocery_stores + ' full grocery stores in and around the two counties)' : ''}. Navy lines trace ${br} miles from every store.${H.drive_ratio ? ' These are straight lines; by road the trip is typically ' + H.drive_ratio.toFixed(2).replace(/0$/, '') + '× longer.' : ''}`,
      enter() { flyTo(V.dist, 2.4); tween('drape', 1, 1.6); tween('sonar', 1, 1.6); tween('stores', 1); tween('rise', 0); setCands(0); tween('arcs', 0); tween('roads', 0.6); },
      dur: 11,
    },
    {
      title: 'Who lives beyond the USDA cutoff',
      body: `Column height: ${M.metric_label.replace(/^PLACEHOLDER: /, '').replace(/^\w/, (c) => c.toLowerCase())} (farther than 1 mile in towns, 10 miles in the country). ${H.pop_beyond_cutoff ? fmt.int(H.pop_beyond_cutoff) + ' people, ' + pct(H.pop_beyond_cutoff_share) + ' of the two counties, live beyond it. ' : ''}${H.lila_units ? H.lila_units + ' tracts are both low income and low access, home to ' + fmt.int(H.lila_pop) + ' people. ' : ''}The tallest column is Tract ${worst.name} in ${worst.county} County: ${fmt.int(worst.metric)} people, ${fmt.mi(worst.dist_mi)} from a store.`,
      enter() { flyTo(V.need, 2.6); tween('drape', 1); tween('sonar', 0.25); tween('rise', 1, 3.2); tween('stores', 1); setCands(0); tween('arcs', 0); tween('roads', 0.5); },
      dur: 11,
    },
    {
      title: 'Where a new store would help most',
      body: top.length ? `${top.length} candidate sites, ranked. Each one lights up in turn, with arcs to the neighborhoods it would serve. Each site counts only new residents reached: people no higher-ranked site already brings within a mile.${H.top10_pop_served ? ' Together the ' + top.length + ' reach ' + fmt.int(H.top10_pop_served) + ' people.' : ''}` : 'Candidate sites appear here once the analysis has ranked them.',
      enter() { tween('drape', 1); tween('sonar', 0); tween('rise', 1); tween('stores', 1); tween('arcs', 1, 0.5); tween('roads', 0.5); candTour(); },
      dur: 3 + cands.length * 2.6,
    },
    {
      title: 'Explore',
      body: (coarse ? 'Drag to orbit, pinch to zoom, two fingers to pan. Tap a tract or a numbered site for details. The data table lists every number.' : 'Drag to orbit, right-drag or Shift-drag to pan, scroll to zoom. Hover a tract for details. Keys: arrows orbit, WASD pan, +/− zoom, R reset, 2 flat map, Esc skip.') + (H.veh_flag_units ? ` "Height: no-car households" shows the ${H.veh_flag_units} tracts with the USDA vehicle flag in navy${H.veh_flag_units_uncertain ? ', ' + H.veh_flag_units_uncertain + ' of them hatched as uncertain' : ''}.` : ''),
      enter() { flyTo(V.hero, 2.2); tween('drape', 1); tween('sonar', 0); tween('rise', 1); tween('stores', 1); tween('roads', 0.6); tween('arcs', 1); setCands(1); candQueue = []; },
      dur: 0,
    },
  ];
  let candQueue = [];
  function setCands(v) { for (let i = 0; i < 10; i++) tween('cand' + i, v, 0.8); }
  function candTour() {
    setCands(0);
    candQueue = cands.map((c, i) => ({ at: now + 1.0 + i * 1.6, i }));
    if (!cands.length) return;
    flyTo(V.cands, 1.2);          // one move, then the camera rests while the sites light up
  }

  let step = -1, playing = !reduced && !params.has('explore'), stepT0 = 0;
  const dots = $('#dots');
  steps.forEach((s, i) => {
    const b = document.createElement('button');
    b.type = 'button'; b.setAttribute('aria-label', `Step ${i + 1}: ${s.title}`);
    b.onclick = () => { playing = false; go(i); };
    dots.appendChild(b);
  });
  function go(i) {
    step = clamp(i, 0, steps.length - 1); stepT0 = now;
    tween('focus', 0, 0.6);
    const s = steps[step];
    $('#stepnum').textContent = `${step + 1} / ${steps.length}`;
    $('#steptitle').textContent = s.title;
    $('#stepbody').textContent = s.body; $('#stepbody').scrollTop = 0;
    [...dots.children].forEach((d, k) => d.setAttribute('aria-current', k === step ? 'step' : 'false'));
    $('#prev').disabled = step === 0;
    const last = step === steps.length - 1;
    $('#next').disabled = last && !small; $('#next').textContent = last && small ? 'Done' : 'Next';
    $('#skip').hidden = step === steps.length - 1;
    $('#play').textContent = playing ? 'Pause' : 'Play tour';
    $('#play').hidden = step === steps.length - 1;
    s.enter();
    $('#candcard').hidden = true;
    setStoryH();
    kick();
  }
  // phone: the view controls sit behind one Menu button
  function closeMenu() { $('#tools').classList.remove('open'); $('#menu').setAttribute('aria-expanded', 'false'); }
  $('#menu').onclick = () => { const o = $('#tools').classList.toggle('open'); $('#menu').setAttribute('aria-expanded', String(o)); };
  $('#tools').addEventListener('click', (e) => { if (e.target.closest('button') && small) closeMenu(); });
  function setStoryH() { requestAnimationFrame(() => document.documentElement.style.setProperty('--storyh', $('#story').hidden ? '0px' : $('#story').offsetHeight + 12 + 'px')); }
  function closeStory() { if ($('#story').hidden) return; playing = false; $('#story').hidden = true; $('#tourbtn').hidden = false; setStoryH(); }
  function openStory() { $('#candcard').hidden = true; selected = null; S.sel = -1; $('#story').hidden = false; $('#tourbtn').hidden = true; setStoryH(); closeMenu(); kick(); }
  $('#storyx').onclick = closeStory;
  $('#candcard').addEventListener('click', (e) => { if (e.target.closest('.cardx')) { selectTract(null); tween('focus', 0, 0.3); } });
  $('#tourbtn').onclick = () => { openStory(); go(step < 0 || step === steps.length - 1 ? 0 : step); };
  { // swipe the sheet down to close it
    let y0 = null;
    $('#story').addEventListener('pointerdown', (e) => { if (!e.target.closest('button')) y0 = e.clientY; });
    $('#story').addEventListener('pointerup', (e) => { if (y0 !== null && e.clientY - y0 > 40) closeStory(); y0 = null; });
    $('#story').addEventListener('pointercancel', () => { y0 = null; });
  }
  $('#prev').onclick = () => { playing = false; go(step - 1); };
  $('#next').onclick = () => { playing = false; if (small && step === steps.length - 1) closeStory(); else go(step + 1); };
  $('#skip').onclick = () => { playing = false; if (intro) { intro = false; S.fade = 1; S.light = 1; S.sunAz = 315; S.sunAlt = 32; scene.shadowDirty = true; $('#story').hidden = false; } go(steps.length - 1); $('#title').classList.add('small'); };
  $('#play').onclick = () => { playing = !playing; if (playing && step === steps.length - 1) go(0); else go(step); };

  // ---------------- labels (HTML, so no font tiles and they stay crisp)
  const labelHost = $('#labels');
  const cityEls = doc.cities.map((c) => { const e = document.createElement('div'); e.className = 'city'; e.textContent = c.name; labelHost.appendChild(e); return { e, c }; });
  const candEls = cands.map((c, i) => {
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'pin'; b.textContent = c.rank;
    b.setAttribute('aria-label', `Candidate site ${c.rank}: ${c.area}`);
    b.onclick = () => showCand(i, true);
    b.onfocus = () => showCand(i, false);
    labelHost.appendChild(b);
    return { e: b, c, i };
  });
  function showCand(i, fly) {
    const c = cands[i];
    const card = $('#candcard');
    card.innerHTML = '<button class="x cardx" type="button" aria-label="Close details">×</button>' + candTip(c); card.hidden = false;
    if (small && fly) closeStory();
    if (c.served && c.served.length) { scene.setFocus(c.served); tween('focus', 1, 0.8); }
    if (fly) { playing = false; flyTo(candView(c, i), 1.8); }
  }

  // ---------------- tooltip + picking
  const tip = $('#tip');
  let pointer = null, lastPickAt = 0, selected = null;
  scene.onPick = (id) => {
    if (!pointer) return;
    let html = '';
    if (id >= 200 && id < 210) { html = candTip(cands[id - 200]); S.hover = -1; }
    else if (id > 0) { const t = byId.get(id); if (t) html = tractTip(t, M); S.hover = id; }
    else S.hover = -1;
    canvas.style.cursor = id > 0 ? 'pointer' : '';
    pointer.id = id;
    if (html && !pointer.down) {
      tip.innerHTML = html; tip.hidden = false;
      const x = Math.min(pointer.x + 16, innerWidth - tip.offsetWidth - 8), y = Math.min(pointer.y + 16, innerHeight - tip.offsetHeight - 8);
      tip.style.transform = `translate(${x}px,${y}px)`;
    } else tip.hidden = true;
    kick();
  };
  function selectTract(t, fly) {
    selected = t; S.sel = t ? t.id : -1;
    const card = $('#candcard');
    if (t) { card.innerHTML = '<button class="x cardx" type="button" aria-label="Close details">×</button>' + tractTip(t, M); card.hidden = false; if (small) closeStory(); } else card.hidden = true;
    if (t && fly) { playing = false; flyTo({ t: [t.cx, t.cy, 0.03], d: 0.85, yaw: cam.yaw, pitch: 0.75 }, 1.6); }
    kick();
  }

  // ---------------- controls
  const ptrs = new Map();
  let drag = null, interacted = false;
  // Any touch or click on the map stops everything automatic, for good: tour autoplay, camera
  // flights, the sites lighting in turn, and the ?perf=1 orbit. On a phone it also closes the tour sheet.
  const userTook = () => {
    if (intro) { intro = false; S.fade = 1; $('#skipintro').hidden = true; $('#title').classList.add('small'); go(steps.length - 1); }
    if (playing) { playing = false; $('#play').textContent = 'Play tour'; }
    camAnim = null; interacted = true;
    for (const q of candQueue) if (!q.done) { q.done = true; tween('cand' + q.i, 1, 0.3); }
    if (meter && meter.start && !meter.done) meter.interrupted = true;
    if (small) closeStory();
  };
  canvas.addEventListener('contextmenu', (e) => e.preventDefault());
  canvas.addEventListener('pointerdown', (e) => {
    userTook();
    canvas.setPointerCapture(e.pointerId);
    ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
    drag = { x: e.clientX, y: e.clientY, sx: e.clientX, sy: e.clientY, pan: e.button === 2 || e.shiftKey, moved: false };
    if (pointer) pointer.down = true;
  });
  canvas.addEventListener('pointermove', (e) => {
    pointer = { x: e.clientX, y: e.clientY, down: !!drag, id: pointer?.id };
    const prev = ptrs.get(e.pointerId);
    if (prev) {
      if (ptrs.size === 2) {
        const [a, b] = [...ptrs.values()];
        const d0 = Math.hypot(a.x - b.x, a.y - b.y), m0 = [(a.x + b.x) / 2, (a.y + b.y) / 2], ang0 = Math.atan2(b.y - a.y, b.x - a.x);
        ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
        const [c, d] = [...ptrs.values()];
        const d1 = Math.hypot(c.x - d.x, c.y - d.y), m1 = [(c.x + d.x) / 2, (c.y + d.y) / 2], ang1 = Math.atan2(d.y - c.y, d.x - c.x);
        userTook();
        cam.d = clamp(cam.d * d0 / Math.max(d1, 1), 0.12, 7);
        cam.yaw -= ang1 - ang0;
        pan(m1[0] - m0[0], m1[1] - m0[1]);
      } else if (ptrs.size === 1 && drag) {
        const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
        if (Math.hypot(e.clientX - drag.sx, e.clientY - drag.sy) > 4) { drag.moved = true; userTook(); }
        if (drag.moved) {
          if (drag.pan) pan(dx, dy);
          else { cam.yaw += dx * 0.006; cam.pitch = clamp(cam.pitch + dy * 0.005, 0.1, 1.535); cam.vel = { yaw: dx * 0.006, pitch: dy * 0.005 }; }
        }
        drag.x = e.clientX; drag.y = e.clientY;
        ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
      }
      kick();
    } else { const t = performance.now(); if (t - lastPickAt > 30) { lastPickAt = t; scene.requestPick(e.clientX, e.clientY, cam); kick(); } }
  });
  const up = (e) => {
    ptrs.delete(e.pointerId);
    if (drag && !drag.moved && e.type === 'pointerup') {      // click / tap
      scene.requestPick(e.clientX, e.clientY, cam);
      pendingClick = { x: e.clientX, y: e.clientY };
    }
    if (!ptrs.size) drag = null;
    if (pointer) pointer.down = false;
  };
  let pendingClick = null;
  const origPick = scene.onPick;
  scene.onPick = (id) => {
    origPick(id);
    if (pendingClick) {
      pendingClick = null;
      if (id >= 200 && id < 210) showCand(id - 200, true);
      else if (id > 0) selectTract(byId.get(id), false);
      else selectTract(null);
    }
  };
  canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);
  canvas.addEventListener('pointerleave', () => { pointer = null; tip.hidden = true; S.hover = -1; kick(); });
  canvas.addEventListener('wheel', (e) => {
    e.preventDefault(); userTook();
    cam.d = clamp(cam.d * Math.exp(e.deltaY * (e.deltaMode ? 0.05 : 0.0012)), 0.12, 7); kick();
  }, { passive: false });
  function pan(dx, dy) {
    const k = cam.d * 0.0011 * (720 / innerHeight);
    const cy = Math.cos(cam.yaw), sy = Math.sin(cam.yaw), sp = Math.max(Math.sin(cam.pitch), 0.35);
    cam.t[0] = clamp(cam.t[0] - (dx * cy + dy * sy / sp) * k, -1.1, 1.1);
    cam.t[1] = clamp(cam.t[1] - (-dx * sy + dy * cy / sp) * k, -1.1, 1.1);
  }
  const keys = new Set();
  addEventListener('keydown', (e) => {
    if (e.target.closest && e.target.closest('input,textarea,select,dialog')) return;
    const k = e.key;
    if (k === 'Escape') { $('#skipintro').hidden = true; if (intro || step < steps.length - 1) $('#skip').click(); else selectTract(null); return; }
    if (k === 'ArrowRight' && e.altKey) { $('#next').click(); return; }
    if (k === 'ArrowLeft' && e.altKey) { $('#prev').click(); return; }
    if (k === 'PageDown') { $('#next').click(); e.preventDefault(); return; }
    if (k === 'PageUp') { $('#prev').click(); e.preventDefault(); return; }
    if (k === 'r' || k === 'R') { userTook(); flyTo(V.hero, 1.2); return; }
    if (k === '2') { $('#mode2d').click(); return; }
    if (e.target.tagName === 'BUTTON' && (k === ' ' || k === 'Enter')) return;
    if (['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'w', 'a', 's', 'd', 'W', 'A', 'S', 'D', '+', '=', '-', '_'].includes(k)) {
      keys.add(k.toLowerCase()); userTook(); e.preventDefault(); kick();
    }
  });
  addEventListener('keyup', (e) => keys.delete(e.key.toLowerCase()));
  addEventListener('blur', () => keys.clear());
  function keyMove(dt) {
    if (!keys.size) return false;
    const sh = keys.has('shift');
    for (const k of keys) {
      if (k === 'arrowleft') cam.yaw -= dt * 1.2; if (k === 'arrowright') cam.yaw += dt * 1.2;
      if (k === 'arrowup') cam.pitch = clamp(cam.pitch + dt * 0.8, 0.1, 1.535); if (k === 'arrowdown') cam.pitch = clamp(cam.pitch - dt * 0.8, 0.1, 1.535);
      if (k === 'w') pan(0, 500 * dt); if (k === 's') pan(0, -500 * dt); if (k === 'a') pan(500 * dt, 0); if (k === 'd') pan(-500 * dt, 0);
      if (k === '+' || k === '=') cam.d = clamp(cam.d * Math.exp(-dt * 1.5), 0.12, 7);
      if (k === '-' || k === '_') cam.d = clamp(cam.d * Math.exp(dt * 1.5), 0.12, 7);
    }
    return !sh || true;
  }

  // ---------------- 2D / 3D
  let flat = false, before = null;
  $('#mode2d').onclick = () => {
    flat = !flat; userTook();
    $('#mode2d').textContent = flat ? '3D view' : '2D view';
    $('#mode2d').setAttribute('aria-pressed', String(flat));
    if (flat) { before = cam.get(); tween('exag', 0.0, 1.6); tween('drape', 1); flyTo(V.flat, 1.6); }
    else { tween('exag', 1, 1.6); flyTo(before || V.hero, 1.6); }
  };
  let metric = 1;
  const mb = $('#metric');
  if (!M.metric2_label) mb.hidden = true;
  mb.onclick = () => {
    metric = metric === 1 ? 2 : 1; scene.setMetric(metric); scene.setStagger(worst.cx, worst.cy);
    mb.textContent = metric === 1 ? 'Height: no-car households' : 'Height: people beyond cutoff';
    $('#colrow').textContent = metric === 1 ? 'Column height: ' + M.metric_label : `Column height: ${M.metric2_label}. Navy: USDA vehicle flag`;
    $('#hatchrow').hidden = !(metric === 2 ? H.veh_flag_units_uncertain : tracts.some((t) => t.la_uncert));
    if (S.rise < 0.5) tween('rise', 1, 2);
    kick();
  };
  $('#extrude').onclick = () => {
    const on = S.extrude < 0.5; S.extrude = on ? 1 : 0; scene.shadowDirty = true;
    $('#extrude').setAttribute('aria-pressed', String(on));
    $('#extrude').textContent = on ? 'Show columns' : 'Extrude tracts';
    if (S.rise < 0.5) tween('rise', 1, 2);
    kick();
  };

  // ---------------- loop
  let now = performance.now() / 1000, last = now, anim = 0, raf = 0, effectT = 0;
  const perf = { frames: 0, t0: now, fps: 0, ms: 0, scaleLog: [] };
  window.__perf = perf;
  const fpsEl = params.has('fps') ? $('#fps') : null;
  if (fpsEl) fpsEl.hidden = false;
  let slow = 0, fast = 0, offered = false, tourTimer = 0, capped = false;
  $('#struggle-2d').onclick = () => { location.search = '?2d'; };
  $('#struggle-x').onclick = () => { $('#struggle').hidden = true; };
  function kick() { if (!raf && !document.hidden) raf = requestAnimationFrame(frame); }
  document.addEventListener('visibilitychange', () => { if (document.hidden) { cancelAnimationFrame(raf); raf = 0; } else { last = performance.now() / 1000; kick(); } });
  addEventListener('resize', kick);

  // render the current view 3 times, each forced to finish (readPixels), and return the median ms
  function probeFrame() {
    const gl = scene.gl, px = new Uint8Array(4), ts = [];
    for (let i = 0; i < 3; i++) {
      const t = performance.now();
      scene.render(cam, effectT);
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
      ts.push(performance.now() - t);
    }
    return ts.sort((x, y) => x - y)[1];
  }

  // ---------------- ?perf=1 meter
  const meter = PERF ? { first: 0, start: 0, yaw0: 0, iv: [], cpu: [], done: false } : null;
  function meterFrame(cpuMs, raw) {
    const t = performance.now();
    if (!meter.first) { meter.first = t; meter.start = t + 1000; return true; }
    if (meter.done) return false;
    if (t < meter.start) return true;
    if (meter.interrupted) meter.end = true;
    if (!meter.yaw0) meter.yaw0 = cam.yaw || 1e-6;
    const k = (t - meter.start) / 10000;
    if (!meter.end) cam.yaw = meter.yaw0 + k * Math.PI / 2;          // a quarter turn in 10 s (a touch ends it)
    if (meter.iv.length || raw < 1) { meter.iv.push(raw * 1000); meter.cpu.push(cpuMs); }
    if (k >= 1 || meter.end) {
      meter.done = true;
      const q = (a, f) => { if (!a.length) return NaN; const b = [...a].sort((x, y) => x - y); return b[Math.min(b.length - 1, Math.floor(b.length * f))]; };
      const m = performance.getEntriesByName('t:fetched')[0];
      const mk = (n) => { const e = performance.getEntriesByName(n)[0]; return e ? Math.round(e.startTime) : null; };
      const startup = { fetched: mk('t:fetched'), decoded: mk('t:decoded'), context: mk('t:context'), mesh: mk('t:scene'), ui: mk('t:ui'),
        elevation: mk('t:dem'), core_shaders: mk('t:ready'), idmap: mk('t:idmap'), first_frame: Math.round(meter.first), dist_field: mk('t:dist'), all_shaders: mk('t:warm') };
      const r = {
        startup, orbit_interrupted: !!meter.interrupted,
        first_paint_ms: Math.round(fcp), data_ms: m ? Math.round(m.startTime) : null, first_3d_frame_ms: Math.round(meter.first),
        frames: meter.iv.length, frame_median_ms: +q(meter.iv, 0.5).toFixed(1), frame_p95_ms: +q(meter.iv, 0.95).toFixed(1),
        fps_median: +(1000 / q(meter.iv, 0.5)).toFixed(0), cpu_median_ms: +q(meter.cpu, 0.5).toFixed(1),
        canvas: `${canvas.width}×${canvas.height}`, dpr: +(devicePixelRatio || 1).toFixed(2), res_scale: scene.scale, tier: scene.tier, msaa: scene.msaa,
        gpu: scene.rendererName || 'unknown', ua: navigator.userAgent,
      };
      window.__perfResult = r; console.log('perf', JSON.stringify(r));
      const el = $('#perfout');
      el.innerHTML = `<b>Performance (?perf=1)</b><br>` +
        `First paint <span class="mono">${r.first_paint_ms} ms</span> · data loaded <span class="mono">${r.data_ms} ms</span><br>` +
        `First 3D frame (interactive) <span class="mono">${r.first_3d_frame_ms} ms</span><br>` +
        `<span class="muted">Start-up, ms since load: ` + Object.entries(startup).filter(([, v]) => v !== null).map(([k, v]) => `${k.replace('_', ' ')} <span class="mono">${v}</span>`).join(' · ') + `</span><br>` +
        `${r.orbit_interrupted ? 'Orbit (stopped by a touch)' : '10 s orbit'}: <span class="mono">${r.frames}</span> frames, median <span class="mono">${r.frame_median_ms} ms</span> (${r.fps_median} fps), p95 <span class="mono">${r.frame_p95_ms} ms</span><br>` +
        `JS per frame (median) <span class="mono">${r.cpu_median_ms} ms</span><br>` +
        `<span class="muted">${r.canvas} px · DPR ${r.dpr} · ${Math.round(r.res_scale * 100)}% res · tier ${r.tier} · MSAA ${r.msaa || 'off'}<br>${r.gpu}</span><br>` +
        `<button class="btn" type="button" id="perfcopy">Copy as JSON</button> <button class="btn" type="button" id="perfagain">Run again</button> <button class="btn" type="button" id="perfclose">Close</button>`;
      el.hidden = false;
      $('#perfcopy').onclick = () => navigator.clipboard && navigator.clipboard.writeText(JSON.stringify(r, null, 1));
      $('#perfagain').onclick = () => { el.hidden = true; Object.assign(meter, { start: performance.now() + 500, yaw0: 0, iv: [], cpu: [], done: false, interrupted: false, end: false }); kick(); };
      $('#perfclose').onclick = () => { el.hidden = true; };
      return false;
    }
    return true;
  }

  let firstDone = false;
  function frame(ts) {
    raf = 0;
    const cpu0 = performance.now();
    now = ts / 1000;
    const raw = now - last, dt = Math.min(0.1, raw); last = now;
    let busy = false;
    // tweens
    for (const [k, tw] of tweens) {
      const p = clamp((now - tw.t0) / tw.dur, 0, 1);
      setKey(k, lerp(tw.from, tw.to, ease(p)));
      if (p >= 1) tweens.delete(k); else busy = true;
    }
    if (camAnim) {
      const p = clamp((now - camAnim.t0) / camAnim.dur, 0, 1);
      cam.set(camAnim.f(p));
      if (p >= 1) camAnim = null; busy = true;
    } else if (!drag && (Math.abs(cam.vel.yaw) > 1e-4 || Math.abs(cam.vel.pitch) > 1e-4)) {   // inertia
      cam.yaw += cam.vel.yaw; cam.pitch = clamp(cam.pitch + cam.vel.pitch, 0.1, 1.535);
      cam.vel.yaw *= 0.9; cam.vel.pitch *= 0.9; busy = true;
    } else cam.vel = { yaw: 0, pitch: 0 };
    if (keyMove(dt)) busy = true;
    // tour clock
    if (intro) busy = introFrame() || busy;
    else if (playing && step >= 0 && steps[step].dur && now - stepT0 > steps[step].dur) go(step + 1);
    if (step === steps.length - 1 && playing) playing = false;
    for (const q of candQueue) {
      if (now >= q.at && !q.done) {
        q.done = true; tween('cand' + q.i, 1, 0.6);
        if (!small) showCand(q.i, false);   // on a phone the tour sheet is the one panel; tap a pin for its card
      }
    }
    if (candQueue.some((q) => !q.done)) busy = true;

    // size (dynamic resolution)
    const cw = canvas.clientWidth, ch = canvas.clientHeight;
    const pr = scene.pixelRatio;
    const W = Math.max(1, Math.round(cw * pr)), H = Math.max(1, Math.round(ch * pr));
    if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
    scene.resize(Math.max(1, Math.round(W * scene.scale)), Math.max(1, Math.round(H * scene.scale)));
    cam.update(cw / ch);
    scene.render(cam, 0);   // static: no looping animation anywhere
    placeLabels(cw, ch);
    if (!firstDone) {
      firstDone = true; window.__frame1 = performance.now(); performance.mark('t:frame1');
      const pre = $('#flat');
      if (pre.classList.contains('pre')) { pre.style.opacity = 0; setTimeout(() => { pre.hidden = true; pre.classList.remove('pre'); pre.style.opacity = ''; pre.replaceChildren(); }, 300); $('#status').textContent = ''; }
      setTimeout(() => scene.warmRest(() => kick()).then(() => { performance.mark('t:warm'); kick(); }), 50);
    }

    // performance governor: keep ~60 fps by trading render resolution
    perf.frames++;
    const fdt = dt * 1000;
    if (raw < 0.25) perf.ms = perf.ms * 0.9 + fdt * 0.1;
    if (now - perf.t0 >= 1) { perf.fps = perf.frames / (now - perf.t0); perf.frames = 0; perf.t0 = now; if (fpsEl) fpsEl.textContent = `${perf.fps.toFixed(0)} fps · ${perf.ms.toFixed(1)} ms · ${(scene.scale * 100).toFixed(0)}% res`; }
    // time-based governor: step resolution down after 0.5 s of slow frames,
    // back up after 3 s of fast ones; offer the 2D map if even 50% is too slow
    // frames more than 250 ms apart are a throttled or background tab, not a slow GPU: don't count them
    if (busy && !params.has('fixedres') && dt > 0 && raw < 0.25) {
      if (perf.ms > 24) { slow += dt; fast = 0; } else if (perf.ms < 17.5) { fast += dt; slow = 0; } else { slow = fast = 0; }
      if (slow > 0.5 && scene.scale > 0.5 && !capped) {
        scene.scale = Math.max(0.5, scene.scale * 0.75); slow = 0;
      } else if (slow > 5 && scene.scale <= 0.5 && !offered && !intro) {
        // Before offering 2D, time 3 frames forced to finish on the GPU (a one-off ~3-frame stall).
        // If our own work is fast, the slow frame rate is the browser's frame delivery
        // (a throttled or background pane, power saving), so restore full resolution and stay quiet.
        const own = probeFrame();
        if (own < 20) { capped = true; scene.scale = 1; slow = 0; }
        else { offered = true; $('#struggle').hidden = false; }
      }
      if (fast > 3 && scene.scale < 1) { scene.scale = Math.min(1, scene.scale + 0.1); fast = 0; }
    }
    if (meter && meterFrame(performance.now() - cpu0, raw)) busy = true;
    if (busy || scene.pick.fence) kick();
    else if (playing && !intro && step >= 0 && steps[step].dur && !tourTimer) {   // idle but the tour clock is running: wake at step end
      tourTimer = setTimeout(() => { tourTimer = 0; kick(); }, Math.max(16, (stepT0 + steps[step].dur - now) * 1000 + 20));
    }
  }

  function placeLabels(w, h) {
    const vp = cam.vp;
    const lit = [];
    for (const { e, c, i } of candEls) {
      const on = S.cand[i];
      const z = scene.groundZ(c.x, c.y) + 0.16 * on + 0.01;   // on top of a short hairline stem
      const p = project(vp, c.x, c.y, z, w, h);
      if (!p || on < 0.05) { e.style.opacity = 0; e.tabIndex = -1; e.style.pointerEvents = 'none'; continue; }
      e.style.opacity = Math.min(1, on * 1.5); e.tabIndex = 0; e.style.pointerEvents = ''; lit.push(p);
      e.style.transform = `translate(${p[0].toFixed(1)}px,${p[1].toFixed(1)}px) translate(-50%,-50%)`;
    }
    for (const { e, c } of cityEls) {
      const z = scene.groundZ(c.x, c.y) + 0.01;
      const p = project(vp, c.x, c.y, z, w, h);
      if (!p || S.light < 0.3) { e.style.opacity = 0; continue; }
      e.style.opacity = Math.min(1, (S.light - 0.3) * 2) * (S.rise > 0.5 ? 0.75 : 1);
      const hw = (e._w || (e._w = e.offsetWidth)) / 2 + 6;   // keep the whole chip on screen
      const x = clamp(p[0], hw, w - hw), y = p[1] - 15;           // chip centre (it sits 140% of its height above the point)
      if (lit.some((q) => Math.abs(q[0] - x) < hw + 12 && Math.abs(q[1] - y) < 24)) { e.style.opacity = 0; continue; }   // a lit pin covers it: hide rather than clip
      e.style.transform = `translate(${x.toFixed(1)}px,${p[1].toFixed(1)}px) translate(-50%,-140%)`;
    }
  }

  // ---------------- intro (title sequence)
  let intro = !reduced && !params.has('explore');
  let introT0 = 0;
  function introFrame() {
    // one camera move, 1.2 s ease-in-out (house style v2), with the title held a beat longer
    const k = (now - introT0) / 1.2;
    if (k >= 1.6) { intro = false; $('#skipintro').hidden = true; $('#title').classList.add('small'); $('#story').hidden = false; go(0); return true; }
    S.fade = clamp(k / 0.5, 0, 1);
    cam.set(flight(V.intro0, V.hero, 1)(clamp(k, 0, 1)));   // flight() eases
    return true;
  }

  // ---------------- go
  $('#loader').classList.add('done');
  requestAnimationFrame(() => requestAnimationFrame(() => { const p = $('#poster'); if (p) { p.classList.add('gone'); setTimeout(() => { p.remove(); labelHost.classList.add('on'); }, 600); } else labelHost.classList.add('on'); }));   // first frame is on screen
  $('#story').hidden = !!intro;
  $('#skipintro').hidden = !intro;
  $('#skipintro').onclick = () => { $('#skipintro').hidden = true; $('#skip').click(); };
  $('#tools').hidden = false;
  $('#title').classList.add('show');
  if (intro) { S.light = 1; S.sunAz = 315; S.sunAlt = 32; S.fade = 0; introT0 = performance.now() / 1000 + 0.1; cam.set(V.intro0); }
  else {
    $('#title').classList.add('small');
    cam.set(V.hero);
    if (params.has('explore') || reduced) go(params.has('explore') ? steps.length - 1 : 0);
  }
  if (PERF && small) closeStory();   // the meter panel is the one panel on a phone
  kick();
  // after the opening, upgrade the elevation grid on capable desktops
  const upgrade = () => {
    if (scene.tier !== 'high' || navigator.connection?.saveData) return;
    scene.loadDem('data/dem1024.webp', 1024).then(kick).catch(() => {});
  };
  setTimeout(() => (window.requestIdleCallback || setTimeout)(upgrade), intro ? 8000 : 1500);

  // Benchmark: render n frames, each forced to finish on the GPU (readPixels),
  // and report the real per-frame cost. Used by scripts/3d/measure.mjs.
  window.__bench = (n = 120) => {
    const gl = scene.gl, px = new Uint8Array(4), ts = [];
    const cw = canvas.clientWidth, ch = canvas.clientHeight;
    for (let i = 0; i < n; i++) {
      const t = performance.now();
      cam.yaw += 0.01; cam.update(cw / ch);
      scene.render(cam, effectT += 1 / 60);
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
      ts.push(performance.now() - t);
    }
    ts.sort((a, b) => a - b);
    return { n, median_ms: +ts[n >> 1].toFixed(2), p95_ms: +ts[Math.floor(n * 0.95)].toFixed(2), w: scene.W, h: scene.H, scale: scene.scale, tier: scene.tier, msaa: scene.msaa };
  };

  // public hooks for the data table
  window.__focusTract = (t) => selectTract(t, true);
  window.__focusCand = (c) => { const i = cands.indexOf(c); if (i >= 0) { S.cand[i] = Math.max(S.cand[i], 1); showCand(i, true); kick(); } };
}

// ------------------------------------------------------------ chrome
function setupLegend(doc) {
  const L = $('#legend'), lab = doc.meta.class_labels;
  const rows = [1, 2, 3, 4, 5].map((c) => `<li><i class="sw" style="background:${CLASS_COLORS[c]}"></i>${lab[c]}</li>`).join('');
  L.innerHTML = `<button class="legbtn" type="button" aria-expanded="false">Legend</button><div class="lbody">` +
    `<h2>Miles to nearest grocery store</h2><ul class="classes">${rows}</ul>` +
    `<ul class="sym"><li><i class="col"></i><span id="colrow">Column height: ${doc.meta.metric_label}</span></li>` +
    `<li id="hatchrow" hidden><i class="col hatch"></i>Hatched: uncertain (survey margin of error)</li>` +
    `<li><i class="dot"></i>Grocery store</li><li><i class="pinl">1</i>Candidate site (rank)</li>` +
    `<li><i class="ring"></i>${(doc.meta.breaks || []).join(', ')} mi from a store</li></ul></div>`;
  const b = L.querySelector('.legbtn');
  b.onclick = () => { const o = L.classList.toggle('open'); b.setAttribute('aria-expanded', String(o)); };
  // build stamp: which summary.json these numbers come from
  const sha = doc.meta.summary_sha256;
  if (sha && $('#stamp')) $('#stamp').textContent = `Stats ${sha} · `;
}

function setupTables(doc, scene) {
  const dlg = $('#tables');
  let built = false;                       // built on first open (keeps the start-up DOM small)
  $('#opentables').onclick = () => {
    if (!built) {
      built = true;
      renderTables($('#tablehost'), doc, {
        onTract: (t) => { dlg.close(); window.__focusTract && window.__focusTract(t); },
        onCand: (c) => { dlg.close(); window.__focusCand && window.__focusCand(c); },
      });
    }
    dlg.showModal();
  };
  $('#closetables').onclick = () => dlg.close();
}
