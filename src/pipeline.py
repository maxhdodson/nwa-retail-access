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


# --------------------------------------------------------------------------
# Sensitivity: the approved projects counted as open stores
# --------------------------------------------------------------------------

def approved_stores(like: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Approved projects (planning approval; one is a rezoning only) as store points shaped like `like`."""
    p = pd.read_csv(CLEAN, dtype={"id": str})
    a = p[(p["status"] == "approved") & p["lat"].notna()]
    g = gpd.GeoDataFrame({c: "" for c in like.columns if c != "geometry"} | {
        "osm_id": ("pipeline/" + a["id"]).values, "name": ("Approved project " + a["id"]).values, "store_type": "supermarket",
        "lat": a["lat"].values, "lon": a["lon"].values},
        geometry=gpd.points_from_xy(a["lon"], a["lat"]), crs=WGS84, index=range(len(a))).to_crs(like.crs)
    return g[like.columns]


def served(bg: gpd.GeoDataFrame, sites: gpd.GeoDataFrame) -> list[np.ndarray]:
    """Replay the greedy cover: the block groups each site newly reaches, in rank order (index labels of bg)."""
    demand = bg[bg["beyond"] & (bg["pop"] > 0)]
    remaining = np.ones(len(demand), bool)
    out = []
    for _, s in sites.sort_values("rank").iterrows():
        d = np.hypot(s.geometry.x - demand["pw_x"].values, s.geometry.y - demand["pw_y"].values) / FT_PER_MI
        c = (d <= demand["thresh_mi"].values) & remaining
        out.append(demand.index[c].to_numpy())
        remaining &= ~c
    return out


def sensitivity(t0, b0, sites0, t1, b1, sites1, added) -> dict:
    """How the approved projects change who is beyond the cutoff, and the top 10."""
    still = b1.set_index("GEOID")["beyond"]
    per_site = []
    for (_, s), idx in zip(sites0.sort_values("rank").iterrows(), served(b0, sites0)):
        sub = b0.loc[idx]
        left = int(sub.loc[sub["GEOID"].map(still).to_numpy(), "pop"].sum())
        per_site.append({"rank": int(s["rank"]), "place": s["place"], "pop_served": int(s["pop_served"]),
                         "pop_still_beyond": left, "pop_now_within": int(s["pop_served"]) - left})
    old = {int(r.cand_id): int(r.rank) for r in sites0.itertuples()}
    new = [{"rank": int(r.rank), "place": r.place, "pop_served": int(r.pop_served), "was_rank": old.get(int(r.cand_id)),
            "lat": float(r.lat), "lon": float(r.lon)} for r in sites1.itertuples()]
    kept = [n for n in new if n["was_rank"]]
    gain = (b0.set_index("GEOID")["dist_mi"] - b1.set_index("GEOID")["dist_mi"]).round(6)
    closer = gain[gain > 0].index
    pops = b0.set_index("GEOID")["pop"]
    return {"added": [str(i).split("/")[1] for i in added["osm_id"]],
            "pop_beyond_before": int(b0.loc[b0["beyond"], "pop"].sum()),
            "pop_beyond_after": int(b1.loc[b1["beyond"], "pop"].sum()),
            "low_access_tracts_before": int(t0["low_access"].sum()), "low_access_tracts_after": int(t1["low_access"].sum()),
            "bg_nearer_store": int(len(closer)), "pop_nearer_store": int(pops.loc[closer].sum()),
            "max_mi_nearer": round(float(gain.max()), 1),
            # of those, already within the cutoff vs. nearer but still beyond it (QA pass 43)
            "pop_nearer_within": int(pops.loc[[g for g in closer if not b0.set_index("GEOID").at[g, "beyond"]]].sum()),
            "pop_nearer_still_beyond": int(pops.loc[[g for g in closer if b1.set_index("GEOID").at[g, "beyond"]]].sum()),
            "bg_nearer_still_beyond": int(sum(bool(b1.set_index("GEOID").at[g, "beyond"]) for g in closer)),
            "top10_pop_before": int(sites0["pop_served"].sum()), "top10_pop_after": int(sites1["pop_served"].sum()),
            "sites_kept": len(kept), "sites_new": len(new) - len(kept),
            "dropped": [p["rank"] for p in per_site if p["rank"] not in {n["was_rank"] for n in kept}],
            "per_site": per_site, "top10_after": new}
