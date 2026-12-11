// Scene loader: one gzip'd binary, decoded with the browser's own
// DecompressionStream (works whether or not the host gzips .gz files).
// House style v2 (helpers/design/MAP_STYLE.md §1): single-hue blues, darker = farther. Same breaks as before.
export const CLASS_COLORS = ['#d1d1d6', '#E8F1FA', '#A8CDEF', '#4F9BDB', '#0A63B8', '#062A5C'];
export const CLASS_LABELS = ['No data', 'Under 1', '1–2', '2–5', '5–10', '10 or more'];
export const CAND_COLOR = '#FFC220';   // Sun: candidate sites only, always with a navy ring
export const NAVY = '#041E42';

// Fetch a file's bytes, retrying once: a body read can fail if a preloaded
// response is dropped mid-stream on a throttled connection.
export async function get(url) {
  let err;
  for (let i = 0; i < 3; i++) {
    try {
      const r = await fetch(url, i ? { cache: 'reload' } : undefined);
      if (!r.ok) throw new Error(url + ' ' + r.status);
      return await r.arrayBuffer();
    } catch (e) { err = e; console.warn('retry', url, e.message); }
  }
  throw err;
}

export async function fetchBytes(url) {
  let buf = new Uint8Array(await get(url));
  if (buf[0] === 0x1f && buf[1] === 0x8b) {
    const s = new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'));
    buf = new Uint8Array(await new Response(s).arrayBuffer());
  }
  return buf;
}

export function decodeScene(buf) {
  const dv = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
  const jl = dv.getUint32(4, true);
  const doc = JSON.parse(new TextDecoder().decode(buf.subarray(8, 8 + jl)));
  let base = 8 + jl; base += (4 - (base % 4)) % 4;
  const ab = buf.buffer.slice(buf.byteOffset + base, buf.byteOffset + buf.byteLength);
  const out = {};
  for (const [name, [kind, off, n]] of Object.entries(doc.buffers)) {
    if (kind === 'u8') out[name] = new Uint8Array(ab, off, n);
    else if (kind === 'u16') out[name] = new Uint16Array(ab, off, n);
    else if (kind === 'u32') out[name] = new Uint32Array(ab, off, n);
    else if (kind === 'i16d') { // 2-channel delta stream -> absolute SNORM16
      const src = new Int16Array(ab, off, n), a = new Int16Array(n);
      let x = 0, y = 0;
      for (let i = 0; i < n; i += 2) { x = (x + src[i]) << 16 >> 16; y = (y + src[i + 1]) << 16 >> 16; a[i] = x; a[i + 1] = y; }
      out[name] = a;
    } else if (kind === 'i16d1') { // index deltas
      const src = new Int16Array(ab, off, n), a = new Uint16Array(n);
      let v = 0;
      for (let i = 0; i < n; i++) { v += src[i]; a[i] = v; }
      out[name] = a;
    }
  }
  doc.geo = out;
  // per-vertex tract id for the ring stream
  const rid = new Uint8Array(out.ring_pos.length / 2);
  let k = 0;
  out.ring_len.forEach((len, r) => { rid.fill(out.ring_id[r], k, k + len); k += len; });
  out.vert_id = rid;
  return doc;
}

// Iterate polylines of a (pos, len) pair; cb(startVertex, count)
export function eachRun(len, cb) { let s = 0; for (const n of len) { cb(s, n); s += n; } }

export const fmt = {
  int: v => v == null ? 'No data' : Math.round(v).toLocaleString('en-US'),
  usd: v => v == null ? 'No data' : '$' + Math.round(v).toLocaleString('en-US'),
  mi: v => v == null ? 'No data' : v.toFixed(1) + ' mi',
};
