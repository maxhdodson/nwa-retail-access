"""Store-load sensitivity: does the ranking change if stores with high modelled spending per square foot
lose some of their pull?

Capacity is floor area: the OSM building outline where the store is mapped as one (or a point inside one),
else an assumed size for its kind of store. A store's load is the residents' food-at-home spending the Huff
model assigns to it, divided by that area. The congestion-adjusted Huff scales each store's attractiveness by
(load / median load) ** -gamma and iterates with damping until it settles: the soft form of Wilson's (1971)
attraction-constrained model. gamma 0 is the main model; 0.5 and 1.0 are sensitivity runs. Uncalibrated:
there is no foot-traffic or checkout data here, so nothing is claimed about real crowding.
"""
from __future__ import annotations

import json

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import Polygon

import analysis as A
import market

GAMMAS = (0.0, 0.5, 1.0)
DAMP = 0.5          # each step moves halfway to the new attractiveness
TOL = 1e-3          # stop when no store's attractiveness changes by 0.1% or more
HIGH_LOAD = 1.5     # "high modelled spending per square foot": above 1.5x the median load
MIN_SQFT, MAX_SQFT = 3_000, 260_000  # outlines outside this are a shopping-centre or site polygon, not a store
# assumed sizes where OSM has no usable outline (sq ft); the large Walmart Inc. size is the company's reported
# average for that store type, the ALDI size is unverified, the rest is the FMI average supermarket
ASSUMED = {"walmart_large": 178_000, "walmart_small": 40_000, "aldi": 16_000, "club": 134_000, "other": 42_000}
FOOTPRINTS = A.RAW / "osm" / "overpass_store_footprints.json"


def capacity(st: gpd.GeoDataFrame) -> pd.DataFrame:
    """Floor area per store (sq ft) and where it came from."""
    raw = json.loads(FOOTPRINTS.read_text())
    polys = [{"wid": f"way/{e['id']}", "geometry": Polygon([(p["lon"], p["lat"]) for p in e["geometry"]])}
             for e in raw["elements"] if e.get("geometry") and len(e["geometry"]) >= 4]
    P = gpd.GeoDataFrame(polys, crs=A.WGS84).to_crs(A.PROJ)
    P["sqft"] = P.area
    rows = []
    for s in st.itertuples():
        own = P[P["wid"] == s.osm_id]
        inside = P[P.contains(s.geometry)]
        sq = float(own["sqft"].iloc[0]) if len(own) else (float(inside["sqft"].min()) if len(inside) else np.nan)
        if MIN_SQFT <= sq <= MAX_SQFT:
            rows.append({"sqft": sq, "source": "OSM building outline"})
            continue
        par = market.parent_of(s.brand or "", s.name or "")
        large = "supercenter" in (s.name or "").lower()
        key = ("club" if s.store_type == "warehouse club" else
               "walmart_large" if par == "Walmart Inc." and large else
               "walmart_small" if par == "Walmart Inc." else "aldi" if par == "ALDI" else "other")
        rows.append({"sqft": float(ASSUMED[key]), "source": "assumed"})
    return pd.DataFrame(rows, index=st.index)


def congested(a0: np.ndarray, d: np.ndarray, spend: np.ndarray, sqft: np.ndarray, beta: float, gamma: float,
              extra: np.ndarray | None = None) -> dict:
    """Attractiveness after the congestion adjustment. `extra` is the utility of stores outside the adjustment
    (proposed sites, attractiveness 1.0, no floor area known), summed per block group."""
    u_d = d ** -beta
    ex = 0.0 if extra is None else extra
    a, it = a0.astype(float).copy(), 0
    while True:
        u = a * u_d
        assigned = (spend[:, None] * u / (u.sum(axis=1) + ex)[:, None]).sum(axis=0)
        load = assigned / sqft
        # penalty only (Research, after QA pass 91): stores above the median load lose pull, none gains. A
        # symmetric factor would also reward low-load stores, mostly large general-merchandise floor areas
        target = a0 * np.minimum(1.0, (load / np.median(load)) ** -gamma)
        new = (1 - DAMP) * a + DAMP * target
        change = np.abs(new / a - 1).max()
        a, it = new, it + 1
        if change < TOL or gamma == 0 or it >= 1000:
            break
    u = a * u_d
    assigned = (spend[:, None] * u / (u.sum(axis=1) + ex)[:, None]).sum(axis=0)
    return {"attract": a, "assigned": assigned, "load": assigned / sqft, "iterations": it,
            "converged": bool(change < TOL or gamma == 0)}


def run(bgs: gpd.GeoDataFrame, st: gpd.GeoDataFrame, cand: gpd.GeoDataFrame, sites: gpd.GeoDataFrame,
        places: gpd.GeoDataFrame) -> dict:
    import network
    net = network.DriveNetwork()
    dem = market.demand_frame(bgs)
    spend = (dem["fah_lo"].values + dem["fah_hi"].values) / 2
    d_store = market.bg_to_points_miles(net, dem, st.geometry.x.values, st.geometry.y.values)
    cap = capacity(st)
    sqft = cap["sqft"].values
    a0 = A.store_attract(st)
    beta = market.SELECT_BETA

    # (a) today's stores by load (gamma 0: the main model, no proposed sites)
    base = congested(a0, d_store, spend, sqft, beta, 0.0)
    ratio = base["load"] / np.median(base["load"])
    parent = [market.store_owner(n) or n for n in st["name"].fillna("")]
    stores = pd.DataFrame({"name": parent, "city": st["city"].fillna(""), "sqft": sqft.round(-2),
                           "sqft_source": cap["source"], "spending": base["assigned"].round(-3),
                           "per_sqft": base["load"].round(0), "load_ratio": ratio.round(2)})
    high = ratio > HIGH_LOAD

    # (b) per site: spending captured that comes from high-load stores (all 10 built, as in market.run)
    ss = sites.sort_values("rank").reset_index(drop=True)
    d_site = market.bg_to_points_miles(net, dem, ss.geometry.x.values, ss.geometry.y.values)
    per_site = []
    for k, r in ss.iterrows():
        others = [j for j in range(len(ss)) if j != k]
        shares, usd = [], []
        for b in market.BETAS:
            u = a0 * d_store ** -b
            base_t = u.sum(axis=1) + (d_site[:, others] ** -b).sum(axis=1)
            us = d_site[:, k] ** -b
            shift = u / base_t[:, None] - u / (base_t + us)[:, None]
            drawn = (spend[:, None] * shift).sum(axis=0)
            captured = float((spend * us / (base_t + us)).sum())
            usd.append(float(drawn[high].sum()))
            shares.append(float(drawn[high].sum()) / captured)
        per_site.append({"rank": int(r["rank"]), "place": r["place"],
                         "from_high_load_share": [round(min(shares), 4), round(max(shares), 4)],
                         "from_high_load_usd": [round(min(usd), -3), round(max(usd), -3)]})

    # (c) the selection again, with each gamma's attractiveness held fixed for the existing stores
    runs = {}
    X, Y = cand.geometry.x.values, cand.geometry.y.values
    for g in GAMMAS:
        c = congested(a0, d_store, spend, sqft, beta, g)
        sel = market.business_select(bgs, st, cand, n=len(ss), spacing_mi=A.SPACING_MI, attract=c["attract"])
        picks = sel["picks"]
        kept = [int(r["rank"]) for _, r in ss.iterrows()
                if np.hypot(r.geometry.x - X[picks], r.geometry.y - Y[picks]).min() / A.FT_PER_MI <= A.STABLE_MI]
        new_pts = [i for i in picks
                   if np.hypot(X[i] - ss.geometry.x.values, Y[i] - ss.geometry.y.values).min() / A.FT_PER_MI > A.STABLE_MI]
        new_lab = []
        if new_pts:
            lab = A.label_sites(gpd.GeoDataFrame({"rank": range(len(new_pts))}, crs=A.PROJ,
                                                 geometry=cand.geometry.iloc[new_pts].values), st, places)
            new_lab = [{"place": p, "lat": float(la), "lon": float(lo)} for p, la, lo in zip(lab.place, lab.lat, lab.lon)]
        # the kept sites' order by spending captured with all 10 built, as the main ranking is ordered
        val = {}
        for _, r in ss.iterrows():
            dd = np.hypot(r.geometry.x - X[picks], r.geometry.y - Y[picks]) / A.FT_PER_MI
            if dd.min() <= A.STABLE_MI:
                val[int(r["rank"])] = sel["with_all"][int(dd.argmin())]
        order = sorted(val, key=lambda k: -val[k])
        lr = c["load"] / np.median(c["load"])
        # exact moves: each current site's distance to the nearest pick of this run, in miles
        moves = {}
        for _, r in ss.iterrows():
            dd = float(np.hypot(r.geometry.x - X[picks], r.geometry.y - Y[picks]).min() / A.FT_PER_MI)
            if dd > 0.01:
                moves[str(int(r["rank"]))] = round(dd, 2)
        factor = c["attract"] / a0
        runs[f"{g:g}"] = {"iterations": c["iterations"], "converged": c["converged"],
                          "assigned_total": round(float(c["assigned"].sum())), "demand_total": round(float(spend.sum())),
                          "attract_min_max": [round(float(c["attract"].min()), 3), round(float(c["attract"].max()), 3)],
                          "load_ratio_max": round(float(lr.max()), 2),
                          "sites_kept": len(kept), "dropped": [r for r in ss["rank"].tolist() if r not in kept],
                          "new_sites": new_lab, "order": order,
                          "captured_total": round(float(sum(sel["with_all"]))),
                          "unchanged": len(ss) - len(moves), "moves_mi": moves,
                          "factor_min_max": [round(float(factor.min()), 3), round(float(factor.max()), 3)],
                          "stores_reduced": int((factor < 0.999).sum())}

    top = stores.sort_values("load_ratio", ascending=False)
    return {
        "method": ("Congestion-adjusted Huff, penalty only: attractiveness x min(1, (load / median load)^-gamma), load = modelled "
                   "food-at-home spending per sq ft of floor area, iterated with damping 0.5 until no store "
                   "changes by 0.1%; a penalty-only form of Wilson's (1971) attraction-constrained model: "
                   "stores with high modelled spending per square foot lose some pull; others are unchanged. "
                   "Decay 1.5, midpoint spending, existing stores only; proposed sites keep attractiveness 1.0."),
        "gammas": list(GAMMAS), "main_gamma": 0.0, "high_load_ratio": HIGH_LOAD,
        "floor_area": {"osm_outline": int((cap["source"] != "assumed").sum()), "assumed": int((cap["source"] == "assumed").sum()),
                       "assumed_sqft": ASSUMED},
        "median_per_sqft": round(float(np.median(base["load"])), 1),
        "high_load_stores": int(high.sum()),
        "stores_by_load": top.head(15).to_dict(orient="records"),
        "sites": per_site,
        "runs": runs,
        "caveats": ["A large Walmart Inc. store's floor area is mostly general merchandise, so loads compare "
                    "stores with each other; they are not measured grocery spending per square foot.",
                    "No foot-traffic or checkout data: nothing here is a claim about real crowding or about money "
                    "a store takes in.",
                    "gamma is not fitted to any data; 0.5 and 1.0 show the direction and size of the effect."],
    }


def main() -> dict:
    """Recompute only this layer and write it into outputs/summary.json."""
    acs = A.acs_frame()
    med = A.comparison_medians(acs)
    st, _ = A.stores()
    tracts, bgs = A.access(A.areas("tract", acs), A.areas("bg", acs), st, med)
    places = gpd.read_file(A.RAW / "tiger" / "tl_2024_05_place.zip").to_crs(A.PROJ)
    study = tracts.dissolve(by="county", as_index=False)[["county", "geometry"]]
    places = gpd.sjoin(places, study[["geometry"]], predicate="intersects").drop(columns="index_right")
    places = places[~places.index.duplicated()]
    cand = A.candidate_grid(tracts)
    sites = gpd.read_file(A.OUT / "nwa_retail_access.gpkg", layer="candidate_sites")
    out = run(bgs, st, cand, sites, places)
    p = A.OUT / "summary.json"
    s = json.loads(p.read_text())
    s["store_load"] = out
    p.write_text(json.dumps(s, indent=2), newline="\n")
    return out


if __name__ == "__main__":
    import pprint
    pprint.pprint({k: v for k, v in main().items() if k in ("runs", "high_load_stores", "floor_area", "median_per_sqft")})
