// 2D fallback (SVG, no WebGL) + the accessible data tables used by both views.
import { CLASS_COLORS, CLASS_LABELS, CAND_COLOR, eachRun, fmt } from './data.js';

const Q = 32767;
const P = (v) => (v / Q * 500 + 500).toFixed(1);       // x -> 0..1000
const PY = (v) => (500 - v / Q * 500).toFixed(1);      // y (north up)

export function tractTip(t, meta) {
  return `<b>Tract ${t.name}, ${t.county} County</b>` +
    `<span class="mono">${fmt.mi(t.dist_mi)}</span> to nearest grocery<br>` +
    `Population <span class="mono">${fmt.int(t.pop)}</span> · Median household income <span class="mono">${fmt.usd(t.med_hhinc)}</span><br>` +
    `<span class="muted">${meta.metric_label}: <span class="mono">${t.metric == null ? 'No data' : (+t.metric).toLocaleString('en-US')}</span></span>`;
}

export function candTip(c) {
  const rows = [`<b>#${c.rank} · ${c.area}</b>`];
  if (c.score != null) rows.push(`Score <span class="mono">${c.score}</span>${c.score_def ? ' <span class="muted">(' + c.score_def + ')</span>' : ''}`);
  if (c.pop_served != null) rows.push(`People served <span class="mono">${fmt.int(c.pop_served)}</span>`);
  if (c.nearest_store) rows.push(`Nearest store today: ${c.nearest_store}${c.nearest_mi != null ? ' (' + fmt.mi(c.nearest_mi) + ')' : ''}`);
  if (c.why) rows.push(`<span class="muted">${c.why}</span>`);
  return rows.join('<br>');
}

function svgEl(tag, attrs) {
  const e = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  return e;
}

function ringsPath(pos, start, n) {
  let d = 'M' + P(pos[start * 2]) + ' ' + PY(pos[start * 2 + 1]);
  for (let i = 1; i < n; i++) d += 'L' + P(pos[(start + i) * 2]) + ' ' + PY(pos[(start + i) * 2 + 1]);
  return d + 'Z';
}

export function renderFlat(host, doc, { onTract } = {}) {
  const g = doc.geo;
  const svg = svgEl('svg', { viewBox: '60 40 880 920', role: 'img', 'aria-label': 'Map of census tracts in Benton and Washington counties coloured by miles to the nearest grocery store' });
  svg.classList.add('flat');
  // tracts: group rings by tract id
  const paths = new Map();
  let k = 0;
  g.ring_len.forEach((n, r) => {
    const id = g.ring_id[r];
    paths.set(id, (paths.get(id) || '') + ringsPath(g.ring_pos, k, n));
    k += n;
  });
  const tip = host.querySelector('.tip') || host.appendChild(Object.assign(document.createElement('div'), { className: 'tip' }));
  const layer = svgEl('g', {});
  for (const t of doc.tracts) {
    const p = svgEl('path', { d: paths.get(t.id) || '', fill: CLASS_COLORS[t.cls], 'fill-rule': 'evenodd', stroke: '#fff', 'stroke-width': 0.6 });
    p.addEventListener('pointermove', (e) => {
      tip.innerHTML = tractTip(t, doc.meta); tip.hidden = false;
      const r = host.getBoundingClientRect();
      tip.style.transform = `translate(${e.clientX - r.left + 14}px,${e.clientY - r.top + 14}px)`;
    });
    p.addEventListener('pointerleave', () => { tip.hidden = true; });
    p.addEventListener('click', () => onTract && onTract(t));
    layer.appendChild(p);
  }
  svg.appendChild(layer);
  // lakes
  let ld = '';
  const li = g.lake_idx, lp = g.lake_pos;
  for (let i = 0; i < li.length; i += 3) {
    const a = li[i] * 2, b = li[i + 1] * 2, c = li[i + 2] * 2;
    ld += `M${P(lp[a])} ${PY(lp[a + 1])}L${P(lp[b])} ${PY(lp[b + 1])}L${P(lp[c])} ${PY(lp[c + 1])}Z`;
  }
  svg.appendChild(svgEl('path', { d: ld, fill: '#9cc3d9', stroke: '#9cc3d9', 'stroke-width': 0.3, 'pointer-events': 'none' }));
  // roads, county line, outline
  const poly = (pos, len, attrs, filter) => {
    let d = '';
    eachRun(len, (s, n) => {
      if (filter && !filter(s)) return;
      d += 'M' + P(pos[s * 2]) + ' ' + PY(pos[s * 2 + 1]);
      for (let i = 1; i < n; i++) d += 'L' + P(pos[(s + i) * 2]) + ' ' + PY(pos[(s + i) * 2 + 1]);
    });
    svg.appendChild(svgEl('path', { d, fill: 'none', 'pointer-events': 'none', ...attrs }));
  };
  poly(g.road_pos, g.road_len, { stroke: '#6b7280', 'stroke-width': 1 });
  poly(g.cl_pos, g.cl_len, { stroke: '#1f2937', 'stroke-width': 1.4 });
  let s0 = 0; let isl = '';
  eachRun(g.isl_len, (s, n) => { isl += ringsPath(g.isl_pos, s, n); });
  svg.appendChild(svgEl('path', { d: isl, fill: 'none', stroke: '#1f2937', 'stroke-width': 1.4, 'pointer-events': 'none' }));
  // stores
  for (const st of doc.stores) svg.appendChild(svgEl('circle', { cx: P(st.x * Q), cy: PY(st.y * Q), r: 3.2, fill: '#1f2937', stroke: '#fff', 'stroke-width': 1.2, 'pointer-events': 'none' }));
  // cities
  for (const c of doc.cities) {
    const t = svgEl('text', { x: P(c.x * Q), y: PY(c.y * Q), class: 'city' }); t.textContent = c.name; svg.appendChild(t);
  }
  // candidates
  for (const c of doc.candidates) {
    const gg = svgEl('g', { transform: `translate(${P(c.x * Q)},${PY(c.y * Q)})`, class: 'cand' });
    gg.appendChild(svgEl('circle', { r: 11, fill: CAND_COLOR, stroke: '#fff', 'stroke-width': 2 }));
    const t = svgEl('text', { 'text-anchor': 'middle', dy: '4.5' }); t.textContent = c.rank; gg.appendChild(t);
    gg.addEventListener('pointermove', (e) => {
      tip.innerHTML = candTip(c); tip.hidden = false;
      const r = host.getBoundingClientRect();
      tip.style.transform = `translate(${e.clientX - r.left + 14}px,${e.clientY - r.top + 14}px)`;
    });
    gg.addEventListener('pointerleave', () => { tip.hidden = true; });
    svg.appendChild(gg);
  }
  host.prepend(svg);
  return svg;
}

// Accessible tables: every tract and every candidate site, sortable.
export function renderTables(host, doc, { onTract, onCand } = {}) {
  const cols = [
    ['name', 'Tract', t => t.name], ['county', 'County', t => t.county],
    ['dist_mi', 'Miles to grocery', t => t.dist_mi == null ? '—' : t.dist_mi.toFixed(1)],
    ['cls', 'Class', t => CLASS_LABELS[t.cls]],
    ['pop', 'Population', t => fmt.int(t.pop)], ['hh_noveh', 'No-vehicle households', t => fmt.int(t.hh_noveh)],
    ['med_hhinc', 'Median household income', t => fmt.usd(t.med_hhinc)],
    ['metric', doc.meta.metric_label, t => t.metric == null ? '—' : (+t.metric).toLocaleString('en-US')],
  ];
  let sortKey = 'metric', dir = -1;
  const wrap = document.createElement('div');
  const ct = document.createElement('table');
  ct.innerHTML = `<caption>Candidate store sites (ranked)</caption><thead><tr><th scope="col">Rank</th><th scope="col">Area</th><th scope="col">Score</th><th scope="col">People served</th><th scope="col">Why</th></tr></thead>`;
  const cb = ct.createTBody();
  for (const c of doc.candidates) {
    const r = cb.insertRow();
    r.innerHTML = `<td><button type="button" class="linkish">#${c.rank}</button></td><td>${c.area}</td><td class="mono">${c.score ?? '—'}</td><td class="mono">${fmt.int(c.pop_served)}</td><td>${c.why || ''}</td>`;
    r.querySelector('button').onclick = () => onCand && onCand(c);
  }
  const tt = document.createElement('table');
  const draw = () => {
    const rows = [...doc.tracts].sort((a, b) => {
      const x = a[sortKey], y = b[sortKey];
      if (x == null) return 1; if (y == null) return -1;
      return (x > y ? 1 : x < y ? -1 : 0) * dir;
    });
    tt.innerHTML = `<caption>All ${doc.tracts.length} census tracts</caption>`;
    const h = tt.createTHead().insertRow();
    for (const [k, label] of cols) {
      const th = document.createElement('th'); th.scope = 'col';
      th.setAttribute('aria-sort', k === sortKey ? (dir > 0 ? 'ascending' : 'descending') : 'none');
      const b = document.createElement('button'); b.type = 'button'; b.textContent = label; b.className = 'linkish';
      b.onclick = () => { if (sortKey === k) dir = -dir; else { sortKey = k; dir = k === 'name' || k === 'county' ? 1 : -1; } draw(); };
      th.appendChild(b); h.appendChild(th);
    }
    const body = tt.createTBody();
    for (const t of rows) {
      const r = body.insertRow();
      cols.forEach(([k, , f], i) => {
        const td = r.insertCell();
        if (i === 0) { const b = document.createElement('button'); b.type = 'button'; b.className = 'linkish'; b.textContent = f(t); b.onclick = () => onTract && onTract(t); td.appendChild(b); }
        else { td.textContent = f(t); if (i > 1 && i !== 3) td.className = 'mono'; }
      });
      if (t.cls) r.cells[3].insertAdjacentHTML('afterbegin', `<i class="sw" style="background:${CLASS_COLORS[t.cls]}"></i>`);
    }
  };
  draw();
  wrap.append(ct, tt);
  host.appendChild(wrap);
}
