# 3D view: performance record

Page: the 3D view of the merged map page (`docs/index.html`, 2D | 3D switch). The renderer is an ES module, `docs/3d/app.js`, that the page loads on the first switch to 3D and mounts in the map container (`mount(container, opts)`; the interface is at the top of `scripts/3d/src/main.js`). `docs/3d/index.html` becomes a redirect to `../?view=3d`. Until the merged page is wired, the module is measured through `scripts/3d/dev.html`, which mounts it the same way.
Measured on 2026-12-11 (fifth pass: sizes, start-up time and frame cost re-measured after the house-style v2 restyle; Lighthouse and the `?perf=1` orbit are from earlier passes and were not re-run) against the real-data build (`python scripts/3d/build_3d.py`, stats `775d35bfc19c` = first 12 hex of the SHA-256 of `outputs/summary.json`), served by `scripts/3d/serve.mjs` on 127.0.0.1:3913 with gzip, the way GitHub Pages serves it.

## Budget vs. measured

Each number says who measured it: **gis-3d** (the 3D builder, on Max's PC), **QA** (re-measured independently) or **EST** (an estimate, not a measurement).

| Budget | Target | Measured | By |
|---|---|---|---|
| First load, compressed, no basemap | ≤ 2.5 MB | **219 KB**: the 3D chunk the page loads on the first switch to 3D (219,908 B by gzip, after the ground-rings, key and pipeline round; 215,798 B for the standalone page after the phone round). v2 dropped the 22.6 KB web font | gis-3d; QA's gzip of the earlier v2 files agreed within 0.1% |
| Interactive, mid phone on 4G | < 3 s | **FAILED on a real phone: 4.86 s** to the first 3D frame on Max's iPhone (before the phone round, see below). Simulated: 1.56 s (puppeteer, 4× CPU, 1.6 Mbps / 150 ms), which missed the phone's real cost. **After the phone round: not yet re-measured on a phone** | Max (iPhone); gis-3d (simulated) |
| Desktop frame rate | 60 fps | **56 fps** median over the `?perf=1` orbit (17.9 ms median, 18.1 ms p95; capped by the display's refresh); GPU frame cost **0.5 ms** median (1440×900, MSAA 4×), 1.0 ms at 2880×1800 | gis-3d |
| Mid-phone frame rate | ≥ 30 fps | **30 fps on Max's iPhone** (orbit median 33 ms, p95 35 ms) at 603×1071 px, DPR 3, the governor at 50% resolution, mid tier. Meets the target, but only at half resolution | Max (iPhone, `?perf=1`) |

There is no third-party basemap at all, so the "excluding basemap tiles" exception is never used.

## Embedded module (2026-12-11, gis-3d, before the page shell is wired)

Measured through `scripts/3d/dev.html` (repo root served by `scripts/3d/serve.mjs`), so the page's own HTML and 2D map are not counted. The 3D chunk is what a visitor downloads on the first switch to 3D:

| What | Result |
|---|---|
| 3D chunk, compressed | **219,908 B**: `app.js` 36,680 (gzip) + `scene.bin.gz` 72,456 + `dem512.webp` 110,772. Budget for the chunk ≤ 2.5 MB. Desktop high tier also fetches `dem1024.webp` (326,256 B) 3 s after the first frame |
| Mount to interactive, simulated mid phone (4× CPU, 1.6 Mbps / 150 ms, 412×915, DPR 2.625) | **2.11 s** from page load (1.99 s before the ground rings, arcs, key and pipeline markers), including the harness page and the module fetch. Was 1.56 s for the standalone page, which fetched data in parallel with the script; the shell can win this back by prefetching `scene.bin.gz` when the 2D map is idle |
| Mount to first frame, desktop (RTX 4070 SUPER, 1280×800) | **178 ms** (`?perf=1`: decoded 49, mesh 61, elevation 156, core shaders 163, first frame 191, all shaders 364 ms since load) |
| Orbit, desktop (`?perf=1`, 120 Hz display) | 1,192 frames, median 8.3 ms, p95 8.4 ms (120 fps), JS 0.1 ms/frame |
| Frame cost (`__bench(150)`) | desktop 2.7 ms median on the first pass (includes shader warm-up), 0.5 ms extruded; HiDPI 0.9 ms; mobile profile 1.9 ms |
| Idle | 1 draw in 2 s with nothing moving (a pending pick read-back) |
| Software GPU (SwiftShader) | `mount()` rejects with `Error('webgl')` and removes its DOM, so the page stays in 2D |
| Reduced motion, `intro` asked for | no fly-in, camera still after 1.5 s; `flyTo` jumps; the tour does not autoplay (still on 1 / 5 after 9 s) |
| `pause()` / `resume()` / `destroy()` | keys do nothing while paused; `destroy()` removes the DOM, listeners and debug hooks and releases the GL context |
| `getView()` round trip | mounted at 36.25, −94.17, zoom 10 → `getView()` returned 36.25, −94.17, zoom 10 |
| Grab-style pan | the ground point under the pointer at Shift + drag start lands within 1 px of the pointer at the end |
| Zoom toward the pointer | the ground point under the pointer stays within 1 px over 5 wheel steps, at four camera angles |
| Tour step 5 (The sites) at 375×812 | all 10 sites light in turn with their arcs, and every ring and number chip sits above the tour card (top 501) |
| Site rings and stems | checked at default, steep (pitch 1.5), low (0.22) and side views, desktop and 375 px: the chip sits on its stem past the ring's far edge and never covers the ring; the ring keeps its size on screen at every zoom and grows once on selection |
| Arcs | only the selected or hovered site's arcs show (`arcOn` 0,0,1,0,… with site 3 selected in the merged page); dropped with the business ranking (2026-12-11); drawn in once, no looping animation |
| Key | a chip in the canvas's bottom-left corner on desktop (left 408 px when the page's side panel is there), opening upward; in the ⋯ list on phones. At 1024, 1280, 1440 and 375 the chip and panel overlap none of the tools row, side panel, hint, help button or map attribution; it opens and closes (focus moves to its ×, Escape closes); `legendHTML` lists everything drawn beyond the shared ramp |
| Pipeline (merged page, layer switched on) | 8 projects drawn as the 2D diamonds (2 opened, 1 land only, 4 approved, 1 announced); a click selects the project (`?pipe=P8`, the page shows its card); switching the layer off removes them |
| Inside the merged page (lead's 04da34d shell, `/?view=3d`) | mounts, the intro lands on the 2D map's centre and zoom, the legend shows the distance ramp, and the tour opens from "Take the 3D tour" with no console errors (checked in Chrome at desktop and 375 px) |
| `setView`, `select(null)`, `helpItems` | `setView` round-trips (36.07, −94.16, zoom 12), `select(null)` clears the highlight, 7 help lines |

**Not yet measured:** the iPhone again (Max's 4.86 s first frame was the standalone page before the phone round), and the module inside the merged page.

## Bytes per file (compressed, as transferred)

| File | Bytes | Loaded |
|---|---|---|
| `app.js` (whole renderer and UI as one ES module, esbuild-minified; the page loads it on the first switch to 3D) | 36,680 | on the first switch to 3D |
| `data/scene.bin.gz` (tracts, triangles, roads, lakes, stores, candidates, all attributes) | 72,456 | on the first switch to 3D |
| `data/dem512.webp` (elevation, lossless) | 110,772 | on the first switch to 3D |
| **3D chunk total** | **219,908** | |
| `data/dem1024.webp` (sharper terrain, desktop only, skipped on Save-Data) | 326,256 | on idle, after the intro |
| `preview.jpg` (social card, not loaded by the page) | 89,601 | never |

Raw (uncompressed) sizes: `app.js` 103,302 B; `scene.bin.gz` 72,456 B on disk. A server that doesn't gzip JS (some local preview servers) sends about 276 KB for the chunk; GitHub Pages gzips it, giving the 219 KB above. (Sizes as of the ground-rings, key and pipeline round.)

## Lighthouse 12 (headless Chrome, default throttling)

| Run | Performance | Accessibility | Best practices | FCP | LCP | TBT | Speed Index | CLS |
|---|---|---|---|---|---|---|---|---|
| Mobile, run 1 | 83 | 100 | 100 | 1.4 s | 2.1 s | 590 ms | 2.9 s | 0.001 |
| Mobile, run 2 | 97 | 100 | 100 | 0.9 s | 2.1 s | 150 ms | 2.5 s | 0.001 |
| Mobile, run 3 | 97 | — | — | — | 2.3 s | 150 ms | — | — |
| Mobile, run 4 | 98 | — | — | — | 2.3 s | 60 ms | — | — |
| Desktop | 100 | 100 | 100 | 0.3 s | 0.5 s | 0 ms | 0.8 s | 0.014 |

The median mobile score is 97. Both exit-bar targets hold on every run: mobile LCP 2.1–2.3 s (≤ 2.5 s) and CLS ≤ 0.014 (≤ 0.1). The LCP element is the page title (text), so it doesn't wait for any data.

The score varies with total blocking time, which swings between runs from 60 to 590 ms. Every run has one long task of 0.2–0.8 s about 0.6–0.7 s in, while the WebGL context is created and the first shaders compile; whether Lighthouse counts it depends on whether it lands before or after first paint. Earlier passes the same day: 95 / 98, then 93 / 97. The only opportunity Lighthouse still lists is cache lifetime, which GitHub Pages sets (10 minutes) and the page can't change.

## The `?perf=1` meter (for anyone to re-measure)

Open `…/3d/?perf=1`. The page skips the intro, waits 1 s after the first 3D frame, then orbits a quarter turn over 10 s and shows a panel with:
* **First paint**: the browser's first-contentful-paint time.
* **Data loaded**: when `scene.bin.gz` has arrived and been decoded.
* **First 3D frame (interactive)**: the first rendered frame after the elevation and scene are on the GPU. Input works from this point on.
* **10 s orbit**: frame count, median and p95 interval between frames (this includes the display's refresh cap), median fps, and the median JavaScript time per frame.
* **Settings**: canvas pixels, device pixel ratio, resolution scale, quality tier, MSAA, and the GPU name.

"Copy as JSON" copies the result, and `window.__perfResult` holds the same object. The resolution governor stays on, as it is for visitors, and the panel shows the scale it settled at.

To reproduce the throttled-phone numbers in desktop Chrome or the in-app browser:
1. Open DevTools, then Performance settings (the gear): CPU 4× slowdown, Network "Fast 4G" (or Slow 4G for the budget case).
2. In the device toolbar, pick a 412×915 phone at DPR 2.625.
3. Check "Disable cache" in the Network tab, then load `…/3d/?perf=1`.

The CPU slowdown doesn't slow the GPU, so frame rates measured this way are still a desktop GPU's.

| Run (gis-3d, 2026-12-11, headed Chrome, 1440×900, DPR 1) | First paint | First 3D frame | Orbit median / p95 | fps | JS / frame |
|---|---|---|---|---|---|
| No throttling | 404 ms | 771 ms | 17.9 / 18.1 ms | 56 | 0.2 ms |
| CPU 4× (warm cache) | 136 ms | 408 ms | 17.9 / 18.1 ms | 56 | 0.8 ms |

**QA, 2026-12-11 (commit 02ca4ac), 1024×768, DPR 2, unthrottled, localhost:** load marks only. Scene fetched at 186 ms, decoded 187 ms, scene built 199 ms, elevation on the GPU 218 ms. Frame timing could not be measured: QA's browser pane was hidden, so the browser starved it of frames (5 frames in 24 s) and the orbit never finished. That is the environment, not the page.

### First real-device measurement: Max's iPhone, 2026-12-11 (live site, before the phone round)

Read off Max's screen by Master. Apple GPU, 603×1071 canvas, DPR 3, resolution governor at 50%, mid tier, MSAA off.

| First paint | Data loaded | First 3D frame | Orbit median / p95 | fps |
|---|---|---|---|---|
| 267 ms | 396 ms | **4,863 ms** (budget < 3 s: **fails**) | 33 / 35 ms | 30 |

Max also reported "so many pop ups and the map never stops spinning": the perf panel, a tract card and the tour card were stacked over most of the map, and the top buttons were cut off ("Resu…").

**What the phone round changed** (gis-3d; the effect on a real phone is **not yet measured**):
* Start-up: about 4.5 s passed between the data arriving and the first frame. Desktop Chrome and SwiftShader both reach the first frame within about 0.5 s of the data, so the cost is specific to the phone, and it can't be measured on this PC. The two most likely causes, both now removed from the path to the first frame:
  * All 20 shader programs were compiled before the first frame. Phone browsers (Safari's WebGL runs on Metal) can take hundreds of ms per program. Now only the 7 the first frame needs are compiled first. The other 13 (shadows, columns, store dots, beacons, picking, extruded tracts) compile one per idle moment afterwards, and each layer appears as its program becomes ready.
  * A wait of up to 3 s for the driver to report parallel shader compiles as finished. A browser that reports this lazily would always hit the full 3 s. The wait is now capped at 0.4 s.
  * The distance field no longer blocks the first frame (only step 2's isolines use it).
* If the first frame is more than 0.7 s away, the 2D map (already decoded) is shown under a "Building the 3D model…" note, so there is something useful to look at straight away.
* `?perf=1` now shows a start-up breakdown in ms since load: fetched, decoded, context, mesh, ui, elevation, core shaders, idmap, first frame, dist field and all shaders. Re-measuring on the iPhone will show which step was slow.
* Motion: nothing loops. The scene renders only while something changes. The tour's site step lights the sites in turn from one resting view, with no camera tour. Any touch or click on the map stops everything automatic for good (tour autoplay, flights, the `?perf=1` orbit, which then reports "stopped by a touch"). Reduced motion: no intro, no autoplay, no camera moves.
* Phone layout: the view controls sit behind one "Menu" button; the tour is a bottom sheet with × and swipe-down to close, "Done" on the last step, closed by the first touch on the map, and reopened from Menu › Tour. A tract or site card replaces the sheet and closes with × or a tap on empty map. In `?perf=1` the tour sheet starts closed, and the panel has a Close button.

**To re-measure:** open `…/3d/?perf=1` on the phone, don't touch it for 12 s, then "Copy as JSON" and add a row here.

## Frame cost (`__bench(150)`, a GPU sync forced on every frame)

GPU: NVIDIA RTX 4070 SUPER through ANGLE / Direct3D 11, headless Chrome.

| Profile | Resolution | Tier | MSAA | Median | p95 |
|---|---|---|---|---|---|
| Desktop | 1440×900 | high | 4× | 0.5 ms | 0.7 ms |
| Desktop HiDPI | 2880×1800 | high | 4× | 1.0 ms | 1.2 ms |
| Mobile profile | 618×1373 (DPR capped at 1.5) | mid | off | 0.6 ms | 0.9 ms |
| Extruded-tract mode | same three | | | 0.5 / 1.0 / 0.6 ms | 0.6 / 1.2 / 0.9 ms |

(v2 is slightly cheaper than v1: the light scene has nothing emissive, so the bloom chain is skipped.)

`?fps` shows a live counter on any device. `?fixedres` turns off the governor for testing.

## Limits of these numbers

* **A phone GPU can't be emulated.** The CPU slowdown and network throttling are real; the GPU above is a desktop card. A mid phone (Adreno 6xx / Mali-G7x class) is roughly 20–40× slower at fill. That puts the mid tier at roughly 15–30 ms a frame before any adaptation.
* The page adapts at run time to cover this:
  * A time-based governor lowers the render scale from 1.0 to 0.5 when frames run long.
  * If frames are still slow at 0.5 for 5 s after the intro, it first times 3 frames forced to finish on the GPU. Only if that real cost is over 20 ms does it offer the 2D map. Otherwise the slow rate is the browser's frame delivery (a throttled preview pane, power saving), so it restores full resolution and stays quiet.
  * Gaps of more than 250 ms between frames (a background tab) are ignored.
  * Checked (gis-3d, headless Chrome): with frames artificially delivered every 70 ms on the RTX 4070 SUPER, no prompt and full resolution after 25 s. With SwiftShader forced into 3D, the prompt appears and the scale sits at 0.5.
  * Rendering only runs while something changes; nothing loops, so an idle scene costs nothing.
* **Before calling the 30 fps target met, check it on a real phone:** open `…/3d/?perf=1` and add the panel's numbers to the table above.
* Headless timings vary by ±20 % from run to run. The figures above are single runs, apart from the two mobile Lighthouse runs.

## Fallback, reduced motion and keyboard (verified 2026-12-11, headless Chrome)

| Check | Result |
|---|---|
| Software GPU (SwiftShader, `--use-angle=swiftshader`), default URL | Standalone page (before embedding): falls back to the 2D SVG map with the note "Your browser or device can't show the 3D view, so this is the 2D map." Embedded module: `mount()` rejects with `Error('webgl')` and the page stays in 2D |
| Same, 3D forced with `?3d` | 214 ms/frame; the governor drops to 0.50 scale within 9 s and offers the 2D map |
| `prefers-reduced-motion: reduce` | Embedded module: no intro, no camera moves, the tour does not autoplay and its steps jump straight to each view |
| Keyboard only | Embedded module: with the map focused, arrows rotate and tilt, W A S D pan, + and − zoom, R resets, Esc closes the tour or help or clears the selection; the pins, Tour, reset, help and option buttons are real buttons |

## What makes it light and fast

**No map library.** The renderer is about 2,000 lines of WebGL2 written for this page: 34 KB gzipped (including the `?perf=1` meter). MapLibre alone would be about 455 KB.

**Data, packed at build time** (`scripts/3d/build_scene.py`):
* Geometry is simplified with Visvalingam weighting and kept topology-safe (mapshaper). Intervals: tracts 50 m, roads 60 m, lakes 90 m.
* Triangulation is done once offline (constrained Delaunay in shapely). The triangle indices reuse the outline vertices, so no vertex is stored twice.
* Coordinates are quantised to int16 in a local metric frame, delta-coded per channel, then gzipped. The browser inflates them with the native `DecompressionStream`, so no decompression library is needed.
* Only the attributes the page displays are shipped. They go in one JSON header inside the same file, so the first load is a single request.
* Elevation comes from 42 terrain tiles, mosaicked once, quantised to 1 m and flattened outside the two counties. It is stored as lossless 16-bit-in-RG WebP: 111 KB at 512², 326 KB at 1024².

**Loading:**
* The WebGL context is created by a tiny inline script before first paint.
* The data and the elevation start downloading from `<link rel=preload>`; `app.js` comes from `modulepreload` and is imported after first paint.
* Elevation decoding and the distance-to-store field run in an inline Web Worker, with a main-thread fallback.
* Shaders compile one per task (`scheduler.yield`); `KHR_parallel_shader_compile` is polled where available.
* The data tables are built only when first opened.
* The sharper elevation grid loads on idle, after the intro, on desktop only and not under Save-Data.

**Rendering:**
* One terrain grid. Its size is set by tier: 400², 288² or 192².
* The choropleth, the tract outlines, water and the hover highlight are read from a GPU-rendered tract-ID map instead of from extra geometry.
* The shadow map is cached and redrawn only when the light or the geometry changes. It uses 3×3 PCF on the high tier.
* Hex columns are instanced. Lines are instanced quads of constant screen width.
* Bloom (a dual-filter chain over an emissive mask in alpha) is still in the renderer but off in the v2 light style, so it costs nothing.
* MSAA runs on the high tier only. The DPR is capped at 2 on desktop and 1.5 on phones.
* Picking renders one pixel into a 1×1 target and reads it back asynchronously (PBO plus fence), so the GPU never stalls.
* Rendering is on demand: it stops when nothing moves and when the tab is hidden (`visibilitychange`).

**Fallbacks and accessibility:**
* The SVG 2D map is used when:
  * there is no WebGL2;
  * `failIfMajorPerformanceCaveat` fails, or the renderer string reports a software renderer (SwiftShader, llvmpipe);
  * the device reports 2 GB of memory or less, or 2 cores or fewer;
  * the URL has `?2d`.
* `?3d` forces the 3D view.
* Motion (house style v2): one 1.2 s intro camera move; every later camera move and data transition is capped at 1.2 s; UI transitions 200–250 ms; no pulse loops, no flowing dashes, no camera tour of the sites. Any touch on the map stops all automatic motion for good.
* `prefers-reduced-motion`: no intro, no autoplay, no camera moves, no UI transitions; the page starts on step 1.
* Keyboard:
  * arrows orbit, WASD pans, +/− zoom;
  * R resets, 2 toggles the flat map;
  * PageUp/PageDown change steps, Esc skips the intro or tour.
* "Skip intro" and "Skip tour" buttons, a visible legend, and a sortable data table with every number. Text meets contrast (Lighthouse accessibility 100).

## Data: what is real, what is placeholder

Everything is real. The page reads only the lead's outputs, `outputs/web/nwa_3d_export.json` and `outputs/summary.json`; the placeholder banner is hidden because `meta.placeholder` is false. Fields used:
* Tracts: `geoid`, `name`, `county`, `pop`, `hh_noveh`, `med_hhinc`, `dist_mi`, `dist_drive_mi` (shown as "by road"), the distance class, `la_pop` (column height), `nocar_far` (the alternative height), and the flags for urban, low income, low access (`la_uncert`), LILA and vehicle (`veh_flag`, `veh_uncert`). With the no-car height, the vehicle-flag tracts are navy and the uncertain ones hatched navy on white.
* Stores: location, name, `in_study`.
* Candidates: rank, area, new residents reached (`pop_served`, which counts only people no higher-ranked site already reaches), no-car households, score, why, `served_geoids`.
* Headline numbers in the story, all from `outputs/summary.json`: population, full grocery stores, the population beyond the cutoff and its share, the LILA tract count and population, the vehicle-flag counts, the median road-to-straight-line ratio, and the population the 10 sites would reach. No number is typed into the page; the footer shows the summary hash (`Stats 775d35bfc19c`).

The terrain is real elevation. The relief is exaggerated 4×, and the page says so.

## Sources and terms

* Elevation: [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) (Mapzen, on AWS Open Data; terrarium encoding, z11), which at this location come from USGS 3DEP. Public, no key. Fetched once at build time and self-hosted. Credited on the page as "Terrain Tiles (Mapzen, AWS Open Data) from USGS 3DEP".
* Tract boundaries, ACS and TIGER roads and water: U.S. Census Bureau (public domain).
* Stores: © OpenStreetMap contributors (ODbL), through the lead's analysis.
* Fonts: the system font stack (no web font since v2).
* Considered and not used: OpenFreeMap vector tiles (free, no key, attribution required). They weren't needed because the page draws its own roads and lakes.
* No accounts, API keys or paid services anywhere.

## Rebuild

One command, after the analysis (`run_all.py`) has written `outputs/`:

```sh
pip install -r requirements.txt -r scripts/3d/requirements-3d.txt   # plus Node.js 18+ for npx
python scripts/3d/build_3d.py          # elevation (cached), scene data, app.js
python scripts/3d/build_3d.py --js-only
```

It fails with a clear message if `outputs/web/nwa_3d_export.json` is missing. Prototype data needs an explicit `build_scene.py --placeholder` and shows a red banner.

To preview and measure:

```sh
node scripts/3d/serve.mjs docs 3913                               # http://127.0.0.1:3913/3d/
node scripts/3d/measure.mjs http://127.0.0.1:3913/3d/ <outdir>    # bytes, TTI, frame cost (needs puppeteer-core)
```

Build tools, pinned: mapshaper 0.8.21 and esbuild 0.25.12 (through npx), shapely 2.2, rasterio 1.5.2. There is no runtime dependency: `app.js` is self-contained.
