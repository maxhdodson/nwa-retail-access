"""The page shell around the map: one map area that shows either the Leaflet 2D map or the WebGL 3D view,
with one shared panel (key numbers, proposed sites, details card) and legend for both.

The 3D view is a separate ES module (docs/3d/app.js, built by scripts/3d/build_3d.py). The page loads it only
when someone first switches to 3D, so the first load stays as light as the 2D map alone. Its contract:

    const h = await (await import('./3d/app.js')).mount(container, {
        view: {lat, lon, zoom}, selected: {type:'site', rank} | {type:'tract', geoid} | null,
        onSelect(sel), onStruggle(), reducedMotion})       // rejects with Error('webgl') without WebGL
    h.select(sel)  h.flyTo(sel, {left, top})  h.setView({lat, lon, zoom})  h.getView() -> {lat, lon, zoom}
    h.pause()  h.resume()  h.destroy()  h.legendHTML
"""
from __future__ import annotations

CSS = """
      #mapwrap{position:relative;height:86vh;min-height:440px;overflow:hidden;background:#EEF0F3}
      #view3d{position:absolute;inset:0;visibility:hidden}
      #mapwrap.is3d #view3d{visibility:visible} #mapwrap.is3d .folium-map{visibility:hidden}
      .v3-loading{position:absolute;inset:0;z-index:1;display:none;place-items:center;font:500 14px var(--text);
                  color:var(--gray2)}
      #mapwrap.loading3d .v3-loading{display:grid}
      /* 2D | 3D segmented switch */
      .seg{position:absolute;top:12px;right:12px;z-index:650;display:flex;gap:2px;padding:3px;border-radius:12px;
           background:rgba(255,255,255,.96);border:1px solid rgba(0,0,0,.08);
           box-shadow:0 1px 2px rgba(4,30,66,.06),0 8px 28px rgba(4,30,66,.12)}
      @supports ((-webkit-backdrop-filter:blur(1px)) or (backdrop-filter:blur(1px))){
        .seg{background:rgba(255,255,255,.78);-webkit-backdrop-filter:saturate(180%) blur(20px);
             backdrop-filter:saturate(180%) blur(20px)}}
      .seg button{appearance:none;border:0;background:none;min-width:54px;height:36px;padding:0 14px;border-radius:9px;
                  font:600 13px/36px var(--text);color:var(--gray2);cursor:pointer;
                  transition:background .2s var(--ease),color .2s var(--ease)}
      .seg button:hover{color:var(--navy)}
      .seg button[aria-pressed=true]{background:var(--navy);color:#fff}
      .leaflet-top.leaflet-right{top:56px}
      /* shared panel: key numbers, proposed sites, details card */
      .side{top:12px;left:12px;width:372px;box-sizing:border-box;overflow:auto;overscroll-behavior:contain}
      .sh{font:600 13px/1.3 var(--text);color:var(--gray2);margin:16px 0 4px}
      .sites{list-style:none;margin:0 -8px;padding:0}
      .sites button{display:flex;gap:10px;align-items:center;width:100%;text-align:left;border:0;background:none;
                    padding:6px 8px;border-radius:10px;cursor:pointer;color:var(--navy);font:13px/1.3 var(--text);
                    transition:background .15s var(--ease)}
      .sites button:hover{background:rgba(4,30,66,.05)}
      .sites button[aria-current=true]{background:#E8F1FA}
      .sites .chip{flex:none}
      .sites b{display:block;font-weight:600}
      .sites small{display:block;color:var(--gray2);font-size:12px;font-variant-numeric:tabular-nums}
      .back{appearance:none;border:0;background:none;padding:8px 0;margin:8px 0 2px;color:var(--blue);
            font:600 13px var(--text);cursor:pointer}
      .back::before{content:"";display:inline-block;width:6px;height:6px;border-left:2px solid currentColor;
                    border-bottom:2px solid currentColor;transform:rotate(45deg);margin:0 7px 1px 2px}
      #card{font-size:13px;line-height:1.5;font-variant-numeric:tabular-nums;color:var(--ink)}
      #card h3{font:700 16px/1.25 var(--display);letter-spacing:-.01em;color:var(--navy);margin:0 0 10px;
               display:flex;gap:8px;align-items:center}
      #card > b:first-child{display:block;font:700 16px/1.25 var(--display);color:var(--navy);margin-bottom:4px}
      .facts{margin:0 0 10px}
      .facts div{display:flex;justify-content:space-between;gap:12px;padding:6px 0;border-bottom:1px solid var(--hair)}
      .facts dt{color:var(--gray2)} .facts dd{margin:0;font-weight:600;text-align:right;color:var(--navy)}
      .site-icon.sel .site-pin{transform:scale(1.25);box-shadow:0 0 0 2px #fff,0 0 0 4.5px var(--blue)}
      .legend .extra3d:empty,#mapwrap.is3d .legend .ramp2d,#mapwrap:not(.is3d) .legend .extra3d{display:none}
      .credit3d{display:none;position:absolute;right:0;bottom:0;z-index:640;font:11px/1.5 var(--text);
                color:var(--ink);background:rgba(255,255,255,.8);padding:0 6px}
      #mapwrap.is3d .credit3d{display:block}
      .panel.toast{left:50%;bottom:24px;transform:translateX(-50%);z-index:680;display:flex;gap:12px;
                   align-items:center;padding:10px 12px 10px 16px;width:max-content;max-width:calc(100% - 24px);
                   box-sizing:border-box;font:13px/1.4 var(--text)}
      .panel.toast[hidden]{display:none}
      .toast button{border:0;background:var(--blue);color:#fff;border-radius:9px;min-height:32px;padding:0 12px;
                    font:600 13px var(--text);cursor:pointer;white-space:nowrap}
      @media (max-width:640px){
        #mapwrap{height:80vh}
        .side{width:auto;right:132px;padding:10px 12px}
        .side[open]{right:12px;z-index:670;max-height:62%}
        .seg button{min-width:48px;padding:0 12px}
      }
"""

JS = r"""
    <script>
    document.addEventListener('DOMContentLoaded', function () {
      var map = __MAP__, tracts = __TRACTS__, SITES = __SITES__, HAS3D = __HAS3D__;
      var wrap = document.getElementById('mapwrap'), c = map.getContainer();
      wrap.prepend(c);  // folium writes the map div last; it goes into the shared map area
      var $ = function (s) { return wrap.querySelector(s); };
      var side = $('#side'), legend = $('.legend'), legendBtn = $('.legend-btn'), v3 = $('#view3d'),
          listView = $('#sites-view'), cardView = $('#card-view'), card = $('#card'), toastEl = $('#toast');
      var phone = matchMedia('(max-width:640px)');
      var reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
      L.control.zoom({position: 'topright'}).addTo(map);
      L.control.scale({position: 'bottomright', imperial: true, metric: false}).addTo(map);

      // ---- candidate sites, drawn here so 2D and 3D share one list, one card and one selection
      var siteLayer = L.layerGroup().addTo(map), pins = {};
      SITES.forEach(function (s) {
        L.circle([s.lat, s.lon], {radius: 1609.34, color: '__NAVY__', weight: 1.5, dashArray: '6 4', fill: true,
                                  fillColor: '__NAVY__', fillOpacity: .05, interactive: false}).addTo(siteLayer);
        pins[s.rank] = L.marker([s.lat, s.lon], {
            icon: L.divIcon({html: '<div class="site-pin">' + s.rank + '</div>', iconSize: [26, 26],
                             iconAnchor: [13, 13], className: 'site-icon'}),
            zIndexOffset: (20 - s.rank) * 100})  // rank 1 on top where pins overlap
          .bindTooltip('<b>Site #' + s.rank + ': ' + s.place + '</b> &middot; ' + s.reach +
                       ' new residents reached<br><span class="muted">Click for details</span>')
          .on('click', function (e) { L.DomEvent.stopPropagation(e); select({type: 'site', rank: s.rank}); })
          .addTo(siteLayer);
      });
      __LC__.addOverlay(siteLayer, 'Top 10 candidate sites');

      // ---- tracts: a click opens the shared card instead of a map popup
      var byGeoid = {};
      tracts.eachLayer(function (l) {
        var g = l.feature.properties.geoid;
        byGeoid[g] = l;
        l.on('click', function (e) { L.DomEvent.stopPropagation(e); select({type: 'tract', geoid: g}); });
        l.on('mouseout', function () { if (hiTract === l) l.setStyle(HI); });  // hover reset keeps the selection
      });
      map.on('click', function () { select(null); });

      // ---- selection: one state for both views
      var sel = null, view = '2d', h3 = null, hiTract = null, HI = {weight: 3.5, color: '__BLUE__'};
      function site(r) { return SITES[r - 1]; }
      function valid(s) {
        return s && ((s.type === 'site' && site(s.rank)) || (s.type === 'tract' && byGeoid[s.geoid])) ? s : null;
      }
      function mark() {
        Object.keys(pins).forEach(function (r) {
          var el = pins[r].getElement();
          if (el) el.classList.toggle('sel', !!sel && sel.type === 'site' && sel.rank == r);
        });
        if (hiTract) { tracts.resetStyle(hiTract); hiTract = null; }
        if (sel && sel.type === 'tract') { hiTract = byGeoid[sel.geoid]; hiTract.setStyle(HI); }
        listView.querySelectorAll('button[data-rank]').forEach(function (b) {
          b.setAttribute('aria-current', String(!!sel && sel.type === 'site' && sel.rank == b.dataset.rank));
        });
      }
      function showCard() {
        if (sel) {
          card.innerHTML = sel.type === 'site' ? site(sel.rank).card : byGeoid[sel.geoid].feature.properties.pop_html;
          if (phone.matches) legend.classList.remove('show');
          side.open = true;
        }
        listView.hidden = !!sel; cardView.hidden = !sel;
        fitSide();
      }
      // the part of the map the panel covers, so a fly-to lands in the open part
      function inset() {
        if (!side.open) return {left: 0, top: 0};
        var r = side.getBoundingClientRect(), w = wrap.getBoundingClientRect();
        return phone.matches ? {left: 0, top: r.bottom - w.top} : {left: r.right - w.left, top: 0};
      }
      function fly2d(s, instant) {
        var i = inset(), ll, z;
        if (s.type === 'site') { ll = L.latLng(site(s.rank).lat, site(s.rank).lon); z = Math.max(map.getZoom(), 13); }
        else {
          var b = byGeoid[s.geoid].getBounds(); ll = b.getCenter();
          z = Math.min(map.getBoundsZoom(b, false, L.point(i.left + 48, i.top + 48)), 14);
        }
        var to = map.unproject(map.project(ll, z).subtract([i.left / 2, i.top / 2]), z);
        if (instant || reduced) map.setView(to, z, {animate: false}); else map.flyTo(to, z, {duration: .8});
      }
      function select(s, o) {
        o = o || {};
        sel = valid(s); mark(); showCard(); syncUrl();
        if (h3 && !o.from3d) { if (sel && o.fly) h3.flyTo(sel, inset()); else h3.select(sel); }
        if (sel && o.fly && view === '2d') fly2d(sel, o.instant);
      }
      listView.querySelectorAll('button[data-rank]').forEach(function (b) {
        b.addEventListener('click', function () { select({type: 'site', rank: +b.dataset.rank}, {fly: true}); });
      });
      cardView.querySelector('.back').addEventListener('click', function () {
        var r = sel && sel.type === 'site' ? sel.rank : 0;
        select(null);
        var b = r && listView.querySelector('button[data-rank="' + r + '"]');
        if (b) b.focus({preventScroll: false});
      });
      document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && sel) select(null); });

      // ---- panel and legend: the panel stops above the legend; on phones only one is open at a time
      function fitSide() {
        if (phone.matches) { side.style.maxHeight = ''; return; }
        // only a legend or legend pill on the left (below 1000 px) limits the panel's height
        var low = [legend, legendBtn].filter(function (e) { return e.offsetParent && e.offsetLeft < side.offsetLeft + side.offsetWidth; })[0];
        var below = low ? wrap.clientHeight - low.offsetTop + 12 : 12;
        side.style.maxHeight = Math.max(160, wrap.clientHeight - 12 - below) + 'px';
      }
      legendBtn.addEventListener('click', function () {
        legend.classList.toggle('show');
        if (phone.matches && legend.classList.contains('show')) side.open = false;
        fitSide();
      });
      side.addEventListener('toggle', function () {
        if (side.open && phone.matches) legend.classList.remove('show');
      });
      window.addEventListener('resize', fitSide);
      if (phone.matches) side.removeAttribute('open');

      // ---- 2D | 3D: the 3D module and its data load only on the first switch
      var seg = wrap.querySelectorAll('.seg button'), modP = null, busy = false, extra3d = $('.extra3d');
      function load3d() { return modP || (modP = import('./3d/app.js')); }
      function pressed(v) { seg.forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.view === v)); }); }
      function toast(msg, act, fn) {
        toastEl.textContent = msg;
        if (act) {
          var b = document.createElement('button'); b.type = 'button'; b.textContent = act;
          b.addEventListener('click', function () { toastEl.hidden = true; fn(); }); toastEl.appendChild(b);
        }
        toastEl.hidden = false; clearTimeout(toast.t);
        toast.t = setTimeout(function () { toastEl.hidden = true; }, act ? 12000 : 7000);
      }
      function struggle() {
        if (view === '3d') toast('The 3D view is running slowly on this device.', 'Switch to 2D', function () { setView('2d'); });
      }
      function here() { var m = map.getCenter(); return {lat: m.lat, lon: m.lng, zoom: map.getZoom()}; }
      async function setView(v) {
        if (v === view || busy) return;
        busy = true;
        try {
          if (v === '3d') {
            pressed('3d'); wrap.classList.add('is3d', 'loading3d');
            try {
              if (!h3) {
                var m = await load3d();
                if (typeof m.mount !== 'function') throw new Error('module');
                h3 = await m.mount(v3, {view: here(), selected: sel, reducedMotion: reduced, onStruggle: struggle,
                                        onSelect: function (s) { select(s, {from3d: true}); }});
                extra3d.innerHTML = h3.legendHTML || '';
              } else { h3.resume(); if (h3.setView) h3.setView(here()); h3.select(sel); }
              view = '3d';
            } catch (e) {
              wrap.classList.remove('is3d'); pressed('2d');
              if (!(e && e.message === 'webgl')) modP = null;  // a failed download can be tried again
              toast(e && e.message === 'webgl'
                ? 'This browser can’t draw the 3D view (WebGL is off), so the map stays in 2D.'
                : 'The 3D view didn’t load, so the map stays in 2D. Try again in a moment.');
            } finally { wrap.classList.remove('loading3d'); }
          } else {
            if (h3) {
              var g = h3.getView && h3.getView();
              h3.pause();
              if (g) map.setView([g.lat, g.lon], Math.max(9, Math.min(16, g.zoom)), {animate: false});
            }
            view = '2d'; wrap.classList.remove('is3d'); pressed('2d'); map.invalidateSize();
          }
        } finally { busy = false; syncUrl(); fitSide(); }
      }
      if (HAS3D) {
        seg.forEach(function (b) { b.addEventListener('click', function () { setView(b.dataset.view); }); });
        ['pointerenter', 'focus'].forEach(function (ev) { seg[1].addEventListener(ev, function () { load3d().catch(function () { modP = null; }); }, {once: true}); });
      }

      // ---- the address reflects the view and the selection, so any state can be shared or linked
      function syncUrl() {
        var q = new URLSearchParams(location.search);
        ['view', 'site', 'tract'].forEach(function (k) { q.delete(k); });
        if (view === '3d') q.set('view', '3d');
        if (sel) q.set(sel.type, sel.type === 'site' ? sel.rank : sel.geoid);
        var s = q.toString(), h = location.hash === '#3d' ? '' : location.hash;
        history.replaceState(null, '', location.pathname + (s ? '?' + s : '') + h);
      }

      // ---- "How I built this": collapsed on phones unless linked
      var how = document.getElementById('how-i-built-this');
      if (phone.matches && location.hash !== '#how-i-built-this') how.removeAttribute('open');
      function showHow() { how.open = true; how.scrollIntoView({block: 'start'}); }
      if (location.hash === '#how-i-built-this') requestAnimationFrame(showHow);  // after the map is laid out
      window.addEventListener('hashchange', function () { if (location.hash === '#how-i-built-this') showHow(); });

      // ---- first view: the two counties, clear of the panel on wide screens
      map.invalidateSize(); fitSide();
      var left = !phone.matches && side.open ? side.offsetWidth + 24 : 12;
      map.fitBounds(__BOUNDS__, {paddingTopLeft: [left, 12], paddingBottomRight: [12, 12]});
      var q = new URLSearchParams(location.search);
      if (q.get('site')) select({type: 'site', rank: +q.get('site')}, {fly: true, instant: true});
      else if (q.get('tract')) select({type: 'tract', geoid: q.get('tract')}, {fly: true, instant: true});
      if (HAS3D && (q.get('view') === '3d' || location.hash === '#3d')) setView('3d');
    });
    </script>"""
