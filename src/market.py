"""Market screen: picks the 10 sites with the most spending captured
(business_select, a greedy maximum-capture model) and screens them the way a
retail site-selection team would, on public data and with every model figure
labelled as a directional estimate.

 1. Trade areas by road: one Dijkstra from each site (and each existing store)
    over the OSM drive network gives drive miles to every block group's
    population-weighted centroid. Rings: primary <= 3 drive miles, secondary
    3-5 (an assumption for a suburban grocery store).
 2. Huff (1963) shares with drive distance: if a site opened alone, the
    probability each block group's households shop there, given every
    existing store. Uncalibrated; reported for decay 1.5 and 2.0.
 3. Residents' estimated food-at-home spending, from ACS household income
    brackets (B19001) times BLS Consumer Expenditure Survey 2025 means by
    income (high end), scaled to the South-region mean (low end).
 4. Growth: ACS 2015-19 vs 2020-24 population (non-overlapping periods),
    2010 tracts moved onto 2020 tracts by land-area share.
 5. Whose trips a site would draw, grouped by parent company from OSM brand
    tags. Shown as scenarios; no operator is assumed.

This screens demand only. It says nothing about costs or whether a store
would be profitable. Method brief: helpers/research/MARKET_LENS.md (Research).
"""
from __future__ import annotations

import math

import geopandas as gpd
import networkx as nx
import re
import numpy as np
import pandas as pd

import analysis as A

# BLS Consumer Expenditure Survey, Table 1203 (income before taxes), calendar
# year 2025, released October 2026: mean annual food-at-home spending per
# consumer unit, by income range.
# https://www.bls.gov/cex/tables/calendar-year/mean-item-share-average-standard-error/cu-income-before-taxes-2025.xlsx
CE_FOOD_AT_HOME = {"<15k": 3524, "15-30k": 3542, "30-40k": 4349, "40-50k": 5235, "50-70k": 5694,
                   "70-100k": 5948, "100-150k": 7369, "150-200k": 8921, "200k+": 10658}
CE_ALL_UNITS = 6491
# BLS CE Table 1800 (region of residence), 2025: South food at home.
# https://www.bls.gov/cex/tables/calendar-year/mean-item-share-average-standard-error/cu-region-1-year-average-2025.xlsx
CE_SOUTH = 5280
SOUTH_SCALE = CE_SOUTH / CE_ALL_UNITS

# ACS B19001 bracket -> CE income range, with the fraction of the bracket.
# $60-75k is split 2/3 to $50-70k and 1/3 to $70-100k (uniform within the bracket; EST).
B19001_TO_CE = {
    "E002": [("<15k", 1.0)], "E003": [("<15k", 1.0)],
    "E004": [("15-30k", 1.0)], "E005": [("15-30k", 1.0)], "E006": [("15-30k", 1.0)],
    "E007": [("30-40k", 1.0)], "E008": [("30-40k", 1.0)],
    "E009": [("40-50k", 1.0)], "E010": [("40-50k", 1.0)],
    "E011": [("50-70k", 1.0)],
    "E012": [("50-70k", 2 / 3), ("70-100k", 1 / 3)],
    "E013": [("70-100k", 1.0)],
    "E014": [("100-150k", 1.0)], "E015": [("100-150k", 1.0)],
    "E016": [("150-200k", 1.0)],
    "E017": [("200k+", 1.0)],
}

PRIMARY_MI, SECONDARY_MI = 3.0, 5.0   # ring trade areas (EST convention)
BETAS = (1.5, 2.0)
MIN_MI = 0.25                          # distance floor, as in analysis.huff_check

# OSM brand -> parent company (plain-text data; no position on any chain).
PARENT = {"walmart": "Walmart Inc.", "walmart neighborhood market": "Walmart Inc.",
          "sam's club": "Walmart Inc.", "harps": "Harps", "aldi": "ALDI", "target": "Target",
          "whole foods market": "Whole Foods (Amazon)", "the fresh market": "The Fresh Market",
          "natural grocers": "Natural Grocers", "grocery outlet": "Grocery Outlet"}
UNBRANDED = "Unbranded in OSM"
SCENARIO_PARENTS = ("Walmart Inc.", "Harps", "ALDI")
SUPER_W = 2.0  # analysis.HUFF_ATTRACT["supercenter"]: the sensitivity format for the largest parent


CHAIN_SUFFIX = re.compile(r"(?: food stores?| grocery stores?| supercenter| neighborhood market)?")


def spend_classes(tracts):
    """The one definition of the spending-density classes used by the print maps, the web map and the 3D view:
    residents' food-at-home spending per sq mi (midpoint of the lo/hi estimate) over each tract's full (unsimplified)
    area in EPSG:3433, in 5 quantile classes. Returns (class per tract, cuts, labels)."""
    import numpy as np
    sqmi = tracts.to_crs("EPSG:3433").area / (5280 ** 2)
    v = ((tracts["fah_lo"] + tracts["fah_hi"]) / 2 / sqmi).values
    cuts = [float(x) for x in np.quantile(v, [.2, .4, .6, .8])]
    r = lambda x: f"${float(f'{x / 1e6:.2g}'):g}M" if x >= 1e6 else f"${float(f'{x / 1e3:.2g}'):g}K"
    labels = [f"Under {r(cuts[0])}"] + [f"{r(a)} to {r(b)}" for a, b in zip(cuts, cuts[1:])] + [f"{r(cuts[-1])} or more"]
    return np.searchsorted(cuts, v), cuts, labels


STORE_DISPLAY = {"Whole Foods (Amazon)": "Whole Foods", "The Fresh Market": "Fresh Market"}  # QA pass 76


def store_owner(name) -> str:
    """The name a reader sees for a store: its parent company for a chain store (never a store-format
    name), its own name for an independent."""
    if not name or name == "(unnamed)":
        return ""
    p = parent_of("", name)
    return name if p in ("Unbranded in OSM", "") else STORE_DISPLAY.get(p, p)


def store_label(name) -> str:
    """"a Walmart Inc. store", "an ALDI store"; independents keep their own name."""
    o = store_owner(name)
    if not o or o == name and parent_of("", name) in ("Unbranded in OSM", ""):
        return o
    return f"{'an' if o[0] in 'AEIOU' else 'a'} {o} store"


def parent_of(brand: str, name: str = "") -> str:
    """OSM brand tag -> parent; with no brand tag, a name that is exactly a known chain (QA-56: 7 Harps
    stores carry only a name, some spelled "Harp's"), else unbranded."""
    b = (brand or "").strip().lower()
    if not b:
        n = re.sub(r"[\u2019']", "", (name or "").strip().lower())
        hit = [v for k, v in PARENT.items() if re.fullmatch(re.escape(k.replace("'", "")) + CHAIN_SUFFIX.pattern, n)]
        return hit[0] if hit else UNBRANDED
    return PARENT.get(b, (brand or "").strip())


# --------------------------------------------------------------------------
# Inputs
# --------------------------------------------------------------------------

def income_frame() -> pd.DataFrame:
    """Per block group: households, aggregate income and food-at-home spending range."""
    inc = A.read_acs("b19001")
    agg = A.read_acs("b19025")
    hh = A.read_acs("b11001")
    df = pd.DataFrame(index=inc.index)
    df["hh_inc"] = inc["B19001_E001"]
    df["hh_b11001"] = hh["B11001_E001"]
    df["agg_inc"] = agg["B19025_E001"].clip(lower=0).fillna(0)
    df["agg_inc_moe"] = agg["B19025_M001"].clip(lower=0).fillna(0)
    fah = np.zeros(len(df))
    moe2 = np.zeros(len(df))
    for col, parts in B19001_TO_CE.items():
        ce = sum(CE_FOOD_AT_HOME[k] * f for k, f in parts)
        fah += inc[f"B19001_{col}"].fillna(0).values * ce
        moe2 += (inc[f"B19001_{col.replace('E', 'M')}"].clip(lower=0).fillna(0).values * ce) ** 2
    df["fah_hi"] = fah
    df["fah_lo"] = fah * SOUTH_SCALE
    df["fah_hi_moe"] = np.sqrt(moe2)  # root-sum-of-squares approximation
    df["sumlev"] = df.index.str[:7]
    df["GEOID"] = df.index.str[9:]
    return df


def tract_growth() -> pd.DataFrame:
    """ACS 2015-19 population on 2020 tracts (land-area crosswalk) vs ACS 2020-24."""
    old = pd.read_csv(A.RAW / "acs" / "acs5_2019_b01003_tracts2010_nwa.csv", dtype={"GEOID10": str})
    rel = pd.read_csv(A.RAW / "census" / "tract20_tract10_nwa.txt", sep="|", dtype=str)
    for c in ("AREALAND_TRACT_10", "AREALAND_TRACT_20", "AREALAND_PART"):
        rel[c] = rel[c].astype(float)
    rel = rel[rel["GEOID_TRACT_10"].isin(old["GEOID10"]) & rel["GEOID_TRACT_20"].str[:5].isin(A.COUNTIES)]
    rel["share10"] = rel["AREALAND_PART"] / rel["AREALAND_TRACT_10"]
    rel["share20"] = rel["AREALAND_PART"] / rel["AREALAND_TRACT_20"]
    rel = rel.merge(old, left_on="GEOID_TRACT_10", right_on="GEOID10")
    rel["p"] = rel["share10"] * rel["pop_2019"]
    rel["m2"] = (rel["share10"] * rel["pop_2019_moe"]) ** 2
    rel["same"] = (rel["share10"] >= 0.99) & (rel["share20"] >= 0.99)
    g = rel.groupby("GEOID_TRACT_20").agg(pop_2019x=("p", "sum"), m2=("m2", "sum"), same=("same", "any"))
    pop = A.read_acs("b01003")
    pop = pop[pop.index.str.startswith("1400000")]
    new = pd.DataFrame({"pop_2024": pop["B01003_E001"].values,
                        "pop_2024_moe": pop["B01003_M001"].clip(lower=0).values},
                       index=pop.index.str[9:])
    t = new.join(g, how="left")
    t["pop_2019x"] = t["pop_2019x"].fillna(0)
    t["pop_2019x_moe"] = np.sqrt(t["m2"].fillna(0))
    t["boundary_changed"] = ~t["same"].fillna(False).astype(bool)
    t["growth"] = t["pop_2024"] - t["pop_2019x"]
    t["growth_moe"] = np.sqrt(t["pop_2024_moe"] ** 2 + t["pop_2019x_moe"] ** 2)
    t["growth_significant"] = t["growth"].abs() >= t["growth_moe"]
    t.attrs["pop_2019_total"] = int(old["pop_2019"].sum())
    return t.drop(columns=["m2", "same"])


def tract_spending(b) -> pd.DataFrame:
    """Per 2020 tract: residents' food-at-home spending a year (sum of block groups, lo/hi as in run()) and
    population growth 2015-19 -> 2020-24 (ACS, crosswalked). For the 3D market height; same inputs as run()."""
    inc = income_frame()
    bg = inc[inc["sumlev"] == "1500000"].set_index("GEOID")
    bg = bg[bg.index.isin(b["GEOID"])]
    t = bg.groupby(bg.index.str[:11])[["fah_lo", "fah_hi"]].sum().round()
    g = tract_growth()
    return t.join(g[["growth", "growth_moe"]].round()).rename_axis("GEOID")


def county_growth() -> dict:
    c = pd.read_csv(A.RAW / "census" / "popest_v2025_nwa_counties.csv")
    out = {}
    for r in c.itertuples():
        out[r.county] = {"base_2020": int(r.base_2020_04_01), "jul_2025": int(r.jul_2025),
                         "growth": int(r.jul_2025 - r.base_2020_04_01),
                         "growth_pct": round((r.jul_2025 - r.base_2020_04_01) / r.base_2020_04_01, 3)}
    tot_b = sum(v["base_2020"] for v in out.values())
    tot_e = sum(v["jul_2025"] for v in out.values())
    out["Both counties"] = {"base_2020": tot_b, "jul_2025": tot_e, "growth": tot_e - tot_b,
                            "growth_pct": round((tot_e - tot_b) / tot_b, 3)}
    return out


# --------------------------------------------------------------------------
# Drive distances
# --------------------------------------------------------------------------

def drive_miles(net, src_x, src_y, dst_node, dst_hop) -> np.ndarray:
    """Drive miles from each source point (rows) to each destination (columns)."""
    s_node, s_hop = net.snap(np.asarray(src_x, float), np.asarray(src_y, float))
    out = np.empty((len(s_node), len(dst_node)))
    for i, (n, h) in enumerate(zip(s_node, s_hop)):
        dist = nx.single_source_dijkstra_path_length(net.g, int(n), weight="weight")
        out[i] = np.array([dist[int(m)] for m in dst_node]) + dst_hop + h
    return np.maximum(out / A.FT_PER_MI, MIN_MI)


# --------------------------------------------------------------------------
# Site scores
# --------------------------------------------------------------------------

def money_range(lo: float, hi: float) -> str:
    """'$14–17 million a year': both ends to 2 significant figures."""
    def sig2(v):
        if v <= 0:
            return 0.0
        return round(v, 1 - int(math.floor(math.log10(abs(v)))))
    unit, div = ("billion", 1e9) if hi >= 1e9 else ("million", 1e6) if hi >= 1e6 else ("thousand", 1e3)
    a, b = sig2(lo / div), sig2(hi / div)
    if a == b:  # keep it a range after rounding
        a, b = math.floor(lo / div * 10) / 10, math.ceil(hi / div * 10) / 10
    f = lambda v: f"{v:g}"
    return f"${f(a)}–{f(b)} {unit} a year"


# --------------------------------------------------------------------------
# Business site selection: the market analogue of the covering model
# --------------------------------------------------------------------------

PROPOSED = "Other proposed sites"  # the draw from the other nine sites, all built
SELECT_BETA = 1.5  # the base decay; 2.0 is the robustness check


def demand_frame(b: gpd.GeoDataFrame) -> pd.DataFrame:
    """Block groups with households, their food-at-home spending (lo/hi) and population-weighted centroids."""
    inc = income_frame()
    bgi = inc[inc["sumlev"] == "1500000"].set_index("GEOID")
    dem = b[["GEOID", "tract", "pop", "pw_x", "pw_y", "beyond"]].join(bgi, on="GEOID")
    return dem[dem["hh_inc"] > 0].reset_index(drop=True)


def bg_to_points_miles(net, dem: pd.DataFrame, x, y) -> np.ndarray:
    """Drive miles from each block group (rows) to many points (columns): one Dijkstra per block group over the
    drive network, cached in data/processed because the candidate grid has thousands of points."""
    import hashlib
    x, y = np.asarray(x, float), np.asarray(y, float)
    key = hashlib.sha1(np.round(np.r_[dem.pw_x.values, dem.pw_y.values, x, y], 1).tobytes()).hexdigest()[:16]
    cache = A.PROC / f"bg_points_drive_{key}.npy"
    if cache.exists():
        return np.load(cache)
    s_node, s_hop = net.snap(dem.pw_x.values, dem.pw_y.values)
    d_node, d_hop = net.snap(x, y)
    out = np.empty((len(dem), len(x)))
    for k, (n, h) in enumerate(zip(s_node, s_hop)):
        dist = nx.single_source_dijkstra_path_length(net.g, int(n), weight="weight")
        out[k] = np.array([dist[int(m)] for m in d_node]) + d_hop + h
    out = np.maximum(out / A.FT_PER_MI, MIN_MI)
    np.save(cache, out)
    return out


def business_select(b: gpd.GeoDataFrame, st: gpd.GeoDataFrame, cand: gpd.GeoDataFrame, n: int = 10,
                    beta: float = SELECT_BETA, level: str = "mid", spacing_mi: float = 0.0,
                    attract: np.ndarray | None = None) -> dict:
    """Greedy competitive location: pick the candidate that captures the most residents' food-at-home spending
    (Huff over drive distance, existing stores as competitors), add it to the competitor set, repeat. A second
    site next to a first one must share its spending, so overlap is never counted twice. Operator-neutral: the
    picked sites compete with each other like any other store."""
    import network
    net = network.DriveNetwork()
    dem = demand_frame(b)
    spend = {"lo": dem["fah_lo"].values, "hi": dem["fah_hi"].values,
             "mid": (dem["fah_lo"].values + dem["fah_hi"].values) / 2}[level]
    d_store = bg_to_points_miles(net, dem, st.geometry.x.values, st.geometry.y.values)
    d_cand = bg_to_points_miles(net, dem, cand.geometry.x.values, cand.geometry.y.values)
    a = A.store_attract(st) if attract is None else attract  # attract: the store-load sensitivity
    tot = (a * d_store ** -beta).sum(axis=1)
    uc = d_cand ** -beta
    picks, gains = [], []
    for _ in range(n):
        cap = (spend[:, None] * uc / (tot[:, None] + uc)).sum(axis=0)
        cap[picks] = -1
        if spacing_mi and picks:  # grid points this close to an earlier pick are the same site, not a new one
            px, py = cand.geometry.x.values, cand.geometry.y.values
            near = np.hypot(px[:, None] - px[picks], py[:, None] - py[picks]).min(axis=1) / A.FT_PER_MI
            cap[near < spacing_mi - 1e-6] = -1  # at least 1 mile apart; exactly 1 mile is allowed (Research)
        i = int(cap.argmax())
        picks.append(i); gains.append(float(cap[i]))
        tot = tot + uc[:, i]
    base = (a * d_store ** -beta).sum(axis=1)
    alone = [(spend * uc[:, i] / (base + uc[:, i])).sum() for i in picks]
    allten = [(spend * uc[:, i] / tot).sum() for i in picks]  # tot now holds every store plus all 10 picks
    return {"picks": picks, "marginal": gains, "standalone": [float(v) for v in alone],
            "with_all": [float(v) for v in allten]}


def run(b: gpd.GeoDataFrame, st: gpd.GeoDataFrame, sites: gpd.GeoDataFrame) -> tuple[dict, pd.DataFrame]:
    import network
    inc = income_frame()
    growth = tract_growth()
    bgi = inc[inc["sumlev"] == "1500000"].set_index("GEOID")
    dem = b[["GEOID", "tract", "pop", "pw_x", "pw_y", "beyond"]].join(bgi, on="GEOID")
    dem = dem[dem["hh_inc"] > 0].reset_index(drop=True)
    # allocate tract growth to block groups by population share (EST)
    tpop = b.groupby("tract")["pop"].sum()
    gshare = (dem["pop"] / dem["tract"].map(tpop)).fillna(0)
    dem["growth"] = dem["tract"].map(growth["growth"]).fillna(0) * gshare
    dem["growth_moe"] = dem["tract"].map(growth["growth_moe"]).fillna(0) * gshare

    net = network.DriveNetwork()
    d_node, d_hop = net.snap(dem.pw_x.values, dem.pw_y.values)
    d_store = drive_miles(net, st.geometry.x, st.geometry.y, d_node, d_hop).T  # bg x store
    ss = sites.sort_values("rank").reset_index(drop=True)
    d_site = drive_miles(net, ss.geometry.x, ss.geometry.y, d_node, d_hop).T  # bg x site

    a = A.store_attract(st)
    parent = np.array([parent_of(b, n) for b, n in zip(st["brand"].fillna(""), st["name"].fillna(""))])
    warehouse = (st["store_type"] == "warehouse club").values  # membership clubs: not the same kind of transfer
    beyond = dem["beyond"].values.astype(bool)
    parents = sorted(set(parent), key=lambda p: (p == UNBRANDED, p))
    hh = dem["hh_inc"].values.astype(float)
    fah = {"lo": dem["fah_lo"].values, "hi": dem["fah_hi"].values}

    rows = []
    for k, r in ss.iterrows():
        ds = d_site[:, k]
        ring1, ring2 = ds <= PRIMARY_MI, (ds > PRIMARY_MI) & (ds <= SECONDARY_MI)
        row = {"rank": int(r["rank"]), "place": r["place"],
               "hh_3mi": int(dem.loc[ring1, "hh_inc"].sum()),
               "agg_inc_3mi": float(dem.loc[ring1, "agg_inc"].sum()),
               "agg_inc_3mi_moe": float(np.sqrt((dem.loc[ring1, "agg_inc_moe"] ** 2).sum())),
               "hh_3to5mi": int(dem.loc[ring2, "hh_inc"].sum()),
               "growth_3mi": float(dem.loc[ring1, "growth"].sum()),
               "growth_3mi_moe": float(np.sqrt((dem.loc[ring1, "growth_moe"] ** 2).sum())),
               "pop_3mi": int(dem.loc[ring1, "pop"].sum())}
        spend, alone = [], []
        others = [j for j in range(len(ss)) if j != k]  # the other proposed sites, built too (Research ruling b)
        cn_prop = []
        cn = {op: {"own": [], "comp": [], "others_usd": [], "warehouse": []} for op in SCENARIO_PARENTS}
        cn_beyond, cn_super = [], []
        for beta in BETAS:
            u = a * d_store ** -beta
            uo = d_site[:, others] ** -beta  # the other proposed sites, attractiveness 1.0 each
            us = ds ** -beta  # new-site attractiveness 1.0
            base = u.sum(axis=1) + uo.sum(axis=1)
            tot = base + us
            p_new = us / tot
            p_alone = us / (u.sum(axis=1) + us)
            before = u / base[:, None]
            after = u / tot[:, None]
            shift = before - after                       # bg x existing store
            shift_o = (uo / base[:, None] - uo / tot[:, None]).sum(axis=1)  # bg: from the other proposed sites
            # draw shares on the same basis as from_proposed and cannibalization (QA pass 72): spending, midpoint
            fmid = (fah["lo"] + fah["hi"]) / 2
            drawn = (fmid[:, None] * shift).sum(axis=0)  # spending, by store
            by_par = pd.Series(drawn).groupby(parent).sum()
            d_o = float((fmid * shift_o).sum())
            share = (by_par / (drawn.sum() + d_o)).reindex(parents).fillna(0.0)
            share[PROPOSED] = d_o / (drawn.sum() + d_o)
            key = f"b{beta:g}".replace(".", "")
            row[f"exp_hh_{key}"] = float((hh * p_new).sum())
            row[f"agg_inc_reached_{key}"] = float((dem["agg_inc"].values * p_new).sum())
            row[f"growth_reached_{key}"] = float((dem["growth"].values * p_new).sum())
            row[f"share_{key}"] = {k: float(v) for k, v in share.items()}
            for lvl in ("lo", "hi"):
                v = float((p_new * fah[lvl]).sum())
                row[f"spend_{lvl}_{key}"] = v
                spend.append(v)
                alone.append(float((p_alone * fah[lvl]).sum()))
                usd = pd.Series((shift * fah[lvl][:, None]).sum(axis=0)).groupby(parent).sum()
                row[f"shift_{lvl}_{key}"] = usd.reindex(parents).fillna(0).round(0).to_dict()
            row[f"spend_hi_moe_{key}"] = float(np.sqrt(((p_new * dem["fah_hi_moe"].values) ** 2).sum()))
            # Cannibalization (Research review): the new store as the operator's supermarket-size format
            # (attractiveness 1.0, as store_attract gives a Neighborhood Market, Harps or ALDI store), so the
            # shifts above apply as they are. Closed model: the shifts sum to the captured spending.
            for lvl in ("lo", "hi"):
                cap = float((p_new * fah[lvl]).sum())
                by_store = (shift * fah[lvl][:, None]).sum(axis=0)
                prop = float((shift_o * fah[lvl]).sum())
                assert abs(by_store.sum() + prop - cap) < 1.0, "closed model: transfers must equal captured spending"
                cn_prop.append(prop / cap)
                cn_beyond.append(float((p_new * fah[lvl] * beyond).sum()) / cap)
                for op in SCENARIO_PARENTS:
                    own = float(by_store[(parent == op) & ~warehouse].sum())
                    wh = float(by_store[(parent == op) & warehouse].sum())
                    cn[op]["own"].append(own / cap)
                    # other operators' existing stores; own clubs and the other proposed sites shown apart (Research)
                    cn[op]["comp"].append(1 - (own + wh + prop) / cap)
                    cn[op]["others_usd"].append(cap - own - wh - prop)
                    cn[op]["warehouse"].append(wh / cap)
                # sensitivity: a supercenter-size store (weight 2.0) for Walmart Inc.
                us2 = SUPER_W * ds ** -beta
                tot2 = base + us2
                shift2 = before - u / tot2[:, None]
                by2 = (shift2 * fah[lvl][:, None]).sum(axis=0)
                cap2 = float((us2 / tot2 * fah[lvl]).sum())
                cn_super.append(float(by2[(parent == "Walmart Inc.") & ~warehouse].sum()) / cap2)
        row["spend_lo"], row["spend_hi"] = min(spend), max(spend)
        row["alone_lo"], row["alone_hi"] = min(alone), max(alone)
        row["from_proposed"] = [min(cn_prop), max(cn_prop)]
        rng = lambda v: [min(v), max(v)]
        row["cannibalization"] = {op: {k: rng(v) for k, v in d.items()} for op, d in cn.items()}
        row["beyond_share"] = rng(cn_beyond)
        row["walmart_supercenter_own"] = rng(cn_super)
        row["spend_mid_b15"] = (row["spend_lo_b15"] + row["spend_hi_b15"]) / 2
        top = max((k for k in row["share_b15"] if k != PROPOSED), key=row["share_b15"].get)
        row["draw_top_parent"], row["draw_top_parent_share"] = top, row["share_b15"][top]
        rows.append(row)

    m = pd.DataFrame(rows)
    # one ranking: the sites arrive ranked by spending captured with all 10 built (business_select), which is
    # spend_mid_b15 here; check the two agree
    assert list(m.sort_values("spend_mid_b15", ascending=False)["rank"]) == sorted(m["rank"]), "rank != spending order"
    m["pop_served"] = m["rank"].map(ss.set_index("rank")["pop_served"]).astype(int)

    # Tiers (Research): the spending ranges overlap across the set, so spending can't separate the sites.
    # Tiers group them by stability instead: how many of the robustness runs pick each site.
    m["runs_selected"] = m["rank"].map(ss.set_index("rank")["runs_selected"]).astype(int)
    levels = sorted(m["runs_selected"].unique(), reverse=True)
    m["tier"] = m["runs_selected"].map({v: i for i, v in enumerate(levels, 1)}).astype(int)
    region_fah = (float((dem["fah_lo"]).sum()), float(dem["fah_hi"].sum()))
    county_hh = inc[inc["sumlev"] == "0500000"][["GEOID", "hh_inc", "hh_b11001"]]
    summary = {
        "method": "Huff (1963) with OSM drive distance, uncalibrated; food-at-home spending from ACS "
                  "B19001 x BLS CE 2025 (national means by income, high end; South-region scaling, low end)",
        "rings_mi": [PRIMARY_MI, SECONDARY_MI],
        "betas": list(BETAS),
        "ce_food_at_home": CE_FOOD_AT_HOME, "ce_all_units": CE_ALL_UNITS, "ce_south": CE_SOUTH,
        "households_check": {r.GEOID: {"b19001": int(r.hh_inc), "b11001": int(r.hh_b11001)}
                             for r in county_hh.itertuples()},
        "region_food_at_home": {"lo": round(region_fah[0]), "hi": round(region_fah[1])},
        "growth": {
            "periods": "ACS 2015-2019 vs 2020-2024 (non-overlapping 5-year periods)",
            "pop_2019_2010tracts": growth.attrs["pop_2019_total"],
            "pop_2019_on_2020tracts": round(float(growth["pop_2019x"].sum())),
            "pop_2024": int(growth["pop_2024"].sum()),
            "tracts_boundary_changed": int(growth["boundary_changed"].sum()),
            "tracts_growth_significant": int(growth["growth_significant"].sum()),
            "tracts": int(len(growth)),
            "county_estimates_v2025": county_growth(),
        },
        "parents": {p: int((parent == p).sum()) for p in parents},
        "warehouse_clubs": {p: int(((parent == p) & warehouse).sum()) for p in parents if ((parent == p) & warehouse).any()},
        "cannibalization_note": ("new store as the operator's supermarket-size format (Huff attractiveness 1.0); "
                                 "membership warehouse clubs excluded from own-store transfer; closed model"),
        "spend_term": "spending captured",
        "spend_definition": "the part of area residents' food-at-home spending that a Huff store-choice model assigns to the new store, a year (estimate; residents' spending, not money a store would take in)",
        "tier_rule": ("tiers group the sites by how many of the robustness runs (decay 1.5/2.0 x low, mid and "
                      "high spending) pick them, within 0.5 mi; spending ranges overlap, so spending doesn't separate them"),
        "total_captured": [round(float(m["spend_lo"].sum())), round(float(m["spend_hi"].sum()))],
        "sites": [],
    }
    for r in m.sort_values("rank").itertuples():
        summary["sites"].append({
            "rank": int(r.rank), "place": r.place,
            "spend_lo": round(r.spend_lo), "spend_hi": round(r.spend_hi),
            "spend_text": money_range(r.spend_lo, r.spend_hi),
            "alone_lo": round(r.alone_lo), "alone_hi": round(r.alone_hi),
            "from_proposed": [round(x, 4) for x in r.from_proposed],
            "pop_served": int(r.pop_served),
            "spend_hi_moe_b15": round(r.spend_hi_moe_b15),
            "exp_hh": sorted([round(r.exp_hh_b2), round(r.exp_hh_b15)]),
            "hh_3mi": r.hh_3mi, "agg_inc_3mi": round(r.agg_inc_3mi),
            "agg_inc_3mi_moe": round(r.agg_inc_3mi_moe), "hh_3to5mi": r.hh_3to5mi,
            "pop_3mi": r.pop_3mi,
            "growth_3mi": round(r.growth_3mi), "growth_3mi_moe": round(r.growth_3mi_moe),
            "growth_reached": sorted([round(r.growth_reached_b2), round(r.growth_reached_b15)]),
            "draw_top_parent": r.draw_top_parent, "draw_top_parent_share": round(r.draw_top_parent_share, 3),
            "share_b15": dict(r.share_b15), "share_b2": dict(r.share_b2),
            "shift_usd": {p: [round(min(r.shift_lo_b15[p], r.shift_lo_b2[p])),
                              round(max(r.shift_hi_b15[p], r.shift_hi_b2[p]))] for p in parents},
            "tier": int(r.tier), "runs_selected": int(r.runs_selected),
            "cannibalization": {op: {k: ([round(v[0]), round(v[1])] if k == "others_usd" else
                                         [round(v[0], 4), round(v[1], 4)]) for k, v in d.items()}
                                for op, d in r.cannibalization.items()},
            "beyond_share": [round(x, 4) for x in r.beyond_share],
            "walmart_supercenter_own": [round(x, 4) for x in r.walmart_supercenter_own],
        })
    return summary, m


if __name__ == "__main__":
    import json
    print(json.dumps(A.run().get("market"), indent=1)[:4000])
