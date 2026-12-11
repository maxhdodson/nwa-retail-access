"""Grocery pipeline: store projects announced, approved or opened in the two counties since 2024.

Input: data/raw/pipeline/grocery_pipeline.csv, cleaned from the research lane's list
(helpers/research/pipeline.csv, public documents only) by `python src/pipeline.py <research csv>`.
The clean file names the parent company and a generic format, never a store or banner name,
and keeps the source links, dates, location precision and verification notes.

The analysis then measures each located project's straight-line distance to the nearest
candidate site. Wording rule (research lane): a project "near" a site is consistent with the
method, not proof of it; five projects is a small sample.
"""
from __future__ import annotations

import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "raw" / "pipeline" / "grocery_pipeline.csv"
PROJ, WGS84 = "EPSG:3433", "EPSG:4326"
FT_PER_MI = 5280.0
NEAR_MI = 2.0

PARENT = {"Walmart": "Walmart Inc.", "Unnamed (reported as Walmart)": "Walmart Inc. (reported by council members, unconfirmed)",
          "Whole Foods Market": "Whole Foods (Amazon)", "ALDI": "ALDI"}
FORMAT = {"Supercenter": "supercenter", "Neighborhood Market": "neighborhood grocery",
          "Grocery store about 50000 sq ft + fuel": "grocery store, ~50,000 sq ft",
          "Unknown (land purchase only)": "land purchase, no announced plan",
          "Supermarket (natural/organic)": "natural and organic supermarket", "Discount grocer": "discount grocer",
          "Grocer and restaurant (specialty)": "specialty grocer and restaurant"}
STATUS = {"approved": "approved", "approved (zoning)": "approved", "proposed": "announced",
          "land purchase only": "land only", "opened": "opened"}
KEEP = ["id", "parent", "format", "city", "county", "location", "lat", "lon", "location_precision", "approximate",
        "status", "status_detail", "status_date", "size_sqft", "acres", "in_osm_store_list", "primary_source_url",
        "primary_source_date", "second_source_url", "verification"]


def clean(research_csv: Path) -> pd.DataFrame:
    """Research list -> committed clean file: parent and generic format only, no store or banner names."""
    r = pd.read_csv(research_csv, dtype=str).fillna("")
    out = pd.DataFrame({"id": r["id"], "city": r["city"], "county": r["county"], "location": r["location"],
                        "lat": r["lat"], "lon": r["lon"], "location_precision": r["location_precision"],
                        "status_detail": r["status"], "status_date": r["status_date"], "size_sqft": r["size_sqft"],
                        "acres": r["acres"], "in_osm_store_list": r["in_osm_store_list"],
                        "primary_source_url": r["primary_source_url"], "primary_source_date": r["primary_source_date"],
                        "second_source_url": r["second_source_url"], "verification": r["verification"]})
    out["parent"] = r["chain"].map(PARENT).fillna("Independent")
    out["format"] = r["format"].map(FORMAT)
    assert out["format"].notna().all(), "every format needs a generic name"
    out["status"] = r["status"].map(STATUS).fillna("unverified")  # e.g. a permit whose outcome isn't known
    prec = out["location_precision"].str.lower()
    out["approximate"] = np.where(prec.str.startswith("address") | prec.str.startswith("store point"), "no", "yes")
    out.loc[out["lat"] == "", "approximate"] = ""
    CLEAN.parent.mkdir(parents=True, exist_ok=True)
    out[KEEP].to_csv(CLEAN, index=False, lineterminator="\n")
    return out[KEEP]


def run(sites: gpd.GeoDataFrame) -> dict:
    """Nearest candidate site for each located project; how many store projects sit near one."""
    p = pd.read_csv(CLEAN, dtype={"id": str})
    located = p.dropna(subset=["lat", "lon"]).copy()
    pts = gpd.GeoSeries(gpd.points_from_xy(located["lon"], located["lat"]), crs=WGS84).to_crs(PROJ)
    sp = sites.to_crs(PROJ)
    rows = []
    for (i, r), g in zip(located.iterrows(), pts):
        d = sp.geometry.distance(g) / FT_PER_MI
        k = int(d.values.argmin())
        rows.append({**{c: (None if pd.isna(r[c]) else r[c]) for c in KEEP},
                     "nearest_site": int(sp["rank"].iloc[k]), "nearest_site_mi": round(float(d.iloc[k]), 2)})
    projects = [x for x in rows if x["status"] in ("approved", "announced")]  # store projects with a location
    near = [x for x in projects if x["nearest_site_mi"] <= NEAR_MI]
    return {"projects": rows,
            "not_located": [{"id": r["id"], "parent": r["parent"], "format": r["format"], "city": r["city"],
                             "status": r["status"], "status_date": r["status_date"]}
                            for _, r in p[p["lat"].isna()].iterrows()],
            "near_mi": NEAR_MI, "store_projects_located": len(projects), "store_projects_near": len(near),
            "approved_near": sum(x["status"] == "approved" for x in near),
            "near": sorted(({"id": x["id"], "site": x["nearest_site"], "mi": x["nearest_site_mi"], "status": x["status"]}
                            for x in near), key=lambda x: x["mi"])}


if __name__ == "__main__":
    print(clean(Path(sys.argv[1])).to_string())
