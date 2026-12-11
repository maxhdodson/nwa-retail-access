// App shell: camera, controls, story tour, labels, UI, performance governor.
import { Scene, BASE, HMAX } from './scene.js';
import { m4, project } from './gl.js';
import { decodeScene, fetchBytes, CLASS_COLORS, CLASS_LABELS, CAND_COLOR, fmt } from './data.js';
import { renderFlat, renderTables, tractTip, candTip } from './flat.js';

const $ = (s) => document.querySelector(s);
const params = new URLSearchParams(location.search);
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches || params.has('still');
const coarse = matchMedia('(pointer: coarse)').matches;
const small = innerWidth < 720;
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const lerp = (a, b, t) => a + (b - a) * t;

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
    doc = bootDoc || decodeScene(await fetchBytes('data/scene.bin.gz'));
  } catch (e) { $('#status').textContent = 'Could not load the map data.'; throw e; }
  window.__doc = doc;
  if (params.has('debug')) window.__params = params;
  if (doc.meta.placeholder) $('#placeholder').hidden = false;

  const weak = (navigator.deviceMemory && navigator.deviceMemory <= 2) || (navigator.hardwareConcurrency && navigator.hardwareConcurrency <= 2);
  const want2d = params.has('2d') || (weak && !params.has('3d'));
  let scene = null;
  if (!want2d) {
    try {
      const tier = params.get('tier') || (coarse || small ? 'mid' : 'high');
      scene = new Scene($('#gl'), doc, { tier, force: params.has('3d') });
    } catch (e) { console.warn('3D unavailable:', e.message); }
  }
  setupTables(doc, scene);
  setupLegend(doc);
  if (!scene) return flatMode(doc, want2d ? (weak ? 'weak' : 'chosen') : 'nogl');
  return run3d(doc, scene);
}

function flatMode(doc, why) {
  document.body.classList.add('is-flat');
  const host = $('#flat');
  host.hidden = false;
  renderFlat(host, doc, {});
  const msg = { nogl: 'Your browser or device can’t show the 3D view, so this is the 2D map.', weak: 'Showing the 2D map to keep things fast on this device.', chosen: 'You’re viewing the 2D map.' }[why];
  $('#status').textContent = msg;
  $('#story').hidden = true;
  $('#loader').classList.add('done');
  const b = $('#to3d');
  if (why !== 'nogl') { b.hidden = false; b.onclick = () => { location.search = '?3d'; }; }
}

// ----------------------------------------------------------------- 3D
async function run3d(doc, scene) {
  const canvas = $('#gl');
  const cam = new Camera();
  window.__scene = scene; window.__cam = cam;
  const S = scene.state;
  const dprCap = scene.tier === 'high' ? 2 : 1.5;
  scene.pixelRatio = Math.min(devicePixelRatio || 1, dprCap);

  await scene.loadDem('data/dem512.webp', 512);
  scene.buildIdMap();
  scene.buildDistField();
  const cands = doc.candidates.slice(0, 10);
  const tracts = doc.tracts;
  const byId = new Map(tracts.map((t) => [t.id, t]));
  scene.setArcs(cands.flatMap((c, i) => (c.served || []).map((id) => ({ cand: i, x0: c.x, y0: c.y, x1: byId.get(id).cx, y1: byId.get(id).cy }))));
  const worst = [...tracts].sort((a, b) => (b.metric || 0) - (a.metric || 0))[0];
  scene.setStagger(worst.cx, worst.cy);

  // ---------------- views
  const V = {
    hero: { t: [0.02, 0.0, 0.0], d: 2.85, yaw: 0.42, pitch: 0.78 },
    intro0: { t: [0.25, -0.55, 0.03], d: 0.42, yaw: -0.9, pitch: 0.16 },
    dist: { t: [0.0, 0.05, 0.0], d: 2.55, yaw: 0.12, pitch: 1.12 },
    need: { t: [worst.cx * 0.6, worst.cy * 0.6, 0.06], d: 1.75, yaw: -0.5, pitch: 0.62 },
    flat: { t: [0, 0, 0], d: 2.6, yaw: 0, pitch: 1.535 },
  };
  const candView = (c, i) => ({ t: [c.x, c.y, 0.04], d: 0.75, yaw: 0.5 - i * 0.55, pitch: 0.55 });

  // ---------------- tweens
  const tweens = new Map();
  const tween = (key, to, dur = 1.2) => {
    if (reduced || dur <= 0) { setKey(key, to); tweens.delete(key); return; }
    tweens.set(key, { from: getKey(key), to, t0: now, dur });
  };
  const getKey = (k) => (k.startsWith('cand') ? S.cand[+k.slice(4)] : S[k]);
  const setKey = (k, v) => {
    if (k.startsWith('cand')) S.cand[+k.slice(4)] = v; else S[k] = v;
    if (k === 'rise' || k === 'exag' || k === 'sunAz' || k === 'sunAlt') scene.shadowDirty = true;
  };
  let camAnim = null;
  const flyTo = (v, dur = 2.2) => {
    cam.goal = null;
    if (reduced || dur <= 0) { cam.set(v); camAnim = null; return; }
    camAnim = { f: flight(cam.get(), v, dur), t0: now, dur };
  };

  // ---------------- story
  const counts = [0, 0, 0, 0, 0, 0]; tracts.forEach((t) => counts[t.cls]++);
  const M = doc.meta;
  const steps = [
    {
      title: 'Two counties, one model',
      body: `Benton and Washington counties in Northwest Arkansas: ${tracts.length} census tracts laid on the real terrain of the Ozarks (relief exaggerated 4×). Bentonville, Rogers, Springdale and Fayetteville line up along I-49.`,
      enter() { flyTo(V.hero, 2.4); tween('drape', 0); tween('sonar', 0); tween('rise', 0); tween('stores', 0); tween('roads', 1); setCands(0); tween('arcs', 0); },
      dur: 8,
    },
    {
      title: 'How far is the nearest grocery store?',
      body: `Each tract is coloured by miles to the nearest grocery store (${M.distance_method ? M.distance_method.replace(/^PLACEHOLDER /, '') : 'see method note'}). The blue lines mark 1, 2, 5 and 10 miles from every store, and the pulse shows distance spreading out from them. ${counts[5] ? counts[5] + ' tracts are 10 miles or more away.' : ''}`,
      enter() { flyTo(V.dist, 2.4); tween('drape', 1, 1.6); tween('sonar', 1, 1.6); tween('stores', 1); tween('rise', 0); setCands(0); tween('arcs', 0); tween('roads', 0.6); },
      dur: 10,
    },
    {
      title: 'Far away, and often without a car',
      body: `Column height shows ${M.metric_label.replace(/^PLACEHOLDER: /, '')}. ${M.metric_def || ''} The tallest is Tract ${worst.name}, ${worst.county} County: ${fmt.mi(worst.dist_mi)} from a grocery store, with ${fmt.int(worst.hh_noveh)} households that have no vehicle.`,
      enter() { flyTo(V.need, 2.6); tween('drape', 1); tween('sonar', 0.25); tween('rise', 1, 3.2); tween('stores', 1); setCands(0); tween('arcs', 0); tween('roads', 0.5); },
      dur: 10,
    },
    {
      title: 'Where a new store would help most',
      body: cands.length ? `The ranked candidate sites light up in order. Arcs connect each one to the tracts it would serve.` : 'Candidate sites appear here once the analysis has ranked them.',
      enter() { tween('drape', 1); tween('sonar', 0); tween('rise', 1); tween('stores', 1); tween('arcs', 1, 0.5); tween('roads', 0.5); candTour(); },
      dur: 3 + cands.length * 3.2,
    },
    {
      title: 'Explore',
      body: coarse ? 'Drag to orbit, pinch to zoom, two fingers to pan. Tap a tract or a numbered site for details.' : 'Drag to orbit, right-drag or Shift-drag to pan, scroll to zoom. Hover a tract for details. Keys: arrows orbit, WASD pan, +/− zoom, R reset, 2 for the flat map.',
      enter() { flyTo(V.hero, 2.2); tween('drape', 1); tween('sonar', 0); tween('rise', 1); tween('stores', 1); tween('roads', 0.6); tween('arcs', 1); setCands(1); candQueue = []; },
      dur: 0,
    },
  ];
  let candQueue = [];
  function setCands(v) { for (let i = 0; i < 10; i++) tween('cand' + i, v, 0.8); }
  function candTour() {
    setCands(0);
    candQueue = cands.map((c, i) => ({ at: now + 1.5 + i * 3.2, i }));
    if (!cands.length) return;
    flyTo(candView(cands[0], 0), 2.4);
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
    const s = steps[step];
    $('#stepnum').textContent = `${step + 1} / ${steps.length}`;
    $('#steptitle').textContent = s.title;
    $('#stepbody').textContent = s.body;
    [...dots.children].forEach((d, k) => d.setAttribute('aria-current', k === step ? 'step' : 'false'));
    $('#prev').disabled = step === 0; $('#next').disabled = step === steps.length - 1;
    $('#skip').hidden = step === steps.length - 1;
    $('#play').textContent = playing ? 'Pause' : 'Play tour';
    $('#play').hidden = step === steps.length - 1;
    s.enter();
    $('#candcard').hidden = true;
    kick();
  }
  $('#prev').onclick = () => { playing = false; go(step - 1); };
  $('#next').onclick = () => { playing = false; go(step + 1); };
  $('#skip').onclick = () => { playing = false; S.fade = 1; S.light = 1; go(steps.length - 1); $('#title').classList.add('small'); };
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
    card.innerHTML = candTip(c); card.hidden = false;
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
    if (t) { card.innerHTML = tractTip(t, M); card.hidden = false; } else card.hidden = true;
    if (t && fly) { playing = false; flyTo({ t: [t.cx, t.cy, 0.03], d: 0.85, yaw: cam.yaw, pitch: 0.75 }, 1.6); }
    kick();
  }

  // ---------------- controls
  const ptrs = new Map();
  let drag = null, interacted = false;
  const userTook = () => { if (playing) { playing = false; $('#play').textContent = 'Play tour'; } camAnim = null; interacted = true; };
  canvas.addEventListener('contextmenu', (e) => e.preventDefault());
  canvas.addEventListener('pointerdown', (e) => {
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
        cam.d = clamp(cam.d * d0 / Math.max(d1, 1), 0.12, 5);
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
    } else if (now - lastPickAt > 0.03) { lastPickAt = now; scene.requestPick(e.clientX, e.clientY, cam); kick(); }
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
    cam.d = clamp(cam.d * Math.exp(e.deltaY * (e.deltaMode ? 0.05 : 0.0012)), 0.12, 5); kick();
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
    if (k === 'Escape') { if (step < steps.length - 1) $('#skip').click(); else selectTract(null); return; }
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
      if (k === '+' || k === '=') cam.d = clamp(cam.d * Math.exp(-dt * 1.5), 0.12, 5);
      if (k === '-' || k === '_') cam.d = clamp(cam.d * Math.exp(dt * 1.5), 0.12, 5);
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
  $('#extrude').onclick = () => {
    const on = S.extrude < 0.5; S.extrude = on ? 1 : 0; scene.shadowDirty = true;
    $('#extrude').setAttribute('aria-pressed', String(on));
    $('#extrude').textContent = on ? 'Show columns' : 'Extrude tracts';
    if (S.rise < 0.5) tween('rise', 1, 2);
    kick();
  };
  $('#motion').onclick = () => {
    motion = !motion; $('#motion').setAttribute('aria-pressed', String(!motion));
    $('#motion').textContent = motion ? 'Pause motion' : 'Resume motion'; kick();
  };
  let motion = !reduced;
  if (reduced) { $('#motion').textContent = 'Resume motion'; $('#motion').setAttribute('aria-pressed', 'true'); }

  // ---------------- loop
  let now = performance.now() / 1000, last = now, anim = 0, raf = 0, effectT = 0;
  const perf = { frames: 0, t0: now, fps: 0, ms: 0, scaleLog: [] };
  window.__perf = perf;
  const fpsEl = params.has('fps') ? $('#fps') : null;
  if (fpsEl) fpsEl.hidden = false;
  let slow = 0, fast = 0;
  function kick() { if (!raf && !document.hidden) raf = requestAnimationFrame(frame); }
  document.addEventListener('visibilitychange', () => { if (document.hidden) { cancelAnimationFrame(raf); raf = 0; } else { last = performance.now() / 1000; kick(); } });
  addEventListener('resize', kick);

  function frame(ts) {
    raf = 0;
    now = ts / 1000;
    const dt = Math.min(0.1, now - last); last = now;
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
        q.done = true; tween('cand' + q.i, 1, 1.0);
        if (q.i > 0) flyTo(candView(cands[q.i], q.i), 2.2);
        showCand(q.i, false);
      }
    }
    if (candQueue.some((q) => !q.done)) busy = true;
    const effects = S.sonar > 0.01 || S.cand.some((v) => v > 0.01) || S.arcs > 0.01;
    if (motion && effects) { effectT += dt; busy = true; }

    // size (dynamic resolution)
    const cw = canvas.clientWidth, ch = canvas.clientHeight;
    const pr = scene.pixelRatio;
    const W = Math.max(1, Math.round(cw * pr)), H = Math.max(1, Math.round(ch * pr));
    if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
    scene.resize(Math.max(1, Math.round(W * scene.scale)), Math.max(1, Math.round(H * scene.scale)));
    cam.update(cw / ch);
    scene.render(cam, reduced && !motion ? 0 : effectT);
    placeLabels(cw, ch);

    // performance governor: keep ~60 fps by trading render resolution
    perf.frames++;
    const fdt = dt * 1000;
    perf.ms = perf.ms * 0.9 + fdt * 0.1;
    if (now - perf.t0 >= 1) { perf.fps = perf.frames / (now - perf.t0); perf.frames = 0; perf.t0 = now; if (fpsEl) fpsEl.textContent = `${perf.fps.toFixed(0)} fps · ${perf.ms.toFixed(1)} ms · ${(scene.scale * 100).toFixed(0)}% res`; }
    if (busy && !params.has('fixedres')) {
      if (perf.ms > 24) { if (++slow > 30) { scene.scale = Math.max(0.5, scene.scale * 0.85); slow = 0; } } else slow = 0;
      if (perf.ms < 17.5 && scene.scale < 1) { if (++fast > 120) { scene.scale = Math.min(1, scene.scale + 0.1); fast = 0; } } else fast = 0;
    }
    if (busy || scene.pick.fence) kick();
  }

  function placeLabels(w, h) {
    const vp = cam.vp;
    for (const { e, c } of cityEls) {
      const z = scene.groundZ(c.x, c.y) + 0.01;
      const p = project(vp, c.x, c.y, z, w, h);
      if (!p || S.light < 0.3) { e.style.opacity = 0; continue; }
      e.style.opacity = Math.min(1, (S.light - 0.3) * 2) * (S.rise > 0.5 ? 0.75 : 1);
      e.style.transform = `translate(${p[0].toFixed(1)}px,${p[1].toFixed(1)}px) translate(-50%,-140%)`;
    }
    for (const { e, c, i } of candEls) {
      const on = S.cand[i];
      const z = scene.groundZ(c.x, c.y) + 0.42 * on + 0.02;
      const p = project(vp, c.x, c.y, z, w, h);
      if (!p || on < 0.05) { e.style.opacity = 0; e.tabIndex = -1; e.style.pointerEvents = 'none'; continue; }
      e.style.opacity = Math.min(1, on * 1.5); e.tabIndex = 0; e.style.pointerEvents = '';
      e.style.transform = `translate(${p[0].toFixed(1)}px,${p[1].toFixed(1)}px) translate(-50%,-50%)`;
    }
  }

  // ---------------- intro (title sequence)
  let intro = !reduced && !params.has('explore');
  let introT0 = 0;
  function introFrame() {
    const k = (now - introT0) / 7.5;
    if (k >= 1) { intro = false; $('#title').classList.add('small'); go(0); return true; }
    const e = ease(clamp(k, 0, 1));
    S.light = clamp((now - introT0 - 0.4) / 2.6, 0, 1);
    S.fade = clamp((now - introT0) / 1.2, 0, 1);
    S.sunAz = lerp(205, 315, ease(clamp((now - introT0) / 6, 0, 1)));
    S.sunAlt = lerp(5, 32, ease(clamp((now - introT0) / 6, 0, 1)));
    scene.shadowDirty = true;
    cam.set(flight(V.intro0, V.hero, 1)(e));
    return true;
  }

  // ---------------- go
  $('#loader').classList.add('done');
  $('#story').hidden = false;
  $('#tools').hidden = false;
  $('#title').classList.add('show');
  if (intro) { S.light = 0; S.fade = 0; introT0 = performance.now() / 1000 + 0.1; cam.set(V.intro0); }
  else {
    $('#title').classList.add('small');
    cam.set(V.hero);
    if (params.has('explore') || reduced) go(params.has('explore') ? steps.length - 1 : 0);
  }
  kick();
  // after the opening, upgrade the elevation grid on capable desktops
  const upgrade = () => {
    if (scene.tier !== 'high' || navigator.connection?.saveData) return;
    scene.loadDem('data/dem1024.webp', 1024).then(kick).catch(() => {});
  };
  setTimeout(() => (window.requestIdleCallback || setTimeout)(upgrade), intro ? 8000 : 1500);

  // public hooks for the data table
  window.__focusTract = (t) => selectTract(t, true);
  window.__focusCand = (c) => { const i = cands.indexOf(c); if (i >= 0) { S.cand[i] = Math.max(S.cand[i], 1); showCand(i, true); kick(); } };
}

// ------------------------------------------------------------ chrome
function setupLegend(doc) {
  const L = $('#legend');
  const rows = [1, 2, 3, 4, 5].map((c) => `<li><i class="sw" style="background:${CLASS_COLORS[c]}"></i>${CLASS_LABELS[c]}</li>`).join('');
  L.innerHTML = `<h2>Miles to nearest grocery store</h2><ul class="classes">${rows}</ul>` +
    `<ul class="sym"><li><i class="col"></i>Column height: ${doc.meta.metric_label}</li>` +
    `<li><i class="dot"></i>Grocery store</li><li><i class="pinl">1</i>Candidate site (rank)</li>` +
    `<li><i class="ring"></i>1, 2, 5, 10 mi from a store</li></ul>`;
}

function setupTables(doc, scene) {
  const dlg = $('#tables');
  renderTables($('#tablehost'), doc, {
    onTract: (t) => { dlg.close(); window.__focusTract && window.__focusTract(t); },
    onCand: (c) => { dlg.close(); window.__focusCand && window.__focusCand(c); },
  });
  $('#opentables').onclick = () => dlg.showModal();
  $('#closetables').onclick = () => dlg.close();
}
