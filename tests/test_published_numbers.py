"""The README, the web map and the 3D export must quote the numbers in summary.json.

If the data changes and a rebuild moves a headline number, these fail until the
prose is updated, so no page can show a stale figure.
"""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
S = json.loads((ROOT / "outputs" / "summary.json").read_text())
T, SS, ST = S["tracts"], S["site_selection"], S["stores"]

HEADLINES = {
    "people beyond the cutoff": f"{T['pop_beyond_cutoff']:,}",
    "share beyond the cutoff": f"{T['pop_beyond_cutoff_share']:.1%}",
    "low-access tracts": f"{T['low_access_units']} of {T['units']}",
    "low-access + low-income residents": f"{T['lila_pop']:,}",
    "full grocery stores": f"{ST['full_grocery_stores']}",
    "top-10 sites reach": f"{SS['top10_pop_served']:,}",
}
PAGES = {
    "README.md": HEADLINES,
    "docs/index.html": {k: v for k, v in HEADLINES.items() if k != "share beyond the cutoff"},
}


@pytest.mark.parametrize("page", PAGES)
def test_page_quotes_summary(page):
    text = (ROOT / page).read_text(encoding="utf-8")
    missing = {k: v for k, v in PAGES[page].items() if v not in text}
    assert not missing, f"{page} lacks current figures: {missing}"


def test_web_map_site_rows_match():
    text = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    for site in SS["sites"]:
        assert f"{site['pop_served']:,}" in text, site


def test_3d_export_matches_layers():
    d = json.loads((ROOT / "outputs" / "web" / "nwa_3d_export.json").read_text(encoding="utf-8"))
    feats = d["tracts"]["features"]
    assert len(feats) == T["units"]
    assert sum(f["properties"]["la_pop"] for f in feats) == T["pop_beyond_cutoff"]
    assert sum(f["properties"]["low_access"] for f in feats) == T["low_access_units"]
    assert len(d["stores"]) == ST["full_grocery_stores"]
    assert [c["pop_served"] for c in d["candidates"]] == [s["pop_served"] for s in SS["sites"]]
    xs = [x for f in feats for ring in f["geometry"]["coordinates"] for x in (ring if f["geometry"]["type"] == "Polygon" else ring[0])]
    assert all(-95.5 < p[0] < -93 and 35 < p[1] < 37 for p in xs[:2000]), "export must be lon/lat (EPSG:4326)"


def test_network_numbers_quoted():
    nc = S.get("network_comparison")
    if not nc:
        pytest.skip("no drive-network snapshot")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for v in (f"{nc['median_drive_to_straight_ratio']:.2f}", f"{nc['pop_beyond_cutoff_drive']:,}",
              f"{nc['pop_beyond_cutoff_drive_share']:.1%}", f"{nc['low_access_units_drive']} tracts"):
        assert v in readme, v


def test_detour_slope_quoted():
    nc = S.get("network_comparison")
    if not nc:
        pytest.skip("no drive-network snapshot")
    assert f"a regression slope over tract centroids, the ratio here is {nc['tract_detour_slope']:.2f}" in \
        (ROOT / "README.md").read_text(encoding="utf-8")


def test_web_page_test_count_is_current():
    """The 'How I built this' section quotes the number of tests the full suite collects."""
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from web_map import test_count
    n = test_count()
    page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    assert f"{n} automated tests run on every build" in page, f"rebuild the web map: the suite now has {n} tests"
