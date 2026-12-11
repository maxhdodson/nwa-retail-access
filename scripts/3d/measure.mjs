// Measure the 3D page: bytes on first load, time to interactive, FPS.
// node scripts/3d/measure.mjs <url> <outdir>   (needs puppeteer-core + local Chrome)
import puppeteer from 'puppeteer-core';
import fs from 'node:fs';

const url = process.argv[2] || 'http://127.0.0.1:3913/3d/';
const out = process.argv[3] || '.';
const CHROME = process.env.CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const profiles = {
  desktop: { viewport: { width: 1440, height: 900, deviceScaleFactor: 1 }, cpu: 1 },
  desktopHiDPI: { viewport: { width: 1440, height: 900, deviceScaleFactor: 2 }, cpu: 1 },
  // "mid phone": Moto G Power-class viewport, 4x CPU slowdown, Lighthouse's slow-4G numbers
  mobile: { viewport: { width: 412, height: 915, deviceScaleFactor: 2.625, isMobile: true, hasTouch: true }, cpu: 4,
    net: { offline: false, latency: 150, downloadThroughput: 1.6 * 1024 * 1024 / 8, uploadThroughput: 750 * 1024 / 8 } },
};

const browser = await puppeteer.launch({
  executablePath: CHROME, headless: 'new',
  args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader=false', '--disable-frame-rate-limit=false'],
});
const results = {};
for (const [name, p] of Object.entries(profiles)) {
  const page = await browser.newPage();
  const cdp = await page.createCDPSession();
  await cdp.send('Network.enable');
  await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
  if (p.net) await cdp.send('Network.emulateNetworkConditions', p.net);
  if (p.cpu > 1) await cdp.send('Emulation.setCPUThrottlingRate', { rate: p.cpu });
  await page.setViewport(p.viewport);
  if (p.viewport.isMobile) await page.setUserAgent('Mozilla/5.0 (Linux; Android 14; moto g power) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36');
  const bytes = {};
  cdp.on('Network.loadingFinished', (e) => { bytes[e.requestId] = e.encodedDataLength; });
  const urls = {};
  cdp.on('Network.responseReceived', (e) => { urls[e.requestId] = e.response.url; });
  const t0 = Date.now();
  await page.goto(url + (url.includes('?') ? '&' : '?') + 'fps', { waitUntil: 'load' });
  // interactive = renderer started and first frame drawn (window.__perf exists)
  await page.waitForFunction(() => window.__perf && window.__perf.frames + (window.__perf.fps > 0 ? 1 : 0) > 0, { timeout: 30000 });
  const tti = Date.now() - t0;
  const samples = [];
  for (let i = 0; i < 16; i++) { await sleep(1000); samples.push(await page.evaluate(() => ({ fps: +window.__perf.fps.toFixed(1), ms: +window.__perf.ms.toFixed(1), scale: window.__scene ? window.__scene.scale : null }))); }
  await page.screenshot({ path: `${out}/shot-${name}-tour.jpg`, type: 'jpeg', quality: 82 });
  // explore mode with all layers on
  await page.keyboard.press('Escape');
  await sleep(4000);
  const ex = [];
  for (let i = 0; i < 6; i++) { await sleep(1000); ex.push(await page.evaluate(() => ({ fps: +window.__perf.fps.toFixed(1), ms: +window.__perf.ms.toFixed(1), scale: window.__scene ? window.__scene.scale : null }))); }
  await page.screenshot({ path: `${out}/shot-${name}-explore.jpg`, type: 'jpeg', quality: 82 });
  const renderer = await page.evaluate(() => { const gl = window.__scene && window.__scene.gl; const e = gl && gl.getExtension('WEBGL_debug_renderer_info'); return e ? gl.getParameter(e.UNMASKED_RENDERER_WEBGL) : null; });
  const files = Object.entries(bytes).map(([id, b]) => [urls[id], b]).filter(([u]) => u);
  results[name] = { tti_ms: tti, renderer, tour: samples, explore: ex, files, total_bytes: files.reduce((a, [, b]) => a + b, 0) };
  await page.close();
}
await browser.close();
fs.writeFileSync(`${out}/measure.json`, JSON.stringify(results, null, 1));
for (const [k, r] of Object.entries(results)) {
  const med = (a) => { const v = a.map((s) => s.fps).filter((x) => x > 0).sort((x, y) => x - y); return v[Math.floor(v.length / 2)]; };
  console.log(k, 'tti', r.tti_ms, 'ms; bytes', r.total_bytes, '; tour median fps', med(r.tour.slice(2)), '; explore median fps', med(r.explore), '; renderer', r.renderer);
}
