"""Grocery pipeline layer: clean data, honest wording, distances that recompute."""
import json
import math
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "raw" / "pipeline" / "grocery_pipeline.csv"
S = json.loads((ROOT / "outputs" / "summary.json").read_text())
PP = S["pipeline"]
PAGE = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")
P = pd.read_csv(CLEAN, dtype={"id": str})


def text(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def test_clean_file_names_parents_and_generic_formats_only():
    raw = CLEAN.read_text(encoding="utf-8")
    for banner in ("Supercenter", "Neighborhood Market", "Whole Foods Market", "Desi District"):
        assert banner not in raw, banner
    assert "chain" not in P.columns and set(P["status"]) <= {"approved", "announced", "land only", "opened", "unverified"}
    assert (P.loc[P["id"] == "P5", "parent"] == "Walmart Inc. (reported by council members, unconfirmed)").all()


def test_every_row_has_a_source_and_date():
    assert P["primary_source_url"].str.startswith("https://").all()
    assert pd.to_datetime(P["status_date"]).notna().all() and pd.to_datetime(P["primary_source_date"]).notna().all()


def test_distances_recompute_independently():
    sites = pd.read_csv(ROOT / "outputs" / "candidate_sites.csv")

    def mi(a, b, c, d):  # haversine, miles
        p1, p2, dl = math.radians(a), math.radians(c), math.radians(d - b)
        h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        return 2 * 3958.8 * math.asin(math.sqrt(h))
    for x in PP["projects"]:
        d = [(mi(x["lat"], x["lon"], r.lat, r.lon), int(r["rank"])) for _, r in sites.iterrows()]
        best = min(d)
        assert best[1] == x["nearest_site"] and abs(best[0] - x["nearest_site_mi"]) < 0.02, x["id"]


def test_near_count_counts_store_projects_only():
    stores = [x for x in PP["projects"] if x["status"] in ("approved", "announced")]
    assert PP["store_projects_located"] == len(stores) == 5
    near = [x for x in stores if x["nearest_site_mi"] <= 2]
    assert PP["store_projects_near"] == len(near) == 2 and PP["approved_near"] == 2
    assert [(n["site"], round(n["mi"], 1)) for n in PP["near"]] == [(5, 0.9), (3, 1.5)]
    assert [n["id"] for n in PP["not_located"]] == ["P9"]


def test_page_layer_markers_and_wording():
    pipe = json.loads(re.search(r"PIPE = (\[.*?\]);", PAGE).group(1).replace("<\\/", "</"))
    assert sorted(x["id"] for x in pipe) == sorted(P.dropna(subset=["lat"])["id"]) and "P9" not in {x["id"] for x in pipe}
    for x in pipe:
        approx = P.loc[P["id"] == x["id"], "approximate"].iloc[0] == "yes"
        assert ("Location approximate" in x["card"]) == approx and ("approximate location" in x["tip"]) == approx
        assert "Source</a>" in x["card"] and "Nearest candidate site" in x["card"]
    assert next(x for x in pipe if x["id"] == "P6")["card"].count("Land purchase, no announced plan") >= 1
    p5 = next(x for x in pipe if x["id"] == "P5")  # the heading is the project; the unconfirmed company is a muted line
    assert "Walmart" not in re.search(r"<b>(.*?)</b>", p5["card"]).group(1) and "Walmart" not in p5["tip"]
    assert "Grocery store, ~50,000 sq ft (Fayetteville)" in p5["card"]
    assert "Grocer not named in filings; council members said Walmart (unconfirmed)" in p5["card"]
    p6 = next(x for x in pipe if x["id"] == "P6")["tip"]
    assert p6.count("no announced plan") == 1, p6
    p8 = next(x for x in pipe if x["id"] == "P8")["card"]
    assert "date unconfirmed" in p8 and "shown for context" in p8
    assert "OpenStreetMap store point" in next(x for x in pipe if x["id"] == "P7")["card"]
    assert "council vote unconfirmed" in p5["card"]
    assert "9 rows (7 store projects" in PAGE
    assert "Grocery pipeline (since 2024)" in PAGE and "pdot s-land-only" in PAGE
    sec = text(PAGE.split("Where grocers are already building")[1].split("<h3>")[0])
    assert "2 of 5" in sec and "small sample" in sec and "not proof" in sec and "validat" not in sec.lower()


def test_site_cards_name_the_nearby_project():
    sites = json.loads(re.search(r"SITES = (\[.*?\]), HAS3D", PAGE).group(1).replace("<\\/", "</"))
    noted = {s["rank"] for s in sites if "pipe-note" in s["card"]}
    dropped = PP["sensitivity"]["business"]["dropped"]
    assert noted == {5, 3} | set(dropped)  # nearby projects, plus the site replaced in the sensitivity run
    assert {s["rank"] for s in sites if "Replaced if approved projects open" in s["card"]} == set(dropped)


def test_readme_section_and_unplaced_project():
    assert "Where grocers are already building.**" in README and "**2 of 5**" in README
    assert "1 permit with an unconfirmed outcome" in README and "grocery_pipeline.csv" in README
    assert "validated" not in README.split("Where grocers are already building.**")[1].split("\n")[0]


def test_sensitivity_run_is_reported_and_consistent():
    sv = PP["sensitivity"]
    assert sv["added"] == sorted(P.loc[(P["status"] == "approved") & P["lat"].notna(), "id"])
    # community reach side: the access-first comparison set
    assert sv["pop_beyond_before"] == S["tracts"]["pop_beyond_cutoff"] and sv["top10_pop_before"] == S["access_first"]["top10_pop_served"]
    assert sv["sites_kept"] + sv["sites_new"] == len(sv["top10_after"]) == 10
    assert sum(p["pop_now_within"] for p in sv["per_site"]) == sv["top10_pop_before"] - sum(p["pop_still_beyond"] for p in sv["per_site"])
    assert sv["pop_nearer_within"] + sv["pop_nearer_still_beyond"] == sv["pop_nearer_store"]  # QA pass 43
    # business side: the same selection rerun with the approved projects open
    bz = sv["business"]
    assert bz["sites_kept"] + len(bz["dropped"]) == len(bz["top10_after"]) == 10
    sec = text(PAGE.split("Where grocers are already building")[1].split("<h3>")[0])
    assert "approved or rezoned projects counted as open stores" in sec
    assert f"{bz['sites_kept']} of the 10 sites hold" in sec
    assert "USDA cutoff" not in sec  # the access aside is gone (editor's pass)
    for r, w in sv["with_approved"].items():  # each card carries its figure with the approved projects open
        assert w["alone_lo"] <= next(m for m in S["market"]["sites"] if m["rank"] == int(r))["alone_lo"] + 1
    rd = README.split("Where grocers are already building.**")[1].split("\n")[0]
    assert f"keeps {bz['sites_kept']} of the {len(bz['top10_after'])} sites" in rd


def test_sensitivity_recomputes_independently():
    """No block group beyond the cutoff lies within its cutoff of an approved project (straight line, haversine)."""
    import geopandas as gpd
    bg = gpd.read_file(ROOT / "outputs" / "nwa_retail_access.gpkg", layer="blockgroups_access")
    far = bg[bg["beyond"].astype(bool)]
    pts = far.to_crs("EPSG:3433").geometry.representative_point()  # coarse check on block-group shapes
    a = P[(P["status"] == "approved") & P["lat"].notna()]
    ap = gpd.GeoSeries(gpd.points_from_xy(a["lon"], a["lat"]), crs="EPSG:4326").to_crs("EPSG:3433")
    reach = far["thresh_mi"].to_numpy() * 5280
    hit = [(pts.distance(p).to_numpy() <= reach).sum() for p in ap]
    assert PP["sensitivity"]["pop_beyond_after"] == PP["sensitivity"]["pop_beyond_before"]
    assert sum(hit) == 0, hit
