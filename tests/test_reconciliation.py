"""Reconciliation checks: the outputs must agree with the source data.

Run after analysis.py (run_all.py does this automatically).
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import analysis  # noqa: E402

OUT = ROOT / "outputs"
GPKG = OUT / "nwa_retail_access.gpkg"


@pytest.fixture(scope="module")
def summary():
    return json.loads((OUT / "summary.json").read_text())


@pytest.fixture(scope="module")
def tracts():
    return gpd.read_file(GPKG, layer="tracts_access")


@pytest.fixture(scope="module")
def bgs():
    return gpd.read_file(GPKG, layer="blockgroups_access")


@pytest.fixture(scope="module")
def acs_county():
    return analysis.county_totals(analysis.acs_frame())


def test_tract_population_matches_acs_county_totals(tracts, acs_county):
    for fips in analysis.COUNTIES:
        t = tracts[tracts["GEOID"].str[:5] == fips]
        assert t["pop"].sum() == acs_county.loc[fips, "pop"], fips


def test_blockgroup_population_matches_acs_county_totals(bgs, acs_county):
    for fips in analysis.COUNTIES:
        b = bgs[bgs["GEOID"].str[:5] == fips]
        assert b["pop"].sum() == acs_county.loc[fips, "pop"], fips


def test_no_vehicle_households_match_county_totals(tracts, acs_county):
    for fips in analysis.COUNTIES:
        t = tracts[tracts["GEOID"].str[:5] == fips]
        assert t["nocar_hh"].sum() == acs_county.loc[fips, "nocar_hh"], fips


def test_every_tract_has_geometry_data_and_distance(tracts):
    assert len(tracts) == tracts["GEOID"].nunique()
    assert tracts["pop"].notna().all()
    assert tracts["dist_mi"].notna().all() and (tracts["dist_mi"] >= 0).all()
    assert tracts.geometry.is_valid.all()


def test_tract_count_matches_tiger(tracts):
    tiger = gpd.read_file(analysis.RAW / "tiger" / "tl_2024_05_tract.zip", ignore_geometry=True)
    n = ((tiger["STATEFP"] + tiger["COUNTYFP"]).isin(analysis.COUNTIES)).sum()
    assert len(tracts) == n


def test_store_counts_reconcile(summary):
    st = summary["stores"]
    raw = json.loads((analysis.RAW / "osm" / "overpass_grocery_nwa.json").read_text())
    assert st["osm_features"] == len(raw["elements"])
    assert st["full_grocery_tagged"] - st["duplicates_removed"] == st["full_grocery_stores"]
    assert sum(st["by_type"].values()) == st["full_grocery_stores"]
    stores = gpd.read_file(GPKG, layer="grocery_stores")
    assert len(stores) == st["full_grocery_stores"]
    assert stores["in_study"].sum() == st["in_study_area"]
    by_cty = sum(v["stores_in_county"] for v in summary["by_county"].values())
    assert by_cty == st["in_study_area"]


def test_no_duplicate_stores_within_250ft():
    stores = gpd.read_file(GPKG, layer="grocery_stores").to_crs(analysis.PROJ)
    xy = np.c_[stores.geometry.x, stores.geometry.y]
    d = np.hypot(*(xy[:, None, :] - xy[None, :, :]).transpose(2, 0, 1))
    np.fill_diagonal(d, np.inf)
    assert d.min() >= 250


def test_low_access_flags_follow_the_usda_rule(tracts, bgs):
    """Recount people beyond the cutoff from the block-group layer, then apply 500 / 33%."""
    cut = tracts.set_index("GEOID")["thresh_mi"]
    b = bgs.assign(tract=bgs["GEOID"].str[:11])
    beyond = b["dist_mi"] > b["tract"].map(cut)
    la_pop = b[beyond].groupby("tract")["pop"].sum().reindex(tracts["GEOID"]).fillna(0).values
    assert (tracts["la_pop"].values == la_pop).all()
    share = np.where(tracts["pop"] > 0, la_pop / tracts["pop"].clip(lower=1), 0)
    expected = (la_pop >= 500) | (share >= 0.33)
    assert (tracts["low_access"].values == expected).all()
    assert tracts.loc[tracts["lila"], "low_access"].all()


def test_low_income_follows_the_usda_rule(tracts, summary):
    r = summary["rules"]
    li = ((tracts["pov_rate"] >= 0.20) | (tracts["med_fam"] <= 0.8 * r["state_med_fam"])
          | (tracts["med_fam"] <= 0.8 * r["metro_med_fam"]))
    assert (tracts["low_income"] == li).all()
    assert (tracts["lila"] == (tracts["low_access"] & tracts["low_income"])).all()


def test_vehicle_flag_and_uncertainty(tracts, bgs):
    b = bgs.assign(tract=bgs["GEOID"].str[:11])
    far = b[b["dist_mi"] > 0.5].groupby("tract")["nocar_hh"].sum().reindex(tracts["GEOID"]).fillna(0).values
    assert (tracts["nocar_far"].values == far).all()
    assert (tracts["veh_flag"].values == (far >= 100)).all()
    # uncertain flags are a subset of flags; "possible" ones are never flagged
    assert not (tracts["veh_uncert"] & ~tracts["veh_flag"]).any()
    assert not (tracts["veh_possible"] & tracts["veh_flag"]).any()


def test_acs_comparison_rows_present(summary):
    """State and metro median family income came from the ACS file, not a hard-coded value."""
    acs = analysis.acs_frame()
    assert summary["rules"]["state_med_fam"] == acs.loc[analysis.STATE_GEO, "med_fam"]
    assert summary["rules"]["metro_med_fam"] == acs.loc[analysis.METRO_GEO, "med_fam"]


def test_distance_matches_independent_geodesic_check(tracts):
    """Spot-check projected distances against a haversine calculation."""
    stores = gpd.read_file(GPKG, layer="grocery_stores").to_crs("EPSG:4326")
    t = tracts[tracts["pop"] > 0]
    lat1, lon1 = np.radians(t["pw_lat"].values)[:, None], np.radians(t["pw_lon"].values)[:, None]
    lat2, lon2 = np.radians(stores.geometry.y.values), np.radians(stores.geometry.x.values)
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    hav = 2 * 3958.8 * np.arcsin(np.sqrt(a))
    rel = np.abs(hav.min(axis=1) - t["dist_mi"].values) / t["dist_mi"].values
    print("max relative difference:", rel.max())
    assert rel.max() < 0.005  # within 0.5%: spherical haversine vs. ellipsoidal projection


def test_summary_numbers_match_layers(summary, tracts):
    s = summary["tracts"]
    assert s["low_access_units"] == int(tracts["low_access"].sum())
    assert s["pop_in_low_access_tracts"] == int(tracts.loc[tracts["low_access"], "pop"].sum())
    assert s["pop_beyond_cutoff"] == int(tracts["la_pop"].sum())
    assert s["lila_units"] == int(tracts["lila"].sum())
    assert s["veh_flag_units"] == int(tracts["veh_flag"].sum())
    assert s["pop"] == int(tracts["pop"].sum())
    assert sum(c["low_access_tracts"] for c in summary["by_county"].values()) == s["low_access_units"]


def test_candidate_sites_are_ranked_and_non_overlapping(summary, bgs):
    sites = gpd.read_file(GPKG, layer="candidate_sites")
    assert list(sites["rank"]) == list(range(1, len(sites) + 1))
    assert 5 <= len(sites) <= 10
    assert (sites["score"].diff().dropna() <= 0).all(), "greedy scores must not increase"
    # people counted for a site are never counted again for a later site
    la = bgs[bgs["beyond"] & (bgs["pop"] > 0)]
    assert sites["pop_served"].sum() <= la["pop"].sum()
    # every site sits inside the two counties
    study = gpd.read_file(GPKG, layer="counties").union_all()
    assert sites.within(study).all()


def test_drive_distance_not_shorter_than_straight(tracts, summary):
    """A road path can't beat the straight line (allow 1% for node snapping)."""
    if "dist_drive_mi" not in tracts.columns:
        pytest.skip("no drive-network snapshot")
    assert (tracts["dist_drive_mi"] >= 0.99 * tracts["dist_mi"]).all()
    nc = summary["network_comparison"]
    assert nc["low_access_both"] + nc["low_access_straight_only"] == summary["tracts"]["low_access_units"]
    assert nc["low_access_both"] + nc["low_access_drive_only"] == int(tracts["low_access_drive"].sum())


def test_huff_shares_are_probabilities(summary):
    for site in summary["huff_check"]["sites"]:
        for k in ("beta_1.5", "beta_2.0"):
            assert 0 < site[k]["share_of_region"] < 1
