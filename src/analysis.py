"""Grocery access analysis for Benton and Washington counties, Arkansas.

Follows the USDA ERS food-access definitions (Food Access Research Atlas,
renamed the Large Retailer / SNAP Retailer Access Maps in 2026):

 1. Load ACS 2020-2024 5-year estimates for tracts and block groups.
 2. Attach TIGER 2024 boundaries and 2020 population-weighted centroids.
 3. Urban/rural (USDA SRAM 2025 rule): a tract is urban if its
    population-weighted centroid lies inside a 2020 Census urban area.
    Block groups inherit their tract's class and distance cutoff.
 4. Clean the OpenStreetMap store list down to full-line grocery stores.
 5. Straight-line distance from every population-weighted centroid to the
    nearest store (USDA also uses straight-line distance).
 6. Low-access tract (USDA): at least 500 people, or at least 33% of the
    tract, live beyond the cutoff (1 mile urban, 10 miles rural). People are
    counted with block groups, the finest level with ACS data.
    Low-income tract (USDA): poverty rate >= 20%, or median family income
    <= 80% of the state median, or <= 80% of the metro-area median.
    Vehicle flag (USDA): >= 100 households with no vehicle live more than
    0.5 mile from a store. (The 20-mile clause cannot trigger here.)
    ACS margins of error mark flags whose 90% interval crosses the line.
 7. Site selection: score a 0.5-mile candidate grid by how many underserved
    people (weighted toward no-vehicle and low-income households) would be
    within the cutoff of a new store; pick sites greedily so each site counts
    only people not already reached by a higher-ranked site.

Everything is written to data/processed/ and outputs/.
"""
from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
OUT = ROOT / "outputs"

COUNTIES = {"05007": "Benton", "05143": "Washington"}
STATE_GEO, METRO_GEO = "0400000US05", "310M700US22220"  # Arkansas; Fayetteville-Springdale-Rogers MSA
WGS84 = "EPSG:4326"
PROJ = "EPSG:3433"  # NAD83 / Arkansas North (ftUS): the local standard
FT_PER_MI = 5280.0
URBAN_MI, RURAL_MI, VEH_MI = 1.0, 10.0, 0.5
LA_MIN_POP, LA_MIN_SHARE, VEH_MIN_HH = 500, 0.33, 100
Z90 = 1.645  # ACS margins of error are published at 90% confidence

# Site-selection weights (documented in README). A resident counts 1 point;
# a resident below the poverty line adds 1 more; a household with no car
# adds 2 more, because a store a mile away is a long walk with groceries.
W_POP, W_POV, W_NOCAR_HH = 1.0, 1.0, 2.0
GRID_SPACING_MI = 0.5
N_SITES = 10

# --------------------------------------------------------------------------
# Census inputs
# --------------------------------------------------------------------------

def read_acs(table: str) -> pd.DataFrame:
    df = pd.read_csv(RAW / "acs" / f"acs5_2024_{table}_nwa.csv", sep="|", dtype=str)
    return df.set_index("GEO_ID").apply(pd.to_numeric, errors="coerce")


def moe_sum(*moes: pd.Series) -> pd.Series:
    """Census-approved approximation for the MOE of a sum."""
    return np.sqrt(sum(m.clip(lower=0) ** 2 for m in moes))


def acs_frame() -> pd.DataFrame:
    pop = read_acs("b01003")
    inc = read_acs("b19013")
    fam = read_acs("b19113")
    pov = read_acs("c17002")
    veh = read_acs("b25044")
    df = pd.DataFrame(index=pop.index)
    df["pop"] = pop["B01003_E001"]
    df["pop_moe"] = pop["B01003_M001"].clip(lower=0)  # -555555555 = controlled total, no error
    # Suppressed medians are stored as negative "jam" values.
    df["med_inc"] = inc["B19013_E001"].where(inc["B19013_E001"] > 0)
    df["med_fam"] = fam["B19113_E001"].where(fam["B19113_E001"] > 0)
    df["pov_univ"] = pov["C17002_E001"]
    df["pov_pop"] = pov["C17002_E002"] + pov["C17002_E003"]
    df["hh"] = veh["B25044_E001"]
    df["nocar_hh"] = veh["B25044_E003"] + veh["B25044_E010"]
    df["nocar_moe"] = moe_sum(veh["B25044_M003"], veh["B25044_M010"])
    df["sumlev"] = df.index.str[:7]
    df["GEOID"] = df.index.str[9:]
    return df


def county_totals(acs: pd.DataFrame) -> pd.DataFrame:
    c = acs[acs["sumlev"] == "0500000"].copy()
    c["county"] = c["GEOID"].map(COUNTIES)
    return c.set_index("GEOID")


def comparison_medians(acs: pd.DataFrame) -> dict:
    return {"state_med_fam": float(acs.loc[STATE_GEO, "med_fam"]),
            "metro_med_fam": float(acs.loc[METRO_GEO, "med_fam"])}


def cenpop(level: str) -> pd.DataFrame:
    f = RAW / "cenpop" / ("CenPop2020_Mean_TR05.txt" if level == "tract" else "CenPop2020_Mean_BG05.txt")
    df = pd.read_csv(f, dtype=str, encoding="utf-8-sig")
    geoid = df["STATEFP"] + df["COUNTYFP"] + df["TRACTCE"]
    if level == "bg":
        geoid = geoid + df["BLKGRPCE"]
    return pd.DataFrame({"GEOID": geoid,
                         "pw_lat": df["LATITUDE"].astype(float),
                         "pw_lon": df["LONGITUDE"].astype(float),
                         "pop2020": df["POPULATION"].astype(int)})


def areas(level: str, acs: pd.DataFrame) -> gpd.GeoDataFrame:
    """Tract or block-group polygons joined to ACS and weighted centroids."""
    zipname = "tl_2024_05_tract.zip" if level == "tract" else "tl_2024_05_bg.zip"
    g = gpd.read_file(RAW / "tiger" / zipname)
    g = g[(g["STATEFP"] + g["COUNTYFP"]).isin(COUNTIES)].copy()
    g["county"] = (g["STATEFP"] + g["COUNTYFP"]).map(COUNTIES)
    sl = "1400000" if level == "tract" else "1500000"
    a = acs[acs["sumlev"] == sl].set_index("GEOID").drop(columns="sumlev")
    g = g.merge(a, left_on="GEOID", right_index=True, how="left", validate="1:1")
    g = g.merge(cenpop(level), on="GEOID", how="left", validate="1:1")
    keep = ["GEOID", "county", "NAMELSAD", "ALAND", "AWATER", "pop", "pop_moe", "med_inc", "med_fam",
            "pov_univ", "pov_pop", "hh", "nocar_hh", "nocar_moe", "pop2020", "pw_lat", "pw_lon", "geometry"]
    g = g[keep].to_crs(PROJ)
    pts = gpd.GeoSeries(gpd.points_from_xy(g.pw_lon, g.pw_lat), crs=WGS84).to_crs(PROJ)
    pts.index = g.index
    # Areas with no 2020 population have no weighted centroid; fall back to
    # the polygon centroid so every area still gets a distance.
    pts = pts.where(g.pw_lat.notna(), g.geometry.centroid)
    g["pw_x"], g["pw_y"] = pts.x, pts.y
    return g


def classify_urban(t: gpd.GeoDataFrame) -> tuple[pd.Series, pd.Series]:
    """USDA SRAM 2025 rule: urban if the population-weighted centroid is in a 2020 urban area."""
    ua = gpd.read_file(RAW / "tiger" / "uac20_nwa.gpkg").to_crs(PROJ)
    cent = gpd.GeoDataFrame(geometry=gpd.points_from_xy(t.pw_x, t.pw_y), index=t.index, crs=PROJ)
    hit = gpd.sjoin(cent, ua[["NAME20", "geometry"]], how="left", predicate="within")
    hit = hit[~hit.index.duplicated()]
    return hit["NAME20"].notna(), hit["NAME20"].fillna("")

# --------------------------------------------------------------------------
# Stores
# --------------------------------------------------------------------------

FULL_DEPT = ("target",)           # department stores that sell a full grocery line
WHOLESALE_CLUBS = ("sam's club", "costco")
SAME_NAME_FT = 700                # same chain mapped twice (e.g. 1300 vs 1308 N Thompson St)
ANY_NAME_FT = 250                 # any two grocery features this close are one store


def classify_store(tags: dict) -> str | None:
    shop = tags.get("shop")
    name = (tags.get("name") or tags.get("brand") or "").lower()
    if shop == "supermarket":
        return "supermarket"
    if shop == "wholesale" and any(k in name for k in WHOLESALE_CLUBS):
        return "warehouse club"
    if shop == "department_store" and any(k in name for k in FULL_DEPT):
        return "general merchandise w/ grocery"
    return None  # specialty grocers, other department stores, industrial wholesale


def name_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower().split(" ")[0].replace("'s", ""))


def stores() -> tuple[gpd.GeoDataFrame, dict]:
    raw = json.loads((RAW / "osm" / "overpass_grocery_nwa.json").read_text())
    rows = []
    for e in raw["elements"]:
        t = e.get("tags", {})
        lat = e.get("lat", e.get("center", {}).get("lat"))
        lon = e.get("lon", e.get("center", {}).get("lon"))
        rows.append({"osm_id": f"{e['type']}/{e['id']}", "name": t.get("name", "(unnamed)"),
                     "brand": t.get("brand", ""), "shop": t.get("shop"),
                     "city": t.get("addr:city", ""), "store_type": classify_store(t),
                     "lat": lat, "lon": lon})
    df = pd.DataFrame(rows)
    stats = {"osm_features": len(df)}
    df = df[df["store_type"].notna()].copy()
    stats["full_grocery_tagged"] = len(df)
    g = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.lon, df.lat), crs=WGS84).to_crs(PROJ)
    # De-duplicate stores mapped twice (point + building, a shopping center
    # tagged as a supermarket, or two addresses on one storefront). Keep the
    # better record: named over unnamed, branded over unbranded, a store over
    # a "... Center".
    g["_rank"] = (g["name"].eq("(unnamed)") * 4 + g["name"].str.contains(r"\bCenter\b") * 2
                  + g["brand"].eq("") * 1)
    g = g.sort_values(["_rank", "osm_id"]).drop(columns="_rank").reset_index(drop=True)
    keys = g["name"].map(name_key)
    drop = set()
    for i in range(len(g)):
        if i in drop:
            continue
        d = g.geometry.distance(g.geometry.iloc[i])
        dup = d[(d.index > i) & ((d < ANY_NAME_FT) | ((d < SAME_NAME_FT) & (keys == keys[i])))].index
        drop.update(dup)
    stats["duplicates_removed"] = len(drop)
    stats["duplicates_dropped_ids"] = sorted(g.loc[list(drop), "osm_id"])
    g = g.drop(index=list(drop)).reset_index(drop=True)
    stats["full_grocery_stores"] = len(g)
    return g, stats

# --------------------------------------------------------------------------
# Distances and USDA flags
# --------------------------------------------------------------------------

def nearest_store(x: np.ndarray, y: np.ndarray, st: gpd.GeoDataFrame) -> tuple[np.ndarray, list]:
    d = np.hypot(x[:, None] - st.geometry.x.values, y[:, None] - st.geometry.y.values)
    j = d.argmin(axis=1)
    return d[np.arange(len(j)), j] / FT_PER_MI, st["name"].iloc[j].tolist()


def crosses(est: pd.Series, moe: pd.Series, line: float) -> pd.Series:
    """True when the 90% interval [est - moe, est + moe] straddles the line."""
    return (est - moe < line) & (est + moe >= line)


def access(tracts: gpd.GeoDataFrame, bgs: gpd.GeoDataFrame, st: gpd.GeoDataFrame,
           med: dict) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    t, b = tracts.copy(), bgs.copy()
    t["urban"], t["urban_area"] = classify_urban(t)
    t["thresh_mi"] = np.where(t["urban"], URBAN_MI, RURAL_MI)
    t["dist_mi"], t["near_store"] = nearest_store(t.pw_x.values, t.pw_y.values, st)

    # Block groups: their own distance, their tract's cutoff.
    b["tract"] = b["GEOID"].str[:11]
    b = b.merge(t[["GEOID", "urban", "thresh_mi"]].rename(columns={"GEOID": "tract"}), on="tract", how="left")
    b["dist_mi"], b["near_store"] = nearest_store(b.pw_x.values, b.pw_y.values, st)
    b["beyond"] = b["dist_mi"] > b["thresh_mi"]
    b["beyond_05"] = b["dist_mi"] > VEH_MI

    # USDA low-access test, counted in people.
    far = b[b["beyond"]].groupby("tract")
    t["la_pop"] = t["GEOID"].map(far["pop"].sum()).fillna(0).astype(int)
    t["la_pop_moe"] = t["GEOID"].map(far["pop_moe"].apply(lambda m: np.sqrt((m ** 2).sum()))).fillna(0)
    t["la_share"] = (t["la_pop"] / t["pop"]).where(t["pop"] > 0, 0)
    t["low_access"] = (t["la_pop"] >= LA_MIN_POP) | (t["la_share"] >= LA_MIN_SHARE)
    t["la_uncert"] = crosses(t["la_pop"], t["la_pop_moe"], LA_MIN_POP) & (t["la_share"] < LA_MIN_SHARE)
    t["centroid_la"] = t["dist_mi"] > t["thresh_mi"]  # the simpler centroid proxy, kept for comparison

    # USDA vehicle measure: 100+ no-vehicle households beyond 0.5 mile.
    v = b[b["beyond_05"]].groupby("tract")
    t["nocar_far"] = t["GEOID"].map(v["nocar_hh"].sum()).fillna(0).astype(int)
    t["nocar_far_moe"] = t["GEOID"].map(v["nocar_moe"].apply(lambda m: np.sqrt((m ** 2).sum()))).fillna(0)
    t["veh_flag"] = t["nocar_far"] >= VEH_MIN_HH
    # Flagged, but the 90% interval dips below 100 (uncertain flag) ...
    t["veh_uncert"] = t["veh_flag"] & (t["nocar_far"] - t["nocar_far_moe"] < VEH_MIN_HH)
    # ... or not flagged, but the interval reaches 100 (could qualify).
    t["veh_possible"] = ~t["veh_flag"] & (t["nocar_far"] + t["nocar_far_moe"] >= VEH_MIN_HH)

    # USDA low-income test.
    t["pov_rate"] = (t["pov_pop"] / t["pov_univ"]).where(t["pov_univ"] > 0)
    t["nocar_rate"] = (t["nocar_hh"] / t["hh"]).where(t["hh"] > 0)
    t["low_income"] = ((t["pov_rate"] >= 0.20)
                       | (t["med_fam"] <= 0.8 * med["state_med_fam"])
                       | (t["med_fam"] <= 0.8 * med["metro_med_fam"]))
    t["lila"] = t["low_access"] & t["low_income"]
    t["la_veh"] = t["low_access"] | t["veh_flag"]

    # Block-group context for maps and site selection.
    b["pov_rate"] = (b["pov_pop"] / b["pov_univ"]).where(b["pov_univ"] > 0)
    b["nocar_rate"] = (b["nocar_hh"] / b["hh"]).where(b["hh"] > 0)
    b["need_pts"] = W_POP * b["pop"] + W_POV * b["pov_pop"] + W_NOCAR_HH * b["nocar_hh"]
    b = gpd.GeoDataFrame(b, geometry="geometry", crs=PROJ)
    return t, b

# --------------------------------------------------------------------------
# Site selection (greedy maximal covering)
# --------------------------------------------------------------------------

def candidate_grid(study: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    xmin, ymin, xmax, ymax = study.total_bounds
    step = GRID_SPACING_MI * FT_PER_MI
    xx, yy = np.meshgrid(np.arange(xmin, xmax, step), np.arange(ymin, ymax, step))
    pts = gpd.GeoDataFrame(geometry=gpd.points_from_xy(xx.ravel(), yy.ravel()), crs=PROJ)
    land = study.dissolve().geometry.iloc[0]
    return pts[pts.within(land)].reset_index(drop=True)


def select_sites(bg: gpd.GeoDataFrame, cand: gpd.GeoDataFrame,
                 st: gpd.GeoDataFrame, places: gpd.GeoDataFrame,
                 weight_col: str = "need_pts", n: int = N_SITES) -> gpd.GeoDataFrame:
    demand = bg[bg["beyond"] & (bg["pop"] > 0)]
    dist_mi = np.hypot(cand.geometry.x.values[:, None] - demand["pw_x"].values,
                       cand.geometry.y.values[:, None] - demand["pw_y"].values) / FT_PER_MI
    covers = dist_mi <= demand["thresh_mi"].values  # candidate i would bring area j within its cutoff
    w = demand[weight_col].values.astype(float)
    remaining = np.ones(len(demand), bool)
    picks = []
    for rank in range(1, n + 1):
        gain = covers[:, remaining] @ w[remaining]
        i = int(gain.argmax())
        if gain[i] <= 0:
            break
        sub = demand[covers[i] & remaining]
        picks.append({"rank": rank, "cand_id": i, "score": float(gain[i]),
                      "bg_served": int(len(sub)), "pop_served": int(sub["pop"].sum()),
                      "nocar_hh": int(sub["nocar_hh"].sum()),
                      "pov_pop": int(sub["pov_pop"].sum()),
                      "geometry": cand.geometry.iloc[i]})
        remaining &= ~covers[i]
    sites = gpd.GeoDataFrame(picks, crs=PROJ)
    if sites.empty:
        return sites
    sites["store_mi"], sites["near_store"] = nearest_store(sites.geometry.x.values, sites.geometry.y.values, st)
    sites["store_mi"] = sites["store_mi"].round(2)
    lab = gpd.sjoin_nearest(sites[["rank", "geometry"]], places[["NAME", "geometry"]],
                            how="left", distance_col="ft_to_place")
    lab = lab[~lab.index.duplicated()]
    sites["place"] = np.where(lab["ft_to_place"] == 0, lab["NAME"], "near " + lab["NAME"])
    sites["lat"] = sites.to_crs(WGS84).geometry.y.round(5)
    sites["lon"] = sites.to_crs(WGS84).geometry.x.round(5)
    return sites

# --------------------------------------------------------------------------
# Optional USDA check
# --------------------------------------------------------------------------

def usda_check() -> dict | None:
    """Compare with the USDA Food Access Research Atlas (2019, 2010 tracts).

    USDA blocks scripted downloads, so this runs only if the zip has been
    saved by hand to data/raw/usda/. Tract vintages differ (2010 vs 2020),
    so the comparison is at county level.
    """
    f = RAW / "usda" / "food_access_research_atlas_2019.zip"
    if not f.exists():
        return None
    with zipfile.ZipFile(f) as z:
        name = next((n for n in z.namelist() if n.lower().endswith((".xlsx", ".csv"))
                     and "variable" not in n.lower() and "readme" not in n.lower()), None)
        if name is None:
            return {"error": "no data table found in the USDA zip"}
        with z.open(name) as fh:
            if name.lower().endswith(".csv"):
                df = pd.read_csv(fh, dtype={"CensusTract": str})
            else:
                df = pd.read_excel(fh, sheet_name="Food Access Research Atlas", dtype={"CensusTract": str})
    df["CensusTract"] = df["CensusTract"].str.zfill(11)
    out = {}
    for fips, cname in COUNTIES.items():
        c = df[df["CensusTract"].str[:5] == fips]
        pop = c["POP2010"].sum()
        la_pop = pd.to_numeric(c["LAPOP1_10"], errors="coerce").fillna(0).sum()
        out[cname] = {"tracts_2010": int(len(c)),
                      "la_tracts_1_10": int(c["LA1and10"].sum()),
                      "lila_tracts_1_10": int(c["LILATracts_1And10"].sum()),
                      "share_pop_low_access": round(float(la_pop / pop), 3) if pop else None}
    return out

# --------------------------------------------------------------------------

def run() -> dict:
    PROC.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    acs = acs_frame()
    county = county_totals(acs)
    med = comparison_medians(acs)
    st, store_stats = stores()
    tracts, bgs = access(areas("tract", acs), areas("bg", acs), st, med)

    study = tracts.dissolve(by="county", as_index=False)[["county", "geometry"]]
    places = gpd.read_file(RAW / "tiger" / "tl_2024_05_place.zip").to_crs(PROJ)
    places = gpd.sjoin(places, study[["geometry"]], predicate="intersects").drop(columns="index_right")
    places = places[~places.index.duplicated()]
    cand = candidate_grid(tracts)
    sites = select_sites(bgs, cand, st, places)
    sites_popnly = select_sites(bgs, cand, st, places, weight_col="pop")

    st_in = gpd.sjoin(st, study[["county", "geometry"]], how="left", predicate="within") \
        .drop(columns="index_right")
    st_in = st_in[~st_in.index.duplicated()]
    st_in["in_study"] = st_in["county"].notna()

    summary = build_summary(tracts, bgs, st_in, store_stats, county, med, sites, sites_popnly, len(cand))
    summary["usda_check"] = usda_check()

    tract_cols = [c for c in tracts.columns if c not in ("pw_x", "pw_y")]
    bg_cols = [c for c in bgs.columns if c not in ("pw_x", "pw_y", "pop_moe")]
    layers = {
        "counties": study,
        "tracts_access": tracts[tract_cols],
        "blockgroups_access": bgs[bg_cols],
        "grocery_stores": st_in,
        "candidate_sites": sites,
        "site_service_area_1mi": sites.assign(geometry=sites.buffer(URBAN_MI * FT_PER_MI)),
    }
    gpkg = OUT / "nwa_retail_access.gpkg"
    if gpkg.exists():
        gpkg.unlink()
    shp = OUT / "shapefiles"
    shp.mkdir(exist_ok=True)
    for name, layer in layers.items():
        layer.to_file(gpkg, layer=name, driver="GPKG")
        layer.to_file(shp / f"{name}.shp")
        layer.to_crs(WGS84).to_file(PROC / f"{name}.geojson", driver="GeoJSON")
    tracts[tract_cols].drop(columns="geometry").to_csv(OUT / "tracts_access.csv", index=False)
    sites.drop(columns="geometry").to_csv(OUT / "candidate_sites.csv", index=False)
    st_in.drop(columns="geometry").to_csv(OUT / "grocery_stores.csv", index=False)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    return summary


def weighted_median(values: pd.Series, weights: pd.Series) -> float:
    df = pd.DataFrame({"v": values, "w": weights.fillna(0)}).sort_values("v")
    cw = df["w"].cumsum()
    return float(df.loc[cw >= df["w"].sum() / 2, "v"].iloc[0])


def build_summary(t, b, st, store_stats, county, med, sites, sites_pop, n_cand) -> dict:
    pop = int(t["pop"].sum())
    la, lila = t[t["low_access"]], t[t["lila"]]
    tracts = {
        "units": int(len(t)), "pop": pop,
        "urban_units": int(t["urban"].sum()),
        "urban_pop": int(t.loc[t["urban"], "pop"].sum()),
        # USDA count: people living beyond the cutoff (block-group level), all tracts
        "pop_beyond_cutoff": int(t["la_pop"].sum()),
        "pop_beyond_cutoff_share": round(float(t["la_pop"].sum() / pop), 3),
        "low_access_units": int(len(la)),
        "low_access_units_uncertain": int(t["la_uncert"].sum()),
        "pop_in_low_access_tracts": int(la["pop"].sum()),
        "pop_beyond_cutoff_in_low_access_tracts": int(la["la_pop"].sum()),
        "low_income_units": int(t["low_income"].sum()),
        "lila_units": int(len(lila)),
        "lila_pop": int(lila["pop"].sum()),
        "lila_pop_beyond_cutoff": int(lila["la_pop"].sum()),
        "veh_flag_units": int(t["veh_flag"].sum()),
        "veh_flag_units_uncertain": int(t["veh_uncert"].sum()),
        "veh_possible_units": int(t["veh_possible"].sum()),
        "nocar_hh_total": int(t["nocar_hh"].sum()),
        "nocar_hh_beyond_half_mile": int(t["nocar_far"].sum()),
        "nocar_hh_in_low_access_tracts": int(la["nocar_hh"].sum()),
        "poverty_rate_low_access_tracts": round(float(la["pov_pop"].sum() / la["pov_univ"].sum()), 3),
        "poverty_rate_all": round(float(t["pov_pop"].sum() / t["pov_univ"].sum()), 3),
        "nocar_rate_low_access_tracts": round(float(la["nocar_hh"].sum() / la["hh"].sum()), 3),
        "nocar_rate_all": round(float(t["nocar_hh"].sum() / t["hh"].sum()), 3),
        "centroid_proxy_low_access_units": int(t["centroid_la"].sum()),
        "median_dist_mi_pop_weighted": round(weighted_median(t["dist_mi"], t["pop"]), 2),
        "max_dist_mi": round(float(t["dist_mi"].max()), 2),
    }
    blockgroups = {
        "units": int(len(b)),
        "beyond_cutoff_units": int(b["beyond"].sum()),
        "pop_beyond_cutoff": int(b.loc[b["beyond"], "pop"].sum()),
        "median_dist_mi_pop_weighted": round(weighted_median(b["dist_mi"], b["pop"]), 2),
        "max_dist_mi": round(float(b["dist_mi"].max()), 2),
    }
    by_county = {}
    for fips, cname in COUNTIES.items():
        c = t[t["GEOID"].str[:5] == fips]
        by_county[cname] = {
            "acs_county_pop": int(county.loc[fips, "pop"]),
            "tract_pop_sum": int(c["pop"].sum()),
            "tracts": int(len(c)),
            "low_access_tracts": int(c["low_access"].sum()),
            "pop_in_low_access_tracts": int(c.loc[c["low_access"], "pop"].sum()),
            "pop_beyond_cutoff": int(c["la_pop"].sum()),
            "lila_tracts": int(c["lila"].sum()),
            "veh_flag_tracts": int(c["veh_flag"].sum()),
            "stores_in_county": int((st["county"] == cname).sum()),
        }
    top = set(sites["cand_id"]) if len(sites) else set()
    top_pop = set(sites_pop["cand_id"]) if len(sites_pop) else set()
    return {
        "rules": {"urban_cutoff_mi": URBAN_MI, "rural_cutoff_mi": RURAL_MI,
                  "low_access_min_pop": LA_MIN_POP, "low_access_min_share": LA_MIN_SHARE,
                  "vehicle_cutoff_mi": VEH_MI, "vehicle_min_households": VEH_MIN_HH,
                  "low_income": "poverty >= 20% or median family income <= 80% of state or metro median",
                  **med},
        "stores": {**store_stats,
                   "in_study_area": int(st["in_study"].sum()),
                   "by_type": st["store_type"].value_counts().to_dict()},
        "tracts": tracts,
        "block_groups": blockgroups,
        "by_county": by_county,
        "site_selection": {
            "candidates_evaluated": n_cand,
            "weights": {"resident": W_POP, "resident_below_poverty": W_POV,
                        "household_no_vehicle": W_NOCAR_HH},
            "sites": sites.drop(columns="geometry").to_dict(orient="records"),
            "top10_pop_served": int(sites["pop_served"].sum()) if len(sites) else 0,
            "top10_nocar_hh": int(sites["nocar_hh"].sum()) if len(sites) else 0,
            "top10_pov_pop": int(sites["pov_pop"].sum()) if len(sites) else 0,
            "same_sites_if_population_only_weights": len(top & top_pop),
        },
    }


if __name__ == "__main__":
    s = run()
    print(json.dumps({k: v for k, v in s.items() if k != "site_selection"}, indent=2))
    for site in s["site_selection"]["sites"]:
        print(site)
