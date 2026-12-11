"""The one-page shell around the map: the shared sites list, the site cards and the 2D/3D switch.

The 2D map, the 3D view, the list and the details card all read one embedded site list, so these tests check
that list against the analysis output and that the 3D view stays out of the page's first load.
"""
import json
import re
from pathlib import Path

import geopandas as gpd

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
SITES = gpd.read_file(ROOT / "data" / "processed" / "candidate_sites.geojson").sort_values("rank")
TRACTS = gpd.read_file(ROOT / "data" / "processed" / "tracts_access.geojson")


def embedded_sites():
    m = re.search(r"SITES = (\[.*?\]), HAS3D", PAGE)
    assert m, "the page script lost its embedded site list"
    return json.loads(m.group(1))


def test_embedded_sites_match_analysis():
    js = embedded_sites()
    assert [s["rank"] for s in js] == list(range(1, len(SITES) + 1))
    for s, (_, r) in zip(js, SITES.iterrows()):
        assert abs(s["lat"] - r.geometry.y) < 1e-4 and abs(s["lon"] - r.geometry.x) < 1e-4, s["rank"]
        assert s["reach"] == f"{int(r['pop_served']):,}"
        for v in (f"{int(r['pop_served']):,}", f"{int(r['nocar_hh']):,}", f"{int(r['pov_pop']):,}",
                  f"{r['store_mi']:.1f} mi"):
            assert v in s["card"], (s["rank"], v)


def test_panel_lists_every_site_in_rank_order():
    access_list = re.search(r'<ol class="sites only-access">(.*?)</ol>', PAGE, re.S).group(1)
    ranks = [int(x) for x in re.findall(r'<li><button type="button" data-rank="(\d+)"', access_list)]
    assert ranks == list(range(1, len(SITES) + 1))
    for _, r in SITES.iterrows():
        assert f"{int(r['pop_served']):,} new residents &middot; {int(r['nocar_hh']):,} households without a car" in PAGE
    total = json.loads((ROOT / "outputs" / "summary.json").read_text())["site_selection"]["top10_pop_served"]
    assert f"Together the {len(SITES)} sites reach {total:,} residents" in PAGE  # list footer, from the data


def test_every_tract_can_open_the_shared_card():
    found = set(re.findall(r'"geoid": "(\d{11})"', PAGE))
    assert found == set(TRACTS["GEOID"]), "tract features need a geoid so 2D and 3D share one selection"


def test_3d_loads_only_on_demand():
    assert not re.search(r"<script[^>]+3d/app\.js", PAGE), "the 3D bundle must not load with the page"
    assert "import('./3d/app.js')" in PAGE
    has3d = "HAS3D = true" in PAGE
    assert ('data-view="3d"' in PAGE) == has3d, "show the 2D|3D switch only when a real 3D scene is built"


def test_details_use_the_shared_card_not_map_popups():
    assert "bindPopup" not in PAGE and "L.popup" not in PAGE


def test_old_3d_address_redirects_to_the_one_page():
    page = (ROOT / "docs" / "3d" / "index.html").read_text(encoding="utf-8")
    assert "location.replace('../?view=3d'" in page and 'url=../?view=3d' in page
    assert "<!-- og:begin" in page and "<!-- og:end -->" in page  # scripts/3d/build_3d.py still fills the preview tags


def test_phone_sheet_collapses_below_peek():
    """Max (iPhone): the sheet can go down to a grabber + title bar so the map fills the screen; drag only on the
    grabber or header; a tap raises it; the 3D module follows --peek; reduced motion turns the slide off."""
    page = (Path(__file__).resolve().parents[1] / "docs" / "index.html").read_text(encoding="utf-8")
    assert "DETENTS = ['min', 'peek', 'half', 'full']" in page
    assert re.search(r'<button type="button" class="minbar" aria-expanded="false"\s+aria-label="10 proposed sites, show the panel">10 proposed sites', page)
    # hidden everywhere outside the phone's collapsed state, desktop included (the rule sits outside the media query)
    css_desktop = page.split("@media (max-width:999px)")[0]
    assert ".minbar{display:none}" in css_desktop
    assert "minBtn.setAttribute('aria-expanded'" in page and "#mapwrap.sheet-min .minbar{display:flex" in page
    assert "d === 'min' ? minH() : peekH()" in page  # --peek follows the collapsed bar
    assert "@media (prefers-reduced-motion: reduce){.panel.side{transition:none}}" in page
    assert "[$('.grab'), $('.side-head')].forEach" in page  # drag handles only
