"""Interactive Leaflet map (folium) written to docs/index.html for GitHub Pages.
Every number on the page is read from outputs/summary.json."""
from __future__ import annotations

import html
import json
import os
import re
from pathlib import Path

import folium
import geopandas as gpd
from branca.element import Element
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"
DOCS = ROOT / "docs"
LILA = "#c2410c"  # hatch color shared with print map 2
# Screen-pixel nudges that keep city names off the candidate pins (constant at every zoom)
LABEL_NUDGE_PX = {"Bentonville": (-58, -14), "Rogers": (42, -4), "Springdale": (-62, 2), "Bella Vista": (-30, 0)}
MAPS = ROOT / "maps"

YLGNBU = ["#ffffcc", "#c7e9b4", "#7fcdbb", "#2c7fb8", "#253494"]
BINS = [0.5, 1, 2, 5]
LABELS = ["Under 0.5", "0.5 to 1", "1 to 2", "2 to 5", "5 or more"]
SITE, INK, STORE = "#d9480f", "#111827", "#1f2937"
CITIES = ["Bella Vista", "Bentonville", "Rogers", "Springdale", "Fayetteville", "Siloam Springs",
          "Prairie Grove", "Gentry"]
FIGS = [("01_distance_to_grocery.png", "Distance to the nearest grocery store by tract"),
        ("02_low_access_no_vehicle.png", "Low-access, low-income and vehicle-flag tracts"),
        ("03_candidate_sites.png", "Top 10 candidate store sites")]


def color_for(d: float) -> str:
    for i, b in enumerate(BINS):
        if d <= b:
            return YLGNBU[i]
    return YLGNBU[-1]


def pct(x):
    return "n/a" if x is None or x != x else f"{x:.0%}"


def money(v):
    return "No data" if v is None or v != v else f"${v:,.0f}"


def load(name, simplify=None):
    g = gpd.read_file(PROC / f"{name}.geojson")
    if simplify:
        g["geometry"] = g.geometry.simplify(simplify, preserve_topology=True)
    return g


def web_figures() -> None:
    """Web-size copies of the print maps inside docs/ (GitHub Pages serves only docs/)."""
    out = DOCS / "img"
    out.mkdir(exist_ok=True)
    for name, _ in FIGS:
        im = Image.open(MAPS / name).convert("RGB")
        im.thumbnail((1650, 1650))
        im.save(out / name.replace(".png", ".jpg"), quality=86, optimize=True)


def tract_tip(r) -> str:
    status = "Low access + low income" if r["lila"] else "Low access" if r["low_access"] else "Has access"
    rule = "urban, 1 mi cutoff" if r["urban"] else "rural, 10 mi cutoff"
    veh = ""
    if r["veh_flag"]:
        veh = " (USDA vehicle flag" + (", uncertain" if r["veh_uncert"] else "") + ")"
    return "<br>".join([
        f"<b>{r['dist_mi']:.1f} mi to {html.escape(r['near_store'])}</b> &middot; {status}",
        f"<span class='muted'>{r['NAMELSAD']}, {r['county']} County ({rule})</span>",
        f"{int(r['pop']):,} residents; {int(r['la_pop']):,} ({r['la_share']:.0%}) live beyond the cutoff",
        f"No-car households: {int(r['nocar_hh']):,}; {int(r['nocar_far']):,} over &frac12; mi from a store{veh}",
        f"Below poverty: {pct(r['pov_rate'])} &middot; Median family income: {money(r['med_fam'])}",
    ])


def scene_is_real() -> bool:
    """Link the 3D view only when its scene was built from this project's export,
    not the renderer's placeholder values."""
    import gzip
    import struct
    scene = DOCS / "3d" / "data" / "scene.bin.gz"
    if not (DOCS / "3d" / "index.html").exists() or not scene.exists():
        return False
    raw = gzip.decompress(scene.read_bytes())
    if raw[:4] != b"NWA3":
        return False
    (n,) = struct.unpack("<I", raw[4:8])
    return not json.loads(raw[8:8 + n]).get("meta", {}).get("placeholder", True)


def main() -> Path:
    DOCS.mkdir(exist_ok=True)
    web_figures()
    s = json.loads((ROOT / "outputs" / "summary.json").read_text())
    t, ss = s["tracts"], s["site_selection"]
    # Absolute page URL for link previews (Open Graph needs full URLs). Unknown until the site is
    # published, so it's a build setting: set SITE_URL, e.g. https://<user>.github.io/<repo>/
    site = os.environ.get("SITE_URL", "").strip()
    if site and not site.endswith("/"):
        site += "/"
    og_url_tags = (f'<meta property="og:url" content="{site}">'
                   f'<meta property="og:image" content="{site}webmap-preview.jpg">'
                   '<meta property="og:image:width" content="800"><meta property="og:image:height" content="410">'
                   ) if site else ""
    nc = s.get("network_comparison")
    kpi_road = (f"<em>{nc['pop_beyond_cutoff_drive']:,} by road</em>" if nc else "")
    drive_p = (f"<p>On real roads the gap is wider: driving distance is a median {nc['median_drive_to_straight_ratio']:.2f} "
               f"times the straight line, and the same USDA rules applied to driving distance flag "
               f"{nc['low_access_units_drive']} tracts instead of {t['low_access_units']}.</p>") if nc else ""
    tracts = load("tracts_access", 0.0004)
    bgs = load("blockgroups_access", 0.0003)
    stores = load("grocery_stores")
    sites = load("candidate_sites").sort_values("rank")
    counties = load("counties", 0.0005)
    places = gpd.read_file(RAW / "tiger" / "tl_2024_05_place.zip").to_crs("EPSG:4326")
    places = places[places["NAME"].isin(CITIES) & (places["LSAD"] == "25")]
    tracts["tip"] = tracts.apply(tract_tip, axis=1)

    m = folium.Map(location=[36.21, -94.18], zoom_start=10, tiles=None, control_scale=False,
                   zoom_control=False, min_zoom=8, max_bounds=True, zoomSnap=0.25, zoomDelta=0.5,
                   min_lat=35.2, max_lat=37.0, min_lon=-95.4, max_lon=-93.0)
    # Standard OpenStreetMap tiles: keyless, used within the OSM tile policy
    # (light traffic, attribution shown), shown in grayscale via CSS so the
    # data colors carry the meaning. City names are drawn as our own labels
    # above the data so they stay readable.
    folium.TileLayer("OpenStreetMap", name="Basemap (OpenStreetMap, gray)", className="gray-tiles",
                     attr='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> '
                          'contributors').add_to(m)
    folium.map.CustomPane("labels", z_index=450, pointer_events=False).add_to(m)

    folium.GeoJson(
        tracts[["tip", "dist_mi", "low_access", "lila", "geometry"]],
        name="Miles to nearest grocery (tracts)",
        style_function=lambda f: {
            "fillColor": color_for(f["properties"]["dist_mi"]), "fillOpacity": 0.75,
            "color": INK if f["properties"]["low_access"] else "white",
            "weight": 2.0 if f["properties"]["low_access"] else 0.5},
        highlight_function=lambda f: {"weight": 3, "color": SITE},
        tooltip=folium.GeoJsonTooltip(fields=["tip"], labels=False, sticky=True),
    ).add_to(m)

    # Low access + low income: the same diagonal hatch as print map 2 (an SVG pattern, see #lila-hatch)
    folium.GeoJson(
        tracts.loc[tracts["lila"], ["geometry"]], name="Low access + low income (hatch)", control=False,
        interactive=False,
        style_function=lambda f: {"fillColor": "url(#lila-hatch)", "fillOpacity": 1, "stroke": False},
    ).add_to(m)

    la = bgs[bgs["beyond"]].copy()
    la["tip"] = la.apply(lambda r: f"<b>{r['dist_mi']:.1f} mi to {html.escape(r['near_store'])}</b><br>"
                                   f"Block group {r['GEOID'][-1]}, tract {int(r['GEOID'][5:9])}.{r['GEOID'][9:11]}, "
                                   f"{r['county']} County<br>{int(r['pop']):,} residents beyond the cutoff; "
                                   f"{int(r['nocar_hh']):,} no-car households", axis=1)
    folium.GeoJson(
        la[["tip", "geometry"]], name="Block groups beyond the cutoff (detail)", show=False,
        style_function=lambda f: {"fillColor": "#f8c4a4", "fillOpacity": 0.6, "color": "#c2410c", "weight": 0.8},
        tooltip=folium.GeoJsonTooltip(fields=["tip"], labels=False),
    ).add_to(m)

    folium.GeoJson(counties, name="County boundaries", interactive=False,
                   style_function=lambda f: {"fill": False, "color": INK, "weight": 1.5}).add_to(m)

    fg = folium.FeatureGroup(name="Grocery stores (OpenStreetMap)")
    for _, r in stores.iterrows():
        where = r["city"] or ("" if r["in_study"] else "outside the two counties")
        folium.CircleMarker([r.geometry.y, r.geometry.x], radius=4, color="white", weight=1.5,
                            fill=True, fill_color=STORE, fill_opacity=1,
                            tooltip=f"<b>{html.escape(r['name'])}</b><br>{r['store_type']}"
                                    + (f"<br>{html.escape(where)}" if where else "")).add_to(fg)
    fg.add_to(m)

    fs = folium.FeatureGroup(name="Top 10 candidate sites")
    for _, r in sites.iterrows():
        folium.Circle([r.geometry.y, r.geometry.x], radius=1609.34, color=SITE, weight=1.5,
                      dash_array="6 4", fill=True, fill_opacity=0.06, interactive=False).add_to(fs)
        tip = (f"<b>Site #{r['rank']}: {html.escape(r['place'])}</b><br>"
               f"New residents reached: <b>{int(r['pop_served']):,}</b><br>"
               f"Households with no car: {int(r['nocar_hh']):,} &middot; Below poverty: {int(r['pov_pop']):,}<br>"
               f"Nearest store today: {html.escape(r['near_store'])}, {r['store_mi']:.1f} mi<br>"
               f"<span class='muted'>Counts only people a higher-ranked site doesn't already reach.</span>")
        folium.Marker(
            [r.geometry.y, r.geometry.x],
            icon=folium.DivIcon(html=f'<div class="site-pin">{r["rank"]}</div>', icon_size=(24, 24),
                                icon_anchor=(12, 12)),
            tooltip=folium.Tooltip(f"<b>Site #{r['rank']}: {html.escape(r['place'])}</b> &middot; "
                                   f"{int(r['pop_served']):,} new residents reached<br>"
                                   "<span class='muted'>Click for details</span>"),
            popup=folium.Popup(tip, max_width=300),
        ).add_to(fs)
    fs.add_to(m)

    for _, r in places.iterrows():
        p = r.geometry.representative_point()
        dx, dy = LABEL_NUDGE_PX.get(r["NAME"], (0, 0))
        folium.Marker([p.y, p.x], pane="labels", interactive=False,
                      icon=folium.DivIcon(html=f'<div class="city">{r["NAME"]}</div>', icon_size=(120, 16),
                                          icon_anchor=(60 - dx, 8 - dy))).add_to(m)

    folium.LayerControl(collapsed=True, position="topright").add_to(m)
    minx, miny, maxx, maxy = counties.total_bounds
    m.fit_bounds([[miny, minx], [maxy, maxx]], padding=(12, 12))

    legend_rows = "".join(f'<div><span class="sw" style="background:{c}"></span>{l}</div>'
                          for c, l in zip(YLGNBU, LABELS))
    rows = "".join(f"<tr><td>{r['rank']}</td><td>{html.escape(r['place'])}</td><td>{int(r['pop_served']):,}</td>"
                   f"<td>{int(r['nocar_hh']):,}</td><td>{int(r['pov_pop']):,}</td><td>{r['store_mi']:.1f}</td></tr>"
                   for _, r in sites.iterrows())
    link3d = ('\n      <p><a href="3d/">See the same data in 3D &rarr;</a></p>'
              if scene_is_real() else "")
    figs = "".join(f'<a href="img/{n.replace(".png", ".jpg")}"><img src="img/{n.replace(".png", ".jpg")}" '
                   f'alt="{alt}" loading="lazy"></a>' for n, alt in FIGS)
    page = f"""
    <style>
      html,body{{height:auto!important;overflow:auto!important;position:static!important}}
      body{{margin:0;font:14px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;color:{INK};background:#fff}}
      .folium-map{{position:relative!important;height:82vh!important;width:100%!important}}
      .gray-tiles{{filter:grayscale(1) brightness(1.05) contrast(.92)}}
      .site-pin{{width:24px;height:24px;border-radius:50%;background:{SITE};color:#fff;font:700 12px/20px system-ui,sans-serif;
                 text-align:center;border:2px solid #fff;box-shadow:0 1px 3px rgba(0,0,0,.4);box-sizing:border-box}}
      .city{{font:600 12px/16px system-ui,sans-serif;color:{INK};text-align:center;white-space:nowrap;
             text-shadow:0 0 3px #fff,0 0 3px #fff,0 0 3px #fff,0 0 3px #fff}}
      .leaflet-popup,.leaflet-popup-content-wrapper,.leaflet-popup-tip{{opacity:1!important;background:#fff}}
      .has-popup .leaflet-tooltip-pane{{display:none}}
      .leaflet-popup-content{{font:12.5px/1.45 system-ui,sans-serif}}
      .leaflet-tooltip{{font:12.5px/1.45 system-ui,sans-serif;width:max-content;max-width:min(340px,80vw);white-space:normal}}
      .muted{{color:#6b7280}}
      .panel{{position:absolute;z-index:1000;background:rgba(255,255,255,.96);border:1px solid #d1d5db;border-radius:8px;
              box-shadow:0 1px 4px rgba(0,0,0,.15)}}
      .title{{top:10px;left:10px;max-width:360px;padding:10px 14px}}
      .title summary{{list-style:none;cursor:pointer}} .title summary::-webkit-details-marker{{display:none}}
      .kpis{{display:flex;gap:12px;margin:8px 0 2px}} .kpis div{{flex:1;min-width:0}}
      .kpis b{{display:block;font-size:20px;line-height:1.1;color:#111827;letter-spacing:-.01em}}
      .kpis em{{display:block;font-style:normal;font-size:10.5px;color:#6b7280;margin-top:1px}}
      .kpis span{{display:block;font-size:11.5px;line-height:1.3;color:#4b5563;margin-top:2px}}
      .title h1{{font-size:17px;margin:0;display:inline}} .title p{{margin:6px 0 0;color:#374151;font-size:13px}}
      .legend{{bottom:24px;left:10px;padding:9px 12px;font-size:12.5px}}
      .legend .sw{{display:inline-block;width:16px;height:11px;margin-right:6px;vertical-align:middle;border:1px solid #d1d5db;box-sizing:border-box}}
      .legend .dot{{display:inline-block;width:9px;height:9px;border-radius:50%;background:{STORE};margin:0 9px 0 3px}}
      .legend .pin{{display:inline-block;width:12px;height:12px;border-radius:50%;background:{SITE};margin:0 6px 0 2px}}
      .legend b{{display:block;margin-bottom:3px}}
      .legend-btn{{display:none}}
      main{{max-width:880px;margin:0 auto;padding:20px 18px 40px}}
      main h2{{font-size:20px;margin:6px 0 8px}} main h3{{font-size:16px;margin:22px 0 6px}}
      table{{border-collapse:collapse;width:100%;font-size:13.5px}}
      th,td{{padding:5px 8px;border-bottom:1px solid #e5e7eb;text-align:right}}
      th:nth-child(2),td:nth-child(2){{text-align:left}} th{{font-weight:600;color:#374151}}
      .figs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px}}
      .figs img{{width:100%;border:1px solid #e5e7eb}}
      .src{{font-size:12px;color:#6b7280}}
      @media (max-width:640px){{
        .title{{right:58px;max-width:none;padding:8px 10px}} .title h1{{font-size:15px}}
        .legend{{display:none;bottom:64px}} .legend.show{{display:block}}
        .legend-btn{{display:block;position:absolute;z-index:1000;bottom:24px;left:10px;padding:6px 12px;
                     border-radius:16px;border:1px solid #d1d5db;background:#fff;font:600 13px system-ui,sans-serif}}
        table{{font-size:12px}} th,td{{padding:4px 4px}}
      }}
    </style>
    <svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
      <pattern id="lila-hatch" patternUnits="userSpaceOnUse" width="7" height="7" patternTransform="rotate(45)">
        <rect width="2" height="7" fill="{LILA}"/></pattern></defs></svg>
    <details class="panel title" open>
      <summary><h1>Grocery access in Northwest Arkansas</h1></summary>
      <div class="kpis">
        <div><b>{t['pop_beyond_cutoff']:,}</b><span>residents ({t['pop_beyond_cutoff_share']:.1%}) beyond the
          USDA cutoff</span>{kpi_road}</div>
        <div><b>{t['low_access_units']} of {t['units']}</b><span>tracts low access</span></div>
        <div><b>{ss['top10_pop_served']:,}</b><span>reachable by 10 new stores</span></div>
      </div>
      <p>Benton and Washington counties. The USDA cutoff is 1 mile in town, 10 miles in the country, measured in a
         straight line from where people live.</p>
      <p>Orange pins are the 10 best spots for a new store. Hover or tap any area or pin for details.</p>{link3d}
    </details>
    <button class="legend-btn" type="button">Legend</button>
    <div class="panel legend">
      <b>Miles to nearest grocery store</b>{legend_rows}
      <div style="margin-top:5px"><span class="sw" style="background:#fff;border:2px solid {INK}"></span>Low-access tract (USDA)</div>
      <div><span class="sw" style="border:2px solid {INK};background:repeating-linear-gradient(135deg,{LILA} 0 1.5px,#fff 1.5px 5px)"></span>Low access + low income</div>
      <div><span class="dot"></span>Grocery store (OSM)*</div>
      <div><span class="pin"></span>Candidate site, 1-mile reach</div>
      <div class="muted" style="font-size:11px;margin-top:3px">*Includes stores just outside the counties.</div>
    </div>
    <main>
      <h2>What the map shows</h2>
      <p>Straight-line distance from where people live (each tract's population-weighted centroid) to the nearest of
         {s['stores']['full_grocery_stores']} full grocery stores mapped in OpenStreetMap. Half of residents live within
         {t['median_dist_mi_pop_weighted']:.1f} miles of one. <b>{t['low_access_units']} of {t['units']}</b> tracts are
         low access by the USDA rule (at least 500 people, or a third of the tract, beyond 1 mile in town or 10 miles in
         the country). <b>{t['lila_units']}</b> are also low income ({t['lila_pop']:,} residents), and
         <b>{t['veh_flag_units']}</b> have an estimated 100 or more households without a car living more than half a
         mile from a store ({t['veh_flag_units'] - t['veh_flag_units_uncertain']} clear,
         {t['veh_flag_units_uncertain']} uncertain within the survey margin of error).</p>
      {drive_p}
      <h3>Top 10 candidate sites for a new store</h3>
      <table><thead><tr><th>Rank</th><th>Area</th><th>New residents reached</th><th>No-car households</th>
        <th>Below poverty</th><th>Nearest store today (mi)</th></tr></thead><tbody>{rows}</tbody></table>
      <p>Together the ten sites would bring <b>{ss['top10_pop_served']:,}</b> residents who now live beyond the
         cutoff within a mile of a store, including {ss['top10_nocar_hh']:,} households without a car.</p>
      <p class="src">Method: a need-weighted greedy heuristic for the maximal covering location problem (Church &amp;
         ReVelle 1974). Each site counts only people that a higher-ranked site doesn't already reach. Ranks follow need:
         a resident counts 1, a resident below poverty 1 more, a household without a car 2 more. Population-only
         scoring picks the same {ss['same_sites_if_population_only_weights']} locations.</p>
      <h3>Print maps</h3>
      <div class="figs">{figs}</div>
      <p class="src">Data: U.S. Census Bureau ACS 2020-2024 5-year estimates, TIGER/Line 2024, 2020 Census centers of
         population; store points &copy; OpenStreetMap contributors (ODbL). Store data is volunteer-mapped and may be
         incomplete. Analysis and maps by Max Dodson.</p>
    </main>
    <script>
      window.addEventListener('load', function () {{
        var map = {m.get_name()};
        L.control.zoom({{position: 'bottomright'}}).addTo(map);
        L.control.scale({{position: 'bottomright', imperial: true, metric: false}}).addTo(map);
        var c = map.getContainer();
        c.after(document.querySelector('main'));  // folium writes the map div last; text goes below it
        document.querySelectorAll('.panel, .legend-btn').forEach(function (el) {{ c.appendChild(el); }});
        L.DomEvent.disableClickPropagation(c.querySelector('.legend-btn'));
        c.querySelector('.legend-btn').addEventListener('click', function () {{
          c.querySelector('.legend').classList.toggle('show'); }});
        if (window.innerWidth < 640) {{ document.querySelector('.title').removeAttribute('open'); }}
        // one detail view at a time: a popup closes every hover tooltip
        // a popup replaces hover tooltips and folds the title box so it can't cover the popup
        var title = c.querySelector('.title'), wasOpen = false;
        map.on('popupopen', function () {{
          c.classList.add('has-popup'); wasOpen = title.open; title.open = false; }});
        map.on('popupclose', function () {{
          c.classList.remove('has-popup'); if (wasOpen) title.open = true; }});
        map.invalidateSize();
        // keep the north-west corner clear of the title box on wide screens
        var left = window.innerWidth >= 900 ? c.querySelector('.title').offsetWidth + 24 : 12;
        map.fitBounds([[{miny}, {minx}], [{maxy}, {maxx}]],
                      {{paddingTopLeft: [left, 12], paddingBottomRight: [12, 12]}});
      }});
    </script>"""
    m.get_root().html.add_child(Element(page))
    m.get_root().header.add_child(Element(
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>Grocery & Retail Access in Northwest Arkansas</title>"
        '<meta property="og:title" content="Grocery access in Northwest Arkansas">'
        f'<meta property="og:description" content="{t["pop_beyond_cutoff"]:,} residents ({t["pop_beyond_cutoff_share"]:.1%}) '
        'live beyond the USDA grocery-access cutoff. Interactive map and 10 candidate store sites.">'
        + og_url_tags +
        '<meta name="twitter:card" content="summary_large_image">'
        '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 16 16%27%3E'
        '%3Ccircle cx=%278%27 cy=%278%27 r=%277%27 fill=%27%23d9480f%27/%3E%3C/svg%3E">'))
    out = DOCS / "index.html"
    m.save(str(out))
    # folium names every element with a random uuid; renumber them so rebuilds diff cleanly
    text, ids = out.read_text(encoding="utf-8"), {}
    text = re.sub(r"_[0-9a-f]{32}(?![0-9a-f])", lambda mo: ids.setdefault(mo.group(0), f"_{len(ids):04d}"), text)
    out.write_text(text, encoding="utf-8", newline="\n")
    return out


if __name__ == "__main__":
    print(main())
