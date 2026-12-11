"""The page shell around the map (house style v2.1, helpers/design/MAP_STYLE.md section 10): one map area that
shows either the Leaflet 2D map or the WebGL 3D view, a 2D | 3D switch, and one shared panel (key numbers, then
Overview / Proposed sites / Legend tabs, and a details view) for both. On desktop the panel floats on the left;
below 1000 px it is a bottom sheet.

The 3D view is a separate ES module (docs/3d/app.js, built by scripts/3d/build_3d.py). The page loads it only
when someone first switches to 3D, so the first load stays as light as the 2D map alone. Its contract:

    const h = await (await import('./3d/app.js')).mount(container, {
        view: {lat, lon, zoom}, selected: {type:'site', rank} | {type:'tract', geoid} | null,
        onSelect(sel), onStruggle(), reducedMotion, intro})   // resolves after the first frame;
                                                               // rejects with Error('webgl') without WebGL2
    h.select(sel)  h.flyTo(sel, {left, top, bottom})  h.setView({lat, lon, zoom})  h.getView() -> {lat, lon, zoom}
    h.pause()  h.resume()  h.destroy()  h.legendHTML  h.helpItems  h.startTour()
    container fires 'legendchange' when legendHTML changes
    optional: h.setLens(lens, ranks)  h.setPipeline([{id, lat, lon, kind, label}])  selected may be {type:'pipe', id}
    the shell fires 'sheetchange' on the container with {detent, inset} when the phone sheet changes height,
    and after a 3D tap that raises the sheet it calls h.flyTo(sel, inset) to frame the selection above it
"""
from __future__ import annotations

import html

CSS = """
      #mapwrap{position:relative;height:86vh;min-height:480px;overflow:hidden;background:#EEF0F3;--peek:0px}
      .folium-map{transition:opacity .25s var(--ease)}
      #view3d{position:absolute;inset:0;z-index:1;visibility:hidden;opacity:0;pointer-events:none;
              transition:opacity .25s var(--ease)}
      #mapwrap.loading3d #view3d,#mapwrap.is3d #view3d{visibility:visible}
      #mapwrap.is3d #view3d{opacity:1;pointer-events:auto}
      #mapwrap.only3d .folium-map{visibility:hidden}
      /* 2D | 3D: iOS segmented control, top centre; 32 px to see, 44 px to hit */
      .seg{position:absolute;top:16px;left:50%;transform:translateX(-50%);z-index:650;display:flex;padding:2px;
           border-radius:999px;background:rgba(255,255,255,.96);border:1px solid rgba(0,0,0,.08);
           box-shadow:0 1px 2px rgba(4,30,66,.06),0 4px 14px rgba(4,30,66,.10)}
      @supports ((-webkit-backdrop-filter:blur(1px)) or (backdrop-filter:blur(1px))){
        .seg{background:rgba(255,255,255,.78);-webkit-backdrop-filter:saturate(180%) blur(20px);
             backdrop-filter:saturate(180%) blur(20px)}}
      .seg .thumb{position:absolute;top:2px;left:2px;width:56px;height:26px;border-radius:999px;background:#fff;
                  box-shadow:0 1px 3px rgba(4,30,66,.18);transition:transform .2s var(--ease)}
      .seg[data-view="3d"] .thumb{transform:translateX(56px)}
      .seg button{position:relative;width:56px;height:26px;padding:0;border:0;background:none;border-radius:999px;
                  font:600 13px/26px var(--text);color:var(--gray2);cursor:pointer;transition:color .2s var(--ease)}
      .seg button::after{content:"";position:absolute;inset:-9px 0}
      .seg button[aria-checked=true]{color:var(--navy)}
      .seg .spin{display:none;position:absolute;right:4px;top:8px;width:8px;height:8px;border-radius:50%;
                 border:2px solid #C7C7CC;border-top-color:var(--navy);animation:spin .8s linear infinite}
      .seg.loading .spin{display:block}
      @keyframes spin{to{transform:rotate(360deg)}}
      .leaflet-top .leaflet-control{margin-top:16px} .leaflet-right .leaflet-control{margin-right:16px}
      /* the one shared panel: left on desktop, a bottom sheet below 1000 px */
      .panel.side{top:16px;left:16px;width:360px;max-height:calc(100% - 32px);box-sizing:border-box;padding:0 16px;
                  display:flex;flex-direction:column;overflow:hidden}
      .grab{display:none}
      .minbar{display:none}  /* the collapsed phone bar's button; shown only at the 'min' detent */
      .side-head{display:flex;align-items:center;gap:8px;padding:14px 0 0}
      .side-head h1{flex:1;font:700 19px/1.15 var(--display);letter-spacing:-.02em;margin:0;color:var(--navy)}
      .collapse{flex:none;width:28px;height:28px;border:0;border-radius:50%;background:none;cursor:pointer;
                position:relative;color:var(--gray2)}
      .collapse:hover{background:rgba(4,30,66,.06)}
      .collapse::before{content:"";position:absolute;left:10px;top:12px;width:7px;height:7px;
                        border-left:2px solid currentColor;border-top:2px solid currentColor;transform:rotate(45deg);
                        transition:transform .2s var(--ease)}
      .side.collapsed .collapse::before{transform:rotate(225deg);top:7px}
      .side.collapsed{width:auto;max-width:calc(100% - 32px);border-radius:22px;padding:0 8px 0 18px}
      .side.collapsed{height:44px;justify-content:center} .side.collapsed .side-head{padding:0} .side.collapsed .side-head h1{font-size:15px}
      .side.collapsed .scroll{display:none}
      .scroll{flex:1;min-height:0;overflow:auto;overscroll-behavior:contain;display:flex;flex-direction:column;
              margin:0 -16px;padding:0 16px 14px}
      .tabs{position:sticky;top:0;z-index:2;display:flex;gap:2px;padding:2px;margin:12px 0 10px;border-radius:10px;
            background:#EEEEF0;box-shadow:0 -12px 0 rgba(255,255,255,.0)}
      .tabs button{flex:1;height:30px;border:0;border-radius:8px;background:none;cursor:pointer;
                   font:600 12.5px var(--text);color:var(--gray2);transition:background .2s var(--ease),color .2s var(--ease)}
      .tabs button[aria-selected=true]{background:#fff;color:var(--navy);box-shadow:0 1px 3px rgba(4,30,66,.14)}
      .pane[hidden]{display:none}
      .pane p{margin:0 0 10px;color:var(--ink);font-size:13.5px}
      .howlink{font-weight:600;font-size:13px}
      .btn{border:0;border-radius:10px;background:var(--blue);color:#fff;min-height:36px;padding:0 14px;
           font:600 13px var(--text);cursor:pointer;margin:0 0 12px}
      .btn:hover{background:var(--blue-press)}
      .help-list{display:none;margin:4px 0 12px;padding-left:18px;font-size:13px;color:var(--ink)}
      .help-list li{margin:0 0 4px}
      /* Proposed sites */
      .sites{list-style:none;margin:0 -16px;padding:0}
      .sites li + li button{border-top:1px solid var(--hair)}
      .sites button{display:flex;gap:12px;align-items:center;width:100%;min-height:56px;padding:12px 16px;border:0;
                    background:none;text-align:left;cursor:pointer;color:var(--navy);font:13px/1.3 var(--text);
                    transition:background .15s var(--ease)}
      .sites button:hover,.sites button.hov{background:#F5F5F7}
      .sites button[aria-current=true]{background:rgba(0,113,206,.08)}
      .sites .chip{flex:none;width:24px;height:24px;font-size:12px;line-height:20px}
      .sites .txt{flex:1;min-width:0}
      .sites b{display:block;font:600 15px/1.25 var(--text);color:var(--navy)}
      .sites small{display:block;color:var(--gray2);font-size:13px;margin-top:2px;font-variant-numeric:tabular-nums}
      .sites .chev{flex:none;width:7px;height:7px;border-right:2px solid #86868B;border-top:2px solid #86868B;
                   transform:rotate(45deg);margin-right:4px}
      .foot{color:var(--gray2)!important;font-size:12.5px!important;margin:10px 0 0!important}
      /* details view: a site or a tract, the same in 2D and 3D */
      .back{appearance:none;border:0;background:none;padding:6px 0;margin:0 0 6px;color:var(--blue);
            font:600 13.5px var(--text);cursor:pointer}
      .back::before{content:"";display:inline-block;width:7px;height:7px;border-left:2px solid currentColor;
                    border-bottom:2px solid currentColor;transform:rotate(45deg);margin:0 7px 1px 2px}
      #card{font-size:13px;line-height:1.5;font-variant-numeric:tabular-nums;color:var(--ink)}
      #card h3{font:700 16px/1.25 var(--display);letter-spacing:-.01em;color:var(--navy);margin:0 0 10px;
               display:flex;gap:8px;align-items:center}
      #card > b:first-child{display:block;font:700 16px/1.25 var(--display);color:var(--navy);margin-bottom:4px}
      .facts{margin:0 0 10px}
      .facts div{display:flex;justify-content:space-between;gap:12px;padding:6px 0;border-bottom:1px solid var(--hair)}
      .facts dt{color:var(--gray2)} .facts dd{margin:0;font-weight:600;text-align:right;color:var(--navy)}
      .site-icon.sel .site-pin,.site-icon.hov .site-pin{transform:scale(1.15)}
      .site-icon.sel .site-pin{box-shadow:0 0 0 2px #fff,0 0 0 5px var(--blue)}  /* 3 px blue ring */
      /* legend tab */
      .legend{font-size:12.5px;color:var(--ink)}
      .legend .extra3d:empty,#mapwrap:not(.is3d) .legend .extra3d,  /* one distance ramp: 2D and 3D share its classes */
      #mapwrap:not(.is3d) .only3d-ui,#mapwrap.is3d .only2d-ui{display:none}
      #mapwrap.is3d.mod-help .help-btn,#mapwrap.is3d.mod-help .help-pop{display:none}  /* a module with its own ? chip */
      p.fine,details.fine{font-size:11.5px;line-height:1.4;color:#5a6474;margin:4px 0}
      details.fine summary{cursor:pointer} p.rowkey{margin:2px 0 6px}
      table.cann{width:100%;border-collapse:collapse;font-size:12px;margin:4px 0 6px}
      table.cann th,table.cann td{text-align:left;padding:3px 4px;border-bottom:1px solid #e3e7ee;vertical-align:top}
      table.cann thead th{font-weight:600;color:#4a5568;font-size:11px}
      table.cann td{font-variant-numeric:tabular-nums}
      p.lede{font-weight:600;color:var(--navy);margin-top:0} h4.short-h{margin:12px 0 6px;font-size:13px}
      ol.sites.short{margin-bottom:6px}
      .rows3d{list-style:none;margin:0 0 4px;padding:0} .rows3d li{line-height:1.7}
      /* 3D rows line up with the ramp rows: a 16 px icon column and a 7 px gap; icons keep their own size (Design N9.2) */
      .legend .extra3d > div:has(> i:first-child),.rows3d li:has(> i:first-child){display:grid;
        grid-template-columns:16px 1fr;column-gap:7px;align-items:center}
      #p-legend .extra3d > div > i:first-child,#p-legend .rows3d li > i:first-child{justify-self:center;margin:0}
      /* controls help: "?" above the zoom stack */
      .help-btn{position:absolute;right:16px;bottom:120px;z-index:645;width:32px;height:32px;padding:0;
                border-radius:50%;border:1px solid rgba(0,0,0,.08);background:rgba(255,255,255,.9);cursor:pointer;
                font:600 15px/30px var(--text);color:var(--navy);box-shadow:0 1px 2px rgba(4,30,66,.06),0 4px 14px rgba(4,30,66,.12)}
      .help-btn::after{content:"";position:absolute;inset:-6px}
      .panel.help-pop{right:58px;bottom:120px;width:250px;z-index:660;padding:12px 14px;font-size:13px;color:var(--ink)}
      .help-pop[hidden]{display:none}
      .help-pop b{display:block;color:var(--navy);margin-bottom:4px}
      .help-pop ul{margin:0;padding-left:18px} .help-pop li{margin:0 0 3px}
      .credit3d{display:none;position:absolute;right:0;bottom:0;z-index:640;font:11px/1.5 var(--text);
                color:var(--ink);background:rgba(255,255,255,.8);padding:0 6px}
      #mapwrap.is3d .credit3d{display:block}
      .panel.toast{left:50%;top:60px;transform:translateX(-50%);z-index:680;display:flex;gap:12px;
                   align-items:center;padding:10px 12px 10px 16px;width:max-content;max-width:calc(100% - 32px);
                   box-sizing:border-box;font:13px/1.4 var(--text)}
      .panel.toast[hidden]{display:none}
      .toast button{border:0;background:var(--blue);color:#fff;border-radius:9px;min-height:32px;padding:0 12px;
                    font:600 13px var(--text);cursor:pointer;white-space:nowrap}
      @media (max-width:999px){
        #mapwrap{height:86vh;height:86svh}
        .seg{top:12px}
        .leaflet-top .leaflet-control{margin-top:12px} .leaflet-right .leaflet-control{margin-right:12px}
        .leaflet-bottom,.credit3d{bottom:var(--sheet-h,var(--peek))}  /* credits stay visible, just above the sheet */
        .leaflet-control-zoom,.leaflet-control-scale{transition:opacity .2s var(--ease)}
        #mapwrap.sheet-up .leaflet-control-zoom,#mapwrap.sheet-up .leaflet-control-scale{opacity:0;pointer-events:none}
        .panel.side{top:auto;left:0;right:0;bottom:0;width:auto;max-height:none;height:96px;
                    border-radius:16px 16px 0 0;border-bottom:0;transition:height .25s var(--ease);z-index:670}
        .panel.side.dragging{transition:none}
        /* collapsed: only the grabber and one title line, so the map (2D or 3D) fills the screen (Max, iPhone) */
        #mapwrap.sheet-min .panel.side{overflow:hidden}
        /* the collapsed bar is a real control (Design M11.1): "10 proposed sites" + chevron; the title returns at peek */
        #mapwrap.sheet-min .side-head h1,#mapwrap.sheet-min .side-head .lens{display:none}
        #mapwrap.sheet-min .minbar{display:flex;align-items:center;gap:6px;width:100%;min-height:28px;padding:0;border:0;
          background:none;font:600 15px/1.2 var(--text);color:var(--navy);cursor:pointer;text-align:left}
        #mapwrap.sheet-min .minbar .up{width:8px;height:8px;border:solid var(--navy);border-width:2px 0 0 2px;
          transform:rotate(45deg);margin-top:4px}
        @media (prefers-reduced-motion: reduce){.panel.side{transition:none}}
        .grab{display:block;flex:none;height:22px;margin:0 -16px;cursor:grab;touch-action:none;position:relative}
        .grab::before{content:"";position:absolute;left:50%;top:7px;width:36px;height:5px;margin-left:-18px;
                      border-radius:3px;background:#C7C7CC}
        .side-head{padding:0;touch-action:none;cursor:grab}
        .side-head h1{font-size:16px}
        .collapse,.help-btn,.help-pop{display:none!important}
        .tabs{order:-1;margin:8px 0 10px}
        .help-list{display:block}
        .side.has-detail .kpis,.side:not([data-tab=overview]) .kpis{display:none}  /* on the sheet the strip lives in Overview */
        .tabs{box-shadow:0 -8px 0 0 rgba(255,255,255,.96),0 10px 0 0 rgba(255,255,255,.96)}  /* nothing shows through when sticky */
      }
      /* ---- lens: Access | Market potential (one panel, one selection; the market lens re-ranks the same sites) */
      #mapwrap:not([data-lens=market]) .only-market,#mapwrap[data-lens=market] .only-access{display:none}
      .side-head{flex-wrap:wrap}
      .lens{flex:1 0 100%;display:flex;position:relative;gap:2px;padding:2px;margin:10px 0 0;background:var(--fill);border-radius:10px}
      .side.collapsed .lens{display:none}
      .lens button{flex:1;min-height:32px;border:0;border-radius:8px;background:none;color:var(--ink);cursor:pointer;
                   font:600 13px/1 var(--text);position:relative}
      .lens button::after{content:"";position:absolute;inset:-6px 0}  /* 44 px hit area */
      .lens button[aria-checked=true]{background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.12),0 0 0 .5px rgba(0,0,0,.04)}
      .lens button:focus-visible{outline:2px solid var(--blue);outline-offset:1px}
      .site-icon.dim{opacity:.35}
      #mapwrap.bothonly .sites.mkt button:not([data-both]){opacity:.45}
      .sites em.both{font:600 10.5px/1 var(--text);font-style:normal;color:var(--navy);background:rgba(255,194,32,.38);
                     border-radius:6px;padding:3px 6px;margin-left:6px;vertical-align:1px;white-space:nowrap}
      .sites li.tier{display:flex;align-items:baseline;gap:6px;flex-wrap:wrap;padding:12px 16px 4px;font-size:12.5px;
                     color:var(--gray2)} .sites li.tier b{color:var(--ink)} .sites li.tier small{margin-left:auto}
      .sites li.tier:first-child{padding-top:2px}
      /* tier groups (Max): a 3 px navy accent down each group, lighter from A to D, and a faint header band */
      .sites.mkt li[data-tier]{border-left:3px solid var(--tier-c)}
      .sites.mkt [data-tier="1"]{--tier-c:#041E42}
      .sites.mkt [data-tier="2"]{--tier-c:rgba(4,30,66,.62)}
      .sites.mkt [data-tier="3"]{--tier-c:rgba(4,30,66,.42)}
      .sites.mkt [data-tier="4"]{--tier-c:rgba(4,30,66,.28)}  /* Design N12.1/N12.2: the accent carries the order */
      .sites.mkt li.tier{background:rgba(4,30,66,.05);padding-top:8px;padding-bottom:6px;margin-top:10px;
                         border-radius:0 6px 6px 0} .sites.mkt li.tier:first-child{margin-top:0}
      .sites.mkt li.tier small.tier-sub{flex-basis:100%;margin:0;font-size:12px;color:var(--gray2)}  /* Design N12.3 */
      p.src{font-size:11px;line-height:1.4;color:var(--gray2);margin-top:10px}
      .bothf{display:flex;align-items:center;gap:8px;min-height:44px;font-size:13px;cursor:pointer}
      .bothf input{width:18px;height:18px;accent-color:var(--blue);margin:0}
      #mapwrap:not([data-lens=market]) #card .mkt{display:none}
      #mapwrap[data-lens=market] #card{display:flex;flex-direction:column}
      #card h3{order:-2} #card .mkt{order:-1}
      .mkt h4{display:flex;align-items:center;gap:8px;margin:2px 0 6px;font:600 14px/1.3 var(--text)}
      .mkt .est{font:600 10.5px/1 var(--text);color:var(--gray2);border:1px solid #D2D2D7;border-radius:6px;padding:3px 6px}
      .mkt h5{margin:12px 0 4px;font:600 12.5px/1.3 var(--text)}
      /* grocery pipeline: hollow diamonds by status (approved solid edge, announced dashed, land dotted grey) */
      .pdot{display:inline-block;width:11px;height:11px;box-sizing:border-box;transform:rotate(45deg);background:#fff;
            border:2.5px solid var(--navy);vertical-align:-1px;margin:0 7px 0 2px;flex:none}
      .pdot.s-announced{border-style:dashed} .pdot.s-land-only{border:2px dotted #6E6E73}
      .pdot.s-opened{background:var(--navy);box-shadow:inset 0 0 0 1.5px #fff}  /* white inner edge: not a store dot */
      .pipe-icon{display:flex;align-items:center;justify-content:center}
      .pipe-icon .pdot{width:13px;height:13px;margin:0;box-shadow:0 0 0 1.5px #fff,0 1px 3px rgba(0,0,0,.35)}
      .pipe-icon .pdot.s-opened{box-shadow:inset 0 0 0 1.5px #fff,0 0 0 1.5px #fff,0 1px 3px rgba(0,0,0,.35)}
      .pipe-icon.sel .pdot,.pipe-icon:hover .pdot,.pipe-icon:focus-visible .pdot{width:16px;height:16px;
        box-shadow:0 0 0 2px #fff,0 0 0 4px var(--blue)}
      .pipe-leg{margin-top:6px} .pipe-leg b{display:block;font-weight:600}  /* one symbol per row (Design N8.1) */
      .pipe-leg span{display:flex;align-items:center}
      p.pipe-note{display:flex;align-items:baseline;gap:2px;font-size:12.5px;margin:8px 0 0;color:var(--ink)}
      .pcl{margin-top:14px;padding-top:10px;border-top:1px solid var(--hair)}
      .plist{list-style:none;margin:6px -16px;padding:0}
      .plist li + li button{border-top:1px solid var(--hair)}
      .plist button{display:flex;gap:10px;align-items:flex-start;width:100%;min-height:44px;padding:10px 16px;border:0;
                    background:none;text-align:left;font:inherit;color:inherit;cursor:pointer}
      .plist button:hover,.plist button.hov{background:var(--fill)}
      .plist button.act{background:rgba(10,99,184,.08);box-shadow:inset 3px 0 0 var(--navy)}
      .plist button.act .pchip{background:var(--navy);color:#fff;border-style:solid;border-color:var(--navy)}
      .plist button:focus-visible{outline:2px solid var(--blue);outline-offset:-2px}
      .plist .txt{display:flex;flex-direction:column;gap:2px;min-width:0}
      .plist b{font-weight:600;color:var(--navy)} .plist small{font-size:12px;color:var(--gray2)}
      .plist small.pid{font-size:10.5px;line-height:1.3;overflow-wrap:anywhere;color:#86868B}
      .pmore summary{min-height:44px;display:flex;align-items:center;color:var(--blue);font-size:13px;cursor:pointer;
                     list-style:none} .pmore summary::-webkit-details-marker{display:none}
      .pmore[open] summary{display:none}
      .parcel-count div{transform:translateX(-50%);white-space:nowrap;display:inline-flex;align-items:center;height:28px;padding:0 10px;
                        box-sizing:border-box;background:#fff;border:2px solid var(--navy);border-radius:6px;
                        color:var(--navy);font:700 12px/1 var(--text);box-shadow:0 1px 3px rgba(0,0,0,.3);cursor:pointer}
      .parcel-count.low div{border-style:dashed}
      .parcel-icon.act .parcel-pin{background:var(--navy);color:#fff;border-style:solid;border-color:var(--navy)}
      .pchip,.parcel-pin{flex:none;display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;
                         min-width:26px;height:20px;padding:0 4px;border-radius:4px;background:#fff;color:var(--navy);
                         border:2px solid var(--navy);font:700 11px/1 var(--text)}
      .parcel-pin{box-shadow:0 1px 3px rgba(0,0,0,.3);transition:transform .15s}
      /* lower-traffic options: dashed, so they never read as part of the passing list */
      .plist.low .pchip,.parcel-icon.low .parcel-pin{border-style:dashed;color:var(--gray2);border-color:var(--gray2)}
      .pcl h5 .est{white-space:normal;line-height:1.3;font-weight:500}
      .parcel-icon.hov .parcel-pin{transform:scale(1.2);background:var(--navy);color:#fff}
      /* zoomed out, labels would pile up: one count badge until zoom 15 (Design M7.1) */
      #mapwrap.pz-lo .parcel-icon,#mapwrap:not(.pz-lo) .parcel-count{display:none}
      .draw div{display:grid;grid-template-columns:minmax(0,1fr) 72px 34px;gap:8px;align-items:center;font-size:12px;
                min-height:22px}
      .draw .who{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
      .draw .bar{height:6px;border-radius:3px;background:var(--fill);overflow:hidden}
      .draw .bar i{display:block;height:100%;border-radius:3px;background:var(--navy)}
      .draw b{text-align:right;font-weight:600;font-variant-numeric:tabular-nums}
      .draw details summary{min-height:32px;display:flex;align-items:center;color:var(--blue);font-size:12.5px;cursor:pointer;
                            list-style:none} .draw details summary::-webkit-details-marker{display:none}
      .draw details[open] summary{display:none}
      .mkt+.facts,.mkt~p{margin-top:12px}
      .scatter{margin:10px 0 12px}
      .scatter svg{display:block;width:100%;height:auto;font:10.5px var(--text);overflow:visible}
      .scatter text{fill:var(--gray2)}
      .scatter .grid{stroke:#EDEDF0;stroke-width:1}
      .scatter .med{stroke:#86868B;stroke-width:1;stroke-dasharray:3 3}
      .scatter .q{fill:var(--navy);font-weight:600}
      .scatter .wh{stroke:#86868B;stroke-width:2;stroke-linecap:round}
      .scatter .pt{cursor:pointer;outline:none}
      .scatter .pt circle{fill:#fff;stroke:var(--navy);stroke-width:1.5}
      .scatter .pt.both circle{fill:var(--sun)}
      .scatter .pt text{fill:var(--navy);font-weight:700;font-size:10px;pointer-events:none}
      .scatter .pt:hover circle,.scatter .pt:focus-visible circle,.scatter .pt.sel circle{stroke:var(--blue);stroke-width:3}
      .scatter figcaption{font-size:11px;line-height:1.35;color:var(--gray2);margin-top:4px}
"""


def panel_html(*, kpis: str, intro: str, site_items: str, footer: str, legend: str, switch: bool,
               market_items: str = "", title: str = "Grocery access in Northwest Arkansas", n_sites: int = 10) -> str:
    """The map area: 3D container, switch, shared panel, help, toast. Leaflet's map div is moved in by the JS."""
    seg = ('<div class="seg" role="radiogroup" aria-label="Map view" data-view="2d"><span class="thumb"></span>'
           '<button type="button" role="radio" aria-checked="true" data-view="2d">2D</button>'
           '<button type="button" role="radio" aria-checked="false" tabindex="-1" data-view="3d"'
           ' title="The same map on 3D terrain">3D<span class="spin" aria-hidden="true"></span></button></div>'
           ) if switch else ""
    tab = lambda k, label, on: (f'<button type="button" role="tab" id="t-{k}" aria-controls="p-{k}" data-tab="{k}" '
                                f'aria-selected="{str(on).lower()}"{"" if on else " tabindex=-1"}>{label}</button>')
    # business-first: Market potential is the default lens; Access reads as "Community reach" (?lens=access)
    lens = ('<div class="lens" role="radiogroup" aria-label="Lens">'
            '<button type="button" role="radio" aria-checked="true" data-lens="market">Market potential</button>'
            '<button type="button" role="radio" aria-checked="false" tabindex="-1" data-lens="access">'
            'Community reach</button></div>') if market_items else ""
    market = (f'<div class="only-market"><label class="bothf"><input type="checkbox" id="bothf"> Show only sites '
              f'strong on both lenses</label><p class="foot rowkey">Each row: spending captured a year &middot; share from its own stores if Walmart Inc. ran the site &middot; growth &middot; land nearby. All estimates.</p><ol class="sites mkt">{market_items}</ol><p class="foot">Sites in the same tier can\'t '
              'be told apart: their estimate ranges overlap. A site joins a tier while the top of its range '
              'reaches the tier leader\'s midpoint. All figures are directional estimates.</p></div>') if market_items else ""
    return f"""
    <div id="mapwrap" data-lens="{"market" if market_items else "access"}">
      <div id="view3d" aria-label="3D view of the same map"></div>
      {seg}
      <section class="panel side" id="side" aria-label="About this map">
        <div class="grab" aria-hidden="true"></div>
        <div class="side-head"><h1>{title}</h1><button type="button" class="minbar" aria-expanded="false"
          aria-label="{n_sites} proposed sites, show the panel">{n_sites} proposed sites<span class="up" aria-hidden="true"></span></button>
          <button type="button" class="collapse" aria-expanded="true" aria-label="Collapse the panel"></button>{lens}</div>
        <div class="scroll">
          {kpis}
          <div class="tabs" role="tablist" aria-label="Panel">{tab("overview", "Overview", True)}{tab("sites", "Proposed sites", False)}{tab("legend", "Legend", False)}</div>
          <div class="pane" role="tabpanel" id="p-overview" aria-labelledby="t-overview">
            {intro}
            <button type="button" class="btn only3d-ui" id="tour" hidden>Take the 3D tour</button>
            <ul class="help-list" aria-label="Map controls"></ul>
            <a class="howlink" href="#how-i-built-this">How I built this &darr;</a>
          </div>
          <div class="pane" role="tabpanel" id="p-sites" aria-labelledby="t-sites" hidden>
            <ol class="sites only-access">{site_items}</ol>
            <p class="foot only-access">{footer}</p>
            {market}
          </div>
          <div class="pane legend" role="tabpanel" id="p-legend" aria-labelledby="t-legend" hidden>{legend}</div>
          <div class="pane" id="detail" hidden>
            <button type="button" class="back">Sites</button>
            <div id="card" aria-live="polite"></div>
          </div>
        </div>
      </section>
      <button type="button" class="help-btn" aria-label="Map controls" aria-expanded="false" aria-controls="help-pop">?</button>
      <div class="panel help-pop" id="help-pop" role="dialog" aria-label="Map controls" hidden></div>
      <div class="credit3d">Terrain: Mapzen Terrain Tiles (USGS 3DEP) &middot; &copy; OpenStreetMap contributors</div>
      <div class="panel toast" id="toast" role="status" hidden></div>
    </div>"""


def site_item(r) -> str:
    return (f'<li><button type="button" data-rank="{int(r["rank"])}" aria-current="false">'
            f'<span class="chip">{int(r["rank"])}</span><span class="txt"><b>{html.escape(r["place"])}</b>'
            f'<small>{int(r["pop_served"]):,} new residents &middot; {int(r["nocar_hh"]):,} households without a car'
            '</small></span><span class="chev" aria-hidden="true"></span></button></li>')


HELP_2D = ["Scroll or pinch to zoom; drag to move the map", "Hover an area or pin for a summary",
           "Click an area or pin for its details", "Esc closes the details"]
HELP_2D_TOUCH = ["Pinch to zoom; drag to move the map", "Tap an area or pin for its details"]
HELP_3D = ["Drag to orbit", "Right-drag or Shift-drag to pan", "Scroll to zoom",
           "Arrow keys orbit, + and − zoom, R resets the view"]

JS = r"""
    <script>
    document.addEventListener('DOMContentLoaded', function () {
      var map = __MAP__, tracts = __TRACTS__, SITES = __SITES__, HAS3D = __HAS3D__, PIPE = __PIPE__;
      var HELP = {d2: __HELP2D__, d2touch: __HELP2DT__, d3: __HELP3D__};
      var wrap = document.getElementById('mapwrap'), c = map.getContainer();
      wrap.prepend(c);  // folium writes the map div last; it goes into the shared map area
      var $ = function (s) { return wrap.querySelector(s); };
      var side = $('#side'), scroller = $('.scroll'), v3 = $('#view3d'), card = $('#card'), detail = $('#detail'),
          toastEl = $('#toast'), segEl = $('.seg'), helpBtn = $('.help-btn'), helpPop = $('#help-pop'),
          extra3d = $('.extra3d'), tourBtn = $('#tour');
      var sheetMq = matchMedia('(max-width:999px)'), touch = matchMedia('(pointer: coarse)').matches;
      var reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
      var FADE = reduced ? 0 : 250;
      L.control.zoom({position: 'bottomright'}).addTo(map);
      L.control.scale({position: 'bottomright', imperial: true, metric: false}).addTo(map);

      // ---- candidate sites, drawn here so 2D and 3D share one list, one details view and one selection
      var siteLayer = L.layerGroup().addTo(map), pins = {};
      var lens = wrap.dataset.lens;  // the page is built in its default lens: market when the market lens exists
      function row(r) {  // the row in the list the current lens shows
        return scroller.querySelector((lens === 'market' ? '.sites.mkt' : '.sites:not(.mkt)') + ' button[data-rank="' + r + '"]');
      }
      SITES.forEach(function (s) {
        L.circle([s.lat, s.lon], {radius: 1609.34, color: '__NAVY__', weight: 1.5, dashArray: '6 4', fill: true,
                                  fillColor: '__NAVY__', fillOpacity: .05, interactive: false}).addTo(siteLayer);
        pins[s.rank] = L.marker([s.lat, s.lon], {
            icon: L.divIcon({html: '<div class="site-pin">' + s.rank + '</div>', iconSize: [26, 26],
                             iconAnchor: [13, 13], className: 'site-icon'}),
            zIndexOffset: (20 - s.rank) * 100})  // rank 1 on top where pins overlap
          .bindTooltip(function () {
            return lens === 'market' && s.m
              ? '<b>Site #' + s.rank + ': ' + s.place + '</b> &middot; Market M' + s.m + ' &middot; Access A' + s.rank +
                '<br>' + s.spend + ' (estimate)<br><span class="muted">Click for details</span>'
              : '<b>Site #' + s.rank + ': ' + s.place + '</b> &middot; ' + s.reach +
                ' new residents reached<br><span class="muted">Click for details</span>';
          })
          .on('click', function (e) { L.DomEvent.stopPropagation(e); select({type: 'site', rank: s.rank}, {fly: true}); })
          .on('mouseover', function () { row(s.rank).classList.add('hov'); })
          .on('mouseout', function () { row(s.rank).classList.remove('hov'); })
          .addTo(siteLayer);
      });
      __LC__.addOverlay(siteLayer, 'Top 10 candidate sites');
      // grocery pipeline (src/pipeline.py): projects since 2024, a layer of its own; details open in the shared card
      var pipeLayer = L.layerGroup(), pipeM = {}, byPipe = {};
      PIPE.forEach(function (x) {
        byPipe[x.id] = x;
        pipeM[x.id] = L.marker([x.lat, x.lon], {
            icon: L.divIcon({html: '<i class="pdot s-' + x.st + '"></i>', iconSize: [22, 22], iconAnchor: [11, 11],
                             className: 'pipe-icon'}), zIndexOffset: -200, title: '', alt: x.tip})
          .bindTooltip(x.tip)
          .on('click', function (e) { L.DomEvent.stopPropagation(e); select({type: 'pipe', id: x.id}); })
          .addTo(pipeLayer);
      });
      if (PIPE.length) __LC__.addOverlay(pipeLayer, 'Grocery pipeline (since 2024)');
      // 3D draws the same points while the layer is on: [{id, lat, lon, kind, label}], kind approved|announced|land-only|opened
      function pipe3d() {
        if (h3 && h3.setPipeline) h3.setPipeline(map.hasLayer(pipeLayer) ? PIPE.map(function (x) {
          return {id: x.id, lat: x.lat, lon: x.lon, kind: x.st, label: x.tip}; }) : []);
      }
      map.on('overlayadd overlayremove', function (e) { if (e.layer === pipeLayer) pipe3d(); });
      // candidate parcels: the selected site's shortlist, shown in the market lens only
      var parcelLayer = L.layerGroup().addTo(map), ppins = {}, pSite = null, actP = null;
      function prow(p) { return card.querySelector('.plist button[data-p="' + p + '"]'); }
      function drawParcels() {
        parcelLayer.clearLayers(); ppins = {};
        var s = sel && sel.type === 'site' ? site(sel.rank) : null;
        if (!s || s.rank !== pSite) actP = null;
        pSite = s ? s.rank : null;
        if (lens !== 'market' || !s || !s.parcels) return;
        s.parcels.forEach(function (q) {
          ppins[q.p] = L.marker([q.lat, q.lon], {
              icon: L.divIcon({html: '<div class="parcel-pin">' + (q.low ? 'L' : 'P') + q.p + '</div>', iconSize: [30, 20], iconAnchor: [15, 10],
                               className: 'parcel-icon' + (q.low ? ' low' : '')}), zIndexOffset: -100, keyboard: false})
            .bindTooltip(q.t)
            .on('click', function (e) {
              L.DomEvent.stopPropagation(e); setActParcel(q.p);
              var b = prow(q.p); if (!b) return;
              var d = b.closest('details'); if (d) d.open = true;
              b.focus(); b.scrollIntoView({block: 'nearest'});
            })
            .on('mouseover', function () { var b = prow(q.p); if (b) b.classList.add('hov'); })
            .on('mouseout', function () { var b = prow(q.p); if (b) b.classList.remove('hov'); })
            .addTo(parcelLayer);
        });
        // below zoom 15: one badge under the site pin (the parcels' center is often on the pin itself);
        // a tap zooms to the parcels until the P-labels show
        var b = L.latLngBounds(s.parcels.map(function (q) { return [q.lat, q.lon]; })), n = s.parcels.length;
        L.marker([s.lat, s.lon], {
            icon: L.divIcon({html: '<div>' + n + (s.parcels[0].low ? ' lower-traffic' : '') + ' parcel' + (n > 1 ? 's' : '') + '</div>', iconSize: [0, 0],
                             iconAnchor: [0, -18],
                             className: 'parcel-count' + (s.parcels[0].low ? ' low' : '')}),
            zIndexOffset: -50, title: 'Zoom to the ' + n + ' candidate parcels'})
          .on('click', function (e) {
            L.DomEvent.stopPropagation(e);
            var i = inset(), pad = L.point(i.left + 60, i.top + i.bottom + 60);
            var z = Math.min(16, Math.max(15, map.getBoundsZoom(b, false, pad)));
            var to = map.unproject(map.project(b.getCenter(), z).subtract([i.left / 2, (i.top - i.bottom) / 2]), z);
            if (reduced) map.setView(to, z, {animate: false}); else map.flyTo(to, z, {duration: .6});
          })
          .addTo(parcelLayer);
        setActParcel(actP);
      }
      function setActParcel(p) {  // the parcel last clicked in the list: navy fill on the map (Design N7.1)
        actP = p;
        Object.keys(ppins).forEach(function (k) { var e = ppins[k].getElement(); if (e) e.classList.toggle('act', +k === p); });
        card.querySelectorAll('.plist button').forEach(function (b) {  // and in the list (Design N7.6)
          b.classList.toggle('act', +b.dataset.p === p); b.setAttribute('aria-current', String(+b.dataset.p === p));
        });
      }
      function pzoom() { wrap.classList.toggle('pz-lo', map.getZoom() < 15); }
      map.on('zoomend', pzoom); pzoom();
      function hovParcel(p, on) { var m = ppins[p], e = m && m.getElement(); if (e) e.classList.toggle('hov', on); }

      // ---- tracts: a click opens the shared details view instead of a map popup
      var byGeoid = {};
      tracts.eachLayer(function (l) {
        var g = l.feature.properties.geoid;
        byGeoid[g] = l;
        l.on('click', function (e) { L.DomEvent.stopPropagation(e); select({type: 'tract', geoid: g}); });
        l.on('mouseout', function () { if (hiTract === l) l.setStyle(HI); });  // hover reset keeps the selection
      });
      map.on('click', function () {  // tapping empty map clears the selection and lowers the sheet
        select(null); if (sheetMq.matches && !low(detent)) setDetent('peek');  // a collapsed sheet stays collapsed
      });

      // ---- tabs (Overview, Proposed sites, Legend) and the details view
      var tabs = [].slice.call(scroller.querySelectorAll('[role=tab]')), tab = 'overview', detailOn = false;
      function showTab(k, focus) {
        tab = k; side.dataset.tab = k;
        tabs.forEach(function (b) {
          var on = b.dataset.tab === k;
          b.setAttribute('aria-selected', String(on)); b.tabIndex = on ? 0 : -1;
          $('#p-' + b.dataset.tab).hidden = !on || detailOn;
          if (on && focus) b.focus();
        });
        detail.hidden = !detailOn;
        side.classList.toggle('has-detail', detailOn);
      }
      tabs.forEach(function (b, i) {
        b.addEventListener('click', function () {
          detailOn = false;  // leave the details view; the selection (pin, row, address) stays
          showTab(b.dataset.tab); if (sheetMq.matches && low(detent)) setDetent('half');
        });
        b.addEventListener('keydown', function (e) {
          var d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
          if (d) { e.preventDefault(); showTab(tabs[(i + d + tabs.length) % tabs.length].dataset.tab, true); }
        });
      });

      // ---- selection: one state for both views
      var sel = null, view = '2d', h3 = null, hiTract = null, HI = {weight: 3.5, color: '__BLUE__'};
      function site(r) { return SITES[r - 1]; }
      function valid(s) {
        return s && ((s.type === 'site' && site(s.rank)) || (s.type === 'tract' && byGeoid[s.geoid])
                     || (s.type === 'pipe' && byPipe[s.id])) ? s : null;
      }
      function mark() {
        Object.keys(pins).forEach(function (r) {
          var el = pins[r].getElement();
          if (el) el.classList.toggle('sel', !!sel && sel.type === 'site' && sel.rank == r);
        });
        if (hiTract) { tracts.resetStyle(hiTract); hiTract = null; }
        if (sel && sel.type === 'tract') { hiTract = byGeoid[sel.geoid]; hiTract.setStyle(HI); }
        if (sel && sel.type === 'pipe' && !map.hasLayer(pipeLayer)) { pipeLayer.addTo(map); pipe3d(); }  // a linked project shows its layer
        Object.keys(pipeM).forEach(function (k) {
          var el = pipeM[k].getElement(); if (el) el.classList.toggle('sel', !!sel && sel.type === 'pipe' && sel.id === k);
        });
        drawParcels();
        scroller.querySelectorAll('.sites button, .scatter .pt').forEach(function (b) {
          var on = !!sel && sel.type === 'site' && sel.rank == b.dataset.rank;
          if (b.tagName === 'BUTTON') b.setAttribute('aria-current', String(on)); else b.classList.toggle('sel', on);
        });
      }
      function showDetail() {
        if (sel) {
          card.innerHTML = sel.type === 'site' ? site(sel.rank).card : sel.type === 'pipe' ? byPipe[sel.id].card
                           : byGeoid[sel.geoid].feature.properties.pop_html;
          card.querySelectorAll('.plist button').forEach(function (b) {
            var p = +b.dataset.p;
            b.addEventListener('mouseenter', function () { hovParcel(p, true); });
            b.addEventListener('mouseleave', function () { hovParcel(p, false); });
            b.addEventListener('click', function () {  // zoom to the parcel in the open part of the map
              var q = site(sel.rank).parcels[p - 1], i = inset(), z = Math.max(map.getZoom(), 16);
              if (view === '3d') return;
              var to = map.unproject(map.project([q.lat, q.lon], z).subtract([i.left / 2, (i.top - i.bottom) / 2]), z);
              if (reduced) map.setView(to, z, {animate: false}); else map.flyTo(to, z, {duration: .6});
              setActParcel(p);
            });
          });
          detail.querySelector('.back').textContent = sel.type === 'site' ? 'Sites' : 'Back';
          if (sel.type === 'site') tab = 'sites';
          side.classList.remove('collapsed'); collapseBtn.setAttribute('aria-expanded', 'true');
          if (sheetMq.matches && low(detent)) setDetent('half');
        }
        detailOn = !!sel;
        showTab(tab);
        scroller.scrollTop = 0;
      }
      // the part of the map the panel covers, so a fly-to lands in the open part
      function inset() {
        var r = side.getBoundingClientRect(), w = wrap.getBoundingClientRect();
        // the sheet's target height, not its height mid-animation (a deep link selects before the sheet has risen)
        if (sheetMq.matches) return {left: 0, top: 0, bottom: Math.round(side.classList.contains('dragging') ? w.bottom - r.top : detentH(detent))};
        return {left: side.classList.contains('collapsed') ? 0 : r.right - w.left, top: 0, bottom: 0};
      }
      function fly2d(s, instant) {
        var i = inset(), ll, z;
        if (s.type === 'site') { ll = L.latLng(site(s.rank).lat, site(s.rank).lon); z = Math.max(map.getZoom(), 13); }
        else if (s.type === 'pipe') { ll = L.latLng(byPipe[s.id].lat, byPipe[s.id].lon); z = Math.max(map.getZoom(), 13); }
        else {
          var b = byGeoid[s.geoid].getBounds(); ll = b.getCenter();
          z = Math.min(map.getBoundsZoom(b, false, L.point(i.left + 48, i.top + i.bottom + 48)), 14);
        }
        var to = map.unproject(map.project(ll, z).subtract([i.left / 2, (i.top - i.bottom) / 2]), z);
        if (instant || reduced) map.setView(to, z, {animate: false}); else map.flyTo(to, z, {duration: .8});
      }
      function select(s, o) {
        o = o || {};
        var was = detent;
        sel = valid(s); mark(); showDetail(); syncUrl();
        // a tap in 3D framed the site for the old sheet; if the sheet just rose, frame it again for the new one
        // (next tick: the module's own click handler moves its camera after onSelect returns, by pointer or keyboard)
        if (h3 && o.from3d && sel && view === '3d' && detent !== was && h3.flyTo) {
          var s0 = sel; setTimeout(function () { if (sel === s0 && view === '3d') h3.flyTo(s0, inset()); }, 0);
        }
        if (h3 && !o.from3d) { if (sel && sel.type === 'pipe') h3.select(h3.setPipeline ? sel : null); else if (sel && o.fly) h3.flyTo(sel, inset()); else h3.select(sel); }
        if (sel && o.fly && view === '2d') fly2d(sel, o.instant);
      }
      scroller.querySelectorAll('.sites button').forEach(function (b) {
        var r = +b.dataset.rank;
        b.addEventListener('click', function () { select({type: 'site', rank: r}, {fly: true}); });
        b.addEventListener('mouseenter', function () { var e = pins[r].getElement(); if (e) e.classList.add('hov'); });
        b.addEventListener('mouseleave', function () { var e = pins[r].getElement(); if (e) e.classList.remove('hov'); });
      });
      scroller.querySelectorAll('.scatter .pt').forEach(function (g) {
        var r = +g.dataset.rank, go = function () { select({type: 'site', rank: r}, {fly: true}); };
        g.addEventListener('click', go);
        g.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } });
        g.addEventListener('mouseenter', function () { var e = pins[r].getElement(); if (e) e.classList.add('hov'); });
        g.addEventListener('mouseleave', function () { var e = pins[r].getElement(); if (e) e.classList.remove('hov'); });
      });

      // ---- lens: Access | Market potential. Same sites, same selection; the market lens re-ranks them
      var lensBtns = [].slice.call(side.querySelectorAll('.lens button')), bothF = $('#bothf');
      function setLens(k) {
        if (!lensBtns.length || (k !== 'access' && k !== 'market')) return;
        lens = k; wrap.dataset.lens = k;
        lensBtns.forEach(function (b) { var on = b.dataset.lens === k; b.setAttribute('aria-checked', String(on)); b.tabIndex = on ? 0 : -1; });
        dimPins(); drawParcels();
        if (h3 && h3.setLens) h3.setLens(k, LENSRANK);  // 3D tip and label text only; pins keep the site number
        syncUrl();
      }
      var LENSRANK = {};
      SITES.forEach(function (s) { if (s.m) LENSRANK[s.rank] = s.m; });
      function dimPins() {
        var on = lens === 'market' && bothF && bothF.checked;
        wrap.classList.toggle('bothonly', on);
        SITES.forEach(function (s) { var e = pins[s.rank].getElement(); if (e) e.classList.toggle('dim', on && !s.both); });
      }
      lensBtns.forEach(function (b, i) {
        b.addEventListener('click', function () { setLens(b.dataset.lens); });
        b.addEventListener('keydown', function (e) {
          var d = e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : e.key === 'ArrowLeft' || e.key === 'ArrowUp' ? -1 : 0;
          if (!d) return;
          e.preventDefault(); var n = lensBtns[(i + d + 2) % 2]; n.focus(); setLens(n.dataset.lens);
        });
      });
      if (bothF) bothF.addEventListener('change', dimPins);

      detail.querySelector('.back').addEventListener('click', function () {
        var r = sel && sel.type === 'site' ? sel.rank : 0;
        select(null);
        if (r) row(r).focus();
      });

      // ---- desktop: collapse to a pill; below 1000 px: a bottom sheet with peek, half and full
      var collapseBtn = $('.collapse'), detent = 'peek';
      collapseBtn.addEventListener('click', function () {
        var c2 = side.classList.toggle('collapsed');
        collapseBtn.setAttribute('aria-expanded', String(!c2));
        collapseBtn.setAttribute('aria-label', c2 ? 'Expand the panel' : 'Collapse the panel');
      });
      function peekH() { return $('.grab').offsetHeight + $('.side-head').offsetHeight + $('.tabs').offsetHeight + 18; }
      function minH() { return $('.grab').offsetHeight + 28; }  // grabber + one title line
      var minBtn = $('.minbar');
      minBtn.addEventListener('click', function () {  // keyboard (Enter/Space); a pointer tap is handled by the drag code
        if (detent !== 'min') return;
        setDetent('peek'); var t = $('.tabs [aria-selected=true]'); if (t) t.focus();
      });
      var DETENTS = ['min', 'peek', 'half', 'full'], low = function (d) { return d === 'min' || d === 'peek'; };
      function detentH(d) {
        var h = wrap.clientHeight;
        return d === 'full' ? h * .88 : d === 'half' ? h * .5 : d === 'min' ? minH() : peekH();
      }
      function setDetent(d) {
        detent = d;
        wrap.classList.toggle('sheet-up', sheetMq.matches && !low(d));  // map controls step aside
        wrap.classList.toggle('sheet-min', sheetMq.matches && d === 'min');
        minBtn.setAttribute('aria-expanded', String(!(sheetMq.matches && d === 'min')));
        // the 3D module reads --peek for its bottom controls: at 'min' they drop to just above the bar
        wrap.style.setProperty('--peek', sheetMq.matches ? Math.round(d === 'min' ? minH() : peekH()) + 'px' : '0px');
        v3.style.setProperty('--n3d-bottom', (sheetMq.matches ? (d === 'min' ? minH() : peekH()) + 8 : 18) + 'px');
        if (sheetMq.matches) { side.style.height = Math.round(detentH(d)) + 'px'; wrap.style.setProperty('--sheet-h', Math.round(detentH(d)) + 'px'); }
        v3.dispatchEvent(new CustomEvent('sheetchange', {detail: {detent: d, inset: inset()}}));  // target size, not mid-animation
      }
      (function drag() {
        var y0 = 0, h0 = 0, moved = false, on = false;
        function down(e) {
          if (!sheetMq.matches || e.target.closest('button:not(.collapse):not(.minbar)')) return;
          on = true; moved = false; y0 = e.clientY; h0 = side.offsetHeight; side.classList.add('dragging');
          e.currentTarget.setPointerCapture(e.pointerId);
        }
        function move(e) {
          if (!on) return;
          var dy = y0 - e.clientY; if (Math.abs(dy) > 4) moved = true;
          side.style.height = Math.max(minH(), Math.min(wrap.clientHeight * .88, h0 + dy)) + 'px';
          wrap.style.setProperty('--sheet-h', side.style.height);
        }
        function up() {
          if (!on) return;
          on = false; side.classList.remove('dragging');
          if (!moved) { setDetent(detent === 'peek' ? 'half' : 'peek'); return; }  // a tap on the bar raises it
          var h = side.offsetHeight, best = 'peek';
          DETENTS.forEach(function (d) { if (Math.abs(detentH(d) - h) < Math.abs(detentH(best) - h)) best = d; });
          setDetent(best);
        }
        [$('.grab'), $('.side-head')].forEach(function (el) {
          el.addEventListener('pointerdown', down); el.addEventListener('pointermove', move);
          el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up);
        });
      })();

      // ---- controls help: "?" above the zoom stack on desktop, a list in Overview on the sheet
      function helpItems() { return view === '3d' ? (h3 && h3.helpItems) || HELP.d3 : touch ? HELP.d2touch : HELP.d2; }
      function li(a) { return a.map(function (t) { var e = document.createElement('li'); e.textContent = t; return e.outerHTML; }).join(''); }
      function renderHelp() {
        $('.help-list').innerHTML = li(helpItems());
        helpPop.innerHTML = '<b>' + (view === '3d' ? '3D' : '2D') + ' map controls</b><ul>' + li(helpItems()) + '</ul>';
      }
      function closeHelp() { helpPop.hidden = true; helpBtn.setAttribute('aria-expanded', 'false'); }
      helpBtn.addEventListener('click', function () {
        renderHelp(); helpPop.hidden = !helpPop.hidden; helpBtn.setAttribute('aria-expanded', String(!helpPop.hidden));
      });
      document.addEventListener('keydown', function (e) {
        if (e.key !== 'Escape') return;
        if (!helpPop.hidden) { closeHelp(); helpBtn.focus(); } else if (sel) select(null);
      });
      function layout() {
        var w = wrap.getBoundingClientRect();
        v3.style.setProperty('--n3d-top', (sheetMq.matches ? 56 : 64) + 'px');  // clear of the switch
        if (sheetMq.matches) setDetent(detent);  // also sets --peek and --n3d-bottom for the detent
        else {
          side.style.height = ''; wrap.style.removeProperty('--sheet-h'); wrap.style.setProperty('--peek', '0px');
          v3.style.setProperty('--n3d-bottom', '18px'); wrap.classList.remove('sheet-min');
        }
        var z = c.querySelector('.leaflet-bottom.leaflet-right');  // zoom + scale stack: "?" goes above all of it
        var b = view === '2d' && z ? w.bottom - z.getBoundingClientRect().top + 8 : 30;
        helpBtn.style.bottom = helpPop.style.bottom = b + 'px';
      }
      window.addEventListener('resize', layout);

      // ---- 2D | 3D: the 3D module and its data load only on the first switch; a crossfade once 3D has drawn
      var segBtns = segEl ? [].slice.call(segEl.querySelectorAll('button')) : [], modP = null, busy = false, want3d = false;
      function load3d() { return modP || (modP = import('./3d/app.js')); }
      function warm3d() {  // on intent only, so plain 2D visits never download the 3D data
        load3d().catch(function () { modP = null; });
        ['scene.bin.gz', 'dem512.webp'].forEach(function (f) {
          var l = document.createElement('link'); l.rel = 'prefetch'; l.href = './3d/data/' + f; document.head.appendChild(l); });
      }
      function checked(v) {
        if (!segEl) return;
        segEl.dataset.view = v;
        segBtns.forEach(function (b) { var on = b.dataset.view === v; b.setAttribute('aria-checked', String(on)); b.tabIndex = on ? 0 : -1; });
      }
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
      function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
      function legend3d() { var x = (h3 && h3.legendHTML) || ''; extra3d.innerHTML = /^\s*<li/.test(x) ? '<ul class="rows3d">' + x + '</ul>' : x; }
      async function setView(v, o) {
        o = o || {};
        if (v === view || busy) return;
        busy = true; closeHelp();
        try {
          if (v === '3d') {
            checked('3d'); segEl.classList.add('loading'); wrap.classList.add('loading3d');
            try {
              if (!h3) {
                var m = await load3d();
                if (typeof m.mount !== 'function') throw new Error('module');
                h3 = await m.mount(v3, {view: here(), selected: sel, reducedMotion: reduced, intro: !!o.intro,
                                        onStruggle: struggle, onSelect: function (s) { select(s, {from3d: true}); }});
                v3.addEventListener('legendchange', legend3d);
                if (h3.setLens) h3.setLens(lens, LENSRANK);
                pipe3d();
                if (typeof h3.startTour === 'function') tourBtn.hidden = false;
                wrap.classList.toggle('mod-help', !h3.helpItems);  // the shell's "?" serves 3D when given helpItems
              } else { h3.resume(); if (h3.setView) h3.setView(here()); h3.select(sel); }
              legend3d();
              view = '3d'; wrap.classList.add('is3d');
              await wait(FADE); if (view === '3d') wrap.classList.add('only3d');
            } catch (e) {
              wrap.classList.remove('is3d', 'only3d'); checked('2d');
              if (!(e && e.message === 'webgl')) modP = null;  // a failed download can be tried again
              toast(e && e.message === 'webgl'
                ? 'This browser can’t draw the 3D view, so the map stays in 2D.'
                : 'The 3D view didn’t load, so the map stays in 2D. Try again in a moment.');
            } finally { wrap.classList.remove('loading3d'); segEl.classList.remove('loading'); }
          } else {
            var g = h3 && h3.getView && h3.getView();
            if (g) map.setView([g.lat, g.lon], Math.max(9, Math.min(16, g.zoom)), {animate: false});
            wrap.classList.remove('only3d'); map.invalidateSize();
            view = '2d'; checked('2d'); wrap.classList.remove('is3d');
            await wait(FADE); if (h3 && view === '2d') h3.pause();
          }
        } finally { busy = false; want3d = false; syncUrl(); renderHelp(); layout(); }
      }
      if (HAS3D) {
        segBtns.forEach(function (b, i) {
          b.addEventListener('click', function () { setView(b.dataset.view); });
          b.addEventListener('keydown', function (e) {
            var d = e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : e.key === 'ArrowLeft' || e.key === 'ArrowUp' ? -1 : 0;
            if (!d) return;
            e.preventDefault(); var n = segBtns[(i + d + 2) % 2]; n.focus(); setView(n.dataset.view);
          });
        });
        ['pointerenter', 'focus'].forEach(function (ev) {
          segBtns[1].addEventListener(ev, warm3d, {once: true});
        });
        tourBtn.addEventListener('click', function () {
          if (h3 && h3.startTour) { if (sheetMq.matches && !low(detent)) setDetent('peek'); h3.startTour(inset()); }
        });
      }

      // ---- the address reflects the view and the selection, so any state can be shared or linked
      function syncUrl() {
        var q = new URLSearchParams(location.search);
        ['view', 'lens', 'site', 'tract', 'pipe'].forEach(function (k) { q.delete(k); });
        if (view === '3d' || want3d || wrap.classList.contains('loading3d')) q.set('view', '3d');
        if (lens === 'access' && lensBtns.length) q.set('lens', 'access');  // market is the default; old ?lens=market links still work
        if (sel) q.set(sel.type, sel.type === 'site' ? sel.rank : sel.type === 'pipe' ? sel.id : sel.geoid);
        var s = q.toString(), h = location.hash === '#3d' ? '' : location.hash;
        history.replaceState(null, '', location.pathname + (s ? '?' + s : '') + h);
      }

      // ---- "How I built this": collapsed on phones unless linked
      var how = document.getElementById('how-i-built-this');
      if (matchMedia('(max-width:640px)').matches && location.hash !== '#how-i-built-this') how.removeAttribute('open');
      function showHow() { how.open = true; how.scrollIntoView({block: 'start'}); }
      if (location.hash === '#how-i-built-this') requestAnimationFrame(showHow);  // after the map is laid out
      window.addEventListener('hashchange', function () { if (location.hash === '#how-i-built-this') showHow(); });

      // ---- first view: the two counties, clear of the panel
      renderHelp(); layout(); map.invalidateSize();
      var i0 = inset();
      map.fitBounds(__BOUNDS__, {paddingTopLeft: [i0.left + 12, 56], paddingBottomRight: [12, i0.bottom + 12], animate: false});
      var q = new URLSearchParams(location.search);
      want3d = HAS3D && (q.get('view') === '3d' || location.hash === '#3d');  // keep view=3d in the address while 3D loads
      setLens(q.get('lens') === 'access' ? 'access' : q.get('lens') === 'market' ? 'market' : lens);
      if (q.get('site')) select({type: 'site', rank: +q.get('site')}, {fly: true, instant: true});
      else if (q.get('tract')) select({type: 'tract', geoid: q.get('tract')}, {fly: true, instant: true});
      else if (q.get('pipe')) select({type: 'pipe', id: q.get('pipe')}, {fly: true, instant: true});
      if (want3d) setView('3d', {intro: true});
    });
    </script>"""
