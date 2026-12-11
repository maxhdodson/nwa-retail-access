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
import os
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
# Fixed GeoPackage timestamp so rebuilds are byte-stable (GDAL stamps last_change otherwise)
os.environ.setdefault("OGR_CURRENT_DATE", "2026-12-11T00:00:00Z")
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
    return label_sites(sites, st, places)


SPACING_MI = 1.0  # business picks: grid points closer than this to an earlier pick count as the same site
STABLE_MI = 0.5   # robustness runs: a pick within this of a base pick is the same site (grid neighbours)


def business_sites(bg: gpd.GeoDataFrame, cand: gpd.GeoDataFrame, st: gpd.GeoDataFrame,
                   places: gpd.GeoDataFrame, n: int = N_SITES) -> tuple[gpd.GeoDataFrame, dict]:
    """The 10 sites with the most spending captured in the model (market.business_select), ranked by each
    site's spending captured with all 10 built. Community reach is counted per site, standalone: the
    residents now beyond the USDA cutoff whom the site would bring within it (overlaps between sites
    are counted once in the set total)."""
    import market
    base = market.business_select(bg, st, cand, n=n, spacing_mi=SPACING_MI)
    # numbered in greedy pick order (Master, editor's pass): #1 is the best next store given today's stores,
    # #2 the best after #1, and so on, so the numbers read as a build order
    order = list(range(len(base["picks"])))
    ids = [base["picks"][k] for k in order]
    demand = bg[bg["beyond"] & (bg["pop"] > 0)]
    X, Y = cand.geometry.x.values, cand.geometry.y.values
    rows = []
    for rank, i in enumerate(ids, 1):
        c = np.hypot(X[i] - demand["pw_x"].values, Y[i] - demand["pw_y"].values) / FT_PER_MI <= demand["thresh_mi"].values
        sub = demand[c]
        rows.append({"rank": rank, "cand_id": i, "score": round(base["marginal"][order[rank - 1]]),
                     "bg_served": int(len(sub)), "pop_served": int(sub["pop"].sum()),
                     "nocar_hh": int(sub["nocar_hh"].sum()), "pov_pop": int(sub["pov_pop"].sum()),
                     "geometry": cand.geometry.iloc[i]})
    sites = label_sites(gpd.GeoDataFrame(rows, crs=PROJ), st, places)
    # robustness (Research): the same selection at decay 2.0 and at the low and high spending levels
    runs = {f"b{b:g}_{lvl}": market.business_select(bg, st, cand, n=n, beta=b, level=lvl, spacing_mi=SPACING_MI)["picks"]
            for b in (1.5, 2.0) for lvl in ("lo", "mid", "hi")}
    stable = []
    for i in ids:
        hits = sum(np.hypot(X[i] - X[r], Y[i] - Y[r]).min() / FT_PER_MI <= STABLE_MI for r in map(np.array, runs.values()))
        stable.append(int(hits))
    sites["runs_selected"] = stable
    union = np.zeros(len(demand), bool)
    for i in ids:
        union |= np.hypot(X[i] - demand["pw_x"].values, Y[i] - demand["pw_y"].values) / FT_PER_MI <= demand["thresh_mi"].values
    # spacing sensitivity: the same selection with picks at least 2 miles apart
    wide = market.business_select(bg, st, cand, n=n, spacing_mi=2 * SPACING_MI)["picks"]
    near_wide = [int(r) for r, i in zip(sites["rank"], ids)
                 if np.hypot(X[i] - X[wide], Y[i] - Y[wide]).min() / FT_PER_MI <= STABLE_MI]
    by_beta = {b: [k for k in runs if k.startswith(f"b{b:g}_")] for b in (1.5, 2.0)}
    info = {"runs": {k: [int(v) for v in r] for k, r in runs.items()}, "n_runs": len(runs),
            "spending_level_changes_picks": any(len({tuple(runs[k]) for k in ks}) > 1 for ks in by_beta.values()),
            "both_decays": int(sum(h == len(runs) for h in stable)),
            "spacing_2mi": {"sites_kept": len(near_wide), "kept": near_wide,
                            "dropped": [int(r) for r in sites["rank"] if int(r) not in near_wide]},
            "stable_sites": int(sum(h == len(runs) for h in stable)),
            "within_half_mile_of_store": int((sites["store_mi"] <= 0.5).sum()),
            "set_pop_served": int(demand.loc[union, "pop"].sum()),
            "set_nocar_hh": int(demand.loc[union, "nocar_hh"].sum()),
            "set_pov_pop": int(demand.loc[union, "pov_pop"].sum())}
    return sites, info


AREA_LINK_MI = 5.0  # sites closer than this (single linkage) form one opportunity area


def opportunity_areas(sites: gpd.GeoDataFrame) -> list[dict]:
    """The sites grouped into opportunity areas: within an area the sites are alternatives for one or two
    stores, not a plan to build them all. Single linkage at 5 miles."""
    X, Y = sites.geometry.x.values, sites.geometry.y.values
    ranks = sites["rank"].astype(int).tolist()
    group = list(range(len(ranks)))
    find = lambda i: i if group[i] == i else find(group[i])
    for i in range(len(ranks)):
        for j in range(i + 1, len(ranks)):
            if np.hypot(X[i] - X[j], Y[i] - Y[j]) / FT_PER_MI <= AREA_LINK_MI:
                group[find(j)] = find(i)
    out = []
    for g in sorted({find(i) for i in range(len(ranks))}, key=lambda g: min(r for k, r in enumerate(ranks) if find(k) == g)):
        idx = [k for k in range(len(ranks)) if find(k) == g]
        places = set(sites["place"].iloc[idx].str.replace("near ", "", regex=False))
        # names settled in review: the Benton County cluster takes in #3, near Cave Springs (inside Rogers city limits)
        name = ("Central Fayetteville" if places <= {"Fayetteville"} else
                "Benton County: Bentonville, Centerton and Cave Springs"
                if places <= {"Bentonville", "Rogers", "Centerton", "Cave Springs"} else " / ".join(sorted(places)))
        hull = sites.iloc[idx].geometry.union_all().convex_hull.buffer(0.75 * FT_PER_MI)
        outline = gpd.GeoSeries([hull], crs=PROJ).to_crs(WGS84).iloc[0].simplify(0.0005)
        label = name.split(":")[0]  # short map label; the full name goes in text
        out.append({"name": name, "label": label, "ranks": sorted(int(ranks[k]) for k in idx),
                    "outline": [[round(x, 5), round(y, 5)] for x, y in outline.exterior.coords]})
    return out


def recommended(summary: dict) -> dict:
    """The best next store: #1 in pick order. Why: first pick in every run, highest spending captured if built
    next, and land that passes the parcel screen."""
    import market
    ms = {m["rank"]: m for m in summary["market"]["sites"]}
    m = ms[1]
    runs = summary["site_selection"]["robustness"]["runs"]
    first_everywhere = all(v[0] == runs[next(iter(runs))][0] for v in runs.values())
    best_alone = max(ms.values(), key=lambda x: x["alone_lo"] + x["alone_hi"])["rank"] == 1
    by = (summary.get("parcels") or {}).get("by_site", {})
    pc = by.get("1", by.get(1, {}))  # str keys once written to JSON, int before
    return {"rank": 1, "place": m["place"], "first_pick_every_run": first_everywhere,
            "highest_if_built_next": best_alone,
            "alone_text": market.money_range(m["alone_lo"], m["alone_hi"]),
            "parcels_pass": int(pc.get("candidates", 0))}


def label_sites(sites: gpd.GeoDataFrame, st: gpd.GeoDataFrame, places: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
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
# Comparisons: road-network distance, Huff gravity check, equity weighting
# --------------------------------------------------------------------------

def add_drive_distance(t: gpd.GeoDataFrame, b: gpd.GeoDataFrame, st: gpd.GeoDataFrame) -> dict | None:
    """Driving distance over the OSM road network, as a comparison column.
    The USDA rules are rerun on it; the headline numbers stay straight-line."""
    import network
    if not network.SNAP.exists():
        return None
    net = network.DriveNetwork()
    t["dist_drive_mi"] = net.nearest_store_miles(t.pw_x.values, t.pw_y.values, st)
    b["dist_drive_mi"] = net.nearest_store_miles(b.pw_x.values, b.pw_y.values, st)
    b["beyond_drive"] = b["dist_drive_mi"] > b["thresh_mi"]
    far = b[b["beyond_drive"]].groupby("tract")["pop"].sum()
    t["la_pop_drive"] = t["GEOID"].map(far).fillna(0).astype(int)
    share = (t["la_pop_drive"] / t["pop"]).where(t["pop"] > 0, 0)
    t["low_access_drive"] = (t["la_pop_drive"] >= LA_MIN_POP) | (share >= LA_MIN_SHARE)
    ok = b["dist_mi"] > 0.05
    ratio = weighted_median(b.loc[ok, "dist_drive_mi"] / b.loc[ok, "dist_mi"], b.loc[ok, "pop"])
    pop = int(t["pop"].sum())
    pb = int(b.loc[b["beyond_drive"], "pop"].sum())
    return {
        "method": "OSMnx drive network, two-way, shortest path from the population-weighted centroid",
        "network_nodes": int(net.g.number_of_nodes()),
        "median_drive_to_straight_ratio": round(ratio, 2),
        # zero-intercept regression slope, the form Boscoe et al. (2012) report
        "tract_detour_slope": round(float((t["dist_drive_mi"] * t["dist_mi"]).sum() / (t["dist_mi"] ** 2).sum()), 2),
        "median_dist_drive_mi_pop_weighted": round(weighted_median(t["dist_drive_mi"], t["pop"]), 2),
        "pop_beyond_cutoff_drive": pb,
        "pop_beyond_cutoff_drive_share": round(pb / pop, 3),
        "low_access_units_drive": int(t["low_access_drive"].sum()),
        "low_access_both": int((t["low_access"] & t["low_access_drive"]).sum()),
        "low_access_straight_only": int((t["low_access"] & ~t["low_access_drive"]).sum()),
        "low_access_drive_only": int((~t["low_access"] & t["low_access_drive"]).sum()),
        "lila_units_drive": int((t["low_access_drive"] & t["low_income"]).sum()),
    }


HUFF_ATTRACT = {"supercenter": 2.0, "supermarket": 1.0, "warehouse club": 1.5,
                "general merchandise w/ grocery": 0.5, "new site": 1.0}


def store_attract(st: gpd.GeoDataFrame) -> np.ndarray:
    sup = st["name"].fillna("").str.contains("Supercenter", case=False)
    return np.where(sup, HUFF_ATTRACT["supercenter"], st["store_type"].map(HUFF_ATTRACT).fillna(1.0).values)


def huff_check(b: gpd.GeoDataFrame, st: gpd.GeoDataFrame, sites: gpd.GeoDataFrame,
               betas=(1.5, 2.0), top: int = 3) -> dict:
    """Uncalibrated Huff (1963) gravity check: if each top site opened alone, what
    share of the region's grocery trips might it draw, and from which stores?
    P(i shops at j) = A_j d_ij^-b / sum_k A_k d_ik^-b, straight-line miles (floor 0.25)."""
    dem = b[b["pop"] > 0]
    w = dem["pop"].values.astype(float)
    a = store_attract(st)
    d = np.hypot(dem.pw_x.values[:, None] - st.geometry.x.values,
                 dem.pw_y.values[:, None] - st.geometry.y.values) / FT_PER_MI
    d = np.maximum(d, 0.25)
    out = {"attractiveness": HUFF_ATTRACT, "distance": "straight-line miles, floor 0.25",
           "note": "Uncalibrated: decay and attractiveness are assumptions, not fitted to sales or visits.",
           "sites": []}
    for r in sites.sort_values("rank").head(top).itertuples():
        ds = np.maximum(np.hypot(dem.pw_x.values - r.geometry.x, dem.pw_y.values - r.geometry.y) / FT_PER_MI, 0.25)
        row = {"rank": int(r.rank), "place": r.place}
        for beta in betas:
            u = a * d ** -beta
            us = HUFF_ATTRACT["new site"] * ds ** -beta
            before = u / u.sum(axis=1, keepdims=True)
            tot = u.sum(axis=1) + us
            p_new = us / tot
            after = u / tot[:, None]
            drawn = (w[:, None] * (before - after)).sum(axis=0)
            order = np.argsort(drawn)[::-1][:3]
            row[f"beta_{beta}"] = {
                "expected_shoppers": int(round((w * p_new).sum())),
                "share_of_region": round(float((w * p_new).sum() / w.sum()), 4),
                "top_sources": [{"store": st["name"].iloc[j], "city": st["city"].iloc[j] or "",
                                 "shoppers_drawn": int(round(drawn[j]))} for j in order],
            }
        out["sites"].append(row)
    return out


def equity_comparison(sites: gpd.GeoDataFrame, sites_pop: gpd.GeoDataFrame, b: gpd.GeoDataFrame) -> dict:
    """Need-weighted vs population-only greedy picks, and who the picks reach."""
    rank_need = dict(zip(sites["cand_id"], sites["rank"]))
    rank_pop = dict(zip(sites_pop["cand_id"], sites_pop["rank"]))
    common = set(rank_need) & set(rank_pop)
    pov = b["pov_pop"].sum() / b["pov_univ"].sum()
    nocar = b["nocar_hh"].sum() / b["hh"].sum()
    beyond = b[b["beyond"]]
    return {
        "same_locations": len(common),
        "top5_same_locations": len(set(sites.head(5)["cand_id"]) & set(sites_pop.head(5)["cand_id"])),
        "sites_ranked_differently": int(sum(rank_need[c] != rank_pop[c] for c in common)),
        "pop_only_top10_pop_served": int(sites_pop["pop_served"].sum()),
        "need_top10_pov_share": round(float(sites["pov_pop"].sum() / sites["pop_served"].sum()), 3),
        "region_pov_share": round(float(pov), 3),
        "beyond_cutoff_pov_share": round(float(beyond["pov_pop"].sum() / beyond["pov_univ"].sum()), 3),
        "need_top10_nocar_per_1000": round(float(1000 * sites["nocar_hh"].sum() / sites["pop_served"].sum()), 1),
        "region_nocar_hh_share": round(float(nocar), 3),
    }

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
    drive = add_drive_distance(tracts, bgs, st)

    study = tracts.dissolve(by="county", as_index=False)[["county", "geometry"]]
    places = gpd.read_file(RAW / "tiger" / "tl_2024_05_place.zip").to_crs(PROJ)
    places = gpd.sjoin(places, study[["geometry"]], predicate="intersects").drop(columns="index_right")
    places = places[~places.index.duplicated()]
    cand = candidate_grid(tracts)
    # access-first selection (the covering model): kept as the community-reach comparison, not the site list
    access_sites = select_sites(bgs, cand, st, places)
    sites_popnly = select_sites(bgs, cand, st, places, weight_col="pop")
    if not network_ready():
        raise RuntimeError("the business selection needs the OSM drive network: run src/network.py first")
    sites, sel_info = business_sites(bgs, cand, st, places)

    st_in = gpd.sjoin(st, study[["county", "geometry"]], how="left", predicate="within") \
        .drop(columns="index_right")
    st_in = st_in[~st_in.index.duplicated()]
    st_in["in_study"] = st_in["county"].notna()

    summary = build_summary(tracts, bgs, st_in, store_stats, county, med, sites, sites_popnly, len(cand))
    summary["site_selection"].update({
        "method": ("Greedy maximum-capture selection (Huff competitive location; ReVelle 1986): each pick is the "
                   "candidate with the most spending captured given the existing stores and the sites picked "
                   "before it, as independent new stores. Ranked by spending captured with all 10 built."),
        "spacing_mi": SPACING_MI, "decay": 1.5, "spending_level": "midpoint of the low and high estimates",
        "robustness": sel_info, "weights": None, "same_sites_if_population_only_weights": None,
        "top10_pop_served": sel_info["set_pop_served"], "top10_nocar_hh": sel_info["set_nocar_hh"],
        "top10_pov_pop": sel_info["set_pov_pop"],
    })
    near = lambda a, b: int(sum(min(x.distance(y) for y in b.geometry) / FT_PER_MI <= STABLE_MI for x in a.geometry))
    summary["access_first"] = {
        "method": ("Greedy heuristic for the maximal covering location problem (Church & ReVelle 1974), "
                   "need-weighted"),
        "weights": {"resident": W_POP, "resident_below_poverty": W_POV, "household_no_vehicle": W_NOCAR_HH},
        "sites": access_sites.drop(columns="geometry").to_dict(orient="records"),
        "top10_pop_served": int(access_sites["pop_served"].sum()),
        "top10_nocar_hh": int(access_sites["nocar_hh"].sum()),
        "top10_pov_pop": int(access_sites["pov_pop"].sum()),
        "same_sites_as_business": near(access_sites, sites),
        "equity_comparison": equity_comparison(access_sites, sites_popnly, bgs),
    }
    summary["usda_check"] = usda_check()
    summary["network_comparison"] = drive
    summary["huff_check"] = huff_check(bgs, st, sites)
    import pipeline  # grocery projects announced, approved or opened since 2024, and how near our sites they are
    if pipeline.CLEAN.exists():
        summary["pipeline"] = pipeline.run(sites)
        # sensitivity: count the approved projects as open stores and run the same selections again
        add = pipeline.approved_stores(st)
        st2 = pd.concat([st, add], ignore_index=True)
        t2, b2 = access(areas("tract", acs), areas("bg", acs), st2, med)
        acc2 = select_sites(b2, cand, st2, places)
        summary["pipeline"]["sensitivity"] = pipeline.sensitivity(tracts, bgs, access_sites, t2, b2, acc2, add)
        biz2, _ = business_sites(b2, cand, st2, places)
        kept = [int(r.rank) for r in sites.itertuples()
                if min(r.geometry.distance(g) for g in biz2.geometry) / FT_PER_MI <= STABLE_MI]
        summary["pipeline"]["sensitivity"]["business"] = {
            "sites_kept": len(kept), "dropped": [r for r in sites["rank"] if r not in kept],
            "top10_after": [{"rank": int(r.rank), "place": r.place, "lat": float(r.lat), "lon": float(r.lon)}
                            for r in biz2.itertuples()]}
    if True:
        import market  # the market screen of the business-selected sites (directional estimates)
        summary["market"], _ = market.run(bgs, st, sites)
        if "pipeline" in summary:  # each site's spending captured with the approved projects open as stores
            mk2, _ = market.run(b2, st2, sites)
            summary["pipeline"]["sensitivity"]["with_approved"] = {
                str(m["rank"]): {"spend_lo": m["spend_lo"], "spend_hi": m["spend_hi"], "alone_lo": m["alone_lo"], "alone_hi": m["alone_hi"]}
                for m in mk2["sites"]}
        import store_load  # sensitivity: stores with high modelled spending per sq ft lose some pull
        summary["store_load"] = store_load.run(bgs, st, cand, sites, places)
        # per-tract spending and growth, for the 3D market height (estimates; same inputs as the market lens)
        tracts = tracts.join(market.tract_spending(bgs), on="GEOID")
        cols = ["rank", "place", "spend_lo", "spend_hi", "spend_text", "exp_hh",
                "hh_3mi", "agg_inc_3mi", "hh_3to5mi", "growth_3mi", "growth_3mi_moe", "growth_reached",
                "draw_top_parent", "draw_top_parent_share",
                "alone_lo", "alone_hi", "pop_served"]
        pd.DataFrame(summary["market"]["sites"])[cols].to_csv(OUT / "market_sites.csv", index=False,
                                                              lineterminator="\n")
        # candidate parcels near the Tier A sites
        import parcels
        pick = [m["rank"] for m in summary["market"]["sites"] if m["tier"] == 1]
        searched = sites[sites["rank"].isin(pick)][["rank", "lat", "lon", "place"]].sort_values("rank")
        try:
            summary["parcels"] = parcels.run(searched)
        except RuntimeError as e:  # a parcel server is down: keep the rest of the build
            print(f"PARCELS SKIPPED: {e}")

    if "market" in summary:
        summary["site_selection"]["areas"] = opportunity_areas(sites)
        summary["site_selection"]["recommended"] = recommended(summary)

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
    tracts[tract_cols].drop(columns="geometry").to_csv(OUT / "tracts_access.csv", index=False, lineterminator="\n")
    sites.drop(columns="geometry").to_csv(OUT / "candidate_sites.csv", index=False, lineterminator="\n")
    st_in.drop(columns="geometry").to_csv(OUT / "grocery_stores.csv", index=False, lineterminator="\n")
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2), newline="\n")
    return summary


def network_ready() -> bool:
    import network
    return network.SNAP.exists()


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
        "veh_near_miss_units": int(t["veh_possible"].sum()),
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
