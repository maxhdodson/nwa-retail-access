import { get } from './data.js';

// CPU-heavy start-up work runs off the main thread in an inline worker:
// decoding the elevation grid (+ local-relief "AO" channel) and the
// straight-line distance-to-store field. Falls back to the main thread
// where OffscreenCanvas-in-worker is missing.

function workerMain() {
  const MILE = 1609.344;
  async function dem(buf, size) {
    const bmp = await createImageBitmap(new Blob([buf], { type: 'image/webp' }), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
    const cv = new OffscreenCanvas(size, size);
    const cx = cv.getContext('2d', { willReadFrequently: true });
    cx.drawImage(bmp, 0, 0);
    return decode(cx.getImageData(0, 0, size, size).data, size);
  }
  function decode(px, size) {
    const n = size * size, h = new Float32Array(n);
    for (let i = 0; i < n; i++) h[i] = px[i * 4] * 256 + px[i * 4 + 1];
    // local relief = height minus a wide box blur (cheap ambient occlusion)
    const r = Math.round(size / 64), tmp = new Float32Array(n), blur = new Float32Array(n), k = 2 * r + 1;
    for (let y = 0; y < size; y++) {
      const row = y * size; let s = 0;
      for (let x = -r; x <= r; x++) s += h[row + Math.min(Math.max(x, 0), size - 1)];
      for (let x = 0; x < size; x++) { tmp[row + x] = s / k; s += h[row + Math.min(x + r + 1, size - 1)] - h[row + Math.max(x - r, 0)]; }
    }
    for (let x = 0; x < size; x++) {
      let s = 0;
      for (let y = -r; y <= r; y++) s += tmp[Math.min(Math.max(y, 0), size - 1) * size + x];
      for (let y = 0; y < size; y++) { blur[y * size + x] = s / k; s += tmp[Math.min(y + r + 1, size - 1) * size + x] - tmp[Math.max(y - r, 0) * size + x]; }
    }
    const rg = new Float32Array(n * 2);
    for (let i = 0; i < n; i++) { rg[i * 2] = h[i]; rg[i * 2 + 1] = h[i] - blur[i]; }
    return { h, rg };
  }
  function dist(stores, N) {
    const d = new Float32Array(N * N), k = 43500 / MILE, sx = stores.map((s) => s.x), sy = stores.map((s) => s.y), m = sx.length;
    for (let j = 0; j < N; j++) {
      const y = 1 - (j + 0.5) / N * 2;
      for (let i = 0; i < N; i++) {
        const x = (i + 0.5) / N * 2 - 1;
        let best = 1e9;
        for (let q = 0; q < m; q++) { const dx = sx[q] - x, dy = sy[q] - y, v = dx * dx + dy * dy; if (v < best) best = v; }
        d[j * N + i] = Math.sqrt(best) * k;
      }
    }
    return d;
  }
  return { dem, decode, dist };
}

let worker = null, seq = 0;
const pending = new Map();
function getWorker() {
  if (worker !== null) return worker;
  try {
    if (typeof OffscreenCanvas === 'undefined') throw new Error('no OffscreenCanvas');
    const src = `const W=(${workerMain.toString()})();
onmessage=async(e)=>{const{id,op,args}=e.data;try{
 if(op==='dem'){const r=await W.dem(...args);postMessage({id,r},[r.h.buffer,r.rg.buffer]);}
 else{const r=W.dist(...args);postMessage({id,r},[r.buffer]);}
}catch(err){postMessage({id,err:String(err)});}};`;
    worker = new Worker(URL.createObjectURL(new Blob([src], { type: 'text/javascript' })));
    worker.onmessage = (e) => { const p = pending.get(e.data.id); pending.delete(e.data.id); if (e.data.err) p.reject(new Error(e.data.err)); else p.resolve(e.data.r); };
  } catch (e) { worker = false; }
  return worker;
}
function call(op, args, transfer = []) {
  const w = getWorker();
  if (!w) return null;
  return new Promise((resolve, reject) => { const id = ++seq; pending.set(id, { resolve, reject }); w.postMessage({ id, op, args }, transfer); });
}

const local = workerMain();
// The bytes are fetched here (so the page's <link rel=preload> is used) and
// handed to the worker without copying.
export async function decodeDem(url, size) {
  const buf = await get(url);
  try { const r = await call('dem', [buf.slice(0), size], []); if (r) return r; } catch (e) { console.warn('worker dem failed, using main thread', e.message); }
  const bmp = await createImageBitmap(new Blob([buf], { type: 'image/webp' }), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
  const cv = Object.assign(document.createElement('canvas'), { width: size, height: size });
  const cx = cv.getContext('2d', { willReadFrequently: true });
  cx.drawImage(bmp, 0, 0);
  return local.decode(cx.getImageData(0, 0, size, size).data, size);
}
export async function distField(stores, N) {
  const plain = stores.map((s) => ({ x: s.x, y: s.y }));
  try { const r = await call('dist', [plain, N]); if (r) return r; } catch (e) { /* fall through */ }
  return local.dist(plain, N);
}
