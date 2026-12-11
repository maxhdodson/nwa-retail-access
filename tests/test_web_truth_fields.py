"""The web map's tract hover text and click popup must keep the facts behind each USDA flag.

A styling pass once shortened the tooltip and silently dropped why a tract is low access
and the vehicle flag. These tests fail if that happens again.
"""
import sys
from pathlib import Path

import geopandas as gpd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import web_map  # noqa: E402

TRACTS = gpd.read_file(ROOT / "data" / "processed" / "tracts_access.geojson")
PAGE = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")


def rows():
    return [r for _, r in TRACTS.iterrows()]


@pytest.mark.parametrize("r", rows(), ids=lambda r: r["GEOID"])
def test_tract_text_keeps_truth_fields(r):
    tip, pop = web_map.tract_tip(r), web_map.tract_popup(r)
    for text in (tip, pop):
        assert f"{r['dist_mi']:.1f} mi" in text  # distance
    status = "Low access + low income" if r["lila"] else "Low access" if r["low_access"] else "Has access"
    assert status in tip and status in pop  # USDA status incl. LILA
    beyond = f"{int(r['la_pop']):,} ({r['la_share']:.0%}) live beyond the"
    assert beyond in pop
    if r["low_access"]:
        assert beyond in tip  # the reason for the flag, on hover
    if r["veh_flag"]:
        assert "USDA vehicle flag" in pop and "no-car flag" in tip
        assert ("uncertain" in pop) == bool(r["veh_uncert"])  # MOE status
    assert f"{int(r['nocar_far']):,} over" in pop


def test_published_page_has_every_low_access_reason():
    la = TRACTS[TRACTS["low_access"]]
    missing = [g for g, r in la.iterrows() if f"{int(r['la_pop']):,} ({r['la_share']:.0%}) live beyond the" not in PAGE]
    assert not missing, f"docs/index.html lacks the low-access reason for {len(missing)} tracts; rebuild the web map"


def test_tooltips_opaque_and_map_under_panels():
    """Hover text carries truth lines, so it is fully opaque; the map (with Leaflet's controls, z 1000 inside it)
    is its own layer under the panels, so no map control draws over the open panel or details card."""
    assert ".panel{position:absolute;z-index:640;" in PAGE
    assert ".folium-map{position:absolute!important;inset:0;z-index:0;" in PAGE
    assert ".leaflet-tooltip{opacity:1!important}" in PAGE
    assert "(unnamed)" not in PAGE
