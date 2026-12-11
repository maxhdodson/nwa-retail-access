// 2D fallback (SVG, no WebGL) + the accessible data tables used by both views.
import { CLASS_COLORS, tractFill, CAND_COLOR, NAVY, eachRun, fmt } from './data.js';

const Q = 32767;
const P = (v) => (v / Q * 500 + 500).toFixed(1);       // x -> 0..1000
const PY = (v) => (500 - v / Q * 500).toFixed(1);      // y (north up)

export function tractTip(t, meta) {
  const flags = [t.low_access && 'Low access (USDA rule)', t.lila && 'Low income & low access', t.veh_flag && (t.veh_uncert ? 'Vehicle flag (uncertain, margin of error)' : 'Vehicle flag')].filter(Boolean);
  return `<b>Tract ${t.name}, ${t.county} County</b>` +
    `<span class="mono">${fmt.mi(t.dist_mi)}</span> to nearest grocery (straight line)${t.drive_mi != null ? ', <span class="mono">' + fmt.mi(t.drive_mi) + '</span> by road' : ''}<br>` +
    `Population <span class="mono">${fmt.int(t.pop)}</span> · Median household income <span class="mono">${fmt.usd(t.med_hhinc)}</span><br>` +
    `${meta.metric_label}: <span class="mono">${t.metric == null ? 'No data' : fmt.int(t.metric)}</span>` +
    (t.m2 != null ? `<br>${meta.metric2_label}: <span class="mono">${fmt.int(t.m2)}</span>` : '') +
    (flags.length ? `<br><span class="flag">${flags.join(' · ')}</span>` : '');
}

export function candTip(c) {
  const rows = [`<b>Candidate site #${c.rank} · ${c.area}</b>`];
  if (c.pop_served != null) rows.push(`New residents reached (within 1 mile) <span class="mono">${fmt.int(c.pop_served)}</span>`);
  if (c.nocar_hh_served != null) rows.push(`Of them, households without a car <span class="mono">${fmt.int(c.nocar_hh_served)}</span>`);
  if (c.nearest_store) rows.push(`Nearest store today: ${c.nearest_store}${c.nearest_mi != null ? ' (' + fmt.mi(c.nearest_mi) + ')' : ''}`);
  if (c.why) rows.push(`<span class="muted">${c.why}</span>`);
  return rows[0] + rows.slice(1).join('<br>');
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
  const svg = svgEl('svg', { viewBox: '60 40 880 920', role: 'img', 'aria-label': 'Map of census tracts in Benton and Washington counties colored by miles to the nearest grocery store' });
  svg.classList.add('flat');
  // tracts: group rings by tract id
  const paths = new Map();
  let k = 0;
  g.ring_len.forEach((n, r) => {
    const id = g.ring_id[r];
    paths.set(id, (paths.get(id) || '') + ringsPath(g.ring_pos, k, n));
    k += n;
  });
  const tip = host.querySelector('.tip') || host.appendChild(Object.assign(document.createElement('div'), { className: 'tip', hidden: true }));
  const layer = svgEl('g', {});
  for (const t of doc.tracts) {
    const p = svgEl('path', { d: paths.get(t.id) || '', fill: tractFill(t, doc.meta.spend_labels ? 'spend' : 'dist'), 'fill-rule': 'evenodd', stroke: '#fff', 'stroke-width': 0.6 });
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
  svg.appendChild(svgEl('path', { d: ld, fill: '#D9D9DE', stroke: '#AEAEB2', 'stroke-width': 0.3, 'pointer-events': 'none' }));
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
  poly(g.road_pos, g.road_len, { stroke: '#AEAEB2', 'stroke-width': 1 });
  poly(g.cl_pos, g.cl_len, { stroke: '#6E6E73', 'stroke-width': 1.4 });
  let s0 = 0; let isl = '';
  eachRun(g.isl_len, (s, n) => { isl += ringsPath(g.isl_pos, s, n); });
  svg.appendChild(svgEl('path', { d: isl, fill: 'none', stroke: '#6E6E73', 'stroke-width': 1.4, 'pointer-events': 'none' }));
  // stores
  for (const st of doc.stores) if (st.in !== 0) svg.appendChild(svgEl('circle', { cx: P(st.x * Q), cy: PY(st.y * Q), r: 3.2, fill: '#1D1D1F', stroke: '#fff', 'stroke-width': 1.2, 'pointer-events': 'none' }));
  // cities
  for (const c of doc.cities) {
    const t = svgEl('text', { x: P(c.x * Q), y: PY(c.y * Q), class: 'city' }); t.textContent = c.name; svg.appendChild(t);
  }
  // candidates
  for (const c of doc.candidates) {
    const gg = svgEl('g', { transform: `translate(${P(c.x * Q)},${PY(c.y * Q)})`, class: 'cand' });
    gg.appendChild(svgEl('circle', { r: 13.5, fill: '#fff' }));   // white halo, then the navy ring (house style §2)
    gg.appendChild(svgEl('circle', { r: 11, fill: CAND_COLOR, stroke: NAVY, 'stroke-width': 2 }));
    const t = svgEl('text', { 'text-anchor': 'middle', dy: '4.5' }); t.textContent = c.rank; gg.appendChild(t);
    gg.addEventListener('pointermove', (e) => {
      tip.innerHTML = candTip(c); tip.hidden = false;
      const r = host.getBoundingClientRect();
      tip.style.transform = `translate(${e.clientX - r.left + 14}px,${e.clientY - r.top + 14}px)`;
    });
    gg.addEventListener('pointerleave', () => { tip.hidden = true; });
    svg.appendChild(gg);
  }
  // fit the view box to the two counties
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (let i = 0; i < g.isl_pos.length; i += 2) {
    const x = +P(g.isl_pos[i]), y = +PY(g.isl_pos[i + 1]);
    x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
  }
  svg.setAttribute('viewBox', `${x0 - 12} ${y0 - 12} ${x1 - x0 + 24} ${y1 - y0 + 24}`);
  host.prepend(svg);
  return svg;
}

// Accessible tables: every tract and every candidate site, sortable.
export function renderTables(host, doc, { onTract, onCand } = {}) {
  const CLASS_LABELS = doc.meta.class_labels;
  const cols = [
    ['name', 'Tract', t => t.name], ['county', 'County', t => t.county],
    ['dist_mi', 'Miles to grocery', t => t.dist_mi == null ? '—' : t.dist_mi.toFixed(1)],
    ['cls', 'Class', t => CLASS_LABELS[t.cls]],
    ['pop', 'Population', t => fmt.int(t.pop)], ['hh_noveh', 'No-vehicle households', t => fmt.int(t.hh_noveh)],
    ['med_hhinc', 'Median household income', t => fmt.usd(t.med_hhinc)],
    ['metric', doc.meta.metric_label, t => t.metric == null ? '—' : fmt.int(t.metric)],
    ...(doc.meta.metric2_label ? [['m2', doc.meta.metric2_label, t => t.m2 == null ? '—' : fmt.int(t.m2)]] : []),
    ...(doc.meta.metric3_label ? [['fh', doc.meta.metric3_label, t => t.fh == null ? '—' : `$${(t.fl / 1e6).toFixed(1)}–${(t.fh / 1e6).toFixed(1)} million`]] : []),
    ['low_access', 'Low access', t => t.low_access == null ? '—' : t.low_access ? 'Yes' : 'No'],
  ];
  let sortKey = 'metric', dir = -1;
  const wrap = document.createElement('div');
  const ct = document.createElement('table');
  ct.innerHTML = `<caption>Candidate store sites (ranked)</caption><thead><tr><th scope="col">Rank</th><th scope="col">Area</th><th scope="col">New residents reached (1 mi)</th><th scope="col">Households without a car</th><th scope="col">Need score</th><th scope="col">Why</th></tr></thead>`;
  const cb = ct.createTBody();
  for (const c of doc.candidates) {
    const r = cb.insertRow();
    r.innerHTML = `<td><button type="button" class="linkish">#${c.rank}</button></td><td>${c.area}</td><td class="mono">${fmt.int(c.pop_served)}</td><td class="mono">${c.nocar_hh_served == null ? '—' : fmt.int(c.nocar_hh_served)}</td><td class="mono">${c.score == null ? '—' : fmt.int(c.score)}</td><td>${c.why || ''}</td>`;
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
        else { td.textContent = f(t); if (i > 1 && i !== 3 && k !== 'low_access') td.className = 'mono'; }
      });
      if (t.cls) r.cells[3].insertAdjacentHTML('afterbegin', `<i class="sw" style="background:${CLASS_COLORS[t.cls]}"></i>`);
    }
  };
  draw();
  const note = document.createElement('p'); note.className = 'muted';
  note.textContent = [doc.meta.score_def && 'Need score: ' + doc.meta.score_def, 'Distance: ' + doc.meta.distance_method, doc.meta.metric_label + ': ' + doc.meta.metric_def, doc.meta.sources].filter(Boolean).join(' ');
  wrap.append(ct, tt, note);
  host.appendChild(wrap);
}
