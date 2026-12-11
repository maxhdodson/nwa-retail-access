"""Candidate parcels: for the top market sites, which nearby parcels pass simple
size, zoning and traffic screens. The hand-off a site analyst gives a deal team,
not a deal: no prices, no owners, no claim that any land is for sale.

Download rules (privacy and terms):
  * Parcels come from the Arkansas GIS Office statewide CAMP layer. Only the
    fields listed in PARCEL_FIELDS are requested from the server, so owner
    names and addresses are never downloaded, written or shown.
  * Only commercial (C*) and agricultural (A*) property classes are requested:
    no residential parcels are fetched at all.
  * Raw downloads live in data/raw/parcels/ and are gitignored. Only the
    derived shortlist (outputs/candidate_parcels.csv) is committed.

Screens (method brief helpers/research/MARKET_LENS.md, Phase 2; EST where marked):
  1. Within 1 mile of the candidate point (candidates sit on a 0.5-mile grid).
  2. Commercially usable: intersects a commercial or mixed-use district in the
     city's zoning layer (Fayetteville, Rogers, Bentonville). Where no city
     zoning layer covers the parcel (Springdale has no public layer, and
     unincorporated land), property class CI or CV is used instead and
     labelled "property class, not zoning".
  3. Size: at least 2.5 acres alone, or as adjacent qualifying parcels
     combined. Format fit by acreage (EST): 2.5-5 small-format grocer size,
     5-20 neighborhood-market size, 20+ supercenter size.
  4. Traffic: an ARDOT HPMS 2025 road segment with AADT >= 20,000 within
     500 ft (the one published threshold, a small-format grocer's; EST for
     the larger formats).
  5. Status: vacant land (no improvement value or a vacant class), underused
     (improvement value under half the land value; a planning heuristic, EST)
     or improved.
  6. Assessor's appraised land value per acre: a relative signal only.
"""
from __future__ import annotations

import json
import re
import time
from datetime import date
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import requests
import shapely

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "parcels"
OUT = ROOT / "outputs"
UA = {"User-Agent": "nwa-retail-access portfolio analysis (python-requests)"}
PROJ, WGS84 = "EPSG:3433", "EPSG:4326"
FT_PER_MI, SQFT_PER_ACRE, FT_PER_M = 5280.0, 43560.0, 3.28084

PARCELS_URL = "https://gis.arkansas.gov/arcgis/rest/services/FEATURESERVICES/Planning_Cadastre/FeatureServer/6/query"
PARCEL_FIELDS = "objectid,parcelid,parceltype,landvalue,impvalue,totalvalue,assessvalue,county,camadate"
PARCEL_WHERE = "parceltype LIKE 'C%' OR parceltype LIKE 'A%'"
HPMS_URL = "https://gis.ardot.gov/hosting/rest/services/Hosted/DBO_HPMS_2025/FeatureServer/0/query"
HPMS_YEAR = 2025
# Commercial or mixed-use districts, chosen by district name in each city's own zoning layer
# (Fayetteville DESCRIPTN, Rogers URL/LAYER text, Bentonville ZONE_LINK document titles).
# Whether a grocery store is permitted by right in each district is not checked.
ZONING = {
    "Fayetteville": ("https://maps.fayetteville-ar.gov/server/rest/services/Zoning/MapServer/9/query", "ZD",
                     {"C-1": "Neighborhood Commercial", "C-2": "Thoroughfare Commercial", "C-3": "Central Commercial",
                      "CPZD": "Commercial Planned Zoning District", "CS": "Community Services",
                      "UT": "Urban Thoroughfare", "MSC": "Main Street Center", "DC": "Downtown Core",
                      "DG": "Downtown General"}),
    "Rogers": ("https://gis.rogersar.gov/gis/rest/services/Public/PublicWebServices/MapServer/70/query", "LAYER",
               {"HC": "Highway Commercial", "T5.1": "Town Center Low", "T5.2": "Town Center Medium",
                "T6.1": "Urban Center Low"}),
    "Bentonville": ("https://gis.bentonvillear.com/arcgis/rest/services/Planning/Community_Development23/MapServer/0/query",
                    "ZONE", {"C-1": "Neighborhood Commercial", "C-2": "General Commercial",
                             "C-3": "Mixed-Use Commercial", "D-C": "Downtown Core"}),
}
FALLBACK_CLASSES = {"CI", "CV"}   # commercial improved / vacant, by the class-code pattern (meanings UNVERIFIED)
VACANT_CLASSES = {"CV", "AV"}
SEARCH_MI, AADT_MIN, AADT_FT = 1.0, 20000, 500.0
MIN_ACRES, UNDERUSED_RATIO = 2.5, 0.5
ADJ_FT = 10 * FT_PER_M   # adjacency tolerance (~33 ft): parcel edges this close count as touching (slivers, ROW gaps)
FORMATS = [(20.0, "Supercenter size"), (5.0, "Neighborhood-market size"), (2.5, "Small-format size")]
TOP_N = 10
AADT_BAND, AADT_TOP = 5000, 30000


def assembly_tier(n: int) -> int:
    """0 single parcel, 1 two or three combined, 2 four or more (harder to assemble: more separate deals)."""
    return 0 if n == 1 else 1 if n <= 3 else 2


LOWER_N = 5   # lower-traffic options, shown only where nothing passes the traffic screen
BANNED_FIELD = re.compile(r"own|name|addr", re.I)


# --------------------------------------------------------------------------
# Download (cached in data/raw/parcels/, gitignored)
# --------------------------------------------------------------------------

def _get(url: str, params: dict) -> dict:
    for attempt in range(4):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=180)
            if r.status_code == 200:
                d = r.json()
                if "error" not in d:
                    return d
                print("  server error:", d["error"].get("message"))
        except (requests.RequestException, ValueError) as e:
            print(" ", e)
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"failed: {url}")


def _query_all(url: str, base: dict, page: int) -> list[dict]:
    feats, off = [], 0
    while True:
        d = _get(url, {**base, "resultOffset": off, "resultRecordCount": page, "orderByFields": "objectid"})
        feats += d.get("features", [])
        if not d.get("exceededTransferLimit") and len(d.get("features", [])) < page:
            return feats
        off += page
        time.sleep(0.5)  # polite, sequential


def _envelope(lat: float, lon: float, mi: float) -> str:
    dlat = mi / 69.0
    dlon = mi / (69.0 * np.cos(np.radians(lat)))
    return f"{lon - dlon:.6f},{lat - dlat:.6f},{lon + dlon:.6f},{lat + dlat:.6f}"


def _geo(feats: list[dict], keep: list[str]) -> gpd.GeoDataFrame:
    """Esri JSON features -> GeoDataFrame with only the kept attributes."""
    rows, geoms = [], []
    for f in feats:
        g = f.get("geometry") or {}
        if "rings" in g:
            geom = shapely.make_valid(shapely.Polygon(g["rings"][0], g["rings"][1:]) if len(g["rings"]) == 1
                                      else shapely.MultiPolygon([shapely.Polygon(r) for r in g["rings"]]))
        elif "paths" in g:
            geom = shapely.MultiLineString(g["paths"])
        else:
            continue
        rows.append({k: f["attributes"].get(k) for k in keep})
        geoms.append(geom)
    return gpd.GeoDataFrame(rows, geometry=geoms, crs=WGS84)


def loc_key(lat: float, lon: float) -> str:
    """Download cache name for a search area: by location, so a site that changes rank never reuses another's files."""
    return f"at{lat:.5f}_{abs(lon):.5f}w"


def fetch(sites: pd.DataFrame, force: bool = False) -> None:
    """Parcels, zoning and HPMS traffic for each searched site, saved as GeoJSON."""
    RAW.mkdir(parents=True, exist_ok=True)
    man_path = RAW / "MANIFEST.json"
    man = json.loads(man_path.read_text()) if man_path.exists() else {}
    for s in sites.itertuples():
        env = _envelope(s.lat, s.lon, SEARCH_MI)
        geo = dict(geometry=env, geometryType="esriGeometryEnvelope", inSR=4326, outSR=4326,
                   spatialRel="esriSpatialRelIntersects", f="json")
        jobs = [(f"{loc_key(s.lat, s.lon)}_parcels.geojson", PARCELS_URL,
                 {**geo, "where": PARCEL_WHERE, "outFields": PARCEL_FIELDS}, 200,
                 PARCEL_FIELDS.split(","))]
        jobs.append((f"{loc_key(s.lat, s.lon)}_hpms.geojson", HPMS_URL,
                     {**geo, "where": "aadt > 0",
                      "outFields": "objectid,aadt,routesign,ah_route,functionalclass,county_station"},
                     2000, ["aadt", "routesign", "ah_route", "functionalclass", "county_station"]))
        for city, (url, field, _) in ZONING.items():
            jobs.append((f"{loc_key(s.lat, s.lon)}_zoning_{city.lower()}.geojson", url,
                         {**geo, "where": "1=1", "outFields": f"OBJECTID,{field}"}, 1000, [field]))
        for name, url, params, page, keep in jobs:
            out = RAW / name
            if out.exists() and not force:
                continue
            print(f"Parcels: {name}")
            if "zoning" in name:  # Rogers' server ignores paging limits; envelopes are small, so one request each
                d = _get(url, params)
                assert not d.get("exceededTransferLimit"), f"{name}: more zoning polygons than one page"
                feats = d.get("features", [])
            else:
                feats = _query_all(url, params, page)
            g = _geo(feats, keep)
            assert not [c for c in g.columns if BANNED_FIELD.search(c)], "personal fields must never be written"
            g.to_file(out, driver="GeoJSON")
            man[name] = {"source": url, "query": {k: v for k, v in params.items() if k != "f"},
                         "downloaded": date.today().isoformat(), "features": len(g)}
            man_path.write_text(json.dumps(man, indent=1, sort_keys=True), newline="\n")


# --------------------------------------------------------------------------
# Screens
# --------------------------------------------------------------------------

ROUTE_PREFIX = {1: "I-", 2: "US ", 3: "AR "}  # HPMS route signing: 1 Interstate, 2 US, 3 State


# HPMS spells city streets without spaces; the ones near the searched sites, written out
STREETS = {"ELMSPRINGSRD": "Elm Springs Rd", "WMOUNTCOMFORTRD": "W Mount Comfort Rd", "CONCORDST": "Concord St",
           "WDONTYSONPKWY": "W Don Tyson Pkwy", "EDONTYSONPKWY": "E Don Tyson Pkwy",
           "WHUNTSVILLEAVE": "W Huntsville Ave", "NRUPPLERD": "N Rupple Rd", "GREENHOUSERD": "Greenhouse Rd",
           "WPLEASANTGROVERD": "W Pleasant Grove Rd", "SDIXIELANDRD": "S Dixieland Rd", "HARBERAVE": "Harber Ave"}


def road_name(sign, route) -> str:
    """'AR 265', 'US 71', a written-out street name, or 'a city street'."""
    route = str(route or "").strip()
    try:
        return ROUTE_PREFIX[int(sign)] + route
    except (KeyError, TypeError, ValueError):
        return STREETS.get(route.upper(), "a city street")


def screen_site(rank: int, lat: float, lon: float) -> tuple[pd.DataFrame, dict]:
    pt = gpd.GeoSeries(gpd.points_from_xy([lon], [lat]), crs=WGS84).to_crs(PROJ).iloc[0]
    circle = pt.buffer(SEARCH_MI * FT_PER_MI)
    p = gpd.read_file(RAW / f"{loc_key(lat, lon)}_parcels.geojson").to_crs(PROJ)
    p = p[p.intersects(circle)].drop_duplicates("parcelid").reset_index(drop=True)
    p["acres"] = p.area / SQFT_PER_ACRE
    stats = {"parcels_commercial_or_agricultural_within_1mi": int(len(p))}

    # zoning: any commercial or mixed-use district; fallback to property class where no city zoning covers it
    p["zoning"], p["covered"] = "", False
    for city, (_, field, codes) in ZONING.items():
        z = gpd.read_file(RAW / f"{loc_key(lat, lon)}_zoning_{city.lower()}.geojson").to_crs(PROJ)
        if z.empty:
            continue
        z["code"] = z[field].astype(str).str.strip()
        cover = gpd.sjoin(p[["geometry"]], z[["geometry"]], predicate="intersects").index.unique()
        p.loc[cover, "covered"] = True
        com = z[z["code"].isin(codes)]
        if len(com):
            # largest overlap decides the label
            ov = gpd.overlay(p[["parcelid", "geometry"]].reset_index(), com[["code", "geometry"]], how="intersection",
                             keep_geom_type=True)
            ov["a"] = ov.area
            ov = ov[ov["a"] > 0.05 * ov["index"].map(p["geometry"].area)]  # >5% of the parcel, not a sliver
            best = ov.sort_values("a").groupby("index").last()
            for i, r in best.iterrows():
                if not p.loc[i, "zoning"]:
                    p.loc[i, "zoning"] = f"{city} {r['code']} ({codes[r['code']]})"
    p["basis"] = np.where(p["zoning"] != "", "zoning",
                          np.where(~p["covered"] & p["parceltype"].isin(FALLBACK_CLASSES), "property class", ""))
    p.loc[p["basis"] == "property class", "zoning"] = "Class " + p["parceltype"] + " (property class, not zoning)"
    q = p[p["basis"] != ""].copy()
    stats["commercially_usable"] = int(len(q))

    # traffic: highest AADT on any HPMS segment within 500 ft
    h = gpd.read_file(RAW / f"{loc_key(lat, lon)}_hpms.geojson").to_crs(PROJ)
    # interstates, freeways and expressways (HPMS functional class 1-2) have no driveways: they don't count
    h = h[~h["functionalclass"].isin([1, 2])].copy()
    h["routesign"] = [road_name(a, b) for a, b in zip(h["routesign"], h["ah_route"])]
    # the area the traffic screen can reach: the search circle plus the 500 ft road buffer
    near1 = h[h.intersects(circle.buffer(AADT_FT))].sort_values("aadt", ascending=False)
    stats["busiest_road_within_1mi"] = ({"aadt": int(near1["aadt"].iloc[0]), "road": near1["routesign"].iloc[0]}
                                        if len(near1) else None)
    q["aadt"], q["route"] = 0, ""
    if len(h):
        near = gpd.sjoin(q[["geometry"]], h.assign(geometry=h.buffer(AADT_FT))[["aadt", "routesign", "geometry"]],
                         predicate="intersects")
        top = near.sort_values("aadt").groupby(level=0).last()
        q.loc[top.index, "aadt"] = top["aadt"].astype(int)
        q.loc[top.index, "route"] = top["routesign"]
    usable = q
    q = q[q["aadt"] >= AADT_MIN].copy()
    stats["with_aadt_20000_within_500ft"] = int(len(q))
    c = _candidates(q, rank)
    stats["size_fits"] = int(c["n_parcels"].sum()) if len(c) else 0
    stats["candidates"] = int(len(c))
    if len(c):
        return c, stats
    # nothing passes: the lower-traffic options pass every screen but traffic, kept as a separate list
    low = _candidates(usable, rank)
    low = low[low["aadt"] < AADT_MIN]
    stats["lower_traffic_candidates"] = int(len(low))
    return low.assign(lower=True), stats


def _candidates(q: gpd.GeoDataFrame, rank: int) -> gpd.GeoDataFrame:
    """Size screen and one row per single parcel or group of adjacent parcels, in the rank order."""
    q = q.copy()
    # size: alone, or adjacent qualifying parcels combined (adjacency only, never ownership)
    q["group"], q["group_n"], q["group_acres"] = -1, 1, q["acres"]
    small = q[q["acres"] < MIN_ACRES]
    if len(small) > 1:
        buf = small.buffer(ADJ_FT / 2)  # two half-buffers: parcels within ADJ_FT of each other touch
        pairs = gpd.sjoin(gpd.GeoDataFrame(geometry=buf), gpd.GeoDataFrame(geometry=buf), predicate="intersects")
        import networkx as nx
        g = nx.Graph()
        g.add_nodes_from(small.index)
        g.add_edges_from((a, b) for a, b in zip(pairs.index, pairs["index_right"]) if a != b)
        for k, comp in enumerate(sorted(nx.connected_components(g), key=min)):
            comp = sorted(comp)
            tot = q.loc[comp, "acres"].sum()
            # any size of cluster: site teams assemble adjacent parcels (QA pass 32; no cap)
            if len(comp) > 1 and tot >= MIN_ACRES:
                q.loc[comp, "group"] = k
                q.loc[comp, "group_n"] = len(comp)
                q.loc[comp, "group_acres"] = tot
    q = q[q["group_acres"] >= MIN_ACRES].copy()

    # one candidate per single parcel or per group of adjacent parcels
    q["cand"] = np.where(q["group"] >= 0, "g" + q["group"].astype(str), "p" + q.index.astype(str))
    q["landvalue"] = q["landvalue"].where(q["landvalue"] > 0)  # 0 = not recorded, never "free"
    q["vacant_cls"] = q["parceltype"].isin(VACANT_CLASSES)
    rows = []
    for _, g in q.groupby("cand", sort=False):
        land, imp = g["landvalue"].sum(min_count=len(g)), g["impvalue"].fillna(0).sum()
        if (imp == 0) or g["vacant_cls"].all():
            status = "Vacant land"
        elif pd.notna(land) and imp < UNDERUSED_RATIO * land:
            status = "Underused"
        else:
            status = "Improved"
        acres = g["acres"].sum()
        geom = shapely.union_all(g.geometry.values)
        rows.append({"parcel_ids": " + ".join(sorted(g["parcelid"])), "n_parcels": len(g), "county": g["county"].iloc[0],
                     "acres": acres, "format": next(lbl for lo, lbl in FORMATS if acres >= lo),
                     "zoning": g.loc[g["acres"].idxmax(), "zoning"], "basis": g.loc[g["acres"].idxmax(), "basis"],
                     "pclass": "/".join(sorted(set(g["parceltype"]))),
                     "aadt": int(g["aadt"].max()), "route": g.loc[g["aadt"].idxmax(), "route"], "status": status,
                     "land_per_acre": land / acres if pd.notna(land) else np.nan, "land_total": land,
                     # farmland (classes A*) is appraised at its agricultural use value, not market value
                     "value_basis": ("agricultural use" if g["parceltype"].str.startswith("A").any()
                                     else "market appraisal"),
                     "appraisal_year": int(pd.to_datetime(g["camadate"].max(), unit="ms").year), "geometry": geom})
    if not rows:
        return gpd.GeoDataFrame(columns=["site", "parcel_ids", "n_parcels", "aadt", "geometry"], geometry="geometry",
                                crs=PROJ)
    c = gpd.GeoDataFrame(rows, geometry="geometry", crs=PROJ)
    c["site"] = rank
    c["status_rank"] = c["status"].map({"Vacant land": 0, "Underused": 1, "Improved": 2})
    # use values aren't comparable to market appraisals: they never win the land-value tie-break (Research)
    c["land_rank"] = c["land_per_acre"].where(c["value_basis"] == "market appraisal")
    # rank rule (Master, after Research): traffic band first (5,000-vehicle bands, 30,000+ as one band; the
    # lower-traffic list uses the same bands below 20,000), then how many parcels the deal needs (1, 2-3, 4+),
    # then exact traffic, then vacant/underused first, then lower market-appraised land value
    c["aadt_band"] = (c["aadt"] // AADT_BAND).clip(upper=AADT_TOP // AADT_BAND)
    c["assembly"] = c["n_parcels"].map(assembly_tier)
    c = c.sort_values(["aadt_band", "assembly", "aadt", "status_rank", "land_rank", "parcel_ids"],
                      ascending=[False, True, False, True, True, True], na_position="last")  # IDs: reproducible ties
    pts = c.geometry.representative_point().to_crs(WGS84)
    c["lat"], c["lon"] = pts.y.round(5), pts.x.round(5)
    c["lower"] = False
    return c


def sig2(v: float):
    return None if not v or pd.isna(v) else int(round(v, 1 - int(np.floor(np.log10(abs(v))))))


def run(sites: pd.DataFrame) -> dict:
    """sites: rank, lat, lon, place of the sites to search. Writes outputs/candidate_parcels.csv."""
    fetch(sites)
    frames, stats = [], {}
    for s in sites.itertuples():
        q, st = screen_site(int(s.rank), s.lat, s.lon)
        # every candidate goes in the data file; the panel shows the top 10 (or the top 5 lower-traffic options)
        low = bool(len(q)) and bool(q["lower"].iloc[0])
        n_show = LOWER_N if low else TOP_N
        frames.append(q.assign(shown=[i < n_show for i in range(len(q))]))
        stats[int(s.rank)] = {**st, "shortlisted": 0 if low else int(min(TOP_N, len(q))),
                              "lower_traffic_shown": int(min(LOWER_N, len(q))) if low else 0}
    allq = pd.concat(frames, ignore_index=True)
    allq["pick"] = allq.groupby("site").cumcount() + 1
    out = pd.DataFrame({
        "site": allq["site"], "list": np.where(allq["lower"], "lower_traffic", "passes"), "pick": allq["pick"],
        "listed": np.where(allq["shown"], "yes", "no"), "parcel_ids": allq["parcel_ids"], "county": allq["county"],
        "parcels": allq["n_parcels"].astype(int), "acres": allq["acres"].round(2), "format_fit": allq["format"],
        "zoning_or_class": allq["zoning"], "basis": allq["basis"], "property_class": allq["pclass"], "aadt": allq["aadt"].astype(int),
        "aadt_route": allq["route"], "aadt_year": HPMS_YEAR, "status": allq["status"],
        "appraised_land_per_acre": allq["land_per_acre"].map(sig2).astype("Int64"),
        "appraised_land_total": allq["land_total"].map(sig2).astype("Int64"), "value_basis": allq["value_basis"],
        "appraisal_year": allq["appraisal_year"].astype(int),
        "lat": allq["lat"], "lon": allq["lon"],
    })
    assert not [c for c in out.columns if BANNED_FIELD.search(c)]
    out.to_csv(OUT / "candidate_parcels.csv", index=False, lineterminator="\n")
    # which value field is which: Arkansas assesses at 20% of appraised value
    ratios = []
    for s in sites.itertuples():
        p = gpd.read_file(RAW / f"{loc_key(s.lat, s.lon)}_parcels.geojson")
        ok = p[p["totalvalue"] > 0]
        ratios += list(ok["assessvalue"] / ok["totalvalue"])
    return {"sites_searched": [int(r) for r in sites["rank"]], "by_site": stats,
            "assessed_to_appraised_median": round(float(np.median(ratios)), 3),
            "screens": {"search_mi": SEARCH_MI, "min_acres": MIN_ACRES, "aadt_min": AADT_MIN, "aadt_within_ft": AADT_FT,
                        "underused_ratio": UNDERUSED_RATIO, "adjacency_ft": round(ADJ_FT), "aadt_band": AADT_BAND, "aadt_top_band": AADT_TOP, "hpms_year": HPMS_YEAR,
                        "zoning_codes": {c: sorted(v[2]) for c, v in ZONING.items()},
                        "fallback_classes": sorted(FALLBACK_CLASSES)},
            "value_label": "Assessor's appraised land value (county mass appraisal). Not a sale price or asking price."}
