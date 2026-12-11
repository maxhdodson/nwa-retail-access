"""Interactive Leaflet map (folium) written to docs/index.html for GitHub Pages.
Every number on the page is read from outputs/summary.json."""
from __future__ import annotations

import html
import json
import re
import subprocess
import sys
from pathlib import Path

import folium
import geopandas as gpd
from branca.element import Element
from PIL import Image

from site_config import site_url

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"
DOCS = ROOT / "docs"
LILA = "#062A5C"  # hatch color shared with print map 2
# Screen-pixel nudges that keep city names off the candidate pins (constant at every zoom)
LABEL_NUDGE_PX = {"Bentonville": (-58, -14), "Rogers": (42, -4), "Springdale": (-62, 2), "Bella Vista": (-30, 0)}
MAPS = ROOT / "maps"

# Map style v2 (helpers/design/MAP_STYLE.md): single-hue blue ramp; yellow is only for candidate sites
BLUES = ["#E8F1FA", "#A8CDEF", "#4F9BDB", "#0A63B8", "#062A5C"]
NAVY, BLUE, SUN, GRAY2, COUNTY = "#041E42", "#0071CE", "#FFC220", "#6E6E73", "#6E6E73"
BINS = [0.5, 1, 2, 5]
LABELS = ["Under 0.5", "0.5 to 1", "1 to 2", "2 to 5", "5 or more"]
INK = STORE = "#1D1D1F"
CITIES = ["Bella Vista", "Bentonville", "Rogers", "Springdale", "Fayetteville", "Siloam Springs",
          "Prairie Grove", "Gentry"]
FIGS = [("01_distance_to_grocery.png", "Distance to the nearest grocery store by tract"),
        ("02_low_access_no_vehicle.png", "Low-access, low-income and vehicle-flag tracts"),
        ("03_candidate_sites.png", "Top 10 candidate store sites")]


def color_for(d: float) -> str:
    for i, b in enumerate(BINS):
        if d <= b:
            return BLUES[i]
    return BLUES[-1]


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
    """Short hover text: the tract, its distance and status, who lives there; low-access tracts add the
    reason (people beyond the cutoff), since the USDA rule counts block groups, not the tract centroid."""
    status = "Low access + low income" if r["lila"] else "Low access" if r["low_access"] else "Has access"
    cut = "1 mi town" if r["urban"] else "10 mi rural"
    lines = [
        f"<b>{r['NAMELSAD']}, {r['county']} County</b>",
        f"{r['dist_mi']:.1f} mi to nearest grocery &middot; {status}",
        f"<span class='muted'>{int(r['pop']):,} residents &middot; median family income {money(r['med_fam'])}</span>",
    ]
    if r["low_access"]:
        lines.append(f"{int(r['la_pop']):,} ({r['la_share']:.0%}) live beyond the {cut} cutoff")
    if r["veh_flag"]:
        lines.append("USDA no-car flag" + (" (uncertain)" if r["veh_uncert"] else ""))
    lines.append("<span class='muted'>Click for details</span>")
    return "<br>".join(lines)


def tract_popup(r) -> str:
    """Full detail on click, like the site popups."""
    status = "Low access + low income" if r["lila"] else "Low access" if r["low_access"] else "Has access"
    rule = "urban, 1 mi cutoff" if r["urban"] else "rural, 10 mi cutoff"
    veh = ""
    if r["veh_flag"]:
        veh = ("<br><b>USDA vehicle flag</b>" + (": uncertain, the survey margin of error spans 100"
                                                 if r["veh_uncert"] else ""))
    return (f"<b>{r['NAMELSAD']}, {r['county']} County</b><br>"
            f"{status} <span class='muted'>({rule})</span><br>"
            f"{r['dist_mi']:.1f} mi to {store_name(r['near_store'])}<br>"
            f"{int(r['pop']):,} residents; {int(r['la_pop']):,} ({r['la_share']:.0%}) live beyond the cutoff<br>"
            f"No-car households: {int(r['nocar_hh']):,}; {int(r['nocar_far']):,} over &frac12; mi from a store{veh}<br>"
            f"Below poverty: {pct(r['pov_rate'])} &middot; Median family income: {money(r['med_fam'])}<br>"
            "<span class='muted'>Low access counts people by block group: at least 500 people, or a third of the "
            "tract, beyond the cutoff.</span>")


def store_name(name) -> str:
    """OSM stores without a name read as a plain phrase, not "(unnamed)"."""
    return "nearest store (no name in OSM)" if not name or name == "(unnamed)" else html.escape(name)


REPO = "https://github.com/maxhdodson/nwa-retail-access"


def test_count() -> int | None:
    """How many automated tests the build runs, read from pytest's own collection (never typed in)."""
    try:
        out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", str(ROOT / "tests")],
                             capture_output=True, text=True, cwd=ROOT, timeout=300).stdout
        m = re.search(r"(\d+) tests? collected", out)
        return int(m.group(1)) if m else None
    except Exception:
        return None


def how_built(s: dict, osm_date: str, n_tests: int | None) -> str:
    """'How I built this': sources, process, tools. Every number comes from summary.json or the build."""
    t, ss, nc = s["tracts"], s["site_selection"], s.get("network_comparison")
    tests = (f"{n_tests} automated tests run on every build" if n_tests else "Automated tests run on every build")
    road = (f", and along the {nc['network_nodes']:,}-node OSM drive network (shortest path)" if nc else "")
    src = [
        ("American Community Survey 2020&ndash;2024, 5-year", "U.S. Census Bureau",
         "https://www.census.gov/programs-surveys/acs", "population, poverty, income, households without a car, with margins of error"),
        ("TIGER/Line 2024 + 2020 urban areas", "U.S. Census Bureau",
         "https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html",
         f"{t['units']} tracts, {s['block_groups']['units']} block groups, places, roads, water; urban vs. rural"),
        ("2020 Centers of Population", "U.S. Census Bureau",
         "https://www.census.gov/geographies/reference-files/time-series/geo/centers-population.html",
         "where people live inside each tract and block group"),
        (f"OpenStreetMap, snapshot {osm_date}", "OpenStreetMap contributors (Overpass API, OSMnx)",
         "https://www.openstreetmap.org/copyright", f"{s['stores']['full_grocery_stores']} full grocery stores and the drive network"),
        ("Food Access Research Atlas definitions", "USDA Economic Research Service",
         "https://www.ers.usda.gov/data-products/food-access-research-atlas/documentation",
         "low-access, low-income and vehicle rules (definitions only; no USDA data is used)"),
        ("Terrain Tiles (USGS 3DEP in the U.S.)", "Mapzen / AWS Open Data",
         "https://registry.opendata.aws/terrain-tiles/", "elevation for the 3D view"),
    ]
    src_rows = "".join(f'<li><a href="{u}">{n}</a> <span class="muted">&middot; {who}</span><br>{use}</li>'
                       for n, who, u, use in src)
    steps = [
        ("Question", "Who in Benton and Washington counties lives far from a full grocery store, and where would "
                     "a new one reach the most underserved people?"),
        ("Data", "Keyless public downloads only, cached with their URLs and dates in a manifest."),
        ("Distance", f"From each tract's and block group's population-weighted center to the nearest store: straight line, "
                     f"like the USDA{road}."),
        ("USDA rules", "Low access (500 people or a third of the tract beyond 1 mi in town, 10 mi rural), "
                       "low income and the vehicle flag, with survey margins of error."),
        ("Site selection", f"A need-weighted greedy maximal covering model over {ss['candidates_evaluated']:,} "
                           "grid points picks 10 sites; an uncalibrated Huff gravity model checks the top three."),
        ("Maps", "This Leaflet map (folium), three 300 dpi print maps (matplotlib) and a custom WebGL 3D view."),
        ("Checks", f"{tests}: populations reconcile exactly to ACS county totals, the USDA flags are recomputed "
                   "independently, and the headline numbers on this page and in the README must match the analysis output."),
    ]
    step_rows = "".join(f"<li><b>{h}.</b> {b}</li>" for h, b in steps)
    return f"""
      <details class="how" id="how-i-built-this" open>
        <summary><h3>How I built this</h3></summary>
        <div class="how-grid">
          <div><h4>Data sources</h4><ul class="how-src">{src_rows}</ul>
            <p class="src">Licenses: Census and USDA material is public domain; OSM data &copy; OpenStreetMap
               contributors, ODbL; terrain tiles under their providers' terms; code MIT.</p></div>
          <div><h4>Process</h4><ol class="how-steps">{step_rows}</ol>
            <h4>Tools</h4><p>Python, GeoPandas, OSMnx, NetworkX, matplotlib, Leaflet via folium, WebGL, GitHub Pages.</p>
            <h4>Built with</h4><p>Built with AI coding agents (Claude Code). The analysis was re-derived from the
               raw data in a separate review, and automated tests check the published numbers on every build.</p></div>
        </div>
        <p class="how-links"><a href="{REPO}">Code on GitHub</a> &middot; <a href="{REPO}#method">Method</a> &middot;
           <a href="{REPO}#limits">Limits</a> &middot; <a href="{REPO}#run-it">Rebuild everything with one command</a>
           (<code>python build.py</code>)</p>
      </details>"""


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
    # Absolute page URL for link previews (Open Graph needs full URLs): the published address unless
    # SITE_URL overrides it
    site = site_url()
    og_url_tags = (f'<meta property="og:url" content="{site}">'
                   f'<meta property="og:image" content="{site}og-image.jpg">'
                   '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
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
    tracts["pop_html"] = tracts.apply(tract_popup, axis=1)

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
        tracts[["tip", "pop_html", "dist_mi", "low_access", "lila", "geometry"]],
        name="Miles to nearest grocery (tracts)",
        style_function=lambda f: {
            "fillColor": color_for(f["properties"]["dist_mi"]), "fillOpacity": 0.8,
            "color": NAVY if f["properties"]["low_access"] else "white",
            "weight": 2.0 if f["properties"]["low_access"] else 0.5},
        highlight_function=lambda f: {"weight": 3, "color": BLUE},
        tooltip=folium.GeoJsonTooltip(fields=["tip"], labels=False, sticky=True),
        popup=folium.GeoJsonPopup(fields=["pop_html"], labels=False, max_width=320),
    ).add_to(m)

    # Low access + low income: the same diagonal hatch as print map 2 (an SVG pattern, see #lila-hatch)
    folium.GeoJson(
        tracts.loc[tracts["lila"], ["geometry"]], name="Low access + low income (hatch)", control=False,
        interactive=False,
        style_function=lambda f: {"fillColor": "url(#lila-hatch)", "fillOpacity": 1, "stroke": False},
    ).add_to(m)

    la = bgs[bgs["beyond"]].copy()
    la["tip"] = la.apply(lambda r: f"<b>{r['dist_mi']:.1f} mi to {store_name(r['near_store'])}</b><br>"
                                   f"Block group {r['GEOID'][-1]}, tract {int(r['GEOID'][5:9])}.{r['GEOID'][9:11]}, "
                                   f"{r['county']} County<br>{int(r['pop']):,} residents beyond the cutoff; "
                                   f"{int(r['nocar_hh']):,} no-car households", axis=1)
    folium.GeoJson(
        la[["tip", "geometry"]], name="Block groups beyond the cutoff (detail)", show=False,
        style_function=lambda f: {"fillColor": "#A8CDEF", "fillOpacity": 0.7, "color": NAVY, "weight": 0.8},
        tooltip=folium.GeoJsonTooltip(fields=["tip"], labels=False),
    ).add_to(m)

    folium.GeoJson(counties, name="County boundaries", interactive=False,
                   style_function=lambda f: {"fill": False, "color": COUNTY, "weight": 1}).add_to(m)

    fg = folium.FeatureGroup(name="Grocery stores (OpenStreetMap)")
    for _, r in stores.iterrows():
        where = r["city"] or ("" if r["in_study"] else "outside the two counties")
        folium.CircleMarker([r.geometry.y, r.geometry.x], radius=4, color="white", weight=1.5,
                            fill=True, fill_color=STORE, fill_opacity=1,
                            tooltip=f"<b>{store_name(r['name']).replace('nearest store (no name in OSM)', 'Store (no name in OSM)')}</b><br>{str(r['store_type']).capitalize()}"
                                    + (f"<br>{html.escape(where)}" if where else "")).add_to(fg)
    fg.add_to(m)

    fs = folium.FeatureGroup(name="Top 10 candidate sites")
    for _, r in sites.iterrows():
        folium.Circle([r.geometry.y, r.geometry.x], radius=1609.34, color=NAVY, weight=1.5,
                      dash_array="6 4", fill=True, fill_color=NAVY, fill_opacity=0.05, interactive=False).add_to(fs)
        tip = (f"<b>Site #{r['rank']}: {html.escape(r['place'])}</b><br>"
               f"New residents reached: <b>{int(r['pop_served']):,}</b><br>"
               f"Households with no car: {int(r['nocar_hh']):,} &middot; Below poverty: {int(r['pov_pop']):,}<br>"
               f"Nearest store today: {store_name(r['near_store']).replace('nearest store ', '')}, {r['store_mi']:.1f} mi<br>"
               f"<span class='muted'>Counts only people a higher-ranked site doesn't already reach.</span>")
        folium.Marker(
            [r.geometry.y, r.geometry.x],
            icon=folium.DivIcon(html=f'<div class="site-pin">{r["rank"]}</div>', icon_size=(26, 26),
                                icon_anchor=(13, 13), class_name="site-icon"),
            z_index_offset=(20 - int(r["rank"])) * 100,  # rank 1 on top where pins overlap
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
                          for c, l in zip(BLUES, LABELS))
    rows = "".join(f"<tr><td><span class=\"chip\">{r['rank']}</span></td><td>{html.escape(r['place'])}</td><td>{int(r['pop_served']):,}</td>"
                   f"<td>{int(r['nocar_hh']):,}</td><td>{int(r['pov_pop']):,}</td><td>{r['store_mi']:.1f}</td></tr>"
                   for _, r in sites.iterrows())
    link3d = ('\n      <p><a href="3d/">See the same data in 3D &rarr;</a></p>'
              if scene_is_real() else "")
    figs = "".join(f'<a href="img/{n.replace(".png", ".jpg")}"><img src="img/{n.replace(".png", ".jpg")}" '
                   f'alt="{alt}" loading="lazy"></a>' for n, alt in FIGS)
    osm_date = json.loads((RAW / "MANIFEST.json").read_text())["osm/overpass_grocery_nwa.json"]["downloaded"]
    how = how_built(s, osm_date, test_count())
    page = f"""
    <style>
      :root{{--navy:{NAVY};--blue:{BLUE};--blue-press:#0062B4;--sun:{SUN};--ink:{INK};--gray2:{GRAY2};
             --hair:rgba(0,0,0,.10);--fill:#F5F5F7;--ease:cubic-bezier(.25,.1,.25,1);
             --text:-apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI Variable Text","Segoe UI",system-ui,sans-serif;
             --display:-apple-system,"SF Pro Display","Segoe UI Variable Display","Segoe UI",system-ui,sans-serif}}
      html,body{{height:auto!important;overflow:auto!important;position:static!important}}
      body{{margin:0;font:14px/1.5 var(--text);color:var(--navy);background:#fff;-webkit-font-smoothing:antialiased}}
      a{{color:var(--blue);text-decoration:none}} a:hover{{color:var(--blue-press);text-decoration:underline}}
      :focus-visible{{outline:2px solid var(--blue);outline-offset:2px}}
      path.leaflet-interactive:focus{{outline:none}}  /* no browser ring around a clicked tract */
      .folium-map{{position:relative!important;height:82vh!important;width:100%!important;font-family:var(--text)}}
      .gray-tiles{{filter:grayscale(1) brightness(1.05) contrast(.92)}}
      .site-icon{{background:none;border:0}}
      .site-pin{{width:26px;height:26px;border-radius:50%;background:var(--sun);color:var(--navy);box-sizing:border-box;
                 font:700 12px/22px var(--text);font-variant-numeric:tabular-nums;text-align:center;
                 border:2px solid var(--navy);box-shadow:0 0 0 1.5px #fff,0 1px 3px rgba(4,30,66,.3);
                 transition:transform .2s var(--ease),box-shadow .2s var(--ease)}}
      .site-icon:hover .site-pin{{transform:scale(1.15);box-shadow:0 0 0 1.5px #fff,0 4px 12px rgba(4,30,66,.25)}}
      .city{{font:600 12px/16px var(--text);color:var(--navy);text-align:center;white-space:nowrap;
             text-shadow:0 0 3px #fff,0 0 3px #fff,0 0 3px #fff,0 0 3px #fff}}
      /* frosted light panels: info box, legend, layer list, popups, tooltips */
      .panel,.leaflet-control-layers,.leaflet-popup-content-wrapper,.leaflet-tooltip,.legend-btn{{
        background:rgba(255,255,255,.96);color:var(--navy);border:1px solid rgba(0,0,0,.08);border-radius:14px;
        box-shadow:0 1px 2px rgba(4,30,66,.06),0 8px 28px rgba(4,30,66,.12)}}
      @supports ((-webkit-backdrop-filter:blur(1px)) or (backdrop-filter:blur(1px))){{
        .panel,.leaflet-control-layers,.legend-btn{{background:rgba(255,255,255,.78);
          -webkit-backdrop-filter:saturate(180%) blur(20px);backdrop-filter:saturate(180%) blur(20px)}}}}
      .leaflet-popup-content-wrapper,.leaflet-popup-tip{{opacity:1!important;background:#fff}}
      .leaflet-popup-tip{{box-shadow:none;border:1px solid rgba(0,0,0,.08)}}
      .leaflet-popup-content{{font:13px/1.5 var(--text);margin:14px 16px;font-variant-numeric:tabular-nums}}
      .leaflet-container a.leaflet-popup-close-button{{color:var(--gray2);top:6px;right:6px}}
      .has-popup .leaflet-tooltip-pane{{display:none}}
      /* tooltips float over dark tracts, so they stay near-opaque for legible grey text */
      .leaflet-tooltip{{font:13px/1.45 var(--text);padding:8px 12px;width:max-content;max-width:min(360px,80vw);
                        background:rgba(255,255,255,.94);
                        white-space:normal;font-variant-numeric:tabular-nums}}
      .leaflet-tooltip-left:before,.leaflet-tooltip-right:before,.leaflet-tooltip-top:before,.leaflet-tooltip-bottom:before{{display:none}}
      .muted{{color:var(--gray2)}}
      /* panels sit above markers (600) but below tooltips (650) and popups (700) */
      .panel{{position:absolute;z-index:640;padding:14px 16px}}
      .leaflet-tooltip{{opacity:1!important}}
      .chip{{display:inline-block;width:22px;height:22px;border-radius:50%;background:var(--sun);color:var(--navy);
             border:2px solid var(--navy);box-sizing:border-box;font:700 11px/18px var(--text);text-align:center;
             font-variant-numeric:tabular-nums}}
      .title{{top:12px;left:12px;max-width:372px}}
      .title summary{{list-style:none;cursor:pointer}} .title summary::-webkit-details-marker{{display:none}}
      .title h1{{font:700 19px/1.15 var(--display);letter-spacing:-.02em;margin:0;display:inline;color:var(--navy)}}
      .title p{{margin:8px 0 0;color:var(--gray2);font-size:13px}}
      .kpis{{display:flex;gap:6px;margin:12px -6px 2px;padding:6px;background:var(--fill);border-radius:18px}}
      .kpis div{{flex:1;min-width:0;background:#fff;border-radius:12px;padding:8px 9px}}
      .kpis b{{display:block;font:700 19px/1.1 var(--display);letter-spacing:-.02em;color:var(--navy);
               font-variant-numeric:tabular-nums}}
      .kpis em{{display:block;font-style:normal;font-size:11px;color:var(--gray2);margin-top:2px}}
      .kpis span{{display:block;font-size:11.5px;line-height:1.3;color:var(--gray2);margin-top:3px}}
      .legend{{bottom:24px;left:12px;font-size:12.5px;color:var(--ink)}}
      .legend .sw{{display:inline-block;width:16px;height:11px;margin-right:7px;vertical-align:middle;border-radius:3px;
                   border:1px solid rgba(0,0,0,.10);box-sizing:border-box}}
      .legend .dot{{display:inline-block;width:9px;height:9px;border-radius:50%;background:{STORE};margin:0 10px 0 3px;
                    box-shadow:0 0 0 1.5px #fff}}
      .legend .pin{{display:inline-block;width:12px;height:12px;border-radius:50%;background:var(--sun);
                    border:2px solid var(--navy);box-sizing:border-box;margin:0 7px 0 2px;vertical-align:-1px}}
      .legend b{{display:block;margin-bottom:5px;font-weight:600;font-size:13px;color:var(--navy)}}
      .legend div{{line-height:1.7}}
      .legend-btn{{display:none}}
      /* controls: white rounded zoom stack, iOS-style layer switches */
      .leaflet-bar{{border:1px solid rgba(0,0,0,.08)!important;border-radius:12px!important;overflow:hidden;
                    box-shadow:0 1px 2px rgba(4,30,66,.06),0 8px 28px rgba(4,30,66,.12)!important}}
      .leaflet-bar a{{width:36px!important;height:36px!important;line-height:36px!important;color:var(--navy)!important;
                      border-bottom:1px solid var(--hair)!important;font:500 18px/36px var(--text)!important;
                      transition:background .15s var(--ease)}}
      .leaflet-bar a:last-child{{border-bottom:0!important}} .leaflet-bar a:hover{{background:var(--fill)!important}}
      .leaflet-control-layers-toggle{{border-radius:14px}}
      .leaflet-control-layers-expanded{{padding:12px 14px;font:13px/1.4 var(--text)}}
      .leaflet-control-layers label{{display:block;margin:4px 0}}
      .leaflet-control-layers-separator{{border-top:1px solid var(--hair)}}
      .leaflet-control-layers input[type=checkbox]{{appearance:none;-webkit-appearance:none;width:30px;height:18px;
        border-radius:9px;background:#D2D2D7;position:relative;vertical-align:-4px;margin:0 8px 0 0;cursor:pointer;
        transition:background .2s var(--ease)}}
      .leaflet-control-layers input[type=checkbox]::after{{content:"";position:absolute;top:2px;left:2px;width:14px;
        height:14px;border-radius:50%;background:#fff;box-shadow:0 1px 2px rgba(0,0,0,.25);transition:transform .2s var(--ease)}}
      .leaflet-control-layers input[type=checkbox]:checked{{background:var(--blue)}}
      .leaflet-control-layers input[type=checkbox]:checked::after{{transform:translateX(12px)}}
      .leaflet-control-layers input[type=radio]{{accent-color:var(--blue)}}
      .leaflet-control-scale-line{{border-color:var(--navy);color:var(--ink);background:rgba(255,255,255,.8)}}
      .leaflet-tooltip-pane > *,.leaflet-popup{{animation:rise .25s var(--ease)}}
      @keyframes rise{{from{{opacity:0;translate:0 4px}}to{{opacity:1;translate:0 0}}}}
      main{{max-width:880px;margin:0 auto;padding:28px 18px 48px}}
      main h2{{font:700 26px/1.15 var(--display);letter-spacing:-.02em;margin:6px 0 10px}}
      main h3{{font:600 18px/1.25 var(--display);margin:28px 0 8px}}
      main p{{color:#1D1D1F}}
      main table{{border-collapse:collapse;width:100%;font-size:13.5px;font-variant-numeric:tabular-nums}}
      main th,main td{{padding:7px 8px;border-bottom:1px solid var(--hair);text-align:right}}
      main th:nth-child(2),main td:nth-child(2){{text-align:left}} main th{{font-weight:600;color:var(--gray2)}}
      main td:first-child{{font-weight:600;color:var(--navy)}}
      .leaflet-popup-content table,.leaflet-popup-content td{{border:0;padding:0;text-align:left;font-weight:400}}
      .figs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}}
      .figs img{{width:100%;display:block;border-radius:14px;box-shadow:0 1px 2px rgba(4,30,66,.06),0 8px 28px rgba(4,30,66,.10);
                 transition:transform .2s var(--ease)}}
      .figs a:hover img{{transform:translateY(-2px)}}
      .src{{font-size:12px;color:var(--gray2)!important}}
      .how{{margin:36px 0 18px;padding:22px 24px;background:var(--fill);border-radius:18px}}
      .how summary{{list-style:none;cursor:pointer}} .how summary::-webkit-details-marker{{display:none}}
      .how summary h3{{display:inline;margin:0;font:700 26px/1.15 var(--display);letter-spacing:-.02em}}
      .how summary h3::after{{content:"";display:inline-block;width:7px;height:7px;margin:0 0 3px 10px;
        border-right:2px solid var(--gray2);border-bottom:2px solid var(--gray2);transform:rotate(45deg);
        transition:transform .2s var(--ease)}}
      .how:not([open]) summary h3::after{{transform:rotate(-45deg)}}
      .how-grid{{display:grid;grid-template-columns:1fr 1fr;gap:28px;margin-top:14px}}
      .how h4{{font:600 13px/1.3 var(--text);color:var(--gray2);margin:14px 0 6px;letter-spacing:.01em}}
      .how h4:first-child{{margin-top:0}}
      .how ul,.how ol{{margin:0;padding-left:18px;font-size:13.5px}} .how li{{margin:0 0 8px}}
      .how p{{font-size:13.5px;margin:0}} .how-src{{list-style:none;padding-left:0!important}}
      .how-links{{margin-top:16px!important;padding-top:12px;border-top:1px solid var(--hair)}}
      .how code{{color:var(--navy);background:#E8E8ED;border-radius:6px;padding:1px 6px;
                 font:12.5px ui-monospace,"SF Mono","Cascadia Mono",Consolas,monospace}}
      /* below 1000 px the legend folds into a pill so it doesn't sit on the western tracts */
      @media (max-width:999px){{
        .legend{{display:none;bottom:76px}} .legend.show{{display:block}}
        .legend-btn{{display:block;position:absolute;z-index:640;bottom:24px;left:12px;min-height:44px;padding:0 18px;
                     border-radius:22px;font:600 14px var(--text);color:var(--navy);cursor:pointer}}
      }}
      @media (max-width:640px){{
        .title{{right:58px;max-width:none;padding:10px 12px}} .title h1{{font-size:16px}}
        main{{padding:20px 16px 40px}}
        .how{{padding:16px}} .how-grid{{grid-template-columns:1fr;gap:4px}}
        main table{{font-size:12px}} main th,main td{{padding:5px 4px}}
      }}
      @media (prefers-reduced-motion:reduce){{
        *,*::before,*::after{{transition:none!important;animation:none!important}}
        .site-icon:hover .site-pin{{transform:none}}
      }}
    </style>
    <svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
      <pattern id="lila-hatch" patternUnits="userSpaceOnUse" width="6" height="6" patternTransform="rotate(45)">
        <rect width="1.2" height="6" fill="{LILA}"/></pattern></defs></svg>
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
      <p>Yellow pins are the 10 best spots for a new store. Hover or tap any area or pin for details.</p>{link3d}
    </details>
    <button class="legend-btn" type="button">Legend</button>
    <div class="panel legend">
      <b>Miles to nearest grocery store</b>{legend_rows}
      <div style="margin-top:5px"><span class="sw" style="background:#fff;border:2px solid {NAVY}"></span>Low-access tract (USDA)</div>
      <div><span class="sw" style="border:2px solid {NAVY};background:repeating-linear-gradient(135deg,{LILA} 0 1.2px,#fff 1.2px 4.5px)"></span>Low access + low income</div>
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
      {how}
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
        var how = document.getElementById('how-i-built-this');
        if (window.innerWidth < 640) {{
          document.querySelector('.title').removeAttribute('open');
          if (location.hash !== '#how-i-built-this') how.removeAttribute('open');  // collapsed on phones
        }}
        function showHow() {{ how.open = true; how.scrollIntoView({{block: 'start'}}); }}
        if (location.hash === '#how-i-built-this') requestAnimationFrame(showHow);  // after the map is laid out
        window.addEventListener('hashchange', function () {{
          if (location.hash === '#how-i-built-this') showHow(); }});
        // one detail view at a time: a popup closes every hover tooltip
        // a popup replaces hover tooltips and folds the title box so it can't cover the popup
        var title = c.querySelector('.title'), wasOpen = false;
        map.on('popupopen', function () {{
          c.classList.add('has-popup'); wasOpen = title.open; title.open = false; }});
        map.on('popupclose', function () {{
          c.classList.remove('has-popup'); if (wasOpen) title.open = true; }});
        map.invalidateSize();
        // keep the north-west corner clear of the title box on wide screens
        var card = c.querySelector('.title');
        var left = window.innerWidth > 640 && card.open ? card.offsetWidth + 24 : 12;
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
        '%3Ccircle cx=%278%27 cy=%278%27 r=%276%27 fill=%27%23FFC220%27 stroke=%27%23041E42%27 stroke-width=%272%27/%3E%3C/svg%3E">'))
    out = DOCS / "index.html"
    m.save(str(out))
    # folium names every element with a random uuid; renumber them so rebuilds diff cleanly
    text, ids = out.read_text(encoding="utf-8"), {}
    text = re.sub(r"_[0-9a-f]{32}(?![0-9a-f])", lambda mo: ids.setdefault(mo.group(0), f"_{len(ids):04d}"), text)
    out.write_text(text, encoding="utf-8", newline="\n")
    return out


if __name__ == "__main__":
    print(main())
