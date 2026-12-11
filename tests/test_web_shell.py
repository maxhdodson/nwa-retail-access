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
        assert f"{r['store_mi']:.1f} mi" in s["card"], s["rank"]
        # community reach is one secondary line, after the market section (Max)
        n = int(r["pop_served"])
        line = (f"would bring {n:,} residents now beyond the USDA cutoff to within it" if n
                else "would bring no one now beyond the USDA cutoff to within it")
        assert line in s["card"] and s["card"].index("Community reach:") > s["card"].index('<section class="mkt">'), s["rank"]
        assert not re.search(r"\{[a-z_]+\(|\{m\[", s["card"]), (s["rank"], "unfilled template")


def test_panel_lists_every_site_in_rank_order():
    """One list, one ranking: no second (access) list and no lens switch."""
    assert 'class="sites only-access"' not in PAGE and 'class="lens"' not in PAGE
    lst = re.search(r'<ol class="sites mkt">(.*?)</ol>', PAGE, re.S).group(1)
    ranks = [int(x) for x in re.findall(r'<li[^>]*><button type="button" data-rank="(\d+)"', lst)]
    assert ranks == list(range(1, len(SITES) + 1))
    total = json.loads((ROOT / "outputs" / "summary.json").read_text())["site_selection"]["top10_pop_served"]
    assert f"together the {len(SITES)} sites would bring <b>{total:,}</b> residents" in PAGE.lower()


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


def test_no_internal_notes_in_published_page():
    """The page and its scripts/styles carry no reviewer names or review-round tags (anyone can view the source)."""
    import re
    src = PAGE.replace("Max Dodson", "")
    for pat in (r"\bMax\b", r"\bMaster\b", r"Design [MNR]\d", r"\bQA\b", r"gis-3d", r"\(Research"):
        assert not re.search(pat, src), pat


def test_community_reach_speaks_to_visitors():
    sec = PAGE[PAGE.index('id="community-reach"'):PAGE.index("<h3>Print maps</h3>")]
    for bad in ("For context, not for ranking", ">README<", "access instead", "Turn on"):
        assert bad not in sec, bad
    assert "context, not a factor in the ranking" in sec
