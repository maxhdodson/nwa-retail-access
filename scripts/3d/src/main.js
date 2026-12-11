// Embeddable 3D view: `const h = await mount(container, opts)`.
// Nothing runs on import: no DOM queries, no listeners, no fetches until mount().
// Contract with the page shell (docs/index.html):
//   opts: { view:{lat,lon,zoom}, selected, onSelect(sel), onStruggle(), reducedMotion, intro }
//   sel:  { type:'site', rank } | { type:'tract', geoid } | null
//   handle: select(sel), flyTo(sel, inset), setView(view), getView(), pause(), resume(), destroy(),
//           startTour(), setLens(lens, ranks) (tip and label text only), setPipeline([{id, lat, lon, kind, label}]), legendHTML (fires 'legendchange' on the container), helpItems
//   inset: {left, top, bottom} px of the container covered by the page's panel; targets are framed in the rest
//   mount() resolves after the first 3D frame; it rejects with Error('webgl') when there is no
//   usable WebGL2 (none, or a software renderer), so the shell can stay in 2D.
import { Scene } from './scene.js';
import { project } from './gl.js';
import { decodeScene, fetchBytes, fmt, CLASS_COLORS, SPEND_COLORS, REACH_COLORS } from './data.js';
import CSS from './ui.css';

const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const lerp = (a, b, t) => a + (b - a) * t;
const pause = () => new Promise((r) => (window.scheduler && scheduler.yield ? scheduler.yield().then(r) : setTimeout(r, 0)));
const asset = (p) => new URL(p, import.meta.url).href;

// ------------------------------------------------------------- camera
class Camera {
  constructor() { this.t = [0, 0.02, 0.03]; this.d = 2.7; this.yaw = 0.3; this.pitch = 0.9; this.fov = 34 * Math.PI / 180; this.vel = { yaw: 0, pitch: 0 }; }
  get() { return { t: [...this.t], d: this.d, yaw: this.yaw, pitch: this.pitch }; }
  set(v) { Object.assign(this, { t: [...v.t], d: v.d, yaw: v.yaw, pitch: v.pitch }); }
  update(aspect) {
    this.aspect = aspect;
    const cp = Math.cos(this.pitch);
    this.f = [Math.sin(this.yaw) * cp, Math.cos(this.yaw) * cp, -Math.sin(this.pitch)];   // forward
    const e = [this.t[0] - this.f[0] * this.d, this.t[1] - this.f[1] * this.d, this.t[2] - this.f[2] * this.d];
    const up = this.pitch > 1.5 ? [Math.sin(this.yaw), Math.cos(this.yaw), 0] : [0, 0, 1];
    const z = this.f.map((v) => -v);                         // camera axes (look-at)
    let x = [up[1] * z[2] - up[2] * z[1], up[2] * z[0] - up[0] * z[2], up[0] * z[1] - up[1] * z[0]];
    const xl = Math.hypot(...x); x = x.map((v) => v / xl);
    const y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]];
    this.axes = { x, y, z };
    const view = new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0,
      -(x[0] * e[0] + x[1] * e[1] + x[2] * e[2]), -(y[0] * e[0] + y[1] * e[1] + y[2] * e[2]), -(z[0] * e[0] + z[1] * e[1] + z[2] * e[2]), 1]);
    const near = Math.max(0.004, this.d * 0.05), far = this.d * 4 + 6;
    const ft = 1 / Math.tan(this.fov / 2), nf = 1 / (near - far);
    const proj = new Float32Array([ft / aspect, 0, 0, 0, 0, ft, 0, 0, 0, 0, (far + near) * nf, -1, 0, 0, 2 * far * near * nf, 0]);
    const vp = new Float32Array(16);
    for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) {
      let s = 0; for (let k = 0; k < 4; k++) s += proj[k * 4 + r] * view[c * 4 + k]; vp[c * 4 + r] = s;
    }
    this.vp = vp; this.eye = e;
    return this;
  }
  // world-space ray through a point on screen (u, v in 0..1, v down)
  ray(u, v) {
    const th = Math.tan(this.fov / 2), sx = (u * 2 - 1) * th * this.aspect, sy = (1 - v * 2) * th, { x, y, z } = this.axes;
    const d = [x[0] * sx + y[0] * sy - z[0], x[1] * sx + y[1] * sy - z[1], x[2] * sx + y[2] * sy - z[2]];
    const l = Math.hypot(...d);
    return { o: this.eye, d: d.map((c) => c / l) };
  }
}

// Fly between two views: eased, with a "lift" in the middle for long hops.
function flight(from, to) {
  let dy = to.yaw - from.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy));
  const hop = Math.hypot(to.t[0] - from.t[0], to.t[1] - from.t[1]);
  const lift = Math.max(0, hop * 0.9 - Math.abs(to.d - from.d) * 0.5);
  return (k) => {
    const e = ease(k);
    return { t: from.t.map((v, i) => lerp(v, to.t[i], e)), d: lerp(from.d, to.d, e) + Math.sin(Math.PI * e) * lift, yaw: from.yaw + dy * e, pitch: lerp(from.pitch, to.pitch, e) };
  };
}

const TEMPLATE = `
<canvas data-k="gl" tabindex="0"></canvas>
<div data-k="labels" aria-hidden="false"></div>
<div data-k="tools" role="toolbar" aria-label="3D view options">
  <button class="c t" data-k="reach" type="button" aria-pressed="false">Show community reach</button>
  <button class="c t" data-k="metric" type="button" aria-pressed="false">Show no-car households</button>
  <button class="c t" data-k="extrude" type="button" aria-pressed="false">Extrude tracts</button>
  <button class="c t" data-k="reset" type="button">Reset view</button>
  <button class="c t" data-k="keyb" type="button" aria-expanded="false"><span>Key</span><i class="n3d-keyico" aria-hidden="true"></i></button>
</div>
<button class="c" data-k="more" type="button" aria-expanded="false" aria-label="3D view options">⋯</button>
<button class="c" data-k="keyc" type="button" aria-expanded="false"><i class="n3d-keyico" aria-hidden="true"></i>Key</button>
<p data-k="lensnote" hidden>Map shows community reach</p>
<div data-k="hint" class="p" role="status" hidden></div>
<section data-k="story" class="p" hidden aria-live="polite" aria-label="Tour">
  <div class="n3d-row"><span data-k="stepnum"></span><div data-k="dots"></div><button class="x" data-k="storyx" type="button" aria-label="Close the tour">×</button></div>
  <h3 data-k="steptitle"></h3>
  <p data-k="stepbody"></p>
  <div class="n3d-row"><button class="c" data-k="prev" type="button">Back</button><button class="c pri" data-k="next" type="button">Next</button></div>
</section>
<section data-k="key" class="p" hidden aria-label="Key to the 3D view">
  <div class="n3d-row"><b>Key</b><button class="x" data-k="keyx" type="button" aria-label="Close the key">×</button></div>
  <div data-k="keybody"></div>
</section>
<div data-k="tip" class="p" hidden role="tooltip"></div>
<div data-k="perfout" class="p" hidden role="status"></div>
<div data-k="fps" hidden></div>`;

let styled = false;

// =================================================================== mount
export async function mount(container, opts = {}) {
  performance.mark('t:mount');
  const params = new URLSearchParams(location.search);
  const PERF = params.has('perf');
  const reduced = !!opts.reducedMotion || matchMedia('(prefers-reduced-motion: reduce)').matches;
  const coarse = matchMedia('(pointer: coarse)').matches;
  const small = () => container.clientWidth < 720;
  const onSelect = opts.onSelect || (() => {});
  const cleanups = [];
  const on = (t, ev, fn, o) => { t.addEventListener(ev, fn, o); cleanups.push(() => t.removeEventListener(ev, fn, o)); };

  if (!styled) { const st = document.createElement('style'); st.dataset.n3d = ''; st.textContent = CSS; document.head.appendChild(st); styled = true; }
  const root = document.createElement('div');
  root.className = 'n3d';
  root.innerHTML = TEMPLATE;
  container.appendChild(root);
  const $ = (s) => root.querySelector(`[data-k="${s}"]`);
  const canvas = $('gl');

  // Data and context in parallel. The scene file is already in the HTTP cache when the shell preloads it.
  const dataP = fetchBytes(asset('./data/scene.bin.gz'));
  let scene;
  try {
    scene = new Scene(canvas, null, { tier: params.get('tier') || (coarse || small() ? 'mid' : 'high'), force: params.has('3d') });
  } catch (e) {
    root.remove();
    throw new Error('webgl');
  }
  const doc = decodeScene(await dataP);
  performance.mark('t:decoded');
  scene.doc = doc;
  await pause();
  scene.build();
  performance.mark('t:scene');

  const cam = new Camera();
  const S = scene.state;
  scene.pixelRatio = Math.min(devicePixelRatio || 1, scene.tier === 'high' ? 2 : 1.5);
  const distP = scene.buildDistField();
  await scene.loadDem(asset('./data/dem512.webp'), 512);
  performance.mark('t:dem');
  await scene.ready();
  performance.mark('t:ready');
  scene.buildIdMap();
  performance.mark('t:idmap');
  distP.then(() => { performance.mark('t:dist'); kick(); });

  const cands = doc.candidates.slice(0, 10);
  const tracts = doc.tracts;
  const byId = new Map(tracts.map((t) => [t.id, t]));
  const byGeoid = new Map(tracts.map((t) => [String(t.geoid), t]));
  const byRank = new Map(cands.map((c, i) => [c.rank, i]));
  const M = doc.meta, H = M.headline || {};
  scene.setArcs(cands.flatMap((c, i) => (c.served || []).map((id) => ({ cand: i, x0: c.x, y0: c.y, x1: byId.get(id).cx, y1: byId.get(id).cy }))));
  const worst = [...tracts].sort((a, b) => (b.metric || 0) - (a.metric || 0))[0];
  scene.setStagger(worst.cx, worst.cy);

  // ---------------- geography <-> scene frame (same formulas as scripts/3d/common.py)
  const FR = M.frame;
  const toXY = (lon, lat) => [(lon - FR.lon0) * FR.kx / FR.half_side_m, (lat - FR.lat0) * FR.ky / FR.half_side_m];
  const toLL = (x, y) => [FR.lon0 + x * FR.half_side_m / FR.kx, FR.lat0 + y * FR.half_side_m / FR.ky];
  // Leaflet zoom -> camera distance: match the ground metres shown over the container's height
  const TOPPITCH = 0.96;
  const zoomToD = (zoom, lat) => {
    const mpp = 156543.03 * Math.cos(lat * Math.PI / 180) / Math.pow(2, zoom);
    return clamp((container.clientHeight * mpp / FR.half_side_m) / (2 * Math.tan(cam.fov / 2)), 0.12, 7);
  };
  const dToZoom = (d, lat) => Math.log2(156543.03 * Math.cos(lat * Math.PI / 180) * container.clientHeight / (d * 2 * Math.tan(cam.fov / 2) * FR.half_side_m));

  // ---------------- views
  const fit = () => Math.max(1, Math.pow(1.15 / (container.clientWidth / Math.max(1, container.clientHeight)), 0.85));
  const F = fit();
  const V = {
    hero: { t: [0.02, F > 1 ? -0.12 : -0.06, 0.0], d: 3.05 * F, yaw: F > 1 ? 0.12 : 0.42, pitch: F > 1 ? 0.95 : 0.78 },
    intro0: { t: [0.25, -0.55, 0.03], d: 0.42, yaw: -0.9, pitch: 0.16 },
    dist: { t: [0.0, F > 1 ? -0.1 : 0.05, 0.0], d: 2.55 * F, yaw: 0.12, pitch: 1.12 },
    need: { t: [worst.cx * 0.6, worst.cy * 0.6, 0.06], d: 1.75 * Math.sqrt(F), yaw: -0.5, pitch: 0.62 },
  };
  {
    const cx = cands.reduce((a, c) => a + c.x, 0) / Math.max(1, cands.length), cy = cands.reduce((a, c) => a + c.y, 0) / Math.max(1, cands.length);
    const spread = cands.reduce((a, c) => Math.max(a, Math.hypot(c.x - cx, c.y - cy)), 0.15);
    V.cands = { t: [cx, cy, 0.06], d: clamp(spread * 3.4, 0.9, 2.4) * Math.sqrt(F), yaw: 0.25, pitch: 0.78 };
  }
  const candView = (c) => ({ t: [c.x, c.y, 0.09], d: 1.15 * Math.sqrt(F), yaw: cam.yaw, pitch: 0.62 });   // pin head in the upper-middle
  const tractView = (t) => ({ t: [t.cx, t.cy, 0.03], d: 0.85, yaw: cam.yaw, pitch: 0.75 });
  let home = V.hero;
  if (opts.view && opts.view.lat != null) {
    const [x, y] = toXY(opts.view.lon, opts.view.lat);
    home = { t: [clamp(x, -1.1, 1.1), clamp(y, -1.1, 1.1), 0.02], d: zoomToD(opts.view.zoom ?? 10, opts.view.lat), yaw: 0, pitch: TOPPITCH };
  }

  const lc = (t) => String(t).replace(/^PLACEHOLDER: /, '').replace(/^\w/, (c) => c.toLowerCase());

  // ---------------- tweens + camera moves (every move ≤ 1.2 s; none under reduced motion)
  let now = performance.now() / 1000, last = now, raf = 0, paused = false, destroyed = false;
  // the time to start something from: the frame's time while the loop runs, else the real time
  const clock = () => (raf ? now : (now = performance.now() / 1000));
  const tweens = new Map();
  const getKey = (k) => (k.startsWith('cand') ? S.cand[+k.slice(4)] : /^arc\d/.test(k) ? S.arcOn[+k.slice(3)] : S[k]);
  const setKey = (k, v) => {
    if (k.startsWith('cand')) S.cand[+k.slice(4)] = v; else if (/^arc\d/.test(k)) S.arcOn[+k.slice(3)] = v; else S[k] = v;
    if (k === 'rise' || k === 'exag' || k === 'focus') scene.shadowDirty = true;
  };
  const tween = (key, to, dur = 1.2) => {
    if (reduced || dur <= 0) { setKey(key, to); tweens.delete(key); return; }
    tweens.set(key, { from: getKey(key), to, t0: clock(), dur: Math.min(dur, 1.2) });
  };
  let camAnim = null;
  const flyTo = (v, dur = 1.2) => {
    if (reduced || dur <= 0) { cam.set(v); camAnim = null; kick(); return; }
    camAnim = { f: flight(cam.get(), v), t0: clock(), dur: Math.min(dur, 1.2) };
    kick();
  };
  const setCands = (v, dur = 0.8) => { for (let i = 0; i < 10; i++) tween('cand' + i, v, dur); };
  // the resting state when no tour is running: distance colours, need columns, stores, every site lit
  function exploreState() {
    applyMetric(restMetric());
    tween('drape', 1); tween('sonar', 0); tween('rise', 1); tween('stores', 1); tween('roads', 0.6); tween('arcs', 1); tween('areas', 1); setCands(1);
  }

  // ---------------- framing in the part of the container the page's panel leaves free
  // the panel's cover while the tour runs: given by startTour(inset); else, on wide screens, the 360 px side panel
  let tourInset = null;
  const defaultInset = () => (container.clientWidth >= 1000 ? { left: 392, top: 0, bottom: 0 } : { left: 0, top: 0, bottom: 0 });
  const tv = (v) => withInset(v, tourInset);
  const aspect = () => container.clientWidth / Math.max(1, container.clientHeight);
  // shift a view so its target sits at the centre of the free area
  function withInset(v, ins) {
    if (!ins) return v;
    const Hc = container.clientHeight;
    const dx = ((ins.left || 0) - (ins.right || 0)) / 2, dy = ((ins.top || 0) - (ins.bottom || 0)) / 2;   // px the target moves on screen
    if (!dx && !dy) return v;
    const k = 2 * v.d * Math.tan(cam.fov / 2) / Hc;                                                     // world units per px at the target
    const rx = Math.cos(v.yaw), ry = -Math.sin(v.yaw), fx = Math.sin(v.yaw), fy = Math.cos(v.yaw), sp = Math.max(Math.sin(v.pitch), 0.3);
    // target moves right by dx: the camera looks further left; moves down by dy: the camera looks further ahead
    const t = [v.t[0] - rx * dx * k + fx * dy * k / sp, v.t[1] - ry * dx * k + fy * dy * k / sp, v.t[2]];
    return { ...v, t };
  }
  // zoom out from a view until every site's pin head is inside the free rectangle
  const STEM = 0.035;   // site stem, world units: about a typical column's height
  function fitSites(ins) {
    const W = container.clientWidth, Hc = container.clientHeight;
    const story = panels.story.hidden ? 0 : panels.story.offsetHeight;
    const peek = parseFloat(getComputedStyle(container).getPropertyValue('--peek')) || 0;
    const r = small()
      ? { l: 34, t: 74, r: W - 34, b: Hc - Math.max(story + peek + 30, (ins && ins.bottom || 0) + 30) }
      : { l: (ins && ins.left || 0) + 40, t: root.classList.contains('n3d-low') ? 118 : 70, r: W - (story ? panels.story.offsetWidth + 40 : 40), b: Hc - (ins && ins.bottom || 0) - 50 };
    const tmp = new Camera();
    let v = { ...V.cands, t: [...V.cands.t] };
    for (let n = 0; n < 40; n++) {
      // centre the sites' box in the free rectangle, then check all heads fit
      tmp.set(v); tmp.update(aspect());
      let minx = 1e9, maxx = -1e9, miny = 1e9, maxy = -1e9;
      for (const c of cands) {
        const z0 = scene.surfaceAt(c.tract || 0, c.x, c.y);
        const p = project(tmp.vp, c.x, c.y, z0, W, Hc), q = project(tmp.vp, c.x, c.y, z0 + STEM, W, Hc);
        if (!p || !q) { minx = -1e9; break; }
        const top = Math.min(q[1], p[1] - 40) - 28;   // the chip sits on the stem, at least ~40 px above the ring
        minx = Math.min(minx, p[0] - 16); maxx = Math.max(maxx, p[0] + 16); miny = Math.min(miny, top); maxy = Math.max(maxy, p[1] + 14);
      }
      if (minx > -1e8 && minx >= r.l && maxx <= r.r && miny >= r.t && maxy <= r.b) break;
      if (minx > -1e8) {   // move the box's centre toward the free area's centre, and zoom out a little
        const k = 2 * v.d * Math.tan(tmp.fov / 2) / Hc, sp = Math.max(Math.sin(v.pitch), 0.3);
        const dx = (r.l + r.r) / 2 - (minx + maxx) / 2, dy = (r.t + r.b) / 2 - (miny + maxy) / 2;
        const rx = Math.cos(v.yaw), ry = -Math.sin(v.yaw), fx = Math.sin(v.yaw), fy = Math.cos(v.yaw);
        v.t = [v.t[0] - rx * dx * k * 0.8 + fx * dy * k * 0.8 / sp, v.t[1] - ry * dx * k * 0.8 + fy * dy * k * 0.8 / sp, v.t[2]];
      }
      v.d = Math.min(7, v.d * 1.06);
    }
    return v;
  }

  // ---------------- selection (the shell shows the details card)
  let sel = null;
  function applySel(s) {
    sel = s || null;
    S.sel = -1;
    if (sel && sel.type === 'tract') { const t = byGeoid.get(String(sel.geoid)); S.sel = t ? t.id : -1; tween('focus', 0, 0.3); }
    else if (sel && sel.type === 'site') {
      const i = byRank.get(+sel.rank);
      // columns within about a mile of the selected site fade to a quarter (they could hide its ring);
      // all the others stay as they are. 250 ms; instant under reduced motion (tween)
      if (i != null) {
        S.cand[i] = Math.max(S.cand[i], 1);
        const c = cands[i], R = ((c.radius_mi || 1) + 0.25) * 1609.344 / 43500;   // miles to model units
        const near = new Set(tracts.filter((t) => Math.hypot(t.cx - c.x, t.cy - c.y) < R).map((t) => t.id));
        scene.setFocus(tracts.filter((t) => !near.has(t.id)).map((t) => t.id)); tween('focus', near.size ? 1 : 0, 0.25);
      }
    } else tween('focus', 0, 0.3);
    candEls.forEach(({ e, c }) => e.setAttribute('aria-pressed', String(!!(sel && sel.type === 'site' && +sel.rank === c.rank))));
    markPipe();
    const ri = sel && sel.type === 'site' ? byRank.get(+sel.rank) : null;
    S.ringSel = ri == null ? -1 : ri;
    if (ri != null) { S.ringGrow = 0; tween('ringGrow', 1, 0.35); }   // grows once on selection (instant under reduced motion)
    syncArcs();
    kick();
  }
  // arcs show for the selected or hovered site only; all sites only during the tour step that introduces them
  const ARCS = false;   // dropped with the business ranking: they drew tracts within 1 mile, which reads as reach
  let hoverSite = -1, tourArcs = false, candQueue = [];
  function syncArcs() {
    for (let i = 0; i < cands.length; i++) {
      const want = ARCS && (i === S.ringSel || i === hoverSite) || (ARCS && tourArcs && candQueue.some((q) => q.i === i && q.done)) ? 1 : 0;
      if (Math.abs(S.arcOn[i] - want) > 1e-3 && (!tweens.has('arc' + i) || tweens.get('arc' + i).to !== want)) tween('arc' + i, want, want ? 0.9 : 0.25);
    }
  }
  function setHoverSite(i) {
    if (i === hoverSite) return;
    hoverSite = i; S.ringHover = i; syncArcs(); kick();
  }
  function viewFor(s) {
    if (!s) return null;
    if (s.type === 'site') { const i = byRank.get(+s.rank); return i == null ? null : candView(cands[i]); }
    if (s.type === 'pipe') { const q = pipe.find((q) => q.x.id === s.id); return q ? tractView({ cx: q.px, cy: q.py }) : null; }
    const t = byGeoid.get(String(s.geoid)); return t ? tractView(t) : null;
  }
  const userSelect = (s) => { applySel(s); onSelect(s); };

  // ---------------- labels (HTML: crisp, no font tiles)
  const labelHost = $('labels');
  let areaNamesOn = false;   // the tour's answer step shows the area names at any size
  const areaEls = (M.areas || []).map((a) => { const e = document.createElement('div'); e.className = 'area'; e.textContent = a.short_name || a.name; labelHost.appendChild(e); return { e, a }; });
  const cityEls = doc.cities.map((c) => { const e = document.createElement('div'); e.className = 'city'; e.textContent = c.name; labelHost.appendChild(e); return { e, c }; });
  // pins show the site number, which is its rank by spending captured; tips and labels add its tier
  let lens = 'market', lensRanks = null;   // one ranking now: market by default; setLens is optional
  const siteLine = (c) => {
    return c.market && c.market.tier ? `Site ${c.rank} · Tier ${'ABCDEFG'[c.market.tier - 1]}` : `Proposed site ${c.rank}`;
  };
  function pinText(b, c) {
    b.textContent = c.rank;
    b.setAttribute('aria-label', `${siteLine(c)}: ${c.area}`);
  }
  const candEls = cands.map((c, i) => {
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'pin';
    pinText(b, c);
    b.onclick = () => { stopAuto(); userSelect({ type: 'site', rank: c.rank }); flyTo(candView(c)); if (camAnim) frameAfterFly = true; else frameSel(); };
    b.onpointerenter = () => setHoverSite(i); b.onpointerleave = () => setHoverSite(-1);
    b.onfocus = () => setHoverSite(i); b.onblur = () => setHoverSite(-1);
    const st = document.createElement('i'); st.className = 'stem'; st.setAttribute('aria-hidden', 'true');
    labelHost.appendChild(st); labelHost.appendChild(b);
    return { e: b, st, c, i };
  });
  // grocery pipeline (the page's layer, handed over with setPipeline while it is on): the 2D diamonds, on the surface
  const PIPE_KINDS = { approved: 'Approved', announced: 'Announced, no approval found', 'land-only': 'Land purchase, no announced plan', opened: 'Opened' };
  let pipe = [];
  function markPipe() { for (const q of pipe) q.e.setAttribute('aria-pressed', String(!!(sel && sel.type === 'pipe' && sel.id === q.x.id))); }
  function showTipAt(el, text) {
    if (coarse) return;
    tip.textContent = ''; const b = document.createElement('b'); b.textContent = text; tip.appendChild(b); tip.hidden = false;
    const r = root.getBoundingClientRect(), e = el.getBoundingClientRect();
    const x = Math.min(e.right - r.left + 8, r.width - tip.offsetWidth - 8), y = Math.min(e.bottom - r.top + 6, r.height - tip.offsetHeight - 8);
    tip.style.transform = `translate(${x}px,${y}px)`;
  }
  function setPipeline(items) {
    for (const q of pipe) q.e.remove();
    pipe = (Array.isArray(items) ? items : []).filter((x) => x && isFinite(x.lat) && isFinite(x.lon)).map((x) => {
      const [px, py] = toXY(+x.lon, +x.lat);
      const e = document.createElement('button');
      e.type = 'button'; e.className = 'pp s-' + (PIPE_KINDS[x.kind] ? x.kind : 'approved');
      e.setAttribute('aria-label', x.label || 'Grocery pipeline project');
      e.onclick = () => { stopAuto(); userSelect({ type: 'pipe', id: x.id }); };
      let rt = 0;
      e.onpointerenter = () => { clearTimeout(rt); if (coarse) return; rt = setTimeout(() => showTipAt(e, x.label || ''), 700); };
      e.onpointerleave = () => { clearTimeout(rt); tip.hidden = true; };
      labelHost.insertBefore(e, labelHost.firstChild);   // under the site chips
      return { e, x, px, py };
    });
    markPipe(); legendChanged(); kick();
  }

  // each site: a ring on the surface (drawn in GL), a short stem up from the ring's far edge, and the number chip on top.
  // The chip is placed along the stem's screen direction, at least MIN px past the ring, so it never covers the ring.
  function placeLabels(w, h) {
    const vp = cam.vp, lit = [], small = w < 640, MIN = small ? 16 : 20, CHIP = small ? 11 : 13;
    const k = scene.ringK, ex = cam.eye, GAP = 28, placed = [], stems = [];
    // the selected site keeps its chip at the foot of its stem; the others give way, in site order
    const order = S.ringSel >= 0 ? [candEls[S.ringSel], ...candEls.filter((q) => q.i !== S.ringSel)] : candEls;
    const areaBoxes = [];
    for (const { e, a } of areaEls) {
      if (S.areas < 0.05) { e.style.opacity = 0; continue; }
      let best = null, x0 = 1e9, x1 = -1e9;
      for (let q = 0; q < a.ring.length; q += 2) {
        const x = a.ring[q], y = a.ring[q + 1], p = project(vp, x, y, scene.groundZ(x, y), w, h);
        if (!p) continue;
        x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]);
        if (!best || p[1] > best[1]) best = p;
      }
      if (!best || (x1 - x0 < 120 && !areaNamesOn)) { e.style.opacity = 0; continue; }
      const hw = (e._w || (e._w = e.offsetWidth)) / 2 + 6, lh = e._h || (e._h = e.offsetHeight);
      const ax = clamp(best[0], hw, w - hw), ay = best[1] + 4;
      e.style.opacity = S.areas;
      e.style.transform = `translate(${ax.toFixed(1)}px,${ay.toFixed(1)}px) translate(-50%,0)`;
      areaBoxes.push([ax - hw, ay, ax + hw, ay + lh]);
    }
    // a chip centre this close to an area name would cover it
    const onName = (x, y) => areaBoxes.some((b) => x > b[0] - 13 && x < b[2] + 13 && y > b[1] - 13 && y < b[3] + 13);
    for (const { e, st, c, i } of order) {
      const o = S.cand[i];
      const z0 = scene.surfaceAt(c.tract || 0, c.x, c.y);
      const p0 = project(vp, c.x, c.y, z0, w, h), pt = project(vp, c.x, c.y, z0 + STEM, w, h);
      if (!p0 || !pt || o < 0.05) { e.style.opacity = 0; st.style.opacity = 0; e.tabIndex = -1; e.style.pointerEvents = 'none'; continue; }
      // ring's far edge on screen (it is a flat disc: its top on screen is the point farthest from the camera)
      const sc = S.ringSel === i ? 1 + 0.3 * S.ringGrow : S.ringHover === i ? 1.12 : 1;
      const R = k * Math.hypot(ex[0] - c.x, ex[1] - c.y, ex[2] - z0) * 9.2 * sc;
      const ax = c.x - ex[0], ay = c.y - ex[1], al = Math.hypot(ax, ay) || 1;
      const pf = project(vp, c.x + ax / al * R, c.y + ay / al * R, z0, w, h) || p0;
      let dx = pt[0] - p0[0], dy = pt[1] - p0[1], L = Math.hypot(dx, dy);
      if (L < 2 || dy > 0) { dx = 0; dy = -1; L = 0; } else { dx /= L; dy /= L; }   // looking straight down: the stem points up the screen
      const edge = Math.max(0, (pf[0] - p0[0]) * dx + (pf[1] - p0[1]) * dy) + 1;
      let top = Math.max(L, edge + MIN);
      const me = S.ringSel === i ? 6 : 0;   // the selected chip wears a 5 px ring: keep the others clear of it
      const clash = (t) => placed.some((q) => Math.hypot(q[0] - (p0[0] + dx * (t + CHIP)), q[1] - (p0[1] + dy * (t + CHIP))) < GAP + me + q[2]);
      const blocked = (t) => clash(t) || onName(p0[0] + dx * (t + CHIP), p0[1] + dy * (t + CHIP));
      for (let n = 0; n < 40 && blocked(top); n++) top += 4;   // climb the stem, up to 160 px, off other chips and area names
      const sx = p0[0] + dx * edge, sy = p0[1] + dy * edge, cx = p0[0] + dx * (top + CHIP), cy = p0[1] + dy * (top + CHIP);
      placed.push([cx, cy, me]); stems.push([sx, sy, cx, cy]);
      const a = Math.min(1, o * 1.5);
      e.style.opacity = a; e.tabIndex = 0; e.style.pointerEvents = ''; lit.push([cx, cy]);
      e.style.transform = `translate(${cx.toFixed(1)}px,${cy.toFixed(1)}px) translate(-50%,-50%)`;
      st.style.opacity = a;
      st.style.height = (top - edge).toFixed(1) + 'px';
      st.style.transform = `translate(${sx.toFixed(1)}px,${sy.toFixed(1)}px) rotate(${(Math.atan2(-dx, dy) * 180 / Math.PI).toFixed(1)}deg)`;
    }
    for (const { e, px, py } of pipe) {
      const p = project(vp, px, py, scene.groundZ(px, py), w, h);
      if (!p || p[0] < -20 || p[0] > w + 20 || p[1] < -20 || p[1] > h + 20) { e.style.opacity = 0; e.style.pointerEvents = 'none'; e.tabIndex = -1; continue; }
      e.style.opacity = 1; e.style.pointerEvents = ''; e.tabIndex = 0;
      e.style.transform = `translate(${p[0].toFixed(1)}px,${p[1].toFixed(1)}px) translate(-50%,-50%)`;
    }
    for (const { e, c } of cityEls) {
      const p = project(vp, c.x, c.y, scene.groundZ(c.x, c.y) + 0.01, w, h);
      if (!p) { e.style.opacity = 0; continue; }
      const hw = (e._w || (e._w = e.offsetWidth)) / 2 + 6;
      const x = clamp(p[0], hw, w - hw), y = p[1] - 15;
      // a lit pin, or a site's stem, crosses it
      const ly = p[1] - 0.9 * 22, cross = (q) => { const t = (ly - q[1]) / ((q[3] - q[1]) || 1e-6); return t >= 0 && t <= 1 && Math.abs(q[0] + (q[2] - q[0]) * t - x) < hw; };
      if (lit.some((q) => Math.abs(q[0] - x) < hw + 12 && Math.abs(q[1] - y) < 24) || stems.some(cross) || areaBoxes.some((b) => x + hw > b[0] && x - hw < b[2] && p[1] > b[1] - 6 && p[1] - 24 < b[3])) { e.style.opacity = 0; continue; }
      e.style.opacity = S.rise > 0.5 ? 0.8 : 1;
      e.style.transform = `translate(${x.toFixed(1)}px,${p[1].toFixed(1)}px) translate(-50%,-140%)`;
    }
  }

  // ---------------- panels: only one open at a time (tour, options menu, hint)
  const panels = { story: $('story'), tools: $('tools'), hint: $('hint'), key: $('key') };
  function closePanels(except) {
    if (except !== 'story' && !panels.story.hidden) closeTour();
    if (except !== 'key' && !panels.key.hidden) closeKey();
    if (except !== 'tools') { root.classList.remove('menu-open'); $('more').setAttribute('aria-expanded', 'false'); }
    if (except !== 'hint') panels.hint.hidden = true;
  }

  // ---------------- controls help: short lines the page lists in its own "?" popover
  const helpItems = coarse
    ? ['Drag to rotate and tilt', 'Two fingers to pan and turn; pinch to zoom', 'Tap a tract or a numbered site for its details', `"⋯" has ${M.spend_labels ? 'Show community reach, ' : ''}Show no-car households, Extrude tracts and Reset view`]
    : ['Drag to rotate and tilt', 'Shift + drag or right-drag to pan (the ground follows the pointer)', 'Scroll or pinch to zoom toward the pointer', 'Click a tract or a numbered site for its details',
      'With the map focused: arrows rotate and tilt, W A S D pan, + and − zoom, R resets the view'];
  if (M.spend_labels) helpItems.push('Tract colors show food-at-home spending per square mile, as in 2D; Show community reach switches them to miles to the nearest grocery store, in grey');
  if (M.metric3_label) helpItems.push(`Columns show ${lc(M.metric3_label)}`);
  if (M.metric2_label) helpItems.push(`Show no-car households switches the columns to ${lc(M.metric2_label)} and back`);
  helpItems.push('Extrude tracts raises whole tracts instead of columns');

  // first visit: one compact hint, 4 s, never stacked over another panel
  let hintTimer = 0;
  const showHint = () => { try {
    if (!localStorage.getItem('n3d-hint') && panels.story.hidden) {
      localStorage.setItem('n3d-hint', '1');
      panels.hint.textContent = coarse ? 'Drag to rotate · Pinch to zoom' : 'Drag to rotate · Scroll to zoom · ? for help';
      panels.hint.hidden = false;
      hintTimer = setTimeout(() => { panels.hint.hidden = true; }, 4000);
    }
  } catch (e) { /* storage blocked: no hint */ } };

  // ---------------- 3D options (a pill row; a "⋯" menu on phones)
  let metric = 1, nocar = false;
  const baseMetric = () => (lens === 'market' && M.metric3_label ? 3 : 1);
  function applyMetric(m) { if (m === metric) return; metric = m; scene.setMetric(m, S.extrude > 0.5); scene.setStagger(worst.cx, worst.cy); kick(); }
  const restMetric = () => (nocar ? 2 : baseMetric());
  const SPEND = !!M.spend_labels;
  let reach = false;
  const rb = $('reach');
  if (!SPEND) rb.hidden = true;
  rb.onclick = () => {
    reach = !reach; scene.setColorMode(reach ? 'reach' : 'spend');
    rb.setAttribute('aria-pressed', String(reach)); rb.textContent = reach ? 'Showing community reach' : 'Show community reach';
    legendChanged(); kick();
  };
  const spendRamp = () => '<b>Food-at-home spending per sq mi, a year (estimate)</b>' + SPEND_COLORS.map((c, k) => `<div><i class="sw" style="background:${c}"></i>${M.spend_labels[k]}</div>`).join('');
  const reachRamp = (b) => `<b>${b}</b>` + [1, 2, 3, 4, 5].map((c) => `<div><i class="sw" style="background:${REACH_COLORS[c]}"></i>${M.class_labels[c]}</div>`).join('');
  const mb = $('metric');
  if (!M.metric2_label) mb.hidden = true;
  // the page shows the spending-per-sq-mi ramp; these are the 3D-only rows under it (the on-canvas Key adds the ramp)
  // what the picture shows, per lens; with the market height the note is redundant and stays hidden, but its text
  // (also read by page-text tools) must still agree with the Key
  const lensNote = () => (lens !== 'market' ? 'Heights and colors show community reach.'
    : M.metric3_label ? (SPEND ? 'Heights and colors show residents’ food-at-home spending.' : 'Heights show residents’ food-at-home spending; colors show community reach.')
      : 'In 3D, colors and heights show community reach. Market figures are in each site’s tip and card.');
  const needNote = () => lens === 'market' && !M.metric3_label;   // only without the market height
  // the page shows the spending ramp; with Show community reach on, the grey miles ramp is added here
  const legendHTML = (ramp = true) => (needNote() ? `<div class="n3d-lensrow">${lensNote()}</div>` : '') +
    (ramp && SPEND && reach ? reachRamp('Tract colors now: miles to nearest grocery store (community reach)') : '') +
    `<div class="muted">${SPEND ? 'Colors' : 'Distance colors'} are shown lighter while columns are up</div>` +
    `<div><i class="n3d-ring"></i>${M.recommended ? 'Proposed site, numbered in pick order (1 = recommended next store)' : 'Proposed site, numbered by spending captured (1 = most)'}</div>` +
    ((M.areas || []).length ? `<div><i class="n3d-area"></i>Opportunity area: sites in the same area are alternative locations, not separate stores</div>` : '') +
    (cands[0] && cands[0].radius_mi ? `<div><i class="n3d-reach"></i>${+cands[0].radius_mi} mile (USDA cutoff in town)</div>` : '') +
    (ARCS ? `<div><i class="n3d-arc"></i>Neighborhoods this site would bring within a mile (selected or hovered site)</div>` : '') +
    `<div><i class="n3d-road"></i>Interstates and US and state highways</div>` +
    `<div><i class="n3d-county"></i>County line</div>` +
    `<div><i class="n3d-relief"></i>Terrain relief exaggerated ${+scene.E.toFixed(1)}×</div>` +
    (metric === 3 ? `<div><i class="n3d-col"></i>${S.extrude > 0.5 && M.metric3d_label ? 'Tract height: ' + M.metric3d_label : 'Column height: ' + M.metric3_label}</div>`
      : metric === 1
      ? `<div><i class="n3d-col"></i>Column height: ${M.metric_label}</div>` + (tracts.some((t) => t.la_uncert) ? '<div><i class="n3d-col n3d-hatch"></i>Hatched: uncertain (survey margin of error)</div>' : '')
      : `<div><i class="n3d-col"></i>Column height: ${M.metric2_label}. Navy: USDA vehicle flag</div>` + (H.veh_flag_units_uncertain ? '<div><i class="n3d-col n3d-hatch"></i>Hatched: uncertain (survey margin of error)</div>' : '') + '<div><i class="n3d-col n3d-grey"></i>Light grey: no vehicle flag</div>');
  // the on-canvas Key: the active tract-colour ramp (spending, or grey miles with community reach) plus the rows above
  const keyHTML = () => (!SPEND ? '<b>Miles to nearest grocery store</b>' + [1, 2, 3, 4, 5].map((c) => `<div><i class="sw" style="background:${CLASS_COLORS[c]}"></i>${M.class_labels[c]}</div>`).join('')
    : reach ? reachRamp('Miles to nearest grocery store (community reach)') : spendRamp()) + legendHTML(false) +
    `<div><i class="n3d-store"></i>Grocery store</div>` +
    (pipe.length ? '<b>Grocery pipeline, since 2024</b>' + Object.keys(PIPE_KINDS).filter((k) => pipe.some((q) => q.e.classList.contains('s-' + k)))
      .map((k) => `<div><i class="n3d-pp s-${k}"></i>${PIPE_KINDS[k]}</div>`).join('') : '');
  function syncLensNote() { const n = $('lensnote'); n.hidden = !needNote(); n.textContent = needNote() ? 'Map shows community reach' : lensNote(); n.title = lensNote(); }
  syncLensNote();
  function legendChanged() {
    handle.legendHTML = legendHTML();
    if (!panels.key.hidden) $('keybody').innerHTML = keyHTML();
    container.dispatchEvent(new CustomEvent('legendchange'));
  }
  mb.onclick = () => {
    nocar = !nocar; applyMetric(restMetric());
    mb.setAttribute('aria-pressed', String(nocar)); mb.textContent = nocar ? 'Showing no-car households' : 'Show no-car households';   // a toggle: the label stays, the pressed state (✓ in the phone menu) shows it
    legendChanged();
    if (S.rise < 0.5) tween('rise', 1);
    kick();
  };
  $('extrude').onclick = () => {
    const o = S.extrude < 0.5; S.extrude = o ? 1 : 0; scene.shadowDirty = true;
    $('extrude').setAttribute('aria-pressed', String(o));
    if (metric === 3) { scene.setMetric(3, o); legendChanged(); }   // whole tracts: spending per square mile
    if (S.rise < 0.5) tween('rise', 1);
    kick();
  };
  function openKey() {
    closePanels('key');
    $('keybody').innerHTML = keyHTML();
    panels.key.hidden = false; keyBtns.forEach((b) => b.setAttribute('aria-expanded', 'true'));
    $('keyx').focus({ preventScroll: true });
  }
  // Key: a chip in the canvas's bottom-left corner on desktop (opens upward); an item in the ⋯ list on phones
  const keyBtns = [$('keyc'), $('keyb')];
  function closeKey() { panels.key.hidden = true; keyBtns.forEach((b) => b.setAttribute('aria-expanded', 'false')); }
  const keyHome = () => (small() ? $('more') : $('keyc'));
  keyBtns.forEach((b) => { b.onclick = () => (panels.key.hidden ? openKey() : (closeKey(), keyHome().focus({ preventScroll: true }))); });
  $('keyx').onclick = () => { closeKey(); keyHome().focus({ preventScroll: true }); };
  on(panels.key, 'keydown', (e) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); closeKey(); keyHome().focus({ preventScroll: true }); } });
  $('more').onclick = () => { const o = !root.classList.contains('menu-open'); closePanels(o ? 'tools' : undefined); root.classList.toggle('menu-open', o); $('more').setAttribute('aria-expanded', String(o)); };
  on(panels.tools, 'click', (e) => { const b = e.target.closest('button'); if (b && small()) closePanels(b === $('keyb') ? 'key' : undefined); });
  $('reset').onclick = () => { stopAuto(); userSelect(null); flyTo(home); };

  // ---------------- tour (optional, behind the Tour button)
  const br = (M.breaks || []).join(', ');
  const pct = (v) => (v * 100).toFixed(1) + '%';
  const top = [...cands].sort((a, b) => a.rank - b.rank);
  // one ranking: the 10 sites are those with the most spending captured in the model,
  // numbered 1-10 by it; community reach is one line. Every figure comes from summary.json's market block via the scene.
  // Wording: "spending captured" only; no "best", no sales, revenue or profit; tiers, and ranges are per site, never totals.
  const MK = M.market || null;
  const mkt = cands.filter((c) => c.market).sort((a, b) => a.market.rank - b.market.rank);
  const usd = (v) => (v >= 1e9 ? (v / 1e9).toFixed(1) + ' billion' : Math.round(v / 1e6) + ' million');
  const range = (lo, hi) => { const a = usd(lo).split(' '), b = usd(hi).split(' '); return a[1] === b[1] ? `$${a[0]}–${b[0]} ${b[1]}` : `$${a.join(' ')}–${b.join(' ')}`; };
  const list = (xs) => (xs.length < 2 ? xs.join('') : xs.slice(0, -1).join(', ') + ' and ' + xs[xs.length - 1]);
  const pct0 = (v) => pct(v).replace('.0%', '%');
  const pr = (a, b) => { const x = Math.round(a * 100), y = Math.round(b * 100); return x === y ? `${x}%` : `${x}–${y}%`; };
  // "1–7" for a run of site numbers, else "1, 3 and 5"
  const nums = (xs) => { const r = xs.map((c) => c.rank).sort((a, b) => a - b); return r.length > 2 && r[r.length - 1] - r[0] === r.length - 1 ? `${r[0]}–${r[r.length - 1]}` : list(r); };
  const TIER = 'ABCDEFG';
  const tierGroups = [...new Set(mkt.map((c) => c.market.tier))].sort().map((t) => mkt.filter((c) => c.market.tier === t));
  // two significant figures, like the page: $163.9M -> $160 million
  const sig2 = (v) => { const p = Math.pow(10, Math.floor(Math.log10(v)) - 1); return Math.round(v / p) * p; };
  const range2 = (lo, hi) => range(sig2(lo), sig2(hi));

  const gr = MK && MK.growth && MK.growth['Both counties'];
  const grC = MK && MK.growth ? ['Benton', 'Washington'].filter((k) => MK.growth[k]).map((k) => `${k} ${pct0(MK.growth[k].growth_pct)}`) : [];
  const draw = mkt.filter((c) => c.market.draw_share);
  const drawP = draw.length && draw.every((c) => c.market.draw_parent === draw[0].market.draw_parent) ? draw[0].market.draw_parent : null;
  const drawLo = drawP ? Math.min(...draw.map((c) => c.market.draw_share[0])) : 0, drawHi = drawP ? Math.max(...draw.map((c) => c.market.draw_share[1])) : 0;
  const own = drawP ? mkt.filter((c) => c.market.own) : [];
  const ownLo = own.length ? Math.min(...own.map((c) => c.market.own[0])) : 0, ownHi = own.length ? Math.max(...own.map((c) => c.market.own[1])) : 0;
  const parents = MK && MK.parents ? Object.values(MK.parents).reduce((a, b) => a + b, 0) : 0;
  // editor pass: market -> where the spending is -> competition -> the answer (opportunity areas and #1) -> your turn.
  // Sites are numbered in pick order (#1 = the recommended next store). Community reach stays in the Key.
  // robustness, as the analysis words it: Tier A sites are picked under both distance-decay assumptions
  const tierAText = tierGroups.length > 1 ? `Sites ${nums(tierGroups[0])} are picked under both model settings.` : '';
  const REC = M.recommended || null;
  const AREAS = M.areas || [];
  const recC = REC ? cands.find((c) => c.rank === REC.rank) : null;
  const steps = [
    { title: 'A fast-growing grocery market',
      body: `Benton and Washington counties in Northwest Arkansas, on Ozark terrain.${gr ? ` The two counties grew ${pct0(gr.growth_pct)} from 2020 to July 2025: ${fmt.int(gr.growth)} more people (Census estimates; ${grC.join(', ')}).` : ''}`,
      enter() { flyTo(tv(V.hero)); tween('drape', 0); tween('sonar', 0); tween('rise', 0); tween('stores', 0); tween('roads', 1); setCands(0); tween('arcs', 0); tween('areas', 0); }, dur: 8 },
    { title: 'Where the spending is',
      body: `Columns: each tract's residents' food-at-home spending a year (estimate). Colors: the same per square mile, as in the Key.${MK && MK.region_spend && MK.region_spend[0] ? ` In all, residents spend an estimated ${range(MK.region_spend[0], MK.region_spend[1])} a year on groceries for home.` : ''}`,
      enter() { if (M.metric3_label) applyMetric(3); flyTo(tv(V.hero)); tween('drape', 1); tween('sonar', 0); tween('rise', M.metric3_label ? 1 : 0); tween('stores', 0); tween('roads', 0.6); tween('arcs', 0); setCands(0); tween('areas', 0); },
      dur: 10 },
    { title: 'Competition',
      body: `Black dots: the ${H.full_grocery_stores ? H.full_grocery_stores + ' ' : ''}full grocery stores in and near the two counties. Most of a new store's spending captured would come from their shoppers${drawP ? `: ${pr(drawLo, drawHi)} from ${drawP} stores` : ''}.${own.length ? ` If ${drawP} built a site, ${pr(ownLo, ownHi)} would come from its own stores (model estimate).` : ''}`,
      enter() { flyTo(tv(V.dist)); tween('drape', 0.5); tween('sonar', 0); tween('stores', 1); tween('rise', 0); setCands(1); tween('arcs', 0); tween('roads', 0.6); tween('areas', 0); }, dur: 11 },
    { title: 'The answer',
      body: recC ? `Site 1 in ${REC.place || recC.area} is the recommended next store: ${REC.alone_text} if built next (estimate).${AREAS.length ? ` Dashed outlines: the ${AREAS.length} opportunity areas; sites in the same area are alternative locations, not separate stores.` : ''}${tierAText ? ' ' + tierAText : ''}`
        : 'Proposed sites appear here once the analysis has ranked them.',
      enter() { applyMetric(M.metric3_label ? 3 : 1); tween('drape', 1); tween('sonar', 0); tween('rise', 0); tween('stores', 1); tween('arcs', 0); tween('roads', 0.5); tween('areas', 1, 0.8); areaNamesOn = true; setCands(0); candQueue = cands.map((c, i) => ({ at: now + 1.0 + i * 1.2, i })); flyTo(fitSites(tourInset)); },
      dur: 3 + cands.length * 1.2 },
    { title: 'Your turn',
      get body() { return `${coarse ? 'Drag to rotate, two fingers to pan, pinch to zoom.' : 'Drag to rotate, Shift + drag to pan, scroll to zoom.'} Tap a tract or a numbered site and its details open in the panel. ${root.clientWidth < 640 ? 'The Key, under the ⋯ menu,' : 'The ? button'} lists every control and what the colors, heights and yellow pins mean.`; },
      enter() { exploreState(); candQueue = []; }, dur: 0 },
  ];
  let step = -1, playing = false, stepT0 = 0, tourTimer = 0;
  const dots = $('dots');
  steps.forEach((s, i) => {
    const b = document.createElement('button');
    b.type = 'button'; b.setAttribute('aria-label', `Step ${i + 1}: ${s.title}`);
    b.onclick = () => { playing = false; go(i); };
    dots.appendChild(b);
  });
  function go(i) {
    step = clamp(i, 0, steps.length - 1); stepT0 = clock();
    tween('focus', 0, 0.6);
    tourArcs = false; candQueue = []; areaNamesOn = false;   // a step that lights sites in turn never leaks into the next
    const s = steps[step];
    $('stepnum').textContent = `${step + 1} / ${steps.length}`;
    $('steptitle').textContent = s.title;
    $('stepbody').textContent = s.body; $('stepbody').scrollTop = 0;
    [...dots.children].forEach((d, k) => d.setAttribute('aria-current', k === step ? 'step' : 'false'));
    $('prev').disabled = step === 0;
    $('next').textContent = step === steps.length - 1 ? 'Done' : 'Next';
    s.enter();
    syncArcs();
    clearTimeout(tourTimer);
    if (playing && s.dur) tourTimer = setTimeout(kick, s.dur * 1000 + 30);   // autoplay: wake the loop at the step's end
    kick();
  }
  function openTour() {
    closePanels('story');
    panels.story.hidden = false;
    playing = !reduced; go(0);
  }
  function closeTour() {
    areaNamesOn = false;
    if (panels.story.hidden) return;
    panels.story.hidden = true; playing = false; clearTimeout(tourTimer);
    for (const q of candQueue) if (!q.done) q.done = true;
    candQueue = []; tourArcs = false; exploreState(); syncArcs(); kick();
  }
  $('storyx').onclick = closeTour;
  $('prev').onclick = () => { playing = false; go(step - 1); };
  $('next').onclick = () => { playing = false; if (step === steps.length - 1) closeTour(); else go(step + 1); };
  {
    let y0 = null;   // swipe the card down to close it
    on(panels.story, 'pointerdown', (e) => { if (!e.target.closest('button')) y0 = e.clientY; });
    on(panels.story, 'pointerup', (e) => { if (y0 !== null && e.clientY - y0 > 40) closeTour(); y0 = null; });
    on(panels.story, 'pointercancel', () => { y0 = null; });
  }

  // Any touch or click on the map stops everything automatic, for good.
  let intro = false;
  function stopAuto() {
    if (intro) { intro = false; S.fade = 1; }
    playing = false; camAnim = null; frameAfterFly = false; stopFraming();
    for (const q of candQueue) if (!q.done) { q.done = true; tween('cand' + q.i, 1, 0.3); }
    syncArcs();
    if (meter && meter.start && !meter.done) meter.interrupted = true;
    if (!panels.hint.hidden) panels.hint.hidden = true;
    if (small()) closePanels();
  }

  // ---------------- pointer: grab-style pan, orbit, pinch, zoom toward the pointer
  const tip = $('tip');
  let pointer = null, lastPickAt = 0, pendingClick = null;
  const fineHover = matchMedia('(hover: hover) and (pointer: fine)').matches, REST = 700;
  let restTimer = 0, restId = -1;
  const cancelRest = () => { clearTimeout(restTimer); restTimer = 0; restId = -1; tip.hidden = true; };
  const placeTip = () => {
    const r = root.getBoundingClientRect();
    const x = Math.min(pointer.x - r.left + 14, r.width - tip.offsetWidth - 8), y = Math.min(pointer.y - r.top + 14, r.height - tip.offsetHeight - 8);
    tip.style.transform = `translate(${x}px,${y}px)`;
  };
  const m1 = (v) => (v / 1e6).toFixed(1);
  const tractTip = (t) => `<b>Tract ${t.name}</b>` + (reach && t.dist_mi != null ? `${fmt.mi(t.dist_mi)} to the nearest grocery store<br>` : t.fl != null ? `Spending $${m1(t.fl)}–${m1(t.fh)}M a year (est.)<br>` : '') + '<span class="muted">Click for details</span>';
  const rect = () => canvas.getBoundingClientRect();
  // the point on the terrain under a screen position (ray march, refined), or on the plane z = zf
  function groundAt(cx, cy, zf) {
    const r = rect(), { o, d } = cam.ray((cx - r.left) / r.width, (cy - r.top) / r.height);
    if (zf != null) { if (d[2] > -1e-4) return null; const s = (zf - o[2]) / d[2]; return [o[0] + d[0] * s, o[1] + d[1] * s, zf]; }
    if (d[2] > -1e-4) return null;
    // march the ray from the top of the relief down to the slab floor, then bisect the first crossing
    const g = (s) => { const x = o[0] + d[0] * s, y = o[1] + d[1] * s; return o[2] + d[2] * s - (Math.abs(x) <= 1 && Math.abs(y) <= 1 ? scene.groundZ(x, y) : 0); };
    let s0 = Math.max(0, (0.12 - o[2]) / d[2]);
    const s1 = (-0.05 - o[2]) / d[2];
    if (s1 <= s0) return null;
    const n = 48, ds = (s1 - s0) / n;
    let hit = -1;
    for (let k = 1; k <= n; k++) { if (g(s0 + ds * k) <= 0) { hit = s0 + ds * k; s0 = hit - ds; break; } }
    if (hit < 0) return null;
    let lo = s0, hi = hit;
    for (let k = 0; k < 10; k++) { const m = (lo + hi) / 2; if (g(m) > 0) lo = m; else hi = m; }
    const x = o[0] + d[0] * hi, y = o[1] + d[1] * hi;
    return [x, y, o[2] + d[2] * hi];
  }
  // keep the world point `a` under screen point (cx, cy)
  // phones: a selected site or project that lands under the page's bottom sheet (or the top controls) slides into the free band
  // the page may still be raising its sheet (it opens the card on selection): check again as it settles, for 1.5 s
  let frameTimers = [], frameUntil = 0;
  function frameSel() {
    frameNow();
    if (!small()) return;
    frameTimers.forEach(clearTimeout);
    frameTimers = [300, 700, 1500].map((ms) => setTimeout(() => { if (!camAnim && !drag) frameNow(); }, ms));
    frameUntil = performance.now() + 1500;
  }
  function stopFraming() { frameTimers.forEach(clearTimeout); frameTimers = []; frameUntil = 0; }
  on(document, 'transitionend', () => { if (performance.now() < frameUntil && !camAnim && !drag) frameNow(); });
  cleanups.push(stopFraming);
  function frameNow() {
    if (!sel || !small() || sel.type === 'tract') return;
    let x, y, z;
    if (sel.type === 'site') { const i = byRank.get(+sel.rank); if (i == null) return; const c = cands[i]; x = c.x; y = c.y; z = scene.surfaceAt(c.tract || 0, x, y); }
    else { const q = pipe.find((q) => q.x.id === sel.id); if (!q) return; x = q.px; y = q.py; z = scene.groundZ(x, y); }
    const W = canvas.clientWidth, Hc = canvas.clientHeight;
    const top = 120, bottom = freeBottom() - 40;   // the ring with its chip (~60 px above it) stays clear of both
    cam.update(W / Math.max(1, Hc));
    const p = project(cam.vp, x, y, z, W, Hc);
    if (p && p[1] >= top && p[1] <= bottom && p[0] > 20 && p[0] < W - 20) return;
    if (bottom - top < 60) return;   // sheet raised: no room to show it
    keepUnder([x, y, z], W / 2, (top + bottom) / 2);
    kick();
  }
  // lowest point of the canvas not covered by the page (its bottom sheet can be raised past --peek): probe up the middle
  function freeBottom() {
    const r = canvas.getBoundingClientRect(), x = r.left + r.width / 2;
    for (let y = Math.min(r.bottom, innerHeight) - 2; y > r.top + 40; y -= 8) {
      const e = document.elementFromPoint(x, y);
      if (e && root.contains(e)) return y - r.top;
    }
    return r.height - (parseFloat(getComputedStyle(container).getPropertyValue('--peek')) || 0);
  }
  let frameAfterFly = false;
  function keepUnder(a, cx, cy) {
    cam.update(canvas.clientWidth / Math.max(1, canvas.clientHeight));
    const p = groundAt(cx, cy, a[2]);
    if (!p) return;
    cam.t[0] = clamp(cam.t[0] + a[0] - p[0], -1.1, 1.1);
    cam.t[1] = clamp(cam.t[1] + a[1] - p[1], -1.1, 1.1);
  }
  const ptrs = new Map();
  let drag = null;
  on(canvas, 'contextmenu', (e) => e.preventDefault());
  on(canvas, 'pointerdown', (e) => {
    stopAuto();
    try { canvas.setPointerCapture(e.pointerId); } catch (err) { /* synthetic events */ }
    ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
    const panMode = e.button === 2 || e.shiftKey;
    if (drag && ptrs.size > 1) { drag.two = null; drag.moved = true; }   // a finger joins: re-base the two-finger gesture on its next move
    else drag = { x: e.clientX, y: e.clientY, sx: e.clientX, sy: e.clientY, pan: panMode, moved: false, anchor: panMode ? groundAt(e.clientX, e.clientY) : null };
    cam.vel = { yaw: 0, pitch: 0 };
    if (pointer) pointer.down = true;
    cancelRest();
  });
  on(canvas, 'pointermove', (e) => {
    pointer = { x: e.clientX, y: e.clientY, down: !!drag, id: pointer?.id };
    if (!ptrs.has(e.pointerId)) {
      if (!coarse && !pendingClick) { const t = performance.now(); if (t - lastPickAt > 30) { lastPickAt = t; scene.requestPick(e.clientX - rect().left, e.clientY - rect().top, cam); kick(); } }
      return;
    }
    ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (ptrs.size === 2) {
      const [a, b] = [...ptrs.values()];
      const mid = [(a.x + b.x) / 2, (a.y + b.y) / 2], dist = Math.hypot(a.x - b.x, a.y - b.y), ang = Math.atan2(b.y - a.y, b.x - a.x);
      if (!drag.two) drag.two = { dist, ang, anchor: groundAt(mid[0], mid[1]) };
      const g = drag.two;
      cam.d = clamp(cam.d * g.dist / Math.max(dist, 1), 0.12, 7); g.dist = dist;
      const da = Math.atan2(Math.sin(ang - g.ang), Math.cos(ang - g.ang));   // wrap-safe twist
      cam.yaw -= da; g.ang = ang;
      if (g.anchor) keepUnder(g.anchor, mid[0], mid[1]);   // the spot between the fingers stays put
      drag.moved = true;
    } else if (ptrs.size === 1 && drag && !drag.two) {
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (Math.hypot(e.clientX - drag.sx, e.clientY - drag.sy) > 4) drag.moved = true;
      if (drag.moved) {
        if (drag.pan) { if (drag.anchor) keepUnder(drag.anchor, e.clientX, e.clientY); }
        else { cam.yaw += dx * 0.006; cam.pitch = clamp(cam.pitch + dy * 0.005, 0.1, 1.535); cam.vel = { yaw: dx * 0.006, pitch: dy * 0.005 }; }
      }
      drag.x = e.clientX; drag.y = e.clientY;
    }
    kick();
  });
  const up = (e) => {
    ptrs.delete(e.pointerId);
    if (drag && !drag.moved && e.type === 'pointerup' && !ptrs.size) {      // click / tap
      const r = rect();
      pendingClick = { x: e.clientX - r.left, y: e.clientY - r.top, issued: false };
      pendingClick.issued = scene.requestPick(pendingClick.x, pendingClick.y, cam);   // false while a hover pick is in flight
      kick();
    }
    if (!ptrs.size) drag = null;
    else if (drag) {
      drag.two = null; drag.moved = true; drag.pan = false; drag.anchor = null; cam.vel = { yaw: 0, pitch: 0 };
      if (ptrs.size === 1) { const [q] = ptrs.values(); drag.x = q.x; drag.y = q.y; drag.sx = q.x; drag.sy = q.y; }
    }
    if (pointer) pointer.down = false;
  };
  on(canvas, 'pointerup', up); on(canvas, 'pointercancel', up);
  for (const ev of ['gesturestart', 'gesturechange', 'gestureend']) on(root, ev, (e) => e.preventDefault(), { passive: false });
  on(canvas, 'pointerleave', () => { pointer = null; cancelRest(); S.hover = -1; kick(); });
  on(canvas, 'wheel', (e) => {
    e.preventDefault(); stopAuto(); cancelRest();
    // the browser's own wheel direction (no extra inversion); zoom toward the point under the pointer
    const a = groundAt(e.clientX, e.clientY);
    cam.d = clamp(cam.d * Math.exp(e.deltaY * (e.deltaMode ? 0.05 : 0.0012)), 0.12, 7);
    if (a) keepUnder(a, e.clientX, e.clientY);
    kick();
  }, { passive: false });
  scene.onPick = (id) => {
    if (pendingClick && !pendingClick.issued) {   // that was a hover result: now pick where the click was
      pendingClick.issued = scene.requestPick(pendingClick.x, pendingClick.y, cam); kick();
      return;
    }
    if (pendingClick) {
      pendingClick = null;
      if (id >= 200 && id < 210) { const c = cands[id - 200]; userSelect({ type: 'site', rank: c.rank }); flyTo(candView(c)); }
      else if (id > 0) { const t = byId.get(id); if (t) userSelect({ type: 'tract', geoid: String(t.geoid) }); }
      else userSelect(null);
      return;
    }
    if (!pointer) return;
    S.hover = id > 0 && id < 200 ? id : -1;
    setHoverSite(id >= 200 && id < 210 ? id - 200 : -1);
    canvas.style.cursor = id > 0 ? 'pointer' : '';
    if (pointer.down) { cancelRest(); kick(); return; }
    if (id >= 200 && id < 210) {   // a site ring: instant, like its chip
      cancelRest(); const c = cands[id - 200];
      tip.innerHTML = `<b>${siteLine(c)}</b>${c.area}`; tip.hidden = false; placeTip();
    } else if (id > 0 && fineHover && byId.get(id)) {
      if (id === restId) { if (!tip.hidden) placeTip(); }   // same tract: keep waiting, or let the shown tip follow
      else {
        cancelRest(); restId = id;
        restTimer = setTimeout(() => { restTimer = 0; const t = byId.get(restId); if (!t || !pointer || pointer.down) return; tip.innerHTML = tractTip(t); tip.hidden = false; placeTip(); }, REST);
      }
    } else cancelRest();
    kick();
  };

  // keyboard (on the canvas only)
  const keys = new Set();
  on(canvas, 'keydown', () => cancelRest());
  on(canvas, 'keydown', (e) => {
    const k = e.key;
    if (k === 'Escape') { if (!panels.story.hidden || !panels.key.hidden) closePanels(); else userSelect(null); return; }
    if (k === 'r' || k === 'R') { stopAuto(); flyTo(home); return; }
    if (['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'w', 'a', 's', 'd', 'W', 'A', 'S', 'D', '+', '=', '-', '_'].includes(k)) {
      keys.add(k.toLowerCase()); stopAuto(); e.preventDefault(); kick();
    }
  });
  on(canvas, 'keyup', (e) => keys.delete(e.key.toLowerCase()));
  on(canvas, 'blur', () => keys.clear());
  function keyMove(dt) {
    if (!keys.size) return false;
    const cx = canvas.clientWidth / 2, cy = canvas.clientHeight / 2, r = rect();
    for (const k of keys) {
      if (k === 'arrowleft') cam.yaw -= dt * 1.2; if (k === 'arrowright') cam.yaw += dt * 1.2;
      if (k === 'arrowup') cam.pitch = clamp(cam.pitch + dt * 0.8, 0.1, 1.535); if (k === 'arrowdown') cam.pitch = clamp(cam.pitch - dt * 0.8, 0.1, 1.535);
      if (k === '+' || k === '=') cam.d = clamp(cam.d * Math.exp(-dt * 1.5), 0.12, 7);
      if (k === '-' || k === '_') cam.d = clamp(cam.d * Math.exp(dt * 1.5), 0.12, 7);
      const step = 400 * dt, mv = { w: [0, step], s: [0, -step], a: [step, 0], d: [-step, 0] }[k];
      if (mv) {   // W moves forward: the same as grabbing the map and pulling it down
        cam.update(canvas.clientWidth / Math.max(1, canvas.clientHeight));
        const a = groundAt(r.left + cx, r.top + cy);
        if (a) keepUnder(a, r.left + cx + mv[0], r.top + cy + mv[1]);
      }
    }
    return true;
  }

  // ---------------- loop
  const perf = { frames: 0, t0: now, fps: 0, ms: 0 };
  window.__perf = perf;
  const fpsEl = params.has('fps') ? $('fps') : null;
  if (fpsEl) fpsEl.hidden = false;
  let slow = 0, fast = 0, offered = false, capped = false;
  function kick() { if (!raf && !paused && !destroyed && !document.hidden) raf = requestAnimationFrame(frame); }
  on(document, 'visibilitychange', () => { if (document.hidden) { cancelAnimationFrame(raf); raf = 0; } else { last = performance.now() / 1000; kick(); } });
  // the page centres its 2D|3D switch (about 120 px wide) at the top: when the tools row can't fit beside it, it drops below
  function fitTools() {
    const W = container.clientWidth, t = $('tools');
    root.classList.remove('n3d-low');
    root.classList.toggle('n3d-wide', W >= 1000);   // the page's side panel covers the left 392 px
    if (!small() && t.offsetWidth > W / 2 - 16 - 76) root.classList.add('n3d-low');
  }
  const ro = new ResizeObserver(() => { fitTools(); kick(); });
  ro.observe(container);
  cleanups.push(() => ro.disconnect());

  // render the current view 3 times, each forced to finish (readPixels), and return the median ms
  function probeFrame() {
    const gl = scene.gl, px = new Uint8Array(4), ts = [];
    for (let i = 0; i < 3; i++) {
      const t = performance.now();
      scene.render(cam, 0);
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
      ts.push(performance.now() - t);
    }
    return ts.sort((x, y) => x - y)[1];
  }

  // ?perf=1: start-up breakdown, then a 10 s quarter-turn orbit (a touch ends it)
  const meter = PERF ? { first: 0, start: 0, yaw0: 0, iv: [], cpu: [], done: false } : null;
  let fcp = 0;
  if (PERF) try { for (const e of performance.getEntriesByType('paint')) if (e.name === 'first-contentful-paint') fcp = e.startTime; } catch (e) { /* */ }
  function meterFrame(cpuMs, raw) {
    const t = performance.now();
    if (!meter.first) { meter.first = t; meter.start = t + 1000; return true; }
    if (meter.done) return false;
    if (t < meter.start) return true;
    if (meter.interrupted) meter.end = true;
    if (!meter.yaw0) meter.yaw0 = cam.yaw || 1e-6;
    const k = (t - meter.start) / 10000;
    if (!meter.end) cam.yaw = meter.yaw0 + k * Math.PI / 2;
    if (meter.iv.length || raw < 1) { meter.iv.push(raw * 1000); meter.cpu.push(cpuMs); }
    if (k < 1 && !meter.end) return true;
    meter.done = true;
    const q = (a, f) => { if (!a.length) return NaN; const b = [...a].sort((x, y) => x - y); return b[Math.min(b.length - 1, Math.floor(b.length * f))]; };
    const mk = (n) => { const e = performance.getEntriesByName(n)[0]; return e ? Math.round(e.startTime) : null; };
    const startup = { mount: mk('t:mount'), decoded: mk('t:decoded'), mesh: mk('t:scene'), elevation: mk('t:dem'), core_shaders: mk('t:ready'), idmap: mk('t:idmap'),
      first_frame: Math.round(meter.first), dist_field: mk('t:dist'), all_shaders: mk('t:warm') };
    const r = {
      startup, orbit_interrupted: !!meter.interrupted, first_paint_ms: Math.round(fcp), first_3d_frame_ms: Math.round(meter.first),
      mount_to_first_frame_ms: startup.mount != null ? Math.round(meter.first - startup.mount) : null,
      frames: meter.iv.length, frame_median_ms: +q(meter.iv, 0.5).toFixed(1), frame_p95_ms: +q(meter.iv, 0.95).toFixed(1),
      fps_median: +(1000 / q(meter.iv, 0.5)).toFixed(0), cpu_median_ms: +q(meter.cpu, 0.5).toFixed(1),
      canvas: `${canvas.width}×${canvas.height}`, dpr: +(devicePixelRatio || 1).toFixed(2), res_scale: scene.scale, tier: scene.tier, msaa: scene.msaa,
      gpu: scene.rendererName || 'unknown', ua: navigator.userAgent,
    };
    window.__perfResult = r; console.log('perf', JSON.stringify(r));
    const el = $('perfout');
    el.innerHTML = `<b>Performance (?perf=1)</b><br>` +
      `First paint <span class="mono">${r.first_paint_ms} ms</span> · first 3D frame <span class="mono">${r.first_3d_frame_ms} ms</span> (<span class="mono">${r.mount_to_first_frame_ms} ms</span> after switching to 3D)<br>` +
      `<span class="muted">Start-up, ms since load: ` + Object.entries(startup).filter(([, v]) => v !== null).map(([k, v]) => `${k.replace('_', ' ')} <span class="mono">${v}</span>`).join(' · ') + `</span><br>` +
      `${r.orbit_interrupted ? 'Orbit (stopped by a touch)' : '10 s orbit'}: <span class="mono">${r.frames}</span> frames, median <span class="mono">${r.frame_median_ms} ms</span> (${r.fps_median} fps), p95 <span class="mono">${r.frame_p95_ms} ms</span> · JS <span class="mono">${r.cpu_median_ms} ms</span><br>` +
      `<span class="muted">${r.canvas} px · DPR ${r.dpr} · ${Math.round(r.res_scale * 100)}% res · tier ${r.tier} · MSAA ${r.msaa || 'off'} · ${r.gpu}</span><br>` +
      `<button class="c" type="button" data-k="perfcopy">Copy as JSON</button> <button class="c" type="button" data-k="perfagain">Run again</button> <button class="c" type="button" data-k="perfclose">Close</button>`;
    el.hidden = false;
    $('perfcopy').onclick = () => navigator.clipboard && navigator.clipboard.writeText(JSON.stringify(r, null, 1));
    $('perfagain').onclick = () => { el.hidden = true; Object.assign(meter, { start: performance.now() + 500, yaw0: 0, iv: [], cpu: [], done: false, interrupted: false, end: false }); kick(); };
    $('perfclose').onclick = () => { el.hidden = true; };
    return false;
  }

  let firstDone = false, resolveFirst;
  const firstFrame = new Promise((r) => { resolveFirst = r; });
  let introT0 = 0;
  function frame(ts) {
    raf = 0;
    if (paused || destroyed) return;
    const cpu0 = performance.now();
    now = ts / 1000;
    const raw = now - last, dt = Math.min(0.1, raw); last = now;
    let busy = false;
    for (const [k, tw] of tweens) {
      const p = clamp((now - tw.t0) / tw.dur, 0, 1);
      setKey(k, lerp(tw.from, tw.to, ease(p)));
      if (p >= 1) tweens.delete(k); else busy = true;
    }
    if (intro) {
      const k = (now - introT0) / 1.2;
      S.fade = clamp(k / 0.5, 0, 1);
      cam.set(flight(V.intro0, home)(clamp(k, 0, 1)));
      if (k >= 1) intro = false; busy = true;
    } else if (camAnim) {
      const p = clamp((now - camAnim.t0) / camAnim.dur, 0, 1);
      cam.set(camAnim.f(p));
      if (p >= 1) { camAnim = null; if (frameAfterFly) { frameAfterFly = false; frameSel(); } } busy = true;
    } else if (!drag && (Math.abs(cam.vel.yaw) > 1e-4 || Math.abs(cam.vel.pitch) > 1e-4)) {   // short inertia after a flick
      cam.yaw += cam.vel.yaw; cam.pitch = clamp(cam.pitch + cam.vel.pitch, 0.1, 1.535);
      cam.vel.yaw *= 0.85; cam.vel.pitch *= 0.85; busy = true;
    } else cam.vel = { yaw: 0, pitch: 0 };
    if (keyMove(dt)) busy = true;
    if (playing && step >= 0 && steps[step].dur && now - stepT0 > steps[step].dur) go(step + 1);
    if (step === steps.length - 1) playing = false;
    for (const q of candQueue) if (now >= q.at && !q.done) { q.done = true; tween('cand' + q.i, 1, 0.6); syncArcs(); busy = true; }   // keep drawing until the new tween runs
    if (candQueue.some((q) => !q.done)) busy = true;

    const cw = canvas.clientWidth, ch = canvas.clientHeight;
    if (cw < 2 || ch < 2) return;   // hidden container
    const pr = scene.pixelRatio;
    const W = Math.round(cw * pr), Hh = Math.round(ch * pr);
    if (canvas.width !== W || canvas.height !== Hh) { canvas.width = W; canvas.height = Hh; }
    scene.resize(Math.max(1, Math.round(W * scene.scale)), Math.max(1, Math.round(Hh * scene.scale)));
    cam.update(cw / ch);
    scene.ringK = 2 * Math.tan(cam.fov / 2) / ch;   // world units per CSS pixel per unit of distance
    scene.render(cam, 0);
    placeLabels(cw, ch);
    if (!firstDone) {
      firstDone = true; performance.mark('t:frame1'); resolveFirst();
      setTimeout(() => scene.warmRest(() => kick()).then(() => { performance.mark('t:warm'); kick(); }), 50);
    }

    // governor: trade render resolution for frame rate; ask the shell to offer 2D only if the GPU is really slow
    perf.frames++;
    if (raw < 0.25) perf.ms = perf.ms * 0.9 + dt * 1000 * 0.1;
    if (now - perf.t0 >= 1) { perf.fps = perf.frames / (now - perf.t0); perf.frames = 0; perf.t0 = now; if (fpsEl) fpsEl.textContent = `${perf.fps.toFixed(0)} fps · ${perf.ms.toFixed(1)} ms · ${(scene.scale * 100).toFixed(0)}% res`; }
    if (busy && !params.has('fixedres') && dt > 0 && raw < 0.25) {
      if (perf.ms > 24) { slow += dt; fast = 0; } else if (perf.ms < 17.5) { fast += dt; slow = 0; } else { slow = fast = 0; }
      if (slow > 0.5 && scene.scale > 0.5 && !capped) { scene.scale = Math.max(0.5, scene.scale * 0.75); slow = 0; }
      else if (slow > 5 && scene.scale <= 0.5 && !offered && !intro) {
        // time 3 frames forced to finish: if our own work is fast, the slow rate is the browser's frame delivery
        const own = probeFrame();
        if (own < 20) { capped = true; scene.scale = 1; slow = 0; }
        else { offered = true; opts.onStruggle && opts.onStruggle(); }
      }
      if (fast > 3 && scene.scale < 1) { scene.scale = Math.min(1, scene.scale + 0.1); fast = 0; }
    }
    if (pendingClick && !pendingClick.issued && !scene.pick.fence) { pendingClick.issued = scene.requestPick(pendingClick.x, pendingClick.y, cam); busy = true; }   // pick shaders still warming
    if (meter && meterFrame(performance.now() - cpu0, raw)) busy = true;
    if (busy || scene.pick.fence) kick();
  }

  // ---------------- start
  exploreState();
  for (const k of [...tweens.keys()]) { setKey(k, tweens.get(k).to); tweens.delete(k); }   // start in the resting state, no fade-in of layers
  cam.set(home);
  // the intro (direct ?view=3d loads only) lands on the same place the 2D map shows
  if (opts.intro && !reduced && !PERF) { intro = true; S.fade = 0; introT0 = performance.now() / 1000 + 0.05; cam.set(V.intro0); }
  applySel(opts.selected || null);
  if (opts.selected) { const v = viewFor(opts.selected); if (v) cam.set(v); frameSel(); }
  canvas.setAttribute('aria-label', (M.spend_labels ? 'Tracts are colored by residents’ food-at-home spending per square mile (estimate); proposed sites are numbered. ' : '3D model of Benton and Washington counties. Census tracts are colored by miles to the nearest grocery store. ') + 'Drag to rotate, Shift + drag to pan, scroll to zoom; with the map focused, arrow keys rotate, W A S D pan, plus and minus zoom, R resets. The same data is in the panel and the data table.');
  kick();
  // sharper elevation later, on capable desktops
  const upg = setTimeout(() => (window.requestIdleCallback || setTimeout)(() => {
    if (destroyed || scene.tier !== 'high' || navigator.connection?.saveData) return;
    scene.loadDem(asset('./data/dem1024.webp'), 1024).then(kick).catch(() => {});
  }), 3000);
  cleanups.push(() => clearTimeout(upg), () => clearTimeout(hintTimer), () => clearTimeout(tourTimer));

  // test hook: n frames, each forced to finish on the GPU (scripts/3d/measure.mjs)
  window.__bench = (n = 120) => {
    const gl = scene.gl, px = new Uint8Array(4), ts = [];
    const cw = canvas.clientWidth, ch = canvas.clientHeight;
    for (let i = 0; i < n; i++) {
      const t = performance.now();
      cam.yaw += 0.01; cam.update(cw / ch); scene.render(cam, 0);
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
      ts.push(performance.now() - t);
    }
    ts.sort((a, b) => a - b);
    return { n, median_ms: +ts[n >> 1].toFixed(2), p95_ms: +ts[Math.floor(n * 0.95)].toFixed(2), w: scene.W, h: scene.H, scale: scene.scale, tier: scene.tier, msaa: scene.msaa };
  };
  window.__scene = scene; window.__cam = cam;

  const handle = {
    legendHTML: legendHTML(),
    select(s) { applySel(s); if (camAnim) frameAfterFly = true; else frameSel(); },
    flyTo(s, ins) { stopAuto(); applySel(s); const v = viewFor(s); if (v) flyTo(withInset(v, ins)); },
    // the page moved in 2D while 3D was paused: put the camera over the same place, keeping its angle
    setView(view) {
      if (!view || view.lat == null) return;
      const [x, y] = toXY(view.lon, view.lat);
      stopAuto();
      cam.set({ t: [clamp(x, -1.1, 1.1), clamp(y, -1.1, 1.1), 0.02], d: zoomToD(view.zoom ?? 10, view.lat), yaw: cam.yaw, pitch: cam.pitch });
      kick();
    },
    startTour(ins) { stopAuto(); tourInset = ins || defaultInset(); openTour(); },
    setLens(l, ranks) {
      lens = l === 'market' ? 'market' : 'access'; lensRanks = ranks || null;
      for (const { e, c } of candEls) pinText(e, c);
      syncLensNote();
      if (step < 0 || step === steps.length - 1) applyMetric(restMetric());
      legendChanged();
    },
    setPipeline,
    helpItems,
    getView() {
      const [lon, lat] = toLL(cam.t[0], cam.t[1]);
      return { lat, lon, zoom: Math.round(dToZoom(cam.d, lat) * 4) / 4 };
    },
    pause() { paused = true; cancelAnimationFrame(raf); raf = 0; closePanels(); tip.hidden = true; },
    resume() { paused = false; last = performance.now() / 1000; kick(); },
    destroy() {
      destroyed = true; cancelAnimationFrame(raf); raf = 0;
      cleanups.forEach((f) => f());
      const lose = scene.gl.getExtension('WEBGL_lose_context'); if (lose) lose.loseContext();
      root.remove();
      if (window.__scene === scene) { delete window.__scene; delete window.__cam; delete window.__bench; }
    },
  };
  await firstFrame;
  if (!PERF) showHint();   // shown once the model is on screen
  return handle;
}
